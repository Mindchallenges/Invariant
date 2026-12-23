"""ADR-046 increment 5: heavy runs one after the other (D18; DEC_ADR_046_I5).

One test, coverage or build run goes at a time on the whole machine. Every
test here has a home folder of its own, so none waits for the real turn, takes
it or writes beside it. What has to happen at the same time is waited for by
what it does (a file it writes, a lock it holds), never by a length of time:
``soon`` gives a loaded machine two minutes to get there.
"""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import yaml
from test_adr_032_user_rules import git
from test_cli import run as cli
from test_domains import git_project
from test_kills import ALLOWED, REFUSED

from invariant.cli.commands import pipeline as pipeline_plugin
from invariant.core import heavyturn, kills, shell
from invariant.core.agents import parse
from invariant.core.errors import TurnNotReached
from invariant.core.heavycommands import OwnCommand, started
from invariant.core.heavyturn import MARK, HeavyTurn, NoTurn, Run, Turn
from invariant.core.home import heavy_turn_folder
from invariant.core.manifest import DATA_DIR, MANIFEST_RELPATH, Level, Manifest
from invariant.core.rules import RuleContext, evaluate_event, full_run_in, get_rule
from invariant.domains import heavyrun
from invariant.domains import pipeline as pipeline_domain
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain
from invariant.domains.sweep import SweepDomain
from invariant.hosts.claude_code import render_agent

RULE = "session.heavy_run_in_turn"
SRC = Path(__file__).resolve().parent.parent / "src"

#: Far more than anything here takes, on a machine with too much to do.
PATIENT = 120.0


def soon(happened, what="it"):
    """Wait until ``happened()`` is true, and answer what it said."""
    deadline = time.monotonic() + PATIENT
    while time.monotonic() < deadline:
        found = happened()
        if found:
            return found
        time.sleep(0.02)
    raise AssertionError(f"{what} never happened")


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def number_in(path: Path) -> int:
    return int(soon(lambda: path.is_file() and path.read_text().strip(), f"{path.name} written"))


@pytest.fixture
def folder(tmp_path) -> Path:
    return tmp_path / "turns"


def turn_in(folder: Path, **settings) -> HeavyTurn:
    return HeavyTurn(folder, **{"patience": PATIENT, "environ": {}, **settings})


def free(folder: Path) -> bool:
    return heavyturn.state(folder).running is None


@pytest.fixture
def started_here():
    """Programs a test starts, ended by the number they were given."""
    programs: list[subprocess.Popen] = []

    def start(code: str, *args, env=None, **settings) -> subprocess.Popen:
        program = subprocess.Popen(
            [sys.executable, "-c", code, *map(str, args)],
            env={**os.environ, "PYTHONPATH": str(SRC), **(env or {})}, **settings)
        programs.append(program)
        return program

    yield start
    for program in programs:
        if program.poll() is None:
            program.kill()
        program.wait()


#: Takes the turn in ``argv[1]`` as ``argv[2]`` and runs the shell line ``argv[3]``.
HOLDER = """
import os
import sys
from pathlib import Path
from invariant.core.heavyturn import HeavyTurn, Run
from invariant.domains import heavyrun
turn = HeavyTurn(Path(sys.argv[1]), patience=600)
with turn.taken(Run("the tests", of=sys.argv[2])) as held:
    heavyrun.captured(sys.argv[3], Path.cwd(), dict(os.environ), held)
"""


def until(path: Path) -> str:
    """A shell line that lasts until ``path`` is there."""
    return f"while [ ! -e '{path}' ]; do sleep 0.05; done"


# -- the turn ----------------------------------------------------------------


