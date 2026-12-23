"""Every write of a session's record holds the record's lock (BUG_108).

tests/test_bug_108_repro.py proves the loss it was filed on, with two real
processes. This file holds the rest of the contract
(docs/architecture/domains/session/record-lock.rst): every writer, enumerated,
keeps what another wrote after it first looked; what a write was decided on is
read again under the lock; nothing slow runs there; a lock that cannot be had
costs each caller what the page's table says it costs; and a step that is done
is never reported as failed.
"""

from __future__ import annotations

import ast
import fcntl
import subprocess
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

import pytest
from test_adr_014_docs_lock import (  # noqa: F401 - `two` is a fixture
    commit_store,
    git,
    lease_record,
    spans,
    two,
)
from test_cli import run
from test_domains import git_project
from test_host_claude_code import FakeCtx

from invariant.cli import main as cli
from invariant.cli.main import Context
from invariant.core import storemigrate
from invariant.core.doclock import DocsLock
from invariant.core.errors import (
    GateFailure,
    LockTimeout,
    StateError,
    TransitionError,
    UsageError,
)
from invariant.core.manifest import Manifest
from invariant.core.store import LOCK_TIMEOUT_SECONDS, JsonStore
from invariant.domains import session as session_module
from invariant.domains.session import (
    ADVANCE_ATTEMPTS,
    LandingStamp,
    SessionDomain,
    handoff_token,
)
from invariant.hosts.claude_code import (
    HOOK_LOCK_SECONDS,
    HOOK_TIMEOUT_SECONDS,
    ClaudeCodeHost,
    _spend_overrides,
)

SID = "s1"
RULE = "session.push_barrier"
OTHER = "src/other.py"
#: A held lock gives up this fast, so a timeout test costs no real wait.
SHORT = 0.05


def record_of(sid: str) -> str:
    return f"sessions/{sid}.json"


@contextmanager
def wedged(root: Path, sid: str = SID):
    """Hold the record's lock, as a process that stopped inside it would."""
    path = Path(root) / "locks" / "sessions" / f"{sid}.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield


class Interposed(JsonStore):
    """Lets another writer in just before this one takes the record's lock.

    By then this writer has read everything it reads outside the lock, so a
    copy it goes on to save, or a decision it does not take again, shows. It
    also notes whether each save of the record was made under the lock, and
    says whether the lock is held now.
    """

    def __init__(self, root: Path, *others: Callable[[], object], sid: str = SID) -> None:
        super().__init__(root)
        self.others = list(others)
        self.rel = record_of(sid)
        self.holding = False
        self.saves: list[bool] = []

    @contextmanager
    def lock(self, rel, timeout=LOCK_TIMEOUT_SECONDS):
        if rel == self.rel and self.others:
            self.others.pop(0)()
        with super().lock(rel, timeout=timeout):
            self.holding = self.holding or rel == self.rel
            try:
                yield
            finally:
                if rel == self.rel:
                    self.holding = False

    def write(self, rel, data):
        if rel == self.rel:
            self.saves.append(self.holding)
        super().write(rel, data)


@pytest.fixture
def m(tmp_path, monkeypatch):
    # A host in this suite's own environment must not own the session first.
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    return git_project(tmp_path / "proj", {
        "version": 1, "project": {"name": "p"},
        "enforcement": {"rules": {"pipeline.complete": "off"}},
    })


@pytest.fixture
def plain(m):
    domain = SessionDomain(m)
    domain.start("many writers", session_id=SID)
    return domain


def beside(m, *others, **kwargs) -> SessionDomain:
    """A domain whose writes are each preceded by one of ``others``."""
    return SessionDomain(m, store=Interposed(m.state_root, *others), **kwargs)


# -- every writer -------------------------------------------------------------------------


STAMP = LandingStamp(prompts=1, background=(), exit="scheduled", wait=60)


def walk(d: SessionDomain, *states: str) -> None:
    for state in states:
        d.transition(SID, state, force=True, reason="fixture")


def isolated(d: SessionDomain, m) -> None:
    d.isolate(SID, execute=True)


def merged(d: SessionDomain, m) -> None:
    d.adopt_host_session(SID, "h")
    isolated(d, m)
    walk(d, "working", "reviewed", "merged")


def torn_down(d: SessionDomain, m) -> None:
    merged(d, m)
    d.teardown(SID, landing=STAMP)


def lost(d: SessionDomain, m) -> None:
    session = d.require(SID)
    session.worktree, session.branch = str(m.root.parent / "gone"), "session/gone"
    session.state = "working"
    d._save(session)


def moving(d: SessionDomain, m) -> None:
    d.record_migrate(SID, {"to": "store", "store": str(m.root), "identity": "x"})


def noted(d: SessionDomain, m) -> None:
    d.record_handoff(SID, "next: the rest", "the-rest")


def claim(d: SessionDomain, m):
    at = d.require(SID).handoffs[0]["at"]
    return d.claim_handoff(handoff_token(SID, at), "s2", "h2")


class Writer(NamedTuple):
    act: Callable
    #: Whether the record holds this writer's own change.
    kept: Callable
    before: Callable = lambda d, m: None


