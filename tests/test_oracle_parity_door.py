"""The items of the parity list that stand at the door (ADR-045 I27): who is trusted, the
home-screen app, how old what is shown is, the alerts, and the audit. And where the app and
the old page stand (DEC_ADR_045_I27C): every address, before and after a device is trusted.

``oracle web`` runs as a person starts it, over a registered project and a certificate of the
test's own; nothing is bound, sent or opened. What today's page did is asked over its own
addresses beside the app's, so each item shows that nothing got lost between the two.
"""

from __future__ import annotations

import ast
import importlib
import json
import os
import re
import time
from functools import reduce
from pathlib import Path
from urllib.parse import urlencode

import pytest
from opening_page import BILLING
from opening_page import Page as OpeningPage
from oracle_parity import collected
from settings_page import a_signer
from test_oracle_attention import hook
from test_oracle_composition import billing  # noqa: F401
from test_oracle_conversations import (  # noqa: F401 - make is a fixture
    CASES,
    OF,
    _cancelled,
    _dropped,
    _through,
    make,
)
from test_oracle_host_processes import LIVE, OTHER_LIVE, Rec, RecordProbe, alive_pids
from test_oracle_phonerules import entry as a_permission
from test_oracle_push import APPLE, GOOGLE, Browser, Post
from test_oracle_scan import (  # noqa: F401 - machine_world is a fixture
    HOUR,
    THE_HOST_PID,
    FakeProbe,
    iso,
    machine_world,
    make_project,
    put_attention,
    put_session,
    tree_fingerprint,
)
from test_oracle_talk import HUE, Asked
from test_oracle_web import TLS_FIXTURES, TS4, TS_NAME, _der, _served, _tls_get
from test_oracle_web_actions import World as ActionWorld
from test_oracle_web_actions import _browser_origin, _doc, _leftover
from test_oracle_web_push import ENGINE, _worker, needs_crypto
from web_seams import builds_seam, speech_seam  # noqa: F401
from webauthn_fake import Authenticator, b64url

from invariant import __version__
from invariant.cli import main as cli
from invariant.core import home as user_home
from invariant.core.signing import Confirmation, unb64url
from invariant.core.signingstore import signing_home
from invariant.oracle import (
    actionroutes,
    appfiles,
    frontdoor,
    hostcards,
    push,
    questionstep,
    slots,
    talk,
    watcher,
)
from invariant.oracle.appaddress import FRONT
from invariant.oracle.chainstep import ChainStep
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.home import oracle_home
from invariant.oracle.scan import ScanCache
from invariant.oracle.tls import Issued
from invariant.oracle.watcher import SNAPSHOT_FILE, STALE_INTERVALS
from invariant.oracle.web import LOOPBACK, Request, WebApp, WebServer
from invariant.oracle.webactions import AUDIT_FILE

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X)"


class Oracle:
    """The web agent as it was last started, asked by a browser with or without a token."""

    def __init__(self, oracle_web, app=None) -> None:
        self.web = oracle_web
        self.app = app if app is not None else self.starts()
        self.token: str | None = None

    def starts(self) -> WebApp:
        """``oracle web``, once more."""
        self.web.addresses = [TS4]
        assert cli.main(["oracle", "web"]) == 0
        self.app = self.web.servers[-1].app
        return self.app

    @property
    def origin(self) -> str:
        return (f"{self.app.scheme}://"
                f"{TS_NAME if self.app.served is not None else TS4}:7341")

    def ask(self, method, path, body=None, *, token=None, kind="application/json", **more):
        headers = {"host": self.origin.partition("//")[2], "origin": self.origin,
                   "content-type": kind, "user-agent": IPHONE, **more}
        token = token or self.token
        if token:
            headers["cookie"] = f"{COOKIE_NAME}={token}"
        sent = body if isinstance(body, bytes) else (
            b"" if body is None else json.dumps(body).encode())
        return self.app.handle(Request(method, path, headers, sent))

    def old(self, method, path, body=None):
        """One of today's own addresses, which has to take it."""
        answer = self.ask(method, path, body)
        assert answer.status in (200, 202), answer.body
        return json.loads(answer.body)

    def new(self, method, path, body=None, **query):
        """One of the app's addresses, which has to take it."""
        asked = f"?{urlencode(query)}" if query else ""
        answer = self.ask(method, f"/api/v1{path}{asked}", body)
        assert answer.status == 200, answer.body
        return json.loads(answer.body)["data"]

    def pairs(self, code):
        """The form of the page is sent with ``code``."""
        return self.ask("POST", "/pair", urlencode({"code": code}).encode(),
                        kind="application/x-www-form-urlencoded")

    def trusts(self) -> str:
        """A device is trusted by a code, and this one goes on as it."""
        self.token = None
        answer = self.pairs(self.app.devices.issue().code)
        assert answer.status == 303, answer.body
        self.token = answer.header("set-cookie").split(";")[0].partition("=")[2]
        return self.token

    def cards(self) -> dict[str, dict]:
        return {card["key"]: card for card in self.new("GET", "/lines")["waits"]}

    def audit(self) -> list[dict]:
        path = oracle_home() / AUDIT_FILE
        return ([json.loads(line) for line in path.read_text("utf-8").splitlines()]
                if path.exists() else [])


@pytest.fixture
def secure(billing, oracle_web, oracle_certificates):  # noqa: F811
    """Over HTTPS, and this device is trusted."""
    oracle_certificates.issued = Issued(TS_NAME, (TLS_FIXTURES / "a.crt").read_text(),
                                        (TLS_FIXTURES / "a.key").read_text())
    oracle = Oracle(oracle_web)
    oracle.trusts()
    return oracle


@pytest.fixture
def plain(billing, oracle_web):  # noqa: F811
    """Without a certificate, and nobody is trusted yet."""
    return Oracle(oracle_web)


def says(answer) -> str:
    """The sentence over the field of a page that refused a code."""
    found = re.search(r'<p class="refused">([^<]*)</p>', answer.body.decode())
    return found[1] if found else ""


