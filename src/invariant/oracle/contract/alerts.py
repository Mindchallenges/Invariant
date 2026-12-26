"""The alerts of the device that asks (ADR-045 I18B).

What the Mac knows of them: whether it sends them here, whether it could, and
what a browser subscribes with. Whether the browser allows them only the
browser knows, so the app says that. No passkey: a device decides for itself.

The settings' third subject, so it has routes and no ``FEATURE``: ``settings``
joins them into its one file.
"""

from __future__ import annotations

from dataclasses import dataclass

from .core import Route


@dataclass(frozen=True)
class Alerts:
    """The alerts of the device that asks, and of no other.

    ``on`` says that the Mac sends them here. ``can`` says whether they can be
    turned on from this page now, ``why_not`` why not, or null. ``key`` is what
    the browser subscribes with, null where ``can`` is false. ``says`` is how
    they stand, in one sentence; what only the browser knows it does not say.
    """

    on: bool
    can: bool
    why_not: str | None
    key: str | None
    says: str


@dataclass(frozen=True)
class Subscription:
    """What the browser gave for its alerts, the last two as base64url text."""

    endpoint: str
    p256dh: str
    auth: str


@dataclass(frozen=True)
class AlertsOff:
    """No more alerts for this device: of the one subscription ``endpoint``
    names, or of all it has where that is null."""

    endpoint: str | None


GET_ALERTS = Route("GET", "/alerts", answer=Alerts)
POST_ALERTS = Route("POST", "/alerts", answer=Alerts, request=Subscription)
POST_ALERTS_OFF = Route("POST", "/alerts/off", answer=Alerts, request=AlertsOff)
POST_ALERTS_TEST = Route("POST", "/alerts/test", answer=Alerts)
ROUTES = (GET_ALERTS, POST_ALERTS, POST_ALERTS_OFF, POST_ALERTS_TEST)
