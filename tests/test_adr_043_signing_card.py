"""ADR-043 increment 2: a signing request is the first Needs you card, with
its screen, and the passkey, alert and phone rule rows move to Settings.

``oracle/web`` hands ``SigningPage.view`` to ``panel.view``; the panel words
the read, places one card per open request first in Needs you and returns
each request with its screen's words (DEC_ADR_043_D4, DEC_ADR_043_I2). The
page's script draws the card, the signature screen and the Settings screen,
which the header's Settings button opens; "New session…" sits at the head of
Projects. Over plain HTTP a request is still listed and declined.
"""

from __future__ import annotations

import json
import subprocess

import pytest
from test_adr_037_oracle_signing import (
    _TAPS,
    HOST,
    NOW,
    ORIGIN,
    _app,
    _drive,
    _needs_engine,
    _page,
    _plan,
    _post,
    _signer,
)
from test_oracle_web import ENGINE, TS4, _get, _paired, _served
from test_oracle_web import _script as _page_script
from test_oracle_webpage import _HELPERS, _PRELUDE, _ROWS
from webauthn_fake import RP_ID, Authenticator

from invariant.core.signing import REQUEST_HOURS, Confirmation
from invariant.oracle import panel, webpage
from invariant.oracle.devices import COOKIE_NAME
from invariant.oracle.web import Request

IDENTITY = "example.org/acme/widgets"

#: The commands that file a signing request and are no way past a block, whose
#: words the page holds itself. A way's come with the read (ADR-044 D8).
RULING_COMMANDS = ("guidelines add", "guidelines amend", "guidelines adopt", "queue add",
                   "queue model", "session next")
#: What ``oracle/signing`` answers for a request that asks for a one-time pass.
ONCE = {"id": "once", "title": "Give it a one-time pass", "name": None,
        "does": "Lets this change pass this one rule, once. The rule stays as it is."}


def _read(*requests, available=True, **over):
    return {"available": available, "line": "" if available else panel.WORDS["signing_http"],
            "requests": list(requests), "pending": [], "signers": 1 if available else 0,
            "registered": [], **over}


def _request(**over):
    base = {"id": "a1b2c3d4e5f6", "project": IDENTITY, "command": "override",
            "shown": ["override some.rule: a guideline only the user rules on",
                      "  reason: the check reads the old layout"],
            "question": "Grant this override?", "who": "owner", "reason": None,
            "when": NOW - 300, "expires": NOW - 300 + REQUEST_HOURS * 3600, "signed": False,
            "way": ONCE}
    if over.pop("plain", False):
        return {**base, **over}
    return {**base, "rp_id": RP_ID, "keys": ["CQ"], "challenge": "AQID", **over}


def _doc(rows=()):
    return {"now": NOW, "projects": [{"project": {"key": "K", "name": "Heap", "root": "/r"},
                                      "rows": list(rows)}]}


def _needs(view):
    return next(g for g in view["groups"] if g["id"] == panel.NEEDS)["cards"]


# -- the panel: the card, its place and its words ------------------------------------------


