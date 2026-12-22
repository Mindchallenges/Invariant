"""BUG_196: the hand-over chooses over the queue as its own entry, settled, leaves it.

ADR-038 D15: ``ChainStep.settled_inputs`` follows the finished session's own
chained start to its end in memory, by the rules the claim then applies for
real, so ``session next`` and its ``--dry-run`` choose over one queue. D16: what
a settled entry becomes is ``core/queue``'s own edit. The repro is
``test_bug_196_repro.py``; here are the other outcomes, that nothing is written,
that the projection and the claim agree, and the cases that settle nothing.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from chain_shape import only
from test_adr_038_inc1 import (
    KEY,
    NOON,
    Hands,
    _domain,
    _json,
    _landed_session,
    _sessions,
    home,  # noqa: F401 - a fixture
    project,  # noqa: F401 - a fixture
)

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.cli.session_next import WITHHELD, HandOver, HandOverOrder
from invariant.core import queue as queue_record
from invariant.core.errors import InvariantError, UsageError
from invariant.core.manifest import Manifest
from invariant.core.queue import Queue, queue_path
from invariant.core.store import JsonStore
from invariant.domains.workitem import WorkItemDomain
from invariant.oracle import chain, chainstep
from invariant.oracle.chain import ChainSettings
from invariant.oracle.chainstep import ChainStep
from invariant.oracle.home import oracle_home
from invariant.oracle.notify import RecordingNotifier

LIMITS = {"paused": None, "usage": None, "started_today": 0, "machine_live": 0,
          "machine_cap": None}


class World:
    """One project whose Q1 is a finishing session's, Q2 waiting on it, Q3 on nothing."""

    def __init__(self, root, monkeypatch, notifier):
        self.root, self.monkeypatch, self.notifier = root, monkeypatch, notifier
        self.domain, self.sessions = _domain(root), _sessions(root)
        self.manifest = Manifest.locate(root)
        self.key = str(self.manifest.state_root)
        self.ledger = oracle_home() / "oracle" / "chain.json"
        self.sid = None

    def finish(self, how: str) -> str:
        """Q1's session, ended ``how``; its entry still started, the ledger following it."""
        if how in ("done", "carried", "partial", "open", "live"):
            self.sid = _landed_session(self.root, self.monkeypatch,
                                       plan_done=how not in ("open", "live"))
        else:
            self.sid = self.sessions.start("set-aside").id
            if how == "abandoned":
                self.sessions.transition(self.sid, "isolated", force=True, reason="fixture")
                self.sessions.plan_add(self.sid, "the work")
        q1 = self.domain.add("the finished work")
        self.domain.mark(q1.id, "started", session=self.sid)
        self.domain.add("the work that waits on it", waits_on=[q1.id])
        self.domain.add("unrelated lower work")
        if how == "done":
            self.sessions.record_brief(self.sid, "met", entry=q1.id)
        if how == "carried":
            self.sessions.record_brief(self.sid, "left", left="the rest", carried_by=["Q3"],
                                       entry=q1.id)
        if how in ("done", "carried", "partial", "open"):
            self.sessions.transition(self.sid, "torn_down", force=True, reason="fixture")
        elif how != "live":
            self.sessions.transition(self.sid, "abandoned", force=True, reason="fixture")
        self.follow(self.sid)
        return self.sid

    def follow(self, session: str, entry: str = "Q1") -> None:
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        self.ledger.write_text(json.dumps({
            "version": 1, "next": 2, "notices": [],
            "projects": {self.key: {
                "current": {"id": "C1", "state": "running", "entry": entry,
                            "ref": "the finished work", "session": session, "by": "session"},
                "starts": [{"id": "C1", "entry": entry, "ref": "the finished work",
                            "session": session, "outcome": None}]}}}))

    def order(self) -> HandOverOrder:
        return HandOverOrder(root=str(self.root), session_id=self.sid, pid=None, host=None,
                             prompts=None, end=False, final=False)

    def hands(self):
        return cli_main._hand_over_hands(self.order())[0]

    def written(self) -> dict[str, bytes]:
        """Every file of the queue, the state root and the oracle home, by path."""
        homes = [oracle_home(), self.manifest.state_root]
        files = [p for h in homes for p in h.rglob("*") if p.is_file()]
        return {str(p): p.read_bytes() for p in [*files, queue_path(self.manifest)]}


@pytest.fixture
def world(project, monkeypatch):  # noqa: F811 - the imported fixture
    notifier = RecordingNotifier()
    monkeypatch.setattr(cli_main, "_oracle_notifier", lambda: notifier)
    monkeypatch.setattr(cli_main, "_hand_over_limits", lambda manifest, sid: dict(LIMITS))
    return World(project, monkeypatch, notifier)


