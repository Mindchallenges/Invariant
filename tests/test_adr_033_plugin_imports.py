"""ADR-033 increment 2: the import rules derived from the plugins map.

D7, D9, D10, D20, D23 and ruling 26, as DEC_ADR_033_I2 builds them: a filled
map derives ``plugins.host-imports-entry-only``,
``plugins.composition-root-entry-only`` and ``plugins.<id>.imports-declared``
on the block's evidence (``imports``, ``fitness`` with ``plugins.test``, or
judgement); the boundary lists gain ``except``; ``Reference`` gains an
external form the Python, Dart and TypeScript adapters report, which only a
derived plug-in rule judges.

The deliverable is :class:`TestDeliverablePython`, :class:`TestDeliverableDart`
and :class:`TestDeliverableTypeScript`: in a toy tree of each language, host
code importing a plug-in, the composition root importing past an entry point,
a plug-in importing another's internals, an undeclared plug-in, an undeclared
capability's surface, and an external plug-in's package outside the root are
each a finding, and declared imports are clean.
"""

from __future__ import annotations

import copy
import datetime
import json
from dataclasses import replace
from pathlib import Path
from typing import ClassVar

import pytest
import yaml
from test_adr_032_user_rules import context, git
from test_domains import git_project
from test_guidelines_domain import RULESET_REL, write

from invariant.adapters import get_adapter
from invariant.adapters.base import Reference
from invariant.core import findings, guidelines
from invariant.core.findings import FitnessAnswer, evaluate
from invariant.core.guidelines import RulesetError, parse
from invariant.core.rules import RuleContext, all_rules
from invariant.core.rules import evaluate as evaluate_rules
from invariant.domains.guidelines import EditRefused, GuidelinesDomain

REGISTERED = frozenset(spec.id for spec in all_rules())
HOST = "plugins.host-imports-entry-only"
ROOT = "plugins.composition-root-entry-only"
#: The import rules' names; the structure rules (increment 3) are derived beside them.
IMPORT_RULES = (
    guidelines.HOST_IMPORTS_RULE, guidelines.ROOT_IMPORTS_RULE,
    guidelines.DECLARED_IMPORTS_RULE,
)
PY = get_adapter("python")
DART = get_adapter("dart")
NODE = get_adapter("node")
DAY = datetime.date(2026, 11, 24)


def block(**over) -> dict:
    """A plugins block over the toy Python tree: three in-repo plug-ins and an
    external one. ``beta`` requires ``alpha`` and declares ``network``;
    ``gamma`` requires the external ``ext``; nothing requires ``gamma``."""
    body = {
        "owner": "user",
        "severity": "blocker",
        "evidence": "imports",
        "host": {
            "composition_root": ["src/app/main.py"],
            "sdk": {"surface": ["src/sdk/**"]},
        },
        "capabilities": ["network", "storage"],
        "capability_surfaces": {"network": ["src/sdk/net/**"]},
        "removal_test": {"selector": "tests/removal.py::{mode}::{plugin}"},
        "map": [
            {
                "id": "alpha", "title": "Alpha",
                "root": "src/features/alpha", "paths": ["src/features/alpha/**"],
                "entry": ["src/features/alpha/plugin.py"],
                "surface": ["src/features/alpha/api.py"],
            },
            {
                "id": "beta", "title": "Beta",
                "root": "src/features/beta", "paths": ["src/features/beta/**"],
                "entry": ["src/features/beta/plugin.py"],
                "requires": ["alpha"], "capabilities": ["network"],
            },
            {
                "id": "gamma", "title": "Gamma",
                "root": "src/features/gamma", "paths": ["src/features/gamma/**"],
                "entry": ["src/features/gamma/plugin.py"],
                "requires": ["ext"],
            },
            {
                "id": "ext", "title": "External",
                "source": {"package": "example-ext", "version": ">=1.0.0"},
            },
        ],
    }
    body.update(over)
    return body


def ruleset_text(plugins: dict, *, version: int = 3, rules: list | None = None) -> str:
    return yaml.safe_dump(
        {"version": version, "sections": [], "rules": rules or [], "plugins": plugins},
        sort_keys=False,
    )


def load(plugins: dict | None = None, **kwargs):
    kwargs.setdefault("engines", {"imports", "mask"})
    kwargs.setdefault("sources", ("**/*.py",))
    return parse(ruleset_text(block() if plugins is None else plugins),
                 registered=REGISTERED, **kwargs)


def import_rules(ruleset) -> list:
    """The ruleset's import rules, without increment 3's structure rules."""
    return [r for r in ruleset.rules
            if r.plugin_rule is not None and r.plugin_rule.name in IMPORT_RULES]