# -- every address -------------------------------------------------------------------------------

#: What each address answers a trusted device that only looks: its status and its kind.
ANSWERS = {
    "/": (200, "text/html"), "/old": (200, "text/html"), "/pair": (200, "text/html"), "/api/state": (200, "application/json"),
    "/manifest.webmanifest": (200, "application/manifest+json"),
    "/icon-180.png": (200, "image/png"), "/icon-192.png": (200, "image/png"),
    "/icon-512.png": (200, "image/png"), "/sw.js": (200, "text/javascript"),
    "/api/rules": (200, "application/json"), "/api/signing/register": (200, "application/json"),
    # Asked without the row, the project or the number each needs.
    **dict.fromkeys(("/api/confirm", "/api/start/confirm", "/api/session", "/api/talk/confirm",
                     "/api/review"), (400, "application/json")),
    "/api/job": (404, "application/json"),
    # What only a yes is sent to.
    **dict.fromkeys(("/api/act", "/api/start", "/api/talk", "/api/talk/cancel",
                     "/api/rules/remove", "/api/push/subscribe", "/api/push/unsubscribe",
                     "/api/signing/sign", "/api/signing/approve", "/api/signing/decline"),
                    (405, "application/json")),
}


@needs_crypto
def test_every_address_answers_as_it_did(secure):
    """A look at each of today's addresses, by a trusted device and by one that is not."""
    page = frontdoor.not_trusted("n")
    for path in {*collected()["path"], frontdoor.MANIFEST_PATH, *frontdoor.ICONS}:
        answer = secure.ask("GET", path)
        kind = answer.header("content-type").partition(";")[0]
        assert (answer.status, kind) == ANSWERS[path], path
        other = secure.ask("GET", path, token="nobody's")
        assert other.status == (200 if path == "/pair" else 401), path
        assert re.sub(r'nonce="[^"]*"', 'nonce="n"', other.body.decode()) == page, path
    assert set(ANSWERS) == {*collected()["path"], frontdoor.MANIFEST_PATH, *frontdoor.ICONS}


#: What a page is known by: the app has a policy of the build's, the old page its own number.
def _is_the_old_page(answer) -> bool:
    return (b'<main id="screen">' in answer.body
            and "script-src 'nonce-" in answer.header("content-security-policy"))


#: Every address a home screen, a tab, a kept notice or a link may hold, and where it leads.
MOVED = {
    "/app": "/", "/app/": "/", "/app/?stop=a": "/?stop=a", "/app/task/?key=a%2Fb": "/task/?key=a%2Fb",
    "/app/question/?id=x&speak=1": "/question/?id=x&speak=1", "/app//elsewhere.example": "/elsewhere.example",
    "/?open=detail&key=K%7Cx": "/old?open=detail&key=K%7Cx", "/?open=reviews": "/old?open=reviews"}
STAND = ("/", "/?stop=a", "/task/?key=x", "/old", "/old/", "/old?open=detail&key=x")


@pytest.mark.parametrize("path", [*MOVED, *STAND])
def test_where_each_page_stands_before_and_after_a_device_is_trusted(secure, path):
    refused = secure.ask("GET", path, token="nobody's")
    assert refused.status == 401 and refused.header("location") is None
    assert b"This device is not trusted yet" in refused.body
    answer = secure.ask("GET", path)
    if path in MOVED:
        assert (answer.status, answer.header("location"), answer.body) == (307, MOVED[path], b"")
        assert answer.header("cache-control") == "no-store"
    else:
        assert answer.status == 200 and _is_the_old_page(answer) is path.startswith("/old")
    # Neither page takes anything, wherever it stands or stood.
    sent = secure.ask("POST", path, {})
    assert (sent.status, sent.header("allow")) == (405, "GET")
    assert secure.ask("HEAD", path).status == answer.status


def test_an_address_below_the_old_pages_own_that_is_none_is_no_page_of_the_app(secure):
    for path in ("/api/x", "/api/x/", "/api", "/api/v2/meta"):
        answer = secure.ask("GET", path)
        assert answer.status == 404, path
        assert re.sub("nonce-[^']*", "nonce-n", answer.header(
            "content-security-policy")) == frontdoor.policy("n"), path
    assert json.loads(secure.ask("GET", "/api/v1/x").body)["error"]


def test_a_device_stays_trusted_and_the_icon_opens_the_app_across_the_swap(plain):
    """What a phone holds from before: a cookie for every path, and a home-screen app that
    begins at the front and has every address within it."""
    cookie = plain.pairs(plain.app.devices.issue().code).header("set-cookie")
    assert "; Path=/;" in cookie
    plain.token = cookie.split(";")[0].partition("=")[2]
    plain.starts()                       # another start, over the devices as they were kept
    for path in STAND:
        assert plain.ask("GET", path).status == 200, path
    manifest = json.loads(plain.ask("GET", frontdoor.MANIFEST_PATH).body)
    assert [manifest[part] for part in ("id", "start_url", "scope")] == ["/"] * 3


def test_where_the_old_page_stands_is_said_once_in_each_language_and_is_no_screen():
    said = (appfiles.FOLDER.parents[3] / "oracle-app/src/ui/base-path.ts").read_text("utf-8")
    assert re.findall(r'export const (\w+) = "([^"]*)"', said) == [
        ("BASE_PATH", appfiles.BASE), ("TODAY", frontdoor.OLD_PAGE)]
    record = json.loads((appfiles.FOLDER / appfiles.RECORD).read_text("utf-8"))
    firsts = {name.split("/")[0] for name in (*record["pages"], *record["files"])}
    assert not firsts & {"api", "app", "pair", frontdoor.OLD_PAGE[1:], frontdoor.WORKER_PATH[1:],
                         frontdoor.MANIFEST_PATH[1:], *(icon[1:] for icon in frontdoor.ICONS)}
    assert "task" in firsts


