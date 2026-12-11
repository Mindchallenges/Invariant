"""ADR-043 increment 4 (D6, D7, D8): one landing's own screen.

The words (``oracle/panel``): the screen's head the state view carries by the
landing's id, its verdicts sorted into Did not pass and Passed, and what sits
under Technical details alone; the condition of a verdict that does not apply
(``oracle/reviews``); the route's answer (``oracle/web``). Then the real script
against the fake document of ``test_oracle_webpage``: the two ways in, the way
back, the groups, an opened row with Overturn…'s field, a landing that leaves
the read, and the note field's hold.
"""

from __future__ import annotations

import json
import urllib.parse

import pytest
from test_adr_043_reviews_page import _OPEN_REVIEWS, _header, _read, _run, _state
from test_oracle_web import ENGINE

from invariant.oracle import panel, reviews, webpage

NOW = 1_792_640_000.0
COMMIT = "0123456789abcdef0123456789abcdef01234567"
NONE = {"pass": 0, "fail": 0, "na": 0, "total": 0}
MIXED = {"pass": 2, "fail": 1, "na": 1, "total": 4}
FAIL = {"kind": "fail", "n": 1}
RULING = {"kind": "ruling", "rulings": ["exception"]}
KEY = "K|review:overturn:s1:solid.open-closed"


def _raw(rule, status="pass", *, title=None, superseded=False, **more):
    verdict = {"rule": rule, "status": status, "citations": [], "tests": [],
               "na_condition": None, **more}
    return {**reviews.verdict_view(verdict), "superseded": superseded,
            "title": title or rule}


def _screen(landing, **read):
    return panel.reviews_screen({**_read([landing]), **read})["landings"][landing["id"]]


# -- the head (oracle/panel) ---------------------------------------------------------------------


class TestTheHead:
    def test_the_work_the_age_the_counts_and_no_id(self):
        head = _screen({**_header("s1", why=[FAIL]), "commit": COMMIT, "counts": MIXED})
        assert head["kicker"] == "Heap · landed 1 h ago"
        assert head["title"] == "Ship"
        assert head["chips"] == [{"tone": "problem", "text": "1 fail"},
                                 {"tone": "idle", "text": "2 pass"},
                                 {"tone": "idle", "text": "1 not applicable"}]
        assert head["line"] == "4 rules judged"
        assert head["technical"] == [f"Commit {COMMIT}", "Session s1"]
        shown = json.dumps({k: v for k, v in head.items() if k != "technical"})
        assert COMMIT[:7] not in shown and "s1" not in shown

    def test_landed_just_now(self):
        assert _screen(_header("s1", at=NOW - 5))["kicker"] == "Heap · landed just now"

    def test_a_chip_is_drawn_only_when_it_counts_something(self):
        assert [c["text"] for c in _screen(_header("s1"))["chips"]] == ["1 pass"]
        assert _screen({**_header("s1"), "counts": NONE})["chips"] == []

    @pytest.mark.parametrize(("landing", "line"), [
        ({"commit": None, "no_commit": "before", "counts": NONE},
         ("Landed before 8 December 2026, when invariant began keeping the landed commit"
          " · No rule applied to this change")),
        ({"commit": None, "no_commit": "after"},
         "The landed commit could not be kept · 1 rule judged"),
    ])
    def test_no_kept_commit_and_no_verdicts_in_plain_words(self, landing, line):
        head = _screen({**_header("s1"), **landing})
        assert head["line"] == line
        assert head["technical"] == ["Session s1"]

    def test_with_a_fail_the_ruling_is_for_its_cards(self):
        head = _screen({**_header("s1", why=[FAIL, RULING]), "counts": MIXED})
        assert head["ruling"] == "The work landed under your ruling: an exception to a rule."
        assert head["notes"] == []

    def test_with_no_fail_the_header_says_the_ruling(self):
        head = _screen(_header("s1", why=[RULING]))
        assert head["ruling"] is None
        assert head["notes"] == [{
            "tone": "needs",
            "text": "The work landed under your ruling: an exception to a rule."}]

    def test_the_header_says_an_overturn_whose_follow_up_waits(self):
        head = _screen(_header("s1", why=[{"kind": "overturned", "n": 1}]))
        assert head["notes"] == [{"tone": "idle", "text": (
            "You overturned 1 verdict. Its follow-up is on the queue and has not landed yet.")}]

    def test_rules_that_go_by_their_ids_say_why_on_the_landing_too(self):
        errors = [{"project": "Heap", "part": "ruleset", "error": "1 problem"},
                  {"project": "Heap", "error": "its queue"}]
        why = {"tone": "idle", "text": (
            "Heap: the rules' titles cannot be read, so each rule goes by its id: 1 problem")}
        assert _screen(_header("s1"), errors=errors)["notes"] == [why]
        assert _screen(_header("s1", project="Other"), errors=errors)["notes"] == []
        assert _screen({**_header("s1"), "counts": NONE}, errors=errors)["notes"] == []

    def test_what_an_overturn_does_names_the_project(self):
        assert _screen(_header("s1"))["overturning"] == (
            "Overturning files a follow-up with your note and puts it first on Heap's queue. "
            "Nothing else changes.")

    def test_every_landing_has_a_head_and_a_failed_read_none(self):
        read = _read([_header("s1", why=[FAIL]), _header("s2")])
        assert set(panel.reviews_screen(read)["landings"]) == {"K|s1", "K|s2"}
        assert panel.reviews_screen({"error": "gone"})["landings"] == {}

    def test_a_period_lists_its_landings_as_rows(self):
        rows = panel.reviews_screen(_read([
            _header("s1"), {**_header("s2"), "counts": NONE}]))["clear"]["periods"][0]["landings"]
        assert rows == [
            {"id": "K|s1", "title": "Ship", "line": "Heap · landed 1 h ago · 1 rule judged"},
            {"id": "K|s2", "title": "Ship",
             "line": "Heap · landed 1 h ago · No rule applied to this change"}]