class TestTheTurn:
    def test_it_is_free_with_no_folder_and_reading_it_makes_none(self, folder):
        assert heavyturn.state(folder).running is None
        assert not folder.exists()

    def test_the_holder_is_named_and_gone_afterwards(self, folder):
        with turn_in(folder).taken(Run("the tests", of="Numbers", session="s1")):
            running = heavyturn.state(folder).running
            assert running.run.named == "the tests of Numbers"
            assert running.run.session == "s1" and running.seconds >= 0
        assert free(folder)

    def test_it_is_given_back_when_the_run_raises(self, folder):
        with pytest.raises(ValueError), turn_in(folder).taken(Run("the tests")):
            raise ValueError
        assert free(folder)

    def test_a_wait_says_at_once_what_it_waits_for_and_ends(self, folder):
        said: list[str] = []
        with (
            turn_in(folder).taken(Run("the tests", of="Numbers")),
            pytest.raises(TurnNotReached) as ended,
            turn_in(folder, patience=0, say=said.append).taken(Run("the build")),
        ):
            raise AssertionError("ran beside the holder")
        assert said[0].startswith("waits for the tests of Numbers, 0 seconds so far")
        assert "not run, another heavy run is going (the tests of Numbers)" in str(ended.value)
        assert "run it again" in str(ended.value)
        assert ended.value.exit_code == 75
        assert heavyturn.state(folder).waiting == ()

    def test_it_says_so_again_while_it_waits(self, folder):
        said: list[str] = []
        now = [1000.0]

        def pause(seconds: float) -> None:
            now[0] += seconds

        with (
            turn_in(folder).taken(Run("the tests", of="Numbers")),
            pytest.raises(TurnNotReached),
            turn_in(folder, patience=70, say=said.append, pause=pause,
                    clock=lambda: now[0]).taken(Run("the build")),
        ):
            pass
        assert said == [f"waits for the tests of Numbers, {seconds} so far"
                        for seconds in ("0 seconds", "30 seconds", "1 minute")]

    def test_the_agents_shells_last_longer_than_a_wait(self):
        assert heavyturn.PATIENCE_SECONDS == 9 * 60

    def test_a_turn_without_an_end_waits_until_it_is_free(self, folder):
        ran = threading.Event()
        waits = threading.Event()

        def later():
            with turn_in(folder, patience=None, say=lambda line: waits.set()).taken(Run("a sweep")):
                ran.set()

        with turn_in(folder).taken(Run("the tests")):
            other = threading.Thread(target=later)
            other.start()
            assert waits.wait(PATIENT) and not ran.is_set()
            (standing,) = soon(lambda: heavyturn.state(folder).waiting)
            assert standing.run.named == "a sweep"
        assert ran.wait(PATIENT)
        other.join(PATIENT)

    def test_a_killed_waiter_is_nobody_waiting(self, folder, started_here):
        with turn_in(folder).taken(Run("the tests")):
            waiter = started_here(HOLDER, folder, "the killed one", "true")
            soon(lambda: heavyturn.state(folder).waiting, "the wait")
            waiter.kill()
            waiter.wait()
            assert heavyturn.state(folder).waiting == ()
            assert list((folder / "waiting").iterdir()) == []

    def test_where_no_lock_can_be_made_the_run_goes_ahead_and_says_so(self, tmp_path):
        blocked = tmp_path / "a-file"
        blocked.write_text("")
        said: list[str] = []
        with turn_in(blocked / "turns", say=said.append).taken(Run("the tests")) as held:
            assert held.env == {} and held.lock is None
        (line,) = said
        assert "does not wait for other heavy runs" in line and str(blocked) in line

    def test_a_system_without_the_call_goes_ahead_too(self, folder, monkeypatch):
        def refuse(*_):
            raise OSError(45, "Operation not supported")

        monkeypatch.setattr(fcntl, "flock", refuse)
        said: list[str] = []
        with turn_in(folder, say=said.append).taken(Run("the tests")) as held:
            assert held.lock is None
        assert "Operation not supported" in said[0]
        assert heavyturn.state(folder).running is None

    def test_what_is_written_beside_the_lock_may_be_damaged(self, folder):
        with turn_in(folder).taken(Run("the tests")):
            (folder / "turn").write_text("{", encoding="utf-8")
            assert heavyturn.state(folder).running.run.named == "another heavy run"

    def test_no_turn_waits_for_nobody_and_writes_nothing(self, folder):
        with turn_in(folder).taken(Run("the tests")), NoTurn().taken(Run("the tests")) as held:
            assert held.env == {} and held.lock is None
            assert held.running(print) is print


class TestARunInsideARun:
    def test_it_does_not_wait_and_writes_nothing(self, folder):
        with turn_in(folder).taken(Run("the tests", of="outer")) as outer:
            before = sorted(folder.rglob("*"))
            with turn_in(folder, environ=dict(outer.env), patience=0).taken(Run("a toy")) as held:
                assert held.lock is None
                assert heavyturn.state(folder).running.run.of == "outer"
                assert sorted(folder.rglob("*")) == before
            assert heavyturn.state(folder).running.run.of == "outer"

    def test_the_mark_of_a_run_that_is_over_lets_nobody_past(self, folder):
        with turn_in(folder).taken(Run("the tests", of="the first")) as first:
            old = dict(first.env)
        with (
            turn_in(folder).taken(Run("the tests", of="the second")),
            pytest.raises(TurnNotReached),
            turn_in(folder, environ=old, patience=0).taken(Run("what outlived it")),
        ):
            pass

    def test_with_an_old_mark_and_nobody_running_it_takes_the_turn(self, folder):
        with turn_in(folder, environ={MARK: "old"}).taken(Run("the tests")) as held:
            assert held.env[MARK] not in ("", "old")
            assert not free(folder)

    def test_a_program_started_by_the_run_sees_the_mark(self, folder, tmp_path):
        with turn_in(folder).taken(Run("the tests")) as held:
            done = heavyrun.captured(f'echo "${MARK}"', tmp_path, dict(os.environ), held)
            assert done.stdout.strip() == held.env[MARK]


# -- the program that has the turn ---------------------------------------------


