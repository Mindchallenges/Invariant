"""ADR-045 increment 3 — a gate asks the ecosystem that owns the file.

`test.all_pass` judges each ecosystem's last run by itself, and
`coverage.meets_floor` takes a file's figure, the run's scope, its hazards and
its red tests from its owner's run. `sweep.fresh` says which declared suite the
last sweep did not run.
"""

import subprocess
from datetime import date

import pytest
from test_rules import ctx_factory, only, repo, write_manifest  # noqa: F401
from test_sweep_suites import part, swept, unrun

from invariant.core import suites
from invariant.core.rules import evaluate, touched_sources

TODAY = date(2026, 10, 20)
CADENCE = {"cadence_days": 7, "gates": ["coverage.meets_floor", "test.all_pass"]}

GREEN = {"passed": True, "executed": 3, "failed": 0}
RED = {"passed": False, "executed": 3, "failed": 1}


@pytest.fixture
def ctx_of(ctx_factory):  # noqa: F811
    """A session whose change is ``files``, in a project of two ecosystems."""

    def build(files=(), evidence=None, gates=None, ecosystems=("python", "node"), base="", **ctx):
        write_manifest(ctx_factory.main, {
            "version": 1,
            "project": {"name": "demo", "ecosystems": list(ecosystems)},
            "methodology": {"gates": {"coverage_min": 85, **(gates or {})}},
            "enforcement": {"rules": {"coverage.meets_floor": "warn"}},
        })
        for rel in files:
            path = ctx_factory.wt / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("def f():\n    return g()\n", encoding="utf-8")
        return ctx_factory(
            cwd=ctx_factory.main,
            session={"id": "s1", "files": list(files), "worktree": str(ctx_factory.wt),
                     "base": base},
            pipeline={"evidence": evidence or {}},
            **ctx,
        )

    build.main = ctx_factory.main
    return build


def verdict(rule, ctx):
    return only(evaluate([rule], ctx)).verdict


def ran(*runs):
    return {"test_runs": [{"ecosystem": eco, **run} for eco, run in runs]}


def measured(**ecosystems):
    """``{ecosystem: (files, run)}`` as a pipeline keeps it."""
    return {suites.COVERAGE_RUNS: {
        eco: suites.coverage_entry(files, {"suite_passed": True, "scope": "full", **run})
        for eco, (files, run) in ecosystems.items()
    }}


# -- test.all_pass -----------------------------------------------------------


class TestAllPass:
    def suite(self, ctx):
        return verdict("test.all_pass", ctx)

    def test_a_red_run_stands_whatever_ran_after_it(self, ctx_of):
        """The increment's own case: the second one is red, the first one green after it."""
        found = self.suite(ctx_of(["web/a.ts"], ran(("node", RED), ("python", GREEN))))
        assert not found.ok
        assert found.message == "node: the last test run failed (1 failing)"

    def test_its_own_next_run_clears_it(self, ctx_of):
        assert self.suite(ctx_of(
            ["web/a.ts"], ran(("node", RED), ("python", GREEN), ("node", GREEN)))).ok

    def test_every_one_that_ran_is_judged(self, ctx_of):
        found = self.suite(ctx_of([], ran(
            ("python", {**GREEN, "executed": 0}), ("node", {**GREEN, "hazards": ["h1"]}))))
        assert "python: the last run exited clean having executed zero tests" in found.message
        assert "node: the last run passed but carries a hazard" in found.message
        assert "node: h1" in found.detail

    @pytest.mark.parametrize("touched", ["web/a.ts", "web/a.test.ts"])
    def test_the_owner_of_a_touched_file_owes_a_run(self, ctx_of, touched):
        found = self.suite(ctx_of([touched], ran(("python", GREEN))))
        assert not found.ok
        assert "node: no test run recorded" in found.message and touched in found.detail
        assert found.fixes == ("invariant pipeline test --ecosystem node",)

    @pytest.mark.parametrize("touched", ["web/notes.md", "Makefile", "package.json"])
    def test_a_file_that_is_neither_source_nor_test_owes_none(self, ctx_of, touched):
        assert self.suite(ctx_of([touched], ran(("python", GREEN)))).ok

    def test_no_run_at_all_fails_as_it_always_did(self, ctx_of):
        assert self.suite(ctx_of(["web/a.ts"])).message == "no test run recorded"

    def test_where_git_cannot_say_only_what_ran_is_judged(self, ctx_of):
        assert self.suite(ctx_of([], ran(("python", GREEN)), base="no-such-branch")).ok

    def test_with_one_ecosystem_the_words_are_as_they_were(self, ctx_of):
        found = self.suite(ctx_of(["web/a.ts"], ran(("python", RED)), ecosystems=("python",)))
        assert found.message == "the last test run failed (1 failing)"
        assert self.suite(ctx_of(["web/a.ts"], ran(("python", GREEN)), ecosystems=("python",))).ok