# -- the verdicts (oracle/panel, oracle/reviews) -------------------------------------------------


class TestTheVerdicts:
    def test_what_did_not_pass_then_what_passed_by_title(self):
        shown = panel.landing_verdicts([
            _raw("a.one", title="One", note="fine", agent="judge", model="m"),
            _raw("b.two", "fail", title="Two", note="late",
                 citations=[{"path": "src/a.py", "lines": [3, 9]}], read=["docs/a.rst"]),
            _raw("c.three", "na", title="Three", na_condition="no_executable_change"),
            _raw("d.four", title="Four")])
        failed = shown["failed"]
        assert (failed["heading"], failed["shown"], failed["more"]) == ("Did not pass", 1, None)
        assert [(c["title"], c["status"], c["note"]) for c in failed["cards"]] == [
            ("Two", "Fail", "late")]
        assert failed["cards"][0]["evidence"] == ["src/a.py 3-9", "Read: docs/a.rst"]
        assert shown["passed"]["heading"] == "Passed · 2, not applicable · 1"
        assert [(r["title"], r["status"], r["tone"]) for r in shown["passed"]["rows"]] == [
            ("One", "Pass", "live"), ("Four", "Pass", "live"),
            ("Three", "Not applicable", "idle")]
        assert shown["passed"]["rows"][0]["lines"] == ["Judged by judge"]

    def test_why_a_rule_does_not_apply_is_said_in_words(self):
        view = _raw("c.three", "na", na_condition="no_executable_change")
        assert view["na"] == "no_executable_change" and view["evidence"] == []
        row = panel.landing_verdicts([view])["passed"]["rows"][0]
        assert row["lines"] == ["Does not apply: no executable change."]

    @pytest.mark.parametrize(("statuses", "heading"), [
        (["pass"], "Passed · 1"), (["na", "na"], "Not applicable · 2"),
        (["na", "pass"], "Passed · 1, not applicable · 1")])
    def test_the_heading_claims_no_pass_it_has_not(self, statuses, heading):
        shown = panel.landing_verdicts([_raw(f"r.{n}", s) for n, s in enumerate(statuses)])
        assert shown["passed"]["heading"] == heading

    def test_nothing_judged_draws_no_group(self):
        assert panel.landing_verdicts([]) == {
            "failed": None, "passed": None, "offered": False, "technical": []}

    def test_past_three_fails_fold(self):
        failed = panel.landing_verdicts([_raw(f"r.{n}", "fail") for n in range(5)])["failed"]
        assert (len(failed["cards"]), failed["shown"], failed["more"]) == (5, 3, "2 more")

    def test_ids_stamps_and_what_an_earlier_verdict_cited_are_technical(self):
        shown = panel.landing_verdicts([
            _raw("a.one", "fail", title="One", superseded=True, note="two handles",
                 citations=[{"path": "src/a.py", "lines": [3, 9]}]),
            _raw("a.one", title="One", agent="judge", model="m"),
            _raw("gone.rule")])
        assert shown["failed"] is None
        assert shown["passed"]["heading"] == "Passed · 2"
        one, gone = shown["passed"]["rows"]
        assert one["lines"] == ["Judged by judge",
                                "An earlier verdict, judged again since: Fail. two handles"]
        assert gone["title"] == "gone.rule" and gone["lines"] == []
        assert shown["technical"] == [
            "One: rule a.one · judged again since · Not stamped · src/a.py 3-9",
            "One: rule a.one · Judged by judge on m", "Rule gone.rule · Not stamped"]

    def test_an_earlier_verdict_with_no_note(self):
        rows = panel.landing_verdicts([_raw("a", "fail", superseded=True), _raw("a")])["passed"]
        assert rows["rows"][0]["lines"] == ["An earlier verdict, judged again since: Fail."]

    def test_the_users_own_fail_says_so(self):
        card = panel.landing_verdicts([_raw("a", "fail", overturned="pass")])["failed"]["cards"][0]
        assert card["lines"] == ["Overturned by the user"]

    def test_a_row_carries_the_key_the_read_offers(self):
        views = [_raw("a", "fail"), _raw("solid.open-closed")]
        shown = panel.landing_verdicts(views, [None, KEY])
        assert shown["offered"] is True
        assert shown["passed"]["rows"][0]["overturn"] == KEY
        assert panel.landing_verdicts(views)["offered"] is False


