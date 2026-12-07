"""The Dart analyzer's findings, read from what it printed (ADR-041 D5).

``DartAdapter.lint_findings``, which ``FlutterAdapter`` inherits, asks
:func:`analyzer_findings`. ``dart analyze`` prints ``<severity> -
<path>:<line>:<col> - <message> - <code>`` and ``flutter analyze`` prints
``<severity> • <message> • <path>:<line>:<col> • <code>``, the severity
right-aligned. Both are read whichever ecosystem ran them: the format is the
tool's, and a Flutter project may lint with ``dart analyze``
(:need:`DEC_ADR_041_I2`). Besides findings, the standard output holds the
``Analyzing <name>...`` line and the counts; any other non-blank line makes
the reading ``None``, so the run's exit status decides. ``--format=machine``
is not read.
"""

from __future__ import annotations

import re
from pathlib import Path

from .base import LintFinding, placed_findings

_SEVERITY = r"\s*(?:error|warning|info|lint|hint)"
_WHERE = r"(?P<path>.+?):(?P<line>\d+):(?P<col>\d+)"
_CODE = r"(?P<code>[a-z][a-z0-9_]*)"

_DART = re.compile(rf"^{_SEVERITY} - {_WHERE} - (?P<message>.+) - {_CODE}$")
_FLUTTER = re.compile(
    rf"^{_SEVERITY} • (?P<message>.+) • (?P<path>[^•]+?):(?P<line>\d+)"
    rf":(?P<col>\d+) • {_CODE}$"
)
_CHATTER = re.compile(r"^(?:Analyzing .+\.\.\.|No issues found!.*|\d+ issues? found\..*)$")
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def analyzer_findings(stdout: str, root: Path) -> list[LintFinding] | None:
    """Every finding ``dart analyze`` or ``flutter analyze`` printed on
    ``stdout``, placed against ``root``, or ``None`` where a line cannot be
    accounted for."""
    rows = []
    for raw in _ANSI.sub("", stdout).splitlines():
        line = raw.rstrip()
        if not line.strip() or _CHATTER.match(line):
            continue
        found = _DART.match(line) or _FLUTTER.match(line)
        if found is None:
            return None
        rows.append((found["path"], int(found["line"]), found["code"], found["message"]))
    return placed_findings(rows, root)
