"""ADR-038 increment 2: the oracle only keeps the queue (D7 to D10).

The watcher's chain step launches nothing, pauses nothing and nudges
nothing. It keeps the ledger, the mirror, the user's pause and the usage
hold; it types one line into a waiting window when work is queued (D8),
checks a long-running session's health once (D9) and reopens a crashed
chained window on its own conversation (D10). No test here opens or types
into a window: the hands are recorders.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from chain_shape import as_one

from invariant.cli.main import main
from invariant.core.errors import InvariantError, ManifestError
from invariant.core.manifest import Manifest
from invariant.core.queue import Queue
from invariant.domains.session import REPORT_OUTCOMES
from invariant.hosts import claude_code_launch as launch
from invariant.oracle import chain, chainstep, chainview, panel, signals
from invariant.oracle.chain import Candidate, ChainSettings
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.scan import ROW_SESSION, Row
from invariant.oracle.usage import PlanUsage

NOON = time.mktime((2026, 12, 3, 12, 0, 0, 0, 0, -1))
KEY = "/state/demo"
HOUR = 3600.0


class Hands:
    """What the CLI would have been asked: begin, mark, fail, requeue, type, resume."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.typed_code = "typed"
        self.resume_error: Exception | None = None

    def start(self, key, label, prompt, entry=None):
        self.calls.append(("start", key, label, prompt))
        return {"name": f"demo-{label}", "pid": 4242}

    def begin(self, key, entry, ref):
        self.calls.append(("begin", key, entry, ref))
        return entry or "Q90"

    def mark(self, key, entry, state, session=None, reason=None):
        self.calls.append(("mark", key, entry, state, session, reason))

    def fail(self, key, entry, reason):
        self.calls.append(("fail", key, entry, reason))

    def requeue(self, key, entry, to):
        self.calls.append(("requeue", key, entry, to))

    def nudge(self, tty, text):
        self.calls.append(("type", tty, text))
        return self.typed_code, ""

    def resume(self, key, cwd, host, label, line, entry=None):
        self.calls.append(("resume", key, cwd, host, label, line, entry))
        if self.resume_error is not None:
            raise self.resume_error
        return {"name": f"demo-{label}", "pid": 5151}

    def kinds(self) -> list[str]:
        return [c[0] for c in self.calls]

    def as_hands(self, resume=True, nudge=True) -> ChainHands:
        return ChainHands(start=self.start, begin=self.begin, mark=self.mark, fail=self.fail,
                          requeue=self.requeue, nudge=self.nudge if nudge else None,
                          resume=self.resume if resume else None,
                          close=lambda host: ["closed"])


class Inputs:
    def __init__(self, queue=None, settings=None):
        self.queue = queue if queue is not None else Queue()
        self.ready = []
        self.settings = settings or ChainSettings()


def _queue(*refs, **kw) -> Queue:
    q = Queue()
    for ref in refs:
        q.add(ref, added_by="user", **kw)
    return q


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def _step(home, hands, inputs=None, notifier=None, ends=None, alive=None, usage=None,
          settings=None, **hand_kw):
    holder = {"inputs": inputs or Inputs()}
    step = ChainStep(
        home, hands.as_hands(**hand_kw),
        notifier if notifier is not None else RecordingNotifier(),
        reader=lambda root: holder["inputs"],
        session_end=lambda root, sid: (ends or {}).get(sid, "live"),
        pid_alive=alive or (lambda pid: False),
        log=lambda message: None,
        usage=usage,
        settings=lambda root: settings or ChainSettings(),
        pause=lambda seconds: None,
    )
    return step, holder


def _doc(rows=(), name="demo", root="/work/demo") -> dict:
    return {"projects": [{"project": {"key": KEY, "name": name, "root": root},
                          "rows": list(rows)}]}


def _host(name=None, pid=None, alive=True, hid="h1", tty="ttys009", started=None,
          turn_end=None):
    host = {"host_session_id": hid, "launched_name": name, "pid": pid, "alive": alive,
            "tty": tty, "current": True, "started": started}
    if turn_end is not None:
        host["turn_end"] = turn_end
    return host


