"""ADR-031 increment 7 (BUG_172): a chained session accounts for its brief,
and an accepted decision record's increments are carried.

D17: ``session brief met | left "<line>" --carried-by <id>...`` and the gate
``session.brief_accounted``. D18: the chain's ``partial`` end. D20: the rows
of a record's ``Increments`` table (``core/docformat.rst_increments``), an
entry's ``increment`` and the gate ``docs.increments_carried``.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from test_adr_018_decisions import green_with, toy, with_index  # noqa: F401 - fixture
from test_adr_018_docs_build import build, commit, ctx, git, worktree, write

from invariant.cli.main import main
from invariant.core import queue as record
from invariant.core.docformat import rst_increments
from invariant.core.errors import UsageError
from invariant.core.manifest import Manifest
from invariant.core.queue import DONE, FAILED, STARTED, increments_of
from invariant.core.rules import evaluate
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain
from invariant.domains.session import BRIEF_STATES, SessionDomain
from invariant.oracle import chain
from invariant.oracle.chainstep import PARTIAL, ChainHands, ChainStep

NOON = time.mktime((2026, 11, 28, 12, 0, 0, 0, 0, -1))


# -- the increments table (D20) ---------------------------------------------

GRID = """\
Title
=====

Increments
----------

+-----+-----------------------+
| Inc | Builds                |
+=====+=======================+
| 1   | The first. **Built.** |
+-----+-----------------------+
| 2b  | The second, across    |
|     | two lines.            |
+-----+-----------------------+
|     | A row continuing 2b.  |
+-----+-----------------------+
| 3   | **Dropped** by        |
|     | :ref:`ruling 4        |
|     | <adr-009-ruling-4>`.  |
+-----+-----------------------+

Consequences
------------

+-----+------+
| 9   | not  |
+-----+------+
"""

LIST = """\
Increments
----------

.. list-table::
   :header-rows: 1

   * - Inc
     - Builds
   * - 1
     - The first.
       **built**
   * - 2
     - The second.
   * - 3
     - **Dropped**, citing nothing.
