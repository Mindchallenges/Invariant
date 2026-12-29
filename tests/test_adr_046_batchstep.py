"""ADR-046 increment 8: what the ledger makes of a batch (D4, D6, D7, D9): the tick that fills a free
place, the finished session that fills its own or leaves, the start by hand, and the end.

The choice itself is ``tests/test_adr_046_batch.py``'s.
"""

from __future__ import annotations

import itertools
import json
import random

import pytest
from batch_world import QUIET, World
from test_adr_027_chain import (  # noqa: F401 - autouse
    _fresh_usage,
    _scan_without_a_probe,
)
from test_adr_038_inc2 import KEY, _host, _row

from invariant.core.errors import InvariantError, StateError
from invariant.core.room import NORMAL, TIGHT, Reading
from invariant.oracle import batchstep, chain, chainstep
from invariant.oracle.chain import LEAVES, START, WAIT, ChainSettings, entry_candidate
from invariant.oracle.startpolicy import BY_ORACLE, BY_USER

ROOT = "/work/demo"


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "home"
    (path / "oracle").mkdir(parents=True)
    return path


@pytest.fixture
def world(home):
    return World(home)


def three(world, limit=3, **more):
    ids = [world.add(ref, f"{ref}.py") for ref in ("one", "two", "three", "four")]
    world.batch_on(limit, **more)
    return ids


# -- a tick fills the free places ---------------------------------------------------------


def test_places_are_filled_one_a_minute_up_to_the_limit(world):
    three(world)
    world.tick()
    assert world.started == ["Q1"]
    world.tick(5), world.tick(5)
    assert world.started == ["Q1"], "the next one waits until the minute is over"
    world.minutes(5)
    assert world.started == ["Q1", "Q2", "Q3"] and world.runs == ["Q1", "Q2", "Q3"]
    assert world.why("Q4") == "next, as soon as there is a place and room"
    assert world.state()["batch"]["most"] == 3


def test_a_start_of_the_step_carries_its_parts_and_says_how_many_places_are_taken(world):
    three(world)
    said = world.tick()
    [start] = world.state()["current"]
    assert "Q1" not in world.state()["batch"]["passed"]
    assert start["parts"] == ["one.py"] and start["by"] == BY_ORACLE and "looks" not in start
    assert ("started", "started demo-Q1 for Q1 one: 1 of 3 places are taken now") in said


def test_with_no_batch_nothing_of_it_is_asked(world):
    for ref in ("one", "two"):
        world.add(ref, f"{ref}.py")
    world.step.hands = chainstep.replace(
        world.step.hands, room=lambda: pytest.fail("measured"), share=lambda key: pytest.fail("on"))
    world.minutes(9)
    assert world.started == [], "an idle chain waits ten quiet minutes, as ever"
    world.minutes(3)
    assert world.started == ["Q1"]
    world.minutes(5)
    assert world.started == ["Q1"] and "batch" not in world.state()


def test_one_start_a_minute_holds_over_all_projects(world):
    three(world)
    world.tick()
    ledger = json.loads((world.home / "oracle/chain.json").read_text())
    assert ledger["batch_start_epoch"] == world.now, "one mark for the machine, not the project's"


@pytest.mark.parametrize(("reading", "why"), [
    (Reading(2.3, NORMAL), "waits until this machine is less busy (2.3 per core)"),
    (Reading(0.2, TIGHT), "waits until this machine has more free memory")])
def test_nothing_starts_with_a_busy_machine_and_the_status_says_so(world, reading, why):
    three(world)
    world.reading = reading
    world.minutes(3)
    assert world.started == [] and world.state()["batch"]["hold"] == {"kind": "room", "why": why}
    assert list(world.state()["batch"]["passed"]) == ["Q1", "Q2", "Q3", "Q4"], "the first one too"
    assert world.why("Q1") == "next, as soon as there is a place and room"
    world.reading = QUIET
    world.tick()
    assert world.started == ["Q1"]


def test_a_machine_nobody_can_measure_works_one_at_a_time_and_says_it_once(world):
    three(world)
    world.reading = Reading()
    world.minutes(6)
    assert world.started == ["Q1"]
    assert [s for s in world.said() if "cannot be measured" in s] == [
        "how busy this machine is cannot be measured, so one task runs at a time in demo"]


def test_a_pause_starts_nothing_and_a_resume_goes_on_with_the_batch(world):
    three(world)
    world.tick()
    chainstep.pause(world.home, KEY, "lunch", world.now)
    world.minutes(4)
    assert world.started == ["Q1"] and world.state()["batch"]["entries"][:1] == ["Q1"]
    chainstep.resume(world.home, KEY, world.now)
    world.tick()
    assert world.started == ["Q1", "Q2"]


@pytest.mark.parametrize(("settings", "kind"), [
    (ChainSettings(daily_cap=1), "daily_cap"), (ChainSettings(hours=(1, 2)), "hours")])
def test_the_limits_the_user_set_hold_a_batch_as_a_hand_over(home, settings, kind):
    world = World(home, settings)
    three(world)
    world.minutes(4)
    assert len(world.started) == (1 if kind == "daily_cap" else 0)
    assert world.state()["batch"]["hold"]["kind"] == kind


