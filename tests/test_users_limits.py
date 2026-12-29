"""The two limits of the user's own file, asked anew by whoever acts on them (DEC_ADR_050_D3).

The page reads them with each read. What starts the tasks must not go by older ones, nor by the
shipped ones where the file cannot be read.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from batch_world import World
from test_adr_038_inc2 import KEY, NOON
from test_oracle_scan import make_project

from invariant.cli import main as cli_main
from invariant.core.errors import InvariantError, StateError
from invariant.core.home import load_user_config, user_config_path
from invariant.core.queue import FAILED, Queue
from invariant.core.room import NORMAL, Reading
from invariant.oracle import batchstep, chain, chainstep, chainview
from invariant.oracle.chain import Candidate, ChainSettings
from invariant.oracle.usage import PlanUsage

BROKEN = "chain: ["
UNCHECKED = "Your own settings on this Mac cannot be checked: "


@pytest.fixture
def config():
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")
    return path


@pytest.fixture
def world(tmp_path, config):
    """One project whose week is at 60 %, over the user's own file as it stands at each step."""
    made = World(tmp_path, usage=lambda: PlanUsage(60.0, None, None, None, made.now))
    made.step.user_limits = lambda: chainstep.limits_of(load_user_config())
    for ref in ("one", "two", "three"):
        made.add(ref, f"{ref}.py")
    return made


def weekly(limit: float) -> str:
    return f"chain:\n  weekly_usage_max: {limit}\n"


def cap(most: int) -> str:
    return f"chain:\n  machine_cap: {most}\n"


def idle(world) -> dict:
    return world.state().get("idle") or {}


class TestTheWeeksLimit:
    def test_lowered_between_two_steps_it_holds_the_next(self, world, config):
        world.minutes(8)
        config.write_text(weekly(40))
        world.minutes(20)
        assert world.started == []
        assert (idle(world)["limit"], idle(world)["due_epoch"]) == (chain.WEEKLY_USAGE, None)
        assert "chain.weekly_usage_max (40%)" in idle(world)["withheld"]

    def test_raised_it_lets_go(self, world, config):
        config.write_text(weekly(40))
        world.minutes(20)
        assert world.started == []
        config.write_text(weekly(80))
        world.minutes(12)
        assert world.started == ["Q1"]

    def test_so_it_is_with_tasks_side_by_side(self, world, config):
        world.batch_on()
        world.tick()
        assert world.started == ["Q1"]
        config.write_text(weekly(40))
        world.minutes(5)
        assert world.started == ["Q1"]
        assert "(40%)" in world.state()["batch"]["hold"]["why"]
        config.write_text("")
        world.minutes(1)
        assert world.started == ["Q1", "Q2"]


    def test_the_reason_of_a_batch_is_the_present_limits_at_the_next_step(self, world, config):
        config.write_text(weekly(40))
        world.batch_on()
        world.tick()
        assert "(40%)" in world.state()["batch"]["hold"]["why"]
        config.write_text(weekly(50))
        world.tick(5)
        assert "(50%)" in world.state()["batch"]["hold"]["why"]


class TestTheMostTasksAtOnce:
    def test_lowered_and_raised_with_tasks_side_by_side(self, world, config):
        world.batch_on()
        world.tick()
        config.write_text(cap(1))
        world.minutes(5)
        assert world.started == ["Q1"]
        assert world.state()["batch"]["hold"]["kind"] == chain.MACHINE_CAP
        config.write_text(cap(2))
        world.minutes(3)
        assert world.started == ["Q1", "Q2"]

    def test_an_idle_chain_is_judged_by_it_too(self, world, config, monkeypatch):
        judged = []
        successor = chain.successor
        monkeypatch.setattr(chain, "successor", lambda **asked: (
            judged.append(asked["machine_cap"]) or successor(**asked)))
        for text in (cap(3), cap(1), ""):
            config.write_text(text)
            world.tick()
        assert judged == [3, 1, None]


