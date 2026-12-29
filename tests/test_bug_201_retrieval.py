"""The chain retrieves its unfinished job itself, or says why not (BUG_201).

ADR-038 rulings 15 and 16, D17 to D22: a followed job whose window is gone is reopened
on its own conversation, three tries further apart each time; what cannot be
retrieved is reported stuck and said once, never failed and never paused; a
started entry nobody follows is settled by its session's record; an idle chain
starts its next work after ten quiet minutes (ruling 16), bounded. The hands are recorders: no test opens a window.
"""

from __future__ import annotations

import pytest
from chain_shape import only
from test_adr_038_inc2 import (
    HOUR,
    KEY,
    NOON,
    Hands,
    Inputs,
    _doc,
    _host,
    _queue,
    _row,
    _state,
    _step,
    _user_start,
)

from invariant.core.errors import InvariantError
from invariant.core.queue import DONE, FAILED, QUEUED, STARTED, Queue
from invariant.oracle import chain, chainstep, startpolicy
from invariant.oracle.chain import ChainSettings
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.scan import ROW_HOST
from invariant.oracle.usage import PlanUsage

TREE = "/work/demo/.wt/s9"
#: The followed start's own window, as a host names it.
OWN = {"launched_name": "demo-IDEA_1", "pid": 4242}
MINUTE = 60.0


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "home"
    path.mkdir()
    return path


def _job(alive, hid="h9", pid=4242, **row):
    return _row("s9", hosts=[_host(name="demo-IDEA_1", pid=pid, hid=hid, alive=alive)],
                worktree=TREE, name="job", **row)


def _orphan(**host):
    found = _host(hid="o1", alive=True)
    found.update(host)
    return {"kind": ROW_HOST, "session_id": None, "hosts": [found]}


class _World:
    """One followed start, ticked: what the watcher saw at each minute."""

    def __init__(self, home, look=None, bind=True, **step):
        self.home, self.hands, self.notifier = home, Hands(), RecordingNotifier()
        self.running: set[int] = set()
        self.step, self.holder = _step(home, self.hands, notifier=self.notifier,
                                       alive=lambda pid: pid in self.running, **step)
        if look is not None:
            self.step.hands = chainstep.replace(self.step.hands, look=look)
        self.now = NOON
        _user_start(self.step)
        if bind:
            self.tick(_job(True), after=30)

    def tick(self, *rows, after=5.0) -> list[str]:
        self.now += after
        return [a["action"] for a in self.step.step(_doc(rows), self.now)]

    def lose(self, *rows, after=chainstep.GONE_SECONDS) -> list[str]:
        """The window seen gone, and still gone ``after`` seconds later."""
        rows = rows or (_job(False),)
        return self.tick(*rows) + self.tick(*rows, after=after)

    @property
    def opened(self) -> int:
        return self.hands.kinds().count("resume")

    @property
    def current(self) -> dict:
        return _state(self.home)["current"]

    def said(self) -> list[str]:
        return [n.message for n in self.notifier.sent if "started" not in n.subtitle]


# -- D18: which windows count ----------------------------------------------------------


class TestWhichWindowsHoldItBack:
    def test_an_unrelated_open_window_does_not(self, home):
        world = _World(home)
        other = _row("s2", hosts=[_host(hid="h2")], name="other")
        assert world.lose(_job(False), _orphan(cwd="/work/demo"), other) == ["reopened"]

    def test_clear_in_the_window_opens_nothing_and_is_said_once(self, home):
        world = _World(home)
        cleared = (_job(None), _orphan(launched_name="demo-IDEA_1", pid=4242))
        assert world.lose(*cleared) == []
        assert world.tick(*cleared, after=chainstep.SAID_SECONDS) == ["stuck"]
        assert world.tick(*cleared, after=HOUR) == []
        assert world.opened == 0
        assert world.current["lost"]["why"] == "beside"

    def test_what_cannot_be_told_opens_nothing_and_is_said_once(self, home):
        world = _World(home)
        assert world.lose(_job(None)) == []
        assert "lost" not in world.current
        assert world.tick(_job(None), after=chainstep.SAID_SECONDS) == ["stuck"]
        assert world.tick(_job(None), after=HOUR) == []
        assert world.opened == 0
        assert "cannot be told" in world.said()[-1]

    def test_a_window_the_user_resumed_it_in_is_followed(self, home):
        world = _World(home)
        world.lose()
        world.lose(_job(False, pid=5151))
        assert world.current["lost"]["why"] == "again"
        world.tick(_row("s9", hosts=[_host(hid="h-mine")], worktree=TREE), after=HOUR)
        assert "lost" not in world.current
        assert world.opened == 1

    def test_the_minute_starts_over_when_what_is_known_changes(self, home):
        world = _World(home)
        world.lose(_job(None), after=9 * MINUTE)
        assert world.tick(_job(False)) == []
        assert world.tick(_job(False), after=chainstep.GONE_SECONDS) == ["reopened"]


