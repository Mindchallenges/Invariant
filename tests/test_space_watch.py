"""The real watcher and the real commands with little free space: what is handed to whom, and that no
alert keeps another back (ADR-051 D8, D9, I1).

Nothing here asks this machine how much is free, begins a program or sends an alert.
"""

from __future__ import annotations

import json

import pytest
from batch_world import World
from test_adr_027_inc2b import _domain
from test_adr_027_inc2b import project as project  # noqa: PLC0414 - a fixture
from test_adr_038_inc1 import _order, _parts
from test_mac_settings_wiring import SAID, loosened
from test_mac_settings_wiring import config as config  # noqa: PLC0414 - a fixture
from test_oracle_scan import NOW, THE_HOST_PID, FakeProbe, make_project, put_attention
from test_oracle_watcher import interrupt_the_watcher, make_watcher, waiting

from invariant.cli import main as cli_main
from invariant.cli import session_next, space_wiring
from invariant.cli.main import Context, main
from invariant.core import home
from invariant.core.space import DAY, GB, Limits, Size, Space
from invariant.domains.largetasks import LargeTasks, Own
from invariant.oracle import chain, chainstep
from invariant.oracle import watcher as watcher_module
from invariant.oracle.notify import NotifyError, RecordingNotifier
from invariant.oracle.scan import ScanCache
from invariant.oracle.spacestep import SpaceStep
from invariant.oracle.usage import Hold, PlanUsage
from invariant.oracle.watcher import FAILING_SECONDS, LEDGER_FILE


def free(gb: float | None, **limits) -> Space:
    return Space(None if gb is None else int(gb * GB), Limits(**limits))


class Asked:
    """How much is free, as a test says it, and how often it was asked."""

    def __init__(self, gb: float) -> None:
        self.gb, self.times = gb, 0

    def __call__(self) -> Space:
        self.times += 1
        return free(self.gb)


@pytest.fixture
def short(monkeypatch):
    asked = Asked(44)
    monkeypatch.setattr(space_wiring, "standing", asked)
    return asked


# -- the command that keeps watch -------------------------------------------------------


class TestTheRealWatcher:
    """``oracle watch`` as the Mac runs it: without these lines everything else here is there for nobody."""

    @pytest.fixture
    def line(self, project, monkeypatch):
        """A project whose next task would start by itself."""
        monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache(probe=FakeProbe()))
        monkeypatch.setattr(cli_main, "_oracle_plan_usage",
                            lambda index: lambda: PlanUsage(1.0, None, None, None, 9e12))
        _domain(project).add("the first thing")
        return project

    def test_a_step_alerts_and_holds_by_one_reading(self, line, short, _no_real_notifier, capsys):
        assert main(["oracle", "watch", "--once", "--json"]) == 0
        said = json.loads(capsys.readouterr().out)
        assert [one["detail"] for one in said["alerts"] if one["kind"] == "space"] == [
            "Only 44 GB are free on your Mac. No new task starts by itself until 50 GB are free."]
        assert len(_no_real_notifier.sent) == 1
        kept = json.loads((home.invariant_home() / "oracle/chain.json").read_text())["projects"]
        assert [one["idle"]["limit"] for one in kept.values()] == [chain.SPACE]
        assert short.times == 1, "the chain goes by the watcher's own reading"

    def test_the_loop_begins_a_look_at_the_folders_and_a_single_step_none(self, line, short, monkeypatch):
        begun = []
        monkeypatch.setattr(space_wiring.FolderLook, "__call__", lambda self: not begun.append(1))
        assert main(["oracle", "watch", "--once"]) == 0
        assert begun == []
        interrupt_the_watcher(monkeypatch)
        assert main(["oracle", "watch"]) == 0
        assert begun == [1]

    def test_a_look_that_goes_on_is_handed_over_before_the_watcher_runs_anew(self, line, short, monkeypatch):
        did = []
        monkeypatch.setattr(watcher_module.Watcher, "run",
                            lambda self, on_tick=None: setattr(self, "restarting", True))
        monkeypatch.setattr(space_wiring.FolderLook, "hand_on", lambda self: did.append("handed on"))
        monkeypatch.setattr(cli_main, "_oracle_restart", lambda: lambda: did.append("runs anew") or 0)
        assert main(["oracle", "watch"]) == 0
        assert did == ["handed on", "runs anew"]


# -- each alert on its own --------------------------------------------------------------


class Picky:
    """A notifier that cannot send what has ``never`` in it, and takes ``lasts`` seconds to find out."""

    def __init__(self, never: str, lasts: float = 0.0) -> None:
        self.never, self.lasts, self.now = never, lasts, 0.0
        self.tried: list[str] = []
        self.sent: list[str] = []

    def notify(self, notification) -> None:
        said = f"{notification.title} {notification.subtitle} {notification.message}"
        self.tried.append(said)
        if self.never in said:
            self.now += self.lasts
            raise NotifyError("it cannot be sent")
        self.sent.append(said)


