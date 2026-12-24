"""ADR-033 increment 3: the structure rules derived from the plugins map.

D5, D6, D9 and D14, as DEC_ADR_033_I3 builds them: two version-3 check kinds,
``exists`` (a file under a root matches one of some globs) and ``listed`` (the
ids a registry file names equal a set), both baselined; and the rules a filled
map derives with them: ``plugins.<id>.entry``, ``plugins.<id>.kit-<part>``,
``plugins.presence-registry``, ``plugins.tier-registry`` and the
``plugins.<id>.namespace-<kind>`` pattern rules.

The deliverable is :class:`TestDeliverable`: a plug-in missing its tests part,
a plug-in absent from the presence registry, a registry entry naming no
plug-in, a tier registry missing a paid plug-in, and a setting key without its
plug-in prefix are each a finding; adding a plug-in with all of them is clean.
"""

from __future__ import annotations

import copy
import datetime
from pathlib import Path

import pytest
import yaml
from test_adr_032_user_rules import context, git
from test_adr_033_plugin_imports import mechanical_clean, put
from test_domains import git_project
from test_guidelines_domain import RULESET_REL

from invariant.core import findings, guidelines
from invariant.core.findings import evaluate
from invariant.core.guidelines import RulesetError, parse
from invariant.core.rules import all_rules
from invariant.domains.guidelines import EditRefused, GuidelinesDomain

REGISTERED = frozenset(spec.id for spec in all_rules())
PRESENCE = "plugins.presence-registry"
TIERS = "plugins.tier-registry"
REGISTRY = "src/app/registry.py"
TIER_FILE = "src/app/tiers.py"
DAY = datetime.date(2026, 11, 24)
SETTING_KEY = r'setting\("(?P<key>[^"]+)"\)'


def block(**over) -> dict:
    """Two in-repo plug-ins and an external one. ``beta`` is paid: it needs
    ``beta.use``, which the tier ``pro`` grants."""
    body = {
        "owner": "user",
        "severity": "blocker",
        "evidence": "imports",
        "host": {
            "composition_root": ["src/app/main.py"],
            "sdk": {"surface": ["src/sdk/**"]},
        },
        "kit": {"tests": ["tests"]},
        "namespaces": [{"kind": "settings", "in": ["settings.py"], "key": SETTING_KEY}],
        "registries": {
            "presence": {"path": REGISTRY, "entry": r'register\("(?P<id>[a-z0-9-]+)"\)'},
            "tiers": {"path": TIER_FILE, "entry": r'paid\("(?P<id>[a-z0-9-]+)"\)'},
        },
        "tiers": [{"id": "pro", "grants": ["beta.use"]}],
        "removal_test": {"selector": "tests/removal.py::{mode}::{plugin}"},
        "map": [
            {
                "id": "alpha", "title": "Alpha",
                "root": "src/features/alpha", "paths": ["src/features/alpha/**"],
                "entry": ["src/features/alpha/plugin.py"],
            },
            {
                "id": "beta", "title": "Beta",
                "root": "src/features/beta", "paths": ["src/features/beta/**"],
                "entry": ["src/features/beta/plugin.py"],
                "entitlements": ["beta.use"],
            },
            {
                "id": "ext", "title": "External",
                "source": {"package": "example-ext", "version": ">=1.0.0"},
            },
        ],
    }
    body.update(over)
    return body


def ruleset_text(plugins: dict, *, version: int = 3, rules: list | None = None,
                 sections: list | None = None) -> str:
    return yaml.safe_dump(
        {"version": version, "sections": sections or [], "rules": rules or [],
         "plugins": plugins},
        sort_keys=False,
    )


def load(plugins: dict | None = None, **kwargs):
    kwargs.setdefault("engines", {"imports", "mask"})
    kwargs.setdefault("sources", ("**/*.py",))
    return parse(ruleset_text(block() if plugins is None else plugins),
                 registered=REGISTERED, **kwargs)


