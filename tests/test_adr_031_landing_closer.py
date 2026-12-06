"""ADR-031 D4 and D5, as amended by D15 and ADR-038 D6: ending a landed window.

Since ADR-031 increment 6 (ruling 14, :need:`DEC_ADR_031_D15`) a landed
window is ended the way a handoff does: the stamp and the window's attention
record read once, the same ``claude`` ended unless the person typed since the
landing. Since ADR-038 increment 1 the hand-over asks it once its successor is
bound (``end_landed_window``), and the closer's own detached mode is gone. The
background ledger, the carrier and the turn decide nothing, and ``ongoing`` is
never answered: ``users``, ``unread``, ``ended`` or ``failed``. Every host fact
and effect here is a fake: nothing is signalled and no tab is closed.
"""

from __future__ import annotations

import subprocess
import sys

import pytest

from invariant.cli import host_close
from invariant.cli.host_close import (
    LANDING_CLOSERS,
    ClaudeCodeLandingCloser,
    DetachedCloser,
    WindowSeams,
    end_landed_window,
    landing_closer,
    main,
)
from invariant.hosts import claude_code_launch as launch
from invariant.hosts.claude_code import HOST_KIND
from invariant.oracle.closehost import HostSeams

HOST = "host-aaaa-bbbb-cccc"
PID = 4242
START = "2026-11-25T10:00:00"
TTY = "ttys004"
DELAY = launch.CLOSE_DELAY_SECONDS


class World:
    """The window's facts over a fake clock, and what the closer did to it."""

    def __init__(self, *, stamp_prompts=2, background=(), carrier=None, wait=600,
                 prompts=2, ledger=(), turn="ended", waiting=None, status="idle"):
        self.landing = {"host": HOST, "prompts": stamp_prompts,
                        "background": list(background) if background is not None else None,
                        "carrier": carrier, "exit": "scheduled", "wait": wait,
                        "outcome": None}
        self.prompts = prompts
        self.ledger = list(ledger)
        self.turn = turn
        self.waiting = waiting
        self.status = status
        self.now = 0.0
        self.sleeps: list[float] = []
        self.alive = True
        self.facts = launch.ProcessFacts(is_host=True, start=START, tty=TTY)
        self.terminated: list[int] = []
        self.closed: list[str] = []
        self.written: list[str] = []
        self.attention_error: Exception | None = None
        self.records_read = 0
        #: Called at each look (attention read) with the look's number, to move the world.
        self.on_look = None
        self.looks = 0
        self.terminate_error: Exception | None = None

    def attention(self, host_id):
        assert host_id == HOST
        self.looks += 1
        if self.on_look is not None:
            self.on_look(self, self.looks)
        if self.attention_error is not None:
            raise self.attention_error
        if self.prompts is ...:
            return None
        return {"host_session_id": HOST, "prompts": self.prompts, "turn": self.turn,
                "waiting": self.waiting,
                "background": {t: {"kind": "agent", "since": "x"} for t in self.ledger}
                or None}

    def records(self):
        self.records_read += 1
        return [launch.HostProcessRecord(session_id=HOST, pid=PID, start=START,
                                         status=self.status)]

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds

    def terminate(self, pid):
        if self.terminate_error is not None:
            raise self.terminate_error
        self.terminated.append(pid)
        self.alive = False

    def close_tab(self, tty):
        self.closed.append(tty)
        return ("closed_tab", "")

    def seams(self) -> WindowSeams:
        host = HostSeams(
            records=self.records,
            facts=lambda pid: self.facts,
            alive=lambda pid: self.alive,
            terminate=self.terminate,
            in_terminal=lambda pid: True,
            close_tab=self.close_tab,
            sleep=self.sleep,
            monotonic=lambda: self.now,
        )
        return WindowSeams(host=host, attention=self.attention)

    def run(self) -> str:
        landing = self.landing or {}
        outcome, _lines = end_landed_window(PID, landing.get("host"), landing.get("prompts"),
                                            self.seams())
        return outcome


# -- the outcomes (D15) -------------------------------------------------------------------