def _row(sid="s1", hosts=(), report=None, name="work", worktree=None, last_activity=None):
    row = {"kind": ROW_SESSION, "session_id": sid, "name": name, "state": "working",
           "hosts": list(hosts), "worktree": worktree, "last_activity": last_activity}
    if report is not None:
        row["report"] = report
    return row


def _state(home) -> dict:
    return as_one(json.loads((home / "oracle" / "chain.json").read_text())["projects"][KEY])


def _user_start(step, ref="IDEA_1", entry="Q1", now=NOON):
    return step.start_now(KEY, "demo", "/work/demo", Candidate("queue", ref, entry=entry),
                          ChainSettings(), now)


# -- D7: the step starts nothing, pauses nothing -------------------------------------


class TestTheStepStartsNothing:
    def test_a_free_project_with_a_queued_entry_is_not_started(self, home):
        hands = Hands()
        step, _ = _step(home, hands, Inputs(_queue("IDEA_1")))
        actions = step.step(_doc(), NOON)
        assert "start" not in hands.kinds() and "begin" not in hands.kinds()
        assert _state(home)["current"] is None
        assert all(a["action"] != "started" for a in actions)

    @pytest.mark.parametrize("outcome", ["blocked", "needs-user", "stuck"])
    def test_a_stuck_report_pauses_nothing(self, home, outcome):
        hands = Hands()
        step, _ = _step(home, hands, Inputs(_queue("IDEA_1")))
        row = _row(report={"outcome": outcome, "note": "waits on a key", "at": NOON})
        actions = step.step(_doc([row]), NOON)
        assert _state(home)["paused"] is None
        assert all(a["action"] != "paused" for a in actions)

    def test_decide_no_longer_pauses_on_a_report(self):
        live = [chain.Live("s1", "work", "working", {"outcome": "blocked", "at": NOON})]
        verdict = chain.decide(queue=_queue("a"), ready=[], settings=ChainSettings(),
                               live=live, windows=0, now=_local(NOON))
        assert verdict.verdict == chain.WAIT
        assert any("one at a time" in r or "live" in r for r in verdict.reasons)

    def test_the_caps_and_hours_hold_nothing_in_the_step(self, home):
        """D7: the daily, machine and hours limits left the oracle's decisions."""
        hands, notifier = Hands(), RecordingNotifier()
        inputs = Inputs(_queue("IDEA_1"), ChainSettings(daily_cap=1, hours=(1, 2)))
        step, _ = _step(home, hands, inputs, notifier)
        actions = step.step(_doc(), NOON)
        assert all(a["action"] not in ("held", "proposed") for a in actions)
        assert _state(home)["held"] == {}

    def test_the_withdrawn_verbs_are_gone(self):
        for name in ("stall_action", "landed_action", "_report_pause"):
            assert not hasattr(ChainStep, name)
        assert not hasattr(chainstep, "consent")
        assert not hasattr(chain, "ask_line")
        assert not hasattr(ChainSettings(), "close_ask_after")
        assert not hasattr(chainview, "STALL_ACTIONS")
        assert not hasattr(chainview, "LANDED_ACTIONS")

    @pytest.mark.parametrize("verb", [["continue"], ["retry"], ["close"], ["close-window"],
                                      ["leave-open"], ["consent", "--close"]])
    def test_the_withdrawn_commands_are_refused(self, verb, capsys):
        with pytest.raises(SystemExit) as exit_:
            main(["oracle", "chain", *verb, "demo"])
        assert exit_.value.code == 2


