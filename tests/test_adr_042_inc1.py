"""ADR-042 increment 1: the teardown's carrier is held, and the hand-over's end is forced.

D1 (``hosts/claude_code``): the ``PostToolUse`` of a subagent's shell call
that ran a final ``session teardown`` leaves ``background-started`` for that
agent, so the attention ledger holds the carrier and its hand-back after the
landing is not the person's prompt. Driven through the real hook command into
the real attention record.

D2 (``oracle/closehost``, ``cli/host_close``, ``core/manifest``,
``oracle/chain``, ``cli/main``): once the successor is bound, the finished
window's ``claude`` gets one SIGTERM, then, after ``oracle.chain.kill_after``
seconds, SIGKILL to that one pid. Ruling 9: the page's confirmed Close,
``oracle close-host``, is forced the same way, its bound read from the
project the command runs in. Every process seam is a fake: nothing real is
signalled.
"""

from __future__ import annotations

import dataclasses
import json
import signal
from dataclasses import dataclass, field

import pytest
import test_oracle_closehost as closehost_tests
from test_adr_038_inc1 import (  # noqa: F401 - project is a fixture
    Facts,
    _order,
    _sessions,
    project,
)
from test_bug_167_repro import HAND_BACK_AS_ENQUEUED
from test_oracle_attention import (  # noqa: F401 - governed is a fixture
    AGENT_ID,
    HOST,
    governed,
    hook,
    sidecar,
)
from test_oracle_scan import FakeProbe

from invariant.cli import host_close
from invariant.cli import main as cli_main
from invariant.core.errors import InvariantError, ManifestError
from invariant.core.manifest import Manifest
from invariant.oracle import closehost
from invariant.oracle.chain import KILL_AFTER, ChainSettings
from invariant.oracle.closehost import HostSeams
from invariant.oracle.scan import ScanCache

# -- D1: the carrier is held -------------------------------------------------------


