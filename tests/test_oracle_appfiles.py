"""The new app's built files and how they are served (ADR-045 D1, I4).

The build here is a made-up one, a page or two in a temporary folder: what is
served is what its ``build.json`` lists, and nothing beside it, however the
address is written.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from invariant.oracle import appfiles, web
from invariant.oracle.appfiles import NOTHING, AppFiles, AppFilesError, shipped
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
        "format": 1, "digest": "ab" * 32, "base": "/app", "plugins": ["oracle-queues", "oracle-documents"],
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


def get(app, path, token=None, method="GET", host=f"{HOST}:7341"):
    headers = {"Host": host}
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
        {"format": 2}, {"base": "/"}, {"digest": ""}, {"digest": 7}, {"plugins": ["a\r\nb"]},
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
        assert said == ["the new app was never built here, so it is not served"]

    def test_the_build(self, folder):
        assert shipped(folder, say=pytest.fail).digest == "ab" * 32

    def test_one_that_cannot_be_read_is_said_and_not_served(self, folder, capsys):
        (folder / "build.json").write_text("<<<<<<< ours\n{}")
        assert shipped(folder) is None
        assert "not served until it is built again" in capsys.readouterr().err

    def test_it_is_looked_for_in_the_package(self):
        assert appfiles.FOLDER.parent.name == "data"
        assert appfiles.FOLDER.parent.parent == Path(appfiles.__file__).parents[1]


class TestServingIt:
    @pytest.fixture
    def app(self, store, folder):
        return app_over(store, AppFiles.read(folder))

    def test_a_page(self, app, token):
        answer = get(app, "/app/", token)
        assert (answer.status, answer.body) == (200, b"<p>queues</p>")
        assert dict(answer.headers) == {
            "Content-Type": "text/html; charset=utf-8", "Content-Security-Policy": POLICY,
            "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin", "X-Frame-Options": "DENY"}

    @pytest.mark.parametrize("path", ["/app/documents/", "/app/documents",
                                      "/app/documents/?project=billing&page=a%2Fb"])
    def test_another_page_by_its_address(self, app, token, path):
        answer = get(app, path, token)
        assert (answer.status, answer.body) == (200, b"<p>documents</p>")
        assert answer.header("Content-Security-Policy") == DOCUMENTS_POLICY

    def test_a_file_named_by_its_content_is_kept(self, app, token):
        answer = get(app, "/app/_next/static/chunks/%5B%5B...screen%5D%5D-1a2b.js", token)
        assert (answer.status, answer.body) == (200, b"go()")
        assert answer.header("Cache-Control") == "private, max-age=31536000, immutable"
        assert answer.header("Content-Type") == "text/javascript; charset=utf-8"
        assert answer.header("X-Content-Type-Options") == "nosniff"
        assert [k for k, _ in answer.headers].count("Cache-Control") == 1

    def test_another_file_is_not(self, app, token):
        answer = get(app, "/app/index.txt", token)
        assert answer.status == 200 and answer.header("Cache-Control") == "no-store"
        assert answer.header("Content-Security-Policy") == NOTHING

    def test_without_the_slash_it_leads_to_the_app(self, app, token):
        answer = get(app, "/app", token)
        assert (answer.status, answer.header("Location")) == (307, "/app/")
        assert answer.header("Cache-Control") == "no-store"
        assert get(app, "/app?a=1", token).header("Location") == "/app/?a=1"

    @pytest.mark.parametrize("path", [
        "/app/../secret", "/app/%2e%2e/secret", "/app/%2E%2E%2Fsecret", "/app/..%2fsecret",
        "/app/documents%2Findex.html", "/app/documents%5Cindex.html", "/app/index.html%00",
        "/app/index.html\x00.js", "/app/%252e%252e/secret", "/app//index.html",
        "/app/./index.html", "/app/index.html/", "/app/%ff", "/app/build.json", "/app/gone",
        "/app/documents//", "/app/_next/", "/app/_next/static"])
    def test_what_the_build_does_not_list_is_not_there(self, app, token, folder, path):
        (folder.parent / "secret").write_text("secret")
        answer = get(app, path, token)
        assert (answer.status, answer.body) == (404, b"<p>nothing here</p>")
        assert answer.header("Content-Security-Policy") == NOTHING

    def test_the_not_found_page_has_its_own_policy_if_it_is_a_page(self, store, token, tmp_path):
        pages = {**record()["pages"], "404": {"file": "404.html", "policy": "img-src 'self'"}}
        app = app_over(store, AppFiles.read(build(tmp_path / "b", record(pages=pages))))
        answer = get(app, "/app/gone", token)
        assert (answer.status, answer.header("Content-Security-Policy")) == (404,
                                                                             "img-src 'self'")

    def test_a_build_without_one_answers_in_plain_words(self, store, token, tmp_path):
        files = record()["files"]
        del files["404.html"]
        app = app_over(store, AppFiles.read(build(tmp_path / "b", record(files=files))))
        answer = get(app, "/app/<b>gone", token)
        assert answer.status == 404 and b"There is no such page." in answer.body
        assert b"gone" not in answer.body

    def test_head_and_what_is_no_read(self, app, token):
        assert get(app, "/app/", token, method="HEAD").status == 200
        refused = get(app, "/app/", token, method="POST")
        assert refused.status == 405 and refused.header("Allow") == "GET"

    @pytest.mark.parametrize("path", ["/app", "/app/", "/app/gone", f"/app/{SCRIPT}"])
    def test_an_unpaired_device_learns_nothing(self, app, path):
        answers = [get(app, path), get(app, path, token="wrong"), get(app, "/elsewhere")]
        assert {(a.status, a.body) for a in answers} == {(401, answers[0].body)}
        assert b"not trusted yet" in answers[0].body

    def test_another_host_gets_nothing(self, app, token):
        assert get(app, "/app/", token, host="evil.example").status == 421

    def test_an_address_that_only_begins_like_it_is_not_the_apps(self, app, token):
        assert b"nothing here" not in get(app, "/application", token).body

    def test_without_a_build_it_is_not_there(self, store, token):
        for path in ("/app", "/app/"):
            answer = get(app_over(store, None), path, token)
            assert answer.status == 404 and b"not found" in answer.body

    def test_todays_page_leads_to_it_and_is_else_the_same(self, store, token, app):
        with_it, without = get(app, "/", token), get(app_over(store, None), "/", token)
        link = b'<a id="newapp" class="iconbtn" href="/app/">New app</a>'
        assert (with_it.status, with_it.headers) == (200, without.headers)
        assert link in with_it.body and with_it.body.replace(link, b"") == without.body
        assert web.webpage.page("N0NCE", web.panel.WORDS).encode() == without.body