def test_what_stands_before_and_beside_the_app_has_its_own_policy(secure):
    def policy(*asked, **more) -> str:
        return re.sub("nonce-[^']*", "nonce-n",
                      secure.ask(*asked, **more).header("content-security-policy"))

    for path in ("/pair", "/nope", "/nope.js"):
        found = policy("GET", path)
        assert found == frontdoor.policy("n") or "script-src" in found and path.startswith("/nope")
    assert policy("GET", "/", token="nobody's") == policy("POST", "/nope") == frontdoor.policy("n")
    assert policy("PUT", "/pair") == frontdoor.policy("n")
    assert "script-src 'nonce-n'" in policy("GET", "/old")
    assert "script-src 'nonce-n'" not in policy("GET", "/")


# -- 1. who is trusted -----------------------------------------------------------------------------


def test_item_01(plain, billing, oracle_certificates):  # noqa: F811
    store: DeviceStore = plain.app.devices
    code = store.issue().code

    # A link brings its code along and spends nothing; the button does.
    page = plain.ask("GET", f"/pair?code={code}")
    assert page.status == 200 and f'value="{code}"' in page.body.decode()
    assert store.devices() == [] and store.pending() == 1

    # Whoever is not trusted reads one page at every address, and of no project a word.
    for path in ("/", "/task/?key=x", "/old", "/app/task/?key=x", "/api/v1/meta", "/api/v1/lines", "/api/state",
                 "/nope"):
        answer = plain.ask("GET", path)
        text = answer.body.decode()
        assert answer.status == 401 and "This device is not trusted yet" in text
        assert "Billing" not in text and "round-the-sums" not in text and "/api/" not in text
        # Without a certificate, it says what is off.
        assert frontdoor.INSECURE in text

    # A wrong code, one from another page, and one that is no form.
    assert (plain.pairs("WRONGWRONG").status, says(plain.pairs("WRONGWRONG"))) == (
        403, frontdoor.CODE_REFUSED)
    elsewhere = plain.ask("POST", "/pair", f"code={code}".encode(), origin="https://a.example",
                          kind="application/x-www-form-urlencoded")
    assert (elsewhere.status, says(elsewhere)) == (403, frontdoor.CODE_FROM_ELSEWHERE)
    odd = plain.ask("POST", "/pair", {"code": code})
    assert (odd.status, says(odd)) == (415, frontdoor.CODE_FROM_ELSEWHERE)
    assert store.devices() == [] and store.pending() == 1

    # The right one: trusted, by the name its browser gives, and at the front.
    taken = plain.pairs(code)
    assert (taken.status, taken.header("location")) == (303, "/")
    assert [one.name for one in store.devices()] == ["iPhone"]
    cookie = taken.header("set-cookie")
    assert "HttpOnly" in cookie and "SameSite=Strict" in cookie and "Path=/;" in cookie
    plain.token = cookie.split(";")[0].partition("=")[2]
    for path in ("/", "/task/?key=x", "/old", "/api/v1/meta"):
        assert plain.ask("GET", path).status == 200
    assert plain.new("GET", "/meta")["warning"] == frontdoor.INSECURE

    # The same code again, and one that came too late.
    used = plain.pairs(code)
    assert (used.status, says(used)) == (403, frontdoor.CODE_REFUSED)
    late, now = store.issue(ttl=60).code, time.time()
    store.clock = lambda: now + 61
    assert says(plain.pairs(late)) == frontdoor.CODE_REFUSED
    store.clock = time.time
    assert len(store.devices()) == 1

    # Removed, it is out with its next request, wherever it was.
    assert cli.main(["oracle", "web", "revoke", store.devices()[0].id]) == 0
    for path in ("/", "/task/?key=x", "/old", "/app/", "/api/v1/meta", "/api/state", frontdoor.MANIFEST_PATH):
        assert plain.ask("GET", path).status == 401, path

    # Over HTTPS nothing is off, so nothing is said of it.
    oracle_certificates.issued = Issued(TS_NAME, (TLS_FIXTURES / "a.crt").read_text(),
                                        (TLS_FIXTURES / "a.key").read_text())
    plain.starts()
    assert 'id="insecure"' not in plain.ask("GET", "/").body.decode()
    plain.trusts()
    assert 'id="insecure"' not in plain.ask("GET", "/old").body.decode()
    assert plain.new("GET", "/meta")["warning"] is None


# -- 2. the home-screen app, as the engine has it ------------------------------------------------------


def test_item_02(secure):
    """The manifest, the icons and the edges; that a page of the app names them is the app's own
    to prove, and Back too."""
    manifest = json.loads(secure.ask("GET", frontdoor.MANIFEST_PATH).body)
    assert (manifest["name"], manifest["short_name"], manifest["display"]) == (
        "Session Oracle", "Oracle", "standalone")
    # The icon opens the front, whatever stands there, and every address is within the app.
    assert manifest["id"] == manifest["start_url"] == manifest["scope"] == "/"
    for icon in manifest["icons"]:
        assert secure.ask("GET", icon["src"]).header("content-type") == "image/png"
    assert secure.ask("GET", frontdoor.APPLE_TOUCH_ICON).status == 200
    # Every screen of the app has an address of its own, which answers a page.
    pages = [name for name in json.loads(
        (appfiles.FOLDER / appfiles.RECORD).read_text("utf-8"))["pages"]
        if name != "404" and not name.startswith("drawing/")]
    assert {"", "task", "conversation", "project", "landing", "leftovers", "inspections",
            "settings", "signoff"} <= set(pages)          # those ?open= led to among them
    for name in pages:
        answer = secure.ask("GET", f"/{name}/".replace("//", "/"))
        assert answer.status == 200 and "viewport-fit=cover" in answer.body.decode(), name


# -- 4 to 7 and 10. the screens a tap leads to -----------------------------------------------------------


