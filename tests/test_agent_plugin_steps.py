"""The design and review agents name the plug-in steps (ADR-033 D25, I6).

The plug-in rules reach every agent through the ruleset; these steps make
the two roles that answer for them say so. feature-architect's design says
which plug-in each change belongs to, as the derived rules say it, or the map
entry a new feature adds; the registries, composition root and SDK surface it
touches; and the removal runs it will owe, which it records before its
coverage run. compliance-reviewer's review carries a cited verdict on
``plugins.features-are-plugins``, the derived rules' findings and
``plugins.removal_proven``'s result. A rule derived from the plugins map is
refused by ``guidelines except``, so neither agent offers that line for it:
each proposes the user's ruling on the map instead.
"""

from __future__ import annotations

import re

import pytest

from invariant.core.agents import parse
from invariant.hosts import claude_code
from invariant.hosts.claude_code import render_agent

LIBRARY = claude_code.DATA_DIR / "agents"
BOTH = ("feature-architect", "compliance-reviewer")

JUDGEMENT_RULE = "plugins.features-are-plugins"
GATE = "plugins.removal_proven"
CHECK_GATE = "invariant check plugins.removal_proven"
RECORD_RUN = "invariant pipeline test --selector <filled>"

#: Where a file's plug-in comes from: the derived import rules it brings in.
PLACING_RULES = (
    "plugins.<id>.imports-declared",
    "plugins.host-imports-entry-only",
    "plugins.composition-root-entry-only",
)

#: Every rule the map derives, by the engine's id (DEC_ADR_033_I2 to I5).
DERIVED_RULES = (
    *PLACING_RULES,
    "plugins.<id>.entry",
    "plugins.<id>.kit-<part>",
    "plugins.presence-registry",
    "plugins.tier-registry",
    "plugins.<id>.namespace-<kind>",
    "plugins.<id>.removal-test",
    "plugins.<id>.sdk-range",
    "plugins.<id>.approved",
    "plugins.sdk-semver",
    "plugins.flags-only-narrow",
)

#: The map entry's keys a new plug-in's design names (D25).
ENTRY_KEYS = (
    "`id`", "`root`", "`paths`", "`entry`", "`surface`", "`requires`",
    "`contributes`", "`offers`", "`entitlements`", "`capabilities`", "`data`",
    "`kit`",
)

MODES = ("absent", "locked", "empty", "profile")

ESSENTIAL_LINE = "invariant guidelines plugins essential <plugin-id> --reason <why> --by <who>"
APPROVE_LINE = "invariant guidelines plugins approve <plugin-id> --by <who> --reason <why>"
BASELINE_LINE = "invariant guidelines baseline --record --rule <rule-id>"
RULED = "ruled: {by, date, reason}"

EMPTY_MAP_NOTE = "the plugins map names no plug-in"

#: Host and model names the sources never carry (DEC_ADR_033_D25).
HOST_OR_MODEL = re.compile(r"claude|anthropic|opus|sonnet|haiku|gpt|gemini", re.IGNORECASE)


def agent(name):
    return parse((LIBRARY / f"{name}.md").read_text(encoding="utf-8"), name)


def section(name, section_id):
    return " ".join(
        next(s for s in agent(name).sections if s.id == section_id).text.split()
    )


def rendered(name):
    return " ".join(render_agent(agent(name)).split())


