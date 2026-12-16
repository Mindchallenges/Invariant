"""The per-change lint: its record, and the record's reading.

ADR-041 D5 (:need:`DEC_ADR_041_I2`). A declared ecosystem's lint is armed as
its build is (``core/builds.arming(manifest, "lint")``). The domain runs each
armed lint, asks the ecosystem's adapter for the findings it printed, and
appends :func:`lint_record`'s entry to the pipeline's ``lint_runs``;
``lint.clean`` reads them back through :func:`lint_answer`. One module owns
the shape, so the writer and the reader cannot disagree about it.

A finding is kept as a plain mapping, ``{path, line, code, message}``, so the
engine reads it without importing the adapter's ``LintFinding``. Nothing here
runs a command, reads a tool's output, reads git or touches the pipeline
record.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .builds import over_tree

#: The evidence key the lint runs are appended to.
LINT_RUNS = "lint_runs"

#: The command that records a lint; every missing answer names it.
LINT_FIX = "invariant pipeline lint"

#: The fields a recorded finding keeps, in order.
FINDING_KEYS = ("path", "line", "code", "message")


@dataclass(frozen=True)
class LintAnswer:
    """What the lint runs say about one ecosystem over the tree in hand.

    A value object (``patterns.rst#domain.value-object``): ``outcome`` is
    ``pass``, ``fail`` or ``missing``, ``note`` says why, ``blocking`` holds
    the findings in files the change touches, which fail, and ``reported``
    the rest, which are only named.
    """

    outcome: str
    note: str
    blocking: tuple[Mapping[str, Any], ...] = ()
    reported: tuple[Mapping[str, Any], ...] = ()


def lint_record(
    ecosystem: str,
    command: str,
    *,
    exit_code: int | None,
    findings: Iterable[Mapping[str, Any]] | None,
    note: str,
    tree: Mapping[str, Any] | None,
    hazards: Iterable[str] = (),
) -> dict[str, Any]:
    """One ``lint_runs`` entry (ADR-041 D5), with the ``hazards`` the
    adapter's reading of its resolved command found (D6,
    :need:`DEC_ADR_041_I6`).

    ``findings`` is what the adapter read, ``None`` where it could not. An
    empty list from a run that exited non-zero, or never started, is
    recorded as ``None``: a lint that failed and named nothing has not said
    where, and only the exit status can answer for it. The reader cannot see
    the exit status, so the rule is applied here, as the run is written.
    """
    rows = None if findings is None else [_row(finding) for finding in findings]
    if rows == [] and exit_code != 0:
        rows = None
    return {
        "ecosystem": ecosystem,
        "command": command,
        "exit_code": exit_code,
        "findings": rows,
        "tree": dict(tree) if tree else None,
        "note": note,
        "hazards": list(hazards),
    }


def lint_answer(
    runs: Iterable[Any],
    ecosystem: str,
    signature: tuple[str, str] | None,
    touched: Collection[str],
) -> LintAnswer:
    """The latest lint of ``ecosystem`` over the tree in hand decides.

    ``signature`` is the tree's ``(commit, digest)``, ``None`` when git could
    not say; ``touched`` the project-relative paths the change touches. With
    findings read, a finding in a touched file fails and every other one is
    reported; with none read, exit 0 passes and anything else fails. A run
    carrying a hazard fails, as a build does (D6). No run over this tree is
    ``missing``; a record older than ``hazards`` reads as carrying none.
    """
    mine = [
        run for run in runs
        if isinstance(run, Mapping) and run.get("ecosystem") == ecosystem
    ]
    if signature is None:
        return LintAnswer(
            "missing",
            f"git cannot say which tree is in hand, so no lint of {ecosystem} can be "
            f"matched to it",
        )
    over = [run for run in mine if over_tree(run, signature)]
    if not over:
        if mine:
            return LintAnswer(
                "missing",
                f"{len(mine)} lint run(s) of {ecosystem} are recorded, none over the tree "
                f"in hand: an edit or a commit came after them",
            )
        return LintAnswer("missing", f"no lint of {ecosystem} is recorded")
    run = over[-1]
    hazards = [str(hazard) for hazard in run.get("hazards") or ()]
    if hazards:
        return LintAnswer(
            "fail",
            f"{ecosystem}'s lint carried hazard(s) {', '.join(hazards)}, so what it "
            f"found cannot be trusted",
        )
    findings = run.get("findings")
    if not isinstance(findings, list):
        return _by_exit(ecosystem, run)
    read = [finding for finding in findings if isinstance(finding, Mapping)]
    blocking = tuple(finding for finding in read if finding.get("path") in touched)
    reported = tuple(finding for finding in read if finding.get("path") not in touched)
    elsewhere = (
        f"; {len(reported)} finding(s) in files the change does not touch are reported, "
        f"not failed" if reported else ""
    )
    if blocking:
        return LintAnswer(
            "fail",
            f"{ecosystem}'s lint found {len(blocking)} finding(s) in files the change "
            f"touches: {', '.join(finding_text(finding) for finding in blocking)}"
            f"{elsewhere}",
            blocking,
            reported,
        )
    return LintAnswer(
        "pass",
        f"{ecosystem}'s lint found nothing in a file the change touches{elsewhere}",
        (),
        reported,
    )


def finding_text(finding: Mapping[str, Any]) -> str:
    """A finding as a verdict names it: ``<path>:<line> <code>``."""
    return f"{finding.get('path')}:{finding.get('line')} {finding.get('code')}"


def _by_exit(ecosystem: str, run: Mapping[str, Any]) -> LintAnswer:
    """A run whose findings could not be read: its exit status decides."""
    exit_code = run.get("exit_code")
    if exit_code == 0:
        return LintAnswer(
            "pass",
            f"{ecosystem}'s lint exited 0; its findings could not be read by path and "
            f"line, so the exit status decides",
        )
    shown = "could not start" if exit_code is None else f"exit {exit_code}"
    note = str(run.get("note") or "")
    return LintAnswer(
        "fail",
        f"{ecosystem}'s lint failed ({shown}); its findings could not be read by path "
        f"and line, so the exit status decides" + (f": {note}" if note else ""),
    )


def _row(finding: Mapping[str, Any]) -> dict[str, Any]:
    return {key: finding.get(key) for key in FINDING_KEYS}
