"""ADR-031 increment 1: a final teardown records the landing and schedules its own exit.

``session teardown`` of a session with no deliverable open writes the landing
record (D2) in the save that moves it to ``torn_down``, and decides whether
the window that ran it ends itself (D3, D4): ``--keep-open``,
``oracle.chain.end_window``, whether the session is the ledger's current
chained start, and whether the host kind's closer will end the host. The
host's ``PostToolUse`` of the teardown call writes the ``carrier`` (D5), and
``oracle chain status`` counts every session started today beside the chained
ones (D12). No test ends a process: ``_landing_closer`` is replaced here, and
its real form starts the closer only through ``_handoff_closer``, which the
suite replaces everywhere.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli.main import Context, main
from invariant.core.errors import ManifestError, UsageError
from invariant.core.manifest import Manifest
from invariant.core.store import JsonStore
from invariant.domains import session as session_module
from invariant.domains.session import (
    LANDING_EXITS,
    LANDING_OUTCOMES,
    LandingStamp,
    Session,
    SessionDomain,
    landing_of,
    record_landing_carrier,
    record_landing_outcome,
)
from invariant.oracle import chainstep
from invariant.oracle.attention import AttentionStore
from invariant.oracle.home import oracle_home
from invariant.oracle.index import HomeStore, ProjectIndex

HOST = "host-aaaa-bbbb-cccc"
AGENT_ID = "ae19f7ffe33ef9b9e"


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


def domain(root: Path, clock=None) -> SessionDomain:
    manifest = Manifest.locate(root)
    kwargs = {"clock": clock} if clock else {}
    return SessionDomain(manifest, JsonStore(manifest.state_root), **kwargs)


def merged(root: Path, monkeypatch, plan_done: bool = True, host: str | None = HOST) -> str:
    """A session at ``merged`` with no worktree, bound to ``host``, its plan as asked."""
    if host:
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", host)
    sessions = domain(root)
    session = sessions.start("land-it")
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    sessions.plan_add(session.id, "the work")
    if plan_done:
        sessions.plan_done(session.id, 1)
    for state in ("isolated", "working", "reviewed", "merged"):
        sessions.transition(session.id, state, force=True, reason="test fixture")
    return session.id


def stamp(**overrides) -> LandingStamp:
    values = {"prompts": 3, "background": ("t1",), "exit": "scheduled", "wait": 600}
    values.update(overrides)
    return LandingStamp(**values)


def state_root(root: Path) -> Path:
    return Path(Manifest.locate(root).state_root)


# -- the record (D2) ----------------------------------------------------------------------


class TestTheLandingRecord:
    def test_the_vocabularies(self):
        assert LANDING_EXITS == ("scheduled", "kept_open", "no_closer", "off", "not_chained")
        assert LANDING_OUTCOMES == ("users", "ongoing", "unread", "ended", "failed",
                                    "withheld", "unbound", "asked")

    def test_an_exit_outside_the_vocabulary_is_refused(self):
        with pytest.raises(ValueError):
            stamp(exit="later")

    def test_a_final_teardown_writes_it_in_the_save_that_tears_down(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        sessions = domain(repo, clock=lambda: 5000.0)
        updated = sessions.teardown(sid, landing=stamp())
        assert updated.state == "torn_down"
        assert updated.heartbeat == 5000.0
        assert updated.landing == {
            "at": 5000.0, "host": HOST, "prompts": 3, "background": ["t1"],
            "carrier": None, "exit": "scheduled", "wait": 600,
            "outcome": None, "outcome_at": None,
        }
        assert updated.final_landing == updated.landing
        stored = domain(repo).get(sid)
        assert stored.state == "torn_down"
        assert stored.final_landing["exit"] == "scheduled"

    def test_an_open_deliverable_writes_none(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch, plan_done=False)
        updated = domain(repo).teardown(sid, landing=stamp())
        assert updated.state == "torn_down"
        assert updated.landing is None
        assert updated.final_landing is None

    def test_no_plan_is_a_final_landing(self, repo, monkeypatch):
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", HOST)
        sessions = domain(repo)
        session = sessions.start("no-plan")
        monkeypatch.delenv("INVARIANT_HOST_SESSION_ID")
        for state in ("isolated", "working", "reviewed", "merged"):
            sessions.transition(session.id, state, force=True, reason="test fixture")
        assert sessions.teardown(session.id, landing=stamp()).final_landing is not None

    def test_without_a_stamp_nothing_is_written(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        assert domain(repo).teardown(sid).landing is None

    def test_a_store_landing_keeps_its_keys(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        sessions = domain(repo)
        record = sessions.get(sid)
        record.landing = {"store": "abc", "repo": "def", "failed": None}
        sessions._save(record)
        updated = sessions.teardown(sid, landing=stamp())
        assert updated.landing["store"] == "abc" and updated.landing["exit"] == "scheduled"
        assert updated.landing_state == "landed"

    def test_a_store_landing_alone_is_no_final_landing(self):
        session = Session(id="s1", name="x", landing={"store": "a", "repo": None,
                                                      "failed": None})
        assert session.final_landing is None

    def test_an_older_build_keeps_it(self, repo, monkeypatch):
        """BUG_061: a build that never heard of the keys writes them back."""
        sid = merged(repo, monkeypatch)
        domain(repo).teardown(sid, landing=stamp())
        raw = JsonStore(state_root(repo)).read(f"sessions/{sid}.json")
        raw.pop("created", None)
        again = Session.from_dict(raw).to_dict()
        assert again["landing"]["exit"] == "scheduled"

    def test_unread_values_are_null(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        updated = domain(repo).teardown(sid, landing=stamp(prompts=None, background=None,
                                                           exit="no_closer"))
        assert updated.landing["prompts"] is None
        assert updated.landing["background"] is None


class TestTheOutcome:
    def test_it_is_written_once_with_a_standstill_row(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        domain(repo).teardown(sid, landing=stamp())
        store = JsonStore(state_root(repo))
        assert record_landing_outcome(store, sid, "ended", clock=lambda: 7000.0) is True
        assert record_landing_outcome(store, sid, "users", clock=lambda: 7001.0) is False
        landing = landing_of(store, sid)
        assert landing["outcome"] == "ended" and landing["outcome_at"] == 7000.0
        row = domain(repo).get(sid).history[-1]
        assert row["from"] == row["to"] == "torn_down"
        assert row["reason"] == "landing ended" and row["landing"] == "ended"

    def test_an_unknown_outcome_is_refused(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        domain(repo).teardown(sid, landing=stamp())
        with pytest.raises(UsageError):
            record_landing_outcome(JsonStore(state_root(repo)), sid, "closed")

    def test_no_record_or_no_final_landing_writes_nothing(self, repo, monkeypatch):
        store = JsonStore(state_root(repo))
        assert record_landing_outcome(store, "nobody", "ended") is False
        assert landing_of(store, "nobody") is None
        sid = merged(repo, monkeypatch)
        assert record_landing_outcome(store, sid, "ended") is False
        assert landing_of(store, sid) is None

    def test_the_domain_writes_it_through_its_own_store(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        sessions = domain(repo, clock=lambda: 9.0)
        sessions.teardown(sid, landing=stamp())
        assert sessions.record_landing_outcome(sid, "failed") is True
        assert sessions.get(sid).final_landing["outcome_at"] == 9.0


class TestTheCarrier:
    def test_main_and_task(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        domain(repo).teardown(sid, landing=stamp())
        store = JsonStore(state_root(repo))
        assert record_landing_carrier(store, sid, HOST, {"kind": "task", "id": "t1"}) is True
        assert record_landing_carrier(store, sid, HOST, {"kind": "main"}) is False
        assert landing_of(store, sid)["carrier"] == {"kind": "task", "id": "t1"}

    def test_another_host_writes_nothing(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        sessions = domain(repo)
        sessions.teardown(sid, landing=stamp())
        assert sessions.record_landing_carrier(sid, "host-other", {"kind": "main"}) is False
        assert sessions.get(sid).final_landing["carrier"] is None

    def test_a_malformed_carrier_is_refused(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        domain(repo).teardown(sid, landing=stamp())
        store = JsonStore(state_root(repo))
        for bad in ({"kind": "task"}, {"kind": "other"}, "main", {"kind": "task", "id": ""}):
            with pytest.raises(UsageError):
                record_landing_carrier(store, sid, HOST, bad)

    def test_no_final_landing_writes_nothing(self, repo, monkeypatch):
        sid = merged(repo, monkeypatch)
        store = JsonStore(state_root(repo))
        assert record_landing_carrier(store, sid, HOST, {"kind": "main"}) is False
        assert record_landing_carrier(store, "nobody", HOST, {"kind": "main"}) is False


class TestCreated:
    def test_start_stamps_it(self, repo):
        session = domain(repo, clock=lambda: 4321.0).start("when")
        assert session.created == 4321.0
        assert domain(repo).get(session.id).created == 4321.0

    def test_a_record_before_it_reads_zero(self):
        assert Session.from_dict({"id": "s", "name": "n"}).created == 0.0


# -- the settings (D3) --------------------------------------------------------------------


class TestTheSettings:
    def test_the_defaults(self, make_manifest):
        manifest = make_manifest({"version": 1, "project": {"name": "demo"}})
        assert manifest.get("oracle.chain.end_window") == "chained"
        assert manifest.get("oracle.chain.end_window_wait") == 10

    @pytest.mark.parametrize("value", ["chained", "all", "off"])
    def test_each_mode_loads(self, make_manifest, value):
        manifest = make_manifest({"version": 1, "project": {"name": "demo"},
                                  "oracle": {"chain": {"end_window": value,
                                                       "end_window_wait": 2.5}}})
        assert manifest.get("oracle.chain.end_window") == value
        assert manifest.get("oracle.chain.end_window_wait") == 2.5

    @pytest.mark.parametrize("value", ["sometimes", True, None, 1])
    def test_another_mode_is_refused(self, make_manifest, value):
        with pytest.raises(ManifestError, match="end_window"):
            make_manifest({"version": 1, "project": {"name": "demo"},
                           "oracle": {"chain": {"end_window": value}}})

    @pytest.mark.parametrize("value", [0, -1, True, "ten", None])
    def test_a_wait_that_is_no_positive_number_is_refused(self, make_manifest, value):
        with pytest.raises(ManifestError, match="end_window_wait"):
            make_manifest({"version": 1, "project": {"name": "demo"},
                           "oracle": {"chain": {"end_window_wait": value}}})


# -- the teardown command (D2 to D4) ------------------------------------------------------


class RecordingCloser:
    """A landing closer that ends nothing: it answers a pid and records the order."""

    def __init__(self, pid=4242, why="", fail=None):
        self.pid, self.why, self.fail = pid, why, fail
        self.asked: list[tuple] = []
        self.orders: list = []

    def host_to_end(self, host_id, recorded_pid):
        self.asked.append((host_id, recorded_pid))
        return (self.pid, self.why)

    def schedule(self, order):
        if self.fail is not None:
            raise self.fail
        self.orders.append(order)


@pytest.fixture
def closer(monkeypatch):
    holder = {"closer": RecordingCloser(), "kinds": []}

    def seam(kind):
        holder["kinds"].append(kind)
        return holder["closer"]

    monkeypatch.setattr(cli_main, "_landing_closer", seam)
    return holder


def set_chain(root: Path, **values) -> None:
    path = root / ".claude" / "invariant.yaml"
    import yaml

    body = yaml.safe_load(path.read_text(encoding="utf-8"))
    body.setdefault("oracle", {}).setdefault("chain", {}).update(values)
    path.write_text(yaml.safe_dump(body), encoding="utf-8")


def chain_current(root: Path, session_id: str | None) -> None:
    """A queue entry started for ``session_id``: what makes a session chained since
    ADR-038 D6 (it was the oracle ledger's current start before)."""
    from invariant.domains.queue import QueueDomain

    manifest = Manifest.locate(root)
    domain = QueueDomain(manifest, JsonStore(manifest.state_root))
    entry = domain.add(f"chained {len(domain.list().entries) + 1}")
    domain.mark(entry.id, "started", session=session_id)


def attention(root: Path, prompts=None, background=None, pid=None) -> None:
    store = AttentionStore(JsonStore(state_root(root)))
    store.prompt(HOST)
    record = store.read(HOST).to_dict()
    record.update({"prompts": prompts, "pid": pid,
                   "background": {t: {"kind": "agent", "since": "x"} for t in background}
                   if background is not None else None})
    JsonStore(state_root(root)).write(AttentionStore.relpath(HOST), record)


def teardown(capsys, sid, *extra) -> tuple[int, dict, str]:
    code = main(["session", "teardown", "--id", sid, "--json", *extra])
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    start = max(i for i, line in enumerate(lines) if line.startswith("{"))
    return code, json.loads("\n".join(lines[start:])), captured.err


def teardown_text(capsys, sid, *extra) -> tuple[int, str]:
    code = main(["session", "teardown", "--id", sid, *extra])
    return code, capsys.readouterr().out


class TestTheTeardownCommand:
    def test_a_chained_landing_schedules_its_exit(self, repo, monkeypatch, capsys, closer):
        sid = merged(repo, monkeypatch)
        chain_current(repo, sid)
        attention(repo, prompts=2, background=["t9", "t1"], pid=4242)
        code, doc, _ = teardown(capsys, sid)
        assert code == 0
        landing = doc["landing"]
        assert landing["exit"] == "scheduled"
        assert landing["prompts"] == 2 and landing["background"] == ["t1", "t9"]
        # ADR-038: the wait covers the hand-over's two bind waits and the close delay
        assert landing["host"] == HOST and landing["wait"] == 2 * 600 + 20
        assert closer["kinds"] == ["claude_code"]
        assert closer["closer"].asked == [(HOST, 4242)]
        order = closer["closer"].orders[0]
        assert (order.pid, order.session_id, order.prompts, order.end, order.final) == (
            4242, sid, 2, True, True)
        assert Path(order.root) == repo

    def test_the_line_says_the_window_ends_itself(self, repo, monkeypatch, capsys, closer):
        sid = merged(repo, monkeypatch)
        chain_current(repo, sid)
        attention(repo, prompts=0, background=[])
        code, text = teardown_text(capsys, sid)
        assert code == 0
        assert f"session {sid} torn down" in text
        assert "the next session starts from the queue" in text
        assert "this window ends once it is running" in text
        assert "unless a prompt was typed in it" in text
        assert "min)" not in text

    def test_keep_open(self, repo, monkeypatch, capsys, closer):
        sid = merged(repo, monkeypatch)
        chain_current(repo, sid)
        code, doc, _ = teardown(capsys, sid, "--keep-open")
        assert code == 0 and doc["landing"]["exit"] == "kept_open"
        assert [o.end for o in closer["closer"].orders] == [False]  # ADR-038 D6

    def test_off(self, repo, monkeypatch, capsys, closer):
        set_chain(repo, end_window="off")
        sid = merged(repo, monkeypatch)
        chain_current(repo, sid)
        code, text = teardown_text(capsys, sid)
        assert code == 0 and "this window stays open" in text and "end_window: off" in text
        assert domain(repo).get(sid).final_landing["exit"] == "off"
        assert [o.end for o in closer["closer"].orders] == [False]  # ADR-038 D6

    def test_not_chained_under_chained(self, repo, monkeypatch, capsys, closer):
        sid = merged(repo, monkeypatch)
        chain_current(repo, "someone-else")
        _code, doc, _ = teardown(capsys, sid)
        assert doc["landing"]["exit"] == "not_chained"
        assert [o.end for o in closer["closer"].orders] == [False]  # ADR-038 D6

    def test_no_ledger_reads_as_not_chained(self, repo, monkeypatch, capsys, closer):
        sid = merged(repo, monkeypatch)
        assert teardown(capsys, sid)[1]["landing"]["exit"] == "not_chained"

    def test_an_unreadable_ledger_reads_as_not_chained(self, repo, monkeypatch, capsys,
                                                         closer):
        sid = merged(repo, monkeypatch)
        home = oracle_home()
        home.mkdir(parents=True, exist_ok=True)
        (home / chainstep.LEDGER_FILE).parent.mkdir(parents=True, exist_ok=True)
        (home / chainstep.LEDGER_FILE).write_text("{not json", encoding="utf-8")
        assert teardown(capsys, sid)[1]["landing"]["exit"] == "not_chained"

    def test_all_ends_a_hand_started_one(self, repo, monkeypatch, capsys, closer):
        set_chain(repo, end_window="all", end_window_wait=0.5)
        sid = merged(repo, monkeypatch)
        _code, doc, _ = teardown(capsys, sid)
        assert doc["landing"]["exit"] == "scheduled" and doc["landing"]["wait"] == 1220
        assert len(closer["closer"].orders) == 1

    def test_no_closer_for_the_host_kind(self, repo, monkeypatch, capsys):
        set_chain(repo, end_window="all")
        monkeypatch.setattr(cli_main, "_landing_closer", lambda kind: None)
        sid = merged(repo, monkeypatch)
        assert teardown_text(capsys, sid)[1].count("this window stays open") == 1
        assert domain(repo).get(sid).final_landing["exit"] == "no_closer"

    def test_a_host_the_closer_will_not_end(self, repo, monkeypatch, capsys, closer):
        set_chain(repo, end_window="all")
        closer["closer"] = RecordingCloser(pid=None, why="CLAUDE_PID is not set")
        sid = merged(repo, monkeypatch)
        _code, text = teardown_text(capsys, sid)
        assert "CLAUDE_PID is not set" in text
        assert domain(repo).get(sid).final_landing["exit"] == "no_closer"

    def test_no_bound_host(self, repo, monkeypatch, capsys, closer):
        set_chain(repo, end_window="all")
        sid = merged(repo, monkeypatch, host=None)
        assert teardown(capsys, sid)[1]["landing"]["exit"] == "no_closer"
        assert closer["closer"].asked == []

    def test_a_closer_that_cannot_start_records_failed(self, repo, monkeypatch, capsys,
                                                        closer):
        set_chain(repo, end_window="all")
        closer["closer"] = RecordingCloser(fail=OSError("no python"))
        sid = merged(repo, monkeypatch)
        code, text = teardown_text(capsys, sid)
        assert code == 0 and "could not start" in text
        landing = domain(repo).get(sid).final_landing
        assert landing["exit"] == "scheduled" and landing["outcome"] == "failed"

    def test_an_open_deliverable_asks_nothing(self, repo, monkeypatch, capsys, closer):
        set_chain(repo, end_window="all")
        sid = merged(repo, monkeypatch, plan_done=False)
        code, doc, _ = teardown(capsys, sid)
        assert code == 0 and doc["landing"] is None
        assert closer["kinds"] == [] and closer["closer"].orders == []

    def test_no_attention_record_stamps_null(self, repo, monkeypatch, capsys, closer):
        set_chain(repo, end_window="all")
        sid = merged(repo, monkeypatch)
        landing = teardown(capsys, sid)[1]["landing"]
        assert landing["prompts"] is None and landing["background"] is None
        assert closer["closer"].asked == [(HOST, None)]

    def test_a_record_with_no_prompts_counts_from_nothing(self, repo, monkeypatch, capsys,
                                                          closer):
        set_chain(repo, end_window="all")
        sid = merged(repo, monkeypatch)
        attention(repo, prompts=None, background=None)
        landing = teardown(capsys, sid)[1]["landing"]
        assert landing["prompts"] == 0 and landing["background"] == []

    def test_an_unreadable_attention_record_stamps_null(self, repo, monkeypatch, capsys,
                                                        closer):
        set_chain(repo, end_window="all")
        sid = merged(repo, monkeypatch)
        path = state_root(repo) / "attention" / f"{HOST}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("[1, 2]", encoding="utf-8")
        landing = teardown(capsys, sid)[1]["landing"]
        assert landing["prompts"] is None and landing["background"] is None


class TestTheRealSeam:
    def test_it_answers_the_host_kinds_closer_over_the_handoff_closer(self, monkeypatch):
        from invariant.cli import host_close

        starter = object()
        monkeypatch.setattr(cli_main, "_handoff_closer", lambda: starter)
        closer = cli_main._landing_closer("claude_code")
        assert isinstance(closer, host_close.ClaudeCodeLandingCloser)
        assert closer.starter is starter
        assert cli_main._landing_closer("another_host") is None


# -- the carrier, from the host's hook (D5) -----------------------------------------------


def hook(event: str, body: dict) -> tuple[int, str]:
    stdin, stdout = sys.stdin, sys.stdout
    out = io.StringIO()
    sys.stdin, sys.stdout = io.StringIO(json.dumps(body)), out
    try:
        code = main(["hook", event])
    finally:
        sys.stdin, sys.stdout = stdin, stdout
    return code, out.getvalue()


def landed(project: Path, monkeypatch, background=("t1",)) -> str:
    """A torn-down session bound to HOST with a final landing, written by hand."""
    monkeypatch.chdir(project)
    ctx = Context(cwd=project)
    monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", HOST)
    session = ctx.sessions.start("landed", base="master", force=True)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID")
    session.state = "torn_down"
    session.landing = {"at": 1.0, "host": HOST, "prompts": 0, "background": list(background),
                       "carrier": None, "exit": "scheduled", "wait": 600,
                       "outcome": None, "outcome_at": None}
    ctx.sessions._save(session)
    ctx.sessions._deregister(session.id)
    return session.id


def teardown_call(sid: str, **extra) -> dict:
    return {"session_id": HOST, "tool_name": "Bash",
            "tool_input": {"command": f"cd /repo && invariant session teardown --id {sid}"},
            "tool_response": {"stdout": f"session {sid} torn down (worktree removed)\n",
                              "stderr": "", "interrupted": False},
            **extra}


def carrier(project: Path, sid: str):
    return Context(cwd=project).sessions.get(sid).final_landing["carrier"]


class TestTheHostWritesTheCarrier:
    def test_a_subagents_call_is_its_task(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        hook("post-tool-use", teardown_call(sid, agent_id=AGENT_ID))
        assert carrier(project, sid) == {"kind": "task", "id": AGENT_ID}

    def test_the_windows_own_call_is_main(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        hook("post-tool-use", teardown_call(sid))
        assert carrier(project, sid) == {"kind": "main"}

    def test_json_output_names_the_session_too(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        body = teardown_call(sid)
        body["tool_response"] = {"stdout": json.dumps({"id": sid, "state": "torn_down"})}
        hook("post-tool-use", body)
        assert carrier(project, sid) == {"kind": "main"}

    def test_it_is_written_once(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        hook("post-tool-use", teardown_call(sid, agent_id=AGENT_ID))
        hook("post-tool-use", teardown_call(sid))
        assert carrier(project, sid) == {"kind": "task", "id": AGENT_ID}

    def test_another_command_writes_nothing(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        body = teardown_call(sid)
        body["tool_input"] = {"command": "invariant session status"}
        hook("post-tool-use", body)
        assert carrier(project, sid) is None

    def test_output_naming_no_session_writes_nothing(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        body = teardown_call(sid)
        body["tool_response"] = {"stdout": "invariant: refused\n"}
        hook("post-tool-use", body)
        assert carrier(project, sid) is None

    def test_a_malformed_agent_id_leaves_it_unknown(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        hook("post-tool-use", teardown_call(sid, agent_id="../etc"))
        assert carrier(project, sid) is None

    def test_another_host_writes_nothing(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        hook("post-tool-use", {**teardown_call(sid), "session_id": "host-other-1111"})
        assert carrier(project, sid) is None

    def test_a_failing_write_never_changes_the_response(self, project, monkeypatch):
        sid = landed(project, monkeypatch)
        healthy = hook("post-tool-use", teardown_call(sid, agent_id=AGENT_ID))

        def boom(*args, **kwargs):
            raise OSError("disk full")

        sid2 = landed(project, monkeypatch)
        monkeypatch.setattr(SessionDomain, "record_landing_carrier", boom)
        broken = hook("post-tool-use", teardown_call(sid2, agent_id=AGENT_ID))
        assert broken == healthy

    def test_the_ledger_entry_and_the_call_name_the_same_id(self, project, monkeypatch):
        """D5: the background entry the launch opened is keyed by the id the
        subagent's own call carries, so the carrier names a stamped entry.

        The two payloads are Claude Code's shapes: the launch answers with
        ``agentId``, and every call the launched agent makes carries
        ``agent_id``. On this machine the audit recorded the same value from
        both for a live background agent (DEC_ADR_031_I1)."""
        monkeypatch.chdir(project)
        hook("post-tool-use", {
            "session_id": HOST, "tool_name": "Agent",
            "tool_input": {"description": "Review", "prompt": "Review.",
                           "run_in_background": True},
            "tool_response": {"isAsync": True, "status": "async_launched",
                              "agentId": AGENT_ID, "description": "Review"},
        })
        record = AttentionStore(Context(cwd=project).store).read(HOST)
        ledger = sorted(record.background)
        sid = landed(project, monkeypatch, background=ledger)
        hook("post-tool-use", teardown_call(sid, agent_id=AGENT_ID))
        landing = Context(cwd=project).sessions.get(sid).final_landing
        assert landing["carrier"]["id"] in landing["background"] == [AGENT_ID]


# -- the start counts (D12) ---------------------------------------------------------------


class TestTheStartCounts:
    def registered(self, repo):
        manifest = Manifest.locate(repo)
        ProjectIndex(oracle_home()).register(manifest, via="manual")
        return str(manifest.state_root)

    def test_every_session_started_today_and_the_chained_ones(self, repo, monkeypatch,
                                                                capsys):
        key = self.registered(repo)
        now = time.time()
        sessions = domain(repo, clock=lambda: now)
        first = sessions.start("one")
        sessions.transition(first.id, "abandoned", force=True, reason="test")
        sessions.start("two")
        domain(repo, clock=lambda: now - 3 * 86400).start("old")
        store = HomeStore(oracle_home())
        store.write(chainstep.LEDGER_FILE, {
            "version": chainstep.LEDGER_VERSION, "notices": [],
            "projects": {key: {"starts": [{"day": chainstep.local_day(now)}]}},
        })
        assert main(["oracle", "chain", "status", "--json"]) == 0
        row = json.loads(capsys.readouterr().out)["projects"][0]
        assert row["sessions_today"] == 2
        assert row["chained_today"] == 1 == row["started_today"]
        assert main(["oracle", "chain", "status"]) == 0
        assert "2 started today (1 chained)" in capsys.readouterr().out

    def test_a_root_that_does_not_load_counts_null(self, repo, monkeypatch, capsys):
        self.registered(repo)
        (repo / ".claude" / "invariant.yaml").write_text("version: [", encoding="utf-8")
        assert main(["oracle", "chain", "status", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["projects"][0]["sessions_today"] is None
        assert main(["oracle", "chain", "status"]) == 0
        assert "? started today (0 chained)" in capsys.readouterr().out

    def test_the_count_helper(self, repo):
        now = 1_800_000_000.0
        sessions = domain(repo, clock=lambda: now)
        sessions.start("a")
        domain(repo, clock=lambda: 0.0).start("pre-created")
        assert cli_main._sessions_started_on(Manifest.locate(repo), now) == 1


def test_the_module_imports_no_oracle_and_no_host():
    """D1: ``domains/`` imports neither ``oracle/`` nor ``hosts/``."""
    import ast

    tree = ast.parse(Path(session_module.__file__).read_text(encoding="utf-8"))
    names = [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert not any("oracle" in n or "hosts" in n for n in names)
