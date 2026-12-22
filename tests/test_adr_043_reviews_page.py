"""ADR-043 increment 3 (D1, D5): the "Nothing here needs you" list and the
Reviews screen on the page.

The real script against the fake document of ``test_oracle_webpage``, fed the
real view of ``oracle/panel``: the strip is four tiles and has no Reviews
tile; the list after Projects holds the Reviews and Leftovers rows, each
opening its screen; the Reviews screen names the landings worth a look,
folds past three and counts the rest by period, each opening to its landings
(a landing's own screen is ``test_adr_043_landing``'s); nothing is kept in the
browser's storage; the Chain screen's review cards give way to one Reviews row.
"""

from __future__ import annotations

import json
import subprocess

import pytest
from test_oracle_web import ENGINE, _script
from test_oracle_webpage import _HELPERS, _PRELUDE

from invariant.oracle import panel

pytestmark = pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")

NOW = 1_792_640_000.0

_STORAGE = r"""
const stored = {};
globalThis.localStorage = {
  getItem: (k) => (k in stored ? stored[k] : null),
  setItem: (k, v) => { stored[k] = String(v); },
};
"""

FAIL = {"kind": "fail", "n": 1}


def _header(sid, key="K", project="Heap", at=NOW - 3600, why=()):
    return {"id": f"{key}|{sid}", "session": sid, "name": f"ship-{sid}",
            "commit": "0123456789abcdef", "at": at, "no_commit": None,
            "counts": {"pass": 1, "fail": 0, "na": 0, "total": 1}, "why": list(why),
            "project": project, "project_key": key}


def _state(read, chain=False, leftovers=False):
    rows = []
    if leftovers:
        rows = [{"kind": "host", "session_id": None, "name": None, "signals": [],
                 "hosts": [{"id": "9c1e02aa-0000-0000-0000-000000000000", "alive": True}]}]
    document = {"now": NOW, "projects": [{"project": {"key": "K", "name": "Heap", "root": "/r"},
                                          "rows": rows}]}
    view = panel.view(document, reviews=read)
    if chain:
        view["projects"] = [{"id": "K", "name": "Heap", "line": "", "chain": "Idle"}]
        view["chain"] = {"projects": {"K": {
            "kicker": "Chain", "title": "Heap", "chips": [], "going_on": ["Idle."],
            "control": None, "now_cards": {"cards": [], "shown": 0, "more": None},
            "proposed": [], "queue": [], "empty": "",
            "recent": [], "technical": {"lines": []}}}}
    return {"document": {}, "view": view,
            "freshness": {"age": 1.0, "interval": 5, "stale_after": 15, "banner": ""},
            "jobs": []}


def _read(landings, days=14):
    return {"now": NOW, "days": days, "kept_since": "2026-12-08", "errors": [],
            "landings": landings}


_READ = _read([_header("s1", why=[FAIL]), _header("s2", key="O", project="Other",
                                                  at=NOW - 7200)])
def _run(answers: dict, case: str) -> dict:
    harness = (_PRELUDE + _STORAGE + f"answers = {json.dumps(answers)};\n" + _script()
               + _HELPERS + "(async () => {\n  await settle();\n" + case
               + "\n})().catch((err) => say({harness_error: String(err), "
                 "stack: String(err.stack)}));\n")
    out = subprocess.run([*ENGINE, harness], capture_output=True, text=True, timeout=60,
                         check=False)
    assert out.returncode == 0, out.stderr
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert "harness_error" not in result, result
    return result


_OPEN_REVIEWS = r"""
  find(screen(), (n) => n.className === "list-row tap-row info-row"
                         && n.textContent.startsWith("Reviews")).fire("click");
  await settle();
"""


class TestTheOverview:
    def test_four_tiles_and_the_list_after_projects(self):
        result = _run({"/api/state": [200, _state(_READ, leftovers=True)]}, r"""
  say({
    tiles: texts(screen(), "tile"),
    heading: texts(screen(), "info-heading"),
    rows: texts(screen(), "info-row"),
    cards: withClass(screen(), "review-card").length,
    leftoversCard: withClass(screen(), "leftovers-card").length,
    stored: Object.keys(stored),
  });""")
        assert result["tiles"] == ["0Need you", "0Problems", "0Working", "1Leftovers"]
        assert result["heading"] == ["Nothing here needs you"]
        assert result["rows"] == ["Reviews2 landings in 14 days · 1 worth a look",
                                  "Leftovers1 Claude window with no session"]
        assert result["cards"] == 0 and result["leftoversCard"] == 0
        assert result["stored"] == []

    def test_each_row_opens_its_screen(self):
        result = _run({"/api/state": [200, _state(_READ, leftovers=True)]}, _OPEN_REVIEWS + r"""
  const reviews = {kicker: texts(screen(), "kicker"), title: texts(screen(), "detail-title")};
  find(screen(), (n) => n.className === "back").fire("click");
  await settle();
  find(screen(), (n) => n.className === "list-row tap-row info-row"
                         && n.textContent.startsWith("Leftovers")).fire("click");
  await settle();
  say({reviews: reviews, leftovers: texts(screen(), "detail-title")});""")
        assert result["reviews"] == {"kicker": ["Nothing here needs you"], "title": ["Reviews"]}
        assert result["leftovers"] == ["Leftovers"]

    def test_no_reader_no_reviews_row_and_no_row_no_list(self):
        result = _run({"/api/state": [200, _state(None)]}, r"""
  say({heading: texts(screen(), "info-heading")});""")
        assert result["heading"] == []


