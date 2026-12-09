"""ADR-042 increment 6: the reaper (D5, DEC_ADR_042_I6).

A step of the oracle's watcher, after the chain step, ends a Claude invariant
launched in one of its own tmux sessions once its invariant session is torn
down or abandoned and nothing keeps the window: not the person's typing after
the end (ruling 3), not the waiting window (ADR-038 ruling 9), not
``--keep-open`` or, for a torn-down session, ``oracle.chain.end_window``. An
abandoned session's window is always reaped unless the person typed into it
after the abandon, and a window whose session is no longer on record is kept
(ruling 10). A Claude in a Terminal window, or in a tmux session invariant did
not name, is never a candidate (ruling 4), and every doubt keeps the window.

The parts: the reaper itself (``oracle/reaper``: the candidates, the
judgement, the read of the record, the step), its tmux port's adapter
(``hosts/tmux.TmuxSessions``), its end's adapter (``cli/host_close.ReapEnder``),
the watcher's step and the CLI's composition. Nothing here starts tmux or
signals a process: every port is a fake, a recorder or an injected runner.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from test_adr_038_inc1 import (  # noqa: F401 - project is a fixture
    Facts,
    _domain,
    _sessions,
    project,
)
from test_adr_042_inc1 import Clock
from test_adr_042_inc1 import _seams as _host_seams
from test_adr_042_inc4 import _tmux
from test_oracle_watcher import make_watcher, one_project  # noqa: F401 - a fixture

from invariant.cli import host_close
from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.manifest import Manifest
from invariant.core.store import JsonStore
from invariant.domains.session import LandingStamp
from invariant.hosts import tmux
from invariant.oracle import reaper
from invariant.oracle.attention import AttentionStore
from invariant.oracle.chain import KILL_AFTER
from invariant.oracle.reaper import (
    Ending,
    Reaper,
    Window,
    candidates,
    judge,
    read_ending,
)
from invariant.oracle.scan import PID_ATTENTION, PID_ATTENTION_PS, PID_BOTH, PID_RECORD
from invariant.oracle.signals import TURN_BUSY, TURN_IDLE
from invariant.oracle.watcher import TickResult

NOW = 1_800_000_000.0
#: When the session ended: well past the reaper's grace.
ENDED_AT = NOW - 3600
NAME = "invariant-demo-1209-0930"
TTY = "ttys012"
KEY = "/state/demo"
ROOT = "/work/demo"
SID = "s-ended-1"
HID = "h-window-1"
PID = 4242
START = "Wed Dec  9 09:30:00 2026"


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def _window(**changes) -> Window:
    fields = {"project": KEY, "root": ROOT, "project_name": "demo", "session": SID,
              "host": HID, "pid": PID, "start": START, "tty": TTY, "attach": NAME,
              "row": f"{KEY}|host:{HID}"}
    fields.update(changes)
    return Window(**fields)


def _landing(**changes) -> dict:
    fields = {"at": ENDED_AT, "host": HID, "prompts": 3, "background": [], "carrier": None,
              "exit": "scheduled", "wait": 600, "outcome": "failed", "outcome_at": ENDED_AT}
    fields.update(changes)
    return fields


def _ending(landing=None, **changes) -> Ending:
    fields = {"ended": True, "abandoned": False, "landing": landing, "heartbeat": ENDED_AT,
              "end_window": "chained", "chained": True, "kill_after": 10.0}
    fields.update(changes)
    return Ending(**fields)


def _attention(prompts=3, prompted=None) -> dict:
    return {"host_session_id": HID, "pid": PID, "prompts": prompts,
            "prompted": _iso(ENDED_AT - 120) if prompted is None else prompted}


# -- the judgement ----------------------------------------------------------------------------


class TestTheJudgementOfALanding:
    """A final landing names the window's host: the project's own end decides."""

    def test_an_end_that_failed_is_reaped_with_the_landings_stamp(self):
        verdict = judge(_window(), _attention(), _ending(_landing()), NOW)
        assert verdict.reap is True and verdict.prompts == 3
        assert "failed" in verdict.why

    @pytest.mark.parametrize("outcome", ["failed", "unread", "ended"])
    def test_an_end_that_did_not_happen_is_reaped(self, outcome):
        assert judge(_window(), _attention(), _ending(_landing(outcome=outcome)), NOW).reap

    def test_a_window_its_teardown_could_not_name_is_reaped(self):
        landing = _landing(exit="no_closer", outcome=None)
        assert judge(_window(), _attention(), _ending(landing), NOW).reap

    @pytest.mark.parametrize("exit_", ["kept_open", "off", "not_chained", None])
    def test_a_landing_that_kept_its_window_keeps_it(self, exit_):
        verdict = judge(_window(), _attention(), _ending(_landing(exit=exit_)), NOW)
        assert verdict.reap is False and "kept" in verdict.why

    @pytest.mark.parametrize("outcome", ["users", "asked", "withheld", "unbound", "ongoing"])
    def test_an_outcome_that_keeps_the_window_keeps_it(self, outcome):
        verdict = judge(_window(), _attention(), _ending(_landing(outcome=outcome)), NOW)
        assert verdict.reap is False and outcome in verdict.why

    def test_the_hand_over_owns_the_window_until_its_wait_and_the_grace_have_passed(self):
        landing = _landing(outcome=None, at=NOW - 600, wait=600)
        assert judge(_window(), _attention(), _ending(landing), NOW).reap is False
        later = NOW + reaper.REAP_GRACE_SECONDS
        assert judge(_window(), _attention(), _ending(landing), later).reap is True

    def test_a_landing_with_no_time_is_a_doubt(self):
        landing = _landing(outcome=None, at=None)
        assert judge(_window(), _attention(), _ending(landing), NOW).reap is False

    def test_an_unreadable_stamp_keeps_the_window(self):
        verdict = judge(_window(), _attention(), _ending(_landing(prompts=None)), NOW)
        assert verdict.reap is False and "stamp" in verdict.why

    def test_a_prompt_above_the_stamp_is_the_persons(self):
        verdict = judge(_window(), _attention(prompts=4), _ending(_landing()), NOW)
        assert verdict.reap is False and "typed" in verdict.why

    def test_no_attention_record_is_a_doubt(self):
        assert judge(_window(), None, _ending(_landing()), NOW).reap is False

    def test_a_record_with_no_count_counts_from_nothing(self):
        verdict = judge(_window(), {"prompts": None}, _ending(_landing(prompts=0)), NOW)
        assert verdict.reap is True and verdict.prompts == 0


class TestTheJudgementOfAnAbandon:
    """An abandoned session with no landing for the host: always reaped
    (ruling 10), unless the person typed into it after the abandon."""

    @pytest.mark.parametrize("end_window", ["off", "chained", "all", "some"])
    @pytest.mark.parametrize("chained", [True, False])
    def test_it_is_reaped_queued_or_not_whatever_end_window_says(self, end_window, chained):
        ending = _ending(abandoned=True, end_window=end_window, chained=chained)
        verdict = judge(_window(), _attention(prompts=5), ending, NOW)
        assert verdict.reap is True and verdict.prompts == 5
        assert "abandoned" in verdict.why

    def test_a_landing_for_another_host_is_no_landing_for_this_one(self):
        ending = _ending(_landing(host="h-later", outcome="users"), abandoned=True,
                         end_window="off")
        assert judge(_window(), _attention(), ending, NOW).reap is True

    @pytest.mark.parametrize("end_window", ["off", "chained", "all"])
    def test_a_prompt_begun_after_the_abandon_is_the_persons(self, end_window):
        ending = _ending(abandoned=True, end_window=end_window, chained=False)
        verdict = judge(_window(), _attention(prompted=_iso(ENDED_AT + 60)), ending, NOW)
        assert verdict.reap is False and "after its session was abandoned" in verdict.why

    @pytest.mark.parametrize("beat", [None, 0.0])
    def test_an_unreadable_time_of_the_abandon_keeps_it(self, beat):
        ending = _ending(abandoned=True, end_window="off", heartbeat=beat)
        verdict = judge(_window(), _attention(), ending, NOW)
        assert verdict.reap is False and "abandoned cannot be read" in verdict.why

    @pytest.mark.parametrize("prompted", ["", "not a time", 12])
    def test_an_unreadable_prompt_time_keeps_it(self, prompted):
        ending = _ending(abandoned=True, end_window="off")
        assert judge(_window(), {"prompts": 2, "prompted": prompted}, ending, NOW).reap is False

    def test_an_abandon_moments_ago_waits_for_the_grace(self):
        ending = _ending(abandoned=True, end_window="off", heartbeat=NOW - 5)
        verdict = judge(_window(), _attention(prompted=_iso(NOW - 600)), ending, NOW)
        assert verdict.reap is False and "moments ago" in verdict.why

    def test_no_attention_record_keeps_it(self):
        assert judge(_window(), None, _ending(abandoned=True, end_window="off"), NOW).reap is False

    def test_no_record_keeps_the_window_whatever_end_window_would_say(self):
        verdict = judge(_window(), _attention(), None, NOW)
        assert verdict.reap is False and "no record" in verdict.why


class TestTheJudgementOfATeardownWithNoLanding:
    """A torn-down session with no landing for the host (a teardown with work
    open, or an earlier window): the project's end_window decides."""

    def test_a_chained_one_is_reaped_with_the_windows_count(self):
        verdict = judge(_window(), _attention(prompts=5), _ending(), NOW)
        assert verdict.reap is True and verdict.prompts == 5

    def test_a_landing_for_another_host_is_no_landing_for_this_one(self):
        ending = _ending(_landing(host="h-later", outcome="users"))
        assert judge(_window(), _attention(), ending, NOW).reap is True

    def test_end_window_off_keeps_every_window(self):
        verdict = judge(_window(), _attention(), _ending(end_window="off"), NOW)
        assert verdict.reap is False and "off" in verdict.why

    def test_a_session_no_queue_entry_names_is_kept_under_chained(self):
        verdict = judge(_window(), _attention(), _ending(chained=False), NOW)
        assert verdict.reap is False and "chained" in verdict.why

    def test_end_window_all_reaps_an_unchained_one(self):
        ending = _ending(end_window="all", chained=False)
        assert judge(_window(), _attention(), ending, NOW).reap is True

    def test_an_unknown_end_window_is_a_doubt(self):
        assert judge(_window(), _attention(), _ending(end_window="some"), NOW).reap is False

    @pytest.mark.parametrize("beat", [None, 0.0])
    def test_no_time_of_the_end_is_a_doubt(self, beat):
        assert judge(_window(), _attention(), _ending(heartbeat=beat), NOW).reap is False

    def test_an_end_moments_ago_waits_for_the_grace(self):
        ending = _ending(heartbeat=NOW - 5)
        verdict = judge(_window(), _attention(prompted=_iso(NOW - 600)), ending, NOW)
        assert verdict.reap is False and "moments ago" in verdict.why

    def test_a_prompt_begun_after_the_end_is_the_persons(self):
        verdict = judge(_window(), _attention(prompted=_iso(ENDED_AT + 60)), _ending(), NOW)
        assert verdict.reap is False and "after its session ended" in verdict.why

    @pytest.mark.parametrize("prompted", ["", "not a time", 12])
    def test_an_unreadable_prompt_time_is_a_doubt(self, prompted):
        attention = {"prompts": 2, "prompted": prompted}
        assert judge(_window(), attention, _ending(), NOW).reap is False

    def test_a_naive_prompt_time_reads_as_utc(self):
        naive = datetime.fromtimestamp(ENDED_AT - 60, timezone.utc).replace(tzinfo=None)
        attention = {"prompts": 2, "prompted": naive.isoformat()}
        assert judge(_window(), attention, _ending(), NOW).reap is True

    def test_no_attention_record_is_a_doubt(self):
        assert judge(_window(), None, _ending(), NOW).reap is False


