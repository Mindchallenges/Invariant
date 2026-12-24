"""ADR-045 increment 17: a value typed or picked, read into its setting's shape."""

from __future__ import annotations

import pytest

from invariant.core import settings
from invariant.core.manifest import DEFAULTS
from invariant.core.settings import Facts
from invariant.core.settings_values import NotAValue, read, typed


def given(key, text):
    return read(settings.find(key), text)


class TestReading:
    @pytest.mark.parametrize("key, text, value", [
        ("oracle.chain.queue", "auto", "auto"),
        ("oracle.chain.queue", " By itself ", "auto"),
        ("oracle.chain.queue", "OFF", "off"),
        ("enforcement.rules.test.all_pass", "warn", "warn"),
        ("enforcement.rules.test.all_pass", "Stops the work", "block"),
        ("session.push", "on", True),
        ("session.push", "true", True),
        ("session.push", "yes", True),
        ("session.push", "Off", False),
        ("session.push", "false", False),
        ("session.push", "no", False),
        ("oracle.chain.daily_cap", "12", 12),
        ("oracle.chain.stall_after", "2.5", 2.5),
        ("methodology.gates.coverage_min", "85", 85),
        # What a person thinks in hours or minutes is typed so, and kept in seconds.
        ("oracle.chain.health_after", "4", 14400),
        ("oracle.chain.health_after", "1.5", 5400),
        ("oracle.chain.health_after", "90 minutes", 5400),
        ("oracle.chain.health_after", "1 Hour", 3600),
        ("oracle.chain.bind_wait", "10", 600),
        ("oracle.chain.health_reply", "100 seconds", 100),
        ("oracle.chain.kill_after", "10", 10),
        ("oracle.chain.hours", "8-20", [8, 20]),
        ("oracle.chain.hours", "8 to 20 o'clock", [8, 20]),
        ("oracle.chain.hours", "8 to 20 o’clock", [8, 20]),
        ("oracle.chain.hours", " 22 – 6 ", [22, 6]),
        ("oracle.chain.hours", "[22, 6]", [22, 6]),
        ("privacy.allow", "one, two words ,,three", ["one", "two words", "three"]),
        ("privacy.allow", "", []),
        ("privacy.allow", '["a, b", c]', ["a, b", "c"]),
        ("privacy.patterns", "Links, emails", ["links", "emails"]),
        ("agents.roles.judge", "guideline-judge", ["guideline-judge"]),
        ("docs.needs.require_links", "[{from: bug, to: element}]",
         [{"from": "bug", "to": "element"}]),
        ("docs.needs.require_links", "- from: bug\n  to: element\n",
         [{"from": "bug", "to": "element"}]),
        ("vars", "{device: a}", {"device": "a"}),
        ("vars", "device: a\n", {"device": "a"}),
        ("host.tier_map", "deep: opus", {"deep": "opus"}),
        ("oracle.chain.mirror_states.bug", "[filed]", ["filed"]),
        ("commands.test", "run it: --all, # now ", "run it: --all, # now "),
        ("project.name", "12", "12"),
        ("items.id_prefix", "", ""),
        ("host.window_model", "opus", "opus"),
    ])
    def test_by_the_settings_shape(self, key, text, value):
        read_value = given(key, text)
        assert read_value == value and type(read_value) is type(value)

    @pytest.mark.parametrize("key, text", [
        ("oracle.chain.daily_cap", "no limit"),
        ("oracle.chain.hours", "Any time"),
        ("oracle.chain.mirror_states", "The usual ones"),
        ("methodology.gates.schedule.cadence_days", "Not on a schedule"),
    ])
    def test_the_words_for_nothing_set_are_that(self, key, text):
        assert given(key, text) is None

    def test_a_text_that_says_so_stays_a_text(self):
        assert given("commands.test", "Not set") == "Not set"

    def test_a_model_and_an_effort_by_their_words(self):
        facts = Facts(models=("sonnet", "opus"), efforts=("high", "xhigh"),
                      words={"xhigh": "Extra high"})
        assert read(settings.find("host.window_model"), "Opus", facts) == "opus"
        assert read(settings.find("host.tier_effort.deep"), "extra high", facts) == "xhigh"
        assert read(settings.find("host.window_model"), "claude-new", facts) == "claude-new"
        assert read(settings.find("host.forbidden_models"), "Sonnet, x", facts) == ["sonnet", "x"]

    def test_a_kind_of_work_of_the_projects_own(self):
        """Its name stands in no catalogue; whether there is one, the load says."""
        assert given("methodology.pipeline", "ours") == "ours"
        assert given("methodology.pipeline", "No steps at all") == "none"

    @pytest.mark.parametrize("key, text, said", [
        ("oracle.chain.queue", "sometimes", "Off, Asks you first, By itself"),
        ("session.push", "maybe", "Off, On"),
        ("enforcement.rules.test.all_pass", "", "Stops the work"),
        ("oracle.chain.daily_cap", "many", "a number"),
        ("oracle.chain.daily_cap", "", "a number"),
        ("oracle.chain.daily_cap", "nan", "a number"),
        ("oracle.chain.daily_cap", "1e3", "a number"),
        ("oracle.chain.daily_cap", "4 hours", "a number"),
        ("oracle.chain.health_after", "4 days", "a number"),
        ("oracle.chain.hours", "8", "two whole hours"),
        ("oracle.chain.hours", "8-8", "two whole hours"),
        ("oracle.chain.hours", "8-25", "two whole hours"),
        ("oracle.chain.hours", "8:30-20", "two whole hours"),
        ("privacy.allow", "[a", "cannot be read"),
        ("privacy.allow", "- a: [", "cannot be read"),
        ("vars", "device", "names with their values"),
        ("vars", "[a]", "names with their values"),
        ("vars", "a: [", "cannot be read"),
        ("enforcement.rules", "block", "names with their values"),
    ])
    def test_what_does_not_fit_is_refused_with_what_would_do(self, key, text, said):
        with pytest.raises(NotAValue, match=said):
            given(key, text)