#: Every writer of the record outside a store project, and a call that makes it
#: write. Adding a writer means adding it here: the source scan fails until it is.
WRITERS = {
    "add_files": Writer(
        lambda d, m: d.add_files(SID, ["a.py"]), lambda s: "a.py" in s.files),
    "remove_files": Writer(
        lambda d, m: d.remove_files(SID, ["a.py"]), lambda s: "a.py" not in s.files,
        lambda d, m: d.add_files(SID, ["a.py"])),
    "plan_add": Writer(
        lambda d, m: d.plan_add(SID, "one"), lambda s: s.plan_total == 1),
    "plan_done": Writer(
        lambda d, m: d.plan_done(SID, 1), lambda s: s.plan_complete,
        lambda d, m: d.plan_add(SID, "one")),
    "plan_reopen": Writer(
        lambda d, m: d.plan_reopen(SID, 1), lambda s: not s.plan_complete,
        lambda d, m: (d.plan_add(SID, "one"), d.plan_done(SID, 1))),
    "plan_remove": Writer(
        lambda d, m: d.plan_remove(SID, 1), lambda s: s.plan == [],
        lambda d, m: d.plan_add(SID, "one")),
    "decisions_add": Writer(
        lambda d, m: d.decisions_add(SID, draft="one"), lambda s: len(s.decisions) == 1),
    "decisions_resolve": Writer(
        lambda d, m: d.decisions_resolve(SID, 1, "DEC_ADR_001"),
        lambda s: s.decisions[0]["id"] == "DEC_ADR_001",
        lambda d, m: d.decisions_add(SID, draft="one")),
    "decisions_remove": Writer(
        lambda d, m: d.decisions_remove(SID, 1), lambda s: s.decisions == [],
        lambda d, m: d.decisions_add(SID, draft="one")),
    "grant_override": Writer(
        lambda d, m: d.grant_override(SID, RULE, "why"),
        lambda s: s.pending_overrides[0]["rule"] == RULE),
    "clear_override": Writer(
        lambda d, m: d.clear_override(SID), lambda s: s.pending_overrides == [],
        lambda d, m: d.grant_override(SID, RULE, "why")),
    "consume_override": Writer(
        lambda d, m: d.consume_override(SID, RULE, "cli"),
        lambda s: s.pending_overrides == [] and s.overrides[0]["surface"] == "cli",
        lambda d, m: d.grant_override(SID, RULE, "why")),
    "stand_down": Writer(
        lambda d, m: d.stand_down(SID, "why"), lambda s: s.standdown["reason"] == "why"),
    "stand_up": Writer(
        lambda d, m: d.stand_up(SID), lambda s: s.standdown is None,
        lambda d, m: d.stand_down(SID, "why")),
    "adopt_host_session": Writer(
        lambda d, m: d.adopt_host_session(SID, "h"), lambda s: s.host_session_id == "h"),
    "end_host_session": Writer(
        lambda d, m: d.end_host_session("h"), lambda s: s.host_ended,
        lambda d, m: d.adopt_host_session(SID, "h")),
    "resume": Writer(
        lambda d, m: d.resume(SID, "h2"),
        lambda s: (s.host_session_id, s.hosts, s.resumed_count, s.host_ended)
        == ("h2", ["h"], 1, False),
        lambda d, m: (d.adopt_host_session(SID, "h"), d.end_host_session("h"))),
    "isolate": Writer(
        lambda d, m: d.isolate(SID, execute=True),
        lambda s: s.state == "isolated" and Path(s.worktree).is_dir()),
    "transition": Writer(
        lambda d, m: d.transition(SID, "abandoned", reason="dropped"),
        lambda s: s.state == "abandoned" and s.history[-1]["reason"] == "dropped"),
    "advance_on_edit": Writer(
        lambda d, m: d.advance_on_edit(
            Path(d.require(SID).worktree) / "a.py", cwd=m.root, host_session_id="h"),
        lambda s: s.state == "working",
        lambda d, m: (d.adopt_host_session(SID, "h"), isolated(d, m))),
    "record_push": Writer(
        lambda d, m: d.record_push(SID, force=True, reason="why"),
        lambda s: s.state == "pushed" and s.push_count == 1, merged),
    "teardown": Writer(
        lambda d, m: d.teardown(SID, landing=STAMP),
        lambda s: s.state == "torn_down" and s.final_landing["host"] == "h", merged),
    "reap_stranded": Writer(
        lambda d, m: d.reap_stranded(), lambda s: s.state == "abandoned", lost),
    "repair": Writer(
        lambda d, m: d.repair(), lambda s: s.state == "abandoned", lost),
    "record_report": Writer(
        lambda d, m: d.record_report(SID, "done", "all of it"),
        lambda s: s.reports[0]["note"] == "all of it"),
    "record_sync": Writer(
        lambda d, m: d.record_sync(SID, {"from": "a", "onto": "b"}),
        lambda s: s.syncs[0]["onto"] == "b"),
    "record_brief": Writer(
        lambda d, m: d.record_brief(SID, "met"), lambda s: s.brief["state"] == "met"),
    "record_handoff": Writer(
        noted, lambda s: s.handoffs[0]["name"] == "the-rest"),
    "claim_handoff": Writer(
        claim, lambda s: s.handoffs[0]["consumed"]["how"] == "claimed", noted),
    "dismiss_handoff": Writer(
        lambda d, m: d.dismiss_handoff(cwd=m.root),
        lambda s: s.handoffs[0]["consumed"]["how"] == "dismissed", noted),
    "record_migrate": Writer(moving, lambda s: s.migrate["to"] == "store"),
    "record_store_landed": Writer(
        lambda d, m: d.record_store_landed(SID), lambda s: len(s.landing["store"]) == 40,
        moving),
    "finish_migrate": Writer(
        lambda d, m: d.finish_migrate(SID), lambda s: s.migrate["finished"], moving),
    "record_repo_failure": Writer(
        lambda d, m: d.record_repo_failure(SID, "no", "abc"),
        lambda s: s.landing["failed"]["detail"] == "no", moving),
    "record_repo_landed": Writer(
        lambda d, m: d.record_repo_landed(SID, "abc"), lambda s: s.landing["repo"] == "abc",
        moving),
    "record_landing_override": Writer(
        lambda d, m: d.record_landing_override(SID, "abc", None),
        lambda s: s.overrides[0]["store"] == "abc"),
    "record_store_pull": Writer(
        lambda d, m: d.record_store_pull(SID, "stale"), lambda s: s.store_pull == "stale"),
    "record_landing_carrier": Writer(
        lambda d, m: d.record_landing_carrier(SID, "h", {"kind": "main"}),
        lambda s: s.landing["carrier"] == {"kind": "main"}, torn_down),
    "record_landing_outcome": Writer(
        lambda d, m: d.record_landing_outcome(SID, "ended"),
        lambda s: s.landing["outcome"] == "ended", torn_down),
}

