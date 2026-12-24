"""What more than one feature says: a card, an action, a count, a detail
(ADR-045 I5). It has no route and so no schema file of its own; each feature's
file holds the ones it speaks in."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

#: Every kind of card there is. Where each stands is ``oracle/slots``'.
CardKind = Literal["signature", "question", "permission", "input", "stuck", "finished", "docs",
                   "lost", "circle", "not_started", "go_ahead", "loosened", "later", "loop",
                   "never", "problem", "offer"]


@dataclass(frozen=True)
class Opens:
    """What a tap shows: a screen of the app, a screen of today's page, or a stop.

    ``to`` is the screen's name, or the stop's key; ``query`` is what the
    screen is told beside it.
    """

    kind: Literal["screen", "today", "stop"]
    to: str
    query: Mapping[str, str]


@dataclass(frozen=True)
class Detail:
    """A name and its value, for what is technical."""

    name: str
    value: str


@dataclass(frozen=True)
class Action:
    """One thing that may be done, as a button.

    ``confirm`` is the key to ask about before it runs, ``opens`` what it only
    shows; exactly one of them is set. ``note`` names a field that must be
    filled first, or null.
    """

    id: str
    words: str
    confirm: str | None
    opens: Opens | None
    note: str | None

    def __post_init__(self) -> None:
        if (self.confirm is None) == (self.opens is None):
            raise ValueError(f"{self.id} needs one of confirm and opens")


@dataclass(frozen=True)
class Card:
    """One thing that waits for the user, or a row that folds several.

    ``project``, ``name`` and ``tint`` are null for the Mac itself. ``still``
    says what stands still meanwhile and ``since`` when it began, in seconds
    since 1970. ``where`` says where to act when nothing can be done here.
    ``holds`` are the cards a fold opens in place, empty for a card.
    """

    key: str
    kind: CardKind
    project: str | None
    name: str | None
    tint: int | None
    says: str
    still: str | None
    since: float | None
    action: Action | None
    where: str | None
    session: str | None
    holds: tuple[Card, ...]


@dataclass(frozen=True)
class Count:
    """One figure under the lines, and what it opens, or null."""

    id: str
    says: str
    opens: Opens | None