class TestAFileNobodyCanRead:
    @pytest.mark.parametrize("batch", [False, True])
    def test_broken_between_two_steps_nothing_starts(self, world, config, batch):
        config.write_text(weekly(80))
        if batch:
            world.batch_on()
        world.tick(1)
        begun = list(world.started)
        config.write_text(BROKEN)
        world.minutes(20)
        assert world.started == begun
        assert world.step._hold.kind == chainstep.UNALLOWED
        assert world.step._hold.reason.startswith(UNCHECKED)
        held = world.state()["batch"]["hold"]["kind"] if batch else idle(world)["limit"]
        assert held == chainstep.UNALLOWED
        config.write_text(weekly(80))
        world.minutes(12)
        assert len(world.started) > len(begun)

    @pytest.mark.parametrize("text", [BROKEN, "chain:\n  weekly_usage_max: lots\n", "- 1\n"])
    def test_broken_at_the_start_nothing_starts_and_it_is_said_once(self, world, config, text):
        config.write_text(text)
        world.minutes(20)
        assert world.started == []
        assert len([said for said in world.said() if UNCHECKED in said]) == 1
        config.write_text("")
        world.minutes(12)
        assert world.started == ["Q1"]

    @pytest.mark.parametrize("error", [StateError("torn"), PermissionError("no"),
                                       UnicodeDecodeError("utf-8", b"\xff", 0, 1, "no text")])
    def test_whatever_keeps_it_from_being_read(self, world, error):
        def torn():
            raise error

        world.step.user_limits = torn
        world.minutes(15)
        assert world.started == [] and world.step._hold.kind == chainstep.UNALLOWED

    def test_a_hand_over_claims_nothing(self, world, config):
        config.write_text(BROKEN)
        with pytest.raises(InvariantError, match="cannot be checked"):
            world.step.session_start(KEY, "demo", "/r", Candidate("queue", "one", entry="Q1"),
                                     ChainSettings(), "s9", world.now)
        assert world.state().get("current") in (None, [])


    def test_a_finished_session_of_a_batch_is_told_what_holds_it_and_nothing_breaks(self, world, config):
        world.batch_on()
        world.tick()
        world.lands("Q1")
        config.write_text(BROKEN)
        found = world.step.beside.next_for(KEY, "demo", "/r", "sQ1", world.now, UNCHECKED)
        assert found.verdict != chain.START and found.reasons == [UNCHECKED]


class TestOneStepOneValue:
    def test_it_is_asked_once_in_a_step_and_before_what_is_loosened(self, tmp_path):
        asked = []

        def limits():
            asked.append("limits")
            return chainstep.UserLimits(95 if len(asked) < 3 else 1, 2)

        world = World(tmp_path, usage=lambda: PlanUsage(60.0, None, None, None, world.now))
        world.step.unallowed = lambda: asked.append("loosened") or []
        for ref in ("one", "two"):
            world.add(ref, f"{ref}.py")
        world.batch_on()
        world.step.user_limits = limits
        world.tick()
        assert world.started == ["Q1"], "the whole step went by its first answer"
        assert asked == ["limits", "loosened"]
        assert world.step._machine_cap() == 2 and asked[2:] == ["limits"], "outside it is asked anew"

    def test_why_a_line_waits_is_judged_at_once_and_not_a_minute_later(self, world, config):
        """An open conversation has the queue looked at once a minute."""
        config.write_text(weekly(40))
        world.tick()
        world.by_hand("Q3")
        world.tick()
        assert "(40%)" in idle(world)["withheld"]
        config.write_text(weekly(50))
        world.tick(5)
        assert "(50%)" in idle(world)["withheld"]
        config.write_text("")
        world.tick(5)
        assert idle(world)["withheld"] is None and idle(world)["window"]