class TestTheCard:
    def test_a_request_is_the_first_needs_you_card_and_is_counted(self):
        view = panel.view(_doc([_ROWS[0]]), signing=_read(_request()))
        cards = _needs(view)
        assert [c.get("kind") for c in cards] == ["signing", None]
        assert view["summary"][panel.NEEDS] == 2
        assert view["doc_title"] == panel.WORDS["doc_title"].format(count=2)
        tile = next(t for t in view["tiles"] if t["id"] == panel.NEEDS)
        assert tile["count"] == 2

    def test_the_oldest_request_comes_first(self):
        view = panel.view(_doc(), signing=_read(_request(id="b" * 12, when=NOW - 60),
                                                _request(id="a" * 12, when=NOW - 7200)))
        assert [c["request"] for c in _needs(view)] == ["a" * 12, "b" * 12]

    def test_the_card_says_what_waits_in_plain_words(self):
        (card,) = _needs(panel.view(_doc(), signing=_read(_request())))
        assert card["project"] == "widgets" and card["age"] == "5 min"
        assert card["title"] == "Give it a one-time pass"
        assert card["chips"] == [{"text": panel.WORDS["signing_waiting"],
                                  "tone": panel.TONE_NEEDS}]
        assert card["note"] == panel.WORDS["signing_holds"]
        assert card["sign"] is True and card["decline"] is True
        assert card["row"] == "signing:a1b2c3d4e5f6"
        assert "override" not in json.dumps(card)

    def test_an_unknown_command_is_signed_as_a_ruling_never_by_its_name(self):
        (card,) = _needs(panel.view(_doc(), signing=_read(_request(command="frobnicate now", way=None))))
        assert card["title"] == panel.WORDS["signing_ruling"] == "Sign a ruling"
        assert "frobnicate" not in json.dumps(card)

    @pytest.mark.parametrize("command", RULING_COMMANDS)
    def test_every_ruling_command_has_a_title_and_a_sentence(self, command):
        title, does = panel._RULINGS[command]
        assert title.startswith("Sign ") and not title.endswith((".", "?"))
        assert does.endswith(".") and command not in does

    @pytest.mark.parametrize("command", ["queue add", "queue model", "session next"])
    def test_what_an_entry_runs_on_is_named_whole(self, command):
        """A plan may hold a model, an effort or both (ADR-045 I18B)."""
        title, does = panel._RULINGS[command]
        assert title.endswith(" runs on") and "the model, the effort or both" in does

    @pytest.mark.parametrize("command", ["queue add", "queue model"])
    def test_that_joined_entries_go_with_it_is_said(self, command):
        assert "with every one joined into it" in panel._RULINGS[command][1]

    def test_over_plain_http_it_says_why_and_offers_decline_alone(self):
        read = _read(_request(plain=True), available=False)
        (card,) = _needs(panel.view(_doc(), signing=read))
        assert card["note"] == panel.WORDS["signing_http"]
        assert card["sign"] is False and card["decline"] is True

    def test_signed_and_not_yet_written_it_is_no_card_and_not_counted(self):
        view = panel.view(_doc([_ROWS[0]]), signing=_read(_request(signed=True)))
        assert [c.get("kind") for c in _needs(view)] == [None]
        assert view["summary"][panel.NEEDS] == 1
        assert view["doc_title"] == panel.WORDS["doc_title"].format(count=1)
        (request,) = view["signing"]["requests"]
        assert request["signed"] is True and request["screen"]["title"]

    def test_a_signed_request_alone_leaves_needs_you_empty(self):
        view = panel.view(_doc(), signing=_read(_request(signed=True)))
        assert view["groups"] == [] and view["summary"][panel.NEEDS] == 0
        assert view["doc_title"] == panel.WORDS["title"]

    def test_a_request_with_no_time_shows_no_age(self):
        (card,) = _needs(panel.view(_doc(), signing=_read(_request(when=None))))
        assert card["age"] == ""

    def test_without_a_read_there_is_no_card_and_no_signing_view(self):
        view = panel.view(_doc())
        assert view["signing"] is None and view["groups"] == []


class TestTheScreen:
    def _screen(self, **over):
        view = panel.view(_doc(), signing=_read(_request(**over)))
        (request,) = view["signing"]["requests"]
        return request, request["screen"]

    def test_the_read_is_kept_whole_for_the_tap(self):
        request, _ = self._screen()
        assert request["challenge"] == "AQID" and request["keys"] == ["CQ"]
        assert request["rp_id"] == RP_ID and request["id"] == "a1b2c3d4e5f6"

    def test_it_says_what_is_asked_who_asks_and_what_follows(self):
        _, screen = self._screen(reason="the check reads the old layout")
        assert screen["kicker"] == "Signature · widgets"
        assert screen["title"] == "Give it a one-time pass?"
        assert screen["chip"] == {"text": panel.WORDS["signing_waiting"] + " · 5 min",
                                  "tone": panel.TONE_NEEDS}
        assert screen["lead"] == panel.WORDS["signature_waits"].format(left="23 h")
        assert screen["does"] == ONCE["does"]
        assert screen["asks"] == panel.WORDS["signature_asks"].format(project="widgets",
                                                                      who="owner")
        assert screen["why"] == "the check reads the old layout"
        assert screen["shown"] == _request()["shown"]
        assert screen["outcomes"] == [
            panel.WORDS["signature_if_sign"], panel.WORDS["signature_if_decline"],
            panel.WORDS["signature_if_neither"].format(left="23 h")]

    def test_with_no_reason_the_note_is_the_commands_own_question(self):
        _, screen = self._screen()
        assert screen["why"] == "Grant this override?"

    def test_a_request_about_to_end_says_a_minute(self):
        _, screen = self._screen(expires=NOW + 20)
        assert screen["outcomes"][-1] == panel.WORDS["signature_if_neither"].format(
            left=panel.WORDS["signing_left_soon"])
        assert screen["lead"] == panel.WORDS["signature_waits"].format(
            left=panel.WORDS["signing_left_soon"])

    def test_the_raw_names_are_under_technical_details_only(self):
        _, screen = self._screen()
        technical = " ".join(screen["technical"])
        assert "override" in technical and "a1b2c3d4e5f6" in technical
        assert IDENTITY in technical
        shown = {k: v for k, v in screen.items() if k not in ("technical", "shown")}
        assert "a1b2c3d4e5f6" not in json.dumps(shown)
        assert IDENTITY not in json.dumps(shown)

    def test_a_signed_requests_chip_says_signed(self):
        _, screen = self._screen(signed=True)
        assert screen["chip"]["text"].startswith(panel.WORDS["signing_signed_chip"])
        assert screen["lead"] == panel.WORDS["signing_signed"]

    def test_a_project_given_as_a_folder_name_is_shown_as_it_is(self):
        _, screen = self._screen(project="widgets")
        assert screen["kicker"] == "Signature · widgets"


