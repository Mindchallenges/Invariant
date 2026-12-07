"""ADR-040 increment 3, D8: the Recent reviews feed on the page.

The real script against the fake document of ``test_oracle_webpage``, fed the
real view of ``oracle/panel``: the Reviews tile counts the landings this
browser has not opened; a card opened reads its verdicts and draws each in the
verdict card's inset; opening marks it in the browser's own storage, so the
count and the card's "New" chip clear and nothing is posted; a failed verdict
read is a problem inset and the next opening reads again; each project's
Chain screen shows its own cards; a failed read is said in the section.
"""

from __future__ import annotations

import json
import subprocess

import pytest
from test_oracle_web import ENGINE, _script
from test_oracle_webpage import _HELPERS, _PRELUDE

from invariant.oracle import panel, reviews

pytestmark = pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")

NOW = 1_792_640_000.0

_VERDICTS = [
    {"rule": "solid.open-closed", "status": "pass", "note": "a new strategy",
     "citations": [{"path": "src/a.py", "lines": [3, 9]}], "tests": [],
     "na_condition": None, "agent": "guideline-judge", "model": "model-x"},
    {"rule": "docs.design-before-code", "status": "fail", "note": "<b>docs</b> after code",
     "citations": [], "tests": [], "na_condition": None},
]

_STORAGE = r"""
const stored = {};
globalThis.localStorage = {
  getItem: (k) => (k in stored ? stored[k] : null),
  setItem: (k, v) => { stored[k] = String(v); },
};
"""


def _header(sid, key="K", project="Heap", at=NOW - 3600):
    return {"id": f"{key}|{sid}", "session": sid, "name": f"ship-{sid}",
            "commit": "0123456789abcdef", "at": at,
            "counts": {"pass": 1, "fail": 1, "na": 0, "total": 2},
            "project": project, "project_key": key}


def _state(read, chain=False):
    document = {"now": NOW, "projects": [{"project": {"key": "K", "name": "Heap", "root": "/r"},
                                          "rows": []}]}
    view = panel.view(document, reviews=read)
    if chain:
        view["projects"] = [{"id": "K", "name": "Heap", "line": "", "chain": "Idle"}]
        view["chain"] = {"projects": {"K": {
            "kicker": "Chain", "title": "Heap", "chips": [], "going_on": ["Idle."],
            "control": None, "now": None, "proposed": [], "queue": [], "empty": "",
            "recent": [], "technical": {"lines": []}}}}
    return {"document": {}, "view": view,
            "freshness": {"age": 1.0, "interval": 5, "stale_after": 15, "banner": ""},
            "jobs": []}


_READ = {"now": NOW, "days": 14, "errors": [],
         "landings": [_header("s1"), _header("s2", key="O", project="Other", at=NOW - 7200)]}
_ANSWER = {"id": "K|s1", "verdicts": panel.review_verdicts(
    [reviews.verdict_view(v) for v in _VERDICTS])}


def _run(answers: dict, case: str, seen=None, storage=True) -> dict:
    seed = (f"stored[{json.dumps('invariant-oracle-reviews-seen')}] = "
            f"{json.dumps(json.dumps(seen))};\n") if seen is not None else ""
    harness = (_PRELUDE + (_STORAGE if storage else "") + seed + f"answers = {json.dumps(answers)};\n" + _script()
               + _HELPERS + "(async () => {\n  await settle();\n" + case
               + "\n})().catch((err) => say({harness_error: String(err), "
                 "stack: String(err.stack)}));\n")
    out = subprocess.run([*ENGINE, harness], capture_output=True, text=True, timeout=60,
                         check=False)
    assert out.returncode == 0, out.stderr
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert "harness_error" not in result, result
    return result


_OPEN_FIRST = r"""
  const card = withClass(screen(), "review-card")[0];
  card.open = true;
  card.fire("toggle");
  await settle();
"""


