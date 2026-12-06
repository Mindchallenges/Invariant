"""ADR-033 increment 9: extends and resolves.

D26, D27 and D28, as rulings 27 and 28 rule them: a map entry's ``extends``
(the plug-ins whose offered slots it draws in, which must be enabled wherever
it is and take it with them when removed) and a build profile's ``resolves``
(the plug-ins it builds without enabling, there only for what a plug-in it
enables requires). The loader and the profile checks refuse each broken
shape with its cause named; the cycle check runs over both keys; the cascade
follows both; an essential plug-in is enabled, never resolved; a plug-in
another requires owes a ``resolved`` removal run wherever its ``absent`` is
owed; an edited ``resolves`` makes its profile edited; the rules page and the
checklist name both keys. A version-3 ruleset without them loads unchanged.
"""

from __future__ import annotations

import pytest
from test_adr_033_plugins_block import (
    STARTER_RULESET,
    entry,
    load,
    refused,
    toy_block,
    v3,
)

from invariant.core import guidelines

TEMPLATE = "tests/removal_test.py::test_{mode}[{plugin}-{profile}]"


def family() -> dict:
    """``shell`` offers a panel, ``card`` extends it and draws there,
    ``badge`` extends ``card`` (a chain), ``lib`` is code ``user`` requires,
    ``tool`` requires ``lib`` too and ``lone`` stands alone."""
    return {
        "owner": "user",
        "host": {"slots": [{"id": "settings", "title": "Settings"}]},
        "removal_test": {"selector": TEMPLATE},
        "build_profiles": [
            {"id": "full", "plugins": ["shell", "card", "badge", "lib", "user", "tool", "lone"]},
            {"id": "lean", "plugins": ["user", "lone"], "resolves": ["lib"]},
        ],
        "map": [
            {"id": "shell", "title": "Shell", "root": "src/shell", "paths": ["src/shell/**"],
             "offers": [{"id": "shell.panel", "title": "Panel"}],
             "contributes": ["settings"]},
            {"id": "card", "title": "Card", "root": "src/card", "paths": ["src/card/**"],
             "extends": ["shell"], "contributes": ["shell.panel"],
             "offers": [{"id": "card.corner", "title": "Corner"}]},
            {"id": "badge", "title": "Badge", "root": "src/badge", "paths": ["src/badge/**"],
             "extends": ["card"], "contributes": ["card.corner"]},
            {"id": "lib", "title": "Lib", "root": "src/lib", "paths": ["src/lib/**"]},
            {"id": "user", "title": "User", "root": "src/user", "paths": ["src/user/**"],
             "requires": ["lib"]},
            {"id": "tool", "title": "Tool", "root": "src/tool", "paths": ["src/tool/**"],
             "requires": ["lib"]},
            {"id": "lone", "title": "Lone", "root": "src/lone", "paths": ["src/lone/**"]},
        ],
    }


def the_map(block: dict | None = None) -> guidelines.PluginMap:
    return load(v3(family() if block is None else block)).plugins


def profile(block: dict, profile_id: str) -> dict:
    return next(p for p in block["build_profiles"] if p["id"] == profile_id)


def keys(runs) -> list[str]:
    return [run.key for run in runs]


# -- the keys load (D26, D27) -----------------------------------------------------------------


class TestTheKeysLoad:
    def test_extends_and_resolves_are_read(self):
        block_map = the_map()
        assert block_map.by_id("card").extends == ("shell",)
        assert block_map.by_id("badge").extends == ("card",)
        lean = next(p for p in block_map.build_profiles if p.id == "lean")
        assert lean.plugins == ("user", "lone") and lean.resolves == ("lib",)

    def test_a_ruleset_without_them_loads_unchanged(self):
        block_map = load(v3(toy_block())).plugins
        assert all(p.extends == () for p in block_map.plugins)
        assert all(p.resolves == () for p in block_map.build_profiles)

    def test_extends_must_be_a_list_of_ids(self):
        block = family()
        entry(block, "card")["extends"] = "shell"
        refused(block, "extends must be a list of plug-in ids, not a bare string")

    def test_resolves_must_be_a_list_of_ids(self):
        block = family()
        profile(block, "lean")["resolves"] = "lib"
        refused(block, "resolves must be a list of plug-in ids")

    def test_a_profile_key_outside_the_shape_is_named(self):
        block = family()
        profile(block, "lean")["resolve"] = ["lib"]
        refused(block, "resolve")