#: How the finishing session ended, what its entry becomes, what the hand-over starts.
OUTCOMES = [
    ("done", "done", "Q2"),
    ("carried", "done", "Q3"),
    ("partial", "failed", "Q3"),
    ("open", "failed", "Q3"),
    ("abandoned", "failed", "Q3"),
    ("yielded", "queued", "Q1"),
]


@pytest.mark.parametrize("how, state, starts", OUTCOMES)
class TestEveryOutcome:
    def test_the_dry_run_judges_the_waits_by_it_and_writes_nothing(
            self, world, capsys, how, state, starts):
        world.finish(how)
        before = world.written()
        assert main(["session", "next", "--id", world.sid, "--dry-run", "--json"]) == 0
        doc = _json(capsys)
        assert (doc["verdict"], doc["candidate"]["entry"]) == ("start", starts), doc["reasons"]
        assert world.written() == before
        assert world.notifier.sent == []

    def test_the_claim_leaves_the_queue_the_choice_was_made_over(
            self, world, how, state, starts):
        world.finish(how)
        hands = world.hands()
        projected = hands.parts.inputs().queue
        assert projected.find("Q1").state == state
        verdict = hands.choose(world.order())
        assert verdict.candidate.entry == starts
        hands.claim(world.order(), verdict.candidate)
        projected.mark(starts, "started")
        assert world.domain.list().to_dict() == projected.to_dict()


class TestWhatIsSaid:
    def test_a_partial_landings_waiter_is_skipped_saying_why(self, world):
        world.finish("partial")
        verdict = world.hands().choose(world.order())
        assert [(s["entry"], s["why"]) for s in verdict.skipped] == [
            ("Q2", "it waits on Q1, which failed with no retry left")]
        assert "Q2" in verdict.candidate.note
        assert [s["entry"] for s in verdict.stranded] == ["Q2"]

    def test_a_wait_the_finished_entry_met_is_no_skip(self, world):
        world.finish("done")
        verdict = world.hands().choose(world.order())
        assert verdict.skipped == [] and verdict.candidate.note is None

    def test_a_carried_rest_starts_its_carrier_out_of_rank(self, world):
        world.finish("carried")
        assert world.hands().choose(world.order()).out_of_rank["entry"] == "Q2"


class TestNothingIsSettled:
    def test_a_continuation_keeps_its_start(self, world, capsys):
        world.finish("live")
        before = world.written()
        assert main(["session", "next", "--id", world.sid, "--dry-run", "--json"]) == 0
        doc = _json(capsys)
        assert doc["verdict"] == "start" and doc["candidate"]["resumes"] == world.sid
        assert world.written() == before
        hands = world.hands()
        assert hands.parts.inputs().queue.find("Q1").state == "started"
        hands.claim(world.order(), hands.choose(world.order()).candidate)
        current = only(json.loads(world.ledger.read_text())["projects"][world.key]["current"])
        assert (current["id"], current["entry"]) == ("C1", "Q1")
        assert world.domain.list().find("Q1").state == "started"

    def test_another_start_holding_the_project_refuses_the_claim(self, world):
        world.finish("done")
        world.follow("someone-else")
        before = world.written()
        hands = world.hands()
        verdict = hands.choose(world.order())
        assert verdict.candidate.entry == "Q3"
        with pytest.raises(InvariantError, match="already has a chained start"):
            hands.claim(world.order(), verdict.candidate)
        after = world.written()
        assert {k: after[k] for k in before} == before

    def test_a_session_the_ledger_does_not_follow(self, world):
        world.finish("done")
        world.ledger.unlink()
        assert world.hands().parts.inputs().queue.find("Q1").state == "started"

    @pytest.mark.parametrize("limits, why", [({}, "nothing is queued"),
                                             ({"paused": "by hand"}, "paused: by hand")])
    def test_a_hand_over_that_starts_nothing_writes_nothing(self, world, limits, why):
        world.finish("done")
        world.domain.remove("Q2")
        world.domain.remove("Q3")
        world.monkeypatch.setattr(cli_main, "_hand_over_limits",
                                  lambda manifest, sid: {**LIMITS, **limits})
        before = world.written()
        result = HandOver(world.order(), world.hands(), bind_wait=1).run()
        assert result.outcome == WITHHELD and why in result.lines[0]
        assert world.written() == before


# -- the step's side (oracle/chainstep) ------------------------------------------------------


def _following(home, **current):  # noqa: F811 - the imported fixture's name
    path = home / "oracle" / "chain.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "next": 2, "notices": [], "projects": {KEY: {
        "current": {"id": "C1", "state": "running", "entry": "Q1", "ref": "BUG_1",
                    "session": "s0", **current}, "starts": []}}}))
    return path