"""


class TestTheIncrementsTable:
    def test_a_grid_table_reads_its_rows_under_the_header(self):
        rows = rst_increments(GRID)
        assert [r.id for r in rows] == ["1", "2b", "3"]
        assert rows[0].built and not rows[0].dropped
        assert "continuing 2b" in rows[1].text and not rows[1].built
        assert rows[2].dropped and rows[2].ruling == "adr-009-ruling-4"

    def test_a_list_table_skips_its_header_rows(self):
        rows = rst_increments(LIST)
        assert [r.id for r in rows] == ["1", "2", "3"]
        assert rows[0].built and not rows[1].built
        assert rows[2].dropped and rows[2].ruling is None

    def test_a_page_with_no_increments_section_lists_none(self):
        assert rst_increments("Title\n=====\n\nText.\n") == []

    def test_a_grid_table_without_a_header_line_reads_every_row(self):
        text = "Increments\n----------\n\n+---+---+\n| 1 | a |\n+---+---+\n| 2 | b |\n+---+---+\n"
        assert [r.id for r in rst_increments(text)] == ["1", "2"]

    def test_text_before_the_table_and_no_table_list_none(self):
        assert rst_increments("Increments\n----------\n\nProse only.\n") == []


# -- the queue's part (D17, D20) --------------------------------------------


def _queue(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


class TestTheQueuesPart:
    def test_an_increment_reference_has_one_shape(self):
        assert record.check_increment(" DEC_ADR_035#2 ") == "DEC_ADR_035#2"
        assert record.check_increment("DEC_ADR_010#Fast follow") == "DEC_ADR_010#Fast follow"
        for bad in ("ADR-035 inc 2", "DEC_ADR_035", "#2", "DEC#2#3", ""):
            with pytest.raises(UsageError, match="<record need id>#<increment>"):
                record.check_increment(bad)

    def test_an_entry_keeps_its_increment_and_leaves_it_out_unset(self):
        queue = record.Queue()
        entry = queue.add("ADR-035 inc 2", added_by="user", increment="DEC_ADR_035#2")
        assert entry.to_dict()["increment"] == "DEC_ADR_035#2"
        assert "increment" not in queue.add("x", added_by="user").to_dict()
        again = record.parse(json.loads(json.dumps(queue.to_dict())))
        assert again.entries[0].increment == "DEC_ADR_035#2"

    def test_the_serving_entry_is_the_started_one_naming_the_session(self):
        queue = record.Queue()
        done = queue.add("a", added_by="user", state=DONE)
        done.session = "s1"
        assert record.serving_session(queue, "s1") is None
        live = queue.add("b", added_by="user", state=STARTED)
        live.session = "s1"
        assert record.serving_session(queue, "s1") is live
        assert record.serving_session(queue, None) is None

    def test_what_carries_a_remainder(self):
        queue = record.Queue()
        own = queue.add("own", added_by="user", state=STARTED)
        open_ = queue.add("next", added_by="user")
        gone = queue.add("gone", added_by="user", state=DONE)
        assert record.carrier_problems(queue, {"IDEA_1"}, [open_.id, "IDEA_1"], own.id) == []
        problems = record.carrier_problems(queue, set(), [own.id, gone.id, "IDEA_9"], own.id)
        assert problems == [
            f"{own.id} is the entry whose brief this is",
            f"{gone.id} is done, not queued or started",
            "IDEA_9 is neither an entry on the queue nor an open work item",
        ]
        assert record.carrier_problems(queue, set(), [], own.id) == ["no carrier is named"]

    def test_the_domain_adds_and_names_an_increment(self, project):
        queue = _queue(project)
        entry = queue.add("ADR-035 inc 1", increment="DEC_ADR_035#1")
        assert queue.list().find(entry.id).increment == "DEC_ADR_035#1"
        with pytest.raises(UsageError):
            queue.add("ADR-035 inc 2", increment="inc 2")
        other = queue.add("ADR-017 increment 3")
        assert queue.name_increment(other.id, "DEC_ADR_017#3").increment == "DEC_ADR_017#3"
        assert queue.name_increment(other.id, None).increment is None
        with pytest.raises(UsageError):
            queue.name_increment(other.id, "nope")

    def test_the_domain_judges_carriers_with_the_backlog(self, project):
        queue = _queue(project)
        own = queue.add("own")
        queue.mark(own.id, STARTED, session="s1")
        assert queue.serving_session("s1").id == own.id
        nxt = queue.add("next")
        assert queue.carrier_problems([nxt.id], own.id) == []
        assert queue.carrier_problems(["BUG_404"], own.id) == [
            "BUG_404 is neither an entry on the queue nor an open work item"]


# -- the session's account (D17) --------------------------------------------


@pytest.fixture
def repo(project):
    git(project, "init", "-q", "-b", "main")
    git(project, "config", "user.email", "test@example.invalid")
    git(project, "config", "user.name", "Test")
    commit(project, "init")
    return project


def _sessions(root: Path) -> SessionDomain:
    manifest = Manifest.locate(root)
    return SessionDomain(manifest, JsonStore(manifest.state_root))


class TestTheAccount:
    def test_the_states(self):
        assert BRIEF_STATES == ("met", "left")

    def test_met_and_left_are_recorded_and_replace_each_other(self, repo):
        sessions = _sessions(repo)
        session = sessions.start("work")
        met = sessions.record_brief(session.id, "met", entry="Q1")
        assert met.brief["state"] == "met" and met.brief["entry"] == "Q1"
        left = sessions.record_brief(session.id, "left", "the move itself", ["Q2", " "])
        assert left.brief["left"] == "the move itself"
        assert left.brief["carried_by"] == ["Q2"]
        assert sessions.get(session.id).brief["state"] == "left"

    def test_refusals_write_nothing(self, repo):
        sessions = _sessions(repo)
        session = sessions.start("work")
        with pytest.raises(UsageError, match="not an account"):
            sessions.record_brief(session.id, "done")
        with pytest.raises(UsageError, match="takes no line"):
            sessions.record_brief(session.id, "met", "x")
        with pytest.raises(UsageError, match="--carried-by"):
            sessions.record_brief(session.id, "left", "x")
        assert sessions.get(session.id).brief is None

    def test_a_torn_down_session_is_saved_and_not_registered(self, repo):
        sessions = _sessions(repo)
        session = sessions.start("work")
        session.state = "torn_down"
        sessions._save(session)
        assert sessions.record_brief(session.id, "met").brief["state"] == "met"


# -- the chain's end (D18) ---------------------------------------------------


def _torn_down(root: Path, brief=None) -> str:
    sessions = _sessions(root)
    session = sessions.start("chained")
    session.plan = [{"n": 1, "title": "x", "done": True, "done_at": NOON}]
    session.state = "torn_down"
    session.brief = brief
    sessions._save(session)
    return session.id


class TestTheEnd:
    def test_an_account_is_done_and_none_is_partial(self, repo):
        assert chain.session_end(repo, _torn_down(repo, {"state": "met"})) == chain.END_DONE
        carried = {"state": "left", "carried_by": ["Q2"]}
        assert chain.session_end(repo, _torn_down(repo, carried)) == chain.END_DONE
        assert chain.session_end(repo, _torn_down(repo)) == chain.END_PARTIAL
        empty = {"state": "left", "carried_by": []}
        assert chain.session_end(repo, _torn_down(repo, empty)) == chain.END_PARTIAL

    def test_the_brief_is_read_back(self, repo):
        sid = _torn_down(repo, {"state": "left", "carried_by": ["Q2"]})
        assert chain.session_brief(repo, sid)["carried_by"] == ["Q2"]
        assert chain.session_brief(repo, _torn_down(repo)) is None
        assert chain.session_brief(repo, "nobody") is None


def _hands(root: Path, marks: list) -> ChainHands:
    def mark(key, entry, state, session=None, reason=None):
        marks.append((entry, state, reason))
        return _queue(root).mark(entry, state, session, reason)

    return ChainHands(
        start=lambda key, label, prompt, entry=None: {"name": f"demo-{label}", "pid": 4242},
        begin=lambda key, entry, ref: _queue(root).begin(entry, ref),
        mark=mark,
        fail=lambda key, entry, reason: _queue(root).fail(entry, reason),
    )


def _doc(root: Path, rows=()) -> dict:
    return {"projects": [{"project": {"key": str(root), "name": "demo", "root": str(root)},
                          "rows": list(rows)}]}


def _chained(root: Path, tmp_path: Path, brief, marks: list, reproduce: bool = False):
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Test")
    commit(root, "init")
    queue = _queue(root)
    queue.add("Move the queue", brief="Move it, carry it over, prove it.")
    step = ChainStep(tmp_path / "oracle-home", _hands(root, marks), None,
                     log=lambda message: None)
    # the user's start of the head: the step starts nothing itself (ADR-038 D7)
    inputs = chain.read_inputs(str(root))
    step.start_now(_doc(root)["projects"][0]["project"]["key"], "demo", str(root),
                   chain.entry_candidate(inputs.queue.entries[0]), inputs.settings, NOON)
    sessions = _sessions(root)
    session = sessions.start("move")
    row = {"kind": "session", "session_id": session.id, "name": session.name,
           "state": "working",
           "hosts": [{"host_session_id": "h1", "launched_name": "demo-Move the queue",
                      "pid": 4242, "alive": True}]}
    step.step(_doc(root, [row]), NOON + 30)
    if reproduce:
        ledger = step.store.read("oracle/chain.json")
        for project in ledger["projects"].values():
            for current in project.get("current") or []:
                current["reproduce"] = True
        step.store.write("oracle/chain.json", ledger)
        step.outcome = lambda root, ref, residue: "red"
    rest = queue.add("the rest") if brief == "left" else None
    landed = sessions.get(session.id)
    landed.plan = [{"n": 1, "title": "part", "done": True, "done_at": NOON + 40}]
    landed.state = "torn_down"
    if brief == "met":
        landed.brief = {"state": "met", "carried_by": []}
    elif brief == "left":
        landed.brief = {"state": "left", "left": "the rest", "carried_by": [rest.id]}
    sessions._save(landed)
    step.step(_doc(root), NOON + 60)
    return queue.list().entries, rest


class TestTheChainStep:
    def test_met_marks_the_entry_done(self, project, monkeypatch, tmp_path):
        monkeypatch.chdir(project)
        marks: list = []
        entries, _ = _chained(project, tmp_path, "met", marks)
        assert entries[0].state == DONE and entries[0].reason is None

    def test_left_marks_it_done_naming_the_carrier(self, project, monkeypatch, tmp_path):
        monkeypatch.chdir(project)
        marks: list = []
        entries, rest = _chained(project, tmp_path, "left", marks)
        assert entries[0].state == DONE
        assert entries[0].reason == f"the rest is carried by {rest.id}"

    def test_no_account_fails_it_with_no_triage_and_no_retry(self, project, monkeypatch,
                                                              tmp_path):
        """ADR-038 ruling 5: the partial landing is marked failed; nothing is queued."""
        monkeypatch.chdir(project)
        marks: list = []
        entries, _ = _chained(project, tmp_path, None, marks)
        failed = next(e for e in entries if e.ref == "Move the queue" and not e.retry_of)
        assert failed.state == FAILED and failed.reason == PARTIAL
        assert not [e for e in entries if e.triage_of or e.retry_of]

    def test_a_reproduce_start_is_routed_by_its_item(self, project, monkeypatch, tmp_path):
        monkeypatch.chdir(project)
        marks: list = []
        entries, _ = _chained(project, tmp_path, None, marks, reproduce=True)
        assert not [e for e in entries if e.state == FAILED]


# -- the gates (D17, D20) ------------------------------------------------------


class TestBriefAccounted:
    def _context(self, toy, brief=None, started=True):  # noqa: F811
        wt, _fake = worktree(toy)
        queue = _queue(toy)
        own = queue.add("Move the queue")
        if started:
            queue.mark(own.id, STARTED, session="s1")
        context = ctx(toy, wt)
        context.session["id"] = "s1"
        if brief is not None:
            context.session["brief"] = brief
        return context, queue, own

    def _verdict(self, context):
        (result,) = evaluate(["session.brief_accounted"], context)
        return result

    def test_na_for_a_session_no_entry_names(self, toy):  # noqa: F811
        context, _, _ = self._context(toy, started=False)
        assert self._verdict(context).verdict.skipped

    def test_no_account_blocks(self, toy):  # noqa: F811
        context, _, own = self._context(toy)
        result = self._verdict(context)
        assert result.blocks and own.id in result.verdict.message
        assert "invariant session brief met" in result.verdict.fixes

    def test_met_passes(self, toy):  # noqa: F811
        context, _, _ = self._context(toy, {"state": "met"})
        assert self._verdict(context).verdict.ok

    def test_left_passes_while_its_carrier_holds(self, toy):  # noqa: F811
        context, queue, _ = self._context(toy)
        rest = queue.add("the rest")
        context.session["brief"] = {"state": "left", "carried_by": [rest.id]}
        assert self._verdict(context).verdict.ok
        queue.mark(rest.id, DONE)
        result = self._verdict(context)
        assert result.blocks and "done, not queued or started" in result.verdict.detail

    def test_left_to_an_unknown_item_blocks(self, toy):  # noqa: F811
        context, _, _ = self._context(toy, {"state": "left", "carried_by": ["IDEA_404"]})
        assert self._verdict(context).blocks

    def test_rides_the_reviewed_entry(self, toy):  # noqa: F811
        from invariant.core.machines import load_session_machine

        machine = load_session_machine(Manifest.locate(toy))
        assert "session.brief_accounted" in machine.states["reviewed"].entry_gates


ADR = """\
.. _adr-001:

