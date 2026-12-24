"""ADR-045 increment 3 — `core/sweep`: a record keeps every ecosystem's suite.

One file a sweep, whose flat fields stay the primary's and whose `suites` holds
a part per further ecosystem. New, still broken and recovered are worked out
per ecosystem, against the last sweep that ran its suite.
"""

import json
from dataclasses import replace

import pytest
from test_sweep import HEAD_B, record

from invariant.core import sweep


def part(**overrides) -> sweep.SuiteRun:
    values = {
        "command": "coverage",
        "executed": 4,
        "failed": 0,
        "passed": True,
        "failing": [],
        "files": {"web/a.ts": 91.0},
    }
    return sweep.SuiteRun(**{**values, **overrides})


def unrun(why="its tools are not installed") -> sweep.SuiteRun:
    return sweep.SuiteRun(command="coverage", outcome=sweep.UNRUN, why=why)


def red(*failing, **overrides) -> sweep.SuiteRun:
    return part(passed=False, failed=len(failing) or None, failing=list(failing) or None, **overrides)


def swept(seq=1, suites=None, primary="python", **overrides) -> sweep.SweepRecord:
    return record(seq=seq, primary=primary, suites=suites, **overrides)


def told(before, now, **overrides) -> sweep.Diff:
    given = {"below_now": {}, "below_before": {}, **overrides}
    return sweep.suite_diff(before, now, **given)


# -- the record --------------------------------------------------------------


class TestTheRecord:
    def test_a_part_reads_back_as_it_was_written(self):
        written = swept(suites={"node": red("web/a.test.ts", why="", hazards=["h"]), "dart": unrun()})
        assert sweep.SweepRecord.from_dict(json.loads(written.to_json())) == written

    def test_a_part_holds_the_declared_fields_and_no_other(self):
        raw = swept(suites={"node": unrun()}).to_dict()["suites"]["node"]
        assert set(raw) == {
            "command", "outcome", "why", "executed", "failed", "passed",
            "failing", "flaky", "files", "hazards",
        }
        assert raw["outcome"] == "unrun" and raw["passed"] is None

    def test_a_record_from_before_still_reads(self):
        raw = record().to_dict()
        del raw["suites"], raw["primary"]
        read = sweep.SweepRecord.from_dict(raw)
        assert read.version == 1 and read.suites is None and read.primary is None

    @pytest.mark.parametrize("change", [
        {"command": "make"}, {"outcome": "skipped"}, {"why": None}, {"passed": None},
        {"failing": "x"}, {"flaky": None}, {"files": []}, {"files": {"a": "x"}},
        {"hazards": [1]}, {"outcome": "unrun"},
    ])
    def test_a_part_of_the_wrong_shape_is_refused(self, change):
        raw = swept(suites={"node": part()}).to_dict()
        raw["suites"]["node"].update(change)
        with pytest.raises(sweep.SweepRecordError):
            sweep.SweepRecord.from_dict(raw)

    @pytest.mark.parametrize("change", [
        {"suites": []}, {"suites": {"node": "x"}}, {"suites": {"node": {}}}, {"primary": 3},
    ])
    def test_a_field_of_the_wrong_shape_is_refused(self, change):
        with pytest.raises(sweep.SweepRecordError):
            sweep.SweepRecord.from_dict({**swept().to_dict(), **change})


class TestSuite:
    def test_the_primarys_answer_is_the_flat_fields(self):
        found = swept(passed=False, failed=1, failing=["t.py::x"], flaky=["t.py::y"]).suite("python")
        assert found == sweep.SuiteRun(
            command="coverage", executed=10, failed=1, passed=False, failing=["t.py::x"],
            flaky=["t.py::y"], files={"src/a.py": 90.0},
        )
        assert found.ran and found.measured

    def test_a_further_ones_answer_is_its_part(self):
        found = swept(suites={"node": part(), "dart": unrun()})
        assert found.suite("node") == part()
        assert not found.suite("dart").ran and not found.suite("dart").measured
        assert not part(command="test").measured

    def test_one_the_record_does_not_hold_is_none(self):
        assert swept(suites={"node": part()}).suite("dart") is None
        assert swept().suite("node") is None

    def test_a_record_that_names_no_primary_answers_for_no_ecosystem(self):
        assert record().suite("python") is None


# -- across sweeps -----------------------------------------------------------


class TestLastRunOf:
    RECORDS = (
        swept(1, {"node": part()}),
        swept(2, {"node": unrun()}),
        swept(3, {"node": part()}, branch="other"),
    )

    def test_the_last_sweep_that_ran_its_suite(self):
        assert sweep.last_run_of(self.RECORDS, "main", "node").seq == 1
        assert sweep.last_run_of(self.RECORDS, "main", "python").seq == 2

    def test_none_ran_it(self):
        assert sweep.last_run_of(self.RECORDS, "main", "dart") is None
        assert sweep.last_run_of([], "main", "node") is None


class TestWithoutARun:
    def test_the_ones_that_were_not_run_and_why(self):
        found = sweep.without_a_run(swept(suites={"node": unrun()}), ["python", "node", "dart"])
        assert found["node"] == "its tools are not installed"
        assert list(found) == ["node", "dart"] and found["dart"]

    def test_every_one_ran(self):
        assert sweep.without_a_run(swept(suites={"node": part()}), ["python", "node"]) == {}