def test_the_machine_cap_and_the_weeks_allowance_hold_it_too(home):
    world = World(home, usage=lambda: None)
    three(world)
    world.minutes(3)
    assert world.started == [] and world.state()["batch"]["hold"]["kind"] == "weekly_usage"
    world.step.usage, world.step.user_limits = None, lambda: chainstep.UserLimits(machine_cap=2)
    world.minutes(5)
    assert world.started == ["Q1", "Q2"]
    assert world.state()["batch"]["hold"]["kind"] == "machine_cap"


def test_a_setting_nobody_allowed_holds_a_batch_by_its_own_name_and_is_said_once(home):
    loose = ["A setting was loosened."]
    world = World(home)
    world.step.unallowed = lambda: loose
    three(world)
    world.minutes(3)
    hold = world.state()["batch"]["hold"]
    assert world.started == [] and hold["kind"] == "unallowed"
    assert hold["why"].startswith("A setting was loosened.")
    assert len([n for n in world.notifier.sent if "was loosened" in n.message]) == 1
    loose.clear()
    world.minutes(3)
    assert world.started


def test_the_weeks_allowance_is_said_once_in_a_batch_too(home):
    world = World(home, usage=lambda: None)
    three(world)
    world.minutes(3)
    assert len([n for n in world.notifier.sent if "weekly usage" in n.message]) == 1


def test_one_entry_that_did_not_start_is_said_as_one(home):
    world = World(home, ChainSettings(failover=0))
    three(world, limit=2)
    world.no_window = {"Q1"}
    world.minutes(5)
    [said] = [s for s in world.said() if "the oracle fills no free place any more" in s]
    assert said.startswith("1 entry did not start, so the oracle fills no free place any more")
    assert "entries in a row" not in world.state()["batch"]["hold"]["why"]


def test_an_end_that_cannot_close_the_shared_files_is_tried_again_and_loses_nothing(world):
    world.add("one", "a.py")
    world.batch_on(2)
    world.minutes(2)
    world.lands("Q1")
    close, logged = world.files.close, []
    world.step.log = logged.append
    world.files.close = Raises(StateError("its lock was held too long"))
    world.minutes(1)
    state = world.state()
    assert state["current"] == [] and state["batch"]["landed"] == ["Q1"]
    assert not state.get("batches")
    assert any("its lock was held too long" in line for line in logged)
    assert not any("The batch is over" in s for s in world.said())
    world.files.close = close
    world.tick()
    assert world.state().get("batch") is None and len(world.state()["batches"]) == 1


@pytest.mark.parametrize("how", ["leaves", "hands over"])
def test_a_session_that_finishes_then_goes_on_all_the_same(world, how):
    world.add("one", "a.py")
    world.batch_on(2)
    world.minutes(2)
    world.lands("Q1")
    later = world.add("later", "b.py")
    close, world.files.close = world.files.close, Raises(StateError("held"))
    if how == "leaves":
        assert world.step.beside.leaves(KEY, "demo", "/demo", "sQ1", world.now) is False
    else:
        claim(world, "sQ1", entry_candidate(world.queue.find(later)))
        assert world.runs == [later]
    batch = world.state()["batch"]
    assert batch["winding"] == "finished" and batch["landed"] == ["Q1"]
    world.files.close = close
    if how == "hands over":
        world.step.drop_done(KEY, later, "done by hand")
    world.minutes(1)
    assert world.state().get("batch") is None


class Raises:
    """A hand that fails with ``error``."""

    def __init__(self, error: Exception) -> None:
        self.error = error

    def __call__(self, *_args, **_more):
        raise self.error


def test_in_an_ending_batch_one_that_did_not_come_up_is_not_promised_a_second_try(world):
    ledger = {}
    state = {"batch": {"winding": "off"}}
    assert batchstep.tries_again(ledger, state, world.now) == (
        "; it runs in its turn once the batch is over")
    assert ledger["batch_start_epoch"] == world.now


def gives_up(world, works: bool = True) -> list[str]:
    """One task works or none does, and no window opens for the six others."""
    if works:
        world.add("works", "w.py")
    others = [world.add(f"t{n}", f"f{n}.py") for n in range(6)]
    world.batch_on(3)
    if works:
        world.minutes(1), world.tick(1), world.tick(1)
        assert world.runs == ["Q1"]
    world.no_window = set(others)
    world.minutes(16)
    return others


@pytest.mark.parametrize("works", [True, False], ids=["one-works", "nothing-runs"])
def test_a_broken_launcher_fails_two_entries_and_no_more(world, works):
    others = gives_up(world, works)
    assert [e for e in others if world.queue.find(e).state == "failed"] == others[:2]
    assert all(world.queue.find(e).state == "queued" for e in others[2:])
    assert world.state()["batch"]["hold"]["kind"] == "failures" and world.state()["tried"]["failed"] == 2
    [said] = [s for s in world.said() if "the oracle fills no free place any more" in s]
    assert said.startswith("2 entries in a row did not start, so ") and "What runs goes on" in said
    if works:
        assert world.runs == ["Q1"]


