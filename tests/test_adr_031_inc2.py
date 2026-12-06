"""ADR-031 increment 2: the chain step follows the landing record (D6 to D9).

A chained session's final teardown records its landing and, where its exit is
``scheduled``, ends its own window (increment 1). The chain step now reads
that record when it marks the start done: an exit scheduled is followed as
``ending`` (nothing asked, nothing typed), and the window gone after its
``ended`` outcome ends ``ended_itself`` on that tick. ``ongoing`` holds the
project until the window's turn is idle; the user's window, work that
finished and a window left open move to the ledger's ``kept`` and hold
nothing, so one at a time passes over them in the step and in ``oracle
next``. Everything else takes ruling 21's ask as the fallback.

No test types into a terminal or closes a window: the step's hands are
recorders, and the landing record is a seam.
"""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.errors import InvariantError
from invariant.core.manifest import Manifest
from invariant.core.queue import Queue
from invariant.core.store import JsonStore
from invariant.domains.session import LandingStamp, SessionDomain
from invariant.oracle import chain, chainstep, startsession
from invariant.oracle.chain import ChainSettings
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.index import HomeStore
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.scan import ScanCache
from invariant.oracle.usage import PlanUsage

NOON = time.mktime((2026, 11, 26, 12, 0, 0, 0, 0, -1))
MIN = 60.0
KEY = "/state/demo"
NAME = "demo-IDEA_1"
#: When the session's landing record says it was torn down.
LANDED = NOON - 30
WAIT = 600


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


class Hands:
    def __init__(self):
        self.calls: list[tuple] = []

    def start(self, key, label, prompt):
        self.calls.append(("start", key, label))
        return {"name": f"demo-{label}", "pid": 4242 if label == "IDEA_1" else 5151}

    def begin(self, key, entry, ref):
        self.calls.append(("begin", key, entry, ref))
        return entry or "Q50"

    def mark(self, key, entry, state, session=None, reason=None):
        self.calls.append(("mark", key, entry, state, session, reason))

    def fail(self, key, entry, reason, template, retry):
        self.calls.append(("fail", key, entry, reason))
        return {"failed": entry, "triage": "Q90", "retry": None}

    def nudge(self, tty, text):
        self.calls.append(("nudge", tty, text))
        return ("typed", "")

    def close(self, host):
        self.calls.append(("close", host.get("pid")))
        return ["closed"]

    def kinds(self):
        return [c[0] for c in self.calls]

    def as_hands(self, closer=True):
        return ChainHands(start=self.start, begin=self.begin, mark=self.mark, fail=self.fail,
                          nudge=self.nudge, close=self.close if closer else None)


class Inputs:
    def __init__(self, queue=None):
        self.queue = queue if queue is not None else Queue()
        self.ready = []
        self.settings = ChainSettings()


def _queue(*refs):
    q = Queue()
    for ref in refs:
        q.add(ref, added_by="user")
    return q


def record(exit="scheduled", outcome=None, wait=WAIT, at=LANDED, prompts=4):
    """A session's final landing as increment 1 writes it."""
    return {"at": at, "host": "h1", "prompts": prompts, "background": [], "carrier": None,
            "exit": exit, "wait": wait, "outcome": outcome,
            "outcome_at": None if outcome is None else at + 30}


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def _step(home, hands, landing, notifier=None, closer=True):
    """A step whose landing seam answers ``holder["landing"]``."""
    holder = {"inputs": Inputs(_queue("IDEA_1")), "end": "live", "landing": landing,
              "reads": 0}

    def read(root, sid):
        holder["reads"] += 1
        value = holder["landing"]
        if isinstance(value, Exception):
            raise value
        return value

    step = ChainStep(home, hands.as_hands(closer=closer),
                     notifier if notifier is not None else RecordingNotifier(),
                     reader=lambda root: holder["inputs"],
                     session_end=lambda root, sid: holder["end"],
                     landed_at=lambda root, sid: LANDED - 5,
                     landing=read,
                     pid_alive=lambda pid: True, log=lambda message: None)
    return step, holder


def _doc(rows=()):
    return {"projects": [{"project": {"key": KEY, "name": "demo", "root": "/work/demo"},
                          "rows": list(rows)}]}


def _session_row(now):
    host = {"host_session_id": "h1", "current": True, "launched_name": NAME, "pid": 4242,
            "alive": True, "tty": "ttys004", "process_start": "x"}
    return {"kind": "session", "session_id": "s9", "name": "work", "state": "working",
            "hosts": [host], "last_activity": now, "signals": []}


