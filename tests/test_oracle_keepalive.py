"""The listener speaks HTTP/1.1 and keeps a connection between requests
(ADR-045 I4), within the caps of ADR-008 D14.

Real sockets on loopback, on a port the system picks. What is asked: that one
connection carries several requests and each answer says where it ends; that a
connection ends wherever the next request's start could be in doubt; and that
kept ones, idle or dropped, neither lock a phone out nor fill the log.
"""

from __future__ import annotations

import contextlib
import gzip
import http.client
import json
import socket
import struct
import time

import pytest
import test_oracle_web

from invariant.oracle import keepalive, web
from invariant.oracle.appfiles import NOTHING, AppFile, AppFiles
from invariant.oracle.contract.core import Route
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.routes import Data, Endpoint, RouteGroup
from invariant.oracle.watcher import DEFAULT_INTERVAL
from invariant.oracle.web import LOOPBACK, Response, WebApp, WebServer

#: The longest any test waits for what should come at once. The Mac may be busy.
PATIENCE = 60

LONG = b"go(now); " * 4000
FILES = AppFiles("ab" * 32, (), {"index.html": AppFile(b"<p>app</p>", "text/html", NOTHING, False),
                                 "long.js": AppFile(LONG, "text/javascript", NOTHING, True)},
                 {"": "index.html"})


@pytest.fixture
def store(tmp_path):
    return DeviceStore(tmp_path / "home")


@pytest.fixture
def token(store):
    return store.redeem(store.issue("phone", ttl=300).code)[1]


@pytest.fixture
def serve(store):
    """``serve(**options)``: a listener on loopback, closed when the test ends."""
    servers = []

    def start(app=None, **options) -> WebServer:
        group = RouteGroup("notes", (
            Endpoint(Route("POST", "/notes"), lambda call: Data(None), cap=20_000),))
        app = app or WebApp(store, lambda: test_oracle_web._loaded({"projects": []}), [LOOPBACK],
                            app=FILES, groups=(group,))
        server = WebServer(app, [LOOPBACK], options.pop("port", 0), **options)
        server.start()
        server.serve_in_background()
        servers.append(server)
        return server

    yield start
    for server in servers:
        server.close()


@contextlib.contextmanager
def client(server):
    connection = http.client.HTTPConnection(LOOPBACK, server.port, timeout=PATIENCE)
    try:
        yield connection
    finally:
        connection.close()


@contextlib.contextmanager
def raw(server):
    with socket.create_connection((LOOPBACK, server.port), timeout=PATIENCE) as sock:
        yield sock


def ask(connection, path, token=None, method="GET", body=None, **headers):
    sent = {k.replace("_", "-"): v for k, v in headers.items()}
    if token:
        sent["Cookie"] = f"{COOKIE_NAME}={token}"
    connection.request(method, path, body=body, headers=sent)
    answer = connection.getresponse()
    return answer, answer.read()


def everything(sock) -> bytes:
    """All the server says until it closes; a reset is a close too."""
    said = b""
    with contextlib.suppress(ConnectionResetError):
        while chunk := sock.recv(65536):
            said += chunk
    return said


def lines(*rows: str) -> bytes:
    return "\r\n".join((*rows, "", "")).encode("latin-1")


HOST = f"Host: {LOOPBACK}"


def taken(server) -> int:
    return server.max_connections - server.servers[0].slots._value


def wait_for(said) -> None:
    deadline = time.monotonic() + PATIENCE
    while not said():
        assert time.monotonic() < deadline
        time.sleep(0.01)