def refused(plugins: dict, **kwargs) -> str:
    with pytest.raises(RulesetError) as caught:
        load(plugins, **kwargs)
    return "; ".join(caught.value.problems)


# -- the derivation ------------------------------------------------------------------


class TestTheDerivation:
    def test_a_filled_map_derives_the_host_root_and_one_rule_per_in_repo_plugin(self):
        ruleset = load()
        ids = [rule.id for rule in import_rules(ruleset)]
        assert ids == [
            HOST, ROOT, "plugins.alpha.imports-declared", "plugins.beta.imports-declared",
            "plugins.gamma.imports-declared",
        ]
        assert [s.id for s in ruleset.sections] == ["plugins"]
        assert ruleset.sections[0].title == "Plug-ins"

    def test_an_empty_map_derives_nothing(self):
        ruleset = load(block(map=[]))
        assert ruleset.rules == ()
        assert "the plugins map names no plug-in" in ruleset.notes

    def test_each_rule_takes_the_blocks_severity_owner_and_the_default_phases(self):
        ruleset = load(block(severity="warn", owner="project"))
        for rule in ruleset.rules:
            assert (rule.severity, rule.owner) == ("warn", "project")
            assert rule.phases == ("design", "review", "landing")
            assert rule.section == "plugins"
            assert rule.plugin_rule is not None

    def test_a_block_at_off_pauses_every_derived_rule(self):
        ruleset = load(block(severity="off"))
        assert ruleset.rules == ()
        assert {rule.id for rule in ruleset.paused} >= {HOST, ROOT}

    def test_the_host_rule_applies_to_the_sources_less_the_root_and_the_plugins(self):
        rule = load().by_id(HOST)
        assert rule.applies_to == ("**/*.py",)
        assert rule.exclude == ("src/app/main.py",)
        assert rule.check.forbid == (
            "src/features/alpha/**", "src/features/beta/**", "src/features/gamma/**",
        )
        assert rule.check.packages == ("example-ext",)
        assert guidelines.covers(rule, "src/host/util.py")
        assert not guidelines.covers(rule, "src/app/main.py")
        assert not guidelines.covers(rule, "src/features/alpha/internal.py")

    def test_with_no_sources_handed_the_host_rule_applies_everywhere(self):
        rule = parse(ruleset_text(block()), registered=REGISTERED).by_id(HOST)
        assert rule.applies_to == ("**",)

    def test_a_file_a_plugins_exclude_names_is_host_code(self):
        body = block()
        body["map"][0]["exclude"] = ["src/features/alpha/shared.py"]
        ruleset = load(body)
        assert guidelines.covers(ruleset.by_id(HOST), "src/features/alpha/shared.py")
        assert not guidelines.covers(
            ruleset.by_id("plugins.alpha.imports-declared"), "src/features/alpha/shared.py"
        )

    def test_the_root_rule_forbids_every_plugin_except_its_entry(self):
        rule = load().by_id(ROOT)
        assert rule.applies_to == ("src/app/main.py",)
        assert rule.check.forbid == (
            "src/features/alpha/**", "src/features/beta/**", "src/features/gamma/**",
        )
        assert rule.check.except_ == (
            "src/features/alpha/plugin.py", "src/features/beta/plugin.py",
            "src/features/gamma/plugin.py",
        )
        assert rule.check.packages == ()

    def test_no_composition_root_derives_no_root_rule(self):
        body = block()
        body["host"] = {"sdk": {"surface": ["src/sdk/**"]}}
        assert load(body).by_id(ROOT) is None

    def test_imports_declared_lists_own_sdk_required_and_capability_surfaces(self):
        ruleset = load()
        beta = ruleset.by_id("plugins.beta.imports-declared")
        assert beta.applies_to == ("src/features/beta/**",)
        assert beta.check.only == (
            "src/features/beta/**", "src/sdk/**", "src/features/alpha/api.py",
            "src/sdk/net/**",
        )
        assert beta.check.except_ == ()
        assert beta.check.packages == ("example-ext",)
        alpha = ruleset.by_id("plugins.alpha.imports-declared")
        assert alpha.check.except_ == ("src/sdk/net/**",)
        gamma = ruleset.by_id("plugins.gamma.imports-declared")
        assert gamma.check.packages == ()

    def test_a_required_plugin_with_no_surface_offers_its_entry(self):
        body = block()
        body["map"][2]["requires"] = ["beta"]
        gamma = load(body).by_id("plugins.gamma.imports-declared")
        assert "src/features/beta/plugin.py" in gamma.check.only

    def test_statements_are_written_from_the_titles(self):
        ruleset = load()
        assert ruleset.by_id(HOST).statement.startswith("Host code imports no plug-in")
        beta = ruleset.by_id("plugins.beta.imports-declared")
        assert beta.title == "Beta imports only what it declares"
        assert "Fix:" in beta.statement

    def test_a_derived_id_a_declared_rule_holds_is_refused(self):
        rule = {
            "id": HOST, "section": "plugins", "title": "t", "statement": "s",
            "severity": "warn", "phases": ["review"], "applies_to": ["**/*.py"],
            "check": {"kind": "judgement", "evidence": "citation", "scope": "diff"},
        }
        text = yaml.safe_dump({"version": 3, "sections": [{"id": "plugins", "title": "P"}],
                               "rules": [rule], "plugins": block()}, sort_keys=False)
        with pytest.raises(RulesetError, match="derived from the plugins map"):
            parse(text, registered=REGISTERED, engines={"imports"})


