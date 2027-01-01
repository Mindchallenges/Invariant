"""Too little free space holds what would start by itself, and each heavy run (ADR-051 D8, D12).

Every test says itself how much is free: none asks this machine. Nothing here deletes anything.
"""

from __future__ import annotations

import json
import threading

import pytest
from batch_world import World
from test_adr_027_inc2b import _domain
from test_adr_027_inc2b import project as project  # noqa: PLC0414 - a fixture
from test_adr_038_inc2 import KEY, _doc, _host, _row

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import home, settings
from invariant.core.errors import (
    InvariantError,
    LimitsCrossed,
    ManifestError,
    TurnNotReached,
)
from invariant.core.heavyturn import MARK, HeavyTurn, Run
from invariant.core.home import user_config_path
from invariant.oracle import chain, chainstep, chainview
from invariant.oracle.chain import Candidate, ChainSettings
from invariant.oracle.usage import PlanUsage

GB = 1_000_000_000


def space(free: float | None, **limits):
    from invariant.core.space import Limits, Space

    return Space(None if free is None else int(free * GB), Limits(**limits))


@pytest.fixture
def config():
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")
    return path


# -- the limits (D12) -------------------------------------------------------------------


class TestTheLimits:
    def test_the_usual_ones_hold_where_nothing_is_set(self):
        found = home.space_limits(home.load_user_config())
        assert (found.warn_below, found.starts_from, found.runs_from, found.tell_above) == (
            100, 50, 20, 10)

    def test_they_are_read_from_the_users_own_file(self, config):
        config.write_text("storage: {warn_below: 80, starts_from: 40, runs_from: 15, tell_above: 5}\n")
        found = home.space_limits(home.load_user_config())
        assert (found.warn_below, found.starts_from, found.runs_from, found.tell_above) == (
            80, 40, 15, 5)

    @pytest.mark.parametrize("text, both", [
        ("{runs_from: 60}", ("storage.runs_from is 60", "storage.starts_from is 50")),
        ("{starts_from: 120}", ("storage.starts_from is 120", "storage.warn_below is 100")),
        ("{warn_below: 40}", ("storage.starts_from is 50", "storage.warn_below is 40")),
        ("{warn_below: 90, starts_from: 30, runs_from: 31}",
         ("storage.runs_from is 31", "storage.starts_from is 30")),
    ])
    def test_in_the_wrong_order_the_file_is_refused_naming_both(self, config, text, both):
        config.write_text(f"storage: {text}\n")
        with pytest.raises(ManifestError) as refused:
            home.load_user_config()
        assert all(one in str(refused.value) for one in both)
        crossed = refused.value
        assert isinstance(crossed, LimitsCrossed)
        assert both == tuple(f"{one} is {crossed.holds[one]}" for one in (crossed.lower, crossed.upper))
        assert str(config.name) in str(refused.value)

    @pytest.mark.parametrize("text", ["{starts_from: 0}", "{starts_from: true}", "{runs_from: 1.5}",
                                      "{tell_above: lots}", "{invented: 3}", "[1]"])
    def test_what_is_no_limit_is_refused(self, config, text):
        config.write_text(f"storage: {text}\n")
        with pytest.raises(ManifestError, match="storage"):
            home.load_user_config()

    def test_equal_ones_are_in_order(self, config):
        config.write_text("storage: {warn_below: 50, starts_from: 50, runs_from: 50}\n")
        assert home.space_limits(home.load_user_config()).runs_from == 50

    @pytest.mark.parametrize("key, lock, order", [
        ("storage.warn_below", "free", "none"), ("storage.starts_from", "looser", "lower"),
        ("storage.runs_from", "looser", "lower"), ("storage.tell_above", "free", "none")])
    def test_which_of_them_need_the_passkey(self, key, lock, order):
        found = settings.catalogue().find(key)
        assert found is not None, f"nobody described {key}"
        assert (found.entry.lock, found.entry.order, found.entry.on) == (lock, order, "mac")
        assert key in home.accepted_keys()

    def test_a_lower_limit_that_nobody_allowed_is_found(self, config):
        from invariant.cli.setting_wiring import mac_settings, unallowed

        mac_settings().begin("2026-12-31")
        assert unallowed() == []
        config.write_text("storage: {starts_from: 30}\n")
        (said,) = unallowed()
        assert said.startswith("New tasks need this much space went from ") and "30 GB" in said
        config.write_text("storage: {starts_from: 60, warn_below: 120, tell_above: 50}\n")
        assert unallowed() == [], "more room, and what is neither, needs nobody's word"


# -- what would start by itself (D8) ----------------------------------------------------