#: The writers of a store project's docs lease, each with what it needs held.
DOC = "docs/architecture/overview.rst"
DOCS_WRITERS = {
    "docs_lock": (None, lambda d, root: d.docs_lock("aaaa1111", ["architecture"])),
    "docs_unlock": ("architecture", lambda d, root: d.docs_unlock("aaaa1111")),
    "docs_wait": (None, lambda d, root: (
        d._docs_lock().acquire(d._holder(d.require("aaaa1111")), ["area:architecture"]),
        d.docs_wait("aaaa1111", 1.0))),
    "docs_access": (None, lambda d, root: d.docs_access("aaaa1111", root / DOC)),
    "docs_write": (None, lambda d, root: d.docs_write("aaaa1111", [root / DOC])),
}


class TestEveryWriterKeepsWhatAnotherWrote:
    @pytest.mark.parametrize("name", sorted(WRITERS))
    def test_a_write_made_after_it_looked_is_still_there(self, m, plain, name, monkeypatch):
        writer = WRITERS[name]
        writer.before(plain, m)
        domain = beside(m, lambda: plain.add_files(SID, [OTHER]))
        store = domain.store
        slow = []

        class Watermarks:
            def watermark(self, _host):
                slow.append(("usage", store.holding))

        domain.watermarks = Watermarks()
        real = subprocess.run
        monkeypatch.setattr(subprocess, "run", lambda *a, **k: (
            slow.append((a[0], store.holding)), real(*a, **k))[1])

        writer.act(domain, m)

        session = plain.require(SID)
        assert store.saves, f"{name} wrote nothing, so this proved nothing"
        assert all(store.saves), f"{name} saved without the lock: {store.saves}"
        assert OTHER in session.files, f"{name} wrote back the copy it had loaded"
        assert writer.kept(session), f"{name} lost its own change: {session}"
        assert [what for what, held in slow if held] == [], "slow work under the lock"

    @pytest.mark.parametrize("name", sorted(DOCS_WRITERS))
    def test_and_in_a_store_project(self, two, name):  # noqa: F811
        two.at(two.widgets)
        manifest = Manifest.locate(two.widgets)
        plain = SessionDomain(manifest)
        held, act = DOCS_WRITERS[name]
        if held:
            plain.docs_lock("aaaa1111", [held])
        store = Interposed(manifest.state_root, lambda: plain.plan_add("aaaa1111", "beside"),
                           sid="aaaa1111")

        act(SessionDomain(manifest, store=store), two.store)

        assert store.saves and all(store.saves)
        assert plain.require("aaaa1111").plan_total == 1
        found = spans(two.widgets, "aaaa1111")
        assert [bool(s.get("released_at")) for s in found] == [bool(held)]

    def test_a_session_set_aside_keeps_what_another_wrote_in_its_history(self, m, plain):
        """It ends as one that did no work (ADR-046 D22), so its lists are moved, not lost."""
        plain.plan_add(SID, "one")
        domain = beside(m, lambda: plain.add_files(SID, [OTHER]))
        domain.set_aside(SID, "put back")
        session = plain.require(SID)
        assert all(domain.store.saves) and session.state == "abandoned"
        assert (session.plan, session.files) == ([], [])
        [row] = [r for r in session.history if r.get("files")]
        assert row["files"] == [OTHER] and row["plan"][0]["title"] == "one"
        assert domain.set_aside(SID, "once more").state == "abandoned"

    def test_the_tables_name_every_writer(self):
        """A method that writes and is in no table is a writer nobody checked."""
        tree = ast.parse(Path(session_module.__file__).read_text(encoding="utf-8"))
        routes = {"_changing", "_advance", "_deliver", "_bring_level", "_consume_handoff",
                  "_abandon_lost", "record_landing_outcome", "record_landing_carrier"}
        found, saving = set(), set()
        for owner in (tree, *(n for n in tree.body if isinstance(n, ast.ClassDef))):
            for node in owner.body:
                if not isinstance(node, ast.FunctionDef):
                    continue
                calls = {
                    getattr(call.func, "attr", getattr(call.func, "id", None))
                    for call in ast.walk(node) if isinstance(call, ast.Call)
                }
                if calls & routes:
                    found.add(node.name)
                if calls & {"_save", "_write", "write"}:
                    saving.add(node.name)
        helpers = {"_changing", "_advance", "_deliver", "_bring_level", "_consume_handoff",
                   "_abandon_lost", "release_docs_lock"}
        assert found - helpers == set(WRITERS) | set(DOCS_WRITERS) | {"docs_take_over", "set_aside"}
        assert saving == {"_changing", "_save", "_write", "start"}

    def test_nothing_outside_the_domain_writes_a_session_record(self):
        domain = Path(session_module.__file__)
        found = []
        for path in domain.parents[1].rglob("*.py"):
            if path == domain:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                    continue
                if node.func.attr not in {"write", "delete", "locked", "lock", "_save"}:
                    continue
                named = " ".join(ast.unparse(p) for p in (node.func.value, *node.args))
                if "sessions/" in named or "sessions._" in named or named == "ctx.sessions":
                    found.append(f"{path.name}:{node.lineno}")
        assert found == []


