"""ADR-045 increment 3 — a sweep runs, keeps and files every ecosystem's suite.

The primary's as before, then each further one through the same seam with its
own command, adapter and result folder. A red one is filed, one that could not
be started is kept as such with the reason, and neither costs the primary its
record.
"""

import json
import subprocess
from types import SimpleNamespace

import pytest
from test_sweep_domain import (  # noqa: F401
    COVER,
    FULL,
    TODAY,
    Suite,
    commit_change,
    items,
    manifest,
    proj,
)

from invariant.adapters.node import NodeAdapter
from invariant.adapters.python_ import PythonAdapter
from invariant.core import sweep as core
from invariant.core.store import JsonStore
from invariant.domains.sweep import SweepDomain

NODE = {
    "coverage": "node-cover {result_bundle}", "coverage_report": "node-report",
    "test": "node-full", "test_one": "node-one {selector}",
}


class Naming(NodeAdapter):
    """A node adapter that names its failing tests, as a later one may."""

    def failing_test_ids(self, stdout, stderr, bundle=None, *, root=None):
        return [line[5:] for line in stdout.splitlines() if line.startswith("FAIL ")]


class Both(Suite):
    """The Python suite of `Suite`, and a node one beside it.

    ``red`` fail in the whole run and ``alone_green`` pass when run alone;
    ``exits`` and ``prints`` stand in for how the whole run ended.
    """

    def __init__(self, red=(), alone_green=(), figures=None, exits=None, prints=None, **python):
        super().__init__(**python)
        self.red, self.alone_green = list(red), set(alone_green)
        self.figures = {"web/a.ts": 91.0} if figures is None else figures
        self.exits, self.prints = exits, prints

    def __call__(self, command, root):
        if not command.startswith("node-"):
            return super().__call__(command, root)
        self.calls.append(command)
        program, _, rest = command.partition(" ")
        if program == "node-report":
            rows = {f"{root}/{path}": {"lines": {"covered": int(pct), "total": 100}}
                    for path, pct in self.figures.items()}
            return done(command, 0, json.dumps({"total": {"lines": {}}, **rows}))
        if program == "node-one":
            failed = rest not in self.alone_green
            return done(command, int(failed), f"Tests: {tally(1, int(failed))}")
        if self.prints is not None or self.exits is not None:
            return done(command, self.exits or 0, self.prints or "")
        lines = [f"FAIL {test}" for test in self.red] + [f"Tests: {tally(30, len(self.red))}"]
        return done(command, 1 if self.red else 0, "\n".join(lines))


def tally(total, failed):
    red = f"{failed} failed, " if failed else ""
    return f"{red}{total - failed} passed, {total} total"


def done(command, code, stdout):
    return subprocess.CompletedProcess(command, code, stdout, "")


@pytest.fixture
def swept(proj):  # noqa: F811
    """Sweep the project with a suite, in turn: each sweep has a commit of its own."""
    count = iter(range(99))

    def sweep(suite, node=NODE, names=True, ecosystems=("python", "node"), dry_run=False, **extra):
        commit_change(proj, f"change{next(count)}")
        m = manifest(proj, project__ecosystems=list(ecosystems), commands__node=node, **extra)
        adapters = {"python": PythonAdapter(), "node": Naming() if names else NodeAdapter()}
        domain = SweepDomain(
            m, JsonStore(m.state_root), runner=suite, today=TODAY, adapter_for=adapters.__getitem__)
        return domain.run(dry_run=dry_run)

    return sweep


def keys(report):
    return [entry["key"] for entry in report.filed]


class TestBothAreRunAndKept:
    def test_one_record_holds_both_suites(self, swept, proj):  # noqa: F811
        suite = Both()
        report = swept(suite)
        programs = [call.split()[0] for call in suite.calls]
        assert programs == ["pytest", "node-cover", "node-report"]
        read = json.loads((proj / report.record_path).read_text(encoding="utf-8"))
        assert (read["primary"], read["executed"], read["files"]) == (
            "python", 10, {"src/a.py": 90.0})
        assert read["suites"]["node"]["files"] == {"web/a.ts": 91.0}
        assert read["suites"]["node"]["outcome"] == "ran"
        assert core.SweepRecord.from_dict(read) == report.record
        assert report.committed

    def test_each_has_a_result_folder_of_its_own(self, swept):
        suite = Both()
        swept(suite)
        assert suite.calls[1].endswith("coverage-node.xcresult")

    def test_a_dry_run_runs_both_and_files_nothing(self, swept, proj):  # noqa: F811
        assert swept(Both(), dry_run=True).record.suite("node").ran
        assert not (proj / "docs/sweeps").exists()

    def test_without_the_floor_on_the_cadence_the_tests_alone_are_run(self, swept):
        suite = Both()
        report = swept(suite, methodology__gates__schedule__gates=["test.all_pass"])
        assert suite.calls == [FULL, "node-full"]
        assert report.record.suite("node").command == "test"

    def test_with_one_ecosystem_nothing_is_added(self, swept):
        suite = Suite()
        record = swept(suite, node=None, ecosystems=("python",)).record
        assert suite.calls == [COVER] and record.suites is None