class TestNotes:
    def test_an_empty_sdk_surface_is_noted_and_stated(self):
        body = block()
        body["host"] = {"composition_root": ["src/app/main.py"]}
        body["capability_surfaces"] = {}
        ruleset = load(body)
        assert ("the host SDK surface names no file, so a plug-in may import no host code"
                in ruleset.notes)
        assert "imports no host code" in ruleset.by_id("plugins.alpha.imports-declared").statement

    def test_a_plugin_with_no_entry_is_noted(self):
        body = block()
        del body["map"][2]["entry"]
        ruleset = load(body)
        assert ("plug-in gamma names no entry point, so the composition root may import "
                "none of its files") in ruleset.notes


# -- the composition root inside a plug-in (D9, the check I1 moved here) ----------------


class TestGlobbedRoot:
    def test_a_globbed_root_naming_a_plugin_file_is_refused(self):
        body = block()
        body["host"]["composition_root"] = ["src/**/main.py"]
        problems = refused(body, files=lambda: ["src/app/main.py", "src/features/beta/main.py"])
        assert "src/**/main.py" in problems and "src/features/beta/main.py" in problems
        assert "inside plug-in beta" in problems

    def test_a_globbed_root_naming_only_host_files_loads(self):
        body = block()
        body["host"]["composition_root"] = ["src/app/*.py"]
        assert load(body, files=lambda: ["src/app/main.py", "src/features/beta/x.py"])

    def test_a_file_a_plugin_excludes_is_not_inside_it(self):
        body = block()
        body["host"]["composition_root"] = ["src/**/main.py"]
        body["map"][1]["exclude"] = ["src/features/beta/main.py"]
        assert load(body, files=lambda: ["src/features/beta/main.py"])

    def test_files_git_cannot_list_are_noted_not_refused(self):
        body = block()
        body["host"]["composition_root"] = ["src/**/main.py"]
        ruleset = load(body, files=lambda: None)
        assert any("could not be compared" in note for note in ruleset.notes)

    def test_without_a_files_callable_no_comparison_is_made(self):
        body = block()
        body["host"]["composition_root"] = ["src/**/main.py"]
        assert load(body)

    def test_the_files_are_asked_only_for_a_globbed_root(self):
        asked = []
        load(block(), files=lambda: asked.append(1) or [])
        assert asked == []


class TestGlobbedRootInTheTree:
    """``core/rules`` hands the load the tree's files: tracked, and untracked
    but not ignored."""

    def verdict(self, root: Path):
        ctx = RuleContext(manifest=context(root).manifest, cwd=root,
                          session={"files": [], "base": ""})
        (result,) = evaluate_rules(["guidelines.ruleset_valid"], ctx)
        return result.verdict

    def test_an_untracked_plugin_file_the_root_glob_names_is_refused(self, mapped):
        body = block()
        body["host"]["composition_root"] = ["src/**/main.py"]
        write(mapped, RULESET_REL, ruleset_text(body))
        assert self.verdict(mapped).ok
        put(mapped, "src/features/gamma/main.py", "x = 1\n")
        verdict = self.verdict(mapped)
        assert not verdict.ok
        assert "src/features/gamma/main.py, inside plug-in gamma" in verdict.detail

    def test_files_git_cannot_list_are_noted(self, mapped, monkeypatch):
        body = block()
        body["host"]["composition_root"] = ["src/**/main.py"]
        write(mapped, RULESET_REL, ruleset_text(body))
        monkeypatch.setattr("invariant.core.git.files_under", lambda *a, **k: None)
        verdict = self.verdict(mapped)
        assert verdict.ok
        assert "could not be compared" in verdict.detail

    def test_an_ignored_file_is_not_compared(self, mapped):
        body = block()
        body["host"]["composition_root"] = ["src/**/main.py"]
        write(mapped, RULESET_REL, ruleset_text(body))
        put(mapped, ".gitignore", "src/features/gamma/main.py\n")
        put(mapped, "src/features/gamma/main.py", "x = 1\n")
        assert self.verdict(mapped).ok


