"""What follows from who made a chained start: one table entry a maker (ADR-038 D21)."""

from __future__ import annotations

import dataclasses

import pytest
from chain_shape import only
from test_adr_038_inc2 import (
    KEY,
    NOON,
    Hands,
    _doc,
    _host,
    _state,
    _step,
    _user_start,
)

from invariant.core.errors import InvariantError
from invariant.oracle import chainstep, startpolicy
from invariant.oracle.scan import ROW_HOST

OWN = {"kind": ROW_HOST, "session_id": None,
       "hosts": [_host(name="demo-IDEA_1", pid=4242, hid="o1")]}


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "home"
    path.mkdir()
    return path


def _by(home, step, by):
    """The followed start as ``by`` made it; ``None`` drops the key, an older ledger's."""
    with step.store.lock(chainstep.LEDGER_FILE):
        ledger = step.store.read(chainstep.LEDGER_FILE)
        current = only(ledger["projects"][KEY]["current"])
        current.pop("by", None)
        if by is not None:
            current["by"] = by
        step.store.write(chainstep.LEDGER_FILE, ledger)


class TestTheTable:
    @pytest.mark.parametrize("start", [{}, {"by": None}, {"by": "robot"}, {"by": ["oracle"]}])
    def test_a_maker_it_does_not_know_takes_the_cautious_entry(self, start):
        policy = startpolicy.policy_of(start)
        assert policy is startpolicy.UNKNOWN_STARTER
        assert (policy.waits_for_launcher, policy.bind_waits, dict(policy.starts),
                policy.counts) == (True, None, {}, False)

    @pytest.mark.parametrize("by", [startpolicy.BY_USER, startpolicy.BY_SESSION,
                                    startpolicy.BY_ORACLE])
    def test_every_maker_the_step_names_has_an_entry(self, by):
        assert startpolicy.policy_of({"by": by}) is startpolicy.STARTERS[by]


class TestTheStepReadsIt:
    @pytest.mark.parametrize("by, left", [
        ("user", True), ("session", True), (None, True), ("robot", True), ("oracle", False)])
    def test_whether_an_unbound_start_is_left_to_its_launcher(self, home, by, left):
        step, _ = _step(home, Hands(), alive=lambda pid: pid == chainstep.os.getpid())
        _user_start(step)
        _by(home, step, by)
        gone = {**OWN, "hosts": [_host(name="demo-IDEA_1", pid=4242, hid="o1", alive=False)]}
        step.step(_doc([gone]), NOON + 10)
        step.step(_doc([gone]), NOON + 100)
        assert (_state(home)["current"] is not None) is left

    @pytest.mark.parametrize("by, ended", [
        ("user", False), ("session", False), (None, False), ("oracle", True)])
    def test_whether_a_window_open_and_unbound_ends_the_start(self, home, by, ended):
        hands = Hands()
        step, _ = _step(home, hands)
        _user_start(step)
        _by(home, step, by)
        step.step(_doc([OWN]), NOON + 10)
        step.step(_doc([OWN]), NOON + 1200)
        assert ("fail" in hands.kinds()) is ended
        assert "requeue" not in hands.kinds()

    def test_a_users_launch_that_fails_fails_its_entry_at_once_and_counts_nothing(self, home):
        hands = Hands()

        def refuse(*args):
            raise InvariantError("no tmux")
        step, _ = _step(home, hands)
        step.hands = dataclasses.replace(step.hands, start=refuse)
        actions, opened = _user_start(step)
        assert opened is None
        assert [a["action"] for a in actions] == ["failed"]
        assert ("fail", KEY, "Q1", startpolicy.LAUNCH_FAILED) in hands.calls
        assert _state(home).get("tried") is None

    def test_a_new_maker_is_one_entry(self, home, monkeypatch):
        monkeypatch.setattr(startpolicy, "STARTERS", {
            **startpolicy.STARTERS,
            "robot": startpolicy.StartPolicy(waits_for_launcher=False,
                                             starts={startpolicy.NEVER_BOUND: 1})})
        hands = Hands()
        step, _ = _step(home, hands, alive=lambda pid: pid == chainstep.os.getpid())
        _user_start(step)
        _by(home, step, "robot")
        gone = {**OWN, "hosts": [_host(name="demo-IDEA_1", pid=4242, hid="o1", alive=False)]}
        step.step(_doc([gone]), NOON + 10)
        step.step(_doc([gone]), NOON + 100)
        assert ("fail", KEY, "Q1", startpolicy.NEVER_BOUND) in hands.calls
        assert _state(home).get("tried") is None