class TestTheJudgementOfARecord:
    def test_no_record_keeps_the_window(self):
        verdict = judge(_window(), _attention(), None, NOW)
        assert verdict.reap is False and "no record" in verdict.why

    def test_a_session_live_again_keeps_it(self):
        verdict = judge(_window(), _attention(), _ending(ended=False), NOW)
        assert verdict.reap is False and "live" in verdict.why


# -- the candidates ---------------------------------------------------------------------------


def _host(**changes) -> dict:
    fields = {"host_session_id": HID, "current": True, "pid": PID, "alive": True,
              "pid_source": PID_RECORD, "process_start": START, "tty": TTY,
              "unverified": None, "attach": NAME, "attention": _attention()}
    fields.update(changes)
    return fields


def _row(host=None, **changes) -> dict:
    fields = {"kind": "host", "project": KEY, "project_name": "demo", "root": ROOT,
              "session_id": None, "previous_session": SID, "claimed_elsewhere": None,
              "turn_state": TURN_IDLE, "path": None, "hosts": [host or _host()]}
    fields.update(changes)
    return fields


def _doc(*rows) -> dict:
    return {"now": NOW, "projects": [{"project": {"key": KEY, "name": "demo", "root": ROOT},
                                      "rows": list(rows)}]}


class TestTheCandidates:
    def test_an_idle_orphan_of_an_ended_session_in_an_invariant_tmux_session(self):
        found = candidates(_doc(_row()))
        assert found == [(_window(), _attention())]

    @pytest.mark.parametrize("source", [PID_RECORD, PID_BOTH, PID_ATTENTION_PS])
    def test_a_pid_the_process_table_vouches_for(self, source):
        assert len(candidates(_doc(_row(_host(pid_source=source))))) == 1

    @pytest.mark.parametrize("changes", [
        {"kind": "session", "session_id": SID},
        {"previous_session": None},
        {"claimed_elsewhere": "other"},
        {"turn_state": TURN_BUSY},
        {"hosts": []},
    ])
    def test_a_row_that_is_not_one_is_left(self, changes):
        assert candidates(_doc(_row(**changes))) == []

    @pytest.mark.parametrize("changes", [
        {"alive": None}, {"alive": False}, {"pid": None}, {"pid": True}, {"pid": 0},
        {"process_start": None}, {"tty": None}, {"attach": None}, {"attach": ""},
        {"unverified": "start"}, {"pid_source": PID_ATTENTION}, {"pid_source": "conflict"},
        {"host_session_id": None},
    ])
    def test_a_host_that_is_not_one_is_left(self, changes):
        assert candidates(_doc(_row(_host(**changes)))) == []

    def test_an_attention_record_that_is_not_a_document_is_none(self):
        assert candidates(_doc(_row(_host(attention="x")))) == [(_window(), None)]

    def test_a_project_without_rows_is_nothing(self):
        assert candidates({"projects": [{"project": {}}]}) == []