@pytest.mark.parametrize("by", ["the step", "a hand-over", "a start by hand", "a resume"])
def test_what_ends_the_row_ends_it_at_once_and_only_once(world, by):
    others = gives_up(world)
    batch = world.state()["batch"]
    world.no_window = set()
    if by == "a resume":
        assert chainstep.resume(world.home, KEY, world.now)["renewed"]
    elif by == "a start by hand":
        by_hand(world, others[2])
    elif by == "a hand-over":
        world.lands("Q1")
        claimed = claim(world, "sQ1", chain.entry_candidate(world.queue.find(others[2])))
        world.step.session_launched(KEY, claimed, {"name": f"demo-{others[2]}", "pid": 5004}, world.now)
        assert world.state()["tried"]["failed"] == 2, "its window is not there yet"
        world.step.session_bound(KEY, claimed, f"s{others[2]}")
    else:
        _tried(world, failed=1)
        world.minutes(2)
    state = world.state()
    assert (state.get("tried") or {}).get("failed", 0) == 0
    assert (state["batch"].get("hold") or {}).get("kind") != "failures", batch["hold"]
    world.minutes(4)
    # what fails after that begins a row of its own, whatever came up before
    _tried(world, failed=1)
    world.tick(), world.tick()
    assert world.state()["tried"]["failed"] == 1


def _tried(world, failed: int) -> None:
    """The row of entries that did not come up, as the step counts it."""
    around = world.step.beside.around
    with around.store.lock(around.ledger_file):
        ledger = around.read()
        around.project(ledger, KEY)["tried"] = {"entries": {}, "failed": failed}
        around.store.write(around.ledger_file, ledger)


@pytest.mark.parametrize("bound", ["a new session", "one it has already"])
def test_with_no_batch_a_start_that_came_up_ends_the_row_as_ever(world, bound):
    entry = world.add("one", "a.py")
    by_hand(world, entry)
    _tried(world, failed=1)
    if bound == "one it has already":
        around = world.step.beside.around
        with around.store.lock(around.ledger_file):
            ledger = around.read()
            around.project(ledger, KEY)["current"][0]["session"] = f"s{entry}"
            around.store.write(around.ledger_file, ledger)
    world.tick()
    assert world.state()["current"][0]["session"] == f"s{entry}"
    assert (world.state().get("tried") or {}).get("failed", 0) == 0


def test_that_it_gave_up_stands_while_every_place_is_taken_and_with_no_next_one(home):
    world = World(home, ChainSettings(failover=0))
    three(world, limit=2)
    world.no_window = {"Q1"}
    world.minutes(5)
    assert world.state()["batch"]["hold"]["kind"] == "failures"
    world.no_window = set()
    world.by_hand("Q3")
    world.queue.remove("Q2"), world.queue.remove("Q4")
    world.minutes(2)
    found = world.state()["batch"]
    assert found["next"] is None and found["hold"]["kind"] == "failures" and world.started == []
    chainstep.resume(home, KEY, world.now)
    world.minutes(1)
    assert world.state()["batch"]["hold"] is None


@pytest.mark.parametrize("error", [StateError("held"), OSError("no such folder")])
def test_a_left_over_record_that_cannot_be_closed_stops_no_tick(world, error):
    world.files.begin(KEY)
    logged = []
    world.step.log = logged.append
    world.files.close = Raises(error)
    world.tick()
    assert any("cannot be read or closed" in line for line in logged)


def test_all_of_them_wait_is_said_of_an_ending_batch_without_a_start_to_come(world):
    three(world, limit=2)
    world.minutes(2)
    ledger = world.step.beside.around
    with ledger.store.lock(ledger.ledger_file):
        found = ledger.read()
        ledger.project(found, KEY)["batch"].update(winding="off", next=None, hold=None)
        ledger.store.write(ledger.ledger_file, found)
    world.waits.update(Q1="waits for you", Q2="waits for you")
    world.minutes(1)
    [said] = [s for s in world.said() if "wait for you" in s]
    assert said == "All 2 tasks of demo wait for you"


def test_an_entry_that_said_nothing_is_told_to_look_first(world):
    world.add("silent", brief="Do the thing.")
    world.batch_on()
    world.tick()
    prompt = world.prompt("Q1")
    assert prompt.startswith("Several tasks of this project run at the same time")
    assert "invariant session start silent-Q1" in prompt
    assert "invariant session parts --unknown --why '<one line>'" in prompt
    assert prompt.endswith("The task: Do the thing.")
    assert world.state()["current"][0]["looks"] is True


def test_a_look_that_is_put_back_gives_its_place_and_starts_again_without_a_look(world):
    world.add("upper", "a.py"), world.add("silent")
    world.batch_on()
    world.minutes(2)
    assert world.runs == ["Q1", "Q2"]
    assert world.says("Q2", "a.py") == "put back"
    said = world.minutes(1)
    assert "yielded" in [what for what, _ in said] and world.runs == ["Q1"]
    assert world.why("Q2") == "waits for upper, which is changing a.py"
    assert world.state()["batch"]["failed"] == [] and world.state()["batch"]["entries"] == ["Q1", "Q2"]
    world.lands("Q1")
    world.minutes(2)
    assert world.started == ["Q1", "Q2", "Q2"]
    assert not world.recorded.calls[-1][2].startswith("Several tasks")


