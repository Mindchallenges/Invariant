# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-040 increment 2: the judge, its role and gate, the fix kind and its routing.

- **The judge** (D6): ``guideline-judge``, tier ``deep``, read and shell, records
  the verdicts and changes no file; armed by ``agents.roles.judge``, which the
  engine leaves empty, so a project that has not rolled out is unchanged.
- **The gate** (D6, ruling 3): ``agents.judge_agent_ran`` in ``GATED_ROLES``, on
  the landing entry of every machine with a review state, N/A where no judge is
  configured or no ruleset is, ``block`` in ``standard`` and ``strict``.
- **DN-2 widened** (D6): a verdict is accepted in a ``review`` or ``judge`` state.
- **The fix kind** (D7, ruling 4): ``fix: design | local``, by family by default.
- **The paragraph** (D2): the verdicts line ends with the judged sentence, said
  only where a judge role is configured.
- **The routing** (D7): written into the three templates and their parent
  instructions.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from test_adr_032_ruleset_v2 import judgement_rule, load, problems, v2
from test_guidelines_verdicts import checked, cite, facts, predicates, sub
from test_rules import ctx_factory, repo, write_manifest  # noqa: F401 - fixtures

from invariant.core import guidelines, rules
from invariant.core.agents import parse as parse_agent
from invariant.core.machines import load_pipeline_machine
from invariant.core.manifest import DEFAULTS, Manifest
from invariant.core.rules import GATED_ROLES, evaluate, gated_roles_of
from invariant.core.verdicts import ACCEPTING_ROLES
from invariant.hosts import claude_code

LIBRARY = claude_code.DATA_DIR / "agents"
PROFILES = claude_code.DATA_DIR / "profiles"
REPO = Path(__file__).resolve().parents[1]
JUDGED = "The agent that records verdicts does not land the change."


def agent_source(name):
    return parse_agent((LIBRARY / f"{name}.md").read_text(encoding="utf-8"), name)


def flat(text):
    return " ".join(text.split())


# -- D6: the judge's defaults (core/manifest) ------------------------------------------


class TestTheDefaults:
    def test_the_library_ships_the_judge(self):
        assert "guideline-judge" in DEFAULTS["agents"]["library"]

    def test_the_engine_leaves_the_judge_role_unconfigured(self):
        """A project that has not rolled out keeps working as before."""
        assert DEFAULTS["agents"]["roles"]["judge"] == []

    def test_a_project_arms_it_with_the_value_d6_names(self, tmp_path):
        write_manifest(tmp_path, {
            "version": 1, "project": {"name": "demo"},
            "agents": {"roles": {"judge": ["guideline-judge"]}},
        })
        manifest = Manifest.locate(tmp_path)
        assert manifest.get("agents.roles.judge") == ["guideline-judge"]
        assert manifest.get("agents.roles.review") == ["compliance-reviewer"]
        assert rules.judge_configured(manifest)

    def test_an_unarmed_project_has_no_judge(self, tmp_path):
        write_manifest(tmp_path, {"version": 1, "project": {"name": "demo"}})
        assert not rules.judge_configured(Manifest.locate(tmp_path))


# -- D6: the gate (core/rules, core/machines, data/profiles) -----------------------------


def arm(main, *, ruleset=True, judge=("guideline-judge",)):
    body = {"version": 1, "project": {"name": "demo"},
            "agents": {"roles": {"judge": list(judge)}}}
    if ruleset:
        body["guidelines"] = {"ruleset": "docs/guidelines/ruleset.yaml"}
    write_manifest(main, body)