@pytest.fixture
def world(tmp_path):
    made = World(tmp_path, usage=lambda: PlanUsage(10.0, None, None, None, made.now))
    made.free = 44
    made.step.space = lambda: space(made.free)
    for ref in ("one", "two", "three"):
        made.add(ref, f"{ref}.py")
    return made


def idle(world) -> dict:
    return world.state().get("idle") or {}


class TestTheChain:
    def test_under_the_limit_nothing_starts_and_the_line_says_why(self, world):
        world.minutes(20)
        assert world.started == []
        assert (idle(world)["limit"], idle(world)["due_epoch"]) == (chain.SPACE, None)
        assert "44 GB are free" in idle(world)["withheld"] and "50" in idle(world)["withheld"]
        assert "Q1 one is next, and waits" in chain.idle_line(idle(world))

    @pytest.mark.parametrize("free", [50, 51, 86, 300, None])
    def test_at_the_limit_over_it_or_unknown_it_starts(self, world, free):
        world.free = free
        world.minutes(12)
        assert world.started == ["Q1"]

    def test_just_under_it_is_under_it(self, world):
        world.free = 49.999
        world.minutes(20)
        assert world.started == [] and "49 GB" in idle(world)["withheld"]

    def test_once_there_is_room_it_goes_on_by_itself(self, world):
        world.minutes(20)
        world.free = 50
        world.minutes(12)
        assert world.started == ["Q1"]

    def test_the_hold_is_no_notice_of_its_own(self, world):
        """The alert on the free space says it: one thing, one alert."""
        world.minutes(20)
        assert world.said() == []

    def test_no_go_ahead_lifts_it(self, world):
        world.step.usage = lambda: None
        chainstep.greenlight(world.home, world.now, None, 95)
        world.minutes(20)
        assert world.started == []

    def test_the_setting_comes_first_then_the_space_then_the_budget(self, world):
        world.step.unallowed = lambda: ["A setting was loosened."]
        world.step.usage = lambda: PlanUsage(99.0, None, None, None, world.now)
        world.tick()
        assert idle(world)["limit"] == chain.UNALLOWED
        world.step.unallowed = list
        world.tick()
        assert idle(world)["limit"] == chain.SPACE
        world.free = 60
        world.tick()
        assert idle(world)["limit"] == chain.WEEKLY_USAGE

    def test_a_batch_fills_no_free_place(self, world):
        world.batch_on()
        world.minutes(5)
        assert world.started == []
        held = world.state()["batch"]["hold"]
        assert held["kind"] == chain.SPACE and "44 GB" in held["why"]
        world.free = 80
        world.minutes(3)
        assert "Q1" in world.started

    def test_what_is_under_way_goes_on(self, world):
        world.free = 60
        world.minutes(12)
        assert world.runs == ["Q1"]
        world.free = 3
        world.minutes(5)
        assert world.runs == ["Q1"] and world.started == ["Q1"]

    def test_a_start_by_the_user_goes_ahead(self, world):
        entry = world.queue.find("Q1")
        _said, opened = world.step.start_now(KEY, "demo", "/r", chain.entry_candidate(entry),
                                             ChainSettings(), world.now)
        assert opened is not None and world.started == ["Q1"]

    def test_a_lost_conversation_is_opened_again(self, world):
        world.free = 60
        world.minutes(12)
        world.tick()
        world.free, rows = 3, [_row("sQ1", name="job-Q1", hosts=[
            _host(name="demo-Q1", pid=5001, hid="hQ1", alive=False)])]
        world.document = lambda: _doc(rows)
        world.minutes(3)
        assert [call[0] for call in world.recorded.calls].count("resume") == 1


