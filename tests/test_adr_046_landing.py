"""ADR-046 increment 6: one landing at a time, judged as it lands (D16, D17, I6).

Over real repositories, real worktrees and invariant's own commands. The turn's
clock and windows are stood in for where a test would have to wait half an hour
or kill a window; everything else is what a session runs.

``tests/test_landing_ground.py`` holds the parts below it: what a change does to
each file, where cited lines went, and what that does to a verdict.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import os
import subprocess
import threading

import pytest
import yaml
from test_bug_205_repro import (
    BASE,
    CITED_LINE_CHANGED,
    CITED_LINE_MOVED,
    OURS,
    SESSION,
    STABLE,
    VERDICT_GATE,
    _cli,
    _line,
)

from invariant.cli import main as cli
from invariant.cli.conformance import replay
from invariant.core.conformance import Step, load_named
from invariant.core.errors import StateError
from invariant.core.landingturn import QUIET_SECONDS, RECORD, LandingTurn, Sign
from invariant.core.manifest import Manifest
from invariant.core.store import JsonStore
from invariant.domains.landing import LandingDomain, NotYourTurn, Window

TESTED = "session.tested_as_landed"
CHECK = """\
echo "$@" >> "$(git rev-parse --git-common-dir)/ran"
if [ -e red ]; then echo "1 failed"; exit 1; fi
echo "1 passed"
"""


def git(cwd, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)
    return done.stdout.strip()


@dataclasses.dataclass
class Said:
    code: int
    out: str
    err: str

    @property
    def json(self):
        return json.loads(self.out)


class Project:
    """A repository invariant manages, and sessions that build something in it."""

    def __init__(self, root, monkeypatch, **manifest) -> None:
        self.root = root / "repo"
        self.root.mkdir()
        self.monkeypatch = monkeypatch
        document = {
            "version": 1,
            "project": {"name": "example", "ecosystems": ["python"]},
            "commands": {"test": "sh check.sh", "test_one": "sh check.sh {selector}"},
            "methodology": {"pipeline": "none"},
            "items": {"path": "docs/backlog"},
            "paths": {"docs": "docs/architecture"},
            **manifest,
        }
        self.write(self.root, ".claude/invariant.yaml", yaml.safe_dump(document))
        self.write(self.root, "check.sh", CHECK)
        self.write(self.root, ".gitignore", ".claude/invariant/\n")
        self.write(self.root, "app.py", "one = 1\n\n\n\ntwo = 2\n")
        self.write(self.root, "tests/test_app.py", "def test_app(): pass\n")
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.name", "example")
        git(self.root, "config", "user.email", "example")
        self.commit(self.root, "the start")

    @staticmethod
    def write(where, name: str, text: str) -> None:
        path = where / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    @staticmethod
    def commit(where, message: str) -> None:
        git(where, "add", "-A")
        git(where, "commit", "-qm", message)

    def lands_elsewhere(self, name: str, text: str) -> None:
        """Somebody else's work on the main branch."""
        self.write(self.root, name, text)
        self.commit(self.root, f"another task: {name}")

    def run(self, where, *argv: str) -> Said:
        out, err = io.StringIO(), io.StringIO()
        self.monkeypatch.chdir(where)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(argv))
        return Said(code, out.getvalue(), err.getvalue())

    def must(self, where, *argv: str) -> Said:
        said = self.run(where, *argv)
        assert said.code == 0, (argv, said)
        return said

    def session(self, sid: str, name: str | None = None, text: str = "x = 1\n",
                selectors=("tests/test_app.py",)):
        """A session that has built, tested and committed one file."""
        self.must(self.root, "session", "start", sid, "--id", sid)
        self.must(self.root, "session", "isolate", "--execute", "--id", sid)
        tree = next(p for p in map(type(self.root), self.worktrees()) if p.name.endswith(sid))
        self.must(tree, "session", "transition", "working")
        self.must(tree, "pipeline", "start", "--task", sid)
        self.write(tree, name or f"{sid}.py", text)
        self.must(tree, "pipeline", "test", *(f"--selector={s}" for s in selectors))
        self.commit(tree, f"the work of {sid}")
        return tree

    def worktrees(self) -> list[str]:
        listed = git(self.root, "worktree", "list", "--porcelain").splitlines()
        return [line.removeprefix("worktree ") for line in listed if line.startswith("worktree ")]

    def ran(self) -> list[str]:
        """What every test run was asked for, oldest first."""
        return (self.root / ".git" / "ran").read_text().splitlines()

    @property
    def store(self) -> JsonStore:
        return JsonStore(Manifest.locate(self.root).state_root)

    def landing(self, clock=None, windows=None, running=None, sleep=None) -> LandingDomain:
        """The use case, with the time and the windows this test says."""
        ctx = cli.Context(cwd=self.root)
        hands = {k: v for k, v in (("clock", clock), ("sleep", sleep)) if v is not None}
        return LandingDomain(
            ctx.manifest, ctx.store, ctx.sessions, ctx.pipelines,
            window=(windows or {}).get, running=running or (lambda pid: False), **hands)

    def session_record(self, sid: str):
        return cli.Context(cwd=self.root).sessions.require(sid)