class TestReadingWithThePrimary:
    @pytest.fixture
    def repo(self, tmp_path):
        import subprocess

        def git(*args):
            subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

        git("init", "-q", "-b", "main")
        git("config", "user.email", "t@example.invalid")
        git("config", "user.name", "T")
        folder = tmp_path / "docs/sweeps"
        folder.mkdir(parents=True)
        (folder / "a.json").write_text(record().to_json(), encoding="utf-8")
        (folder / "b.json").write_text(
            swept(2, primary="node", head=HEAD_B).to_json(), encoding="utf-8")
        git("add", "-A")
        git("commit", "-qm", "sweeps")
        return tmp_path

    def test_a_record_that_names_none_is_the_readers_primarys(self, repo):
        records, _ = sweep.read_records(repo, "main", "docs/sweeps", primary="python")
        assert sorted(r.primary for r in records) == ["node", "python"]

    def test_the_last_one_is_read_with_it_too(self, repo):
        assert sweep.last_on(repo, "main", "docs/sweeps", primary="python").record.primary == "node"

    def test_no_primary_given_leaves_it_unnamed(self, repo):
        records, _ = sweep.read_records(repo, "main", "docs/sweeps")
        assert {r.primary for r in records} == {None, "node"}


# -- the diff, per ecosystem -------------------------------------------------


class TestSuiteDiff:
    def test_new_still_broken_and_recovered_are_its_own(self):
        found = told(red("a.test.ts", "b.test.ts"), red("b.test.ts", "c.test.ts"))
        assert found.new == ["test:c.test.ts"]
        assert found.still_broken == ["test:b.test.ts"]
        assert found.recovered == ["test:a.test.ts"]

    def test_the_first_time_its_reds_are_told_and_not_filed(self):
        found = told(None, red("a.test.ts"), below_now={"web/a.ts": 10.0}, below_before=None)
        assert found.baseline and found.new == []
        assert found.current == ["floor:web/a.ts", "test:a.test.ts"]
        assert sweep.settle(found, None).to_file == []

    def test_one_that_was_not_run_neither_breaks_nor_recovers(self):
        found = told(red("a.test.ts"), unrun())
        assert not found.baseline
        assert found.current == found.new == found.still_broken == found.recovered == []

    def test_a_red_with_no_names_is_the_ecosystems_own_key(self):
        found = told(part(), red(), red_key=sweep.suite_red_key("node"))
        assert found.new == ["suite:red:node"]
        again = told(red(), red(), red_key=sweep.suite_red_key("node"))
        assert again.still_broken == ["suite:red:node"]
        assert told(part(), red()).new == [sweep.SUITE_RED]

    def test_a_drop_under_the_floor_is_against_its_last_figures(self):
        found = told(part(), part(), below_now={"web/a.ts": 40.0, "web/b.ts": 1.0},
                     below_before={"web/b.ts": 1.0})
        assert found.floor_drops == {"web/a.ts": 40.0}
        assert found.still_broken == ["floor:web/b.ts"]

    def test_figures_with_none_to_compare_are_told_and_not_filed(self):
        found = told(part(command="test"), part(), below_now={"web/a.ts": 40.0}, below_before=None)
        assert found.unbaselined == ["floor:web/a.ts"] and found.new == []

    def test_a_run_whose_every_red_was_flaky_left_nothing_red(self):
        before = part(passed=False, failing=[], flaky=["a.test.ts"])
        assert told(before, part()).recovered == []


class TestTheCapPerEcosystem:
    MANY = tuple(f"t{n}.test.ts" for n in range(sweep.RERUN_CAP + 1))

    def test_past_it_one_key_of_the_ecosystem_stands_for_all(self):
        key = sweep.suite_red_key("node")
        found = told(part(), red(*self.MANY), red_key=key)
        settled = sweep.settle(found, None, red_key=key)
        assert settled.over_cap and settled.to_file == ["suite:red:node"]

    def test_the_others_reds_do_not_count(self):
        assert sweep.needs_reruns(told(part(), red("a.test.ts")))
        assert not sweep.needs_reruns(told(part(), red(*self.MANY)))


class TestMatrixDiff:
    def test_the_matrices_are_compared_without_any_suite(self):
        before = swept(removal=[{"key": "a", "outcome": "fail"}],
                       builds=[{"target": "mac", "leg": "build", "outcome": "fail"}])
        found = sweep.matrix_diff(
            before, removal_reds={"removal:b"}, unjudged={"build:mac"})
        assert found.new == ["removal:b"] and found.recovered == ["removal:a"]

    def test_the_first_sweep_and_a_first_matrix_are_told_and_not_filed(self):
        first = sweep.matrix_diff(None, leg_reds={"build:mac"})
        assert first.baseline and first.current == ["build:mac"] and first.new == []
        assert sweep.matrix_diff(swept(), leg_reds={"build:mac"}).unbaselined == ["build:mac"]


class TestTheWholeDiffIsItsParts:
    def test_one_ecosystem_reads_as_it_did(self):
        """`diff` is the primary's suite and the matrices, side by side."""
        previous = replace(
            swept(passed=False, failed=1, failing=["t.py::a"]),
            removal=[{"key": "a", "outcome": "fail"}])
        found = sweep.diff(
            previous, passed=False, failing=["t.py::b"], below_now={"src/a.py": 1.0},
            below_before=None, removal_reds={"removal:a"}, leg_reds={"build:mac"})
        assert found.current == ["build:mac", "floor:src/a.py", "removal:a", "test:t.py::b"]
        assert found.new == ["test:t.py::b"] and found.still_broken == ["removal:a"]
        assert found.recovered == ["test:t.py::a"]
        assert found.unbaselined == ["build:mac", "floor:src/a.py"]
