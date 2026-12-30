"""``/api/v1``: its envelope, its rules, and how a feature hands in its routes
(ADR-045 D2, I4).

The groups here are made up. What is asked is that the web agent holds every
one of them to the same rules before it calls it, and that ``meta``, the
host's own, answers what its schema declares.
"""

from __future__ import annotations

import gzip
import json
import subprocess
import sys
from dataclasses import dataclass, replace

import pytest

from invariant import __version__
from invariant.oracle import appapi, web
from invariant.oracle.appfiles import AppFiles
from invariant.oracle.contract.__main__ import DEFAULT as SCHEMAS
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import Route
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.routes import (
    Call,
    Data,
    Endpoint,
    Refused,
    RouteError,
    RouteGroup,
    Router,
    Sent,
    decoded,
)
from invariant.oracle.web import Request, WebApp

HOST = "100.101.102.103"
ORIGIN = f"http://{HOST}:7341"


@dataclass(frozen=True)
class Note:
    """A note on a page."""

    text: str
    times: int


class Feature:
    """A feature's handlers, keeping each call it was given."""

    def __init__(self, answer=None) -> None:
        self.calls: list[Call] = []
        self.answer = answer

    def __call__(self, call: Call):
        self.calls.append(call)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer if self.answer is not None else Data(Note("kept", 1))

    def group(self) -> RouteGroup:
        return RouteGroup("notes", (
            Endpoint(Route("GET", "/notes/<project>", answer=Note), self),
            Endpoint(Route("POST", "/notes", answer=Note, request=Note), self),
            Endpoint(Route("POST", "/notes/<id>/files", answer=Note, request=bytes), self,
                     cap=1 << 20),
            Endpoint(Route("GET", "/notes/<id>/files/<file>", answer=bytes), self),
            Endpoint(Route("POST", "/notes/<id>/later"), self, cap=10)))


@pytest.fixture
def store(tmp_path):
    return DeviceStore(tmp_path / "home")


@pytest.fixture
def token(store):
    return store.redeem(store.issue("phone", ttl=300).code)[1]


@pytest.fixture
def feature():
    return Feature()


def make(store, *groups, **kwargs) -> WebApp:
    def load():
        raise AssertionError("no route here reads the projects")

    return WebApp(store, load, [HOST], clock=lambda: 7.0, nonce=lambda: "N0NCE",
                  groups=groups, **kwargs)


def request(path, token=None, method="GET", body=b"", **headers) -> Request:
    sent = {"host": f"{HOST}:7341", **{k.replace("_", "-"): v for k, v in headers.items()}}
    if token:
        sent["cookie"] = f"{COOKIE_NAME}={token}"
    return Request(method, path, sent, body)


def post(path, token, body, origin=ORIGIN, kind="application/json") -> Request:
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    headers = {"origin": origin} if origin else {}
    return request(path, token, "POST", data, content_type=kind, **headers)


def opened(app, answer) -> dict:
    """The envelope of ``answer``, checked: the three that are always there and
    one of ``data`` and ``error``."""
    assert answer.header("Content-Type") == "application/json"
    assert answer.header("Cache-Control") == "no-store"
    body = json.loads(answer.body)
    assert body["api"] == 1 and body["boot"] == app.front.boot and isinstance(body["build"], str)
    assert ("age" in body) == (answer.status == 200)
    (key,) = set(body) - {"api", "build", "boot", "age"}
    assert key == ("data" if answer.status == 200 else "error")
    if key == "error":
        assert body["error"].endswith(".") and "\n" not in body["error"]
    return body