class TestAllPassOnACadence:
    GATES = {"schedule": {**CADENCE, "held_paths": ["package.json", "web/core/**"]}}  # noqa: RUF012

    def suite(self, ctx_of, files, *runs):
        return verdict("test.all_pass", ctx_of(files, ran(*runs), gates=self.GATES))

    def test_a_held_path_owes_the_whole_suite_of_its_owner_alone(self, ctx_of):
        scoped, full = {**GREEN, "scope": "scoped"}, {**GREEN, "scope": "full"}
        found = self.suite(ctx_of, ["package.json"], ("python", full), ("node", scoped))
        assert "node: 1 touched path(s)" in found.message
        assert found.fixes[0].startswith("invariant pipeline test --ecosystem node")
        assert self.suite(ctx_of, ["package.json"], ("python", scoped), ("node", full)).ok

    def test_a_held_path_whose_owner_never_ran_is_owed(self, ctx_of):
        assert not self.suite(ctx_of, ["package.json"], ("python", {**GREEN, "scope": "full"})).ok

    def test_the_missing_run_asks_for_a_selector(self, ctx_of):
        found = self.suite(ctx_of, ["web/a.ts"], ("python", GREEN))
        assert found.fixes == ("invariant pipeline test --selector <test>",)


# -- coverage.meets_floor ----------------------------------------------------


class TestTheFloor:
    FILES = ("src/app.py", "web/a.ts")

    def floor(self, ctx_of, evidence, files=FILES, **more):
        return verdict("coverage.meets_floor", ctx_of(files, evidence, **more))

    def test_each_file_is_read_from_its_owners_run(self, ctx_of):
        assert self.floor(ctx_of, measured(
            python=({"src/app.py": 90.0}, {}), node=({"web/a.ts": 91.0}, {}))).ok
        found = self.floor(ctx_of, measured(
            python=({"src/app.py": 90.0}, {}), node=({"web/a.ts": 40.0}, {})))
        assert not found.ok and "web/a.ts 40%" in found.detail

    def test_a_row_of_another_ecosystems_run_is_not_read(self, ctx_of):
        found = self.floor(ctx_of, measured(
            python=({"src/app.py": 90.0, "web/a.ts": 99.0}, {}), node=({"web/b.ts": 91.0}, {})))
        assert not found.ok
        assert "1 changed source file(s) have no coverage row" in found.message
        assert "web/a.ts" in found.detail

    def test_the_missing_ecosystem_is_named(self, ctx_of):
        found = self.floor(ctx_of, measured(python=({"src/app.py": 90.0}, {})))
        assert found.message == "no coverage was recorded for node"
        assert found.fixes == ("invariant pipeline coverage --ecosystem node",)
        assert self.floor(ctx_of, {}).message == "no coverage was recorded for python, node"

    def test_a_missing_run_that_could_measure_nothing_is_not_owed(self, ctx_of):
        found = self.floor(
            ctx_of, measured(python=({"src/app.py": 90.0}, {})),
            files=("src/app.py", "web/a.test.ts"))
        assert found.ok and "web/a.test.ts" in found.detail

    def test_only_tests_touched_is_not_applicable(self, ctx_of):
        assert self.floor(ctx_of, {}, files=("web/a.test.ts",)).skipped

    def test_a_hazard_and_a_red_suite_count_for_their_own_files(self, ctx_of):
        evidence = measured(
            python=({"src/app.py": 90.0}, {}),
            node=({"web/a.ts": 91.0}, {
                "overstating_hazards": ["h1"], "suite_passed": False, "failed": 2}))
        assert "h1" in self.floor(ctx_of, evidence).detail
        assert self.floor(ctx_of, evidence, files=("src/app.py",)).message == (
            "all 1 file(s) at or above 85%")

    def test_a_red_suite_is_told_with_its_name(self, ctx_of):
        found = self.floor(ctx_of, measured(
            python=({"src/app.py": 90.0}, {}),
            node=({"web/a.ts": 91.0}, {"suite_passed": False, "failed": 2, "hazards": ["low"]})))
        assert found.ok and "node was measured on a run where 2 test(s) failed" in found.message
        assert "low" in found.message

    def test_a_record_from_before_is_its_ecosystems(self, ctx_of):
        evidence = {"coverage": {"web/a.ts": 40.0}, "coverage_run": {"ecosystem": "node"}}
        assert not self.floor(ctx_of, evidence, files=("web/a.ts",)).ok

    def test_the_wider_scope_holds_every_ones_own_rows(self, ctx_of):
        found = self.floor(
            ctx_of,
            measured(python=({"src/app.py": 90.0, "web/a.ts": 1.0}, {}),
                     node=({"web/a.ts": 91.0, "web/b.ts": 50.0}, {})),
            gates={"coverage_scope": "all"})
        assert not found.ok and found.detail.startswith("web/b.ts 50%")

    def test_with_one_ecosystem_the_words_are_as_they_were(self, ctx_of):
        found = self.floor(ctx_of, {}, files=("src/app.py",), ecosystems=("python",))
        assert found.message == "no coverage was recorded"
        assert found.fixes == ("invariant pipeline coverage",)


