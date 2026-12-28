"""What is wrong with the Mac or with a project, and with no task (ADR-045 I14, I27).

The host's own contribution to the first screen, there whichever features are:
Oracle is older than what is installed, nothing keeps watch, alerts were lost and
reach no device, or a project or a task's record cannot be read. Only the alerts can
be put right from here, in Settings; every other card says what happens by itself, or
what is to be done and where. Pure over the reads, the scan's own word on itself and
two questions the host is asked: no pattern is named but the value it is lent.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..core.errors import InvariantError
from . import slots
from .build import CHANGED
from .callreads import UNREAD
from .contract.shared import Action, Card, Count, Opens
from .moments import since
from .reads import Reads

#: The contribution's id. It has no screen and no plug-in of the app.
FEATURE = "host"

OLDER = "Oracle is older than what is installed on this Mac."
#: What then helps: Oracle notices a newer one by itself and starts anew once nothing it does
#: for the user is under way. One that lacks a rule and nothing else does not.
_ANEW = "start it anew on the Mac: invariant oracle install, and for this page invariant oracle install --web."
ANEW = f"S{_ANEW[1:]}"
BY_ITSELF = f"It starts anew by itself, within a minute as a rule. If this stays, {_ANEW}"
#: The watcher's last look is too old, or was never taken.
NO_WATCH = ("Oracle keeps no watch on this Mac now, so you are not told when a task calls, and a line "
            "that stands still does not start by itself.")
START_IT = "Start its watch on the Mac: invariant oracle install."
#: No device has alerts, and these lost them. Turned off is the user's own choice.
LOST = "Alerts reach no device. They were lost {on}."
LOST_SINCE = "Alerts reach no device. They have been lost {on}."
#: The card is the same on every device, and a device turns on none but its own.
ON_THAT = "They can be turned on again only in Oracle on {that}."
UNTIL_THEN = "Until they are on again, your calls show only here and on the Mac."
#: Why the alerts cannot be put right in Settings now, and what is said of it in its place.
PART, HTTP = "part", "http"
WHY: Mapping[str, str] = {
    PART: ("This Mac cannot send alerts: a part they need is missing there. To see which, run on the "
           "Mac: invariant doctor."),
    HTTP: ("This page has no secure connection, so alerts cannot be turned on from here. To see why, run "
           "on the Mac: invariant oracle status."),
}
SETTINGS = Action("settings", "Open this device’s settings", None, Opens("screen", "settings", {}), None)
#: What cannot be read, by the cause of its signal.
_UNREAD = {"record": "A task of {project} cannot be read on the Mac."}
_PROJECT = "{project} cannot be read on the Mac."


@dataclass(frozen=True)
class Dropped:
    """A device that lost its alerts, by its ``name``, and ``since`` when, ``None`` where that is
    not known (``patterns.rst#domain.value-object``)."""

    name: str
    since: float | None


@dataclass(frozen=True)
class Unheard:
    """How the alerts stand while they reach no device (``patterns.rst#domain.value-object``):
    the devices that ``lost`` them, those the last one did not arrive on (``failing``), whether
    one has them ``on`` all the same, and whether ``none`` has them though not every one was
    turned off. ``why`` they cannot be put right in Settings now: a :data:`PART` this Mac lacks,
    or a page without a secure connection (:data:`HTTP`). All as it is made is that nothing is
    to be said."""

    lost: tuple[Dropped, ...] = ()
    failing: tuple[str, ...] = ()
    on: bool = False
    none: bool = False
    why: str | None = None


class HostCards:
    """The cards and the count. ``document`` is the scan's document the reads were made of,
    ``watched`` whether somebody keeps watch, and ``unheard`` how the alerts stand while they
    reach no device. Nothing is said of what cannot be read of the last two."""

    def __init__(self, document: Callable[[], Mapping[str, Any]], *,
                 watched: Callable[[], bool], unheard: Callable[[], Unheard]) -> None:
        self._document = document
        self._watched = watched
        self._unheard = unheard

    def contribution(self) -> slots.Contribution:
        return slots.Contribution(FEATURE, cards=self.cards, counts=self.counts)

    def counts(self, reads: Reads) -> Iterable[Count]:
        """How the alerts stand while they reach no device and none was lost. Nothing is asked,
        so it is no card."""
        stand = _read(self._unheard, Unheard())
        if stand.lost:
            return
        says = ("Alerts are on, and this Mac can send none now" if stand.on and stand.why == PART
                else f"The last alert did not arrive on {_all_of(stand.failing)}" if stand.failing
                else "No device gets alerts" if stand.none else None)
        if says is not None:
            yield Count("alerts", says, SETTINGS.opens)

    def cards(self, reads: Reads) -> Iterable[Card]:
        found = [*self._older(), *self._unwatched(), *self._lost(reads.at)]
        for call in reads.calls:
            project = reads.project(call.project)
            if call.kind != UNREAD or project is None:
                continue
            cause = next((sign.cause for sign in call.causes), "")
            found.append(Card(
                f"{call.key}|host:{cause}", "problem", project.key, project.name, project.tint,
                _UNREAD.get(cause, _PROJECT).format(project=project.name), None, None, None,
                slots.ELSEWHERE, call.session, ()))
        return found

    def _older(self) -> Iterable[Card]:
        skew = (self._document().get("oracle") or {}).get("skew")
        if skew:
            yield _of_the_mac("older", OLDER, where=(
                BY_ITSELF if CHANGED in (skew.get("reasons") or ()) else ANEW))

    def _unwatched(self) -> Iterable[Card]:
        if not _read(self._watched, True):
            yield _of_the_mac("watch", NO_WATCH, where=START_IT)

    def _lost(self, now: float) -> Iterable[Card]:
        stand = _read(self._unheard, Unheard())
        if stand.lost:
            why = WHY.get(stand.why or "")
            known = any(one.since is not None for one in stand.lost)
            on = [f"on {one.name}" + (f" {since(one.since, now)}" if one.since is not None else "")
                  for one in stand.lost]
            yield _of_the_mac(
                "alerts", (LOST_SINCE if known else LOST).format(on=_all_of(on)), still=UNTIL_THEN,
                where=why or ON_THAT.format(
                    that="that device" if len(stand.lost) == 1 else "those devices"),
                action=SETTINGS if why is None else None)


def _read(ask: Callable[[], Any], otherwise: Any) -> Any:
    """What ``ask`` answers, or ``otherwise`` where it cannot be read."""
    try:
        return ask()
    except (InvariantError, OSError):
        return otherwise


def _of_the_mac(name: str, says: str, *, still: str | None = None, where: str | None = None,
                action: Action | None = None) -> Card:
    return Card(f"{slots.MACHINE}|host:{name}", "problem", None, None, None, says, still, None,
                action, where, None, ())


def _all_of(names: Sequence[str]) -> str:
    *first, last = names
    return f"{', '.join(first)} and {last}" if first else last