class TestMeta:
    def answer(self, app, token) -> dict:
        body = opened(app, app.handle(request("/api/v1/meta", token)))
        schema = json.loads((SCHEMAS / "meta.schema.json").read_text())
        (route,) = schema["x-routes"]
        assert (route["method"], route["path"]) == ("GET", "/api/v1/meta")
        check(body["data"], {**route["answer"], "$defs": schema["$defs"]})
        return body

    def test_a_server_that_offers_little(self, store, token):
        app = make(store, insecure="This page is not encrypted.")
        body = self.answer(app, token)
        assert body["build"] == ""
        assert body["data"] == {"signing": False, "push": False, "plugins": [],
                                "warning": "This page is not encrypted.", "engine": __version__}

    def test_one_over_https_with_a_build(self, store, token):
        served = type("Served", (), {"name": HOST})()
        book = type("Book", (), {"ensure_key": lambda self: "key"})()
        files = AppFiles("cd" * 32, ("oracle-queues",), {}, {})
        app = make(store, served=served, signing=object(), push=book, app=files)
        body = self.answer(app, token)
        assert body["build"] == "cd" * 32
        assert body["data"] == {"signing": True, "push": True, "plugins": ["oracle-queues"],
                                "warning": None, "engine": __version__}

    def test_signing_is_not_offered_over_plain_http(self, store, token):
        assert self.answer(make(store, signing=object()), token)["data"]["signing"] is False

    def test_one_start_is_one_boot(self, store):
        assert make(store).front.boot == make(store).front.boot == appapi.BOOT
        assert len(appapi.BOOT) == 16