# -- what a write was decided on ----------------------------------------------------------


class TestWhatItWasDecidedOnIsReadAgain:
    def test_two_starts_cannot_both_take_the_id(self, m):
        first = SessionDomain(m)
        second = beside(m, lambda: first.start("the winner", session_id=SID))
        with pytest.raises(UsageError, match="already exists"):
            second.start("the loser", session_id=SID)
        assert first.require(SID).name.startswith("the-winner")

    def test_the_last_call_of_a_grant_is_spent_once(self, m, plain):
        plain.grant_override(SID, RULE, "why")
        domain = beside(m, lambda: plain.consume_override(SID, RULE, "stop"))
        assert domain.consume_override(SID, RULE, "pre-tool-use") is None
        assert [o["surface"] for o in plain.require(SID).overrides] == ["stop"]

    def test_a_host_bound_meanwhile_is_not_replaced(self, m, plain):
        domain = beside(m, lambda: plain.adopt_host_session(SID, "first"))
        with pytest.raises(UsageError, match="LIVE"):
            domain.adopt_host_session(SID, "second")
        assert plain.require(SID).host_session_id == "first"

    def test_a_session_resumed_meanwhile_is_not_resumed_again(self, m, plain):
        plain.adopt_host_session(SID, "old")
        plain.end_host_session("old")
        domain = beside(m, lambda: plain.resume(SID, "first"))
        with pytest.raises(UsageError, match="LIVE"):
            domain.resume(SID, "second")
        session = plain.require(SID)
        assert (session.host_session_id, session.resumed_count) == ("first", 1)

    def test_the_end_of_a_host_replaced_meanwhile_ends_nobody(self, m, plain):
        plain.adopt_host_session(SID, "old")
        domain = beside(m, lambda: plain.adopt_host_session(SID, "new", force=True))
        assert domain.end_host_session("old") is None
        assert plain.require(SID).host_ended is False

    def test_the_first_edit_is_written_once(self, m, plain):
        plain.adopt_host_session(SID, "h")
        isolated(plain, m)
        edit = Path(plain.require(SID).worktree) / "a.py"

        def edited(d):
            return d.advance_on_edit(edit, cwd=m.root, host_session_id="h")

        assert edited(beside(m, lambda: edited(plain))) is None
        assert [r["to"] for r in plain.require(SID).history] == ["isolated", "working"]

    def test_a_note_is_claimed_once(self, m, plain):
        noted(plain, m)
        assert claim(beside(m, lambda: claim(plain, m)), m) is None
        assert len([r for r in plain.require(SID).history if r.get("how")]) == 1

    def test_a_note_claimed_meanwhile_is_not_dismissed(self, m, plain):
        noted(plain, m)
        domain = beside(m, lambda: claim(plain, m))
        with pytest.raises(UsageError, match="taken up"):
            domain.dismiss_handoff(cwd=m.root)
        assert plain.require(SID).handoffs[0]["consumed"]["how"] == "claimed"

    @pytest.mark.parametrize("sweep", ["reap_stranded", "repair"])
    def test_a_session_whose_worktree_came_back_is_not_abandoned(self, m, plain, sweep):
        lost(plain, m)

        def back():
            session = plain.require(SID)
            session.worktree = str(m.root)
            plain._save(session)

        getattr(beside(m, back), sweep)()
        assert plain.require(SID).state == "working"

    def test_a_deliverable_added_during_the_teardown_leaves_no_final_landing(self, m, plain):
        merged(plain, m)
        domain = beside(m, lambda: plain.plan_add(SID, "one more"))
        updated = domain.teardown(SID, landing=STAMP)
        assert (updated.state, updated.final_landing) == ("torn_down", None)

    def test_a_landing_keeps_its_first_outcome_and_carrier(self, m, plain):
        torn_down(plain, m)
        assert beside(m, lambda: plain.record_landing_outcome(SID, "asked")
                      ).record_landing_outcome(SID, "ended") is False
        assert beside(m, lambda: plain.record_landing_carrier(SID, "h", {"kind": "main"})
                      ).record_landing_carrier(SID, "h", {"kind": "task", "id": "t"}) is False
        landing = plain.require(SID).final_landing
        assert (landing["outcome"], landing["carrier"]) == ("asked", {"kind": "main"})


