"""``invariant pipeline build``'s handler (ADR-041 D1, D11).

It asks the runner it is handed for the builds, says why nothing ran where
nothing is armed, prints one line per recorded run and answers the exit
status: 1 when a build it recorded is red, else 0. The composition root
injects the runner (the pipeline domain's ``run_builds``), the reason and the
output function (``patterns.rst#enterprise.dependency-injection``), so this
module imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

#: The exit status of a run that recorded a red build.
EXIT_RED = 1


def build_command(
    args: Any,
    *,
    run: Callable[[str | None], Sequence[Mapping[str, Any]]],
    unarmed: Callable[[], str],
    emit: Callable[[Any, Any, str], int],
) -> int:
    """Run the armed builds ``args.ecosystem`` names (every one when ``None``)
    and print what was recorded."""
    records = list(run(getattr(args, "ecosystem", None)))
    if not records:
        emit(args, {"builds": [], "armed": False}, unarmed())
        return 0
    emit(args, {"builds": records, "armed": True}, build_lines(records))
    return 0 if all(record.get("passed") for record in records) else EXIT_RED


def build_lines(records: Sequence[Mapping[str, Any]]) -> str:
    """One line per recorded build, its note and hazards under it."""
    lines: list[str] = []
    for record in records:
        head = f"{record.get('ecosystem')}  {record.get('command')}"
        if record.get("timed_out"):
            lines.append(f"TIMED OUT  {head}")
        elif record.get("passed"):
            lines.append(f"passed  {head}")
        else:
            lines.append(f"FAILED  {head}  (exit {record.get('exit_code')})")
        if record.get("note"):
            lines.append(f"  note: {record['note']}")
        if record.get("hazards"):
            lines.append("  hazards: " + ", ".join(str(h) for h in record["hazards"]))
    return "\n".join(lines)
