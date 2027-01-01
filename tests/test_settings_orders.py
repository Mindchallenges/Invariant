"""ADR-045 increment 16: each order's looser and tighter side, and the lock.

A lock asks only when a setting gets looser (ruling 5), so an order that
answers "tighter" for a loosening is a hole in it. Each order is proven on both
sides, for equal values, for "nothing set", for two values that cannot be
compared and for a value of the wrong shape. The last two are looser (D5).
"""

from __future__ import annotations

import itertools
from datetime import UTC, datetime

import pytest

from invariant.core import (
    levels,
    machines,
    manifest,
    needs,
    rulings,
    settings,
    storesync,
)
from invariant.core.errors import ManifestError
from invariant.core.manifest import Level
from invariant.core.settings import Direction, Facts
from invariant.hosts import claude_code
from invariant.hosts.claude_code_launch import EFFORT_LEVELS
from invariant.oracle import chain

SAME, TIGHTER, LOOSER, OTHER = Direction

#: What the host and the project answer, as a caller gives it.
FACTS = Facts(
    models=("haiku", "sonnet", "opus", "fable"),
    forbidden=("haiku",),
    efforts=EFFORT_LEVELS,
    unset={
        "chain.weekly_usage_max": 95,
        "host.window_model": "opus",
        "host.window_effort": "high",
        "host.tier_effort": dict(claude_code.TIER_EFFORT),
        "host.forbidden_models": ["haiku"],
        "signing.minimum_model": "fable",
        "oracle.chain.mirror_states": {"bug": ["reproduced"], "idea": ["accepted"]},
        "oracle.chain.delivered_states": {"bug": ["fixed"], "idea": ["done"]},
        "agents.tiers": {"bug-reproducer": "standard"},
    },
)


def leads(key, before, after, facts=FACTS):
    return settings.compare(key, before, after, facts).direction


def both_ways(key, tight, loose, facts=FACTS):
    """``tight`` to ``loose`` is looser, and back is tighter."""
    assert leads(key, tight, loose, facts) is LOOSER
    assert leads(key, loose, tight, facts) is TIGHTER
    assert leads(key, tight, tight, facts) is SAME
    assert leads(key, loose, loose, facts) is SAME


class TestListed:
    @pytest.mark.parametrize("key, tight, loose", [
        ("oracle.chain.queue", "off", "propose"),
        ("oracle.chain.queue", "propose", "auto"),
        ("oracle.chain.backlog", "off", "auto"),
        ("oracle.chain.mirror", False, True),
        ("oracle.chain.reproduce_first", True, False),
        ("methodology.gates.coverage_scope", "all", "touched"),
        ("docs.needs.state", "enforced", "migrating"),
        ("docs.require_diagram_update", True, False),
        ("docs.onboarding", "incremental", "all_at_once"),
        ("docs.onboarding", "all_at_once", "off"),
        ("privacy.enabled", True, False),
        ("memory.managed", True, False),
        ("memory.index_generated", True, False),
        ("session.push", False, True),
        ("items.exempt", False, True),
        ("sync.pull_at_start", True, False),
        ("sync.push_after_landing", False, True),
        ("sync.offline", "stop", "warn"),
        ("privacy.store.scan", True, False),
    ])
    def test_both_sides(self, key, tight, loose):
        both_ways(key, tight, loose)

    @pytest.mark.parametrize("value", ["sometimes", 1, 0, ["off"], {}])
    def test_a_value_it_does_not_have_is_looser(self, value):
        assert leads("oracle.chain.mirror", True, value) is LOOSER
        assert leads("oracle.chain.mirror", value, False) is LOOSER

    def test_nothing_set_where_that_may_not_be_is_looser(self):
        assert leads("oracle.chain.queue", "auto", None) is LOOSER

    def test_nothing_set_is_the_safest_where_the_entry_says_so(self):
        assert leads("privacy.store.scan", None, True) is SAME
        assert leads("privacy.store.scan", None, False) is LOOSER

    def test_nothing_set_is_what_the_owner_says(self):
        for name, value in storesync.SYNC_DEFAULTS.items():
            if settings.find(f"sync.{name}").entry.order == "list":
                assert leads(f"sync.{name}", None, value) is SAME