class TestTheRules:
    def test_a_handler_gets_what_it_needs(self, store, token, feature):
        app = make(store, feature.group())
        body = opened(app, app.handle(request("/api/v1/notes/bill%20ing?a=1&a=2&b=", token)))
        assert body["data"] == {"text": "kept", "times": 1}
        (call,) = feature.calls
        assert call.device.name == "phone"
        assert call.parts == {"project": "bill ing"} and call.query == {"a": "1", "b": ""}
        assert call.request is None and call.clock() == 7.0

    def test_a_declared_body_comes_as_its_type(self, store, token, feature):
        app = make(store, feature.group())
        answer = app.handle(post("/api/v1/notes", token, {"text": "a", "times": 2}))
        assert opened(app, answer)["data"]["text"] == "kept"
        assert feature.calls[0].request == Note("a", 2)

    def test_a_file_comes_as_it_is(self, store, token, feature):
        app = make(store, feature.group())
        opened(app, app.handle(post("/api/v1/notes/n1/files", token, b"\xff\xd8", kind="image/jpeg")))
        assert feature.calls[0].body == b"\xff\xd8" and feature.calls[0].request is None

    def test_a_file_goes_out_with_its_type_and_no_envelope(self, store, token):
        app = make(store, Feature(Sent(b"\x89PNG", "image/png")).group())
        answer = app.handle(request("/api/v1/notes/n1/files/a.png", token))
        assert (answer.status, answer.body) == (200, b"\x89PNG")
        assert answer.header("Content-Type") == "image/png"
        assert answer.header("Cache-Control") == "no-store"
        assert answer.header("Content-Security-Policy").startswith("default-src 'none'")

    @pytest.mark.parametrize("kind", ["image/png", "text/plain; charset=utf-8"])
    def test_a_file_a_route_sends_is_never_compressed(self, store, token, kind):
        """It is the user's or an agent's, not the build's, though both are answered alike (DEC_ADR_050_I6)."""
        app = make(store, Feature(Sent(b"what somebody wrote " * 500, kind)).group())
        answer = app.handle(request("/api/v1/notes/n1/files/a", token, accept_encoding="gzip"))
        assert (answer.status, answer.body) == (200, b"what somebody wrote " * 500)
        assert answer.header("Content-Encoding") is None and answer.header("Vary") is None

    def test_a_refusal_is_its_sentence(self, store, token):
        app = make(store, Feature(Refused(409, "Billing has moved on.")).group())
        answer = app.handle(request("/api/v1/notes/billing", token))
        assert (answer.status, opened(app, answer)["error"]) == (409, "Billing has moved on.")

    @pytest.mark.parametrize("path", [
        "/api/v1", "/api/v1/", "/api/v1/gone", "/api/v1/notes/", "/api/v1/notes/a%2Fb",
        "/api/v1/notes/..", "/api/v1/notes/%2e%2e", "/api/v1/notes/a%00", "/api/v1/notes/%ff",
        "/api/v1/meta/"])
    @pytest.mark.parametrize("method", ["GET", "POST", "DELETE"])
    def test_an_address_that_is_none(self, store, token, feature, path, method):
        app = make(store, feature.group())
        answer = app.handle(request(path, token, method, origin=ORIGIN))
        assert answer.status == 404 and answer.header("Allow") is None
        opened(app, answer)
        assert feature.calls == []

    @pytest.mark.parametrize("path, method, allow", [
        ("/api/v1/meta", "POST", "GET, HEAD"), ("/api/v1/notes", "GET", "POST"),
        ("/api/v1/notes", "HEAD", "POST"), ("/api/v1/notes/billing", "PUT", "GET, HEAD")])
    def test_a_wrong_method(self, store, token, feature, path, method, allow):
        app = make(store, feature.group())
        answer = app.handle(request(path, token, method, origin=ORIGIN))
        assert (answer.status, answer.header("Allow")) == (405, allow)
        opened(app, answer)
        assert feature.calls == []

    def test_head_is_answered_as_get(self, store, token):
        app = make(store)
        assert app.handle(request("/api/v1/meta", token, "HEAD")).status == 200

    @pytest.mark.parametrize("origin", [None, "http://evil.example", "null",
                                        f"https://{HOST}:7341"])
    def test_a_post_from_elsewhere(self, store, token, feature, origin):
        app = make(store, feature.group())
        answer = app.handle(post("/api/v1/notes", token, {"text": "a", "times": 2}, origin))
        assert answer.status == 403 and "Nothing was done." in opened(app, answer)["error"]
        assert feature.calls == []

    @pytest.mark.parametrize("body, kind, status", [
        ({"text": "a"}, "application/json", 400), ({"text": "a", "times": "2"},
                                                   "application/json; charset=utf-8", 400),
        ([], "application/json", 400), (b"{", "application/json", 400),
        (b'{"text": "a", "times": NaN}', "application/json", 400),
        (b"\xff", "application/json", 400), (b"[" * 4000, "application/json", 400),
        (b"text=a&times=2", "application/x-www-form-urlencoded", 415),
        (b"", "", 415)])
    def test_a_body_that_is_not_what_is_declared(self, store, token, feature, body, kind,
                                                 status):
        app = make(store, feature.group())
        answer = app.handle(post("/api/v1/notes", token, body, kind=kind))
        assert answer.status == status
        opened(app, answer)
        assert feature.calls == []

    def test_a_body_over_the_routes_own_cap(self, store, token, feature):
        app = make(store, feature.group())
        answer = app.handle(post("/api/v1/notes/n1/later", token, b"x" * 11))
        assert answer.status == 413
        opened(app, answer)
        assert feature.calls == []

    @pytest.mark.parametrize("answer", [
        RuntimeError("SECRET"), Data("text"), Data(Note("a", object())), Sent(b"", "text/plain"),
        Data(Note("a", float("inf"))), "nothing"])
    def test_a_handler_that_goes_wrong(self, store, token, capsys, answer):
        app = make(store, Feature(answer).group())
        reply = app.handle(request("/api/v1/notes/billing?code=SECRET", token))
        assert reply.status == 500
        assert "SECRET" not in opened(app, reply)["error"]
        logged = capsys.readouterr().err
        assert "Traceback" in logged and "billing" not in logged

    def test_a_route_that_declares_no_answer(self, store, token):
        app = make(store, Feature(Data(None)).group())
        assert opened(app, app.handle(post("/api/v1/notes/n1/later", token, b"")))["data"] is None

    @pytest.mark.parametrize("path", ["/api/v1", "/api/v1/meta", "/api/v1/notes", "/api/v1/no"])
    @pytest.mark.parametrize("method", ["GET", "POST", "PUT"])
    def test_an_unpaired_device_learns_nothing(self, store, feature, path, method):
        app = make(store, feature.group())
        answer = app.handle(request(path, "wrong", method, origin=ORIGIN))
        other = app.handle(request("/elsewhere", None, method))
        assert (answer.status, answer.headers, answer.body) == (401, other.headers, other.body)
        assert b"not trusted yet" in answer.body and feature.calls == []

    def test_another_name_gets_todays_answer(self, store, token):
        app = make(store)
        sent = request("/api/v1/meta", token)
        answer = app.handle(replace(sent, headers={**sent.headers, "host": "evil.example"}))
        assert (answer.status, answer.body) == (421, b"not this server\n")

    def test_an_address_that_only_begins_like_it(self, store, token):
        answer = make(store).handle(request("/api/v10/meta", token))
        assert answer.status == 404 and b"boot" not in answer.body


