"""ADR-027 ruling 22 (IDEA_082): a queue entry waits on what it names.

Each layer where it lives. ``core/queue`` owns ``waits_on`` and the pure
judgement of each dependency (``waits``, ``waiting``), the work items'
standing (``item_standings``), ranges, cycles, waiters and the form of a done
entry's carriers. ``domains/queue`` checks a wait when it is written, refuses
to remove an entry another waits on, keeps it from the mirror, carries waits
on a retry and strands an entry whose wait can never finish. ``oracle/chain``
passes a waiting entry over and names what is stranded; ``oracle/chainstep``
has the hands strand it with one notice; ``oracle/chainview`` and
``oracle/panel`` say what an entry waits on; ``invariant queue`` and
``invariant oracle chain`` join them.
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
from invariant.core import queue as queue_record
from invariant.core.errors import ManifestError, StateError, UsageError
from invariant.core.machines import load_item_machine
from invariant.core.manifest import DEFAULTS, Manifest
from invariant.core.queue import (
    DELIVERED,
    ITEM_CLOSED,
    ITEM_OPEN,
    MET,
    NEVER,
    PENDING,
    Queue,
    Wait,
)
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain
from invariant.oracle import chain, chainview, panel
from invariant.oracle.chain import ChainSettings
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.scan import ScanCache

NOON = time.mktime((2026, 11, 28, 12, 0, 0, 0, 0, -1))


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture(autouse=True)
def _scan_without_a_probe(monkeypatch):
    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())


@pytest.fixture(autouse=True)
def _fresh_usage(monkeypatch):
    from invariant.oracle.usage import PlanUsage

    monkeypatch.setattr(cli_main, "_oracle_plan_usage", lambda index: lambda: PlanUsage(
        weekly=10.0, weekly_resets_at=None, five_hour=1.0, five_hour_resets_at=None,
        read_at=time.time()))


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


def _file(item_type: str, title: str) -> str:
    assert main(["item", "new", item_type, "--title", title, "--json"]) == 0
    return _domain(Path.cwd()).items.list()[-1].id


def _move(item: str, *states: str) -> None:
    for state in states:
        argv = ["item", "transition", item, state]
        if state in ("reproduced", "fixed"):
            argv += ["--evidence", "deadbeef"]
        assert main(argv) == 0, state


def _set_chain(root: Path, **values) -> None:
    path = root / ".claude" / "invariant.yaml"
    text = path.read_text(encoding="utf-8")
    lines = ["oracle:", "  chain:"] + [f"    {k}: {json.dumps(v)}" for k, v in values.items()]
    path.write_text(text + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def _json(capsys) -> dict:
    return json.loads(capsys.readouterr().out)


def _labels(*refs: str) -> Queue:
    q = Queue()
    for ref in refs:
        q.add(ref, added_by="user")
    return q


# -- the record -------------------------------------------------------------------


class TestTheRecord:
    def test_waits_on_is_left_out_while_unset_and_kept_when_set(self, tmp_path):
        q = _labels("a")
        assert "waits_on" not in q.entries[0].to_dict()
        entry = q.add("b", added_by="user", waits_on=["Q1", "IDEA_7"])
        assert entry.to_dict()["waits_on"] == ["Q1", "IDEA_7"]
        path = tmp_path / "queue.json"
        queue_record.write_queue(path, q)
        assert queue_record.read_queue(path).find("Q2").waits_on == ["Q1", "IDEA_7"]

    @pytest.mark.parametrize("bad", ["Q1", [1], [""], {"a": 1}])
    def test_a_malformed_waits_on_is_refused_naming_the_entry(self, bad):
        raw = {"version": 1, "next": 2,
               "entries": [{"id": "Q1", "ref": "a", "waits_on": bad}]}
        with pytest.raises(StateError, match="Q1.*waits_on"):
            queue_record.parse(raw)

    def test_carried_reason_round_trips(self):
        reason = queue_record.carried_reason(["Q9", "IDEA_3"])
        q = _labels("a")
        q.mark("Q1", "done", reason=reason)
        assert queue_record.carriers_of(q.find("Q1")) == ["Q9", "IDEA_3"]
        q.mark("Q1", "done", reason="something else")
        assert queue_record.carriers_of(q.find("Q1")) == []
        q.mark("Q1", "queued")
        assert queue_record.carriers_of(q.find("Q1")) == []

    def test_a_range_is_expanded_to_the_entries_the_queue_holds(self):
        q = _labels("a", "b", "c", "d")
        q.remove("Q3")
        assert queue_record.expand_waits(q, ["Q1-Q4", "IDEA_1,Q2", " Q4 "]) == [
            "Q1", "Q2", "Q4", "IDEA_1"]
        assert queue_record.expand_waits(q, ["Q4-Q2"]) == ["Q2", "Q4"]

    def test_a_range_endpoint_the_queue_does_not_hold_is_refused(self):
        q = _labels("a", "b")
        with pytest.raises(UsageError, match="Q9"):
            queue_record.expand_waits(q, ["Q1-Q9"])

    def test_waiters_are_the_queued_entries_naming_an_entry(self):
        q = _labels("a")
        q.add("b", added_by="user", waits_on=["Q1"])
        q.add("c", added_by="user", waits_on=["Q1"])
        q.mark("Q3", "done")
        assert [e.id for e in queue_record.waiters(q, "Q1")] == ["Q2"]
        assert queue_record.waiters(q, "Q2") == []

    def test_a_cycle_is_found_through_the_entries_waits(self):
        q = _labels("a")
        q.add("b", added_by="user", waits_on=["Q1"])
        q.add("c", added_by="user", waits_on=["Q2", "IDEA_1"])

        def through(entry, *deps):
            return queue_record.loop_through(q, entry, [
                queue_record.Link(entry, queue_record.WAITS_ON, d) for d in deps
                if queue_record.is_entry_id(d)])

        assert through("Q1", "Q3").entries == ["Q1", "Q3", "Q2"]
        assert through("Q1", "Q3").said() == "Q1 → Q3 → Q2 → Q1"
        assert through("Q3", "Q1") is None
        assert through("Q1", "IDEA_1") is None


class _Machine:
    def __init__(self, delivered, terminal, states):
        self._delivered = tuple(delivered)
        self.terminal = frozenset(terminal)
        self.states = {s: None for s in states}

    def states_with_role(self, role):
        assert role == queue_record.DELIVERED_ROLE
        return self._delivered


class _Item:
    def __init__(self, id, type, status):
        self.id, self.type, self.status = id, type, status


class TestItemStandings:
    def test_the_shipped_machines_carry_the_delivered_role(self):
        assert load_item_machine("idea").states_with_role("delivered") == ("done",)
        assert set(load_item_machine("bug").states_with_role("delivered")) == {
            "fixed", "verified", "closed"}

    def test_each_item_stands_delivered_open_or_closed(self):
        machine = _Machine(["done"], ["done", "dropped"], ["proposed", "done", "dropped"])
        items = [_Item("IDEA_1", "idea", "done"), _Item("IDEA_2", "idea", "proposed"),
                 _Item("IDEA_3", "idea", "dropped")]
        got = queue_record.item_standings(items, lambda t: machine)
        assert got == {"IDEA_1": (DELIVERED, "done"), "IDEA_2": (ITEM_OPEN, "proposed"),
                       "IDEA_3": (ITEM_CLOSED, "dropped")}

    def test_the_configured_states_replace_the_role_for_their_type(self):
        machine = _Machine(["done"], ["done", "dropped"], ["proposed", "done", "dropped"])
        items = [_Item("IDEA_1", "idea", "done"), _Item("IDEA_2", "idea", "dropped")]
        got = queue_record.item_standings(items, lambda t: machine, {"idea": ["dropped"]})
        assert got["IDEA_1"] == (ITEM_CLOSED, "done")
        assert got["IDEA_2"] == (DELIVERED, "dropped")

    def test_a_configured_state_the_machine_lacks_is_refused(self):
        machine = _Machine(["done"], ["done"], ["proposed", "done"])
        with pytest.raises(UsageError, match="delivered_states.idea.*shipped"):
            queue_record.item_standings([_Item("IDEA_1", "idea", "done")], lambda t: machine,
                                        {"idea": ["shipped"]})


def _items(**standings) -> dict:
    return {k: v for k, v in standings.items()}


class TestTheJudgement:
    def test_an_entry_dependency_is_pending_until_done(self):
        q = _labels("a")
        waiter = q.add("b", added_by="user", waits_on=["Q1"])
        assert queue_record.waits(q, waiter, {}) == [Wait("Q1", PENDING, "Q1 (queued)")]
        q.mark("Q1", "started", session="s1")
        assert queue_record.waits(q, waiter, {})[0].state == PENDING
        q.mark("Q1", "done")
        assert queue_record.waits(q, waiter, {}) == [Wait("Q1", MET, "Q1 (done)")]

    def test_a_failed_entry_is_followed_to_its_newest_retry(self):
        q = _labels("a")
        waiter = q.add("b", added_by="user", waits_on=["Q1"])
        q.mark("Q1", "failed", reason="no window")
        assert queue_record.waits(q, waiter, {})[0].state == NEVER
        assert "no retry left" in queue_record.waits(q, waiter, {})[0].why
        q.add("a", added_by="oracle", retry_of="Q1")
        got = queue_record.waits(q, waiter, {})[0]
        assert got.state == PENDING and "Q3" in got.why
        q.mark("Q3", "failed", reason="again")
        assert queue_record.waits(q, waiter, {})[0].state == NEVER
        q.add("a", added_by="oracle", retry_of="Q1")
        q.mark("Q4", "done")
        assert queue_record.waits(q, waiter, {})[0].state == MET

    def test_a_done_entry_that_left_a_remainder_is_followed_to_its_carriers(self):
        q = _labels("a", "rest")
        waiter = q.add("b", added_by="user", waits_on=["Q1"])
        q.mark("Q1", "done", reason=queue_record.carried_reason(["Q2", "IDEA_4"]))
        got = queue_record.waits(q, waiter, {"IDEA_4": (DELIVERED, "done")})[0]
        assert got.state == PENDING and "Q2 (queued)" in got.why
        q.mark("Q2", "done")
        assert queue_record.waits(q, waiter, {"IDEA_4": (DELIVERED, "done")})[0].state == MET
        assert queue_record.waits(q, waiter, {"IDEA_4": (ITEM_OPEN, "accepted")})[0].state == (
            PENDING)
        assert queue_record.waits(q, waiter, {"IDEA_4": (ITEM_CLOSED, "dropped")})[0].state == (
            NEVER)

    def test_a_carrier_that_is_the_waiter_itself_is_met(self):
        q = _labels("a")
        waiter = q.add("b", added_by="user", waits_on=["Q1"])
        q.mark("Q1", "done", reason=queue_record.carried_reason(["Q2"]))
        assert queue_record.waits(q, waiter, {})[0].state == MET

    def test_carriers_that_name_each_other_are_judged_once(self):
        q = _labels("a", "b")
        waiter = q.add("c", added_by="user", waits_on=["Q1"])
        q.mark("Q1", "done", reason=queue_record.carried_reason(["Q2"]))
        q.mark("Q2", "done", reason=queue_record.carried_reason(["Q1"]))
        assert queue_record.waits(q, waiter, {})[0].state == MET

    def test_a_removed_entry_can_never_finish(self):
        q = _labels("a")
        waiter = q.add("b", added_by="user", waits_on=["Q1"])
        q.remove("Q1")
        got = queue_record.waits(q, waiter, {})[0]
        assert got.state == NEVER and "removed" in got.why

    def test_an_item_dependency_is_its_standing(self):
        q = Queue()
        waiter = q.add("b", added_by="user", waits_on=["IDEA_1", "BUG_2", "IDEA_3", "IDEA_9"])
        got = queue_record.waits(q, waiter, {"IDEA_1": (DELIVERED, "done"),
                                             "BUG_2": (ITEM_OPEN, "reproduced"),
                                             "IDEA_3": (ITEM_CLOSED, "dropped")})
        assert [w.state for w in got] == [MET, PENDING, NEVER, NEVER]
        assert got[1].why == "BUG_2 (reproduced)"
        assert "no such work item" in got[3].why

    def test_without_the_items_read_an_item_dependency_is_pending(self):
        q = Queue()
        waiter = q.add("b", added_by="user", waits_on=["IDEA_1"])
        assert queue_record.waits(q, waiter, None)[0].state == PENDING

    def test_waiting_names_each_queued_entry_and_its_unmet_dependencies(self):
        q = _labels("a", "b")
        q.add("c", added_by="user", waits_on=["Q1", "Q2"])
        q.add("d", added_by="user", waits_on=["Q2"])
        q.add("e", added_by="user")
        q.mark("Q2", "done")
        got = queue_record.waiting(q, {})
        assert list(got) == ["Q3"]
        assert [w.on for w in got["Q3"]] == ["Q1"]
        assert Wait("Q1", PENDING, "Q1 (queued)").to_dict() == {
            "on": "Q1", "state": PENDING, "why": "Q1 (queued)"}


class TestThePlanPage:
    def test_the_table_has_a_waits_on_cell(self):
        q = _labels("a")
        q.add("b", added_by="user", waits_on=["Q1", "IDEA_7"])
        text = queue_record.render_page(q, source="docs/queue.json", needs={"IDEA_7"},
                                        is_item=lambda r: r.startswith("IDEA_"))
        assert "     - Waits on" in text
        assert "     - Q1, :need:`IDEA_7`" in text
        assert "     - none" in text


# -- the domain --------------------------------------------------------------------


class TestTheDomain:
    def test_add_stores_waits_and_an_items_entry_as_the_item(self, project):
        item = _file("idea", "Store move")
        domain = _domain(project)
        domain.add(item)
        domain.add("ADR-35 inc 1")
        entry = domain.add("sweep", waits_on=["Q1-Q2"])
        assert entry.waits_on == [item, "Q2"]
        assert any(f"Q1 is {item}" in line for line in domain.told)

    def test_add_says_a_finished_dependency_and_accepts_it(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.mark("Q1", "done")
        entry = domain.add("b", waits_on=["Q1"])
        assert entry.waits_on == ["Q1"]
        assert any("finished already" in line for line in domain.told)

    @pytest.mark.parametrize("ref,match", [
        ("Q9", "no entry Q9"),
        ("IDEA_99", "IDEA_99 names no work item"),
        ("ADR-9 inc 1", "neither a queue entry"),
    ])
    def test_add_refuses_what_cannot_be_waited_on_and_writes_nothing(self, project, ref,
                                                                    match):
        domain = _domain(project)
        domain.add("a")
        with pytest.raises(UsageError, match=match):
            domain.add("b", waits_on=[ref])
        assert [e.id for e in domain.list().entries] == ["Q1"]

    def test_add_refuses_a_dependency_that_can_never_finish(self, project):
        item = _file("idea", "Gone")
        _move(item, "dropped")
        domain = _domain(project)
        domain.add("a")
        domain.fail("Q1", "no window")
        for ref in (item, "Q1"):
            with pytest.raises(UsageError, match="never finish"):
                domain.add("b", waits_on=[ref])

    def test_wait_on_replaces_clears_and_refuses_a_cycle(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.add("b", waits_on=["Q1"])
        domain.add("c")
        assert domain.wait_on("Q2", ["Q3"]).waits_on == ["Q3"]
        with pytest.raises(UsageError, match="cycle: Q3 → Q2 → Q3"):
            domain.wait_on("Q3", ["Q2"])
        with pytest.raises(UsageError, match="itself"):
            domain.wait_on("Q3", ["Q3"])
        assert domain.list().find("Q3").waits_on is None
        assert domain.wait_on("Q2", None).waits_on is None

    def test_wait_on_takes_only_a_queued_entry(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.add("b")
        domain.mark("Q1", "done")
        with pytest.raises(UsageError, match="Q1 is done"):
            domain.wait_on("Q1", ["Q2"])

    def test_remove_of_an_entry_others_wait_on_is_refused_naming_them(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.add("b", waits_on=["Q1"])
        with pytest.raises(UsageError, match="Q2 waits on it"):
            domain.remove("Q1")
        assert domain.remove("Q2").id == "Q2"
        assert domain.remove("Q1").id == "Q1"

    def test_the_mirror_keeps_an_entry_another_waits_on_by_its_id(self, project):
        item = _file("idea", "Mirrored")
        domain = _domain(project)
        domain.mirror()
        domain.add("hand")
        path = domain.path
        raw = json.loads(path.read_text())
        raw["entries"][1]["waits_on"] = ["Q1"]
        path.write_text(json.dumps(raw))
        _move(item, "dropped")
        out = domain.mirror()
        assert out["removed"] == []
        assert domain.list().find("Q1").ref == item

    def test_a_retry_added_by_hand_carries_the_waits(self, project):
        """ADR-038 ruling 5: the chain queues no retry; the user's carries the waits."""
        domain = _domain(project)
        domain.add("a")
        domain.add("b", waits_on=["Q1"])
        domain.fail("Q2", "no window")
        assert [e.id for e in domain.list().entries] == ["Q1", "Q2"]
        retry = domain.add("b", retry_of="Q2")
        assert retry.waits_on == ["Q1"]

    def test_strand_marks_a_queued_entry_failed_with_its_reason(self, project):
        """ADR-027 ruling 24 (D78): failed, never a proposal."""
        domain = _domain(project)
        domain.add("a")
        entry = domain.strand("Q1", "waits on Q9, which was removed")
        assert (entry.state, entry.mode, entry.reason) == (
            "failed", None, "waits on Q9, which was removed")
        again = domain.strand("Q1", "other")
        assert (again.state, again.reason) == ("failed", "waits on Q9, which was removed")