def _window(now, quiet=10 * MIN, prompts=4, prompted=LANDED - 600, turn_state="idle",
            alive=True, attention=True, kind="host", host_id="h1", name=NAME, pid=4242):
    rec = ({"turn": "ended", "prompts": prompts,
            "prompted": _iso(prompted) if prompted is not None else None}
           if attention else None)
    host = {"host_session_id": host_id, "current": True, "launched_name": name, "pid": pid,
            "alive": alive, "tty": "ttys004", "process_start": "x", "attention": rec}
    row = {"kind": kind, "hosts": [host], "last_activity": now - quiet,
           "turn_state": turn_state, "signals": []}
    if kind == "session":
        row.update(session_id="s10", name="other", state="working")
    return row


def _ledger(home):
    return json.loads((home / "oracle" / "chain.json").read_text())


def _state(home):
    return _ledger(home)["projects"][KEY]


def _landed(home, hands, landing, notifier=None, closer=True, rows=None):
    """A chained start that landed at ``NOON``: started, bound, then torn down."""
    step, holder = _step(home, hands, landing, notifier=notifier, closer=closer)
    step.step(_doc(), NOON - 3600)
    holder["inputs"] = Inputs(_queue("IDEA_2"))
    step.step(_doc([_session_row(NOON - 3500)]), NOON - 3500)
    holder["end"] = "done"
    hands.calls.clear()
    actions = step.step(_doc(rows if rows is not None else [_window(NOON, quiet=0)]), NOON)
    assert "done" in [a["action"] for a in actions]
    return step, holder


def _names(actions):
    return [a["action"] for a in actions]


# -- the read ---------------------------------------------------------------------------


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    monkeypatch.delenv("CLAUDE_PID", raising=False)
    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
    monkeypatch.setattr(cli_main, "_oracle_plan_usage", lambda index: lambda: PlanUsage(
        weekly=10.0, weekly_resets_at=None, five_hour=1.0, five_hour_resets_at=None,
        read_at=time.time()))
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


class TestTheRead:
    def test_session_landing_returns_the_final_landing(self, project, monkeypatch):
        manifest = Manifest.locate(project)
        sessions = SessionDomain(manifest, JsonStore(manifest.state_root),
                                 clock=lambda: 5000.0)
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", "h1")
        session = sessions.start("land-it")
        monkeypatch.delenv("INVARIANT_HOST_SESSION_ID")
        assert chain.session_landing(str(project), session.id) is None
        for state in ("isolated", "working", "reviewed", "merged"):
            sessions.transition(session.id, state, force=True, reason="test fixture")
        sessions.teardown(session.id, landing=LandingStamp(
            prompts=2, background=(), exit="scheduled", wait=600))
        got = chain.session_landing(str(project), session.id)
        assert got["exit"] == "scheduled" and got["at"] == 5000.0 and got["outcome"] is None
        assert chain.session_landing(str(project), "nobody") is None

    def test_the_record_goes_on_landed_as_exit_and_dates_it(self, home):
        hands = Hands()
        _landed(home, hands, record())
        landed = _state(home)["landed"]
        assert landed["exit"] == {"exit": "scheduled", "wait": WAIT, "at": LANDED,
                                  "prompts": 4, "outcome": None, "outcome_at": None}
        assert landed["landed_epoch"] == LANDED
        assert landed["state"] == "ending"

    def test_a_read_that_fails_is_no_record(self, home):
        hands = Hands()
        _landed(home, hands, InvariantError("no manifest"))
        landed = _state(home)["landed"]
        assert landed["exit"] is None and landed["state"] == "watching"
        assert landed["landed_epoch"] == LANDED - 5


# -- ending (D6) ------------------------------------------------------------------------------


