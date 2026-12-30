"""The app's built files and how they are served, at the front (ADR-045 D1, I4, I27C).

The build here is a made-up one, a page or two in a temporary folder: what is
served is what its ``build.json`` lists, and nothing beside it, however the
address is written.
"""

from __future__ import annotations

import gzip
import json
import os
import random
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from pathlib import Path

import pytest

from invariant.oracle import appfiles, web
from invariant.oracle.appfiles import FOLDER, NOTHING, AppFiles, AppFilesError, shipped
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.web import Request, WebApp

HOST = "100.101.102.103"
POLICY = "default-src 'none'; script-src 'self' 'sha256-AAAA'"
DOCUMENTS_POLICY = "default-src 'none'; script-src 'self' 'sha256-BBBB'"
SCRIPT = "_next/static/chunks/[[...screen]]-1a2b.js"

FILES = {
    "index.html": ("text/html; charset=utf-8", False, b"<p>queues</p>"),
    "documents/index.html": ("text/html; charset=utf-8", True, b"<p>documents</p>"),
    "404.html": ("text/html; charset=utf-8", False, b"<p>nothing here</p>"),
    "index.txt": ("text/plain; charset=utf-8", False, b"1:data"),
    SCRIPT: ("text/javascript; charset=utf-8", True, b"go()"),
}


def record(**changes) -> dict:
    return {
        "format": 2, "digest": "ab" * 32, "base": "", "plugins": ["oracle-queues", "oracle-documents"],
        "pages": {"": {"file": "index.html", "policy": POLICY},
                  "documents": {"file": "documents/index.html", "policy": DOCUMENTS_POLICY}},
        "files": {name: {"type": kind, "keep": keep}
                  for name, (kind, keep, _) in FILES.items()},
        **changes,
    }


def build(folder: Path, document: dict | None = None) -> Path:
    for name, (_, _, body) in FILES.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    (folder / "build.json").write_text(json.dumps(document or record()))
    return folder


@pytest.fixture
def folder(tmp_path):
    return build(tmp_path / "oracle_app")


@pytest.fixture
def store(tmp_path):
    return DeviceStore(tmp_path / "home")


@pytest.fixture
def token(store):
    return store.redeem(store.issue("phone", ttl=300).code)[1]


def app_over(store, files, **kwargs) -> WebApp:
    def load():
        raise AssertionError("the new app's files read no project")

    return WebApp(store, load, [HOST], nonce=lambda: "N0NCE", app=files, **kwargs)


def get(app, path, token=None, method="GET", host=f"{HOST}:7341", accepts=None):
    headers = {"Host": host}
    if accepts is not None:
        headers["accept-encoding"] = accepts
    if token:
        headers["Cookie"] = f"{COOKIE_NAME}={token}"
    return app.handle(Request(method, path, headers))


class TestReadingTheBuild:
    def test_what_it_holds(self, folder):
        files = AppFiles.read(folder)
        assert files.digest == "ab" * 32
        assert files.plugins == ("oracle-queues", "oracle-documents")
        assert files.at("").body == b"<p>queues</p>" and files.at("").policy == POLICY
        assert files.at("index.txt").policy == NOTHING
        assert files.at(SCRIPT).keep is True
        assert files.missing.body == b"<p>nothing here</p>"

    def test_a_page_has_its_policy_and_is_never_kept_whatever_its_address(self, folder):
        files = AppFiles.read(folder)
        for path in ("documents", "documents/", "documents/index.html"):
            found = files.at(path)
            assert (found.policy, found.keep) == (DOCUMENTS_POLICY, False)

    def test_it_is_read_once(self, folder):
        files = AppFiles.read(folder)
        for path in folder.rglob("*"):
            if path.is_file():
                path.unlink()
        assert files.at("documents").body == b"<p>documents</p>"

    @pytest.mark.parametrize("change", [
        {"format": 1}, {"format": 1, "base": "/app"}, {"base": "/app"}, {"base": "/"},
        {"format": 3}, {"digest": ""}, {"digest": 7}, {"plugins": ["a\r\nb"]},
        {"pages": {"": {"file": "gone.html", "policy": POLICY}}},
        {"pages": {"": {"file": "index.html", "policy": "a\r\nSet-Cookie: b"}}},
        {"pages": {"../x": {"file": "index.html", "policy": POLICY}}},
        {"pages": {"": {"file": "index.html"}}}, {"pages": []},
        {"files": {"gone.js": {"type": "text/javascript", "keep": True}}, "pages": {}},
        {"files": {"../secret": {"type": "text/plain", "keep": False}}, "pages": {}},
        {"files": {"/etc/hosts": {"type": "text/plain", "keep": False}}, "pages": {}},
        {"files": {"%2e%2e/secret": {"type": "text/plain", "keep": False}}, "pages": {}},
        {"files": {"index.txt": {"type": "text/plain\r\nX: y", "keep": False}}, "pages": {}},
    ])
    def test_a_build_that_is_not_whole_is_refused(self, tmp_path, change):
        (tmp_path / "secret").write_text("secret")
        with pytest.raises(AppFilesError, match="cannot be read"):
            AppFiles.read(build(tmp_path / "oracle_app", record(**change)))

    @pytest.mark.parametrize("linked", ["index.txt", "_next"])
    def test_a_link_out_of_the_folder_is_refused(self, tmp_path, folder, linked):
        outside = tmp_path / "outside"
        if linked == "_next":
            (folder / linked).rename(outside)
        else:
            outside.write_text("secret")
            (folder / linked).unlink()
        os.symlink(outside, folder / linked)
        with pytest.raises(AppFilesError, match="leads somewhere else"):
            AppFiles.read(folder)


