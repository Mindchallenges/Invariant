"""Repro for BUG_196 -- see the work-item entry (invariant item show BUG_196).

It failed while the defect was live; the assertion is unchanged since.

Observed: a finished session's hand-over (``session next``) started an
unrelated, lower entry, though the next ranked entry waited only on the
entry that had just finished; the successor's prompt said it was passed over
because it "waits on <the finishing entry> (started)".

The test drives the hand-over's own choice through the real CLI,
``invariant session next --dry-run``, over a real project: its queue, its
session records and the oracle's chain ledger, the finishing session's
chained start being the ledger's ``current``. Only the limits seam is
replaced (no pause, no hold, no caps), as the suite's other dry-run test does.

Contract (docs/architecture/oracle.rst, "A finished session starts its
successor"): "A landed session hands over to the first runnable entry,
chosen as ``oracle next`` chooses one", and "the finished session's own
chained start, if it is the project's ``current``, is followed to its end by
the tick's own rules first (done, partial, failed or yielded ...), so its
entry is marked as the step would have marked it". The entry: "An entry that
waits only on the finishing entry is runnable for that hand-over ...
``session next --dry-run`` gives the same answer and writes nothing."

Asserted (the symptom): the entry the hand-over would start. Not asserted:
the suspected cause (that ``choose`` judges the waits before ``claim``
settles the finishing entry), nor how a fix settles it.
"""

from __future__ import annotations

import json

from test_adr_038_inc1 import (
    _domain,
    _json,
    _landed_session,
    _sessions,
    project,  # noqa: F401 - a fixture
)

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.manifest import Manifest
from invariant.oracle.home import oracle_home


def _no_limits(manifest, sid):
    return {"paused": None, "usage": None, "started_today": 0, "machine_live": 0,
            "machine_cap": None}


# Repro for BUG_196 -- see the work-item entry.
def test_BUG_196_hand_over_starts_the_entry_waiting_only_on_the_finishing_one(
        project, monkeypatch, capsys):  # noqa: F811 - the imported fixture
    # Q1's session: landed, its brief met, torn down.
    sid = _landed_session(project, monkeypatch)
    sessions = _sessions(project)
    domain = _domain(project)
    q1 = domain.add("the finished work")
    domain.mark(q1.id, "started", session=sid)
    sessions.record_brief(sid, "met", entry=q1.id)
    sessions.transition(sid, "torn_down", force=True, reason="test fixture")
    # Q2 waits only on Q1; Q3 waits on nothing and ranks below Q2.
    q2 = domain.add("the work that waits on it", waits_on=[q1.id])
    q3 = domain.add("unrelated lower work")
    assert [e.id for e in domain.list().entries] == [q1.id, q2.id, q3.id]
    # The oracle's ledger follows Q1's chained start, by Q1's session.
    key = str(Manifest.locate(project).state_root)
    ledger = oracle_home() / "oracle" / "chain.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(json.dumps({
        "version": 1, "next": 2, "notices": [],
        "projects": {key: {
            "current": {"id": "C1", "state": "running", "entry": q1.id,
                        "ref": "the finished work", "session": sid, "by": "session"},
            "starts": [{"id": "C1", "entry": q1.id, "ref": "the finished work",
                        "session": sid, "outcome": None}]}}}))
    monkeypatch.setattr(cli_main, "_hand_over_limits", _no_limits)

    assert main(["session", "next", "--id", sid, "--dry-run", "--json"]) == 0
    doc = _json(capsys)

    chosen = (doc["candidate"] or {}).get("entry")
    assert (doc["verdict"], chosen) == ("start", q2.id), (
        f"the hand-over for {q1.id}'s own session would start {chosen} "
        f"({doc['verdict']}), not {q2.id}, which waits only on {q1.id}; "
        f"reasons: {doc['reasons']}")
