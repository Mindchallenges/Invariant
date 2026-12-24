"""``invariant session parts``'s handler (ADR-046 D22).

It reads the parts, ``--unknown`` and ``--why`` together, runs the use case it is handed, tells
the agent what comes next and answers the exit code: 0 to go on, 1 when the task was put back or
has to ask again. The composition root injects the use case, the output function and what a
wrong call is refused with (``patterns.rst#enterprise.dependency-injection``), so this module
imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

#: How long the command waits for the looks above when nobody says how long: below the limit
#: agents' shells have, as every wait of a session is.
WAIT_MINUTES = 9.0


def parts_command(
    args: Any,
    *,
    session: Any,
    looks: Any,
    emit: Callable[[Any, dict, str], int],
    refuse: Callable[[str], Exception],
) -> int:
    """Say which files this session's task changes, and what that comes to."""
    minutes = WAIT_MINUTES if args.wait is None else args.wait
    if not 0 <= minutes < float("inf"):
        raise refuse("--wait takes a number of minutes, 0 or more")
    if args.unknown != (args.why is not None):
        raise refuse('--unknown and --why "<one line>" go together: why nobody can say it')
    if bool(args.parts) == args.unknown:
        raise refuse("name the files and folders this task changes, or --unknown --why; one of "
                     "the two")
    said = looks.say(session, args.parts or None, args.why, minutes)
    answer = said.answer
    document = {
        "answer": answer.kind, "entry": said.entry,
        "parts": list(answer.parts) if answer.parts is not None else None,
        "taken": [t.to_dict() for t in answer.taken], "waits_for": list(answer.waits_for),
        "told": list(said.told),
    }
    code, lines = _SAID[answer.kind](answer)
    emit(args, document, "\n".join([*lines, *(f"  {line}" for line in said.told)]))
    return code


def _keep(answer: Any) -> tuple[int, list[str]]:
    lines = [f"keep: {', '.join(answer.parts or ())} is this task's. Go on and build"]
    if answer.taken:
        lines[0] = "keep: what is free is this task's. Go on, and ask for the rest:"
        lines += [f"  {t.words()}: invariant session patch ask {t.part} --why \"<one line>\""
                  for t in answer.taken]
    return 0, lines


def _put_back(answer: Any) -> tuple[int, list[str]]:
    when = ("when its files are free" if answer.parts is not None else
            "by itself, when no other task works")
    return 1, [
        f"put back: this task starts again at its place on the queue, {when}",
        *(f"  {t.words()}" for t in answer.taken),
        "  This session is ended. Stop here: make no worktree and change nothing"]


def _by_itself(_answer: Any) -> tuple[int, list[str]]:
    return 0, [("by itself: go on; nothing new starts beside this task. As soon as you know its "
               "files, say them: invariant session parts <file or folder>...")]


def _not_yet(answer: Any) -> tuple[int, list[str]]:
    return 1, [(f"not yet: {' and '.join(answer.waits_for)} stands above on the queue and still "
               f"looks. Nothing was written; run the same command again")]


_SAID: dict[str, Callable[[Any], tuple[int, list[str]]]] = {
    "keep": _keep, "put back": _put_back, "by itself": _by_itself, "not yet": _not_yet,
}
