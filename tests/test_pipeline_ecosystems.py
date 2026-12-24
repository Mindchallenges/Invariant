"""ADR-045 increment 3 — a pipeline runs and keeps every ecosystem's suite.

One coverage entry and one test record per ecosystem, so a later run of one
never hides another's; the whole suite of a project that declares several is
every one of them; and the gate receipt vouches for each run on record.
"""

import subprocess
from types import SimpleNamespace

import pytest
from test_adr_013_ecosystems import TWO, started
from test_domains import git_project

from invariant.adapters.node import NodeAdapter
from invariant.core import suites
from invariant.core.errors import ManifestError, UsageError
from invariant.core.manifest import Level
from invariant.core.rules import Evaluated, Verdict
from invariant.domains import pipeline as pipeline_module
from invariant.domains.pipeline import ecosystem_of

ONE = {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]}}

PYTHON_GREEN = "3 passed in 0.01s\napp.py      10      1    90%\n"
NODE_GREEN = "Tests:       2 passed, 2 total\n"


@pytest.fixture
def ran(monkeypatch):
    """What was run, in order; ``answers`` says what each program prints and
    how it exits. Node's figures are a fixed file, whatever its report says."""
    commands: list[str] = []
    answers = {"pytest": (PYTHON_GREEN, 0), "npm": (NODE_GREEN, 0), "cat": ("", 0)}

    def fake_run(command, root):
        commands.append(command)
        stdout, code = answers[command.split()[0]]
        return subprocess.CompletedProcess(command, code, stdout=stdout, stderr="")

    monkeypatch.setattr(pipeline_module, "run_command", fake_run)
    monkeypatch.setattr(NodeAdapter, "parse_coverage", lambda self, raw: {"web/a.ts": 95.0})
    return SimpleNamespace(
        commands=commands, answers=answers,
        programs=lambda: [c.split()[0] for c in commands if not c.startswith("cat ")],
    )


def project(tmp_path, body=TWO, **commands):
    return git_project(tmp_path / "proj", {**body, "commands": commands} if commands else body)


def evidence(pipelines, session):
    return pipelines.current(session.id).evidence


# -- what is kept ------------------------------------------------------------


class TestCoverageIsKeptPerEcosystem:
    def test_the_second_run_leaves_the_firsts_figures(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path))
        pipelines.run_coverage(session.id, selectors=["tests/test_a.py"])
        pipelines.run_coverage(session.id, selectors=["web/a.test.ts"])
        kept = evidence(pipelines, session)[suites.COVERAGE_RUNS]
        assert kept["python"]["files"] == {"app.py": 90.0}
        assert kept["node"]["files"] == {"web/a.ts": 95.0}
        assert kept["python"]["run"]["ecosystem"] == "python"
        assert kept["node"]["run"]["scope"] == "scoped"

    def test_nothing_writes_the_pair_from_before(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path, ONE))
        pipelines.run_coverage(session.id)
        assert not {"coverage", "coverage_run"} & set(evidence(pipelines, session))

    def test_figures_handed_in_alone_are_the_primarys(self, tmp_path):
        session, pipelines = started(project(tmp_path))
        pipelines.record_coverage(session.id, {"app.py": 80.0})
        assert evidence(pipelines, session)[suites.COVERAGE_RUNS] == {
            "python": {"files": {"app.py": 80.0}, "run": {}}
        }

    def test_a_coverage_run_is_its_ecosystems_test_run_too(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path))
        pipelines.run_coverage(session.id, ecosystem="node")
        (record,) = evidence(pipelines, session)["test_runs"]
        assert (record["ecosystem"], record["phase"]) == ("node", "coverage")


# -- the whole suite ---------------------------------------------------------


