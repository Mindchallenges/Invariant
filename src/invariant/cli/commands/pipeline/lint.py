"""``invariant pipeline lint``'s handler (ADR-041 D5, D11).

It asks the runner it is handed for the lint runs, says why nothing ran where
nothing is armed, prints one line per recorded run with what its findings were
read as, and answers the exit status: 1 when a lint it recorded exited
non-zero or could not start, as the tool did, else 0. ``lint.clean`` judges
the findings against the change at the landing. The composition root injects
the runner (the pipeline domain's ``run_lints``), the reason and the output
function (``patterns.rst#enterprise.dependency-injection``), so this module
imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

#: The exit status of a run that recorded a lint that did not exit 0.
EXIT_RED = 1


def lint_command(
    args: Any,
    *,
    run: Callable[[str | None], Sequence[Mapping[str, Any]]],
    unarmed: Callable[[], str],
    emit: Callable[[Any, Any, str], int],
) -> int:
    """Run the armed lints ``args.ecosystem`` names (every one when ``None``)
    and print what was recorded."""
    records = list(run(getattr(args, "ecosystem", None)))
    if not records:
        emit(args, {"lints": [], "armed": False}, unarmed())
        return 0
    emit(args, {"lints": records, "armed": True}, lint_lines(records))
    return 0 if all(record.get("exit_code") == 0 for record in records) else EXIT_RED


def lint_lines(records: Sequence[Mapping[str, Any]]) -> str:
    """One line per recorded lint, what its findings were read as and its
    note under it."""
    lines: list[str] = []
    for record in records:
        head = f"{record.get('ecosystem')}  {record.get('command')}"
        exit_code = record.get("exit_code")
        if exit_code == 0:
            lines.append(f"passed  {head}")
        elif exit_code is None:
            lines.append(f"FAILED  {head}  (could not start)")
        else:
            lines.append(f"FAILED  {head}  (exit {exit_code})")
        findings = record.get("findings")
        if not isinstance(findings, list):
            lines.append(
                "  findings: not read by path and line; lint.clean reads the exit status"
            )
        elif findings:
            lines.append(
                f"  findings: {len(findings)} read; lint.clean fails on those in files "
                f"the change touches"
            )
        if record.get("note"):
            lines.append(f"  note: {record['note']}")
    return "\n".join(lines)