def refused(text: str, **kwargs) -> str:
    kwargs.setdefault("engines", {"imports", "mask"})
    with pytest.raises(RulesetError) as caught:
        parse(text, registered=REGISTERED, **kwargs)
    return "; ".join(caught.value.problems)


def written(check: dict, *, version: int = 3, applies_to=("src/**",)) -> str:
    """A ruleset with one written rule carrying ``check``."""
    rule = {
        "id": "demo.rule", "section": "demo", "title": "T", "statement": "S",
        "severity": "blocker", "phases": ["review"], "applies_to": list(applies_to),
        "check": check,
    }
    return yaml.safe_dump({"version": version, "sections": [{"id": "demo", "title": "D"}],
                           "rules": [rule]}, sort_keys=False)


def reads(tree: dict[str, str], *, listed: bool = True) -> dict:
    """``evaluate``'s reads over an in-memory tree."""
    return {
        "read": lambda rel: tree[rel].encode("utf-8") if rel in tree else None,
        "mask": lambda *a: None,
        "references": lambda rel: [],
        "tree_files": (lambda: sorted(tree)) if listed else None,
    }


# -- the two kinds, written by hand ----------------------------------------------------


class TestWrittenKinds:
    def test_an_exists_check_loads_with_its_root_and_globs(self):
        ruleset = parse(written({"kind": "exists", "root": "src/x", "globs": ["tests"]}),
                        registered=REGISTERED)
        check = ruleset.by_id("demo.rule").check
        assert (check.kind, check.root, check.globs) == ("exists", "src/x", ("tests",))
        assert guidelines.baselined(ruleset.by_id("demo.rule"))

    def test_a_listed_check_loads_with_its_file_entry_and_ids(self):
        ruleset = parse(written({
            "kind": "listed", "file": "reg.txt", "entry": r"(?P<id>\w+)", "ids": ["a", "b"],
        }), registered=REGISTERED)
        check = ruleset.by_id("demo.rule").check
        assert [(f.path, f.entry) for f in check.files] == [("reg.txt", r"(?P<id>\w+)")]
        assert check.ids == ("a", "b")
        assert guidelines.baselined(ruleset.by_id("demo.rule"))

    def test_an_empty_ids_list_is_allowed(self):
        ruleset = parse(written({"kind": "listed", "file": "r", "entry": r"(?P<id>\w+)",
                                 "ids": []}), registered=REGISTERED)
        assert ruleset.by_id("demo.rule").check.ids == ()

    @pytest.mark.parametrize("kind", ["exists", "listed"])
    def test_a_version_2_ruleset_names_either_as_a_version_3_kind(self, kind):
        check = ({"kind": "exists", "root": "src", "globs": ["a"]} if kind == "exists"
                 else {"kind": "listed", "file": "r", "entry": r"(?P<id>x)", "ids": []})
        problems = refused(written(check, version=2))
        assert f"check kind {kind!r} is a version-3 kind" in problems

    @pytest.mark.parametrize(("check", "says"), [
        ({"kind": "exists", "root": "src/*", "globs": ["a"]}, "root"),
        ({"kind": "exists", "root": "/abs", "globs": ["a"]}, "root"),
        ({"kind": "exists", "root": 3, "globs": ["a"]}, "root"),
        ({"kind": "exists", "root": "src", "globs": []}, "globs names nothing"),
        ({"kind": "exists", "root": "src", "globs": "a"}, "not a bare string"),
        ({"kind": "exists", "root": "src", "globs": ["../a"]}, "relative to root"),
        ({"kind": "exists", "root": "src", "globs": ["/a"]}, "relative to root"),
        ({"kind": "exists", "root": "src"}, "missing globs"),
        ({"kind": "listed", "file": "r*", "entry": r"(?P<id>x)", "ids": []}, "file"),
        ({"kind": "listed", "file": "r", "entry": r"(x)", "ids": []}, "named group id"),
        ({"kind": "listed", "file": "r", "entry": r"(?P<id>x)", "ids": "a"}, "ids"),
        ({"kind": "listed", "file": "r", "entry": r"(?P<id>x)", "ids": [1]}, "ids"),
        ({"kind": "listed", "file": "r", "entry": r"(?P<id>x)", "ids": [],
          "extra": 1}, "extra"),
    ])
    def test_a_malformed_check_is_refused(self, check, says):
        assert says in refused(written(check))