def screens_opened(source: str, names: dict) -> tuple[set[str], set[str]]:
    """Each screen a module's code opens, or gives a row to be opened by, as ``names`` has it;
    and what is written where only a running program could tell it."""
    found, untold = set(), set()
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        given = {one.arg: one.value for one in node.keywords}
        called = getattr(node.func, "id", getattr(node.func, "attr", ""))
        if called == "Opens":
            kind, to = [*node.args, given.get("kind"), given.get("to")][:2]
            asked = to if isinstance(kind, ast.Constant) and kind.value == "screen" else None
        else:
            asked = given.get("screen")
        if asked is None:
            continue
        said = ast.unparse(asked)
        first, *rest = said.split(".")
        value = asked.value if isinstance(asked, ast.Constant) else reduce(
            lambda of, name: getattr(of, name, None), rest, names.get(first))
        if isinstance(value, str):
            found.add(value)
        else:
            untold.add(said)
    return found, untold


def test_what_a_module_opens_is_found_and_what_cannot_be_told_is_said():
    source = ('Opens("screen", "moon", {})\nOpens("stop", key, {})\nRow(screen=FAR)\n'
              'Opens("screen", self.screen, {})\nslots.SKY\n'
              'Opens(kind="screen", to=slots.SKY)')
    assert screens_opened(source, {"FAR": "mars", "slots": type("S", (), {"SKY": "sky"})}) == (
        {"moon", "mars", "sky"}, {"self.screen"})


def test_every_screen_the_engine_can_open_is_a_page_of_the_built_app():
    """A card, a stop's sheet, a count, a step and a row name a screen by its name; one that is no
    page would lead to the build's "not found". Where a notice leads is held below."""
    root = Path(slots.__file__).parent
    found, untold = set(), set()
    for path in sorted((*root.rglob("*.py"), Path(cli.__file__))):
        name = ".".join(path.relative_to(root.parent).with_suffix("").parts)
        module = importlib.import_module(f"invariant.{name}")
        opened, not_told = screens_opened(path.read_text("utf-8"), vars(module))
        found |= opened
        untold |= {f"{name}: {one}" for one in not_told}
    # A row of the settings has its screen given to it, which is found where the row is made.
    assert untold == {"oracle.settings: self.screen"}
    assert {"task", "conversation", "question", "signoff", "model", "settings", "leftovers",
            "landing", "inspections", "budget", "project", "page", "rules", "signers"} <= found
    pages = json.loads((appfiles.FOLDER / appfiles.RECORD).read_text("utf-8"))["pages"]
    assert found - set(pages) == set()


# -- 3. how old it is, and what is wrong with the Mac ---------------------------------------------------


def _watched(age: float, interval: float = 5.0) -> None:
    """The watcher's last look, ``age`` seconds ago."""
    path = oracle_home() / SNAPSHOT_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"interval": interval, "projects": []}))
    os.utime(path, (time.time() - age,) * 2)


def test_item_03(secure, monkeypatch):
    """The dot and its three intervals are the app's own, over what is proven here."""
    def told() -> tuple:
        body = json.loads(secure.ask("GET", "/api/v1/meta").body)
        return body["api"], body["build"], body["boot"], body["data"]["engine"]

    # Every answer says which build and which start of the agent it is of, a refusal too.
    api, build, boot, engine = told()
    assert (api, build, engine) == (1, appfiles.shipped().digest, __version__)
    refused = json.loads(secure.ask("GET", "/api/v1/nope").body)
    assert (refused["build"], refused["boot"]) == (build, boot) and refused["error"]
    # A new build and a new start of the agent are each seen with the next answer.
    monkeypatch.setattr(secure.app.front.files, "digest", "another")
    assert told()[1] == "another" and told()[2] == boot
    monkeypatch.setattr(secure.app.front, "boot", "later")
    assert told()[2] == "later"

    # Nobody keeps watch: no look was ever taken, then one that is too old.
    assert secure.cards()["oracle|host:watch"]["says"] == hostcards.NO_WATCH
    _watched(5.0 * STALE_INTERVALS + 1)
    assert "oracle|host:watch" in secure.cards()
    _watched(1.0)
    assert "oracle|host:watch" not in secure.cards()

    # Oracle is older than what is installed.
    assert "oracle|host:older" not in secure.cards()
    scanned = cli._oracle_scan_document

    def behind(*asked):
        document = scanned(*asked)
        document["oracle"]["skew"] = {"detail": "x", "reasons": ["changed"], "gaps": []}
        return document

    monkeypatch.setattr(cli, "_oracle_scan_document", behind)
    secure.starts()
    card = secure.cards()["oracle|host:older"]
    assert (card["says"], card["where"]) == (hostcards.OLDER, hostcards.BY_ITSELF)


# -- 13. the alerts --------------------------------------------------------------------------------


def _subscribes(secure, endpoint=APPLE) -> dict:
    given = Browser(endpoint).subscription()
    return secure.new("POST", "/alerts", {"endpoint": given["endpoint"], **given["keys"]})


@needs_crypto
def test_item_13(secure, monkeypatch):
    # On, for this device alone, by the key today's page gives too.
    secure.trusts()
    first = secure.new("GET", "/alerts")
    assert first["on"] is False and first["can"] is True
    assert first["key"] == secure.old("GET", "/api/state")["view"]["push"]["key"]
    assert _subscribes(secure)["on"] is True
    book = push.PushBook(oracle_home())
    (row,) = book.subscriptions()
    mine = next(one for one in secure.app.devices.devices() if one.id == row["device"])
    assert mine.name == "iPhone 2" and row["origin"].startswith(f"https://{TS_NAME}")
    assert secure.old("GET", "/api/state")["view"]["push"]["on"] is True

    # A test goes to this one, sealed, by the way every alert goes.
    post = Post()
    monkeypatch.setattr(cli, "_oracle_push_post", lambda: post)
    secure.starts()
    assert secure.new("POST", "/alerts/test")["on"] is True
    assert [one["url"] for one in post.calls] == [APPLE]

    # Lost: the first screen says so and leads to Settings, until one device has them again.
    book.record([push.Delivery(APPLE, ok=False, gone=True, status=410)])
    card = secure.cards()["oracle|host:alerts"]
    assert card["says"] == hostcards.LOST_SINCE.format(on="on iPhone 2 since " + card["says"].rpartition(
        "since ")[2].rstrip("."))
    assert (card["action"]["words"], card["action"]["opens"]["to"]) == (
        "Open this device’s settings", "settings")
    _subscribes(secure, GOOGLE)
    assert "oracle|host:alerts" not in secure.cards()

    # Off, for this device, and that is no loss.
    assert secure.new("POST", "/alerts/off", {"endpoint": GOOGLE})["on"] is False
    assert book.subscriptions() == [] and "oracle|host:alerts" not in secure.cards()