# -- extends refused at load (D26) ----------------------------------------------------------------


class TestExtendsRefused:
    def test_an_extends_naming_no_plugin_is_refused(self):
        block = family()
        entry(block, "card")["extends"] = ["ghost"]
        refused(block, "plug-in card: extends 'ghost', which no plug-in in the map is")

    def test_a_child_drawing_in_none_of_its_parents_slots_is_refused(self):
        block = family()
        entry(block, "card")["contributes"] = ["settings"]
        refused(block, "plug-in card: extends shell but contributes to none of the slots it "
                       "offers (shell.panel)")

    def test_a_parent_offering_no_slot_is_named_so(self):
        block = family()
        entry(block, "badge")["extends"] = ["card", "lone"]
        refused(block, "extends lone but contributes to none of the slots it offers (none)")

    def test_a_self_extension_is_a_cycle_of_one(self):
        block = family()
        entry(block, "card")["extends"] = ["card"]
        entry(block, "card")["contributes"] = ["card.corner"]
        refused(block, "an extends cycle: card extends card")

    def test_a_cycle_through_both_keys_is_refused_naming_each_edge(self):
        block = family()
        entry(block, "shell")["requires"] = ["card"]
        refused(block, "a requires and extends cycle: shell requires card extends shell")

    def test_a_requires_cycle_keeps_its_name(self):
        block = family()
        entry(block, "lib")["requires"] = ["user"]
        refused(block, "a requires cycle: lib requires user requires lib")

    def test_both_keys_may_name_the_same_parent(self):
        block = family()
        entry(block, "card")["requires"] = ["shell"]
        assert the_map(block).by_id("card").requires == ("shell",)


# -- the profile checks (D19 as D26 and D27 amend it, D21) ----------------------------------------


