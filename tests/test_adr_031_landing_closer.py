"""ADR-031 increment 1, D4 and D5: the landing closer, ``cli/host_close``'s landing mode.

The closer waits at least ``CLOSE_DELAY_SECONDS``, then looks every
``LOOK_SECONDS`` until the landing's ``wait`` has passed. It judges the window
with ``signals.turn_state`` over the host's attention record and per-process
record, and writes exactly one outcome: ``users``, ``ongoing``, ``unread``,
``ended`` or ``failed``. Every doubt keeps the window open. Every host fact
and effect here is a fake: nothing is signalled and no tab is closed.
"""

from __future__ import annotations

import subprocess
import sys

import pytest

from invariant.cli import host_close
from invariant.cli.host_close import (
    LANDING_CLOSERS,
    LOOK_SECONDS,
    ClaudeCodeLandingCloser,
    DetachedCloser,
    LandingOrder,
    LandingSeams,
    end_landed_host,
    landing_closer,
    main,
    watch_landing,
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
        self.order = LandingOrder(pid=PID, session_id="s1", state_root="/state",
                                  prompts=stamp_prompts, wait=wait)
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
        self.records_error: Exception | None = None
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
        if self.records_error is not None:
            raise self.records_error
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

    def seams(self) -> LandingSeams:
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
        return LandingSeams(host=host, landing=lambda: self.landing,
                            attention=self.attention, write=self.written.append,
                            wall=lambda: 1_800_000_000.0 + self.now)

    def run(self) -> str:
        outcome, _lines = watch_landing(self.order, self.seams())
        return outcome


# -- the outcomes (D5's table) ------------------------------------------------------------


class TestEnded:
    def test_an_idle_window_with_nothing_else_open_is_ended(self):
        world = World(carrier={"kind": "main"})
        assert world.run() == "ended"
        assert world.terminated == [PID] and world.closed == [TTY]

    def test_the_first_look_waits_the_hook_budget(self):
        world = World(carrier={"kind": "main"})
        world.run()
        assert world.sleeps[0] == DELAY

    def test_a_landing_with_no_entry_open_needs_no_carrier(self):
        assert World(carrier=None).run() == "ended"

    def test_its_carrier_task_is_waited_for(self):
        world = World(background=["t1"], carrier={"kind": "task", "id": "t1"},
                      ledger=["t1"], status="idle")

        def finish(w, look):
            if look == 3:
                w.ledger = []

        world.on_look = finish
        assert world.run() == "ended"
        assert world.sleeps == [DELAY, LOOK_SECONDS, LOOK_SECONDS]

    def test_the_turn_that_relays_the_report_is_waited_for(self):
        world = World(carrier={"kind": "main"}, status="busy")

        def settle(w, look):
            if look == 2:
                w.status = "idle"

        world.on_look = settle
        assert world.run() == "ended"

    def test_without_claude_codes_status_the_attention_turn_answers(self):
        world = World(carrier={"kind": "main"}, status=None, turn="running")

        def settle(w, look):
            if look == 2:
                w.turn = "ended"

        world.on_look = settle
        assert world.run() == "ended"

    def test_unreadable_per_process_records_fall_back_to_the_attention_turn(self):
        world = World(carrier={"kind": "main"}, turn="ended")
        world.records_error = ValueError("none in the expected shape")
        assert world.run() == "ended"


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


class TestOngoing:
    def test_other_work_at_the_landing(self):
        world = World(background=["t1", "t2"], carrier={"kind": "task", "id": "t1"},
                      ledger=["t1", "t2"])
        assert world.run() == "ongoing"
        assert world.looks == 0 and world.terminated == []

    def test_main_with_an_entry_open(self):
        assert World(background=["t1"], carrier={"kind": "main"}, ledger=["t1"]).run() \
            == "ongoing"

    def test_an_unknown_carrier_beside_open_work(self):
        assert World(background=["t1"], carrier=None, ledger=["t1"]).run() == "ongoing"

    def test_a_carrier_the_stamp_does_not_hold_is_unknown(self):
        world = World(background=["t1"], carrier={"kind": "task", "id": "t9"}, ledger=["t1"])
        assert world.run() == "ongoing"

    def test_new_work_after_the_landing(self):
        world = World(carrier={"kind": "main"}, ledger=["t5"])
        assert world.run() == "ongoing"

    def test_a_permission_prompt_after_the_landing(self):
        world = World(carrier={"kind": "main"}, status=None,
                      waiting={"kind": "permission", "message": "allow?"})
        assert world.run() == "ongoing"

    def test_the_landings_own_work_not_over_when_wait_runs_out(self):
        world = World(carrier={"kind": "main"}, status="busy", wait=60)
        assert world.run() == "ongoing"
        assert sum(world.sleeps) >= 60 and world.terminated == []

    def test_a_wait_shorter_than_the_delay_still_looks_once(self):
        world = World(carrier={"kind": "main"}, status="busy", wait=5)
        assert world.run() == "ongoing"
        assert world.looks == 1


class TestUnread:
    @pytest.mark.parametrize("field", ["prompts", "background"])
    def test_a_null_stamp(self, field):
        world = World(carrier={"kind": "main"})
        world.landing[field] = None
        assert world.run() == "unread"

    def test_a_null_stamp_on_the_order(self):
        world = World(carrier={"kind": "main"})
        world.order = LandingOrder(pid=PID, session_id="s1", state_root="/s", prompts=None,
                                   wait=600)
        assert world.run() == "unread"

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

    def test_a_landing_with_no_host(self):
        world = World(carrier={"kind": "main"})
        world.landing["host"] = None
        assert world.run() == "unread"


class TestFailed:
    def test_not_claude_at_the_start(self):
        world = World(carrier={"kind": "main"})
        world.facts = launch.ProcessFacts(is_host=False, start=START, tty=TTY)
        assert world.run() == "failed"
        assert world.sleeps == []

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

    def test_a_window_gone_before_the_end(self):
        world = World(carrier={"kind": "main"})
        world.alive = False
        assert world.run() == "failed"

    def test_the_end_raised(self):
        world = World(carrier={"kind": "main"})
        world.terminate_error = PermissionError("no")
        assert world.run() == "failed"


class TestTheOneOutcome:
    def test_it_is_written_once(self):
        world = World(carrier={"kind": "main"}, prompts=5)
        outcome, lines = end_landed_host(world.order, world.seams())
        assert outcome == "users" and world.written == ["users"]
        assert lines

    def test_a_write_that_fails_is_said_and_never_raises(self):
        world = World(carrier={"kind": "main"})
        seams = world.seams()

        def boom(outcome):
            raise OSError("disk full")

        seams.write = boom
        outcome, lines = end_landed_host(world.order, seams)
        assert outcome == "ended"
        assert any("could not be recorded" in line for line in lines)


# -- the order and the process (D4) -------------------------------------------------------


class TestTheOrder:
    def test_it_round_trips_through_argv(self):
        order = LandingOrder(pid=PID, session_id="s1", state_root="/state root", prompts=3,
                             wait=600)
        assert order.argv()[0] == "landing"
        assert LandingOrder.from_argv(order.argv()[1:]) == order

    def test_a_null_stamp_round_trips(self):
        order = LandingOrder(pid=PID, session_id="s1", state_root="/s", prompts=None, wait=1)
        assert LandingOrder.from_argv(order.argv()[1:]).prompts is None

    @pytest.mark.parametrize("argv", [
        [], ["0", "/s", "s1", "1", "60"], ["x", "/s", "s1", "1", "60"],
        ["1", "/s", "s1", "one", "60"], ["1", "/s", "s1", "1", "0"],
        ["1", "", "s1", "1", "60"], ["1", "/s", "../x", "1", "60"],
    ])
    def test_a_bad_one_is_refused(self, argv):
        with pytest.raises(ValueError):
            LandingOrder.from_argv(argv)


class TestTheDetachedProcess:
    def test_it_starts_this_module_in_landing_mode_detached(self, monkeypatch):
        started = []

        class Popen:
            def __init__(self, argv, **kwargs):
                started.append((argv, kwargs))

        monkeypatch.setattr(host_close.subprocess, "Popen", Popen)
        order = LandingOrder(pid=PID, session_id="s1", state_root="/s", prompts=1, wait=60)
        DetachedCloser().close_landing(order)
        argv, kwargs = started[0]
        assert argv[:3] == [sys.executable, "-m", "invariant.cli.host_close"]
        assert argv[3:] == order.argv()
        assert kwargs["start_new_session"] is True
        assert kwargs["stdout"] is subprocess.DEVNULL and kwargs["stdin"] is subprocess.DEVNULL

    def test_main_runs_the_landing_mode(self, capsys):
        world = World(carrier={"kind": "main"})
        code = main(world.order.argv(), landing=lambda order: world.seams())
        assert code == 0
        assert world.written == ["ended"]
        assert "ended" in capsys.readouterr().out

    def test_main_refuses_a_bad_landing_order(self, capsys):
        assert main(["landing", "0", "/s", "s1", "1", "60"],
                    landing=lambda order: pytest.fail("no seams")) == 2
        assert "usage" in capsys.readouterr().err

    def test_main_keeps_the_handoff_mode(self):
        assert main(["nope"]) == 2
        assert main(["1", "x"]) == 2

    def test_the_real_seams_read_the_record_and_write_through_the_domain(self, tmp_path,
                                                                         monkeypatch):
        from invariant.core.store import JsonStore
        from invariant.domains.session import Session
        from invariant.oracle.attention import AttentionStore

        store = JsonStore(tmp_path)
        session = Session(id="s1", name="n", state="torn_down",
                          landing={"host": HOST, "prompts": 0, "background": [],
                                   "carrier": None, "exit": "scheduled", "wait": 60,
                                   "outcome": None, "outcome_at": None, "at": 1.0})
        store.ensure_root()
        store.write("sessions/s1.json", session.to_dict())
        AttentionStore(store).prompt(HOST)
        monkeypatch.setattr(host_close, "claude_code_seams", lambda: "host seams")
        order = LandingOrder(pid=PID, session_id="s1", state_root=str(tmp_path), prompts=0,
                             wait=60)
        seams = host_close.landing_seams(order)
        assert seams.host == "host seams"
        assert seams.landing()["host"] == HOST
        assert seams.attention(HOST)["prompts"] == 1
        assert seams.attention("host-nobody") is None
        seams.write("unread")
        assert JsonStore(tmp_path).read("sessions/s1.json")["landing"]["outcome"] == "unread"


# -- which host the closer ends (D4) ------------------------------------------------------


class Starter:
    def __init__(self, name="claude"):
        self.name = name
        self.orders = []

    def process_name(self, pid):
        return self.name

    def close_landing(self, order):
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
        order = LandingOrder(pid=PID, session_id="s1", state_root="/s", prompts=0, wait=60)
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