# -- the step ---------------------------------------------------------------------------------


class Windows:
    """The reaper's tmux port: what is attachable, and each close asked."""

    def __init__(self, live=None, closes=True, raises=None, close_raises=None):
        self.live = {TTY: NAME} if live is None else live
        self.closes, self.raises, self.close_raises = closes, raises, close_raises
        self.asked = 0
        self.closed: list[str] = []

    def attachable(self):
        self.asked += 1
        if self.raises is not None:
            raise self.raises
        return dict(self.live)

    def close(self, name):
        self.closed.append(name)
        if self.close_raises is not None:
            raise self.close_raises
        return self.closes


class Ender:
    def __init__(self, outcome="ended", raises=None):
        self.outcome, self.raises = outcome, raises
        self.calls: list[tuple] = []

    def end(self, window, prompts, force_after):
        self.calls.append((window, prompts, force_after))
        if self.raises is not None:
            raise self.raises
        return self.outcome, ["asked Claude (process 4242) to end; it exited after 0.2 s",
                              ("Claude ended; its window closes itself, as a window "
                               "invariant launched does.")]


def _reaper(windows=None, ender=None, ending=None, audit=None, raises=None):
    audit = audit if audit is not None else []

    def read(root, session):
        if raises is not None:
            raise raises
        return ending if ending is not None else _ending(_landing())

    def record(line):
        if isinstance(audit, Exception):
            raise audit
        audit.append(line)

    return Reaper(windows or Windows(), ender or Ender(), record, ending=read), audit