def test_a_session_by_hand_takes_no_place_and_holds_what_it_changed(world):
    world.add("one", "one.py"), world.add("two", "two.py")
    world.batch_on(2)
    world.others = [_row("hand", name="my own work", hosts=[_host(name="mine", hid="hh")])]
    world.tick()
    world.files.shared.joined("hand", "my own work", world.now)
    world.files.shared.reach("hand", "two.py")
    world.minutes(3)
    assert world.runs == ["Q1"]
    assert world.why("Q2") == "waits for my own work, which is changing two.py"
    world.files.shared.over("hand", landed=True)
    world.minutes(2)
    assert world.runs == ["Q1", "Q2"]


def test_an_entry_a_session_by_hand_took_up_is_passed_over_and_the_others_go_on(world):
    three(world), world.add("same file", "one.py")
    world.batch_on(4)
    name = world.by_hand("Q1")
    world.minutes(6)
    assert world.started == ["Q2", "Q3", "Q4"]
    assert world.why("Q1") == (
        f"is taken up by the session {name}, which was started by hand; if that lands its work, close "
        f'the entry: invariant queue done Q1 --reason "<line>"')
    assert world.why("Q5") == "one.py is kept for one, which stands above"
    assert world.prompt("Q2").endswith(
        f"Started ahead of others: Q1 one is taken up by the session {name}, which was started by "
        f"hand."), "what the user can do about it is told to no agent"
    for entry in ("Q2", "Q3", "Q4"):
        world.lands(entry)
    world.minutes(3)
    assert "batch" in world.state(), "it does not end under the user's hands"
    world.queue.mark("Q1", "done"), world.others.clear()
    world.minutes(2)
    assert world.runs == ["Q5"]


def test_once_that_session_is_over_its_entry_is_like_any_other(world):
    three(world)
    world.by_hand("Q1")
    world.minutes(1)
    world.others.clear()
    world.minutes(2)
    assert world.started[:2] == ["Q2", "Q1"]


def test_a_session_by_hand_whose_window_is_gone_does_not_keep_the_batch_on(world):
    world.add("one", "one.py"), world.add("same file", "one.py")
    world.batch_on()
    name = world.by_hand("Q1", alive=False)
    world.minutes(1)
    assert world.runs == ["Q2"], "nothing is kept for what nobody works on"
    assert world.why("Q1") == (
        f"was taken up by the session {name}, started by hand, whose window is gone: go on with it, "
        f"invariant session resume {name}, or end it, invariant session transition abandoned --id "
        f'1a2b3c4d --reason "<line>"')
    world.lands("Q2")
    said = dict(world.minutes(1))["batch over"]
    assert f"Still on the queue: Q1 one, which was taken up by the session {name}" in said
    assert "Q1" not in world.started


def test_one_that_cannot_say_its_files_and_is_worked_on_by_hand_stops_nobody(world):
    world.add("everything", unknown="it renames all"), world.add("silent"), world.add("a", "a.py")
    world.batch_on()
    world.by_hand("Q1")
    world.minutes(1)
    assert world.started == ["Q2"]
    world.says("Q2", "b.py")
    world.minutes(2)
    assert world.runs == ["Q2", "Q3"]


@pytest.mark.parametrize("how", ["hands over", "claims", "by hand"])
def test_no_way_to_start_begins_a_second_session_for_it(world, how):
    three(world, limit=3)
    world.minutes(1)
    world.lands("Q1")
    if how == "claims":
        chosen = next_for(world, "sQ1").candidate
        world.by_hand(chosen.entry)
        with pytest.raises(InvariantError, match="no longer the next"):
            claim(world, "sQ1", chosen)
        return
    name = world.by_hand("Q2")
    if how == "hands over":
        assert next_for(world, "sQ1").candidate.entry == "Q3"
    else:
        with pytest.raises(InvariantError, match=f"Q2 two is taken up by the session {name}"):
            by_hand(world, "Q2")


def test_a_look_that_was_put_back_before_any_tick_saw_its_session_goes_back_at_once(world):
    world.add("upper", "a.py"), world.add("silent")
    world.batch_on()
    world.minutes(2)
    world.unseen_ends = {"Q2"}
    world.ends["sQ2"] = "abandoned"
    world.queue.declare("Q2", ["a.py"])
    world.files.shared.over("Q2", landed=False)
    said = [what for what, _ in world.tick()]
    assert "yielded" in said and "failed" not in said
    assert world.runs == ["Q1"] and world.queue.find("Q2").state == "queued"


def test_without_a_batch_an_unbound_window_is_waited_for_as_ever(world):
    world.add("one", "a.py")
    world.unseen_ends, world.ends["sQ1"] = {"Q1"}, "done"
    world.minutes(14)
    assert world.runs == ["Q1"] and world.state()["current"][0]["session"] is None


