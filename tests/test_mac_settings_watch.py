"""ADR-045 increment 17: a looser value in the Mac's own file that nobody
allowed is noticed before the chain starts a task, and stops it."""

from __future__ import annotations

import pytest
from test_adr_027_chain import (
    KEY,
    NOON,
    Hands,
    Inputs,
    _doc,
    _ledger,
    _queue,
    _start,
    _state,
)

from invariant.cli.setting_facts import setting_facts
from invariant.core.accepted import CONFIRMED, FIRST
from invariant.core.errors import InvariantError, ManifestError
from invariant.core.home import invariant_home, user_config_path
from invariant.domains.macsettings import MacSettings
from invariant.oracle import chain
from invariant.oracle.chain import Candidate, ChainSettings
from invariant.oracle.chainstep import (
    IDLE_SECONDS,
    UNALLOWED,
    ChainStep,
    unallowed_hold,
)
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.usage import OVER, PlanUsage

CAP = "chain.machine_cap"
RAISED = "Tasks at once on this Mac went from 3 to 9, and nobody confirmed it."


@pytest.fixture
def config():
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("version: 1\nchain:\n  machine_cap: 3\n")
    return path


@pytest.fixture
def watch(config):
    return MacSettings(setting_facts, {"INVARIANT_HOME": str(invariant_home())})


class TestTheWatch:
    def test_it_begins_once_with_what_stands(self, watch, config):
        assert watch.watched("2026-01-02") == []
        assert watch.ledger().accepted[CAP].how == FIRST
        config.write_text(config.read_text().replace("3", "9"))
        (one,) = watch.watched("2026-01-03")
        assert one.says == RAISED
        assert watch.ledger().accepted[CAP].value == 3

    def test_put_back_or_accepted_it_is_quiet_again(self, watch, config):
        watch.watched("2026-01-02")
        config.write_text(config.read_text().replace("3", "9"))
        assert watch.watched("2026-01-03")
        watch.accept(CAP, 9, CONFIRMED, "Ada", "2026-01-03")
        assert watch.watched("2026-01-03") == []
        config.write_text(config.read_text().replace("9", "12"))
        assert watch.watched("2026-01-03")
        config.write_text(config.read_text().replace("12", "9"))
        assert watch.watched("2026-01-03") == []

    def test_it_reads_the_files_again_only_when_one_changed(self, watch, config, monkeypatch):
        watch.watched("2026-01-02")
        read = []
        real = MacSettings.stands
        monkeypatch.setattr(MacSettings, "stands", lambda self: read.append(1) or real(self))
        assert [watch.watched("2026-01-02") for _ in range(3)] == [[], [], []] and read == []
        config.write_text("version: 1\n")
        assert watch.watched("2026-01-02") and len(read) == 1

    def test_a_list_nobody_can_read_is_said_every_time(self, watch):
        watch.watched("2026-01-02")
        watch.path.write_text("{")
        for _ in range(2):
            with pytest.raises(ManifestError):
                watch.watched("2026-01-02")

    def test_what_a_command_of_its_own_changed_is_accepted_as_it_stands(self, watch, config):
        """A passkey or a linked store is added by a command that asks for itself."""
        watch.watched("2026-01-02")
        config.write_text(config.read_text() + (
            "signing:\n  signers:\n  - {name: Ada, key_id: a, public_key: b, rp_id: c, "
            "added: '2026-01-02'}\n"))
        assert [one.key for one in watch.watched("2026-01-02")] == ["signing.signers"]
        watch.accept_as_it_stands("signing.signers", CONFIRMED, "Ada", "2026-01-02")
        assert watch.watched("2026-01-02") == []

    def test_a_mac_with_no_settings_of_its_own(self, tmp_path):
        watch = MacSettings(setting_facts, {"INVARIANT_HOME": str(tmp_path / "none")})
        assert watch.watched("2026-01-02") == [] and watch.ledger().accepted == {}