class TestTheStep:
    def test_no_candidate_asks_tmux_nothing(self):
        windows = Windows()
        step, _ = _reaper(windows)
        assert step.step(_doc(_row(turn_state=TURN_BUSY)), NOW) == []
        assert windows.asked == 0

    def test_a_reaped_window_is_ended_then_its_session_closed_and_audited(self):
        windows, ender = Windows(), Ender()
        step, audit = _reaper(windows, ender)
        actions = step.step(_doc(_row()), NOW)
        assert ender.calls == [(_window(), 3, 10.0)]
        assert windows.closed == [NAME]
        assert audit == [{"event": "reap", "kind": "reap", "row": f"{KEY}|host:{HID}",
                          "project": "demo", "session": SID, "host": HID, "window": NAME,
                          "pid": PID, "outcome": "ended", "closed": True}]
        assert [a["action"] for a in actions] == ["reaped"]
        assert actions[0]["project"] == "demo" and NAME in actions[0]["detail"]

    def test_an_abandoned_unqueued_session_is_reaped_under_end_window_off(self):
        windows, ender = Windows(), Ender()
        ending = _ending(abandoned=True, end_window="off", chained=False)
        step, audit = _reaper(windows, ender, ending=ending)
        actions = step.step(_doc(_row()), NOW)
        assert ender.calls == [(_window(), 3, 10.0)] and windows.closed == [NAME]
        assert [a["action"] for a in actions] == ["reaped"]
        assert "abandoned" in actions[0]["detail"] and len(audit) == 1

    def test_a_window_no_longer_in_the_same_session_is_kept(self):
        for live in ({}, {TTY: "invariant-other"}):
            windows, ender = Windows(live=live), Ender()
            step, _ = _reaper(windows, ender)
            assert step.step(_doc(_row()), NOW) == []
            assert ender.calls == []

    def test_a_listing_that_fails_keeps_every_window(self):
        ender = Ender()
        step, _ = _reaper(Windows(raises=OSError("no server")), ender)
        assert step.step(_doc(_row()), NOW) == []
        assert ender.calls == []

    def test_a_record_that_cannot_be_read_keeps_the_window(self):
        ender = Ender()
        step, _ = _reaper(ender=ender, raises=ValueError("broken record"))
        assert step.step(_doc(_row()), NOW) == []
        assert ender.calls == []

    def test_a_kept_window_is_neither_ended_nor_audited(self):
        ender = Ender()
        step, audit = _reaper(ender=ender, ending=_ending(_landing(outcome="withheld")))
        assert step.step(_doc(_row()), NOW) == []
        assert ender.calls == [] and audit == []

    def test_an_end_that_fails_leaves_the_tmux_session(self):
        windows = Windows()
        step, audit = _reaper(windows, Ender(outcome="failed"))
        actions = step.step(_doc(_row()), NOW)
        assert windows.closed == []
        assert audit[0]["outcome"] == "failed" and audit[0]["closed"] is False
        assert [a["action"] for a in actions] == ["not reaped"]

    def test_an_end_that_raises_is_a_failure(self):
        step, audit = _reaper(ender=Ender(raises=RuntimeError("ps failed")))
        actions = step.step(_doc(_row()), NOW)
        assert audit[0]["outcome"] == "failed"
        assert "ps failed" in actions[0]["detail"]

    def test_a_close_that_raises_is_not_closed(self):
        step, audit = _reaper(Windows(close_raises=OSError("gone")))
        step.step(_doc(_row()), NOW)
        assert audit[0]["closed"] is False

    def test_a_session_already_gone_is_not_closed(self):
        step, audit = _reaper(Windows(closes=False))
        actions = step.step(_doc(_row()), NOW)
        assert audit[0]["closed"] is False and actions[0]["action"] == "reaped"

    def test_an_audit_that_cannot_be_written_does_not_stop_the_step(self):
        step, _ = _reaper(audit=OSError("read-only"))
        assert [a["action"] for a in step.step(_doc(_row()), NOW)] == ["reaped"]

    def test_a_window_asked_once_rests_before_it_is_asked_again(self):
        ender = Ender(outcome="failed")
        step, _ = _reaper(ender=ender)
        step.step(_doc(_row()), NOW)
        step.step(_doc(_row()), NOW + reaper.RETRY_SECONDS - 1)
        assert len(ender.calls) == 1
        step.step(_doc(_row()), NOW + reaper.RETRY_SECONDS)
        assert len(ender.calls) == 2

    def test_the_bound_is_the_projects_kill_after(self):
        ender = Ender()
        step, _ = _reaper(ender=ender, ending=_ending(_landing(), kill_after=30.0))
        step.step(_doc(_row()), NOW)
        assert ender.calls[0][2] == 30.0