# -- what a start is refused for does not hold those below ----------------------------------------


def test_an_entry_whose_start_is_refused_is_said_and_the_next_one_starts(world):
    three(world)
    world.refuses = {"Q1": "one cannot start now: one.py is being changed by somebody"}
    world.tick(), world.tick()
    assert world.started == ["Q2"]
    assert world.why("Q1") == (
        "could not start just now: one cannot start now: one.py is being changed by somebody")
    world.refuses = {}
    world.minutes(1)
    assert world.started == ["Q2", "Q1"], "it is asked again with the next look at the queue"


def test_an_entry_that_cannot_be_marked_on_the_queue_holds_nobody(world):
    three(world)
    begin = world.step.hands.begin

    def refuses(key, entry, ref):
        if entry == "Q1":
            raise InvariantError("the queue is busy")
        return begin(key, entry, ref)

    world.step.hands = chainstep.replace(world.step.hands, begin=refuses)
    world.tick(), world.tick()
    assert world.started == ["Q2"]
    assert world.why("Q1") == "could not start just now: it could not be marked on the queue"


def test_a_look_set_aside_twice_without_an_answer_waits_for_the_user(world):
    world.add("silent"), world.add("a", "a.py")
    world.batch_on()
    for _ in range(2):
        world.minutes(1)
        assert world.runs == ["Q1"]
        world.bound("Q1")
        world.ends["sQ1"] = "abandoned"
        world.files.shared.over("Q1", landed=False)
        world.tick()
        world.ends.clear()
    world.minutes(3)
    assert world.started == ["Q1", "Q1", "Q2"]
    assert world.why("Q1") == (
        "was set aside twice before it said its files; say them for it, invariant queue parts Q1 "
        "<file or folder>..., or take it off the queue")
    world.lands("Q2")
    assert "batch over" in dict(world.minutes(1))


def test_a_project_that_cannot_be_looked_at_starts_nothing(world):
    three(world)
    world.unseen = True
    world.minutes(2)
    assert world.started == []
    assert world.state()["batch"]["hold"] == {
        "kind": "scan", "why": "waits until the project's sessions can be looked at"}
    world.unseen = False
    world.tick()
    assert world.started == ["Q1"]


@pytest.mark.parametrize("record", ["gone", "unreadable"])
def test_a_record_that_goes_away_while_it_is_looked_at_stops_no_tick(world, record):
    world.step.hands = chainstep.replace(world.step.hands, sharing=lambda key: Vanishing(record))
    assert world.tick() == [] and world.tick() == []


class Vanishing:
    """The shared files, there for the first look and not for the second."""

    def __init__(self, how: str) -> None:
        self.how = how

    def look(self):
        if self.how == "gone":
            return
        raise InvariantError("sharing.json is not whole")

    def follow(self, _starts):
        return {}

    def close(self):
        raise AssertionError("closed what was not read")


def test_shared_files_that_cannot_be_read_hold_the_batch_and_it_says_so(world):
    three(world)
    broken = world.step.hands.sharing

    def refuses(_key):
        raise InvariantError("sharing.json is not whole")

    world.step.hands = chainstep.replace(world.step.hands, sharing=refuses)
    world.minutes(2)
    assert world.started == [] and world.state()["batch"]["hold"]["kind"] == "shared"
    world.step.hands = chainstep.replace(world.step.hands, sharing=broken)
    world.minutes(1)
    assert world.started == ["Q1"]


# -- a start that does not come up (D7) --------------------------------------------------------


def test_the_second_try_comes_after_a_minute_then_the_entry_fails_and_the_others_go_on(world):
    three(world)
    world.no_window = {"Q1"}
    said = world.tick()
    assert "it is tried again after a minute at the earliest" in dict(said)["let go"]
    world.tick(30)
    assert world.queue.find("Q1").state == "queued"
    world.tick(31)
    assert world.queue.find("Q1").state == "failed"
    world.minutes(2)
    assert world.runs == ["Q2", "Q3"] and world.state()["batch"]["failed"] == ["Q1"]


def test_too_many_that_do_not_come_up_stop_the_oracle_once_and_a_resume_goes_on(world):
    three(world)
    world.no_window = {"Q1", "Q2", "Q3"}
    world.minutes(8)
    assert [world.queue.find(e).state for e in ("Q1", "Q2", "Q3")] == ["failed", "failed", "queued"]
    hold = world.state()["batch"]["hold"]
    assert hold["kind"] == "failures" and "invariant oracle chain resume demo" in hold["why"]
    assert len([s for s in world.said() if "did not start, so the oracle fills no free place" in s]) == 1
    world.no_window = set()
    chainstep.resume(world.home, KEY, world.now)
    world.minutes(1)
    assert world.runs == ["Q3"]


# -- what asks, is stuck or lost its window (D6) --------------------------------------------------


