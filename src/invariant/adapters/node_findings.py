"""What the type checker, ESLint and Next.js found, read from what they
printed (ADR-041 D5, ADR-045 D15).

``NodeAdapter.lint_findings`` asks :func:`lint_findings`. A node project's lint
is a script that runs one tool after the other, so the standard output is read
as a sequence of reports, each by its own reader:

- ``tsc``: ``<path>(<line>,<col>): error TS<n>: <message>``, a longer message
  going on in indented lines;
- ``tsc --pretty``: ``<path>:<line>:<col> - error TS<n>: <message>``, the source
  below it, and ``Found <n> errors`` at the end;
- ESLint's default report (``stylish``): a file, its findings below it, and
  ``✖ <n> problems`` at the end;
- Next.js, whose build stops at the first type error: ``./<path>:<line>:<col>``,
  then ``Type error: <message>``. It prints it on the standard error.

Where a report closes with a count, the findings read must come to it. Any
other line makes the reading ``None``, so the run's exit status decides
(:need:`DEC_ADR_045_I2`): what cannot be read is unread, never clean. Pure
functions from a tool's text to values, so no pattern is named.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from pathlib import Path

from .base import LintFinding, placed_findings

#: A finding as printed: path, line, code, message (:func:`placed_findings`).
Row = tuple[str, int, str, str]

#: What one report's reader answers: its findings and the index of the first
#: line after it, or ``None`` where it met a line it does not know.
Report = tuple[list[Row], int] | None

#: The code of a finding whose tool names no rule: ESLint's for a file it
#: cannot parse, and Next.js's, which leaves the checker's own code out.
_NO_RULE = "eslint"
_NEXT_CODE = "type-error"

_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

#: Lines that report nothing: npm's banner and Next.js's progress.
_CHATTER = re.compile(
    r"^(?:> \S.*|\s*(?:[▲✓] .*|Failed to (?:type check|compile)\.|Running TypeScript\b.*"
    r"|Creating an optimized production build\b.*|Next\.js build worker exited\b.*))$"
)

_PLAIN = re.compile(
    r"^(?P<path>\S.*?)\((?P<line>\d+),\d+\): (?:error|warning) (?P<code>TS\d+): (?P<message>.*)$"
)
_INDENTED = re.compile(r"^\s")
_PRETTY = re.compile(
    r"^(?P<path>\S.*?):(?P<line>\d+):\d+ - (?:error|warning) (?P<code>TS\d+): (?P<message>.*)$"
)
_PRETTY_CLOSING = re.compile(r"^Found (?P<count>\d+) errors?\b")
#: The source below a pretty finding: numbered, or indented under its number.
_PRETTY_SOURCE = re.compile(r"^(?:\s|\d+(?:\s|$))")
#: The table a pretty report of several files ends with.
_PRETTY_TABLE = re.compile(r"^(?:Errors\s+Files|\s*\d+\s+\S.*:\d+)$")

#: ESLint always names a file by its whole path.
_ESLINT_FILE = re.compile(r"^(?:/|[A-Za-z]:[\\/]).+$")
_RULE = r"(?P<code>@?[\w-]+(?:/[\w-]+)*)"
_ESLINT_ROW = re.compile(
    rf"^\s+(?P<line>\d+):\d+\s+(?:error|warning)\s+(?P<message>\S.*?)(?:\s\s+{_RULE})?$"
)
#: The end of a message of several lines, where its rule stands. Only a
#: plug-in's rule, ``<plugin>/<rule>``, is told from the message's own words.
_ESLINT_LATE_RULE = re.compile(r"\s\s(?P<code>@?[\w-]+(?:/[\w-]+)+)$")
_ESLINT_CLOSING = re.compile(r"^✖ (?P<count>\d+) problems? \(")
_ESLINT_FIXABLE = re.compile(r"^\s+\d+ errors? and \d+ warnings? potentially fixable\b")
#: ESLint's words when it broke off, on the standard error.
_ESLINT_BROKE = re.compile(r"(?m)^Oops! Something went wrong!")

_NEXT_PLACE = re.compile(r"^(?P<path>\.{1,2}/.+?):(?P<line>\d+):\d+$")
_NEXT_MESSAGE = re.compile(r"^Type (?:error|warning): (?P<message>.*)$")
#: What follows it: the message going on, indented, and the source in a frame.
_NEXT_SOURCE = re.compile(r"^(?:\s|> *\d+ \|)")


def lint_findings(stdout: str, stderr: str, root: Path) -> list[LintFinding] | None:
    """Every finding a lint run printed, placed against ``root``, or ``None``
    where a line of the standard output cannot be accounted for.

    The standard error is npm's and Node's chatter and is not accounted for.
    Two things on it are read: a type error of Next.js, and ESLint saying it
    broke off, which leaves the run unread: beside another tool's findings its
    silence would pass for a clean report.
    """
    errors = _ANSI.sub("", stderr)
    if _ESLINT_BROKE.search(errors):
        return None
    rows = _reports(_lines(stdout))
    late = _next_errors(_lines(errors))
    if rows is None or late is None:
        return None
    return placed_findings([*rows, *late], root)


def _lines(text: str) -> list[str]:
    return [line.rstrip() for line in _ANSI.sub("", text).splitlines()]


def _reports(lines: Sequence[str]) -> list[Row] | None:
    """The findings of every report in ``lines``, one report after the other."""
    rows: list[Row] = []
    at = 0
    while at < len(lines):
        line = lines[at]
        if not line or _CHATTER.match(line):
            at += 1
            continue
        reader = next((read for opens, read in _READERS if opens.match(line)), None)
        report = reader(lines, at) if reader else None
        if report is None:
            return None
        found, at = report
        rows += found
    return rows


def _plain(lines: Sequence[str], at: int) -> Report:
    """One finding of ``tsc`` and the indented lines its message goes on in."""
    found = _PLAIN.match(lines[at])
    return ([_row(found)], _past(lines, at + 1, _INDENTED)) if found else None


def _pretty(lines: Sequence[str], at: int) -> Report:
    """A report of ``tsc --pretty``, up to its count and the table under it."""
    rows: list[Row] = []
    for index in range(at, len(lines)):
        line = lines[index]
        found, closing = _PRETTY.match(line), _PRETTY_CLOSING.match(line)
        if found:
            rows.append(_row(found))
        elif closing:
            if int(closing["count"]) != len(rows):
                return None
            return rows, _past(lines, index + 1, _PRETTY_TABLE, blanks=True)
        elif line and not _PRETTY_SOURCE.match(line):
            return None
    return None


def _eslint(lines: Sequence[str], at: int) -> Report:
    """ESLint's report, up to its count.

    A file is one only where a finding stands right below it. A rule may write
    a message of several lines, code and paths among them, so any other line
    belongs to the message before it; the count says whether that was right
    for all of them.
    """
    rows: list[Row] = []
    path = ""
    for index in range(at, len(lines)):
        line = lines[index]
        found, closing = _ESLINT_ROW.match(line), _ESLINT_CLOSING.match(line)
        if closing:
            if not rows or int(closing["count"]) != len(rows):
                return None
            return rows, _past(lines, index + 1, _ESLINT_FIXABLE)
        if found:
            # A finding about the whole file stands on line 0.
            rows.append((path, max(int(found["line"]), 1), found["code"] or _NO_RULE,
                         found["message"]))
        elif _ESLINT_FILE.match(line) and _ESLINT_ROW.match(_at(lines, index + 1)):
            path = line
        elif rows and rows[-1][2] == _NO_RULE and (late := _ESLINT_LATE_RULE.search(line)):
            rows[-1] = (*rows[-1][:2], late["code"], rows[-1][3])
    return None


def _next(lines: Sequence[str], at: int) -> Report:
    """Next.js's one type error: its place, its message, the source below."""
    place, message = _NEXT_PLACE.match(lines[at]), _NEXT_MESSAGE.match(_at(lines, at + 1))
    if place is None or message is None:
        return None
    row = (place["path"], int(place["line"]), _NEXT_CODE, message["message"])
    return [row], _past(lines, at + 2, _NEXT_SOURCE, blanks=True)