class TestTheArchitectsDesign:
    def test_it_says_which_plug_in_each_change_belongs_to(self):
        text = section("feature-architect", "phase-2")
        assert JUDGEMENT_RULE in text
        for rule in PLACING_RULES:
            assert rule in text, rule
        assert "invariant guidelines show --phase design --files <path>..." in text
        assert "host" in text

    def test_an_empty_or_absent_map_is_said_so_never_invented(self):
        text = section("feature-architect", "phase-2")
        assert EMPTY_MAP_NOTE in text
        assert "no plugins block" in text
        assert "never invent a plug-in" in text

    def test_a_new_feature_names_its_map_entry(self):
        text = section("feature-architect", "phase-2")
        for key in ENTRY_KEYS:
            assert key in text, key
        assert "`on_remove`" in text

    def test_it_names_the_registries_composition_root_and_surface(self):
        text = section("feature-architect", "phase-2")
        assert "plugins.presence-registry" in text
        assert "plugins.tier-registry" in text
        assert "composition root" in text
        assert "`host.sdk.surface`" in text

    def test_it_names_the_removal_runs_it_will_owe(self):
        text = section("feature-architect", "phase-2")
        assert GATE in text
        assert CHECK_GATE in text
        for mode in MODES:
            assert f"`{mode}" in text, mode

    def test_it_records_the_owed_runs_before_its_coverage_run(self):
        text = section("feature-architect", "phase-6")
        assert CHECK_GATE in text
        assert RECORD_RUN in text
        assert text.index(CHECK_GATE) < text.index("invariant pipeline coverage")
        assert "never forced" in text

    def test_its_report_carries_a_plug_ins_block(self):
        text = section("feature-architect", "phase-9")
        assert "Plug-ins:" in text
        assert "Removal:" in text


class TestTheReviewersReview:
    def test_it_answers_the_judgement_rule_with_a_cited_verdict(self):
        text = section("compliance-reviewer", "phase-2")
        assert JUDGEMENT_RULE in text
        assert "Plug-ins" in text

    def test_it_names_every_derived_rule_by_id(self):
        text = section("compliance-reviewer", "phase-2")
        for rule in DERIVED_RULES:
            assert rule in text, rule

    def test_it_pastes_the_removal_proof_and_never_forces_it(self):
        text = section("compliance-reviewer", "phase-2")
        assert CHECK_GATE in text
        assert RECORD_RUN in text
        assert "never forced past" in text

    def test_its_report_carries_the_plug_in_lines(self):
        text = section("compliance-reviewer", "phase-9")
        assert JUDGEMENT_RULE in text
        assert GATE in text


class TestTheProposalForADerivedRule:
    @pytest.mark.parametrize("name", BOTH)
    def test_the_rendered_agent_carries_the_users_ruling_lines(self, name):
        text = rendered(name)
        assert ESSENTIAL_LINE in text
        assert APPROVE_LINE in text
        assert BASELINE_LINE in text
        assert "PROPOSED EXCEPTIONS" in text

    @pytest.mark.parametrize("name", BOTH)
    def test_the_except_line_is_not_offered_for_a_derived_rule(self, name):
        text = rendered(name)
        assert "Derived from the plugins map" in text
        assert "refuse it" in text

    @pytest.mark.parametrize("name", BOTH)
    def test_a_narrowing_of_the_block_is_the_users_ruled_edit(self, name):
        text = rendered(name)
        assert RULED in text
        assert "`kit_skip`" in text

    @pytest.mark.parametrize("name", BOTH)
    def test_a_baseline_never_holds_a_finding_the_change_introduces(self, name):
        text = rendered(name)
        assert "never holds a finding the change introduces" in text


class TestBothRenderedAgents:
    @pytest.mark.parametrize("name", BOTH)
    def test_each_carries_the_plug_in_steps(self, name):
        text = rendered(name)
        assert JUDGEMENT_RULE in text
        assert CHECK_GATE in text
        assert RECORD_RUN in text
        assert EMPTY_MAP_NOTE in text

    @pytest.mark.parametrize("name", BOTH)
    def test_with_no_ruleset_the_plug_in_step_degrades_to_the_checklist(self, name):
        text = rendered(name)
        assert "is a plug-in is reviewed by hand" in text

    @pytest.mark.parametrize("name", BOTH)
    def test_the_sources_name_no_host_and_no_model(self, name):
        source = (LIBRARY / f"{name}.md").read_text(encoding="utf-8")
        assert HOST_OR_MODEL.findall(source) == []