class TestTheProgram:
    def test_its_output_and_exit_code_come_back(self, folder, tmp_path):
        with turn_in(folder).taken(Run("the tests")) as held:
            done = heavyrun.captured("echo out; echo err >&2; exit 3", tmp_path, dict(os.environ),
                                     held)
        assert (done.stdout, done.stderr, done.returncode) == ("out\n", "err\n", 3)

    def test_a_killed_holder_ends_its_run_and_frees_the_turn(self, folder, tmp_path, started_here):
        """The acceptance: at once, and not while its tests still use every core."""
        tests = tmp_path / "tests.pid"
        holder = started_here(HOLDER, folder, "the killed one",
                              f"sh -c 'echo $$ > {tests}; exec sleep 600' & wait")
        pid = number_in(tests)
        holder.kill()
        holder.wait()
        with turn_in(folder).taken(Run("the next")):
            assert not alive(pid)

    def test_a_program_that_will_not_go_is_ended_all_the_same(self, folder, tmp_path, started_here):
        tests = tmp_path / "tests.pid"
        holder = started_here(
            HOLDER, folder, "stubborn",
            f"trap '' TERM; echo $$ > {tests}; {until(tmp_path / 'never')}")
        pid = number_in(tests)
        holder.kill()
        holder.wait()
        with turn_in(folder).taken(Run("the next")):
            assert not alive(pid)

    def test_a_daemon_left_behind_does_not_hold_the_turn(self, folder, tmp_path):
        """It has the run's output open, and is still in its group."""
        left, stop = tmp_path / "daemon.pid", tmp_path / "stop"
        with turn_in(folder).taken(Run("the build")) as held:
            done = heavyrun.captured(f"({until(stop)}) & echo $! > {left}; echo built", tmp_path,
                                     dict(os.environ), held)
        pid = number_in(left)
        try:
            assert done.stdout == "built\n" and done.returncode == 0
            assert free(folder)
            assert alive(pid)
            with turn_in(folder, patience=0).taken(Run("the next")):
                pass
        finally:
            stop.write_text("")
        soon(lambda: not alive(pid), "the daemon's end")

    def test_a_run_out_of_time_is_ended_whole(self, folder, tmp_path):
        inner = tmp_path / "inner.pid"
        with (
            turn_in(folder).taken(Run("the build")) as held,
            pytest.raises(subprocess.TimeoutExpired) as late,
        ):
            # A second is enough for the echo on any machine that runs at all;
            # the number is read back only once it is there.
            heavyrun.captured(f"echo began; sleep 600 & echo $! > {inner}; wait", tmp_path,
                              dict(os.environ), held, timeout=5)
        assert late.value.output in ("began\n", "")
        if inner.is_file() and inner.read_text().strip():
            pid = int(inner.read_text())
            soon(lambda: not alive(pid), "its end")
        assert free(folder)

    def test_an_interrupted_run_is_ended(self, folder, tmp_path):
        tests = tmp_path / "tests.pid"
        patch = pytest.MonkeyPatch()

        def interrupted(program, timeout=None):
            number_in(tests)
            patch.undo()
            raise KeyboardInterrupt

        patch.setattr(subprocess.Popen, "wait", interrupted)
        with (
            pytest.raises(KeyboardInterrupt),
            turn_in(folder).taken(Run("the tests")) as held,
        ):
            heavyrun.captured(f"echo $$ > {tests}; {until(tmp_path / 'never')}", tmp_path,
                              dict(os.environ), held)
        pid = number_in(tests)
        soon(lambda: not alive(pid), "its end")

    def test_without_a_shell_to_watch_it_runs_anyway(self, folder, tmp_path, monkeypatch):
        monkeypatch.setattr(heavyrun, "WATCHER_SHELL", str(tmp_path / "none"))
        with turn_in(folder).taken(Run("the tests")) as held:
            assert heavyrun.captured("exit 4", tmp_path, dict(os.environ), held).returncode == 4
        assert free(folder)

    @pytest.mark.parametrize("terminal", [False, True])
    def test_as_it_is_hands_the_exit_code_through(self, folder, tmp_path, terminal):
        with turn_in(folder).taken(Run("a command")) as held:
            code = heavyrun.as_it_is([sys.executable, "-c", "raise SystemExit(5)"], tmp_path, held,
                                     at_terminal=terminal)
        assert code == 5

    @pytest.mark.parametrize("terminal", [False, True])
    def test_an_interrupted_command_is_ended_too(self, folder, tmp_path, terminal):
        """At a terminal it has had the Ctrl-C itself, and is given time to go."""
        script, seen = tmp_path / "it.pid", []
        patch = pytest.MonkeyPatch()
        real = subprocess.Popen.wait

        def interrupted(program, timeout=None):
            seen.append(timeout)
            if len(seen) == 1:
                number_in(script)
                raise KeyboardInterrupt
            return real(program, timeout=0 if timeout else None)

        patch.setattr(subprocess.Popen, "wait", interrupted)
        try:
            with (
                pytest.raises(KeyboardInterrupt),
                turn_in(folder).taken(Run("a command")) as held,
            ):
                heavyrun.as_it_is(
                    ["sh", "-c", f"echo $$ > {script}; {until(tmp_path / 'never')}"], tmp_path,
                    held, at_terminal=terminal)
        finally:
            patch.undo()
        assert (heavyrun.GRACE_SECONDS in seen) is terminal
        pid = number_in(script)
        soon(lambda: not alive(pid), "its end")

    def test_as_it_is_for_what_a_signal_ended_and_what_is_not_there(self, folder, tmp_path):
        held = heavyturn.NOT_HELD
        ended = "import os, signal; os.kill(os.getpid(), signal.SIGTERM)"
        assert heavyrun.as_it_is([sys.executable, "-c", ended], tmp_path, held) == 128 + 15
        assert heavyrun.as_it_is([str(tmp_path / "none")], tmp_path, held) == 127
        plain = tmp_path / "plain"
        plain.write_text("")
        assert heavyrun.as_it_is([str(plain)], tmp_path, held) == 126


# -- the commands of the pipeline ------------------------------------------------


COMMANDS = {
    "test": "printf '==== 3 passed in 0.10s ====\\n'",
    "test_one": "printf '==== 1 passed in 0.10s ====\\n' # {selector}",
    "coverage": (
        "printf '==== 3 passed in 0.10s ====\\nName  Stmts  Miss  Cover\\n"
        "app.py  10  0  100%%\\n'"
    ),
    "build": "true",
    "lint": "true",
}


def a_project(tmp_path, monkeypatch, name="demo", commands=COMMANDS, **body) -> Path:
    root = tmp_path / name
    root.mkdir()
    git_project(root)
    text = yaml.safe_dump({"version": 1, "project": {"name": name, "ecosystems": ["python"]},
                           "commands": commands, **body})
    path = root / MANIFEST_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "the project")
    monkeypatch.chdir(root)
    return root


def a_pipeline(root: Path, turn=None, task="Numbers without doubles"):
    manifest = Manifest.locate(root)
    session = SessionDomain(manifest).start("numbers")
    domain = PipelineDomain(manifest, turn=turn)
    domain.start(session.id, task=task)
    return domain, session.id


RUNS = {
    "the tests": lambda domain, sid: domain.run_tests(sid),
    "the coverage run": lambda domain, sid: domain.run_coverage(sid),
    "the build": lambda domain, sid: domain.run_builds(sid),
}