class TestLevels:
    def test_every_pair_as_core_rulings_has_it(self):
        for before, after in itertools.permutations(Level, 2):
            expected = LOOSER if rulings.weaker(after, before) else TIGHTER
            assert leads("enforcement.rules.test.all_pass", before.value, after.value) is expected

    def test_the_choices_stand_safest_first(self):
        said = [c.value for c in settings.find("enforcement.rules").entry.choices]
        for tight, loose in itertools.combinations(said, 2):
            both_ways("enforcement.rules.test.all_pass", tight, loose)

    def test_yaml_reads_a_bare_off_as_false(self):
        assert leads("enforcement.rules.test.all_pass", "off", False) is SAME
        assert leads("enforcement.rules.test.all_pass", "warn", False) is LOOSER

    @pytest.mark.parametrize("value", [True, "loud", None, 3])
    def test_no_level_is_looser(self, value):
        assert leads("enforcement.rules.test.all_pass", "warn", value) is LOOSER

    def test_all_checks_at_once(self):
        before = {"test.all_pass": "warn", "privacy.clean": "block"}
        assert leads("enforcement.rules", before, dict(reversed(before.items()))) is SAME
        assert leads("enforcement.rules", before, {**before, "test.all_pass": "block"}) is TIGHTER
        # One check up does not pay for another one down.
        assert leads("enforcement.rules", before,
                     {"test.all_pass": "block", "privacy.clean": "warn"}) is LOOSER
        assert leads("enforcement.rules", before, {"test.all_pass": "warn"}) is LOOSER
        assert leads("enforcement.rules", before, "off") is LOOSER


class TestProfiles:
    def test_the_choices_stand_safest_first_as_the_profiles_say(self):
        said = [c.value for c in settings.find("enforcement.profile").entry.choices]
        for tight, loose in itertools.combinations(said, 2):
            both_ways("enforcement.profile", tight, loose)

    def test_it_agrees_with_core_rulings(self):
        for name in manifest.profile_names():
            looser = leads("enforcement.profile", rulings.BASELINE, name) is LOOSER
            assert looser is rulings.profile_loosens(name)

    @pytest.mark.parametrize("value", ["relaxed", None, 3])
    def test_no_profile_is_looser(self, value):
        assert leads("enforcement.profile", "loose", value) is LOOSER

    def test_a_check_a_profile_leaves_out_only_warns(self, monkeypatch):
        profiles = {"full": {"a.b": "block"}, "bare": {}, "same": {"a.b": "warn"}}
        monkeypatch.setattr("invariant.core.rulings._load_profile", profiles.__getitem__)
        monkeypatch.setattr("invariant.core.settings_orders.profile_names", lambda: list(profiles))
        both_ways("enforcement.profile", "full", "bare")
        assert leads("enforcement.profile", "bare", "same") is SAME


class TestNumbers:
    @pytest.mark.parametrize("key, tight, loose", [
        ("oracle.chain.daily_cap", 3, 4),
        ("oracle.chain.daily_cap", 1000, None),
        ("chain.machine_cap", 2, None),
        ("docs.pages.max_lines", 500, 900),
        ("docs.pages.max_lines", 500, None),
        ("chain.weekly_usage_max", 80, 80.5),
        ("chain.weekly_usage_max", 80, None),
        ("chain.weekly_usage_max", None, 100),
        ("oracle.chain.failover", 0, 1),
        ("methodology.gates.schedule.cadence_days", 1, 7),
        ("methodology.gates.schedule.cadence_days", 365, None),
        ("methodology.gates.schedule.grace_days", 0, 3),
        ("session.plan_stale_days", 7, 30),
        ("methodology.gates.coverage_min", 85, 80),
        ("methodology.gates.coverage_min", 0, None),
    ])
    def test_both_sides(self, key, tight, loose):
        both_ways(key, tight, loose)

    def test_one_number_written_in_two_ways_is_no_change(self):
        assert leads("methodology.gates.coverage_min", 85, 85.0) is SAME
        assert leads("methodology.gates.coverage_min", 85, "85") is SAME
        assert leads("chain.weekly_usage_max", None, 95) is SAME

    @pytest.mark.parametrize("value", ["many", True, [3], {}, float("nan"), float("inf")])
    @pytest.mark.parametrize("key", ["oracle.chain.daily_cap", "methodology.gates.coverage_min"])
    def test_no_number_is_looser(self, key, value):
        assert leads(key, 50, value) is LOOSER
        assert leads(key, value, 50) is LOOSER

    def test_no_limit_can_be_the_safest_too(self, tmp_path, monkeypatch):
        """D5: "no limit" is the loosest or the safest, as the entry says."""
        from test_settings_catalogue import written

        from invariant.core import settings_catalogue

        for order, tight, loose in (("higher", None, 1), ("lower", None, 9)):
            path = written(tmp_path, {"order": order, "unset": {"says": "None", "is": "safest"}})
            found = settings_catalogue.load(path)
            monkeypatch.setattr(settings, "catalogue", lambda found=found: found)
            both_ways("a.b", tight, loose)