# -- the fallbacks by the block's evidence ------------------------------------------------


class TestEvidence:
    def test_imports_with_no_imports_adapter_is_refused_naming_the_alternatives(self):
        problems = refused(block(), engines={"mask"})
        assert "evidence: judgement" in problems and "plugins.test" in problems

    def test_fitness_derives_fitness_boundaries_naming_the_blocks_test(self):
        ruleset = load(block(evidence="fitness", test="tests/test_plugins.py"), engines=set())
        for rule in import_rules(ruleset):
            assert (rule.check.kind, rule.check.engine) == ("boundary", "fitness")
            assert rule.check.test == "tests/test_plugins.py"
            assert not guidelines.baselined(rule)

    def test_fitness_needs_its_test_and_only_fitness_takes_one(self):
        assert "evidence fitness needs test" in refused(block(evidence="fitness"))
        assert "test belongs to evidence fitness" in refused(block(test="tests/x.py"))
        assert load(block(test=None))

    def test_judgement_derives_judgement_rules_with_the_same_statements(self):
        imports = load()
        judged = load(block(evidence="judgement"), engines=set())
        for rule in import_rules(judged):
            assert rule.check.kind == "judgement"
            assert (rule.check.evidence, rule.check.verdict_scope) == ("citation", "diff")
            assert rule.statement == imports.by_id(rule.id).statement

    def test_an_imports_rule_is_baselined(self):
        assert guidelines.baselined(load().by_id(HOST))


# -- ruling 26: an external plug-in's import names ---------------------------------------


class TestImportNames:
    def test_the_package_name_normalised_is_the_import_name(self):
        assert guidelines.package_key("Example_Ext") == "example-ext"
        assert load().by_id(HOST).check.packages == ("example-ext",)

    def test_import_names_the_package_is_imported_by(self):
        body = block()
        body["map"][3]["source"]["import"] = ["ext_core", "ExtUI"]
        assert load(body).by_id(HOST).check.packages == ("ext-core", "extui")

    @pytest.mark.parametrize("value", ["ext_core", [], [""], [1]])
    def test_import_must_be_a_list_of_names(self, value):
        body = block()
        body["map"][3]["source"]["import"] = value
        assert "import must be a non-empty list of import names" in refused(body)


# -- the boundary lists' except (D9) --------------------------------------------------------


def boundary_rule(check: dict) -> dict:
    return {
        "id": "arch.no-tools", "section": "arch", "title": "No tools",
        "statement": "s", "severity": "blocker", "phases": ["review"],
        "applies_to": ["app/**"], "check": {"kind": "boundary", "engine": "imports", **check},
    }


def hand_written(check: dict, *, version: int = 3):
    text = yaml.safe_dump({
        "version": version, "sections": [{"id": "arch", "title": "Arch"}],
        "rules": [boundary_rule(check)],
    }, sort_keys=False)
    return parse(text, registered=REGISTERED, engines={"imports"})


class Ref:
    def __init__(self, target: str, line: int, text: str, package: str | None = None):
        self.target, self.line, self.text, self.package = target, line, text, package


def found(rule, refs: list, rel: str = "app/a.py"):
    result = evaluate([rule], [rel], read=lambda r: b"x\n", mask=lambda *a: None,
                      references=lambda r: refs)
    return [(f.status, f.target) for f in result.findings]