class TestTheLastLook:
    """A fresh scan stands between the reservation and the window (D18)."""

    def _look(self, *rows):
        return lambda key: _doc(rows)["projects"][0]

    def test_a_window_back_by_then_withdraws_the_reopen(self, home):
        world = _World(home, look=self._look(_job(True)))
        assert world.lose() == []
        assert world.opened == 0
        assert world.current["reopens"] == []
        assert "lost" not in world.current
        assert world.said() == []

    def test_a_session_that_landed_by_then_is_not_reopened(self, home):
        world = _World(home, look=self._look())
        assert world.lose() == []
        assert world.opened == 0

    def test_still_gone_it_opens(self, home):
        assert _World(home, look=self._look(_job(False))).lose() == ["reopened"]

    @pytest.mark.parametrize("answer", ["raises", "unread"])
    def test_a_look_that_fails_opens_nothing_and_spends_the_try(self, home, answer):
        def raises(key):
            raise InvariantError("no manifest")
        world = _World(home, look=raises if answer == "raises" else lambda key: None)
        assert world.lose() == ["not reopened"]
        assert world.opened == 0
        assert len(world.current["reopens"]) == 1


# -- D19: the tries ----------------------------------------------------------------------


class TestTheTries:
    def _spend(self, world):
        world.lose()
        for delay in chainstep.REOPEN_DELAYS[1:]:
            world.lose(after=delay)

    def test_three_tries_further_apart_then_stuck(self, home):
        world = _World(home)
        assert world.lose() == ["reopened"]
        assert world.lose() == ["not reopened"]  # said when it is seen gone again
        assert world.tick(_job(False), after=3 * MINUTE) == []
        assert world.tick(_job(False), after=MINUTE) == ["reopened"]
        assert world.lose() == ["not reopened"]
        assert world.tick(_job(False), after=13 * MINUTE) == []
        assert world.tick(_job(False), after=MINUTE) == ["reopened"]
        assert world.lose() == ["not reopened"]
        assert world.tick(_job(False), after=24 * HOUR) == []
        assert world.opened == 3
        assert (world.current["lost"]["why"], world.current["lost"]["next_epoch"]) == (
            "spent", None)

    def test_nothing_is_failed_requeued_or_paused(self, home):
        world = _World(home)
        self._spend(world)
        world.lose()
        world.tick(_job(False), after=24 * HOUR)
        assert not {"fail", "requeue"} & set(world.hands.kinds())
        assert _state(home)["paused"] is None
        assert world.current["session"] == "s9"
        assert [n.sound for n in world.notifier.sent][-1] is not None
        assert "invariant oracle chain resume demo" in world.said()[-1]

    def test_a_window_that_lasted_renews_them(self, home):
        world = _World(home)
        self._spend(world)
        for _ in range(3):
            world.tick(_job(True), after=chainstep.REOPEN_LASTED_SECONDS / 2)
        assert world.current["reopens"] == []
        assert world.lose() == ["reopened"]

    def test_a_window_that_did_not_last_does_not(self, home):
        world = _World(home)
        self._spend(world)
        world.tick(_job(True), after=MINUTE)
        world.tick(_job(True), after=chainstep.REOPEN_LASTED_SECONDS - MINUTE)
        assert world.lose() == ["not reopened"]
        assert world.opened == 3

    def test_chain_resume_renews_them_paused_or_not(self, home):
        world = _World(home)
        self._spend(world)
        world.lose()
        out = chainstep.resume(home, KEY, world.now)
        assert (out["was"], out["renewed"]) == (None, True)
        assert world.tick(_job(False)) == ["reopened"]
        assert chainstep.resume(home, KEY, world.now)["renewed"] is True

    def test_chain_resume_that_changes_nothing_does_not_say_the_job_again(self, home):
        world = _World(home)
        world.lose(_job(None), after=chainstep.SAID_SECONDS)
        assert world.current["lost"]["why"] == "unknown"
        assert chainstep.resume(home, KEY, world.now)["renewed"] is False
        assert world.current["lost"]["said"] == ["unknown"]
        assert world.tick(_job(None), after=MINUTE) == []

    def test_chain_resume_with_nothing_tried_renews_nothing(self, home):
        world = _World(home)
        assert chainstep.resume(home, KEY, world.now) == {"was": None, "renewed": False}

    def test_an_opening_that_fails_is_a_try_and_is_tried_again(self, home):
        world = _World(home)
        world.hands.resume_error = InvariantError("no tmux")
        assert world.lose() == ["not reopened"]
        assert "no tmux" in world.said()[-1]
        assert world.tick(_job(False), after=MINUTE) == []  # said already
        world.hands.resume_error = None
        assert world.tick(_job(False), after=4 * MINUTE) == ["reopened"]
        assert world.opened == 2

    def test_a_pause_spends_none_and_says_nothing(self, home):
        world = _World(home)
        chainstep.pause(home, KEY, "by hand", world.now)
        assert world.lose() == []
        assert world.tick(_job(False), after=HOUR) == []
        assert (world.current["lost"]["why"], world.current["reopens"]) == ("paused", [])
        assert world.said() == []

    def test_an_opening_in_flight_is_waited_for(self, home):
        world = _World(home)
        world.step._send_reopen = lambda *a: None  # the watcher stopped mid-opening
        world.lose()
        assert world.tick(_job(False), after=MINUTE) == []
        assert len(world.current["reopens"]) == 1

    def test_no_conversation_is_said_and_opens_nothing(self, home):
        world = _World(home)
        assert world.lose(_job(False, hid=None)) == ["not reopened"]
        assert (world.opened, world.current["lost"]["why"]) == (0, "no_conversation")

    def test_a_later_start_of_another_session_is_said(self, home):
        world = _World(home)
        world.step._succeeded = lambda state, current: True
        assert world.lose() == ["not reopened"]
        assert (world.opened, world.current["lost"]["why"]) == (0, "succeeded")

    def test_an_older_ledger_that_spent_its_one_reopen_gets_three(self, home):
        world = _World(home)
        store = world.step.store
        with store.lock(chainstep.LEDGER_FILE):
            ledger = store.read(chainstep.LEDGER_FILE)
            only(ledger["projects"][KEY]["current"]).update(resumed_hosts=["h9"], crash_said="h9")
            store.write(chainstep.LEDGER_FILE, ledger)
        assert world.lose() == ["reopened"]