class TestWhatIsFiled:
    def test_the_first_time_its_reds_are_told_and_not_filed(self, swept):
        swept(Suite(), node=None, ecosystems=("python",))
        report = swept(Both(red=["a.test.ts"]))
        assert report.filed == [] and "test:a.test.ts" in report.current
        assert any("first time" in note and "test:a.test.ts" in note for note in report.notes)

    def test_a_new_red_is_run_again_alone_and_filed(self, swept, proj):  # noqa: F811
        swept(Both())
        suite = Both(red=["a.test.ts", "b.test.ts"], alone_green=["b.test.ts"])
        report = swept(suite)
        assert keys(report) == ["flaky:b.test.ts", "test:a.test.ts"]
        assert suite.calls[-2:] == ["node-one a.test.ts", "node-one b.test.ts"]
        assert report.record.suite("node").failing == ["a.test.ts"]
        assert report.record.suite("node").flaky == ["b.test.ts"] and report.record.flaky == []
        body = items(proj)[report.filed[1]["item"]].body
        assert "`commands.node.coverage`: 30 executed, 2 failing" in body

    def test_a_red_that_names_no_test_is_the_ecosystems_own_key(self, swept):
        swept(Both(), names=False)
        report = swept(Both(red=["a.test.ts"]), names=False)
        assert keys(report) == ["suite:red:node"]
        assert "the node suite is red" in report.filed[0]["title"]

    def test_the_cap_counts_each_by_itself(self, swept, proj):  # noqa: F811
        swept(Both())
        many = [f"t{n}.test.ts" for n in range(core.RERUN_CAP + 1)]
        report = swept(Both(red=many, failing=["tests/t.py::a"]))
        assert keys(report) == ["test:tests/t.py::a", "suite:red:node"]
        assert "21 node tests went red" in report.filed[1]["title"]

    def test_a_file_under_the_floor_is_filed_once(self, swept):
        swept(Both())
        low = {"web/a.ts": 40.0}
        assert keys(swept(Both(figures=low))) == ["floor:web/a.ts"]
        again = swept(Both(figures=low))
        assert again.filed == [] and again.still_broken[0]["key"] == "floor:web/a.ts"
        assert swept(Both()).recovered == ["floor:web/a.ts"]


class TestOneThatCouldNotBeStarted:
    @pytest.mark.parametrize(("node", "suite", "why"), [
        ({**NODE, "coverage": None}, {}, "commands.node.coverage is not set"),
        (NODE, {"exits": 127, "prints": "sh: vitest: command not found"}, "not installed"),
        ({**NODE, "coverage": "node-cover {phone}"}, {}, "could not be resolved"),
    ])
    def test_it_is_kept_as_unrun_and_files_nothing(self, swept, node, suite, why):
        swept(Both())
        report = swept(Both(**suite), node=node)
        assert report.committed and report.filed == []
        found = report.record.suite("node")
        assert not found.ran and why in found.why
        assert any("node's suite was not run" in note for note in report.notes)

    def test_the_tests_alone_say_it_by_their_exit(self, swept):
        report = swept(Both(exits=127, prints="not found"),
                       methodology__gates__schedule__gates=["test.all_pass"])
        assert not report.record.suite("node").ran

    def test_a_runner_that_cannot_start_it(self, swept):
        class Broken(Both):
            def __call__(self, command, root):
                if command.startswith("node-"):
                    raise OSError("no such shell")
                return super().__call__(command, root)

        assert "could not be started" in swept(Broken()).record.suite("node").why

    def test_it_neither_breaks_nor_recovers_what_was_red(self, swept):
        swept(Both())
        swept(Both(red=["a.test.ts"]))
        away = swept(Both(exits=127))
        assert away.recovered == [] and away.still_broken == []
        back = swept(Both(red=["a.test.ts"]))
        assert back.filed == [] and back.still_broken[0]["key"] == "test:a.test.ts"


class TestOneThatEndedInAnError:
    def test_it_is_a_finding(self, swept, proj):  # noqa: F811
        swept(Both())
        report = swept(Both(exits=2, prints="Tests  no tests"))
        assert keys(report) == ["suite:red:node"]
        found = report.record.suite("node")
        assert found.ran and not found.passed and found.why == "it ended with exit 2 and ran no test"
        assert found.why in items(proj)[report.filed[0]["item"]].body

    def test_figures_that_cannot_be_read_are_one_too_and_recover_no_file(self, swept):
        swept(Both())
        swept(Both(figures={"web/a.ts": 40.0}))
        report = swept(Both(figures={}))
        assert "its coverage could not be read" in report.record.suite("node").why
        assert keys(report) == ["suite:red:node"] and report.recovered == []


class TestAnEcosystemWithNothingToCover:
    def test_its_tests_are_run_instead(self, swept, monkeypatch):
        monkeypatch.setattr(Naming, "coverage_applicable", False)
        suite = Both()
        assert swept(suite).record.suite("node").command == "test"
        assert suite.calls[-1] == "node-full"


class TestARemovalRunIsItsOwners:
    def test_a_selector_runs_through_the_ecosystem_that_claims_it(self, proj):  # noqa: F811
        m = manifest(proj, project__ecosystems=["python", "node"], commands__node=NODE)
        suite = Both(alone_green=["web/a.test.ts"])
        domain = SweepDomain(m, JsonStore(m.state_root), runner=suite, today=TODAY)
        assert domain._removal_alone("web/a.test.ts") is True
        assert suite.calls == ["node-one web/a.test.ts"]

    def test_one_no_ecosystem_can_be_told_for_is_not_run(self, proj, monkeypatch):  # noqa: F811
        m = manifest(proj, project__ecosystems=["python", "node"], commands__node=NODE)
        monkeypatch.setattr(NodeAdapter, "owns_selector", lambda self, selector: True)
        domain = SweepDomain(m, JsonStore(m.state_root), runner=SimpleNamespace(), today=TODAY)
        assert domain._removal_alone("tests/test_a.py") is None