class TestWhatIsShipped:
    def test_none_where_there_is_no_build(self, tmp_path):
        said = []
        assert shipped(tmp_path, say=said.append) is None
        assert said == ["the app was never built here, so the old page stands in its place"]

    def test_the_build(self, folder):
        assert shipped(folder, say=pytest.fail).digest == "ab" * 32

    def test_one_that_cannot_be_read_is_said_and_not_served(self, folder, capsys):
        (folder / "build.json").write_text("<<<<<<< ours\n{}")
        assert shipped(folder) is None
        assert ("the old page stands in its place until the app is built again"
                in capsys.readouterr().err)

    def test_one_built_for_the_address_the_app_had_is_refused_whole(self, tmp_path):
        said = []
        assert shipped(build(tmp_path / "b", record(format=1, base="/app")), say=said.append) is None
        (line,) = said
        assert "format 1 at '/app'" in line and "the old page stands in its place" in line

    def test_it_is_looked_for_in_the_package(self):
        assert appfiles.FOLDER.parent.name == "data"
        assert appfiles.FOLDER.parent.parent == Path(appfiles.__file__).parents[1]


class TestServingIt:
    @pytest.fixture
    def app(self, store, folder):
        return app_over(store, AppFiles.read(folder))

    def test_a_page(self, app, token):
        answer = get(app, "/", token)
        assert (answer.status, answer.body) == (200, b"<p>queues</p>")
        assert dict(answer.headers) == {
            "Content-Type": "text/html; charset=utf-8", "Content-Security-Policy": POLICY,
            "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin", "X-Frame-Options": "DENY"}

    @pytest.mark.parametrize("path", ["/documents/", "/documents",
                                      "/documents/?project=billing&page=a%2Fb"])
    def test_another_page_by_its_address(self, app, token, path):
        answer = get(app, path, token)
        assert (answer.status, answer.body) == (200, b"<p>documents</p>")
        assert answer.header("Content-Security-Policy") == DOCUMENTS_POLICY

    def test_a_file_named_by_its_content_is_kept(self, app, token):
        answer = get(app, "/_next/static/chunks/%5B%5B...screen%5D%5D-1a2b.js", token)
        assert (answer.status, answer.body) == (200, b"go()")
        assert answer.header("Cache-Control") == "private, max-age=31536000, immutable"
        assert answer.header("Content-Type") == "text/javascript; charset=utf-8"
        assert answer.header("X-Content-Type-Options") == "nosniff"
        assert [k for k, _ in answer.headers].count("Cache-Control") == 1

    def test_another_file_is_not(self, app, token):
        answer = get(app, "/index.txt", token)
        assert answer.status == 200 and answer.header("Cache-Control") == "no-store"
        assert answer.header("Content-Security-Policy") == NOTHING

    def test_the_address_it_had_leads_to_the_one_it_has(self, app, token):
        for path, to in (("/app", "/"), ("/app/", "/"), ("/app?a=1", "/?a=1"),
                         ("/app/documents/?page=a%2Fb", "/documents/?page=a%2Fb"),
                         (f"/app/{SCRIPT}", f"/{SCRIPT}")):
            answer = get(app, path, token)
            assert (answer.status, answer.header("Location"), answer.body) == (307, to, b"")
            assert answer.header("Cache-Control") == "no-store"

    @pytest.mark.parametrize("path", [
        "/../secret", "/%2e%2e/secret", "/%2E%2E%2Fsecret", "/..%2fsecret",
        "/documents%2Findex.html", "/documents%5Cindex.html", "/index.html%00",
        "/index.html\x00.js", "/%252e%252e/secret", "//index.html",
        "/./index.html", "/index.html/", "/%ff", "/build.json", "/gone",
        "/documents//", "/_next/", "/_next/static"])
    def test_what_the_build_does_not_list_is_not_there(self, app, token, folder, path):
        (folder.parent / "secret").write_text("secret")
        answer = get(app, path, token)
        assert (answer.status, answer.body) == (404, b"<p>nothing here</p>")
        assert answer.header("Content-Security-Policy") == NOTHING

    def test_the_not_found_page_has_its_own_policy_if_it_is_a_page(self, store, token, tmp_path):
        pages = {**record()["pages"], "404": {"file": "404.html", "policy": "img-src 'self'"}}
        app = app_over(store, AppFiles.read(build(tmp_path / "b", record(pages=pages))))
        answer = get(app, "/gone", token)
        assert (answer.status, answer.header("Content-Security-Policy")) == (404,
                                                                             "img-src 'self'")

    def test_a_build_without_one_answers_in_plain_words(self, store, token, tmp_path):
        files = record()["files"]
        del files["404.html"]
        app = app_over(store, AppFiles.read(build(tmp_path / "b", record(files=files))))
        answer = get(app, "/<b>gone", token)
        assert answer.status == 404 and b"There is no such page." in answer.body
        assert b"gone" not in answer.body

    def test_head_and_what_is_no_read(self, app, token):
        assert get(app, "/", token, method="HEAD").status == 200
        refused = get(app, "/", token, method="POST")
        assert refused.status == 405 and refused.header("Allow") == "GET"

    @pytest.mark.parametrize("path", ["/", "/gone", f"/{SCRIPT}", "/app", "/app/gone", "/old",
                                      "/?open=detail&key=x"])
    def test_an_unpaired_device_learns_nothing(self, app, path):
        answers = [get(app, path), get(app, path, token="wrong"), get(app, "/elsewhere")]
        assert {(a.status, a.body) for a in answers} == {(401, answers[0].body)}
        assert b"not trusted yet" in answers[0].body

    def test_another_host_gets_nothing(self, app, token):
        assert get(app, "/", token, host="evil.example").status == 421

    @pytest.mark.parametrize("path", ["/application", "/apple/", "/apix", "/older"])
    def test_an_address_that_only_begins_like_another_is_none(self, app, token, path):
        answer = get(app, path, token)
        assert (answer.status, answer.body) == (404, b"<p>nothing here</p>")

    def test_the_old_page_has_its_own_address_beside_it(self, app, token):
        for path in ("/old", "/old/", "/old?open=detail&key=x"):
            answer = get(app, path, token)
            assert answer.status == 200 and b'<main id="screen">' in answer.body, path

    def test_nothing_a_build_holds_takes_an_address_of_the_servers_own(self, store, token, tmp_path):
        """The build stops over such a name; one that has it all the same changes nothing."""
        taken = ("api/index.html", "api/state", "api/gone", "old/index.html", "app/index.html",
                 "pair", "sw.js", "manifest.webmanifest", "icon-192.png")
        folder = tmp_path / "b"
        files = {**record()["files"], **{name: {"type": "text/html", "keep": False} for name in taken}}
        pages = {**record()["pages"], **{name: {"file": f"{name}/index.html", "policy": POLICY}
                                         for name in ("api", "old", "app")}}
        for name in taken:
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(b"<p>taken</p>")
        app = app_over(store, AppFiles.read(build(folder, record(files=files, pages=pages))))
        for path in ("/api", "/api/", "/api/gone", "/api/gone/", "/old", "/old/", "/app", "/app/",
                     "/pair", "/manifest.webmanifest", "/icon-192.png"):
            answer = get(app, path, token)
            assert b"taken" not in answer.body, path
        assert [get(app, path, token).status for path in ("/api", "/api/", "/api/gone")] == [404] * 3
        assert b"There is no such page." in get(app, "/api/gone", token).body

    def test_what_is_no_address_is_no_page(self, app, token):
        for path in ("//documents", "", "?a=1"):
            assert get(app, path, token).status == 404, path


