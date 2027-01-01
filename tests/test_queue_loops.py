"""ADR-027 ruling 25 (BUG_194) and ADR-038 ruling 14 (BUG_195): loops of waits.

A wait follows a done entry to its carriers and a failed one to its retry, so
those are links of the dependency graph as ``waits_on`` is. ``core/queue``
owns the graph (``Link``, ``Loop``, ``loop_through``, ``loops``, ``held_by``,
``drop_link``, ``drop_command``, ``needs_of``) and refuses a carrier that
closes a loop; ``domains/queue`` refuses a wait or a retry that closes one;
``oracle/chain.walk`` stops the chain at an entry a loop holds (``held``),
starts a dependency only lower entries can meet out of rank and says every
skip; ``oracle/chainstep`` says a hold once; ``oracle/chainview`` and
``oracle/panel`` flag a loop on each entry and draw its card; ``queue
list``, ``session start``, ``session next --dry-run`` and ``oracle chain
start`` say it. Nothing opens a window.
"""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.cli.session_next import WITHHELD, HandOver, HandOverOrder
from invariant.core import queue as queue_record
from invariant.core.errors import InvariantError, UsageError
from invariant.core.manifest import Manifest
from invariant.core.queue import (
    CARRIED_BY,
    ITEM_OPEN,
    RETRIED_AS,
    WAITS_ON,
    Link,
    Queue,
    carried_reason,
)
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain
from invariant.oracle import chain, chainview, panel
from invariant.oracle.chain import HELD, Candidate, ChainSettings
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.scan import ScanCache

NOON = time.mktime((2026, 12, 11, 12, 0, 0, 0, 0, -1))
LOCAL_NOON = datetime.fromtimestamp(NOON, timezone.utc).astimezone()
KEY = "/state/demo"


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture(autouse=True)
def _scan_without_a_probe(monkeypatch):
    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