# Repro for BUG_194 — see the work-item entry.
def test_BUG_194_wait_closing_a_cycle_through_a_carried_by_link_is_refused(project):
    """Q1 waits on Q2; Q2 is done with the rest carried by Q3; Q3 waiting on
    Q1 closes a cycle (D64 follows the carrier), so ``queue wait-on`` refuses
    it, naming the loop, and writes nothing (ADR-027: "any cycle" is refused)."""
    domain = _domain(project)
    domain.add("a")
    domain.add("b")
    domain.add("c")
    domain.wait_on("Q1", ["Q2"])
    domain.mark("Q2", "done", reason=queue_record.carried_reason(["Q3"]))
    q = domain.list()
    held = queue_record.waits(q, q.find("Q1"), {})[0]
    assert held.state == PENDING and "carried by Q3" in held.why
    with pytest.raises(UsageError, match="cycle") as refused:
        domain.wait_on("Q3", ["Q1"])
    assert all(e in str(refused.value) for e in ("Q1", "Q2", "Q3"))
    assert domain.list().find("Q3").waits_on is None


# -- the decision -----------------------------------------------------------------


def _decide(queue, items=None, settings=None, ready=()):
    return chain.decide(queue=queue, ready=list(ready), settings=settings or ChainSettings(),
                        live=[], windows=0, now=datetime(2026, 11, 28, 12, tzinfo=timezone.utc),
                        items=items)