class TestEnded:
    def test_an_untouched_window_is_ended_with_no_delay_of_its_own(self):
        """ADR-038 D6: the hand-over has waited for the bind; no delay here."""
        world = World(carrier={"kind": "main"})
        assert world.run() == "ended"
        assert world.terminated == [PID] and world.closed == [TTY]
        assert DELAY not in world.sleeps

    def test_the_count_is_read_twice_the_second_time_just_before_the_signal(self):
        world = World()
        seen = []
        world.on_look = lambda w, look: seen.append((look, list(w.terminated)))
        assert world.run() == "ended"
        assert seen == [(1, []), (2, [])]

    @pytest.mark.parametrize("change", [
        {"background": ["t1", "t2"], "carrier": {"kind": "task", "id": "t1"},
         "ledger": ["t1", "t2"]},
        {"background": ["t1"], "carrier": {"kind": "main"}, "ledger": ["t1"]},
        {"background": ["t1"], "carrier": None, "ledger": ["t1"]},
        {"carrier": {"kind": "main"}, "ledger": ["t5"]},
        {"carrier": {"kind": "main"}, "status": "busy"},
        {"carrier": {"kind": "main"}, "status": None, "turn": "running"},
        {"carrier": {"kind": "main"}, "status": None,
         "waiting": {"kind": "permission", "message": "allow?"}},
    ], ids=["other-work-at-the-landing", "main-beside-an-open-entry", "unknown-carrier",
            "new-work-after", "a-busy-turn", "a-running-turn", "a-permission-prompt"])
    def test_the_ledger_carrier_and_turn_decide_nothing(self, change):
        """BUG_164 to BUG_168: a stale, open or unreported entry no longer holds the window."""
        world = World(**change)
        assert world.run() == "ended"
        assert world.terminated == [PID]
        assert world.records_read == 0

    def test_a_null_background_on_the_stamp_is_no_doubt(self):
        world = World()
        world.landing["background"] = None
        assert world.run() == "ended"

    def test_no_outcome_is_ever_ongoing(self):
        assert "ongoing" not in {World(status="busy", ledger=["t1"], background=["t1"]).run(),
                                 World(prompts=3).run(), World(prompts=...).run()}
        assert not hasattr(host_close, "LOOK_SECONDS")


class TestUsers:
    def test_a_prompt_after_the_landing(self):
        world = World(carrier={"kind": "main"}, prompts=3)
        assert world.run() == "users"
        assert world.terminated == []

    def test_a_prompt_seen_only_just_before_the_signal(self):
        world = World(carrier={"kind": "main"})

        def typed(w, look):
            if look == 2:
                w.prompts = 3

        world.on_look = typed
        assert world.run() == "users"
        assert world.terminated == []


class TestUnread:
    @pytest.mark.parametrize("field", ["prompts", "host"])
    def test_a_null_stamp(self, field):
        world = World(carrier={"kind": "main"})
        world.landing[field] = None
        assert world.run() == "unread"
        assert world.terminated == []

    def test_a_record_that_cannot_be_read(self):
        world = World(carrier={"kind": "main"})
        world.attention_error = ValueError("not a record")
        assert world.run() == "unread"

    def test_a_record_gone(self):
        world = World(carrier={"kind": "main"}, prompts=...)
        assert world.run() == "unread"

    def test_a_record_unreadable_just_before_the_signal(self):
        world = World(carrier={"kind": "main"})

        def broken(w, look):
            if look == 2:
                w.attention_error = OSError("gone")

        world.on_look = broken
        assert world.run() == "unread"
        assert world.terminated == []

    def test_no_final_landing_on_the_record(self):
        world = World(carrier={"kind": "main"})
        world.landing = None
        assert world.run() == "unread"


class TestFailed:
    def test_not_claude_at_the_start(self):
        world = World(carrier={"kind": "main"})
        world.facts = launch.ProcessFacts(is_host=False, start=START, tty=TTY)
        assert world.run() == "failed"
        assert world.looks == 0

    def test_the_process_cannot_be_described(self):
        world = World(carrier={"kind": "main"})
        world.facts = None
        assert world.run() == "failed"

    def test_another_process_before_the_signal(self):
        world = World(carrier={"kind": "main"})

        def reused(w, look):
            if look == 2:
                w.facts = launch.ProcessFacts(is_host=True, start="2026-11-25T11:00:00",
                                              tty=TTY)

        world.on_look = reused
        assert world.run() == "failed"
        assert world.terminated == []

    def test_another_terminal_before_the_signal(self):
        world = World()

        def moved(w, look):
            if look == 2:
                w.facts = launch.ProcessFacts(is_host=True, start=START, tty="ttys099")

        world.on_look = moved
        assert world.run() == "failed"
        assert world.terminated == []

    def test_a_window_gone_before_the_end(self):
        world = World(carrier={"kind": "main"})
        world.alive = False
        assert world.run() == "failed"
        assert world.terminated == []

    def test_the_end_raised(self):
        world = World(carrier={"kind": "main"})
        world.terminate_error = PermissionError("no")
        assert world.run() == "failed"