class TestWhoKnowsWhom:
    @pytest.mark.parametrize("module", [
        "appapi", "appfiles", "exchange", "keepalive", "routes", "contract"])
    def test_none_of_it_imports_the_web_agent(self, module):
        """Asked of a fresh interpreter: here everything is imported already."""
        code = (f"import sys, invariant.oracle.{module}\n"
                "sys.exit('invariant.oracle.web' in sys.modules)")
        assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0


class TestTheCapBeforeTheBodyIsRead:
    def test_each_route_has_its_own(self, store, token, feature):
        app = make(store, feature.group())
        cap = {path: app.body_cap(post(path, token, b"")) for path in (
            "/api/v1/notes", "/api/v1/notes/n1/files", "/api/v1/notes/n1/later", "/api/v1/no")}
        assert list(cap.values()) == [web.MAX_BODY, 1 << 20, 10, web.MAX_BODY]
        assert app.body_cap(request("/api/v1/notes/n1/files", token)) == web.MAX_BODY

    def test_an_unpaired_device_never_gets_a_large_one(self, store, token, feature):
        app = make(store, feature.group())
        for path in ("/api/v1/notes/n1/files", "/api/v1/notes/n1/later", "/api/v1/no"):
            sent = post(path, "wrong", b"")
            assert app.body_cap(sent) == web.MAX_BODY and app.too_large(sent) is None
        elsewhere = post("/api/v1/notes/n1/files", token, b"")
        elsewhere = replace(elsewhere, headers={**elsewhere.headers, "host": "evil.example"})
        assert app.body_cap(elsewhere) == web.MAX_BODY

    def test_todays_routes_keep_theirs(self, store, token):
        app = make(store)
        for path in ("/api/talk", "/api/signing/sign", "/pair", "http://[bad/"):
            sent = post(path, token, b"")
            assert app.body_cap(sent) == web.body_cap(path) and app.too_large(sent) is None

    def test_the_refusal_is_in_the_envelope(self, store, token):
        app = make(store)
        answer = app.too_large(post("/api/v1/no", token, b""))
        assert answer.status == 413 and "too large" in opened(app, answer)["error"]


def _group(name, *routes) -> RouteGroup:
    return RouteGroup(name, tuple(Endpoint(Route(method, path), name) for method, path in routes))