#: What is worth compressing and what is not. The noise stands for a photograph or a typeface, which are
#: compressed already; ``half`` is a file of noise of which gzip takes a little, less than a tenth.
NOISE = random.Random(6).randbytes(20_000)
WEIGHED = {
    "long.js": ("text/javascript; charset=utf-8", True, b"go(now); " * 1000),
    "plain.txt": ("text/plain; charset=utf-8", False, b"1:data " * 400),
    "drawing.svg": ("image/svg+xml", True, b'<path d="M0 0"/>' * 400),
    "noise.woff2": ("font/woff2", True, NOISE),
    "half.png": ("image/png", True, NOISE + b" " * 1500),
    "short.js": ("text/javascript; charset=utf-8", True, b"go() " * 279),
    "one-packet.js": ("text/javascript; charset=utf-8", True, b"go() " * 280),
}
SHORTER = {"long.js", "plain.txt", "drawing.svg", "one-packet.js"}
LONG_PAGE, LONG_MISSING = b"<p>queues</p>" * 500, b"<p>nothing here</p>" * 500


class TestCompressed:
    """A file of the build is the same for everybody and holds no secret, so it goes out compressed
    to whoever takes that (DEC_ADR_050_I6)."""

    @pytest.fixture
    def files(self, tmp_path):
        folder = tmp_path / "b"
        listed = {**record()["files"], **{name: {"type": kind, "keep": keep}
                                          for name, (kind, keep, _) in WEIGHED.items()}}
        build(folder, record(files=listed))
        for name, body in (("index.html", LONG_PAGE), ("404.html", LONG_MISSING),
                           *((name, body) for name, (_, _, body) in WEIGHED.items())):
            (folder / name).write_bytes(body)
        return AppFiles.read(folder)

    @pytest.fixture
    def app(self, store, files):
        return app_over(store, files)

    @pytest.mark.parametrize("name", WEIGHED)
    def test_what_becomes_a_tenth_shorter_is_and_the_rest_goes_out_as_it_is(self, app, token, name):
        kind, _, body = WEIGHED[name]
        answer = get(app, f"/{name}", token, accepts="gzip, deflate, br")
        assert (answer.status, answer.header("Content-Type")) == (200, kind)
        if name in SHORTER:
            assert answer.header("Content-Encoding") == "gzip"
            assert len(answer.body) <= 0.9 * len(body) and gzip.decompress(answer.body) == body
        else:
            assert answer.body == body
            assert answer.header("Content-Encoding") is None and answer.header("Vary") is None

    @pytest.mark.parametrize("path, status, body", [
        ("/", 200, LONG_PAGE), ("/gone", 404, LONG_MISSING), ("/long.js", 200, WEIGHED["long.js"][2])],
        ids=["page", "missing", "script"])
    @pytest.mark.parametrize("accepts", [None, "", "br, zstd", "identity", "gzip;q=0", "gzipped"])
    def test_who_does_not_take_it_gets_the_plain_bytes(self, app, token, path, status, body, accepts):
        for _ in range(2):                                     # after one who takes it, too
            answer = get(app, path, token, accepts=accepts)
            assert (answer.status, answer.body, answer.header("Content-Encoding")) == (status, body, None)
            assert gzip.decompress(get(app, path, token, accepts="gzip").body) == body

    @pytest.mark.parametrize("path", ["/", "/gone", "/long.js", "/plain.txt"])
    def test_nothing_else_about_a_file_changes_and_both_say_that_there_are_two(self, app, token, path):
        packed, plain = get(app, path, token, accepts="gzip"), get(app, path, token)
        assert plain.header("Vary") == packed.header("Vary") == "Accept-Encoding"
        assert packed.headers == [*plain.headers, ("Content-Encoding", "gzip")]
        assert [k for k, _ in plain.headers].count("Vary") == 1

    def test_a_kept_file_is_kept_in_both_forms(self, app, token):
        for accepts in (None, "gzip"):
            answer = get(app, "/long.js", token, accepts=accepts)
            assert answer.header("Cache-Control") == "private, max-age=31536000, immutable"

    @pytest.mark.parametrize("accepts", [None, "gzip"])
    def test_head_has_the_length_of_get(self, app, token, accepts):
        head = get(app, "/long.js", token, method="HEAD", accepts=accepts)
        answer = get(app, "/long.js", token, accepts=accepts)
        assert (head.status, head.headers, len(head.body)) == (200, answer.headers, len(answer.body))

    def test_it_is_made_once_and_only_when_it_is_asked_for(self, app, files, token, monkeypatch):
        made, gzipped = [], appfiles.gzipped
        monkeypatch.setattr(appfiles, "gzipped", lambda body: made.append(body) or gzipped(body))
        first = get(app, "/long.js", token, accepts="gzip").body
        assert get(app, "/long.js", token, accepts="gzip").body is first is files.at("long.js").packed
        get(app, "/noise.woff2", token, accepts="gzip"), get(app, "/noise.woff2", token, accepts="gzip")
        assert made == [WEIGHED["long.js"][2], NOISE]

    def test_nobody_waits_for_another_who_asks_first(self, files, monkeypatch):
        """Two for one file and one for another, all inside at once: each goes on only when the three are there."""
        there, gzipped = threading.Barrier(3, timeout=30), appfiles.gzipped
        monkeypatch.setattr(appfiles, "gzipped", lambda body: there.wait() >= 0 and gzipped(body))
        script, drawing = files.at("long.js"), files.at("drawing.svg")
        with ThreadPoolExecutor(3) as askers:
            one, two, other = askers.map(lambda file: file.packed, (script, script, drawing))
        assert one is two is script.packed and gzip.decompress(one) == script.body
        assert gzip.decompress(other) == drawing.body

    def test_the_shorter_form_is_not_kept_by_what_has_one_lock_for_all_files(self):
        """Up to Python 3.11 ``cached_property`` has, so the test above fails with it there. This one says so on every Python."""
        assert not isinstance(vars(appfiles.AppFile)["packed"], cached_property)

    def test_a_short_file_is_not_even_tried(self, app, token, monkeypatch):
        monkeypatch.setattr(appfiles, "gzipped", lambda body: pytest.fail("it is one packet anyway"))
        assert get(app, "/short.js", token, accepts="gzip").body == WEIGHED["short.js"][2]

    def test_who_is_not_paired_learns_no_more_than_before(self, app):
        for path in ("/", "/long.js"):
            answer = get(app, path, accepts="gzip")
            assert (answer.status, answer.header("Content-Encoding"), answer.header("Vary")) == (401, None, None)

    def test_the_old_page_has_a_code_of_its_own_and_is_never_compressed(self, app, token):
        answer = get(app, "/old", token, accepts="gzip")
        assert b"N0NCE" in answer.body and answer.header("Content-Encoding") is None

    def test_every_file_of_the_app_as_built_is_the_same_for_everybody(self, store, token):
        """What lets it be compressed: nothing of the Mac's, of the device's or of this answer's is in it."""
        app, other = app_over(store, AppFiles.read(FOLDER)), store.redeem(store.issue("pad", ttl=300).code)[1]
        for name in json.loads((FOLDER / "build.json").read_text())["files"]:
            lies = (FOLDER / name).read_bytes()
            for device in (token, other):
                answer = get(app, f"/{name}", device, accepts="gzip")
                body = gzip.decompress(answer.body) if answer.header("Content-Encoding") else answer.body
                assert (answer.status, body) == (200, lies), name
                assert answer.header("Set-Cookie") is None


