"""ADR-045 increment 2: the node adapter's coverage (DEC_ADR_045_I2, BUG_018).

Vitest and Jest write the same ``json-summary`` report, Istanbul's: one object,
``total`` first, then a file per key. The reader turns it into a percentage of
lines per file. The samples follow the reporter's own source
(``istanbul-reports`` 3.2, ``json-summary``) and are cut to what is read.

The deliverable is :class:`TestThroughTheEngine`: a sample TypeScript project
meets and misses the floor through the engine's own measuring and the floor's
own rule, and each failure names the file and its figure.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from invariant.adapters import get_adapter
from invariant.adapters.node_coverage import summary_coverage
from invariant.core.errors import UsageError
from invariant.core.rules import RuleContext, evaluate
from invariant.domains.pipeline import measure_coverage

NODE = get_adapter("node")

GREEN = "\n Test Files  1 passed (1)\n      Tests  4 passed (4)\n   Start at  10:00:00\n"
RED = "\n Test Files  1 failed (1)\n      Tests  1 failed | 3 passed (4)\n"


def counts(covered: int, total: int, pct: object = None) -> dict:
    """One figure as Istanbul writes it."""
    figure = pct if pct is not None else (100 * covered / total if total else 100)
    return {"total": total, "covered": covered, "skipped": 0, "pct": figure}


def entry(covered: int, total: int) -> dict:
    """One file: its lines as given, and every other figure at a value of its
    own, so a reader that took the wrong one is seen."""
    return {
        "lines": counts(covered, total),
        "functions": counts(1, 10),
        "statements": counts(2, 10),
        "branches": counts(3, 10),
    }


def summary(files: dict[str, tuple[int, int]]) -> str:
    """A report as the reporter lays it out: one file a line."""
    rows = {"total": entry(1, 2)} | {path: entry(*lines) for path, lines in files.items()}
    return "{" + "\n,".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in rows.items()) + "\n}\n"


class TestTheSummary:
    def test_each_file_has_its_percentage_of_lines_and_total_is_left_out(self):
        assert summary_coverage(summary({"/w/src/a.ts": (3, 4), "/w/src/b.tsx": (5, 5)})) == {
            "/w/src/a.ts": 75.0, "/w/src/b.tsx": 100.0,
        }

    def test_the_figure_is_rounded_down_as_the_reporter_rounds_it(self):
        assert summary_coverage(summary({"/w/a.ts": (2, 3)})) == {"/w/a.ts": 66.66}

    def test_a_file_with_no_lines_is_left_out_and_never_reported_as_100(self):
        text = summary({"/w/types.ts": (0, 0), "/w/a.ts": (1, 2)})
        assert '"pct": 100' in text
        assert summary_coverage(text) == {"/w/a.ts": 50.0}

    def test_a_path_stays_as_the_tool_wrote_it(self):
        assert list(summary_coverage(summary({"src/ü (x)/a.ts": (1, 1)}))) == ["src/ü (x)/a.ts"]

    def test_the_report_is_found_among_other_lines(self):
        text = (
            "\n> website@1.0.0 coverage\n> vitest run\n\n{ not json\n"
            + '{"level": "info", "msg": "ready"}\n'
            + summary({"/w/a.ts": (1, 2)}) + "npm notice {new version}\n"
        )
        assert summary_coverage(text) == {"/w/a.ts": 50.0}

    def test_two_reports_are_joined_and_the_lower_figure_is_kept(self):
        text = summary({"/w/a.ts": (9, 10), "/w/b.ts": (1, 1)}) + summary({"/w/a.ts": (1, 10)})
        assert summary_coverage(text) == {"/w/a.ts": 10.0, "/w/b.ts": 100.0}

    @pytest.mark.parametrize("text", [
        "",
        "no report here",
        "[1, 2]",
        '{"a.ts": {"lines": {"total": 1, "covered": 1}}}',
        '{"total": 3, "a.ts": {"lines": {"total": 1, "covered": 1}}}',
        '{"total": {"lines": 3}, "a.ts": {"lines": {"total": 1, "covered": 1}}}',
        "File | % Stmts | % Branch | % Funcs | % Lines |\na.ts |     100 |      100 |     100 |     100 |\n",
        "{" * 20_000,
    ])
    def test_a_text_that_is_no_summary_measures_nothing(self, text):
        assert summary_coverage(text) == {}

    def test_a_report_cut_short_measures_nothing(self):
        assert summary_coverage(summary({"/w/a.ts": (1, 1), "/w/b.ts": (1, 1)})[:-40]) == {}

    @pytest.mark.parametrize("lines", [
        None, [], {}, {"total": 4}, {"total": "4", "covered": "4"}, {"total": 4, "covered": 5},
        {"total": 4, "covered": -1}, {"total": True, "covered": True},
    ])
    def test_a_file_whose_counts_make_no_figure_is_left_out(self, lines):
        text = json.dumps({"total": entry(1, 2), "a.ts": {"lines": lines}, "b.ts": entry(1, 2),
                           "c.ts": 7})
        assert summary_coverage(text) == {"b.ts": 50.0}


class TestTheDefaults:
    def commands(self) -> dict:
        return NODE.default_commands()

    @pytest.mark.parametrize("name", ["coverage", "coverage_one"])
    def test_the_run_writes_the_summary_into_its_own_result_folder(self, name):
        command = self.commands()[name]
        assert "--coverage.reporter=json-summary" in command
        assert "--coverage.reportsDirectory={result_bundle}" in command

    def test_a_red_suite_still_writes_its_report(self):
        """Vitest writes none by default when a test failed, and the run would
        then be refused as unmeasured instead of recorded as red."""
        assert "--coverage.reportOnFailure=true" in self.commands()["coverage"]

    def test_the_report_leg_prints_the_file_of_this_run(self):
        assert self.commands()["coverage_report"] == "cat {result_bundle}/coverage-summary.json"

    def test_the_scoped_run_differs_only_by_its_selector(self):
        commands = self.commands()
        assert commands["coverage_one"] == commands["coverage"] + " {selector}"

    @pytest.mark.parametrize(("extra", "scope"), [
        ([], "full"), (["--", "--coverage"], "full"),
        (["--", "--coverage", "src/a.test.ts"], None), (["--", "-t", "price"], None),
    ])
    def test_a_measured_run_of_everything_is_known_for_a_full_one(self, extra, scope):
        """What is typed by hand is shorter than the default command, and it
        is still the whole suite."""
        assert NODE.test_scope_of(extra) == scope

    def test_the_result_folder_is_not_mistaken_for_a_record_of_test_counts(self, tmp_path):
        result = NODE.read_run(GREEN, "", 0, bundle=tmp_path)
        assert (result.total, result.note, result.source) == (4, "", "console")


class TestThroughTheEngine:
    """The sample project "Website": two files, a floor of 85."""

    def project(self, make_manifest, tmp_path, coverage: dict | None = None):
        root = tmp_path / "website"
        for rel in ("src/cart.ts", "src/price.ts"):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("export const one = () => 1\n", encoding="utf-8")
        body = {
            "version": 1,
            "project": {"name": "Website", "ecosystems": ["node"]},
            "methodology": {"gates": {"coverage_min": 85, "coverage_scope": "touched"}},
        }
        return make_manifest(body | ({"commands": coverage} if coverage else {}), root), root

    def measured(self, manifest, root: Path, files: dict | None, *, suite=GREEN, code=0):
        """The engine's measuring, over a runner that answers with recorded
        output and writes the report where the command told the tool to."""
        bundle = root.parent / "bundle"
        ran = []

        def runner(command, cwd):
            ran.append(command)
            if command.startswith("cat "):
                kept = Path(command.removeprefix("cat "))
                if kept.is_file():
                    return subprocess.CompletedProcess(command, 0, kept.read_text("utf-8"), "")
                return subprocess.CompletedProcess(command, 1, "", f"cat: {kept}: No such file")
            if files is not None:
                assert f"--coverage.reportsDirectory={bundle}" in command
                bundle.mkdir(exist_ok=True)
                absolute = {f"{root}/{rel}": lines for rel, lines in files.items()}
                (bundle / "coverage-summary.json").write_text(summary(absolute), "utf-8")
            return subprocess.CompletedProcess(command, code, suite, "")

        command = manifest.command_for("coverage", result_bundle=str(bundle))
        run = measure_coverage(manifest, NODE, command, bundle, root, runner=runner)
        assert len(ran) == 2
        return run

    def floor(self, manifest, root: Path, run):
        """The floor's own rule, over what the engine measured."""
        [evaluated] = evaluate(["coverage.meets_floor"], RuleContext(
            manifest=manifest, cwd=root,
            session={"id": "s1", "files": ["src/cart.ts", "src/price.ts"], "base": ""},
            pipeline={"evidence": {"coverage": run.measured}},
        ))
        return evaluated.verdict

    def test_a_project_at_the_floor_meets_it(self, make_manifest, tmp_path):
        manifest, root = self.project(make_manifest, tmp_path)
        run = self.measured(manifest, root, {"src/cart.ts": (17, 20), "src/price.ts": (9, 9)})
        assert run.measured == {f"{root}/src/cart.ts": 85.0, f"{root}/src/price.ts": 100.0}
        assert (run.outcome.total, run.outcome.failed, run.outcome.trustworthy) == (4, 0, True)
        verdict = self.floor(manifest, root, run)
        assert verdict.ok and not verdict.skipped, verdict.message

    def test_a_project_below_it_misses_and_the_failure_names_file_and_figure(
        self, make_manifest, tmp_path
    ):
        manifest, root = self.project(make_manifest, tmp_path)
        run = self.measured(manifest, root, {"src/cart.ts": (3, 4), "src/price.ts": (1, 8)})
        verdict = self.floor(manifest, root, run)
        assert not verdict.ok
        assert "2 file(s) below" in verdict.message
        assert "src/cart.ts" in verdict.detail and "75" in verdict.detail
        assert "src/price.ts" in verdict.detail and "12.5" in verdict.detail

    def test_a_red_suite_is_measured_and_recorded_as_red(self, make_manifest, tmp_path):
        manifest, root = self.project(make_manifest, tmp_path)
        run = self.measured(manifest, root, {"src/cart.ts": (1, 1)}, suite=RED, code=1)
        assert (run.outcome.passed, run.outcome.total, run.outcome.failed) == (False, 4, 1)
        assert run.measured == {f"{root}/src/cart.ts": 100.0}

    def test_BUG_018_a_node_run_is_no_longer_refused_as_unmeasured(self, make_manifest, tmp_path):
        """The symptom: every node project ran its whole suite and was then told
        "produced no per-file measurements". The adapter's own defaults, with
        nothing configured, now measure."""
        manifest, root = self.project(make_manifest, tmp_path)
        assert "parse_coverage" in type(NODE).__dict__
        assert self.measured(manifest, root, {"src/cart.ts": (1, 2)}).measured

    def test_a_run_that_wrote_no_report_is_still_refused(self, make_manifest, tmp_path):
        manifest, root = self.project(make_manifest, tmp_path)
        with pytest.raises(UsageError, match="no per-file measurements"):
            self.measured(manifest, root, None)

    def test_a_run_of_no_tests_is_refused_whatever_it_measured(self, make_manifest, tmp_path):
        manifest, root = self.project(make_manifest, tmp_path)
        with pytest.raises(UsageError, match="executed no tests"):
            self.measured(manifest, root, {"src/cart.ts": (1, 1)},
                          suite="No test files found, exiting with code 0\n")

    def test_jest_s_flags_measure_the_same_way(self, make_manifest, tmp_path):
        """What a Jest project sets in place of the default, as the adapter's
        docstring says."""
        flags = "--coverageReporters=json-summary --coverageDirectory={result_bundle}"
        manifest, root = self.project(
            make_manifest, tmp_path, {"coverage": f"npm test -- --coverage {flags}"}
        )
        bundle = root.parent / "bundle"
        bundle.mkdir()
        command = manifest.command_for("coverage", result_bundle=str(bundle))
        said = {
            command: "Test Suites: 1 passed, 1 total\nTests:       2 passed, 2 total\n",
            f"cat {bundle}/coverage-summary.json": summary({"src/cart.ts": (1, 4)}),
        }
        run = measure_coverage(
            manifest, NODE, command, bundle, root,
            runner=lambda cmd, cwd: subprocess.CompletedProcess(cmd, 0, said[cmd], ""),
        )
        assert (run.measured, run.outcome.total) == ({"src/cart.ts": 25.0}, 2)