class TestTheDecision:
    def test_a_waiting_entry_is_passed_over_and_the_next_runs(self):
        q = _labels("first", "second")
        q.find("Q1").waits_on = ["IDEA_1"]
        verdict = _decide(q, {"IDEA_1": (ITEM_OPEN, "accepted")})
        assert verdict.candidate.entry == "Q2"
        assert any("Q1 waits on IDEA_1 (accepted)" in r for r in verdict.reasons)
        assert verdict.to_dict()["waiting"] == [{"entry": "Q1", "ref": "first", "waits": [
            {"on": "IDEA_1", "state": PENDING, "why": "IDEA_1 (accepted)"}]}]
        assert verdict.stranded == []

    def test_once_every_dependency_is_met_it_starts(self):
        q = _labels("first", "second")
        q.find("Q1").waits_on = ["IDEA_1"]
        verdict = _decide(q, {"IDEA_1": (DELIVERED, "done")})
        assert verdict.candidate.entry == "Q1"
        assert verdict.waiting == []

    def test_with_every_entry_waiting_the_backlog_is_consulted(self):
        from invariant.oracle.chain import Ready

        q = _labels("first")
        q.find("Q1").waits_on = ["IDEA_1"]
        verdict = _decide(q, {"IDEA_1": (ITEM_OPEN, "accepted")},
                          ready=[Ready("IDEA_2", "Two", "proposed")])
        assert verdict.candidate.ref == "IDEA_2"
        assert any("every queued entry waits" in r for r in verdict.reasons)
        assert _decide(q, {"IDEA_1": (ITEM_OPEN, "accepted")}).verdict == "idle"

    def test_a_wait_that_can_never_finish_is_stranded_not_started(self):
        q = _labels("first", "second")
        q.find("Q1").waits_on = ["IDEA_1"]
        verdict = _decide(q, {"IDEA_1": (ITEM_CLOSED, "dropped")})
        assert verdict.candidate.entry == "Q2"
        assert verdict.to_dict()["stranded"] == [{
            "entry": "Q1", "ref": "first",
            "reason": "waits on IDEA_1, which is dropped and can never be delivered"}]

    def test_a_propose_entry_is_never_stranded(self):
        q = Queue()
        q.add("first", added_by="user", mode="propose", waits_on=["IDEA_1"])
        verdict = _decide(q, {"IDEA_1": (ITEM_CLOSED, "dropped")})
        assert verdict.stranded == [] and [p.entry for p in verdict.proposals] == ["Q1"]

    def test_a_waiting_mirrored_entry_is_not_offered(self):
        q = Queue()
        q.add("IDEA_5", added_by="backlog", waits_on=["IDEA_1"])
        verdict = _decide(q, {"IDEA_1": (ITEM_OPEN, "accepted")},
                          ChainSettings(backlog="propose"))
        assert verdict.proposals == []

    def test_by_hand_skips_a_waiting_entry(self):
        q = _labels("first", "second")
        q.find("Q1").waits_on = ["Q2"]
        waits = queue_record.waiting(q, {})
        assert chain.by_hand(q, [], waits).entry == "Q2"
        assert chain.by_hand(q, []).entry == "Q1"