class TestWritingItAsTheFieldTakesIt:
    @pytest.mark.parametrize("key, value, text", [
        ("oracle.chain.queue", "auto", "auto"),
        ("session.push", True, "on"),
        ("session.push", False, "off"),
        ("oracle.chain.daily_cap", 12, "12"),
        ("oracle.chain.health_after", 14400, "4"),
        ("oracle.chain.health_after", 5400, "1.5"),
        ("oracle.chain.health_after", 100, "100 seconds"),
        ("oracle.chain.bind_wait", 600, "10"),
        ("oracle.chain.stall_after", 2.5, "2.5"),
        ("oracle.chain.hours", [22, 6], "22-6"),
        ("privacy.allow", ["one", "two words"], "one, two words"),
        ("privacy.allow", ["a, b"], "['a, b']"),
        ("privacy.allow", [], ""),
        ("docs.diagrams", "mermaid", "mermaid"),
        ("docs.needs.require_links", [{"from": "bug"}], "[{from: bug}]"),
        ("vars", {"a": 1}, "{a: 1}"),
        ("commands.test", "run it", "run it"),
        ("oracle.chain.daily_cap", None, ""),
    ])
    def test_each_shape(self, key, value, text):
        assert typed(settings.find(key), value) == text

    @pytest.mark.parametrize("value", [["1", "true"], [" a"], ["[a"], ["- a"], [""], [1], ["a", "a"]])
    def test_any_list_comes_back_as_it_was(self, value):
        found = settings.find("privacy.allow")
        assert read(found, typed(found, value)) == value

    def test_every_default_comes_back_as_it_was(self):
        def leaves(node, way=""):
            for key, value in node.items():
                if isinstance(value, dict) and value:
                    yield from leaves(value, f"{way}{key}.")
                elif value is not None:
                    yield f"{way}{key}", value

        for key, value in leaves(DEFAULTS):
            found = settings.find(key)
            if key == "docs.diagrams":
                continue  # one name is a list of one
            if found.entry.key == "questionnaire":
                continue  # a part, read as YAML
            assert read(found, typed(found, value)) == value, key