def step_with(home, hands, said, notifier=None, **more):
    return ChainStep(
        home, hands.as_hands(), notifier or RecordingNotifier(),
        reader=lambda root: Inputs(_queue("IDEA_1")), session_end=lambda root, sid: "live",
        pid_alive=lambda pid: True, log=lambda message: None, unallowed=said, **more)


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "oracle-home"
    path.mkdir()
    return path


class TestTheChain:
    def test_nothing_starts_by_itself_and_it_says_so_once(self, home):
        hands, notifier, said = Hands(), RecordingNotifier(), [[RAISED]]
        step = step_with(home, hands, lambda: said[0], notifier)
        for after in (0, IDLE_SECONDS, IDLE_SECONDS * 2):
            step.step(_doc(), NOON + after)
        assert hands.calls == []
        told = [one.message for one in notifier.sent if RAISED in one.message]
        assert len(told) == 1 and "put it back, or sign it at the Mac" in told[0]
        idle = _state(home)["idle"]
        assert RAISED in chain.idle_line(idle) and idle["limit"] == UNALLOWED
        # Allowed or put back, it goes on by itself.
        said[0] = []
        for after in (3, 4):
            step.step(_doc(), NOON + IDLE_SECONDS * after + 1)
        assert "start" in hands.kinds()
        assert _ledger(home)["usage"]["held"] is None

    def test_a_task_that_ends_hands_over_to_none(self, home):
        hands = Hands()
        step = step_with(home, hands, lambda: [RAISED])
        with pytest.raises(InvariantError, match="nobody confirmed it"):
            step.session_start(KEY, "demo", "/work/demo", Candidate("queue", "IDEA_1", entry="Q1"),
                               ChainSettings(), "s1", NOON)
        assert hands.calls == []

    def test_a_start_the_user_asks_for_is_never_held(self, home):
        hands = Hands()
        _start(step_with(home, hands, lambda: [RAISED]))
        assert "start" in hands.kinds()

    def test_what_is_under_way_is_followed_all_the_same(self, home):
        hands = Hands()
        step = step_with(home, hands, lambda: [RAISED])
        _start(step)
        step.step(_doc(), NOON + 1)
        assert _state(home)["current"] is not None

    def test_a_list_that_cannot_be_read_stops_it_too(self, home):
        def broken():
            raise ManifestError("the list of accepted values cannot be read")

        hands = Hands()
        step = step_with(home, hands, broken)
        for after in (0, IDLE_SECONDS, IDLE_SECONDS * 2):
            step.step(_doc(), NOON + after)
        assert hands.calls == [] and "cannot be read" in _state(home)["idle"]["withheld"]

    def test_it_comes_before_the_weeks_budget_which_holds_alone_after_it(self, home):
        said = [[RAISED]]
        spent = PlanUsage(weekly=99, weekly_resets_at=None, five_hour=None,
                          five_hour_resets_at=None, read_at=NOON)
        step = step_with(home, Hands(), lambda: said[0], usage=lambda: spent)
        step.step(_doc(), NOON)
        assert RAISED in _state(home)["idle"]["withheld"]
        said[0] = []
        step.step(_doc(), NOON + 1)
        assert "weekly usage" in _state(home)["idle"]["withheld"]
        assert _ledger(home)["usage"]["held"]["kind"] == OVER

    def test_the_hand_over_asks_it_the_same_way(self):
        """What ``session next`` chooses by, in the place of the week's budget."""
        assert unallowed_hold(lambda: [RAISED]).kind == UNALLOWED
        assert unallowed_hold(list) is None and unallowed_hold(None) is None

    def test_a_step_built_without_the_watch_is_not_held(self, home):
        hands = Hands()
        step = step_with(home, hands, None)
        for after in (0, IDLE_SECONDS + 1, IDLE_SECONDS * 2 + 2):
            step.step(_doc(), NOON + after)
        assert "start" in hands.kinds()