class TestEachAlertOnItsOwn:
    def watcher(self, notifier, space, now=lambda: float(NOW), **more):
        self.logged: list[str] = []
        return make_watcher(notifier, space=SpaceStep(space), clock=now, log=self.logged.append, **more)

    def waits(self, tmp_path, *names) -> None:
        for name in names:
            put_attention(make_project(tmp_path, name), f"h-{name}", pid=THE_HOST_PID, turn="running",
                          waiting=waiting())

    def test_one_that_can_never_be_sent_keeps_none_of_the_others_back(self, tmp_path):
        self.waits(tmp_path, "alpha", "beta")
        told = Picky("alpha")
        found = self.watcher(told, lambda: free(44)).tick().alerts
        assert [(one["project"], one["notified"]) for one in found] == [
            ("alpha", False), ("beta", True), ("this Mac", True)]
        kept = json.loads((home.invariant_home() / LEDGER_FILE).read_text())
        assert sorted(one["notified"] for one in kept["alerts"].values()) == [False, True]
        assert set(kept["space"]) == {"warn", "starts"}

    def test_it_stays_owed_and_is_sent_once_it_can_be(self, tmp_path):
        self.waits(tmp_path, "alpha")
        told = Picky("alpha")
        watcher = self.watcher(told, lambda: free(300))
        for _ in range(3):
            watcher.tick()
        assert len(told.tried) == 3 and told.sent == []
        assert len([one for one in self.logged if "could not notify" in one]) == 1, "said once"
        told.never = "nothing"
        (found,) = watcher.tick().alerts
        assert found["notified"] and len(told.sent) == 1
        assert watcher.tick().alerts == []

    def test_a_second_failure_is_said_too(self, tmp_path):
        """That of the free space has one key for good, so the first one's end has to be seen."""
        make_project(tmp_path, "demo")
        gb = [86.0]
        watcher = self.watcher(Picky(""), lambda: free(gb[0]))
        for gb[0] in (86, 85, 130, 130, 86, 85):
            watcher.tick()
        said = [one for one in self.logged if "could not notify" in one]
        assert len(said) == 2 and all("the free space" in one for one in said)

    def test_a_notifier_that_is_down_costs_a_step_one_wait_and_each_alert_has_its_turn(self, tmp_path):
        """Each try waits ten seconds for a banner that does not come."""
        self.waits(tmp_path, "alpha", "beta", "gamma")
        down = Picky("", lasts=10.0)
        watcher = self.watcher(down, lambda: free(44))
        watcher._sending = watcher_module._Sending(self.logged.append, clock=lambda: down.now)
        cost = []
        for _ in range(8):
            before = down.now
            watcher.tick()
            cost.append(down.now - before)
        assert cost == [10.0] * 8, "one try that waits, however many are owed"
        firsts = [next(name for name in ("alpha", "beta", "gamma", "this Mac") if name in one)
                  for one in down.tried]
        assert firsts[:4] == ["alpha", "beta", "gamma", "this Mac"] == firsts[4:]
        assert len(self.logged) == 4, "each is said once, though most steps did not come to it"

    def test_failures_that_cost_little_are_all_tried_in_one_step(self, tmp_path):
        self.waits(tmp_path, "alpha", "beta", "gamma")
        down = Picky("", lasts=FAILING_SECONDS / 10)
        watcher = self.watcher(down, lambda: free(44))
        watcher._sending = watcher_module._Sending(self.logged.append, clock=lambda: down.now)
        watcher.tick()
        assert len(down.tried) == 4

    def test_without_a_notifier_all_of_it_stays_owed(self, tmp_path):
        self.waits(tmp_path, "alpha")
        found = self.watcher(None, lambda: free(44)).tick().alerts
        assert [one["notified"] for one in found] == [False]
        told = RecordingNotifier()
        self.watcher(told, lambda: free(44)).tick()
        assert len(told.sent) == 2


class TestASecondAlertAtEachLimit:
    """What was said is read back from the ledger, so a watcher that begins anew goes on where the one
    before it was: nothing is said twice, and a second time it is said again."""

    @pytest.mark.parametrize("limit, under, back", [("warn", 86, 111), ("starts", 44, 56)])
    def test_across_a_new_watcher_and_a_days_change(self, limit, under, back):
        told, now, space = RecordingNotifier(), [float(NOW)], [120.0]

        def step(after: float, gb: float) -> int:
            """A step of a watcher that has just begun; how many alerts there are by now."""
            now[0], space[0] = float(NOW) + after, gb
            make_watcher(told, space=SpaceStep(lambda: free(space[0])), clock=lambda: now[0]).tick()
            return len(told.sent)

        def clear() -> bool:
            return json.loads((home.invariant_home() / LEDGER_FILE).read_text())["space"][limit]["clear"]

        assert (step(0, under), clear()) == (1, False)
        assert (step(3600, back), clear()) == (1, True)
        assert (step(7200, under), clear()) == (1, True), "it was said within the day"
        assert step(DAY - 5, under) == 1
        assert (step(DAY, under), clear()) == (2, False)
        assert step(3 * DAY, under) == 2, "the space was never clearly back since"
        assert told.sent[0].message == told.sent[1].message