# -- the real script (oracle/webpage) ------------------------------------------------------------

page = pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")

_HEADER = {**_header("s1", why=[FAIL, RULING]), "commit": COMMIT, "counts": MIXED}
_READ = _read([_HEADER, _header("s2", key="O", project="Other", at=NOW - 7200)])
_VIEWS = [
    _raw("solid.open-closed", title="Open/closed", note="<b>a</b> new strategy",
         citations=[{"path": "src/a.py", "lines": [3, 9]}], agent="judge", model="m"),
    _raw("docs.design-before-code", "fail", title="Docs first", note="docs after code",
         citations=[{"path": "docs/a.rst", "lines": [1, 2]}]),
    _raw("solid.liskov-substitution", title="Liskov"),
    _raw("patterns.named", "na", title="Patterns", na_condition="no_new_abstraction"),
]
_ANSWER = {"id": "K|s1", **panel.landing_verdicts(_VIEWS, [KEY, None, None, None])}
_ANSWERS = {"/api/state": [200, _state(_READ)], "/api/review": [200, _ANSWER]}

_OPEN = _OPEN_REVIEWS + r"""
  withClass(screen(), "review-card")[0].fire("click");
  await settle();
"""
_OPEN_PASS = _OPEN + r"""
  const row = withClass(screen(), "verdict-row")[0];
  row.open = true;
  row.fire("toggle");
  await settle();
"""