def _notices() -> dict[str, str]:
    """Where each notice that is sent leads, by who sends it."""
    addresses = cli._app_addresses()
    row = {"project": "K", "session_id": "s1", "path": "/w", "hosts": [{"host_session_id": "h"}]}
    looks = {f"the watcher: {kind}/{cause}": watcher._opens(
        {**row, "kind": kind}, {"kind": cause}, addresses)
        for kind in ("session", "host", "worktree", "error")
        for cause in ("waiting", "stalled")}
    chain = ChainStep.__new__(ChainStep)
    chain.addresses, chain._names = addresses, {"K": "Billing", "a": "Twice", "b": "Twice"}
    return {
        **looks,
        "a task of the line": chain._opens("Billing", "s1"),
        "a line, its budget too": chain._opens("Billing", None),
        "nobody's": chain._opens("chain", None), "two of one name": chain._opens("Twice", None),
        "a question": questionstep.address("a1"),
        "a question, spoken": questionstep.spoken_address("a1"),
    }


def test_each_notice_leads_to_a_page_of_the_app_or_to_the_front(
        secure, _no_real_notifier, monkeypatch):
    led = _notices()
    # What the command line itself sends: a message nothing confirmed, a sign-off, a task that
    # runs on another model than was picked.
    secure.app.sender.alert("Billing", "Round the sums", "K|s1")
    (index_entry,) = cli._project_index().list()
    monkeypatch.setattr(cli, "_entry_title", lambda *_: "Round the sums")
    cli._entry_model_said(index_entry, "Q1", type("Chosen", (), {
        "note": "x", "why": "that could not be read", "route_why": None}))
    signing_home().file(_plan(), who="Ada", rp_id=TS_NAME, keys=["k"], now=int(time.time()))
    (asked,) = signing_home().open_requests(int(time.time()))
    cli._signing_announce(asked)
    message, model, signoff = _no_real_notifier.sent
    assert message.message == talk.UNCONFIRMED
    led |= {"a message": message.opens, "a model": model.opens, "a sign-off": signoff.opens}

    fronts = {who for who, where in led.items() if where == FRONT}
    assert fronts == {"nobody's", "two of one name", "the watcher: host/stalled",
                      "the watcher: worktree/stalled"}
    for who, where in led.items():
        answer = secure.ask("GET", where)
        assert answer.status == 200, (who, where)
        assert "<!doctype html" in answer.body[:200].decode().lower(), (who, where)
    names = {where.split("/")[1] for where in led.values() if where != FRONT}
    assert names == {"conversation", "task", "project", "question", "signoff"}


@pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")
def test_a_tap_takes_each_of_those_addresses_along():
    """The worker: what it shows is the alert's own text, and a tap leads the open app there,
    or opens it."""
    result = _worker(r"""
  const at = "/task/?key=K%7Cs1";
  const e = event({json: () => ({title: "Billing", subtitle: "Round the sums",
                                  message: "It waits for a permission", opens: at})});
  handlers.push(e);
  await Promise.all(e.waits);
  const tap = async () => {
    const t = event(null);
    t.notification.data = shown[0].options.data;
    handlers.notificationclick(t);
    await Promise.all(t.waits);
  };
  await tap();
  windows = [{url: "https://mac.example/", focus: async () => { focused.push("app"); },
              postMessage: (told) => { focused.push(told); }}];
  await tap();
  say({body: shown[0].options.body, title: shown[0].title, opened, focused});""")
    assert result == {
        "title": "Billing", "body": "Round the sums\nIt waits for a permission",
        "opened": ["/task/?key=K%7Cs1"],
        "focused": ["app", {"opens": "/task/?key=K%7Cs1"}]}


# -- 15. the audit --------------------------------------------------------------------------------------

#: What tells two lines of one kind apart: when it was, and the numbers drawn for it.
OWN = {"at", "job", "send", "elapsed", "request", "pending", "key_id", "id"}


def _plan() -> Confirmation:
    return Confirmation(command="override", project="Billing", files=(), shown=("override x",),
                        question="Do it?", payload={"rule": "x"})


def same(lines: list[dict]) -> None:
    """The line the app led to has every field of today's, and says the same."""
    today, new = lines
    assert set(new) == set(today)
    assert {k: v for k, v in new.items() if k not in OWN} == {
        k: v for k, v in today.items() if k not in OWN}


def _an_action(tmp_path, oracle_web) -> set[str]:
    """A step run, and how it ended with what became of its tab, through each door."""
    world = ActionWorld(tmp_path)
    world.document = _doc(_leftover(world.cwd))
    world.runner.output = "checked\nClaude ended, and its Terminal tab closed.\n"
    store = DeviceStore(tmp_path / "devices")
    oracle = Oracle(oracle_web, WebApp(
        store, lambda: None, [TS4], remote=world.remote,
        groups=(actionroutes.group(world.remote),)))
    oracle.trusts()
    for asks, acts, name in (("/api/confirm", "/api/act", "row"),
                             ("/api/v1/confirm", "/api/v1/act", "key")):
        shown = json.loads(oracle.ask("GET", f"{asks}?{urlencode({name: world.key()})}").body)
        nonce = shown.get("data", shown)["nonce"]
        assert oracle.ask("POST", acts, {name: world.key(), "nonce": nonce}).status in (200, 202)
    today, new = world.audit()[:2], world.audit()[2:]
    assert new[1]["tab"] == "closed_tab" and {"exit", "ok", "elapsed"} <= set(new[1])
    for pair in zip(today, new, strict=True):
        same(list(pair))
    return {line["event"] for line in new}