# -- the chain's hold -------------------------------------------------------------------


class TestAHoldSaysItself:
    """A further hold is a function that makes one: the step knows no kind (ADR-051 I1)."""

    def test_which_limit_each_names(self):
        week, space = Hold("over", "x"), chainstep.space_hold(free(44))
        setting = chainstep.unallowed_hold(lambda: ["A setting was loosened."])
        named = [chainstep.limit_named(chain.WEEKLY_USAGE, one) for one in (week, space, setting, None)]
        assert named == [chain.WEEKLY_USAGE, chain.SPACE, chain.UNALLOWED, chain.WEEKLY_USAGE]
        assert chainstep.limit_named(chain.HOURS, space) == chain.HOURS
        assert (week.noticed, setting.noticed, space.noticed) == (True, True, False)

    @pytest.mark.parametrize("batch", [False, True], ids=["one at a time", "side by side"])
    @pytest.mark.parametrize("noticed", [True, False])
    def test_one_nobody_thought_of_needs_no_edit(self, tmp_path, monkeypatch, noticed, batch):
        world = World(tmp_path, usage=lambda: None)
        world.add("one", "one.py")
        monkeypatch.setattr(chainstep, "space_hold", lambda space: Hold(
            "eclipse", "the sun is gone", limit="eclipse", noticed=noticed))
        if batch:
            world.batch_on()
        world.minutes(20)
        held = world.state()["batch"]["hold"]["kind"] if batch else world.state()["idle"]["limit"]
        assert held == "eclipse" and world.started == []
        assert ["the sun is gone" in one for one in world.said()] == [True] * noticed


class TestWhetherItIsAllThatHoldsTheLine:
    """The caps and the hours are not asked while the space holds, so the chain says whether they would
    hold the next task too: only without them may the app promise a start."""

    @pytest.mark.parametrize("settings, sole", [
        ({}, True), ({"hours": (3, 4)}, False), ({"daily_cap": 0}, False)])
    def test_beside_the_space(self, tmp_path, settings, sole):
        world = World(tmp_path, chain.ChainSettings(**settings),
                      usage=lambda: PlanUsage(10.0, None, None, None, world.now))
        world.add("one", "one.py")
        world.step.space = lambda: free(44)
        world.tick()
        assert (world.state()["idle"]["limit"], world.state()["idle"]["sole"]) == (chain.SPACE, sole)

    def test_with_room_nothing_is_the_only_thing(self, tmp_path):
        world = World(tmp_path, usage=lambda: PlanUsage(10.0, None, None, None, world.now))
        world.add("one", "one.py")
        world.tick()
        assert (world.state()["idle"]["limit"], world.state()["idle"]["sole"]) == (None, False)


class TestTheSettingIsNamedBeforeTheSpace:
    """A loosened setting is the user's call, and may be the reason why space ran short."""

    def test_in_a_hand_over(self, config, tmp_path, monkeypatch, short):
        manifest = make_project(tmp_path, "Billing")
        monkeypatch.setattr(cli_main, "_oracle_plan_usage", lambda index: lambda: None)
        found = cli_main._hand_over_limits(manifest, "s1")
        assert found["space"].startswith("only 44 GB are free")
        loosened(config)
        found = cli_main._hand_over_limits(manifest, "s1")
        assert found["usage"].startswith(SAID) and found["space"] is None

    def test_in_what_is_next(self, project, config, capsys, short):
        _domain(project).add("the first thing")
        capsys.readouterr()
        assert main(["oracle", "next", "demo", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["limit"] == chain.SPACE
        loosened(config)
        assert main(["oracle", "next", "demo", "--json"]) == 0
        found = json.loads(capsys.readouterr().out)
        assert found["limit"] == chain.UNALLOWED and any(why.startswith(SAID) for why in found["reasons"])


class TestAFinishedSessionOfABatch:
    @pytest.mark.parametrize("limits, handed", [
        ({"space": "only 44 GB are free", "usage": None}, "only 44 GB are free"),
        ({"space": None, "usage": "the week is used up"}, "the week is used up")])
    def test_its_choice_is_held_for_want_of_space_too(self, limits, handed):
        asked = []

        class Beside:
            def next_for(self, *args):
                asked.append(args[-1])
                return "held"

        parts, _step, _queue = _parts(limits=limits)
        parts.beside = Beside()
        assert session_next.CliHandOverHands(parts).choose(_order()) == "held"
        assert asked == [handed]


# -- a probe ----------------------------------------------------------------------------


def test_a_probe_tells_nobody_and_uses_nothing_up(project, _no_real_oracle_home):
    """``doctor`` runs the hook to see that it answers: the conversation still has to hear it."""
    class Big:
        def open_conversations(self):
            return ["host-1"]

        def folders_of(self, name, seconds):
            return Own(())

        def measured(self, folders, seconds):
            return Size(12 * GB)

    LargeTasks(_no_real_oracle_home).look(Big(), Big(), 10)
    assert Context(probe=True).folder_news("host-1") == []
    assert len(Context().folder_news("host-1")) == 1