class TestEverySuite:
    def test_each_ecosystem_in_declared_order_one_record_each(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path))
        records = pipelines.run_test_suites(session.id)
        assert ran.commands == ["pytest", "npm test"]
        assert [r["ecosystem"] for r in records] == ["python", "node"]
        assert evidence(pipelines, session)["test_runs"] == records

    def test_a_red_one_does_not_stop_the_next(self, tmp_path, ran):
        ran.answers["pytest"] = ("1 failed, 2 passed in 0.01s\n", 1)
        session, pipelines = started(project(tmp_path))
        records = pipelines.run_test_suites(session.id)
        assert [r["passed"] for r in records] == [False, True]
        last = suites.last_tests(evidence(pipelines, session), ["python", "node"])
        assert not last["python"]["passed"] and last["node"]["passed"]

    def test_coverage_runs_each_too(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path))
        records = pipelines.run_coverage_suites(session.id)
        assert ran.programs() == ["pytest", "npm"]
        assert [r["ecosystem"] for r in records] == ["python", "node"]
        assert set(evidence(pipelines, session)[suites.COVERAGE_RUNS]) == {"python", "node"}

    def test_each_writes_its_results_into_a_folder_of_its_own(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path, coverage="pytest {result_bundle}"))
        pipelines.run_coverage_suites(session.id)
        first, second = ran.commands[0], ran.commands[1]
        assert first.endswith(f"{session.id}.coverage.xcresult")
        assert f"{session.id}.coverage-node.xcresult" in second

    @pytest.mark.parametrize("run", ["run_test_suites", "run_coverage_suites"])
    def test_a_named_ecosystem_runs_alone(self, tmp_path, ran, run):
        session, pipelines = started(project(tmp_path))
        (record,) = getattr(pipelines, run)(session.id, ecosystem="node")
        assert ran.programs() == ["npm"] and record["ecosystem"] == "node"

    @pytest.mark.parametrize("run", ["run_test_suites", "run_coverage_suites"])
    def test_an_undeclared_one_is_refused(self, tmp_path, ran, run):
        session, pipelines = started(project(tmp_path))
        with pytest.raises(UsageError, match="does not declare the ecosystem 'dart'"):
            getattr(pipelines, run)(session.id, ecosystem="dart")
        assert ran.commands == []

    def test_selectors_are_one_run_of_their_owner(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path))
        (record,) = pipelines.run_test_suites(session.id, selectors=["web/a.test.ts"])
        assert ran.commands == ["npm test -- web/a.test.ts"]
        assert record["scope"] == "scoped"
        (record,) = pipelines.run_coverage_suites(session.id, selectors=["tests/test_a.py"])
        assert record["ecosystem"] == "python" and record["scope"] == "scoped"


class TestAMissingCommand:
    @pytest.mark.parametrize(("run", "name"), [
        ("run_test_suites", "test"), ("run_coverage_suites", "coverage")])
    def test_it_is_refused_by_its_key_before_anything_runs(self, tmp_path, ran, run, name):
        session, pipelines = started(project(tmp_path, node={name: None}))
        with pytest.raises(UsageError, match=rf"commands\.node\.{name}\b.*Nothing was run"):
            getattr(pipelines, run)(session.id)
        assert ran.commands == []
        assert "test_runs" not in evidence(pipelines, session)

    def test_named_alone_it_is_refused_by_its_key_too(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path, node={"test": None}))
        with pytest.raises(ManifestError, match=r"commands\.node\.test"):
            pipelines.run_test_suites(session.id, ecosystem="node")
        (record,) = pipelines.run_test_suites(session.id, ecosystem="python")
        assert record["passed"]


class TestASuiteThatCouldNotBeRecorded:
    def test_the_others_still_run_and_the_refusal_names_each(self, tmp_path, ran):
        ran.answers["pytest"] = ("no tests ran in 0.01s\n", 5)
        session, pipelines = started(project(tmp_path))
        with pytest.raises(UsageError) as refused:
            pipelines.run_coverage_suites(session.id)
        assert "python was not recorded: the coverage run executed no tests" in str(refused.value)
        assert "node ran and is recorded: 2 test(s) executed" in str(refused.value)
        assert set(evidence(pipelines, session)[suites.COVERAGE_RUNS]) == {"node"}