class TestEntriesOfAList:
    @pytest.mark.parametrize("key", [
        "methodology.gates.coverage_exclude", "methodology.gates.non_source",
        "methodology.gates.coverage_advisory_paths", "methodology.gates.schedule.gates",
        "methodology.extra_machines", "docs.needs.decision_statuses",
        "docs.assess.areas.exclude", "privacy.allow", "session.exempt_paths",
    ])
    def test_adding(self, key):
        both_ways(key, ["a"], ["a", "b"])
        both_ways(key, [], ["a"])

    @pytest.mark.parametrize("key", [
        "methodology.gates.schedule.held_paths", "docs.needs.types",
        "docs.needs.require_links", "docs.needs.refused_paths", "docs.assess.checks",
        "docs.assess.sections", "privacy.patterns", "privacy.extra", "privacy.scope",
        "host.forbidden_models", "agents.library", "agents.roles.design",
        "agents.roles.review", "agents.roles.judge", "project.ecosystems",
    ])
    def test_removing(self, key):
        both_ways(key, ["a", "b"], ["a"])
        both_ways(key, ["a"], [])

    @pytest.mark.parametrize("key", ["privacy.allow", "privacy.scope"])
    def test_one_added_and_one_taken_away_is_looser(self, key):
        change = settings.compare(key, ["a", "b"], ["a", "c"], FACTS)
        assert change.looser and "added and something is taken away" in change.why

    @pytest.mark.parametrize("key", ["privacy.allow", "privacy.scope"])
    def test_another_order_or_one_twice_is_no_change(self, key):
        assert leads(key, ["a", "b"], ["b", "a", "a"]) is SAME

    @pytest.mark.parametrize("key", ["privacy.allow", "privacy.scope"])
    @pytest.mark.parametrize("value", ["a", 3, {"a": 1}])
    def test_no_list_is_looser(self, key, value):
        assert leads(key, ["a"], value) is LOOSER
        assert leads(key, value, []) is LOOSER

    def test_nothing_set_is_an_empty_list(self):
        assert leads("privacy.allow", None, []) is SAME
        assert leads("privacy.allow", None, ["a"]) is LOOSER
        assert leads("privacy.extra", ["a"], None) is LOOSER

    def test_entries_that_are_mappings(self):
        links = [{"from": "bug", "to": "element"}, {"from": "decision", "to": "element"}]
        turned = [{"to": "element", "from": "bug"}, links[1]]
        assert leads("docs.needs.require_links", links, turned) is SAME
        both_ways("docs.needs.require_links", links, links[:1])
        assert leads("docs.needs.require_links", links,
                     [{**links[0], "to": "ui"}, links[1]]) is LOOSER

    def test_the_usual_levels_are_the_eight(self):
        eight = [{"id": level.id, "folder": level.folder} for level in levels.DEFAULT_LEVELS]
        assert leads("docs.levels", None, eight) is SAME
        assert leads("docs.levels", None, eight[1:]) is LOOSER
        assert leads("docs.levels", eight, None) is SAME
        assert leads("docs.levels", eight, [*eight, {"id": "x", "folder": "x"}]) is TIGHTER
        assert leads("docs.levels", eight, "x") is LOOSER

    def test_nothing_set_is_what_its_owner_says(self):
        types = [kind.to_dict() for kind in needs.default_types()]
        assert leads("docs.needs.types", None, types) is SAME
        assert leads("docs.needs.types", None, types[1:]) is LOOSER
        assert leads("docs.needs.refused_paths", None, []) is LOOSER
        assert leads("docs.needs.refused_paths", None,
                     [*needs.DEFAULT_REFUSED_PATHS, "notes"]) is TIGHTER
        assert leads("host.forbidden_models", None, []) is LOOSER
        assert leads("host.forbidden_models", None, ["haiku"]) is SAME

    def test_a_single_name_counts_as_one_entry(self):
        """A list of what was wrong before: naming one, or another, lets more
        through; taking it away lets less."""
        for key in ("methodology.gates.coverage_baseline", "guidelines.baseline"):
            both_ways(key, None, "old.txt")
            assert leads(key, "old.txt", "other.txt") is LOOSER
            assert leads(key, "old.txt", ["old.txt"]) is LOOSER
            assert leads(key, None, "  ") is LOOSER


