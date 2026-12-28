"""The alerts of the device that asks, for the app (ADR-045 I18B).

Part of the feature ``oracle-settings``. One device decides for itself alone,
so nothing here needs a passkey or names another device. The book of
subscriptions, the key and the sending are the host's, asked through
:class:`AlertDesk`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from http import HTTPStatus
from typing import Any, Protocol

from ..core.errors import InvariantError
from .contract import alerts as contract
from .routes import Answer, Call, Data, Endpoint, Refused

ON, OFF = "On", "Off"

ARE_ON = "They are on."
ARE_OFF = "They are off."
NOT_ARRIVED = "They are on, but the last one did not arrive."
#: And why, as far as the Mac wrote it down: a service's own answer, or what stood in the way.
WRITTEN_DOWN = "What the Mac wrote down: “{why}”."
NOT_SENDING = "They are on, but this Mac can send none now."
LOST = "They were lost: this device was dropped by the service that brings them."

NO_SECURE = "This page has no secure connection, so alerts cannot be turned on from here."
NO_PART = ("This Mac cannot send alerts: a part they need is missing there. To see which, run on the Mac: "
           "invariant doctor.")
UNREAD = ("What the Mac keeps of the alerts cannot be read. To see why, run on the Mac: invariant "
          "doctor.")
NOT_TAKEN = ("The Mac cannot send alerts to this browser: it does not know the service that "
             "would bring them. Nothing was changed.")

#: What a test says on the device, and why one did not go.
TEST = "This is the test you asked for. Your calls come here."
NOTHING_SENT = "They are off, so nothing was sent."
DROPPED = "It did not go, since this device was dropped. Turn them on again."
NOT_DELIVERED = ("It did not go: the service that brings the alerts did not take it or could not "
                 "be reached. Try again in a minute.")


class AlertDesk(Protocol):
    """What is asked of the Mac about one device's alerts: an Adapter's port
    (``patterns.rst#gof.adapter``) that ``cli/alerts_wiring`` fills. It gives facts, and
    what is said of them is said here. ``device`` is the device's id. What the Mac keeps of them and cannot read or takes from nobody raises
    :class:`~invariant.core.errors.InvariantError`, whose text is not for a person."""

    def can(self) -> bool:
        """Whether this Mac has what it needs to send any."""

    def key(self) -> str:
        """What a browser subscribes with."""

    def stands(self, device: str) -> Mapping[str, Any]:
        """``on``; ``error``, why the last one did not arrive, or ``None``; and ``lost``,
        whether the service that brings them dropped the device."""

    def on(self, device: str, sent: Mapping[str, Any], origin: str) -> None:
        """Keep a browser's subscription, ``{"endpoint", "keys": {"p256dh", "auth"}}``.
        ``origin`` is the page's, which the service is given as the contact."""

    def off(self, device: str, endpoint: str | None) -> None:
        """Drop one subscription, or all the device has."""

    def test(self, device: str, says: str) -> bool:
        """Send one alert that ``says`` this to this device alone, and whether it went.
        Where it did not, how the device stands may be another by it."""


class OwnAlerts:
    """How the alerts stand on the device that asks, on, off, and a test."""

    def __init__(self, desk: AlertDesk) -> None:
        self._desk = desk

    def endpoints(self) -> tuple[Endpoint, ...]:
        return (Endpoint(contract.GET_ALERTS, self._show),
                Endpoint(contract.POST_ALERTS, self._on),
                Endpoint(contract.POST_ALERTS_OFF, self._off),
                Endpoint(contract.POST_ALERTS_TEST, self._test))

    def row(self, device: str) -> str | None:
        """What their row says, or ``None`` where it cannot be told."""
        try:
            return ON if self._desk.stands(device)["on"] else OFF
        except (InvariantError, OSError):
            return None

    # -- the routes --------------------------------------------------------------------

    def _show(self, call: Call) -> Answer:
        return self._read(lambda: Data(self._alerts(call)))

    def _on(self, call: Call) -> Answer:
        sent: contract.Subscription = call.request

        def on() -> Answer:
            # Read first, so that what is refused below is what the browser gave.
            why = self._alerts(call).why_not
            if why is not None:
                return Refused(HTTPStatus.CONFLICT, why)
            try:
                self._desk.on(call.device.id, {
                    "endpoint": sent.endpoint,
                    "keys": {"p256dh": sent.p256dh, "auth": sent.auth}}, f"https://{call.rp_id}")
            except InvariantError:
                return Refused(HTTPStatus.CONFLICT, NOT_TAKEN)
            return Data(self._alerts(call))

        return self._read(on)

    def _off(self, call: Call) -> Answer:
        """Whatever else does not work here, they can be turned off."""
        sent: contract.AlertsOff = call.request

        def off() -> Answer:
            self._desk.off(call.device.id, sent.endpoint)
            return Data(self._alerts(call))

        return self._read(off)

    def _test(self, call: Call) -> Answer:
        def test() -> Answer:
            why = self._untested(call.device.id)
            return Data(self._alerts(call)) if why is None else Refused(HTTPStatus.CONFLICT, why)

        return self._read(test)

    def _untested(self, device: str) -> str | None:
        """Send the test: why it did not go, or ``None``."""
        if not self._desk.stands(device)["on"]:
            return NOTHING_SENT
        if not self._desk.can():
            return NO_PART
        if self._desk.test(device, TEST):
            return None
        stands = self._desk.stands(device)
        if stands["on"]:
            return NOT_DELIVERED
        return DROPPED if stands["lost"] else NOTHING_SENT

    # -- how they stand ----------------------------------------------------------------

    @staticmethod
    def _read(answer: Callable[[], Answer]) -> Answer:
        """The answer, or that what the Mac keeps cannot be read."""
        try:
            return answer()
        except (InvariantError, OSError):
            return Refused(HTTPStatus.CONFLICT, UNREAD)

    def _alerts(self, call: Call) -> contract.Alerts:
        stands = self._desk.stands(call.device.id)
        can = self._desk.can()
        why = NO_SECURE if call.rp_id is None else None if can else NO_PART
        return contract.Alerts(
            on=bool(stands["on"]), can=why is None, why_not=why,
            key=self._desk.key() if why is None else None, says=_says(stands, can))


def _says(stands: Mapping[str, Any], can: bool) -> str:
    if stands["on"] and not can:
        return NOT_SENDING
    if stands["on"]:
        why = " ".join(str(stands.get("error") or "").split()).rstrip(".")
        return f"{NOT_ARRIVED} {WRITTEN_DOWN.format(why=why)}" if why else ARE_ON
    return LOST if stands.get("lost") else ARE_OFF