class TestOneEcosystem:
    def test_the_suites_are_the_one_run_there_always_was(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path, ONE))
        (record,) = pipelines.run_test_suites(session.id)
        assert record == pipelines.run_tests(session.id)
        assert ran.commands == ["pytest", "pytest"]

    def test_a_refusal_is_the_one_it_always_was(self, tmp_path, ran):
        ran.answers["pytest"] = ("no tests ran in 0.01s\n", 5)
        session, pipelines = started(project(tmp_path, ONE))
        with pytest.raises(UsageError) as refused:
            pipelines.run_coverage_suites(session.id)
        assert str(refused.value).startswith("the coverage run executed no tests")

    def test_a_missing_command_is_refused_as_it_always_was(self, tmp_path, ran):
        session, pipelines = started(project(tmp_path, ONE, test=None))
        with pytest.raises(ManifestError, match="no command configured for 'test'"):
            pipelines.run_test_suites(session.id)


class TestANamedEcosystemAndItsSelectors:
    def test_it_may_name_whose_an_unclaimed_selector_is(self, tmp_path):
        assert ecosystem_of(project(tmp_path), ["-t engine"], "node") == "node"

    def test_a_selector_another_one_claims_is_refused(self, tmp_path):
        with pytest.raises(UsageError, match="belongs to python, and the run was asked for node"):
            ecosystem_of(project(tmp_path), ["tests/test_a.py"], "node")


# -- the receipt -------------------------------------------------------------


@pytest.fixture
def floor_passes(monkeypatch):
    """The floor rule's own verdict is the rule's tests' business."""
    monkeypatch.setattr(pipeline_module, "evaluate", lambda rules, ctx: [
        Evaluated(rules[0], Level.BLOCK, Verdict.clean("met"))])


@pytest.mark.usefixtures("floor_passes")
class TestTheReceipt:
    def test_it_vouches_for_every_run_on_record(self, tmp_path, ran):
        m = project(tmp_path)
        session, pipelines = started(m)
        pipelines.run_coverage_suites(session.id)
        doc = pipelines.gate_receipt(session.id, cwd=m.root)
        assert doc["match"], doc["reasons"]
        assert list(doc["runs"]) == ["python", "node"]
        assert doc["runs"]["node"]["coverage"] == {"web/a.ts": 95.0}
        assert doc["coverage"] == {"app.py": 90.0} and doc["command"].startswith("pytest")

    def test_one_red_suite_is_no_match_and_says_whose(self, tmp_path, ran):
        ran.answers["npm"] = ("Tests:       1 failed, 1 passed, 2 total\n", 1)
        m = project(tmp_path)
        session, pipelines = started(m)
        pipelines.run_coverage_suites(session.id)
        doc = pipelines.gate_receipt(session.id, cwd=m.root)
        assert not doc["match"]
        assert doc["reasons"] == ["node: the coverage run's suite did not pass (1 failed, exit 1)"]

    def test_a_tree_moved_after_the_first_run_only(self, tmp_path, ran):
        m = project(tmp_path)
        session, pipelines = started(m)
        pipelines.run_coverage(session.id, ecosystem="python")
        (m.root / "late.ts").write_text("export {}\n", encoding="utf-8")
        pipelines.run_coverage(session.id, ecosystem="node")
        (reason,) = pipelines.gate_receipt(session.id, cwd=m.root)["reasons"]
        assert reason.startswith("python: the tree has moved since the coverage run")

    def test_one_ecosystems_reasons_carry_no_name(self, tmp_path, ran):
        ran.answers["pytest"] = (PYTHON_GREEN.replace("3 passed", "1 failed, 2 passed"), 1)
        m = project(tmp_path, ONE)
        session, pipelines = started(m)
        pipelines.run_coverage(session.id)
        assert pipelines.gate_receipt(session.id, cwd=m.root)["reasons"] == [
            "the coverage run's suite did not pass (1 failed, exit 1)"]

    def test_a_record_from_before_is_still_read(self, tmp_path):
        m = project(tmp_path)
        session, pipelines = started(m)
        document = pipelines.store.read(pipelines.relpath(session.id))
        document["current"]["evidence"].update(
            coverage={"app.py": 90.0},
            coverage_run={"command": "pytest", "suite_passed": True, "ecosystem": "python"},
        )
        pipelines.store.write(pipelines.relpath(session.id), document)
        doc = pipelines.gate_receipt(session.id, cwd=m.root)
        assert doc["coverage"] == {"app.py": 90.0} and list(doc["runs"]) == ["python"]
        assert ["no tree signature" in reason for reason in doc["reasons"]] == [True]