class TestExcept:
    def test_forbid_less_except(self):
        rule = hand_written({"forbid": ["tools/**"], "except": ["tools/api.py"]}).rules[0]
        assert rule.check.except_ == ("tools/api.py",)
        assert found(rule, [Ref("tools/api.py", 1, "a"), Ref("tools/db.py", 2, "b")]) == [
            ("new", "tools/db.py"),
        ]

    def test_only_less_except(self):
        rule = hand_written({"only": ["lib/**"], "except": ["lib/secret.py"]}).rules[0]
        assert found(rule, [Ref("lib/ok.py", 1, "a"), Ref("lib/secret.py", 2, "b")]) == [
            ("new", "lib/secret.py"),
        ]

    def test_except_is_a_version_3_key(self):
        with pytest.raises(RulesetError, match="except is a version 3 key"):
            hand_written({"forbid": ["tools/**"], "except": ["tools/a.py"]}, version=2)

    @pytest.mark.parametrize(("check", "said"), [
        ({"forbid": ["tools/**"], "except": []}, "except names nothing"),
        ({"forbid": ["tools/**"], "except": "tools/a.py"}, "not a bare string"),
        ({"forbid": ["tools/**"], "except": ["tools/**"]}, "except repeats forbid glob"),
        ({"engine": "fitness", "test": "t.py", "except": ["x/**"]}, "names its test in place"),
    ])
    def test_what_except_refuses(self, check, said):
        with pytest.raises(RulesetError, match=said):
            hand_written(check)

    def test_the_summary_names_the_except(self):
        ruleset = hand_written({"forbid": ["tools/**"], "except": ["tools/api.py"]})
        text = guidelines.render_checklist(ruleset, "markdown", source=RULESET_REL)
        assert "may not reference `tools/**`, except `tools/api.py`" in text

    def test_a_hand_written_rule_ignores_external_references(self):
        rule = hand_written({"only": ["lib/**"]}).rules[0]
        assert found(rule, [Ref("", 1, "import x", package="x")]) == []


# -- the evaluator over the map ------------------------------------------------------------


class TestEvaluation:
    def test_a_file_two_plugins_hold_is_unanswerable_naming_both(self):
        body = block()
        body["map"][1]["paths"] = ["src/features/beta/**", "src/features/alpha/shared.py"]
        rule = load(body).by_id("plugins.alpha.imports-declared")
        result = evaluate([rule], ["src/features/alpha/shared.py"], read=lambda r: b"",
                          mask=lambda *a: None, references=lambda r: [])
        (finding,) = result.findings
        assert finding.status == "unanswerable"
        assert "2 plug-ins, alpha and beta" in finding.note

    def test_an_external_finding_is_fingerprinted_by_its_package(self):
        rule = load().by_id(HOST)
        result = evaluate([rule], ["src/host/a.py"], read=lambda r: b"",
                          mask=lambda *a: None,
                          references=lambda r: [Ref("", 3, "import example_ext", "example_ext")])
        (finding,) = result.findings
        assert finding.target == "package example_ext"
        assert finding.fingerprint == findings.fingerprint(
            HOST, "import example_ext", "package:example-ext"
        )

    @pytest.mark.parametrize(("target", "crosses"), [
        ("src/host/util.py", True),
        ("src/sdk/api.py", False),
        ("src/sdk/net/http.py", True),
        ("src/features/alpha/api.py", True),
        ("src/features/alpha/plugin.py", True),
        ("src/features/gamma/x.py", False),
    ])
    def test_what_gamma_may_import(self, target, crosses):
        """Gamma requires only the external plug-in and declares no capability."""
        rule = load().by_id("plugins.gamma.imports-declared")
        result = evaluate([rule], ["src/features/gamma/x.py"], read=lambda r: b"",
                          mask=lambda *a: None, references=lambda r: [Ref(target, 1, "i")])
        assert bool(result.findings) is crosses

    def test_a_rule_whose_plugin_left_the_map_crosses_nothing(self):
        rule = load().by_id("plugins.gamma.imports-declared")
        orphan = guidelines.PluginRule(
            guidelines.DECLARED_IMPORTS_RULE, guidelines.PluginMap(plugins=()), plugin="gamma"
        )
        assert not findings._crosses(replace(rule, plugin_rule=orphan), "src/x.py")

    def test_a_fitness_rule_answers_from_the_test(self):
        ruleset = load(block(evidence="fitness", test="tests/t.py"), engines=set())
        rule = ruleset.by_id("plugins.beta.imports-declared")
        result = evaluate([rule], ["src/features/beta/a.py"], read=lambda r: b"",
                          mask=lambda *a: None, references=lambda r: [],
                          fitness=lambda s: FitnessAnswer("fail", "red"))
        (finding,) = result.findings
        assert (finding.status, finding.target) == ("new", "tests/t.py")

    def test_a_fitness_rule_still_names_a_file_two_plugins_hold(self):
        body = block(evidence="fitness", test="tests/t.py")
        body["map"][1]["paths"] = ["src/features/beta/**", "src/features/alpha/x.py"]
        rule = load(body, engines=set()).by_id("plugins.alpha.imports-declared")
        result = evaluate([rule], ["src/features/alpha/x.py"], read=lambda r: b"",
                          mask=lambda *a: None, references=lambda r: [],
                          fitness=lambda s: FitnessAnswer("pass"))
        assert [f.status for f in result.findings] == ["unanswerable"]