class TestTheReaders:
    def test_read_inputs_reads_standings_only_when_an_entry_waits(self, project):
        item = _file("idea", "One")
        domain = _domain(project)
        domain.add("a")
        assert chain.read_inputs(project).items is None
        domain.add("b", waits_on=[item])
        assert chain.read_inputs(project).items[item] == (ITEM_OPEN, "proposed")
        assert chain.read_standings(project)[item] == (ITEM_OPEN, "proposed")


# -- the step ---------------------------------------------------------------------


class Hands:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def start(self, key, label, prompt, entry=None):
        self.calls.append(("start", key, label))
        return {"name": f"demo-{label}", "pid": 4242}

    def begin(self, key, entry, ref):
        self.calls.append(("begin", key, entry, ref))
        return entry or "Q50"

    def mark(self, key, entry, state, session=None, reason=None):
        self.calls.append(("mark", key, entry, state))

    def fail(self, key, entry, reason):
        return None

    def strand(self, key, entry, reason):
        self.calls.append(("strand", key, entry, reason))

    def as_hands(self, strand=True) -> ChainHands:
        return ChainHands(start=self.start, begin=self.begin, mark=self.mark, fail=self.fail,
                          strand=self.strand if strand else None)


KEY = "/state/demo"


class Inputs:
    def __init__(self, queue, items):
        self.queue = queue
        self.ready = []
        self.settings = ChainSettings()
        self.unreproduced = {}
        self.items = items