class TestAFinishedSession:
    def claim(self, world, candidate):
        return world.step.session_start(KEY, "demo", "/r", candidate, ChainSettings(), "s9", world.now)

    def test_its_claim_is_refused_naming_the_space(self, world):
        with pytest.raises(InvariantError, match="44 GB are free"):
            self.claim(world, Candidate("queue", "one", entry="Q1"))
        assert world.state().get("current") in (None, [])

    def test_its_own_continuation_is_no_new_task(self, world):
        assert self.claim(world, Candidate("queue", "one", entry="Q1", resumes="s9"))["reserved"]

    @pytest.mark.parametrize("free, verdict", [(44, "wait"), (50, "start"), (None, "start")])
    def test_what_it_would_hand_over_to(self, project, monkeypatch, capsys, free, verdict):
        from test_adr_038_inc1 import _landed_session, _sessions

        sid = _landed_session(project, monkeypatch)
        _sessions(project).transition(sid, "torn_down", force=True, reason="test fixture")
        _domain(project).add("the first thing")
        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(free))
        monkeypatch.setattr(cli_main, "_oracle_plan_usage",
                            lambda index: lambda: PlanUsage(1.0, None, None, None, 9e12))
        capsys.readouterr()
        assert main(["session", "next", "--id", sid, "--dry-run", "--json"]) == 0
        found = json.loads(capsys.readouterr().out)
        assert found["verdict"] == verdict
        assert (free == 44) == any("44 GB are free" in why for why in found["reasons"])

    def test_a_live_one_goes_on_in_a_new_conversation(self, project, monkeypatch, capsys):
        from test_adr_038_inc1 import _sessions

        session = _sessions(project).start("more")
        _sessions(project).plan_add(session.id, "part two")
        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(3))
        monkeypatch.setattr(cli_main, "_oracle_plan_usage",
                            lambda index: lambda: PlanUsage(1.0, None, None, None, 9e12))
        capsys.readouterr()
        assert main(["session", "next", "--id", session.id, "--dry-run", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["verdict"] == "start"


class TestWhatTheCommandsSay:
    @pytest.fixture
    def short(self, project, monkeypatch):
        _domain(project).add("the first thing")
        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(44))
        return project

    def test_oracle_next(self, short, capsys):
        capsys.readouterr()
        assert main(["oracle", "next", "demo", "--json"]) == 0
        found = json.loads(capsys.readouterr().out)
        assert (found["verdict"], found["limit"]) == ("wait", chain.SPACE)
        assert found["facts"]["space"] == {"free": 44, "holds_starts": True, "holds_runs": False}
        assert any("44 GB are free" in why for why in found["reasons"])

    def test_oracle_chain_status(self, short, capsys, monkeypatch):
        capsys.readouterr()
        assert main(["oracle", "chain", "status", "demo"]) == 0
        assert "space: only 44 GB are free" in capsys.readouterr().out
        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(None))
        assert main(["oracle", "chain", "status", "demo", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["space"] == {
            "free": None, "holds_starts": False, "holds_runs": False}
        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(300))
        assert main(["oracle", "chain", "status", "demo"]) == 0
        assert "space:" not in capsys.readouterr().out

    @pytest.mark.parametrize("free, said", [
        (86, "86 GB are free on this machine. Under 50 no new task starts by itself."),
        (44, "Only 44 GB are free on this machine. No new task starts by itself until 50 are."),
        (14, ("Only 14 GB are free on this machine. No new task starts by itself until 50 are, "
              "and no test run or build begins until 20 are.")),
        (100, None), (None, None)])
    def test_session_start(self, project, monkeypatch, capsys, free, said):
        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(free))
        capsys.readouterr()
        assert main(["session", "start", "a-task"]) == 0
        out = capsys.readouterr().out
        assert (said in out) if said else ("GB" not in out)

    def test_the_page_has_a_state_of_its_own_for_it(self):
        assert chainview.LIMIT_SPACE == chain.SPACE and chain.SPACE in chainview._LIMITS


# -- a heavy run (D8) -------------------------------------------------------------------


class Room:
    """What the machine lacks, as a test says it, and a clock that runs while somebody waits."""

    def __init__(self, *free: int | None) -> None:
        self.frees, self.now, self.asked = list(free), 1000.0, 0
        self.said: list[str] = []
        self.then = lambda: None

    def lacking(self):
        from invariant.core.space import no_room_to_run

        self.asked += 1
        free = self.frees[0] if len(self.frees) == 1 else self.frees.pop(0)
        return no_room_to_run(space(free))

    def pause(self, seconds: float) -> None:
        self.now += seconds
        self.then()

    def turn(self, folder, **more) -> HeavyTurn:
        return HeavyTurn(folder, **{"environ": {}, "clock": lambda: self.now, "pause": self.pause,
                                    "say": self.said.append, "lacking": self.lacking, **more})


@pytest.fixture
def folder(tmp_path):
    return tmp_path / "turns"