# -- what the record says ---------------------------------------------------------------------


def _ended(root, state, landing=None):
    """A session of the project at ``root`` taken to ``state``: abandoned from
    where it started, or torn down after a forced walk to its merge."""
    sessions = _sessions(root)
    session = sessions.start("reap-me")
    if state == "abandoned":
        sessions.transition(session.id, "abandoned", force=True, reason="test fixture")
        return session.id
    for to in ("isolated", "working", "reviewed", "merged"):
        sessions.transition(session.id, to, force=True, reason="test fixture")
    sessions.teardown(session.id, landing=landing)
    return session.id


class TestTheRead:
    def test_no_record_is_none(self, project):  # noqa: F811
        assert read_ending(str(project), "nobody") is None

    def test_a_live_session_has_not_ended(self, project):  # noqa: F811
        session = _sessions(project).start("still-here")
        ending = read_ending(str(project), session.id)
        assert ending.ended is False and ending.landing is None

    def test_a_torn_down_session_carries_its_landing_and_the_settings(self, project):  # noqa: F811
        stamp = LandingStamp(prompts=2, background=(), exit="scheduled", wait=600)
        sid = _ended(project, "torn_down", landing=stamp)
        ending = read_ending(str(project), sid)
        assert ending.ended is True and ending.abandoned is False
        assert ending.landing["exit"] == "scheduled" and ending.landing["prompts"] == 2
        assert ending.heartbeat and ending.heartbeat > 0
        assert ending.end_window == "chained" and ending.chained is False
        assert ending.kill_after == float(KILL_AFTER)

    def test_an_abandoned_session_has_ended_with_no_landing(self, project):  # noqa: F811
        ending = read_ending(str(project), _ended(project, "abandoned"))
        assert ending.ended is True and ending.abandoned is True
        assert ending.landing is None
        assert ending.heartbeat and ending.heartbeat > 0

    def test_a_session_a_queue_entry_names_is_chained(self, project):  # noqa: F811
        sid = _ended(project, "torn_down")
        domain = _domain(project)
        entry = domain.add("the work")
        domain.mark(entry.id, "started", session=sid)
        assert read_ending(str(project), sid).chained is True

    def test_an_abandoned_sessions_queue_is_never_read(self, project, monkeypatch):  # noqa: F811
        sid = _ended(project, "abandoned")
        domain = _domain(project)
        entry = domain.add("the work")
        domain.mark(entry.id, "started", session=sid)

        def unread(manifest):
            raise AssertionError("an abandoned session's queue was read")

        monkeypatch.setattr(reaper, "queue_path", unread)
        ending = read_ending(str(project), sid)
        assert ending.abandoned is True and ending.chained is False

    def test_a_queue_that_cannot_be_read_is_not_chained(self, project, monkeypatch):  # noqa: F811
        sid = _ended(project, "torn_down")

        def broken(manifest):
            raise OSError("unreadable")

        monkeypatch.setattr(reaper, "queue_path", broken)
        assert read_ending(str(project), sid).chained is False

    def test_the_settings_are_the_projects(self, project, monkeypatch):  # noqa: F811
        sid = _ended(project, "abandoned")
        manifest = Manifest.locate(project)
        real = manifest.get
        values = {"oracle.chain.end_window": "off", "oracle.chain.kill_after": 30}
        monkeypatch.setattr(Manifest, "get",
                            lambda self, key, *a: values[key] if key in values else real(key, *a))
        ending = read_ending(str(project), sid)
        assert ending.end_window == "off" and ending.chained is False
        assert ending.kill_after == 30.0