# -- D17: a start that never bound --------------------------------------------------------


class TestAStartThatNeverBound:
    def _seen(self, home):
        world = _World(home, bind=False)
        world.running.add(4242)
        world.tick(_orphan(**OWN))
        return world

    def test_a_clean_end_leaves_no_row_and_lets_it_go(self, home):
        world = self._seen(home)
        world.running.clear()
        assert world.lose(_orphan(cwd="/work/demo")) == ["let go"]
        assert "requeue" in world.hands.kinds()

    def test_clear_leaves_its_process_so_nothing_is_let_go(self, home):
        world = self._seen(home)
        assert world.lose(_row("s2", hosts=[])) == []
        assert world.tick(after=chainstep.SAID_SECONDS) == ["stuck"]
        assert world.tick(after=HOUR) == []
        assert world.current["lost"]["why"] == "unstarted"
        assert "requeue" not in world.hands.kinds()
        world.running.clear()
        assert world.lose(_row("s2", hosts=[])) == ["let go"]

    def test_cleared_and_typed_into_it_is_still_its_window(self, home):
        world = self._seen(home)
        assert world.tick(_orphan(hid="o2", **OWN), after=HOUR) == []
        assert "lost" not in world.current


# -- D20: an entry nobody follows --------------------------------------------------------