#: The states of each kind of item, as the oracle's mapping holds them.
STATES = {"bug": ["reproduced"], "idea": ["accepted"]}


class TestEntriesOfAMapping:
    def test_adding(self):
        key = "oracle.chain.mirror_states"
        both_ways(key, STATES, {**STATES, "bug": ["reproduced", "filed"]})
        both_ways(key, {"bug": ["reproduced"]}, STATES)
        assert leads(key, STATES, {**STATES, "bug": ["filed"]}) is LOOSER
        assert leads(key, STATES, ["bug"]) is LOOSER

    def test_nothing_set_is_what_the_caller_says(self):
        key = "oracle.chain.mirror_states"
        assert leads(key, None, STATES) is SAME
        assert leads(key, None, {"bug": ["reproduced"]}) is TIGHTER
        assert leads(key, {"bug": ["reproduced"]}, None) is LOOSER

    def test_one_part_alone(self):
        both_ways("oracle.chain.mirror_states.bug", ["reproduced"], ["reproduced", "filed"])
        both_ways("oracle.chain.mirror_states.bug", None, ["reproduced"])

    def test_removing(self, tmp_path, monkeypatch):
        from test_settings_catalogue import written

        from invariant.core import settings_catalogue

        found = settings_catalogue.load(written(tmp_path, {
            "shape": "mapping", "unit": None, "order": "removing",
            "unset": {"says": "None", "is": "empty"}}))
        monkeypatch.setattr(settings, "catalogue", lambda: found)
        both_ways("a.b", {"x": 1, "y": [2, 3]}, {"x": 1, "y": [2]})
        both_ways("a.b", {"x": 1}, None)
        assert leads("a.b", {"x": 1}, {"x": 2}) is LOOSER

    def test_a_kind_left_out_takes_its_usual_states_back(self):
        """Delivered states are read per kind: one left out is not one with none."""
        key = "oracle.chain.delivered_states"
        assert leads(key, {"idea": ["accepted"]}, {}) is LOOSER
        assert leads(key, None, {"bug": ["fixed"]}) is SAME
        assert leads(key, None, {"bug": ["fixed", "reproduced"]}) is LOOSER
        assert leads(f"{key}.bug", ["fixed", "reproduced"], None) is TIGHTER