def test_one_that_asks_keeps_its_place_and_the_others_go_on(world):
    world.add("asks", "a.py"), world.add("needs it", "a.py")
    world.add("after it", "b.py", waits_on=["Q1"]), world.add("free", "c.py")
    world.batch_on(2)
    world.tick()
    world.waits["Q1"] = "waits for you"
    world.minutes(2)
    assert world.runs == ["Q1", "Q4"]
    assert world.why("Q2") == "waits for asks, which is changing a.py and waits for you"
    assert world.why("Q3") == "waits on asks, which is running"


def test_when_all_of_them_wait_it_is_said_once_with_a_sound_and_is_no_pause(world):
    three(world, limit=2)
    world.minutes(2)
    world.waits.update(Q1="waits for you")
    world.minutes(1)
    assert not any("wait for you" in s for s in world.said())
    world.waits.update(Q2="is stuck")
    world.minutes(3)
    [notice] = [n for n in world.notifier.sent if "wait for you" in n.message]
    assert notice.message.startswith("All 2 tasks of demo wait for you.") and notice.sound
    assert world.state()["paused"] is None and world.started == ["Q1", "Q2"]
    world.waits.clear()
    world.minutes(1)
    world.waits.update(Q1="waits for you", Q2="waits for you")
    world.minutes(1)
    assert len([s for s in world.said() if "tasks of demo wait for you" in s]) == 2


# -- the end (D4) -----------------------------------------------------------------------------------


def test_the_batch_ends_when_its_last_own_entry_has_landed(world):
    world.add("one", "a.py"), world.add("two", "a.py")
    world.batch_on()
    later = world.add("queued later", "z.py")
    world.minutes(1)
    world.lands("Q1")
    world.minutes(2)
    assert world.runs == ["Q2"], "what was queued later is not in it"
    world.lands("Q2")
    said = dict(world.minutes(1))
    assert "batch" not in world.state() and world.files.shared is None
    assert said["batch over"] == ("The batch is over: 2 tasks landed. a.py made 1 task wait. demo "
                                  "runs one task at a time again")
    [record] = world.state()["batches"]
    assert record["landed"] == ["Q1", "Q2"] and record["most"] == 1 and record["limit"] == 3
    world.minutes(9)
    assert later not in world.started
    world.minutes(4)
    assert world.runs == [later], "one at a time, after ten quiet minutes, as ever"


def test_an_entry_joins_when_one_of_the_batch_comes_to_wait_for_it(world):
    world.add("blocks", "a.py"), world.add("waits", "a.py")
    world.batch_on(1)
    world.tick()
    later = world.add("queued later", "z.py")
    world.queue.find("Q2").waits_on = [later]
    world.minutes(1)
    assert world.state()["batch"]["entries"] == ["Q1", "Q2", later]


def test_with_a_backlog_task_still_running_nothing_starts_until_it_has_landed(world):
    world.add("own", "a.py")
    world.add("mirrored", "m.py", backlog=True), world.add("another", "n.py", backlog=True)
    world.batch_on(2)
    world.minutes(2)
    assert world.runs == ["Q1", "Q2"] and world.state()["batch"]["filled"] == ["Q2"]
    world.lands("Q1")
    world.minutes(3)
    assert world.runs == ["Q2"] and world.state()["batch"]["winding"] == "finished"
    assert world.files.shared.tasks["Q2"].parts == ("m.py",), "it keeps its files and the guard"
    world.lands("Q2")
    said = dict(world.minutes(1))
    assert said["batch over"].startswith("The batch is over: 2 tasks landed")
    assert "Q3" not in world.started


def test_what_can_never_start_any_more_ends_it_and_is_named(world):
    world.inputs.items = {"IDEA_7": ("open", "accepted")}
    world.add("own", "a.py")
    world.add("IDEA_9 work", "b.py", waits_on=["IDEA_7"])
    world.add("in a loop", "c.py", waits_on=["Q4"]), world.add("too", "d.py", waits_on=["Q3"])
    world.batch_on()
    world.minutes(2)
    assert "batch" in world.state()
    world.lands("Q1")
    said = dict(world.minutes(1))["batch over"]
    assert "Still on the queue: Q2 IDEA_9 work, which waits on IDEA_7, which is accepted" in said
    assert world.state()["batches"][0]["left"] == ["Q2", "Q3", "Q4"]
    assert [world.queue.find(e).state for e in ("Q2", "Q3", "Q4")] == ["queued"] * 3


def test_a_limit_or_a_file_of_a_session_by_hand_ends_no_batch(world):
    world.add("own", "a.py")
    world.batch_on()
    world.files.begin(KEY)
    world.files.shared.joined("hand", "my own work", world.now)
    world.files.shared.reach("hand", "a.py")
    world.minutes(3)
    assert "batch" in world.state()
    world.files.shared.over("hand", landed=True)
    world.reading = Reading(9.0, NORMAL)
    world.minutes(2)
    assert "batch" in world.state()


def test_a_failed_entry_leaves_it_and_what_can_never_start_fails_with_its_reason(world):
    failed = []
    world.step.hands = chainstep.replace(world.step.hands, strand=lambda key, e, reason: (
        failed.append((e, reason)), world.queue.mark(e, "failed", reason=reason)))
    world.add("fails", "a.py"), world.add("after", "b.py", waits_on=["Q1"])
    world.batch_on()
    world.minutes(2)
    world.ends["sQ1"] = "open"
    world.minutes(1)
    assert [e for e, _ in failed] == ["Q2"]
    world.minutes(1)
    assert "batch" not in world.state()
    assert world.state()["batches"][0]["failed"] == ["Q1", "Q2"]