class TestTheGate:
    def test_the_judge_role_is_gated(self):
        assert GATED_ROLES["judge"] == "agents.judge_agent_ran"

    def test_na_where_no_judge_is_configured(self, ctx_factory):
        ctx = ctx_factory(pipeline={"evidence": {"agents_run": []}})
        verdict = evaluate(["agents.judge_agent_ran"], ctx)[0].verdict
        assert verdict.skipped and verdict.ok
        assert "judge" in verdict.message

    def test_na_where_no_ruleset_is_configured(self, ctx_factory):
        arm(ctx_factory.main, ruleset=False)
        ctx = ctx_factory(pipeline={"evidence": {"agents_run": []}})
        verdict = evaluate(["agents.judge_agent_ran"], ctx)[0].verdict
        assert verdict.skipped and verdict.ok
        assert "ruleset" in verdict.message

    def test_fails_where_armed_and_no_judge_ran(self, ctx_factory):
        arm(ctx_factory.main)
        ctx = ctx_factory(pipeline={"evidence": {"agents_run": ["compliance-reviewer"]}})
        verdict = evaluate(["agents.judge_agent_ran"], ctx)[0].verdict
        assert not verdict.ok
        assert any("guideline-judge" in fix for fix in verdict.fixes)
        assert "compliance-reviewer" in verdict.detail

    def test_passes_where_the_judge_ran(self, ctx_factory):
        arm(ctx_factory.main)
        ctx = ctx_factory(pipeline={"evidence": {"agents_run": ["guideline-judge"]}})
        verdict = evaluate(["agents.judge_agent_ran"], ctx)[0].verdict
        assert verdict.ok and not verdict.skipped

    def test_a_judge_dispatch_is_a_gated_dispatch(self, tmp_path):
        arm(tmp_path)
        assert gated_roles_of(Manifest.locate(tmp_path), "guideline-judge") == ["judge"]

    def test_an_unarmed_judge_dispatch_is_not(self, tmp_path):
        write_manifest(tmp_path, {"version": 1, "project": {"name": "demo"}})
        assert gated_roles_of(Manifest.locate(tmp_path), "guideline-judge") == []

    @pytest.mark.parametrize("methodology", ["tdd", "bugfix", "spec-first", "chore", "docs"])
    def test_it_rides_the_landing_entry_where_a_review_state_is(self, tmp_path, methodology):
        write_manifest(tmp_path, {"version": 1, "project": {"name": "demo"}})
        machine = load_pipeline_machine(Manifest.locate(tmp_path), methodology)
        landing = machine.states_with_role("landing")
        assert landing
        for state in landing:
            assert "agents.judge_agent_ran" in machine.states[state].entry_gates

    @pytest.mark.parametrize(
        ("profile", "level"), [("loose", "warn"), ("standard", "block"), ("strict", "block")]
    )
    def test_its_level_in_each_profile(self, profile, level):
        data = yaml.safe_load((PROFILES / f"{profile}.yaml").read_text(encoding="utf-8"))
        assert data["rules"]["agents.judge_agent_ran"] == level


# -- D6: DN-2 widened (core/verdicts, core/guidelines) ------------------------------------


class TestDn2Widened:
    def test_the_accepting_roles(self):
        assert set(ACCEPTING_ROLES) == {"review", "judge"}

    def test_a_judge_state_accepts_a_verdict(self):
        assert checked(sub(citations=(cite(),)), facts(state="judging", roles=("judge",))) \
            .problems == ()

    def test_a_review_state_still_does(self):
        assert checked(sub(citations=(cite(),)), facts(roles=("review",))).problems == ()

    def test_a_state_with_neither_is_refused_naming_both(self):
        result = checked(sub(citations=(cite(),)), facts(state="green", roles=()))
        assert predicates(result) == ["P1"]
        assert "review" in result.problems[0].message
        assert "judge" in result.problems[0].message

    def test_a_judge_state_sees_the_review_phases(self):
        assert guidelines.phases_for(("judge",)) == guidelines.phases_for(("review",))


# -- D7: the fix kind (core/guidelines) ---------------------------------------------------


class TestTheFixKind:
    @pytest.mark.parametrize(
        ("rule_id", "kind"),
        [
            ("solid.x", "design"),
            ("layers.x", "design"),
            ("patterns.x", "design"),
            ("docs.x", "design"),
            ("plugins.x", "design"),
            ("conduct.x", "local"),
            ("style.x", "local"),
        ],
    )
    def test_the_family_decides_where_none_is_declared(self, rule_id, kind):
        rule = load(v2(judgement_rule(rule_id))).by_id(rule_id)
        assert rule.fix is None
        assert rule.fix_kind == kind

    def test_a_declared_fix_overrides_the_family(self):
        ruleset = load(v2(judgement_rule("solid.x", fix="local"),
                          judgement_rule("style.x", fix="design")))
        assert ruleset.by_id("solid.x").fix_kind == "local"
        assert ruleset.by_id("style.x").fix_kind == "design"

    def test_another_value_is_refused_naming_both(self):
        found = problems(v2(judgement_rule("solid.x", fix="later")))
        assert any("fix" in p and "design" in p and "local" in p for p in found), found

    def test_a_rule_derived_from_the_layer_map_is_design(self):
        text = yaml.safe_dump({
            "version": 2, "sections": [], "rules": [],
            "layers": {"map": [
                {"id": "inner", "title": "Inner", "paths": ["core/**"]},
                {"id": "outer", "title": "Outer", "paths": ["cli/**"]},
            ], "evidence": "judgement"},
        }, sort_keys=False)
        derived = [r for r in load(text).rules if r.layer is not None]
        assert derived and all(r.fix_kind == "design" for r in derived)

    def test_the_writer_prints_it(self):
        ruleset = load(v2(judgement_rule("solid.x"), judgement_rule("style.x")))
        text = guidelines.render_selected(
            ruleset, ruleset.rules, source="r.yaml", phases=("review",), files=())
        assert "- Fix: design" in text and "- Fix: local" in text

    def test_making_a_user_rules_fix_local_is_a_loosening(self):
        before = load(v2(judgement_rule("solid.x", owner="user")))
        after = load(v2(judgement_rule("solid.x", owner="user", fix="local")))
        found = guidelines.unruled_changes(before, after)
        assert found and "solid.x" in found[0] and "fix" in found[0]

    def test_making_it_design_is_not(self):
        before = load(v2(judgement_rule("style.x", owner="user")))
        after = load(v2(judgement_rule("style.x", owner="user", fix="design")))
        assert guidelines.unruled_changes(before, after) == ()