class TestLadders:
    @pytest.mark.parametrize("key", ["host.window_model", "host.tier_map.deep"])
    def test_models(self, key):
        both_ways(key, "sonnet", "opus")
        assert leads(key, "opus", "claude-opus-5") is OTHER
        assert leads(key, "claude-opus-5", "Fable") is LOOSER

    @pytest.mark.parametrize("key", ["host.window_model", "host.tier_map.deep"])
    def test_a_model_that_is_never_used_is_looser_and_says_so(self, key):
        change = settings.compare(key, "opus", "claude-haiku-5", FACTS)
        assert change.looser and change.why == "It is one of those that are never used."

    @pytest.mark.parametrize("key", ["host.window_model", "signing.minimum_model"])
    def test_a_model_on_no_rung_is_looser_and_says_so(self, key):
        for before, after in (("opus", "newest"), ("newest", "opus")):
            change = settings.compare(key, before, after, FACTS)
            assert change.looser and "no place in the order" in change.why

    @pytest.mark.parametrize("value", [3, ["opus"], "", True])
    def test_no_name_is_looser(self, value):
        assert leads("host.window_model", "opus", value) is LOOSER

    def test_nothing_set_is_the_hosts(self):
        assert leads("host.window_model", None, "opus") is SAME
        assert leads("host.window_model", None, "fable") is LOOSER
        assert leads("host.window_model", None, "sonnet") is TIGHTER
        assert leads("host.tier_effort", None, {"deep": "max"}) is LOOSER
        assert leads("host.tier_effort", {"deep": "max"}, None) is TIGHTER
        assert leads("host.tier_effort", None, {"deep": "high"}) is SAME

    def test_a_host_nobody_asked_is_looser_and_says_so(self):
        change = settings.compare("host.tier_map", {}, {"light": "sonnet"}, FACTS)
        assert change.looser and "nothing set is not known" in change.why
        assert leads("host.window_model", "opus", "sonnet", Facts()) is LOOSER
        assert leads("host.window_effort", "max", "low", Facts()) is LOOSER

    def test_efforts_in_the_hosts_order(self):
        for tight, loose in itertools.combinations(EFFORT_LEVELS, 2):
            both_ways("host.window_effort", tight, loose)
        assert leads("host.window_effort", "high", "huge") is LOOSER

    def test_an_agents_kind_of_work(self):
        both_ways("agents.tiers.feature-architect", "light", "standard")
        both_ways("agents.tiers.feature-architect", "standard", "deep")
        assert leads("agents.tiers", {}, {"bug-reproducer": "deep"}) is LOOSER
        assert leads("agents.tiers", {}, {"bug-reproducer": "standard"}) is SAME

    def test_the_line_a_signature_is_asked_from(self):
        """A higher line asks for fewer signatures. The lowest model is its
        safest place, though no window may run on it."""
        both_ways("signing.minimum_model", "opus", "fable")
        assert leads("signing.minimum_model", "opus", "haiku") is TIGHTER
        assert leads("signing.minimum_model", None, "opus") is TIGHTER


class TestHours:
    KEY = "oracle.chain.hours"

    def test_both_sides(self):
        both_ways(self.KEY, [9, 17], [8, 17])
        both_ways(self.KEY, [9, 17], None)
        assert leads(self.KEY, [9, 17], [10, 18]) is LOOSER

    def test_past_midnight(self):
        both_ways(self.KEY, [23, 5], [22, 6])
        both_ways(self.KEY, [0, 6], [22, 6])
        both_ways(self.KEY, [22, 24], [22, 6])
        assert leads(self.KEY, [22, 6], [6, 22]) is LOOSER

    def test_the_whole_day_is_any_time(self):
        assert leads(self.KEY, None, [0, 24]) is SAME
        assert leads(self.KEY, [0, 24], None) is SAME

    @pytest.mark.parametrize("value", [[9], [9, 9], [9, 25], ["9", "17"], "nights", 9, {}])
    def test_no_hours_are_looser(self, value):
        assert leads(self.KEY, None, value) is LOOSER
        assert leads(self.KEY, value, [9, 17]) is LOOSER

    def test_it_reads_the_hours_as_the_oracle_does(self):
        """Each hour of each span: in it here exactly when work starts there."""
        for start, end in itertools.permutations(range(25), 2):
            inside = {h for h in range(24)
                      if chain.in_hours((start, end), datetime(2026, 1, 1, h, tzinfo=UTC))}
            for hour in range(24):
                wider = leads(self.KEY, [start, end], [hour, hour + 1])
                assert (wider is not LOOSER) is (hour in inside), (start, end, hour)


