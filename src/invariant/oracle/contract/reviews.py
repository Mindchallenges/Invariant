"""What the agents found on work that has landed (ADR-045 I26, I26B).

``/landing?id=`` takes a landing's key as ``Inspections`` has it. Times are in seconds since
1970, by the Mac's clock. What an agent wrote stands in quotation marks as the Mac sends it,
and what of it is no plain words is under ``technical`` alone. A finding is sent back over the
host's own routes: its key ``back`` is confirmed with the note.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Feature, Route
from .shared import Detail


@dataclass(frozen=True)
class WorthALook:
    """A landing that stands out: ``why`` in a few words, ``more`` in a sentence or two."""

    landing: str
    project: str
    name: str
    tint: int
    title: str
    at: float
    why: str
    more: str


@dataclass(frozen=True)
class LandingRow:
    """A landing with nothing to look at, in the row of its days."""

    landing: str
    project: str
    name: str
    tint: int
    title: str
    at: float
    says: str


@dataclass(frozen=True)
class ClearDays:
    """Some days' landings as one row, which opens in place. The newest is first."""

    title: str
    says: str
    landings: tuple[LandingRow, ...]


@dataclass(frozen=True)
class Inspections:
    """The landings of the last days: what is worth a look by name, the rest counted.

    ``says`` is the first line, whatever could be read. ``shown`` of ``worth`` are drawn and
    the rest stand behind ``more``, which is null where there is no rest. ``notes`` are what
    the numbers leave out and which project could not be read, and ``kept`` is for how long
    landings are kept, or null where nothing could be read. ``technical`` is why.
    """

    says: str
    worth: tuple[WorthALook, ...]
    shown: int
    more: str | None
    clear: tuple[ClearDays, ...]
    notes: tuple[str, ...]
    kept: str | None
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class Finding:
    """What was found by one house rule.

    ``stands`` is ``back`` for one that was sent back and whose follow-up is not done.
    ``says`` is what stands under its name, or null. ``found`` is what was found, ``by`` who
    inspected it, and ``before`` how it stood each time before this one, or null, a sentence
    each. ``back`` is the key to confirm to send it back, else null, and ``why_not`` then says
    why.
    """

    rule: str
    title: str
    stands: Literal["fail", "pass", "na", "back"]
    says: str | None
    found: str
    by: str
    before: str | None
    back: str | None
    why_not: str | None
    technical: tuple[Detail, ...]

    def __post_init__(self) -> None:
        if (self.back is None) == (self.why_not is None):
            raise ValueError(f"{self.rule} can be sent back, or says why not")


@dataclass(frozen=True)
class Findings:
    """Findings that stand alike. ``shown`` are drawn, the rest behind ``more``, or null."""

    id: Literal["fail", "pass", "na"]
    title: str
    shown: int
    more: str | None
    findings: tuple[Finding, ...]


@dataclass(frozen=True)
class Landing:
    """One landing. ``says`` is the first line and ``passes`` what let it land beside its
    inspection, or what was sent back of it, a sentence each. ``counts`` is how many stand
    how, ``sends`` what sending one back does, and ``most`` the letters the note may have.
    ``notes`` are what is missing in it."""

    landing: str
    project: str
    name: str
    tint: int
    title: str
    at: float
    says: str
    passes: tuple[str, ...]
    counts: tuple[str, ...]
    groups: tuple[Findings, ...]
    sends: str
    most: int
    notes: tuple[str, ...]
    technical: tuple[Detail, ...]


GET_INSPECTIONS = Route("GET", "/inspections", answer=Inspections)
GET_LANDING = Route("GET", "/landing", answer=Landing)

FEATURE = Feature("reviews", "oracle-reviews", (GET_INSPECTIONS, GET_LANDING))