class TestOneConnection:
    def test_it_carries_every_kind_of_answer(self, serve, token):
        server = serve()
        origin = f"http://{LOOPBACK}:{server.port}"
        with client(server) as connection:
            connection.connect()
            first = connection.sock
            for path, method, body, headers, status in [
                    ("/", "GET", None, {}, 200),
                    ("/", "HEAD", None, {}, 200),
                    ("/old", "GET", None, {}, 200),
                    ("/app", "GET", None, {}, 307),
                    ("/app/gone", "HEAD", None, {}, 307),
                    ("/gone", "HEAD", None, {}, 404),
                    ("/api/v1/meta", "GET", None, {}, 200),
                    ("/api/v1/gone", "GET", None, {}, 404),
                    ("/api/v1/notes", "POST", b"x" * 15_000, {"Origin": origin}, 200),
                    ("/api/v1/notes", "POST", b"x" * 100, {}, 403),
                    ("/api/state", "GET", b"x" * 100, {}, 200),
                    ("/api/act", "DELETE", None, {}, 405),
                    ("/pair", "POST", b"code=none", {}, 415)]:
                answer, read = ask(connection, path, token, method, body, **headers)
                assert (path, answer.status) == (path, status)
                assert answer.version == 11
                assert answer.getheader("Connection") is None
                assert answer.getheader("Keep-Alive") == "timeout=15"
                length = int(answer.getheader("Content-Length"))
                assert length == len(read) if method != "HEAD" else read == b""
                assert connection.sock is first
            assert taken(server) == 1

    @pytest.mark.parametrize("accepts", ["gzip, br", "identity"])
    def test_a_file_of_the_build_ends_where_it_says_in_either_form(self, serve, token, accepts):
        """The next answer on the connection begins there. A part of a file is never sent: whoever asks for one gets it whole."""
        with client(serve()) as connection:
            for method, more in (("GET", {}), ("HEAD", {}), ("GET", {"Range": "bytes=0-9"}), ("GET", {"If_None_Match": "*"})):
                answer, read = ask(connection, "/long.js", token, method, Accept_Encoding=accepts, **more)
                packed = answer.getheader("Content-Encoding") == "gzip"
                assert (answer.status, packed, answer.getheader("Vary")) == (200, "gzip" in accepts, "Accept-Encoding")
                length = int(answer.getheader("Content-Length"))
                assert (length < len(LONG)) is packed
                if method == "GET":
                    assert length == len(read) and (gzip.decompress(read) if packed else read) == LONG
            assert ask(connection, "/", token, Accept_Encoding=accepts)[1] == b"<p>app</p>"

    def test_an_answer_is_what_it_was_but_for_the_connection(self, serve, token):
        server = serve()
        with client(server) as connection:
            answer, body = ask(connection, "/pair")
        names = [name for name, _ in answer.getheaders()]
        assert names == ["Server", "Date", "Content-Type", "Content-Security-Policy",
                         "Cache-Control", "X-Content-Type-Options", "Referrer-Policy",
                         "X-Frame-Options", "Content-Length", "Keep-Alive"]
        assert b"<form" in body

    def test_an_unpaired_one_and_a_device_removed_meanwhile(self, serve, store, token):
        server = serve()
        with client(server) as connection:
            assert ask(connection, "/api/v1/meta")[0].status == 401
            assert ask(connection, "/api/v1/meta", token)[0].status == 200
            store.revoke(store.devices()[0].id)
            assert ask(connection, "/api/v1/meta", token)[0].status == 401

    def test_requests_sent_together_are_answered_in_order(self, serve, token):
        server = serve()
        cookie = f"Cookie: {COOKIE_NAME}={token}"
        with raw(server) as sock:
            sock.sendall(lines("GET / HTTP/1.1", HOST, cookie)
                         + lines("GET /gone HTTP/1.1", HOST, cookie, "Connection: close"))
            said = everything(sock)
        assert said.count(b"HTTP/1.1 ") == 2
        assert said.index(b"200 OK") < said.index(b"404 Not Found")

    def test_over_https_too_and_plain_http_there_is_still_sent_away(self, store, token, serve,
                                                                    tmp_path):
        import ssl

        served, _ = test_oracle_web._served(tmp_path, "a")
        app = test_oracle_web._tls_app(store, served, bound=[LOOPBACK])
        server = serve(app, served=served, idle_timeout=1.0)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
        host = f"{served.name}:{server.port}"
        connection = http.client.HTTPSConnection(LOOPBACK, server.port, timeout=PATIENCE,
                                                 context=context)
        try:
            for _ in range(3):
                answer, body = ask(connection, "/api/v1/meta", token, Host=host)
                assert answer.status == 200 and json.loads(body)["api"] == 1
                assert taken(server) == 1
            assert connection.sock.recv(1) == b""
        finally:
            connection.close()
        with raw(server) as sock:
            sock.sendall(lines("GET / HTTP/1.1", HOST) * 2)
            said = everything(sock)
        assert said.count(b"HTTP/1.1 307") == 1 and b"Connection: close" in said