class TestAnEntryNobodyFollows:
    """Settled by its session's record, with the rules a followed start ends by."""

    def _world(self, home, end, *refs, state=STARTED, session="s7", **step):
        queue = _queue("IDEA_1", *refs or ("IDEA_7",))
        queue.mark("Q2", state, session=session)
        world = _World(home, inputs=Inputs(queue), ends={"s7": end}, **step)
        return world

    def _marks(self, world, entry="Q2"):
        return [c[0::3][0] if c[0] != "mark" else c[3] for c in world.hands.calls
                if len(c) > 2 and c[2] == entry]

    @pytest.mark.parametrize("end,did", [
        ("done", "done"), ("partial", "fail"), ("open", "fail"), ("missing", "fail"),
        ("abandoned", "fail"),
    ])
    def test_it_ends_as_its_session_did(self, home, end, did):
        world = self._world(home, end)
        assert self._marks(world) == [did]

    def test_a_session_set_aside_before_any_work_yields(self, home):
        hands = Hands()
        step, _ = _step(home, hands, inputs=Inputs(_queue("IDEA_1", "IDEA_7")),
                        ends={"s7": "abandoned"})
        step.reader("").queue.mark("Q2", STARTED, session="s7")
        step.work_free = lambda root, sid: sid == "s7"
        assert [a["action"] for a in step.step(_doc(), NOON)] == ["yielded"]
        assert "requeue" in hands.kinds()

    def test_a_live_session_is_left_alone(self, home):
        world = self._world(home, "live")
        assert self._marks(world) == []

    def test_a_session_whose_record_cannot_be_read_is_left_alone(self, home):
        world = self._world(home, "live")

        def unreadable(root, sid):
            raise InvariantError("no such root")
        world.step.session_end = unreadable
        world.tick(_job(True), after=chainstep.SETTLE_SECONDS)
        assert self._marks(world) == []

    @pytest.mark.parametrize("state", [QUEUED, DONE, FAILED])
    def test_only_started_entries_are_read(self, home, state):
        assert self._marks(self._world(home, "missing", state=state)) == []

    def test_the_followed_start_and_the_landed_window_are_untouched(self, home):
        world = self._world(home, "done")
        assert world.current["entry"] == "Q1"
        assert _state(home)["landed"] is None

    def test_a_failed_ones_session_no_longer_holds_the_project(self, home):
        self._world(home, "open")
        assert "s7" in _state(home)["released"]

    def test_the_followed_starts_own_entries_are_its_own(self, home):
        world = self._world(home, "live", session="s9")
        world.step.session_end = lambda root, sid: "missing"
        world.tick(_job(True), after=chainstep.SETTLE_SECONDS)
        assert self._marks(world) == []

    def test_a_continuation_is_judged_by_the_session_it_resumes(self, home):
        queue = _queue("IDEA_1")
        queue.add("job", added_by="session", resumes="s7")
        queue.mark("Q2", STARTED)
        world = _World(home, inputs=Inputs(queue), ends={"s7": "live"})
        assert self._marks(world) == []
        world.step.session_end = lambda root, sid: "done" if sid == "s7" else "live"
        world.tick(_job(True), after=chainstep.SETTLE_SECONDS)
        assert self._marks(world) == ["done"]

    def test_a_reproduction_is_routed_by_its_verdict(self, home):
        queue = _queue("BUG_1")
        queue.mark("Q1", STARTED, session="s7")
        hands = Hands()
        step, _ = _step(home, hands, inputs=Inputs(queue), ends={"s7": "partial"})
        routed = []
        step.hands = chainstep.replace(
            step.hands, reproduced=lambda key, entry, outcome: routed.append((entry, outcome)))
        step.outcome = lambda root, ref, residue: f"red@{residue}"
        with step.store.lock(chainstep.LEDGER_FILE):
            step.store.write(chainstep.LEDGER_FILE, {"version": 1, "projects": {KEY: {"starts": [
                {"id": "C1", "entry": "Q1", "session": "s7", "reproduce": True, "residue": 2,
                 "outcome": None}]}}})
        step.step(_doc(), NOON)
        assert routed == [("Q1", "red@2")]
        assert _state(home)["starts"][0]["outcome"] == "done"

    def test_a_start_keeps_what_the_verdict_needs(self, home):
        assert {"reproduce", "residue"} <= set(_state(_World(home).home)["starts"][0])

    def test_one_with_no_session_is_said_once_and_left(self, home):
        world = self._world(home, "live", session=None)
        assert [m for m in world.said() if "Q2 IDEA_7" in m and "queue done" in m]
        assert world.tick(_job(True), after=chainstep.SETTLE_SECONDS) == []
        assert self._marks(world) == []

    def test_it_is_read_every_ten_minutes(self, home):
        world = self._world(home, "live")
        reads = []
        reader = world.step.reader
        world.step.reader = lambda root: reads.append(root) or reader(root)
        world.tick(_job(True), after=MINUTE)
        assert reads == []
        world.tick(_job(True), after=chainstep.SETTLE_SECONDS)
        assert len(reads) == 1

    def test_a_queue_that_cannot_be_read_costs_only_that_look(self, home):
        world = self._world(home, "live")

        def broken(root):
            raise InvariantError("queue.json is not JSON")
        world.step.reader = broken
        assert world.tick(_job(True), after=chainstep.SETTLE_SECONDS) == []