class TestThePipeline:
    @pytest.mark.parametrize("what", RUNS)
    def test_each_heavy_run_has_the_turn_while_it_runs(self, tmp_path, monkeypatch, folder, what):
        root = a_project(tmp_path, monkeypatch)
        domain, sid = a_pipeline(root, turn_in(folder))
        seen = []
        real = heavyrun.captured

        def watched(*args, **kwargs):
            seen.append(heavyturn.state(folder).running.run)
            return real(*args, **kwargs)

        monkeypatch.setattr(heavyrun, "captured", watched)
        RUNS[what](domain, sid)
        assert [run.named for run in seen] == [f"{what} of Numbers without doubles"]
        assert seen[0].session == sid
        assert free(folder)

    @pytest.mark.parametrize("what", RUNS)
    def test_a_wait_that_ends_records_nothing(self, tmp_path, monkeypatch, folder, what):
        root = a_project(tmp_path, monkeypatch)
        domain, sid = a_pipeline(root, turn_in(folder, patience=0))
        before = domain.current(sid).to_dict()
        monkeypatch.setattr(heavyrun, "captured", lambda *a, **k: pytest.fail("it ran"))
        with turn_in(folder).taken(Run("the tests", of="another")), pytest.raises(TurnNotReached):
            RUNS[what](domain, sid)
        assert domain.current(sid).to_dict() == before

    def test_a_change_made_during_the_wait_is_part_of_what_was_tested(
            self, tmp_path, monkeypatch, folder):
        root = a_project(tmp_path, monkeypatch)
        waits = threading.Event()
        domain, sid = a_pipeline(root, turn_in(folder, say=lambda line: waits.set()))
        answer: list[dict] = []
        with turn_in(folder).taken(Run("the tests", of="another")):
            other = threading.Thread(target=lambda: answer.append(domain.run_tests(sid)))
            other.start()
            assert waits.wait(PATIENT)
            (root / "late.txt").write_text("late")
        other.join(PATIENT)
        tree = answer[0]["tree"]
        assert tree["before"] == tree["after"]

    def test_a_lint_takes_no_turn(self, tmp_path, monkeypatch, folder):
        root = a_project(tmp_path, monkeypatch)
        domain, sid = a_pipeline(root, turn_in(folder, patience=0))
        with turn_in(folder).taken(Run("the tests")):
            assert domain.run_lints(sid)[0]["exit_code"] == 0

    def test_a_build_of_documents_takes_none(self, tmp_path, monkeypatch, folder):
        root = a_project(tmp_path, monkeypatch, commands={"build": "true"},
                         project={"name": "pages", "ecosystems": ["sphinx"]})
        domain, sid = a_pipeline(root, turn_in(folder, patience=0))
        with turn_in(folder).taken(Run("the tests")):
            assert domain.run_builds(sid)[0]["passed"]

    def test_with_no_turn_handed_in_a_run_is_as_it_was(self, tmp_path, monkeypatch):
        root = a_project(tmp_path, monkeypatch)
        domain, sid = a_pipeline(root)
        monkeypatch.setattr(heavyrun, "captured", lambda *a, **k: pytest.fail("a turn was taken"))
        assert domain.run_tests(sid)["passed"]
        assert not heavy_turn_folder().exists()


class TestTheSweep:
    def test_the_turn_goes_back_between_its_suites(self, tmp_path, monkeypatch, folder):
        root = a_project(
            tmp_path, monkeypatch,
            targets={"app": {"build": "true", "integration": COMMANDS["test"]}},
            methodology={"gates": {"schedule": {"cadence_days": 1, "gates": ["test.all_pass"]}}},
        )
        words: list[str] = []
        real = heavyrun.captured

        def watched(command, *args, **kwargs):
            words.append(json.loads((folder / "turn").read_text())["mark"])
            assert heavyturn.state(folder).running.run.named == "the sweep of demo"
            return real(command, *args, **kwargs)

        monkeypatch.setattr(heavyrun, "captured", watched)
        manifest = Manifest.locate(root)
        from invariant.core.store import JsonStore

        SweepDomain(manifest, JsonStore(manifest.state_root), turn=turn_in(folder)).run(
            dry_run=True)
        assert len(words) >= 3 and len(set(words)) == len(words)
        assert free(folder)

    def test_its_wait_has_no_end(self, tmp_path, monkeypatch):
        from invariant.cli.main import Context

        a_project(tmp_path, monkeypatch)
        ctx = Context()
        assert ctx.sweeps.turn.patience is None
        assert ctx.pipelines.turn.patience == heavyturn.PATIENCE_SECONDS


# -- two projects, by the command line -----------------------------------------------


def invariant(started_here, *args, cwd, env):
    code = "import sys; from invariant.cli.main import main; sys.exit(main(sys.argv[1:]))"
    return started_here(code, *args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True)


FULL_RUNS = {"test": "true tests", "test_one": "true {selector}", "coverage": "true coverage"}
ON_A_CADENCE = {
    "enforcement": {"rules": {"sweep.no_full_run": "block"}},
    "methodology": {"gates": {"schedule": {"cadence_days": 1, "gates": ["test.all_pass"]}}},
}