class TestAHeavyRun:
    @pytest.mark.parametrize("free", [20, 25, 300, None])
    def test_with_room_or_none_known_it_begins(self, folder, free):
        room = Room(free)
        with room.turn(folder).taken(Run("the tests")) as held:
            assert held.lock is not None
        assert room.said == []

    @pytest.mark.parametrize("patience", [540, None], ids=["a run", "a sweep"])
    def test_without_it_it_ends_after_nine_minutes_as_not_run(self, folder, patience):
        room, began = Room(14), 1000.0
        with pytest.raises(TurnNotReached) as ended, \
                room.turn(folder, patience=patience).taken(Run("the tests")):
            raise AssertionError("it never begins")
        assert ended.value.exit_code == 75
        assert str(ended.value) == (
            "not run: only 14 GB are free on this machine, and a test run or a build begins at 20. "
            "Delete what you no longer need in your temporary folder, then run it again")
        assert 540 <= room.now - began < 545
        assert room.said[0].startswith("waits for space: 14 GB are free on this machine")
        assert not (folder / "turn").exists(), "it never stood in the turn"

    def test_it_begins_once_there_is_room(self, folder):
        room = Room(14, 14, 14, 21)
        with room.turn(folder).taken(Run("the tests")) as held:
            assert held.lock is not None
        assert len(room.said) == 1

    def test_who_waits_for_space_keeps_nobody_waiting(self, folder):
        room, waits = Room(14), threading.Event()
        room.then = lambda: waits.set() or setattr(room, "now", room.now + 600)
        began = []

        def meanwhile():
            waits.wait(30)
            with HeavyTurn(folder, environ={}, patience=5).taken(Run("another")) as held:
                began.append(held.lock is not None)

        other = threading.Thread(target=meanwhile)
        other.start()
        with pytest.raises(TurnNotReached), room.turn(folder).taken(Run("the tests")):
            pass
        other.join(30)
        assert began == [True]

    def test_gone_by_the_time_it_has_the_turn_it_gives_it_back(self, folder):
        from invariant.core import heavyturn

        room = Room(30, 14, 14, 30)
        free = []
        room.then = lambda: free.append(heavyturn.state(folder).running is None)
        with room.turn(folder).taken(Run("the tests")) as held:
            assert held.lock is not None
        assert free and all(free)

    def test_the_nine_minutes_are_for_both_waits(self, folder):
        with HeavyTurn(folder, environ={}).taken(Run("a long one")):
            room = Room(14)
            room.then = lambda: room.frees.__setitem__(0, 14 if room.now < 1300 else 40)
            with pytest.raises(TurnNotReached, match="another heavy run"), \
                    room.turn(folder).taken(Run("the tests")):
                pass
            assert room.now - 1000 < 545

    def test_a_run_inside_a_run_goes_ahead(self, folder):
        with HeavyTurn(folder, environ={}).taken(Run("the tests")) as outer:
            room = Room(3)
            inner = room.turn(folder, environ={MARK: outer.env[MARK]})
            with inner.taken(Run("the tests of the tests")) as held:
                assert held.lock is None
            assert room.said == []

    def test_a_mark_that_outlived_its_run_is_none(self, folder):
        room = Room(3)
        with pytest.raises(TurnNotReached, match="only 3 GB"), \
                room.turn(folder, environ={MARK: "old"}).taken(Run("the tests")):
            pass

    def test_a_mark_of_a_turn_that_was_given_back_is_none(self, folder):
        """What a killed run left behind has its mark, and the lock file still has that word: only that
        nobody holds the file tells them apart."""
        with HeavyTurn(folder, environ={}).taken(Run("the tests")) as outer:
            left, written = outer.env[MARK], (folder / "turn").read_text()
        assert left in written
        (folder / "turn").write_text(written)
        with pytest.raises(TurnNotReached, match="only 3 GB"), \
                Room(3).turn(folder, environ={MARK: left}).taken(Run("what was left behind")):
            pass
        assert (folder / "turn").read_text() == written, "it waited without standing in the turn"

    def test_a_sweeps_nine_minutes_begin_with_its_wait_for_space(self, folder):
        """It waited half an hour for its turn, and the space went meanwhile."""
        room = Room(30)
        other = HeavyTurn(folder, environ={}).taken(Run("a long one"))
        other.__enter__()
        ended = []

        def then():
            if room.now >= 2800 and not ended:
                ended.append(other.__exit__(None, None, None))
                room.frees = [14]

        room.then = then
        with pytest.raises(TurnNotReached, match="only 14 GB"), \
                room.turn(folder, patience=None).taken(Run("the sweep")):
            pass
        assert ended and 2800 + 540 <= room.now < 2800 + 560

    def test_the_commands_turn_asks_the_disk(self, monkeypatch, config):
        free = [14]
        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(free[0]))
        assert cli_main._heavy_turn().lacking() is not None
        free[0] = 20
        assert cli_main._heavy_turn().lacking() is None

    def test_nothing_is_recorded(self, project, monkeypatch, capsys):
        """``pipeline test`` under the limit: exit 75, and no run on record."""
        from invariant.core import heavyturn

        monkeypatch.setattr("invariant.cli.space_wiring.standing", lambda: space(14))
        monkeypatch.setattr(heavyturn, "PATIENCE_SECONDS", 0)
        assert main(["pipeline", "run", "--", "true"]) == 75
        assert "not run: only 14 GB are free" in capsys.readouterr().err