def test_it_goes_on_after_a_restart_in_the_middle(world, home):
    three(world, limit=2)
    world.minutes(1)
    again = World(home)
    again.queue, again.inputs.queue, again.files, again.now = (
        world.queue, world.queue, world.files, world.now)
    again.files.world = again
    again.step.hands = chainstep.replace(again.step.hands, sharing=again.files.answer,
                                         share=again.files.begin)
    again.minutes(2)
    assert again.runs == ["Q1", "Q2"] and again.started == ["Q2"]


def test_shared_files_whose_batch_is_gone_with_the_ledger_are_closed(world, home):
    three(world, limit=1)
    world.minutes(1)
    world.lands("Q1")
    (home / "oracle" / "chain.json").unlink()
    world.tick()
    assert world.files.shared is None


def test_a_record_of_shared_files_that_went_missing_begins_again(world):
    three(world)
    world.minutes(1)
    world.files.shared = None
    world.minutes(1)
    assert set(world.files.shared.tasks) == {"Q1", "Q2"} and world.runs == ["Q1", "Q2"]


def test_the_last_ten_finished_batches_stay(world):
    for n in range(12):
        entry = world.add(f"t{n}", "a.py")
        world.batch_on(entries=[entry])
        world.minutes(1)
        world.lands(entry)
        world.minutes(1)
    kept = world.state()["batches"]
    assert len(kept) == batchstep.BATCHES_KEPT and kept[-1]["landed"] == ["Q12"]


# -- a finished session (D7) ------------------------------------------------------------------------------


def next_for(world, session: str):
    return world.step.beside.next_for(KEY, "demo", ROOT, session, world.now, None)


def claim(world, session: str, candidate):
    return world.step.session_start(KEY, "demo", ROOT, candidate, world.settings, session, world.now)


def test_a_finished_session_fills_its_own_place(world):
    three(world, limit=2)
    world.minutes(2)
    world.lands("Q1")
    before = (world.home / "oracle/chain.json").read_text()
    verdict = next_for(world, "sQ1")
    assert (verdict.verdict, verdict.candidate.entry, verdict.beside) == (START, "Q3", True)
    assert (world.home / "oracle/chain.json").read_text() == before, "a choice writes nothing"
    made = claim(world, "sQ1", verdict.candidate)
    assert made["entry"] == "Q3" and world.runs == ["Q2", "Q3"]
    assert world.queue.find("Q1").state == "done"
    assert world.state()["current"][1]["parts"] == ["three.py"]


def test_it_leaves_while_others_run_and_nothing_can_start(world):
    world.add("one", "a.py"), world.add("two", "b.py"), world.add("needs", "b.py")
    world.batch_on(2)
    world.minutes(2)
    world.lands("Q1")
    verdict = next_for(world, "sQ1")
    assert verdict.verdict == LEAVES and verdict.candidate is None
    assert world.step.beside.leaves(KEY, "demo", ROOT, "sQ1", world.now) is True
    assert world.runs == ["Q2"] and world.queue.find("Q1").state == "done"


@pytest.mark.parametrize("held", ["paused", "busy", "off"])
def test_what_holds_a_start_lets_it_leave_too(world, held):
    three(world, limit=2)
    world.minutes(2)
    world.lands("Q1")
    if held == "paused":
        chainstep.pause(world.home, KEY, "lunch", world.now)
    elif held == "busy":
        world.reading = Reading(4.0, NORMAL)
    else:
        with world.step.store.lock("oracle/chain.json"):
            ledger = world.step.beside.around.read()
            ledger["projects"][KEY]["batch"]["winding"] = "off"
            world.step.store.write("oracle/chain.json", ledger)
    verdict = next_for(world, "sQ1")
    assert verdict.verdict == LEAVES
    assert {"paused": "lunch", "busy": "less busy", "off": "nothing new starts"}[held] in \
        verdict.reasons[0]


def test_with_nobody_else_running_and_a_busy_machine_its_window_waits(world):
    three(world, limit=2)
    world.minutes(1)
    world.lands("Q1")
    world.reading = Reading(4.0, NORMAL)
    assert next_for(world, "sQ1").verdict == WAIT
    assert world.step.beside.leaves(KEY, "demo", ROOT, "sQ1", world.now) is False


def test_the_last_one_ends_the_batch_in_the_same_write_and_goes_on_as_ever(world):
    world.add("one", "a.py")
    world.batch_on()
    later = world.add("later", "z.py")
    world.minutes(1)
    world.lands("Q1")
    assert next_for(world, "sQ1") is None, "the choice is chain.successor's again"
    found = chain.Candidate("queue", "later", entry=later)
    claim(world, "sQ1", found)
    state = world.state()
    assert "batch" not in state and world.runs == [later] and len(state["batches"]) == 1
    assert world.files.shared is None