# -- the derivation --------------------------------------------------------------------


STRUCTURE = [
    "plugins.alpha.entry", "plugins.alpha.kit-tests", "plugins.alpha.namespace-settings",
    "plugins.beta.entry", "plugins.beta.kit-tests", "plugins.beta.namespace-settings",
    PRESENCE, TIERS,
]


class TestTheDerivation:
    def test_a_filled_map_derives_the_structure_rules_after_the_import_rules(self):
        ids = [rule.id for rule in load().rules]
        assert ids[-len(STRUCTURE):] == STRUCTURE
        assert "plugins.ext.entry" not in ids

    def test_they_take_the_blocks_severity_owner_and_section(self):
        for rule in load(block(severity="warn", owner="project")).rules:
            assert (rule.severity, rule.owner, rule.section) == ("warn", "project", "plugins")
            assert rule.phases == ("design", "review", "landing")

    def test_a_block_at_off_pauses_them(self):
        ruleset = load(block(severity="off"))
        assert ruleset.rules == ()
        assert {r.id for r in ruleset.paused} >= set(STRUCTURE)

    def test_judgement_evidence_leaves_them_mechanical(self):
        ruleset = load(block(evidence="judgement"))
        assert ruleset.by_id("plugins.alpha.imports-declared").check.kind == "judgement"
        assert ruleset.by_id("plugins.alpha.kit-tests").check.kind == "exists"
        assert ruleset.by_id(PRESENCE).check.kind == "listed"

    def test_the_entry_rule_looks_for_the_entry_under_the_root(self):
        rule = load().by_id("plugins.alpha.entry")
        assert (rule.check.kind, rule.check.root, rule.check.globs) == (
            "exists", "src/features/alpha", ("plugin.py",)
        )
        assert rule.applies_to == ("src/features/alpha/**",)
        assert rule.title == "Alpha names its entry point"
        assert "Fix:" in rule.statement

    def test_an_entry_outside_the_root_is_spelled_relative_to_it(self):
        body = block()
        body["map"][0]["paths"] = ["src/features/alpha/**", "lib/alpha/**"]
        body["map"][0]["entry"] = ["lib/alpha/plugin.py"]
        rule = load(body).by_id("plugins.alpha.entry")
        assert rule.check.globs == ("../../../lib/alpha/plugin.py",)
        result = evaluate([rule], ["lib/alpha/plugin.py"],
                          **reads({"lib/alpha/plugin.py": ""}))
        assert result.findings == ()

    def test_a_plugin_with_no_entry_derives_the_rule_with_nothing_to_find(self):
        body = block()
        del body["map"][1]["entry"]
        rule = load(body).by_id("plugins.beta.entry")
        assert rule.check.globs == ()
        assert "names no entry point" in rule.statement
        result = evaluate([rule], ["src/features/beta/a.py"],
                          **reads({"src/features/beta/a.py": ""}))
        (finding,) = result.findings
        assert (finding.path, finding.status) == ("src/features/beta", "new")
        assert "names no entry point" in finding.note

    def test_a_kit_part_is_derived_per_plugin(self):
        rule = load().by_id("plugins.beta.kit-tests")
        assert (rule.check.root, rule.check.globs) == ("src/features/beta", ("tests",))
        assert rule.title == "Beta brings its tests"

    def test_kit_skip_derives_no_rule_for_the_part(self):
        body = block()
        body["map"][0]["kit_skip"] = ["tests"]
        body["map"][0]["ruled"] = {"by": "user", "date": "2026-11-24", "reason": "r"}
        ruleset = load(body)
        assert ruleset.by_id("plugins.alpha.kit-tests") is None
        assert ruleset.by_id("plugins.beta.kit-tests") is not None

    def test_a_kit_part_with_no_glob_derives_nothing_and_is_noted(self):
        ruleset = load(block(kit={"tests": [], "words": ["words"]}))
        assert ruleset.by_id("plugins.alpha.kit-tests") is None
        assert ruleset.by_id("plugins.alpha.kit-words") is not None
        assert ("kit part tests names no glob, so no plugins.<id>.kit-tests rule is "
                "derived") in ruleset.notes

    def test_the_presence_registry_lists_every_plugin(self):
        rule = load().by_id(PRESENCE)
        assert (rule.check.kind, [f.path for f in rule.check.files]) == ("listed", [REGISTRY])
        assert rule.check.ids == ("alpha", "beta", "ext")
        assert rule.applies_to == (REGISTRY, "src/features/alpha/**", "src/features/beta/**")

    def test_the_tier_registry_lists_only_plugins_needing_an_entitlement(self):
        body = block()
        body["map"][0]["entitlements"] = ["alpha.extra"]
        body["map"][0]["runtime_only"] = True
        rule = load(body).by_id(TIERS)
        assert rule.check.ids == ("alpha", "beta")
        assert load().by_id(TIERS).check.ids == ("beta",)
        assert load().by_id(TIERS).applies_to == (TIER_FILE, "src/features/beta/**")

    def test_the_ruleset_file_brings_the_tree_rules_into_play(self):
        ruleset = load(location=RULESET_REL)
        for rule_id in ("plugins.alpha.entry", "plugins.alpha.kit-tests", PRESENCE, TIERS):
            assert RULESET_REL in ruleset.by_id(rule_id).applies_to
        assert RULESET_REL not in ruleset.by_id("plugins.alpha.namespace-settings").applies_to

    @pytest.mark.parametrize("kind", ["presence", "tiers"])
    def test_a_null_registry_derives_nothing_and_says_so(self, kind):
        body = block()
        body["registries"][kind] = {"path": None, "entry": None}
        ruleset = load(body)
        rule_id = PRESENCE if kind == "presence" else TIERS
        assert ruleset.by_id(rule_id) is None
        what = "presence" if kind == "presence" else "tier"
        note = f"no {what} registry is named, so {rule_id} is not derived"
        assert note in ruleset.notes
        page = guidelines.render_checklist(ruleset, "markdown", source=RULESET_REL)
        assert f"{what.capitalize()} registry: none named, so `{rule_id}` is not derived" in page

    def test_the_namespace_rule_is_a_pattern_over_the_plugins_files(self):
        rule = load().by_id("plugins.beta.namespace-settings")
        assert (rule.check.kind, rule.check.engine, rule.check.scope) == (
            "pattern", "regex", "any"
        )
        assert rule.check.match == SETTING_KEY
        assert rule.check.key_prefix == "beta."
        assert rule.applies_to == ("src/features/beta/settings.py",)
        assert guidelines.baselined(rule)

    def test_a_namespace_kind_that_is_no_id_is_refused(self):
        body = block(namespaces=[{"kind": "Setting Keys", "in": ["s.py"], "key": SETTING_KEY}])
        problems = refused(ruleset_text(body))
        assert "kind 'Setting Keys' must be named in lowercase" in problems

    def test_a_derived_structure_id_a_declared_rule_holds_is_refused(self):
        rule = {
            "id": PRESENCE, "section": "plugins", "title": "t", "statement": "s",
            "severity": "warn", "phases": ["review"], "applies_to": ["**"],
            "check": {"kind": "judgement", "evidence": "citation", "scope": "diff"},
        }
        problems = refused(ruleset_text(block(), rules=[rule],
                                        sections=[{"id": "plugins", "title": "P"}]))
        assert "derived from the plugins map" in problems