class TestSettingsRows:
    def test_reviews_kept_says_the_days_and_the_key(self):
        view = panel.view(_doc(), reviews={"now": NOW, "days": 14, "landings": []})
        assert view["kept"] == {"title": "Kept for 14 days",
                                "line": panel.WORDS["reviews_kept_line"]}
        assert "oracle.reviews.days" in view["kept"]["line"]

    @pytest.mark.parametrize("reviews", [None, {"error": "boom"}, {"now": NOW, "landings": []}])
    def test_no_kept_row_without_a_window_read(self, reviews):
        assert panel.view(_doc(), reviews=reviews)["kept"] is None

    def test_the_alert_rows_lines_end_never_for_a_review(self):
        assert panel.WORDS["push_on"].endswith("never for a review.")
        assert panel.WORDS["push_off"].endswith("never for a review.")

    def test_the_new_words_are_in_the_table_and_the_old_ones_left(self):
        for key in ("settings", "settings_intro", "settings_signing", "settings_permissions",
                    "settings_reviews", "signing_waiting", "signing_signed_chip",
                    "signing_holds", "signing_ruling", "signing_ruling_does",
                    "signing_left_soon", "signature_kicker", "signature_does",
                    "signature_asks_heading", "signature_asks", "signature_shown",
                    "signature_sign", "signature_if_sign", "signature_if_decline",
                    "signature_if_neither", "signature_waits", "reviews_kept",
                    "reviews_kept_line"):
            assert panel.WORDS.get(key), key
        assert panel.WORDS["settings"] == "Settings"
        assert panel.WORDS["signing_waiting"] == "Waiting for your signature"
        assert panel.WORDS["signature_sign"] == "Sign with your passkey"
        assert "signatures" not in panel.WORDS and "signing_by" not in panel.WORDS


# -- oracle/signing and oracle/web ---------------------------------------------------------


@pytest.fixture
def desk(tmp_path):
    from invariant.core.signingstore import SigningHome

    return SigningHome(tmp_path / "home" / "signing")


@pytest.fixture
def store(tmp_path):
    from test_oracle_web import Clock

    from invariant.oracle.devices import DeviceStore

    return DeviceStore(tmp_path / "home", clock=Clock())


def _reasoned() -> Confirmation:
    plan = _plan()
    return Confirmation(command="override", project=plan.project, files=(),
                        shown=("override x",), question="Grant this override?",
                        payload={"rule": "x", "reason": "the check is stale", "by": "owner"})