def _doc() -> dict:
    return {"projects": [{"project": {"key": KEY, "name": "demo", "root": "/work/demo"},
                          "rows": []}]}


def _step(home, hands, inputs, strand=True):
    notifier = RecordingNotifier()
    step = ChainStep(home, hands.as_hands(strand), notifier,
                     reader=lambda root: inputs, session_end=lambda root, sid: "live",
                     pid_alive=lambda pid: True, log=lambda message: None)
    return step, notifier


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


class TestTheStep:
    def test_a_stranded_entry_is_marked_failed_once_with_one_notice(self, home):
        q = _labels("first")
        q.find("Q1").waits_on = ["Q9"]
        hands = Hands()
        step, notifier = _step(home, hands, Inputs(q, {}))
        actions = step.step(_doc(), NOON)
        assert ("strand", KEY, "Q1", "waits on Q9, which was removed from the queue") in (
            hands.calls)
        assert [a["action"] for a in actions] == ["stranded"]
        assert "marked failed" in actions[0]["detail"]
        assert "proposal" not in actions[0]["detail"]
        assert "oracle chain start" not in actions[0]["detail"]
        assert len(notifier.sent) == 1
        q.find("Q1").state = "failed"
        assert step.step(_doc(), NOON + 5) == []
        assert len(notifier.sent) == 1

    def test_without_the_strand_hand_the_entry_is_only_passed_over(self, home):
        q = _labels("first")
        q.find("Q1").waits_on = ["Q9"]
        hands = Hands()
        step, _notifier = _step(home, hands, Inputs(q, {}), strand=False)
        assert step.step(_doc(), NOON) == []
        assert hands.calls == []

    def test_a_strand_that_fails_is_logged_and_the_step_goes_on(self, home):
        q = _labels("first")
        q.find("Q1").waits_on = ["Q9"]
        hands = Hands()

        def broken(key, entry, reason):
            raise UsageError("the queue moved")

        hands.strand = broken
        step, _notifier = _step(home, hands, Inputs(q, {}))
        assert step.step(_doc(), NOON) == []

    def test_a_waiting_head_is_passed_over_silently(self, home):
        q = _labels("first", "second")
        q.find("Q1").waits_on = ["Q2"]
        hands = Hands()
        step, _notifier = _step(home, hands, Inputs(q, {}))
        actions = step.step(_doc(), NOON)
        # ADR-038 D7: the step starts nothing; it says nothing of a waiting entry
        assert actions == [] and hands.calls == []
        verdict = chain.decide(queue=q, ready=[], settings=ChainSettings(), live=[],
                               windows=0, now=datetime.fromtimestamp(NOON).astimezone(),
                               items={})
        assert verdict.candidate.entry == "Q2"