# -- evaluation ------------------------------------------------------------------------


class TestExists:
    rule = staticmethod(lambda: load().by_id("plugins.alpha.kit-tests"))

    def test_a_missing_part_is_a_finding_at_the_root(self):
        tree = {"src/features/alpha/plugin.py": ""}
        (finding,) = evaluate([self.rule()], list(tree), **reads(tree)).findings
        assert (finding.rule, finding.path, finding.status, finding.line) == (
            "plugins.alpha.kit-tests", "src/features/alpha", "new", None
        )
        assert finding.fingerprint == findings.fingerprint(
            "plugins.alpha.kit-tests", "absent", "src/features/alpha"
        )
        assert "src/features/alpha/tests" in finding.note

    def test_a_file_under_the_part_is_clean(self):
        tree = {"src/features/alpha/plugin.py": "", "src/features/alpha/tests/t.py": ""}
        assert evaluate([self.rule()], ["src/features/alpha/plugin.py"],
                        **reads(tree)).findings == ()

    def test_a_change_that_touches_none_of_its_files_does_not_ask_it(self):
        tree = {"src/host/a.py": ""}
        result = evaluate([self.rule()], list(tree), **reads(tree))
        assert (result.findings, result.scanned) == ((), 0)

    def test_a_removed_file_asks_it(self):
        result = evaluate([self.rule()], [], gone=["src/features/alpha/old.py"], **reads({}))
        assert [f.status for f in result.findings] == ["new"]

    def test_without_a_file_list_it_is_unanswerable(self):
        tree = {"src/features/alpha/plugin.py": ""}
        (finding,) = evaluate([self.rule()], list(tree), **reads(tree, listed=False)).findings
        assert finding.status == "unanswerable"
        tree_reads = reads(tree)
        tree_reads["tree_files"] = lambda: None
        (finding,) = evaluate([self.rule()], list(tree), **tree_reads).findings
        assert finding.status == "unanswerable"
        assert "could not be listed" in finding.note

    def test_a_path_exception_at_the_root_excepts_it(self):
        rule = self.rule()
        rule = guidelines.Guideline(**{
            **rule.__dict__,
            "exceptions": (guidelines.GuidelineException("src/features/alpha", "later"),),
        })
        tree = {"src/features/alpha/plugin.py": ""}
        (finding,) = evaluate([rule], list(tree), **reads(tree)).findings
        assert finding.status == "excepted"

    def test_a_fingerprint_exception_excepts_it(self):
        rule = self.rule()
        stamp = findings.fingerprint(rule.id, "absent", "src/features/alpha")
        rule = guidelines.Guideline(**{
            **rule.__dict__,
            "exceptions": (guidelines.GuidelineException("src/features/alpha", "r", stamp),),
        })
        tree = {"src/features/alpha/plugin.py": ""}
        (finding,) = evaluate([rule], list(tree), **reads(tree)).findings
        assert finding.status == "excepted"


