"""ADR-037 increment 1: the oracle page's Signatures section and its routes.

``oracle/signing``'s ``SigningPage`` (the view, the creation options, the
attestation and the assertion) and ``oracle/web``'s four routes, behind the
device token, from the page's own origin, over HTTPS only; the page's script
draws the section and offers Register and Sign. The phone is
``webauthn_fake``'s passkey.
"""

from __future__ import annotations

import json
import subprocess

import pytest
from test_oracle_web import ENGINE, TS4, TS_NAME, Clock, _get, _loaded, _paired, _served
from test_oracle_web import _script as _page_script
from test_oracle_webpage import _HELPERS, _PRELUDE
from test_oracle_webpage import _state as _panel_state
from webauthn_fake import ORIGIN as PASSKEY_ORIGIN
from webauthn_fake import RP_ID, Authenticator, b64url

from invariant.core.signing import CHALLENGE_SECONDS, Confirmation, Signer, file_change
from invariant.core.signingstore import SigningHome
from invariant.oracle import panel, webpage
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.signing import SigningPage
from invariant.oracle.web import Request, WebApp, body_cap

HOST = f"{TS_NAME}:7341"
ORIGIN = f"https://{HOST}"
NOW = 1_792_640_000


@pytest.fixture
def desk(tmp_path):
    return SigningHome(tmp_path / "home" / "signing")


@pytest.fixture
def store(tmp_path):
    return DeviceStore(tmp_path / "home", clock=Clock())


def _plan() -> Confirmation:
    return Confirmation(
        command="guidelines adopt", project="example.org/acme/widgets",
        files=(file_change("docs/guidelines/ruleset.yaml", None, "version: 3\n"),),
        shown=("guidelines adopt: write the default set at docs/guidelines/ruleset.yaml",),
        question="Adopt the defaults?", payload={"status": "new"})


def _signer(auth: Authenticator) -> Signer:
    return Signer(name="owner", key_id=auth.key_id, public_key=auth.public_key, rp_id=RP_ID,
                  added="2026-11-30")


def _page(desk, signers=()):
    return SigningPage(desk, lambda: list(signers), clock=lambda: NOW)


def _app(store, desk, signers=(), served=None):
    return WebApp(store, lambda: _loaded({"projects": []}), [TS4], clock=Clock(),
                  nonce=lambda: "N0NCE", served=served, signing=_page(desk, signers))


def _post(app, path, body, token, origin=ORIGIN):
    headers = {"host": HOST, "content-type": "application/json",
               "cookie": f"{COOKIE_NAME}={token}"}
    if origin is not None:
        headers["origin"] = origin
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    return app.handle(Request("POST", path, headers, data))


# -- SigningPage -----------------------------------------------------------------------


