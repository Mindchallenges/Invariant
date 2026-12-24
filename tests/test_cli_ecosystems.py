"""ADR-045 increment 3 — what `invariant pipeline` and `invariant sweep` say of
every ecosystem's suite.

With several declared, no selector runs each and `--json` is `{"runs": [...]}`;
with one, both the words and the document are what they were.
"""

import json
import subprocess

import pytest
import yaml
from test_cli import out, payload, run
from test_sweep_suites import part, swept, unrun

from invariant.cli import main as cli
from invariant.core.manifest import MANIFEST_RELPATH

PYTHON = "echo '3 passed in 0.01s'; echo 'app.py 10 1 90%'"
SUMMARY = '{"total": {"lines": {}}, "web/a.ts": {"lines": {"total": 10, "covered": 9}}}'
NODE = {
    "test": "echo 'Tests: 2 passed, 2 total'",
    "test_one": "echo 'Tests: 1 passed, 1 total' {selector}",
    "coverage": "echo 'Tests: 2 passed, 2 total'",
    "coverage_report": "cat figures.json",
}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A started pipeline in a project of the ecosystems named."""

    def start(*ecosystems, **node):
        root = tmp_path / "proj"
        root.mkdir()
        body = {
            "version": 1,
            "project": {"name": "demo", "ecosystems": list(ecosystems)},
            "commands": {"test": PYTHON, "coverage": PYTHON},
        }
        if "node" in ecosystems:
            body["commands"]["node"] = {**NODE, **node}
        (root / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (root / MANIFEST_RELPATH).write_text(yaml.safe_dump(body), encoding="utf-8")
        (root / "figures.json").write_text(SUMMARY, encoding="utf-8")
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.invalid"],
                     ["config", "user.name", "T"], ["add", "-A"], ["commit", "-qm", "base"]):
            subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
        monkeypatch.chdir(root)
        monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
        assert run("session", "start", "x") == 0
        assert run("pipeline", "start", "--task", "t") == 0
        return root

    return start


class TestPipelineTest:
    def test_no_selector_runs_every_one_and_names_each(self, project, capsys):
        project("python", "node")
        capsys.readouterr()
        assert run("pipeline", "test") == 0
        text = out(capsys)
        assert "python: passed  3 test(s) executed" in text
        assert "node: passed  2 test(s) executed" in text
        assert run("pipeline", "test", "--json") == 0
        assert [r["ecosystem"] for r in payload(capsys)["runs"]] == ["python", "node"]

    def test_a_red_suite_is_a_result_and_no_error(self, project, capsys):
        project("python", "node", test="echo 'Tests: 1 failed, 1 total'; exit 1")
        assert run("pipeline", "test") == 0
        assert "node: FAILED" in out(capsys)

    def test_one_is_named(self, project, capsys):
        project("python", "node")
        assert run("pipeline", "test", "--ecosystem", "node", "--json") == 0
        (record,) = payload(capsys)["runs"]
        assert record["ecosystem"] == "node"

    def test_a_missing_command_is_refused_by_its_key(self, project, capsys):
        project("python", "node", test=None)
        assert run("pipeline", "test") != 0
        assert "commands.node.test" in capsys.readouterr().err

    def test_with_one_ecosystem_it_is_the_run_itself(self, project, capsys):
        project("python")
        capsys.readouterr()
        assert run("pipeline", "test") == 0
        assert out(capsys).startswith("passed  3 test(s) executed")
        assert run("pipeline", "test", "--json") == 0
        assert payload(capsys)["executed"] == 3


class TestPipelineCoverage:
    def test_every_one_is_measured_and_named(self, project, capsys):
        project("python", "node")
        capsys.readouterr()
        assert run("pipeline", "coverage") == 0
        text = out(capsys)
        assert "python: ran: " in text and "node: ran: " in text and "web/a.ts  90%" in text
        assert run("pipeline", "coverage", "--ecosystem", "node", "--json") == 0
        (result,) = payload(capsys)["runs"]
        assert result["coverage"] == {"web/a.ts": 90.0}

    def test_one_with_nothing_to_cover_is_left_out(self, project, capsys):
        project("python", "sphinx")
        assert run("pipeline", "coverage", "--json") == 0
        assert [r["ecosystem"] for r in payload(capsys)["runs"]] == ["python"]

    def test_with_one_ecosystem_it_is_the_run_itself(self, project, capsys):
        project("python")
        capsys.readouterr()
        assert run("pipeline", "coverage") == 0
        assert out(capsys).startswith("ran: ")
        assert run("pipeline", "coverage", "--json") == 0
        assert payload(capsys)["coverage"] == {"app.py": 90.0}


class TestTheReceipt:
    def test_a_match_tells_every_run(self, project, capsys):
        root = project("python", "node")
        (root / "app.py").write_text("x = 1\n", encoding="utf-8")
        assert run("pipeline", "coverage") == 0
        capsys.readouterr()
        assert run("pipeline", "receipt") == 0
        lines = out(capsys).splitlines()
        assert lines[0].startswith("receipt: MATCH")
        assert "  python" in lines and "  node" in lines and "    web/a.ts  90%" in lines
        assert lines[-1].startswith("  coverage.meets_floor:")

    def test_a_touched_source_whose_ecosystem_has_no_run_is_no_match(self, project, capsys):
        root = project("python", "node")
        (root / "app.py").write_text("x = 1\n", encoding="utf-8")
        (root / "a.ts").write_text("export const a = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=root, check=True)
        assert run("pipeline", "coverage", "--ecosystem", "python") == 0
        capsys.readouterr()
        assert run("pipeline", "receipt", "--json") == 1
        reasons = payload(capsys)["reasons"]
        assert any(r.startswith("node: the change touches its source") for r in reasons)


class TestTheSweepsWords:
    def test_a_further_suite_has_a_line(self):
        record = swept(suites={"node": part(), "dart": unrun()})
        assert cli._further_suites(record) == [
            "  node: commands.node.coverage: 4 executed, 0 failing, green, 1 file(s) measured",
            "  dart: not run, its tools are not installed",
        ]

    def test_one_that_ended_in_an_error_says_how(self):
        ended = part(executed=None, failed=None, passed=False, files={}, why="it ended with exit 2")
        (line,) = cli._further_suites(swept(suites={"node": ended}))
        assert "? executed, ? failing, red" in line and line.endswith("(it ended with exit 2)")

    def test_with_one_ecosystem_there_is_none(self):
        assert cli._further_suites(swept()) == []

    def test_show_tells_them(self, project, capsys):
        root = project("python", "node")
        record = swept(suites={"node": part()})
        (root / "docs/sweeps").mkdir(parents=True)
        (root / "docs/sweeps" / record.name).write_text(record.to_json(), encoding="utf-8")
        for args in (["add", "-A"], ["commit", "-qm", "sweep"]):
            subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
        capsys.readouterr()
        assert run("sweep", "show") == 0
        assert "node: commands.node.coverage: 4 executed" in out(capsys)
        assert run("sweep", "show", "--json") == 0
        assert json.loads(out(capsys))["suites"]["node"]["files"] == {"web/a.ts": 91.0}
