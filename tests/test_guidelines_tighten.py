# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-045 increment 19: a house rule holds again, or harder (DEC_ADR_045_I19B).

``core/guidelines`` says why a rule cannot, ``domains/guidelines.plan_tighten`` plans it,
and ``core/routes`` has the words a request for it is asked with. Beside them what every
ruling's plan has: its warning and its digest, and why a rule's words are not changed.
"""

from __future__ import annotations

import datetime
from dataclasses import replace

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    OCP,
    RULESET,
    SRP,
    USER,
    context,
    parse,
    repo,
)
from test_guidelines_domain import RULESET_REL

from invariant.core import guidelines, routes
from invariant.domains.guidelines import EditRefused, GuidelinesDomain

DAY = datetime.date(2026, 12, 26)
LAYER_RULE = "layers.inner-depends-inward"
OFF = RULESET.replace("    severity: blocker\n", '    severity: "off"  # for now\n', 1)
WARNS = RULESET.replace("    severity: blocker\n", "    severity: warn\n", 1)
MAP_WARNS = RULESET.replace("  owner: user\n  map:", "  owner: user\n  severity: warn\n  map:")

def with_plugins(text: str) -> str:
    return text.replace("version: 2", "version: 3", 1).replace("rules:\n", """\
plugins:
  owner: user
  map:
    - {id: export, title: Export, root: app/export, paths: ["app/export/**"], entry: [app/export/entry.py]}