def test_of_two_that_finish_together_the_second_is_the_last(world):
    world.add("one", "a.py"), world.add("two", "b.py")
    world.batch_on()
    world.minutes(3)
    world.lands("Q1"), world.lands("Q2")
    assert next_for(world, "sQ1").verdict == LEAVES and next_for(world, "sQ2").verdict == LEAVES
    leaves = world.step.beside.leaves
    assert leaves(KEY, "demo", ROOT, "sQ1", world.now) is True
    assert leaves(KEY, "demo", ROOT, "sQ2", world.now) is False
    assert "batch" not in world.state() and next_for(world, "sQ2") is None


def test_where_the_step_was_quicker_the_claim_is_refused_and_the_limit_holds(world):
    three(world, limit=2)
    world.minutes(2)
    world.lands("Q1")
    verdict = next_for(world, "sQ1")
    world.minutes(1)  # the tick settles Q1 and fills its place
    assert world.runs == ["Q2", "Q3"]
    with pytest.raises(InvariantError, match="no longer the next"):
        claim(world, "sQ1", verdict.candidate)
    assert world.runs == ["Q2", "Q3"]


@pytest.mark.parametrize("seed", range(25))
def test_the_limit_is_never_passed_with_the_step_and_hand_overs_racing(home, seed):
    rng, world = random.Random(seed), World(home)
    for n in range(10):
        world.add(f"t{n}", *rng.sample(["a.py", "b.py", "c.py", "d.py", "e.py"], rng.choice([1, 2])))
    world.batch_on(3)
    chosen: dict[str, object] = {}
    for _ in range(300):
        if "batch" not in world.state():
            break
        move = rng.choice(["tick", "tick", "lands", "chooses", "claims"])
        running = [e for e in world.runs if world.ends.get(f"s{e}") is None]
        landed = [e for e in world.runs if world.ends.get(f"s{e}")]
        if move == "tick":
            world.tick(rng.choice([5, 61]))
        elif move == "lands" and running:
            world.lands(rng.choice(running))
        elif move == "chooses" and landed:
            entry = rng.choice(landed)
            chosen[entry] = next_for(world, f"s{entry}")
        elif move == "claims" and chosen:
            entry, verdict = chosen.popitem()
            if verdict is not None and verdict.verdict == START:
                try:
                    claim(world, f"s{entry}", verdict.candidate)
                except InvariantError:
                    pass
                # the window of a hand-over's start comes up at once here
                for start in world.state()["current"]:
                    if start["state"] == "launching":
                        world.step.session_launched(
                            KEY, {"id": start["id"], "entry": start["entry"], "reserved": True},
                            {"name": f"demo-{start['entry']}", "pid": 9}, world.now)
            elif verdict is not None:
                world.step.beside.leaves(KEY, "demo", ROOT, f"s{entry}", world.now)
        assert len(world.runs) <= 3 and len(set(world.runs)) == len(world.runs)
        held = [set(s["parts"] or []) for s in world.state().get("current") or []
                if world.ends.get(f"s{s['entry']}") is None]
        assert all(not a & b for a, b in itertools.combinations(held, 2))
    assert "batch" not in world.state(), "it comes to its end"
    assert world.state()["batches"][0]["most"] <= 3
    assert all(e.state == "done" for e in world.queue.entries)


# -- a start by hand (D7) -----------------------------------------------------------------------------------


def by_hand(world, entry: str):
    found = chain.entry_candidate(world.queue.find(entry))
    return world.step.start_now(KEY, "demo", ROOT, found, world.settings, world.now)


def test_a_start_by_hand_needs_a_place_and_free_files(world):
    world.add("one", "a.py"), world.add("blocked", "a.py"), world.add("b", "b.py"), world.add("silent")
    world.batch_on(3)
    outside = world.add("outside", "z.py")
    world.minutes(1)
    with pytest.raises(InvariantError, match=r"Q2 blocked cannot start now: a\.py is being changed by "
                                             r"one"):
        by_hand(world, "Q2")
    with pytest.raises(InvariantError, match=f"--add {outside}"):
        by_hand(world, outside)
    by_hand(world, "Q3")
    by_hand(world, "Q4")
    assert world.prompt("Q4").startswith("Several tasks")
    assert world.runs == ["Q1", "Q3", "Q4"] and world.state()["current"][1]["by"] == BY_USER
    with pytest.raises(InvariantError, match="all 3 places"):
        by_hand(world, "Q2")
    assert world.state()["batch"]["most"] == 3


def test_a_start_by_hand_waits_for_the_answer_of_a_look_above_it(world):
    world.add("silent"), world.add("declared", "a.py")
    world.batch_on()
    world.minutes(1)
    with pytest.raises(InvariantError, match="silent, which stands above, says its files first"):
        by_hand(world, "Q2")


def test_a_start_by_hand_waits_for_one_that_runs_by_itself(world):
    world.add("everything", unknown="it renames all"), world.add("silent")
    world.batch_on()
    world.minutes(1)
    with pytest.raises(InvariantError, match="waits for everything, which runs by itself"):
        by_hand(world, "Q2")