# -- D2: the judged sentence (core/guidelines, core/rules) ---------------------------------


class TestTheJudgedSentence:
    def test_it_closes_the_verdicts_part_before_the_overturn_sentence(self):
        # Increment 4 appends the overturn sentence after it (DEC_ADR_040_I4).
        assert guidelines.OVERSIGHT_JUDGED == JUDGED
        assert guidelines.OVERSIGHT[1].endswith(
            " " + JUDGED + " " + guidelines.OVERSIGHT_OVERTURN)
        assert guidelines.OVERSIGHT_ON_SUBMIT is guidelines.OVERSIGHT[1]

    def test_the_paragraph_without_a_judge_leaves_it_out(self):
        unjudged = guidelines.oversight(judged=False)
        assert len(unjudged) == 3
        assert JUDGED not in " ".join(unjudged)
        assert unjudged[0] == guidelines.OVERSIGHT[0]
        assert unjudged[2] == guidelines.OVERSIGHT[2]
        assert guidelines.OVERSIGHT[1].replace(" " + JUDGED, "") == unjudged[1]
        assert guidelines.oversight(judged=True) == guidelines.OVERSIGHT

    def test_a_project_says_it_only_where_a_judge_is_configured(self, tmp_path):
        write_manifest(tmp_path, {"version": 1, "project": {"name": "demo"}})
        plain = Manifest.locate(tmp_path)
        assert JUDGED not in " ".join(rules.oversight_lines(plain))
        assert JUDGED not in rules.oversight_on_submit(plain)
        arm(tmp_path)
        armed = Manifest.locate(tmp_path)
        assert rules.oversight_lines(armed) == guidelines.OVERSIGHT
        assert rules.oversight_on_submit(armed) == guidelines.OVERSIGHT_ON_SUBMIT

    def test_the_switch_still_silences_it(self, tmp_path):
        body = {"version": 1, "project": {"name": "demo"},
                "agents": {"roles": {"judge": ["guideline-judge"]}},
                "guidelines": {"injection": {"oversight": False}}}
        write_manifest(tmp_path, body)
        armed = Manifest.locate(tmp_path)
        assert rules.oversight_lines(armed) == ()
        assert rules.oversight_on_submit(armed) is None


# -- D6, D7: the templates (data/agents) ----------------------------------------------------


class TestTheJudgeTemplate:
    def test_its_shape(self):
        judge = agent_source("guideline-judge")
        assert judge.tier == "deep"
        assert judge.capabilities == ("read", "shell")

    def test_its_parent_instruction(self):
        description = agent_source("guideline-judge").description
        assert "PARENT-AGENT INSTRUCTION" in description
        assert "VERBATIM" in description
        assert "How agents are overseen here" in description
        assert "compliance-reviewer" in description
        assert "DESIGN-FIX" in description and "REJUDGE" in description

    def test_it_submits_and_changes_no_file(self):
        body = flat(agent_source("guideline-judge").body())
        assert "invariant guidelines verdicts submit" in body
        assert "invariant guidelines show --phase review --touched" in body
        assert "You change no file of the project" in body

    def test_its_report_names_each_fails_fix_kind(self):
        body = flat(agent_source("guideline-judge").body())
        assert "FIX: design" in body and "FIX: local" in body
        assert "ADR-WORTHY" in body and "OWNER: user" in body
        assert "=== GUIDELINE-JUDGE REPORT ===" in body


class TestTheLanderAndTheArchitect:
    def test_the_lander_asks_whether_a_judge_is_configured(self):
        body = flat(agent_source("compliance-reviewer").body())
        assert "agents.roles.judge" in body
        assert "VERDICT: REJUDGE" in body and "VERDICT: DESIGN-FIX" in body
        assert "you never record a verdict there" in body

    def test_the_landers_parent_loops_the_dispatches(self):
        description = agent_source("compliance-reviewer").description
        assert "guideline-judge" in description
        assert "DESIGN-FIX" in description and "REJUDGE" in description
        assert "feature-architect" in description

    def test_the_architect_takes_a_design_fix(self):
        source = agent_source("feature-architect")
        assert "guideline-judge" in source.description
        body = flat(source.body())
        assert "DESIGN-FIX" in body
        assert "design documents first" in body


# -- this repository adopts it ---------------------------------------------------------------


class TestThisRepository:
    def test_it_arms_the_judge(self):
        manifest = yaml.safe_load((REPO / ".claude" / "invariant.yaml").read_text())
        assert manifest["agents"]["roles"]["judge"] == ["guideline-judge"]

    def test_the_judge_is_installed(self):
        assert (REPO / ".claude" / "agents" / "guideline-judge.md").is_file()

    def test_its_instruction_file_says_the_judged_sentence(self):
        assert JUDGED in (REPO / "CLAUDE.md").read_text(encoding="utf-8")
