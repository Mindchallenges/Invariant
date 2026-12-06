"""Repro for BUG_168 — see the work-item entry (invariant item show BUG_168).

Observed: a stale background ledger entry that was never closed held a final
landing "ongoing" for ever, so the landed window never ended itself and the
chain never went on.

Asserted: the symptom, end to end through every reader that still reads the
ledger after a landing. A landed window whose attention record carries one
open background agent entry, with no completion ever reported, is scanned
as the oracle scans it (``recommend.assess`` over a ``scan.Row`` whose
``last_activity`` the scan derives from the record's write time), and the
chain step follows that landing as ``ongoing`` (the outcome an older record
carries). While the host was heard from within ``stuck_minutes`` the entry
holds the landing and the panel's background count; once it has been quiet
past ``stuck_minutes`` the landing is let go and nothing reads background
(docs/architecture/oracle.rst, "Background work": the ledger "lapses once
the host has been quiet for ``stuck_minutes`` (20)").

Not asserted: the suspected cause (``host_close`` passing no last-activity
time to ``turn_state``); since ADR-031 ruling 14 the landing closer reads no
ledger at all, which test_adr_031_landing_closer pins.
"""

from __future__ import annotations

from test_adr_031_inc2 import (
    KEY,
    LANDED,
    MIN,
    NAME,
    NOON,
    Hands,
    _iso,
    _landed,
    _names,
    _state,
    home,  # noqa: F401 - the fixture
    record,
)

from invariant.oracle.index import ProjectEntry
from invariant.oracle.recommend import assess
from invariant.oracle.scan import ROW_HOST, HostView, ProjectSnapshot, Row
from invariant.oracle.signals import Thresholds

#: The one background agent the window launched and never heard back from.
STALE_LEDGER = {"a1": {"kind": "agent", "since": _iso(NOON - 2 * MIN)}}


def _scanned(now: float, last_activity: float) -> dict:
    """The oracle's document for the landed window, as the scan and assess build it."""
    view = HostView(
        host_session_id="h1", current=True, pid=4242, alive=True, launched_name=NAME,
        tty="ttys004", process_start="x", attention_written=last_activity,
        attention={"host_session_id": "h1", "pid": 4242, "turn": "ended", "prompts": 4,
                   "prompted": _iso(LANDED - 600), "waiting": None, "ended": False,
                   "background": dict(STALE_LEDGER)},
    )
    row = Row(kind=ROW_HOST, project=KEY, project_name="demo", root="/work/demo",
              hosts=[view], last_activity=last_activity)
    entry = ProjectEntry(key=KEY, root="/work/demo", name="demo", via="manual")
    return assess([ProjectSnapshot(project=entry, rows=[row], scanned_at=now)], now)


def test_BUG_168_a_stale_never_closed_ledger_entry_lapses_and_lets_the_landing_go(home):  # noqa: F811
    lapse = Thresholds().stuck_minutes * MIN
    hands = Hands()
    step, holder = _landed(home, hands, record())
    holder["landing"] = record(outcome="ongoing")

    # heard from a minute ago: the open entry is background work and holds the landing
    fresh = _scanned(NOON + MIN, NOON)
    assert fresh["projects"][0]["rows"][0]["turn_state"] == "background"
    step.step(fresh, NOON + MIN)
    assert _state(home)["landed"]["state"] == "ongoing"

    # quiet past stuck_minutes, the entry never closed: nothing reads background,
    # and the landing is let go instead of reading ongoing for ever
    later = NOON + lapse + MIN
    stale = _scanned(later, NOON)
    row = stale["projects"][0]["rows"][0]
    assert (row["turn_state"], row["background"]) == ("idle", None)
    actions = step.step(stale, later)
    assert "work finished" in _names(actions)
    state = _state(home)
    assert state["landed"] is None and state["kept"][0]["why"] == "ongoing"