class TestATransitionCommitsOnlyWhatItJudged:
    @pytest.fixture
    def working(self, m, plain):
        isolated(plain, m)
        walk(plain, "working")
        return plain

    def test_a_deliverable_added_during_the_gates_blocks_the_review(self, m, working):
        """A pass reached before it was there may not pass over it."""
        domain = beside(m, lambda: working.plan_add(SID, "one more"))
        with pytest.raises(GateFailure) as refused:
            domain.transition(SID, "reviewed", cwd=m.root)
        assert "session.deliverables_complete" in [
            v.rule_id for v in refused.value.verdicts if v.blocks]
        assert working.require(SID).state == "working"

    def test_a_state_that_moved_is_not_carried_back(self, m, working):
        domain = beside(m, lambda: working.transition(SID, "abandoned", reason="dropped"))
        with pytest.raises(TransitionError):
            domain.transition(SID, "reviewed", cwd=m.root)
        assert working.require(SID).state == "abandoned"

    def test_an_override_is_recorded_once_across_the_retries(self, m, working):
        domain = beside(m, lambda: working.add_files(SID, [OTHER]))
        session = domain.transition(SID, "merged", force=True, reason="why", cwd=m.root)
        assert [o["to"] for o in session.overrides] == ["merged"]

    def test_a_clean_transition_asks_its_gates_once(self, m, working, monkeypatch):
        asked = []
        real = SessionDomain.pending_gates
        monkeypatch.setattr(SessionDomain, "pending_gates", lambda self, *a, **k: (
            asked.append(a), real(self, *a, **k))[1])
        working.transition(SID, "reviewed", cwd=m.root)
        assert len(asked) == 1

    def test_a_record_that_never_holds_still_is_refused(self, m, working):
        others = [lambda n=n: working.add_files(SID, [f"{n}.py"])
                  for n in range(ADVANCE_ATTEMPTS)]
        with pytest.raises(StateError, match="run it again"):
            beside(m, *others).transition(SID, "reviewed", cwd=m.root)
        session = working.require(SID)
        assert session.state == "working" and len(session.files) == ADVANCE_ATTEMPTS

    def test_a_session_abandoned_during_its_teardown_stays_abandoned(self, m, working):
        """The gates cannot be asked again, the worktree is gone; the edge can."""
        walk(working, "reviewed", "merged")
        domain = beside(m, lambda: working.transition(SID, "abandoned", reason="dropped"))
        with pytest.raises(TransitionError):
            domain.teardown(SID, landing=STAMP)
        assert working.require(SID).state == "abandoned"


# -- the docs lease -----------------------------------------------------------------------


class TestTheSpansOfTwoProcesses:
    """The lease is one record and the spans another, written one after the other."""

    @pytest.fixture
    def store_project(self, two):  # noqa: F811
        two.at(two.widgets)
        manifest = Manifest.locate(two.widgets)

        def beside_it(*others):
            store = Interposed(manifest.state_root, *others, sid="aaaa1111")
            return SessionDomain(manifest, store=store)

        return two, SessionDomain(manifest), beside_it

    def test_a_span_another_process_opened_first_is_not_opened_twice(self, store_project):
        project, plain, beside_it = store_project
        beside_it(lambda: plain.docs_access("aaaa1111", project.store / DOC)).docs_lock(
            "aaaa1111", ["architecture"])
        assert [s["unit"] for s in spans(project.widgets, "aaaa1111")] == ["area:architecture"]

    def test_a_unit_released_before_its_span_was_written_is_not_open(self, store_project):
        project, plain, beside_it = store_project
        beside_it(lambda: plain.docs_unlock("aaaa1111")).docs_lock("aaaa1111", ["architecture"])
        found = spans(project.widgets, "aaaa1111")
        assert len(found) == 1 and found[0]["released_at"]

    def test_a_hook_with_no_span_to_move_takes_no_lock(self, store_project):
        project, plain, _ = store_project
        plain.docs_access("aaaa1111", project.store / DOC)
        waiting = SessionDomain(plain.manifest, lock_timeout=SHORT)
        with wedged(plain.manifest.state_root, "aaaa1111"):
            assert waiting.docs_access("aaaa1111", project.store / DOC).held

    def test_a_transition_that_is_refused_has_freed_no_unit(self, store_project):
        _, plain, beside_it = store_project
        plain.docs_lock("aaaa1111", ["architecture"])
        others = [lambda n=n: plain.add_files("aaaa1111", [f"{n}.py"])
                  for n in range(ADVANCE_ATTEMPTS)]
        with pytest.raises(StateError):
            beside_it(*others).transition("aaaa1111", "abandoned", reason="dropped")
        assert [u["holder"] for u in plain.docs_units()] == ["aaaa1111"]
        session = plain.transition("aaaa1111", "abandoned", reason="dropped")
        assert plain.docs_units() == []
        assert plain.open_spans(session) == []
        assert plain.open_spans(plain.require("aaaa1111")) == []

    def test_a_takeover_keeps_what_both_records_got_meanwhile(self, two):  # noqa: F811
        """The victim's record lies in another repository's state root."""
        two.at(two.gadgets)
        victim = SessionDomain(Manifest.locate(two.gadgets))
        victim.docs_lock("bbbb2222", ["architecture"])
        two.at(two.widgets)
        manifest = Manifest.locate(two.widgets)
        plain = SessionDomain(manifest)
        store = Interposed(manifest.state_root, lambda: plain.plan_add("aaaa1111", "beside"),
                           sid="aaaa1111")
        taker = SessionDomain(manifest, store=store, host_alive=lambda _lease: False)

        taker.docs_take_over("aaaa1111", "architecture", "its host is gone")

        mine, theirs = plain.require("aaaa1111"), victim.require("bbbb2222")
        assert mine.plan_total == 1 and mine.overrides[0]["taken_from"] == "bbbb2222"
        assert theirs.overrides[0]["taken_by"] == "aaaa1111"
        assert victim.open_spans(theirs) == []