class TestTheSigningRead:
    def test_over_plain_http_each_open_request_is_listed_without_what_signs_it(self, desk):
        auth = Authenticator()
        request = desk.file(_plan(), who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=NOW)
        view = _page(desk, [_signer(auth)]).view(None)
        assert view["available"] is False and view["line"] == panel.WORDS["signing_http"]
        (shown,) = view["requests"]
        assert shown["id"] == request.id and shown["command"] == "guidelines adopt"
        assert shown["when"] == NOW and shown["expires"] == request.expires
        for key in ("challenge", "keys", "rp_id"):
            assert key not in shown
        assert view["pending"] == [] and view["registered"] == []

    def test_a_request_carries_when_it_was_filed_and_the_agents_reason(self, desk):
        auth = Authenticator()
        desk.file(_reasoned(), who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=NOW)
        (shown,) = _page(desk, [_signer(auth)]).view(RP_ID)["requests"]
        assert shown["when"] == NOW and shown["reason"] == "the check is stale"

    def test_a_reason_that_is_not_text_is_none(self, desk):
        plan = _reasoned()
        odd = Confirmation(command=plan.command, project=plan.project, files=(),
                           shown=plan.shown, question=plan.question, payload={"reason": 3})
        desk.file(odd, who="owner", keys=(), rp_id=RP_ID, now=NOW)
        (shown,) = _page(desk).view(RP_ID)["requests"]
        assert shown["reason"] is None


class TestTheRoutes:
    def test_state_places_the_request_first_in_needs_you(self, store, desk, tmp_path):
        served, _ = _served(tmp_path)
        token = _paired(store)
        auth = Authenticator()
        request = desk.file(_plan(), who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=NOW)
        app = _app(store, desk, [_signer(auth)], served=served)
        view = json.loads(_get(app, "/api/state", token=token, host=HOST).body)["view"]
        (card,) = _needs(view)
        assert card["kind"] == "signing" and card["request"] == request.id
        assert card["title"] == panel._RULINGS["guidelines adopt"][0]
        assert view["signing"]["requests"][0]["screen"]["title"].endswith("?")

    def test_over_plain_http_the_request_is_listed_and_a_decline_is_taken(self, store, desk):
        token = _paired(store)
        request = desk.file(_plan(), who="owner", keys=("k",), rp_id=RP_ID, now=NOW)
        app = _app(store, desk)
        host = f"{TS4}:7341"
        view = json.loads(_get(app, "/api/state", token=token, host=host).body)["view"]
        (card,) = _needs(view)
        assert card["sign"] is False and card["decline"] is True
        posted = app.handle(Request("POST", "/api/signing/decline", {
            "host": host, "content-type": "application/json", "origin": f"http://{host}",
            "cookie": f"{COOKIE_NAME}={token}"},
            json.dumps({"request": request.id, "note": "not now"}).encode()))
        assert posted.status == 200, posted.body
        assert desk.declined(request.id) is not None

    def test_over_plain_http_a_decline_from_another_origin_is_refused(self, store, desk):
        token = _paired(store)
        request = desk.file(_plan(), who="owner", keys=("k",), rp_id=RP_ID, now=NOW)
        app = _app(store, desk)
        host = f"{TS4}:7341"
        posted = app.handle(Request("POST", "/api/signing/decline", {
            "host": host, "content-type": "application/json",
            "origin": "http://evil.example", "cookie": f"{COOKIE_NAME}={token}"},
            json.dumps({"request": request.id}).encode()))
        assert posted.status == 403
        assert desk.declined(request.id) is None

    @pytest.mark.parametrize("path", ["/api/signing/sign", "/api/signing/approve",
                                      "/api/signing/register"])
    def test_over_plain_http_signing_registering_and_approving_stay_refused(
            self, store, desk, path):
        token = _paired(store)
        app = _app(store, desk)
        host = f"{TS4}:7341"
        posted = app.handle(Request("POST", path, {
            "host": host, "content-type": "application/json", "origin": f"http://{host}",
            "cookie": f"{COOKIE_NAME}={token}"}, b"{}"))
        assert posted.status == 409

    def test_over_https_a_decline_still_needs_the_pages_origin(self, store, desk, tmp_path):
        served, _ = _served(tmp_path)
        token = _paired(store)
        request = desk.file(_plan(), who="owner", keys=("k",), rp_id=RP_ID, now=NOW)
        app = _app(store, desk, served=served)
        assert _post(app, "/api/signing/decline", {"request": request.id}, token,
                     origin="https://evil.example").status == 403
        assert _post(app, "/api/signing/decline", {"request": request.id}, token,
                     origin=ORIGIN).status == 200


def test_the_header_carries_the_settings_button_and_no_new_session():
    text = webpage.page("N", panel.WORDS)
    head = text[text.index('<header id="top">'):text.index("</header>")]
    assert 'id="settings"' in head and 'aria-label="Settings"' in head
    assert head.index('id="settings"') < head.index('id="refresh"')
    assert 'id="newsession"' not in head