# -- the process (D4; ADR-038 D1) ---------------------------------------------------------


class TestTheDetachedProcess:
    def test_the_hand_over_starts_session_next_detached(self, monkeypatch):
        started = []

        class Popen:
            def __init__(self, argv, **kwargs):
                started.append((argv, kwargs))

        class Order:
            def argv(self):
                return ["/root", "s1", "4242", "h", "0", "1", "1"]

        monkeypatch.setattr(host_close.subprocess, "Popen", Popen)
        DetachedCloser().hand_over(Order())
        argv, kwargs = started[0]
        assert argv[:3] == [sys.executable, "-m", "invariant.cli.session_next"]
        assert argv[3:] == Order().argv()
        assert kwargs["start_new_session"] is True
        assert kwargs["stdout"] is subprocess.DEVNULL and kwargs["stdin"] is subprocess.DEVNULL

    def test_main_keeps_only_the_handoff_mode(self):
        assert main(["nope"]) == 2
        assert main(["1", "x"]) == 2
        assert main(["landing", "1", "/s", "s1", "1", "60"]) == 2

    def test_the_real_seams_read_the_attention_records(self, tmp_path, monkeypatch):
        from invariant.core.store import JsonStore
        from invariant.oracle.attention import AttentionStore

        store = JsonStore(tmp_path)
        store.ensure_root()
        AttentionStore(store).prompt(HOST)
        monkeypatch.setattr(host_close, "claude_code_seams", lambda: "host seams")
        seams = host_close.window_seams(tmp_path)
        assert seams.host == "host seams"
        assert seams.attention(HOST)["prompts"] == 1
        assert seams.attention("host-nobody") is None


# -- which host the closer ends (D4) ------------------------------------------------------


class Starter:
    def __init__(self, name="claude"):
        self.name = name
        self.orders = []

    def process_name(self, pid):
        return self.name

    def hand_over(self, order):
        self.orders.append(order)


def records_for(*pairs):
    return lambda: [launch.HostProcessRecord(session_id=h, pid=p) for h, p in pairs]


class TestWhichHost:
    def closer(self, env=None, name="claude", records=None):
        return ClaudeCodeLandingCloser(Starter(name),
                                       environ=env if env is not None else {"CLAUDE_PID": "4242"},
                                       records=records or records_for((HOST, PID)))

    def test_its_own_host(self):
        assert self.closer().host_to_end(HOST, None) == (PID, "")

    def test_no_claude_pid(self):
        pid, why = self.closer(env={}).host_to_end(HOST, PID)
        assert pid is None and "CLAUDE_PID is not set" in why

    def test_a_pid_that_is_not_claude(self):
        pid, why = self.closer(name="zsh").host_to_end(HOST, PID)
        assert pid is None and "not claude" in why

    def test_no_process(self):
        pid, why = self.closer(name=None).host_to_end(HOST, PID)
        assert pid is None and "no running process" in why

    def test_another_host_sessions_window(self):
        pid, why = self.closer(records=records_for(("host-other", PID))).host_to_end(HOST, PID)
        assert pid is None and "another" in why

    def test_no_record_but_its_own_attention_names_it(self):
        closer = self.closer(records=records_for(("host-other", 1)))
        assert closer.host_to_end(HOST, PID) == (PID, "")
        assert closer.host_to_end(HOST, 7)[0] is None

    def test_records_that_cannot_be_read(self):
        def broken():
            raise FileNotFoundError("no sessions directory")

        assert self.closer(records=broken).host_to_end(HOST, PID) == (PID, "")
        assert self.closer(records=broken).host_to_end(HOST, None)[0] is None

    def test_schedule_goes_through_the_starter(self):
        closer = self.closer()
        order = object()
        closer.schedule(order)
        assert closer.starter.orders == [order]

    def test_the_registry(self):
        assert LANDING_CLOSERS[HOST_KIND] is ClaudeCodeLandingCloser
        assert isinstance(landing_closer(HOST_KIND, Starter()), ClaudeCodeLandingCloser)
        assert landing_closer("another", Starter()) is None

    def test_the_real_records_reader_is_claude_codes_probe(self, monkeypatch):
        seen = []
        monkeypatch.setattr(launch.ClaudeCodeProbe, "host_processes",
                            lambda self: seen.append(True) or [])
        closer = ClaudeCodeLandingCloser(Starter(), environ={"CLAUDE_PID": "4242"})
        assert closer.host_to_end(HOST, None)[0] is None
        assert seen == [True]