# -- D21: an idle chain starts its next work (ruling 16) ----------------------------------------


class _Idle:
    """A chain that follows nothing, ticked by the minute; ``fresh`` is what the
    last look sees instead of the tick's own rows."""

    def __init__(self, home, queue=None, settings=None, **step):
        self.home, self.hands, self.notifier = home, Hands(), RecordingNotifier()
        self.queue = queue if queue is not None else _queue("IDEA_1", "IDEA_2")
        self.settings = settings or ChainSettings()
        self.step, self.holder = _step(
            home, self.hands, inputs=Inputs(self.queue, self.settings),
            notifier=self.notifier, settings=self.settings, **step)
        self.rows, self.fresh, self.looks = (), None, 0
        self.up = True
        self.step.hands = chainstep.replace(
            self.step.hands, look=self._look, start=self._start, begin=self._begin,
            fail=self._fail, requeue=self._requeue)

    def _look(self, key):
        self.looks += 1
        rows = self.rows if self.fresh is None else self.fresh
        return None if rows is False else _doc(rows)["projects"][0]

    def _start(self, key, label, prompt, entry=None):
        self.hands.calls.append(("start", key, label, prompt))
        if not self.up:
            raise InvariantError("no tmux")
        return {"name": f"demo-{label}", "pid": 4242}

    def _begin(self, key, entry, ref):
        if entry is None:
            entry = self.queue.add(ref, added_by="oracle").id
        self.queue.mark(entry, STARTED)
        return entry

    def _fail(self, key, entry, reason):
        self.hands.calls.append(("fail", key, entry, reason))
        self.queue.mark(entry, FAILED, reason=reason)

    def _requeue(self, key, entry, to):
        self.hands.calls.append(("requeue", key, entry, to))
        self.queue.requeue(entry, to)

    def tick(self, minutes, *rows) -> list[str]:
        self.rows = rows
        self.now = NOON + minutes * MINUTE
        return [a["action"] for a in self.step.step(_doc(rows), self.now)]

    def started(self) -> list[str]:
        return [c[2] for c in self.hands.calls if c[0] == "start"]

    def state(self, name):
        return _state(self.home).get(name)