class TestTheProfileChecks:
    def test_enabling_a_child_without_its_parent_is_refused_naming_both(self):
        block = family()
        block["build_profiles"].append({"id": "cards", "plugins": ["card"]})
        refused(block, "profile 'cards' enables card but not shell, which it extends "
                       "(it draws in shell.panel)")

    def test_the_check_holds_along_a_chain(self):
        block = family()
        block["build_profiles"].append({"id": "chain", "plugins": ["shell", "badge"]})
        refused(block, "profile 'chain' enables badge but not card, which it extends")

    def test_every_parent_must_be_enabled(self):
        block = family()
        entry(block, "lone")["offers"] = [{"id": "lone.tray", "title": "Tray"}]
        entry(block, "badge")["extends"] = ["card", "lone"]
        entry(block, "badge")["contributes"] = ["card.corner", "lone.tray"]
        block["build_profiles"].append({"id": "half", "plugins": ["shell", "card", "badge"]})
        refused(block, "profile 'half' enables badge but not lone, which it extends "
                       "(it draws in lone.tray)")

    def test_resolving_the_parent_instead_is_refused(self):
        block = family()
        entry(block, "card")["requires"] = ["shell"]
        block["build_profiles"].append(
            {"id": "inside", "plugins": ["card"], "resolves": ["shell"]})
        refused(block, "profile 'inside' enables card but only resolves shell, which it "
                       "extends (it draws in shell.panel); a parent is enabled, never resolved")

    def test_a_parent_reached_only_through_extends_cannot_be_resolved(self):
        block = family()
        block["build_profiles"].append(
            {"id": "inside", "plugins": ["card"], "resolves": ["shell"]})
        refused(block, "profile 'inside' resolves shell, which nothing it enables requires")

    def test_a_kept_plugins_requirement_must_be_enabled_or_resolved(self):
        block = family()
        profile(block, "lean")["resolves"] = []
        refused(block, "profile 'lean' keeps user but neither enables nor resolves lib, "
                       "which it requires")

    def test_resolving_the_requirement_passes(self):
        lean = next(p for p in the_map().build_profiles if p.id == "lean")
        assert lean.resolves == ("lib",)

    def test_a_resolved_plugins_own_requirement_must_be_kept(self):
        block = family()
        entry(block, "lib")["requires"] = ["lone"]
        profile(block, "lean")["plugins"] = ["user"]
        refused(block, "profile 'lean' keeps lib but neither enables nor resolves lone")

    def test_a_requirement_reached_through_a_resolved_plugin_may_be_resolved(self):
        block = family()
        entry(block, "lib")["requires"] = ["lone"]
        profile(block, "lean")["plugins"] = ["user"]
        profile(block, "lean")["resolves"] = ["lib", "lone"]
        assert the_map(block) is not None

    def test_a_plugin_both_enabled_and_resolved_is_refused(self):
        block = family()
        profile(block, "lean")["resolves"] = ["lib", "lone"]
        refused(block, "profile 'lean' both enables and resolves lone")

    def test_a_resolved_plugin_nothing_requires_is_refused(self):
        block = family()
        profile(block, "lean")["resolves"] = ["lib", "tool"]
        refused(block, "profile 'lean' resolves tool, which nothing it enables requires")

    def test_resolves_naming_no_plugin_is_refused(self):
        block = family()
        profile(block, "lean")["resolves"] = ["lib", "ghost"]
        refused(block, "profile 'lean' resolves plug-in 'ghost', which the map does not")

    def test_all_resolves_nothing(self):
        block = family()
        block["build_profiles"].append({"id": "every", "plugins": "all", "resolves": ["lib"]})
        refused(block, "profile 'every' enables every plug-in, so it has nothing to resolve")

    def test_an_essential_plugin_resolved_is_refused(self):
        block = family()
        entry(block, "lib")["essential"] = {
            "reason": "everything reads it",
            "ruled": {"by": "owner", "date": "2026-12-06", "reason": "ruled"},
        }
        refused(block, "profile 'lean' only resolves lib, which is essential; an essential "
                       "plug-in is enabled in every profile")

    def test_a_resolved_child_asks_nothing_of_its_parent(self):
        block = family()
        entry(block, "lone")["requires"] = ["card"]
        profile(block, "lean")["plugins"] = ["user"]
        block["build_profiles"].append(
            {"id": "quiet", "plugins": ["lone"], "resolves": ["card"]})
        assert the_map(block) is not None

    def test_the_sdk_range_holds_for_a_resolved_plugin(self):
        block = family()
        block["host"]["sdk"] = {"version": "2.0.0"}
        for item in block["map"]:
            item["sdk"] = "^2.0.0"
        entry(block, "lib")["sdk"] = "^1.0.0"
        found = refused(block, "lib's sdk range '^1.0.0' excludes the SDK version 2.0.0")
        assert any("profile 'lean'" in p and "lib's sdk range" in p for p in found), found


# -- the cascade (D26, D28) -----------------------------------------------------------------------


class TestTheCascade:
    def test_dependants_follow_extends_transitively(self):
        assert the_map().dependants_of(["shell"]) == ("card", "badge")

    def test_dependants_follow_both_keys_together(self):
        block = family()
        entry(block, "tool")["requires"] = ["lib", "badge"]
        assert the_map(block).dependants_of(["shell"]) == ("card", "badge", "tool")

    def test_a_resolved_build_leaves_out_its_extenders_and_their_dependants(self):
        block = family()
        entry(block, "tool")["requires"] = ["lib", "badge"]
        assert the_map(block).extenders_of("shell") == ("card", "badge", "tool")
        assert the_map(block).extenders_of("card") == ("badge", "tool")
        assert the_map(block).extenders_of("lib") == ()

    def test_a_change_touching_a_parent_owes_its_childrens_runs(self):
        found = guidelines.removal_owed(the_map(), ["src/shell/view.py"],
                                        sources=("**/*.py",))
        assert found.dependants == ("card", "badge")
        assert keys(found.runs) == [
            "absent:shell", "locked:shell", "absent:card", "locked:card",
            "absent:badge", "locked:badge",
        ]


# -- the resolved run (D28, ruling 28) ------------------------------------------------------------