class TestWithoutABuild:
    @pytest.fixture
    def app(self, store):
        return app_over(store, None)

    def test_the_old_page_stands_at_the_front_without_a_button_to_what_is_not_there(self, app, token):
        front = get(app, "/", token)
        assert front.status == 200 and b'id="newapp"' not in front.body
        assert front.body == web.webpage.page("N0NCE", web.panel.WORDS).encode()
        for path in ("/old", "/old/"):
            other = get(app, path, token)
            assert (other.status, other.headers, other.body) == (200, front.headers, front.body)

    def test_the_apps_other_addresses_are_not_there(self, app, token):
        for path in ("/task/", "/documents/", "/index.html", "/index.txt", f"/{SCRIPT}"):
            answer = get(app, path, token)
            assert answer.status == 404 and b"not found" in answer.body, path

    def test_the_address_the_app_had_still_leads_to_something_that_works(self, app, token):
        answer = get(app, "/app/", token)
        assert (answer.status, answer.header("Location")) == (307, "/")
        assert get(app, "/?open=detail&key=x", token).header("Location") == "/old?open=detail&key=x"


def test_the_old_page_leads_to_the_app_and_is_else_the_same(store, token, folder):
    with_it = get(app_over(store, AppFiles.read(folder)), "/old", token)
    without = get(app_over(store, None), "/old", token)
    link = b'<a id="newapp" class="iconbtn" href="/">New app</a>'
    assert (with_it.status, with_it.headers) == (200, without.headers)
    assert link in with_it.body and with_it.body.replace(link, b"") == without.body