# -- a finished step ----------------------------------------------------------------------


def busy() -> None:
    """The record's lock times out here: another process stopped inside it."""
    raise LockTimeout("could not lock the record")


def first_goes_through() -> None:
    pass


class TestAFinishedStepIsNeverCalledFailed:
    """What follows a step that is done is written second, and may find the record
    busy. The step stands, the command says so, and nothing is lost by it."""

    @pytest.fixture
    def pair(self, two):  # noqa: F811
        """This session's domain, one that finds its record busy as told, and the
        domain of a session of another repository that shares the store."""
        two.at(two.gadgets)
        neighbour = SessionDomain(Manifest.locate(two.gadgets))
        two.at(two.widgets)
        manifest = Manifest.locate(two.widgets)

        def finds(*others):
            return SessionDomain(manifest, store=Interposed(
                manifest.state_root, *others, sid="aaaa1111"),
                host_alive=lambda _lease: False)

        return two, SessionDomain(manifest), finds, neighbour

    @staticmethod
    def write_a_page(project, text: str) -> None:
        (project.store / DOC).write_text(text, encoding="utf-8")
        commit_store(project.store, text)

    @pytest.mark.parametrize("target", ["merged", "torn_down", "abandoned"])
    def test_a_landing_stands_and_its_spans_are_closed_by_the_next_docs_command(
            self, pair, target):
        project, plain, finds, neighbour = pair
        plain.docs_lock("aaaa1111", ["architecture"])
        self.write_a_page(project, "mine")

        session = finds(first_goes_through, busy).transition(
            "aaaa1111", target, force=True, reason="why")

        assert (session.state, plain.require("aaaa1111").state) == (target, target)
        assert plain.docs_units() == [], "the units are free, whatever the record says"
        # Another session's work in the unit must not be read as this one's.
        neighbour.docs_lock("bbbb2222", ["architecture"])
        found = spans(project.widgets, "aaaa1111")
        assert len(found) == 1 and found[0]["released_at"]
        assert (found[0]["changed"], found[0]["uncommitted"]) == ([DOC], [])
        assert lease_record(project.store)["owed"] == {}

    def test_an_unlock_stands_and_running_it_again_closes_the_span(self, pair):
        project, plain, finds, _ = pair
        plain.docs_lock("aaaa1111", ["architecture"])
        self.write_a_page(project, "mine")
        landed_at = git(project.store, "rev-parse", "HEAD")

        out = finds(busy).docs_unlock("aaaa1111")

        assert out.held == [] and out.unwritten
        assert len(plain.open_spans(plain.require("aaaa1111"))) == 1
        self.write_a_page(project, "somebody else's")
        assert not plain.docs_unlock("aaaa1111").unwritten
        session = plain.require("aaaa1111")
        assert plain.open_spans(session) == []
        assert spans(project.widgets, "aaaa1111")[0]["changed"] == [DOC]
        assert session.landing["store"] == landed_at

    def test_an_unlock_whose_process_died_before_the_record_is_made_good(self, pair):
        _, plain, _, _ = pair
        plain.docs_lock("aaaa1111", ["architecture"])
        plain._docs_lock().release("aaaa1111", None)
        plain.docs_lock("aaaa1111")
        session = plain.require("aaaa1111")
        assert plain.open_spans(session) == [] and session.landing["store"]

    def test_docs_landed_late_are_not_landed_while_a_unit_is_held_again(self, pair):
        _, plain, finds, _ = pair
        plain.docs_lock("aaaa1111", ["architecture"])
        finds(busy).docs_unlock("aaaa1111")
        plain.docs_lock("aaaa1111", ["guidelines"])
        session = plain.require("aaaa1111")
        assert [s["unit"] for s in plain.open_spans(session)] == ["area:guidelines"]
        assert (session.landing or {}).get("store") is None

    def test_units_taken_stand_and_the_next_tool_call_opens_their_span(self, pair):
        project, plain, finds, _ = pair
        out = finds(busy).docs_lock("aaaa1111", ["architecture"])
        assert out.held == ["area:architecture"] and out.unwritten
        assert spans(project.widgets, "aaaa1111") == []
        plain.docs_access("aaaa1111", project.store / DOC)
        assert [s["unit"] for s in spans(project.widgets, "aaaa1111")] == ["area:architecture"]

    def test_the_command_says_the_record_takes_it_later(self, pair, monkeypatch, capsys):
        _, plain, finds, _ = pair
        plain.docs_lock("aaaa1111", ["architecture"])
        domain = finds(busy)
        monkeypatch.setattr(Context, "sessions", property(lambda self: domain))
        assert run("docs", "unlock", "--id", "aaaa1111") == 0
        said = capsys.readouterr().out
        assert "released  area:architecture" in said
        assert "next docs command" in said

    def test_a_takeover_reaches_both_records_however_late(self, pair):
        project, plain, finds, victim = pair
        victim.docs_lock("bbbb2222", ["architecture"])
        with wedged(victim.manifest.state_root, "bbbb2222"):
            taker = finds(busy)
            taker.lock_timeout = SHORT
            taker.docs_take_over("aaaa1111", "architecture", "its host is gone")
        assert plain.require("aaaa1111").overrides == []
        assert victim.require("bbbb2222").overrides == []

        plain.docs_lock("aaaa1111")

        mine, theirs = plain.require("aaaa1111"), victim.require("bbbb2222")
        assert [o["taken_from"] for o in mine.overrides] == ["bbbb2222"]
        assert [o["taken_by"] for o in theirs.overrides] == ["aaaa1111"]
        assert victim.open_spans(theirs) == [] and len(plain.open_spans(mine)) == 1
        assert lease_record(project.store)["owed"] == {}

    def test_what_was_taken_and_not_struck_out_is_not_taken_twice(self, pair, monkeypatch):
        """The lease was busy for the last step: the note is read once more."""
        project, plain, finds, victim = pair
        victim.docs_lock("bbbb2222", ["architecture"])
        monkeypatch.setattr(DocsLock, "settle", lambda *_a: busy())
        finds().docs_take_over("aaaa1111", "architecture", "its host is gone")
        monkeypatch.undo()
        assert sorted(lease_record(project.store)["owed"]) == ["aaaa1111", "bbbb2222"]
        project.at(project.widgets)
        plain.docs_lock("aaaa1111")
        for domain, sid in ((plain, "aaaa1111"), (victim, "bbbb2222")):
            session = domain.require(sid)
            assert len(session.overrides) == 1
            assert len(session.legs[0]["lock_spans"]) == 1
        assert lease_record(project.store)["owed"] == {}

    def test_what_is_owed_to_a_session_that_is_gone_is_dropped(self, pair):
        project, _, finds, victim = pair
        victim.docs_lock("bbbb2222", ["architecture"])
        victim.store.delete(record_of("bbbb2222"))
        finds().docs_take_over("aaaa1111", "architecture", "its host is gone")
        assert lease_record(project.store)["owed"] == {}

    def test_a_push_is_one_save_and_can_be_run_again(self, m, plain):
        merged(plain, m)
        with pytest.raises(LockTimeout):
            beside(m, busy).record_push(SID, force=True, reason="why")
        assert (plain.require(SID).state, plain.require(SID).push_count) == ("merged", 0)
        domain = beside(m)
        session = domain.record_push(SID, force=True, reason="why")
        assert (session.state, session.push_count) == ("pushed", 1)
        assert domain.store.saves == [True]

    def test_an_isolation_that_cannot_be_recorded_leaves_nothing_behind(self, m, plain):
        with pytest.raises(LockTimeout):
            beside(m, busy).isolate(SID, execute=True)
        place = plain.isolation_plan(plain.require(SID))
        assert not Path(place["worktree"]).exists()
        assert not git(m.root, "branch", "--list", place["branch"])
        isolated(plain, m)
        assert plain.require(SID).state == "isolated"

    def test_a_teardown_the_record_refused_is_finished_by_running_it_again(self, m, plain):
        merged(plain, m)
        worktree = Path(plain.require(SID).worktree)
        with pytest.raises(LockTimeout):
            beside(m, busy).teardown(SID, landing=STAMP)
        assert not worktree.exists() and plain.require(SID).state == "merged"
        assert plain.teardown(SID, landing=STAMP).final_landing is not None

    def test_a_merge_the_record_refused_is_finished_by_running_it_again(
            self, m, plain, monkeypatch, capsys):
        isolated(plain, m)
        worktree = Path(plain.require(SID).worktree)
        (worktree / "a.py").write_text("x = 1\n", encoding="utf-8")
        commit_store(worktree, "work")
        walk(plain, "working", "reviewed")
        monkeypatch.chdir(m.root)
        domain = beside(m, first_goes_through, busy)
        monkeypatch.setattr(Context, "sessions", property(lambda self: domain))
        merge = ("session", "merge", "--id", SID, "--force")
        assert run(*merge) == 3, capsys.readouterr()
        assert (m.root / "a.py").exists() and plain.require(SID).state == "reviewed"
        assert run(*merge) == 0
        assert plain.require(SID).state == "merged"

    def test_a_busy_registry_does_not_undo_a_saved_transition(self, m, plain):
        class RegistryBusy(JsonStore):
            def lock(self, rel, timeout=LOCK_TIMEOUT_SECONDS):
                if rel == session_module.REGISTRY:
                    busy()
                return super().lock(rel, timeout=timeout)

        domain = SessionDomain(m, store=RegistryBusy(m.state_root))
        assert domain.transition(SID, "abandoned", reason="dropped").state == "abandoned"
        assert domain.start("another", session_id="s2").id == "s2"

    def test_a_finished_move_is_finished_without_its_date(self, m, plain):
        moving(plain, m)
        beside(m, busy).finish_migrate(SID)
        assert storemigrate.read_marker(m.state_root) is None

    def test_the_note_of_a_store_pull_stops_no_command(self, m, plain):
        ctx = type("C", (), {"sessions": beside(m, busy)})()
        cli._record_pull(ctx, SID, type("P", (), {"record": "stale"})())
        assert plain.require(SID).store_pull is None

    def test_an_advance_stands_when_its_grant_cannot_be_spent(
            self, m, plain, monkeypatch, capsys):
        plain.grant_override(SID, RULE, "why")
        monkeypatch.setattr(cli, "grant_outcomes", lambda _v: [type("G", (), {
            "passed": "it", "spent": True, "guideline": RULE, "gate": "g"})()])
        ctx = type("C", (), {"sessions": beside(m, busy)})()
        cli._spend_guideline_overrides(ctx, plain.require(SID), [None])
        assert "still held" in capsys.readouterr().err
        assert len(plain.require(SID).pending_overrides) == 1