class TestKindsOfWork:
    """Ruling 34: one is looser than another where a check that one has is
    missing. The checks are the lanes' own, never listed."""

    KEY = "methodology.pipeline"

    @staticmethod
    def shipped():
        return {name: settings.checks_of(machines.load_pipeline_machine(None, name))
                for name in machines.pipeline_ids()}

    def test_every_pair_as_the_lanes_have_it(self):
        lanes = self.shipped()
        for before, after in itertools.permutations(lanes, 2):
            lost, gained = lanes[before] - lanes[after], lanes[after] - lanes[before]
            expected = LOOSER if lost else TIGHTER if gained else OTHER
            assert leads(self.KEY, before, after) is expected, (before, after)
            # What the caller says of the same lanes gives the same answer.
            assert leads(self.KEY, before, after, Facts(lanes=lanes)) is expected

    def test_the_ones_with_all_and_with_no_checks(self):
        lanes = self.shipped()
        assert lanes["none"] == frozenset() and "test.new_test_fails" in lanes["tdd"]
        for name in set(lanes) - {"none"}:
            both_ways(self.KEY, name, "none")

    def test_the_choices_stand_safest_first(self):
        lanes = self.shipped()
        said = [c.value for c in settings.find(self.KEY).entry.choices]
        for earlier, later in itertools.combinations(said, 2):
            assert not lanes[earlier] < lanes[later], (earlier, later)

    def test_nothing_set_is_the_usual_one(self):
        assert leads(self.KEY, None, "tdd") is SAME
        assert leads(self.KEY, None, "chore") is LOOSER
        assert leads(self.KEY, "chore", None) is TIGHTER

    def test_a_lane_of_the_projects_own_is_looser_until_the_caller_describes_it(self):
        change = settings.compare(self.KEY, "none", "ours")
        assert change.looser and "is not known" in change.why
        lanes = {**self.shipped(), "ours": ["test.all_pass"]}
        assert leads(self.KEY, "none", "ours", Facts(lanes=lanes)) is TIGHTER
        assert leads(self.KEY, "chore", "ours", Facts(lanes=lanes)) is LOOSER

    def test_a_replaced_lane_is_not_taken_for_the_shipped_one(self):
        """A caller that describes lanes describes all of them: one it leaves
        out may be a file of the project's under a shipped name."""
        assert leads(self.KEY, "ours", "tdd", Facts(lanes={"ours": []})) is LOOSER
        lanes = {**self.shipped(), "tdd": []}
        assert leads(self.KEY, "chore", "tdd", Facts(lanes=lanes)) is LOOSER

    @pytest.mark.parametrize("value", ["bug", "nothing", 3, ["tdd"], ""])
    def test_what_is_no_kind_of_work_is_looser(self, value):
        assert leads(self.KEY, "none", value) is LOOSER

    def test_a_lane_read_from_a_project(self, tmp_path):
        """The checks of a project's own file, assembled as a task runs it."""
        (tmp_path / "ours.yaml").write_text(
            "id: ours\nkind: pipeline\ninitial: working\nterminal: [working]\n"
            "states:\n  working:\n    entry_gates: [test.all_pass]\n"
            "    exit_gates: [privacy.clean]\n", encoding="utf-8")
        project = manifest.Manifest.from_raw(
            {"methodology": {"extra_machines": ["ours.yaml"]}},
            root=tmp_path, path=tmp_path / "invariant.yaml", env={})
        lane = machines.load_pipeline_machine(project, "ours")
        assert settings.checks_of(lane) == {"test.all_pass", "privacy.clean"}


#: The dangerous changes, each to a value that warns.
WARNED = [
    ("enforcement.profile", "standard", "loose"),
    ("enforcement.rules.privacy.clean", "block", "off"),
    ("enforcement.rules.privacy.clean", "block", False),
    ("methodology.pipeline", "tdd", "none"),
    ("privacy.enabled", True, False),
    ("session.push", False, True),
    ("sync.push_after_landing", False, True),
    ("sync.push_after_landing", None, True),
    ("oracle.chain.daily_cap", 5, None),
    ("chain.machine_cap", 5, None),
    ("host.kind", "claude_code", "another"),
    ("commands.test", "old", "new"),
    ("commands.node.test", None, "new"),
    ("steps", None, {"publish": {"run": "new"}}),
    ("targets", {}, {"phone": {"build": "new"}}),
    ("discover", {"device": "old"}, {"device": "new"}),
    ("vars", {"device": "old"}, {"device": "new"}),
    ("oracle.chain.prompt", None, "Take up the next one."),
    ("oracle.chain.reproduce_prompt", "Old words.", "New words."),
    ("guidelines.ruleset", "rules.yaml", None),
    ("storage.starts_from", 50, 20),
    ("storage.runs_from", 20, 5),
]