class TestAnIdleChain:
    def test_it_starts_the_first_ready_entry_after_ten_minutes_not_before(self, home):
        idle = _Idle(home)
        assert idle.tick(0) + idle.tick(9.9) == []
        assert idle.started() == []
        assert idle.tick(10) == ["started"]
        assert idle.started() == ["IDEA_1"]
        current = idle.state("current")
        assert (current["entry"], current["by"], current["state"]) == ("Q1", "oracle", "running")
        assert idle.state("starts")[-1]["by"] == "oracle"
        assert idle.state("idle") is None
        [note] = idle.notifier.sent
        assert "Q1 IDEA_1" in note.message and "nothing had run for 10 minutes" in note.message

    def test_two_ticks_never_start_two(self, home):
        idle = _Idle(home)
        idle.tick(0)
        idle.tick(10)
        assert idle.tick(10.1) + idle.tick(10.2) == []
        assert idle.started() == ["IDEA_1"]

    def test_two_watchers_never_start_two(self, home):
        idle = _Idle(home)
        idle.tick(0)
        other, _ = _step(home, idle.hands, inputs=Inputs(idle.queue, idle.settings))
        other.hands = idle.step.hands
        look = idle.step.hands.look

        def raced(key):
            """The other watcher's whole tick, between this one's plan and its claim."""
            idle.step.hands = chainstep.replace(idle.step.hands, look=look)
            other.hands = idle.step.hands
            other.step(_doc(), idle.now)
            return look(key)
        idle.step.hands = chainstep.replace(idle.step.hands, look=raced)
        assert idle.tick(10) == []
        assert idle.started() == ["IDEA_1"]

    def test_a_paused_chain_starts_nothing(self, home):
        idle = _Idle(home)
        idle.tick(0)
        chainstep.pause(home, KEY, "by hand", NOON)
        assert idle.tick(10) + idle.tick(600) == []
        assert idle.state("idle") is None

    def test_a_pause_made_while_it_looked_holds_it(self, home):
        idle = _Idle(home)
        idle.tick(0)
        look = idle.step.hands.look

        def paused(key):
            chainstep.pause(home, KEY, "by hand", NOON)
            return look(key)
        idle.step.hands = chainstep.replace(idle.step.hands, look=paused)
        assert idle.tick(10) == []
        assert idle.started() == []

    def test_the_weekly_usage_holds_it(self, home):
        idle = _Idle(home, usage=lambda: PlanUsage(
            weekly=99.0, weekly_resets_at=None, five_hour=1.0, five_hour_resets_at=None,
            read_at=NOON + 600))
        idle.tick(0)
        idle.tick(10)
        idle.tick(25)
        assert idle.started() == []

    @pytest.mark.parametrize("settings, cap", [
        (ChainSettings(daily_cap=1), None), (ChainSettings(hours=(1, 2)), None),
        (ChainSettings(), 0),
    ])
    def test_a_limit_the_user_set_holds_it_and_is_named(self, home, settings, cap):
        idle = _Idle(home, settings=settings)
        idle.step.user_limits = lambda: chainstep.UserLimits(machine_cap=cap)
        if settings.daily_cap:
            store = idle.step.store
            with store.lock(chainstep.LEDGER_FILE):
                store.write(chainstep.LEDGER_FILE, {"version": 1, "projects": {KEY: {"starts": [
                    {"id": "C1", "day": chainstep.local_day(NOON)}]}}})
        assert idle.tick(0) + idle.tick(10) + idle.tick(20) == []
        assert idle.started() == []
        said = idle.state("idle")
        assert said["withheld"] in chain.idle_line(said)
        assert said["limit"] == (chain.DAILY_CAP if settings.daily_cap else
                                 chain.HOURS if settings.hours else chain.MACHINE_CAP)

    def test_only_proposals_start_nothing(self, home):
        queue = _queue("IDEA_1", mode="propose")
        idle = _Idle(home, queue=queue)
        idle.tick(0)
        assert "started" not in idle.tick(10) + idle.tick(20)
        assert idle.state("idle") is None

    def test_a_chain_of_the_propose_mode_starts_nothing(self, home):
        idle = _Idle(home, settings=ChainSettings(queue="propose"))
        idle.tick(0)
        assert "started" not in idle.tick(10) + idle.tick(20)

    def test_a_loop_holds_it(self, home):
        queue = _queue("IDEA_1", "IDEA_2", "IDEA_3")
        queue.find("Q1").waits_on = ["Q2"]
        queue.find("Q2").waits_on = ["Q1"]
        idle = _Idle(home, queue=queue)
        idle.tick(0)
        assert "started" not in idle.tick(10) + idle.tick(20)

    def test_an_open_window_holds_it_and_is_named(self, home):
        idle = _Idle(home)
        idle.tick(0)
        window = _orphan(launched_name="mine")
        assert idle.tick(9, window) + idle.tick(30, window) == []
        said = idle.state("idle")
        assert said["window"] == {"name": "mine", "session": None}
        assert "mine" in chain.idle_line(said)
        assert idle.tick(31) + idle.tick(40) == []  # ten minutes from its close
        assert idle.tick(41) == ["started"]

    def test_a_session_open_in_a_window_is_named_by_its_name(self, home):
        idle = _Idle(home)
        idle.tick(0, _row("s3", hosts=[_host(hid="h3")], name="mine"))
        assert idle.state("idle")["window"] == {"name": "mine", "session": "s3"}

    def test_a_window_with_no_name_is_still_said(self, home):
        idle = _Idle(home)
        idle.tick(0, _orphan(launched_name=None))
        assert "a Claude window with no name" in chain.idle_line(idle.state("idle"))

    def test_a_kept_window_holds_nothing(self, home):
        idle = _Idle(home)
        with idle.step.store.lock(chainstep.LEDGER_FILE):
            idle.step.store.write(chainstep.LEDGER_FILE, {"version": 1, "projects": {KEY: {
                "kept": [{"why": "users", "host": "o1", "name": "w", "gone_since_epoch": None,
                          "session": "s0"}]}}})
        kept = _orphan(launched_name="w")
        idle.tick(0, kept)
        assert idle.tick(10, kept) == ["started"]

    def test_a_waiting_window_is_told_and_not_raced(self, home):
        idle = _Idle(home)
        with idle.step.store.lock(chainstep.LEDGER_FILE):
            idle.step.store.write(chainstep.LEDGER_FILE, {"version": 1, "projects": {KEY: {
                "kept": [{"why": "withheld", "host": "o1", "name": "w", "tty": "ttys009",
                          "gone_since_epoch": None, "session": "s0"}]}}})
        waiting = _orphan(launched_name="w")
        assert idle.tick(0, waiting) == ["told"]
        assert idle.tick(10, waiting) + idle.tick(60, waiting) == []
        assert idle.started() == []

    @pytest.mark.parametrize("seen", ["a window", "nothing readable"])
    def test_the_fresh_look_stands_before_the_start(self, home, seen):
        idle = _Idle(home)
        idle.tick(0)
        idle.fresh = (_orphan(),) if seen == "a window" else False
        assert idle.tick(10) == []
        assert (idle.looks, idle.started()) == (1, [])
        idle.fresh = None
        assert idle.tick(19.9) == []  # the ten minutes start over
        assert idle.tick(20) == ["started"]

    def test_an_entry_taken_off_while_it_looked_is_not_started(self, home):
        idle = _Idle(home)
        idle.tick(0)
        idle.queue.remove("Q1")
        assert idle.tick(10) == ["started"]
        assert idle.started() == ["IDEA_2"]

    def test_a_session_with_no_window_does_not_hold_it_and_is_named(self, home):
        idle = _Idle(home)
        parked = _row("s3", hosts=[_host(hid="h3", alive=False)], name="mine")
        idle.tick(0, parked)
        assert idle.tick(10, parked) == ["started"]
        assert "mine is unfinished" in idle.notifier.sent[0].message

    def test_nothing_to_start_is_not_idle(self, home):
        idle = _Idle(home)
        idle.tick(0)
        assert idle.state("idle")["work"] == "Q1 IDEA_1"
        idle.holder["inputs"] = Inputs()
        idle.tick(1)
        assert idle.state("idle") is None

    def test_a_queue_that_cannot_be_read_starts_nothing(self, home):
        idle = _Idle(home)
        idle.tick(0)
        look = idle.step.hands.look

        def broken(key):
            def unreadable(root):
                raise InvariantError("queue.json is not JSON")
            idle.step.reader = unreadable
            return look(key)
        idle.step.hands = chainstep.replace(idle.step.hands, look=broken)
        assert idle.tick(10) == []

    def test_a_backlog_item_is_started_when_the_backlog_is_auto(self, home):
        idle = _Idle(home, queue=Queue(), settings=ChainSettings(backlog="auto"))
        idle.holder["inputs"].ready = [chain.Ready("IDEA_9", "nine", "accepted")]
        idle.tick(0)
        assert idle.tick(10) == ["started"]
        assert idle.state("current")["ref"] == "IDEA_9"

    def test_without_the_hand_to_look_the_ticks_own_read_answers(self, home):
        idle = _Idle(home)
        idle.step.hands = chainstep.replace(idle.step.hands, look=None)
        idle.tick(0)
        assert idle.tick(10) == ["started"]