class TestTheRouter:
    @pytest.mark.parametrize("one, other", [
        (("GET", "/lines"), ("GET", "/lines")),
        (("GET", "/lines/<project>"), ("GET", "/lines/<key>")),
        (("GET", "/lines/<project>"), ("GET", "/lines/now")),
        (("GET", "/<a>/now"), ("GET", "/lines/<b>"))])
    def test_two_groups_that_claim_one_address_are_refused(self, one, other):
        with pytest.raises(RouteError, match="claimed by queues and by documents"):
            Router([_group("queues", one), _group("documents", other)])

    def test_so_is_the_hosts_own_or_one_name_twice(self, store):
        with pytest.raises(RouteError, match="claimed by meta and by queues"):
            make(store, _group("queues", ("GET", "/meta")))
        with pytest.raises(RouteError, match="two route groups are called meta"):
            make(store, _group("meta", ("GET", "/other")))

    def test_what_is_not_one_address_is_no_clash(self):
        Router([_group("queues", ("GET", "/lines"), ("GET", "/lines/<project>")),
                _group("settings", ("POST", "/lines"), ("GET", "/lines/<a>/<b>"))])

    def test_in_one_group_the_part_spelled_out_wins(self):
        for routes in ([("GET", "/q/<id>"), ("GET", "/q/open")],
                       [("GET", "/q/open"), ("GET", "/q/<id>")]):
            router = Router([_group("questions", *routes)])
            endpoint, parts = router.find("GET", "/q/open")
            assert (endpoint.route.path, parts) == ("/q/open", {})
            assert router.find("GET", "/q/7")[1] == {"id": "7"}
        with pytest.raises(RouteError):
            Router([_group("questions", ("GET", "/q/<id>"), ("GET", "/q/<other>"))])

    @pytest.mark.parametrize("path, parts", [
        ("a/b", ("a", "b")), ("a%20b", ("a b",)), ("%C3%A9", ("é",)), ("%252F", ("%2F",)),
        ("a%2Fb", None), ("a%5Cb", None), ("..", None), ("%2e", None), ("a//b", None),
        ("a/", None), ("", None), ("%0a", None), ("%7f", None), ("%ff", None)])
    def test_a_part_is_decoded_once_and_safely(self, path, parts):
        assert decoded(path) == parts


class TestCompressed:
    """Only what an endpoint says may be is ever compressed: the length of a
    compressed answer tells of a secret that stands beside text somebody else
    chose (ADR-045 I21)."""

    LONG = Note("a line of a page " * 400, 1)

    def app(self, store, packs: bool) -> WebApp:
        return make(store, RouteGroup("pages", (
            Endpoint(Route("GET", "/pages", answer=Note), Feature(Data(self.LONG)),
                     packs=packs),)))

    def ask(self, app, token, method="GET", accepts="gzip, br"):
        headers = {"host": f"{HOST}:7341", "cookie": f"{COOKIE_NAME}={token}"}
        if accepts:
            headers["accept-encoding"] = accepts
        return app.handle(Request(method, "/api/v1/pages", headers))

    def test_an_endpoint_that_allows_it_is_compressed_and_the_same_inside(self, store, token):
        app = self.app(store, packs=True)
        packed, plain = self.ask(app, token), self.ask(app, token, accepts=None)
        assert packed.header("content-encoding") == "gzip"
        assert len(packed.body) < len(plain.body) / 4
        assert gzip.decompress(packed.body) == plain.body

    def test_both_answers_say_that_they_vary(self, store, token):
        app = self.app(store, packs=True)
        assert self.ask(app, token).header("vary") == "Accept-Encoding"
        assert self.ask(app, token, accepts=None).header("vary") == "Accept-Encoding"

    def test_the_same_answer_gives_the_same_bytes(self, store, token):
        app = self.app(store, packs=True)
        assert self.ask(app, token).body == self.ask(app, token).body

    @pytest.mark.parametrize("accepts", ["gzip;q=0", "gzip; q=0.0", "br", "identity"])
    def test_who_does_not_take_it_does_not_get_it(self, store, token, accepts):
        assert self.ask(self.app(store, packs=True), token,
                        accepts=accepts).header("content-encoding") is None

    def test_an_endpoint_that_says_nothing_is_never_compressed(self, store, token):
        answer = self.ask(self.app(store, packs=False), token)
        assert answer.header("content-encoding") is None
        assert json.loads(answer.body)["data"]["text"] == self.LONG.text

    def test_it_is_off_unless_said(self):
        assert Endpoint(Route("GET", "/pages", answer=Note), Feature()).packs is False

    def test_no_route_with_a_secret_beside_somebodys_words_allows_it(self, store, token):
        answer = make(store).handle(Request("GET", "/api/v1/meta", {
            "host": f"{HOST}:7341", "cookie": f"{COOKIE_NAME}={token}",
            "accept-encoding": "gzip"}))
        assert answer.status == 200 and answer.header("content-encoding") is None