class TestThePage:
    def test_over_plain_http_signing_is_not_offered(self, desk):
        view = _page(desk).view(None)
        assert view["available"] is False and view["line"] == panel.WORDS["signing_http"]

    def test_the_view_carries_each_open_request_whole(self, desk):
        auth = Authenticator()
        request = desk.file(_plan(), who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=NOW)
        view = _page(desk, [_signer(auth)]).view(RP_ID)
        assert view["available"] is True
        (card,) = view["requests"]
        assert card["id"] == request.id and card["command"] == "guidelines adopt"
        assert card["shown"] == list(_plan().shown) and card["question"] == "Adopt the defaults?"
        assert card["challenge"] == b64url(request.challenge())
        assert card["keys"] == [auth.key_id] and card["rp_id"] == RP_ID
        assert card["signed"] is False and card["who"] == "owner"
        assert view["signers"] == 1

    def test_register_options_then_a_passkey_files_a_pending_registration(self, desk):
        page = _page(desk)
        status, options = page.options(RP_ID)
        assert status == 200 and options["rp_id"] == RP_ID
        assert options["seconds"] == CHALLENGE_SECONDS
        auth = Authenticator()
        from invariant.core.signing import unb64url

        attestation, client = auth.create(unb64url(options["challenge"]))
        status, body = page.register({
            "challenge_id": options["challenge_id"], "name": " owner ",
            "attestation_object": b64url(attestation), "client_data_json": b64url(client)},
            RP_ID)
        assert status == 200, body
        assert body["line"] == f"invariant guidelines signer add {body['pending']}"
        (pending,) = desk.registrations()
        assert pending["name"] == "owner" and pending["key_id"] == auth.key_id
        assert page.view(RP_ID)["pending"][0]["line"] == body["line"]

    @pytest.mark.parametrize("change, status", [
        ({"challenge_id": "ffffffffffff"}, 400),
        ({"name": ""}, 400),
        ({"name": "x" * 65}, 400),
        ({"attestation_object": "!!"}, 400),
        ({"client_data_json": b64url(b"{}")}, 400),
    ])
    def test_a_registration_that_does_not_hold_files_nothing(self, desk, change, status):
        page = _page(desk)
        _, options = page.options(RP_ID)
        from invariant.core.signing import unb64url

        attestation, client = Authenticator().create(unb64url(options["challenge"]))
        sent = {"challenge_id": options["challenge_id"], "name": "owner",
                "attestation_object": b64url(attestation), "client_data_json": b64url(client),
                **change}
        got, body = page.register(sent, RP_ID)
        assert got == status and "error" in body
        assert desk.registrations() == []

    def test_a_signature_is_verified_before_it_is_kept(self, desk):
        auth = Authenticator()
        page = _page(desk, [_signer(auth)])
        request = desk.file(_plan(), who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=NOW)
        bad = {"request": request.id, "assertion": auth.get(b"x" * 32)}
        status, body = page.sign(bad, RP_ID)
        assert status == 400 and "challenge" in body["error"]
        assert desk.signature(request.id) is None
        status, body = page.sign({"request": request.id,
                                  "assertion": auth.get(request.challenge())}, RP_ID)
        assert status == 200 and body == {"signed": True, "request": request.id}
        assert desk.signature(request.id) is not None
        status, body = page.sign({"request": request.id,
                                  "assertion": auth.get(request.challenge())}, RP_ID)
        assert status == 409

    @pytest.mark.parametrize("which, status", [
        ("unknown", 404), ("expired", 409), ("stranger", 400), ("shape", 400),
    ])
    def test_a_signature_that_cannot_be_kept_is_refused(self, desk, which, status):
        auth, stranger = Authenticator(), Authenticator()
        page = _page(desk, [_signer(auth)])
        when = NOW - 30 * 3600 if which == "expired" else NOW
        request = desk.file(_plan(), who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=when)
        sent = {"request": request.id, "assertion": auth.get(request.challenge())}
        if which == "unknown":
            sent["request"] = "ffffffffffff"
        elif which == "stranger":
            sent["assertion"] = stranger.get(request.challenge())
        elif which == "shape":
            sent["assertion"] = {"key_id": auth.key_id}
        got, body = page.sign(sent, RP_ID)
        assert got == status and "error" in body


# -- the routes ------------------------------------------------------------------------