class TestWhyALineWaits:
    """The reason stands in the ledger, and the page takes it from there: so it is that of the last
    step and not of one a minute ago."""

    def closed(self) -> ChainSettings:
        hour = datetime.fromtimestamp(NOON, timezone.utc).astimezone().hour
        return ChainSettings(hours=((hour + 3) % 24, (hour + 4) % 24))

    @pytest.fixture
    def beside(self, world):
        """The service hours are over, and a conversation is open that the chain does not follow."""
        world.inputs.settings = self.closed()
        world.by_hand("Q3")
        world.tick()
        assert (idle(world)["limit"], bool(idle(world)["window"])) == (chain.HOURS, True)
        return world

    def test_the_hours_are_taken_away(self, beside):
        beside.inputs.settings = ChainSettings()
        beside.tick(5)
        assert (idle(beside)["limit"], idle(beside)["withheld"]) == (None, None)

    def test_the_queue_is_another(self, beside):
        assert idle(beside)["work"] == "Q1 one"
        beside.queue.mark("Q1", FAILED)
        beside.tick(5)
        assert idle(beside)["work"] == "Q2 two"

    def test_a_conversation_is_opened_and_closed_just_after_a_look(self, beside):
        beside.inputs.settings, beside.others = ChainSettings(), []
        beside.tick(5)
        assert idle(beside)["window"] is None and idle(beside)["due_epoch"]
        beside.by_hand("Q3")
        beside.tick(5)
        assert idle(beside)["window"] and idle(beside)["due_epoch"] is None, "no start is promised"
        beside.others = []
        beside.tick(5)
        assert idle(beside)["window"] is None and idle(beside)["due_epoch"] == beside.now + 600

    def test_so_it_is_with_tasks_side_by_side(self, world):
        world.inputs.settings = self.closed()
        world.batch_on()
        world.tick()
        assert world.state()["batch"]["hold"]["kind"] == chain.HOURS
        world.inputs.settings = ChainSettings()
        world.tick(5)
        assert world.state()["batch"]["hold"] is None and world.started == ["Q1"]
        world.inputs.settings = ChainSettings(daily_cap=1)
        world.tick(5)
        assert world.state()["batch"]["hold"]["kind"] == chain.DAILY_CAP

    def test_a_busy_machine_stays_the_reason_until_it_is_measured_again(self, world):
        world.batch_on()
        world.tick()
        world.reading = Reading(2.3, NORMAL)
        world.tick(61)
        busy = world.state()["batch"]["hold"]
        assert busy["kind"] == batchstep.ROOM
        world.tick(5)
        assert world.state()["batch"]["hold"] == busy

    def test_and_is_none_while_no_start_is_tried(self, world):
        """A task elsewhere started just now, so for a minute nobody measures the machine here."""
        world.batch_on()
        world.tick()
        world.reading = Reading(2.3, NORMAL)
        world.tick(61)
        path = world.home / "oracle/chain.json"
        ledger = json.loads(path.read_text())
        path.write_text(json.dumps({**ledger, "batch_start_epoch": world.now}))
        world.tick(5)
        assert world.state()["batch"]["hold"] is None

    def test_a_refused_start_is_not_asked_for_at_each_step(self, world):
        world.refuses["Q1"] = "its parts are held"
        world.batch_on()
        world.tick()
        assert "Q1" in world.state()["batch"]["refused"]
        del world.refuses["Q1"]
        world.tick(5)
        assert "Q1" in world.state()["batch"]["refused"]


class TestTheWiring:
    def test_the_watchers_step_asks_the_file_each_time(self, config, tmp_path):
        make_project(tmp_path, "Billing")
        step = cli_main._oracle_chain_step(cli_main._project_index(), None)
        config.write_text(weekly(40))
        assert step.user_limits() == chainstep.UserLimits(40, None)
        config.write_text(cap(3))
        assert step.user_limits() == chainstep.UserLimits(95, 3)

    def test_a_watcher_starts_with_a_file_nobody_can_read_and_holds(self, config, tmp_path):
        make_project(tmp_path, "Billing")
        config.write_text(BROKEN)
        step = cli_main._oracle_chain_step(cli_main._project_index(), None)
        assert step.step({"projects": []}, 1.0) == []
        assert step._hold.kind == chainstep.UNALLOWED

    def test_a_hand_over_is_held_by_it_as_by_a_loosened_setting(self, config, tmp_path, monkeypatch):
        manifest = make_project(tmp_path, "Billing")
        monkeypatch.setattr(cli_main, "_oracle_plan_usage", lambda index: lambda: None)
        config.write_text(BROKEN)
        held = cli_main._hand_over_limits(manifest, "s1")
        assert held["usage"].startswith(UNCHECKED) and held["machine_cap"] is None

    def test_the_page_is_told_that_it_cannot_be_read(self, config):
        limit = cli_main._weekly_limit
        config.write_text(weekly(40))
        assert limit() == 40
        config.write_text(BROKEN)
        with pytest.raises(InvariantError):
            limit()


class TestWhatThePageMakesOfIt:
    def read(self, tmp_path, reading, limit, given=None):
        def ledger(_home):
            at = {"at": "then", "at_epoch": given} if given is not None else None
            return {"projects": {KEY: {"idle": None}}, "usage": {"greenlight": at}}

        document = {"projects": [{"project": {"key": KEY, "name": "demo", "root": str(tmp_path)},
                                  "rows": [], "unread": None}]}
        queue = Queue()
        queue.add("one", added_by="user")
        return chainview.ChainReader(
            tmp_path, usage=lambda: reading, cap=limit, clock=lambda: 1000.0, ledger=ledger,
            queues=lambda root: queue, titles=lambda root, ref: None, standings=lambda root: {},
            settings=lambda root: ChainSettings()).read(document)

    @pytest.mark.parametrize("reading, given", [
        (PlanUsage(60.0, None, None, None, 990.0), None), (None, None), (None, 999.0)])
    def test_no_limit_and_nothing_to_go_ahead_with(self, tmp_path, reading, given):
        def torn():
            raise StateError("torn")

        read = self.read(tmp_path, reading, torn, given)
        assert (read["usage"]["hold"], read["usage"]["cap"]) == ("unchecked", None)
        assert read["offered"] == [] and read["usage"]["why"] is None
        assert read["projects"][KEY]["status"] != chainview.HELD, "the week's share does not hold it"
