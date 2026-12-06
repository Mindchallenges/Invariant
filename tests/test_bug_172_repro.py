"""Repro for BUG_172 — see the work-item entry.

Fails while the defect is live. When the fix lands, delete the
expected-failure wrappers; the assertions must then pass unchanged.

Two symptoms, one test each:

1. A chained queue entry whose session lands only part of its brief, with
   nothing on the queue carrying the rest, is marked ``done`` by the chain
   step (COMP_ORACLE_CHAINSTEP, the done transition after teardown).
2. An accepted decision record listing build increments, none of which is on
   the queue or the backlog, passes every gate on the way to the landing,
   even with a commit message claiming "increments queued".

Neither test asserts a mechanism: (1) asks only that the entry is not done
unless queued work carries the rest; (2) asks only that some gate on the
landing blocks and names the unqueued increments.
"""

from __future__ import annotations

import time
from pathlib import Path

from test_adr_018_decisions import green_with, toy, with_index  # noqa: F401 - fixture
from test_adr_018_docs_build import build, commit, ctx, git, worktree, write

from invariant.core.machines import load_pipeline_machine
from invariant.core.manifest import Manifest
from invariant.core.queue import QUEUED, STARTED
from invariant.core.rules import evaluate
from invariant.core.store import JsonStore
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.queue import QueueDomain
from invariant.domains.session import SessionDomain
from invariant.oracle import chain
from invariant.oracle.chainstep import ChainHands, ChainStep

NOON = time.mktime((2026, 11, 27, 12, 0, 0, 0, 0, -1))

BRIEF = (
    "Move the queue into the store: set records.queue to store, carry the "
    "existing entries over with their ids and states, and prove a queue write "
    "leaves the main checkout clean."
)


