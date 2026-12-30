"""What the verbs of ``invariant queue`` share: what they are handed, how one says what
it did, and the guard of an edit that was asked about.

What they need is handed in as :class:`Ports`
(``patterns.rst#enterprise.dependency-injection``), so no module here imports host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

#: The help of the guard, for the composition root's ``queue done`` too.
GUARD = ("refuse, writing nothing, unless the queue is still the one this digest names (the "
         "phone's confirmed edit)")


@dataclass(frozen=True)
class Ports:
    """What the composition root hands the verbs."""

    #: The queue's use case (``domains/queue.QueueDomain``): of the project
    #: ``args.project`` names where a verb takes one, else of the one it is run in.
    queue: Any
    #: Who adds an entry: the session the call resolves, else ``user``.
    adder: Callable[[], str]
    #: Prints a payload or its text, as every command does.
    emit: Callable[[Any, Any, str], int]
    #: After an edit: says what it could not render or commit, and gives the
    #: queue as every queue command's payload carries it.
    after: Callable[[], Mapping[str, Any]]
    #: The queue as every queue command prints it.
    lines: Callable[[], Sequence[str]]
    #: Prints a signature that was refused or never came; the exit status.
    unsigned: Callable[[Exception], int]
    #: The errors ``unsigned`` words; any other is raised on.
    refused: tuple[type[Exception], ...] = ()
    #: Refuses what the arguments say together.
    usage: Callable[[str], Exception] = ValueError


@dataclass(frozen=True)
class Verb:
    """One verb: its help, its arguments and what it does."""

    help: str
    arguments: Callable[[Any], None]
    run: Callable[[Any, Ports], int]


def said(args: Any, ports: Ports, payload: Mapping[str, Any], lines: Sequence[str]) -> int:
    document = {**payload, **ports.after()}
    return ports.emit(args, document, "\n".join([*lines, *ports.lines()]))


def guard(parser: Any) -> None:
    parser.add_argument("--if-unchanged", default=None, metavar="DIGEST", help=GUARD)
