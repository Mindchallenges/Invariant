"""ADR-045 increment 17: two resolved configurations in, each changed setting out.

The landing and the hook ask it. A change nobody is told of is a hole, so what
is walked is proven on real configurations, resolved as a load resolves them.
"""

from __future__ import annotations

import pytest

from invariant.core import settings
from invariant.core.errors import ManifestError
from invariant.core.manifest import Manifest
from invariant.core.settings import Direction, Facts
from invariant.core.settings_walk import changed, locked

FACTS = Facts(models=("haiku", "sonnet", "opus", "fable"), efforts=("low", "high"))


@pytest.fixture
def project(tmp_path):
    def resolve(raw, user=None, env=None):
        below = [("user:config", user)] if user is not None else []
        return Manifest.from_raw(raw, root=tmp_path, path=tmp_path / "invariant.yaml",
                                 env=env or {}, below=below)

    return resolve


def keys(changes):
    return [change.key for change in changes]


class TestWhatChanged:
    def test_nothing(self, project):
        raw = {"session": {"push": True}, "commands": {"test": "x"}}
        assert changed(project(raw), project(raw), FACTS) == []
        # Written out, and what holds anyway.
        assert changed(project({}), project({"session": {"push": False}}), FACTS) == []

    def test_a_key_set_changed_and_taken_out(self, project):
        without, with_ = project({}), project({"session": {"push": True}})
        (on,), (off,) = changed(without, with_, FACTS), changed(with_, without, FACTS)
        assert (on.key, on.was, on.becomes, on.locked) == ("session.push", False, True, True)
        assert on.comparison.direction is Direction.LOOSER and on.found.name.startswith("Send")
        assert (off.was, off.becomes, off.locked) == (True, False, False)

    def test_a_check_by_its_name_with_the_dot_in_it(self, project):
        before = project({"enforcement": {"rules": {"docs.updated": "block"}}})
        after = project({"enforcement": {"rules": {"docs.updated": "off", "test.all_pass": "block"}}})
        (one,) = changed(before, after, FACTS)
        assert (one.key, one.was, one.becomes) == ("enforcement.rules.docs.updated", "block", "off")

    def test_a_mapping_is_one_setting(self, project):
        before = project({"vars": {"a": "1", "b": "2"}})
        (one,) = changed(before, project({"vars": {"a": "1", "b": "3", "c": "4"}}), FACTS)
        assert (one.key, one.becomes) == ("vars", {"a": "1", "b": "3", "c": "4"})
        (gone,) = changed(before, project({}), FACTS)
        assert (gone.key, gone.becomes, gone.locked) == ("vars", {}, True)

    def test_a_family_by_its_parts(self, project):
        before = project({"host": {"tier_map": {"deep": "opus", "light": "sonnet"}}})
        after = project({"host": {"tier_map": {"deep": "fable", "light": "sonnet"}}})
        (one,) = changed(before, after, FACTS)
        assert (one.key, one.found.name, one.locked) == ("host.tier_map.deep", "Design work", True)

    def test_a_family_set_where_nothing_was(self, project):
        """Its block is no setting of its own beside its parts."""
        before, after = project({}), project({"host": {"tier_effort": {"deep": "low"}}})
        for pair in ((before, after), (after, before)):
            (one,) = changed(*pair, FACTS)
            assert (one.key, {one.was, one.becomes}) == ("host.tier_effort.deep", {None, "low"})

    def test_an_empty_block_taken_out_lets_the_usual_values_back(self, project):
        """It has no value of its own to walk, and what held was: none."""
        before = project({"oracle": {"chain": {"mirror_states": {}}}})
        facts = Facts(unset={"oracle.chain.mirror_states": {"bug": ["reproduced"]}})
        (one,) = locked(before, project({}), facts)
        assert (one.key, one.was, one.becomes) == ("oracle.chain.mirror_states", {}, None)

    def test_a_key_nothing_reads_is_passed_over(self, project):
        assert changed(project({}), project({"session": {"invented": 1}}), FACTS) == []

    def test_a_list_and_a_command_of_a_further_language(self, project):
        def of(**more):
            return project({"project": {"ecosystems": ["python", "node"]}, **more})

        assert keys(changed(of(), of(commands={"node": {"test": "x"}}), FACTS)) == [
            "commands.node.test"]
        assert keys(locked(of(), of(privacy={"allow": ["x"]}), FACTS)) == ["privacy.allow"]

    def test_they_come_in_the_screens_order(self, project):
        after = project({"session": {"push": True}, "oracle": {"chain": {"failover": 4}},
                         "enforcement": {"rules": {"test.all_pass": "warn",
                                                   "privacy.clean": "warn"}}})
        assert keys(changed(project({}), after, FACTS)) == [
            "oracle.chain.failover", "enforcement.rules.test.all_pass",
            "enforcement.rules.privacy.clean", "session.push"]