ADR-001 — A record
==================

.. dec:: A record
   :id: DEC_ADR_001
   :status: {status}
   :implements: COMP_CORE

   Accepted.

Increments
----------

.. list-table::
   :header-rows: 1

   * - Inc
     - Builds
   * - 1
     - The first.{one}
   * - 2
     - The second.{two}
"""


class TestIncrementsCarried:
    def _context(self, toy, status="accepted", one="", two="", declare=True):  # noqa: F811
        wt, fake = worktree(toy)
        with_index(wt, "Decisions\n=========\n\n.. toctree::\n\n   ADR-001-a-record\n")
        write(wt, "docs/decisions/ADR-001-a-record.rst",
              ADR.format(status=status, one=one, two=two))
        commit(wt, "ADR-001")
        green_with(fake, "DEC_ADR_001")
        build(wt)
        context = ctx(toy, wt)
        if declare:
            context.session["decisions"] = [{"n": 1, "id": "DEC_ADR_001_D1", "draft": None}]
        return context

    def _verdict(self, context):
        (result,) = evaluate(["docs.increments_carried"], context)
        return result

    def test_unqueued_increments_block_and_are_named(self, toy):  # noqa: F811
        result = self._verdict(self._context(toy))
        assert result.blocks
        assert "DEC_ADR_001#1" in result.verdict.detail
        assert "DEC_ADR_001#2" in result.verdict.detail

    def test_queued_or_done_entries_carry_them(self, toy):  # noqa: F811
        context = self._context(toy)
        queue = _queue(toy)
        queue.add("ADR-001 inc 1", increment="DEC_ADR_001#1")
        two = queue.add("ADR-001 inc 2", increment="DEC_ADR_001#2")
        queue.mark(two.id, DONE)
        assert self._verdict(context).verdict.ok

    def test_an_entry_for_several_increments_carries_each(self, toy):  # noqa: F811
        """One session may build a run of increments: ``DEC_ADR_001#1-2``."""
        context = self._context(toy)
        _queue(toy).add("ADR-001 inc 1 and 2", increment="DEC_ADR_001#1-2")
        assert self._verdict(context).verdict.ok

    @pytest.mark.parametrize("ref, named", [
        ("DEC_ADR_001#1-2", ("DEC_ADR_001#1", "DEC_ADR_001#2")),
        ("DEC_ADR_001#10-12", ("DEC_ADR_001#10", "DEC_ADR_001#11", "DEC_ADR_001#12")),
        ("DEC_ADR_001#2", ("DEC_ADR_001#2",)),
        ("DEC_ADR_001#7a", ("DEC_ADR_001#7a",)),
        ("DEC_ADR_001#3-1", ("DEC_ADR_001#3-1",)),
        ("DEC_ADR_001#fast-follow", ("DEC_ADR_001#fast-follow",)),
        (None, ()),
    ])
    def test_which_increments_a_reference_names(self, ref, named):
        assert increments_of(ref) == named

    def test_a_failed_entry_carries_nothing(self, toy):  # noqa: F811
        context = self._context(toy, one=" **Built.**")
        queue = _queue(toy)
        two = queue.add("ADR-001 inc 2", increment="DEC_ADR_001#2")
        queue.mark(two.id, FAILED, reason="x")
        result = self._verdict(context)
        assert result.blocks and "DEC_ADR_001#1" not in result.verdict.detail

    def test_built_and_dropped_by_a_ruling_are_carried(self, toy):  # noqa: F811
        context = self._context(toy, one=" **Built.**",
                                two=" **Dropped** (:ref:`ruling 2 <adr-001-ruling-2>`)")
        assert self._verdict(context).verdict.ok

    def test_dropped_without_a_ruling_is_named(self, toy):  # noqa: F811
        context = self._context(toy, one=" **Built.**", two=" **Dropped**")
        result = self._verdict(context)
        assert result.blocks and "citing no ruling" in result.verdict.detail

    def test_an_open_backlog_item_carries_one(self, toy):  # noqa: F811
        context = self._context(toy, one=" **Built.**")
        manifest = Manifest.locate(toy)
        from invariant.domains.workitem import WorkItemDomain

        items = WorkItemDomain(manifest)
        item = items.new("idea", "The second increment")
        items.set_fields(item.id, [("set", "increment", "DEC_ADR_001#2")], reason="carries it")
        assert self._verdict(context).verdict.ok

    def test_a_proposed_record_is_not_judged(self, toy):  # noqa: F811
        result = self._verdict(self._context(toy, status="proposed"))
        assert result.verdict.skipped

    def test_a_changed_record_is_judged_undeclared(self, toy):  # noqa: F811
        result = self._verdict(self._context(toy, declare=False))
        assert result.blocks

    def test_rides_every_landing(self, toy):  # noqa: F811
        from invariant.core.machines import load_pipeline_machine
        from invariant.domains.pipeline import PipelineDomain

        manifest = Manifest.locate(toy)
        for name in ("tdd", "bugfix", "chore", "docs"):
            machine = load_pipeline_machine(manifest, name)
            (landing,) = machine.states_with_role("landing")
            gates = [g for review in machine.states_with_role("review")
                     for g in PipelineDomain.gates_for(None, review, landing, machine)]
            assert "docs.increments_carried" in gates