class TestListed:
    rule = staticmethod(lambda: load().by_id(PRESENCE))

    def run(self, registry: str | None):
        tree = {"src/features/alpha/plugin.py": ""}
        if registry is not None:
            tree[REGISTRY] = registry
        return evaluate([self.rule()], ["src/features/alpha/plugin.py"], **reads(tree)).findings

    def test_every_id_listed_is_clean(self):
        assert self.run('register("alpha")\nregister("beta")\nregister("ext")\n') == ()

    def test_a_missing_id_is_a_finding_naming_the_plugin(self):
        (finding,) = self.run('register("alpha")\nregister("ext")\n')
        assert (finding.path, finding.line, finding.status) == (REGISTRY, None, "new")
        assert finding.note == "beta is not in the presence registry"
        assert finding.fingerprint == findings.fingerprint(PRESENCE, "missing", "beta")

    def test_an_extra_id_is_a_finding_at_its_line(self):
        found = self.run(
            'register("alpha")\nregister("beta")\nregister("ghost")\nregister("ext")\n'
        )
        (finding,) = found
        assert (finding.path, finding.line) == (REGISTRY, 3)
        assert finding.note == "the presence registry names ghost, which the map does not"
        assert finding.fingerprint == findings.fingerprint(PRESENCE, "extra", "ghost")

    def test_a_missing_file_is_one_finding(self):
        (finding,) = self.run(None)
        assert (finding.path, finding.status) == (REGISTRY, "new")
        assert "does not exist" in finding.note

    def test_a_file_that_is_not_text_is_unanswerable(self):
        rule = self.rule()
        tree_reads = reads({})
        tree_reads["read"] = lambda rel: b"\xff\xfe" if rel == REGISTRY else None
        (finding,) = evaluate([rule], ["src/features/alpha/a.py"], **tree_reads).findings
        assert finding.status == "unanswerable"

    def test_a_written_listed_rule_names_its_file(self):
        ruleset = parse(written({"kind": "listed", "file": "reg.txt",
                                 "entry": r"^(?P<id>\w+)$", "ids": ["a"]}),
                        registered=REGISTERED)
        tree = {"src/x.py": "", "reg.txt": "b\n"}
        notes = sorted(f.note for f in evaluate(
            [ruleset.by_id("demo.rule")], ["src/x.py"], **reads(tree)).findings)
        assert notes == ["a is not in reg.txt", "reg.txt names b, which the rule does not"]

    def test_the_tier_registry_says_tier(self):
        rule = load().by_id(TIERS)
        tree = {TIER_FILE: "", "src/features/beta/a.py": ""}
        (finding,) = evaluate([rule], ["src/features/beta/a.py"], **reads(tree)).findings
        assert finding.note == "beta is not in the tier registry"