class TestTheRoutes:
    def test_state_carries_the_signing_view(self, store, desk, tmp_path):
        served, _ = _served(tmp_path)
        token = _paired(store)
        app = _app(store, desk, served=served)
        state = json.loads(_get(app, "/api/state", token=token, host=HOST).body)
        assert state["view"]["signing"]["available"] is True

    def test_register_and_sign_through_the_routes(self, store, desk, tmp_path):
        served, _ = _served(tmp_path)
        token = _paired(store)
        auth = Authenticator()
        app = _app(store, desk, [_signer(auth)], served=served)
        got = _get(app, "/api/signing/register", token=token, host=HOST)
        assert got.status == 200
        options = json.loads(got.body)
        from invariant.core.signing import unb64url

        attestation, client = auth.create(unb64url(options["challenge"]))
        posted = _post(app, "/api/signing/register", {
            "challenge_id": options["challenge_id"], "name": "owner",
            "attestation_object": b64url(attestation), "client_data_json": b64url(client)},
            token)
        assert posted.status == 200, posted.body
        request = desk.file(_plan(), who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=NOW)
        signed = _post(app, "/api/signing/sign", {
            "request": request.id, "assertion": auth.get(request.challenge())}, token)
        assert signed.status == 200, signed.body

    def test_a_post_from_another_origin_is_refused(self, store, desk, tmp_path):
        served, _ = _served(tmp_path)
        token = _paired(store)
        app = _app(store, desk, served=served)
        for path in ("/api/signing/register", "/api/signing/sign"):
            assert _post(app, path, {}, token, origin="https://evil.example").status == 403
            assert _post(app, path, {}, token, origin=None).status == 403

    def test_signing_needs_https(self, store, desk):
        token = _paired(store)
        app = _app(store, desk)
        got = _get(app, "/api/signing/register", token=token, host=f"{TS4}:7341")
        assert got.status == 409
        posted = app.handle(Request("POST", "/api/signing/sign", {
            "host": f"{TS4}:7341", "content-type": "application/json",
            "origin": f"http://{TS4}:7341", "cookie": f"{COOKIE_NAME}={token}"}, b"{}"))
        assert posted.status == 409

    def test_a_body_that_is_not_json_is_refused(self, store, desk, tmp_path):
        served, _ = _served(tmp_path)
        token = _paired(store)
        app = _app(store, desk, served=served)
        assert _post(app, "/api/signing/sign", b"nope", token).status == 400
        assert _post(app, "/api/signing/sign", b"[]", token).status == 400
        got = app.handle(Request("GET", "/api/signing/sign", {
            "host": HOST, "cookie": f"{COOKIE_NAME}={token}"}, b""))
        assert got.status == 405

    def test_an_unpaired_device_learns_nothing(self, store, desk, tmp_path):
        served, _ = _served(tmp_path)
        app = _app(store, desk, served=served)
        assert _get(app, "/api/signing/register", host=HOST).status == 401

    def test_the_signing_routes_take_a_larger_body(self):
        assert body_cap("/api/signing/register") > body_cap("/api/state")

    def test_without_a_signing_page_the_view_has_none(self, store, tmp_path):
        served, _ = _served(tmp_path)
        token = _paired(store)
        app = WebApp(store, lambda: _loaded({"projects": []}), [TS4], clock=Clock(),
                     nonce=lambda: "N0NCE", served=served)
        state = json.loads(_get(app, "/api/state", token=token, host=HOST).body)
        assert state["view"].get("signing") is None
        assert _get(app, "/api/signing/register", token=token, host=HOST).status == 404


# -- the page's words and script -------------------------------------------------------


def test_every_signing_word_is_in_the_page():
    for key in ("signing_http", "signing_unsupported", "sign", "signing_register",
                "signing_register_line", "signing_name", "signing_signed",
                "signing_pending_line", "signing_passkey", "signing_name_needed",
                "signing_preparing", "signing_register_failed"):
        assert panel.WORDS.get(key), key
    text = webpage.page("N", panel.WORDS)
    assert "signingSection" in text and "navigator.credentials" in text


def test_the_script_parses():
    import shutil

    node = shutil.which("node")
    if node is None:
        pytest.skip("no JavaScript engine")
    text = webpage.page("N", panel.WORDS)
    script = text[text.index("<script nonce=\"N\">") + len("<script nonce=\"N\">"):]
    script = script[:script.index("</script>")]
    done = subprocess.run([node, "--check", "-"], input=script, capture_output=True, text=True,
                          check=False)
    assert done.returncode == 0, done.stderr


def test_the_passkey_origin_is_the_pages():
    assert PASSKEY_ORIGIN.startswith("https://" + RP_ID)


# -- the tap's user activation (BUG_175) -----------------------------------------------