# -- rendering, selection and the user's routes ---------------------------------------------


class TestRulesLikeAnyOther:
    def test_rendered_with_the_derived_note_and_the_lists(self):
        text = guidelines.render_checklist(load(), "markdown", source=RULESET_REL)
        assert "Derived from the plugins map (plug-in Beta): change the map, not this rule" in text
        assert ("Derived from the plugins map (the host: every source file no plug-in "
                "holds): change the map, not this rule") in text
        assert "may not import the packages `example-ext`" in text
        assert "except `src/features/alpha/plugin.py`" in text

    def test_selected_by_the_files_they_cover(self):
        ruleset = load()
        chosen = guidelines.select(ruleset, ["review"], ["src/features/beta/a.py"])
        assert [r.id for r in chosen] == [
            "plugins.beta.imports-declared", "plugins.beta.removal-test", "plugins.beta.entry",
        ]
        chosen = guidelines.select(ruleset, ["review"], ["src/host/a.py"])
        assert [r.id for r in chosen] == [HOST]

    def test_a_derived_rule_is_not_the_user_rulings_concern(self):
        before = load()
        body = block()
        body["map"] = body["map"][:1]
        after = load(body)
        assert guidelines.unruled_changes(before, after) == ()

    def test_definitions_compare_their_lists(self):
        before = load().by_id(HOST)
        body = block()
        body["map"][0]["paths"] = ["src/features/alpha/**", "src/other/**"]
        assert guidelines.definition_of(before) != guidelines.definition_of(
            load(body).by_id(HOST)
        )


@pytest.fixture
def mapped(tmp_path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    write(root, RULESET_REL, ruleset_text(block()))
    write(root, "src/host/util.py", "x = 1\n")
    git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
                       "guidelines": {"ruleset": RULESET_REL}})
    git(root, "checkout", "-q", "-b", "work")
    return root


class TestTheUsersRoutes:
    def test_except_loosen_and_retire_refuse_a_derived_plugin_rule(self, mapped):
        domain = GuidelinesDomain(context(mapped))
        with pytest.raises(EditRefused, match="derived from the plugins map"):
            domain.plan_except(HOST, "src/host/util.py", by="o", reason="r", today=DAY)
        with pytest.raises(EditRefused, match="derived from the plugins map"):
            domain.plan_loosen(HOST, level="warn", by="o", reason="r", today=DAY)
        with pytest.raises(EditRefused, match="derived from the plugins map"):
            domain.plan_retire(HOST, by="o", reason="r", today=DAY)


# -- Reference's external form (D20) ----------------------------------------------------------


def put(root: Path, rel: str, text: str = "") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def externals(adapter, root: Path, rel: str) -> list[str | None]:
    answer = adapter.references(root / rel, Path(rel), root)
    assert answer is not None
    return [ref.package for ref in answer if ref.package is not None]


class TestExternalReferences:
    def test_the_external_form_names_the_package_and_no_target(self):
        ref = Reference.external("example-ext", 3, "import example_ext")
        assert (ref.target, ref.line, ref.text, ref.package) == (
            "", 3, "import example_ext", "example-ext"
        )
        assert Reference("a.py", 1, "x").package is None

    def test_python_names_the_first_segment_never_the_standard_library(self, tmp_path):
        put(tmp_path, "app/__init__.py")
        put(tmp_path, "app/a.py", (
            "from __future__ import annotations\nimport os, json\nimport yaml.constructor\n"
            "from google.cloud import storage\nfrom . import b\nimport app\n"
            "import yaml\n"
        ))
        put(tmp_path, "app/b.py")
        assert externals(PY, tmp_path, "app/a.py") == ["yaml", "google", "yaml"]

    def test_python_reports_each_alias_of_one_statement(self, tmp_path):
        put(tmp_path, "a.py", "import requests, sys, numpy.linalg\n")
        answer = PY.references(tmp_path / "a.py", Path("a.py"), tmp_path)
        assert [(r.package, r.line) for r in answer] == [("requests", 1), ("numpy", 1)]

    def test_dart_names_a_package_the_project_does_not_declare(self, tmp_path):
        put(tmp_path, "pubspec.yaml", "name: app\n")
        put(tmp_path, "lib/x.dart", "")
        put(tmp_path, "lib/a.dart", (
            "import 'dart:async';\nimport 'package:http/http.dart';\n"
            "import 'package:app/x.dart';\nexport 'package:example_ext/ext.dart';\n"
        ))
        assert externals(DART, tmp_path, "lib/a.dart") == ["http", "example_ext"]

    def test_typescript_names_bare_and_scoped_packages_never_builtins(self, tmp_path):
        put(tmp_path, "package.json", "{}\n")
        put(tmp_path, "src/a.ts", (
            "import React from 'react';\nimport { z } from '@scope/lib/sub';\n"
            "import fs from 'node:fs';\nconst p = require('path');\n"
            "import x from 'fs/promises';\nimport y from 'lodash/get';\n"
            "import w from 'https://example.invalid/m.js';\nimport v from '@scope';\n"
            "import u from '../../../outside/x';\n"
        ))
        assert externals(NODE, tmp_path, "src/a.ts") == ["react", "@scope/lib", "lodash"]