# -- hosts/tmux: the reaper's port ------------------------------------------------------------


class TestTheTmuxSessions:
    def test_attachable_is_the_panes_answer(self):
        from test_adr_042_inc4 import PANES

        runner, run = _tmux((0, PANES, ""))
        assert tmux.TmuxSessions(tmux.TmuxPanes(runner)).attachable() == {TTY: NAME}
        assert run.calls[0][1:] == ["list-panes", "-a", "-F", tmux.PANE_FORMAT]

    def test_close_ends_the_one_session_by_its_exact_name(self):
        runner, run = _tmux((0, "", ""))
        assert tmux.TmuxSessions(tmux.TmuxPanes(runner)).close(NAME) is True
        assert run.calls[0][1:] == ["kill-session", "-t", f"={NAME}"]

    def test_a_session_tmux_does_not_have_is_not_closed(self):
        runner, _ = _tmux((1, "", f"can't find session: {NAME}"))
        assert tmux.TmuxSessions(tmux.TmuxPanes(runner)).close(NAME) is False

    @pytest.mark.parametrize("name", ["my-own", "invariant-", "", "invariant"])
    def test_a_session_invariant_did_not_name_is_never_touched(self, name):
        runner, run = _tmux((0, "", ""))
        assert tmux.TmuxSessions(tmux.TmuxPanes(runner)).close(name) is False
        assert run.calls == []

    def test_no_tmux_or_tmux_that_cannot_run_closes_nothing(self):
        assert tmux.TmuxSessions(tmux.TmuxPanes(_tmux(found=None)[0])).close(NAME) is False
        broken, _ = _tmux(raises=OSError("exec format error"))
        assert tmux.TmuxSessions(tmux.TmuxPanes(broken)).close(NAME) is False

    def test_it_makes_its_own_panes_by_default(self):
        assert isinstance(tmux.TmuxSessions().panes, tmux.TmuxPanes)


