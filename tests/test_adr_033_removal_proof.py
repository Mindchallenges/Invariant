"""ADR-033 increment 4: the removal proof.

D3, D15, D16 and D19, as DEC_ADR_033_I4 builds them: the removal selector
template filled per run (``{plugin}``, ``{mode}``, ``{profile}``) and a plug-in's
own override; the derived ``plugins.<id>.removal-test`` rule; the registered
gate ``plugins.removal_proven`` and its profile levels; the runs a change owes;
and the daily matrix the sweep runs and records.

The deliverable is :class:`TestDeliverable`: a change touching one plug-in owes
its absent and locked runs and its dependants'; one touching the SDK owes
empty; a recorded red run blocks under standard and warns under loose; a sweep
records the full matrix and every profile; no change owes the whole matrix.
"""

from __future__ import annotations

import subprocess
from datetime import date
from pathlib import Path

import pytest
import yaml
from test_adr_032_user_rules import context, gate, git
from test_adr_033_plugin_imports import put
from test_domains import git_project
from test_guidelines_domain import RULESET_REL

from invariant.core import findings, guidelines
from invariant.core import git as core_git
from invariant.core import sweep as core_sweep
from invariant.core.errors import ManifestError
from invariant.core.findings import evaluate
from invariant.core.guidelines import RemovalRun, RulesetError, parse
from invariant.core.machines import GUIDELINES_GATES
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.rules import all_rules, removal_matrix
from invariant.core.store import JsonStore
from invariant.domains.sweep import SweepDomain

REGISTERED = frozenset(spec.id for spec in all_rules())
RULE = "plugins.removal_proven"
TEMPLATE = "tests/removal_test.py::test_{mode}[{plugin}-{profile}]"
OWN = "tests/feature_removal.py::{mode}::{plugin}"
RULED = {"by": "owner", "date": "2026-11-24", "reason": "ruled"}


