"""The week's budget, for the app (ADR-045 I26B). Part of the feature ``oracle-queues``, whose
entry ``lineroutes`` serves its route.

Whether the lines are held is ``oracle/usage``'s, and comes with the reads. Here
the first of :data:`CASES` that holds says it, and the rest of the screen follows
from the reading itself. Nothing is promised that a reading alone does not
bring: a week that starts anew frees no line before it is read, and room that is
left frees one only while the reading counts. Pure functions over the reads, so no
pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal
from typing import Literal

from ..core.settings_words import UNCHECKED
from .contract.budget import Budget, Goes, Hours
from .contract.shared import Action, Opens
from .linewords import coming, span
from .reads import Reads, Usage

#: Its screen in the app.
SCREEN = "budget"
#: Where its limit is changed: the feature ``oracle-settings``, and the setting.
SETTINGS, LIMIT = "settings", "chain.weekly_usage_max"
#: How long a reading counts, as the sentences here say it. The hold is not judged by it.
COUNTS_FOR = 30 * 60
#: What has the Mac read it, once it is run there.
SET_UP = "invariant hooks statusline"

#: In the place of the limit, where nobody knows it. Nothing is drawn then, so its number is not looked at.
NOT_KNOWN = "Not known"

_AGAIN = "It is read again when a conversation is used on the Mac."


@dataclass(frozen=True)
class Case:
    """How the budget stands: when that is so and its first line, ``{stops}`` being the limit.
    ``drawn`` says that the share is known, ``asks`` that the user may go ahead without it,
    and ``known`` that the limit is."""

    stands: Literal["normal", "reached", "ahead", "unread"]
    holds: Callable[[Usage], bool]
    says: str
    drawn: bool = False
    asks: bool = False
    known: bool = True
    goes: Goes | None = None


#: The first that holds.
CASES: tuple[Case, ...] = (
    Case("unread", lambda u: u.hold == "unchecked", UNCHECKED, known=False),
    Case("ahead", lambda u: u.ahead and u.read_at is None,
         "No calls for you. You let the lines go ahead without this budget, until it is read."),
    Case("ahead", lambda u: u.ahead,
         "No calls for you. You let the lines go ahead without this budget, until it is read "
         "again."),
    Case("unread", lambda u: u.hold == "unknown",
         "This is your call. How much is used cannot be read, so nothing starts by itself until "
         "it can, or until you say go ahead.", asks=True),
    Case("reached", lambda u: u.hold == "over",
         "No calls for you. No task starts by itself until less than {stops} is used. Once this "
         "cannot be read any more, Oracle asks you.", drawn=True,
         goes=Goes("The tasks under way go on.", "What you start by hand still starts.")),
    Case("normal", lambda u: True,
         "No calls for you. Nothing waits for this budget while it can be read and less than "
         "{stops} is used. Once it cannot be read, Oracle asks you.", drawn=True),
)


def _case(usage: Usage) -> Case:
    return next(case for case in CASES if case.holds(usage))


def _limit(usage: Usage) -> float:
    return usage.cap if usage.cap is not None else 100.0


def share(used: float, limit: float = 100.0) -> str:
    """A share as it is said: cut, so that nobody reads a limit that is not reached. Beside a
    ``limit`` with a decimal it shows its own, or it would not say on which side it is."""
    places = len(f"{limit:g}".partition(".")[2])
    cut = Decimal(str(used)).quantize(Decimal(1).scaleb(-places), ROUND_FLOOR)
    return f"{float(cut):g} %"


def counted(reads: Reads) -> str | None:
    """The first screen's figure; one that is not so any more with how old it is."""
    usage = reads.usage
    if usage.weekly is None:
        return None
    said = share(usage.weekly, _limit(usage))
    if _case(usage).drawn or usage.read_at is None:
        return f"{said} of this week’s budget used"
    return f"{said} of the week’s budget used, {span(reads.at - usage.read_at)} ago"


def budget(reads: Reads) -> Budget:
    """The screen, whole."""
    usage, case = reads.usage, _case(reads.usage)
    limit = _limit(usage)
    stops = f"{limit:g} %" if case.known else NOT_KNOWN
    used = usage.weekly if case.drawn else None
    last, line = (None, None) if case.drawn else _last(usage, reads.at)
    if last is not None and case.stands == "ahead" and usage.ahead_since is not None:
        last = f"You said so {span(reads.at - usage.ahead_since)} ago. {last}"
    action, then = _asked(reads) if case.asks else (None, None)
    begins = coming(usage.resets, reads.at) if usage.resets is not None else None
    return Budget(
        case.stands, case.says.format(stops=stops), used,
        share(used, limit) if used is not None else None, limit, stops,
        f"The week starts anew {begins}." if begins is not None else None, case.goes,
        last, line, action, then, _hours(usage, reads.at), usage.read_at if case.drawn else None,
        "A reading counts for half an hour, and a conversation used on the Mac brings a new one."
        if case.drawn else None,
        "It counts everything on your plan, also what you do outside Oracle. How much one "
        "project used is not known, so it is not shown.",
        Opens("screen", SETTINGS, {"project": reads.projects[0].key, "key": LIMIT})
        if reads.projects and case.known else None)


def _last(usage: Usage, now: float) -> tuple[str, str | None]:
    """What was known last and how it is read again, with what is to be run for it."""
    if usage.read_at is None:
        return ("There is no reading of it on this Mac. Set it up there once, and it is read "
                "whenever a conversation is used:"), SET_UP
    ago = span(now - usage.read_at)
    if usage.weekly is None:
        return (f"The last reading, {ago} ago, did not say how much of the week is used. "
                + _AGAIN), None
    anew = (", and the week has started anew since"
            if usage.resets is not None and usage.resets <= now else "")
    return f"It was last {share(usage.weekly, _limit(usage))}, {ago} ago{anew}. {_AGAIN}", None


def _asked(reads: Reads) -> tuple[Action | None, str]:
    """The way past it, with how long it counts, or why there is none from here."""
    key = reads.offer("greenlight")
    if key is None:
        return None, "It cannot be let go ahead from here now. Look at it on the Mac."
    return (Action("greenlight", "Go ahead without it", key, None, None),
            "It counts until the next reading.")


def _hours(usage: Usage, now: float) -> Hours | None:
    """The plan's second limit, where it was read just now and its hours still run."""
    used, ends = usage.five_hour, usage.five_hour_resets
    if used is None or usage.read_at is None or now - usage.read_at > COUNTS_FOR or (
            ends is not None and ends <= now):
        return None
    anew = f" It starts anew in {span(ends - now)}." if ends is not None else ""
    return Hours(used, share(used),
                 f"A second limit of your plan.{anew} The lines do not wait for it.")