class TestTheCommandLine:
    def test_two_projects_runs_never_overlap(self, tmp_path, monkeypatch, started_here):
        """The first is held open until the second waits for it."""
        home = {"INVARIANT_HOME": str(tmp_path / "home")}
        log, go = tmp_path / "log", tmp_path / "go"
        first = tmp_path / "first"
        first.mkdir()
        one = a_project(tmp_path, monkeypatch, "one", commands={
            **COMMANDS, "test": f"echo one begins >> {log}; {until(go)}; echo one ends >> {log}; "
            + COMMANDS["test"]})
        a_pipeline(one, task="The first task")
        two = a_project(tmp_path, monkeypatch, "two")
        first_run = invariant(started_here, "pipeline", "test", cwd=one, env=home)
        soon(lambda: log.is_file() and "one begins" in log.read_text(), "the first run")
        second = invariant(started_here, "pipeline", "run", "--", "sh", "-c",
                           f"echo two begins >> {log}; exit 7", cwd=two, env=home)
        folder = Path(home["INVARIANT_HOME"]) / "heavy-turn"
        soon(lambda: heavyturn.state(folder).waiting, "the wait of the second")
        assert "two" not in log.read_text()
        go.write_text("")
        _, said = second.communicate(timeout=PATIENT)
        out, _ = first_run.communicate(timeout=PATIENT)
        assert log.read_text().split("\n")[:3] == ["one begins", "one ends", "two begins"]
        assert second.returncode == 7 and "waits for the tests of The first task" in said
        assert first_run.returncode == 0 and "passed" in out

    def test_run_needs_no_managed_project_and_records_nothing(
            self, tmp_path, monkeypatch, capfd):
        plain = tmp_path / "plain"
        plain.mkdir()
        monkeypatch.chdir(plain)
        assert cli("pipeline", "run", "--", "sh", "-c", "echo said; exit 6") == 6
        assert capfd.readouterr().out == "said\n"
        assert list(plain.iterdir()) == []
        assert free(heavy_turn_folder())

    def test_the_words_behind_the_dashes_are_left_as_they_are(self, tmp_path, monkeypatch, capfd):
        monkeypatch.chdir(tmp_path)
        assert cli("pipeline", "run", "--", "printf", "%s,", "--id", "--", "a b", "&&") == 0
        assert capfd.readouterr().out == "--id,--,a b,&&,"

    def test_run_needs_no_pipeline_in_a_project(self, tmp_path, monkeypatch):
        a_project(tmp_path, monkeypatch)
        assert cli("pipeline", "run", "--", "true") == 0

    def test_run_with_no_command_is_refused(self, tmp_path, monkeypatch, capsys):
        monkeypatch.chdir(tmp_path)
        assert cli("pipeline", "run", "--") == 2
        assert "invariant pipeline run -- <command>" in capsys.readouterr().err

    def test_run_is_no_way_round_the_full_run_rule(self, tmp_path, monkeypatch, capfd):
        a_project(tmp_path, monkeypatch, commands=FULL_RUNS, **ON_A_CADENCE)
        assert cli("pipeline", "run", "--", "env", "A=1", "true", "tests") == 1
        assert "sweep.no_full_run" in capfd.readouterr().err
        assert cli("pipeline", "run", "--", "true", "tests", "tests/test_one.py") == 0

    @pytest.mark.parametrize("words", [
        ("sh", "-c", "true tests"),
        ("bash", "-c", "cd . && true tests"),
        ("env", "B=1", "sh", "-c", "true tests"),
        ("sh", "-c", "nohup env A=1 true tests"),
        ("sh", "-c", "true one; true tests"),
        ("sh", "-c", "echo $(true tests)"),
        ("sh", "-c", "sh -c 'true tests'"),
        ("env", "A=1", "true", "coverage"),
    ])
    def test_no_program_inside_it_is_a_way_round_either(
            self, tmp_path, monkeypatch, capfd, words):
        a_project(tmp_path, monkeypatch, commands=FULL_RUNS, **ON_A_CADENCE)
        assert cli("pipeline", "run", "--", *words) == 1
        assert "sweep.no_full_run" in capfd.readouterr().err

    @pytest.mark.parametrize("words", [
        ("sh", "-c", "true tests tests/test_one.py"),
        ("sh", "-c", "echo 'true tests'"),
        ("echo", "$(true tests)"),
        ("echo", "true tests; true tests"),
    ])
    def test_what_runs_no_whole_suite_goes_ahead(self, tmp_path, monkeypatch, capfd, words):
        a_project(tmp_path, monkeypatch, commands=FULL_RUNS, **ON_A_CADENCE)
        assert cli("pipeline", "run", "--", *words) == 0
        assert "sweep.no_full_run" not in capfd.readouterr().err

    def test_a_configured_command_with_env_in_front_is_known_behind_a_shell(
            self, tmp_path, monkeypatch, capfd):
        a_project(tmp_path, monkeypatch, commands={"test": "env CI=1 true tests"}, **ON_A_CADENCE)
        for words in (("env", "CI=1", "true", "tests"), ("sh", "-c", "env CI=1 true tests")):
            assert cli("pipeline", "run", "--", *words) == 1
        assert "sweep.no_full_run" in capfd.readouterr().err

    def test_one_override_lets_a_line_of_several_whole_runs_through(
            self, tmp_path, monkeypatch, capfd):
        root = a_project(tmp_path, monkeypatch, commands=FULL_RUNS, **ON_A_CADENCE)
        a_pipeline(root)
        assert cli("override", "sweep.no_full_run", "--reason", "once") == 0
        line = ("sh", "-c", "true tests; true tests")
        assert cli("pipeline", "run", "--", *line) == 0
        assert "passed deliberately" in capfd.readouterr().err
        assert cli("pipeline", "run", "--", *line) == 1

    def test_the_hook_reads_a_call_for_a_whole_run_as_before(self, tmp_path):
        """The rule's own reader is not widened: only ``pipeline run`` asks for more."""
        ctx = RuleContext(manifest=manifest_with(tmp_path), cwd=tmp_path)
        assert full_run_in(ctx, "A=1 uv run pytest -n logical") == "test"
        assert full_run_in(ctx, "sh -c 'uv run pytest -n logical'") is None
        assert full_run_in(ctx, "env A=1 uv run pytest -n logical") is None

    def test_not_run_is_an_exit_of_its_own(self, tmp_path, monkeypatch, capsys):
        a_project(tmp_path, monkeypatch)
        monkeypatch.setattr(heavyturn, "PATIENCE_SECONDS", 0)
        with turn_in(heavy_turn_folder()).taken(Run("the tests", of="another")):
            assert cli("pipeline", "run", "--", "true") == 75
        assert "run it again" in capsys.readouterr().err

    def test_session_status_says_what_this_session_waits_for(self, tmp_path, monkeypatch, capsys):
        root = a_project(tmp_path, monkeypatch)
        _, sid = a_pipeline(root)
        cli("session", "status")
        assert "heavy run" not in capsys.readouterr().out
        folder = heavy_turn_folder()
        with turn_in(folder).taken(Run("the tests", of="Another task")):
            cli("session", "status")
            assert "heavy run" not in capsys.readouterr().out
            with heavyturn.waits(folder, Run("the build", session=sid)):
                cli("session", "status")
                assert "heavy run  waits for the tests of Another task" in capsys.readouterr().out
        with turn_in(folder).taken(Run("the tests", session=sid)):
            cli("session", "status")
            assert "heavy run  has the turn: the tests" in capsys.readouterr().out

    def test_chain_status_says_who_has_the_turn_and_who_waits(self, tmp_path, monkeypatch, capsys):
        monkeypatch.chdir(tmp_path)
        cli("oracle", "chain", "status")
        assert "heavy runs" not in capsys.readouterr().out
        folder = heavy_turn_folder()
        with (
            turn_in(folder).taken(Run("the tests", of="Numbers")),
            heavyturn.waits(folder, Run("the build", of="Parts")),
        ):
            cli("oracle", "chain", "status")
            told = capsys.readouterr().out
            assert "heavy runs: the tests of Numbers, 0 seconds so far" in told
            assert "  waits: the build of Parts, 0 seconds so far" in told
            cli("oracle", "chain", "status", "--json")
            document = json.loads(capsys.readouterr().out)["heavy_runs"]
            assert document["running"]["of"] == "Numbers"
            assert [w["of"] for w in document["waiting"]] == ["Parts"]