class TestAStartThatDoesNotComeUp:
    """Once more, then failed, then the next; never a loop, never a pause (D21)."""

    def _run(self, idle, first, last, *rows):
        return [a for minute in range(first, last) for a in idle.tick(minute, *rows)]

    def test_a_window_that_does_not_open_is_tried_once_more_then_failed(self, home):
        idle = _Idle(home)
        idle.up = False
        idle.tick(0)
        assert idle.tick(10) == ["let go"]
        assert "no tmux" in idle.notifier.sent[-1].message
        assert idle.queue.find("Q1").state == QUEUED
        assert self._run(idle, 11, 21) == []
        assert idle.tick(21) == ["failed"]
        assert idle.queue.find("Q1").state == FAILED
        assert idle.queue.find("Q1").reason == "2 starts of it did not come up"

    def test_then_the_next_entry_and_then_it_stops_and_says_so_once(self, home):
        idle = _Idle(home, queue=_queue("IDEA_1", "IDEA_2", "IDEA_3"))
        idle.up = False
        did = self._run(idle, 0, 600)
        assert did == ["let go", "failed", "let go", "failed", "idle"]
        assert idle.started() == ["IDEA_1", "IDEA_1", "IDEA_2", "IDEA_2"]
        assert idle.queue.find("Q3").state == QUEUED
        assert idle.state("paused") is None
        assert [e.ref for e in idle.queue.entries] == ["IDEA_1", "IDEA_2", "IDEA_3"]
        note = idle.notifier.sent[-1]
        assert note.sound is not None and "oracle chain resume demo" in note.message
        assert idle.state("idle")["failed"] == 2

    def test_failover_sets_how_many_entries_may_fail(self, home):
        idle = _Idle(home, settings=ChainSettings(failover=0))
        idle.up = False
        assert self._run(idle, 0, 200) == ["let go", "failed", "idle"]

    def test_chain_resume_and_the_users_start_begin_the_count_anew(self, home):
        idle = _Idle(home, settings=ChainSettings(failover=0))
        idle.up = False
        self._run(idle, 0, 60)
        assert chainstep.resume(home, KEY, idle.now)["renewed"] is True
        idle.up = True
        assert "started" in self._run(idle, 60, 72)
        idle.tick(73)
        assert idle.state("current") is not None

    def test_a_window_gone_before_it_binds_counts(self, home):
        idle = _Idle(home)
        idle.tick(0)
        idle.tick(10)
        gone = _orphan(hid="o1", alive=False, **OWN)
        assert idle.tick(11, gone) == []
        assert idle.tick(12, gone) == ["let go"]
        assert idle.state("tried") == {"entries": {"Q1": 1}, "failed": 0}
        self._run(idle, 13, 23)
        assert idle.started() == ["IDEA_1", "IDEA_1"]

    def test_the_watchers_own_process_is_not_a_launcher_that_waits(self, home):
        idle = _Idle(home)
        idle.step.pid_alive = lambda pid: pid == chainstep.os.getpid()
        idle.tick(0)
        idle.tick(10)
        gone = _orphan(hid="o1", alive=False, **OWN)
        idle.tick(11, gone)
        assert idle.tick(12, gone) == ["let go"]

    def test_a_window_open_and_never_bound_is_left_and_its_entry_failed(self, home):
        idle = _Idle(home)
        idle.tick(0)
        idle.tick(10)
        window = _orphan(hid="o1", **OWN)
        assert self._run(idle, 11, 30, window) == []
        assert idle.tick(31, window) == ["failed"]
        assert idle.queue.find("Q1").reason == startpolicy.UNBOUND
        assert "close" not in idle.hands.kinds()
        # it is an open window now: it holds the queue, by name, until it closes
        assert self._run(idle, 32, 60, window) == []
        assert idle.state("idle")["window"]["name"] == "demo-IDEA_1"

    def test_a_start_that_binds_begins_the_count_anew(self, home):
        idle = _Idle(home)
        idle.up = False
        idle.tick(0)
        idle.tick(10)
        idle.up = True
        assert "started" in self._run(idle, 11, 22)
        idle.tick(22, _row("s9", hosts=[_host(name="demo-IDEA_1", pid=4242)]))
        assert idle.state("current")["session"] == "s9"
        assert idle.state("tried") is None