# -- cli/host_close: the reaper's end ---------------------------------------------------------


def _attention_of(records):
    return lambda state_root: lambda host_id: records.get((state_root, host_id))


class TestTheReapEnder:
    def _ender(self, facts=None, records=None, signals=None, clock=None):
        clock = clock or Clock()
        seams = _host_seams(clock, signals=signals)
        if facts is not None:
            seams.facts = lambda pid: facts
        records = records if records is not None else {(KEY, HID): {"prompts": 3}}
        return host_close.ReapEnder(seams, attention=_attention_of(records))

    def test_the_same_claude_is_ended_against_the_stamp(self):
        signals = []
        ender = self._ender(facts=Facts(start=START, tty=TTY), signals=signals)
        outcome, lines = ender.end(_window(), 3, 10.0)
        assert outcome == host_close.ENDED and signals == [("TERM", PID)]
        assert lines[-1].startswith("Claude ended; its window closes itself")

    @pytest.mark.parametrize("facts", [None, Facts(is_host=False, start=START, tty=TTY),
                                       Facts(start="another", tty=TTY),
                                       Facts(start=START, tty="ttys099")])
    def test_another_process_than_the_scan_saw_is_left(self, facts):
        signals = []
        ender = self._ender(signals=signals)
        ender.host.facts = lambda pid: facts
        outcome, lines = ender.end(_window(), 3, 10.0)
        assert outcome == host_close.FAILED and signals == []
        assert "nothing was ended" in lines[0]

    def test_a_prompt_since_the_stamp_is_the_persons(self):
        signals = []
        ender = self._ender(facts=Facts(start=START, tty=TTY), signals=signals,
                            records={(KEY, HID): {"prompts": 4}})
        assert ender.end(_window(), 3, 10.0)[0] == host_close.USERS
        assert signals == []

    def test_the_attention_reader_reads_under_the_state_root(self, tmp_path):
        AttentionStore(JsonStore(tmp_path)).prompt(HID)
        read = host_close.attention_reader(tmp_path)
        assert read(HID)["prompts"] == 1
        assert read("h-nobody") is None

    def test_by_default_it_reads_the_records_under_the_windows_state_root(self, tmp_path):
        AttentionStore(JsonStore(tmp_path)).prompt(HID)
        signals = []
        ender = host_close.ReapEnder(_host_seams(Clock(), signals=signals))
        ender.host.facts = lambda pid: Facts(start=START, tty=TTY)
        assert ender.end(_window(project=str(tmp_path)), 1, 10.0)[0] == host_close.ENDED

    def test_window_seams_share_the_reader(self, tmp_path):
        AttentionStore(JsonStore(tmp_path)).prompt(HID)
        assert host_close.window_seams(tmp_path).attention(HID)["prompts"] == 1