def _queue(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


def _hands(root: Path, launched: list) -> ChainHands:
    """The CLI's queue hands against the real queue; the launch is recorded only."""

    def start(key, label, prompt, entry=None):
        launched.append((label, prompt))
        return {"name": f"demo-{label}", "pid": 4242}

    return ChainHands(
        start=start,
        begin=lambda key, entry, ref: _queue(root).begin(entry, ref),
        mark=lambda key, entry, state, session=None, reason=None: _queue(root).mark(
            entry, state, session, reason),
        fail=lambda key, entry, reason: _queue(root).fail(entry, reason),
    )


def _doc(root: Path, rows=()) -> dict:
    return {"projects": [{"project": {"key": str(root), "name": "demo", "root": str(root)},
                          "rows": list(rows)}]}


def test_BUG_172_partial_landing_does_not_mark_the_entry_done(project, monkeypatch, tmp_path):
    monkeypatch.chdir(project)
    root = project
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Test")
    commit(root, "init")
    queued = _queue(root).add("Move the queue into the store", brief=BRIEF)
    assert queued.id == "Q1"

    launched: list = []
    step = ChainStep(tmp_path / "oracle-home", _hands(root, launched), None,
                     log=lambda message: None)

    # The user starts Q1 (ADR-038 increment 2: the step starts nothing itself) ...
    inputs = chain.read_inputs(str(root))
    step.start_now(_doc(root)["projects"][0]["project"]["key"], "demo", str(root),
                   chain.entry_candidate(inputs.queue.entries[0]), inputs.settings, NOON)
    assert launched, "the chain did not start Q1"
    assert _queue(root).list().entries[0].state == STARTED

    # ... its window starts a session, which binds ...
    sessions = SessionDomain(Manifest.locate(root))
    session = sessions.start("decide-the-queue-move")
    row = {"kind": "session", "session_id": session.id, "name": session.name,
           "state": "working",
           "hosts": [{"host_session_id": "h1", "launched_name": "demo-Move the queue into th",
                      "pid": 4242, "alive": True}]}
    step.step(_doc(root, [row]), NOON + 30)
    assert _queue(root).list().entries[0].session == session.id

    # ... writes its own plan with one deliverable (the decision record, a
    # third of the brief), completes it, lands it and is torn down. Nothing
    # else is queued: the rest of the brief is carried by nothing.
    landed = sessions.get(session.id)
    landed.plan = [{"n": 1, "title": "Write and accept the decision record",
                    "done": True, "done_at": NOON + 40}]
    landed.state = "torn_down"
    sessions._save(landed)

    step.step(_doc(root), NOON + 60)

    entries = _queue(root).list().entries
    q1 = next(e for e in entries if e.id == "Q1")
    carriers = [e for e in entries if e.id != "Q1" and e.state == QUEUED]
    # Symptom: Q1 reads "done" with no queued entry carrying the rest.
    assert q1.state != "done" or carriers, (
        f"Q1 marked {q1.state!r} after a landing that delivered part of its brief, "
        f"with nothing queued carrying the rest (queue: "
        f"{[(e.id, e.ref, e.state) for e in entries]})"
    )


ADR = """\
.. _adr-001:

ADR-001 — The queue moves into the store
========================================

.. dec:: The queue moves into the store
   :id: DEC_ADR_001
   :status: accepted
   :implements: COMP_CORE

   - **Status:** Accepted (ruling: user, 2026-11-27).
   - **Backlog:** the work is queue entry Q1 (a free label).

Increments
----------

Each is sized for one session and lands on its own.

.. list-table::
   :header-rows: 1
   :widths: 5 60 35

   * - Inc
     - Builds
     - Deliverable test (scoped)
   * - 1
     - The data store lookup and the records key.
     - New ``tests/test_store_lookup.py``.
   * - 2
     - The queue's writes committed in the store.
     - New ``tests/test_queue_store.py``.
"""


def _landing_gate_ids(manifest: Manifest) -> list[str]:
    """Every gate a decision-record session passes on its way to the landing:
    each pipeline's review-to-landing gates and the session's own."""
    ids: list[str] = []
    for name in ("tdd", "docs", "chore", "spec-first", "bugfix"):
        machine = load_pipeline_machine(manifest, name)
        (landing,) = machine.states_with_role("landing")
        reviews = machine.states_with_role("review")
        for review in reviews:
            ids += PipelineDomain.gates_for(None, review, landing, machine)
    ids += ["session.deliverables_complete", "session.ff_merge_target", "privacy.clean"]
    return list(dict.fromkeys(ids))


def test_BUG_172_accepted_decision_with_unqueued_increments_does_not_land(toy):  # noqa: F811
    wt, fake = worktree(toy)
    with_index(wt, "Decisions\n=========\n\n.. toctree::\n\n   ADR-001-the-queue-moves\n")
    write(wt, "docs/decisions/ADR-001-the-queue-moves.rst", ADR)
    commit(wt, "ADR-001 - the queue moves into the store, increments queued")
    green_with(fake, "DEC_ADR_001")
    build(wt)

    context = ctx(toy, wt)
    context.session["decisions"] = [{"n": 1, "id": "DEC_ADR_001", "draft": None}]
    context.session["plan"] = [{"n": 1, "title": "Write and accept DEC_ADR_001",
                                "done": True, "done_at": 1.0}]

    # The queue and the backlog carry neither increment.
    assert _queue(toy).list().entries == []
    assert "Increment" not in (toy / "docs" / "backlog.rst").read_text(encoding="utf-8")

    results = evaluate(_landing_gate_ids(Manifest.locate(toy)), context)
    naming = [
        r for r in results
        if r.blocks and "increment" in f"{r.verdict.message} {r.verdict.detail}".lower()
    ]
    # Symptom: nothing on the way to the landing objects to an accepted
    # record whose increments are on neither the queue nor the backlog.
    assert naming, (
        "no landing gate blocks an accepted decision whose increments are not queued; "
        "verdicts: " + "; ".join(f"{r.rule_id}={r.verdict.message}" for r in results)
    )