rules:
""", 1)


def refusal(text: str, target: str, level: str = "blocker"):
    return guidelines.raising_refusal(parse(text), target, level)


class TestWhyNot:
    @pytest.mark.parametrize("text, target, level", [
        (OFF, SRP, "warn"), (OFF, SRP, "blocker"), (WARNS, SRP, "blocker"),
        (MAP_WARNS, "layers", "blocker"),
    ])
    def test_it_can(self, text, target, level):
        assert refusal(text, target, level) is None

    @pytest.mark.parametrize("text, target, level, plain, fix", [
        (RULESET, SRP, "blocker", "The rule stops the work already.", "nothing to record"),
        (RULESET, SRP, "warn", "The rule stops the work already.", "guidelines loosen"),
        (WARNS, SRP, "warn", "The rule only warns already.", "nothing to record"),
        (MAP_WARNS, LAYER_RULE, "blocker",
         "This rule comes from the layer map, and only the whole map is made stricter.",
         "invariant guidelines tighten layers --level blocker"),
        (OFF, "solid.none", "warn", "The house rules have no such rule.", "guidelines show"),
        (RULESET.split("layers:\n")[0] + "rules:\n" + RULESET.split("rules:\n", 1)[1], "layers",
         "warn", "This project has no layer map.", "nothing to tighten"),
    ])
    def test_it_cannot(self, text, target, level, plain, fix):
        said = refusal(text, target, level)
        assert said.plain == plain and fix in said.fix

    def test_a_rule_of_the_plug_ins_is_their_lists(self):
        ruleset = parse(with_plugins(RULESET))
        rule = next(one for one in ruleset.rules if one.plugin_rule is not None)
        for said in (guidelines.raising_refusal(ruleset, rule.id, "blocker"),
                     guidelines.amending_refusal(ruleset, rule)):
            assert said.plain.startswith("This rule comes from the project's list of plug-ins")
            # Nothing it found is asked about, so the list of known findings is no way.
            assert said.fix == "change the plugins block in the ruleset"

    def test_the_older_form_keeps_no_ruling(self):
        old = replace(parse(WARNS), version=1)
        assert "older form" in guidelines.raising_refusal(old, SRP, "blocker").plain
        assert "older form" in guidelines.amending_refusal(old, old.any_rule(SRP)).plain

    def test_a_rule_that_says_itself_what_stops_cannot_only_warn(self):
        ruleset = parse(OFF)
        rule = ruleset.any_rule(SRP)
        says = replace(rule, check=replace(rule.check, outcomes=(("removed", "blocker"),)))
        held = replace(ruleset, paused=(says,))
        said = guidelines.raising_refusal(held, SRP, "warn")
        assert said.plain == (
            "This rule says itself which entries stop the work, so it cannot only warn.")
        assert f"tighten {SRP} --level blocker" in said.fix
        assert guidelines.raising_refusal(held, SRP, "blocker") is None

    def test_words_and_places_are_the_maps_where_it_follows_from_one(self):
        ruleset = parse(RULESET)
        assert guidelines.amending_refusal(ruleset, ruleset.any_rule(SRP)) is None
        said = guidelines.amending_refusal(ruleset, ruleset.any_rule(LAYER_RULE))
        assert "comes from the layer map" in said.plain and "layer map" in said.fix


@pytest.fixture
def domain(repo):
    def over(text: str) -> GuidelinesDomain:
        (repo / RULESET_REL).write_text(text)
        return GuidelinesDomain(context(repo))

    return over


GIVEN = {"by": "owner", "reason": "it is wanted again", "today": DAY}


class TestPlanTighten:
    def test_a_rule_that_is_off_stops_the_work_again_and_every_other_byte_stays(self, domain, repo):
        use = domain(OFF)
        edit = use.plan_tighten(SRP, level="blocker", **GIVEN)
        assert edit.what == f"tighten {SRP} from off to blocker" and edit.asks
        assert edit.about == {"rule": SRP, "title": "Single responsibility", "was": "off",
                              "level": "blocker"}
        assert edit.warning is None
        use.write_edit(edit)
        text = (repo / RULESET_REL).read_text()
        assert "    severity: blocker  # for now\n" in text
        rule = parse(text).by_id(SRP)
        assert rule.ruled == guidelines.Ruling("owner", "2026-12-26", "it is wanted again")
        assert set(OFF.splitlines()) - set(text.splitlines()) == {'    severity: "off"  # for now'}

    def test_the_map_and_the_record_it_was_signed_with(self, domain):
        edit = domain(MAP_WARNS).plan_tighten("layers", level="blocker", signed="sr-abcdefabcdef",
                                              **GIVEN)
        held = yaml.safe_load(edit.after)["layers"]
        assert held["severity"] == "blocker" and held["ruled"]["signed"] == "sr-abcdefabcdef"
        assert edit.about == {"map": "layers", "was": "warn", "level": "blocker"}

    @pytest.mark.parametrize("target, level, why", [
        (SRP, "off", "raised to"), (OCP, "blocker", "already at blocker"),
        (LAYER_RULE, "blocker", "the layer map"), ("no.rule", "warn", "no guideline"),
    ])
    def test_it_refuses(self, domain, target, level, why):
        with pytest.raises(EditRefused, match=why):
            domain(OFF).plan_tighten(target, level=level, **GIVEN)

    def test_it_needs_a_name_and_a_reason(self, domain):
        with pytest.raises(EditRefused, match="--by and --reason"):
            domain(OFF).plan_tighten(SRP, level="warn", **{**GIVEN, "reason": " "})


class TestEveryPlan:
    def test_only_a_removal_has_something_that_can_go_wrong(self, domain):
        use = domain(OFF)
        assert use.plan_retire(OCP, **GIVEN).warning == guidelines.REMOVING == (
            "No work is held to this rule any more.")
        assert use.plan_loosen(OCP, level="warn", **GIVEN).warning is None

    def test_its_digest_is_over_the_rules_the_act_and_the_ruling(self, domain):
        def digest(text=OFF, level="blocker", **over):
            return domain(text).plan_tighten(SRP, level=level, **{**GIVEN, **over}).digest()

        one = digest()
        assert one == digest() and len(one) == 64
        others = [digest(level="warn"), digest(OFF + "# another hand\n"), digest(by="Ada"),
                  digest(reason="why"), digest(today=datetime.date(2026, 12, 27))]
        assert len({one, *others}) == 6


class TestTheWords:
    @pytest.mark.parametrize("about, deed, line", [
        ({"rule": SRP, "level": "blocker"}, "hold", f"{SRP} --level blocker"),
        ({"rule": SRP, "level": "warn"}, "hold-warn", f"{SRP} --level warn"),
        ({"map": "layers", "level": "blocker"}, "layers-hold", "layers --level blocker"),
        ({"map": "layers", "level": "warn"}, "layers-hold-warn", "layers --level warn"),
    ])
    def test_a_request_for_it_is_asked_in_its_own(self, about, deed, line):
        said = routes.taken_by("guidelines tighten", about)
        assert said is routes.DEEDS[deed] and said.id == deed
        assert said.skips == "Nothing. It asks more than until now."
        assert routes.at_a_terminal("guidelines tighten", about, who="Ada", reason="r") == (
            f"invariant guidelines tighten {line} --by Ada --reason r")

    def test_it_is_no_way_past_a_block(self):
        assert not {"hold", "hold-warn"} & {way.id for way in routes.ROUTES}
        assert routes.taken_by("guidelines tighten", {}) is None

    def test_the_line_is_spelled_once(self):
        assert routes.raised_line(SRP) == (
            f"invariant guidelines tighten {SRP} --level blocker --by <who> --reason <why>")


def test_setting_a_severity_goes_either_way():
    up = guidelines.set_severity(OFF, USER, rule=SRP, to="blocker").text
    down = guidelines.set_severity(up, USER, rule=SRP, to="off").text
    assert parse(up).by_id(SRP).severity == "blocker" and parse(down).any_rule(SRP).severity == "off"