class TestTheFloorOnACadence:
    GATES = {"schedule": {**CADENCE, "held_paths": ["web/core/**"]}}  # noqa: RUF012

    def test_a_held_path_owes_a_full_run_of_its_owner(self, ctx_of):
        def floor(scope):
            return verdict("coverage.meets_floor", ctx_of(
                ["src/app.py", "web/core/a.ts"], measured(
                    python=({"src/app.py": 90.0}, {"scope": "scoped"}),
                    node=({"web/core/a.ts": 91.0}, {"scope": scope})), gates=self.GATES))

        assert floor("full").ok
        assert "--ecosystem node" in floor("scoped").fixes[0]

    def test_the_sweeps_figure_is_from_its_owners_part(self, ctx_of):
        ctx = ctx_of(["src/a.py", "web/a.ts"], gates=self.GATES, base="master")
        commit(ctx_of.main, swept(suites={"node": part()}, branch="master"))
        detail = verdict("coverage.meets_floor", ctx).detail
        assert "src/a.py not measured, no coverage recorded (last sweep 90%" in detail
        assert "web/a.ts not measured, no coverage recorded (last sweep 91%" in detail

    @pytest.mark.parametrize(("node", "said"), [
        (unrun(), "ran no suite for node: its tools are not installed"),
        (part(command="test", files={}), "ran commands.test and measured no coverage for node"),
    ])
    def test_an_owner_with_no_figures_says_why(self, ctx_of, node, said):
        ctx = ctx_of(["web/a.ts"], gates=self.GATES, base="master")
        commit(ctx_of.main, swept(suites={"node": node}, branch="master"))
        detail = verdict("coverage.meets_floor", ctx).detail
        assert said in detail and "(last sweep" not in detail


# -- the sweep's age ---------------------------------------------------------


def commit(main, record):
    folder = main / "docs/sweeps"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / record.name).write_text(record.to_json(), encoding="utf-8")
    for args in (["add", "-A"], ["commit", "-qm", "sweep"]):
        subprocess.run(["git", *args], cwd=main, check=True, capture_output=True)


class TestFresh:
    def fresh(self, ctx_of, record, **more):
        ctx = ctx_of(gates={"schedule": CADENCE}, base="master", extra={"today": TODAY}, **more)
        commit(ctx_of.main, record)
        return verdict("sweep.fresh", ctx)

    def test_a_suite_the_last_sweep_did_not_run_is_said(self, ctx_of):
        found = self.fresh(ctx_of, swept(suites={"node": unrun()}, branch="master"))
        assert not found.ok
        assert "did not run node's suite: its tools are not installed" in found.message

    def test_a_record_from_before_ran_the_primarys_alone(self, ctx_of):
        found = self.fresh(ctx_of, swept(primary=None, branch="master"))
        assert not found.ok and "node" in found.message and "python" not in found.message

    def test_every_suite_ran(self, ctx_of):
        assert self.fresh(ctx_of, swept(suites={"node": part()}, branch="master")).ok

    def test_with_one_ecosystem_a_record_from_before_is_fresh(self, ctx_of):
        assert self.fresh(
            ctx_of, swept(primary=None, branch="master"), ecosystems=("python",)).ok


class TestTouchedSources:
    def test_by_owner_without_tests_docs_or_what_is_declared_no_source(self, ctx_of):
        files = ["src/app.py", "tests/test_app.py", "web/a.ts", "web/a.test.ts", "web/built/x.js",
                 "README.md", "Makefile"]
        ctx = ctx_of(files, gates={"non_source": ["web/built/**"]})
        assert touched_sources(ctx) == {"python": ["src/app.py"], "node": ["web/a.ts"]}
        assert touched_sources(ctx, tests=True) == {
            "python": ["src/app.py", "tests/test_app.py"], "node": ["web/a.test.ts", "web/a.ts"]}
