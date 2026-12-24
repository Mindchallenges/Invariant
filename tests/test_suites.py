"""ADR-045 increment 3 — `core/suites`: one run per ecosystem, and whose a file is.

The per-ecosystem shape of a pipeline's coverage and test runs, the reading of
a record that held one coverage pair for the whole pipeline, and the ownership
of a path given the adapters' answers.
"""

from pathlib import Path

import pytest

from invariant.core import suites

ONE = ["python"]
TWO = ["python", "node"]


def owns(ecosystem: str, path: Path) -> bool:
    return path.suffix == {"python": ".py", "node": ".ts"}[ecosystem]


class TestCoverageByEcosystem:
    def test_each_ecosystem_keeps_its_own_figures(self):
        evidence = {
            suites.COVERAGE_RUNS: {
                "node": suites.coverage_entry({"web/a.ts": 91.0}, {"scope": "full"}),
                "python": suites.coverage_entry({"a.py": 90.0}, {"scope": "scoped"}),
            }
        }
        found = suites.coverage_by_ecosystem(evidence, TWO)
        assert list(found) == ["python", "node"]
        assert found["python"] == {"files": {"a.py": 90.0}, "run": {"scope": "scoped"}}
        assert found["node"]["files"] == {"web/a.ts": 91.0}

    def test_nothing_recorded_is_nothing(self):
        assert suites.coverage_by_ecosystem({}, TWO) == {}
        assert suites.coverage_by_ecosystem(
            {suites.COVERAGE_RUNS: {"python": suites.coverage_entry({}, {})}}, TWO) == {}

    def test_a_pair_from_before_is_the_ecosystem_its_run_names(self):
        evidence = {"coverage": {"web/a.ts": 91.0}, "coverage_run": {"ecosystem": "node"}}
        assert suites.coverage_by_ecosystem(evidence, TWO) == {
            "node": {"files": {"web/a.ts": 91.0}, "run": {"ecosystem": "node"}}
        }

    def test_a_pair_that_names_none_is_the_primarys(self):
        for evidence in (
            {"coverage": {"a.py": 90.0}},
            {"coverage": {"a.py": 90.0}, "coverage_run": {"scope": "full"}},
        ):
            assert suites.coverage_by_ecosystem(evidence, TWO)["python"]["files"] == {"a.py": 90.0}

    def test_a_pair_stands_until_its_ecosystem_runs_again(self):
        evidence = {"coverage": {"a.py": 40.0}, "coverage_run": {"ecosystem": "python"}}
        evidence[suites.COVERAGE_RUNS] = {"node": suites.coverage_entry({"a.ts": 91.0}, {})}
        assert suites.coverage_by_ecosystem(evidence, TWO)["python"]["files"] == {"a.py": 40.0}
        evidence[suites.COVERAGE_RUNS]["python"] = suites.coverage_entry({"a.py": 90.0}, {})
        assert suites.coverage_by_ecosystem(evidence, TWO)["python"]["files"] == {"a.py": 90.0}

    def test_one_ecosystem_owns_every_run_on_record(self):
        """What an undeclared ecosystem left is the primary's, and the
        primary's own entry stands over it."""
        kept = {"generic": suites.coverage_entry({"a.py": 40.0}, {})}
        assert suites.coverage_by_ecosystem({suites.COVERAGE_RUNS: kept}, ONE) == {
            "python": {"files": {"a.py": 40.0}, "run": {}}
        }
        both = {"python": suites.coverage_entry({"a.py": 90.0}, {}), **kept}
        assert suites.coverage_by_ecosystem(
            {suites.COVERAGE_RUNS: both}, ONE)["python"]["files"] == {"a.py": 90.0}

    @pytest.mark.parametrize("value", [None, [], "x", 3, {"python": None}, {"python": ["x"]}])
    def test_a_malformed_field_reads_as_nothing(self, value):
        evidence = {suites.COVERAGE_RUNS: value, "coverage": "x", "coverage_run": []}
        assert suites.coverage_by_ecosystem(evidence, TWO) == {}

    def test_an_entry_is_its_own_copy(self):
        files = {"a.py": 90.0}
        entry = suites.coverage_entry(files, {})
        files["b.py"] = 1.0
        assert entry["files"] == {"a.py": 90.0}


class TestLastTests:
    def test_the_last_run_of_each_ecosystem(self):
        runs = [
            {"ecosystem": "node", "n": 1},
            {"ecosystem": "python", "n": 2},
            {"ecosystem": "python", "n": 3},
        ]
        found = suites.last_tests({"test_runs": runs}, TWO)
        assert [(eco, run["n"]) for eco, run in found.items()] == [("python", 3), ("node", 1)]

    def test_a_run_that_names_none_is_the_primarys(self):
        runs = [{"ecosystem": "python", "n": 1}, {"n": 2}]
        assert suites.last_tests({"test_runs": runs}, TWO)["python"]["n"] == 2

    def test_one_ecosystem_reads_the_last_run_whatever_it_names(self):
        runs = [{"ecosystem": "python", "n": 1}, {"ecosystem": "generic", "n": 2}]
        assert suites.last_tests({"test_runs": runs}, ONE) == {"python": runs[-1]}

    @pytest.mark.parametrize("value", [None, {}, "x", ["x", None]])
    def test_a_malformed_list_reads_as_no_run(self, value):
        assert suites.last_tests({"test_runs": value}, TWO) == {}


class TestOwnership:
    def test_the_first_declared_ecosystem_that_says_yes_has_it(self):
        assert suites.owner_of("web/a.ts", TWO, owns) == "node"
        assert suites.owner_of("a.py", TWO, owns) == "python"
        assert suites.owner_of("a.py", ["node", "python"], lambda eco, path: True) == "node"

    def test_a_file_nobody_owns_is_the_primarys(self):
        assert suites.owner_of("Makefile", TWO, owns) == "python"
        assert suites.owner_of("Makefile", ["node", "python"], owns) == "node"

    def test_paths_by_their_owner_in_declared_order(self):
        assert suites.by_owner(["b.ts", "a.py", "Makefile"], TWO, owns) == {
            "python": ["a.py", "Makefile"], "node": ["b.ts"]
        }
        assert suites.by_owner(["b.ts"], TWO, owns) == {"node": ["b.ts"]}
        assert suites.by_owner([], TWO, owns) == {}


class TestAsked:
    def test_those_that_ran_and_those_touched_in_declared_order(self):
        assert suites.asked(TWO, {"node"}, {"python": ["a.py"]}) == ["python", "node"]
        assert suites.asked(TWO, {"node": 1}, []) == ["node"]
        assert suites.asked(TWO) == []