# -- the phone --------------------------------------------------------------------


class TestThePhone:
    def test_the_entry_line_says_what_it_waits_on_before_serves(self):
        line = panel._entry_line({"added_by": "user", "waits_on": ["Q215", "IDEA_81"],
                                  "serves": "IDEA_9"})
        assert line == "Waits on Q215, IDEA_81 · Serves IDEA_9 · Added by you"

    def test_the_read_carries_unmet_waits_and_offers_no_remove_on_a_waited_entry(self,
                                                                                 tmp_path):
        q = _labels("first", "second", "third")
        q.find("Q2").waits_on = ["Q1", "IDEA_1"]
        reader = chainview.ChainReader(tmp_path, usage=lambda: None,
                                       queues=lambda root: q,
                                       standings=lambda root: {"IDEA_1": (DELIVERED, "done")},
                                       ledger=lambda home: {"projects": {}})
        out = reader.read(_doc())["projects"][KEY]
        rows = {e["id"]: e for e in out["entries"]}
        assert rows["Q2"]["waits_on"] == ["Q1"]
        assert rows["Q1"]["waits_on"] == []
        removes = {o["arg"] for o in out["offered"] if o["action"] == "remove"}
        assert removes == {"Q2", "Q3"}

    def test_the_standings_are_read_again_once_a_minute(self, tmp_path):
        q = _labels("a")
        q.find("Q1").waits_on = ["IDEA_1"]
        reads: list[str] = []
        clock = {"now": NOON}

        def standings(root):
            reads.append(root)
            return {"IDEA_1": (ITEM_OPEN, "accepted")}

        reader = chainview.ChainReader(tmp_path, usage=lambda: None, queues=lambda root: q,
                                       standings=standings, clock=lambda: clock["now"],
                                       ledger=lambda home: {"projects": {}})
        reader.read(_doc())
        clock["now"] += 30
        reader.read(_doc())
        assert len(reads) == 1
        clock["now"] += 31
        reader.read(_doc())
        assert len(reads) == 2

    def test_the_read_skips_the_standings_when_nothing_waits(self, tmp_path):
        def never(root):
            raise AssertionError("not read")

        reader = chainview.ChainReader(tmp_path, usage=lambda: None,
                                       queues=lambda root: _labels("a"), standings=never,
                                       ledger=lambda home: {"projects": {}})
        assert reader.read(_doc())["projects"][KEY]["entries"][0]["waits_on"] == []

    def test_standings_that_cannot_be_read_leave_item_waits_pending(self, tmp_path):
        def broken(root):
            raise UsageError("no backlog")

        q = _labels("a")
        q.find("Q1").waits_on = ["IDEA_1"]
        reader = chainview.ChainReader(tmp_path, usage=lambda: None, queues=lambda root: q,
                                       standings=broken, ledger=lambda home: {"projects": {}})
        assert reader.read(_doc())["projects"][KEY]["entries"][0]["waits_on"] == ["IDEA_1"]