@pytest.fixture
def project(tmp_path, monkeypatch):
    return Project(tmp_path, monkeypatch)


class Clock:
    def __init__(self, at: float = 1000.0) -> None:
        self.at = at

    def __call__(self) -> float:
        return self.at


# -- one after the other -----------------------------------------------------------


def test_three_sessions_ready_at_once_land_one_after_the_other(project):
    trees = {sid: project.session(sid) for sid in ("aa", "bb", "cc")}
    first = {sid: project.run(tree, "session", "turn") for sid, tree in trees.items()}
    assert [first[s].code for s in ("aa", "bb", "cc")] == [0, 1, 1]
    assert "not your turn yet" in first["bb"].err and "aa" in first["bb"].err

    for sid in ("aa", "bb", "cc"):
        tree = trees[sid]
        assert project.run(tree, "session", "turn").code == 0
        project.must(tree, "session", "sync")
        gate = project.run(tree, "check", TESTED)
        if gate.code:
            project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
        project.must(tree, "session", "review")
        project.must(project.root, "session", "merge", "--id", sid)

    assert git(project.root, "log", "--format=%s").splitlines()[:3] == [
        "the work of cc", "the work of bb", "the work of aa"]
    assert project.must(project.root, "session", "turn", "--show").out.strip() == (
        "nobody is landing")


def test_a_session_alone_runs_the_commands_it_runs_today(project):
    tree = project.session("aa")
    project.must(tree, "session", "review")
    project.must(project.root, "session", "merge", "--id", "aa")
    assert len(project.ran()) == 1  # its own run, and none for the landing
    assert project.landing().show().holder is None


def test_a_merge_without_the_turn_is_refused_and_names_who_has_it(project):
    a, b = project.session("aa"), project.session("bb")
    project.must(a, "session", "turn")
    project.must(b, "session", "review")
    for flags in ((), ("--force",)):
        said = project.run(project.root, "session", "merge", "--id", "bb", *flags)
        assert said.code == 1
        assert "it is not this session's turn to land" in said.err and "aa-aa" in said.err
    assert git(project.root, "log", "-1", "--format=%s") == "the start"
    # Being refused joins no line: only `session turn` does.
    assert project.landing().show().line == ()


def test_a_refused_merge_gives_back_only_the_turn_it_took_itself(project):
    a = project.session("aa")
    project.must(a, "session", "plan", "add", "something is still owed")
    project.must(a, "session", "review", "--force")
    assert project.run(project.root, "session", "merge", "--id", "aa").code == 1
    assert project.landing().show().holder is None

    project.must(a, "session", "turn")
    assert project.run(project.root, "session", "merge", "--id", "aa").code == 1
    assert project.landing().show().holder.session == "aa"


def test_a_base_that_moves_under_the_holder_is_taken_in_within_the_same_turn(project):
    a, b = project.session("aa"), project.session("bb")
    project.must(a, "session", "turn")
    project.run(b, "session", "turn")
    project.must(a, "session", "sync")
    project.must(a, "session", "review")
    project.lands_elsewhere("docs/backlog/IDEA_001.md", "an idea\n")
    said = project.run(project.root, "session", "merge", "--id", "aa")
    assert said.code == 2 and "invariant session sync" in said.err
    assert project.landing().show().holder.session == "aa"
    project.must(a, "session", "sync")
    project.must(project.root, "session", "merge", "--id", "aa")
    assert project.landing().show().holder.session == "bb"


def test_the_turn_is_held_until_the_steps_after_the_merge_are_done(tmp_path, monkeypatch):
    seen = tmp_path / "seen"
    project = Project(tmp_path, monkeypatch, steps={
        "look": {"at": "session.after_merge",
                 "run": f"cat {tmp_path}/repo/.git/invariant/state/{RECORD} > {seen}"}})
    a, b = project.session("aa"), project.session("bb")
    project.must(a, "session", "turn")
    project.run(b, "session", "turn")
    project.must(a, "session", "review")
    project.must(project.root, "session", "merge", "--id", "aa")
    during = json.loads(seen.read_text())
    assert during["holder"]["session"] == "aa"
    # Its session reads as merged by then, and its process is what keeps the turn.
    running = project.landing(running=lambda pid: pid == during["holder"]["merging"] == os.getpid())
    project.store.write(RECORD, during)
    assert running.show().holder.session == "aa"
    assert project.landing().show().holder.session == "bb"


def test_an_increment_takes_in_the_base_without_a_turn(project):
    a, b = project.session("aa"), project.session("bb")
    project.must(a, "session", "turn")
    project.must(b, "session", "plan", "add", "more to come")
    project.lands_elsewhere("other.py", "y = 1\n")
    assert project.must(b, "session", "sync").code == 0
    assert project.landing().show().line == ()


# -- the turn is freed --------------------------------------------------------------