class TestEnding:
    def test_ending_asks_nothing_and_holds(self, home):
        hands = Hands()
        step, _ = _landed(home, hands, record())
        later = NOON + 6 * MIN
        assert step.step(_doc([_window(later, quiet=6 * MIN)]), later) == []
        assert _state(home)["landed"]["state"] == "ending"
        assert "nudge" not in hands.kinds() and "start" not in hands.kinds()

    def test_ended_and_gone_is_ended_itself_on_that_tick(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, holder = _landed(home, hands, record(), notifier=notifier)
        holder["landing"] = record(outcome="ended")
        actions = step.step(_doc([_window(NOON + 20, alive=False)]), NOON + 20)
        assert "ended itself" in _names(actions)
        state = _state(home)
        assert state["landed"] is None
        assert state["landings"][-1]["outcome"] == "ended_itself"
        assert "s9" in state["released"]
        said = [n for n in notifier.sent if n.subtitle == "chain ended itself"]
        assert len(said) == 1 and said[0].sound is None
        # nothing holds the project any more: the next entry starts at once
        assert "start" in hands.kinds()

    def test_gone_with_no_outcome_is_ended_itself_after_gone_seconds(self, home):
        hands = Hands()
        step, _ = _landed(home, hands, record())
        # a window not seen alive holds nothing, as before; the landing waits
        actions = step.step(_doc([_window(NOON + 20, alive=False)]), NOON + 20)
        assert "ended itself" not in _names(actions)
        assert _state(home)["landed"]["state"] == "ending"
        actions = step.step(_doc(), NOON + 20 + chainstep.GONE_SECONDS)
        assert "ended itself" in _names(actions)
        assert _state(home)["landings"][-1]["outcome"] == "ended_itself"

    def test_gone_with_another_outcome_is_gone(self, home):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        holder["landing"] = record(outcome="unread")
        step.step(_doc(), NOON + 20)
        step.step(_doc(), NOON + 20 + chainstep.GONE_SECONDS)
        assert _state(home)["landings"][-1]["outcome"] == "gone"

    def test_the_record_is_read_again_only_while_no_outcome(self, home):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        before = holder["reads"]
        step.step(_doc([_window(NOON + 10, quiet=10)]), NOON + 10)
        assert holder["reads"] == before + 1
        holder["landing"] = InvariantError("gone meanwhile")
        step.step(_doc([_window(NOON + 15, quiet=15)]), NOON + 15)
        assert _state(home)["landed"]["state"] == "ending"

    def test_no_end_by_wait_plus_120_is_the_fallback(self, home):
        hands = Hands()
        step, _ = _landed(home, hands, record())
        edge = LANDED + WAIT + 120
        step.step(_doc([_window(edge - 1, quiet=edge - 1 - NOON)]), edge - 1)
        assert _state(home)["landed"]["state"] == "ending"
        actions = step.step(_doc([_window(edge, quiet=edge - NOON)]), edge)
        assert _state(home)["landed"]["state"] in ("asking", "asked")
        assert "asked" in _names(actions)
        assert ("nudge", "ttys004", chain.ask_line("demo")) in hands.calls

    def test_ended_but_still_seen_alive_past_the_bound_is_the_fallback(self, home):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        holder["landing"] = record(outcome="ended")
        step.step(_doc([_window(NOON + 30, quiet=30)]), NOON + 30)
        assert _state(home)["landed"]["state"] == "ending"
        edge = LANDED + WAIT + 120
        step.step(_doc([_window(edge, quiet=MIN)]), edge)
        assert _state(home)["landed"]["state"] == "watching"

    @pytest.mark.parametrize("outcome", ["unread", "failed"])
    def test_unread_and_failed_take_the_fallback(self, home, outcome):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        holder["landing"] = record(outcome=outcome)
        later = NOON + 6 * MIN
        actions = step.step(_doc([_window(later, quiet=6 * MIN)]), later)
        assert "asked" in _names(actions)

    def test_consent_is_refused_while_ending(self, home):
        _landed(home, Hands(), record())
        with pytest.raises(InvariantError, match="not asked"):
            chainstep.consent(home, KEY, "demo", "close", None, None, NOON + MIN)


# -- the fallback (D9) ------------------------------------------------------------------------


class TestTheFallback:
    @pytest.mark.parametrize("landing", [
        record(exit="kept_open"), record(exit="no_closer"), record(exit="off"),
        record(exit="not_chained"), None])
    def test_an_exit_never_scheduled_is_ruling_21(self, home, landing):
        hands = Hands()
        step, _ = _landed(home, hands, landing)
        assert _state(home)["landed"]["state"] == "watching"
        later = NOON + 6 * MIN
        actions = step.step(_doc([_window(later, quiet=6 * MIN)]), later)
        assert _names(actions) == ["asked"]
        assert "start" not in hands.kinds()

    def test_hands_without_a_closer_follow_no_landed_window(self, home):
        _landed(home, Hands(), record(), closer=False)
        assert _state(home)["landed"] is None

    def test_an_unanswered_notice_still_holds(self, home):
        hands = Hands()
        step, _ = _landed(home, hands, None)
        step.step(_doc([_window(NOON + 6 * MIN, quiet=6 * MIN)]), NOON + 6 * MIN)
        step.step(_doc([_window(NOON + 17 * MIN, quiet=9 * MIN)]), NOON + 17 * MIN)
        assert _state(home)["landed"]["state"] == "notified"
        hands.calls.clear()
        later = NOON + 5 * 3600
        step.step(_doc([_window(later, quiet=3600)]), later)
        assert _state(home)["landed"]["state"] == "notified"
        assert "start" not in hands.kinds()


# -- kept (D7, D9) ----------------------------------------------------------------------------


class TestKept:
    def test_users_outcome_moves_to_kept_and_the_next_start_goes_beside_it(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, holder = _landed(home, hands, record(), notifier=notifier)
        holder["landing"] = record(outcome="users")
        actions = step.step(_doc([_window(NOON + MIN, quiet=MIN)]), NOON + MIN)
        assert "your window" in _names(actions)
        state = _state(home)
        assert state["landed"] is None
        assert state["landings"][-1]["outcome"] == "users"
        kept = state["kept"]
        assert len(kept) == 1
        assert {k: kept[0][k] for k in ("session", "host", "name", "pid", "why")} == {
            "session": "s9", "host": "h1", "name": NAME, "pid": 4242, "why": "users"}
        said = [n for n in notifier.sent if n.subtitle == "chain your window"]
        assert len(said) == 1 and "goes on beside it" in said[0].message
        assert "start" in hands.kinds()

    def test_a_prompt_after_the_landing_while_ending_is_the_users(self, home):
        hands = Hands()
        step, _ = _landed(home, hands, record())
        actions = step.step(_doc([_window(NOON + MIN, quiet=10, prompts=5,
                                          prompted=LANDED + 20)]), NOON + MIN)
        assert "your window" in _names(actions)
        assert _state(home)["kept"][0]["why"] == "users"

    def test_a_live_session_in_the_window_while_ending_is_the_users(self, home):
        step, _ = _landed(home, Hands(), record())
        actions = step.step(_doc([_window(NOON + MIN, kind="session")]), NOON + MIN)
        assert "your window" in _names(actions)

    def test_the_users_window_from_watching_moves_to_kept(self, home):
        step, _ = _landed(home, Hands(), None)
        actions = step.step(_doc([_window(NOON + MIN, prompted=LANDED + 20, prompts=5)]),
                            NOON + MIN)
        assert "your window" in _names(actions)
        assert _state(home)["kept"][0]["why"] == "users"

    def test_leave_open_moves_to_kept_and_the_chain_goes_on(self, home):
        hands = Hands()
        step, _ = _landed(home, hands, None)
        step.step(_doc([_window(NOON + 6 * MIN, quiet=6 * MIN)]), NOON + 6 * MIN)
        step.step(_doc([_window(NOON + 17 * MIN, quiet=9 * MIN)]), NOON + 17 * MIN)
        actions = step.landed_action(KEY, "demo", "leave-open", None, NOON + 18 * MIN)
        assert _names(actions) == ["left open"]
        assert "goes on beside it" in actions[0]["detail"]
        state = _state(home)
        assert state["landed"] is None
        assert state["landings"][-1]["outcome"] == "left_open"
        assert state["landings"][-1]["decided"]["what"] == "leave_open"
        assert state["kept"][0]["why"] == "left_open"
        hands.calls.clear()
        step.step(_doc([_window(NOON + 19 * MIN, quiet=MIN)]), NOON + 19 * MIN)
        assert "start" in hands.kinds() and "nudge" not in hands.kinds()

    def test_a_kept_record_leaves_once_its_window_is_gone(self, home):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        holder["landing"] = record(outcome="users")
        step.step(_doc([_window(NOON + MIN)]), NOON + MIN)
        assert len(_state(home)["kept"]) == 1
        step.step(_doc([_window(NOON + 2 * MIN, alive=False)]), NOON + 2 * MIN)
        assert len(_state(home)["kept"]) == 1
        step.step(_doc([_window(NOON + 2 * MIN + 30, alive=True)]), NOON + 2 * MIN + 30)
        assert _state(home)["kept"][0]["gone_since_epoch"] is None
        step.step(_doc(), NOON + 3 * MIN)
        step.step(_doc(), NOON + 3 * MIN + chainstep.GONE_SECONDS)
        assert _state(home)["kept"] == []

    def test_a_hand_started_window_still_holds(self, home):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        holder["landing"] = record(outcome="users")
        other = _window(NOON + MIN, host_id="h7", name="by-hand", pid=777)
        step.step(_doc([_window(NOON + MIN), other]), NOON + MIN)
        assert "start" not in hands.kinds()

    def test_a_session_started_in_a_kept_window_holds(self, home):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        holder["landing"] = record(outcome="users")
        step.step(_doc([_window(NOON + MIN, kind="session")]), NOON + MIN)
        assert _state(home)["kept"][0]["host"] == "h1"
        assert "start" not in hands.kinds()

    def test_a_kept_window_does_not_hide_a_dead_chained_start(self, home):
        hands = Hands()
        step, holder = _landed(home, hands, record())
        holder["landing"] = record(outcome="users")
        step.step(_doc([_window(NOON + MIN)]), NOON + MIN)
        current = _state(home)["current"]
        assert current and current["name"] == "demo-IDEA_2"
        mine = _window(NOON + 2 * MIN, host_id="h2", name="demo-IDEA_2", pid=5151,
                       alive=False)
        step.step(_doc([_window(NOON + 2 * MIN), mine]), NOON + 2 * MIN)
        hands.calls.clear()
        later = NOON + 2 * MIN + chainstep.GONE_SECONDS
        actions = step.step(_doc([_window(later), dict(mine)]), later)
        assert "failed" in _names(actions)


# -- ongoing (D8) -----------------------------------------------------------------------------


class TestOngoing:
    def _ongoing(self, home, hands, notifier=None):
        step, holder = _landed(home, hands, record(), notifier=notifier)
        holder["landing"] = record(outcome="ongoing")
        step.step(_doc([_window(NOON + MIN, turn_state="busy")]), NOON + MIN)
        assert _state(home)["landed"]["state"] == "ongoing"
        return step, holder

    def test_ongoing_holds_until_idle_then_kept(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = self._ongoing(home, hands, notifier)
        hands.calls.clear()
        # a prompt meanwhile changes nothing until the window is idle
        step.step(_doc([_window(NOON + 30 * MIN, turn_state="waiting", prompts=9,
                                prompted=NOON + 29 * MIN)]), NOON + 30 * MIN)
        assert _state(home)["landed"]["state"] == "ongoing"
        assert hands.kinds() == []
        actions = step.step(_doc([_window(NOON + 31 * MIN, quiet=0)]), NOON + 31 * MIN)
        assert "work finished" in _names(actions)
        state = _state(home)
        assert state["landed"] is None and state["kept"][0]["why"] == "ongoing"
        assert state["landings"][-1]["outcome"] == "ongoing"
        assert "start" in hands.kinds() and "nudge" not in hands.kinds()
        said = [n for n in notifier.sent if n.subtitle == "chain work finished"]
        assert len(said) == 1 and said[0].sound is None

    def test_an_ongoing_window_gone_is_gone(self, home):
        step, _ = self._ongoing(home, Hands())
        step.step(_doc(), NOON + 2 * MIN)
        step.step(_doc(), NOON + 2 * MIN + chainstep.GONE_SECONDS)
        assert _state(home)["landings"][-1]["outcome"] == "gone"

    def test_an_ongoing_window_unread_is_the_users_to_answer(self, home):
        hands = Hands()
        step, _ = self._ongoing(home, hands)
        actions = step.step(_doc([_window(NOON + 2 * MIN, attention=False)]), NOON + 2 * MIN)
        assert "window open" in _names(actions)
        landed = _state(home)["landed"]
        assert landed["state"] == "notified" and landed["notice"]["why"] == "unread"
        assert "start" not in hands.kinds()


# -- the ledger, one at a time and the commands ----------------------------------------------


class TestTheLedger:
    def test_a_ledger_from_before_kept_round_trips(self, home):
        (home / "oracle").mkdir()
        (home / "oracle" / "chain.json").write_text(json.dumps({
            "version": 1, "future": {"x": 1},
            "projects": {KEY: {"released": ["s1"], "someday": [1, 2]}}}))
        step, _ = _step(home, Hands(), None)
        step.step(_doc(), NOON)
        ledger = _ledger(home)
        assert ledger["future"] == {"x": 1}
        state = ledger["projects"][KEY]
        assert state["kept"] == [] and state["someday"] == [1, 2]
        assert state["released"] == ["s1"]

    @pytest.mark.parametrize("old", ["users", "left_open"])
    def test_an_old_landed_users_or_left_open_moves_to_kept(self, home, old):
        (home / "oracle").mkdir()
        landed = {"id": "C1", "entry": "Q1", "ref": "IDEA_1", "session": "s9", "name": NAME,
                  "pid": 4242, "landed_epoch": LANDED, "state": old, "asks": [],
                  "answers": []}
        (home / "oracle" / "chain.json").write_text(json.dumps({
            "version": 1, "projects": {KEY: {"landed": landed}}}))
        hands = Hands()
        step, holder = _step(home, hands, None)
        holder["inputs"] = Inputs(_queue("IDEA_2"))
        step.step(_doc([_window(NOON)]), NOON)
        state = _state(home)
        assert state["landed"] is None and state["kept"][0]["why"] == old
        assert "start" in hands.kinds()

    def test_limits_name_the_kept_hosts(self, home):
        (home / "oracle").mkdir()
        (home / "oracle" / "chain.json").write_text(json.dumps({
            "version": 1, "projects": {KEY: {"kept": [
                {"session": "s9", "host": "h1", "name": NAME, "pid": 4242, "why": "users"},
                {"session": "s8", "host": None, "name": "x", "pid": 1, "why": "users"}]}}}))
        assert chainstep.limits(home, KEY, NOON)["kept"] == ["h1"]
        (home / "oracle" / "chain.json").write_text("[]")
        assert chainstep.limits(home, KEY, NOON)["kept"] == []

    def test_status_carries_kept(self, home):
        (home / "oracle").mkdir()
        (home / "oracle" / "chain.json").write_text(json.dumps({
            "version": 1, "projects": {KEY: {"kept": [{"host": "h1", "why": "users"}]}}}))
        assert chainstep.status(home, NOON)["projects"][KEY]["kept"] == [
            {"host": "h1", "why": "users"}]


class TestOpenWindows:
    def test_pass_over_leaves_out_kept_hosts(self):
        project = _doc([_window(NOON), _window(NOON, host_id="h7", name="x", pid=7),
                        _window(NOON, host_id="h8", alive=None)])["projects"][0]
        assert startsession.open_windows(project) == 2
        assert startsession.open_windows(project, pass_over=["h1"]) == 1
        assert startsession.open_windows(project, pass_over={"h1", "h7"}) == 0


class TestTheCommands:
    def _ledger(self, kept):
        import os

        home = Path(os.environ["INVARIANT_HOME"])
        key = cli_main._project_index().match("demo").key
        HomeStore(home).write(chainstep.LEDGER_FILE, {
            "version": 1, "projects": {key: {"kept": kept}}, "notices": []})
        return home, key

    def test_oracle_next_passes_over_a_kept_window(self, project, capsys, monkeypatch):
        from invariant.oracle import recommend

        key = cli_main._project_index().match("demo").key

        def assess(snapshots, now):
            return {"projects": [{"project": {"key": key, "name": "demo"},
                                  "rows": [_window(now)]}]}

        monkeypatch.setattr(recommend, "assess", assess)
        assert main(["queue", "add", "next"]) == 0
        capsys.readouterr()
        assert main(["oracle", "next", "demo", "--json"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["verdict"] == "wait" and out["facts"]["open_windows"] == 1
        self._ledger([{"session": "s9", "host": "h1", "name": NAME, "pid": 4242,
                       "since": _iso(NOON), "why": "users"}])
        assert main(["oracle", "next", "demo", "--json"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["verdict"] == "start" and out["facts"]["open_windows"] == 0
        assert out["facts"]["kept"] == ["h1"]

    def test_status_names_the_kept_windows(self, project, capsys):
        self._ledger([{"session": "s9", "host": "h1", "name": NAME, "pid": 4242,
                       "since": _iso(NOON), "why": "users"}])
        assert main(["oracle", "chain", "status"]) == 0
        assert "1 window kept open beside the chain" in capsys.readouterr().out
        assert main(["oracle", "chain", "status", "--json"]) == 0
        row = json.loads(capsys.readouterr().out)["projects"][0]
        assert row["kept"][0]["host"] == "h1"