class TestNamespaces:
    rule = staticmethod(lambda: load().by_id("plugins.alpha.namespace-settings"))

    def run(self, text: str):
        tree = {"src/features/alpha/settings.py": text}
        return evaluate([self.rule()], list(tree), **reads(tree)).findings

    def test_a_key_without_the_prefix_is_a_finding(self):
        (finding,) = self.run('a = setting("alpha.volume")\nb = setting("volume")\n')
        assert (finding.line, finding.status) == (2, "new")
        assert finding.fingerprint == findings.fingerprint(
            "plugins.alpha.namespace-settings", 'b = setting("volume")'
        )

    def test_a_prefixed_key_is_clean(self):
        assert self.run('setting("alpha.volume")\nsetting("alpha.speed")\n') == ()

    def test_another_plugins_prefix_is_a_finding(self):
        assert [f.line for f in self.run('setting("beta.volume")\n')] == [1]

    def test_a_key_that_merely_contains_the_prefix_is_a_finding(self):
        assert [f.line for f in self.run('setting("xalpha.volume")\n')] == [1]

    def test_a_second_key_on_a_line_is_judged_too(self):
        assert [f.line for f in self.run('setting("alpha.a"); setting("b")\n')] == [1]

    def test_a_file_two_plugins_hold_is_unanswerable(self):
        body = block()
        body["map"][1]["paths"] = ["src/features/beta/**", "src/features/alpha/settings.py"]
        rule = load(body).by_id("plugins.alpha.namespace-settings")
        tree = {"src/features/alpha/settings.py": 'setting("x")\n'}
        (finding,) = evaluate([rule], list(tree), **reads(tree)).findings
        assert finding.status == "unanswerable"

    def test_rendered_in_words(self):
        page = guidelines.render_checklist(load(), "markdown", source=RULESET_REL)
        assert "every key the expression's group `key` finds starts with `alpha.`" in page
        assert "Namespace `settings`: in `settings.py`" in page
        assert f"Presence registry: `{REGISTRY}`" in page


# -- the ratchet over a folder ---------------------------------------------------------


class TestTouches:
    @pytest.mark.parametrize(("path", "touched", "expected"), [
        ("src/a.py", {"src/a.py"}, True),
        ("src/feat", {"src/feat/x.py"}, True),
        ("src/feat", {"src/feature/x.py"}, False),
        ("src/feat", set(), False),
    ])
    def test_a_file_or_a_folder_holding_a_touched_file(self, path, touched, expected):
        assert findings.touches(path, touched) is expected

    def test_a_folder_entry_is_stale_once_the_change_fixed_it(self):
        entry = guidelines.BaselineEntry("r", "src/feat", "0" * 12, 1)
        result = findings.ratchet([], [entry], touched={"src/feat/tests/t.py"})
        assert [s.path for s in result.stale] == ["src/feat"]

    def test_the_anchor_holds_the_rules_finding(self):
        ruleset = load()
        assert guidelines.anchored(ruleset.by_id("plugins.alpha.kit-tests"), "src/features/alpha")
        assert guidelines.anchored(ruleset.by_id(PRESENCE), REGISTRY)
        assert not guidelines.anchored(ruleset.by_id(PRESENCE), "src/other.py")


