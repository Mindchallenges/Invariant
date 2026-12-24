"""Node / TypeScript adapter."""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any, ClassVar

from .base import Adapter, Hazard, LintFinding, Reference, TestResult
from .node_coverage import summary_coverage
from .node_findings import lint_findings
from .node_imports import node_references
from .node_inert import holds_types_alone
from .node_styles import STYLE_SUFFIX, style_references

#: Vitest's flags for a coverage run the engine can read, whatever the
#: project's own configuration says. ``--run`` keeps it from watching.
_VITEST_COVERAGE = (
    "npm test -- --run --coverage.enabled=true --coverage.reporter=json-summary"
    " --coverage.reportOnFailure=true --coverage.reportsDirectory={result_bundle}"
)


class NodeAdapter(Adapter):
    """A package with a ``package.json``: its own scripts, run through npm.

    ``coverage`` and ``coverage_one`` pass **Vitest's** flags, dotted under
    ``--coverage``; it needs its coverage package installed. **Jest** refuses
    a flag it does not know, so a Jest project sets both commands itself, with
    Jest's flags for the same thing::

        npm test -- --coverage --coverageReporters=json-summary
            --coverageDirectory={result_bundle}

    and the selector after them in ``coverage_one``. Whatever a project puts
    there owes two things: the ``json-summary`` report, and its place, this
    run's ``{result_bundle}``, where ``coverage_report`` prints it from. A
    fixed ``coverage/`` folder outlives a run that failed before writing, and
    would publish the previous run's figures as this one's. A command that
    prints the summary itself sets ``coverage_report`` to null.

    Every command runs from the project's root, and a selector or a printed
    path is a path from there. An app in a folder of its own is run with its
    folder named (Vitest's ``--root``, the type checker's ``-p``), not from
    inside it.
    """

    id = "node"

    manifest_defaults: ClassVar[dict[str, Any]] = {
        "commands": {
            "build": "npm run build",
            "test": "npm test",
            "test_one": "npm test -- {selector}",
            "lint": "npm run lint",
            "coverage": _VITEST_COVERAGE,
            "coverage_one": f"{_VITEST_COVERAGE} {{selector}}",
            "coverage_report": "cat {result_bundle}/coverage-summary.json",
        },
        "docs": {"format": "markdown", "diagrams": "mermaid"},
    }

    def detect(self, root: Path) -> bool:
        return (root / "package.json").is_file()

    def join_selectors(self, selectors: Sequence[str]) -> str | None:
        """Vitest and Jest both take test files one after the other."""
        return " ".join(selectors)

    def test_scope_of(self, extra_tokens: Sequence[str]) -> str | None:
        """The whole suite with nothing added, or measured as it runs.

        Everything after the script is passed to whichever runner the
        project's ``test`` script names, and what an argument narrows is that
        runner's business, so nothing is claimed for one (ADR-010 D5). The one
        exception is ``--coverage`` alone, which Vitest and Jest both take as
        a switch: it measures a run and leaves none of it out.
        """
        return "full" if list(extra_tokens) in ([], ["--", "--coverage"]) else None

    #: The ones the type checker takes types out of; the rest are JavaScript.
    #: An ``m`` or a ``c`` says which kind of module Node runs a file as.
    typescript_suffixes: ClassVar[frozenset[str]] = frozenset({".ts", ".tsx", ".mts", ".cts"})

    source_suffixes: ClassVar[frozenset[str]] = typescript_suffixes | {
        ".js", ".jsx", ".mjs", ".cjs",
    }

    #: The package, its lock file, the type checker's settings, and what a
    #: bundler, a linter or a test runner is configured in.
    setup_files: ClassVar[tuple[str, ...]] = (
        "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
        "tsconfig*.json", "*.config.*",
    )

    #: The import graph (ADR-032 D3, DEC_ADR_032_I5). No mask yet (IDEA_038).
    guideline_engines: ClassVar[frozenset[str]] = frozenset({"imports"})

    #: The JSON Node's tools load code or settings through (an import map, an
    #: ``extends``, a preset or a setup file), so it is not data (BUG_188,
    #: DEC_ADR_012_B188).
    importing_files: ClassVar[frozenset[str]] = frozenset({
        "package.json", "tsconfig*.json", "jsconfig*.json", "*.config.json", ".*rc.json",
    })

    def references(self, path: Path, relative: Path, root: Path) -> list[Reference] | None:
        """The project files a TypeScript or JavaScript file imports, or a
        style sheet brings in (``adapters/node_styles``, DEC_ADR_045_I4B).

        Every static ``import``, ``export ... from``, ``require`` and
        ``import()`` of a string literal, resolved through relative paths and
        the nearest ``tsconfig.json``'s ``paths`` and ``baseUrl``
        (``adapters/node_imports``). A specifier only ``node_modules`` or
        Node itself answers is outside the project; one that cannot be
        resolved, a file the lexer cannot finish, and a file of another
        language answer ``None``.
        """
        if Path(relative).suffix == STYLE_SUFFIX:
            return style_references(Path(path), Path(relative), Path(root))
        if Path(relative).suffix not in self.source_suffixes:
            return None
        return node_references(Path(path), Path(relative), Path(root))

    def carries_executable_code(
        self, path: Path, relative: Path | None = None
    ) -> bool | None:
        """``False`` for a TypeScript file of types alone, which no runner
        gives a coverage row (``adapters/node_inert``, :need:`DEC_ADR_045_I2`).

        Anything else, and any file the reader cannot finish, is ``None``.
        The answer is read from the contents only, so ``relative`` is unused.
        """
        if path.suffix not in self.typescript_suffixes:
            return None
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError, ValueError):
            return None
        return False if holds_types_alone(text, path.suffix) else None

    def test_globs(self) -> tuple[str, ...]:
        """:meth:`is_test_file`'s ``.test.`` and ``.spec.`` files for each source
        suffix, and a ``__tests__`` directory at the root or below it."""
        infixed = tuple(
            f"*.{infix}{suffix}"
            for suffix in sorted(self.source_suffixes) for infix in ("test", "spec")
        )
        return (*infixed, "__tests__", "*/__tests__")

    def is_test_file(self, path: Path) -> bool | None:
        """The conventions jest, vitest and node:test all key on.

        ``.test.`` / ``.spec.`` infixes and a ``__tests__`` directory. Anchored
        on the dot so ``latest.ts`` is not claimed as a test — see the base
        docstring on why that direction is the dangerous one.
        """
        if path.suffix not in self.source_suffixes:
            return None
        if "__tests__" in path.parts[:-1]:
            return True
        return path.stem.endswith((".test", ".spec"))

    def hazards(self) -> list[Hazard]:
        return [
            Hazard(
                id="npm.missing_script_exits_nonzero_for_the_wrong_reason",
                summary="a missing script fails the same way a test failure does",
                detail=(
                    "'npm test' with no test script defined fails, which reads as "
                    "a red suite rather than as an absent one."
                ),
                detect=r"Missing script:",
                can_overstate=False,  # nothing ran, so nothing was measured
            ),
            Hazard(
                id="jest.pattern_matched_no_tests",
                summary="a test-name pattern matching nothing can still exit zero",
                detail=(
                    "Depending on configuration a filter that matches no test "
                    "reports success. Check the executed count, not the exit code."
                ),
                detect=r"No tests found|Tests:\s+0 total",
                # A test that did not run covers no line: the figure is low.
                can_overstate=False,
            ),
            Hazard(
                id="vitest.no_test_files_found",
                summary="a filter matching no test file can still exit zero",
                detail=(
                    "With passWithNoTests, or --changed, Vitest reports success "
                    "for a run that found no file to run. Across several packages "
                    "one such run hides inside a green total."
                ),
                detect=r"No (?:test|affected test|changed) files found|No failed tests found",
                can_overstate=False,  # as Jest's: what did not run covers nothing
            ),
        ]

    def read_run(self, stdout: str, stderr: str, code: int, bundle=None) -> TestResult:
        """The console is the only record of a run's tests.

        The {result_bundle} folder holds the coverage report the run was told
        to write there. Handing it to the base reader would note "a result
        bundle was written but could not be read" on every coverage run.
        """
        return self.parse_test_output(stdout, stderr, code)

    def parse_test_output(self, stdout: str, stderr: str, code: int) -> TestResult:
        """The runner's closing ``Tests`` line, Vitest's or Jest's.

        One line closes each run, so the runs of several packages are added
        up. Vitest's ``Test Files`` and Jest's ``Test Suites`` count files and
        are never read as tests. ``total`` is the tests executed: a skipped or
        a todo test ran nothing, and a name filter that matches nothing skips
        every test and exits zero.
        """
        text = _ANSI.sub("", f"{stdout}\n{stderr}")
        live = [h for h in self.hazards() if h.matches(text)]
        runs = [_counts(found) for found in _TESTS_LINE.finditer(text)]
        total = failed = skipped = None
        note = ""
        if runs:
            skipped = sum(run["skipped"] + run["todo"] for run in runs)
            failed = sum(run["failed"] for run in runs)
            total = sum(run["all"] for run in runs) - skipped
        elif _NOTHING_FOUND.search(text):
            total = 0
        else:
            note = "no executed-test count found in the output"
        if total == 0:
            note = "no test was executed: a filter matched none, or every one is skipped"
        return TestResult(
            passed=code == 0,
            exit_code=code,
            total=total,
            failed=failed,
            failed_tests=failed,
            skipped=skipped,
            hazards=live,
            note=note,
        )

    def parse_coverage(self, raw: str) -> dict[str, float]:
        """Each file's percentage of lines, from the JSON summary Vitest and
        Jest both write (``adapters/node_coverage``)."""
        return summary_coverage(raw)

    def lint_findings(
        self, stdout: str, stderr: str, root: Path
    ) -> list[LintFinding] | None:
        """What ``tsc``, ESLint and Next.js's type check found, in whatever
        order the project's script runs them (``adapters/node_findings``)."""
        return lint_findings(stdout, stderr, root)