def _next_errors(lines: Sequence[str]) -> list[Row] | None:
    """The type errors of Next.js among lines nobody accounts for, ``None``
    where one names no place: a page's own export is judged without a line."""
    rows: list[Row] = []
    for at, line in enumerate(lines):
        if not _NEXT_MESSAGE.match(line):
            continue
        report = _next(lines, at - 1) if at else None
        if report is None:
            return None
        rows += report[0]
    return rows


#: Which reader a report's first line calls for.
_READERS: tuple[tuple[re.Pattern[str], Callable[[Sequence[str], int], Report]], ...] = (
    (_PLAIN, _plain), (_PRETTY, _pretty), (_NEXT_PLACE, _next), (_ESLINT_FILE, _eslint),
)


def _at(lines: Sequence[str], at: int) -> str:
    """The line at ``at``, empty past the last one."""
    return lines[at] if at < len(lines) else ""


def _past(
    lines: Sequence[str], at: int, known: re.Pattern[str], *, blanks: bool = False
) -> int:
    """The index of the first line from ``at`` on that is not ``known``."""
    while at < len(lines) and (known.match(lines[at]) or (blanks and not lines[at])):
        at += 1
    return at


def _row(found: re.Match[str]) -> Row:
    return found["path"], int(found["line"]), found["code"], found["message"]