# -- rules like any other --------------------------------------------------------------


class TestRulesLikeAnyOther:
    def test_rendered_with_the_derived_note_and_the_check(self):
        page = guidelines.render_checklist(load(), "markdown", source=RULESET_REL)
        assert "Derived from the plugins map (the presence registry)" in page
        assert ("exists: a file under `src/features/alpha` matches "
                "`src/features/alpha/tests`") in page
        assert f"listed: the ids `{REGISTRY}` names" in page

    def test_selected_by_the_files_they_cover(self):
        chosen = guidelines.select(load(), ["review"], [REGISTRY])
        assert [r.id for r in chosen] == ["plugins.host-imports-entry-only", PRESENCE]

    def test_definitions_compare_their_ids(self):
        body = block()
        body["map"] = body["map"][:2]
        assert guidelines.definition_of(load().by_id(PRESENCE)) != guidelines.definition_of(
            load(body).by_id(PRESENCE)
        )

    def test_a_baseline_entry_naming_a_listed_rule_reads(self):
        entries = guidelines.parse_baseline(f"{PRESENCE}  {REGISTRY}  {'a' * 12}  1\n")
        assert guidelines.baseline_rule_problems(entries, load()) == []

    def test_a_baseline_entry_naming_a_judgement_rule_names_every_baselined_kind(self):
        rule = {
            "id": "j.rule", "section": "demo", "title": "t", "statement": "s",
            "severity": "warn", "phases": ["review"], "applies_to": ["**"],
            "check": {"kind": "judgement", "evidence": "citation", "scope": "diff"},
        }
        ruleset = parse(yaml.safe_dump({"version": 3, "sections": [{"id": "demo", "title": "D"}],
                                        "rules": [rule]}), registered=REGISTERED)
        entries = guidelines.parse_baseline(f"j.rule  a.py  {'a' * 12}  1\n")
        (problem,) = guidelines.baseline_rule_problems(entries, ruleset)
        assert (
            "only pattern, boundary, exists, listed, declared, ranged and approved rules "
            "are baselined"
        ) in problem


# -- the deliverable: mechanical_clean over a toy tree ---------------------------------


CLEAN = {
    "src/sdk/__init__.py": "x = 1\n",
    "src/app/__init__.py": "",
    "src/app/main.py": "x = 1\n",
    REGISTRY: 'register("alpha")\nregister("beta")\nregister("ext")\n',
    TIER_FILE: 'paid("beta")\n',
    **{f"src/features/{p}/{f}": text for p in ("alpha", "beta") for f, text in (
        ("__init__.py", ""), ("plugin.py", "x = 1\n"),
        ("settings.py", f'setting("{p}.volume")\n'), ("tests/test_it.py", "x = 1\n"),
    )},
}