def _domain(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


def _labels(*refs: str) -> Queue:
    q = Queue()
    for ref in refs:
        q.add(ref, added_by="user")
    return q


def _carried_loop() -> Queue:
    """BUG_194's queue: Q1 waits on Q2; Q2 done, the rest carried by Q3; Q3
    waits on Q1; Q4 runnable below them."""
    q = _labels("IDEA_1", "IDEA_2", "IDEA_3", "IDEA_4")
    q.find("Q1").waits_on = ["Q2"]
    q.mark("Q2", "done", reason=carried_reason(["Q3"]))
    q.find("Q3").waits_on = ["Q1"]
    return q


def _waits(entry: str, *deps: str) -> list[Link]:
    return [Link(entry, WAITS_ON, d) for d in deps]


def _json(capsys) -> dict:
    return json.loads(capsys.readouterr().out)


# -- the graph (core/queue) -------------------------------------------------------


class TestTheGraph:
    def test_a_standing_loop_through_a_carrier_is_found_once_and_worded(self):
        q = _carried_loop()
        found = queue_record.loops(q)
        assert len(found) == 1
        assert found[0].entries == ["Q1", "Q2", "Q3"]
        assert found[0].said() == "Q1 → Q2 carried by Q3 → Q1"
        assert [w.source for w in found[0].waits()] == ["Q1", "Q3"]

    def test_a_carrier_coming_back_to_the_waiter_is_met_not_a_loop(self):
        q = _labels("a", "b")
        q.find("Q1").waits_on = ["Q2"]
        q.mark("Q2", "done", reason=carried_reason(["Q1"]))
        assert queue_record.loops(q) == []
        assert queue_record.waiting(q, {}) == {}
        assert queue_record.loop_through(q, "Q1", _waits("Q1", "Q2")) is None

    def test_a_retry_is_a_link(self):
        q = _labels("a", "b", "c")
        q.find("Q1").waits_on = ["Q2"]
        q.mark("Q2", "failed", reason="no window")
        q.add("b", added_by="user", retry_of="Q2", waits_on=["Q1"])
        loop = queue_record.loops(q)[0]
        assert loop.said() == "Q1 → Q2 retried as Q4 → Q1"
        assert RETRIED_AS in {link.kind for link in loop.links}

    def test_a_started_entry_links_nowhere_now_but_counts_for_a_write(self):
        q = _labels("a", "b")
        q.find("Q1").waits_on = ["Q2"]
        q.mark("Q2", "started", session="s1")
        q.find("Q2").waits_on = ["Q1"]
        assert queue_record.loops(q) == []
        assert queue_record.loop_through(q, "Q1", _waits("Q1", "Q2")) is not None

    def test_a_carried_write_through_the_entry_itself(self):
        q = _labels("a", "b", "c")
        q.find("Q1").waits_on = ["Q2"]
        q.mark("Q2", "started", session="s1")
        q.find("Q3").waits_on = ["Q1"]
        loop = queue_record.loop_through(q, "Q2", [Link("Q2", CARRIED_BY, "Q3")])
        assert loop.said() == "Q2 carried by Q3 → Q1 → Q2"

    def test_held_by_finds_the_loop_an_entry_is_in_or_waits_into(self):
        q = _carried_loop()
        q.add("IDEA_5", added_by="user", waits_on=["Q1"])
        assert queue_record.held_by(q, "Q1").entries == ["Q1", "Q2", "Q3"]
        assert queue_record.held_by(q, "Q5") is not None
        assert queue_record.held_by(q, "Q4") is None

    def test_the_wait_to_drop_ranks_highest_and_its_command_keeps_the_rest(self):
        q = _carried_loop()
        loop = queue_record.loops(q)[0]
        link = queue_record.drop_link(q, loop)
        assert (link.source, link.target) == ("Q1", "Q2")
        assert queue_record.drop_command(q, link) == "invariant queue wait-on Q1 --clear"
        q.find("Q1").waits_on = ["Q2", "IDEA_9"]
        assert queue_record.drop_command(q, link) == "invariant queue wait-on Q1 IDEA_9"
        written = queue_record.drop_link(q, loop, written="Q1")
        assert written.source == "Q3"
        assert queue_record.loop_document(q, loop) == {
            "entries": ["Q1", "Q2", "Q3"], "loop": "Q1 → Q2 carried by Q3 → Q1",
            "drop": "Q1's wait on Q2", "command": "invariant queue wait-on Q1 IDEA_9"}

    def test_needs_follows_waits_carriers_and_retries_to_the_entries_that_run(self):
        q = _labels("a", "b", "c", "d", "e")
        q.find("Q1").waits_on = ["Q3"]
        q.find("Q3").waits_on = ["Q4"]
        assert queue_record.needs_of(q, "Q1", {}).entries == ("Q4",)
        q.mark("Q3", "done", reason=carried_reason(["Q5"]))
        assert queue_record.needs_of(q, "Q1", {}) == queue_record.Needs(("Q5",), ())
        q.mark("Q3", "failed", reason="x")
        q.add("c", added_by="user", retry_of="Q3")
        assert queue_record.needs_of(q, "Q1", {}).entries == ("Q6",)

    def test_needs_names_outside_work(self):
        q = _labels("a", "b", "c")
        q.find("Q1").waits_on = ["Q2", "IDEA_1", "Q9"]
        q.mark("Q2", "started", session="s1")
        needed = queue_record.needs_of(q, "Q1", {"IDEA_1": (ITEM_OPEN, "accepted")})
        assert needed.entries == ()
        assert set(needed.outside) == {"Q2", "IDEA_1"}

    def test_a_carrier_that_closes_a_loop_is_a_problem(self):
        q = _labels("a", "b", "c")
        q.find("Q1").waits_on = ["Q2"]
        q.mark("Q2", "started", session="s1")
        q.find("Q3").waits_on = ["Q1"]
        problems = queue_record.carrier_problems(q, set(), ["Q3"], "Q2")
        assert len(problems) == 1
        assert "Q2 carried by Q3 → Q1 → Q2" in problems[0]
        assert "invariant queue wait-on" in problems[0]
        assert queue_record.carrier_problems(q, {"IDEA_1"}, ["IDEA_1"], "Q2") == []


# -- the writes (domains/queue) -----------------------------------------------------


class TestTheWrites:
    def test_wait_on_names_the_loop_and_the_wait_to_drop(self, project):
        domain = _domain(project)
        for ref in ("a", "b", "c"):
            domain.add(ref)
        domain.wait_on("Q1", ["Q2"])
        domain.mark("Q2", "done", reason=carried_reason(["Q3"]))
        with pytest.raises(UsageError) as refused:
            domain.wait_on("Q3", ["Q1"])
        said = str(refused.value)
        assert "Q3 → Q1 → Q2 carried by Q3" in said
        assert "first drop Q1's wait on Q2 (invariant queue wait-on Q1 --clear)" in said
        assert "nothing was written" in said

    def test_a_retry_that_closes_a_loop_is_refused_writing_nothing(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.add("b")
        domain.wait_on("Q1", ["Q2"])
        domain.fail("Q2", "no window")
        with pytest.raises(UsageError, match="Q3 → Q1 → Q2 retried as Q3"):
            domain.add("b", retry_of="Q2", waits_on=["Q1"])
        assert [e.id for e in domain.list().entries] == ["Q1", "Q2"]

    def test_the_domains_carrier_check_says_the_loop(self, project):
        domain = _domain(project)
        for ref in ("a", "b", "c"):
            domain.add(ref)
        domain.wait_on("Q1", ["Q2"])
        domain.mark("Q2", "started", session="s1")
        domain.wait_on("Q3", ["Q1"])
        problems = domain.carrier_problems(["Q3"], "Q2")
        assert problems and "closes a cycle" in problems[0]


# -- the choice (oracle/chain) -------------------------------------------------------


def _successor(queue, items=None, settings=None, **rest):
    return chain.successor(queue=queue, ready=[], settings=settings or ChainSettings(),
                           now=LOCAL_NOON, items=items, **rest)


def _decide(queue, items=None, settings=None):
    return chain.decide(queue=queue, ready=[], settings=settings or ChainSettings(), live=[],
                        windows=0, now=LOCAL_NOON, items=items)


class TestTheChoice:
    def test_a_loop_above_holds_the_hand_over_and_says_it(self):
        verdict = _successor(_carried_loop())
        assert verdict.verdict == HELD and verdict.candidate is None
        assert verdict.hold == {"entry": "Q1", "ref": "IDEA_1", "entries": ["Q1", "Q2", "Q3"],
                                "loop": "Q1 → Q2 carried by Q3 → Q1",
                                "drop": "Q1's wait on Q2",
                                "command": "invariant queue wait-on Q1 --clear"}
        assert verdict.reasons[-1].startswith("Q1 IDEA_1 is held by a loop: Q1 → Q2")
        assert verdict.to_dict()["hold"]["entry"] == "Q1"

    def test_decide_holds_too(self):
        verdict = _decide(_carried_loop())
        assert verdict.verdict == HELD
        assert "held by a loop" in verdict.reasons[-1]

    def test_an_entry_waiting_into_a_loop_holds_the_chain(self):
        q = _labels("IDEA_0")
        q.find("Q1").waits_on = ["Q2"]
        q.add("IDEA_1", added_by="user", waits_on=["Q3"])
        q.add("IDEA_2", added_by="user", waits_on=["Q2"])
        q.add("IDEA_3", added_by="user")
        verdict = _successor(q)
        assert verdict.verdict == HELD and verdict.hold["entry"] == "Q1"

    def test_a_wait_only_lower_entries_meet_starts_its_dependency_out_of_rank(self):
        q = _labels("IDEA_1", "IDEA_2", "IDEA_3", "IDEA_4")
        q.find("Q1").waits_on = ["Q3"]
        q.find("Q3").waits_on = ["Q4"]
        verdict = _successor(q, items={})
        assert (verdict.verdict, verdict.candidate.entry) == ("start", "Q4")
        assert verdict.out_of_rank == {"entry": "Q1", "ref": "IDEA_1"}
        assert "Q4 IDEA_4 starts out of rank: Q1 IDEA_1, above it, waits on it" in (
            verdict.reasons)
        assert verdict.candidate.note.startswith("Started out of rank: ")
        prompt = chain.render_prompt(ChainSettings(), verdict.candidate)
        assert prompt.endswith(verdict.candidate.note)

    def test_outside_work_is_passed_over_and_the_skip_said(self):
        q = _labels("IDEA_1", "IDEA_2", "IDEA_3")
        q.mark("Q2", "started", session="s1")
        q.find("Q1").waits_on = ["Q2"]
        verdict = _successor(q, items={})
        assert verdict.candidate.entry == "Q3"
        assert verdict.skipped == [{"entry": "Q1", "ref": "IDEA_1", "kind": "waits",
                                    "why": "it waits on Q2 (started)"}]
        assert "Q1 IDEA_1 is skipped: it waits on Q2 (started)" in verdict.reasons
        assert "the first runnable entry is Q3, IDEA_3" in verdict.reasons
        assert "Q1 IDEA_1 is skipped" in verdict.candidate.note

    def test_a_wait_on_lower_and_outside_work_is_passed_over(self):
        q = _labels("IDEA_1", "IDEA_2", "IDEA_3")
        q.find("Q1").waits_on = ["Q3", "IDEA_9"]
        verdict = _successor(q, items={"IDEA_9": (ITEM_OPEN, "accepted")})
        assert verdict.candidate.entry == "Q2" and verdict.out_of_rank is None

    def test_a_dependency_only_a_hand_starts_is_not_runnable(self):
        q = _labels("IDEA_1", "IDEA_2")
        q.add("IDEA_3", added_by="user", mode="propose")
        q.find("Q1").waits_on = ["Q3"]
        verdict = _successor(q, items={})
        assert verdict.candidate.entry == "Q2"
        assert {s["entry"] for s in verdict.skipped} == {"Q1"}

    def test_a_proposal_and_mirrored_entries_are_said_skipped(self):
        q = Queue()
        q.add("IDEA_1", added_by="user", mode="propose")
        for ref in ("IDEA_2", "IDEA_3", "IDEA_4", "IDEA_5"):
            q.add(ref, added_by="backlog")
        q.add("IDEA_6", added_by="user")
        verdict = _decide(q, settings=ChainSettings(backlog="off"))
        assert verdict.candidate.entry == "Q6"
        assert "Q1 IDEA_1 is skipped: a proposal, started only by hand" in verdict.reasons
        assert ("Q2, Q3, Q4 and 1 more are skipped: mirrored from the backlog, and "
                "oracle.chain.backlog is off") in verdict.reasons

    def test_every_entry_waiting_falls_back_to_the_backlog_saying_the_skips(self):
        q = _labels("IDEA_1")
        q.find("Q1").waits_on = ["IDEA_9"]
        verdict = chain.successor(queue=q, ready=[chain.Ready("IDEA_7", "Seven", "proposed")],
                                  settings=ChainSettings(), now=LOCAL_NOON,
                                  items={"IDEA_9": (ITEM_OPEN, "accepted")})
        assert verdict.candidate.ref == "IDEA_7"
        assert verdict.reasons[0].startswith("Q1 IDEA_1 is skipped")

    def test_the_head_in_rank_carries_no_note(self):
        verdict = _successor(_labels("IDEA_1", "IDEA_2"))
        assert verdict.candidate.note is None
        assert verdict.skipped == [] and verdict.hold is None

    def test_by_hand_stops_at_a_loop_and_takes_a_dependency(self):
        assert chain.by_hand(_carried_loop(), [], queue_record.waiting(_carried_loop(), {}),
                             {}) is None
        q = _labels("IDEA_1", "IDEA_2", "IDEA_3")
        q.find("Q1").waits_on = ["Q3"]
        q.find("Q3").mode = "propose"
        picked = chain.by_hand(q, [], queue_record.waiting(q, {}), {})
        assert picked.entry == "Q3" and "starts out of rank" in picked.note

    def test_the_session_start_warning(self):
        q = _labels("IDEA_1", "IDEA_2")
        q.find("Q2").waits_on = ["IDEA_9"]
        items = {"IDEA_9": (ITEM_OPEN, "accepted")}
        assert chain.out_of_rank_warning(q, "Q1", ChainSettings(), items) is None
        said = chain.out_of_rank_warning(q, "Q2", ChainSettings(), items)
        assert said.startswith("Q2 IDEA_2 is not the queue's next work: Q1 IDEA_1 is the "
                               "first runnable entry by rank; Q2 waits on IDEA_9")
        held = chain.out_of_rank_warning(_carried_loop(), "Q4", ChainSettings(), {})
        assert "held by a loop" in held
        assert chain.out_of_rank_warning(_carried_loop(), "Q2", ChainSettings(), {}) is None
        q.mark("Q1", "done")
        assert "no queued entry is runnable" in chain.out_of_rank_warning(
            q, "Q2", ChainSettings(), items)


# -- the hand-over (cli/session_next) --------------------------------------------------


class _HeldHands:
    def __init__(self, verdict):
        self.verdict = verdict
        self.told: list[str] = []
        self.recorded: list[str] = []

    def choose(self, order):
        return self.verdict

    def tell(self, order, line):
        self.told.append(line)

    def record(self, order, outcome):
        self.recorded.append(outcome)


class TestTheHandOver:
    def test_a_hold_keeps_the_window_and_says_the_loop(self):
        order = HandOverOrder(root="/work/demo", session_id="s1", pid=4242, host="h",
                              prompts=0, end=True, final=True)
        hands = _HeldHands(_successor(_carried_loop()))
        result = HandOver(order, hands, bind_wait=30).run()
        assert result.outcome == WITHHELD
        assert "Q1 → Q2 carried by Q3 → Q1" in hands.told[0]
        assert "invariant queue wait-on Q1 --clear" in hands.told[0]
        assert hands.recorded == [WITHHELD]


# -- the step (oracle/chainstep) ---------------------------------------------------------


class _StepHands:
    def start(self, key, label, prompt, entry=None):  # pragma: no cover - never started
        raise AssertionError("the step starts nothing")

    def begin(self, key, entry, ref):  # pragma: no cover - never started
        raise AssertionError("the step starts nothing")

    def mark(self, key, entry, state, session=None, reason=None):  # pragma: no cover
        raise AssertionError("nothing is marked")

    def fail(self, key, entry, reason):  # pragma: no cover
        raise AssertionError("nothing fails")


class _Inputs:
    def __init__(self, queue):
        self.queue = queue
        self.ready = []
        self.settings = ChainSettings()
        self.unreproduced = {}
        self.items = {}


def _doc() -> dict:
    return {"projects": [{"project": {"key": KEY, "name": "demo", "root": "/work/demo"},
                          "rows": []}]}


class TestTheStep:
    def test_a_hold_is_said_once_and_again_after_the_queue_is_mended(self, tmp_path):
        inputs = _Inputs(_carried_loop())
        notifier = RecordingNotifier()
        hands = _StepHands()
        step = ChainStep(tmp_path, ChainHands(start=hands.start, begin=hands.begin,
                                              mark=hands.mark, fail=hands.fail), notifier,
                         reader=lambda root: inputs, session_end=lambda root, sid: "live",
                         pid_alive=lambda pid: True, log=lambda message: None)
        actions = step.step(_doc(), NOON)
        assert [a["action"] for a in actions] == ["held"]
        assert "nothing is paused" in actions[0]["detail"]
        assert len(notifier.sent) == 1
        assert step.step(_doc(), NOON + 61) == []
        assert len(notifier.sent) == 1
        inputs.queue.find("Q1").waits_on = None
        step.step(_doc(), NOON + 122)
        inputs.queue.find("Q1").waits_on = ["Q2"]
        assert [a["action"] for a in step.step(_doc(), NOON + 183)] == ["held"]
        assert len(notifier.sent) == 2


# -- the phone (oracle/chainview, oracle/panel) --------------------------------------------


def _reader(tmp_path, queue, settings=None, ledger=None):
    return chainview.ChainReader(tmp_path, usage=lambda: None, queues=lambda root: queue,
                                 standings=lambda root: {},
                                 ledger=lambda home: ledger or {"projects": {}},
                                 settings=lambda root: settings or ChainSettings())


def _pairs(n: int) -> Queue:
    """``n`` loops, each two entries waiting on each other: Q1↔Q2, Q3↔Q4, ..."""
    q = _labels(*(f"IDEA_{k}" for k in range(1, 2 * n + 1)))
    for k in range(1, 2 * n + 1, 2):
        q.find(f"Q{k}").waits_on = [f"Q{k + 1}"]
        q.find(f"Q{k + 1}").waits_on = [f"Q{k}"]
    return q


def _screen(read: dict) -> dict:
    return panel._chain_screen(read["projects"][KEY], read["usage"], NOON, True, [])


class TestThePhone:
    def test_the_read_flags_each_entry_in_a_loop_and_offers_no_start_below_it(self, tmp_path):
        out = _reader(tmp_path, _carried_loop()).read(_doc())["projects"][KEY]
        rows = {e["id"]: e for e in out["entries"]}
        assert rows["Q1"]["loop"] == rows["Q3"]["loop"] == "Q1 → Q2 carried by Q3 → Q1"
        assert rows["Q4"]["loop"] is None
        assert rows["Q1"]["held"] is True
        assert out["loops"][0]["command"] == "invariant queue wait-on Q1 --clear"
        assert out["hold"]["entry"] == "Q1"
        assert not [o for o in out["offered"] if o["action"] == "start"]
        queued = [e for e in out["entries"] if e["state"] == "queued"]
        assert chainview.first_runnable(queued) is None

    def test_the_read_offers_a_waiting_entrys_dependency(self, tmp_path):
        q = _labels("IDEA_1", "IDEA_2", "IDEA_3")
        q.find("Q1").waits_on = ["Q3"]
        out = _reader(tmp_path, q).read(_doc())["projects"][KEY]
        rows = {e["id"]: e for e in out["entries"]}
        assert rows["Q1"]["needs"] == "Q3"
        starts = [o["arg"] for o in out["offered"] if o["action"] == "start"]
        assert starts == ["Q3"]

    def test_the_card_the_line_and_the_entry_say_the_loop(self, tmp_path):
        read = _reader(tmp_path, _carried_loop()).read(_doc())
        state = read["projects"][KEY]
        cards = [c for _rank, _began, c in panel._chain_cards(read, NOON, acting=True)]
        loop_cards = [c for c in cards if ":card:loop:" in c["row"]]
        assert len(loop_cards) == 1
        card = loop_cards[0]
        assert card["title"] == "A loop holds Q1, Q2, Q3"
        assert card["chips"][0]["text"] == "Loop"
        assert card["note"] == ("Q1 → Q2 carried by Q3 → Q1. None of them can start until one "
                                "wait in it is dropped; nothing below it starts on its own. "
                                "On the Mac, run: invariant queue wait-on Q1 --clear.")
        assert card["button"] is None
        assert panel.chain_line(state) == "Chain: held by a loop · 3 queued"
        row = next(e for e in state["entries"] if e["id"] == "Q3")
        assert "In a loop: Q1 → Q2 carried by Q3 → Q1" in panel._entry_line(row)

    def test_a_loop_that_holds_nothing_says_so(self, tmp_path):
        q = _labels("IDEA_0")
        for ref in ("IDEA_1", "IDEA_2"):
            q.add(ref, added_by="user")
        q.find("Q2").waits_on = ["Q3"]
        q.find("Q3").waits_on = ["Q2"]
        read = _reader(tmp_path, q).read(_doc())
        assert read["projects"][KEY]["hold"] is None
        card = next(c for _r, _b, c in panel._chain_cards(read, NOON, acting=True)
                    if ":card:loop:" in c["row"])
        assert "nothing below it starts" not in card["note"]

    def test_the_hold_and_the_needs_are_judged_under_the_projects_settings(self, tmp_path):
        q = Queue()
        for ref in ("IDEA_1", "IDEA_2"):
            q.add(ref, added_by="backlog")
        q.add("IDEA_3", added_by="user")
        q.add("IDEA_4", added_by="backlog")
        q.find("Q1").waits_on = ["Q2"]
        q.find("Q2").waits_on = ["Q1"]
        q.find("Q3").waits_on = ["Q4"]
        auto = _reader(tmp_path, q).read(_doc())["projects"][KEY]
        assert auto["hold"]["entry"] == "Q1"
        assert auto["status"] == chainview.LOOP_HELD
        asked = []

        def propose(root):
            asked.append(root)
            return ChainSettings(backlog="propose")

        reader = chainview.ChainReader(tmp_path, usage=lambda: None, queues=lambda root: q,
                                       standings=lambda root: {}, clock=lambda: NOON,
                                       ledger=lambda home: {"projects": {}}, settings=propose)
        out = reader.read(_doc())["projects"][KEY]
        assert out["hold"] is None
        assert out["status"] != chainview.LOOP_HELD
        rows = {e["id"]: e for e in out["entries"]}
        assert rows["Q3"]["needs"] == "Q4"
        reader.read(_doc())
        assert asked == ["/work/demo"] * 2, "once in each read, and none of a minute ago"

    @pytest.mark.parametrize("settings, by_hand", [
        ({}, []), ({"queue": "propose"}, ["Q1", "Q3"]), ({"queue": "off"}, ["Q1", "Q3"]),
        ({"backlog": "propose"}, ["Q2", "Q3"]), ({"backlog": "off"}, ["Q2", "Q3"])])
    def test_each_entry_says_whether_only_the_user_starts_it(self, tmp_path, settings, by_hand):
        q = _labels("IDEA_1")
        q.add("IDEA_2", added_by="backlog")
        q.add("IDEA_3", added_by="user", mode="propose")
        found = _reader(tmp_path, q, ChainSettings(**settings)).read(_doc())["projects"][KEY]
        assert [e["id"] for e in found["entries"] if e["by_hand"]] == sorted({*by_hand, "Q3"})

    def test_the_settings_are_read_only_when_more_than_suggestions_are_queued(self, tmp_path):
        def never(root):
            raise AssertionError("read")
        over = _labels("IDEA_1")
        over.find("Q1").state = "done"
        over.add("IDEA_2", added_by="user", mode="propose")
        reader = chainview.ChainReader(tmp_path, usage=lambda: None,
                                       queues=lambda root: over,
                                       standings=lambda root: {},
                                       ledger=lambda home: {"projects": {}}, settings=never)
        out = reader.read(_doc())["projects"][KEY]
        assert out["hold"] is None and out["status"] != chainview.LOOP_HELD

    def test_unreadable_settings_read_as_the_defaults(self, tmp_path):
        def broken(root):
            raise InvariantError("no manifest")
        reader = chainview.ChainReader(tmp_path, usage=lambda: None,
                                       queues=lambda root: _carried_loop(),
                                       standings=lambda root: {},
                                       ledger=lambda home: {"projects": {}}, settings=broken)
        assert reader.read(_doc())["projects"][KEY]["hold"]["entry"] == "Q1"

    def test_a_held_chain_says_what_is_asked_on_its_line_chip_and_first_sentence(self,
                                                                               tmp_path):
        read = _reader(tmp_path, _carried_loop()).read(_doc())
        state = read["projects"][KEY]
        assert state["status"] == chainview.LOOP_HELD
        assert panel.chain_line(state) == "Chain: held by a loop · 3 queued"
        screen = _screen(read)
        assert screen["chips"] == [{"text": "Held by a loop", "tone": panel.TONE_NEEDS}]
        assert screen["going_on"][0] == (
            "A loop holds Q1, IDEA_1: Q1 → Q2 carried by Q3 → Q1. Until one wait in it is "
            "dropped, nothing in demo's queue starts on its own. To drop Q1's wait on Q2, run "
            "on the Mac: invariant queue wait-on Q1 --clear.")
        assert ("Q1 → Q2 carried by Q3 → Q1: drop Q1's wait on Q2 "
                "(invariant queue wait-on Q1 --clear)") in screen["technical"]["lines"]

    def test_a_hold_under_another_status_is_said_after_it(self, tmp_path):
        ledger = {"projects": {KEY: {"current": [{"id": "c1", "entry": "Q4", "ref": "IDEA_4",
                                                  "state": "running"}]}}}
        read = _reader(tmp_path, _carried_loop(), ledger=ledger).read(_doc())
        state = read["projects"][KEY]
        assert state["status"] == chainview.RUNNING
        assert panel.chain_line(state).endswith(" · a loop holds it")
        going = _screen(read)["going_on"]
        assert going[0].startswith("The chain started Q4")
        assert going[1].startswith("A loop holds Q1, IDEA_1:")

    def test_a_loop_hold_goes_ahead_of_the_weekly_usage(self):
        usage = {"hold": "over"}
        queued = [{"mode": "auto"}]
        assert chainview._status({}, queued, usage, {"loop": "x"}) == \
            chainview.LOOP_HELD
        assert chainview._status({}, queued, usage) == chainview.HELD

    def test_past_three_loops_fold_into_one_counted_card(self, tmp_path):
        q = _pairs(5)
        q.find("Q9").waits_on = ["Q10"]
        q.move("Q9", 1)
        read = _reader(tmp_path, q).read(_doc())
        state = read["projects"][KEY]
        assert len(state["loops"]) == 5
        assert state["hold"]["entry"] == "Q9"
        cards = [c for _r, _b, c in panel._chain_cards(read, NOON, acting=True)
                 if ":card:loop" in c["row"]]
        assert len(cards) == 4
        assert cards[0]["title"].startswith("A loop holds Q9")
        assert "nothing below it starts" in cards[0]["note"]
        folded = cards[3]
        assert folded["row"] == f"{KEY}|chain:card:loops"
        assert folded["title"] == "2 more loops hold queued work"
        assert folded["chips"][0]["text"] == "Loop"
        assert folded["note"] == ("None of their entries can start until one wait in each "
                                  "loop is dropped. The Chain screen marks each entry in a "
                                  "loop; its Technical details has the command for each.")
        assert folded["button"] is None and folded["chain"] == KEY

    def test_four_loops_fold_one_and_three_fold_none(self, tmp_path):
        def loop_cards(n):
            read = _reader(tmp_path, _pairs(n)).read(_doc())
            return [c for _r, _b, c in panel._chain_cards(read, NOON, acting=True)
                    if ":card:loop" in c["row"]]
        four = loop_cards(4)
        assert [c["title"] for c in four][-1] == "1 more loop holds queued work"
        assert len(four) == 4
        assert not [c for c in loop_cards(3) if c["row"].endswith(":card:loops")]


# -- the commands -------------------------------------------------------------------------


class TestTheCommands:
    def test_queue_list_flags_a_loop_on_each_entry_and_names_it(self, project, capsys):
        domain = _domain(project)
        for ref in ("a", "b", "c", "d"):
            domain.add(ref)
        domain.wait_on("Q1", ["Q2"])
        domain.wait_on("Q3", ["Q1"])
        domain.mark("Q2", "done", reason=carried_reason(["Q3"]))
        capsys.readouterr()
        assert main(["queue", "list"]) == 0
        text = capsys.readouterr().out
        rows = [line for line in text.splitlines() if "[in a loop]" in line]
        assert [line.split()[1] for line in rows] == ["Q1", "Q2", "Q3"]
        assert ("error: a loop holds Q1, Q2, Q3: Q1 → Q2 carried by Q3 → Q1; drop Q1's "
                "wait on Q2: invariant queue wait-on Q1 --clear") in text
        assert main(["queue", "list", "--json"]) == 0
        assert _json(capsys)["loops"][0]["entries"] == ["Q1", "Q2", "Q3"]

    def test_session_start_warns_for_an_entry_out_of_rank(self, project, capsys):
        assert main(["queue", "add", "a"]) == 0
        assert main(["queue", "add", "b"]) == 0
        capsys.readouterr()
        assert main(["session", "start", "b-Q2"]) == 0
        text = capsys.readouterr().out
        assert text.startswith("session ")
        assert ("warning: Q2 b is not the queue's next work: Q1 a is the first runnable "
                "entry by rank") in text
        assert main(["session", "start", "a-Q1", "--json"]) == 0
        assert _json(capsys)["warning"] is None

    def test_session_start_warns_nothing_for_a_name_no_entry_holds(self, project, capsys,
                                                                  monkeypatch):
        assert main(["queue", "add", "a"]) == 0
        capsys.readouterr()
        assert main(["session", "start", "other-work", "--json"]) == 0
        assert _json(capsys)["warning"] is None

        def broken(root):
            raise UsageError("no queue")

        monkeypatch.setattr(chain, "read_inputs", broken)
        assert main(["session", "start", "a-Q1", "--json"]) == 0
        assert _json(capsys)["warning"] is None

    def test_oracle_chain_start_refuses_a_held_chain(self, project, capsys, monkeypatch):
        assert main(["oracle", "projects", "add", str(project)]) == 0
        domain = _domain(project)
        for ref in ("a", "b", "c", "d"):
            domain.add(ref)
        domain.wait_on("Q1", ["Q2"])
        domain.wait_on("Q3", ["Q1"])
        domain.mark("Q2", "done", reason=carried_reason(["Q3"]))

        class Step:
            def current(self, key):
                return []

            def start_now(self, key, name, root, candidate, settings, now):
                return ([{"project": name, "action": "started", "detail": candidate.ref}],
                        {"name": "w", "pid": 1})

        monkeypatch.setattr(cli_main, "_oracle_chain_step", lambda index, notifier: Step())
        monkeypatch.setattr(cli_main, "_oracle_notifier", lambda: None)
        capsys.readouterr()
        assert main(["oracle", "chain", "start", "demo"]) == 2
        err = capsys.readouterr().err
        assert "held by a loop" in err and "--entry" in err
        assert main(["oracle", "chain", "start", "demo", "--entry", "Q4"]) == 0

    def test_oracle_chain_start_says_a_dependency_started_out_of_rank(self, project, capsys,
                                                                     monkeypatch):
        assert main(["oracle", "projects", "add", str(project)]) == 0
        domain = _domain(project)
        for ref in ("a", "b", "c"):
            domain.add(ref)
        domain.wait_on("Q1", ["Q3"])
        started: list = []

        class Step:
            def current(self, key):
                return []

            def start_now(self, key, name, root, candidate, settings, now):
                started.append(candidate.entry)
                return ([{"project": name, "action": "started", "detail": candidate.ref}],
                        {"name": "w", "pid": 1})

        monkeypatch.setattr(cli_main, "_oracle_chain_step", lambda index, notifier: Step())
        monkeypatch.setattr(cli_main, "_oracle_notifier", lambda: None)
        capsys.readouterr()
        assert main(["oracle", "chain", "start", "demo"]) == 0
        assert started == ["Q3"]
        assert "starts out of rank" in capsys.readouterr().out

    def test_session_next_dry_run_says_the_hold(self, project, capsys, monkeypatch):
        held = _successor(_carried_loop())

        class Hands:
            def choose(self, order):
                return held

        monkeypatch.setattr(cli_main, "_hand_over_hands", lambda order: (Hands(), 30))
        assert main(["session", "start", "task"]) == 0
        assert main(["session", "plan", "add", "work"]) == 0
        capsys.readouterr()
        assert main(["session", "next", "--dry-run", "--json"]) == 0
        out = _json(capsys)
        assert out["verdict"] == HELD and out["hold"]["entry"] == "Q1"
        assert main(["session", "next", "--dry-run"]) == 0
        assert "held by a loop" in capsys.readouterr().out


def test_a_candidate_note_rides_the_verdict_document():
    candidate = Candidate("queue", "IDEA_4", entry="Q4", note="Started out of rank: x.")
    verdict = chain.Verdict("start", mode="auto", candidate=candidate)
    assert verdict.to_dict()["candidate"]["note"] == "Started out of rank: x."