@page
class TestTheWaysInAndBack:
    def test_a_worth_a_look_card_opens_the_landing_and_back_returns_to_reviews(self):
        result = _run(_ANSWERS, _OPEN + r"""
  const opened = {title: texts(screen(), "detail-title"), kicker: texts(screen(), "kicker"),
                  back: texts(screen(), "back"), state: history.state,
                  fetched: fetched.filter((u) => u.startsWith("/api/review"))};
  withClass(screen(), "back")[0].fire("click");
  await settle();
  say({opened: opened, title: texts(screen(), "detail-title")});""")
        assert result["opened"] == {
            "title": ["Ship"], "kicker": ["Heap · landed 1 h ago"], "back": ["Reviews"],
            "state": {"screen": "landing", "key": "K|s1"},
            "fetched": ["/api/review?id=K%7Cs1"]}
        assert result["title"] == ["Reviews"]

    def test_a_periods_row_opens_it_and_back_finds_the_place_as_it_was_left(self):
        named = [_header(f"n{n}", at=NOW - n * 60, why=[FAIL]) for n in range(1, 6)]
        state = _state(_read([*named, _header("s1")]))
        result = _run({"/api/state": [200, state], "/api/review": [200, _ANSWER]},
                      _OPEN_REVIEWS + r"""
  withClass(screen(), "more")[0].fire("click");
  await settle();
  const period = withClass(screen(), "period")[0];
  period.open = true;
  period.fire("toggle");
  await settle();
  const rows = texts(screen(), "landing-row");
  window.scrollY = 640;
  withClass(screen(), "landing-row")[0].fire("click");
  await settle();
  const opened = {title: texts(screen(), "kicker"), scroll: window.scrollY};
  withClass(screen(), "back")[0].fire("click");
  await settle();
  say({rows: rows, opened: opened, scroll: window.scrollY,
       cards: withClass(screen(), "review-card").length,
       open: withClass(screen(), "period")[0].open});""")
        assert result == {"rows": ["ShipHeap · landed 1 h ago · 1 rule judged"],
                          "opened": {"title": ["Heap · landed 1 h ago"], "scroll": 0},
                          "scroll": 640, "cards": 5, "open": True}

    def test_reviews_opened_anew_starts_at_the_top(self):
        result = _run(_ANSWERS, _OPEN_REVIEWS + r"""
  window.scrollY = 500;
  withClass(screen(), "back")[0].fire("click");
  await settle();
""" + _OPEN_REVIEWS + r"""
  say({scroll: window.scrollY});""")
        assert result["scroll"] == 0