class TestTheReviewsScreen:
    def test_worth_a_look_all_clear_and_the_kept_line(self):
        result = _run({"/api/state": [200, _state(_READ)]}, _OPEN_REVIEWS + r"""
  say({
    intro: texts(screen(), "reviews-intro"),
    labels: texts(screen(), "section-label"),
    titles: texts(screen(), "review-title"),
    chips: texts(screen(), "review-chip"),
    notes: texts(screen(), "review-line"),
    periods: texts(screen(), "period-summary"),
    kept: texts(screen(), "reviews-kept"),
  });""")
        assert "Nothing here waits for you" in result["intro"][0]
        assert result["labels"] == ["Worth a look · 1", "All clear · 1"]
        assert result["titles"] == ["Ship"]
        assert result["chips"] == ["Landed with 1 fail"]
        assert result["notes"] == ["A rule did not pass, and the work landed."]
        assert result["periods"] == ["Today1 landing · it passed"]
        assert result["kept"] == ["Landings are kept here for 14 days."]

    def test_past_three_fold_into_more_which_shows_the_rest(self):
        named = [_header(f"s{n}", at=NOW - n * 60, why=[FAIL]) for n in range(1, 6)]
        result = _run({"/api/state": [200, _state(_read(named))]}, _OPEN_REVIEWS + r"""
  const before = withClass(screen(), "review-card").length;
  const more = withClass(screen(), "more")[0];
  const said = more.textContent;
  more.fire("click");
  await settle();
  say({before: before, said: said, after: withClass(screen(), "review-card").length,
       more: withClass(screen(), "more").length});""")
        assert result == {"before": 3, "said": "2 more", "after": 5, "more": 0}

    def test_a_period_opens_to_its_landings_as_rows(self):
        result = _run({"/api/state": [200, _state(_read([_header("s1")]))]},
                      _OPEN_REVIEWS + r"""
  const shut = withClass(screen(), "landing-row").length;
  const period = withClass(screen(), "period")[0];
  period.open = true;
  period.fire("toggle");
  await settle();
  say({shut: shut, rows: texts(screen(), "landing-row"), stored: Object.keys(stored)});""")
        assert result == {"shut": 0, "stored": [],
                          "rows": ["ShipHeap · landed 1 h ago · 1 rule judged"]}

    def test_a_failed_read_the_quiet_card_and_an_empty_window(self):
        failed = _run({"/api/state": [200, _state({"error": "OSError: gone"})]},
                      _OPEN_REVIEWS + r"""
  say({said: texts(screen(), "reviews-said"), labels: texts(screen(), "section-label")});""")
        assert failed == {"said": ["The reviews cannot be read: OSError: gone"], "labels": []}
        old = {**_header("s1"), "commit": None, "no_commit": "before"}
        quiet = _run({"/api/state": [200, _state(_read([old]))]}, _OPEN_REVIEWS + r"""
  say({quiet: texts(screen(), "reviews-quiet")});""")
        assert quiet["quiet"] == [
            "1 landed before 8 December 2026, when invariant began keeping the landed commit."]
        empty = _run({"/api/state": [200, _state(_read([], days=7))]}, _OPEN_REVIEWS + r"""
  say({said: texts(screen(), "reviews-said"), kept: texts(screen(), "reviews-kept")});""")
        assert empty == {"said": ["No landings in the last 7 days."],
                         "kept": ["Landings are kept here for 7 days."]}

    def test_the_screen_goes_back_to_the_overview_when_the_read_goes(self):
        gone = _state(None)
        result = _run({"/api/state": [200, _state(_READ)]}, _OPEN_REVIEWS + r"""
  const before = texts(screen(), "detail-title");
  answers["/api/state"] = [200, GONE];
  await refresh();
  say({before: before, after: texts(screen(), "detail-title"),
       tiles: withClass(screen(), "tile").length});""".replace("GONE", json.dumps(gone)))
        assert result == {"before": ["Reviews"], "after": [], "tiles": 4}


class TestTheChainScreen:
    def test_one_reviews_row_in_place_of_the_cards(self):
        result = _run({"/api/state": [200, _state(_READ, chain=True)]}, r"""
  withClass(screen(), "chain-open")[0].fire("click");
  await settle();
  const cards = withClass(screen(), "review-card").length;
  const row = withClass(screen(), "info-row");
  row[0].fire("click");
  await settle();
  say({cards: cards, row: row.map((n) => n.textContent),
       title: texts(screen(), "detail-title")});""")
        assert result["cards"] == 0
        assert result["row"] == ["Reviews2 landings in 14 days · 1 worth a look"]
        assert result["title"] == ["Reviews"]


class TestTheStrip:
    def test_any_tile_naming_a_screen_opens_it(self):
        state = _state(_READ)
        state["view"]["tiles"].append({"id": "later", "label": "Later", "count": 0,
                                       "href": "#later", "opens": "leftovers"})
        result = _run({"/api/state": [200, state]}, r"""
  let prevented = false;
  const tiles = texts(screen(), "tile");
  withClass(screen(), "tile-later")[0].fire("click", {preventDefault() { prevented = true; }});
  say({prevented: prevented, title: texts(screen(), "detail-title"), tiles: tiles});""")
        assert result["prevented"] is True and result["title"] == ["Leftovers"]
        assert result["tiles"][-1] == "0Later"