class TestTheResolvedRun:
    def test_a_plugin_another_requires_owes_resolved_in_the_matrix(self):
        runs = keys(guidelines.removal_matrix(the_map()))
        assert runs[:10] == [
            "absent:shell", "locked:shell", "absent:card", "locked:card",
            "absent:badge", "locked:badge",
            "absent:lib", "locked:lib", "resolved:lib",
            "absent:user",
        ]
        assert [k for k in runs if k.startswith("resolved:")] == ["resolved:lib"]

    def test_a_parent_only_extended_owes_no_resolved_run(self):
        assert "resolved:shell" not in keys(guidelines.removal_matrix(the_map()))

    def test_its_selector_is_filled_with_the_mode(self):
        runs = {run.key: run for run in guidelines.removal_matrix(the_map())}
        assert runs["resolved:lib"].selector == TEMPLATE.format(
            mode="resolved", plugin="lib", profile="")
        assert guidelines.RemovalRun(guidelines.RESOLVED, "lib").key == "resolved:lib"

    def test_an_essential_plugin_owes_no_resolved_run(self):
        block = family()
        entry(block, "lib")["essential"] = {
            "reason": "everything reads it",
            "ruled": {"by": "owner", "date": "2026-12-06", "reason": "ruled"},
        }
        profile(block, "lean")["plugins"] = ["user", "lone", "lib"]
        profile(block, "lean")["resolves"] = []
        assert "resolved:lib" not in keys(guidelines.removal_matrix(the_map(block)))

    def test_it_is_owed_where_absent_is_owed(self):
        touched = guidelines.removal_owed(the_map(), ["src/lib/a.py"], sources=("**/*.py",))
        assert keys(touched.runs) == [
            "absent:lib", "locked:lib", "resolved:lib",
            "absent:user", "locked:user", "absent:tool", "locked:tool",
        ]

    def test_a_dependant_another_requires_owes_it_too(self):
        block = family()
        entry(block, "tool")["requires"] = ["lib", "user"]
        found = guidelines.removal_owed(the_map(block), ["src/lib/a.py"],
                                        sources=("**/*.py",))
        assert "resolved:user" in keys(found.runs)

    def test_touching_a_dependant_alone_owes_no_resolved_run_of_its_requirement(self):
        found = guidelines.removal_owed(the_map(), ["src/user/a.py"], sources=("**/*.py",))
        assert keys(found.runs) == ["absent:user", "locked:user"]


# -- edited profiles (D27) ------------------------------------------------------------------------


class TestEditedProfiles:
    def test_a_changed_resolves_is_an_edit(self):
        block = family()
        entry(block, "lib")["requires"] = ["lone"]
        profile(block, "lean")["plugins"] = ["user"]
        profile(block, "lean")["resolves"] = ["lib", "lone"]
        assert guidelines.edited_profiles(the_map(), the_map(block)) == ("lean",)

    def test_an_unchanged_resolves_is_not(self):
        assert guidelines.edited_profiles(the_map(), the_map()) == ()


# -- rendered (D26, D27, D28) ---------------------------------------------------------------------


class TestRendered:
    @pytest.mark.parametrize("form", ["markdown", "sphinx"])
    def test_the_checklist_names_both_keys(self, form):
        page = guidelines.render_checklist(load(v3(family())), form, source="r.yaml")
        tick = "``" if form == "sphinx" else "`"
        assert f"{tick}card{tick}: Card; paths {tick}src/card/**{tick}; extends {tick}shell{tick}" in page
        assert (f"Build profile {tick}lean{tick}: {tick}user{tick}, {tick}lone{tick}; "
                f"resolves {tick}lib{tick}") in page

    def test_the_rules_page_states_the_resolved_contract(self):
        page = guidelines.render_rule_needs(load(v3(family())), source="r.yaml")
        assert "``resolved``" in page
        assert "registration, slot contributions, offered slots" in page
        assert "the plug-ins that extend it" in page
        assert "dependants through requires and extends" in page
        assert "resolved plug-ins' code is built with their surfaces off" in page

    def test_the_starter_names_resolves_beside_the_profile_keys(self):
        text = STARTER_RULESET.read_text(encoding="utf-8")
        assert "build_profiles: []         # [{id, plugins, resolves, tier}]" in text