@page
class TestTheScreen:
    def test_it_says_nothing_is_asked_and_what_did_not_pass_first(self):
        result = _run(_ANSWERS, _OPEN + r"""
  const card = withClass(screen(), "fail-card");
  say({
    chips: texts(screen(), "chip"),
    line: texts(screen(), "landing-line"),
    asked: texts(screen(), "landing-asked"),
    labels: texts(screen(), "section-label"),
    cards: card.map((c) => c.children.map((n) => n.textContent)),
    ruled: withClass(card[0], "said-needs").length,
    rows: texts(screen(), "verdict-summary"),
    quiet: texts(screen(), "landing-overturning"),
  });""")
        assert result["chips"] == ["1 fail", "2 pass", "1 not applicable", "Fail"]
        assert result["line"] == ["4 rules judged"]
        assert result["asked"] == [("Nothing is asked of you here. The work has landed, and "
                                    "nothing changes if you do nothing.")]
        assert result["labels"] == ["Did not pass", "Passed · 2, not applicable · 1"]
        assert result["cards"] == [[
            "Docs first", "Fail", "docs after code", "docs/a.rst 1-2",
            "The work landed under your ruling: an exception to a rule.",
            "A fail cannot be overturned: it already stands against the work."]]
        assert result["ruled"] == 1
        assert result["rows"] == ["Open/closedPass", "LiskovPass", "PatternsNot applicable"]
        assert result["quiet"] == [("Overturning files a follow-up with your note and puts it "
                                    "first on Heap's queue. Nothing else changes.")]

    def test_no_id_outside_technical_details(self):
        result = _run(_ANSWERS, _OPEN_PASS + r"""
  const technical = withClass(screen(), "disclosure").map((n) => n.textContent);
  const whole = screen().textContent;
  say({technical: technical, rest: whole.replace(technical[0], "")});""")
        assert result["technical"] == [(
            f"Technical detailsCommit {COMMIT}Session s1"
            "Open/closed: rule solid.open-closed · Judged by judge on m"
            "Docs first: rule docs.design-before-code · Not stamped"
            "Liskov: rule solid.liskov-substitution · Not stamped"
            "Patterns: rule patterns.named · Not stamped")]
        for hidden in (COMMIT[:7], "Session s1", "ship-s1", "solid.open-closed", "docs.design-before-code",
                       "Not stamped", "no_new_abstraction"):
            assert hidden not in result["rest"]

    def test_a_row_opens_in_place_to_a_card_and_stays_open_across_a_refresh(self):
        result = _run(_ANSWERS, _OPEN_PASS + r"""
  await refresh();
  const opened = withClass(screen(), "verdict-row").filter((n) => n.open);
  say({opened: opened.map((n) => n.className), rows: texts(screen(), "verdict-summary"),
       text: opened[0].textContent, buttons: texts(opened[0], "overturn-send"),
       placeholder: withClass(opened[0], "overturn-note-input")[0].attrs.placeholder,
       others: withClass(screen(), "overturn-send").length,
       reads: fetched.filter((u) => u.startsWith("/api/review")).length});""")
        assert result["opened"] == ["card verdict-row"]
        assert result["rows"] == ["Open/closedPass", "LiskovPass", "PatternsNot applicable"]
        assert result["text"] == (
            "Open/closedPass<b>a</b> new strategysrc/a.py 3-9Judged by judge"
            "Disagree? Say why, for the sessionOverturn…")
        assert result["buttons"] == ["Overturn…"] and result["others"] == 1
        assert result["placeholder"] == "1 to 280 characters"
        assert result["reads"] == 1

    def test_a_row_nothing_is_offered_on_has_no_field_and_closes_again(self):
        read_only = {**_ANSWER, **panel.landing_verdicts(_VIEWS)}
        result = _run({**_ANSWERS, "/api/review": [200, read_only]}, _OPEN_PASS + r"""
  const before = {fields: withClass(screen(), "overturn-note-input").length,
                  quiet: withClass(screen(), "landing-overturning").length};
  const again = withClass(screen(), "verdict-row")[0];
  again.open = false;
  again.fire("toggle");
  await settle();
  say({before: before, open: withClass(screen(), "verdict-row").filter((n) => n.open).length});""")
        assert result == {"before": {"fields": 0, "quiet": 0}, "open": 0}

    def test_past_three_fails_the_rest_fold_into_one_row(self):
        many = {"id": "K|s1", **panel.landing_verdicts(
            [_raw(f"r.{n}", "fail", title=f"R{n}") for n in range(5)])}
        result = _run({**_ANSWERS, "/api/review": [200, many]}, _OPEN + r"""
  const before = withClass(screen(), "fail-card").length;
  const more = withClass(screen(), "more")[0];
  const said = more.textContent;
  more.fire("click");
  await settle();
  say({before: before, said: said, after: withClass(screen(), "fail-card").length});""")
        assert result == {"before": 3, "said": "2 more", "after": 5}

    def test_a_landing_with_no_rule_to_judge_draws_no_group(self):
        state = _state(_read([{**_header("s1", why=[RULING]), "counts": NONE}]))
        none = {"id": "K|s1", **panel.landing_verdicts([])}
        result = _run({"/api/state": [200, state], "/api/review": [200, none]}, _OPEN + r"""
  say({line: texts(screen(), "landing-line"), labels: texts(screen(), "section-label"),
       said: texts(screen(), "said-needs"), chips: withClass(screen(), "chips").length});""")
        assert result == {
            "line": ["No rule applied to this change"], "labels": [], "chips": 0,
            "said": ["The work landed under your ruling: an exception to a rule."]}

    def test_reading_then_a_failed_read_said_and_read_again_on_the_next_opening(self):
        result = _run({**_ANSWERS, "/api/review": [503, {"error": "OSError: the disk"}]},
                      _OPEN_REVIEWS + r"""
  withClass(screen(), "review-card")[0].fire("click");
  const reading = texts(screen(), "quiet");
  await settle();
  const alert = find(screen(), (n) => n.attrs.role === "alert");
  withClass(screen(), "back")[0].fire("click");
  withClass(screen(), "review-card")[0].fire("click");
  await settle();
  say({reading: reading, alert: alert.textContent,
       reads: fetched.filter((u) => u.startsWith("/api/review")).length});""")
        assert result == {"reading": ["Reading…"], "reads": 2,
                          "alert": "Could not read the verdicts: OSError: the disk"}