def _teardown(agent_id=None, command="invariant session teardown --id s1",
              stdout="session s1 torn down\n") -> dict:
    """The PostToolUse of the shell call that ran a teardown, in Claude Code's shape."""
    body = {"session_id": HOST, "tool_name": "Bash", "tool_input": {"command": command},
            "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False}}
    if agent_id is not None:
        body["agent_id"] = agent_id
    return body


def _record(root) -> dict:
    path = sidecar(root)
    return json.loads(path.read_text()) if path.exists() else {}


def _opened(root) -> dict:
    return _record(root).get("background") or {}


class TestTheCarrierIsHeld:
    def test_an_agents_teardown_opens_its_ledger_entry(self, governed):  # noqa: F811
        hook("user-prompt-submit", {"session_id": HOST, "prompt": "land it"})
        hook("post-tool-use", _teardown(AGENT_ID))
        assert list(_opened(governed)) == [AGENT_ID]
        assert _opened(governed)[AGENT_ID]["kind"] == "agent"

    def test_its_hand_back_closes_it_and_is_not_the_persons_prompt(self, governed):  # noqa: F811
        hook("user-prompt-submit", {"session_id": HOST, "prompt": "land it"})
        hook("post-tool-use", _teardown(AGENT_ID))
        hook("user-prompt-submit", {"session_id": HOST, "prompt": HAND_BACK_AS_ENQUEUED})
        record = _record(governed)
        assert (record.get("background"), record["prompts"]) == (None, 1)

    def test_json_output_names_the_torn_down_session_too(self, governed):  # noqa: F811
        stdout = json.dumps({"id": "s1", "state": "torn_down"})
        hook("post-tool-use", _teardown(AGENT_ID, stdout=stdout))
        assert list(_opened(governed)) == [AGENT_ID]

    @pytest.mark.parametrize("body", [
        _teardown(),  # the window's own turn: its carrier is main, nothing to hold
        _teardown(AGENT_ID, command="invariant session status"),
        _teardown(AGENT_ID, stdout="invariant: refused\n"),
        _teardown("../etc"),
    ], ids=["main", "another-command", "no-session-torn-down", "malformed-agent-id"])
    def test_anything_else_opens_nothing(self, governed, body):  # noqa: F811
        hook("post-tool-use", body)
        assert _opened(governed) == {}

    def test_a_hand_back_from_anyone_else_is_still_the_persons(self, governed):  # noqa: F811
        hook("post-tool-use", _teardown())
        hook("user-prompt-submit", {"session_id": HOST, "prompt": HAND_BACK_AS_ENQUEUED})
        assert _record(governed)["prompts"] == 1

    def test_an_async_launch_still_opens_its_own_entry(self):
        from invariant.hosts import claude_code as host

        signal_ = host._launch_signal({
            "tool_name": "Agent", "tool_input": {},
            "tool_response": {"isAsync": True, "agentId": AGENT_ID}})
        assert (signal_.op, signal_.tasks) == (host.ATTENTION_BACKGROUND_STARTED, (AGENT_ID,))
        assert host._launch_signal({"tool_name": "Read", "tool_response": {}}) is None


# -- D2: the forced end ------------------------------------------------------------


class Clock:
    """A monotonic clock the fake sleep moves."""

    def __init__(self):
        self.now = 0.0

    def sleep(self, seconds):
        self.now += seconds


def _seams(clock, *, dies_on=("TERM",), kill=True, signals=None, kill_error=None):
    """Seams over one fake process that exits on the signals ``dies_on`` names."""
    signals = signals if signals is not None else []
    gone = []

    def terminate(pid):
        signals.append(("TERM", pid))
        if "TERM" in dies_on:
            gone.append(pid)

    def hard_kill(pid):
        signals.append(("KILL", pid))
        if kill_error is not None:
            raise kill_error
        if "KILL" in dies_on:
            gone.append(pid)

    return HostSeams(records=list, facts=lambda pid: Facts(), alive=lambda pid: pid not in gone,
                     terminate=terminate, in_terminal=lambda pid: True,
                     close_tab=lambda tty: ("closed_tab", ""), self_closing=lambda pid: True,
                     sleep=clock.sleep, monotonic=lambda: clock.now,
                     kill=hard_kill if kill else None)


class TestTheForcedEnd:
    def test_a_claude_that_exits_on_sigterm_is_never_killed(self):
        clock, signals = Clock(), []
        lines = closehost.end_then_close_tab(4242, "ttys001", _seams(clock, signals=signals),
                                             force_after=10)
        assert signals == [("TERM", 4242)]
        assert lines[0].startswith("asked Claude (process 4242) to end; it exited after")
        assert lines[-1] == closehost.OUTCOMES["self_closing"]

    def test_one_that_ignores_it_is_killed_after_the_bound(self):
        clock, signals = Clock(), []
        seams = _seams(clock, dies_on=("KILL",), signals=signals)
        lines = closehost.end_then_close_tab(4242, "ttys001", seams, force_after=30)
        assert signals == [("TERM", 4242), ("KILL", 4242)]
        assert 30 <= clock.now < 30 + closehost.KILL_WAIT_SECONDS
        assert "still running 30 s after it was asked to end, so it was killed" in lines[0]
        assert lines[-1] == closehost.OUTCOMES["self_closing"]

    def test_one_that_survives_the_kill_fails(self):
        clock = Clock()
        with pytest.raises(InvariantError, match="did not exit within 5 s of being killed"):
            closehost.end_then_close_tab(4242, "ttys001", _seams(clock, dies_on=()),
                                         force_after=10)

    def test_one_that_went_as_it_was_killed_has_ended(self):
        clock = Clock()
        seams = _seams(clock, dies_on=(), kill_error=ProcessLookupError())
        lines = closehost.end_then_close_tab(4242, "ttys001", seams, force_after=10)
        assert "exited as it was about to be killed" in lines[0]

    def test_a_kill_it_may_not_send_is_a_refusal(self):
        clock = Clock()
        seams = _seams(clock, dies_on=(), kill_error=PermissionError())
        with pytest.raises(InvariantError, match="may not signal process 4242"):
            closehost.end_then_close_tab(4242, "ttys001", seams, force_after=10)

    def test_without_a_bound_it_never_kills(self):
        clock, signals = Clock(), []
        with pytest.raises(InvariantError, match="it was not forced"):
            closehost.end_then_close_tab(4242, "ttys001",
                                         _seams(clock, dies_on=(), signals=signals))
        assert signals == [("TERM", 4242)]
        assert clock.now >= closehost.GRACE_SECONDS

    def test_seams_that_cannot_kill_keep_the_grace(self):
        clock, signals = Clock(), []
        with pytest.raises(InvariantError, match="it was not forced"):
            closehost.end_then_close_tab(4242, "ttys001",
                                         _seams(clock, dies_on=(), kill=False, signals=signals),
                                         force_after=30)
        assert signals == [("TERM", 4242)]
        assert closehost.GRACE_SECONDS <= clock.now < 30

    def test_sigkill_goes_to_one_process_only(self, monkeypatch):
        sent = []
        monkeypatch.setattr(closehost.os, "kill", lambda pid, sig: sent.append((pid, sig)))
        closehost.send_sigkill(4242)
        assert sent == [(4242, signal.SIGKILL)]
        for pid in (0, -1, True, "4242"):
            with pytest.raises(ValueError, match="not a single process"):
                closehost.send_sigkill(pid)
        assert sent == [(4242, signal.SIGKILL)]


class TestTheLandedWindowsEnd:
    def _window(self, clock, signals, dies_on=("KILL",)):
        return host_close.WindowSeams(
            host=_seams(clock, dies_on=dies_on, signals=signals),
            attention=lambda host_id: {"prompts": 2})

    def test_the_hand_overs_end_is_forced_after_the_bound(self):
        clock, signals = Clock(), []
        outcome, lines = host_close.end_landed_window(4242, "h", 2,
                                                      self._window(clock, signals),
                                                      force_after=10)
        assert (outcome, signals) == ("ended", [("TERM", 4242), ("KILL", 4242)])
        assert "so it was killed" in lines[0]

    def test_without_a_bound_it_fails_as_before(self):
        clock, signals = Clock(), []
        outcome, _ = host_close.end_landed_window(4242, "h", 2, self._window(clock, signals))
        assert (outcome, signals) == ("failed", [("TERM", 4242)])

    def test_a_window_the_person_typed_into_is_never_signalled(self):
        clock, signals = Clock(), []
        window = host_close.WindowSeams(host=_seams(clock, signals=signals),
                                        attention=lambda host_id: {"prompts": 3})
        outcome, _ = host_close.end_landed_window(4242, "h", 2, window, force_after=10)
        assert (outcome, signals) == ("users", [])

    def test_claude_codes_seams_can_kill(self):
        assert host_close.claude_code_seams().kill is closehost.send_sigkill


# -- D2: the setting ---------------------------------------------------------------


class TestTheSetting:
    def test_it_defaults_to_ten_seconds(self, tmp_path):
        manifest = Manifest.from_raw({}, root=tmp_path, path=tmp_path / "m.yaml", env={})
        assert manifest.get("oracle.chain.kill_after") == 10
        assert ChainSettings.from_manifest(manifest).kill_after == 10
        assert ChainSettings().kill_after == 10

    def test_a_set_bound_is_read(self, tmp_path):
        manifest = Manifest.from_raw({"oracle": {"chain": {"kill_after": 45}}}, root=tmp_path,
                                     path=tmp_path / "m.yaml", env={})
        assert ChainSettings.from_manifest(manifest).kill_after == 45

    @pytest.mark.parametrize("value", [0, -3, True, 1.5, "10", None])
    def test_a_bad_bound_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError, match="kill_after"):
            Manifest.from_raw({"oracle": {"chain": {"kill_after": value}}}, root=tmp_path,
                              path=tmp_path / "m.yaml", env={})

    def test_the_composition_root_passes_it_to_the_end(self, project, monkeypatch):  # noqa: F811
        asked = []

        def end(pid, host, prompts, seams, force_after=None):
            asked.append((pid, host, prompts, force_after))
            return "ended", []

        monkeypatch.setattr(host_close, "end_landed_window", end)
        sid = _sessions(project).start("work").id
        hands, _bind_wait = cli_main._hand_over_hands(_order(root=str(project),
                                                             session_id=sid))
        assert hands.parts.end_window(_order()) == ("ended", [])
        assert asked == [(4242, "h-1", 3, 10)]


