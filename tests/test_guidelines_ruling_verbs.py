# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-045 I19B: what the six ruling commands share, each for itself: the project by its
name, the plan with its digest, and a plan that is held to it."""

from __future__ import annotations

import json

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    OCP,
    SRP,
    no_terminal,
    terminal,
)
from test_guidelines_commit import (  # noqa: F401
    RULESET_REL,
    WHY,
    billing,
    git,
    phone,
    severity,
)

from invariant.cli import main as cli
from invariant.cli.commands import guidelines as plugin
from invariant.cli.commands.guidelines import ruling
from invariant.core import guidelines
from invariant.core.signingstore import signing_home

WORDS = f"own_words: true\nrules:\n  - id: {SRP}\n    statement: Each part does one thing.\n"
RULE = """\
rules:
  - id: solid.mine
    section: solid
    title: Mine
    statement: Say what it is.
    severity: warn
    owner: user
    phases: [review]
    applies_to: ["app/**"]
    check: {kind: judgement, evidence: citation, scope: diff}
"""
#: Each command with what it needs, but for a file, which stands as its text.
SIX = {
    "except": (SRP, "app/m.py"),
    "loosen": (SRP, "--level", "off"),
    "tighten": (OCP, "--level", "blocker"),
    "retire": (SRP,),
    "amend": (WORDS,),
    "add": (RULE,),
}


@pytest.fixture
def argv(tmp_path):
    def made(name: str) -> list[str]:
        given = list(SIX[name])
        if name in ("amend", "add"):
            path = tmp_path / f"{name}.yaml"
            path.write_text(given[0])
            given[0] = str(path)
        return [name, *given]

    return made


@pytest.fixture(autouse=True)
def ocp_only_warns(billing):
    path = billing / RULESET_REL
    start = path.read_text().rindex("severity: blocker")
    path.write_text(path.read_text()[:start] + "severity: warn" + path.read_text()[start + 17:])
    git(billing, "commit", "-qam", "one only warns")


def said(capsys, *argv) -> tuple[int, dict]:
    code = cli.main(["--json", "guidelines", *argv, "--reason", WHY])
    return code, json.loads(capsys.readouterr().out)


def test_the_six_are_the_ones_here():
    assert set(ruling.VERBS) == set(SIX)


@pytest.mark.parametrize("name", SIX)
class TestEach:
    def test_a_dry_run_gives_the_plan_and_asks_nobody(self, billing, capsys, argv, name,
                                                      no_terminal):
        before = (billing / RULESET_REL).read_text()
        code, plan = said(capsys, *argv(name), "--project", "billing", "--dry-run", "--to", "Ada")
        assert code == 0 and plan["dry_run"] and not plan["written"] and len(plan["digest"]) == 64
        assert (billing / RULESET_REL).read_text() == before
        assert signing_home()._requests() == []
        assert cli.main(["guidelines", *argv(name), "--project", str(billing), "--dry-run",
                         "--reason", WHY, "--by", "Ada"]) == 0
        assert f"digest: {plan['digest']}" in capsys.readouterr().out

    def test_what_was_shown_is_what_is_written(self, billing, capsys, argv, name, phone):
        _code, plan = said(capsys, *argv(name), "--project", "billing", "--dry-run", "--to", "Ada")
        code, done = said(capsys, *argv(name), "--project", "billing", "--to", "Ada",
                          f"--if-plan={plan['digest']}")
        assert code == 0 and done["written"] and done["entry"] == plan["entry"]
        assert "committed" not in done and "ruled" in (billing / RULESET_REL).read_text()

    def test_another_plan_is_refused_and_asks_nobody(self, billing, capsys, argv, name, phone):
        code, done = said(capsys, *argv(name), "--project", "billing", "--if-plan", "0" * 64)
        assert code == 1 and done["refused"] == "Something changed since this was shown."
        assert not done["written"] and signing_home()._requests() == []


@pytest.mark.parametrize("name", SIX)
class TestInATask:
    """Each takes the shared ``--id`` (IDEA_042): two tasks stand in one folder, so that alone says which."""

    @pytest.fixture
    def two(self, billing, monkeypatch, capsys):
        monkeypatch.chdir(billing)
        monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
        for one in ("first", "second"):
            assert cli.main(["session", "start", one]) == 0
        capsys.readouterr()
        assert cli.main(["--json", "session", "list"]) == 0
        return [one["id"] for one in json.loads(capsys.readouterr().out)["sessions"]]

    def test_the_task_it_names_is_the_one_asked_in(self, two, capsys, argv, name, phone):
        for one in two:
            _code, done = said(capsys, *argv(name), "--id", one, "--if-plan", "0" * 64)
            assert done["session"] == one
        assert said(capsys, *argv(name), "--if-plan", "0" * 64)[1]["session"] is None

    def test_another_one_in_the_variable_is_refused(self, two, capsys, argv, name, phone,
                                                    monkeypatch):
        monkeypatch.setenv("INVARIANT_SESSION_ID", two[0])
        assert cli.main(["guidelines", *argv(name), "--id", two[1], "--reason", WHY]) == 2
        assert all(one in capsys.readouterr().err for one in two[:1])


@pytest.mark.parametrize("named", ["nobody", "billing"])
def test_the_project_is_the_one_of_that_name(billing, capsys, named, tmp_path, no_terminal):
    if named == "billing":  # and a second one of the same name
        from test_domains import git_project

        from invariant.oracle.home import oracle_home
        from invariant.oracle.index import ProjectIndex

        ProjectIndex(oracle_home()).register(git_project(
            tmp_path / "other", {"version": 1, "project": {"name": "billing"}}), "init")
    assert cli.main(["guidelines", "retire", SRP, "--project", named, "--reason", WHY,
                     "--dry-run"]) == 2
    assert "registered" in capsys.readouterr().err


def test_tighten_makes_it_stop_the_work_again(billing, capsys, terminal):
    terminal("y", "y")
    words = ["--project", "billing", "--by", "Ada", "--reason", WHY]
    assert cli.main(["guidelines", "loosen", SRP, "--level", "off", *words]) == 0
    assert cli.main(["guidelines", "tighten", SRP, "--level", "blocker", *words]) == 0
    assert severity(billing) == "blocker"
    assert cli.main(["guidelines", "tighten", SRP, "--level", "blocker", *words]) == 2
    assert "already at blocker" in capsys.readouterr().err


def test_a_removal_is_shown_with_what_can_go_wrong(billing, capsys, terminal):
    terminal("n")
    assert cli.main(["guidelines", "retire", SRP, "--project", "billing", "--by", "Ada",
                     "--reason", WHY]) == 1
    out = capsys.readouterr().out
    assert f"WARNING: {guidelines.REMOVING}" in out and "nothing was written" in out


def test_other_places_are_a_ruling_of_their_own(billing, capsys, phone, tmp_path):
    path = tmp_path / "places.yaml"
    path.write_text(f"own_words: true\nrules:\n  - id: {SRP}\n    places: ['app/**']\n")
    code, done = said(capsys, "amend", str(path), "--project", "billing", "--to", "Ada")
    assert code == 0 and done["signed"]
    assert done["about"]["other_places"][0]["gone"] == ["**/*.py"]
    rules = yaml.safe_load((billing / RULESET_REL).read_text())["rules"]
    assert rules[0]["applies_to"] == ["app/**"]


def test_without_a_level_loosen_says_which_there_are(billing, capsys, no_terminal):
    for more in ((), ("--to", "warn")):
        assert cli.main(["guidelines", "loosen", SRP, "--project", "billing", "--reason", WHY,
                         *more]) == 2
        assert "--level" in capsys.readouterr().err


def test_a_file_that_is_not_there(billing, capsys, tmp_path, no_terminal):
    assert cli.main(["guidelines", "add", str(tmp_path / "gone"), "--project", "billing",
                     "--reason", WHY]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_nothing_of_the_host_is_imported_by_the_plug_in():
    import ast
    import inspect

    for module in (plugin, ruling):
        for node in ast.walk(ast.parse(inspect.getsource(module))):
            if isinstance(node, ast.ImportFrom):
                assert node.level in (0, 1) and not (node.module or "").startswith("invariant")


def test_a_build_without_the_plug_in_has_none_of_them(monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "invariant.cli.commands.guidelines", None)
    parser = cli.build_parser(without=("guidelines",))
    assert parser.parse_args(["rules", "list"])
    with pytest.raises(SystemExit):
        parser.parse_args(["guidelines", "retire", SRP, "--reason", WHY])
