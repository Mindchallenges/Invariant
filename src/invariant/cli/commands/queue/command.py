"""``queue unwait``, ``queue retry``, ``queue remove`` (ADR-045 I7) and ``queue model``
(ADR-037 D24, ADR-045 I18B).

Each edits the queue through the use case it is handed, prints what changed
and the queue as it then stands. A refusal is the use case's own error, which
the composition root prints with its exit status; nothing was written then.

``--if-unchanged <digest>`` names the queue the edit was asked about, as the
oracle page's confirm saw it: an entry that moved, started or was edited since
refuses the edit. ``--if-queued-at`` guards one entry's place alone.

Each verb is an entry of :data:`VERBS`. What they need is handed in as
:class:`Ports` (``patterns.rst#enterprise.dependency-injection``), so this
module imports no host code.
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


def queue_command(args: Any, ports: Callable[[Any], Ports]) -> int:
    """Run the verb ``args.sub`` names."""
    return VERBS[args.sub].run(args, ports(args))


def _said(args: Any, ports: Ports, payload: Mapping[str, Any], lines: Sequence[str]) -> int:
    document = {**payload, **ports.after()}
    return ports.emit(args, document, "\n".join([*lines, *ports.lines()]))


def _unwait(args: Any, ports: Ports) -> int:
    entries = ports.queue.unwait(args.entries, on=args.on, unchanged=args.if_unchanged)
    return _said(args, ports, {"unwaited": [e.to_dict() for e in entries]}, [
        f"{e.id} waits on {', '.join(e.waits_on or ()) or 'nothing'}" for e in entries])


def _retry(args: Any, ports: Ports) -> int:
    try:
        entry = ports.queue.retry(args.entry, added_by=ports.adder(), by=args.by,
                                  unchanged=args.if_unchanged)
    except ports.refused as exc:
        return ports.unsigned(exc)
    return _said(args, ports, {"entry": entry.to_dict()},
                 [f"queued {entry.id}: {entry.ref}, a retry of {args.entry}"])


def _remove(args: Any, ports: Ports) -> int:
    """One entry, by its id or by the failed one it retries, or several at once."""
    if args.retry_of is not None and args.entries:
        raise ports.usage("name the entry, or what it retries with --retry-of; not both")
    if args.retry_of is None and not args.entries:
        raise ports.usage("name the entry to take off, or what it retries with --retry-of")
    if args.if_queued_at is not None and len(args.entries) != 1:
        raise ports.usage("--if-queued-at goes with the id of one entry")
    if args.retry_of is not None and args.if_unchanged is not None:
        raise ports.usage("--if-unchanged goes with the entries' ids, not --retry-of")
    if args.if_queued_at is not None and args.if_unchanged is not None:
        raise ports.usage("give --if-queued-at or --if-unchanged; not both")
    if args.retry_of is not None:
        gone = [ports.queue.remove_retry(args.retry_of)]
    elif args.if_queued_at is not None:
        gone = [ports.queue.remove(args.entries[0], expect_at=args.if_queued_at)]
    else:
        gone = ports.queue.remove_all(args.entries, unchanged=args.if_unchanged)
    told = [e.to_dict() for e in gone]
    return _said(args, ports, {"removed": told[0] if len(told) == 1 else told},
                 [f"removed {e.id}: {e.ref}" for e in gone])


def _model(args: Any, ports: Ports) -> int:
    """What a queued entry runs on. What is not named stays as it is, so it is not
    handed on."""
    change: dict[str, str | None] = {}
    for key, value, clear, flag in (("model", args.model, args.clear, "--clear"),
                                    ("effort", args.effort, args.clear_effort, "--clear-effort")):
        if value is not None and clear:
            raise ports.usage(f"name the {key} the entry runs on, or give {flag}; not both")
        if value is not None or clear:
            change[key] = value
    if not change:
        raise ports.usage("name the model or the effort the entry is to run on, or give --clear "
                          "or --clear-effort for the project's own")
    try:
        entry = ports.queue.set_model(args.entry, by=args.by, sign=args.sign,
                                      unchanged=args.if_unchanged, **change)
    except ports.refused as exc:
        return ports.unsigned(exc)
    ports.after()
    return ports.emit(args, {"entry": entry.to_dict(), "written": True}, entry.id + (
        runs_words(entry) or " runs on the default window model and effort"))


def runs_words(entry: Any) -> str:
    """`` (route R, model M, effort E, signed by NAME)``: what the entry names of them, and
    whose yes it is there with; nothing for one that runs as the project has it."""
    own = [f"{key} {value}" for key, value in (
        ("route", entry.methodology), ("model", entry.model), ("effort", entry.effort)) if value]
    for how, yes in (("signed", entry.signed), ("confirmed", entry.confirmed)):
        if own and isinstance(yes, Mapping):
            own.append(f"{how} by {yes.get('by')}")
    return f" ({', '.join(own)})" if own else ""


# -- the parser ------------------------------------------------------------------------


def _guard(parser: Any) -> None:
    parser.add_argument("--if-unchanged", default=None, metavar="DIGEST", help=GUARD)


def _unwait_arguments(parser: Any) -> None:
    parser.add_argument("entries", nargs="+", metavar="Q<n>", help="queued entries that wait")
    parser.add_argument("--on", default=None, metavar="REF",
                        help="the one wait each lets go; without it, all of them")
    _guard(parser)


def _retry_arguments(parser: Any) -> None:
    parser.add_argument("entry", metavar="Q<n>", help="the failed entry")
    parser.add_argument("--by", default=None, metavar="NAME",
                        help="the registered signer who signs its model again (default: the "
                             "only one)")
    _guard(parser)


def _remove_arguments(parser: Any) -> None:
    parser.add_argument("entries", nargs="*", default=[], metavar="Q<n>",
                        help="the entries to take off; one may wait on another")
    parser.add_argument("--retry-of", default=None, metavar="Q<n>",
                        help="the queued or started retry of this failed entry "
                             "(ADR-027 ruling 23)")
    parser.add_argument("--if-queued-at", type=int, default=None, metavar="N",
                        help="refuse, writing nothing, unless the one entry is still queued at "
                             "this position, counting from 1")
    _guard(parser)


def _model_arguments(parser: Any) -> None:
    parser.add_argument("entry", metavar="Q<n>", help="the queued entry")
    parser.add_argument("model", nargs="?", default=None, metavar="MODEL",
                        help="the model its window runs on, the host's own text; at or above "
                             "the user's minimum model it waits for the user's signature")
    parser.add_argument("--clear", action="store_true", help="it runs on the project's own model")
    parser.add_argument("--effort", default=None, metavar="LEVEL",
                        help="how long its agent thinks before it acts, one of the host's levels")
    parser.add_argument("--clear-effort", action="store_true",
                        help="it runs at the project's own effort")
    parser.add_argument("--by", default=None, metavar="NAME",
                        help="the registered signer who signs it (default: the only one)")
    parser.add_argument("--sign", action="store_true",
                        help="have the model and the effort signed though the model line would "
                             "not ask")
    parser.add_argument("--project", default=None,
                        help="another registered project's queue, by its key, root or name")
    _guard(parser)


@dataclass(frozen=True)
class Verb:
    """One verb: its help, its arguments and what it does."""

    help: str
    arguments: Callable[[Any], None]
    run: Callable[[Any, Ports], int]


VERBS: Mapping[str, Verb] = {
    "unwait": Verb("let queued entries start without one wait, or without any",
                   _unwait_arguments, _unwait),
    "retry": Verb("queue a failed entry's work once more, before what waits for it",
                  _retry_arguments, _retry),
    "remove": Verb("take entries off the queue", _remove_arguments, _remove),
    "model": Verb("change the model or the effort a queued entry runs on",
                  _model_arguments, _model),
}


def add_arguments(group: Any, run: Callable[[Any], int]) -> None:
    """Give ``group``, the subparsers of ``invariant queue``, these verbs, each run
    by ``run``."""
    for name, verb in VERBS.items():
        parser = group.add_parser(name, help=verb.help)
        verb.arguments(parser)
        parser.set_defaults(func=run)
