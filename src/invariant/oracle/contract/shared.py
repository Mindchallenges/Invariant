"""What more than one feature says: a card, an action, a count, a detail
(ADR-045 I5), a change that may need the passkey (I18), a model or an effort to pick
for a task (I18B), and the ways past what stops the work (I13). A project's button is
one feature's alone (I17, I19B), but two of its modules' of which the first joins the
second: neither could take it from the other without a circle.

It has no route. Each feature's file holds the ones it speaks in; those the
host's own parts draw are written into a file of this module's too, so the
host has them whichever features there are.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from .core import Feature

#: Every kind of card there is. Where each stands is ``oracle/slots``'.
CardKind = Literal["signature", "question", "permission", "input", "stuck", "finished", "docs",
                   "lost", "circle", "not_started", "go_ahead", "loosened", "later",
                   "space", "loop", "never", "problem"]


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
    """One figure under the lines, and what it opens, or null. ``under`` is the smaller line
    below it, or null."""

    id: str
    says: str
    opens: Opens | None
    under: str | None = None


# -- a project to show -----------------------------------------------------------------


@dataclass(frozen=True)
class SettingsProject:
    """One project's button. ``tint`` is its colour's number and ``unread`` why
    its settings, or its house rules, cannot be read, or null."""

    key: str
    name: str
    tint: int
    unread: str | None


# -- a change that may need the passkey ------------------------------------------------


@dataclass(frozen=True)
class PlannedStep:
    """One project's part, by its name. ``refused`` says why it is left out,
    or null."""

    name: str
    refused: str | None


@dataclass(frozen=True)
class SigningOffer:
    """Whether the change can be signed on this page now, and why not, or null.
    ``line`` is the command that makes the same change at the Mac."""

    can: bool
    why_not: str | None
    line: str


@dataclass(frozen=True)
class Planned:
    """What a change would do. Nothing is written yet.

    ``refused`` says why nothing can be saved: the value does not fit, it
    stands like that already, or no project can be written now. Then ``turn``
    is null. Else ``turn`` begins the change. ``where`` is "In Billing", "In
    both projects", "In all five projects" or "On this Mac". ``was`` and
    ``becomes`` are in words, ``was`` "Not the same everywhere" where the
    projects differ, ``becomes`` null where the value cannot be read.

    ``says`` is why it asks for the passkey, null where ``locked`` is false,
    and so is ``signing``. ``warning`` is what can go wrong, or null.
    """

    turn: str | None
    refused: str | None
    where: str
    was: str
    becomes: str | None
    locked: bool
    says: str | None
    warning: str | None
    steps: tuple[PlannedStep, ...]
    signing: SigningOffer | None


@dataclass(frozen=True)
class SettingAsk:
    """What the passkey is asked, all but ``rp_id`` as base64url text.

    ``request`` is the request that is signed and ``keys`` the keys that may
    sign it. It stays the same for as long as its change asks, so one that was
    read a while ago is still good.
    """

    request: str
    challenge: str
    keys: tuple[str, ...]
    rp_id: str


@dataclass(frozen=True)
class ChangedStep:
    """What became of one project's part. ``why`` is the reason where it was
    not changed, else null."""

    name: str
    ok: bool
    why: str | None


@dataclass(frozen=True)
class Change:
    """A change that was begun, and how it stands.

    ``working`` until its request is filed or it is over, ``asks`` with ``ask``
    while the passkey is waited for, ``done`` once at least one project was
    changed, ``not_done`` where none was: it was declined, too late, or could
    not be written, and ``says`` why. ``says`` is one sentence in every state,
    "Changed to 85 %." when done. ``holds`` is "In Billing, from the next task
    on." when done, else null. ``steps`` are there once it is over.
    """

    turn: str
    state: Literal["working", "asks", "done", "not_done"]
    ask: SettingAsk | None
    says: str
    holds: str | None
    steps: tuple[ChangedStep, ...]


# -- what a task works with ------------------------------------------------------------


@dataclass(frozen=True)
class WorkChoice:
    """One model, or one effort, that a task can work with.

    ``value`` is what is sent for it, and null for "As the project has it: Opus".
    ``more`` is what it means, "Smaller and faster.", or null. ``now`` says that it
    holds today, and ``locked`` that picking it would ask for the passkey.
    """

    value: str | None
    says: str
    more: str | None
    now: bool
    locked: bool


# -- a way past what stops the work ----------------------------------------------------


@dataclass(frozen=True)
class Follows:
    """What comes of it when the work lands without a fix.

    ``permanent`` says that nobody is asked about this again. ``says`` begins with
    the short of it in a sentence of its own, "Permanent." or "It comes back.",
    which is drawn bold. ``adds`` is the rule's own sentence, or null.
    """

    permanent: bool
    says: str
    adds: str | None


@dataclass(frozen=True)
class Way:
    """One way through, in the words the engine has for it everywhere.

    ``when`` stands under its title: when it is right, or for the fix who does
    it. The fix alone is ``recommended``, and nothing follows it, so ``follows``
    is null there. ``line`` is what to run, and is there only where ``at_mac``
    says that it cannot be taken from here. ``note`` says something more, or is
    null, and ``then`` what comes after the button.
    """

    id: str
    title: str
    when: str
    recommended: bool
    at_mac: bool
    does: str
    follows: Follows | None
    reach: str
    skips: str
    recorded: str
    undo: str
    good: str
    cost: str
    note: str | None
    line: str | None
    then: str

    def __post_init__(self) -> None:
        if (self.line is not None) != self.at_mac:
            raise ValueError(f"{self.id} has a line where it is only at the Mac, and nowhere else")
        if self.recommended and self.follows is not None:
            raise ValueError(f"{self.id} is recommended, and nothing follows a fix")


@dataclass(frozen=True)
class Withheld:
    """A way somebody might look for and that is not possible here, and why."""

    title: str
    why: str


@dataclass(frozen=True)
class Ways:
    """Every way through one thing that stops the work, in the order they are drawn."""

    open: tuple[Way, ...]
    withheld: tuple[Withheld, ...]

    def __post_init__(self) -> None:
        if sum(way.recommended for way in self.open) > 1:
            raise ValueError("one way at most is recommended: the fix")


# -- a run that is followed by its turn --------------------------------------------------


@dataclass(frozen=True)
class RunTurn:
    """A turn alone: the yes to a plan, or "Go back" from the passkey."""

    turn: str


@dataclass(frozen=True)
class RunSignature:
    """What the passkey gave, and the request it is for."""

    request: str
    key_id: str
    authenticator_data: str
    client_data_json: str
    signature: str


@dataclass(frozen=True)
class ProjectName:
    """A project to pick for something new. ``tint`` is its colour's number and ``unread``
    why it cannot be picked now, or null."""

    key: str
    name: str
    tint: int
    unread: str | None


#: What the host's own parts are drawn from: the ways through, what follows, the
#: passkey step, and an action with what it opens.
FEATURE = Feature("shared", None, (), speaks=(Ways, Follows, Planned, Change, Action, Opens))
