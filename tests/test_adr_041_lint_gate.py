"""ADR-041 increment 2: the lint gate (D5; DEC_ADR_041_I2).

A declared ecosystem's lint is armed only where its ``commands.lint``
(``commands.<eco>.lint`` for a further one) is set at the user, a store's or
the repository's level, exactly as a build is (``core/builds.arming``).
``invariant pipeline lint`` runs each armed lint and records one ``lint_runs``
entry per ecosystem, its findings read by the ecosystem's adapter
(``lint_findings``) and its tree signed before and after. ``lint.clean``
rides the landing beside ``build.passes`` and fails only on findings in files
the change touches; where findings could not be read, the exit status decides.

Each reader is tested on output recorded from the real tools
(``tests/fixtures/lint``): ruff 0.16.3 on this repository, in its default
``full`` format and its ``concise`` one, and ``dart analyze`` and ``flutter
analyze`` (Dart 3.13.7, Flutter 3.47.9) on a scratch package and app.

The deliverable is :class:`TestDeliverable`: each reader on recorded real
output; findings in a touched file fail, others are reported; ``None``, and an
empty list with a non-zero exit, fall back to the exit status; this
repository's own landing reads ruff.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import pytest
import yaml
from test_adr_032_user_rules import gate, git
from test_cli import payload, run
from test_domains import git_project

from invariant.adapters import get_adapter
from invariant.adapters.base import Adapter, LintFinding, placed_findings
from invariant.cli.commands import pipeline as pipeline_plugin
from invariant.cli.main import command_rows
from invariant.core import git as core_git
from invariant.core.builds import armed, arming, over_tree, unarmed_reason
from invariant.core.lints import (
    LINT_FIX,
    LINT_RUNS,
    LintAnswer,
    finding_text,
    lint_answer,
    lint_record,
)
from invariant.core.machines import (
    BUILD_GATES,
    LINT_GATES,
    command_needs,
    command_of_gate,
    load_pipeline_machine,
)
from invariant.core.manifest import DATA_DIR, MANIFEST_RELPATH, Manifest
from invariant.core.rules import RuleContext

GATE = "lint.clean"
SIGNATURE = ("c0ffee", "d1gest")
REPO = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "lint"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def project_with(tmp_path: Path, *paths: str) -> Path:
    """A project root holding an empty file at each of ``paths``."""
    root = tmp_path / "proj"
    for rel in paths:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
    root.mkdir(exist_ok=True)
    return root


def manifest_of(tmp_path: Path, body: dict, below=()) -> Manifest:
    root = tmp_path / "proj"
    root.mkdir(exist_ok=True)
    raw = {"version": 1, "project": {"name": "demo"}, **body}
    return Manifest.from_raw(raw, root=root, path=root / MANIFEST_RELPATH, below=below)


def signed(signature=SIGNATURE, *, held=True) -> dict:
    commit, digest = signature
    return {"root": "/x", "commit": commit, "before": digest,
            "commit_after": commit, "after": digest if held else "moved"}


def finding(path="src/app.py", line=3, code="F401", message="unused") -> dict:
    return {"path": path, "line": line, "code": code, "message": message}


def a_lint(ecosystem="python", *, exit_code=0, findings=(), note="", tree=None) -> dict:
    return lint_record(
        ecosystem, "ruff check .", exit_code=exit_code,
        findings=None if findings is None else list(findings),
        note=note, tree=signed() if tree is None else tree,
    )


# -- arming (D5, as D1) -------------------------------------------------------------------------


class TestArming:
    def test_an_adapter_default_lint_arms_nothing(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["python"]}})
        (row,) = arming(manifest, "lint")
        assert row.command == "ruff check ." and row.source == "adapter:python"
        assert not row.armed and armed(manifest, "lint") == []

    def test_a_repository_level_lint_arms_it(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["python"]},
                                          "commands": {"lint": "uv run ruff check ."}})
        assert armed(manifest, "lint") == ["python"]

    @pytest.mark.parametrize("label", ["user:~/.invariant/config.yaml", "store:shared"])
    def test_the_user_and_store_levels_arm_it(self, tmp_path, label):
        manifest = manifest_of(
            tmp_path, {"project": {"name": "d", "ecosystems": ["python"]}},
            below=[(label, {"commands": {"lint": "ruff check ."}})],
        )
        assert armed(manifest, "lint") == ["python"]

    def test_a_further_ecosystem_is_armed_by_its_own_key(self, tmp_path):
        manifest = manifest_of(tmp_path, {
            "project": {"name": "d", "ecosystems": ["python", "flutter"]},
            "commands": {"flutter": {"lint": "flutter analyze"}},
        })
        assert armed(manifest, "lint") == ["flutter"]

    def test_the_reason_names_the_lint(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["python"]}})
        text = unarmed_reason(arming(manifest, "lint"), "lint")
        assert text.startswith("no lint is armed")
        assert "commands.lint is ruff check . from adapter:python" in text

    def test_the_builds_reason_is_unchanged(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["python"]}})
        assert unarmed_reason(arming(manifest, "build")).startswith("no build is armed")


# -- the readers (D5): recorded real output ------------------------------------------------------


RUFF_PATHS = (
    "design/archviz/scripts/build_gallery.py",
    "src/invariant/core/stats.py",
    "src/invariant/data/scaffold/sphinx/conf.py",
    "tests/test_stats_domain.py",
)


class TestTheBase:
    def test_the_base_reads_nothing(self, tmp_path):
        assert Adapter().lint_findings("a.py:1:1: E1 x", "", tmp_path) is None

    @pytest.mark.parametrize("ecosystem", ["generic", "node", "swift_xcode", "sphinx"])
    def test_every_other_adapter_answers_none(self, tmp_path, ecosystem):
        assert get_adapter(ecosystem).lint_findings(fixture("ruff_concise.txt"), "",
                                                    tmp_path) is None

    def test_a_finding_is_a_value(self):
        one = LintFinding("a.py", 1, "E1", "x")
        assert one == LintFinding("a.py", 1, "E1", "x")
        with pytest.raises(AttributeError):
            one.path = "b.py"  # type: ignore[misc]


class TestPlacing:
    def test_a_relative_path_is_read_against_the_root(self, tmp_path):
        root = project_with(tmp_path, "src/a.py")
        assert placed_findings([("./src/a.py", 2, "E1", "m")], root) == [
            LintFinding("src/a.py", 2, "E1", "m")
        ]

    def test_an_absolute_path_inside_is_made_relative(self, tmp_path):
        root = project_with(tmp_path, "src/a.py")
        assert placed_findings([(str(root / "src" / "a.py"), 2, "E1", "m")], root) == [
            LintFinding("src/a.py", 2, "E1", "m")
        ]

    def test_an_absolute_path_through_the_resolved_root_is_placed(self, tmp_path):
        root = project_with(tmp_path, "a.py")
        link = tmp_path / "link"
        link.symlink_to(root)
        assert placed_findings([(str(root.resolve() / "a.py"), 1, "E1", "m")], link) == [
            LintFinding("a.py", 1, "E1", "m")
        ]

    def test_a_path_outside_the_project_is_dropped(self, tmp_path):
        root = project_with(tmp_path, "a.py")
        assert placed_findings([("/elsewhere/b.py", 1, "E1", "m"), ("a.py", 1, "E2", "n")],
                               root) == [LintFinding("a.py", 1, "E2", "n")]

    def test_a_relative_path_climbing_out_is_dropped(self, tmp_path):
        root = project_with(tmp_path, "a.py")
        assert placed_findings([("../other/b.py", 1, "E1", "m")], root) == []

    def test_a_path_naming_no_file_makes_the_reading_none(self, tmp_path):
        root = project_with(tmp_path, "lib/probe.dart")
        assert placed_findings([("probe.dart", 1, "x", "m")], root) is None


class TestRuff:
    def test_the_full_format_is_read(self, tmp_path):
        root = project_with(tmp_path, *RUFF_PATHS)
        found = get_adapter("python").lint_findings(fixture("ruff_full.txt"), "", root)
        assert found is not None and len(found) == 23
        assert found[0] == LintFinding(
            "design/archviz/scripts/build_gallery.py", 1, "EXE001",
            "Shebang is present but file is not executable",
        )
        assert LintFinding("design/archviz/scripts/build_gallery.py", 16, "FURB167",
                           "Use of regular expression alias `re.S`") in found
        assert found[-1].path == "tests/test_stats_domain.py" and found[-1].line == 681

    def test_the_concise_format_reads_the_same_findings(self, tmp_path):
        root = project_with(tmp_path, *RUFF_PATHS)
        python = get_adapter("python")
        full = python.lint_findings(fixture("ruff_full.txt"), "", root)
        concise = python.lint_findings(fixture("ruff_concise.txt"), "", root)
        assert concise == full

    def test_a_clean_run_reads_no_finding(self, tmp_path):
        assert get_adapter("python").lint_findings(fixture("ruff_clean.txt"), "",
                                                   tmp_path) == []

    def test_the_runners_chatter_on_stderr_is_not_read(self, tmp_path):
        stderr = "Using CPython 3.14.7\nCreating virtual environment at: .venv\n"
        assert get_adapter("python").lint_findings(fixture("ruff_clean.txt"), stderr,
                                                   tmp_path) == []

    @pytest.mark.parametrize("stdout", [
        "invalid-syntax: Expected an expression\n --> a.py:1:5\n",
        "a.py:1:5: invalid-syntax: Expected an expression\nFound 1 error.\n",
        "Something ruff never prints\n",
        "E501 Line too long\n",
        "E501 Line too long\nF401 unused\n --> a.py:1:1\n",
        " --> a.py:1:1\n",
    ])
    def test_a_line_it_cannot_account_for_answers_none(self, tmp_path, stdout):
        root = project_with(tmp_path, "a.py")
        assert get_adapter("python").lint_findings(stdout, "", root) is None

    def test_a_concise_finding_outside_the_project_is_dropped(self, tmp_path):
        root = project_with(tmp_path, "a.py")
        stdout = "/elsewhere/b.py:1:1: F401 x\na.py:2:1: E1 [*] y\nFound 2 errors.\n"
        assert get_adapter("python").lint_findings(stdout, "", root) == [
            LintFinding("a.py", 2, "E1", "y")
        ]


DART_PATHS = ("lib/probe.dart", "lib/src/other.dart")


class TestDartAndFlutter:
    @pytest.mark.parametrize("ecosystem", ["dart", "flutter"])
    def test_dart_analyze_is_read(self, tmp_path, ecosystem):
        root = project_with(tmp_path, *DART_PATHS)
        found = get_adapter(ecosystem).lint_findings(fixture("dart_analyze.txt"), "", root)
        assert found == [
            LintFinding("lib/src/other.dart", 2, "return_of_invalid_type",
                        "A value of type 'int' can't be returned from the function 'f' "
                        "because it has a return type of 'String'."),
            LintFinding("lib/probe.dart", 1, "unused_element",
                        "The declaration '_unused' isn't referenced. Try removing the "
                        "declaration of '_unused'."),
            LintFinding("lib/probe.dart", 4, "unused_local_variable",
                        "The value of the local variable 'x' isn't used. Try removing the "
                        "variable or using it."),
            LintFinding("lib/src/other.dart", 1, "unused_import",
                        "Unused import: 'dart:async'. Try removing the import directive."),
        ]

    @pytest.mark.parametrize("ecosystem", ["dart", "flutter"])
    def test_flutter_analyze_is_read(self, tmp_path, ecosystem):
        root = project_with(tmp_path, "lib/main.dart")
        found = get_adapter(ecosystem).lint_findings(
            fixture("flutter_analyze.txt"), fixture("flutter_analyze_stderr.txt"), root
        )
        assert [(f.path, f.line, f.code) for f in found] == [
            ("lib/main.dart", 124, "unused_element"),
            ("lib/main.dart", 126, "unused_local_variable"),
            ("lib/main.dart", 127, "avoid_print"),
            ("lib/main.dart", 129, "return_of_invalid_type"),
        ]
        assert found[2].message == (
            "Don't invoke 'print' in production code. Try using a logging framework"
        )

    @pytest.mark.parametrize("name", ["dart_analyze_clean.txt", "flutter_analyze_clean.txt"])
    def test_a_clean_run_reads_no_finding(self, tmp_path, name):
        assert get_adapter("flutter").lint_findings(fixture(name), "", tmp_path) == []

    def test_a_single_file_run_prints_paths_it_cannot_place(self, tmp_path):
        """``dart analyze lib/probe.dart`` prints ``probe.dart``: read against
        the root it names no file, so the reading is ``None``."""
        root = project_with(tmp_path, *DART_PATHS)
        stdout = ("Analyzing probe.dart...\n\nwarning - probe.dart:1:5 - The declaration "
                  "'_unused' isn't referenced. - unused_element\n\n1 issue found.\n")
        assert get_adapter("dart").lint_findings(stdout, "", root) is None

    def test_colour_codes_are_read_through(self, tmp_path):
        root = project_with(tmp_path, "lib/a.dart")
        stdout = "\x1b[1mwarning\x1b[0m - lib/a.dart:3:1 - m - unused_import\n"
        assert get_adapter("dart").lint_findings(stdout, "", root) == [
            LintFinding("lib/a.dart", 3, "unused_import", "m")
        ]

    @pytest.mark.parametrize("stdout", [
        "Resolving dependencies...\nNo issues found!\n",
        "ERROR|COMPILE_TIME_ERROR|X|/a/lib/a.dart|1|1|1|m\n",
    ])
    def test_a_line_it_cannot_account_for_answers_none(self, tmp_path, stdout):
        assert get_adapter("dart").lint_findings(stdout, "", tmp_path) is None


# -- the record and its reading --------------------------------------------------------------------


class TestTheRecord:
    def test_the_entry_carries_the_fields_d5_fixes(self):
        record = a_lint(exit_code=1, findings=[finding()], note="Found 1 error.")
        assert set(record) == {"ecosystem", "command", "exit_code", "findings", "tree", "note",
                               "hazards"}
        assert record["findings"] == [finding()]

    def test_findings_are_kept_as_plain_mappings(self):
        record = a_lint(exit_code=1, findings=[{**finding(), "extra": 1}])
        assert record["findings"] == [finding()]

    def test_an_empty_list_beside_a_non_zero_exit_is_unread(self):
        assert a_lint(exit_code=1, findings=[])["findings"] is None
        assert a_lint(exit_code=None, findings=[])["findings"] is None
        assert a_lint(exit_code=0, findings=[])["findings"] == []

    def test_unread_findings_stay_unread(self):
        assert a_lint(exit_code=0, findings=None)["findings"] is None

    def test_a_finding_is_shown_by_path_line_and_code(self):
        assert finding_text(finding()) == "src/app.py:3 F401"


def answer(runs, touched=("src/app.py",), signature=SIGNATURE) -> LintAnswer:
    return lint_answer(runs, "python", signature, touched)


class TestTheAnswer:
    def test_a_finding_in_a_touched_file_fails_naming_it(self):
        result = answer([a_lint(exit_code=1, findings=[finding(), finding("src/b.py")])])
        assert result.outcome == "fail"
        assert result.blocking == (finding(),) and result.reported == (finding("src/b.py"),)
        assert "src/app.py:3 F401" in result.note

    def test_findings_elsewhere_are_reported_not_failed(self):
        result = answer([a_lint(exit_code=1, findings=[finding("src/b.py")])])
        assert result.outcome == "pass" and result.reported == (finding("src/b.py"),)
        assert "1 finding(s) in files the change does not touch" in result.note

    def test_no_finding_passes(self):
        assert answer([a_lint(findings=[])]).outcome == "pass"

    def test_unread_findings_with_exit_zero_pass(self):
        result = answer([a_lint(exit_code=0, findings=None)])
        assert result.outcome == "pass" and "exit status" in result.note

    @pytest.mark.parametrize("exit_code", [1, 2, None])
    def test_unread_findings_with_any_other_exit_fail(self, exit_code):
        result = answer([a_lint(exit_code=exit_code, findings=None, note="boom")])
        assert result.outcome == "fail" and "exit status" in result.note
        assert "boom" in result.note

    def test_an_empty_list_with_a_non_zero_exit_falls_back_to_the_exit(self):
        assert answer([a_lint(exit_code=1, findings=[])]).outcome == "fail"

    def test_no_run_is_missing(self):
        result = answer([])
        assert result.outcome == "missing" and "no lint of python is recorded" in result.note

    def test_a_run_over_another_tree_is_missing(self):
        result = answer([a_lint(tree=signed(("c0ffee", "other")))])
        assert result.outcome == "missing" and "none over the tree in hand" in result.note

    def test_a_run_whose_tree_moved_is_missing(self):
        assert answer([a_lint(tree=signed(held=False))]).outcome == "missing"

    def test_an_unknown_tree_is_missing(self):
        result = answer([a_lint()], signature=None)
        assert result.outcome == "missing" and "git cannot say" in result.note

    def test_the_latest_over_this_tree_decides(self):
        red = a_lint(exit_code=1, findings=[finding()])
        assert answer([red, a_lint()]).outcome == "pass"
        assert answer([a_lint(), red]).outcome == "fail"

    def test_another_ecosystems_run_and_junk_do_not_count(self):
        assert answer(["junk", None, a_lint("node")]).outcome == "missing"

    def test_a_malformed_findings_field_is_unread(self):
        record = a_lint(exit_code=1)
        record["findings"] = "junk"
        assert answer([record]).outcome == "fail"

    def test_a_malformed_finding_is_passed_over(self):
        record = a_lint(exit_code=1, findings=[finding()])
        record["findings"].append("junk")
        assert answer([record]).blocking == (finding(),)

    def test_over_tree_is_the_builds_own_test(self):
        assert over_tree({"tree": signed()}, SIGNATURE)
        assert not over_tree({"tree": None}, SIGNATURE)
        assert not over_tree({"tree": signed(held=False)}, SIGNATURE)


# -- where it sits -----------------------------------------------------------------------------------


class TestTheLanes:
    @pytest.mark.parametrize("lane", ["tdd", "bugfix", "chore", "spec-first"])
    def test_it_rides_beside_the_build_at_the_landing(self, make_manifest, lane):
        machine = load_pipeline_machine(make_manifest({}), lane)
        (landing,) = machine.states_with_role("landing")
        entry = machine.state(landing).entry_gates
        assert GATE in entry and "build.passes" in entry

    @pytest.mark.parametrize("lane", ["docs", "docs-project", "none"])
    def test_a_lane_that_lands_no_code_does_not_carry_it(self, make_manifest, lane):
        assert GATE not in load_pipeline_machine(make_manifest({}), lane).gate_ids()

    def test_no_machine_file_names_it(self):
        assert LINT_GATES == {"landing": {"entry": [GATE]}}
        assert BUILD_GATES == {"landing": {"entry": ["build.passes"]}}
        for path in (DATA_DIR / "machines").glob("*.yaml"):
            assert GATE not in path.read_text(encoding="utf-8"), path.name

    def test_it_is_a_gate_on_the_lint_command(self, make_manifest):
        assert command_of_gate(GATE) == "lint"
        needs = command_needs(make_manifest({}))
        assert {lane for lane, _gates in needs["lint"]} == {"tdd", "bugfix", "chore", "spec-first"}
        assert dict(needs["lint"])["tdd"] == [GATE]

    def test_switched_off_no_lane_reads_it(self, make_manifest):
        assert command_needs(make_manifest({"enforcement": {"rules": {GATE: "off"}}}))["lint"] == []


class TestTheLevels:
    @pytest.mark.parametrize(("profile", "level"),
                             [("standard", "block"), ("strict", "block"), ("loose", "warn")])
    def test_block_in_standard_and_strict_warn_in_loose(self, profile, level):
        raw = yaml.safe_load((DATA_DIR / "profiles" / f"{profile}.yaml").read_text())
        assert raw["rules"][GATE] == level


# -- the gate ---------------------------------------------------------------------------------------


@pytest.fixture
def project(tmp_path) -> Path:
    """A committed python and node project that sets its own lints, on a work branch."""
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "src" / "old.py").write_text("x = 1\n", encoding="utf-8")
    git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["python", "node"]},
                       "commands": {"lint": "ruff check .", "node": {"lint": "npm run lint"}}})
    git(root, "checkout", "-q", "-b", "work")
    return root


def touch(root: Path, rel: str, text: str = "y = 2\n") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", f"touch {rel}")


def over_this_tree(root: Path, ecosystem="python", **kwargs) -> dict:
    commit, digest = core_git.tree_signature(root)
    return a_lint(ecosystem, tree={"root": str(root), "commit": commit, "before": digest,
                                   "commit_after": commit, "after": digest}, **kwargs)


def judged(root: Path, runs=()):
    pipe = {"methodology": "tdd", "state": "reviewing", "evidence": {LINT_RUNS: list(runs)}}
    ctx = RuleContext(manifest=Manifest.locate(root), cwd=root,
                      session={"id": "s", "base": "master", "files": []}, pipeline=pipe)
    return gate(ctx, GATE)


class TestTheGate:
    def test_nothing_armed_is_na_naming_why(self, tmp_path):
        root = tmp_path / "plain"
        git_project(root, {"version": 1, "project": {"name": "d", "ecosystems": ["python"]}})
        git(root, "checkout", "-q", "-b", "work")
        touch(root, "src/a.py")
        result = judged(root)
        assert result.verdict.skipped
        assert "no lint is armed" in result.verdict.message
        assert "adapter:python" in result.verdict.message

    def test_a_missing_lint_fails_with_the_line_that_records_it(self, project):
        touch(project, "src/app.py")
        result = judged(project)
        assert not result.verdict.ok and not result.verdict.skipped
        assert "python missing" in result.verdict.message
        assert "invariant pipeline lint --ecosystem python" in result.verdict.fixes

    def test_a_finding_in_a_touched_file_fails_naming_it(self, project):
        touch(project, "src/app.py")
        runs = [over_this_tree(project, exit_code=1,
                               findings=[finding(), finding("src/old.py", 7, "E501")]),
                over_this_tree(project, "node")]
        result = judged(project, runs)
        assert not result.verdict.ok
        assert "src/app.py:3 F401" in result.verdict.message
        assert "src/old.py" not in result.verdict.message
        assert "src/old.py:7 E501" in result.verdict.detail

    def test_findings_only_elsewhere_are_reported_and_pass(self, project):
        touch(project, "src/app.py")
        runs = [over_this_tree(project, exit_code=1, findings=[finding("src/old.py", 7, "E501")]),
                over_this_tree(project, "node")]
        result = judged(project, runs)
        assert result.verdict.ok and not result.verdict.skipped, result.verdict.message
        assert "reported" in result.verdict.message
        assert "src/old.py:7 E501" in result.verdict.detail

    def test_unread_findings_fall_back_to_the_exit_status(self, project):
        touch(project, "src/app.py")
        clean = [over_this_tree(project, findings=None), over_this_tree(project, "node")]
        assert judged(project, clean).verdict.ok
        red = [over_this_tree(project, exit_code=1, findings=None, note="boom"),
               over_this_tree(project, "node")]
        result = judged(project, red)
        assert not result.verdict.ok and "python red" in result.verdict.message

    def test_each_ecosystem_is_answered_on_its_own(self, project):
        touch(project, "src/app.py")
        result = judged(project, [over_this_tree(project)])
        assert not result.verdict.ok and "node missing" in result.verdict.message
        assert result.verdict.fixes == ("invariant pipeline lint --ecosystem node",)

    def test_a_lint_before_the_last_edit_is_missing(self, project):
        touch(project, "src/app.py")
        runs = [over_this_tree(project), over_this_tree(project, "node")]
        touch(project, "src/app.py", "y = 3\n")
        assert "missing" in judged(project, runs).verdict.message

    def test_a_docs_only_change_is_na(self, project):
        touch(project, "docs/architecture/overview.md", "# changed\n")
        result = judged(project)
        assert result.verdict.skipped and "outside the project's code" in result.verdict.message

    def test_a_change_touching_nothing_is_na(self, project):
        result = judged(project)
        assert result.verdict.skipped and "touches nothing" in result.verdict.message


# -- invariant pipeline lint ------------------------------------------------------------------------


LINT_SH = """\
if [ -f DIRTY ]; then
  echo "app.py:1:1: F401 [*] \\`os\\` imported but unused"
  echo "Found 1 error."
  exit 1
