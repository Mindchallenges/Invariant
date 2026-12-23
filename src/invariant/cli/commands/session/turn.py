"""``invariant session turn``'s handler (ADR-046 D16).

It reads the three ways to ask, runs the use case it is handed and answers the exit code:
0 when it is this session's turn, or when nothing was waited for, 1 when it is not its turn
yet. The composition root injects the use case, the function that prints, what goes to
stderr and what a wrong call is refused with (``patterns.rst#enterprise.dependency-injection``),
so this module imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def turn_command(
    args: Any,
    *,
    session: Any,
    landing: Any,
    emit: Callable[[Any, dict, str], int],
    say: Callable[[str], None],
    refuse: Callable[[str], Exception],
) -> int:
    """Take the turn to land, wait for it, give it back, or show who has it."""
    if args.wait is not None and (args.show or args.give_back):
        raise refuse("--wait takes the turn; --show and --give-back do not")
    if args.wait is not None and not 0 <= args.wait < float("inf"):
        raise refuse("--wait takes a number of minutes, 0 or more")
    if args.show:
        turn = landing.show(session.id if session is not None else "")
        return emit(args, turn.to_dict(), turn.words())
    if args.give_back:
        had = landing.show(session.id).place
        turn = landing.give_back(session)
        done = ("the turn to land is given back" if had == 0
                else "left the line to land" if had else "it had no turn to land to give back")
        return emit(args, turn.to_dict(), f"{done}; {turn.words()}")
    turn = landing.wait(session, args.wait or 0)
    if turn.held:
        return emit(args, turn.to_dict(),
                    "it is this session's turn to land, until session merge or "
                    "session turn --give-back")
    say(f"not your turn yet: this session {turn.own_words()}\n  {_what_next(turn)}")
    emit(args, turn.to_dict(), "")
    return 1


def _what_next(turn: Any) -> str:
    """Whether it has a place in the line, and when to run the command again."""
    if not turn.after:
        return "its place is kept. Run it again: invariant session turn --wait 9"
    first = "that task has" if len(turn.after) == 1 else "those tasks have"
    return (f"it has no place yet. Run it again once {first} landed: "
            f"invariant session turn --wait 9")
