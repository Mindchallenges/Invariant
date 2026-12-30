"""``queue put-off`` and ``queue dismiss``: what is done with a suggestion (BUG_287,
DEC_ADR_045_B287).

Each edits the queue through the use case it is handed and prints what changed, as the
verbs of ``command`` do. The app's sheet runs both, with ``--if-unchanged``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .ports import Ports, Verb, guard, said

#: How the use case is told that no day is named (``core/queue.NO_DAY``).
NO_DAY = "open"


def _put_off(args: Any, ports: Ports) -> int:
    if (args.until is not None) + args.no_day + args.clear != 1:
        raise ports.usage("name one of the three: --until with a day, --no-day, or --clear")
    entry = ports.queue.put_off(args.entry, NO_DAY if args.no_day else args.until,
                                unchanged=args.if_unchanged)
    return said(args, ports, {"entry": entry.to_dict()},
                [f"{entry.id} is counted again: {entry.ref}" if args.clear
                 else f"{entry.id}{off_words(entry)}: {entry.ref}"])


def _dismiss(args: Any, ports: Ports) -> int:
    gone, freed = ports.queue.dismiss(args.entries, unchanged=args.if_unchanged)
    return said(args, ports, {"dismissed": [e.to_dict() for e in gone],
                              "unwaited": [e.to_dict() for e in freed]},
                [*(f"dismissed {e.id}: {e.ref}" for e in gone),
                 *(f"{e.id} waits on {', '.join(e.waits_on or ()) or 'nothing'}" for e in freed)])


def off_words(entry: Any) -> str:
    """`` (put off until 2027-01-07)``, `` (put off)`` with no day, or nothing."""
    if entry.put_off is None:
        return ""
    return " (put off)" if entry.put_off == NO_DAY else f" (put off until {entry.put_off})"


def _put_off_arguments(parser: Any) -> None:
    parser.add_argument("entry", metavar="Q<n>", help="the suggestion")
    parser.add_argument("--until", default=None, metavar="YYYY-MM-DD",
                        help="the day it is counted again, one to come")
    parser.add_argument("--no-day", action="store_true", help="until you look for it")
    parser.add_argument("--clear", action="store_true", help="bring it back now")
    guard(parser)


def _dismiss_arguments(parser: Any) -> None:
    parser.add_argument("entries", nargs="+", metavar="Q<n>", help="the suggestions")
    guard(parser)


VERBS: Mapping[str, Verb] = {
    "put-off": Verb("put a suggestion off until a day, or bring it back", _put_off_arguments, _put_off),
    "dismiss": Verb("take suggestions off the queue; what waits for them waits no longer",
                    _dismiss_arguments, _dismiss),
}
