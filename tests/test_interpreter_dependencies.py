"""ADR-007 D20: status and doctor judge an interpreter's environment.

The oracle's agents run the interpreter their plists name. An editable
install makes merged source live at once, but a dependency the merge
declares arrives only with a reinstall; these tests hold that ``oracle
status`` and ``doctor`` say so, naming what is missing and the repair.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import pydeps
from invariant.oracle.home import oracle_home
from invariant.oracle.launchd import plist_for, web_plist_for


def lacking(python: str) -> dict:
    """A probe of an environment the installed invariant needs cryptography in."""
    body = pydeps.probe_here()
    body["python"] = python
    body["distributions"] = {k: v for k, v in body["distributions"].items()
                             if k != "cryptography"}
    return body


@pytest.fixture
def incomplete(monkeypatch):
    monkeypatch.setattr(cli_main, "_python_probe", lacking)


@pytest.fixture
def unprobed(monkeypatch):
    def refuse(python):
        raise pydeps.ProbeError(f"{python} exited 1: boom")
    monkeypatch.setattr(cli_main, "_python_probe", refuse)


def last_json(capsys) -> dict:
    return json.loads(capsys.readouterr().out)


def rows(capsys) -> dict[str, dict]:
    return {c["check"]: c for c in last_json(capsys)["checks"]}


def install_watcher(installer, tmp_path) -> None:
    installer.install(plist_for(sys.executable, tmp_path / "h", 5.0, path="/usr/bin:/bin",
                                pin_home=False))


def install_web(installer) -> None:
    installer.install(web_plist_for(sys.executable, oracle_home(), 7341, path="/bin",
                                    pin_home=False))


class TestStatus:
    def test_a_complete_environment_reads_ok(self, _no_real_launchd, tmp_path, capsys):
        install_watcher(_no_real_launchd, tmp_path)
        assert main(["oracle", "status"]) == 0
        line = next(line for line in capsys.readouterr().out.splitlines()
                    if line.strip().startswith("interpreter"))
        assert line.split() == ["interpreter", "ok", sys.executable]
        assert main(["oracle", "status", "--json"]) == 0
        assert last_json(capsys)["agent"]["dependencies"]["ok"] is True

    def test_a_missing_dependency_reads_incomplete(self, _no_real_launchd, tmp_path,
                                                   incomplete, capsys):
        install_watcher(_no_real_launchd, tmp_path)
        assert main(["oracle", "status"]) == 0
        line = next(line for line in capsys.readouterr().out.splitlines()
                    if line.strip().startswith("interpreter"))
        assert "INCOMPLETE" in line and " ok " not in line
        assert "lacks cryptography>=44" in line
        assert "run '" in line and "then 'invariant oracle install'" in line
        assert main(["oracle", "status", "--json"]) == 0
        deps = last_json(capsys)["agent"]["dependencies"]
        assert deps["ok"] is False and deps["missing"] == ["cryptography>=44"]

    def test_a_probe_that_cannot_run_is_said(self, _no_real_launchd, tmp_path, unprobed,
                                             capsys):
        install_watcher(_no_real_launchd, tmp_path)
        assert main(["oracle", "status"]) == 0
        out = capsys.readouterr().out
        assert "ok" in out and "dependencies not checked" in out and "boom" in out
        assert main(["oracle", "status", "--json"]) == 0
        assert last_json(capsys)["agent"]["dependencies"] == {
            "ok": None, "error": f"{sys.executable} exited 1: boom"}

    def test_a_moved_interpreter_is_not_probed(self, _no_real_launchd, tmp_path, monkeypatch,
                                               capsys):
        monkeypatch.setattr(cli_main, "_python_probe", pytest.fail)
        _no_real_launchd.install(plist_for(str(tmp_path / "gone"), tmp_path / "h", 5.0,
                                           path="/bin", pin_home=False))
        assert main(["oracle", "status", "--json"]) == 0
        assert last_json(capsys)["agent"]["dependencies"] is None

    def test_the_web_python_line(self, _no_real_web_launchd, incomplete, capsys):
        install_web(_no_real_web_launchd)
        assert main(["oracle", "status"]) == 0
        line = next(line for line in capsys.readouterr().out.splitlines()
                    if line.strip().startswith("web python"))
        assert "INCOMPLETE" in line and "then 'invariant oracle install --web'" in line
        assert main(["oracle", "status", "--json"]) == 0
        assert last_json(capsys)["web"]["agent"]["dependencies"]["ok"] is False


class TestDoctor:
    def test_the_agent_rows_fail_naming_the_repair(self, project, monkeypatch, tmp_path,
                                                   _no_real_web_launchd, incomplete, capsys):
        install_watcher(cli_main._oracle_installer(), tmp_path)
        install_web(_no_real_web_launchd)
        monkeypatch.chdir(project)
        assert main(["doctor", "--json"]) == 1
        found = rows(capsys)
        for label, remedy in (("oracle agent interpreter", "invariant oracle install"),
                              ("oracle web interpreter", "invariant oracle install --web")):
            assert found[label]["ok"] is False
            assert found[label]["detail"].startswith(sys.executable)
            assert "lacks cryptography>=44" in found[label]["detail"]
            assert f"then '{remedy}'" in found[label]["detail"]

    def test_a_probe_that_cannot_run_passes_saying_so(self, project, monkeypatch, tmp_path,
                                                      _no_real_launchd, unprobed, capsys):
        install_watcher(_no_real_launchd, tmp_path)
        monkeypatch.chdir(project)
        main(["doctor", "--json"])
        found = rows(capsys)
        assert found["oracle agent interpreter"]["ok"] is True
        assert "dependencies not checked" in found["oracle agent interpreter"]["detail"]
        assert found["python dependencies"]["ok"] is True
        assert "not checked" in found["python dependencies"]["detail"]

    def test_the_running_interpreter_has_its_own_row(self, project, monkeypatch, capsys):
        monkeypatch.chdir(project)
        main(["doctor", "--json"])
        row = rows(capsys)["python dependencies"]
        assert row["ok"] is True
        assert row["detail"].startswith(f"{sys.executable}: ")
        assert "declared requirement" in row["detail"]

    def test_the_running_interpreter_s_row_fails(self, project, monkeypatch, incomplete,
                                                 capsys):
        monkeypatch.chdir(project)
        assert main(["doctor", "--json"]) == 1
        row = rows(capsys)["python dependencies"]
        assert row["ok"] is False and "lacks cryptography>=44" in row["detail"]


class TestTheProbeSeam:
    def wrapper(self, tmp_path: Path, body: str) -> str:
        script = tmp_path / "python"
        script.write_text(f"#!/bin/sh\n{body}\n", "utf-8")
        script.chmod(0o755)
        return str(script)

    def test_this_interpreter_answers_in_process(self, monkeypatch):
        monkeypatch.setattr(cli_main.subprocess, "run", pytest.fail, raising=False)
        assert cli_main._python_probe(sys.executable)["python"] == sys.executable

    def test_another_interpreter_runs_the_probe(self, tmp_path):
        python = self.wrapper(tmp_path, f'exec "{sys.executable}" "$@"')
        assert cli_main._python_probe(python)["prefix"] == sys.prefix

    def test_an_interpreter_that_fails_names_its_last_words(self, tmp_path):
        python = self.wrapper(tmp_path, 'echo first >&2; echo "last words" >&2; exit 3')
        with pytest.raises(pydeps.ProbeError, match="exited 3: last words"):
            cli_main._python_probe(python)

    def test_an_interpreter_that_fails_silently(self, tmp_path):
        python = self.wrapper(tmp_path, "exit 4")
        with pytest.raises(pydeps.ProbeError, match="exited 4$"):
            cli_main._python_probe(python)

    def test_an_interpreter_that_does_not_run(self, tmp_path):
        with pytest.raises(pydeps.ProbeError, match="did not run"):
            cli_main._python_probe(str(tmp_path / "absent"))

    def test_an_answer_out_of_shape(self, tmp_path):
        python = self.wrapper(tmp_path, "echo nonsense")
        with pytest.raises(pydeps.ProbeError, match="no JSON"):
            cli_main._python_probe(python)