def test_the_handler_takes_the_words_behind_the_dashes():
    class Args:
        words = ("--", "make", "--", "x")

    asked = []
    assert pipeline_plugin.run_command(Args, run=lambda words: asked.append(words) or 3,
                                       refuse=AssertionError) == 3
    assert asked == [["make", "--", "x"]]


# -- which calls start the project's own command ---------------------------------------


def own(test="uv run pytest -n logical", test_one="uv run pytest -n logical {selector}",
        coverage="uv run pytest -n logical --cov", build="make app", ecosystem="python"):
    return [OwnCommand("test", ecosystem, test, test_one),
            OwnCommand("coverage", ecosystem, coverage, None),
            OwnCommand("build", ecosystem, build, None)]


STARTS = [
    ("uv run pytest -n logical", "test"),
    ("uv run pytest -n logical tests/test_x.py", "test"),
    ("uv run pytest -n logical --cov", "coverage"),
    ("make app", "build"),
    ("make app -j8", "build"),
    # what stands in front
    ("PYTHONPATH=src uv run pytest -n logical", "test"),
    ("env -u INVARIANT_HANDOFF PYTHONPATH=src uv run pytest -n logical", "test"),
    ("nohup uv run pytest -n logical > out.txt 2>&1 &", "test"),
    ("timeout 600 uv run pytest -n logical", "test"),
    ("time nice -n 10 uv run pytest -n logical", "test"),
    ("/usr/bin/env uv run pytest -n logical", "test"),
    # one of several, and inside something
    ("cd app && uv run pytest -n logical", "test"),
    ("git status; make app | tail -5", "build"),
    ("(cd app; make app)", "build"),
    ("if true; then make app; fi", "build"),
    ("bash -c 'cd app && make app'", "build"),
    ("sh -lc \"env A=1 make app\"", "build"),
    ('eval "make app"', "build"),
    ("echo $(make app)", "build"),
    ("echo x\nmake app", "build"),
    # beside a run that has its turn
    ("invariant pipeline run -- true && make app", "build"),
]

FREE = [
    "",
    "uv run pytest tests/test_x.py",
    "uv run pytest -n 4 tests/test_x.py",
    "make docs",
    "invariant pipeline test --selector tests/test_x.py",
    "invariant pipeline run -- uv run pytest -n logical",
    "env A=1 invariant pipeline run -- env B=1 uv run pytest -n logical",
    "uv run invariant pipeline run -- make app",
    "python -m invariant pipeline run -- make app",
    "git commit -m 'uv run pytest -n logical is slow'",
    "git commit -F - <<'X'\nmake app\nX",
    "grep -rn 'uv run pytest -n logical' docs",
    "echo make app",
    "# make app",
    "uv run pytest -n logical --help",
    "make app --version",
    "echo 'unbalanced",
]