def test_a_holder_that_ends_frees_the_turn(project):
    a, b = project.session("aa"), project.session("bb")
    project.must(a, "session", "turn")
    assert project.run(b, "session", "turn").code == 1
    project.must(a, "session", "transition", "abandoned", "--reason", "dropped")
    assert project.run(b, "session", "turn").code == 0


@pytest.mark.parametrize(("outcome", "frees"), [
    ("needs-user", True), ("stuck", True), ("blocked", True), ("working", False), ("done", False)])
def test_a_holder_that_asks_frees_the_turn(project, outcome, frees):
    a, b = project.session("aa"), project.session("bb")
    project.must(a, "session", "turn")
    project.must(a, "session", "report", "--outcome", outcome)
    assert (project.run(b, "session", "turn").code == 0) is frees
    # The answer came: it takes its place again, behind the one who has the turn now.
    again = project.run(a, "session", "turn")
    assert again.code == (1 if frees else 0)


def test_a_holder_whose_window_is_gone_frees_the_turn(project):
    a, b = project.session("aa"), project.session("bb")
    for sid, host in (("aa", "host-a"), ("bb", "host-b")):
        project.must(project.root, "session", "adopt", host, "--id", sid)
    project.must(a, "session", "turn")
    project.run(b, "session", "turn")
    there = {"host-a": Window(), "host-b": Window()}
    assert project.landing(windows=there).show().holder.session == "aa"
    gone = {**there, "host-a": Window(gone=True)}
    assert project.landing(windows=gone).show().holder.session == "bb"


def test_half_an_hour_without_a_sign_of_life_frees_the_turn(project):
    project.session("aa"), project.session("bb")
    project.must(project.root, "session", "adopt", "host-a", "--id", "aa")
    now = Clock()
    landing = project.landing(clock=now)
    aa, bb = project.session_record("aa"), project.session_record("bb")
    assert landing.take(aa).held
    now.at += QUIET_SECONDS - 1
    assert not landing.take(bb).held
    now.at += 2
    # A window that is at work is a sign of life, however long its test run takes.
    assert not project.landing(clock=now, windows={"host-a": Window(working=True)}).take(bb).held
    assert landing.take(bb).held
    # It harmed nothing: it is told, and takes its place again.
    assert landing.take(aa).place == 1


def test_a_waiter_that_died_does_not_get_the_turn(project):
    a, b, c = (project.session(s) for s in ("aa", "bb", "cc"))
    project.must(a, "session", "turn")
    project.run(b, "session", "turn")
    project.run(c, "session", "turn")
    project.must(b, "session", "transition", "abandoned", "--reason", "dropped")
    project.must(a, "session", "turn", "--give-back")
    assert project.landing().show().holder.session == "cc"


def test_the_window_is_read_from_what_the_host_wrote(project):
    from invariant.oracle.attention import AttentionStore

    attention = AttentionStore(project.store)
    look = cli._landing_window(project.store)
    assert look("host-a") == Window()
    attention.prompt("host-a", lambda host: os.getpid())
    assert look("host-a") == Window(gone=False, working=True)
    attention.turn_stopped("host-a")
    assert look("host-a") == Window(gone=False, working=False)
    ended = subprocess.Popen(["true"])
    ended.wait()
    attention.prompt("host-b", lambda host: ended.pid)
    assert look("host-b") == Window(gone=True, working=False)


# -- the wait ------------------------------------------------------------------------


def test_the_wait_sleeps_between_looks_and_keeps_the_place(project):
    project.session("aa"), project.session("bb")
    now, slept, wrote = Clock(), [], []

    def sleep(seconds):
        slept.append(seconds)
        wrote.append(project.store.read(RECORD))
        now.at += seconds

    landing = project.landing(clock=now, sleep=sleep)
    assert landing.take(project.session_record("aa")).held
    asked = landing.wait(project.session_record("bb"), minutes=5)
    assert not asked.held and asked.place == 1
    assert sum(slept) == pytest.approx(300) and min(slept) >= 1 and len(slept) <= 151
    # A look writes nothing, but for the sign of life once a minute.
    assert len({json.dumps(w, sort_keys=True) for w in wrote}) <= 6
    assert landing.show().line[0].session == "bb"


def test_the_wait_ends_as_soon_as_the_turn_is_free(project):
    project.session("aa"), project.session("bb")
    landing = project.landing()
    landing.take(project.session_record("aa"))
    freed = threading.Timer(0.2, lambda: project.landing().give_back(project.session_record("aa")))
    freed.start()
    try:
        assert project.landing(sleep=lambda s: threading.Event().wait(0.05)).wait(
            project.session_record("bb"), minutes=1).held
    finally:
        freed.join()


def test_session_turn_says_who_lands_and_who_waits(project):
    a, b = project.session("aa"), project.session("bb")
    project.must(a, "session", "turn")
    told = project.run(b, "session", "turn", "--wait", "0", "--json")
    assert told.code == 1
    assert told.json["held"] is False and told.json["place"] == 1
    assert told.json["holder"]["name"] == "aa-aa"
    assert [w["session"] for w in told.json["line"]] == ["bb"]
    shown = project.must(b, "session", "turn", "--show").out
    assert "aa-aa" in shown and "bb-bb" in shown
    assert "its turn to land" in project.must(a, "session", "status").out
    assert "waits for its turn to land" in project.must(b, "session", "status").out
    assert "landing turn" not in project.must(
        project.session("cc"), "session", "status").out
    project.must(b, "session", "turn", "--give-back")
    assert project.landing().show().line == ()