# -- the deliverable: mechanical_clean over toy trees ---------------------------------------


def mechanical_clean(root: Path, ecosystem: str, files: list[str]):
    m = git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": [ecosystem]},
                           "guidelines": {"ruleset": RULESET_REL}})
    ctx = RuleContext(manifest=m, cwd=root, session={"files": files, "base": ""})
    (result,) = evaluate_rules(["guidelines.mechanical_clean"], ctx)
    return result.verdict


def retarget(plugins: dict, mapping: dict[str, str]) -> dict:
    """The toy block with every glob's language spelled for another tree."""
    text = json.dumps(plugins)
    for old, new in mapping.items():
        text = text.replace(old, new)
    return json.loads(text)


class _Deliverable:
    """One toy tree per language: ``files`` the language's spelling of each
    import the cases make, keyed by case."""

    ecosystem: str
    imports: ClassVar[dict[str, str]]
    mapping: ClassVar[dict[str, str]] = {}

    def base(self, root: Path) -> None:
        raise NotImplementedError

    def path(self, rel: str) -> str:
        for old, new in self.mapping.items():
            rel = rel.replace(old, new)
        return rel

    def run(self, tmp_path: Path, where: str, case: str):
        root = tmp_path / "proj"
        write(root, RULESET_REL, ruleset_text(retarget(copy.deepcopy(block()), self.mapping)))
        self.base(root)
        rel = self.path(where)
        put(root, rel, self.imports[case])
        return mechanical_clean(root, self.ecosystem, [rel]), rel

    def test_host_code_importing_a_plugin_is_a_finding(self, tmp_path):
        verdict, rel = self.run(tmp_path, "src/host/util.py", "alpha_api")
        assert not verdict.ok
        assert f"{HOST} {rel}:1 -> {self.path('src/features/alpha/api.py')}" in verdict.message

    def test_the_root_importing_past_an_entry_point_is_a_finding(self, tmp_path):
        verdict, rel = self.run(tmp_path, "src/app/main.py", "alpha_internal")
        assert not verdict.ok
        assert (f"{ROOT} {rel}:1 -> {self.path('src/features/alpha/internal.py')}"
                in verdict.message)

    def test_the_root_importing_an_entry_point_and_an_external_plugin_is_clean(self, tmp_path):
        verdict, _rel = self.run(tmp_path, "src/app/main.py", "root_clean")
        assert verdict.ok, verdict.message

    def test_a_plugin_importing_anothers_internals_is_a_finding(self, tmp_path):
        verdict, rel = self.run(tmp_path, "src/features/beta/use.py", "alpha_internal")
        assert not verdict.ok
        assert (f"plugins.beta.imports-declared {rel}:1 -> "
                f"{self.path('src/features/alpha/internal.py')}") in verdict.message

    def test_an_undeclared_plugin_is_a_finding(self, tmp_path):
        verdict, rel = self.run(tmp_path, "src/features/beta/use.py", "gamma_entry")
        assert not verdict.ok
        assert (f"plugins.beta.imports-declared {rel}:1 -> "
                f"{self.path('src/features/gamma/plugin.py')}") in verdict.message

    def test_an_undeclared_capabilitys_surface_is_a_finding(self, tmp_path):
        verdict, rel = self.run(tmp_path, "src/features/alpha/use.py", "network")
        assert not verdict.ok
        assert (f"plugins.alpha.imports-declared {rel}:1 -> "
                f"{self.path('src/sdk/net/http.py')}") in verdict.message

    def test_an_external_plugins_package_outside_the_root_is_a_finding(self, tmp_path):
        verdict, rel = self.run(tmp_path, "src/host/util.py", "external")
        assert not verdict.ok
        assert f"{HOST} {rel}:1 -> package " in verdict.message

    def test_an_external_plugin_a_plugin_does_not_require_is_a_finding(self, tmp_path):
        verdict, rel = self.run(tmp_path, "src/features/alpha/use.py", "external")
        assert not verdict.ok
        assert f"plugins.alpha.imports-declared {rel}:1 -> package " in verdict.message

    def test_declared_imports_are_clean(self, tmp_path):
        verdict, _rel = self.run(tmp_path, "src/features/beta/use.py", "beta_declared")
        assert verdict.ok, verdict.message

    def test_a_required_external_plugin_is_clean(self, tmp_path):
        verdict, _rel = self.run(tmp_path, "src/features/gamma/use.py", "external")
        assert verdict.ok, verdict.message