_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

#: A runner's words for a run that found nothing to run.
_NOTHING_FOUND = re.compile(
    r"(?m)^\s*No (?:tests|(?:test|affected test|changed) files|failed tests) found\b"
)

_COUNT = r"\d+ (?:failed|passed|expected fail|skipped|todo)"

#: The line that counts tests: Vitest's ``Tests  1 failed | 2 passed (3)``, or
#: ``Tests  no tests`` where no file loaded, and Jest's ``Tests: 1 failed,
#: 2 passed, 3 total``. Read whole, so no other line passes for it.
_TESTS_LINE = re.compile(
    rf"(?m)^[ \t]*Tests(?:[ \t]+(?:(?P<vitest>{_COUNT}(?: \| {_COUNT})*) \((?P<of>\d+)\)"
    rf"|no tests)|:[ \t]+(?P<jest>(?:{_COUNT}, )*)(?P<total>\d+) total)[ \t]*$"
)


def _counts(found: re.Match[str]) -> dict[str, int]:
    """One closing line's figures by name, ``all`` the figure it ends with."""
    named = dict.fromkeys(("failed", "skipped", "todo"), 0)
    for figure, name in re.findall(r"(\d+) (\w+)", found["vitest"] or found["jest"] or ""):
        if name in named:
            named[name] = int(figure)
    return {**named, "all": int(found["of"] or found["total"] or 0)}