class TestWhatStartsAHeavyRun:
    @pytest.mark.parametrize(("command", "kind"), STARTS)
    def test_it_is_found(self, command, kind):
        assert started(command, own()).kind == kind

    @pytest.mark.parametrize("command", FREE)
    def test_it_is_left_alone(self, command):
        assert started(command, own()) is None

    def test_what_was_started_is_given_back_as_it_runs(self):
        found = started("env A=1 uv run pytest -n logical 'a b.py'", own())
        assert found.command == "uv run pytest -n logical 'a b.py'"
        assert found.ecosystem == "python"

    @pytest.mark.parametrize("unset", [None, "", "   "])
    def test_a_command_that_is_not_set_refuses_nothing(self, unset):
        nothing = [OwnCommand(kind, "python", unset, unset) for kind in ("test", "coverage", "build")]
        assert started("make app; pytest; true", nothing) is None
        assert started("make app", []) is None

    def test_a_command_with_no_parallel_option_is_heavy_with_any_file(self):
        plain = own(test="pytest", test_one="pytest {selector}")
        assert started("pytest tests/test_x.py", plain).kind == "test"

    def test_a_form_for_one_test_that_leaves_the_options_out_is_free(self):
        lighter = own(test_one="uv run pytest {selector}")
        assert started("uv run pytest tests/test_x.py", lighter) is None

    def test_the_selector_may_stand_in_the_middle(self):
        middle = own(test_one="uv run pytest {selector} -n logical")
        assert started("uv run pytest tests/a.py tests/b.py -n logical", middle).kind == "test"
        assert started("uv run pytest tests/a.py", middle) is None
        assert started("uv run pytest -n logical -q", middle).kind == "test"

    def test_a_different_program_for_one_test_counts(self):
        other = own(test="make test", test_one="pytest -n auto {selector}")
        assert started("pytest -n auto tests/a.py", other).kind == "test"
        assert started("pytest tests/a.py", other) is None

    def test_a_placeholder_stands_for_what_a_run_puts_there(self):
        placed = own(build="xcodebuild build -destination id={device} -scheme {scheme}")
        assert started("xcodebuild build -destination id=ABC -scheme App", placed).kind == "build"
        assert started("xcodebuild build -destination name=Phone -scheme App", placed) is None

    @pytest.mark.parametrize("configured", [
        "env CI=1 npm run build", "CI=1 npm run build", "cd web && npm run build"])
    def test_a_configured_command_is_read_as_the_call_is(self, configured):
        fronted = own(build=configured)
        assert started("npm run build", fronted).kind == "build"
        assert started("cd web && npm run build", fronted).kind == "build"
        assert started("cd web", fronted) is None

    def test_a_configured_command_of_several_is_started_by_all_of_them(self):
        several = own(build="mkdir -p out && cc -o out/app app.c")
        assert started("mkdir -p out && cc -o out/app app.c -O2", several).kind == "build"
        assert started("mkdir -p out", several) is None
        assert started("cc -o out/app app.c", several) is None

    def test_a_configured_command_that_cannot_be_read_refuses_nothing(self):
        assert started("make app", [OwnCommand("build", "python", "make 'app", None)]) is None

    def test_a_text_without_the_programs_name_is_not_read_as_shell(self, monkeypatch):
        commands = own()
        started("make app", commands)
        monkeypatch.setattr(shell, "program_lines",
                            lambda text: pytest.fail(f"read: {text}") if "ls" in text else iter(()))
        assert started("ls -la && cat x", commands) is None


# -- the rule and the hook ----------------------------------------------------------------


def manifest_with(root: Path, profile="standard", **body) -> Manifest:
    raw = {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
           "commands": {"test": "uv run pytest -n logical",
                        "test_one": "uv run pytest -n logical {selector}",
                        "coverage": "uv run pytest -n logical --cov", "build": "make app"},
           "enforcement": {"profile": profile}, **body}
    return Manifest.from_raw(raw, root=root, path=root / MANIFEST_RELPATH, env={})


def judged(manifest: Manifest, command, tool="Bash"):
    ctx = RuleContext(manifest=manifest, cwd=Path(manifest.root),
                      payload={"tool_name": tool, "tool_input": {"command": command}})
    return next(v for v in evaluate_event("pre-tool-use", ctx) if v.rule_id == RULE)


class TestTheRule:
    @pytest.mark.parametrize("profile", ["loose", "standard", "strict"])
    def test_it_blocks_in_every_profile_at_pre_tool_use(self, tmp_path, profile):
        assert manifest_with(tmp_path, profile).rule_level(RULE) is Level.BLOCK
        assert get_rule(RULE).events == ("pre-tool-use",)

    @pytest.mark.parametrize(("command", "way"), [
        ("env A=1 uv run pytest -n logical", "invariant pipeline test --selector <test>"),
        ("uv run pytest -n logical --cov", "invariant pipeline coverage --selector <test>"),
        ("make app", "invariant pipeline build"),
    ])
    def test_with_no_session_and_no_batch_it_refuses_and_names_two_ways(
            self, tmp_path, command, way):
        found = judged(manifest_with(tmp_path), command)
        assert found.blocks
        assert found.verdict.fixes[0].startswith(way)
        assert found.verdict.fixes[1].startswith("invariant pipeline run -- ")
        assert "every core" in found.render()

    def test_a_build_no_command_would_record_names_one_way(self, tmp_path):
        """An adapter's default arms no build, so ``pipeline build`` would run nothing."""
        node = manifest_with(tmp_path, project={"name": "d", "ecosystems": ["node"]}, commands={})
        found = judged(node, "npm run build")
        assert found.blocks
        (way,) = found.verdict.fixes
        assert way.startswith("invariant pipeline run -- npm run build")

    def test_the_commands_of_every_ecosystem_are_the_projects_own(self, tmp_path):
        both = manifest_with(tmp_path, project={"name": "d", "ecosystems": ["python", "node"]},
                             commands={"test": "pytest", "node": {"test": "npm run spec"}})
        assert judged(both, "npm run spec").blocks and judged(both, "pytest").blocks

    def test_documents_are_nobodys_heavy_run(self, tmp_path):
        pages = manifest_with(tmp_path, project={"name": "d", "ecosystems": ["sphinx"]},
                              commands={"build": "make html"})
        assert judged(pages, "make html").verdict.ok

    @pytest.mark.parametrize("command", [None, "", ["make", "app"]])
    def test_a_call_with_no_shell_text_is_not_judged(self, tmp_path, command):
        assert judged(manifest_with(tmp_path), command, tool="Edit").verdict.skipped

    def test_one_file_without_the_options_passes(self, tmp_path):
        found = judged(manifest_with(tmp_path), "uv run pytest tests/test_x.py")
        assert found.verdict.ok and not found.verdict.skipped