# -- D22: what is reported ------------------------------------------------------------------


class TestWhatIsReported:
    def test_the_chain_in_one_word(self):
        def said(**state):
            return chainstep.standing({"paused": None, "current": [], **state})
        lost = {"why": "spent"}
        assert said() == "idle"
        assert said(current=[{"state": "launching"}]) == "starting"
        assert said(current=[{"state": "running"}]) == "running"
        assert said(current=[{"state": "running", "lost": lost}]) == "stuck"
        assert said(paused={"reason": "x"}, current=[{"state": "running", "lost": lost}]) == "paused"

    @pytest.mark.parametrize("why", sorted(chain.LOST_WORDS))
    def test_every_reason_has_words_filled(self, why):
        current = {"entry": "Q1", "ref": "IDEA_1", "session": "s9", "reopens": [{}],
                   "lost": {"why": why, "since_epoch": NOON, "next_epoch": NOON + 300,
                            "label": "job", "project": "demo"}}
        line = chain.lost_line(current)
        assert "Q1 IDEA_1" in line and "{" not in line

    def test_the_jobs_nothing_will_reopen(self, home):
        world = _World(home)
        assert chainstep.lost_jobs(home) == {}
        world.lose()
        world.lose()
        assert chainstep.lost_jobs(home) == {}  # the next try is due by itself
        for delay in chainstep.REOPEN_DELAYS[1:]:
            world.lose(after=delay)
        world.lose()
        [(key, lost)] = chainstep.lost_jobs(home).items()
        assert key == (KEY, "s9")
        assert lost["why"] == "spent"

    def test_a_paused_job_is_not_one(self, home):
        world = _World(home)
        chainstep.pause(home, KEY, "by hand", world.now)
        world.lose()
        assert chainstep.lost_jobs(home) == {}

    def test_an_unreadable_ledger_names_none(self, home):
        (home / "oracle").mkdir(exist_ok=True)
        (home / "oracle" / "chain.json").write_text("{", "utf-8")
        assert chainstep.lost_jobs(home) == {}
