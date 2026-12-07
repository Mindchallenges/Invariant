"""Ruff's findings, read from what ``ruff check`` printed (ADR-041 D5).

``PythonAdapter.lint_findings`` asks :func:`ruff_findings`. Ruff 0.16 prints
its ``full`` format by default: a header, ``<code> [*] <message>``, an arrow
line, ``--> <path>:<line>:<col>``, then the source in a numbered gutter,
``help:`` lines and diff separators. ``--output-format=concise`` prints one
line per finding, ``<path>:<line>:<col>: <code> [*] <message>``. Both end
with a summary. Every non-blank line of the standard output must be one of
these, or the reading is ``None`` and the run's exit status decides
(:need:`DEC_ADR_041_I2`): a line the reader does not know never hides a
finding. A syntax error, whose header names no rule code, is such a line.
"""

from __future__ import annotations

import re
from pathlib import Path

from .base import LintFinding, placed_findings

#: A rule code: letters, then digits (``F401``, ``FURB167``, ``PLR0913``).
_CODE = r"[A-Z]+[0-9]+"

#: The ``[*]`` ruff prints before a message it can fix.
_FIXABLE = r"(?:\[\*\] )?"

_CONCISE = re.compile(
    rf"^(?P<path>.+?):(?P<line>\d+):(?P<col>\d+): (?P<code>{_CODE}) {_FIXABLE}(?P<message>.*)$"
)
_HEADER = re.compile(rf"^(?P<code>{_CODE}) {_FIXABLE}(?P<message>.*)$")
_ARROW = re.compile(r"^\s*--> (?P<path>.+?):(?P<line>\d+):(?P<col>\d+)$")

#: The summary lines ruff closes a run with.
_SUMMARY = re.compile(
    r"^(?:Found \d+ errors?\b.*|All checks passed!|\[\*\] \d+ fixable\b.*"
    r"|No fixes available\b.*)$"
)

#: A full-format sub-diagnostic (``help: Organize imports``).
_SUB = re.compile(r"^(?:help|note|info): ")

#: A full-format source line: its gutter leads with a space or a line number.
_GUTTER = re.compile(r"^[\s\d]")

#: A full-format separator between two hunks of a suggested fix.
_SEPARATOR = re.compile(r"^-+$")


def ruff_findings(stdout: str, root: Path) -> list[LintFinding] | None:
    """Every finding ``ruff check`` printed on ``stdout``, placed against
    ``root``, or ``None`` where a line cannot be accounted for."""
    lines = [line.rstrip() for line in stdout.splitlines() if line.strip()]
    full = any(_ARROW.match(line) for line in lines)
    rows = _full(lines) if full else _concise(lines)
    return None if rows is None else placed_findings(rows, root)


def _concise(lines: list[str]) -> list[tuple[str, int, str, str]] | None:
    rows = []
    for line in lines:
        found = _CONCISE.match(line)
        if found:
            rows.append(_row(found, found))
        elif not _SUMMARY.match(line):
            return None
    return rows


def _full(lines: list[str]) -> list[tuple[str, int, str, str]] | None:
    rows = []
    header = None
    for line in lines:
        arrow = _ARROW.match(line)
        if arrow:
            if header is None:
                return None
            rows.append(_row(arrow, header))
            header = None
        elif header is not None:
            return None
        elif _HEADER.match(line):
            header = _HEADER.match(line)
        elif not any(known.match(line) for known in (_SUMMARY, _SUB, _GUTTER, _SEPARATOR)):
            return None
    return None if header is not None else rows


def _row(where: re.Match[str], what: re.Match[str]) -> tuple[str, int, str, str]:
    return (where["path"], int(where["line"]), what["code"], what["message"])
