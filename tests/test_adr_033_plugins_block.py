"""ADR-033 increment 1: ruleset version 3, the plugins block, the judgement rule.

D1: the ``plugins`` block is version 3's; version 2 loads unchanged with no
map, and ``plugins`` in an older file is an unknown key named as a version-3
key. D2, D11 to D13, D17, D19 to D23: the block's schema, validated at load
and refused with the cause named. The starter carries the judgement rule
``plugins.features-are-plugins`` and the empty block; ``guidelines adopt``
copies both into a version-2 project and changes nothing on a second run
(ADR-032 D8). The rules page renders the map. DEC_ADR_033_I1 records the
design readings.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from test_adr_018_starter import SRC
from test_adr_032_user_rules import RULESET as V2_RULESET
from test_adr_032_user_rules import (  # noqa: F401 - fixtures are used by name
    no_terminal,
    repo,
    run,
    terminal,
    tree_bytes,
)
from test_guidelines_domain import RULESET_REL

from invariant.adapters import get_adapter
from invariant.core import guidelines
from invariant.core.guidelines import RulesetError, parse
from invariant.core.manifest import Manifest
from invariant.core.rules import all_rules
from invariant.domains import docs as docs_domain
from invariant.domains.guidelines import GuidelinesDomain

REGISTERED = frozenset(spec.id for spec in all_rules())
SCAFFOLD = Path(guidelines.__file__).resolve().parent.parent / "data" / "scaffold"
STARTER_RULESET = SCAFFOLD / "guidelines" / "ruleset.yaml"
RULE = "plugins.features-are-plugins"
VOCABULARY = [
    "network", "storage", "files", "purchases", "notifications", "location", "camera",
    "microphone",
]
STATEMENT = (
    "Every feature a change adds or edits (a screen, a tool, a command, an in-screen "
    "feature) and every cross-cutting domain style is a plug-in in the ruleset's plugins "
    "map: it brings its own screens, settings, words, entitlements and tests, reaches the "
    "host only through the SDK surface, reaches another plug-in only through a declared "
    "requirement or a slot, and can be removed without breaking the build or the tests."
)
FIX = (
    "Fix: move the feature's files under its own plug-in paths, register it at the "
    "composition root and in the registries, and replace each direct reference with a "
    "slot contribution or a declared requirement."
)
RULED = {"by": "owner", "date": "2026-11-24", "reason": "the host cannot start without it"}


def toy_block() -> dict:
    """A plugins block with three plug-ins: a base, a feature needing it, and an
    external licence provider."""
    return {
        "owner": "user",
        "severity": "blocker",
        "evidence": "imports",
        "host": {
            "composition_root": ["src/app/main.py"],
            "sdk": {"surface": ["src/sdk/**"], "version": "1.4.0", "compat_test": None},
            "ports": {"entitlements": ["src/sdk/licence.py"], "flags": []},
            "slots": [{"id": "settings", "title": "Settings"},
                      {"id": "navigation", "title": "Navigation"}],
        },
        "kit": {"tests": ["tests"]},
        "namespaces": [{"kind": "settings", "in": ["settings/*.yaml"],
                        "key": r"^(?P<key>[\w.-]+):"}],
        "separator": ".",
        "registries": {
            "presence": {"path": "src/app/plugins.txt", "entry": r"^(?P<id>[a-z0-9-]+)$"},
            "tiers": {"path": None, "entry": None},
        },
        "capabilities": list(VOCABULARY),
        "capability_surfaces": {"network": ["src/sdk/net/**"]},
        "tiers": [
            {"id": "free", "grants": []},
            {"id": "pro", "grants": ["example-feature.use"]},
        ],
        "build_profiles": [
            {"id": "lite", "plugins": ["example-base"], "tier": "free"},
            {"id": "full", "plugins": ["example-base", "example-feature"], "tier": "pro"},
        ],
        "removal_test": {"selector": "tests/removal_test.py::test_{mode}[{plugin}]"},
        "map": [
            {
                "id": "example-base",
                "title": "Example base",
                "root": "src/features/example-base",
                "paths": ["src/features/example-base/**"],
                "entry": ["src/features/example-base/plugin.py"],
                "sdk": ">=1.0.0 <2.0.0",
                "offers": [{"id": "example-base.panel", "title": "Base panel"}],
                "contributes": ["settings"],
                "data": {"on_remove": "dormant", "on_lock": "none"},
                "essential": {"reason": "the host cannot start without it", "ruled": RULED},
            },
            {
                "id": "example-feature",
                "title": "Example feature",
                "root": "src/features/example-feature",
                "paths": ["src/features/example-feature/**", "tests/example-feature/**"],
                "entry": ["src/features/example-feature/plugin.py"],
                "surface": ["src/features/example-feature/api/**"],
                "requires": ["example-base"],
                "sdk": "^1.2.0",
                "entitlements": ["example-feature.use"],
                "capabilities": ["storage"],
                "contributes": ["navigation", "example-base.panel"],
                "removal_test": {"selector": "tests/feature_removal.py::{mode}::{plugin}"},
            },
            {
                "id": "example-licences",
                "title": "Example licence provider",
                "source": {"package": "example-licences", "version": "~2.1.0"},
                "sdk": ">=1.0.0",
                "capabilities": ["purchases", "network"],
                "approved": {"capabilities": ["purchases", "network"], "ruled": RULED},
            },
        ],
    }


def v3(block: dict | None, **top) -> str:
    raw = {"version": 3, "sections": [{"id": "s", "title": "S"}], "rules": [], **top}
    if block is not None:
        raw["plugins"] = block
    return yaml.safe_dump(raw, sort_keys=False)


def load(text: str):
    return parse(text, registered=REGISTERED)


def problems(text: str) -> tuple[str, ...]:
    with pytest.raises(RulesetError) as caught:
        load(text)
    return caught.value.problems


def entry(block: dict, plugin_id: str) -> dict:
    return next(e for e in block["map"] if e["id"] == plugin_id)


def refused(block: dict, *said: str) -> tuple[str, ...]:
    found = problems(v3(block))
    for words in said:
        assert any(words in p for p in found), (words, found)
    return found


# -- versions (D1) ------------------------------------------------------------------------------


class TestVersions:
    def test_version_3_is_read(self):
        assert 3 in guidelines.RULESET_VERSIONS
        assert guidelines.RULESET_VERSION == 3

    def test_a_version_2_ruleset_loads_unchanged_with_no_map(self):
        ruleset = load(V2_RULESET)
        assert ruleset.version == 2 and ruleset.plugins is None
        assert ruleset.layers is not None

    def test_plugins_in_a_version_2_file_is_named_a_version_3_key(self):
        text = yaml.safe_dump({"version": 2, "sections": [], "rules": [],
                               "plugins": {"map": []}}, sort_keys=False)
        found = problems(text)
        assert any("plugins" in p and "version 3" in p and "set version: 3" in p
                   for p in found), found

    def test_a_version_2_key_in_a_version_1_file_is_still_named_as_such(self):
        text = yaml.safe_dump({"version": 1, "sections": [], "rules": [],
                               "catalogue": "patterns.yaml"}, sort_keys=False)
        found = problems(text)
        assert any("catalogue" in p and "version 2" in p for p in found), found

    def test_a_version_this_build_does_not_read_is_refused_by_its_version_alone(self):
        found = problems("version: 4\nsections: []\nrules: []\nplugins: {}\nshiny: true\n")
        assert len(found) == 1, found
        assert "version 4" in found[0] and "1, 2 and 3" in found[0]

    def test_version_3_reads_the_version_2_keys(self):
        text = yaml.safe_dump({
            "version": 3, "sections": [], "rules": [],
            "layers": {"map": [{"id": "a", "title": "A", "paths": []}],
                       "severity": "off"},
        }, sort_keys=False)
        ruleset = load(text)
        assert ruleset.layers is not None and ruleset.layers.severity == "off"
        assert ruleset.plugins is None


# -- the toy ruleset (the deliverable) ------------------------------------------------------------


class TestTheToyLoads:
    def test_three_plug_ins_load(self):
        ruleset = load(v3(toy_block()))
        block = ruleset.plugins
        assert [p.id for p in block.plugins] == [
            "example-base", "example-feature", "example-licences",
        ]
        # The tier registry is not named, so increment 3 derives no rule for it;
        # the removal selector names no {profile}, so increment 4 fills no
        # build profile's run.
        assert ruleset.notes == (
            "no tier registry is named, so plugins.tier-registry is not derived",
            ("plugins.removal_test.selector names no {profile}, so no build profile "
             "has a removal run of its own"),
        )

    def test_the_block_is_read_into_its_model(self):
        block = load(v3(toy_block())).plugins
        assert (block.owner, block.severity, block.evidence, block.separator) == (
            "user", "blocker", "imports", ".",
        )
        assert block.host.composition_root == ("src/app/main.py",)
        assert block.host.sdk_surface == ("src/sdk/**",)
        assert str(block.host.sdk_version) == "1.4.0"
        assert [s.id for s in block.host.slots] == ["settings", "navigation"]
        assert block.kit == (("tests", ("tests",)),)
        assert block.capabilities == tuple(VOCABULARY)
        assert block.capability_surfaces == (("network", ("src/sdk/net/**",)),)
        assert [t.id for t in block.tier_bundles] == ["free", "pro"]
        assert block.tier_bundles[1].grants == ("example-feature.use",)
        assert [p.id for p in block.build_profiles] == ["lite", "full"]
        assert block.removal_selector == "tests/removal_test.py::test_{mode}[{plugin}]"
        assert [r.entry for r in block.registry("presence")] == [r"^(?P<id>[a-z0-9-]+)$"]
        assert block.registry("tiers") == ()
        assert block.namespaces[0].kind == "settings"

    def test_each_entry_is_read(self):
        block = load(v3(toy_block())).plugins
        base, feature, licences = block.plugins
        assert base.essential is not None and base.essential.ruled.by == "owner"
        assert [s.id for s in base.offers] == ["example-base.panel"]
        assert (base.data.on_remove, base.data.on_lock) == ("dormant", "none")
        assert feature.requires == ("example-base",)
        assert feature.entitlements == ("example-feature.use",)
        assert feature.removal_test == "tests/feature_removal.py::{mode}::{plugin}"
        assert feature.data.on_remove == "dormant"
        assert licences.source.package == "example-licences"
        assert licences.paths == () and licences.root is None
        assert licences.approved.capabilities == ("purchases", "network")
        assert block.by_id("example-feature") is feature
        assert block.by_id("nothing") is None

    def test_a_requirement_chain_without_a_cycle_loads(self):
        block = toy_block()
        block["map"].append({"id": "example-extra", "title": "Extra", "root": "src/x",
                             "paths": ["src/x/**"], "requires": ["example-feature"],
                             "sdk": ">=1.0.0"})
        assert load(v3(block)).plugins.by_id("example-extra") is not None

    def test_paused_block_loads(self):
        block = toy_block()
        block["severity"] = "off"
        assert load(v3(block)).plugins.severity == "off"


class TestTheEmptyBlock:
    def test_an_empty_map_derives_nothing_and_is_noted(self):
        ruleset = load(v3({"map": []}))
        assert ruleset.plugins.plugins == ()
        assert ruleset.notes == ("the plugins map names no plug-in",)
        assert ruleset.rules == ()

    def test_the_defaults_of_an_absent_key(self):
        block = load(v3({"map": []})).plugins
        assert (block.owner, block.severity, block.evidence, block.separator) == (
            "project", "blocker", "imports", ".",
        )
        assert block.host.sdk_version is None and block.removal_selector is None
        assert block.kit == () and block.capabilities == ()

    def test_a_block_with_no_map_is_refused(self):
        assert any("missing map" in p for p in problems(v3({"owner": "user"})))

    def test_a_block_that_is_not_a_mapping_is_refused(self):
        assert any("plugins must be a mapping" in p for p in problems(v3([])))  # type: ignore[arg-type]

    def test_a_map_that_is_not_a_list_is_refused(self):
        assert any("map must be a list" in p for p in problems(v3({"map": {}})))


# -- refused with the cause named (the deliverable) -------------------------------------------------


class TestRequires:
    def test_a_cycle_is_refused_naming_it_in_order(self):
        block = toy_block()
        entry(block, "example-base")["requires"] = ["example-feature"]
        entry(block, "example-base").pop("essential")
        found = refused(block, "requires cycle")
        assert any(
            "example-base requires example-feature requires example-base" in p
            for p in found
        ), found

    def test_a_self_requirement_is_a_cycle_of_one(self):
        block = toy_block()
        entry(block, "example-feature")["requires"] = ["example-feature"]
        refused(block, "example-feature requires example-feature")

    def test_a_requirement_naming_no_plug_in_is_refused(self):
        block = toy_block()
        entry(block, "example-feature")["requires"] = ["example-nothing"]
        refused(block, "requires 'example-nothing', which no plug-in in the map is")


class TestSlots:
    def test_a_contribution_to_an_unknown_slot_is_refused(self):
        block = toy_block()
        entry(block, "example-feature")["contributes"] = ["toolbar"]
        refused(block, "contributes to slot 'toolbar', which neither the host nor any plug-in")

    def test_an_offered_slot_must_carry_the_plug_in_id(self):
        block = toy_block()
        entry(block, "example-base")["offers"] = [{"id": "panel", "title": "Panel"}]
        entry(block, "example-feature")["contributes"] = ["panel"]
        refused(block, "offers slot 'panel', which is not namespaced")

    def test_a_host_slot_declared_twice_is_refused(self):
        block = toy_block()
        block["host"]["slots"].append({"id": "settings", "title": "Again"})
        refused(block, "slot 'settings' is declared twice")


class TestEntitlementsAndTiers:
    def test_an_entitlement_no_tier_grants_is_refused(self):
        block = toy_block()
        block["tiers"][1]["grants"] = []
        refused(block, "entitlement 'example-feature.use', which no tier grants")

    def test_runtime_only_lets_an_ungranted_entitlement_load(self):
        block = toy_block()
        block["tiers"][1]["grants"] = []
        block["build_profiles"][1]["tier"] = "free"
        entry(block, "example-feature")["runtime_only"] = True
        assert load(v3(block)).plugins.by_id("example-feature").runtime_only is True

    def test_an_entitlement_must_carry_the_plug_in_id(self):
        block = toy_block()
        entry(block, "example-feature")["entitlements"] = ["use"]
        block["tiers"][1]["grants"] = ["use"]
        refused(block, "entitlement 'use' is not namespaced")

    def test_a_tier_granting_an_entitlement_no_plug_in_declares_is_refused(self):
        block = toy_block()
        block["tiers"][0]["grants"] = ["example-base.ghost"]
        refused(block, "grants 'example-base.ghost', which no plug-in declares")

    def test_a_tier_declared_twice_is_refused(self):
        block = toy_block()
        block["tiers"].append({"id": "free", "grants": []})
        refused(block, "tier 'free' is declared twice")


class TestBuildProfiles:
    def test_a_profile_keeping_a_plug_in_but_not_its_requirement_is_refused(self):
        block = toy_block()
        entry(block, "example-base").pop("essential")
        block["build_profiles"][1]["plugins"] = ["example-feature"]
        refused(block, "keeps example-feature but neither enables nor resolves example-base, "
                       "which it requires")

    def test_a_profile_leaving_out_an_essential_plug_in_is_refused(self):
        block = toy_block()
        block["build_profiles"].append({"id": "bare", "plugins": [], "tier": "free"})
        refused(block, "leaves out example-base, which is essential")

    def test_a_range_excluding_the_sdk_is_refused(self):
        block = toy_block()
        block["host"]["sdk"]["version"] = "2.0.0"
        entry(block, "example-licences")["sdk"] = ">=1.0.0 <3.0.0"
        found = refused(block, "example-feature's sdk range '^1.2.0' excludes the SDK version 2.0.0")
        assert any("profile 'full'" in p for p in found), found

    def test_a_plug_in_with_no_range_in_a_profile_is_refused_when_the_sdk_is_versioned(self):
        block = toy_block()
        entry(block, "example-feature").pop("sdk")
        refused(block, "example-feature names no sdk range")

    def test_no_sdk_version_checks_no_range(self):
        block = toy_block()
        block["host"]["sdk"]["version"] = None
        entry(block, "example-feature").pop("sdk")
        assert load(v3(block)).plugins.host.sdk_version is None

    def test_an_unknown_plug_in_or_tier_is_refused(self):
        block = toy_block()
        block["build_profiles"].append({"id": "odd", "plugins": ["example-base", "ghost"],
                                        "tier": "gold"})
        refused(block, "names plug-in 'ghost'", "names tier 'gold'")

    @pytest.mark.parametrize("implied", ["all", "none"])
    def test_an_implied_profile_may_not_be_redeclared(self, implied):
        block = toy_block()
        block["build_profiles"].append({"id": implied, "plugins": "all"})
        refused(block, f"profile '{implied}' is implied")

    def test_all_and_an_absent_tier_load(self):
        block = toy_block()
        block["build_profiles"].append({"id": "every", "plugins": "all"})
        profile = load(v3(block)).plugins.build_profiles[-1]
        assert (profile.plugins, profile.tier_id) == (None, None)

    def test_plugins_must_be_a_list_or_all(self):
        block = toy_block()
        block["build_profiles"].append({"id": "odd", "plugins": "some"})
        refused(block, "plugins must be a list of plug-in ids or all")


class TestEssential:
    def test_essential_needs_its_reason_and_ruling(self):
        block = toy_block()
        entry(block, "example-base")["essential"] = {"reason": "core"}
        refused(block, "essential: missing ruled")

    def test_essential_with_entitlements_is_refused(self):
        block = toy_block()
        entry(block, "example-base")["entitlements"] = ["example-base.use"]
        block["tiers"][1]["grants"].append("example-base.use")
        refused(block, "example-base is essential and names entitlements")

    def test_essential_must_be_a_mapping(self):
        block = toy_block()
        entry(block, "example-base")["essential"] = True
        refused(block, "essential must be a mapping with reason and ruled")


class TestExternal:
    @pytest.mark.parametrize("key", ["root", "paths", "exclude", "kit_skip"])
    def test_an_external_entry_has_no_paths_or_kit(self, key):
        block = toy_block()
        entry(block, "example-licences")[key] = ["x"] if key != "root" else "x"
        refused(block, f"example-licences is external, so it has no {key}")

    def test_a_source_needs_package_and_a_range(self):
        block = toy_block()
        entry(block, "example-licences")["source"] = {"package": "example-licences",
                                                      "version": "two"}
        refused(block, "source version 'two' is not a semantic version range")

    def test_approved_belongs_to_an_external_entry(self):
        block = toy_block()
        entry(block, "example-feature")["approved"] = {"capabilities": [], "ruled": RULED}
        refused(block, "approved belongs to an external plug-in")

    @pytest.mark.parametrize(
        ("value", "said"),
        [
            ("yes", "approved must be a mapping with capabilities and ruled"),
            ({"capabilities": ["network"]}, "missing ruled; only the user approves"),
        ],
    )
    def test_a_malformed_approval_is_refused(self, value, said):
        block = toy_block()
        entry(block, "example-licences")["approved"] = value
        refused(block, said)

    def test_an_offered_slot_the_host_declares_too_is_declared_twice(self):
        block = toy_block()
        block["separator"] = "-"
        block["host"]["slots"].append({"id": "example-base-panel", "title": "Host panel"})
        entry(block, "example-base")["offers"] = [{"id": "example-base-panel", "title": "P"}]
        refused(block, "slot 'example-base-panel' is declared twice")

    def test_an_in_repo_entry_needs_root_and_paths(self):
        block = toy_block()
        entry(block, "example-feature").pop("root")
        entry(block, "example-feature")["paths"] = []
        refused(block, "example-feature: missing root", "example-feature: paths names nothing")


class TestCapabilities:
    def test_a_capability_outside_the_vocabulary_is_refused(self):
        block = toy_block()
        entry(block, "example-feature")["capabilities"] = ["telepathy"]
        refused(block, "capability 'telepathy', which the block's capabilities do not name")

    def test_a_capability_surface_outside_the_vocabulary_is_refused(self):
        block = toy_block()
        block["capability_surfaces"] = {"telepathy": ["src/sdk/mind/**"]}
        refused(block, "capability_surfaces names 'telepathy'")

    def test_an_approval_outside_the_vocabulary_is_refused(self):
        block = toy_block()
        entry(block, "example-licences")["approved"]["capabilities"] = ["telepathy"]
        refused(block, "capability 'telepathy'")


class TestRanges:
    @pytest.mark.parametrize("text", ["1.0", "x", ">= 1.0.0", "^1", "1.0.0 || ", ""])
    def test_a_range_that_does_not_parse_is_refused(self, text):
        block = toy_block()
        entry(block, "example-feature")["sdk"] = text
        refused(block, "is not a semantic version range")

    def test_an_sdk_version_that_does_not_parse_is_refused(self):
        block = toy_block()
        block["host"]["sdk"]["version"] = "v1"
        refused(block, "host sdk version 'v1' is not a semantic version")


class TestSemver:
    @pytest.mark.parametrize(
        ("text", "version", "admitted"),
        [
            (">=1.0.0 <2.0.0", "1.9.9", True),
            (">=1.0.0 <2.0.0", "2.0.0", False),
            ("^1.2.0", "1.9.0", True),
            ("^1.2.0", "1.1.9", False),
            ("^0.2.3", "0.2.9", True),
            ("^0.2.3", "0.3.0", False),
            ("^0.0.3", "0.0.4", False),
            ("~1.2.3", "1.2.9", True),
            ("~1.2.3", "1.3.0", False),
            ("1.2.3", "1.2.3", True),
            ("=1.2.3", "1.2.4", False),
            (">1.2.3", "1.2.3", False),
            ("<=1.2.3", "1.2.3", True),
            ("*", "9.9.9", True),
            ("<1.0.0 || >=3.0.0", "3.1.0", True),
            ("<1.0.0 || >=3.0.0", "2.0.0", False),
            (">=1.0.0-alpha", "1.0.0-beta", True),
            ("<1.0.0", "1.0.0-rc.1", True),
            (">1.0.0-rc.1", "1.0.0-rc.10", True),
            (">1.0.0-alpha.1", "1.0.0-alpha", False),
            (">1.0.0-1", "1.0.0-a", True),
        ],
    )
    def test_ranges_admit_as_semver_orders(self, text, version, admitted):
        parsed = guidelines.semver_range(text)
        assert parsed is not None
        assert parsed.admits(guidelines.semver(version)) is admitted

    @pytest.mark.parametrize("text", ["1.2", "01.2.3", "1.2.3-", "1.2.3+build", "a.b.c"])
    def test_a_malformed_version_is_none(self, text):
        assert guidelines.semver(text) is None

    def test_a_version_prints_as_written(self):
        assert str(guidelines.semver("1.2.3-rc.1")) == "1.2.3-rc.1"


class TestIdsAndShapes:
    @pytest.mark.parametrize("bad", ["Example", "a_b", "-a", "a-", "a--b", "", 3])
    def test_a_plug_in_id_is_lowercase_digits_and_hyphens(self, bad):
        block = toy_block()
        block["map"].append({"id": bad, "title": "Odd", "root": "x", "paths": ["x/**"]})
        refused(block, "id must be lowercase letters and digits")

    def test_a_plug_in_declared_twice_is_refused(self):
        block = toy_block()
        block["map"].append(dict(entry(block, "example-feature")))
        refused(block, "plug-in 'example-feature' is declared twice")

    def test_an_unknown_entry_key_is_refused(self):
        block = toy_block()
        entry(block, "example-feature")["shiny"] = True
        refused(block, "unknown key(s) in plugins map 'example-feature': shiny")

    def test_an_unknown_block_key_is_refused(self):
        block = toy_block()
        block["profiles"] = []
        refused(block, "unknown key(s) in plugins: profiles")

    @pytest.mark.parametrize(
        ("path", "value", "said"),
        [
            (("severity",), "loud", "severity 'loud'"),
            (("evidence",), "vibes", "evidence 'vibes'"),
            (("owner",), "team", "owner 'team'"),
            (("separator",), " ", "separator must be a non-empty string with no whitespace"),
            (("host",), [], "host must be a mapping"),
            (("host", "sdk"), [], "host sdk must be a mapping"),
            (("host", "ports"), "x", "host ports must be a mapping"),
            (("host", "composition_root"), "src/app/main.py", "not a bare string"),
            (("kit",), [], "kit must be a mapping of part names to globs"),
            (("kit",), {"Tests": ["x"]}, "kit part 'Tests'"),
            (("namespaces",), [{"kind": "words", "in": ["w/*"], "key": "(?P<word>x)"}],
             "named group key"),
            (("namespaces",), [{"kind": "words", "in": ["w/*"], "key": "("}],
             "is not a regular expression"),
            (("namespaces",), {}, "namespaces must be a list"),
            (("registries",), [], "registries must be a mapping"),
            (("registries", "presence"), {"path": "a.txt", "entry": None},
             "presence registry names a path and no entry"),
            (("registries", "presence"), {"path": "a.txt", "entry": "(?P<name>x)"},
             "named group id"),
            (("registries", "tiers"), "a.txt", "tiers registry must be a mapping"),
            (("registries", "shiny"), {"path": None, "entry": None}, "unknown key(s)"),
            (("capabilities",), ["network", "network"], "capability 'network' is named twice"),
            (("capability_surfaces",), [], "capability_surfaces must be a mapping"),
            (("tiers",), {}, "tiers must be a list"),
            (("build_profiles",), {}, "build_profiles must be a list"),
            (("removal_test",), {"selector": "run {plugin}"}, "names no {mode}"),
            (("removal_test",), {"selector": "run {plugin} {mode} {user}"},
             "names {user}"),
            (("removal_test",), {"selector": "run {plugin"}, "is not a selector template"),
            (("removal_test",), "x", "removal_test must be a mapping with selector"),
            (("removal_test",), {"selector": ""}, "selector must be a test selector template"),
            (("capabilities",), [3], "capabilities must be a list of capability names"),
            (("host", "slots"), ["x"], "must be a mapping with id and title"),
            (("host", "slots"), "x", "slots must be a list of {id, title}"),
            (("namespaces",), ["x"], "must be a mapping with kind, in and key"),
            (("namespaces",), [{"kind": "w", "in": ["a"], "key": "(?P<key>a)"},
                               {"kind": "w", "in": ["b"], "key": "(?P<key>b)"}],
             "kind 'w' is declared twice"),
            (("namespaces",), [{"kind": "w", "in": ["a"], "key": ""}],
             "must be a regular expression with a named group key"),
            (("registries", "presence"), {"path": "src/*.txt", "entry": "(?P<id>x)"},
             "must name one file inside the project"),
            (("registries", "presence"), {"path": None, "entry": "(?P<id>x)"},
             "names an entry and no path"),
            (("tiers",), ["x"], "must be a mapping with id and grants"),
            (("tiers",), [{"id": "Bad", "grants": []}], "id must be lowercase"),
            (("build_profiles",), ["x"], "must be a mapping with id, plugins, resolves and tier"),
            (("build_profiles",), [{"id": "p", "plugins": "all", "tier": 3}],
             "tier must be a tier id"),
            (("build_profiles",), [{"id": "Bad", "plugins": "all"}], "id must be lowercase"),
            (("build_profiles",), [{"id": "p", "plugins": "all"}, {"id": "p", "plugins": "all"}],
             "profile 'p' is declared twice"),
        ],
    )
    def test_a_malformed_key_is_refused(self, path, value, said):
        block = toy_block()
        node = block
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        refused(block, said)

    @pytest.mark.parametrize(
        ("key", "value", "said"),
        [
            ("title", "", "title must be a non-empty string"),
            ("data", {"on_remove": "delete"}, "on_remove 'delete'"),
            ("data", [], "data must be a mapping"),
            ("removal_test", {"selector": "x"}, "names no {plugin}"),
            ("kit_skip", ["tests"], "kit_skip needs the entry's ruled"),
            ("offers", [{"id": "example-feature.x"}], "missing title"),
            ("offers", "x", "offers must be a list"),
            ("runtime_only", "yes", "runtime_only must be true or false"),
            ("requires", "example-base", "not a bare string"),
            ("entry", ["../outside.py"], "not a project-relative path glob"),
            ("root", "src/*", "must name one folder inside the project"),
            ("capabilities", [3], "capabilities must be a list of capability names"),
        ],
    )
    def test_a_malformed_entry_key_is_refused(self, key, value, said):
        block = toy_block()
        entry(block, "example-feature")[key] = value
        refused(block, said)

    def test_kit_skip_with_a_ruling_and_a_known_part_loads(self):
        block = toy_block()
        entry(block, "example-feature")["kit_skip"] = ["tests"]
        entry(block, "example-feature")["ruled"] = RULED
        assert load(v3(block)).plugins.by_id("example-feature").kit_skip == ("tests",)

    def test_kit_skip_naming_no_part_is_refused(self):
        block = toy_block()
        entry(block, "example-feature")["kit_skip"] = ["screens"]
        entry(block, "example-feature")["ruled"] = RULED
        refused(block, "kit_skip names 'screens', which is no kit part")

    def test_an_entry_that_is_not_a_mapping_is_refused(self):
        block = toy_block()
        block["map"].append("example")
        refused(block, "plugins map[4] must be a mapping")

    def test_a_source_that_is_not_a_mapping_is_refused(self):
        block = toy_block()
        entry(block, "example-licences")["source"] = "example-licences"
        refused(block, "source must be a mapping with package and version")


class TestCompositionRoot:
    def test_a_composition_root_file_inside_a_plug_in_is_refused(self):
        block = toy_block()
        block["host"]["composition_root"] = ["src/features/example-feature/plugin.py"]
        refused(block, "composition root src/features/example-feature/plugin.py is inside "
                       "plug-in example-feature")

    def test_a_file_excluded_from_the_plug_in_is_host_code(self):
        block = toy_block()
        block["host"]["composition_root"] = ["src/features/example-feature/main.py"]
        entry(block, "example-feature")["exclude"] = ["src/features/example-feature/main.py"]
        assert load(v3(block)).plugins.host.composition_root == (
            "src/features/example-feature/main.py",
        )

    def test_a_globbed_root_is_left_to_the_derived_rules(self):
        block = toy_block()
        block["host"]["composition_root"] = ["src/features/*/plugin.py"]
        assert load(v3(block)).plugins is not None


# -- the rendered pages ------------------------------------------------------------------------------


class TestRendered:
    def test_the_rules_page_renders_the_map(self):
        ruleset = load(v3(toy_block()))
        page = guidelines.render_rule_needs(ruleset, source="docs/guidelines/ruleset.yaml")
        assert "Plug-in map" in page
        assert "``example-feature``: Example feature" in page
        assert "requires ``example-base``" in page
        assert "``example-licences`` 2.1.0 range ``~2.1.0``" not in page
        assert "package ``example-licences`` (``~2.1.0``)" in page
        assert "Composition root: ``src/app/main.py``" in page
        assert "SDK surface: ``src/sdk/**``; version 1.4.0" in page
        assert "Tier ``pro`` grants ``example-feature.use``" in page
        assert "Build profile ``lite``: ``example-base``; tier ``free``" in page
        assert "essential" in page

    def test_an_empty_map_says_so(self):
        ruleset = load(v3({"map": []}))
        page = guidelines.render_checklist(ruleset, "markdown", source="r.yaml")
        assert "## Plug-in map" in page
        assert "The plugins map names no plug-in yet" in page

    def test_no_block_no_section(self):
        page = guidelines.render_checklist(load(V2_RULESET), "sphinx", source="r.yaml")
        assert "Plug-in map" not in page

    def test_a_profile_of_every_plug_in_with_no_tier(self):
        block = toy_block()
        block["build_profiles"] = [{"id": "every", "plugins": "all"}]
        page = guidelines.render_checklist(load(v3(block)), "sphinx", source="r.yaml")
        assert "Build profile ``every``: every plug-in" in page


# -- the starter (D2, D8) -----------------------------------------------------------------------------


@pytest.fixture
def started(tmp_path, monkeypatch, capsys):
    from test_adr_018_starter import repo as starter_repo
    from test_adr_018_starter import run as starter_run

    root = starter_repo(tmp_path / "toy", {
        "pyproject.toml": '[project]\nname = "toy"\nversion = "0"\n',
        "pkg/__init__.py": "",
    })
    monkeypatch.chdir(root)
    code, text = starter_run(
        capsys, "init", "--home", "repo", "--host-install", "--ecosystem", "python",
        "--name", "toy",
    )
    assert code == 0, text
    return root


def starter_ruleset(root: Path):
    return guidelines.load(
        root / SRC / "guidelines" / "ruleset.yaml", registered=REGISTERED, root=root
    )


class TestTheStarter:
    def test_it_is_version_3_with_the_rule_and_the_empty_map(self, started):
        ruleset = starter_ruleset(started)
        assert ruleset.version == 3
        rule = ruleset.by_id(RULE)
        assert rule is not None
        assert (rule.section, rule.severity, rule.owner) == ("plugins", "blocker", "user")
        assert rule.phases == ("design", "review", "landing")
        assert rule.applies_to == ("**/*.py",)
        assert (rule.check.kind, rule.check.evidence, rule.check.verdict_scope) == (
            "judgement", "citation", "diff",
        )
        (condition,) = rule.check.not_applicable_when
        assert condition.mechanical == "no_executable_change"
        first, fix = rule.statement.split("\n\n")
        assert (" ".join(first.split()), " ".join(fix.split())) == (STATEMENT, FIX)
        assert rule.rationale
        block = ruleset.plugins
        assert block.plugins == () and block.owner == "user"
        assert block.capabilities == tuple(VOCABULARY)
        assert "the plugins map names no plug-in" in ruleset.notes

    def test_the_kit_tests_part_is_the_python_test_globs(self, started):
        block = starter_ruleset(started).plugins
        assert block.kit == (("tests", get_adapter("python").test_globs()),)

    def test_the_rule_and_the_block_carry_origin_version_2(self, started):
        raw = yaml.safe_load((started / SRC / "guidelines" / "ruleset.yaml").read_text("utf-8"))
        rule = next(r for r in raw["rules"] if r["id"] == RULE)
        for stamped in (rule, raw["plugins"]):
            assert (stamped["origin"]["set"], stamped["origin"]["version"]) == ("defaults", 2)
            assert stamped["origin"]["digest"] == guidelines.origin_digest(stamped)

    def test_the_rules_page_renders_the_empty_map(self, started):
        rules = (started / SRC / "rules.rst").read_text(encoding="utf-8")
        assert "RULE_PLUGINS_FEATURES_ARE_PLUGINS" in rules
        assert "Plug-in map" in rules and "names no plug-in yet" in rules

    def test_the_block_writes_every_key_of_d2(self):
        defaults = yaml.safe_load(docs_domain.default_ruleset(manifest_for(["python"]), "b.rst"))
        assert list(defaults["plugins"]) == [
            "owner", "origin", "severity", "evidence", "host", "kit", "namespaces",
            "separator", "registries", "capabilities", "capability_surfaces", "tiers",
            "build_profiles", "removal_test", "map",
        ]
        assert defaults["plugins"]["host"] == {
            "composition_root": [],
            "sdk": {"surface": [], "version": None, "compat_test": None},
            "ports": {"entitlements": [], "flags": []},
            "slots": [],
        }


def manifest_for(ecosystems: list[str]) -> SimpleNamespace:
    """What ``default_ruleset`` reads of a manifest: its ecosystems."""
    return SimpleNamespace(ecosystems=list(ecosystems))


class TestStarterTestGlobs:
    def test_no_ecosystem_writes_an_empty_part(self):
        assert docs_domain.default_test_globs([]) == ()
        raw = yaml.safe_load(docs_domain.default_ruleset(manifest_for([]), "b.rst"))
        assert raw["plugins"]["kit"] == {"tests": []}

    def test_several_ecosystems_are_joined_in_order_once(self):
        globs = docs_domain.default_test_globs(["python", "dart", "python"])
        assert globs == tuple(dict.fromkeys(
            (*get_adapter("python").test_globs(), *get_adapter("dart").test_globs())
        ))
        assert len(globs) == len(set(globs))

    def test_generic_names_none(self):
        assert docs_domain.default_test_globs(["generic"]) == ()


class TestAdapterTestGlobs:
    @pytest.mark.parametrize(
        ("ecosystem", "tests", "not_tests"),
        [
            ("python", ["test_a.py", "pkg/test_a.py", "a_test.py", "tests/a.py",
                        "x/tests/a.py", "test/a.py", "conftest.py", "x/conftest.py"],
             ["latest.py", "pkg/contest.py", "testing_utils.py"]),
            ("dart", ["test/a_test.dart", "integration_test/a.dart", "test_driver/a.dart"],
             ["lib/src/latest.dart"]),
            ("node", ["a.test.ts", "x/a.spec.jsx", "__tests__/a.js", "x/__tests__/b.tsx",
                      "a.test.mjs", "x/a.spec.cts"],
             ["latest.ts", "x/spec.ts", "latest.mjs"]),
            ("swift_xcode", ["AppTests/A.swift", "x/AppTests.swift", "ATests.swift"],
             ["TestHarness.swift"]),
        ],
    )
    def test_the_globs_name_what_is_test_file_names(self, ecosystem, tests, not_tests):
        adapter = get_adapter(ecosystem)
        globs = adapter.test_globs()
        assert globs

        def named(rel: str) -> bool:
            return any(guidelines.matches(rel, glob) for glob in globs)

        for rel in tests:
            assert adapter.is_test_file(Path(rel)) is True, rel
            assert named(rel), rel
        for rel in not_tests:
            assert not adapter.is_test_file(Path(rel)), rel
            assert not named(rel), rel

    def test_the_base_adapter_names_none(self):
        assert get_adapter("generic").test_globs() == ()


# -- adopt (D8) -----------------------------------------------------------------------------------------


class TestMergeDefaults:
    def defaults(self) -> str:
        return docs_domain.default_ruleset(manifest_for(["python"]), "docs/backlog.rst")

    def test_a_version_2_ruleset_gains_the_block_and_the_rule(self):
        merged = guidelines.merge_defaults(V2_RULESET, self.defaults())
        assert merged.plugins is True and RULE in merged.rules
        assert merged.version == 3
        raw = yaml.safe_load(merged.text)
        assert list(raw).index("plugins") < list(raw).index("rules")
        assert list(raw).index("layers") < list(raw).index("plugins")
        assert raw["plugins"]["origin"]["digest"] == guidelines.origin_digest(raw["plugins"])
        assert V2_RULESET.splitlines()[0] in merged.text
        ruleset = load(merged.text.replace("catalogue: patterns.yaml\n", ""))
        assert ruleset.plugins is not None and ruleset.by_id(RULE) is not None

    def test_a_present_block_is_never_rewritten(self):
        once = guidelines.merge_defaults(V2_RULESET, self.defaults()).text
        filled = once.replace("  map: []", "  map: []  # the project's own", 1)
        again = guidelines.merge_defaults(filled, self.defaults())
        assert again.plugins is False and again.text == filled

    def test_the_standing_of_the_block(self):
        once = guidelines.merge_defaults(V2_RULESET, self.defaults()).text
        standings = {s.id: s.standing for s in guidelines.default_standings(once, self.defaults())}
        assert standings["plugins"] == "current"
        filled = once.replace('separator: "."', 'separator: ":"', 1)
        standings = {s.id: s.standing for s in guidelines.default_standings(filled, self.defaults())}
        assert standings["plugins"] == "diverged"


class TestAdopt:
    def test_on_a_version_2_project_it_adds_both_and_a_second_run_changes_nothing(
        self, repo, capsys, terminal, monkeypatch  # noqa: F811 - the fixtures, imported above
    ):
        monkeypatch.chdir(repo)
        terminal("y")
        code, text = run(capsys, "guidelines", "adopt")
        assert code == 0, text
        assert "the plugins block added" in text
        ruleset = guidelines.load(repo / RULESET_REL, registered=REGISTERED, root=repo)
        assert ruleset.version == 3
        assert ruleset.by_id(RULE) is not None and ruleset.plugins is not None
        before = tree_bytes(repo)
        terminal()
        code, text = run(capsys, "guidelines", "adopt")
        assert code == 0 and "nothing to adopt" in text, text
        assert tree_bytes(repo) == before

    def test_the_plan_names_the_block_and_its_empty_map(
        self, repo, capsys, no_terminal, monkeypatch  # noqa: F811 - the fixtures, imported above
    ):
        monkeypatch.chdir(repo)
        code, text = run(capsys, "guidelines", "adopt", "--dry-run")
        assert code == 0, text
        assert "the plugins block added" in text
        assert "the plugins map names no plug-in yet" in text
        code, text = run(capsys, "--json", "guidelines", "adopt", "--dry-run")
        assert json.loads(text)["added"]["plugins"] is True

    def test_the_domain_plan_carries_the_block(self, repo, monkeypatch):  # noqa: F811
        from test_adr_032_user_rules import context

        monkeypatch.chdir(repo)
        manifest = Manifest.locate(repo)
        plan = GuidelinesDomain(context(repo)).plan_adopt(
            docs_domain.default_ruleset(manifest, "docs/backlog.rst"),
            docs_domain.default_catalogue(),
        )
        assert plan.plugins is True and RULE in plan.rules
        assert plan.baseline_rules == ()


class TestDoctorReadsTheBlockOrigin:
    def test_the_block_origin_counts_toward_the_newest(self):
        from invariant.cli.main import _newest_origin

        assert _newest_origin({"rules": [], "plugins": {"origin": {"version": 2}}}) == 2