class TestWhereAConnectionEnds:
    @pytest.mark.parametrize("version, asked", [
        ("HTTP/1.1", "close"), ("HTTP/1.1", "TE, Close"), ("HTTP/1.0", "keep-alive"),
        ("HTTP/1.0", "x")])
    def test_where_the_client_ends_it(self, serve, version, asked):
        with raw(serve()) as sock:
            sock.sendall(lines(f"GET / {version}", HOST, f"Connection: {asked}"))
            said = everything(sock)
        assert said.startswith(b"HTTP/1.1 401") and b"\r\nConnection: close\r\n" in said
        assert b"Keep-Alive" not in said

    @pytest.mark.parametrize("path, cap", [("/pair", web.MAX_BODY), ("/api/v1/notes", 20_000),
                                           ("/api/v1/gone", web.MAX_BODY)])
    def test_a_body_too_large_is_left_unread(self, serve, token, path, cap):
        with raw(serve()) as sock:
            # The body is itself a request, which must never be answered.
            sock.sendall(lines(f"POST {path} HTTP/1.1", HOST, f"Cookie: {COOKIE_NAME}={token}",
                               f"Content-Length: {cap + 1}")
                         + lines("GET / HTTP/1.1", HOST))
            said = everything(sock)
        assert said.count(b"HTTP/1.1 ") == 1 and b" 413 " in said.split(b"\r\n", 1)[0]
        assert b"Connection: close" in said and b"Content-Length: " in said
        assert (b'"error": "That is too large' in said) is path.startswith("/api/v1")

    def test_an_unpaired_device_is_not_told_the_routes_own_cap(self, serve):
        with raw(serve()) as sock:
            sock.sendall(lines("POST /api/v1/notes HTTP/1.1", HOST,
                               f"Content-Length: {web.MAX_BODY + 1}"))
            said = everything(sock)
        assert b" 413 " in said.split(b"\r\n", 1)[0] and b'"api"' not in said

    @pytest.mark.parametrize("header", ["Transfer-Encoding: chunked", "transfer-encoding: gzip",
                                        "Content-Length: 5\r\nTransfer-Encoding: chunked"])
    def test_a_chunked_body_is_refused(self, serve, header):
        with raw(serve()) as sock:
            sock.sendall(lines("POST /pair HTTP/1.1", HOST, header)
                         + b"0\r\n\r\n" + lines("GET / HTTP/1.1", HOST))
            said = everything(sock)
        assert said.count(b"HTTP/1.1 ") == 1 and b" 501 " in said.split(b"\r\n", 1)[0]
        assert b"Connection: close" in said

    @pytest.mark.parametrize("header", [
        "Content-Length: 5\r\nContent-Length: 6", "Content-Length: 5\r\nContent-Length: 5",
        "Content-Length: +5", "Content-Length: 1_0", "Content-Length: 5, 5", "Content-Length:",
        "Content-Length : 5", "X-Broken 1\r\nContent-Length: 5"])
    def test_a_length_that_could_be_read_two_ways(self, serve, header):
        with raw(serve()) as sock:
            sock.sendall(lines("POST /pair HTTP/1.1", HOST, header)
                         + lines("GET / HTTP/1.1", HOST))
            said = everything(sock)
        assert said.count(b"HTTP/1.1 ") == 1 and b" 400 " in said.split(b"\r\n", 1)[0]
        assert b"Connection: close" in said

    @pytest.mark.parametrize("sent, status", [
        (lines("BREW / HTTP/1.1", HOST), b" 501 "), (b"NONSENSE\r\n\r\n", b" 400 "),
        (lines("GET / HTTP/1.1", HOST, *(f"X-{n}: v" for n in range(web.MAX_HEADERS))),
         b" 431 ")])
    def test_what_the_listener_refuses_by_itself(self, serve, sent, status):
        with raw(serve()) as sock:
            sock.sendall(sent)
            said = everything(sock)
        assert status in said.split(b"\r\n", 1)[0]
        assert b"Connection: close" in said and b"Content-Length: " in said


