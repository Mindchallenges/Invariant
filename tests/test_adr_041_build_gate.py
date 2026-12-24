"""ADR-041 increment 1: the build gate (D1, D2's timeout; DEC_ADR_041_I1).

A declared ecosystem's build is armed only where its ``commands.build``
(``commands.<eco>.build`` for a further one) is set at the user, a store's or
the repository's level: an adapter default arms nothing. ``invariant pipeline
build`` runs each armed build, bounded by ``methodology.gates.build_timeout``,
and records one ``build_runs`` entry per ecosystem, its tree signed before and
after. ``build.passes`` rides the landing of every lane that lands code and
reads the latest build of each armed ecosystem over the tree in hand.

The deliverable is :class:`TestDeliverable`: an adapter-default build arms
nothing and a project-set one does; red, timed-out, stale-tree and missing runs
fail; a docs-only change is N/A; two ecosystems are recorded separately.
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

from invariant.cli.commands import pipeline as pipeline_plugin
from invariant.cli.main import command_rows
from invariant.core import git as core_git
from invariant.core.builds import (
    BUILD_FIX,
    BUILD_RUNS,
    Arming,
    BuildAnswer,
    armed,
    arming,
    build_answer,
    build_record,
    unarmed_reason,
)
from invariant.core.errors import ManifestError
from invariant.core.machines import (
    BUILD_GATES,
    command_needs,
    command_of_gate,
    lands_code,
    load_machine,
    load_pipeline_machine,
)
from invariant.core.manifest import DATA_DIR, MANIFEST_RELPATH, Manifest
from invariant.core.rules import RuleContext

GATE = "build.passes"
SIGNATURE = ("c0ffee", "d1gest")
REPO = Path(__file__).resolve().parent.parent


def manifest_of(tmp_path: Path, body: dict, below=()) -> Manifest:
    root = tmp_path / "proj"
    root.mkdir(exist_ok=True)
    raw = {"version": 1, "project": {"name": "demo"}, **body}
    return Manifest.from_raw(raw, root=root, path=root / MANIFEST_RELPATH, below=below)


def signed(signature=SIGNATURE, *, held=True) -> dict:
    commit, digest = signature
    return {"root": "/x", "commit": commit, "before": digest,
            "commit_after": commit, "after": digest if held else "moved"}


def a_build(ecosystem="python", *, exit_code=0, timed_out=False, hazards=(), note="",
            tree=None) -> dict:
    return build_record(
        ecosystem, "make", exit_code=exit_code, timed_out=timed_out,
        hazards=list(hazards), note=note, tree=signed() if tree is None else tree,
    )


# -- arming (D1, ruling 8) -------------------------------------------------------------------


class TestArming:
    def test_an_adapter_default_arms_nothing(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["node"]}})
        (row,) = arming(manifest, "build")
        assert row == Arming("node", "commands.build", "npm run build", "adapter:node", False)
        assert armed(manifest, "build") == []

    def test_a_repository_level_build_arms_it(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["python"]},
                                          "commands": {"build": "make"}})
        (row,) = arming(manifest, "build")
        assert row.armed and row.source.startswith("repo:") and row.command == "make"
        assert armed(manifest, "build") == ["python"]

    @pytest.mark.parametrize("label", ["user:~/.invariant/config.yaml", "store:shared"])
    def test_the_user_and_store_levels_arm_it(self, tmp_path, label):
        manifest = manifest_of(
            tmp_path, {"project": {"name": "d", "ecosystems": ["python"]}},
            below=[(label, {"commands": {"build": "make"}})],
        )
        assert armed(manifest, "build") == ["python"]
        assert manifest.set_by_configuration("commands.build")

    def test_set_to_null_over_a_default_arms_nothing(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["node"]},
                                          "commands": {"build": None}})
        assert armed(manifest, "build") == []

    def test_a_further_ecosystem_is_armed_by_its_own_key(self, tmp_path):
        manifest = manifest_of(tmp_path, {
            "project": {"name": "d", "ecosystems": ["python", "node"]},
            "commands": {"node": {"build": "npm run build:fast"}},
        })
        rows = {row.ecosystem: row for row in arming(manifest, "build")}
        assert rows["node"].key == "commands.node.build" and rows["node"].armed
        assert not rows["python"].armed
        assert armed(manifest, "build") == ["node"]

    def test_a_default_or_profile_value_is_not_set_by_configuration(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["node"]}})
        assert not manifest.set_by_configuration("commands.build")
        assert not manifest.set_by_configuration("enforcement.rules.privacy.clean")
        assert not manifest.set_by_configuration("paths.docs")

    def test_the_reason_names_each_ecosystem_and_where_its_command_comes_from(self, tmp_path):
        manifest = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["python", "node"]}})
        text = unarmed_reason(arming(manifest, "build"))
        assert "no build is armed" in text
        assert "python: commands.build unset" in text
        assert "node: commands.node.build is npm run build from adapter:node" in text
        assert "repository, store or user level" in text


class TestTheTimeoutKey:
    def test_it_is_null_by_default(self, tmp_path):
        assert manifest_of(tmp_path, {}).get("methodology.gates.build_timeout") is None

    @pytest.mark.parametrize("value", [1, 600, 2.5])
    def test_a_positive_number_of_seconds_loads(self, tmp_path, value):
        manifest = manifest_of(tmp_path, {"methodology": {"gates": {"build_timeout": value}}})
        assert manifest.get("methodology.gates.build_timeout") == value

    @pytest.mark.parametrize("value", [0, -5, True, "600", [600]])
    def test_anything_else_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError) as caught:
            manifest_of(tmp_path, {"methodology": {"gates": {"build_timeout": value}}})
        assert "methodology.gates.build_timeout" in str(caught.value)


# -- the record and its reading ------------------------------------------------------------


class TestTheRecord:
    def test_the_entry_carries_the_fields_d1_fixes(self):
        record = a_build(exit_code=2, note="boom")
        assert set(record) == {"ecosystem", "command", "passed", "exit_code", "timed_out",
                               "hazards", "note", "tree"}
        assert record["passed"] is False and record["exit_code"] == 2

    def test_passed_is_exit_zero_within_the_bound(self):
        assert a_build()["passed"] is True
        assert a_build(exit_code=None, timed_out=True)["passed"] is False
        assert a_build(exit_code=None)["passed"] is False

    def test_a_passing_run_over_this_tree_passes(self):
        answer = build_answer([a_build()], "python", SIGNATURE)
        assert answer == BuildAnswer("pass", answer.note) and "passed" in answer.note

    def test_a_red_run_fails_naming_its_exit(self):
        answer = build_answer([a_build(exit_code=2, note="error: x")], "python", SIGNATURE)
        assert answer.outcome == "fail"
        assert "exit 2" in answer.note and "error: x" in answer.note

    def test_a_timed_out_run_fails(self):
        answer = build_answer([a_build(exit_code=None, timed_out=True)], "python", SIGNATURE)
        assert answer.outcome == "fail" and "timed out" in answer.note

    def test_a_run_carrying_a_hazard_fails(self):
        answer = build_answer([a_build(hazards=["x.lies"])], "python", SIGNATURE)
        assert answer.outcome == "fail" and "x.lies" in answer.note

    def test_no_run_is_missing(self):
        answer = build_answer([], "python", SIGNATURE)
        assert answer.outcome == "missing" and "no build of python is recorded" in answer.note

    def test_a_run_over_another_tree_is_missing(self):
        answer = build_answer([a_build(tree=signed(("c0ffee", "other")))], "python", SIGNATURE)
        assert answer.outcome == "missing" and "none over the tree in hand" in answer.note

    def test_a_run_whose_tree_moved_during_it_is_missing(self):
        answer = build_answer([a_build(tree=signed(held=False))], "python", SIGNATURE)
        assert answer.outcome == "missing"

    def test_an_unsigned_run_is_missing(self):
        record = a_build()
        record["tree"] = None
        assert build_answer([record], "python", SIGNATURE).outcome == "missing"

    def test_another_ecosystems_run_does_not_count(self):
        assert build_answer([a_build("node")], "python", SIGNATURE).outcome == "missing"

    def test_the_latest_over_this_tree_decides(self):
        assert build_answer([a_build(exit_code=1), a_build()], "python", SIGNATURE).outcome == "pass"
        assert build_answer([a_build(), a_build(exit_code=1)], "python", SIGNATURE).outcome == "fail"

    def test_an_unknown_tree_is_missing(self):
        answer = build_answer([a_build()], "python", None)
        assert answer.outcome == "missing" and "git cannot say" in answer.note

    def test_a_malformed_entry_is_passed_over(self):
        assert build_answer(["junk", None, a_build()], "python", SIGNATURE).outcome == "pass"


# -- where it sits (D1) ---------------------------------------------------------------------------


class TestTheLanes:
    @pytest.mark.parametrize("lane", ["tdd", "bugfix", "chore", "spec-first"])
    def test_a_lane_that_lands_code_carries_it_at_its_landing(self, make_manifest, lane):
        machine = load_pipeline_machine(make_manifest({}), lane)
        (landing,) = machine.states_with_role("landing")
        assert GATE in machine.state(landing).entry_gates
        assert lands_code(load_machine(lane))

    @pytest.mark.parametrize("lane", ["docs", "docs-project", "none"])
    def test_a_lane_that_lands_no_code_does_not(self, make_manifest, lane):
        assert GATE not in load_pipeline_machine(make_manifest({}), lane).gate_ids()
        assert not lands_code(load_machine(lane))

    def test_no_machine_file_names_it(self):
        assert BUILD_GATES == {"landing": {"entry": [GATE]}}
        for path in (DATA_DIR / "machines").glob("*.yaml"):
            assert GATE not in path.read_text(encoding="utf-8"), path.name

    def test_a_project_lane_of_the_same_shape_carries_it(self, make_manifest, tmp_path):
        lanes = tmp_path / "lanes"
        lanes.mkdir()
        (lanes / "site.yaml").write_text(yaml.safe_dump({
            "id": "site", "kind": "pipeline", "initial": "writing", "terminal": ["landed"],
            "states": {"writing": {"next": ["landed"]},
                       "landed": {"roles": ["landing"], "entry_gates": ["test.all_pass"]}},
        }), encoding="utf-8")
        manifest = make_manifest({"methodology": {"extra_machines": ["lanes"]}})
        assert GATE in load_pipeline_machine(manifest, "site").state("landed").entry_gates

    def test_a_landing_without_the_suite_does_not(self, make_manifest, tmp_path):
        lanes = tmp_path / "lanes"
        lanes.mkdir()
        (lanes / "prose.yaml").write_text(yaml.safe_dump({
            "id": "prose", "kind": "pipeline", "initial": "writing", "terminal": ["landed"],
            "states": {"writing": {"next": ["landed"]},
                       "landed": {"roles": ["landing"], "entry_gates": ["privacy.clean"]}},
        }), encoding="utf-8")
        manifest = make_manifest({"methodology": {"extra_machines": ["lanes"]}})
        assert GATE not in load_pipeline_machine(manifest, "prose").gate_ids()

    def test_it_is_a_gate_on_the_build_command(self, make_manifest):
        assert command_of_gate(GATE) == "build"
        assert command_of_gate("docs.builds_strict") is None
        lanes = [lane for lane, gates in command_needs(make_manifest({}))["build"]]
        assert set(lanes) == {"tdd", "bugfix", "chore", "spec-first"}
        assert dict(command_needs(make_manifest({}))["build"])["tdd"] == [GATE]

    def test_switched_off_no_lane_reads_it(self, make_manifest):
        manifest = make_manifest({"enforcement": {"rules": {GATE: "off"}}})
        assert command_needs(manifest)["build"] == []


class TestTheLevels:
    @pytest.mark.parametrize(("profile", "level"),
                             [("standard", "block"), ("strict", "block"), ("loose", "warn")])
    def test_block_in_standard_and_strict_warn_in_loose(self, profile, level):
        raw = yaml.safe_load((DATA_DIR / "profiles" / f"{profile}.yaml").read_text())
        assert raw["rules"][GATE] == level


# -- the gate ---------------------------------------------------------------------------------


@pytest.fixture
def project(tmp_path) -> Path:
    """A committed python project that sets its own build, on a work branch."""
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "docs" / "notes.md").parent.mkdir(parents=True, exist_ok=True)
    git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["python", "node"]},
                       "commands": {"build": "make", "node": {"build": "npm run build"}}})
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
    return a_build(ecosystem, tree={"root": str(root), "commit": commit, "before": digest,
                                    "commit_after": commit, "after": digest}, **kwargs)


def judged(root: Path, runs=()):
    pipe = {"methodology": "tdd", "state": "reviewing", "evidence": {BUILD_RUNS: list(runs)}}
    ctx = RuleContext(manifest=Manifest.locate(root), cwd=root,
                      session={"id": "s", "base": "master", "files": []}, pipeline=pipe)
    return gate(ctx, GATE)


class TestTheGate:
    def test_nothing_armed_is_na_naming_why(self, tmp_path):
        root = tmp_path / "plain"
        git_project(root, {"version": 1, "project": {"name": "d", "ecosystems": ["node"]}})
        git(root, "checkout", "-q", "-b", "work")
        touch(root, "src/a.py")
        result = judged(root)
        assert result.verdict.skipped
        assert "no build is armed" in result.verdict.message
        assert "adapter:node" in result.verdict.message

    def test_a_missing_build_fails_with_the_line_that_records_it(self, project):
        touch(project, "src/app.py")
        result = judged(project)
        assert not result.verdict.ok and not result.verdict.skipped
        assert "python missing" in result.verdict.message
        assert "invariant pipeline build --ecosystem python" in result.verdict.fixes

    def test_passing_builds_over_the_tree_in_hand_pass(self, project):
        touch(project, "src/app.py")
        runs = [over_this_tree(project, "python"), over_this_tree(project, "node")]
        result = judged(project, runs)
        assert result.verdict.ok and not result.verdict.skipped, result.verdict.message
        assert "python" in result.verdict.message and "node" in result.verdict.message

    def test_each_ecosystem_is_answered_on_its_own(self, project):
        touch(project, "src/app.py")
        result = judged(project, [over_this_tree(project, "python")])
        assert not result.verdict.ok
        assert "node missing" in result.verdict.message
        assert "python" not in " ".join(result.verdict.fixes)

    @pytest.mark.parametrize("kwargs", [
        {"exit_code": 2}, {"exit_code": None, "timed_out": True}, {"hazards": ["x.lies"]},
    ])
    def test_a_red_timed_out_or_hazarded_build_fails(self, project, kwargs):
        touch(project, "src/app.py")
        runs = [over_this_tree(project, "python", **kwargs), over_this_tree(project, "node")]
        result = judged(project, runs)
        assert not result.verdict.ok and "python red" in result.verdict.message

    def test_a_build_before_the_last_edit_is_missing(self, project):
        touch(project, "src/app.py")
        runs = [over_this_tree(project, "python"), over_this_tree(project, "node")]
        touch(project, "src/app.py", "y = 3\n")
        result = judged(project, runs)
        assert not result.verdict.ok and "missing" in result.verdict.message

    def test_a_docs_only_change_is_na(self, project):
        touch(project, "docs/architecture/overview.md", "# changed\n")
        result = judged(project)
        assert result.verdict.skipped
        assert "outside the project's code" in result.verdict.message

    def test_a_record_only_change_is_na(self, project):
        touch(project, ".claude/memory/note.md", "a note\n")
        touch(project, "docs/reports/r.md", "a report\n")
        assert judged(project).verdict.skipped

    def test_a_manifest_or_a_dependency_file_is_code(self, project):
        touch(project, "pubspec.yaml", "name: x\n")
        assert not judged(project).verdict.ok

    def test_a_change_touching_nothing_is_na(self, project):
        result = judged(project)
        assert result.verdict.skipped and "touches nothing" in result.verdict.message


# -- invariant pipeline build ----------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    for args in (["init", "-q", "-b", "master"], ["config", "user.email", "t@example.invalid"],
                 ["config", "user.name", "T"]):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "build.sh").write_text(
        'echo "building $1"\n[ -f RED ] && { echo "error: it broke" >&2; exit 2; }\nexit 0\n',
        encoding="utf-8",
    )
    (root / ".gitignore").write_text("RED\n", encoding="utf-8")
    configure(root, {"commands": {"build": "sh build.sh python"}})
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


def build_runs(capsys) -> list[dict]:
    capsys.readouterr()
    assert run("pipeline", "status", "--json") == 0
    return payload(capsys)["evidence"].get(BUILD_RUNS, [])


class TestPipelineBuild:
    def test_a_project_set_build_is_run_and_recorded(self, repo, capsys):
        assert run("pipeline", "build") == 0
        out = capsys.readouterr().out
        assert "passed  python  sh build.sh python" in out
        (record,) = build_runs(capsys)
        assert record["ecosystem"] == "python" and record["passed"] is True
        assert record["exit_code"] == 0 and record["timed_out"] is False
        commit, digest = core_git.tree_signature(repo)
        assert (record["tree"]["commit"], record["tree"]["before"]) == (commit, digest)
        assert record["tree"]["after"] == digest

    def test_a_red_build_is_recorded_with_its_last_line_and_exits_1(self, repo, capsys):
        (repo / "RED").write_text("", encoding="utf-8")
        assert run("pipeline", "build") == 1
        out = capsys.readouterr().out
        assert "FAILED  python" in out and "(exit 2)" in out and "error: it broke" in out
        (record,) = build_runs(capsys)
        assert record["passed"] is False and record["note"] == "error: it broke"

    def test_a_build_past_the_timeout_is_stopped_and_red(self, repo, capsys):
        configure(repo, {"commands": {"build": "sleep 5"},
                        "methodology": {"gates": {"build_timeout": 0.5}}})
        assert run("pipeline", "build") == 1
        assert "TIMED OUT  python" in capsys.readouterr().out
        (record,) = build_runs(capsys)
        assert record["timed_out"] is True and record["exit_code"] is None
        assert "methodology.gates.build_timeout" in record["note"]

    def test_nothing_armed_runs_and_records_nothing(self, repo, capsys):
        configure(repo, {})
        assert run("pipeline", "build") == 0
        assert "no build is armed" in capsys.readouterr().out
        assert build_runs(capsys) == []

    def test_an_unarmed_or_undeclared_ecosystem_is_refused(self, repo, capsys):
        configure(repo, {"project": {"name": "demo", "ecosystems": ["python", "node"]},
                        "commands": {"build": "sh build.sh python"}})
        assert run("pipeline", "build", "--ecosystem", "node") == 2
        assert "not armed" in capsys.readouterr().err
        assert run("pipeline", "build", "--ecosystem", "rust") == 2
        assert "does not declare" in capsys.readouterr().err
        assert build_runs(capsys) == []

    def test_two_ecosystems_are_recorded_separately(self, repo, capsys):
        configure(repo, {"project": {"name": "demo", "ecosystems": ["python", "node"]},
                        "commands": {"build": "sh build.sh python",
                                     "node": {"build": "sh build.sh node"}}})
        assert run("pipeline", "build") == 0
        assert [(r["ecosystem"], r["command"]) for r in build_runs(capsys)] == [
            ("python", "sh build.sh python"), ("node", "sh build.sh node"),
        ]
        assert run("pipeline", "build", "--ecosystem", "node") == 0
        assert [r["ecosystem"] for r in build_runs(capsys)] == ["python", "node", "node"]

    def test_a_command_that_cannot_start_is_red(self, repo, capsys, monkeypatch):
        from invariant.domains import pipeline as domain

        def refuse(*_args, **_kwargs):
            raise OSError("no such directory")

        monkeypatch.setattr(domain, "run_command", refuse)
        assert run("pipeline", "build") == 1
        (record,) = build_runs(capsys)
        assert record["exit_code"] is None and "no such directory" in record["note"]

    def test_the_json_form_is_the_records(self, repo, capsys):
        assert run("pipeline", "build", "--json") == 0
        doc = payload(capsys)
        assert [r["ecosystem"] for r in doc["builds"]] == ["python"]

    def test_the_gate_reads_what_it_recorded(self, repo, capsys):
        (repo / "app.py").write_text("x = 2\n", encoding="utf-8")
        assert run("check", GATE) != 0
        capsys.readouterr()
        assert run("pipeline", "build") == 0
        capsys.readouterr()
        assert run("check", GATE) == 0, capsys.readouterr().out


# -- the plug-in's handler -----------------------------------------------------------------------


class TestTheHandler:
    def handled(self, records, *, reason="no build is armed: x", ecosystem=None):
        asked: list = []
        shown: list = []

        def emit(args, doc, text):
            shown.append((doc, text))
            return 0

        def runner(eco):
            asked.append(eco)
            return records

        args = argparse.Namespace(ecosystem=ecosystem)
        code = pipeline_plugin.build_command(args, run=runner, unarmed=lambda: reason, emit=emit)
        return code, asked, shown

    def test_it_asks_the_runner_for_the_named_ecosystem(self):
        _code, asked, _shown = self.handled([a_build()], ecosystem="node")
        assert asked == ["node"]

    def test_nothing_recorded_says_why_and_exits_0(self):
        code, _asked, ((doc, text),) = self.handled([])
        assert code == 0 and doc == {"builds": [], "armed": False}
        assert text == "no build is armed: x"

    def test_each_record_is_one_line_and_a_red_one_exits_1(self):
        records = [a_build(), a_build("node", exit_code=2, note="boom", hazards=["h.x"]),
                   a_build("dart", exit_code=None, timed_out=True, note="stopped")]
        code, _asked, ((doc, text),) = self.handled(records)
        assert code == 1 and doc == {"builds": records, "armed": True}
        lines = text.splitlines()
        assert lines[0] == "passed  python  make"
        assert lines[1] == "FAILED  node  make  (exit 2)"
        assert "  note: boom" in lines and "  hazards: h.x" in lines
        assert "TIMED OUT  dart  make" in lines


# -- doctor's row --------------------------------------------------------------------------------


def build_row(manifest) -> tuple[bool, str]:
    return {label: (ok, detail) for label, ok, detail in command_rows(manifest)}["commands.build"]


class TestDoctorsRow:
    def test_unset_it_arms_nothing_and_names_the_lanes(self, make_manifest):
        ok, detail = build_row(make_manifest({"project": {"name": "d", "ecosystems": ["python"]}}))
        assert ok and detail.startswith("unset; arms nothing")
        assert "repository, store or user level" in detail
        assert "read at the landing of tdd (methodology.pipeline)" in detail
        assert "required by nothing" not in detail

    def test_an_adapter_default_is_named_as_arming_nothing(self, make_manifest):
        ok, detail = build_row(make_manifest({"project": {"name": "d", "ecosystems": ["node"]}}))
        assert ok and detail.startswith("npm run build (adapter:node); arms nothing")

    def test_a_set_build_names_what_it_arms(self, make_manifest):
        manifest = make_manifest({"project": {"name": "d", "ecosystems": ["python", "node"]},
                                  "commands": {"build": "make", "node": {"build": "npm run b"}}})
        ok, detail = build_row(manifest)
        assert ok and detail.startswith("make (repo:")
        assert "arms build.passes for python, node" in detail
        assert "bugfix" in detail and "spec-first" in detail

    def test_switched_off_no_lane_reads_it(self, make_manifest):
        manifest = make_manifest({"commands": {"build": "make"},
                                  "enforcement": {"rules": {GATE: "off"}}})
        assert build_row(manifest)[1].endswith("read by no lane: build.passes is off in every lane")


# -- the deliverable --------------------------------------------------------------------------------


class TestDeliverable:
    def test_an_adapter_default_arms_nothing_and_a_project_set_one_does(self, tmp_path):
        default = manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["node"]}})
        assert armed(default, "build") == []
        assert armed(manifest_of(tmp_path, {"project": {"name": "d", "ecosystems": ["node"]},
                                            "commands": {"build": "npm run b"}}), "build") == ["node"]

    def test_red_timed_out_stale_and_missing_runs_fail(self):
        for runs in ([a_build(exit_code=1)], [a_build(exit_code=None, timed_out=True)],
                     [a_build(tree=signed(("c0ffee", "old")))], []):
            assert build_answer(runs, "python", SIGNATURE).outcome != "pass", runs

    def test_the_fix_is_pipeline_build(self):
        assert BUILD_FIX == "invariant pipeline build"

    def test_this_repository_builds_the_oracles_app_and_no_python(self):
        assert armed(Manifest.locate(REPO), "build") == ["node"]


# -- the run-and-read pieces a build uses ----------------------------------------------------


class TestTheReading:
    def test_the_last_line_is_the_last_non_blank_one_bounded(self):
        from invariant.domains.pipeline import LAST_LINE_CHARS, last_line

        assert last_line("one\n  two  \n\n") == "two"
        assert last_line("\n \n") == ""
        assert last_line("x" * 500) == "x" * LAST_LINE_CHARS

    def test_a_timed_out_streams_text_reads_whatever_it_holds(self):
        from invariant.domains.pipeline import _text

        assert _text(None) == ""
        assert _text(b"caf\xc3\xa9 \xff") == "café �"
        assert _text("plain") == "plain"

    def test_output_hazards_are_the_adapters_that_match_the_output(self):
        from invariant.adapters import get_adapter
        from invariant.domains.pipeline import output_hazards

        python = get_adapter("python")
        assert output_hazards(python, "collected 0 items", "") == [
            "pytest.no_tests_collected_exits_five"
        ]
        assert output_hazards(python, "built wheel", "") == []