PY_FILES = [
    "src/sdk/__init__.py", "src/sdk/api.py", "src/sdk/net/__init__.py", "src/sdk/net/http.py",
    "src/host/__init__.py", "src/app/__init__.py", "src/app/main.py",
    "src/features/__init__.py",
    *(f"src/features/{p}/{f}" for p in ("alpha", "beta", "gamma")
      for f in ("__init__.py", "plugin.py", "api.py", "internal.py")),
]


class TestDeliverablePython(_Deliverable):
    ecosystem = "python"
    imports: ClassVar[dict[str, str]] = {
        "alpha_api": "from features.alpha import api\n",
        "alpha_internal": "from features.alpha import internal\n",
        "root_clean": "from features.alpha import plugin\nimport example_ext\nimport yaml\n",
        "gamma_entry": "from features.gamma import plugin\n",
        "network": "from sdk.net import http\n",
        "external": "import example_ext.client\n",
        "beta_declared": (
            "from features.alpha import api\nfrom sdk import api as sdk_api\n"
            "from sdk.net import http\nfrom features.beta import internal\nimport yaml\n"
            "from . import plugin\n"
        ),
    }

    def base(self, root: Path) -> None:
        for rel in PY_FILES:
            put(root, rel, "x = 1\n")


DART_MAP = {"src/": "lib/", ".py": ".dart"}


class TestDeliverableDart(_Deliverable):
    ecosystem = "dart"
    mapping = DART_MAP
    imports: ClassVar[dict[str, str]] = {
        "alpha_api": "import 'package:app/features/alpha/api.dart';\n",
        "alpha_internal": "import 'package:app/features/alpha/internal.dart';\n",
        "root_clean": (
            "import 'package:app/features/alpha/plugin.dart';\n"
            "import 'package:example_ext/ext.dart';\nimport 'package:http/http.dart';\n"
        ),
        "gamma_entry": "import '../gamma/plugin.dart';\n",
        "network": "import 'package:app/sdk/net/http.dart';\n",
        "external": "import 'package:example_ext/ext.dart';\n",
        "beta_declared": (
            "import 'package:app/features/alpha/api.dart';\n"
            "import 'package:app/sdk/api.dart';\nimport 'package:app/sdk/net/http.dart';\n"
            "import 'internal.dart';\nimport 'dart:async';\n"
        ),
    }

    def base(self, root: Path) -> None:
        put(root, "pubspec.yaml", "name: app\n")
        for rel in PY_FILES:
            if not rel.endswith("__init__.py"):
                put(root, self.path(rel), "class X {}\n")


TS_MAP = {".py": ".ts"}


class TestDeliverableTypeScript(_Deliverable):
    ecosystem = "node"
    mapping = TS_MAP
    imports: ClassVar[dict[str, str]] = {
        "alpha_api": "import { a } from '@/features/alpha/api';\n",
        "alpha_internal": "import { a } from '@/features/alpha/internal';\n",
        "root_clean": (
            "import { p } from '@/features/alpha/plugin';\n"
            "import ext from 'example-ext';\nimport React from 'react';\n"
        ),
        "gamma_entry": "import { p } from '../gamma/plugin';\n",
        "network": "import { h } from '@/sdk/net/http';\n",
        "external": "import ext from 'example-ext/client';\n",
        "beta_declared": (
            "import { a } from '@/features/alpha/api';\nimport { s } from '@/sdk/api';\n"
            "import { h } from '../../sdk/net/http';\nimport { i } from './internal';\n"
            "import fs from 'node:fs';\n"
        ),
    }

    def base(self, root: Path) -> None:
        put(root, "package.json", "{}\n")
        put(root, "tsconfig.json", json.dumps(
            {"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]}}}
        ))
        for rel in PY_FILES:
            if not rel.endswith("__init__.py"):
                put(root, self.path(rel), "export const x = 1;\n")