class TestLettingGo:
    def test_a_stale_reservation_is_let_go_not_failed(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        claim = step.session_start(KEY, "demo", "/work/demo",
                                   Candidate("queue", "IDEA_1", entry="Q1"), ChainSettings(),
                                   "s0", NOON)
        assert claim["reserved"]
        actions = step.step(_doc(), NOON + chainstep.STALE_RESERVATION_SECONDS)
        assert [a["action"] for a in actions] == ["let go"]
        assert ("requeue", KEY, "Q1", None) in hands.calls
        assert "fail" not in hands.kinds()
        state = _state(home)
        assert state["current"] is None
        assert state["starts"][-1]["outcome"] == chainstep.OUTCOME_LET_GO
        assert any("back on the queue" in n.message for n in notifier.sent)

    def test_an_unbound_window_whose_launcher_lives_is_left_to_it(self, home):
        hands = Hands()
        step, _ = _step(home, hands, alive=lambda pid: True)
        _user_start(step)
        rows = [{"kind": "host", "hosts": [_host(name="demo-IDEA_1", alive=False)]}]
        step.step(_doc(rows), NOON + 10)
        assert step.step(_doc(rows), NOON + 4 * HOUR) == []
        assert _state(home)["current"] is not None

    def test_an_unbound_window_gone_with_its_launcher_is_let_go(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        _user_start(step)
        rows = [{"kind": "host", "hosts": [_host(name="demo-IDEA_1", alive=False)]}]
        assert step.step(_doc(rows), NOON + 10) == []
        actions = step.step(_doc(rows), NOON + 10 + chainstep.GONE_SECONDS)
        assert [a["action"] for a in actions] == ["let go"]
        assert "fail" not in hands.kinds()

    def test_a_window_never_seen_is_let_go_after_ten_minutes(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        _user_start(step)
        assert step.step(_doc(), NOON + 599) == []
        actions = step.step(_doc(), NOON + chainstep.UNBOUND_SECONDS)
        assert [a["action"] for a in actions] == ["let go"]


# -- ruling 1: oracle chain start ---------------------------------------------------


class TestTheUsersStart:
    def test_it_is_recorded_by_the_user(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        _user_start(step)
        assert _state(home)["current"]["by"] == chainstep.BY_USER

    def test_it_is_refused_while_a_waiting_window_lives(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        _waiting_window(home, step, hands)
        with pytest.raises(InvariantError, match="session next"):
            _user_start(step, ref="IDEA_2", entry="Q2", now=NOON + 600)


# -- the landed window, without ruling 21's ask ----------------------------------------


def _land(home, step, hands, outcome, exit_="scheduled", now=NOON):
    """A user's start, bound to s9, then torn down with ``outcome`` on its landing."""
    record = {"exit": exit_, "wait": 600, "at": now + 100, "prompts": 0,
              "outcome": outcome, "outcome_at": now + 100}
    step.landing = lambda root, sid: record
    step.landed_at = lambda root, sid: now + 100
    _user_start(step, now=now)
    window = _host(name="demo-IDEA_1", pid=4242, alive=True, hid="h9", tty="ttys004")
    step.step(_doc([_row("s9", hosts=[window])]), now + 30)
    step.session_end = lambda root, sid: "done"
    step.step(_doc([{"kind": "host", "hosts": [window]}]), now + 120)
    return window


def _waiting_window(home, step, hands, now=NOON):
    window = _land(home, step, hands, "withheld", now=now)
    step.step(_doc([{"kind": "host", "hosts": [window]}]), now + 180)
    kept = _state(home)["kept"]
    assert kept and kept[-1]["why"] == "withheld"
    return window


class TestTheLandedWindow:
    @pytest.mark.parametrize(("exit_", "outcome"), [("kept_open", None),
                                                    ("scheduled", "unread"),
                                                    ("scheduled", "failed")])
    def test_a_window_that_did_not_end_itself_is_kept_open_never_asked(
            self, home, exit_, outcome):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        window = _land(home, step, hands, outcome, exit_=exit_)
        step.step(_doc([{"kind": "host", "hosts": [window]}]), NOON + 4000)
        state = _state(home)
        assert state["landed"] is None
        assert state["kept"][-1]["why"] == chainstep.KEPT_OPEN
        assert "type" not in hands.kinds()
        assert any("stays open for you" in n.message for n in notifier.sent)

    def test_an_ended_window_still_ends_itself(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        _land(home, step, hands, "ended")
        actions = step.step(_doc(), NOON + 200)
        assert [a["action"] for a in actions] == ["ended itself"]


# -- D8: the waiting window ----------------------------------------------------------


class TestTheWaitingWindow:
    def test_a_runnable_entry_is_typed_once_into_the_waiting_window(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, holder = _step(home, hands, notifier=notifier)
        window = _waiting_window(home, step, hands)
        holder["inputs"] = Inputs(_queue("IDEA_7"))
        rows = [{"kind": "host", "hosts": [window]}]
        actions = step.step(_doc(rows), NOON + 300)
        typed = [c for c in hands.calls if c[0] == "type"]
        assert typed == [("type", "ttys004", chain.waiting_line(
            Candidate("queue", "IDEA_7", entry="Q1")))]
        assert "The queue has Q1 IDEA_7. Run invariant session next." in typed[0][2]
        assert any(a["action"] == "told" for a in actions)
        assert hands.kinds().count("start") == 1  # the user's own, before
        step.step(_doc(rows), NOON + 400)
        assert len([c for c in hands.calls if c[0] == "type"]) == 1
        assert _state(home)["kept"][-1]["told"][0]["code"] == "typed"

    def test_a_paused_chain_tells_nothing(self, home):
        hands = Hands()
        step, holder = _step(home, hands)
        window = _waiting_window(home, step, hands)
        chainstep.pause(home, KEY, "by hand", NOON + 250)
        holder["inputs"] = Inputs(_queue("IDEA_7"))
        step.step(_doc([{"kind": "host", "hosts": [window]}]), NOON + 300)
        assert "type" not in hands.kinds()

    def test_a_usage_hold_tells_nothing(self, home):
        hands = Hands()
        step, holder = _step(home, hands, usage=lambda: None)
        window = _waiting_window(home, step, hands)
        holder["inputs"] = Inputs(_queue("IDEA_7"))
        step.step(_doc([{"kind": "host", "hosts": [window]}]), NOON + 300)
        assert "type" not in hands.kinds()

    def test_a_line_that_cannot_be_typed_is_said(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        hands.typed_code = "no_tab"
        step, holder = _step(home, hands, notifier=notifier)
        window = _waiting_window(home, step, hands)
        holder["inputs"] = Inputs(_queue("IDEA_7"))
        step.step(_doc([{"kind": "host", "hosts": [window]}]), NOON + 300)
        assert any("could not" in n.message for n in notifier.sent)

    def test_without_a_waiting_window_nothing_is_typed(self, home):
        hands = Hands()
        step, _ = _step(home, hands, Inputs(_queue("IDEA_7")))
        step.step(_doc(), NOON)
        assert hands.calls == []


# -- D9: the health check -------------------------------------------------------------


def _live(report=None, started=NOON, tty="ttys011", turn_end=None, last=NOON):
    return _row("s5", hosts=[_host(hid="h5", tty=tty, started=started, turn_end=turn_end)],
                report=report, name="long-work", last_activity=last)


class TestTheHealthCheck:
    def test_a_session_past_health_after_is_asked_once(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        assert step.step(_doc([_live()]), NOON + 4 * HOUR - 1) == []
        actions = step.step(_doc([_live()]), NOON + 4 * HOUR)
        assert hands.calls == [("type", "ttys011", chain.HEALTH_LINE)]
        assert [a["action"] for a in actions] == ["health check"]
        step.step(_doc([_live()]), NOON + 4 * HOUR + 60)
        assert len(hands.calls) == 1
        assert _state(home)["health"]["s5"]["code"] == "typed"

    def test_one_that_waits_on_its_question_is_left_alone_and_its_hours_begin_anew(self, home):
        """ADR-045 I8: it was asked to wait, so its silence is no news."""
        hands, asks = Hands(), {**_live(), "asks": 1}
        step, _ = _step(home, hands)
        assert step.step(_doc([asks]), NOON + 9 * HOUR) == [] and hands.calls == []
        assert step.step(_doc([_live()]), NOON + 9 * HOUR + 60) == []
        step.step(_doc([_live()]), NOON + 13 * HOUR + 1)
        assert [call[0] for call in hands.calls] == ["type"]

    def test_a_working_answer_records_and_stops_nothing(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        step.step(_doc([_live()]), NOON + 4 * HOUR)
        answer = {"outcome": "working", "note": "still testing", "at": NOON + 4 * HOUR + 60}
        actions = step.step(_doc([_live(report=answer)]), NOON + 4 * HOUR + 90)
        assert [a["action"] for a in actions] == ["health answer"]
        record = _state(home)["health"]["s5"]
        assert record["asked_epoch"] is None
        assert record["checks"][-1]["answer"] == "working"
        assert not notifier.sent
        assert _state(home)["paused"] is None

    def test_a_stuck_answer_notifies_the_user(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        step.step(_doc([_live()]), NOON + 4 * HOUR)
        answer = {"outcome": "stuck", "note": "a test hangs", "at": NOON + 4 * HOUR + 60}
        step.step(_doc([_live(report=answer)]), NOON + 4 * HOUR + 90)
        assert any("a test hangs" in n.message for n in notifier.sent)
        assert _state(home)["paused"] is None

    def test_no_answer_within_health_reply_notifies_the_user(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        step.step(_doc([_live()]), NOON + 4 * HOUR)
        step.step(_doc([_live()]), NOON + 4 * HOUR + 899)
        assert not notifier.sent
        step.step(_doc([_live()]), NOON + 4 * HOUR + 900)
        assert any("did not answer" in n.message for n in notifier.sent)
        assert "last activity" in notifier.sent[-1].message

    def test_the_next_check_comes_one_interval_after_the_last(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        step.step(_doc([_live()]), NOON + 4 * HOUR)
        answer = {"outcome": "working", "at": NOON + 4 * HOUR + 60}
        step.step(_doc([_live(report=answer)]), NOON + 4 * HOUR + 90)
        step.step(_doc([_live(report=answer)]), NOON + 8 * HOUR + 80)
        assert len([c for c in hands.calls if c[0] == "type"]) == 1
        step.step(_doc([_live(report=answer)]), NOON + 8 * HOUR + 90)
        assert len([c for c in hands.calls if c[0] == "type"]) == 2

    def test_the_setting_is_read_per_project(self, home):
        hands = Hands()
        step, _ = _step(home, hands, settings=ChainSettings(health_after=60, health_reply=30))
        step.step(_doc([_live()]), NOON + 60)
        assert len(hands.calls) == 1

    def test_a_usage_limit_waits_for_its_reset(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        stop = {"limit": "five_hour", "resets_at": NOON + 5 * HOUR}
        step.step(_doc([_live(turn_end=stop)]), NOON + 4 * HOUR)
        assert hands.calls == []
        step.step(_doc([_live(turn_end=stop)]), NOON + 5 * HOUR + chainstep.RESET_MARGIN_SECONDS)
        assert len(hands.calls) == 1

    def test_no_tab_notifies_and_types_nothing(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        step.step(_doc([_live(tty=None)]), NOON + 4 * HOUR)
        assert hands.calls == []
        assert any("could not ask" in n.message for n in notifier.sent)

    def test_a_session_gone_leaves_the_record(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        step.step(_doc([_live()]), NOON + 60)
        assert "s5" in _state(home)["health"]
        step.step(_doc(), NOON + 120)
        assert "s5" not in _state(home)["health"]


# -- D10: the crashed window ----------------------------------------------------------


def _bound(home, step, worktree="/work/demo/.wt/s9"):
    _user_start(step)
    alive = _row("s9", hosts=[_host(name="demo-IDEA_1", pid=4242, hid="h9")],
                 worktree=worktree, name="crashy")
    step.step(_doc([alive]), NOON + 30)
    return _row("s9", hosts=[_host(name="demo-IDEA_1", pid=4242, hid="h9", alive=False)],
                worktree=worktree, name="crashy")


class TestTheCrashedWindow:
    def test_a_gone_window_is_reopened_on_its_conversation(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        gone = _bound(home, step)
        assert step.step(_doc([gone]), NOON + 100) == []
        actions = step.step(_doc([gone]), NOON + 100 + chainstep.GONE_SECONDS)
        resumes = [c for c in hands.calls if c[0] == "resume"]
        assert len(resumes) == 1
        _, key, cwd, host, label, line, entry = resumes[0]
        assert label == "IDEA_1"
        assert entry == "Q1"  # the start's entry, whose model the window runs on (ADR-037 D26)
        assert (key, cwd, host) == (KEY, "/work/demo/.wt/s9", "h9")
        assert line == chain.crash_line("crashy")
        assert [a["action"] for a in actions] == ["reopened"]
        assert _state(home)["current"]["pid"] == 5151
        assert "fail" not in hands.kinds()

    def test_a_second_loss_is_said_at_once_and_not_reopened_at_once(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier)
        gone = _bound(home, step)
        step.step(_doc([gone]), NOON + 100)
        step.step(_doc([gone]), NOON + 200)
        again = _row("s9", hosts=[_host(pid=5151, hid="h9", alive=False)], name="crashy",
                     worktree="/work/demo/.wt/s9")
        step.step(_doc([again]), NOON + 300)
        actions = step.step(_doc([again]), NOON + 400)
        assert len([c for c in hands.calls if c[0] == "resume"]) == 1
        assert [a["action"] for a in actions] == ["not reopened"]
        assert step.step(_doc([again]), NOON + 500) == []

    def test_a_pause_withholds_it(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        gone = _bound(home, step)
        chainstep.pause(home, KEY, "by hand", NOON + 50)
        step.step(_doc([gone]), NOON + 100)
        step.step(_doc([gone]), NOON + 200)
        assert "resume" not in hands.kinds()
        chainstep.resume(home, KEY, NOON + 250)
        step.step(_doc([gone]), NOON + 300)
        assert "resume" in hands.kinds()

    def test_without_a_worktree_it_opens_in_the_main_checkout(self, home):
        hands = Hands()
        step, _ = _step(home, hands)
        gone = _bound(home, step, worktree=None)
        step.step(_doc([gone]), NOON + 100)
        step.step(_doc([gone]), NOON + 200)
        assert [c[2] for c in hands.calls if c[0] == "resume"] == ["/work/demo"]

    def test_a_resume_that_fails_is_said(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        hands.resume_error = InvariantError("no claude on PATH")
        step, _ = _step(home, hands, notifier=notifier)
        gone = _bound(home, step)
        step.step(_doc([gone]), NOON + 100)
        actions = step.step(_doc([gone]), NOON + 200)
        assert [a["action"] for a in actions] == ["not reopened"]
        assert any("no claude on PATH" in n.message for n in notifier.sent)

    def test_without_the_hand_it_only_notifies(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, notifier=notifier, resume=False)
        gone = _bound(home, step)
        step.step(_doc([gone]), NOON + 100)
        actions = step.step(_doc([gone]), NOON + 200)
        assert [a["action"] for a in actions] == ["not reopened"]


# -- the pure parts ------------------------------------------------------------------


class TestThePureParts:
    def test_the_lines(self):
        assert chain.HEALTH_LINE == (
            "Health check from the oracle: are you still making progress, and are all "
            "running tasks working? Reply with invariant session report --outcome "
            "working|stuck --note '<one line>'.")
        assert chain.waiting_line(Candidate("queue", "IDEA_3", entry="Q4")) == (
            "The queue has Q4 IDEA_3. Run invariant session next.")
        assert "invariant session resume crashy" in chain.crash_line("crashy")

    def test_the_settings(self):
        settings = ChainSettings()
        assert (settings.health_after, settings.health_reply) == (14400, 900)

    @pytest.mark.parametrize("outcome", ["stuck", "blocked", "needs-user"])
    def test_stuck_reports(self, outcome):
        assert signals.reported_stuck({"outcome": outcome})
        assert not signals.reported_stuck({"outcome": "working"})
        assert not signals.reported_stuck(None)

    def test_the_report_outcomes(self):
        assert {"working", "stuck"} <= set(REPORT_OUTCOMES)

    def test_a_stuck_report_raises_the_stuck_signal(self):
        row = Row(kind=ROW_SESSION, project="demo", session_id="s1",
                  report={"outcome": "needs-user", "note": "a key", "at": NOON})
        found = signals.classify(row, NOON, signals.Thresholds())
        stuck = [s for s in found if s.kind == signals.STUCK]
        assert stuck and stuck[0].cause == signals.STUCK_REPORTED
        assert "a key" in stuck[0].detail
        quiet = Row(kind=ROW_SESSION, project="demo", session_id="s1",
                    report={"outcome": "working", "at": NOON})
        assert not [s for s in signals.classify(quiet, NOON, signals.Thresholds())
                    if s.kind == signals.STUCK]

    def test_plan_launch_resumes(self):
        plan = launch.plan_launch("claude", "demo-x", "carry on", "/w", stage=False,
                                  resume="h9")
        assert plan.argv[:3] == ("claude", "--resume", "h9")
        assert plan.argv[-1] == "carry on"
        assert ("--remote-control", "demo-x") in set(zip(plan.argv, plan.argv[1:]))


# -- the phone ---------------------------------------------------------------------


class TestThePhone:
    def _read(self, home, rows=(), ledger=None):
        reader = chainview.ChainReader(
            home, usage=lambda: PlanUsage(weekly=10.0, weekly_resets_at=None, five_hour=1.0,
                                          five_hour_resets_at=None, read_at=NOON),
            clock=lambda: NOON, queues=lambda root: Queue(),
            ledger=(lambda h: ledger) if ledger is not None else chainview._read_ledger)
        return reader.read(_doc(rows))["projects"][KEY]

    def test_a_stuck_session_is_in_the_read_and_its_own_card_is_the_only_one(self, home):
        row = _row("s5", name="long-work",
                   report={"outcome": "blocked", "note": "needs a key", "at": NOON})
        row["signals"] = [{"kind": signals.STUCK, "cause": signals.STUCK_REPORTED,
                           "detail": "reported blocked: needs a key"}]
        ledger = {"projects": {KEY: {"kept": []}}, "usage": {}}
        state = self._read(home, [row], ledger)
        assert state["stuck"] == [{"session": "s5", "name": "long-work",
                                   "outcome": "blocked", "note": "needs a key"}]
        chains = {"error": None, "usage": {"hold": None}, "offered": [],
                  "projects": {KEY: state}}
        # The chain draws no card of its own: the session's row is the one card,
        # under Needs you (ADR-043 ruling 12); the chain line still counts it.
        cards = [card for _rank, _began, card in panel._chain_cards(chains, NOON, False)]
        assert not [c for c in cards if "card:stuck" in c["row"]]
        assert panel.chain_line(state).endswith(" · 1 stuck")

    def test_the_waiting_window_is_in_the_read(self, home):
        ledger = {"projects": {KEY: {"kept": [
            {"session": "s9", "name": "demo-IDEA_1", "why": "withheld", "host": "h9",
             "gone_since_epoch": None, "told": [{"entry": "Q4"}]}]}}, "usage": {}}
        state = self._read(home, ledger=ledger)
        assert state["waiting_window"] == {"name": "demo-IDEA_1", "session": "s9",
                                           "told": ["Q4"]}
        assert "a window waits for work" in panel.chain_line(state)

    def test_no_stall_or_landed_offers(self, home):
        ledger = {"projects": {KEY: {"current": [{"id": "C1", "entry": "Q1", "ref": "x",
                                                  "state": "running",
                                                  "stall": {"cause": "unknown"}}],
                                     "landed": [{"state": "notified"}]}}, "usage": {}}
        state = self._read(home, ledger=ledger)
        actions = {o["action"] for o in state["offered"]}
        assert not actions & {"continue", "retry", "close", "close-window", "leave-open"}
        assert chainview.parse_key(f"{KEY}|chain:retry") is None


# -- the manifest ---------------------------------------------------------------------


class TestTheManifest:
    def _load(self, tmp_path, chain_keys: dict) -> Manifest:
        return Manifest.from_raw({"oracle": {"chain": chain_keys}}, root=tmp_path,
                                 path=tmp_path / "m.yaml", env={})

    def test_the_defaults(self, tmp_path):
        manifest = self._load(tmp_path, {})
        assert manifest.get("oracle.chain.health_after") == 14400
        assert manifest.get("oracle.chain.health_reply") == 900
        assert ChainSettings.from_manifest(self._load(
            tmp_path, {"health_after": 60, "health_reply": 30})).health_after == 60

    @pytest.mark.parametrize("keys", [{"health_after": 0}, {"health_reply": 1.5},
                                      {"health_after": True}, {"health_reply": "15m"}])
    def test_a_bad_value_is_refused(self, tmp_path, keys):
        with pytest.raises(ManifestError, match="health_"):
            self._load(tmp_path, keys)

    @pytest.mark.parametrize("key", ["close_ask_after", "close_ask_again", "close_asks",
                                     "close_answer_within"])
    def test_the_withdrawn_close_settings_are_refused(self, tmp_path, key):
        with pytest.raises(ManifestError, match="ADR-038"):
            self._load(tmp_path, {key: 3})


def _local(epoch: float):
    from datetime import datetime, timezone

    return datetime.fromtimestamp(epoch, timezone.utc).astimezone()


# -- the CLI ------------------------------------------------------------------------


def _git(root: Path, *argv: str) -> None:
    import subprocess

    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch):
    from invariant.cli import main as cli_main
    from invariant.oracle.scan import ScanCache

    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    for name in ("INVARIANT_HOST_SESSION_ID", "INVARIANT_SESSION_ID", "CLAUDE_PID"):
        monkeypatch.delenv(name, raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


class TestTheCli:
    @pytest.mark.parametrize("outcome", ["working", "stuck"])
    def test_the_report_takes_the_health_answers(self, project, capsys, outcome):
        assert main(["session", "start", "work"]) == 0
        capsys.readouterr()
        assert main(["session", "report", "--outcome", outcome, "--note", "tests run",
                     "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["report"]["outcome"] == outcome

    def test_the_resumer_opens_a_window_on_the_conversation(self, project, monkeypatch):
        from invariant.cli import main as cli_main

        opened = []

        class Plan:
            name = "demo-IDEA_1"

        def fake(name, prompt, cwd, token=None, after="", model=None, resume=None,
                 effort=None):
            opened.append((name, prompt, cwd, resume))
            return Plan(), 5151

        monkeypatch.setattr(cli_main, "_open_claude_window", fake)
        index = cli_main._project_index()
        key = index.match("demo").key
        out = cli_main._chain_resumer(index)(key, "/w/s9", "h9", "IDEA_1", "carry on", None)
        assert out == {"name": "demo-IDEA_1", "pid": 5151}
        assert opened == [("demo-idea-1", "carry on", "/w/s9", "h9")]

    def test_open_window_off_macos_names_the_resume_by_hand(self, monkeypatch):
        from invariant.cli import main as cli_main

        monkeypatch.setattr(launch, "host_platform", lambda: "linux")
        with pytest.raises(InvariantError, match="--resume h9"):
            cli_main._open_claude_window("demo-x", "carry on", "/w", resume="h9")

    def test_chain_start_is_refused_while_a_window_waits(self, project, capsys):
        from invariant.cli import main as cli_main
        from invariant.oracle.index import HomeStore

        assert main(["queue", "add", "work"]) == 0
        index = cli_main._project_index()
        key = index.match("demo").key
        HomeStore(index.home).write(chainstep.LEDGER_FILE, {"version": 1, "projects": {
            key: {"kept": [{"session": "s9", "name": "demo-old", "why": "withheld",
                            "gone_since_epoch": None, "told": []}]}}, "notices": []})
        capsys.readouterr()
        assert main(["oracle", "chain", "start", "demo"]) == 2
        assert "session next" in capsys.readouterr().err