class TestTheFeed:
    def test_the_tile_counts_the_unopened_and_the_section_lists_every_card(self):
        result = _run({"/api/state": [200, _state(_READ)]}, r"""
  say({
    tiles: texts(screen(), "tile"),
    href: withClass(screen(), "tile-reviews")[0].attrs.href,
    heading: texts(screen(), "section-label"),
    titles: texts(screen(), "review-title"),
    lines: texts(screen(), "review-line"),
    fresh: texts(screen(), "review-new"),
    section: find(screen(), (n) => n.attrs.id === "reviews") !== null,
  });""")
        assert result["tiles"][-1] == "2Reviews"
        assert result["href"] == "#reviews"
        assert "Recent reviews" in result["heading"]
        assert result["titles"] == ["ship-s1", "ship-s2"]
        assert result["lines"] == ["Commit 0123456789ab · 2 verdicts · 1 fail"] * 2
        assert result["fresh"] == ["New", "New"]
        assert result["section"] is True

    def test_a_card_seen_before_is_not_counted(self):
        result = _run({"/api/state": [200, _state(_READ)]}, r"""
  say({tiles: texts(screen(), "tile"), fresh: texts(screen(), "review-new")});""",
                      seen=["K|s1"])
        assert result["tiles"][-1] == "1Reviews"
        assert result["fresh"] == ["New"]

    def test_opening_a_card_reads_its_verdicts_and_marks_it_seen(self):
        result = _run({"/api/state": [200, _state(_READ)], "/api/review": [200, _ANSWER]},
                      _OPEN_FIRST + r"""
  say({
    fetched: fetched.filter((u) => u.startsWith("/api/review")),
    posted: posted.length,
    heads: texts(screen(), "inset-head"),
    judged: texts(screen(), "review-judged"),
    notes: texts(withClass(screen(), "review-card")[0], "note"),
    tiles: texts(screen(), "tile"),
    fresh: texts(screen(), "review-new"),
    stored: JSON.parse(stored["invariant-oracle-reviews-seen"]),
    open: withClass(screen(), "review-card")[0].open,
  });""")
        assert result["fetched"] == ["/api/review?id=K%7Cs1"]
        assert result["posted"] == 0
        assert result["heads"] == ["solid.open-closed · pass", "docs.design-before-code · fail"]
        assert result["judged"] == ["Judged by guideline-judge on model-x", "Not stamped"]
        assert "<b>docs</b> after code" in result["notes"]
        assert result["tiles"][-1] == "1Reviews"
        assert result["fresh"] == ["New"]
        assert result["stored"] == ["K|s1"]
        assert result["open"] is True

    def test_an_open_card_stays_open_and_read_across_a_refresh(self):
        result = _run({"/api/state": [200, _state(_READ)], "/api/review": [200, _ANSWER]},
                      _OPEN_FIRST + r"""
  await refresh();
  say({
    open: withClass(screen(), "review-card")[0].open,
    heads: texts(screen(), "inset-head").length,
    reads: fetched.filter((u) => u.startsWith("/api/review")).length,
  });""")
        assert result == {"open": True, "heads": 2, "reads": 1}

    def test_a_failed_verdict_read_is_said_and_read_again_on_the_next_opening(self):
        result = _run({"/api/state": [200, _state(_READ)],
                       "/api/review": [503, {"error": "OSError: the disk"}]}, _OPEN_FIRST + r"""
  const alert = find(screen(), (n) => n.attrs.role === "alert");
  const again = withClass(screen(), "review-card")[0];
  again.open = false;
  again.fire("toggle");
  again.open = true;
  again.fire("toggle");
  await settle();
  say({alert: alert && alert.textContent,
       reads: fetched.filter((u) => u.startsWith("/api/review")).length});""")
        assert result["alert"] == "Could not read the verdicts: OSError: the disk"
        assert result["reads"] == 2

    def test_a_failed_read_is_said_in_the_section(self):
        result = _run({"/api/state": [200, _state({"error": "OSError: gone"})]}, r"""
  say({said: texts(screen(), "reviews-said"), tiles: texts(screen(), "tile")});""")
        assert result["said"] == ["The reviews cannot be read: OSError: gone"]
        assert result["tiles"][-1] == "0Reviews"

    def test_an_empty_window_and_an_unreadable_project(self):
        read = {"now": NOW, "days": 7, "landings": [],
                "errors": [{"project": "Heap", "error": "boom"}]}
        result = _run({"/api/state": [200, _state(read)]}, r"""
  say({said: texts(screen(), "reviews-said")});""")
        assert result["said"] == ["Heap: the reviews cannot be read: boom",
                                  "No landings in the last 7 days."]

    def test_without_storage_the_count_lasts_the_pages_life(self):
        result = _run({"/api/state": [200, _state(_READ)], "/api/review": [200, _ANSWER]},
                      _OPEN_FIRST + r"""
  say({tiles: texts(screen(), "tile")});""", storage=False)
        assert result["tiles"][-1] == "1Reviews"


class TestTheStrip:
    """The strip draws a tile from what it carries, never from its id
    (``solid.open-closed``): any tile with card ids counts the unopened ones,
    any tile naming a screen opens it."""

    def test_any_tile_carrying_card_ids_counts_the_unopened_ones(self):
        state = _state(_READ)
        state["view"]["tiles"].append({"id": "later", "label": "Later", "count": 9,
                                       "href": "#later", "unseen": ["K|s1", "O|s2"]})
        result = _run({"/api/state": [200, state]}, r"""
  say({tiles: texts(screen(), "tile")});""", seen=["K|s1"])
        assert result["tiles"][-2:] == ["1Reviews", "1Later"]

    def test_any_tile_naming_a_screen_opens_it(self):
        state = _state(_READ)
        state["view"]["tiles"].append({"id": "later", "label": "Later", "count": 0,
                                       "href": "#later", "opens": "leftovers"})
        result = _run({"/api/state": [200, state]}, r"""
  let prevented = false;
  withClass(screen(), "tile-later")[0].fire("click", {preventDefault() { prevented = true; }});
  say({prevented: prevented, title: texts(screen(), "detail-title")});""")
        assert result == {"prevented": True, "title": ["Leftovers"]}


class TestTheChainScreen:
    def test_a_projects_chain_screen_shows_its_own_cards(self):
        result = _run({"/api/state": [200, _state(_READ, chain=True)]}, r"""
  withClass(screen(), "chain-open")[0].fire("click");
  await settle();
  say({titles: texts(screen(), "review-title"),
       labels: texts(screen(), "section-label")});""")
        assert result["titles"] == ["ship-s1"]
        assert "Recent reviews" in result["labels"]