class TestABodyAskedForFirst:
    def _expecting(self, server, token, length: int) -> bytes:
        with raw(server) as sock:
            sock.sendall(lines("POST /api/v1/notes HTTP/1.1", HOST, "Expect: 100-continue",
                               f"Origin: http://{LOOPBACK}", "Connection: close",
                               f"Cookie: {COOKIE_NAME}={token}", f"Content-Length: {length}"))
            said = sock.recv(65536)
            if b" 100 " in said:
                sock.sendall(b"x" * length)
            return said + everything(sock)

    def test_it_is_asked_for_only_once_it_may_come(self, serve, token):
        server = serve()
        assert self._expecting(server, token, 5).startswith(
            b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 200 OK")
        assert self._expecting(server, token, 20_001).startswith(b"HTTP/1.1 413")


class TestTheIdleTime:
    def test_it_is_longer_than_two_reads_of_the_page(self):
        assert keepalive.IDLE_TIMEOUT == 15.0 > 2 * DEFAULT_INTERVAL
        assert WebServer(None, [], 0).idle_timeout == keepalive.IDLE_TIMEOUT

    def test_a_silent_connection_is_kept_that_long_and_then_closed(self, serve):
        server = serve(request_timeout=0.2, idle_timeout=1.5)
        with client(server) as connection:
            answer, _ = ask(connection, "/")
            assert answer.getheader("Keep-Alive") == "timeout=1.5"
            sock = connection.sock
            # Longer than a request may pause, shorter than the idle time.
            time.sleep(0.5)
            assert ask(connection, "/")[0].status == 401 and connection.sock is sock
            started = time.monotonic()
            assert sock.recv(1) == b""
            assert time.monotonic() - started > 1.0
        wait_for(lambda: taken(server) == 0)

    def test_a_request_begun_has_the_requests_own_timeout(self, serve):
        server = serve(request_timeout=0.3, idle_timeout=PATIENCE * 2)
        with raw(server) as sock:
            sock.sendall(lines("GET / HTTP/1.1", HOST))
            assert sock.recv(65536).startswith(b"HTTP/1.1 401")
            sock.sendall(b"GET / HT")
            everything(sock)
        wait_for(lambda: taken(server) == 0)

    def test_three_places_in_four_may_be_kept(self):
        assert keepalive.kept_connections(web.MAX_CONNECTIONS) == 24
        assert [keepalive.kept_connections(n) for n in (1, 2, 4)] == [1, 2, 3]

    def test_past_them_an_answer_ends_its_connection_and_a_place_stays_free(self, serve, token):
        server = serve(max_connections=4, idle_timeout=PATIENCE * 2)
        with client(server) as one, client(server) as two, client(server) as three:
            for held in (one, two, three):
                assert ask(held, "/", token)[0].getheader("Keep-Alive")
            for _ in range(4):
                with client(server) as phone:
                    answer, _ = ask(phone, "/", token)
                    assert (answer.status, answer.getheader("Connection")) == (200, "close")
                    assert answer.getheader("Keep-Alive") is None
                wait_for(lambda: taken(server) == 3)
            # Those already kept go on while there is room.
            assert ask(one, "/", token)[0].getheader("Keep-Alive")

    def test_idle_connections_lock_a_phone_out_for_no_longer(self, serve, token):
        server = serve(max_connections=2, idle_timeout=1.0)
        with client(server) as one, client(server) as two:
            for held in (one, two):
                assert ask(held, "/", token)[0].status == 200
            started = time.monotonic()
            refused = 0
            while True:
                with client(server) as phone:
                    try:
                        status = ask(phone, "/", token)[0].status
                        break
                    except (OSError, http.client.HTTPException):
                        refused += 1
                        assert time.monotonic() - started < PATIENCE
                        time.sleep(0.05)
            # Turned away while both places were held, let in once they were
            # given up, and nobody had to do anything for it.
            assert refused > 0 and status == 200


class TestAClientThatGoes:
    def _reset(self, sock) -> None:
        """Close with a reset, as a phone does when it leaves the network."""
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        sock.close()

    @pytest.mark.parametrize("then", [b"", b"GET / HT", lines("GET / HTTP/1.1", HOST)[:-2],
                                      lines("POST /pair HTTP/1.1", HOST, "Content-Length: 9")
                                      + b"code"])
    @pytest.mark.parametrize("reset", [True, False])
    def test_it_is_let_go_without_a_word(self, serve, capfd, then, reset):
        server = serve()
        with raw(server) as sock:
            sock.sendall(lines("GET / HTTP/1.1", HOST))
            assert sock.recv(65536).startswith(b"HTTP/1.1 401")
            if then:
                sock.sendall(then)
            if reset:
                self._reset(sock)
            else:
                sock.shutdown(socket.SHUT_WR)
                everything(sock)
            wait_for(lambda: taken(server) == 0)
        assert capfd.readouterr().err == ""
        with client(server) as connection:
            assert ask(connection, "/")[0].status == 401

    def test_a_body_cut_short_is_not_acted_on(self, serve, store):
        code = store.issue("tablet", ttl=300).code
        with raw(serve()) as sock:
            sock.sendall(lines("POST /pair HTTP/1.1", HOST, "Content-Length: 99",
                               "Content-Type: application/x-www-form-urlencoded")
                         + f"code={code}".encode())
            sock.shutdown(socket.SHUT_WR)
            assert everything(sock) == b""
        assert store.devices() == [] and store.pending() == 1


class TestClosingTheListener:
    def test_idle_connections_end_at_once_and_the_port_is_free(self, serve):
        server = serve(idle_timeout=PATIENCE * 2)
        port = server.port
        with client(server) as connection:
            ask(connection, "/")
            wait_for(lambda: server.servers[0].idle._waiting)
            listener = server.servers[0]
            server.close()
            assert everything(connection.sock) == b""        # shut or reset, as it is read
            wait_for(lambda: listener.slots._value == server.max_connections)
        again = serve(port=port)
        with client(again) as connection:
            assert ask(connection, "/")[0].status == 401

    def test_one_closed_awaits_nothing_more(self):
        idle = keepalive.Idle()
        idle.close()
        with idle.waiting(object()) as listening:
            assert listening is False


class TestTheTwoWrites:
    def test_the_body_does_not_wait_for_the_headers_acknowledgement(self, serve, monkeypatch):
        seen = []
        setup = web._Handler.setup

        def noted(handler):
            setup(handler)
            seen.append(handler.connection.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY))

        monkeypatch.setattr(web._Handler, "setup", noted)
        with client(serve()) as connection:
            ask(connection, "/")
        assert len(seen) == 1 and seen[0] != 0


class TestAnAnswerWithoutABody:
    def test_not_modified_says_its_length_and_sends_nothing(self, serve):
        class Same:
            def body_cap(self, request):
                return 0

            def handle(self, request):
                return Response(304, b"unchanged", [("Cache-Control", "no-store")])

        with raw(serve(Same())) as sock:
            sock.sendall(lines("GET / HTTP/1.1", HOST, "Connection: close"))
            said = everything(sock)
        assert b"Content-Length: 9" in said and said.endswith(b"\r\n\r\n")
