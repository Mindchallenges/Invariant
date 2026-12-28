"""What a feature may put on the first screen, and how it is put together
(ADR-045 I5).

A feature hands in a :class:`Contribution`: its routes, and where it has them
its cards, its counts, its actions on a stop and its steps on a task's screen.
The engine draws one list of what waits from all of them, since only one hand
can order the cards, fold them, and say that nothing waits. A card is never told
apart here but by its kind, and a kind's place is an entry of :data:`PLACES`.

What a feature does in the background while the page is served is handed in
with it (:class:`Background`), so whoever serves the page begins and ends it
knowing nobody by name.

**A feature can be left out**, and its screens with it, so each names its own
and what would open one that nobody has is not drawn (I13). Nothing leads to
today's page instead (I26B).

A contribution and a slot name no pattern: each is a declared list the
composition root hands over, as a route group is (ADR-045 D14). Nor does a
background: it is two calls made in order.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Protocol

from .contract.shared import Action, Card, Count, Opens

if TYPE_CHECKING:
    from .contract.tasks import Step
    from .reads import Project, Reads, Session, Subject
    from .routes import RouteGroup

#: How many alike ones are drawn before the rest folds.
SHOWN = 3
#: The screen of a conversation, by the name ``Opens.to`` has for it.
CONVERSATION = "conversation"
#: Whose fold it is, where it is no project's.
MACHINE = "oracle"
#: Where to act on a card whose screen is not in this app.
ELSEWHERE = "Look at it on the Mac."


class Background(Protocol):
    """What a feature does by itself for as long as the page is served."""

    def start(self) -> None:
        """Begin, and come back at once."""

    def close(self) -> None:
        """Ask it to end, and come back when it has, or after a wait of some seconds
        that each sets for itself. The work may then still be ending, so whoever
        calls this does not count on it being over."""


@dataclass(frozen=True)
class Contribution:
    """One feature on the screens the host draws. What it does not have is ``None``."""

    id: str
    routes: RouteGroup | None = None
    cards: Callable[[Reads], Iterable[Card]] | None = None
    counts: Callable[[Reads], Iterable[Count]] | None = None
    #: What it adds to a stop, given the task or the session it is of.
    actions: Callable[[Subject, Reads], Iterable[Action]] | None = None
    background: Background | None = None
    #: Its own screens in the app, by the names ``Opens.to`` has for them.
    screens: tuple[str, ...] = ()
    #: What it adds to a task's own screen, each with what it does (I14).
    steps: Callable[[Session, Reads], Iterable[Step]] | None = None


def meanwhile(project: Project, nothing: str) -> str:
    """What the other tasks of a project do while one of them asks or is lost, alike in every
    feature that says it (ADR-046 I8). ``nothing`` is the caller's sentence where all others are
    held up. One that runs alone in a batch has none that go on beside it, and what holds the
    batch may hold the next: then only that they do not wait for it."""
    if project.alone:
        return nothing
    return ("The other tasks go on." if len(project.starts) > 1
            else "Tasks that need none of its files do not wait for it.")


#: What a sentence says of a conversation where nothing goes on before the user acts.
_UNTIL = re.compile(r"(?:\. N|: n)othing more happens here until [^.]*\.")


def while_going(says: str) -> str:
    """``says`` of an agent that left work going: that nothing happens before the user acts is
    not so then, since the agent comes back when that work is done. Alike in every feature
    that says it."""
    return _UNTIL.sub(".", says)


#: Of a question the user answered while its dialog may still stand, alike in every
#: feature that says it (DEC_ADR_045_B236B).
ANSWERED_THERE = ("You answered its question. If its dialog is still open on the Mac, close it "
                  "there: then it goes on.")

#: Of a task whose bug nobody has proved yet (ADR-027), on its stop and on its own screen alike.
PROVES_FIRST = "It proves the bug first, before anything is mended."


@dataclass(frozen=True)
class Place:
    """Where a kind of card stands, and whether alike ones fold past
    :data:`SHOWN`: over all projects, or each project's own."""

    rank: int
    folds: bool = False
    each_project: bool = False
    #: Whether it stands beside its task's one card instead of being it.
    beside: bool = False
    #: The fold's words for one and for several.
    more: tuple[str, str] = ("1 more", "{n} more")


#: The order of what waits: what holds a person's work first (guideline 2). A
#: card somebody waits on never folds; a fold hides none of those.
PLACES: dict[str, Place] = {
    "signature": Place(1),
    "question": Place(2),
    "permission": Place(3),
    "input": Place(4),
    "stuck": Place(4),
    "finished": Place(4),
    "docs": Place(4),
    # These three hold their whole project until the user acts.
    "lost": Place(5),
    "circle": Place(5),
    "not_started": Place(5),
    # These two are the Mac's own, and hold what would start by itself anywhere.
    "go_ahead": Place(6),
    "loosened": Place(6),
    "later": Place(7, beside=True),
    "loop": Place(8, folds=True),
    "never": Place(8, folds=True),
    "problem": Place(9, folds=True),
    "offer": Place(10, folds=True, each_project=True,
                   more=("1 more suggestion", "{n} more suggestions")),
}


