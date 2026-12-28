"""What a command is on a sheet, whoever words it (ADR-045 I27).

Before a command runs, a page asks: a title, a sentence and a button in its own words, and
beside them what is the same on every page. That is here: which step a command is
(:func:`step_key`), the line as it can be pasted (:func:`copy_line`), where it runs, and what
goes by its name, put together by :func:`command`. Once it has ended, :func:`reason` and
:func:`outcome` are what it said of itself, for whoever has a sentence for that.

No word of a page is here: those are ``oracle/stepwords``' and ``oracle/deedwords``', and
``oracle/panel``'s for as long as that page is there. Nothing here runs, confirms or records.

:class:`Command` is a value object (``patterns.rst#domain.value-object``); the rest are
functions over tables and name no pattern.
"""

from __future__ import annotations

import os
import re
import shlex
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Literal

from .recommend import CLI, TERMINAL

#: Where a command runs: in the task's own folder, in the project's main copy, or elsewhere.
Where = Literal["worktree", "main", "other"]

#: ``invariant <words>``: the command's leading words, and what the step goes by.
COMMANDS = (
    (("pipeline", "test"), "tests"),
    (("pipeline", "gates"), "gates"),
    (("context",), "context"),
    (("session", "review"), "review"),
    (("session", "merge"), "merge"),
    (("session", "teardown"), "teardown"),
    (("session", "reap", "--dry-run"), "reap"),
    (("session", "adopt"), "adopt"),
    (("doctor",), "doctor"),
    (("oracle", "close-host"), "close"),
    (("guidelines", "verdicts", "overturn"), "overturn"),
    (("oracle", "attach"), "attach"),
)
#: The steps that take something away, and of these the one that ends a program and no files.
DESTRUCTIVE = frozenset({"teardown", "close"})
ENDS = frozenset({"close"})

#: What a line says that is not the command as it runs, and a variable whose value is hidden.
MASKED_COPY = "# Not runnable as shown, {names} masked: "
MASKED_ENV = "  (masked; the session's recorded value is used when it runs)"

#: invariant's own messages that have a sentence here, matched on what stands after
#: ``invariant: ``. Each is one ``core/manifest`` raises; any other is quoted, never guessed at.
_OWN_CAUSES = (
    (re.compile(r"discovery for (['\"])(?P<key>.+?)\1 produced nothing\b"),
     ("invariant could not get a value for {key}: its discovery found none, or could "
      "not choose between several.")),
    (re.compile(r"discovery for (['\"])(?P<key>.+?)\1 timed out\b"),
     "invariant ran out of time finding a value for {key}."),
)


@dataclass(frozen=True)
class Command:
    """A command as a sheet shows it: the line to copy, where it runs and in which folder,
    each variable it is given, the line a terminal is opened with, and by name what it ends
    or takes away, if it is one that does."""

    line: str
    where: Where
    cwd: str | None
    env: tuple[str, ...]
    launch: str | None
    names: tuple[str, ...]
    ends: bool
    destructive: bool


def step_key(argv: Iterable[str]) -> str | None:
    """What an ``invariant`` command goes by; ``None`` for one that is no step."""
    argv = tuple(argv)
    if not argv or argv[0] != CLI:
        return None
    rest = argv[1:]
    if rest[:2] == ("session", "resume"):
        return "resume_force" if "--force" in rest else "resume"
    return next((key for words, key in COMMANDS if rest[: len(words)] == words), None)


def copy_line(argv: Iterable[str], env: Mapping[str, str] | None,
              masked: Iterable[str] = ()) -> str:
    """The command as one shell line, its pinned variables leading (ADR-009 D5).

    A line with a masked variable is not the command that runs, so it is a
    shell comment that says so: pasted, it runs nothing (BUG_093).
    """
    pinned = [f"{name}={shlex.quote(value)}" for name, value in sorted((env or {}).items())]
    line = " ".join([*pinned, shlex.join(list(argv))])
    hidden = sorted(set(masked) & set(env or {}))
    return MASKED_COPY.format(names=", ".join(hidden)) + line if hidden else line


def where(row: Mapping[str, Any], cwd: str | None) -> Where:
    """Where on the Mac ``cwd`` is, as seen from a task's ``row``."""
    if cwd and cwd == row.get("worktree"):
        return "worktree"
    return "main" if cwd and cwd in (row.get("root"), row.get("origin")) else "other"


def command(row: Mapping[str, Any], argv: Iterable[str], kind: str, cwd: str | None,
            env: Mapping[str, str] | None, launch: str | None,
            masked: Iterable[str] = ()) -> Command:
    """What ``argv`` is on the sheet of ``row``. Of a ``kind`` that opens no terminal there is
    no ``launch``; a ``masked`` variable is said to be so."""
    argv, masked = tuple(argv), frozenset(masked)
    step = step_key(argv)
    names = _window(row) if step in ENDS else _files(row) if step in DESTRUCTIVE else ()
    return Command(
        copy_line(argv, env, masked), where(row, cwd), cwd,
        tuple(f"{name}={value}{MASKED_ENV if name in masked else ''}"
              for name, value in sorted((env or {}).items())),
        launch if kind == TERMINAL else None, tuple(names), step in ENDS, step in DESTRUCTIVE)


def _files(row: Mapping[str, Any]) -> Iterator[str]:
    if row.get("worktree"):
        yield f"Folder {os.path.basename(str(row['worktree']).rstrip('/'))}"
    if row.get("branch"):
        yield f"Branch {row['branch']}"


def _window(row: Mapping[str, Any]) -> Iterator[str]:
    """The row's current window with its program, or its first."""
    for host in sorted(row.get("hosts") or (), key=lambda host: not host.get("current"))[:1]:
        yield f"Window {host.get('host_session_id') or ''} · process {host.get('pid')}"


def failed(status: int | None) -> str:
    """How a command that failed ended."""
    return "Failed" if status is None else f"Failed, exit {status}"


def reason(status: int | None, own: str | None, last: str | None, printed: bool) -> str:
    """Why a command failed, in one line and from what it printed (ADR-009 D9).

    ``own`` is the message of the line invariant wrote (``invariant: …``), if
    any; ``last`` the output's last meaningful line; ``printed`` whether it
    printed anything at all. Those are ``webactions.evidence``'s. A cause is
    named only from ``own``; anything else is the exit and ``last``.
    """
    if own:
        for pattern, sentence in _OWN_CAUSES:
            found = pattern.match(own)
            if found:
                return sentence.format(key=found["key"])
        return f"invariant said: {own}"
    if last:
        return f"{failed(status)}. {last}"
    return f"{failed(status)}. " + ("See the full output." if printed else "It printed nothing.")


def outcome(argv: Iterable[str], ok: bool | None, last: str | None) -> str:
    """What a step that ended a program did, in the line it wrote last (ADR-009 D15);
    nothing of any other, and of one that failed :func:`reason` says why."""
    return last if ok and last and step_key(argv) in ENDS else ""
