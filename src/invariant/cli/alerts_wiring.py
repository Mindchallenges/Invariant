"""The devices' alerts put together for the commands that need them (BUG_237).

``oracle/push`` keeps the subscriptions and ``oracle/alerts`` says how a device
stands with them. What joins them to the paired devices' names and to the audit
log is here, once, for the notifier, the page, the app's first screen, ``oracle web
revoke``, doctor and the check on an agent's question. Doctor's row on them is here too,
with its words.

Everything here is Dependency Injection
(``patterns.rst#enterprise.dependency-injection``), but for :class:`DeviceAlerts`, the
Adapter over the same book that the app's "Alerts on this device" is handed
(DEC_ADR_045_I18B).
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from ..core.errors import InvariantError
from ..oracle import alerts
from ..oracle.devices import Device, DeviceStore
from ..oracle.hostcards import HTTP, PART, Dropped, Unheard
from ..oracle.notify import Notification, NotifyError
from ..oracle.push import Post, PushBook, PushNotifier, check_subscription, unavailable
from ..oracle.webactions import AuditLog

#: The audit log's word for a subscription that ended.
ALERTS_ENDED = "alerts-ended"

#: Doctor's row, and what it says of a device by how it stands.
ROW = "oracle alerts"
_SAYS = {
    alerts.ON: "{name} gets them",
    alerts.FAILING: "the last one did not arrive on {name}: {error}",
    alerts.LOST: "{name} lost them ({at})",
    alerts.OFF: "{name} has them off",
    alerts.MOVED_ON: "{name} has none since its browser was paired anew",
    alerts.NEVER: "{name} has none, and nothing says it had any",
}
_NOBODY = "no paired device gets alerts"
_TURN_ON = "turn them on in the page's Settings, on the device"

#: Whose alert a test is, on the device.
ORACLE = "Oracle"


def book(home: Path, known: Device | None = None) -> PushBook:
    """The subscriptions, each that ends with its line in the audit log. ``known`` is a
    device that was just removed, whose name is asked for in vain."""

    def ended(one: alerts.Ended) -> None:
        line = {"event": ALERTS_ENDED, "device": one.device, "why": one.why, "left": one.left}
        if one.status is not None:
            line["status"] = one.status
        try:
            names = {device.id: device.name for device in DeviceStore(home).devices()}
        except InvariantError:
            names = {}
        if known is not None:
            names[known.id] = known.name
        try:
            AuditLog(home).record({**line, "device_name": names.get(one.device)})
        except InvariantError as exc:
            print(f"invariant: the alerts of {names.get(one.device) or one.device} ended "
                  f"({one.why}), and the audit log could not be told: {exc}", file=sys.stderr)

    return PushBook(home, ended=ended)


def standings(home: Path) -> tuple[alerts.Standing, ...]:
    """How each paired device stands."""
    return PushBook(home).standings(
        {device.id: device.name for device in DeviceStore(home).devices()})


def reached(home: Path) -> bool:
    """Whether an alert reaches the user on a paired device. Where that cannot be
    read nobody knows it, so the answer is no."""
    if unavailable() is not None:
        return False
    try:
        return alerts.reaches(standings(home))
    except (InvariantError, OSError):
        return False


def unheard(home: Path, secure: bool) -> Unheard:
    """How the alerts stand while they reach no device: what the first screen says of it
    (DEC_ADR_045_I27B). ``secure`` is whether the page has a connection they can be turned on
    over. Nothing where one device gets them, where the user turned them off on each, and
    where the book cannot be read, which Settings says."""
    try:
        found = standings(home)
    except (InvariantError, OSError):
        return Unheard()
    able = unavailable() is None
    if not found or able and alerts.reaches(found) or all(
            one.state == alerts.OFF for one in found):
        return Unheard()

    def of(state: str) -> tuple[str, ...]:
        return tuple(one.name for one in found if one.state == state)

    on = any(one.state in (alerts.ON, alerts.FAILING) for one in found)
    dropped = tuple(Dropped(one.name, _when(one.at)) for one in found if one.state == alerts.LOST)
    return Unheard(dropped, of(alerts.FAILING), on, not on,
                   PART if not able else None if secure else HTTP)


def _when(at: str | None) -> float | None:
    try:
        return datetime.fromisoformat(at).timestamp() if at else None
    except ValueError:
        return None


def paired(home: Path) -> bool:
    """Whether a device is paired: one that may be there counts, so that where the
    devices cannot be read nothing is taken for told that was not."""
    try:
        return bool(DeviceStore(home).devices())
    except (InvariantError, OSError):
        return True


def check(home: Path) -> tuple[str, bool] | None:
    """What doctor says of the alerts, and whether it warns; ``None`` with no paired
    device. It warns where nobody is reached and that is not what the user chose."""
    try:
        found = standings(home)
    except (InvariantError, OSError) as exc:
        return f"cannot be read: {exc}", True
    if not found:
        return None
    said = "; ".join(_SAYS[one.state].format(name=one.name, at=one.at or "time not kept",
                                             error=one.error) for one in found)
    why = unavailable()
    if why is not None:
        return f"{_NOBODY}: {why}", True
    if alerts.reaches(found):
        return said, False
    return (f"{_NOBODY}: {said}; {_TURN_ON}",
            any(one.state != alerts.OFF for one in found))


@dataclass(frozen=True)
class _Only:
    """The paired devices as the notifier asks for them, with ``device`` alone among them: a
    Decorator (``patterns.rst#gof.decorator``) over the store, which it asks and narrows."""

    store: DeviceStore
    device: str

    def devices(self) -> list[Device]:
        return [one for one in self.store.devices() if one.id == self.device]


class DeviceAlerts:
    """One device's alerts, for the app: the port ``AlertDesk`` of ``oracle/ownalerts``
    (an Adapter, ``patterns.rst#gof.adapter``) over the one book. It gives facts and words
    nothing. ``post`` is how a push service is reached."""

    def __init__(self, home: Path, post: Post) -> None:
        self.home = home
        self.post = post

    def can(self) -> bool:
        return unavailable() is None

    def key(self) -> str:
        return book(self.home).ensure_key()

    def stands(self, device: str) -> Mapping[str, Any]:
        return book(self.home).for_device(device)

    def on(self, device: str, sent: Mapping[str, Any], origin: str) -> None:
        book(self.home).subscribe(device, check_subscription(sent), origin)

    def off(self, device: str, endpoint: str | None) -> None:
        book(self.home).unsubscribe(device, endpoint)

    def test(self, device: str, says: str) -> bool:
        """By the notifier that sends every alert, handed this one device."""
        only = _Only(DeviceStore(self.home), device)
        try:
            PushNotifier(book(self.home), only, self.post).notify(
                Notification(title=ORACLE, message=says))
        except NotifyError:
            return False
        return True