@page
class TestALandingThatLeavesTheRead:
    def test_the_screen_stays_and_says_so_and_back_still_works(self):
        gone = _state(_read([_header("s2")]))
        result = _run(_ANSWERS, _OPEN + r"""
  answers["/api/state"] = [200, GONE];
  await refresh();
  const said = texts(screen(), "quiet");
  withClass(screen(), "back")[0].fire("click");
  await settle();
  say({said: said, title: texts(screen(), "detail-title")});""".replace(
            "GONE", json.dumps(gone)))
        assert result == {"said": ["This landing cannot be shown now. Nothing here waits for you.",
                                   "Landings are kept here for 14 days."],
                          "title": ["Reviews"]}

    def test_a_failed_read_says_why_and_the_next_one_draws_it_again(self):
        result = _run(_ANSWERS, _OPEN + r"""
  const held = answers["/api/state"];
  answers["/api/state"] = [200, FAILED];
  await refresh();
  const said = texts(screen(), "quiet");
  answers["/api/state"] = held;
  await refresh();
  say({said: said, title: texts(screen(), "detail-title")});""".replace(
            "FAILED", json.dumps(_state({"error": "OSError: gone"}))))
        assert result == {"said": ["The reviews cannot be read: OSError: gone",
                                   "This landing cannot be shown now. Nothing here waits for you."],
                          "title": ["Ship"]}

    def test_with_no_reader_it_is_the_overview(self):
        result = _run(_ANSWERS, _OPEN + r"""
  answers["/api/state"] = [200, NOREADER];
  await refresh();
  say({tiles: withClass(screen(), "tile").length});""".replace(
            "NOREADER", json.dumps(_state(None))))
        assert result["tiles"] == 4


@page
class TestTheNoteField:
    def test_a_draft_survives_a_refresh_while_it_is_typed_and_after(self):
        result = _run(_ANSWERS, _OPEN_PASS + r"""
  const field = withClass(screen(), "overturn-note-input")[0];
  field.fire("focus");
  field.value = "two handles";
  field.fire("input");
  await refresh();
  const held = withClass(screen(), "overturn-note-input")[0] === field;
  field.fire("blur");
  await refresh();
  const drawn = withClass(screen(), "overturn-note-input")[0];
  say({held: held, redrawn: drawn !== field, value: drawn.value});""")
        assert result == {"held": True, "redrawn": True, "value": "two handles"}

    def test_going_back_with_the_field_focused_draws_the_reviews_screen(self):
        result = _run(_ANSWERS, _OPEN_PASS + r"""
  withClass(screen(), "overturn-note-input")[0].fire("focus");
  history.back();
  await settle();
  say({title: texts(screen(), "detail-title"),
       cards: withClass(screen(), "review-card").length});""")
        assert result == {"title": ["Reviews"], "cards": 1}

    def test_cancelling_the_confirm_leaves_the_landing_as_it_was(self):
        confirm = {"row": KEY, "nonce": None, "refused": "no", "lines": [], "words": None}
        result = _run({**_ANSWERS, "/api/confirm": [200, confirm]}, _OPEN_PASS + r"""
  const field = withClass(screen(), "overturn-note-input")[0];
  field.value = "two handles";
  field.fire("input");
  withClass(screen(), "overturn-send")[0].fire("click");
  await settle();
  const shown = !sheet().hidden;
  find(sheet(), (n) => n.tagName === "BUTTON").fire("click");
  await settle();
  say({shown: shown, hidden: sheet().hidden, title: texts(screen(), "detail-title"),
       fetched: fetched.filter((u) => u.startsWith("/api/confirm")),
       value: withClass(screen(), "overturn-note-input")[0].value});""")
        assert result == {
            "shown": True, "hidden": True, "title": ["Ship"], "value": "two handles",
            "fetched": ["/api/confirm?row=" + urllib.parse.quote(KEY, safe="") + "&note="
                        + urllib.parse.quote("two handles", safe="")]}


class TestTheStyle:
    def test_the_boards_measures_from_the_pages_tokens(self):
        style = webpage._STYLE
        assert "details.verdict-row > summary { min-height: 56px;" in style
        assert ".group-failed .section-label { color: var(--accent-problem); }" in style
        assert ".state-live { color: var(--live); }" in style
        # ``.note`` sets a colour too, and comes later: the pair of classes wins.
        assert ".note.said-needs { color: var(--accent-needs); }" in style
        assert ".list-row.tap-row:not(:last-child) { border-bottom: 1px solid" in style
        for gone in ("review-summary", "review-body"):
            assert gone not in style