class TestTheHook:
    @pytest.fixture
    def hook(self, tmp_path, monkeypatch):
        from invariant.cli.main import Context
        from invariant.hosts.claude_code import ClaudeCodeHost

        for name in ("INVARIANT_SESSION_ID", "INVARIANT_HOST_SESSION_ID", "INVARIANT_DISABLE"):
            monkeypatch.delenv(name, raising=False)
        path = tmp_path / MANIFEST_RELPATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({
            "version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
            "commands": {"test": "sh -c 'exit 0' tests", "test_one": "sh -c 'exit 0' tests {selector}",
                         "build": "true build"}}), encoding="utf-8")
        monkeypatch.chdir(tmp_path)

        def fire(command: str) -> dict:
            payload = {"session_id": "host-046", "tool_name": "Bash",
                       "tool_input": {"command": command}}
            out = ClaudeCodeHost(tmp_path).handle(
                "pre-tool-use", json.dumps(payload),
                Context(cwd=tmp_path, host_session_id="host-046"))
            return out.get("hookSpecificOutput") or {}

        return fire

    def test_the_command_is_denied_and_the_way_named_runs(self, hook):
        answer = hook("env A=1 true build")
        assert answer["permissionDecision"] == "deny"
        assert RULE in answer["permissionDecisionReason"]
        assert "permissionDecision" not in hook("invariant pipeline run -- true build")
        assert cli("pipeline", "run", "--", "true", "build") == 0

    def test_a_call_that_starts_nothing_heavy_is_not_denied(self, hook):
        assert "permissionDecision" not in hook("echo 'true build'")


# -- the rule on kills reads as before -------------------------------------------------------


class TestTheMovedReader:
    def test_the_rule_on_kills_uses_the_readers_new_home(self):
        for gone in ("_program", "_scripts_of", "_WRAPPERS", "_SCRIPTS", "_Program"):
            assert not hasattr(kills, gone)

    @pytest.mark.parametrize("front", [
        "", "env A=1 ", "nohup ", "timeout -s KILL 5 ", "sudo -u me ", "nice -n 5 ",
        "stdbuf -o L ", "exec ", "setsid ", "caffeinate -t 5 "])
    def test_every_front_leads_to_the_same_answer(self, front):
        for command in REFUSED:
            if command.startswith(("pkill", "killall")):
                assert kills.machine_wide(front + command), front + command
        for command in ALLOWED:
            if command.startswith(("pkill", "killall", "kill ")):
                assert kills.machine_wide(front + command) is None, front + command

    def test_what_a_call_runs_is_read_script_by_script(self):
        lines = [[p.name for p in line] for line in shell.program_lines(
            "env A=1 make x && bash -c 'nohup go test' | tail; echo $(git log)")]
        assert lines == [["make", "bash", "tail", "echo"], ["go"], ["git"]]

    def test_a_text_nested_without_end_is_read_so_far_and_no_further(self):
        nested = "$(" * 40 + "make" + ")" * 40
        assert len(list(shell.program_lines(nested))) <= shell.MAX_DEPTH + 1


# -- what the agents are told ------------------------------------------------------------------


AGENTS = sorted(path.stem for path in (DATA_DIR / "agents").glob("*.md"))
#: What sends an agent to type a configured command.
SENDS = ("commands.build`", "commands.test`", "commands.test_one`", "commands.coverage`",
         "configured build command", "configured test command", "configured single-test",
         "configured coverage command", "Use the configured commands")


class TestTheAgents:
    def test_there_are_five(self):
        assert len(AGENTS) == 5

    @pytest.mark.parametrize("name", AGENTS)
    def test_no_template_orders_a_refused_command(self, name):
        source = parse((DATA_DIR / "agents" / f"{name}.md").read_text(encoding="utf-8"), name)
        text = " ".join(render_agent(source).split())
        assert [words for words in SENDS if words in text] == []

    @pytest.mark.parametrize("name", ["bug-reproducer", "compliance-reviewer", "feature-architect"])
    def test_those_that_run_things_name_both_ways(self, name):
        text = (DATA_DIR / "agents" / f"{name}.md").read_text(encoding="utf-8")
        assert "invariant pipeline run -- " in text
        assert "invariant pipeline test " in text and "invariant pipeline build" in text
        assert "not run, another heavy run is going" in " ".join(text.split())

    def test_no_example_line_in_a_template_is_refused(self, tmp_path):
        """Every shell line a template shows, against commands of every ecosystem."""
        import re

        from invariant.adapters import available, get_adapter

        commands = [
            OwnCommand(kind, eco, get_adapter(eco).manifest_defaults.get("commands", {}).get(kind),
                       None)
            for eco in available() for kind in ("test", "coverage", "build")]
        for name in AGENTS:
            text = (DATA_DIR / "agents" / f"{name}.md").read_text(encoding="utf-8")
            for block in re.findall(r"```bash\n(.*?)```", text, re.DOTALL):
                assert started(block, commands) is None, (name, block)


def test_both_turns_keep_the_one_operation_the_domains_ask_for(folder):
    for turn in (turn_in(folder), NoTurn()):
        assert isinstance(turn, Turn)
        with turn.taken(Run("the tests")) as held:
            assert isinstance(held, heavyturn.Holding)


def test_the_domain_starts_nothing_past_the_one_runner():
    """A run with a turn goes through ``domains/heavyrun`` and no other way."""
    held = heavyturn.Holding({MARK: "x"}, 0)
    bound = held.running(pipeline_domain.run_command)
    assert bound.keywords == {"held": held}