# -- D2, ruling 9: the page's confirmed Close is forced too -------------------------


@dataclass
class KillableHost(closehost_tests.FakeHost):
    """close-host's fake Claude, which the SIGKILL seam ends."""

    killed: list = field(default_factory=list)

    def seams(self) -> HostSeams:
        return dataclasses.replace(super().seams(), kill=self.kill)

    def kill(self, pid: int) -> None:
        self.killed.append(pid)

    def is_alive(self, pid: int) -> bool:
        return False if self.killed else super().is_alive(pid)


def _write_project(base, chain: dict | None = None):
    """A project the command runs in, its manifest carrying ``oracle.chain``."""
    root = base / "alpha"
    (root / ".claude").mkdir(parents=True)
    raw = {"version": 1, "project": {"name": "alpha"}}
    if chain is not None:
        raw["oracle"] = {"chain": chain}
    (root / ".claude" / "invariant.yaml").write_text(json.dumps(raw), "utf-8")
    return root


class TestThePagesCloseIsForced:
    def test_close_host_kills_a_claude_still_running_after_the_bound(self):
        fake = KillableHost(exits_after=None)
        lines = closehost.close_host(closehost_tests.request(), fake.seams(),
                                     closehost_tests.unbound, force_after=7)
        assert (fake.signalled, fake.killed) == ([closehost_tests.PID], [closehost_tests.PID])
        assert 7 <= fake.clock < 7 + closehost.KILL_WAIT_SECONDS
        assert any("so it was killed (SIGKILL)" in line for line in lines)
        assert lines[-1] == closehost.OUTCOMES["closed_tab"]

    def test_close_host_never_kills_a_claude_that_exits_on_sigterm(self):
        fake = KillableHost(exits_after=2)
        closehost.close_host(closehost_tests.request(), fake.seams(),
                             closehost_tests.unbound, force_after=7)
        assert (fake.signalled, fake.killed) == ([closehost_tests.PID], [])

    def test_a_failed_check_signals_nothing_even_with_a_bound(self):
        fake = KillableHost(exits_after=None, alive=False)
        with pytest.raises(InvariantError, match="nothing was done"):
            closehost.close_host(closehost_tests.request(), fake.seams(),
                                 closehost_tests.unbound, force_after=7)
        assert (fake.signalled, fake.killed) == ([], [])