fi
if [ -f BROKEN ]; then echo "error: it broke" >&2; exit 2; fi
echo "All checks passed!"
"""


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    for args in (["init", "-q", "-b", "master"], ["config", "user.email", "t@example.invalid"],
                 ["config", "user.name", "T"]):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "lint.sh").write_text(LINT_SH, encoding="utf-8")
    (root / ".gitignore").write_text("DIRTY\nBROKEN\n", encoding="utf-8")
    configure(root, {"commands": {"lint": "sh lint.sh"}})
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=root, check=True, capture_output=True)
    monkeypatch.chdir(root)
    assert run("session", "start", "x") == 0
    assert run("pipeline", "start", "--task", "t") == 0
    return root


def configure(root: Path, body: dict) -> None:
    manifest = root / MANIFEST_RELPATH
    manifest.parent.mkdir(parents=True, exist_ok=True)
    full = {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]}, **body}
    manifest.write_text(yaml.safe_dump(full), encoding="utf-8")


def lint_runs(capsys) -> list[dict]:
    capsys.readouterr()
    assert run("pipeline", "status", "--json") == 0
    return payload(capsys)["evidence"].get(LINT_RUNS, [])


class TestPipelineLint:
    def test_a_clean_lint_is_run_and_recorded(self, repo, capsys):
        assert run("pipeline", "lint") == 0
        assert "passed  python  sh lint.sh" in capsys.readouterr().out
        (record,) = lint_runs(capsys)
        assert record["exit_code"] == 0 and record["findings"] == []
        commit, digest = core_git.tree_signature(repo)
        assert (record["tree"]["commit"], record["tree"]["before"]) == (commit, digest)
        assert record["tree"]["after"] == digest

    def test_findings_are_read_and_recorded_and_exit_1(self, repo, capsys):
        (repo / "DIRTY").write_text("", encoding="utf-8")
        assert run("pipeline", "lint") == 1
        out = capsys.readouterr().out
        assert "FAILED  python  sh lint.sh  (exit 1)" in out
        assert "findings: 1 read" in out
        (record,) = lint_runs(capsys)
        assert record["findings"] == [{"path": "app.py", "line": 1, "code": "F401",
                                       "message": "`os` imported but unused"}]
        assert record["note"] == "Found 1 error."

    def test_a_failure_naming_nothing_is_unread(self, repo, capsys):
        (repo / "BROKEN").write_text("", encoding="utf-8")
        assert run("pipeline", "lint") == 1
        assert "not read by path and line" in capsys.readouterr().out
        (record,) = lint_runs(capsys)
        assert record["findings"] is None and record["note"] == "error: it broke"

    def test_nothing_armed_runs_and_records_nothing(self, repo, capsys):
        configure(repo, {})
        assert run("pipeline", "lint") == 0
        assert "no lint is armed" in capsys.readouterr().out
        assert lint_runs(capsys) == []

    def test_an_unarmed_or_undeclared_ecosystem_is_refused(self, repo, capsys):
        configure(repo, {"project": {"name": "demo", "ecosystems": ["python", "node"]},
                         "commands": {"lint": "sh lint.sh"}})
        assert run("pipeline", "lint", "--ecosystem", "node") == 2
        assert "lint is not armed" in capsys.readouterr().err
        assert run("pipeline", "lint", "--ecosystem", "rust") == 2
        assert "does not declare" in capsys.readouterr().err
        assert lint_runs(capsys) == []

    def test_two_ecosystems_are_recorded_separately(self, repo, capsys):
        configure(repo, {"project": {"name": "demo", "ecosystems": ["python", "node"]},
                         "commands": {"lint": "sh lint.sh", "node": {"lint": "sh lint.sh"}}})
        assert run("pipeline", "lint") == 0
        records = lint_runs(capsys)
        assert [r["ecosystem"] for r in records] == ["python", "node"]
        assert records[1]["findings"] is None
        assert run("pipeline", "lint", "--ecosystem", "node") == 0
        assert [r["ecosystem"] for r in lint_runs(capsys)] == ["python", "node", "node"]

    def test_a_command_that_cannot_start_is_red_and_unread(self, repo, capsys, monkeypatch):
        from invariant.domains import pipeline as domain

        def refuse(*_args, **_kwargs):
            raise OSError("no such directory")

        monkeypatch.setattr(domain, "run_command", refuse)
        assert run("pipeline", "lint") == 1
        (record,) = lint_runs(capsys)
        assert record["exit_code"] is None and record["findings"] is None
        assert "no such directory" in record["note"]

    def test_the_json_form_is_the_records(self, repo, capsys):
        assert run("pipeline", "lint", "--json") == 0
        assert [r["ecosystem"] for r in payload(capsys)["lints"]] == ["python"]

    def test_the_gate_reads_what_it_recorded(self, repo, capsys):
        (repo / "app.py").write_text("x = 2\n", encoding="utf-8")
        (repo / "DIRTY").write_text("", encoding="utf-8")
        assert run("pipeline", "lint") == 1
        capsys.readouterr()
        assert run("check", GATE) != 0
        assert "app.py:1 F401" in capsys.readouterr().out
        (repo / "DIRTY").unlink()
        assert run("pipeline", "lint") == 0
        capsys.readouterr()
        assert run("check", GATE) == 0, capsys.readouterr().out


# -- the plug-in's handler ---------------------------------------------------------------------------


class TestTheHandler:
    def handled(self, records, *, reason="no lint is armed: x", ecosystem=None):
        asked: list = []
        shown: list = []

        def emit(args, doc, text):
            shown.append((doc, text))
            return 0

        def runner(eco):
            asked.append(eco)
            return records

        args = argparse.Namespace(ecosystem=ecosystem)
        code = pipeline_plugin.lint_command(args, run=runner, unarmed=lambda: reason, emit=emit)
        return code, asked, shown

    def test_it_asks_the_runner_for_the_named_ecosystem(self):
        _code, asked, _shown = self.handled([a_lint()], ecosystem="dart")
        assert asked == ["dart"]

    def test_nothing_recorded_says_why_and_exits_0(self):
        code, _asked, ((doc, text),) = self.handled([])
        assert code == 0 and doc == {"lints": [], "armed": False}
        assert text == "no lint is armed: x"

    def test_each_record_is_one_line_and_a_non_zero_exit_exits_1(self):
        records = [a_lint(), a_lint("node", exit_code=1, findings=[finding()], note="boom"),
                   a_lint("dart", exit_code=None, findings=None, note="cannot start")]
        code, _asked, ((doc, text),) = self.handled(records)
        assert code == 1 and doc == {"lints": records, "armed": True}
        lines = text.splitlines()
        assert lines[0] == "passed  python  ruff check ."
        assert "FAILED  node  ruff check .  (exit 1)" in lines
        assert ("  findings: 1 read; lint.clean fails on those in files the change touches"
                in lines)
        assert "  note: boom" in lines
        assert "FAILED  dart  ruff check .  (could not start)" in lines
        assert "  findings: not read by path and line; lint.clean reads the exit status" in lines

    def test_all_passing_exits_0(self):
        code, _asked, _shown = self.handled([a_lint(), a_lint("node")])
        assert code == 0


# -- doctor's row ------------------------------------------------------------------------------------


def lint_row(manifest) -> tuple[bool, str]:
    return {label: (ok, detail) for label, ok, detail in command_rows(manifest)}["commands.lint"]


class TestDoctorsRow:
    def test_an_adapter_default_arms_nothing(self, make_manifest):
        ok, detail = lint_row(make_manifest({"project": {"name": "d", "ecosystems": ["python"]}}))
        assert ok and detail.startswith("ruff check . (adapter:python); arms nothing")
        assert "commands.lint" in detail and "repository, store or user level" in detail
        assert "read at the landing of tdd (methodology.pipeline)" in detail

    def test_a_set_lint_names_what_it_arms(self, make_manifest):
        manifest = make_manifest({"project": {"name": "d", "ecosystems": ["python", "flutter"]},
                                  "commands": {"lint": "ruff check .",
                                               "flutter": {"lint": "flutter analyze"}}})
        ok, detail = lint_row(manifest)
        assert ok and detail.startswith("ruff check . (repo:")
        assert "arms lint.clean for python, flutter" in detail

    def test_switched_off_no_lane_reads_it(self, make_manifest):
        manifest = make_manifest({"commands": {"lint": "ruff check ."},
                                  "enforcement": {"rules": {GATE: "off"}}})
        assert lint_row(manifest)[1].endswith("read by no lane: lint.clean is off in every lane")

    def test_the_build_row_is_the_same_reading(self, make_manifest):
        rows = {label: detail for label, _ok, detail in command_rows(make_manifest({}))}
        assert rows["commands.build"].startswith("unset; arms nothing: build.passes")


# -- the deliverable ----------------------------------------------------------------------------------


class TestDeliverable:
    def test_each_reader_reads_recorded_real_output(self, tmp_path):
        root = project_with(tmp_path, *RUFF_PATHS, *DART_PATHS, "lib/main.dart")
        assert len(get_adapter("python").lint_findings(fixture("ruff_full.txt"), "", root)) == 23
        assert len(get_adapter("dart").lint_findings(fixture("dart_analyze.txt"), "", root)) == 4
        assert len(get_adapter("flutter").lint_findings(fixture("flutter_analyze.txt"), "",
                                                        root)) == 4

    def test_touched_findings_fail_and_others_are_reported(self):
        result = answer([a_lint(exit_code=1, findings=[finding(), finding("src/b.py")])])
        assert result.outcome == "fail" and len(result.reported) == 1

    def test_none_and_an_empty_list_beside_a_failure_fall_back_to_the_exit(self):
        assert answer([a_lint(exit_code=1, findings=None)]).outcome == "fail"
        assert answer([a_lint(exit_code=1, findings=[])]).outcome == "fail"
        assert answer([a_lint(exit_code=0, findings=None)]).outcome == "pass"

    def test_the_fix_is_pipeline_lint(self):
        assert LINT_FIX == "invariant pipeline lint"

    def test_this_repositorys_own_landing_reads_ruff_and_the_apps_lint(self):
        """invariant sets both lints at its repository level, so each ecosystem
        is armed here and its own adapter reads what its tools print."""
        manifest = Manifest.locate(REPO)
        python, node = arming(manifest, "lint")
        assert python.source.startswith("repo:") and node.source.startswith("repo:")
        assert python.command == "uv run ruff check ."
        assert node.command == "node oracle-app/scripts/run.mjs lint"
        assert armed(manifest, "lint") == ["python", "node"]