def _a_decline(oracle: Oracle) -> set[str]:
    def files() -> str:
        return signing_home().file(_plan(), who="Ada", rp_id=TS_NAME, keys=["k"],
                                   now=int(time.time())).id

    before = len(oracle.audit())
    oracle.old("POST", "/api/signing/decline", {"request": files(), "note": "Not yet."})
    oracle.new("POST", "/signing/decline", {"request": files(), "note": "Not yet.", "way": None})
    lines = oracle.audit()[before:]
    same(lines)
    assert lines[1]["note"] == "Not yet." and lines[1]["device_name"] == "iPhone"
    return {line["event"] for line in lines}


def _a_passkey(oracle: Oracle) -> set[str]:
    """A further passkey of a name, approved by the one it has."""
    first = Authenticator()
    path = user_home.user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "signing": {"signers": [{
        "name": "Ada", "key_id": first.key_id, "public_key": first.public_key,
        "rp_id": TS_NAME, "added": "2026-12-02"}]}}))
    before = len(oracle.audit())

    begun, key = oracle.old("GET", "/api/signing/register"), Authenticator()
    options = begun.get("options", begun)
    made, client = key.create(unb64url(options["challenge"]))
    oracle.old("POST", "/api/signing/register", {
        "challenge_id": begun["challenge_id"], "name": "Ada",
        "attestation_object": b64url(made), "client_data_json": b64url(client)})
    (waits,) = signing_home().registrations()
    (told,) = oracle.old("GET", "/api/state")["view"]["signing"]["pending"]
    oracle.old("POST", "/api/signing/approve", {
        "pending": waits["id"], "assertion": first.get(unb64url(told["challenge"]))})

    begun, key = oracle.new("POST", "/signing/signers/begin"), Authenticator()
    made, client = key.create(unb64url(begun["challenge"]))
    (waits,) = oracle.new("POST", "/signing/signers/add", {
        "challenge_id": begun["challenge_id"], "name": "Ada",
        "attestation_object": b64url(made), "client_data_json": b64url(client)})["waiting"]
    oracle.new("POST", "/signing/signers/approve", {
        "request": waits["ask"]["request"],
        **first.get(unb64url(waits["ask"]["challenge"]))})
    lines = oracle.audit()[before:]
    same(lines)
    return {line["event"] for line in lines}


def _a_permission(oracle: Oracle) -> set[str]:
    before, book = len(oracle.audit()), oracle.app.sender.rules_book
    book(a_permission(rule="Read"))
    listed = oracle.old("GET", "/api/rules")
    oracle.old("POST", "/api/rules/remove", {
        "id": listed["rules"][0]["id"], "nonce": listed["nonce"]})
    book(a_permission(rule="Read"))
    (standing,) = [one["id"] for one in oracle.new("GET", "/devices")["permissions"]]
    asked = oracle.new("GET", "/devices/permission", id=standing)
    oracle.new("POST", "/devices/permission/remove", {"id": standing, "nonce": asked["nonce"]})
    lines = oracle.audit()[before:]
    same(lines)
    return {line["event"] for line in lines}


def _the_alerts(oracle: Oracle) -> set[str]:
    before = len(oracle.audit())
    oracle.old("POST", "/api/push/subscribe", Browser(APPLE).subscription())
    oracle.old("POST", "/api/push/unsubscribe", {"endpoint": APPLE})
    _subscribes(oracle)
    oracle.new("POST", "/alerts/off", {"endpoint": APPLE})
    lines = oracle.audit()[before:]
    same(lines)
    return {line["event"] for line in lines}


def _what_was_said(make) -> set[str]:  # noqa: F811
    """Every case of the two doors: what each writes is the same line for line."""
    found = set()
    for name, case in CASES.items():
        _, _, new = _through(make(**case[0]), "app", case)
        _, _, today = _through(make(**case[0]), "today", case)
        assert new[4] == today[4], name
        found |= {line["event"] for line in new[4]}
    for comes in (_cancelled, _dropped):             # taken back, and one too many
        by_the_app, by_todays = make(), _TodaysDoor(make())
        comes(by_the_app)
        comes(by_todays)
        new, today = ([{k: v for k, v in line.items() if k not in ("send", "device")}
                       for line in mac.lines] for mac in (by_the_app, by_todays.mac))
        assert new == today, comes.__name__
        found |= {line["event"] for line in new}
    return found


class _TodaysDoor:
    """A Mac whose messages are sent and taken back over today's own addresses."""

    def __init__(self, mac) -> None:
        self.mac = mac

    def __getattr__(self, name):
        return getattr(self.mac, name)

    def send(self, text="Go on"):
        answer = self.mac.ask("POST", "/api/talk", {
            "row": OF, "nonce": self.mac.old()["nonce"], "kind": "message", "text": text})
        assert answer.status == 202, answer.body
        return 200, self.mac.old()["sends"][-1]

    def post(self, _route, id):
        answer = self.mac.ask("POST", "/api/talk/cancel", {"id": id})
        return answer.status, json.loads(answer.body)


@needs_crypto
def test_item_15(secure, make, tmp_path, oracle_web):  # noqa: F811
    written = (_an_action(tmp_path, oracle_web) | _a_decline(secure) | _a_passkey(secure)
               | _a_permission(secure) | _the_alerts(secure))
    assert written | _what_was_said(make) == set(collected()["event"])