class TestTheCommandPassesTheBound:
    @pytest.fixture
    def fake(self, monkeypatch):
        fake = KillableHost(exits_after=None)
        monkeypatch.setattr(cli_main, "_oracle_host_seams", fake.seams)
        monkeypatch.setattr(cli_main, "_oracle_cache",
                            lambda: ScanCache(probe=FakeProbe()))
        return fake

    def argv(self) -> list[str]:
        return ["oracle", "close-host", closehost_tests.HOST, "--pid",
                str(closehost_tests.PID), "--start", closehost_tests.START,
                "--tty", closehost_tests.TTY]

    def test_it_waits_the_projects_kill_after_then_kills(self, fake, tmp_path,
                                                         monkeypatch, capsys):
        monkeypatch.chdir(_write_project(tmp_path, {"kill_after": 7}))
        assert cli_main.main(self.argv()) == 0
        assert (fake.signalled, fake.killed) == ([closehost_tests.PID], [closehost_tests.PID])
        assert 7 <= fake.clock < 7 + closehost.KILL_WAIT_SECONDS
        out = capsys.readouterr().out
        assert "still running 7 s after it was asked to end, so it was killed" in out

    def test_outside_a_project_the_bound_is_the_default(self, fake, tmp_path,
                                                        monkeypatch):
        bare = tmp_path / "bare"
        bare.mkdir()
        monkeypatch.chdir(bare)
        assert cli_main.main(self.argv()) == 0
        assert fake.killed == [closehost_tests.PID]
        assert KILL_AFTER <= fake.clock < KILL_AFTER + closehost.KILL_WAIT_SECONDS

    def test_a_manifest_that_does_not_load_signals_nothing(self, fake, tmp_path,
                                                           monkeypatch, capsys):
        monkeypatch.chdir(_write_project(tmp_path, {"kill_after": 0}))
        assert cli_main.main(self.argv()) != 0
        assert "kill_after" in capsys.readouterr().err
        assert (fake.signalled, fake.killed) == ([], [])