def _settled(home, queue, outcome="red", missing=(), **kw):  # noqa: F811
    """The queue ``settled_inputs`` answers, no real hand called."""
    hands = Hands()

    def called(*args):
        raise AssertionError(f"a real hand was called: {args}")

    given = {"requeue": called, "reproduced": called, "close": called}
    ports = chainstep.replace(hands.as_hands(), **{k: v for k, v in given.items()
                                                   if k not in missing})
    inputs = SimpleNamespace(queue=queue, ready=[], settings=ChainSettings())
    step = ChainStep(home, ports, None, reader=lambda root: inputs,
                     outcome=lambda root, ref, residue: outcome,
                     **{"session_end": lambda root, sid: "partial",
                        "brief": lambda root, sid: {"state": "met"},
                        "log": lambda message: None, **kw})
    out = step.settled_inputs(KEY, "demo", "/w", "s0", NOON)
    assert out is inputs and hands.calls == []
    return out.queue


def _bugs() -> Queue:
    q = Queue()
    q.add("IDEA_9", added_by="user")
    q.add("BUG_1", added_by="user", state="started")
    q.entries[0].id, q.entries[1].id = "Q2", "Q1"
    q.find("Q1").session = "s0"
    return q


class TestTheStep:
    @pytest.mark.parametrize("outcome, order, state", [
        ("red", ["Q1", "Q2"], "queued"), ("closed", ["Q2", "Q1"], "done"),
        ("owed", ["Q2"], None), ("blind", ["Q1", "Q2"], "queued")])
    def test_a_reproductions_verdict_is_routed(self, home, outcome, order, state):  # noqa: F811
        path = _following(home, reproduce=True)
        before = path.read_bytes()
        queue = _settled(home, _bugs(), outcome)
        assert [e.id for e in queue.entries] == order
        if state is not None:
            assert queue.find("Q1").state == state
        assert path.read_bytes() == before
        assert sorted(p.name for p in home.rglob("*") if p.is_file()) == ["chain.json"]

    def test_a_missing_hand_settles_as_it_would_for_real(self, home):  # noqa: F811
        _following(home, reproduce=True)
        assert _settled(home, _bugs(), missing=("reproduced",)).find("Q1").state == "done"
        queue = _settled(home, _bugs(), missing=("requeue",),
                         session_end=lambda root, sid: "abandoned",
                         work_free=lambda root, sid: True)
        assert queue.find("Q1").state == "queued"

    def test_an_entry_settled_between_the_two_reads_is_not_settled_again(
            self, home):  # noqa: F811
        _following(home, reproduce=True)
        queue = _bugs()
        queue.after_reproduce("Q1", queue_record.REPRO_BLIND)
        assert _settled(home, queue, "blind").find("Q1").blind == 1

    def test_an_unreadable_ledger_leaves_the_queue_as_it_stands(self, home):  # noqa: F811
        _following(home).write_text("{not json")
        assert _settled(home, _bugs()).find("Q1").state == "started"


# -- the inputs and the record's edits (oracle/chain, core/queue) ------------------------------


def test_a_yielded_entrys_own_wait_is_judged_by_its_items_standing(world):
    items = WorkItemDomain(world.manifest)
    item = items.new("idea", "the idea it waits on").id
    world.finish("yielded")
    world.domain.remove("Q2")
    with queue_record.editing(lambda: queue_path(world.manifest),
                              JsonStore(world.manifest.state_root)) as queue:
        queue.find("Q1").waits_on = [item]
    assert chain.read_inputs(world.root).items[item][0] == queue_record.ITEM_OPEN
    verdict = world.hands().choose(world.order())
    assert verdict.candidate.entry == "Q3"
    assert f"it waits on {item} (proposed)" in verdict.skipped[0]["why"]


class TestTheRecordsEdits:
    def test_requeue_keeps_the_place_or_takes_one(self):
        q = _bugs()
        assert q.requeue("Q1").session is None and q.entries[1].id == "Q1"
        q.requeue("Q1", 1)
        assert [(e.id, e.state) for e in q.entries] == [("Q1", "queued"), ("Q2", "queued")]

    def test_a_second_blind_run_leaves_the_queue_for_the_backlog(self):
        q = _bugs()
        q.after_reproduce("Q1", queue_record.REPRO_BLIND)
        q.after_reproduce("Q1", queue_record.REPRO_BLIND)
        assert [e.id for e in q.entries] == ["Q2"] and q.mirrored == ["BUG_1"]

    def test_an_unknown_outcome_changes_nothing(self):
        q = _bugs()
        before = q.to_dict()
        with pytest.raises(UsageError, match="outcome is one of"):
            q.after_reproduce("Q1", "maybe")
        assert q.to_dict() == before