class TestDeliverable:
    def run(self, tmp_path: Path, changed: list[str], *, drop=(), edit=None):
        root = tmp_path / "proj"
        put(root, RULESET_REL, ruleset_text(copy.deepcopy(block())))
        tree = {**CLEAN, **(edit or {})}
        for rel, text in tree.items():
            if rel not in drop:
                put(root, rel, text)
        return mechanical_clean(root, "python", changed)

    def notes(self, verdict, rule_id: str) -> list[str]:
        return [f["note"] for f in verdict.findings if f["rule"] == rule_id]

    def test_a_plugin_missing_its_tests_part_is_a_finding(self, tmp_path):
        verdict = self.run(tmp_path, ["src/features/beta/plugin.py"],
                           drop=["src/features/beta/tests/test_it.py"])
        assert not verdict.ok
        assert "plugins.beta.kit-tests src/features/beta" in verdict.message

    def test_a_plugin_absent_from_the_presence_registry_is_a_finding(self, tmp_path):
        verdict = self.run(tmp_path, [REGISTRY],
                           edit={REGISTRY: 'register("alpha")\nregister("ext")\n'})
        assert not verdict.ok
        assert self.notes(verdict, PRESENCE) == ["beta is not in the presence registry"]

    def test_a_registry_entry_naming_no_plugin_is_a_finding(self, tmp_path):
        verdict = self.run(tmp_path, [REGISTRY], edit={
            REGISTRY: 'register("alpha")\nregister("beta")\nregister("ext")\nregister("ghost")\n'
        })
        assert not verdict.ok
        assert f"{PRESENCE} {REGISTRY}:4" in verdict.message

    def test_a_tier_registry_missing_a_paid_plugin_is_a_finding(self, tmp_path):
        verdict = self.run(tmp_path, ["src/features/beta/plugin.py"], edit={TIER_FILE: ""})
        assert not verdict.ok
        assert self.notes(verdict, TIERS) == ["beta is not in the tier registry"]

    def test_a_setting_key_without_its_plugin_prefix_is_a_finding(self, tmp_path):
        rel = "src/features/alpha/settings.py"
        verdict = self.run(tmp_path, [rel], edit={rel: 'setting("volume")\n'})
        assert not verdict.ok
        assert f"plugins.alpha.namespace-settings {rel}:1" in verdict.message

    def test_adding_a_plugin_with_all_of_them_is_clean(self, tmp_path):
        added = [rel for rel in CLEAN if rel.startswith("src/features/beta/")]
        verdict = self.run(tmp_path, [*added, REGISTRY, TIER_FILE, RULESET_REL])
        assert verdict.ok, verdict.message

    def test_a_map_only_change_rechecks_the_registries(self, tmp_path):
        verdict = self.run(tmp_path, [RULESET_REL], edit={REGISTRY: 'register("alpha")\n'})
        assert not verdict.ok
        assert sorted(self.notes(verdict, PRESENCE)) == [
            "beta is not in the presence registry", "ext is not in the presence registry",
        ]


# -- the baseline holds a finding at a folder -------------------------------------------


@pytest.fixture
def untested(tmp_path) -> Path:
    """A committed tree whose ``beta`` has no tests, on a work branch."""
    root = tmp_path / "proj"
    put(root, RULESET_REL, ruleset_text(block()))
    for rel, text in CLEAN.items():
        if rel != "src/features/beta/tests/test_it.py":
            put(root, rel, text)
    git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
                       "guidelines": {"ruleset": RULESET_REL,
                                      "baseline": "docs/guidelines/baseline.txt"}})
    git(root, "checkout", "-q", "-b", "work")
    return root


class TestBaseline:
    def test_record_holds_the_kit_finding_and_prune_drops_it_once_fixed(self, untested):
        domain = GuidelinesDomain(context(untested))
        domain.baseline(mode="record")
        text = (untested / "docs/guidelines/baseline.txt").read_text()
        assert "plugins.beta.kit-tests  src/features/beta  " in text

        put(untested, "src/features/beta/plugin.py", "y = 2\n")
        git(untested, "commit", "-qam", "touch beta")
        kept = GuidelinesDomain(context(untested)).baseline(mode="prune")
        assert "plugins.beta.kit-tests" in (untested / "docs/guidelines/baseline.txt").read_text()
        assert all(c.rule != "plugins.beta.kit-tests" for c in kept.changes)

        put(untested, "src/features/beta/tests/test_it.py", "x = 1\n")
        git(untested, "add", "-A")
        git(untested, "commit", "-qm", "test beta")
        pruned = GuidelinesDomain(context(untested)).baseline(mode="prune")
        assert [(c.rule, c.reason) for c in pruned.changes] == [
            ("plugins.beta.kit-tests", "the change fixed every finding it held")
        ]

    def test_the_users_routes_refuse_a_structure_rule(self, untested):
        domain = GuidelinesDomain(context(untested))
        with pytest.raises(EditRefused, match="derived from the plugins map"):
            domain.plan_except(PRESENCE, REGISTRY, by="o", reason="r", today=DAY)
