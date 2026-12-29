"""The oracle's read-only scan (IDEA_012 increment 3).

Three synthetic projects in real git repositories, five live sessions between
them — one with a host waiting on a permission prompt, one parked, one
stranded, one whose host died without a SessionEnd, one reviewed — plus orphan
hosts, a leaked worktree, a reused pid and an ended session. The scan must see
all of it, must write nothing under any state root, and must finish well
inside the dashboard's five-second budget.

Host facts come through a fake probe, the seam the CLI fills with Claude Code's
transcripts and process names, so nothing here reads ``~/.claude`` or asks
``ps`` about a real ``claude``.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import kept, onelook
from invariant.core.errors import StateError
from invariant.core.fsm import Machine
from invariant.core.kept import KeptStores
from invariant.core.machines import load_session_machine
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.store import JsonStore
from invariant.domains.pipeline import Pipeline
from invariant.domains.session import Session
from invariant.hosts import claude_code_launch as launch
from invariant.hosts import claude_code_telemetry as telemetry
from invariant.hosts.claude_code_telemetry import ClaudeCodeTranscripts
from invariant.oracle import scan as scan_module
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectEntry, ProjectIndex
from invariant.oracle.scan import (
    ROW_ERROR,
    ROW_HOST,
    ROW_SESSION,
    ROW_WORKTREE,
    STAGE_EARLY,
    STAGE_ENDED,
    STAGE_LANDED,
    STAGE_REVIEWED,
    STAGE_WORKING,
    ScanCache,
    conversation_row,
    pid_exists,
    scan_all,
    scan_project,
    session_stages,
)

NOW = time.time()
HOUR = 3600.0
THE_HOST_PID = os.getpid()
NOT_A_HOST_PID = os.getppid()


def iso(epoch: float) -> str:
    """An attention-record timestamp for ``epoch``, as the hooks write one."""
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", ""])
    proc.wait()
    return proc.pid


DEAD_PID = dead_pid()


# -- fixtures ------------------------------------------------------------


def git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


def make_project(base: Path, name: str) -> Manifest:
    root = base / name
    root.mkdir()
    git(root, "init", "-q", "-b", "master")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    path = root / MANIFEST_RELPATH
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump({"version": 1, "project": {"name": name}}), "utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    manifest = Manifest.locate(root.resolve())
    ProjectIndex(oracle_home()).register(manifest, via="manual")
    return manifest


def add_worktree(manifest: Manifest, name: str) -> Path:
    path = manifest.root.parent / f"{manifest.root.name}-{name}"
    git(manifest.root, "worktree", "add", "-q", "-b", f"session/{name}", str(path))
    return path.resolve()


def store_of(manifest: Manifest) -> JsonStore:
    return JsonStore(manifest.state_root)


def put_session(manifest: Manifest, **fields) -> Session:
    session = Session(**fields)
    store_of(manifest).write(f"sessions/{session.id}.json", session.to_dict())
    return session


def put_pipeline(manifest: Manifest, session_id: str, **fields) -> None:
    pipeline = Pipeline(session_id=session_id, **fields)
    store_of(manifest).write(
        f"pipelines/{session_id}.json", {"current": pipeline.to_dict(), "completed": []}
    )


def put_attention(manifest: Manifest, host_id: str, mtime: float | None = None, **fields):
    record = {"host_session_id": host_id, "ended": False, **fields}
    store = store_of(manifest)
    store.write(f"attention/{host_id}.json", record)
    if mtime is not None:
        path = store.root / "attention" / f"{host_id}.json"
        os.utime(path, (mtime, mtime))


class FakeTranscripts:
    def __init__(self, activity: dict[str, float]) -> None:
        self._activity = activity

    def activity(self) -> dict[str, float]:
        return dict(self._activity)


class FakeProbe:
    """Transcripts per project root, and the one pid that is a host."""

    def __init__(self, transcripts: dict[str, dict[str, float]] | None = None) -> None:
        self.by_root = transcripts or {}
        self.built: list[Path] = []
        self.asked: list[int] = []

    def transcripts(self, root: Path) -> FakeTranscripts:
        self.built.append(root)
        return FakeTranscripts(self.by_root.get(Path(root).name, {}))

    def is_host_process(self, pid: int) -> bool:
        self.asked.append(pid)
        return pid == THE_HOST_PID


@pytest.fixture
def machine_world(tmp_path):
    """Three projects, five live sessions, and everything around them."""
    base = tmp_path / "w"
    base.mkdir()
    alpha = make_project(base, "alpha")
    beta = make_project(base, "beta")
    gamma = make_project(base, "gamma")

    # alpha: a live session waiting on a permission prompt, and a parked one.
    live_wt = add_worktree(alpha, "live")
    put_session(alpha, id="a-live", name="live-a-live", state="working",
                worktree=str(live_wt), branch="session/live", origin=str(alpha.root),
                host_session_id="h-live", hosts=["h-older"], heartbeat=NOW - 600,
                plan=[{"n": 1, "title": "x", "done": False, "done_at": None}])
    put_attention(alpha, "h-live", pid=THE_HOST_PID, turn="running",
                  waiting={"kind": "permission", "message": "Allow Bash?",
                           "since": iso(NOW - 600)})
    put_pipeline(alpha, "a-live", methodology="tdd", state="green", evidence={
        "test_runs": [{"phase": "red", "passed": False, "failed": 1},
                      {"phase": "green", "passed": False, "failed": 2,
                       "read_as_red": False}]})
    parked_wt = add_worktree(alpha, "parked")
    put_session(alpha, id="a-parked", name="parked-a-parked", state="isolated",
                worktree=str(parked_wt), branch="session/parked", origin=str(alpha.root),
                host_session_id="h-parked-old", host_ended=True, heartbeat=NOW - 5 * HOUR)

    # beta: a stranded session, one whose host died, an orphan host, a leaked
    # worktree, and a host whose pid now belongs to something else.
    put_session(beta, id="b-strand", name="strand-b-strand", state="working",
                worktree=str(base / "gone"), branch="session/gone",
                origin=str(beta.root), host_ended=True)
    dead_wt = add_worktree(beta, "dead")
    put_session(beta, id="b-dead", name="dead-b-dead", state="working",
                worktree=str(dead_wt), branch="session/dead", origin=str(beta.root),
                host_session_id="h-dead", heartbeat=NOW - HOUR)
    put_attention(beta, "h-dead", pid=DEAD_PID, turn="running")
    put_attention(beta, "h-orphan", pid=THE_HOST_PID, turn="ended")
    put_attention(beta, "h-reused", pid=NOT_A_HOST_PID, turn="running")
    leaked = add_worktree(beta, "leaked")

    # gamma: a reviewed session, a torn-down one whose host lives on, and two
    # transcripts nobody claims — one recent, one a day and more old.
    put_session(gamma, id="g-rev", name="rev-g-rev", state="reviewed",
                origin=str(gamma.root), plan_touched=NOW - 120)
    put_pipeline(gamma, "g-rev", methodology="tdd", state="committed")
    put_session(gamma, id="g-done", name="done-g-done", state="torn_down",
                host_session_id="h-after")
    put_attention(gamma, "h-after", pid=THE_HOST_PID, turn="ended")
    put_attention(gamma, "h-stale", mtime=NOW - 3 * 24 * HOUR, turn="ended")

    probe = FakeProbe({
        "alpha": {"h-live": NOW - 30},
        "gamma": {"h-recent": NOW - HOUR, "h-old": NOW - 2 * 24 * HOUR},
    })
    return {
        "alpha": alpha, "beta": beta, "gamma": gamma, "probe": probe,
        "leaked": leaked, "index": ProjectIndex(oracle_home()), "base": base,
    }


def snapshot_by_name(snapshots) -> dict:
    return {s.project.name: s for s in snapshots}


def rows_of(snapshot, kind: str) -> dict:
    return {
        (r.session_id or r.path or (r.hosts[0].host_session_id if r.hosts else "")): r
        for r in snapshot.rows
        if r.kind == kind
    }


def tree_fingerprint(*roots: Path) -> str:
    """Every file under ``roots``: its path, size and mtime, hashed."""
    digest = hashlib.sha256()
    for root in roots:
        for path in sorted(Path(root).rglob("*")):
            stat = path.stat()
            digest.update(f"{path}|{path.is_dir()}|{stat.st_size}|{stat.st_mtime_ns}\n".encode())
    return digest.hexdigest()


# -- the whole machine -----------------------------------------------------


class TestTheMachine:
    def scan(self, world):
        cache = ScanCache(probe=world["probe"])
        return snapshot_by_name(scan_all(world["index"], clock=lambda: NOW, cache=cache))

    def test_every_project_and_every_live_session_is_listed(self, machine_world):
        found = self.scan(machine_world)
        assert sorted(found) == ["alpha", "beta", "gamma"]
        sessions = {
            sid for snap in found.values() for sid in rows_of(snap, ROW_SESSION)
        }
        assert sessions == {"a-live", "a-parked", "b-strand", "b-dead", "g-rev"}

    def test_a_waiting_session_carries_its_hosts_current_first(self, machine_world):
        row = rows_of(self.scan(machine_world)["alpha"], ROW_SESSION)["a-live"]
        assert [h.host_session_id for h in row.hosts] == ["h-live", "h-older"]
        current, older = row.hosts
        assert current.current and not older.current
        assert current.alive is True
        assert current.pid == THE_HOST_PID
        assert current.attention["waiting"]["kind"] == "permission"
        assert current.transcript_written == NOW - 30
        assert older.attention is None and older.alive is None
        assert row.stage == STAGE_WORKING
        assert row.plan_total == 1 and row.plan_complete is False
        assert row.pipeline.state == "green"
        assert row.pipeline.test_runs == 2
        assert row.pipeline.last_test["failed"] == 2
        assert row.pipeline.red_phase == "red"
        assert row.pipeline.landed is False
        assert row.pipeline.transitions == 0
        record = Path(machine_world["alpha"].state_root) / "pipelines" / "a-live.json"
        assert row.pipeline.written_ns == record.stat().st_mtime_ns

    def test_last_activity_is_the_latest_sign_of_life(self, machine_world):
        row = rows_of(self.scan(machine_world)["alpha"], ROW_SESSION)["a-live"]
        current = row.hosts[0]
        assert row.last_activity == max(
            current.attention_written, current.transcript_written, NOW - 600
        )

    def test_a_parked_session(self, machine_world):
        row = rows_of(self.scan(machine_world)["alpha"], ROW_SESSION)["a-parked"]
        assert row.host_ended is True
        assert row.stranded is False
        assert row.stage == STAGE_EARLY
        assert row.last_activity == NOW - 5 * HOUR

    def test_a_stranded_session(self, machine_world):
        row = rows_of(self.scan(machine_world)["beta"], ROW_SESSION)["b-strand"]
        assert row.stranded is True
        assert row.hosts == []
        assert row.last_activity is None

    def test_a_dead_pid_is_a_gone_host(self, machine_world):
        row = rows_of(self.scan(machine_world)["beta"], ROW_SESSION)["b-dead"]
        assert row.hosts[0].pid == DEAD_PID
        assert row.hosts[0].alive is False

    def test_orphan_hosts(self, machine_world):
        beta = rows_of(self.scan(machine_world)["beta"], ROW_HOST)
        assert set(beta) == {"h-orphan", "h-reused"}
        assert beta["h-orphan"].hosts[0].alive is True
        assert beta["h-reused"].hosts[0].alive is False, "a reused pid is not the host"
        assert beta["h-orphan"].adoptable == []

    def test_a_host_outliving_its_session_and_a_recent_transcript(self, machine_world):
        gamma = rows_of(self.scan(machine_world)["gamma"], ROW_HOST)
        assert set(gamma) == {"h-after", "h-recent"}
        assert gamma["h-after"].previous_session == "g-done"
        assert gamma["h-recent"].hosts[0].transcript_written == NOW - HOUR
        assert gamma["h-recent"].hosts[0].attention is None
        assert gamma["h-recent"].last_activity == NOW - HOUR
        assert gamma["h-recent"].adoptable == ["g-rev"]

    def test_a_reviewed_session_with_a_landed_pipeline(self, machine_world):
        row = rows_of(self.scan(machine_world)["gamma"], ROW_SESSION)["g-rev"]
        assert row.stage == STAGE_REVIEWED
        assert row.pipeline.terminal is True
        assert row.pipeline.landed is True
        assert row.last_activity == NOW - 120

    def test_ended_sessions_are_not_rows(self, machine_world):
        gamma = self.scan(machine_world)["gamma"]
        assert "g-done" not in rows_of(gamma, ROW_SESSION)

    def test_a_leaked_worktree(self, machine_world):
        beta = self.scan(machine_world)["beta"]
        assert set(rows_of(beta, ROW_WORKTREE)) == {str(machine_world["leaked"])}
        alpha = self.scan(machine_world)["alpha"]
        assert rows_of(alpha, ROW_WORKTREE) == {}

    def test_the_scan_writes_nothing_anywhere(self, machine_world):
        roots = [
            machine_world[name].state_root for name in ("alpha", "beta", "gamma")
        ]
        home = oracle_home()
        before = tree_fingerprint(*roots, home)
        listing = sorted(str(p) for root in roots for p in root.rglob("*"))
        self.scan(machine_world)
        self.scan(machine_world)
        assert tree_fingerprint(*roots, home) == before
        assert sorted(str(p) for root in roots for p in root.rglob("*")) == listing

    def test_three_projects_and_five_sessions_inside_the_budget(self, machine_world):
        cache = ScanCache(probe=machine_world["probe"])
        started = time.perf_counter()
        snapshots = scan_all(machine_world["index"], clock=lambda: NOW, cache=cache)
        cold = time.perf_counter() - started
        started = time.perf_counter()
        scan_all(machine_world["index"], clock=lambda: NOW, cache=cache)
        warm = time.perf_counter() - started
        print(f"\noracle scan: cold {cold:.3f}s, warm {warm:.3f}s")
        assert len(snapshots) == 3
        assert cold < 5.0
        assert warm < 5.0
        assert all(s.elapsed >= 0 for s in snapshots)

    def test_select_narrows_to_one_project(self, machine_world):
        cache = ScanCache(probe=machine_world["probe"])
        only = scan_all(machine_world["index"], clock=lambda: NOW, cache=cache,
                        select="beta")
        assert [s.project.name for s in only] == ["beta"]

    def test_a_snapshot_serialises(self, machine_world):
        alpha = self.scan(machine_world)["alpha"]
        body = json.loads(json.dumps(alpha.to_dict()))
        assert body["project"]["name"] == "alpha"
        assert body["scanned_at"] == NOW
        assert {r["kind"] for r in body["rows"]} == {ROW_SESSION}


class TestTheRowOfAConversation:
    """ADR-045 I26D: the key it has before its agent begins a task finds it afterwards too."""

    KEY = "/k|host:h1"

    def document(self, *rows, key="/k"):
        return {"projects": [{"project": {"key": key}, "rows": list(rows)}]}

    def row(self, *hosts, kind=ROW_SESSION, session="s1", project="/k", **more):
        return {"kind": kind, "project": project, "hosts": list(hosts), "path": None,
                "session_id": session if kind == ROW_SESSION else None, **more}

    def host(self, called="h1", current=True, alive=True):
        return {"host_session_id": called, "current": current, "alive": alive}

    def test_before_it_has_a_task_and_after(self):
        alone = self.row(self.host(), kind=ROW_HOST)
        assert conversation_row(self.document(alone), self.KEY) is alone
        task = self.row(self.host(), self.host("h0", current=False, alive=False))
        assert conversation_row(self.document(self.row(self.host("h2"), session="s2"), task),
                                self.KEY) is task
        assert conversation_row(self.document(task), "/k|s1") is task

    def test_its_own_row_comes_first(self):
        alone, task = self.row(self.host(), kind=ROW_HOST), self.row(self.host())
        assert conversation_row(self.document(task, alone), self.KEY) is alone

    @pytest.mark.parametrize("hosts", [
        [("h1", True, False)], [("h1", True, None)], [("h2", True, True)], [],
        [("h2", True, True), ("h1", False, True)]],
        ids=["closed", "nobody can tell", "another", "none", "an earlier one"])
    def test_no_other_conversation_of_the_task(self, hosts):
        task = self.row(*(self.host(*one) for one in hosts))
        assert conversation_row(self.document(task), self.KEY) is None

    def test_not_another_projects(self):
        task = self.row(self.host(), project="/other")
        assert conversation_row(self.document(task, key="/other"), self.KEY) is None

    def test_neither_a_folder_nor_what_cannot_be_read(self):
        rows = [self.row(self.host(), kind=kind) for kind in (ROW_WORKTREE, ROW_ERROR)]
        assert conversation_row(self.document(*rows), self.KEY) is None

    def test_one_of_two_nobody_can_tell_apart_is_none(self):
        twice = [self.row(self.host(), session=one) for one in ("s1", "s2")]
        assert conversation_row(self.document(*twice), self.KEY) is None
        assert conversation_row(self.document(twice[0], twice[0]), "/k|s1") is None

    def test_an_empty_read(self):
        assert conversation_row({}, self.KEY) is None


# -- failure isolation ---------------------------------------------------------


class TestBrokenProjects:
    def test_a_broken_manifest_is_one_error_row_and_hides_nothing(self, machine_world):
        manifest_path = machine_world["beta"].root / MANIFEST_RELPATH
        manifest_path.write_text("version: [unclosed\n", encoding="utf-8")
        found = snapshot_by_name(
            scan_all(machine_world["index"], clock=lambda: NOW,
                     cache=ScanCache(probe=machine_world["probe"]))
        )
        [error] = found["beta"].rows
        assert error.kind == ROW_ERROR
        assert "YAML" in error.error
        assert "a-live" in rows_of(found["alpha"], ROW_SESSION)

    def test_a_missing_root_is_an_error_row(self, tmp_path):
        entry = ProjectEntry(key=str(tmp_path / "state"), root=str(tmp_path / "nowhere"),
                             name="ghost", via="manual")
        [row] = scan_project(entry, clock=lambda: NOW).rows
        assert row.kind == ROW_ERROR
        assert row.project_name == "ghost"

    def test_one_corrupt_session_record_is_its_own_error_row(self, machine_world):
        alpha = machine_world["alpha"]
        (alpha.state_root / "sessions" / "a-bad.json").write_text("{nope", "utf-8")
        snapshot = scan_project(
            ProjectIndex(oracle_home()).get(str(alpha.state_root)),
            clock=lambda: NOW, cache=ScanCache(probe=machine_world["probe"]),
        )
        errors = rows_of(snapshot, ROW_ERROR)
        assert set(errors) == {"a-bad"}
        assert "a-live" in rows_of(snapshot, ROW_SESSION)

    def test_a_corrupt_attention_record_does_not_hide_its_session(self, machine_world):
        alpha = machine_world["alpha"]
        (alpha.state_root / "attention" / "h-live.json").write_text("{", "utf-8")
        snapshot = scan_project(
            ProjectIndex(oracle_home()).get(str(alpha.state_root)),
            clock=lambda: NOW, cache=ScanCache(probe=machine_world["probe"]),
        )
        row = rows_of(snapshot, ROW_SESSION)["a-live"]
        assert row.hosts[0].attention is None
        assert row.hosts[0].alive is None

    def test_a_broken_pipeline_record_leaves_the_session_without_one(self, machine_world):
        alpha = machine_world["alpha"]
        put_pipeline(alpha, "a-parked", methodology="no-such-machine", state="x")
        snapshot = scan_project(
            ProjectIndex(oracle_home()).get(str(alpha.state_root)),
            clock=lambda: NOW, cache=ScanCache(probe=machine_world["probe"]),
        )
        row = rows_of(snapshot, ROW_SESSION)["a-parked"]
        assert row.pipeline.methodology == "no-such-machine"
        assert row.pipeline.terminal is False


# -- the stages, from the machine's structure -----------------------------------


class TestPipelineFacts:
    def test_transitions_count_the_history(self, tmp_path):
        alpha = make_project(tmp_path, "alpha")
        put_session(alpha, id="s", name="n-s", state="working", origin=str(alpha.root))
        put_pipeline(alpha, "s", methodology="tdd", state="red",
                     history=[{"from": "designing", "to": "red"}])
        [snapshot] = scan_all(ProjectIndex(oracle_home()), cache=ScanCache())
        [row] = [r for r in snapshot.rows if r.session_id == "s"]
        assert row.pipeline.transitions == 1

    def test_an_unreadable_write_time_is_none(self):
        assert scan_module._mtime_ns(Path("/no/such/pipeline.json")) is None


class TestStages:
    def test_the_shipped_session_machine(self):
        stages = session_stages(load_session_machine())
        assert stages == {
            "registered": STAGE_EARLY,
            "isolated": STAGE_EARLY,
            "working": STAGE_WORKING,
            "reviewed": STAGE_REVIEWED,
            "merged": STAGE_LANDED,
            "pushed": STAGE_LANDED,
            "torn_down": STAGE_ENDED,
            "abandoned": STAGE_ENDED,
        }

    def test_a_project_machine_with_its_own_names(self):
        machine = Machine.from_dict({
            "id": "session", "kind": "session", "initial": "new",
            "terminal": ["gone", "dropped"],
            "states": {
                "new": {"next": ["doing", "dropped"]},
                "doing": {"next": ["checked", "dropped"]},
                "checked": {"next": ["landed", "doing"],
                            "entry_gates": ["pipeline.complete"]},
                "landed": {"next": ["gone"], "entry_gates": ["session.ff_merge_target"]},
                "gone": {},
                "dropped": {"roles": ["abandon"]},
            },
        })
        assert session_stages(machine) == {
            "new": STAGE_EARLY, "doing": STAGE_WORKING, "checked": STAGE_REVIEWED,
            "landed": STAGE_LANDED, "gone": STAGE_ENDED, "dropped": STAGE_ENDED,
        }

    def test_a_machine_that_never_merges_is_all_early(self):
        machine = Machine.from_dict({
            "id": "session", "kind": "session", "initial": "a", "terminal": ["b"],
            "states": {"a": {"next": ["b"]}, "b": {}},
        })
        assert session_stages(machine) == {"a": STAGE_EARLY, "b": STAGE_ENDED}


# -- the cache -----------------------------------------------------------------


class TestCache:
    def test_git_is_asked_with_each_scan_and_nothing_twice_in_one(self, machine_world, monkeypatch):
        """Nothing in a scan is older than its beginning (DEC_ADR_050_D7)."""
        ran, run = [], scan_module.git._run_beside
        monkeypatch.setattr(scan_module.git, "_run_beside",
                            lambda args, cwd: ran.append((tuple(args), str(cwd))) or run(args, cwd))
        cache = ScanCache(probe=machine_world["probe"])
        for _ in range(3):
            ran.clear()
            scan_all(machine_world["index"], clock=lambda: NOW, cache=cache)
            assert len(ran) == len(set(ran))
            assert [args[0] for args, _ in ran].count("worktree") == 3

    def test_what_changed_between_two_scans_is_in_the_second(self, machine_world):
        index, probe = machine_world["index"], machine_world["probe"]
        cache = ScanCache(probe=probe, windows=SimpleNamespace(attachable=lambda: dict(windows)))
        windows = {}
        first = scan_all(index, clock=lambda: NOW, cache=cache)
        gamma = Path(next(e.root for e in index.list() if e.name == "gamma"))
        new = add_worktree(Manifest.locate(gamma), "new")
        manifest = gamma / MANIFEST_RELPATH
        manifest.write_text(yaml.safe_dump({**yaml.safe_load(manifest.read_text()),
                                            "oracle": {"chain": {"stall_after": 7}}}))
        second = scan_all(index, clock=lambda: NOW, cache=cache)

        def of(snapshots):
            return next(s.rows for s in snapshots if s.project.name == "gamma")

        assert str(new) not in {row.path for row in of(first)}
        assert str(new) in {row.path for row in of(second)}
        assert {row.stall_after for row in of(second) if row.kind == ROW_SESSION} == {7.0}

    def test_an_unchanged_record_is_not_opened_again(self, machine_world, monkeypatch):
        opened, load = [], json.load
        monkeypatch.setattr(json, "load", lambda handle: opened.append(handle.name) or load(handle))
        cache = ScanCache(probe=machine_world["probe"], records=KeptStores(clock=lambda: time.time() + 60))
        first = [s.to_dict()["rows"] for s in scan_all(machine_world["index"], clock=lambda: NOW, cache=cache)]
        once = [one for one in opened if "/sessions/" in one]
        opened.clear()
        again = [s.to_dict()["rows"] for s in scan_all(machine_world["index"], clock=lambda: NOW, cache=cache)]
        assert once and not [one for one in opened if "/state/" in one]
        assert again == first

    def test_a_transcript_source_that_looks_again_stays(self, machine_world):
        class Lasting:
            def __init__(self):
                self.looks = 0

            def activity(self):
                return {}

            def look_again(self):
                self.looks += 1

        built = []
        probe = SimpleNamespace(is_host_process=lambda pid: False,
                                transcripts=lambda root: built.append(Lasting()) or built[-1])
        cache = ScanCache(probe=probe)
        for _ in range(3):
            scan_all(machine_world["index"], clock=lambda: NOW, cache=cache)
        assert [one.looks for one in built] == [2, 2, 2]

    def test_one_asking_for_every_program_of_a_scan(self):
        facts = SimpleNamespace(is_host=True, start="2026-01-01T00:00:00", tty="ttys001", started=1.0)
        asked, one_by_one = [], []
        probe = SimpleNamespace(
            host_processes=lambda: [SimpleNamespace(session_id=f"h{n}", pid=n, start=facts.start, name=None,
                                                    cwd=None, started=None, status=None) for n in (11, 12)],
            facts_of_all=lambda pids: asked.append(sorted(pids)) or {pid: facts for pid in pids if pid != 13},
            process_facts=lambda pid: one_by_one.append(pid),
            is_host_process=lambda pid: one_by_one.append(pid))
        cache = ScanCache(probe=probe, pid_alive=lambda pid: True)
        with onelook.look():
            cache.look([])
            assert cache.process_alive(11, facts.start) == (True, "ttys001")
            assert cache.host_alive(12) is True and cache.facts(13) is None
        with onelook.look():
            cache.look([])                              # and those the last scan asked about
            assert cache.host_alive(11) is True
        assert asked == [[11, 12], [11, 12, 13]] and one_by_one == [13]

    def test_what_a_program_was_started_with_is_asked_once_while_it_runs(self):
        now = {"start": "a"}
        given = []
        probe = SimpleNamespace(
            process_facts=lambda pid: SimpleNamespace(is_host=True, start=now["start"], tty=None, started=1.0),
            inherited_markers=lambda pid: given.append(pid) or ("COLORTERM",))
        cache = ScanCache(probe=probe, pid_alive=lambda pid: True)
        for _ in range(3):
            cache.look([])
            assert cache.inherited(7) == ["COLORTERM"]
        assert given == [7]
        now["start"] = "b"                              # the number went to another program
        cache.look([])
        cache.inherited(7)
        assert given == [7, 7]

    def test_a_project_that_is_gone_is_let_go_of(self, machine_world):
        cache = ScanCache(probe=machine_world["probe"])
        scan_all(machine_world["index"], cache=cache)
        assert len(cache.records) == 3
        for _ in range(3):
            scan_all(machine_world["index"], cache=cache, select="alpha")
        assert len(cache.records) == 1 and len(cache._sources) == 1

    def test_the_process_name_is_asked_once_per_pid(self):
        probe = FakeProbe()
        cache = ScanCache(probe=probe, pid_alive=lambda pid: True)
        with onelook.look():
            assert cache.host_alive(THE_HOST_PID) is True
            assert cache.host_alive(THE_HOST_PID) is True
        assert probe.asked == [THE_HOST_PID]
        assert cache.host_alive(THE_HOST_PID) is True       # no scan is under way: as it is now
        assert probe.asked == [THE_HOST_PID] * 2

    def test_a_dead_pid_is_not_asked_its_name_and_not_remembered(self):
        probe = FakeProbe()
        alive = {"now": False}
        cache = ScanCache(probe=probe, pid_alive=lambda pid: alive["now"])
        assert cache.host_alive(THE_HOST_PID) is False
        assert probe.asked == []
        alive["now"] = True
        assert cache.host_alive(THE_HOST_PID) is True

    def test_no_pid_is_unknown(self):
        assert ScanCache().host_alive(None) is None

    def test_without_a_probe_a_live_pid_counts_and_there_are_no_transcripts(self):
        cache = ScanCache()
        assert cache.host_alive(os.getpid()) is True
        assert cache.transcript_activity(Path("/")) == {}

    def test_a_probe_that_raises_costs_only_its_answer(self):
        class Broken:
            def transcripts(self, root):
                raise OSError("no")

            def is_host_process(self, pid):
                raise OSError("no")

        cache = ScanCache(probe=Broken(), pid_alive=lambda pid: True)
        assert cache.transcript_activity(Path("/")) == {}
        assert cache.host_alive(7) is None


class TestPidExists:
    def test_this_process_exists(self):
        assert pid_exists(os.getpid()) is True

    def test_a_reaped_child_does_not(self):
        assert pid_exists(DEAD_PID) is False

    @pytest.mark.parametrize("pid", [None, 0, -1, "12"])
    def test_nothing_that_is_not_a_positive_pid_exists(self, pid):
        assert pid_exists(pid) is False

    def test_a_process_we_may_not_signal_exists(self, monkeypatch):
        def denied(pid, sig):
            raise PermissionError

        monkeypatch.setattr(scan_module.os, "kill", denied)
        assert pid_exists(1) is True

    def test_any_other_error_reads_as_absent(self, monkeypatch):
        def broken(pid, sig):
            raise OSError("odd")

        monkeypatch.setattr(scan_module.os, "kill", broken)
        assert pid_exists(1) is False


# -- the Claude Code side of the probe ------------------------------------------


class TestClaudeCodeProbe:
    @staticmethod
    def _transcript(tmp_path, name, lines, mtime):
        home = tmp_path / "claude"
        origin = tmp_path / "proj"
        origin.mkdir(exist_ok=True)
        project = home / "projects" / str(origin.resolve()).replace("/", "-")
        project.mkdir(parents=True, exist_ok=True)
        path = project / name
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), "utf-8")
        os.utime(path, (mtime, mtime))
        return ClaudeCodeTranscripts(origin=origin.resolve(), home=home), path

    def test_transcript_activity_is_each_transcripts_last_turn(self, tmp_path):
        turn = {"type": "assistant", "timestamp": "1970-01-01T00:16:40Z",
                "message": {"content": "hi"}}
        source, _ = self._transcript(
            tmp_path, "h1.jsonl", [turn, {"type": "cost-state"}], mtime=5000.0
        )
        assert source.activity() == {"h1": 1000.0}

    def test_transcript_activity_falls_back_to_the_mtime_without_a_turn(self, tmp_path):
        source, _ = self._transcript(tmp_path, "h1.jsonl", [{}], mtime=1000.0)
        assert source.activity() == {"h1": 1000.0}

    def test_an_unchanged_transcript_is_not_read_again(self, tmp_path, monkeypatch):
        turn = {"type": "user", "timestamp": "1970-01-01T00:16:40Z"}
        source, path = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=5000.0)
        reads: list[Path] = []
        real = telemetry.last_turn
        monkeypatch.setattr(kept, "SETTLES_SECONDS", 0.0)       # it was written just now

        def counting(where, *args, **kwargs):
            reads.append(where)
            return real(where, *args, **kwargs)

        monkeypatch.setattr(telemetry, "last_turn", counting)
        assert source.activity() == source.activity() == {"h1": 1000.0}
        assert len(reads) == 1
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"type": "user", "timestamp": "1970-01-01T00:33:20Z"}) + "\n")
        os.utime(path, (5000.0, 5000.0))
        assert source.activity() == {"h1": 2000.0}
        assert len(reads) == 2

    @staticmethod
    def _subagent(main, agent_id, lines, mtime):
        directory = main.parent / main.stem / "subagents"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"agent-{agent_id}.jsonl"
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), "utf-8")
        os.utime(path, (mtime, mtime))
        return path

    def test_a_subagents_newer_turn_is_the_parent_hosts_activity(self, tmp_path):
        turn = {"type": "assistant", "timestamp": "1970-01-01T00:16:40Z"}
        source, main = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=1000.0)
        side = {"type": "assistant", "timestamp": "1970-01-01T00:50:00Z", "isSidechain": True}
        self._subagent(main, "a1", [side, {"type": "cost-state"}], mtime=4000.0)
        assert source.activity() == {"h1": 3000.0}

    def test_the_newest_of_several_subagents_wins(self, tmp_path):
        turn = {"type": "user", "timestamp": "1970-01-01T00:16:40Z"}
        source, main = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=1000.0)
        for agent_id, stamp in (("a1", "00:33:20"), ("a2", "00:50:00"), ("a3", "00:41:40")):
            self._subagent(
                main, agent_id, [{"type": "user", "timestamp": f"1970-01-01T{stamp}Z"}],
                mtime=3500.0,
            )
        assert source.activity() == {"h1": 3000.0}

    def test_a_subagent_without_a_turn_falls_back_to_its_mtime(self, tmp_path):
        turn = {"type": "user", "timestamp": "1970-01-01T00:16:40Z"}
        source, main = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=1000.0)
        self._subagent(main, "a1", [{"type": "system"}], mtime=2500.0)
        assert source.activity() == {"h1": 2500.0}

    def test_a_subagent_older_than_the_answer_is_never_read(self, tmp_path, monkeypatch):
        turn = {"type": "user", "timestamp": "1970-01-01T00:33:20Z"}
        source, main = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=2000.0)
        old = self._subagent(
            main, "a1", [{"type": "user", "timestamp": "1970-01-01T00:16:40Z"}], mtime=2000.0
        )
        reads: list[Path] = []
        real = telemetry.last_turn
        monkeypatch.setattr(kept, "SETTLES_SECONDS", 0.0)       # it was written just now

        def counting(where, *args, **kwargs):
            reads.append(where)
            return real(where, *args, **kwargs)

        monkeypatch.setattr(telemetry, "last_turn", counting)
        assert source.activity() == {"h1": 2000.0}
        assert old not in reads

    def test_only_agent_transcripts_in_the_subagents_directory_count(self, tmp_path):
        turn = {"type": "user", "timestamp": "1970-01-01T00:16:40Z"}
        source, main = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=1000.0)
        stray = self._subagent(main, "a1", [turn], mtime=9000.0)
        stray.rename(stray.with_name("notes.jsonl"))
        meta = stray.with_name("agent-a1.meta.json")
        meta.write_text("{}", "utf-8")
        os.utime(meta, (9000.0, 9000.0))
        assert source.activity() == {"h1": 1000.0}

    def test_a_subagent_that_vanishes_is_skipped(self, tmp_path, monkeypatch):
        turn = {"type": "user", "timestamp": "1970-01-01T00:16:40Z"}
        source, main = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=1000.0)
        ghost = main.parent / "h1" / "subagents" / "agent-gone.jsonl"
        monkeypatch.setattr(telemetry, "_subagent_transcripts", lambda transcript: [ghost])
        assert source.activity() == {"h1": 1000.0}

    def test_subagent_transcripts_are_neither_hosts_nor_sources(self, tmp_path):
        turn = {"type": "user", "timestamp": "1970-01-01T00:16:40Z"}
        source, main = self._transcript(tmp_path, "h1.jsonl", [turn], mtime=1000.0)
        self._subagent(main, "a1", [turn], mtime=3000.0)
        # A subagent directory whose host has no main transcript credits nobody.
        self._subagent(main.with_name("h-none.jsonl"), "a2", [turn], mtime=3000.0)
        assert source.paths() == [main]
        assert [ref.host_session_id for ref in source.sessions()] == ["h1"]
        assert source.find("agent-a1") is None
        assert set(source.activity()) == {"h1"}

    def test_a_transcript_that_vanishes_is_skipped(self, tmp_path, monkeypatch):
        ghost = tmp_path / "ghost.jsonl"
        monkeypatch.setattr(ClaudeCodeTranscripts, "paths", lambda self: [ghost])
        assert ClaudeCodeTranscripts(origin=tmp_path).activity() == {}

    def test_the_probe_builds_transcripts_for_a_root(self, tmp_path):
        probe = launch.ClaudeCodeProbe(home=tmp_path)
        source = probe.transcripts(tmp_path)
        assert isinstance(source, ClaudeCodeTranscripts)
        assert source.origin == tmp_path
        assert source.home == tmp_path

    @pytest.mark.parametrize(
        ("name", "expected"),
        [("claude", True), ("/usr/local/bin/claude", True), ("zsh", False), (None, False)],
    )
    def test_the_host_is_a_process_named_claude(self, name, expected):
        probe = launch.ClaudeCodeProbe(name_of=lambda pid: name)
        assert probe.is_host_process(42) is expected

    def test_process_name_reads_ps(self):
        assert launch.process_name(os.getpid())
        assert launch.process_name(DEAD_PID) is None

    def test_process_name_without_ps(self, monkeypatch):
        def missing(*args, **kwargs):
            raise OSError("no ps")

        monkeypatch.setattr(launch.subprocess, "run", missing)
        assert launch.process_name(1) is None

    def test_the_closer_asks_the_same_question(self, monkeypatch):
        from invariant.cli.host_close import DetachedCloser

        monkeypatch.setattr(launch, "process_name", lambda pid: f"name-{pid}")
        assert DetachedCloser().process_name(7) == "name-7"


# -- the CLI ---------------------------------------------------------------------


@pytest.fixture
def cli_world(machine_world, monkeypatch):
    monkeypatch.setattr(
        cli_main, "_oracle_cache", lambda: ScanCache(probe=machine_world["probe"])
    )
    monkeypatch.chdir(machine_world["base"])
    return machine_world


def last_json(capsys) -> dict:
    return json.loads(capsys.readouterr().out)


class TestOracleList:
    def test_json_lists_every_project_with_signals_and_advice(self, cli_world, capsys):
        assert main(["oracle", "list", "--json"]) == 0
        body = last_json(capsys)
        assert body["home"] == str(oracle_home())
        names = [p["project"]["name"] for p in body["projects"]]
        assert names == ["alpha", "beta", "gamma"]
        alpha_rows = {r["session_id"]: r for r in body["projects"][0]["rows"]}
        live = alpha_rows["a-live"]
        assert {s["kind"] for s in live["signals"]} >= {"waiting", "error"}
        assert live["recommendation"]["kind"] == "info"
        assert live["recommendation"]["argv"] == []

    def test_json_narrows_to_one_project(self, cli_world, capsys):
        assert main(["oracle", "list", "--project", "gamma", "--json"]) == 0
        body = last_json(capsys)
        assert [p["project"]["name"] for p in body["projects"]] == ["gamma"]
        [rev] = [r for r in body["projects"][0]["rows"] if r["session_id"] == "g-rev"]
        assert rev["recommendation"]["argv"] == [
            "invariant", "session", "merge", "--id", "g-rev"
        ]

    def test_an_unknown_project_is_a_usage_error(self, cli_world, capsys):
        assert main(["oracle", "list", "--project", "nope"]) == 2
        assert "nope" in capsys.readouterr().err

    def test_text_is_a_status_table(self, cli_world, capsys):
        assert main(["oracle", "list"]) == 0
        out = capsys.readouterr().out
        assert "alpha" in out and "beta" in out and "gamma" in out
        assert "ALERT" in out
        assert "live-a-live" in out
        assert "waiting" in out
        assert "invariant session merge --id g-rev" in out
        assert "leaked_worktree" in out
        assert "host h-orphan" in out

    def test_text_with_no_projects(self, monkeypatch, tmp_path, capsys):
        monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
        monkeypatch.chdir(tmp_path)
        assert main(["oracle", "list"]) == 0
        assert "no projects registered" in capsys.readouterr().out

    def test_a_project_with_nothing_live(self, monkeypatch, tmp_path, capsys):
        make_project(tmp_path, "quiet")
        monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
        monkeypatch.chdir(tmp_path)
        assert main(["oracle", "list"]) == 0
        assert "nothing live" in capsys.readouterr().out

    def test_the_real_cache_seam_carries_the_claude_code_probe(self):
        cache = cli_main._oracle_cache()
        assert isinstance(cache, ScanCache)
        assert isinstance(cache.probe, launch.ClaudeCodeProbe)


class TestLayering:
    # The ruleset rule layers.oracle-never-imports-hosts now covers this
    # (docs/guidelines/ruleset.yaml). The scan is kept for now (DN-17);
    # retiring it is a later step.
    def test_the_oracle_does_not_import_hosts(self):
        """ADR-007 D11: host facts reach the oracle through the probe the CLI injects."""
        import ast

        src = Path(scan_module.__file__).resolve().parent
        offenders = []
        for path in src.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and "hosts" in (node.module or ""):
                    offenders.append(path.name)
                if isinstance(node, ast.Import) and any("hosts" in a.name for a in node.names):
                    offenders.append(path.name)
        assert offenders == []


# -- version skew (BUG_089) ----------------------------------------------------


class TestVersionSkew:
    # Repro for BUG_089 — see docs/backlog/BUG_089.md.
    def test_BUG_089_a_stale_rule_registry_is_not_every_project_unreadable(
        self, tmp_path, monkeypatch
    ):
        """An oracle older than the installed profiles must not blame each project.

        A long-running oracle keeps the rule registry it was started with,
        while the editable install's shipped profile on disk names a rule id
        added since. Simulated here by dropping that id from the registry the
        scan's manifest validation consults. Both projects are fine (they load
        cleanly with the full registry); the skew is the oracle's, so the scan
        must not answer it with one "cannot read this project" error row per
        project — the row the panel renders as "Cannot read this project".
        """
        from invariant.core import rules as rules_module

        make_project(tmp_path, "one")
        make_project(tmp_path, "two")
        index = ProjectIndex(oracle_home())
        healthy = scan_all(index, clock=lambda: NOW, cache=ScanCache())
        assert [r for s in healthy for r in s.rows if r.kind == ROW_ERROR] == []

        # The shipped default profile names this id; the "older build" lacks it.
        assert rules_module.get_rule("sweep.no_full_run") is not None
        monkeypatch.delitem(rules_module._REGISTRY, "sweep.no_full_run")

        snapshots = scan_all(index, clock=lambda: NOW, cache=ScanCache())
        unreadable = {
            s.project.name: r.error
            for s in snapshots
            for r in s.rows
            if r.kind == ROW_ERROR and r.session_id is None
        }
        assert unreadable == {}, (
            "a stale oracle reported every project as unreadable: "
            f"{unreadable}"
        )

    @staticmethod
    def drop_rule(monkeypatch, rule_id="sweep.no_full_run"):
        from invariant.core import rules as rules_module

        monkeypatch.delitem(rules_module._REGISTRY, rule_id)

    def test_the_skew_is_said_once_for_the_read_with_the_projects_it_left(
        self, tmp_path, monkeypatch
    ):
        from invariant.oracle.recommend import assess

        make_project(tmp_path, "one")
        make_project(tmp_path, "two")
        self.drop_rule(monkeypatch)
        snapshots = scan_all(ProjectIndex(oracle_home()), clock=lambda: NOW, cache=ScanCache())
        assert all(s.rows == [] for s in snapshots)
        assert all("sweep.no_full_run" in s.unread for s in snapshots)
        document = assess(snapshots, NOW)
        assert document["oracle"]["skew"]["reasons"] == ["rules"]
        assert document["oracle"]["skew"]["rules"] == ["sweep.no_full_run"]
        assert sorted(document["oracle"]["unread"]) == ["one", "two"]
        assert all(p["unread"] for p in document["projects"])

    def test_a_read_with_no_skew_says_so(self, tmp_path):
        from invariant.oracle.recommend import assess

        make_project(tmp_path, "one")
        snapshots = scan_all(ProjectIndex(oracle_home()), clock=lambda: NOW, cache=ScanCache())
        document = assess(snapshots, NOW)
        assert document["oracle"] == {"skew": None, "unread": []}
        assert document["projects"][0]["unread"] is None

    def test_a_root_with_no_manifest_is_still_the_projects_own_error(
        self, tmp_path, monkeypatch
    ):
        manifest = make_project(tmp_path, "gone")
        (manifest.root / MANIFEST_RELPATH).unlink()
        self.drop_rule(monkeypatch)
        [snapshot] = scan_all(ProjectIndex(oracle_home()), clock=lambda: NOW, cache=ScanCache())
        assert snapshot.unread is None
        assert [r.kind for r in snapshot.rows] == [ROW_ERROR]
        assert "no manifest" in snapshot.rows[0].error

    def test_a_mistyped_override_is_still_the_projects_own_error(self, tmp_path):
        from invariant.oracle.build import RULES, Skew, Stamp

        manifest = make_project(tmp_path, "typo")
        path = manifest.root / MANIFEST_RELPATH
        path.write_text(yaml.safe_dump({
            "version": 1, "project": {"name": "typo"},
            "enforcement": {"rules": {"test.all_pas": "warn"}}}), "utf-8")
        same = Stamp("0.1.0", "same", 1)
        skew = Skew((RULES,), same, same, ("sweep.no_full_run",))
        [entry] = ProjectIndex(oracle_home()).list()
        snapshot = scan_project(entry, clock=lambda: NOW, cache=ScanCache(), skew=skew)
        assert snapshot.unread is None
        assert [r.kind for r in snapshot.rows] == [ROW_ERROR]
        assert "test.all_pas" in snapshot.rows[0].error

    def test_once_the_install_moved_any_failed_load_waits_for_the_restart(self, tmp_path):
        from invariant.oracle.build import BuildWatch, Stamp

        manifest = make_project(tmp_path, "broken")
        (manifest.root / MANIFEST_RELPATH).write_text("project: [\n", "utf-8")
        stamps = iter([Stamp("0.1.0", "old", 1), Stamp("0.1.0", "new", 1)])
        cache = ScanCache(build=BuildWatch(stamper=lambda root: next(stamps)))
        [snapshot] = scan_all(ProjectIndex(oracle_home()), clock=lambda: NOW, cache=cache)
        assert snapshot.rows == []
        assert "not valid YAML" in snapshot.unread
        assert snapshot.skew.reasons == ("changed",)

    def test_without_a_skew_a_broken_manifest_is_an_error_row(self, tmp_path):
        manifest = make_project(tmp_path, "broken")
        (manifest.root / MANIFEST_RELPATH).write_text("project: [\n", "utf-8")
        [snapshot] = scan_all(ProjectIndex(oracle_home()), clock=lambda: NOW, cache=ScanCache())
        assert snapshot.unread is None and snapshot.skew is None
        assert [r.kind for r in snapshot.rows] == [ROW_ERROR]

    def test_scan_project_on_its_own_knows_no_skew(self, tmp_path, monkeypatch):
        make_project(tmp_path, "one")
        self.drop_rule(monkeypatch)
        [entry] = ProjectIndex(oracle_home()).list()
        snapshot = scan_project(entry, clock=lambda: NOW, cache=ScanCache())
        assert [r.kind for r in snapshot.rows] == [ROW_ERROR]
        assert snapshot.to_dict()["unread"] is None


class TestFiledQuestions:
    """ADR-045 I8: how many questions a session waits on, read once a pass."""

    def test_a_row_says_how_many_and_nothing_where_there_are_none(self, tmp_path):
        index = ProjectIndex(tmp_path / "home")
        manifests = [make_project(tmp_path, name) for name in ("alpha", "beta")]
        for manifest in manifests:
            index.register(manifest, "manual")
            put_session(manifest, id="s-1", name="one", state="working")
        put_attention(manifests[0], "h-1", heard=[{"hash": "x", "at": "y"}])
        read = []

        def asked():
            read.append(1)
            return {(str(manifests[0].state_root), "s-1"): 2}

        rows = [snapshot.rows for snapshot in scan_all(index, cache=ScanCache(asked=asked))]
        sessions = [r for found in rows for r in found if r.kind == ROW_SESSION]
        assert [r.asks for r in sessions] == [2, 0] and read == [1]
        assert sessions[0].to_dict()["asks"] == 2 and "asks" not in sessions[1].to_dict()
        # What a window heard is a witness's to read, and no reader's of a row.
        assert "heard" not in json.dumps([r.to_dict() for found in rows for r in found])

    def test_a_window_says_how_what_its_dialog_asks_stands_where_that_is_known(self, tmp_path):
        """DEC_ADR_045_B236B: a conversation no task is bound to as well."""
        index = ProjectIndex(tmp_path / "home")
        manifest = make_project(tmp_path, "alpha")
        index.register(manifest, "manual")
        put_session(manifest, id="s-1", name="one", state="working", host_session_id="h-1")
        for window in ("h-1", "h-2", "h-3"):
            put_attention(manifest, window, pid=os.getpid(), turn="running")
        key = str(manifest.state_root)
        known = {(key, "h-1"): "answered", (key, "h-2"): "open", ("/other", "h-3"): "open"}
        cache = ScanCache(dialogs=lambda: known, pid_alive=lambda _pid: True)
        [snapshot] = scan_all(index, cache=cache)
        hosts = [host for row in snapshot.rows for host in row.to_dict()["hosts"]]
        assert {host["host_session_id"]: host.get("dialog", "-") for host in hosts} == {
            "h-1": "answered", "h-2": "open", "h-3": "-"}

    def test_questions_that_cannot_be_read_stop_no_scan(self, tmp_path):
        def broken():
            raise StateError("no")

        cache = ScanCache(asked=broken)
        assert scan_all(ProjectIndex(tmp_path), cache=cache) == [] and cache.asks == {}