# -- a lock that cannot be had ------------------------------------------------------------


class TestALockThatCannotBeHad:
    def test_a_command_is_refused_with_the_record_untouched(self, m, plain, monkeypatch, capsys):
        """Exit 3, nothing recorded, and the command is simply run again."""
        monkeypatch.chdir(m.root)
        before = plain.require(SID).to_dict()
        monkeypatch.setattr("invariant.cli.main.LOCK_TIMEOUT_SECONDS", SHORT)
        monkeypatch.setattr(Context, "sessions", property(
            lambda self: SessionDomain(self.manifest, self.store, lock_timeout=SHORT)))
        with wedged(m.state_root):
            assert run("session", "files", "add", "a.py", "--id", SID) == 3
        assert "could not lock" in capsys.readouterr().err
        assert plain.require(SID).to_dict() == before

    def test_a_write_that_changes_nothing_waits_for_nothing(self, m, plain):
        waiting = SessionDomain(m, lock_timeout=SHORT)
        with wedged(m.state_root):
            assert waiting.consume_override(SID, RULE, "stop") is None
            assert waiting.claim_handoff(handoff_token(SID, 1.0), None, None) is None
            assert waiting.end_host_session("nobody") is None
            assert waiting.record_landing_outcome(SID, "ended") is False
            assert waiting.record_landing_carrier(SID, "h", {"kind": "main"}) is False

    def test_an_unknown_session_is_refused_and_leaves_no_lock_file(self, m, plain):
        with pytest.raises(UsageError, match="no session"):
            plain.add_files("nobody", ["a.py"])
        assert not (Path(m.state_root) / "locks" / "sessions" / "nobody.lock").exists()

    def test_the_pipelines_lock_holds_up_no_session_write(self, m, plain):
        with plain.store.lock(f"pipelines/{SID}.json"):
            SessionDomain(m, lock_timeout=SHORT).add_files(SID, ["a.py"])

    @pytest.fixture
    def hook(self, m, plain):
        plain.adopt_host_session(SID, "h")
        isolated(plain, m)
        ctx = FakeCtx()
        ctx.manifest, ctx.cwd, ctx.host_session_id = m, m.root, "h"
        ctx.sessions = SessionDomain(m, lock_timeout=SHORT)
        return ctx

    def test_a_landed_edit_answers_and_the_next_one_moves_the_session(self, m, plain, hook):
        payload = {"tool_name": "Write", "tool_input": {
            "file_path": str(Path(plain.require(SID).worktree) / "a.py")}}
        host = ClaudeCodeHost(m.root)
        with wedged(m.state_root):
            host._report_landed_edit(payload, hook)
        assert plain.require(SID).state == "isolated"
        host._report_landed_edit(payload, hook)
        assert plain.require(SID).state == "working"

    def test_the_end_of_a_host_answers(self, m, plain, hook):
        with wedged(m.state_root):
            assert ClaudeCodeHost(m.root)._session_end(hook) == {}
        assert plain.require(SID).host_ended is False

    def test_a_grant_that_cannot_be_spent_passes_nothing_and_is_kept(self, m, plain, hook):
        """Raised, it would fail the hook, and every other refusal with it."""
        plain.grant_override(SID, RULE, "why")
        plain.grant_override(SID, "session.push_enabled", "why")
        stopped = [type("V", (), {"rule_id": r})() for r in (
            "privacy.clean", RULE, "session.push_enabled")]
        rule_ctx = type("R", (), {"session": {"id": SID}})()
        waits = []
        real = hook.sessions.store.lock

        def lock(rel, timeout):
            waits.append(rel)
            return real(rel, timeout=timeout)

        hook.sessions.store.lock = lock
        with wedged(m.state_root):
            remaining, spent = _spend_overrides(stopped, rule_ctx, hook, surface="stop")
        assert (remaining, spent) == (stopped, [])
        assert len(waits) == 1, "a busy record is waited for once per call, not per grant"
        assert len(plain.require(SID).pending_overrides) == 2
        _, spent = _spend_overrides(stopped, rule_ctx, hook, surface="stop")
        assert [v.rule_id for v, _ in spent] == [RULE, "session.push_enabled"]


class TestWhoGetsTheShortWait:
    def test_a_command_waits_the_stores_time(self, m):
        assert SessionDomain(m).lock_timeout == LOCK_TIMEOUT_SECONDS
        assert Context(cwd=m.root).sessions.lock_timeout == LOCK_TIMEOUT_SECONDS

    def test_a_context_hands_its_wait_to_both_records_writers(self, m):
        ctx = Context(cwd=m.root, record_lock_timeout=SHORT)
        assert ctx.sessions.lock_timeout == ctx.pipelines.lock_timeout == SHORT

    def test_what_one_call_can_wait_for_fits_the_hosts_budget(self):
        """Four writes of the pipeline's record and two of the session's."""
        assert HOOK_LOCK_SECONDS * 6 < HOOK_TIMEOUT_SECONDS