class TestWarnings:
    """Ruling 34: a dangerous change says what can go wrong."""

    @pytest.mark.parametrize("key, before, after", WARNED)
    def test_a_dangerous_change_warns_and_asks(self, key, before, after):
        said = settings.warning(key, before, after, FACTS)
        assert said and said.endswith(".")
        assert settings.locked(key, before, after, FACTS)

    @pytest.mark.parametrize("key, before, after", WARNED)
    def test_no_change_warns_of_nothing(self, key, before, after):
        assert settings.warning(key, after, after, FACTS) is None

    @pytest.mark.parametrize("key, before, after", [
        # Back again.
        ("enforcement.profile", "loose", "standard"),
        ("enforcement.rules.privacy.clean", "off", "block"),
        ("methodology.pipeline", "none", "tdd"),
        ("privacy.enabled", False, True),
        ("session.push", True, False),
        ("oracle.chain.daily_cap", None, 5),
        # Looser, and not dangerous.
        ("enforcement.profile", "strict", "standard"),
        ("enforcement.rules.privacy.clean", "block", "warn"),
        ("methodology.pipeline", "tdd", "chore"),
        ("oracle.chain.daily_cap", 5, 6),
        ("chain.weekly_usage_max", 80, None),
        ("privacy.allow", [], ["a"]),
        # A command taken away is not another one.
        ("commands.test", "old", None),
        ("vars", {"device": "old"}, {}),
        ("oracle.chain.prompt", "Old words.", None),
        ("project.name", "Billing", "Website"),
    ])
    def test_every_other_change_does_not(self, key, before, after):
        assert settings.warning(key, before, after, FACTS) is None

    @pytest.mark.parametrize("key, value", [
        ("enforcement.rules.privacy.clean", "loud"), ("methodology.pipeline", "unheard of")])
    def test_a_value_nobody_knows_asks_and_has_no_warning_of_its_own(self, key, value):
        assert settings.locked(key, None, value, FACTS)
        assert settings.warning(key, None, value, FACTS) is None

    def test_a_lane_of_the_projects_own_without_a_check_warns_as_the_shipped_one(self):
        lanes = {"tdd": ["test.all_pass"], "ours": []}
        facts = Facts(lanes=lanes)
        assert settings.warning("methodology.pipeline", "tdd", "ours", facts) == (
            settings.warning("methodology.pipeline", "tdd", "none"))

    def test_a_family_changed_whole_warns_for_its_parts(self):
        before = {"test.all_pass": "block", "privacy.clean": "block"}
        assert settings.warning("enforcement.rules", before, {**before, "privacy.clean": "off"})
        assert settings.warning("enforcement.rules", before,
                                {**before, "privacy.clean": "warn"}) is None
        assert settings.warning("enforcement.rules", before, "off") is None

    def test_the_sentences_are_the_records(self):
        """The table of DEC_ADR_045_I17, whose words the user is shown."""
        runs = "The Mac runs this with your rights, and does not ask again."
        starts = "Every task that starts by itself does what this says."
        said = {
            "methodology.pipeline": "Nothing checks the work before it lands.",
            "enforcement.profile": "Work can land although a checkpoint found a mistake.",
            "enforcement.rules": "Nobody tells you when this goes wrong.",
            "privacy.enabled": "Secrets and private text can be written down unseen.",
            "session.push": "Work leaves this Mac before you have seen it.",
            "sync.push_after_landing":
                "What is kept there leaves this Mac before you have seen it.",
            **dict.fromkeys(("storage.starts_from", "storage.runs_from"),
                            "The disk can run full, and then no task on the Mac can go on."),
            "oracle.chain.daily_cap": "Tasks can go on starting with nobody there.",
            "chain.machine_cap": "Any number of tasks can be under way at once with nobody there.",
            "commands": runs, "steps": runs, "targets": runs, "discover": runs, "vars": runs,
            "host.kind": "Every agent then runs in another program, with your rights.",
            "oracle.chain.prompt": starts, "oracle.chain.reproduce_prompt": starts,
            "guidelines.ruleset": "No house rule is checked any more.",
        }
        for key, before, after in WARNED:
            assert settings.warning(key, before, after, FACTS) == said[
                settings.find(key).entry.base]
        assert {settings.find(key).entry.base for key, _, _ in WARNED} == set(said)

    def test_another_list_of_house_rules(self):
        for before in ("rules.yaml", None):
            assert settings.warning("guidelines.ruleset", before, "other.yaml") == (
                "Every task is then held to that list and to no other.")

    def test_only_what_is_dangerous_has_one(self):
        """A warning on everything is read on nothing."""
        having = {e.base for e in settings.catalogue()
                  if e.warns or any(c.warns for c in e.choices) or (e.unset and e.unset.warns)}
        assert having == {settings.find(key).entry.base for key, _, _ in WARNED}