@pytest.mark.parametrize("argv", [
    ("--give-back", "--show"), ("--wait", "2", "--show"), ("--wait", "-1"), ("--wait", "soon")])
def test_session_turn_refuses_what_makes_no_sense(project, argv):
    tree = project.session("aa")
    with contextlib.suppress(SystemExit):
        assert project.run(tree, "session", "turn", *argv).code == 2
    assert project.landing().show().holder is None


def test_a_session_that_has_landed_takes_no_turn(project):
    tree = project.session("aa")
    project.must(tree, "session", "review")
    project.must(project.root, "session", "merge", "--id", "aa")
    said = project.run(tree, "session", "turn")
    assert said.code == 2 and "merged" in said.err


# -- the record ----------------------------------------------------------------------


def test_two_who_ask_at_once_do_not_both_get_the_turn(tmp_path):
    held, ready = [], threading.Barrier(8)

    def ask(n):
        turn = LandingTurn(JsonStore(tmp_path), sign=lambda place: Sign())
        ready.wait()
        if turn.take(f"s{n}").place_of(f"s{n}") == 0:
            held.append(n)

    threads = [threading.Thread(target=ask, args=(n,)) for n in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    line = LandingTurn(JsonStore(tmp_path), sign=lambda place: Sign()).look()
    assert len(held) == 1 and line.holder.session == f"s{held[0]}" and len(line.waiting) == 7


def test_a_damaged_record_is_said_and_nobody_lands_on_a_guess(project):
    tree = project.session("aa")
    project.must(tree, "session", "review")
    project.store.write(RECORD, ["not", "a", "record"])
    with pytest.raises(StateError, match=RECORD):
        project.landing().show()
    assert project.run(project.root, "session", "merge", "--id", "aa").code == 3
    status = project.must(tree, "session", "status")
    assert RECORD in status.out
    project.must(tree, "session", "sync")  # it needs no turn
    assert git(project.root, "log", "-1", "--format=%s") == "the start"


def test_a_key_a_newer_build_wrote_is_kept(tmp_path):
    store = JsonStore(tmp_path)
    turn = LandingTurn(store, sign=lambda place: Sign())
    turn.take("s1")
    store.write(RECORD, {**store.read(RECORD), "later": 1})
    turn.take("s2")
    assert store.read(RECORD)["later"] == 1


# -- tested as it lands ----------------------------------------------------------------


def _reviewed_after_sync(project, tree):
    project.must(tree, "session", "sync")
    project.must(tree, "session", "review")


def _merge(project, sid="aa", *flags):
    return project.run(project.root, "session", "merge", "--id", sid, *flags)


def test_with_source_come_in_the_merge_waits_for_the_tests_over_the_tree_that_lands(project):
    tree = project.session("aa", selectors=("tests/test_app.py", "tests/test it.py"))
    project.lands_elsewhere("other.py", "y = 1\n")
    _reviewed_after_sync(project, tree)
    held = _merge(project)
    assert held.code == 1 and f"[BLOCK] {TESTED}" in held.err and "other.py" in held.err
    line = "invariant pipeline test --selector tests/test_app.py --selector 'tests/test it.py'"
    assert line in held.err

    # Red over the new tree holds it, and so does a part of the selection.
    project.write(tree, "red", "")
    project.run(tree, "pipeline", "test", "--selector", "tests/test_app.py")
    (tree / "red").unlink()
    assert _merge(project).code == 1
    project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
    assert _merge(project).code == 1
    project.must(tree, "pipeline", "test", "--selector", "tests/test it.py")
    assert _merge(project).code == 0


def test_the_sync_itself_says_what_is_owed(project):
    tree = project.session("aa")
    project.lands_elsewhere("other.py", "y = 1\n")
    said = project.must(tree, "session", "sync")
    assert "invariant pipeline test --selector tests/test_app.py" in said.out
    project.lands_elsewhere("third.py", "z = 1\n")
    told = project.must(tree, "session", "sync", "--json").json
    assert told["rebased"] is True and told["came_in"] == ["third.py"]
    assert [o["gate"] for o in told["owed"]] == [TESTED]
    assert told["verdicts"] == {"carried": [], "judge_again": []}


@pytest.mark.parametrize("name", [
    "docs/backlog/BUG_001.md", "docs/architecture/overview.md", ".claude/memory/note.md"])
def test_records_that_came_in_ask_for_no_tests(project, name):
    tree = project.session("aa")
    project.lands_elsewhere(name, "a record\n")
    said = project.must(tree, "session", "sync")
    assert "pipeline test" not in said.out
    project.must(tree, "session", "review")
    assert _merge(project).code == 0
    assert len(project.ran()) == 1


def test_a_ruleset_is_never_only_a_record(tmp_path, monkeypatch):
    project = Project(tmp_path, monkeypatch,
                      paths={"docs": "docs"}, guidelines={"baseline": "docs/baseline.txt"})
    tree = project.session("aa")
    project.lands_elsewhere("docs/baseline.txt", "")
    project.must(tree, "session", "sync")
    assert project.run(tree, "check", TESTED).code == 1


def test_a_rebase_made_by_hand_asks_for_the_tests_too(project):
    tree = project.session("aa")
    project.lands_elsewhere("other.py", "y = 1\n")
    git(tree, "rebase", "-q", "main")
    project.must(tree, "session", "review")
    assert _merge(project).code == 1
    project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
    assert _merge(project).code == 0


def test_tests_that_ran_before_the_commit_count_for_what_was_committed(project):
    """Other work came in long before the end; the session tested over it, then
    committed. Nothing more is asked."""
    tree = project.session("aa")
    project.lands_elsewhere("other.py", "y = 1\n")
    project.must(tree, "session", "sync")
    project.write(tree, "aa.py", "x = 2\n")
    project.write(tree, "new.py", "n = 1\n")
    project.write(tree, "scratch.txt", "never committed\n")
    project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
    git(tree, "add", "aa.py", "new.py")
    git(tree, "commit", "-qm", "more")
    (tree / "scratch.txt").unlink()
    assert project.run(tree, "check", TESTED).code == 0
    # What was committed without being tested is not covered by that run.
    project.write(tree, "new.py", "n = 2\n")
    project.commit(tree, "untested")
    assert project.run(tree, "check", TESTED).code == 1


def test_a_whole_run_is_never_the_line_and_counts_when_it_was_made(project):
    tree = project.session("aa", name="tests/test_new.py", text="def test_n(): pass\n",
                           selectors=())
    project.lands_elsewhere("other.py", "y = 1\n")
    _reviewed_after_sync(project, tree)
    held = _merge(project)
    assert "invariant pipeline test --selector tests/test_new.py" in held.err
    project.must(tree, "pipeline", "test")
    assert _merge(project).code == 0


def test_the_line_names_what_to_choose_tests_for_when_nothing_can_be_filled_in(project):
    tree = project.session("aa", selectors=())
    project.lands_elsewhere("other.py", "y = 1\n")
    project.must(tree, "session", "sync")
    said = project.run(tree, "check", TESTED)
    lines = [line for line in (said.out + said.err).splitlines() if "pipeline test" in line]
    assert lines and all("--selector" in line for line in lines)
    assert "other.py" in said.out + said.err


def test_a_test_file_the_base_removed_is_not_asked_for(project):
    project.lands_elsewhere("tests/test_old.py", "def test_o(): pass\n")
    tree = project.session("aa", selectors=("tests/test_old.py", "tests/test_app.py"))
    git(project.root, "rm", "-q", "tests/test_old.py")
    project.commit(project.root, "gone")
    project.must(tree, "session", "sync")
    said = project.run(tree, "check", TESTED)
    assert said.code == 1
    assert "[fix] (recommended)\n      invariant pipeline test --selector tests/test_app.py\n" in said.out
    project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
    assert project.run(tree, "check", TESTED).code == 0


def test_a_session_that_ran_no_tests_is_asked_for_none(project):
    project.must(project.root, "session", "start", "aa", "--id", "aa")
    project.must(project.root, "session", "isolate", "--execute", "--id", "aa")
    tree = type(project.root)(project.worktrees()[-1])
    project.must(tree, "pipeline", "start", "--task", "aa")
    project.must(tree, "session", "transition", "working")
    project.write(tree, "note.txt", "n\n")
    project.commit(tree, "a note")
    project.lands_elsewhere("other.py", "y = 1\n")
    _reviewed_after_sync(project, tree)
    assert _merge(project).code == 0


def test_a_run_whose_commit_is_gone_is_no_reason_to_pass(project):
    """Git cannot say what came in since, so the tests are asked for."""
    tree = project.session("aa")
    record = project.store.read("pipelines/aa.json")
    record["current"]["evidence"]["test_runs"][0]["tree"]["commit"] = "0" * 40
    project.store.write("pipelines/aa.json", record)
    said = project.run(tree, "check", TESTED)
    assert said.code == 1 and "cannot be read" in said.out
    project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
    assert project.run(tree, "check", TESTED).code == 0


def test_a_run_an_older_build_recorded_is_read_by_its_signature(project):
    tree = project.session("aa")
    project.lands_elsewhere("other.py", "y = 1\n")
    project.must(tree, "session", "sync")

    def as_before(dirty: bool) -> int:
        if dirty:
            project.write(tree, "scratch.txt", "s\n")
        project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
        record = project.store.read("pipelines/aa.json")
        signed = record["current"]["evidence"]["test_runs"][-1]["tree"]
        del signed["dirty"], signed["moved"]
        project.store.write("pipelines/aa.json", record)
        return project.run(tree, "check", TESTED).code

    assert as_before(dirty=False) == 0
    assert as_before(dirty=True) == 1


def test_a_file_that_changed_while_the_tests_ran_was_not_tested(project):
    tree = project.session("aa")
    project.lands_elsewhere("other.py", "y = 1\n")
    project.must(tree, "session", "sync")
    project.write(tree, "aa.py", "x = 2\n")
    project.must(tree, "pipeline", "test", "--selector", "tests/test_app.py")
    record = project.store.read("pipelines/aa.json")
    signed = record["current"]["evidence"]["test_runs"][-1]["tree"]
    assert signed["moved"] == [] and set(signed["dirty"]) == {"aa.py"}
    project.commit(tree, "more")
    assert project.run(tree, "check", TESTED).code == 0
    signed["moved"] = ["aa.py"]
    project.store.write("pipelines/aa.json", record)
    assert project.run(tree, "check", TESTED).code == 1


@pytest.mark.parametrize(("ours", "theirs", "asked"), [
    ("docs/one.rst", "docs/two.rst", True),
    ("aa.py", "docs/two.rst", False),                  # the session changed none
    ("docs/one.rst", "docs/backlog/IDEA_9.rst", False),  # a backlog entry came in
    ("docs/one.rst", "docs/plan.rst", False)])            # the queue's page did
def test_documents_on_both_sides_are_built_again(
        tmp_path, monkeypatch, ours, theirs, asked):
    from invariant.core import rules

    built = {"green": False}
    monkeypatch.setattr(rules, "_docs_builds_strict", lambda ctx: rules.Verdict(
        ok=built["green"], message="no strict build is recorded",
        fixes=("invariant docs build",)))
    project = Project(tmp_path, monkeypatch, docs={"format": "sphinx"},
                      enforcement={"rules": {"docs.builds_strict": "block"}})
    project.lands_elsewhere("docs/conf.py", "")
    project.lands_elsewhere("docs/architecture/index.rst", "Index\n=====\n")
    tree = project.session("aa", name=ours, text="One\n===\n")
    project.lands_elsewhere(theirs, "Two\n===\n")
    owed = project.must(tree, "session", "sync", "--json").json["owed"]
    assert [o["run"] for o in owed] == ([["invariant docs build"]] if asked else [])
    built["green"] = True
    assert project.run(tree, "check", TESTED).code == 0


# -- lines both changed ---------------------------------------------------------------------


def test_lines_both_changed_stop_the_sync_and_the_common_files_are_told_apart(
        tmp_path, monkeypatch):
    project = Project(tmp_path, monkeypatch,
                      oracle={"chain": {"common_files": ["commands.py"]}})
    project.lands_elsewhere("commands.py", "c = 1\n")
    tree = project.session("aa", name="app.py", text="one = 'ours'\n\n\n\ntwo = 2\n")
    project.write(tree, "commands.py", "c = 'ours'\n")
    project.commit(tree, "a command")
    before = git(tree, "rev-parse", "HEAD")
    project.write(project.root, "app.py", "one = 'theirs'\n\n\n\ntwo = 2\n")
    project.lands_elsewhere("commands.py", "c = 'theirs'\n")
    said = project.run(tree, "session", "sync")
    assert said.code == 2 and "app.py" in said.err
    assert "bring" not in said.err  # app.py is nobody's common file
    assert git(tree, "rev-parse", "HEAD") == before and git(tree, "status", "--porcelain") == ""
    assert project.session_record("aa").syncs == []

    git(tree, "reset", "-q", "--hard", "HEAD~2")
    project.write(tree, "commands.py", "c = 'ours'\n")
    project.commit(tree, "only the command")
    said = project.run(tree, "session", "sync")
    assert said.code == 2 and "commands.py" in said.err
    assert "git rebase main" in said.err and "judged again" in said.err


# -- judged as it lands ---------------------------------------------------------------------


def _judged(workdir, theirs, *after: Step, verdict=None, before=(), ours=None) -> dict:
    """The proof's own path (tests/test_bug_205_repro.py) up to ``committed`` with a
    verdict that holds; then the base moves to ``theirs`` and ``after`` runs. ``ours``
    are more files the session writes, ``before`` what it runs before the verdict."""
    base = load_named("judgement-fail")
    steps, app = [], iter((BASE, OURS))
    for step in base.steps:
        if step.label == "fail":
            break
        if step.kind == "write" and step.path == "app.py":
            step = dataclasses.replace(step, content=next(app))
        if step.argv[:2] == ("session", "start"):
            step = dataclasses.replace(step, argv=(*step.argv, "--id", SESSION))
        steps.append(step)
        if step.kind == "write" and step.path == "app.py" and step.where == "worktree":
            steps += [Step(kind="write", label=f"ours {name}", where="worktree", path=name,
                           content=text) for name, text in (ours or {}).items()]
    steps += before
    n, m = _line(OURS, "return 42"), _line(OURS, "return 0")
    steps += [
        _cli("verdict", *(verdict or (
            "guidelines", "verdict", STABLE, "--status", "pass",
            "--cite", "app.py", n, n, "--cite", "app.py", m, m))),
        _cli("committed", "pipeline", "advance", "committed"),
        _cli("working", "session", "transition", "working"),
    ]
    for name, text in (theirs or {}).items():
        steps.append(Step(kind="write", label=f"w {name}", where="root", path=name, content=text))
    if theirs:
        steps.append(Step(kind="commit", label="moves", where="root", message="another task"))
    steps += after
    scenario = dataclasses.replace(base, steps=tuple(steps))
    done = {s.label: s for s in replay(scenario, workdir=workdir).steps}
    assert done["committed"].exit_code == 0, done["committed"].document
    return done


SYNC = _cli("sync", "session", "sync")
TESTS = _cli("tests", "pipeline", "test")
REVIEW = _cli("review", "session", "review")
MERGE = _cli("merge", "session", "merge", "--id", SESSION, where="root")
STATUS = _cli("status", "pipeline", "status")
#: The main branch changed the other line; the session's own stands where it stood.
N = _line(OURS, "return 42")
JUDGED_AGAIN = _cli("again", "guidelines", "verdict", STABLE, "--status", "pass",
                    "--cite", "app.py", N, N, "--cite", "app.py",
                    _line(CITED_LINE_CHANGED, "return __import__"),
                    _line(CITED_LINE_CHANGED, "return __import__"))


def test_a_landed_pipeline_takes_the_new_verdict_and_the_work_lands(tmp_path):
    done = _judged(tmp_path / "r", {"app.py": CITED_LINE_CHANGED},
                   SYNC, TESTS, _cli("held", "session", "review"), JUDGED_AGAIN, STATUS,
                   REVIEW, MERGE)
    assert done["held"].exit_code == 1
    # Under --json the refusal names its gates, as `session transition` does.
    blocked = [g["rule"] for g in done["held"].document["gates"] if not g["ok"] and g["level"] == "block"]
    assert blocked == [VERDICT_GATE] and done["held"].document["advanced"] is False
    assert done["sync"].document["verdicts"] == {"carried": [], "judge_again": [STABLE]}
    assert (done["again"].exit_code, done["review"].exit_code, done["merge"].exit_code) == (0, 0, 0)
    pipeline = done["status"].document
    assert pipeline["state"] == "committed"
    new = pipeline["evidence"]["verdicts"][-1]
    assert new["state"] == "committed" and new["after_sync"] == new["point"]
    ran = pipeline["evidence"]["test_runs"][-1]
    assert ran["after_sync"] == new["after_sync"]


def test_a_new_verdict_that_fails_holds_the_landing(tmp_path):
    fail = dataclasses.replace(
        JUDGED_AGAIN, argv=tuple("fail" if a == "pass" else a for a in JUDGED_AGAIN.argv))
    done = _judged(tmp_path / "r", {"app.py": CITED_LINE_CHANGED}, SYNC, TESTS, fail, REVIEW,
                   _cli("fresh", "pipeline", "start", "--task", "the fix"))
    assert (done["again"].exit_code, done["review"].exit_code) == (0, 1)
    assert done["fresh"].exit_code == 0


def test_a_moved_line_is_noted_at_its_new_place_beside_the_old_one(tmp_path):
    done = _judged(tmp_path / "r", {"app.py": CITED_LINE_MOVED}, SYNC, STATUS, TESTS, REVIEW,
                   MERGE)
    old, new = done["status"].document["evidence"]["verdicts"]
    assert done["sync"].document["verdicts"] == {"carried": [STABLE], "judge_again": []}
    was = int(_line(OURS, "return 0"))
    assert new["citations"][1]["lines"] == [was + 1, was + 1]
    assert new["citations"][1]["was"]["lines"] == [was, was]
    assert old["citations"][1]["lines"] == [was, was] and "was" not in old["citations"][1]
    assert new["carried"]["onto"] == new["point"] != old["point"] == new["carried"]["from"]
    assert (new["status"], new["token"]) == (old["status"], old["token"])
    # The merge asks once more after the fast-forward, the work already on the base.
    assert (done["review"].exit_code, done["merge"].exit_code) == (0, 0)


def _by_hand(monkeypatch) -> None:
    """``session sync`` replaced by the rebase a person types."""
    real = cli.main

    def by_hand(argv):
        if argv[1:3] == ["session", "sync"]:
            git(os.getcwd(), "rebase", "-q", "main")
            return 0
        return real(argv)

    monkeypatch.setattr(cli, "main", by_hand)


def test_a_rebase_made_by_hand_carries_nothing_over(tmp_path, monkeypatch):
    """The same move the sync carries over: by hand there is no account of it."""
    _by_hand(monkeypatch)
    done = _judged(tmp_path / "r", {"app.py": CITED_LINE_MOVED}, SYNC, STATUS, REVIEW)
    assert len(done["status"].document["evidence"]["verdicts"]) == 1
    assert done["review"].exit_code == 1


NAMED = _cli("named", "pipeline", "test", "--selector", "tests/test_app.py")


@pytest.mark.parametrize("verdict", [("--test", "tests/test_app.py"), ("--na-condition",
                                                                       "constant-only")])
@pytest.mark.parametrize(("theirs", "lands"), [
    ({"other.py": "y = 1\n"}, True),
    # The base makes a part of the session's change itself, so that change is another.
    ({"helper.txt": "h = 1\n"}, False)])
def test_a_verdict_that_cites_nothing_speaks_of_the_whole_change(
        tmp_path, verdict, theirs, lands):
    status = "pass" if verdict[0] == "--test" else "na"
    done = _judged(
        tmp_path / "r", theirs, SYNC, dataclasses.replace(NAMED, label="again"), REVIEW,
        ours={"helper.txt": "h = 1\n"}, before=(NAMED,),
        verdict=("guidelines", "verdict", STABLE, "--status", status, *verdict))
    assert done["sync"].document["verdicts"]["carried"] == ([STABLE] if lands else [])
    assert (done["review"].exit_code == 0) is lands


def test_a_verdict_that_cites_nothing_does_not_survive_a_rebase_by_hand(tmp_path, monkeypatch):
    _by_hand(monkeypatch)
    done = _judged(tmp_path / "r", {"other.py": "y = 1\n"}, SYNC, REVIEW, verdict=(
        "guidelines", "verdict", STABLE, "--status", "na", "--na-condition", "constant-only"))
    assert done["review"].exit_code == 1


def test_a_grant_the_pipeline_landed_on_is_not_asked_for_again(tmp_path):
    """Spent at `committed`; the review and the merge take what was decided there."""
    done = _judged(
        tmp_path / "r", {}, _cli("look", "check", VERDICT_GATE), REVIEW, MERGE,
        verdict=("override", STABLE, "--reason", "looked at by hand"))
    assert done["look"].exit_code != 0  # by itself the gate still blocks
    assert (done["review"].exit_code, done["merge"].exit_code) == (0, 0)


def test_a_changed_ruleset_that_came_in_leaves_the_verdicts_answerable(tmp_path):
    """Another rule came with the base. The pipeline's own ruleset is read where the
    branch stood before the sync, so the verdict on an unchanged rule still counts."""
    rules = (load_named("judgement-fail").tree / "docs/guidelines/ruleset.yaml").read_text()
    moved = rules + "# another task's word\n"
    done = _judged(tmp_path / "r", {"docs/guidelines/ruleset.yaml": moved,
                                    "app.py": CITED_LINE_MOVED},
                   SYNC, TESTS, REVIEW)
    assert done["review"].exit_code == 0, done["review"].document


def test_a_proof_that_ends_in_reproduced_is_asked_for_no_verdict(tmp_path):
    base = load_named("judgement-fail")
    steps, app = [], iter((BASE, OURS))
    for step in base.steps:
        if step.argv[:2] == ("pipeline", "advance"):
            break
        if step.kind == "write" and step.path == "app.py":
            step = dataclasses.replace(step, content=next(app))
        if step.argv[:2] == ("session", "start"):
            step = dataclasses.replace(step, argv=(*step.argv, "--id", SESSION))
        if step.argv[:2] == ("pipeline", "start"):
            step = dataclasses.replace(step, argv=(*step.argv, "--methodology", "bugfix"))
        steps.append(step)
    steps += [
        Step(kind="write", label="proof", where="worktree", path="proof.py", content="p = 1\n"),
        _cli("reproducing", "pipeline", "advance", "reproducing"),
        _cli("red", "pipeline", "test"),
        _cli("reproduced", "pipeline", "advance", "reproduced"),
        Step(kind="commit", label="c", where="worktree", message="the proof"),
        _cli("working", "session", "transition", "working"), REVIEW, MERGE,
    ]
    done = {s.label: s for s in replay(
        dataclasses.replace(base, steps=tuple(steps)), workdir=tmp_path / "r").steps}
    assert done["reproduced"].exit_code == 0, done["reproduced"].document
    assert (done["review"].exit_code, done["merge"].exit_code) == (0, 0)


def test_a_project_without_a_ruleset_lists_no_verdict_gate(project):
    from invariant.core.machines import load_session_machine

    machine = load_session_machine(Manifest.locate(project.root))
    assert VERDICT_GATE not in machine.gate_ids() and TESTED in machine.gate_ids()
    project.write(project.root, "rules.yaml", "x: 1\n")
    document = yaml.safe_load((project.root / ".claude/invariant.yaml").read_text())
    document["guidelines"] = {"ruleset": "rules.yaml"}
    project.write(project.root, ".claude/invariant.yaml", yaml.safe_dump(document))
    machine = load_session_machine(Manifest.locate(project.root))
    for state in ("reviewed", "merged"):
        assert VERDICT_GATE in machine.state(state).entry_gates


def test_the_exception_that_a_refused_merge_raises_names_the_holder(project):
    a, b = project.session("aa"), project.session("bb")
    assert a != b
    landing = project.landing()
    landing.take(project.session_record("aa"))
    with pytest.raises(NotYourTurn, match="aa-aa"), landing.merging(project.session_record("bb")):
        raise AssertionError("the merge ran")