# -- the CLI (D17, D20) --------------------------------------------------------


class TestTheCommands:
    def test_session_brief_records_against_the_started_entry(self, repo, monkeypatch,
                                                             capsys):
        monkeypatch.chdir(repo)
        sessions = _sessions(repo)
        session = sessions.start("work")
        queue = _queue(repo)
        own = queue.add("own")
        nxt = queue.add("next")
        assert main(["session", "brief", "met", "--id", session.id]) == 2
        capsys.readouterr()
        queue.mark(own.id, STARTED, session=session.id)
        assert main(["session", "brief", "left", "the rest", "--carried-by", "Q99",
                     "--id", session.id]) == 2
        assert "Nothing was recorded" in capsys.readouterr().err
        assert main(["session", "brief", "left", "the rest", "--carried-by", nxt.id,
                     "--id", session.id, "--json"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["entry"] == own.id and out["brief"]["carried_by"] == [nxt.id]
        assert main(["session", "brief", "met", "--id", session.id]) == 0
        assert "brief: met" in capsys.readouterr().out

    def test_queue_add_and_increment(self, repo, monkeypatch, capsys):
        monkeypatch.chdir(repo)
        assert main(["queue", "add", "ADR-035 inc 1", "--increment", "DEC_ADR_035#1",
                     "--json"]) == 0
        entry = json.loads(capsys.readouterr().out)["entry"]
        assert entry["increment"] == "DEC_ADR_035#1"
        assert main(["queue", "list"]) == 0
        assert "(increment DEC_ADR_035#1)" in capsys.readouterr().out
        assert main(["queue", "increment", entry["id"], "DEC_ADR_035#9"]) == 0
        assert "carries DEC_ADR_035#9" in capsys.readouterr().out
        assert main(["queue", "increment", entry["id"], "--clear"]) == 0
        assert "carries no increment" in capsys.readouterr().out
        assert main(["queue", "increment", entry["id"]]) == 2