def test_a_conversation_opened_from_the_app_is_written_by_other_names(tmp_path):
    """It is a command with its own life there: begun, and over. Who opened it, with which
    line and how it ended is written; its words are not, which today's line had whole."""
    home = tmp_path / "oracle"
    page = OpeningPage(home, a_signer())
    assert page.put(None, "Look at the slow report.").change.state == "done"
    begun, over = page.audit
    assert (begun["event"], over["event"]) == ("conversation-begun", "conversation-over")
    assert begun["device"] == over["device"] == "phone" and begun["run"] == over["run"]
    assert "start-session" in begun["argv"] and over["status"] == 0 and over["written"] is True
    for line in page.audit:
        assert (line["device_name"], line["row"]) == ("Ada’s iPhone", BILLING)
    assert "slow report" not in repr(page.audit)


# -- what today's page proved of the engine, over the app's own addresses --------------------------------
#
# Each of these stood in a test that asks one of today's addresses, and nowhere else.

#: What the app asks without a name of anything.
LOOKS = ("/meta", "/lines", "/leftovers", "/inspections", "/budget", "/devices", "/alerts",
         "/settings?project=", "/documents", "/signing/signers")


def test_the_whole_machine_is_read_and_nothing_is_written_in_a_project(
        oracle_web, machine_world, monkeypatch):  # noqa: F811
    monkeypatch.setattr(cli, "_oracle_cache", lambda: ScanCache(probe=machine_world["probe"]))
    roots = [machine_world[name].state_root for name in ("alpha", "beta", "gamma")]
    before = tree_fingerprint(*roots)
    oracle = Oracle(oracle_web)
    oracle.trusts()
    names = {line["name"] for line in oracle.new("GET", "/lines")["lines"]}
    assert names == {machine_world[name].root.name for name in ("alpha", "beta", "gamma")}
    for path in ("/", "/old", *(f"/api/v1{look}" for look in LOOKS)):
        assert oracle.ask("GET", path).status in (200, 404), path
    assert tree_fingerprint(*roots) == before


def test_a_read_that_fails_says_so_and_the_next_one_runs(secure, monkeypatch, capsys):
    scanned, fails = cli._oracle_scan_document, [OSError("the index is broken")]

    def scan(*asked):
        if fails:
            raise fails.pop()
        return scanned(*asked)

    monkeypatch.setattr(cli, "_oracle_scan_document", scan)
    answer = secure.ask("GET", "/api/v1/lines")
    body = json.loads(answer.body)
    assert answer.status == 500
    assert body["error"] == "The Mac could not answer this. Its log says why."
    assert "the index is broken" in capsys.readouterr().err
    assert secure.new("GET", "/lines")["lines"]


def test_a_line_that_has_only_the_devices_id_gets_its_name(plain):
    """Whoever writes it for the page, a question's step too (DEC_ADR_045_I27B)."""
    plain.trusts()
    (device,) = plain.app.devices.devices()
    write = cli._oracle_audit(oracle_home())
    write({"event": "x", "device": device.id})
    write({"event": "x", "device": device.id, "device_name": "its own"})
    write({"event": "x", "device": "gone since"})
    write({"event": "x"})
    assert [line.get("device_name", "-") for line in plain.audit()[-4:]] == [
        device.name, "its own", None, "-"]
    (oracle_home() / "web" / "devices.json").write_text("[]")
    write({"event": "kept", "device": device.id})
    assert plain.audit()[-1]["event"] == "kept" and plain.audit()[-1]["device_name"] is None


@needs_crypto
@pytest.mark.parametrize("which", ["plain", "secure"])
def test_the_card_of_lost_alerts_leads_to_settings_only_where_they_can_be_turned_on(request, which):
    oracle = request.getfixturevalue(which)
    oracle.trusts()
    book, mine = push.PushBook(oracle_home()), oracle.app.devices.devices()[0].id
    book.subscribe(mine, {"endpoint": APPLE, "p256dh": "x", "auth": "y"}, oracle.origin)
    book.record([push.Delivery(APPLE, ok=False, gone=True, status=410)])
    card = oracle.cards()["oracle|host:alerts"]
    if which == "secure":
        assert card["action"]["opens"]["to"] == "settings"
        assert card["where"] == "They can be turned on again only in Oracle on that device."
    else:
        assert card["action"] is None
        assert card["where"].startswith("This page has no secure connection")


def test_when_a_task_landed_is_read_with_its_commit(plain):
    class Reviews:
        def read(self, document):
            return {"landings": [{"id": "/k|s1", "commit": "c", "at": 5.0}]}

    reader = cli._oracle_reader(cli._project_index(), dict, Reviews())
    assert (reader._landings({}), reader._landed({})) == ({"/k|s1": "c"}, {"/k|s1": 5.0})


def test_a_visit_is_noted_once_its_token_held_and_a_header_may_bring_it(plain):
    token = plain.trusts()
    store = plain.app.devices
    now = store.clock() + 5
    store.clock = lambda: now
    before = store.devices()[0].seen
    assert plain.ask("GET", "/api/v1/meta", token="forged").status == 401
    assert store.devices()[0].seen == before != now
    plain.token = None
    answer = plain.ask("GET", "/api/v1/meta", authorization=f"Bearer {token}")
    assert answer.status == 200 and store.devices()[0].seen == now


@needs_crypto
def test_a_device_can_always_leave_the_alerts_without_a_certificate_too(plain):
    plain.trusts()
    book = push.PushBook(oracle_home())
    mine = plain.app.devices.devices()[0].id
    for device, endpoint in ((mine, APPLE), ("another", GOOGLE)):
        book.subscribe(device, {"endpoint": endpoint, "p256dh": "x", "auth": "y"}, plain.origin)
    assert plain.new("GET", "/alerts")["can"] is False
    # Of its own ones alone: another device's address in its hand turns nothing off.
    plain.new("POST", "/alerts/off", {"endpoint": GOOGLE})
    assert len(book.subscriptions()) == 2
    plain.new("POST", "/alerts/off", {"endpoint": None})
    assert [one["device"] for one in book.subscriptions()] == ["another"]