# -- the settings ------------------------------------------------------------------


class TestTheSettings:
    def test_delivered_states_defaults_to_null(self):
        assert DEFAULTS["oracle"]["chain"]["delivered_states"] is None

    @pytest.mark.parametrize("bad", ["done", {"task": ["done"]}, {"idea": []}, {"idea": [1]}])
    def test_a_malformed_delivered_states_is_refused_at_load(self, project, bad):
        _set_chain(project, delivered_states=bad)
        with pytest.raises(ManifestError, match="delivered_states"):
            Manifest.locate(project)

    def test_a_project_names_its_own_delivered_states(self, project):
        item = _file("idea", "One")
        _set_chain(project, delivered_states={"idea": ["proposed"]})
        domain = _domain(project)
        domain.add("a", waits_on=[item])
        assert any("finished already" in line for line in domain.told)


# -- the commands ------------------------------------------------------------------


class TestTheCommands:
    def test_queue_add_waits_on_and_list_shows_it(self, project, capsys):
        item = _file("idea", "Store")
        assert main(["queue", "add", "a"]) == 0
        assert main(["queue", "add", item]) == 0
        capsys.readouterr()
        assert main(["queue", "add", "sweep", "--waits-on", "Q1", "--waits-on", "Q2"]) == 0
        text = capsys.readouterr().out
        assert f"Q2 is {item}" in text
        assert f"(waits on Q1, {item})" in text
        assert main(["queue", "list", "--json"]) == 0
        assert _json(capsys)["entries"][2]["waits_on"] == ["Q1", item]

    def test_queue_add_refuses_an_unknown_entry(self, project, capsys):
        assert main(["queue", "add", "sweep", "--waits-on", "Q7"]) == 2
        assert "no entry Q7" in capsys.readouterr().err

    def test_queue_wait_on_sets_and_clears(self, project, capsys):
        assert main(["queue", "add", "a"]) == 0
        assert main(["queue", "add", "b"]) == 0
        capsys.readouterr()
        assert main(["queue", "wait-on", "Q2", "Q1", "--json"]) == 0
        assert _json(capsys)["entry"]["waits_on"] == ["Q1"]
        assert main(["queue", "wait-on", "Q2", "Q1"]) == 0
        assert "Q2 waits on Q1 (queued)" in capsys.readouterr().out
        assert main(["queue", "wait-on", "Q2", "--clear"]) == 0
        assert "Q2 waits on nothing" in capsys.readouterr().out
        assert main(["queue", "wait-on", "Q2"]) == 2
        assert main(["queue", "wait-on", "Q2", "Q1", "--clear"]) == 2

    def test_queue_remove_is_refused_while_another_waits(self, project, capsys):
        assert main(["queue", "add", "a"]) == 0
        assert main(["queue", "add", "b", "--waits-on", "Q1"]) == 0
        capsys.readouterr()
        assert main(["queue", "remove", "Q1"]) == 2
        assert "Q2 waits on it" in capsys.readouterr().err

    def test_the_real_hands_strand_through_the_domain(self, project):
        assert main(["queue", "add", "a"]) == 0
        assert main(["oracle", "projects", "add", str(project)]) == 0
        index = cli_main._project_index()
        key = index.match(str(project)).key
        cli_main._real_chain_hands(index).strand(key, "Q1", "waits on Q9, which was removed")
        entry = _domain(project).list().find("Q1")
        assert (entry.state, entry.mode) == ("failed", None)

    def test_oracle_next_and_chain_status_name_the_waits(self, project, capsys):
        item = _file("idea", "Store")
        assert main(["oracle", "projects", "add", str(project)]) == 0
        _set_chain(project, mirror=False)
        assert main(["queue", "add", "sweep", "--waits-on", item]) == 0
        assert main(["queue", "add", "other"]) == 0
        capsys.readouterr()
        assert main(["oracle", "next", "demo", "--json"]) == 0
        out = _json(capsys)
        assert out["candidate"]["entry"] == "Q2"
        assert out["waiting"][0]["entry"] == "Q1"
        assert main(["oracle", "chain", "status", "demo"]) == 0
        assert f"Q1 waits on {item} (proposed)" in capsys.readouterr().out
        assert main(["oracle", "chain", "status", "demo", "--json"]) == 0
        assert _json(capsys)["projects"][0]["waiting"][0]["entry"] == "Q1"

    def test_chain_status_says_a_queue_it_cannot_read(self, project, capsys, monkeypatch):
        assert main(["oracle", "projects", "add", str(project)]) == 0

        def broken(root):
            raise StateError("the queue is torn")

        monkeypatch.setattr(chain, "read_inputs", broken)
        capsys.readouterr()
        assert main(["oracle", "chain", "status", "demo"]) == 0
        assert "queue not read: the queue is torn" in capsys.readouterr().out

    def test_chain_start_bare_skips_a_waiting_entry_and_entry_overrides(self, project,
                                                                       monkeypatch):
        assert main(["oracle", "projects", "add", str(project)]) == 0
        _set_chain(project, mirror=False)
        assert main(["queue", "add", "b"]) == 0
        assert main(["queue", "add", "a", "--waits-on", "Q1", "--at", "1"]) == 0
        started: list = []

        class Step:
            def current(self, key):
                return None

            def start_now(self, key, name, root, candidate, settings, now):
                started.append(candidate.entry)
                return [{"project": name, "action": "started", "detail": candidate.ref}], {
                    "name": "w", "pid": 1}

        monkeypatch.setattr(cli_main, "_oracle_chain_step", lambda index, notifier: Step())
        monkeypatch.setattr(cli_main, "_oracle_notifier", lambda: None)
        assert main(["oracle", "chain", "start", "demo"]) == 0
        assert started == ["Q1"]
        assert main(["oracle", "chain", "start", "demo", "--entry", "Q2", "--json"]) == 0
        assert started == ["Q1", "Q2"]


class TestTheReviewerGuidance:
    def test_the_shipped_reviewer_names_waits_on(self):
        from importlib.resources import files

        text = (files("invariant.data") / "agents" / "compliance-reviewer.md").read_text(
            encoding="utf-8")
        assert "waits-on" in text and "--waits-on" in text