#: A credential API that records whether each call ran inside the tap: ``tap``
#: holds ``inTap`` only while the click's handlers run synchronously, as
#: WebKit's transient user activation does.
_PASSKEY = r"""
let inTap = false;
const creates = [];
const gets = [];
let credentialFails = null;
window.PublicKeyCredential = function () {};
navigator.credentials = {
  create: (options) => {
    creates.push({inTap: inTap, name: options.publicKey.user.name,
                  challenge: Array.from(options.publicKey.challenge),
                  timeout: options.publicKey.timeout});
    if (credentialFails) return Promise.reject(credentialFails);
    return Promise.resolve({response: {attestationObject: new Uint8Array([1, 2]).buffer,
                                       clientDataJSON: new Uint8Array([3]).buffer}});
  },
  get: (options) => {
    gets.push({inTap: inTap});
    if (credentialFails) return Promise.reject(credentialFails);
    return Promise.resolve({rawId: new Uint8Array([9]).buffer, response: {
      authenticatorData: new Uint8Array([1]).buffer, clientDataJSON: new Uint8Array([2]).buffer,
      signature: new Uint8Array([3]).buffer}});
  },
};
"""

_TAPS = r"""
function tap(node) { inTap = true; node.fire("click"); inTap = false; }
const nameField = () => find(screen(), (n) => n.tagName === "INPUT");
const button = (text) => find(screen(), (n) => n.tagName === "BUTTON" && n.textContent === text);
// The GETs of the options: the register POST goes to the same path.
const optionFetches = () => fetched.filter((u) => u === "/api/signing/register").length
  - posted.filter((p) => "challenge_id" in p).length;
const failures = () => withClass(screen(), "failed").map((n) => ({text: n.textContent,
                                                                  role: n.attrs.role}));
function typeName(value) {
  const field = nameField();
  field.fire("focus");
  field.value = value;
  field.fire("input");
  return field;
}
"""

_OPTIONS = {"challenge_id": "c0ffee000001", "challenge": "AQID", "rp_id": RP_ID,
            "user_id": "BAUG", "seconds": CHALLENGE_SECONDS}


def _signing_state(requests=(), **signing):
    """The page's state with the signing read handed to ``panel.view``, as
    ``oracle/web`` hands it (ADR-043 increment 2): each request is a Needs
    you card, and the passkey's rows are on the Settings screen."""
    state = _panel_state(rows=[])
    read = {"available": True, "line": "", "requests": list(requests), "pending": [],
            "signers": 1, **signing}
    state["view"] = panel.view({"now": NOW, "projects": []}, acting=True, signing=read)
    return state


def _request(**over):
    return {"id": "a1b2c3d4e5f6", "project": "example.org/acme/widgets",
            "command": "guidelines adopt", "shown": ["write the default set"],
            "question": "Adopt the defaults?", "who": "owner", "challenge": "AQID",
            "rp_id": RP_ID, "keys": ["CQ"], "expires": 0, "signed": False, **over}


def _drive(answers: dict, case: str, settings: bool = False) -> dict:
    """The page with a passkey, the case run on the overview, or on the
    Settings screen the header opens (ADR-043 increment 2)."""
    opened = 'element("settings").fire("click");\n  await settle();\n' if settings else ""
    harness = (_PRELUDE + _PASSKEY + f"answers = {json.dumps(answers)};\n" + _page_script()
               + _HELPERS + _TAPS + "(async () => {\n  await settle();\n" + opened + case
               + "\n})().catch((err) => say({harness_error: String(err), "
               "stack: String(err.stack)}));\n")
    out = subprocess.run([*ENGINE, harness], capture_output=True, text=True, timeout=60,
                         check=False)
    assert out.returncode == 0, out.stderr
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert "harness_error" not in result, result
    return result


def _drive_settings(answers: dict, case: str) -> dict:
    return _drive(answers, case, settings=True)


_needs_engine = pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")