# -- the watcher's step -----------------------------------------------------------------------


class Recorded:
    def __init__(self, actions=None):
        self.documents = []
        self.actions = actions if actions is not None else []

    def step(self, document, now):
        self.documents.append((document, now))
        return list(self.actions)


@pytest.mark.usefixtures("one_project")
class TestTheWatcher:
    def test_the_reaper_runs_on_the_ticks_document(self):
        reaped = Recorded([{"project": "alpha", "action": "reaped", "detail": "x"}])
        result = make_watcher(clock=lambda: NOW, reaper=reaped).tick()
        assert reaped.documents == [(result.document, NOW)]
        assert result.reaped == reaped.actions
        assert result.to_dict()["reaped"] == reaped.actions

    def test_no_reaper_reaps_nothing(self):
        result = make_watcher(clock=lambda: NOW).tick()
        assert result.reaped == [] and result.to_dict()["reaped"] == []


# -- the CLI ----------------------------------------------------------------------------------


class TestTheCommand:
    def test_the_tick_prints_each_reap(self):
        result = TickResult(document={"projects": []}, reaped=[
            {"project": "demo", "action": "reaped", "detail": f"the window {NAME}"}])
        lines = cli_main._oracle_tick_lines(result)
        assert f"  REAP  demo  reaped: the window {NAME}" in lines

    def test_watch_runs_the_reaper_and_says_what_it_did(self, one_project, monkeypatch,  # noqa: F811
                                                        capsys):
        from test_oracle_scan import FakeProbe

        from invariant.oracle.scan import ScanCache

        reaped = Recorded([{"project": "alpha", "action": "reaped", "detail": "x"}])
        monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache(probe=FakeProbe()))
        monkeypatch.setattr(cli_main, "_oracle_reaper", lambda index: reaped)
        monkeypatch.chdir(one_project.root.parent)
        assert main(["oracle", "watch", "--once", "--no-chain", "--json"]) == 0
        body = json.loads(capsys.readouterr().out)
        assert body["reaped"] == reaped.actions
        assert len(reaped.documents) == 1

    def test_the_real_reaper_is_composed_of_the_hosts_ports(self, tmp_path):
        from invariant.oracle.index import ProjectIndex

        built = cli_main._real_oracle_reaper(ProjectIndex(tmp_path))
        assert isinstance(built, Reaper)
        assert isinstance(built.windows, tmux.TmuxSessions)
        assert isinstance(built.ender, host_close.ReapEnder)
        built.audit({"event": "reap"})
        lines = (tmp_path / "web" / "actions.log").read_text().splitlines()
        assert json.loads(lines[-1])["event"] == "reap"

    def test_the_seam_answers_the_real_one(self, tmp_path, monkeypatch):
        from invariant.oracle.index import ProjectIndex

        monkeypatch.setattr(cli_main, "_real_oracle_reaper", lambda index: ("real", index))
        index = ProjectIndex(tmp_path)
        assert cli_main._oracle_reaper(index) == ("real", index)