def block(**over) -> dict:
    """``base`` (essential), ``feat`` requiring it with its own selector,
    ``paid`` requiring ``feat`` and needing an entitlement, ``free`` on its
    own, and the external ``ext`` requiring ``base``."""
    body = {
        "owner": "user",
        "severity": "blocker",
        "evidence": "imports",
        "host": {
            "composition_root": ["src/app/main.py"],
            "sdk": {"surface": ["src/sdk/**"]},
        },
        "tiers": [{"id": "pro", "grants": ["paid.use"]}],
        "build_profiles": [
            {"id": "lite", "plugins": ["base", "free"]},
            {"id": "pro-build", "plugins": ["base", "feat", "paid"], "tier": "pro"},
        ],
        "removal_test": {"selector": TEMPLATE},
        "map": [
            {
                "id": "base", "title": "Base", "root": "src/features/base",
                "paths": ["src/features/base/**"], "entry": ["src/features/base/plugin.py"],
                "essential": {"reason": "the host starts with it", "ruled": RULED},
            },
            {
                "id": "feat", "title": "Feat", "root": "src/features/feat",
                "paths": ["src/features/feat/**"], "entry": ["src/features/feat/plugin.py"],
                "requires": ["base"], "removal_test": {"selector": OWN},
            },
            {
                "id": "paid", "title": "Paid", "root": "src/features/paid",
                "paths": ["src/features/paid/**"], "entry": ["src/features/paid/plugin.py"],
                "requires": ["feat"], "entitlements": ["paid.use"],
            },
            {
                "id": "free", "title": "Free", "root": "src/features/free",
                "paths": ["src/features/free/**"], "entry": ["src/features/free/plugin.py"],
            },
            {
                "id": "ext", "title": "External",
                "source": {"package": "example-ext", "version": ">=1.0.0"},
                "requires": ["base"],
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
    kwargs.setdefault("location", RULESET_REL)
    return parse(ruleset_text(block() if plugins is None else plugins),
                 registered=REGISTERED, **kwargs)


def the_map(plugins: dict | None = None):
    return load(plugins).plugins


def keys(runs) -> list[str]:
    return [run.key for run in runs]


def filled(plugin: str, mode: str, profile: str = "", own: bool = False) -> str:
    return (OWN if own else TEMPLATE).format(plugin=plugin, mode=mode, profile=profile)


# -- the selector templates (D3) ------------------------------------------------------


class TestTheTemplate:
    def test_it_fills_the_three_fields_and_leaves_an_unused_one_empty(self):
        assert guidelines.fill_removal(TEMPLATE, mode="absent", plugin="feat") == (
            "tests/removal_test.py::test_absent[feat-]"
        )
        assert guidelines.fill_removal(TEMPLATE, mode="empty") == (
            "tests/removal_test.py::test_empty[-]"
        )
        assert guidelines.fill_removal(TEMPLATE, mode="profile", profile="lite") == (
            "tests/removal_test.py::test_profile[-lite]"
        )

    def test_an_escaped_brace_stays_a_brace(self):
        assert guidelines.fill_removal("{{x}} {mode} {plugin}", mode="locked",
                                       plugin="a") == "{x} locked a"

    def test_a_plugins_own_selector_overrides_the_blocks(self):
        block_map = the_map()
        assert block_map.removal_selector_for(block_map.by_id("feat")) == OWN
        assert block_map.removal_selector_for(block_map.by_id("free")) == TEMPLATE

    def test_with_neither_there_is_none(self):
        body = block(removal_test={"selector": None})
        block_map = the_map(body)
        assert block_map.removal_selector_for(block_map.by_id("free")) is None
        assert block_map.removal_selector_for(block_map.by_id("feat")) == OWN

    def test_a_run_is_a_value_keyed_by_its_mode_and_name(self):
        assert RemovalRun("absent", "feat", selector="x").key == "absent:feat"
        assert RemovalRun("empty").key == "empty"
        assert RemovalRun("profile", profile="lite").key == "profile:lite"
        assert RemovalRun("locked", "a", selector="s") == RemovalRun("locked", "a", selector="s")


# -- the matrix (D16, D19) -------------------------------------------------------------


class TestTheMatrix:
    def test_every_plugin_absent_and_locked_then_empty_then_every_profile(self):
        assert keys(guidelines.removal_matrix(the_map())) == [
            "absent:base",
            "absent:feat", "locked:feat", "resolved:feat",
            "absent:paid", "locked:paid",
            "absent:free", "locked:free",
            "absent:ext", "locked:ext",
            "empty",
            "profile:lite", "profile:pro-build", "profile:all", "profile:none",
        ]

    def test_an_essential_plugin_owes_absent_and_no_locked(self):
        runs = {run.key: run for run in guidelines.removal_matrix(the_map())}
        assert "absent:base" in runs and "locked:base" not in runs

    def test_each_run_is_filled_from_its_own_selector(self):
        runs = {run.key: run for run in guidelines.removal_matrix(the_map())}
        assert runs["absent:feat"].selector == filled("feat", "absent", own=True)
        assert runs["locked:free"].selector == filled("free", "locked")
        assert runs["empty"].selector == filled("", "empty")
        assert runs["profile:all"].selector == filled("", "profile", "all")

    def test_a_run_no_selector_names_is_unfilled(self):
        runs = {run.key: run for run in guidelines.removal_matrix(
            the_map(block(removal_test={"selector": None})))}
        assert runs["absent:free"].selector is None
        assert runs["empty"].selector is None
        assert runs["absent:feat"].selector == filled("feat", "absent", own=True)

    def test_without_profile_in_the_template_no_profile_run_is_filled(self):
        body = block(removal_test={"selector": "tests/r.py::{mode}::{plugin}"})
        runs = {run.key: run for run in guidelines.removal_matrix(the_map(body))}
        assert runs["profile:lite"].selector is None
        assert runs["empty"].selector == "tests/r.py::empty::"

    def test_an_empty_map_has_no_matrix(self):
        assert guidelines.removal_matrix(the_map(block(map=[], build_profiles=[], tiers=[]))) == ()


# -- which runs a change owes (D16) ------------------------------------------------------


def owed(paths, *, edited=(), plugins=None, sources=("**/*.py",)):
    return guidelines.removal_owed(the_map(plugins), paths, sources=sources,
                                   edited_profiles=edited)


class TestTheOwedRuns:
    def test_a_touched_plugin_owes_its_runs_and_its_dependants(self):
        found = owed(["src/features/feat/view.py"])
        assert keys(found.runs) == [
            "absent:feat", "locked:feat", "resolved:feat", "absent:paid", "locked:paid",
        ]
        assert found.touched == ("feat",) and found.dependants == ("paid",)

    def test_dependants_are_transitive_and_include_externals(self):
        found = owed(["src/features/base/view.py"])
        assert keys(found.runs) == [
            "absent:base", "absent:feat", "locked:feat", "resolved:feat", "absent:paid",
            "locked:paid", "absent:ext", "locked:ext",
        ]

    def test_a_deleted_file_of_a_plugin_counts(self):
        assert keys(owed(["src/features/free/gone.py"]).runs) == ["absent:free", "locked:free"]

    def test_touching_the_sdk_owes_the_empty_host(self):
        found = owed(["src/sdk/port.py"])
        assert keys(found.runs) == ["empty"]
        assert found.host == ("src/sdk/port.py",)

    def test_touching_the_composition_root_or_host_code_owes_empty(self):
        assert keys(owed(["src/app/main.py"]).runs) == ["empty"]
        assert keys(owed(["src/app/util.py"]).runs) == ["empty"]

    def test_a_change_touching_no_plugin_and_no_host_code_owes_nothing(self):
        found = owed(["docs/notes.rst", "README.md"])
        assert found.runs == ()

    def test_with_no_sources_known_every_file_is_host_code(self):
        assert keys(owed(["docs/notes.rst"], sources=()).runs) == ["empty"]

    def test_an_edited_profile_owes_its_run(self):
        found = owed(["docs/guidelines/ruleset.yaml"], edited=["lite"])
        assert keys(found.runs) == ["profile:lite"]
        assert found.runs[0].selector == filled("", "profile", "lite")

    def test_an_essential_plugin_owes_absent_and_empty(self):
        found = owed(["src/features/base/a.py", "src/sdk/b.py"])
        assert "absent:base" in keys(found.runs) and "empty" in keys(found.runs)
        assert "locked:base" not in keys(found.runs)

    def test_runs_are_each_owed_once_in_map_order(self):
        found = owed(["src/features/paid/a.py", "src/features/feat/b.py"])
        assert keys(found.runs) == [
            "absent:feat", "locked:feat", "resolved:feat", "absent:paid", "locked:paid",
        ]

    def test_no_change_owes_the_whole_matrix(self):
        everything = ["src/features/base/a.py", "src/features/feat/a.py",
                      "src/features/paid/a.py", "src/features/free/a.py", "src/sdk/a.py"]
        found = set(keys(owed(everything, edited=["lite", "pro-build"]).runs))
        matrix = set(keys(guidelines.removal_matrix(the_map())))
        assert found < matrix
        assert {"profile:all", "profile:none"}.isdisjoint(found)


class TestEditedProfiles:
    def test_a_new_or_changed_profile_is_edited_and_an_unchanged_one_is_not(self):
        before = the_map()
        body = block()
        body["build_profiles"] = [
            {"id": "lite", "plugins": ["base", "free"]},
            {"id": "pro-build", "plugins": ["base", "feat", "paid", "free"], "tier": "pro"},
            {"id": "solo", "plugins": ["base"]},
        ]
        assert guidelines.edited_profiles(before, the_map(body)) == ("pro-build", "solo")

    def test_a_changed_tier_is_an_edit(self):
        body = block(tiers=[{"id": "pro", "grants": ["paid.use"]},
                            {"id": "max", "grants": ["paid.use"]}])
        body["build_profiles"] = [
            {"id": "lite", "plugins": ["base", "free"]},
            {"id": "pro-build", "plugins": ["base", "feat", "paid"], "tier": "max"},
        ]
        assert guidelines.edited_profiles(the_map(), the_map(body)) == ("pro-build",)

    def test_with_no_map_before_every_profile_is_edited(self):
        assert guidelines.edited_profiles(None, the_map()) == ("lite", "pro-build")


# -- plugins.<id>.removal-test (D3) -------------------------------------------------------


class TestTheRemovalTestRule:
    def test_every_plugin_derives_one_on_the_declared_kind(self):
        ruleset = load()
        for plugin in ("base", "feat", "paid", "free", "ext"):
            rule = ruleset.by_id(f"plugins.{plugin}.removal-test")
            assert rule is not None and rule.check.kind == "declared"
            assert guidelines.baselined(rule)
        assert ruleset.by_id("plugins.feat.removal-test").check.test == OWN
        assert ruleset.by_id("plugins.ext.removal-test").check.root == RULESET_REL
        assert ruleset.by_id("plugins.free.removal-test").check.root == "src/features/free"

    def test_with_a_selector_it_is_clean(self):
        rule = load().by_id("plugins.free.removal-test")
        assert evaluate([rule], ["src/features/free/a.py"], **reads()).findings == ()

    def test_with_none_it_is_one_fingerprinted_finding_at_the_root(self):
        ruleset = load(block(removal_test={"selector": None}))
        rule = ruleset.by_id("plugins.free.removal-test")
        (found,) = evaluate([rule], ["src/features/free/a.py"], **reads()).findings
        assert (found.status, found.path, found.line) == ("new", "src/features/free", None)
        assert "names no removal test" in found.note
        assert found.fingerprint == findings.fingerprint(rule.id, "undeclared",
                                                         "src/features/free")
        assert ruleset.by_id("plugins.feat.removal-test").check.test == OWN

    def test_an_external_plugins_finding_sits_at_the_ruleset(self):
        ruleset = load(block(removal_test={"selector": None}))
        rule = ruleset.by_id("plugins.ext.removal-test")
        (found,) = evaluate([rule], [RULESET_REL], **reads()).findings
        assert found.path == RULESET_REL

    def test_it_is_asked_only_when_the_change_touches_the_plugin_or_the_ruleset(self):
        rule = load(block(removal_test={"selector": None})).by_id("plugins.free.removal-test")
        assert evaluate([rule], ["src/app/main.py"], **reads()).findings == ()

    def test_a_written_declared_check_is_refused(self):
        rule = {"id": "demo.rule", "section": "demo", "title": "T", "statement": "S",
                "severity": "blocker", "phases": ["review"], "applies_to": ["src/**"],
                "check": {"kind": "declared", "root": "src", "test": "x"}}
        text = yaml.safe_dump({"version": 3, "sections": [{"id": "demo", "title": "D"}],
                               "rules": [rule]})
        with pytest.raises(RulesetError, match="unknown check kind 'declared'"):
            parse(text, registered=REGISTERED)

    def test_a_baseline_may_hold_it(self):
        ruleset = load(block(removal_test={"selector": None}))
        entries = guidelines.parse_baseline(
            f"plugins.free.removal-test  src/features/free  {'a' * 12}  1\n")
        assert guidelines.baseline_rule_problems(entries, ruleset) == []

    def test_the_rules_page_names_its_check(self):
        page = guidelines.render_checklist(load(), "sphinx", source="r.yaml")
        assert "plugins.free.removal-test" in page
        assert "declared: a removal test selector" in page


class TestTheLoadNotes:
    def test_a_null_block_selector_is_noted(self):
        notes = load(block(removal_test={"selector": None})).notes
        assert any("plugins.removal_test.selector is null" in n for n in notes)

    def test_a_template_without_profile_is_noted(self):
        notes = load(block(removal_test={"selector": "t::{mode}::{plugin}"})).notes
        assert any("names no {profile}" in n for n in notes)

    def test_a_full_template_is_not_noted(self):
        assert not any("removal_test" in n for n in load().notes)


class TestTheContract:
    def test_the_rules_page_states_the_harness_contract(self):
        page = guidelines.render_checklist(load(), "sphinx", source="r.yaml")
        assert "Removal proof" in page
        assert "excluded from the build's inputs" in page
        assert "a runtime flag is not removal" in page
        assert "read back" in page
        assert TEMPLATE in page

    def test_it_is_stated_for_an_empty_map_too(self):
        page = guidelines.render_checklist(load(block(map=[], build_profiles=[], tiers=[])),
                                           "markdown", source="r.yaml")
        assert "Removal proof" in page and "names no plug-in yet" in page


# -- the gate (D3, D16) ---------------------------------------------------------------------


TREE = {
    "src/sdk/__init__.py": "x = 1\n",
    "src/app/__init__.py": "",
    "src/app/main.py": "x = 1\n",
    "docs/notes.md": "notes\n",
    **{f"src/features/{p}/{f}": "x = 1\n" for p in ("base", "feat", "paid", "free")
       for f in ("__init__.py", "plugin.py")},
}


@pytest.fixture
def project(tmp_path) -> Path:
    """A committed tree carrying the toy map, on a work branch."""
    root = tmp_path / "proj"
    put(root, RULESET_REL, ruleset_text(block()))
    for rel, text in TREE.items():
        put(root, rel, text)
    git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
                       "guidelines": {"ruleset": RULESET_REL}})
    git(root, "checkout", "-q", "-b", "work")
    return root


def a_run(root: Path, selector: str, *, passed: bool = True, executed: int = 1) -> dict:
    commit, digest = core_git.tree_signature(root)
    return {
        "phase": "green", "selectors": [selector], "scope": "scoped", "passed": passed,
        "executed": executed, "failed": 0 if passed else 1, "hazards": [],
        "tree": {"root": str(root), "commit": commit, "before": digest,
                 "commit_after": commit, "after": digest},
    }


def judged(root: Path, runs=(), profile: str | None = None):
    pipe = {"methodology": "tdd", "state": "committed", "evidence": {"test_runs": list(runs)}}
    return gate(context(root, pipe=pipe, profile=profile), RULE)


def touch(root: Path, rel: str) -> None:
    put(root, rel, "y = 2\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", f"touch {rel}")


class TestTheGate:
    def test_a_missing_run_fails_with_the_line_that_records_it(self, project):
        touch(project, "src/features/free/plugin.py")
        result = judged(project)
        assert not result.verdict.ok
        for mode in ("absent", "locked"):
            assert f"invariant pipeline test --selector '{filled('free', mode)}'" in (
                result.verdict.fixes)

    def test_passing_runs_over_the_final_tree_pass(self, project):
        touch(project, "src/features/free/plugin.py")
        runs = [a_run(project, filled("free", m)) for m in ("absent", "locked")]
        result = judged(project, runs)
        assert result.verdict.ok, result.verdict.message
        assert "absent:free" in result.verdict.message

    def test_a_run_over_an_older_tree_is_missing(self, project):
        touch(project, "src/features/free/plugin.py")
        runs = [a_run(project, filled("free", m)) for m in ("absent", "locked")]
        touch(project, "src/features/free/other.py")
        assert not judged(project, runs).verdict.ok

    def test_a_run_that_executed_nothing_proves_nothing(self, project):
        touch(project, "src/features/free/plugin.py")
        runs = [a_run(project, filled("free", m), executed=0) for m in ("absent", "locked")]
        assert not judged(project, runs).verdict.ok

    def test_a_change_touching_nothing_relevant_owes_nothing(self, project):
        touch(project, "docs/notes.md")
        result = judged(project)
        assert result.verdict.ok and "owes no removal run" in result.verdict.message

    def test_a_run_no_selector_fills_is_named_and_not_owed(self, project):
        body = block(removal_test={"selector": None})
        put(project, RULESET_REL, ruleset_text(body))
        touch(project, "src/features/free/plugin.py")
        result = judged(project)
        assert result.verdict.ok, result.verdict.message
        assert "plugins.free.removal-test" in result.verdict.detail

    def test_an_edited_profile_owes_its_run(self, project):
        body = block()
        body["build_profiles"][0]["plugins"] = ["base"]
        put(project, RULESET_REL, ruleset_text(body))
        git(project, "commit", "-qam", "edit lite")
        result = judged(project)
        assert not result.verdict.ok
        assert "profile:lite" in result.verdict.message
        assert "profile:pro-build" not in result.verdict.message

    def test_an_unreadable_base_owes_every_declared_profile(self, project):
        body = block()
        body["build_profiles"][0]["plugins"] = ["base"]
        put(project, RULESET_REL, ruleset_text(body))
        git(project, "commit", "-qam", "edit lite")
        pipe = {"methodology": "tdd", "state": "committed", "evidence": {"test_runs": []}}
        ctx = context(project, pipe=pipe)
        ctx.session["base"] = "no-such-branch"
        ctx.session["files"] = [RULESET_REL]
        verdict = gate(ctx, RULE).verdict
        assert "profile:lite" in verdict.message and "profile:pro-build" in verdict.message
        assert "every build profile is owed" in verdict.detail

    def test_no_map_is_not_applicable(self, project):
        put(project, RULESET_REL, ruleset_text(block(map=[], build_profiles=[], tiers=[])))
        touch(project, "src/app/main.py")
        assert judged(project).verdict.skipped

    def test_a_paused_block_is_not_applicable(self, project):
        put(project, RULESET_REL, ruleset_text(block(severity="off")))
        touch(project, "src/app/main.py")
        assert judged(project).verdict.skipped

    def test_no_ruleset_is_not_applicable(self, tmp_path):
        root = tmp_path / "bare"
        git_project(root, {"version": 1, "project": {"name": "d", "ecosystems": ["python"]}})
        assert judged(root).verdict.skipped

    def test_a_ruleset_that_does_not_load_fails(self, project):
        put(project, RULESET_REL, "version: 3\nsections: []\nrules: [}\n")
        assert not judged(project).verdict.ok

    @pytest.mark.parametrize(("profile", "level"),
                             [("loose", "warn"), ("standard", "block"), ("strict", "block")])
    def test_its_level_per_profile(self, tmp_path, profile, level):
        manifest = git_project(tmp_path / profile, {
            "version": 1, "project": {"name": "d", "ecosystems": ["python"]},
            "enforcement": {"profile": profile}})
        assert manifest.rule_level(RULE).value == level

    def test_it_rides_the_landing(self):
        assert RULE in GUIDELINES_GATES["landing"]["entry"]


# -- sweep.fresh and the matrix --------------------------------------------------------------


def a_record(**over) -> core_sweep.SweepRecord:
    values = {"seq": 1, "ran_on": "2026-11-24", "branch": "main", "head": "a" * 12,
              "previous": None, "command": "test", "executed": 3, "failed": 0,
              "passed": True, "failing": []}
    values.update(over)
    return core_sweep.SweepRecord(**values)


class TestTheRecord:
    def test_a_record_without_a_matrix_reads_as_none(self):
        raw = a_record().to_dict()
        del raw["removal"]
        assert core_sweep.SweepRecord.from_dict(raw).removal is None

    def test_a_matrix_round_trips(self):
        entry = {"key": "empty", "mode": "empty", "plugin": "", "profile": "",
                 "selector": "s", "outcome": "fail"}
        record = a_record(removal=[entry])
        assert core_sweep.SweepRecord.from_dict(record.to_dict()).removal == [entry]

    def test_a_malformed_matrix_is_refused(self):
        raw = {**a_record().to_dict(), "removal": "everything"}
        with pytest.raises(core_sweep.SweepRecordError, match="removal"):
            core_sweep.SweepRecord.from_dict(raw)

    def test_its_red_keys(self):
        entries = [{"key": "absent:a", "outcome": "fail"}, {"key": "empty", "outcome": "pass"},
                   {"key": "locked:a", "outcome": "unfilled"}]
        assert core_sweep.removal_reds(entries) == {"removal:absent:a"}


class TestTheDiff:
    def test_a_new_removal_red_is_new_against_a_matrix(self):
        previous = a_record(removal=[])
        found = core_sweep.diff(previous, passed=True, failing=[], below_now={},
                                below_before=None, removal_reds={"removal:empty"})
        assert found.new == ["removal:empty"] and found.unbaselined == []

    def test_against_a_sweep_with_no_matrix_it_is_reported_not_new(self):
        found = core_sweep.diff(a_record(), passed=True, failing=[], below_now={},
                                below_before=None, removal_reds={"removal:empty"})
        assert found.new == [] and found.unbaselined == ["removal:empty"]

    def test_a_red_still_red_is_still_broken_and_a_green_one_recovered(self):
        previous = a_record(removal=[{"key": "empty", "outcome": "fail"},
                                     {"key": "absent:a", "outcome": "fail"}])
        found = core_sweep.diff(previous, passed=True, failing=[], below_now={},
                                below_before=None, removal_reds={"removal:empty"})
        assert found.still_broken == ["removal:empty"]
        assert found.recovered == ["removal:absent:a"]


def sweep_body(**over) -> dict:
    body = {
        "version": 1,
        "project": {"name": "demo", "ecosystems": ["python"]},
        "commands": {"test": "pytest -q", "test_one": "pytest -q {selector}"},
        "items": {"backend": "markdown", "path": "docs/backlog"},
        "guidelines": {"ruleset": RULESET_REL},
        "methodology": {"gates": {"schedule": {"cadence_days": 1, "gates": ["test.all_pass"]}}},
    }
    body.update(over)
    return body


def sweep_manifest(root: Path, **over) -> Manifest:
    return Manifest.from_raw(sweep_body(**over), root=root, path=root / MANIFEST_RELPATH,
                             env={})


class Runner:
    """The suite green; each removal run green unless its selector is in ``red``."""

    def __init__(self, red=()):
        self.red = set(red)
        self.calls: list[str] = []

    def __call__(self, command, root):
        self.calls.append(command)
        if command == "pytest -q":
            return subprocess.CompletedProcess(command, 0, "5 passed in 0.1s", "")
        if any(sel in command for sel in self.red):
            return subprocess.CompletedProcess(command, 1, "FAILED x\n1 failed in 0.1s", "")
        return subprocess.CompletedProcess(command, 0, "1 passed in 0.1s", "")


@pytest.fixture
def main_checkout(tmp_path) -> Path:
    root = tmp_path / "main"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    put(root, RULESET_REL, ruleset_text(block()))
    for rel, text in TREE.items():
        put(root, rel, text)
    put(root, "docs/backlog/.keep", "")
    put(root, MANIFEST_RELPATH, yaml.safe_dump(sweep_body()))
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    return root


def sweep(root: Path, runner: Runner, m: Manifest | None = None):
    m = m or sweep_manifest(root)
    return SweepDomain(m, JsonStore(m.state_root), runner=runner,
                       today=date(2026, 11, 25)).run()


class TestTheSweep:
    def test_the_matrix_asks_the_ruleset_in_hand(self, main_checkout):
        runs, note = removal_matrix(sweep_manifest(main_checkout))
        assert note is None
        assert keys(runs) == keys(guidelines.removal_matrix(the_map()))

    def test_no_ruleset_no_matrix(self, main_checkout):
        m = sweep_manifest(main_checkout, guidelines={})
        assert removal_matrix(m) == (None, None)

    def test_a_ruleset_that_does_not_load_is_a_note(self, main_checkout):
        put(main_checkout, RULESET_REL, "version: 3\nrules: [}\n")
        runs, note = removal_matrix(sweep_manifest(main_checkout))
        assert runs is None and "does not validate" in note

    def test_each_filled_run_is_run_alone_and_recorded(self, main_checkout):
        runner = Runner()
        report = sweep(main_checkout, runner)
        matrix = report.record.removal
        assert [e["key"] for e in matrix] == keys(guidelines.removal_matrix(the_map()))
        assert {e["outcome"] for e in matrix} == {"pass"}
        assert f"pytest -q {filled('feat', 'absent', own=True)}" in runner.calls
        assert f"pytest -q {filled('', 'profile', 'none')}" in runner.calls
        assert report.committed

    def test_an_unfilled_run_is_recorded_and_not_run(self, main_checkout):
        put(main_checkout, RULESET_REL, ruleset_text(block(removal_test={"selector": None})))
        git(main_checkout, "commit", "-qam", "no selector")
        runner = Runner()
        matrix = {e["key"]: e for e in sweep(main_checkout, runner).record.removal}
        assert matrix["empty"]["outcome"] == "unfilled" and matrix["empty"]["selector"] is None
        assert matrix["absent:feat"]["outcome"] == "pass"
        assert len(runner.calls) == 1 + 3  # the suite, feat's absent, locked and resolved

    def test_a_red_run_is_filed_against_a_previous_matrix(self, main_checkout):
        assert sweep(main_checkout, Runner()).baseline
        put(main_checkout, "src/app/other.py", "z = 3\n")
        git(main_checkout, "add", "-A")
        git(main_checkout, "commit", "-qm", "more")
        report = sweep(main_checkout, Runner(red=[filled("", "empty")]))
        assert [f["key"] for f in report.filed] == ["removal:empty"]
        assert "removal" in report.filed[0]["title"]

    def test_against_a_sweep_with_no_matrix_a_red_is_reported_only(self, main_checkout):
        m = sweep_manifest(main_checkout, guidelines={})
        sweep(main_checkout, Runner(), m)
        put(main_checkout, "src/app/other.py", "z = 3\n")
        git(main_checkout, "add", "-A")
        git(main_checkout, "commit", "-qm", "more")
        report = sweep(main_checkout, Runner(red=[filled("", "empty")]))
        assert report.filed == [] and report.unbaselined == ["removal:empty"]

    def test_without_test_one_the_matrix_is_not_run_and_says_so(self, main_checkout,
                                                                 monkeypatch):
        real = Manifest.command_for

        def no_test_one(self, key, *args, **kwargs):
            if key == "test_one":
                raise ManifestError("commands.test_one is not configured")
            return real(self, key, *args, **kwargs)

        monkeypatch.setattr(Manifest, "command_for", no_test_one)
        report = sweep(main_checkout, Runner())
        assert report.record.removal is None
        assert any("commands.test_one" in note for note in report.notes)

    def test_a_paused_block_is_not_run_and_says_so(self, main_checkout):
        put(main_checkout, RULESET_REL, ruleset_text(block(severity="off")))
        git(main_checkout, "commit", "-qam", "paused")
        report = sweep(main_checkout, Runner())
        assert report.record.removal is None
        assert any("paused" in note for note in report.notes)

    def test_no_map_records_no_matrix(self, main_checkout):
        put(main_checkout, RULESET_REL,
            ruleset_text(block(map=[], build_profiles=[], tiers=[])))
        git(main_checkout, "commit", "-qam", "empty map")
        assert sweep(main_checkout, Runner()).record.removal is None


class TestFreshness:
    def fresh(self, root: Path):
        ctx = context(root)
        ctx.session["base"] = "main"
        ctx.extra["today"] = date(2026, 11, 25)
        return gate(ctx, "sweep.fresh").verdict

    def test_a_fresh_sweep_with_a_matrix_is_fresh(self, main_checkout):
        sweep(main_checkout, Runner())
        verdict = self.fresh(main_checkout)
        assert verdict.ok, verdict.message

    def test_a_last_sweep_with_no_matrix_is_stale(self, main_checkout):
        sweep(main_checkout, Runner(), sweep_manifest(main_checkout, guidelines={}))
        verdict = self.fresh(main_checkout)
        assert not verdict.ok and "removal matrix" in verdict.message

    def test_with_no_selector_anywhere_no_matrix_is_owed(self, main_checkout):
        body = block(removal_test={"selector": None})
        body["map"][1].pop("removal_test")
        put(main_checkout, RULESET_REL, ruleset_text(body))
        git(main_checkout, "commit", "-qam", "no selectors")
        sweep(main_checkout, Runner(), sweep_manifest(main_checkout, guidelines={}))
        assert self.fresh(main_checkout).ok

    def test_with_no_map_a_sweep_without_a_matrix_is_fresh(self, main_checkout):
        put(main_checkout, RULESET_REL,
            ruleset_text(block(map=[], build_profiles=[], tiers=[])))
        git(main_checkout, "commit", "-qam", "empty map")
        sweep(main_checkout, Runner())
        assert self.fresh(main_checkout).ok


# -- the deliverable ---------------------------------------------------------------------------


class TestDeliverable:
    def test_a_change_touching_one_plugin_owes_its_runs_and_its_dependants(self, project):
        touch(project, "src/features/feat/plugin.py")
        message = judged(project).verdict.message
        for key in ("absent:feat", "locked:feat", "absent:paid", "locked:paid"):
            assert key in message
        assert "absent:free" not in message and "empty" not in message

    def test_one_touching_the_sdk_owes_empty(self, project):
        touch(project, "src/sdk/__init__.py")
        result = judged(project)
        assert not result.verdict.ok and "empty" in result.verdict.message
        assert judged(project, [a_run(project, filled("", "empty"))]).verdict.ok

    def test_a_recorded_red_run_blocks_under_standard_and_warns_under_loose(self, project):
        touch(project, "src/features/free/plugin.py")
        runs = [a_run(project, filled("free", "absent"), passed=False),
                a_run(project, filled("free", "locked"))]
        standard = judged(project, runs, profile="standard")
        assert standard.blocks and "absent:free" in standard.verdict.message
        loose = judged(project, runs, profile="loose")
        assert not loose.verdict.ok and not loose.blocks

    def test_a_sweep_records_the_full_matrix_and_every_profile(self, main_checkout):
        matrix = [e["key"] for e in sweep(main_checkout, Runner()).record.removal]
        assert {"profile:lite", "profile:pro-build", "profile:all", "profile:none",
                "empty"} <= set(matrix)
        assert {f"absent:{p}" for p in ("base", "feat", "paid", "free", "ext")} <= set(matrix)

    def test_no_change_owes_the_whole_matrix(self, project):
        for rel in ("src/features/base/plugin.py", "src/features/free/plugin.py",
                    "src/sdk/__init__.py"):
            put(project, rel, "y = 3\n")
        git(project, "commit", "-qam", "everything")
        message = judged(project).verdict.message
        assert "profile:all" not in message and "profile:none" not in message


def reads() -> dict:
    return {"read": lambda rel: None, "mask": lambda *a: None,
            "references": lambda rel: [], "tree_files": list}


class TestTheSweepLines:
    def test_the_text_names_the_matrix_and_an_unfilable_red(self):
        from invariant.cli.main import _sweep_lines
        from invariant.domains.sweep import SweepReport

        record = a_record(removal=[
            {"key": "empty", "outcome": "fail"}, {"key": "absent:a", "outcome": "pass"},
            {"key": "locked:a", "outcome": "unfilled"},
        ])
        report = SweepReport(
            record=record, record_path="docs/sweeps/x.json", baseline=False, dry_run=True,
            current=[], filed=[], still_broken=[], recovered=[],
            unbaselined=["removal:empty", "floor:src/a.py"], flaky=[], over_cap=False,
        )
        text = "\n".join(_sweep_lines(report))
        assert "removal matrix: 3 run(s), 1 passed, 1 red, 1 unfilled" in text
        assert "red, no previous matrix  removal:empty" in text
        assert "below the floor, no previous figure  floor:src/a.py" in text

    def test_no_matrix_no_line(self):
        from invariant.cli.main import _sweep_lines
        from invariant.domains.sweep import SweepReport

        report = SweepReport(
            record=a_record(), record_path="x", baseline=False, dry_run=True, current=[],
            filed=[], still_broken=[], recovered=[], unbaselined=[], flaky=[], over_cap=False,
        )
        assert "removal matrix" not in "\n".join(_sweep_lines(report))