class TestNoOrder:
    def test_a_change_leads_nowhere(self):
        assert leads("project.name", "Billing", "Website") is OTHER
        assert leads("steps", None, {"publish": {"run": "x"}}) is OTHER
        assert leads("steps", {"a": 1, "b": 2}, {"b": 2, "a": 1}) is SAME

    def test_what_only_looks_the_same_is_a_change(self):
        assert leads("vars", {"a": 1}, {"a": True}) is OTHER
        assert leads("vars", {1: "a", "b": 1}, {1: "a", "b": 2}) is OTHER


class TestLocks:
    @pytest.mark.parametrize("key, before, after, asks", [
        # Only when it gets looser.
        ("oracle.chain.queue", "propose", "auto", True),
        ("oracle.chain.queue", "auto", "propose", False),
        ("oracle.chain.queue", "auto", "auto", False),
        ("oracle.chain.hours", [9, 17], None, True),
        ("oracle.chain.failover", 1, 2, True),
        ("host.window_model", "opus", "claude-opus-5", False),
        ("privacy.allow", ["a"], ["b"], True),
        # Every time.
        ("commands.test", "old", "new", True),
        ("commands.test", "old", None, True),
        ("commands", {"test": "old"}, {"test": "new"}, True),
        ("commands.node.test", None, "new", True),
        ("records.queue", "repo", "store", True),
        ("signing.signers", [{"name": "A"}], [], True),
        ("commands.test", "same", "same", False),
        # Never.
        ("oracle.chain.stall_after", 2, 200, False),
        # Ruling 34: when a check is lost, and the way back is free.
        ("methodology.pipeline", "tdd", "chore", True),
        ("methodology.pipeline", "tdd", "none", True),
        ("methodology.pipeline", "chore", "tdd", False),
        ("version", 1, 2, False),
        ("enforcement.rulings", None, {"profile": {}}, False),
    ])
    def test_a_change_asks_or_not(self, key, before, after, asks):
        assert settings.locked(key, before, after, FACTS) is asks

    def test_with_nothing_known_it_asks(self):
        assert settings.locked("host.window_model", "opus", "sonnet")

    def test_a_key_nobody_described_never_passes_for_free(self):
        with pytest.raises(ManifestError):
            settings.locked("oracle.chain.invented", 1, 2)

    def test_a_looser_change_says_why_and_no_other_does(self):
        for key, before, after in (
            ("enforcement.rules.test.all_pass", "block", "off"),
            ("enforcement.profile", "strict", "loose"),
            ("oracle.chain.queue", "off", "auto"),
            ("oracle.chain.daily_cap", 3, None),
            ("oracle.chain.daily_cap", 3, 4),
            ("methodology.gates.coverage_min", 80, 70),
            ("methodology.gates.coverage_min", 80, None),
            ("privacy.allow", [], ["a"]),
            ("privacy.scope", ["a"], []),
            ("host.window_effort", "low", "max"),
            ("oracle.chain.hours", [9, 17], None),
        ):
            assert settings.compare(key, before, after, FACTS).why.endswith("."), key
            assert settings.compare(key, after, before, FACTS).why == "", key


def test_the_facts_name_every_kind_of_item():
    assert set(FACTS.unset["oracle.chain.delivered_states"]) == set(needs.ITEM_ROLES)