# -- the page: the card, the signature screen, Settings ---------------------------------------


def _state(*requests, available=True, rows=(), **view_over):
    document = _doc(rows)
    view = panel.view(document, acting=True, signing=_read(*requests, available=available),
                      **view_over)
    return {"document": {}, "view": view,
            "freshness": {"age": 1.0, "interval": 5, "stale_after": 15, "banner": ""},
            "jobs": []}


_OPEN = r"""
const card = () => withClass(screen(), "sign-card")[0];
const openCard = () => withClass(card(), "sign-open")[0].fire("click");
"""


@_needs_engine
class TestTheCardOnThePage:
    def test_it_is_drawn_first_under_needs_you_with_sign_and_decline(self):
        result = _drive({"/api/state": [200, _state(_request(), rows=[_ROWS[0]])]}, _OPEN + r"""
  const group = withClass(screen(), "group-needs")[0];
  say({first: group.children[1] === card(), title: texts(card(), "card-title"),
       project: texts(card(), "project"), chips: texts(card(), "chip"),
       note: texts(card(), "note"), buttons: texts(card(), "btn"),
       sections: texts(screen(), "section-label"), doc: document.title});""")
        assert result["first"] is True
        assert result["title"] == ["Give it a one-time pass"]
        assert result["project"] == ["widgets"]
        assert result["chips"] == ["Waiting for your signature"]
        assert result["note"] == [panel.WORDS["signing_holds"]]
        assert result["buttons"] == ["Sign…", "Decline…"]
        assert "Signatures" not in result["sections"]
        assert result["doc"] == "(2) Sessions"

    def test_sign_on_the_card_gets_in_the_tap(self):
        result = _drive({"/api/state": [200, _state(_request())],
                         "/api/signing/sign": [200, {"signed": True}]}, _OPEN + r"""
  tap(button("Sign…"));
  const inTheTap = gets.slice();
  await settle();
  say({gets: inTheTap, posted: posted.map((p) => p.request), note: texts(card(), "note")});""")
        assert result["gets"] == [{"inTap": True}]
        assert result["posted"] == ["a1b2c3d4e5f6"]
        assert result["note"] == [panel.WORDS["signing_signed"]]

    def test_a_failed_sign_is_a_problem_inset_on_the_card(self):
        result = _drive({"/api/state": [200, _state(_request())],
                         "/api/signing/sign": [400, {"error": "not one of owner's"}]},
                        _OPEN + r"""
  tap(button("Sign…"));
  await settle();
  say({failed: withClass(card(), "failed").map((n) => n.textContent)});""")
        assert result["failed"] == ["Not signed: not one of owner's"]

    def test_a_tap_on_the_card_opens_its_screen(self):
        result = _drive({"/api/state": [200, _state(_request(reason="stale check"))]},
                        _OPEN + r"""
  openCard();
  await settle();
  say({kicker: texts(screen(), "kicker"), title: texts(screen(), "detail-title"),
       chips: texts(screen(), "chip"), labels: texts(screen(), "label"),
       body: texts(screen(), "body"), notes: texts(screen(), "note"),
       shown: texts(screen(), "signed-line"), buttons: texts(screen(), "btn"),
       outcomes: texts(screen(), "outcome-line"),
       technical: texts(screen(), "disclosure").join(" ")});""")
        assert result["kicker"] == ["Signature · widgets"]
        assert result["title"] == ["Give it a one-time pass?"]
        assert result["chips"] == ["Waiting for your signature · 5 min"]
        assert result["notes"][0] == panel.WORDS["signature_waits"].format(left="23 h")
        assert result["labels"][:3] == ["What it does", "Who asks, and why", "What you sign"]
        assert result["body"][0] == ONCE["does"]
        assert "stale check" in result["notes"]
        assert result["shown"] == _request()["shown"]
        assert result["buttons"] == ["Sign with your passkey", "Decline…"]
        assert result["outcomes"][0] == panel.WORDS["signature_if_sign"]
        assert "a1b2c3d4e5f6" in result["technical"]

    def test_sign_on_the_screen_gets_in_the_tap(self):
        result = _drive({"/api/state": [200, _state(_request())],
                         "/api/signing/sign": [200, {"signed": True}]}, _OPEN + r"""
  openCard();
  await settle();
  tap(button("Sign with your passkey"));
  const inTheTap = gets.slice();
  await settle();
  const notes = texts(screen(), "note");
  answers["/api/state"] = [200, SIGNED];
  await refresh();
  say({gets: inTheTap, notes: notes, after: texts(screen(), "note")});""".replace(
            "SIGNED", json.dumps(_state(_request(signed=True)))))
        assert result["gets"] == [{"inTap": True}]
        assert panel.WORDS["signing_signed"] in result["notes"]
        assert result["after"].count(panel.WORDS["signing_signed"]) == 1

    def test_decline_on_the_card_opens_the_screen_with_its_note_field(self):
        result = _drive({"/api/state": [200, _state(_request())],
                         "/api/signing/decline": [200, {"declined": True}]}, _OPEN + r"""
  tap(button("Decline…"));
  await settle();
  const onScreen = texts(screen(), "kicker");
  const field = find(screen(), (n) => n.tagName === "INPUT");
  field.fire("focus");
  field.value = "narrow it";
  field.fire("input");
  await refresh();
  const kept = find(screen(), (n) => n.tagName === "INPUT") === field;
  tap(button("Decline"));
  await settle();
  say({onScreen: onScreen, kept: kept, posted: posted, gets: gets.length,
       notes: texts(screen(), "note")});""")
        assert result["onScreen"] == ["Signature · widgets"]
        assert result["kept"] is True
        assert result["posted"] == [{"request": "a1b2c3d4e5f6", "note": "narrow it"}]
        assert result["gets"] == 0
        assert panel.WORDS["signing_declined"] in result["notes"]

    def test_over_plain_http_the_card_says_why_and_offers_decline_alone(self):
        result = _drive({"/api/state": [200, _state(_request(plain=True), available=False)],
                         "/api/signing/decline": [200, {"declined": True}]}, _OPEN + r"""
  const cardNote = texts(card(), "note");
  const cardButtons = texts(card(), "btn");
  openCard();
  await settle();
  say({cardNote: cardNote, cardButtons: cardButtons, buttons: texts(screen(), "btn"),
       notes: texts(screen(), "note")});""")
        assert result["cardNote"] == [panel.WORDS["signing_http"]]
        assert result["cardButtons"] == ["Decline…"]
        assert result["buttons"] == ["Decline…"]
        assert panel.WORDS["signing_http"] in result["notes"]

    def test_a_signed_request_is_no_card_but_its_open_screen_stays(self):
        result = _drive({"/api/state": [200, _state(_request())]}, _OPEN + r"""
  openCard();
  await settle();
  answers["/api/state"] = [200, SIGNED];
  await refresh();
  const onScreen = {kicker: texts(screen(), "kicker"), notes: texts(screen(), "note"),
                    buttons: texts(screen(), "btn")};
  withClass(screen(), "back")[0].fire("click");
  await settle();
  say({onScreen: onScreen, cards: withClass(screen(), "sign-card").length,
       doc: document.title});""".replace("SIGNED", json.dumps(_state(_request(signed=True)))))
        assert result["onScreen"]["kicker"] == ["Signature · widgets"]
        assert result["onScreen"]["notes"][0] == panel.WORDS["signing_signed"]
        assert result["onScreen"]["buttons"] == []
        assert result["cards"] == 0
        assert result["doc"] == panel.WORDS["title"]

    def test_a_request_that_leaves_the_read_takes_its_screen_with_it(self):
        result = _drive({"/api/state": [200, _state(_request())]}, _OPEN + r"""
  openCard();
  await settle();
  const before = texts(screen(), "kicker");
  answers["/api/state"] = [200, GONE];
  await refresh();
  say({before: before, after: texts(screen(), "kicker"),
       headings: texts(screen(), "heading")});""".replace("GONE", json.dumps(_state())))
        assert result["before"] == ["Signature · widgets"]
        assert result["after"] == []