def arranged(cards: Iterable[Card]) -> tuple[Card, ...]:
    """The cards as they are drawn: only those that act or say where to
    (guideline 1), one a session, in :data:`PLACES`' order with the longest
    wait first, and alike ones folded. A question put off (``later``) is not its
    task's one card: it hides no other card of the task and none hides it, so a
    permission or an input asked meanwhile stands too, each at its own place."""
    kept: list[Card] = []
    sessions: set[tuple[str | None, str]] = set()
    for card in cards:
        if card.action is None and card.where is None:
            continue
        if card.session is not None and not PLACES[card.kind].beside:
            if (card.project, card.session) in sessions:
                continue
            sessions.add((card.project, card.session))
        kept.append(card)
    kept.sort(key=_order)
    return tuple(_folded(kept))


def _order(card: Card) -> tuple[int, bool, float]:
    return PLACES[card.kind].rank, card.since is None, card.since or 0.0


def _folded(cards: Sequence[Card]) -> list[Card]:
    """Alike ones together where the first of them stands, those past
    :data:`SHOWN` as one card that holds them."""
    alike: dict[tuple[str, str | None], list[Card]] = {}
    for card in cards:
        if PLACES[card.kind].folds:
            alike.setdefault(_alike(card), []).append(card)
    out: list[Card] = []
    for card in cards:
        if not PLACES[card.kind].folds:
            out.append(card)
        elif alike[_alike(card)][0] is card:
            out += _fold(*_alike(card), alike[_alike(card)])
    return out


def _alike(card: Card) -> tuple[str, str | None]:
    return card.kind, card.project if PLACES[card.kind].each_project else None


def _fold(kind: str, project: str | None, cards: list[Card]) -> list[Card]:
    shown, rest = cards[:SHOWN], tuple(cards[SHOWN:])
    if not rest:
        return shown
    one, several = PLACES[kind].more
    whose = rest[0] if project is not None else None
    says = one if len(rest) == 1 else several.format(n=len(rest))
    fold = replace(rest[0], key=f"{project or MACHINE}|fold:{kind}", project=project,
                   name=whose.name if whose else None, tint=whose.tint if whose else None,
                   says=says, still=None, since=None, action=None, where=None, session=None,
                   holds=rest)
    return [*shown, fold]


# -- the features together ------------------------------------------------------------------


def cards(features: Sequence[Contribution], reads: Reads) -> tuple[Card, ...]:
    """Every feature's cards, in the order they are handed in."""
    return tuple(_actable(card, features) for feature in features if feature.cards is not None
                 for card in feature.cards(reads))


def waiting(features: Sequence[Contribution], reads: Reads, project: str | None = None,
            made: Iterable[Card] | None = None) -> tuple[Card, ...]:
    """What waits for the user, of one project alone where ``project`` names it. ``made`` are
    the :func:`cards` where they were made of these reads already."""
    return arranged(card for card in (cards(features, reads) if made is None else made)
                    if project is None or card.project == project)


def counts(features: Sequence[Contribution], reads: Reads) -> tuple[Count, ...]:
    return tuple(count for feature in features if feature.counts is not None
                 for count in feature.counts(reads) if leads(features, count.opens))


def actions(features: Sequence[Contribution], subject: Subject,
            reads: Reads) -> tuple[Action, ...]:
    """What the features add to the stop of one task or session."""
    return tuple(action for feature in features if feature.actions is not None
                 for action in feature.actions(subject, reads) if leads(features, action.opens))


def steps(features: Sequence[Contribution], session: Session, reads: Reads) -> tuple[Step, ...]:
    """What the features add to a task's own screen."""
    return tuple(step for feature in features if feature.steps is not None
                 for step in feature.steps(session, reads)
                 if leads(features, step.action.opens))


def there(features: Sequence[Contribution], screen: str) -> bool:
    """Whether one of the features has the app's screen of that name."""
    return any(screen in feature.screens for feature in features)


def conversation(key: str) -> Opens:
    """What opens the conversation ``key`` names. Where no feature has that screen, whoever
    draws it finds out by :func:`leads`."""
    return Opens("screen", CONVERSATION, {"of": key})


def leads(features: Sequence[Contribution], opens: Opens | None) -> bool:
    """Whether what a tap opens is there. Only a screen can be missing: a stop is no
    feature's, nor is today's page, which nobody opens any more."""
    return opens is None or opens.kind != "screen" or there(features, opens.to)


def _actable(card: Card, features: Sequence[Contribution]) -> Card:
    """The card without a button that leads nowhere. It is never left out for that:
    the page would say that nothing waits while something does."""
    if card.action is None or leads(features, card.action.opens):
        return card
    return replace(card, action=None, where=card.where or ELSEWHERE)