def test_the_apps_own_page_is_taken_by_the_origin_its_browser_sends(secure):
    """BUG_079: what a page's referrer policy makes of the origin of what it sends."""
    policy = secure.ask("GET", "/").header("referrer-policy")
    for mode in ("cors", "navigate"):
        origin = _browser_origin(policy, mode, secure.origin, secure.origin)
        answer = secure.ask("POST", "/api/v1/alerts/off", {"endpoint": None}, origin=origin,
                            **{"sec-fetch-site": "same-origin", "sec-fetch-mode": mode})
        assert answer.status == 200, (policy, mode)
    for elsewhere in ({"origin": "https://a.example"}, {"sec-fetch-site": "cross-site"},
                      {"origin": ""}):
        assert secure.ask("POST", "/api/v1/alerts/off", {"endpoint": None},
                          **elsewhere).status == 403


def test_the_app_is_served_on_its_name_and_a_renewed_certificate_counts_at_once(tmp_path):
    served, _ = _served(tmp_path, "a")
    store = DeviceStore(tmp_path / "home")
    token = store.redeem(store.issue("phone").code)[1]
    server = WebServer(WebApp(store, lambda: None, [LOOPBACK], served=served), [LOOPBACK], 0,
                       served=served)
    asked = {"Cookie": f"{COOKIE_NAME}={token}"}
    try:
        server.start()
        server.serve_in_background()
        status, body, _, peer = _tls_get(server.port, "/api/v1/meta", headers=asked)
        assert (status, peer) == (200, _der("a")) and json.loads(body)["data"]["warning"] is None
        renewed, _ = _served(tmp_path, "b")
        served.renew(renewed.certificate, renewed.context)
        status, _, _, peer = _tls_get(server.port, "/api/v1/meta", headers=asked)
        assert (status, peer) == (200, _der("b"))
    finally:
        server.close()


class Agent:
    """A task whose agent's hooks are the real ones, and what the first screen says of it."""

    HOST = "b9a4c0de-1111-2222-3333-444455556666"

    def __init__(self, tmp_path, monkeypatch, oracle_web, probe=None, **more) -> None:
        self.manifest = make_project(tmp_path, "Billing")
        put_session(self.manifest, id="s-1", name="round-the-sums", state="working",
                    origin=str(self.manifest.root), host_session_id=self.HOST,
                    heartbeat=time.time() - 60)
        monkeypatch.chdir(self.manifest.root)
        monkeypatch.setenv("CLAUDE_PID", str(THE_HOST_PID))
        probe = probe or FakeProbe({"Billing": {self.HOST: time.time() - 30}})
        monkeypatch.setattr(cli, "_oracle_cache", lambda: ScanCache(probe=probe, **more))
        self.web = oracle_web

    def hooks(self, name: str, event: str, **more) -> None:
        hook(name, {"session_id": self.HOST, "cwd": str(self.manifest.root),
                    "hook_event_name": event, **more})

    def looks(self) -> tuple[list[str], list[str]]:
        """The kinds of its cards, and of the stops that stand now."""
        oracle = Oracle(self.web)
        oracle.trusts()
        shown = oracle.new("GET", "/lines")
        return ([card["kind"] for card in shown["waits"] if card["session"]],
                [stop["kind"] for stop in shown["lines"][0]["now"]])


def test_an_agent_that_waits_for_its_helper_is_at_work(tmp_path, monkeypatch, oracle_web):
    """BUG_094: its turn is over and its helper goes on, so it is nobody's turn."""
    agent = Agent(tmp_path, monkeypatch, oracle_web)
    agent.hooks("user-prompt-submit", "UserPromptSubmit", prompt="inspect this")
    agent.hooks("post-tool-use", "PostToolUse", tool_name="Agent",
                tool_input={"description": "Inspect", "prompt": "Inspect it.",
                            "subagent_type": "inspector", "run_in_background": True},
                tool_response={"isAsync": True, "status": "async_launched",
                               "agentId": "a1b2c3d4e5f6", "description": "Inspect"})
    agent.hooks("stop", "Stop", stop_hook_active=False)
    agent.hooks("notification", "Notification", notification_type="idle_prompt",
                message="It waits for your input")
    assert agent.looks() == ([], ["running"])


def test_a_question_of_its_own_program_is_a_question(
        tmp_path, monkeypatch, oracle_web, _no_real_talk):
    """BUG_176: the program says "permission" of it a moment later. Its screen shows it still,
    or it would be taken for answered there."""
    _no_real_talk.questions[Agent.HOST] = Asked("d1", (HUE,))
    agent = Agent(tmp_path, monkeypatch, oracle_web)
    agent.hooks("user-prompt-submit", "UserPromptSubmit", prompt="go on")
    agent.hooks("pre-tool-use", "PreToolUse", tool_name="AskUserQuestion", tool_input={
        "questions": [{"question": "Which one?", "options": [{"label": "A"}, {"label": "B"}]}]})
    agent.hooks("notification", "Notification", notification_type="permission_prompt",
                message="It needs your permission")
    oracle = Oracle(oracle_web)
    oracle.trusts()
    (card,) = [one for one in oracle.new("GET", "/lines")["waits"] if one["session"]]
    assert (card["kind"], card["says"], card["action"]["opens"]["to"]) == (
        "permission", "“Round the sums” asks you something.", "conversation")


def test_a_conversation_opened_twice_asks_for_no_permission_of_days_ago(
        tmp_path, monkeypatch, oracle_web):
    """BUG_176: two programs hold it, so what the first was asked is not known to be asked."""
    long_ago = time.time() - 48 * HOUR
    agent = Agent(tmp_path, monkeypatch, oracle_web, RecordProbe(
        [Rec(Agent.HOST, LIVE), Rec(Agent.HOST, OTHER_LIVE)],
        {"Billing": {Agent.HOST: long_ago}}), pid_alive=alive_pids)
    put_attention(agent.manifest, Agent.HOST, pid=LIVE, turn="running", turn_since=iso(long_ago),
                  waiting={"kind": "permission", "message": "x", "since": iso(long_ago)})
    cards, _ = agent.looks()
    assert "permission" not in cards