def _drive_without_passkeys(answers: dict, case: str) -> dict:
    """The page in a browser with no WebAuthn: no ``_PASSKEY`` prelude."""
    harness = (_PRELUDE + f"answers = {json.dumps(answers)};\n" + _page_script() + _HELPERS
               + _TAPS + "(async () => {\n  await settle();\n" + case
               + "\n})().catch((err) => say({harness_error: String(err)}));\n")
    out = subprocess.run([*ENGINE, harness], capture_output=True, text=True, timeout=60,
                         check=False)
    assert out.returncode == 0, out.stderr
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert "harness_error" not in result, result
    return result


@_needs_engine
class TestTheCardWithoutPasskeys:
    def test_a_browser_without_passkeys_says_so_and_offers_decline_alone(self):
        state = _state(_request())
        result = _drive_without_passkeys({"/api/state": [200, state]}, r"""
  const card = withClass(screen(), "sign-card")[0];
  say({note: texts(card, "note"), buttons: texts(card, "btn")});""")
        assert result == {"note": [panel.WORDS["signing_unsupported"]],
                          "buttons": ["Decline…"]}


_SETTINGS = r"""
const openSettings = async () => { element("settings").fire("click"); await settle(); };
"""


@_needs_engine
class TestSettings:
    def _state(self, **over):
        state = _state(**over)
        state["view"]["push"] = panel.push_view({"available": False, "why": "http"})
        state["view"]["phone_rules"] = panel.phone_rules_row(2)
        state["view"]["kept"] = {"title": "Kept for 14 days",
                                 "line": panel.WORDS["reviews_kept_line"]}
        return state

    def test_the_overview_has_none_of_the_moved_blocks(self):
        result = _drive({"/api/state": [200, self._state()]}, r"""
  say({labels: texts(screen(), "section-label"), push: withClass(screen(), "push").length,
       rules: withClass(screen(), "phone-rules").length,
       names: all(screen()).filter((n) => n.tagName === "INPUT").length});""")
        assert result == {"labels": [], "push": 0, "rules": 0, "names": 0}

    def test_the_header_button_opens_settings_with_its_four_lists(self):
        result = _drive({"/api/state": [200, self._state()]}, _SETTINGS + r"""
  await openSettings();
  say({title: texts(screen(), "detail-title"), intro: texts(screen(), "note")[0],
       labels: texts(screen(), "section-label"), titles: texts(screen(), "row-title"),
       lines: texts(screen(), "row-line"), back: texts(screen(), "back"),
       top: element("top").className});""")
        assert result["title"] == ["Settings"]
        assert result["intro"] == panel.WORDS["settings_intro"]
        assert result["labels"] == ["Signing", "Notifications", "Permissions", "Reviews"]
        assert result["titles"] == [panel.WORDS["signing_passkey"], "Alerts on this device",
                                    "Phone rules", "Kept for 14 days"]
        assert "2 rules added from phones" in result["lines"]
        assert result["back"] == ["Sessions"] and result["top"] == "sub"

    def test_the_phone_rules_row_opens_its_screen(self):
        result = _drive({"/api/state": [200, self._state()],
                         "/api/rules": [200, {"rules": [], "nonce": "R"}]}, _SETTINGS + r"""
  await openSettings();
  withClass(screen(), "tap-row")[0].fire("click");
  await settle();
  say({title: texts(screen(), "detail-title")});""")
        assert result["title"] == ["Phone rules"]

    def test_a_list_with_nothing_in_it_is_not_drawn(self):
        state = _state()
        state["view"]["signing"] = None
        result = _drive({"/api/state": [200, state]}, _SETTINGS + r"""
  await openSettings();
  say({labels: texts(screen(), "section-label"), title: texts(screen(), "detail-title")});""")
        assert result == {"labels": [], "title": ["Settings"]}

    def test_back_returns_to_the_overview(self):
        result = _drive({"/api/state": [200, self._state()]}, _SETTINGS + r"""
  await openSettings();
  withClass(screen(), "back")[0].fire("click");
  await settle();
  say({top: element("top").className, title: texts(screen(), "detail-title")});""")
        assert result == {"top": "", "title": []}


@_needs_engine
def test_new_session_is_a_pill_at_the_head_of_projects():
    from test_oracle_webpage import _start_confirm, _start_state

    result = _drive({"/api/state": [200, _start_state()],
                     "/api/start/confirm": [200, _start_confirm()]}, r"""
  const head = withClass(withClass(screen(), "projects")[0], "section-head")[0];
  const pill = withClass(head, "pill")[0];
  pill.fire("click");
  await settle();
  say({pill: pill.textContent, label: texts(head, "section-label"),
       fetched: fetched.filter((u) => u.startsWith("/api/start"))});""")
    assert result["pill"] == "New session…" and result["label"] == ["Projects"]
    assert result["fetched"] == ["/api/start/confirm?project=K&label=&prompt="]