class TestWhatOnlyFollows:
    """A value that only follows another is that other's change."""

    def test_the_levels_out_of_the_profile(self, project):
        after = project({"enforcement": {"profile": "loose"}})
        assert keys(changed(project({}), after, FACTS)) == ["enforcement.profile"]

    def test_the_commands_out_of_the_language(self, project):
        before = project({"project": {"ecosystems": ["python"]}})
        after = project({"project": {"ecosystems": ["node"]}})
        assert keys(changed(before, after, FACTS)) == ["project.ecosystems"]

    def test_the_queue_that_lies_where_the_backlog_does(self, project):
        project_ = project({})
        project_.data["records"]["queue"] = "store"
        assert changed(project({}), project_, FACTS) == []

    def test_but_a_check_of_its_own_beside_the_profile_is_one(self, project):
        before = project({"enforcement": {"rules": {"docs.updated": "block"}}})
        after = project({"enforcement": {"profile": "loose"}})
        assert keys(changed(before, after, FACTS)) == [
            "enforcement.profile", "enforcement.rules.docs.updated"]


class TestTheLevelsBelow:
    def test_a_users_own_value_that_comes_through_again(self, project):
        """Taking a tight value out lets the looser one below show: a change."""
        user = {"oracle": {"chain": {"failover": 5}}}
        before = project({"oracle": {"chain": {"failover": 1}}}, user)
        (one,) = locked(before, project({}, user), FACTS)
        assert (one.key, one.was, one.becomes) == ("oracle.chain.failover", 1, 5)

    def test_and_one_that_is_the_same_on_both_sides_is_none(self, project):
        user = {"session": {"push": True}}
        assert changed(project({}, user), project({"project": {"name": "Billing"}}, user),
                       FACTS)[0].key == "project.name"


class TestLocked:
    def test_only_what_asks(self, project):
        before = project({"methodology": {"gates": {"coverage_min": 80}}, "privacy": {"allow": ["x"]}})
        after = project({"methodology": {"gates": {"coverage_min": 70}},
                         "oracle": {"chain": {"stall_after": 9}}})
        assert keys(changed(before, after, FACTS)) == [
            "oracle.chain.stall_after", "methodology.gates.coverage_min", "privacy.allow"]
        assert keys(locked(before, after, FACTS)) == ["methodology.gates.coverage_min"]

    def test_each_answers_as_the_setting_does(self, project):
        before, after = project({}), project({"host": {"window_model": "opus"}})
        for facts in (Facts(), FACTS, Facts(unset={"host.window_model": "opus"})):
            asks = settings.locked("host.window_model", None, "opus", facts)
            assert bool(locked(before, after, facts)) is asks

    def test_who_allowed_a_looser_check_is_a_record(self, project):
        ruling = {"by": "Ann", "date": "2026-01-02", "reason": "Slow."}
        raw = {"enforcement": {"rules": {"test.all_pass": "warn"}}}
        ruled = {"enforcement": {**raw["enforcement"], "rulings": {"test.all_pass": ruling}}}
        (one,) = changed(project(raw), project(ruled), FACTS)
        assert (one.key, one.locked) == ("enforcement.rulings", False)


class TestTheEnvironment:
    @pytest.mark.parametrize("env", [
        {"INVARIANT_PROFILE": "strict"}, {"INVARIANT_DISABLE": "test.all_pass"},
        {"INVARIANT_STATE_ROOT": "elsewhere"}])
    def test_a_way_round_for_one_command_would_hide_a_change(self, project, env):
        plain, bent = project({}), project({"enforcement": {"profile": "loose"}}, env=env)
        for pair in ((plain, bent), (bent, plain)):
            with pytest.raises(ManifestError, match="environment"):
                changed(*pair, FACTS)
