"""ADR-045 increment 2: the counts of a node run (DEC_ADR_045_I2, BUG_117).

Vitest closes a run with ``Tests  3 failed | 12 passed (15)`` and Jest with
``Tests: 3 failed, 12 passed, 15 total``. Both forms follow the runners' own
source (vitest 5.1, ``@jest/reporters`` 30.5). ``total`` is what every other
adapter calls it, the tests executed, so a skipped one is not in it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from test_domains import git_project

from invariant.adapters import get_adapter
from invariant.core.rules import RuleContext, evaluate
from invariant.domains import pipeline as pipeline_module
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

NODE = get_adapter("node")

VITEST_RED = """
 RUN  v5.1.2 /work/website

 Test Files  1 failed | 2 passed (3)
      Tests  3 failed | 12 passed | 2 skipped | 1 todo (18)
   Start at  10:00:00
   Duration  1.20s (transform 80ms, setup 0ms, import 120ms, tests 40ms)
"""
JEST_RED = """
Test Suites: 1 failed, 2 passed, 3 total
Tests:       3 failed, 2 skipped, 1 todo, 12 passed, 18 total
Snapshots:   4 failed, 4 total
Time:        1.2 s
"""


def read(stdout: str = "", stderr: str = "", code: int = 0):
    return NODE.parse_test_output(stdout, stderr, code)


def figures(result) -> tuple:
    return (result.total, result.failed, result.failed_tests, result.skipped)


class TestTheSummaryLine:
    def test_vitest(self):
        result = read(VITEST_RED, code=1)
        assert figures(result) == (15, 3, 3, 3)
        assert not result.passed and result.note == "" and result.hazards == []

    def test_jest_writes_it_on_the_standard_error(self):
        result = read("", JEST_RED, 1)
        assert figures(result) == (15, 3, 3, 3)

    def test_colours_are_taken_off_first(self):
        esc = "\x1b"
        line = (f"{esc}[2m      Tests {esc}[22m {esc}[1m{esc}[31m1 failed{esc}[39m{esc}[22m"
                f"{esc}[2m | {esc}[22m{esc}[1m{esc}[32m2 passed{esc}[39m{esc}[22m"
                f"{esc}[90m (3){esc}[39m\n")
        assert figures(read(line, code=1)) == (3, 1, 1, 0)

    def test_a_vitest_run_whose_tests_line_is_missing_is_not_read_from_its_files(self):
        result = read(" Test Files  2 failed | 5 passed (7)\n", code=1)
        assert figures(result) == (None, None, None, None)
        assert result.note == "no executed-test count found in the output"

    def test_a_jest_run_is_not_read_from_its_suites(self):
        assert read("Test Suites: 2 failed, 7 total\n", code=1).total is None

    def test_an_expected_failure_was_executed_and_did_not_fail(self):
        assert figures(read("      Tests  4 passed | 1 expected fail (5)\n")) == (5, 0, 0, 0)

    def test_the_runs_of_several_packages_are_added_up(self):
        text = "      Tests  4 passed (4)\nTests:       1 failed, 1 passed, 2 total\n"
        assert figures(read(text, code=1)) == (6, 1, 1, 0)

    @pytest.mark.parametrize("line", [
        "      Tests  soon (4)", "expect Tests  4 passed (4)", "Tests: 3 lines in total",
        "      Tests  4 passed (4) in two rooms", "Tests  ran",
    ])
    def test_a_line_that_only_looks_like_it_is_not_read(self, line):
        assert read(line + "\n").total is None


class TestNothingRan:
    @pytest.mark.parametrize("text", [
        "No test files found, exiting with code 0\n\nfilter: src/nope.test.ts\n",
        "\x1b[31mNo test files found, exiting with code 1\n\x1b[39m",
        "No affected test files found, exiting with code 0\n",
        "No changed files found, exiting with code 0\n",
        "No failed tests found, exiting with code 0\n",
    ])
    def test_a_vitest_run_that_found_no_file_is_a_hazard(self, text):
        result = read("", text)
        assert [h.id for h in result.hazards] == ["vitest.no_test_files_found"]
        assert result.total == 0 and not result.trustworthy

    def test_one_empty_package_hides_no_other(self):
        result = read("No test files found, exiting with code 0\n      Tests  4 passed (4)\n")
        assert result.total == 4 and result.passed and not result.trustworthy

    def test_a_vitest_file_that_did_not_load_ran_no_test(self):
        result = read(" Test Files  1 failed (1)\n      Tests  no tests\n", code=1)
        assert (result.total, result.failed) == (0, 0)

    def test_a_name_filter_that_skipped_every_test_is_no_pass_to_trust(self):
        for text in ("      Tests  12 skipped (12)\n", "Tests:       12 skipped, 12 total\n"):
            result = read(text)
            assert (result.total, result.skipped) == (0, 12)
            assert result.passed and not result.trustworthy
            assert "no test was executed" in result.note

    def test_jest_s_own_words_stay_a_hazard(self):
        result = read("", "No tests found, exiting with code 0\n")
        assert [h.id for h in result.hazards] == ["jest.pattern_matched_no_tests"]
        assert result.total == 0


class TestThroughThePipeline:
    """A made-up "Website", run by Vitest, through the engine's own run."""

    def ran(self, monkeypatch, tmp_path: Path, output: str, code: int, *selectors: str):
        manifest = git_project(tmp_path / "website", {
            "version": 1, "project": {"name": "Website", "ecosystems": ["node"]},
        })
        commands = []

        def runner(command, root):
            commands.append(command)
            return subprocess.CompletedProcess(command, code, stdout=output, stderr="")

        monkeypatch.setattr(pipeline_module, "run_command", runner)
        session = SessionDomain(manifest).start("x")
        pipelines = PipelineDomain(manifest)
        pipelines.start(session.id)
        record = pipelines.run_tests(session.id, phase="red", selectors=selectors)
        context = RuleContext(
            manifest=manifest, cwd=manifest.root, session={"id": session.id, "files": []},
            pipeline={"evidence": pipelines.current(session.id).evidence},
        )
        return commands, record, lambda rule: evaluate([rule], context)[0].verdict

    def test_BUG_117_a_red_vitest_run_is_proof_of_red(self, monkeypatch, tmp_path):
        """The symptom: ``executed`` and ``failed`` were ``None``, so the run
        was refused as "no failure count could be parsed from its output" and
        counted as "an unknown number of failing"."""
        _, record, verdict = self.ran(monkeypatch, tmp_path, VITEST_RED, 1, "src/a.test.ts")
        assert (record["executed"], record["failed"], record["note"]) == (15, 3, "")
        assert verdict("test.new_test_fails").ok
        suite = verdict("test.all_pass")
        assert not suite.ok and "unknown number" not in suite.message + suite.detail

    def test_BUG_117_a_vitest_run_of_nothing_is_no_green_suite(self, monkeypatch, tmp_path):
        """The other half: ``None`` is not 0, so the zero-executed checks
        never fired."""
        _, _, verdict = self.ran(monkeypatch, tmp_path, "      Tests  12 skipped (12)\n", 0)
        assert "executed zero tests" in verdict("test.all_pass").message

    def test_two_test_files_are_one_scoped_run(self, monkeypatch, tmp_path):
        commands, record, _ = self.ran(
            monkeypatch, tmp_path, VITEST_RED, 1, "src/a.test.ts", "src/b.test.ts"
        )
        assert commands == ["npm test -- src/a.test.ts src/b.test.ts"]
        assert record["executed"] == 15


def test_which_tests_failed_is_not_read_by_name():
    assert NODE.failing_test_ids(VITEST_RED, "", None) is None


def test_every_hazard_says_whether_it_can_make_a_measurement_look_better():
    assert {h.id: h.can_overstate for h in NODE.hazards()} == {
        "npm.missing_script_exits_nonzero_for_the_wrong_reason": False,
        "jest.pattern_matched_no_tests": False,
        "vitest.no_test_files_found": False,
    }