@_needs_engine
class TestTheTapKeepsItsUserActivation:
    def test_register_creates_in_the_tap_with_options_fetched_before_it(self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  const onLoad = optionFetches();
  typeName("Ada");
  await settle();
  const beforeTap = optionFetches();
  nameField().fire("blur");
  tap(button("Register…"));
  const inTheTap = creates.slice();
  await settle();
  say({onLoad: onLoad, beforeTap: beforeTap, created: inTheTap, after: optionFetches(),
       posted: posted, field: nameField().value, failures: failures()});""")
        assert result["onLoad"] == 0 and result["beforeTap"] == 1
        assert result["created"] == [{"inTap": True, "name": "Ada", "challenge": [1, 2, 3],
                                      "timeout": 120000}]
        assert result["after"] == 1
        (sent,) = result["posted"]
        assert sent["challenge_id"] == "c0ffee000001" and sent["name"] == "Ada"
        assert sent["attestation_object"] == "AQI" and sent["client_data_json"] == "Aw"
        assert result["field"] == "" and result["failures"] == []

    def test_a_tap_with_no_name_asks_for_it_and_creates_nothing(self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  tap(button("Register…"));
  say({created: creates.length, fetched: optionFetches(), notes: texts(screen(), "note")});""")
        assert result["created"] == 0 and result["fetched"] == 0
        assert panel.WORDS["signing_name_needed"] in result["notes"]

    def test_options_too_old_for_the_sheet_are_dropped_and_fetched_again(self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  typeName("Ada");
  await settle();
  nameField().fire("blur");
  fakeNow += 151000;
  tap(button("Register…"));
  const first = {created: creates.length, notes: texts(screen(), "note")};
  await settle();
  const refetched = optionFetches();
  tap(button("Register…"));
  say({first: first, refetched: refetched, created: creates, notes: texts(screen(), "note")});""")
        assert result["first"]["created"] == 0
        assert panel.WORDS["signing_preparing"] in result["first"]["notes"]
        assert result["refetched"] == 2
        assert [c["inTap"] for c in result["created"]] == [True]
        assert panel.WORDS["signing_preparing"] not in result["notes"]

    def test_a_refresh_renews_stale_options_while_a_name_is_typed(self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  typeName("Ada");
  await settle();
  nameField().fire("blur");
  await refresh();
  const kept = optionFetches();
  fakeNow += 151000;
  await refresh();
  say({kept: kept, renewed: optionFetches()});""")
        assert result == {"kept": 1, "renewed": 2}

    def test_a_refresh_while_the_name_is_typed_keeps_the_field(self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  const field = typeName("Ada");
  await refresh();
  const held = nameField() === field;
  field.fire("blur");
  const stillThere = nameField() === field;
  await refresh();
  say({held: held, stillThere: stillThere, redrawn: nameField() !== field,
       value: nameField().value});""")
        assert result == {"held": True, "stillThere": True, "redrawn": True, "value": "Ada"}

    @pytest.mark.parametrize("event", ["pointerdown", "touchstart"])
    def test_a_touch_elsewhere_ends_the_typing_hold_though_the_field_never_blurs(self, event):
        # iOS leaves focus on the field when a button is tapped (BUG_175).
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  const field = typeName("Ada");
  for (const fn of docListeners[""" + json.dumps(event) + r"""] || []) {
    fn({target: {classList: {contains: (c) => c === "signing-name-input"}}});
  }
  await refresh();
  const heldOnTheField = nameField() === field;
  for (const fn of docListeners[""" + json.dumps(event) + r"""] || []) {
    fn({target: {classList: {contains: () => false}}});
  }
  await refresh();
  say({heldOnTheField: heldOnTheField, redrawn: nameField() !== field});""")
        assert result == {"heldOnTheField": True, "redrawn": True}

    def test_a_failed_create_is_prominent_with_its_reason_and_the_next_has_a_new_challenge(
            self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  credentialFails = {name: "NotAllowedError", message: "The operation was not allowed."};
  typeName("Ada");
  await settle();
  nameField().fire("blur");
  tap(button("Register…"));
  await settle();
  say({failures: failures(), lines: texts(screen(), "row-line"), fetched: optionFetches(),
       field: nameField().value, posted: posted.length});""")
        assert result["failures"] == [{
            "text": "No passkey was made: NotAllowedError: The operation was not allowed.",
            "role": "alert"}]
        assert not any("NotAllowed" in line for line in result["lines"])
        assert result["fetched"] == 2 and result["field"] == "Ada" and result["posted"] == 0

    def test_a_refused_options_fetch_is_prominent(self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [409, {"error": "signing needs HTTPS"}]},
                        r"""
  typeName("Ada");
  await settle();
  nameField().fire("blur");
  await refresh();
  say({failures: failures()});""")
        assert result["failures"] == [{"text": "No passkey was made: signing needs HTTPS",
                                       "role": "alert"}]

    def test_the_macs_refusal_of_a_registration_is_prominent(self):
        result = _drive_settings({"/api/state": [200, _signing_state()],
                         "/api/signing/register": [200, _OPTIONS]}, r"""
  typeName("Ada");
  await settle();
  nameField().fire("blur");
  answers["/api/signing/register"] = [400, {"error": "the registration's challenge expired"}];
  tap(button("Register…"));
  await settle();
  say({failures: failures().map((f) => f.text)});""")
        assert result["failures"] == [
            "No passkey was made: the registration's challenge expired"]

    @pytest.mark.parametrize("fails, answer, shown", [
        (None, [200, {"signed": True}], {"note": True, "failed": []}),
        ("{name: 'NotAllowedError', message: 'cancelled'}", [200, {"signed": True}],
         {"note": False, "failed": ["Not signed: NotAllowedError: cancelled"]}),
        (None, [400, {"error": "that passkey is not one of owner's"}],
         {"note": False, "failed": ["Not signed: that passkey is not one of owner's"]}),
    ])
    def test_sign_gets_in_the_tap_and_a_failure_is_prominent(self, fails, answer, shown):
        result = _drive({"/api/state": [200, _signing_state([_request()])],
                         "/api/signing/sign": answer}, r"""
  credentialFails = FAILS;
  tap(button("Sign…"));
  const inTheTap = gets.slice();
  await settle();
  const card = withClass(screen(), "sign-card")[0];
  say({gets: inTheTap, note: texts(card, "note").includes(SIGNED),
       failed: withClass(card, "failed").map((n) => n.textContent)});"""
                        .replace("FAILS", fails or "null")
                        .replace("SIGNED", json.dumps(panel.WORDS["signing_signed"])))
        assert result["gets"] == [{"inTap": True}]
        assert {"note": result["note"], "failed": result["failed"]} == shown



# -- the registered signers (DEC_ADR_037_S1) ----------------------------------------------

def test_the_view_names_each_registered_signer_and_never_its_key(desk):
    auth = Authenticator()
    view = _page(desk, [_signer(auth)]).view(RP_ID)
    assert view["registered"] == [{"name": "owner", "added": "2026-11-30"}]
    assert auth.key_id not in json.dumps(view["registered"])
    assert auth.public_key not in json.dumps(view)


def test_over_plain_http_no_signer_is_named(desk):
    assert _page(desk, [_signer(Authenticator())]).view(None)["registered"] == []


def test_the_registered_word_fills_names_and_offers_another_device():
    word = panel.WORDS["signing_registered"]
    assert "{names}" in word and "another device" in word


@_needs_engine
class TestThePasskeyRowNamesTheSigners:
    def _row_lines(self, signing):
        state = _signing_state()
        state["view"]["signing"].update(signing)
        return _drive_settings({"/api/state": [200, state]}, r"""
  say({lines: texts(screen(), "row-line")});""")["lines"]

    def test_a_registered_signer_is_named_in_the_passkey_row(self):
        lines = self._row_lines({"registered": [{"name": "Ada", "added": "2026-12-02"},
                                                {"name": "Lin", "added": "2026-12-03"}]})
        expected = panel.WORDS["signing_registered"].replace(
            "{names}", "Ada (added 2026-12-02), Lin (added 2026-12-03)")
        assert expected in lines
        assert panel.WORDS["signing_passkey_line"] not in lines

    def test_with_no_signer_the_row_invites_a_first_registration(self):
        lines = self._row_lines({"registered": [], "signers": 0})
        assert panel.WORDS["signing_passkey_line"] in lines
