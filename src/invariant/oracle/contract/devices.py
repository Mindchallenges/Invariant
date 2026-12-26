"""The trusted devices, and what was always allowed from one (ADR-045 I19, I19B).

``/devices`` is the list. A :class:`DevicePlanning` gets a ``Planned``: one more asks for
the passkey, one less does not, and what follows its ``turn`` is the settings' own
routes. ``/devices/code?turn=`` has the link and the code once that is done, for the
device that began it alone and while they work.

A permission is asked about first (``/devices/permission?id=``), which gives the nonce
that takes it back. The list has none: it is read again and again, and each newer one
would end the one a sheet was opened with. How this device's alerts stand is
``/alerts``' to say (``alerts``).

This feature's fifth subject, so it has routes and no ``FEATURE``: ``settings`` joins
them into its one file.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Route
from .shared import Detail, Opens, Planned


@dataclass(frozen=True)
class TrustedDevice:
    """One device that may open Oracle. ``here`` says that it is the one that asks, and
    ``says`` when it was last here and since when it is trusted. ``leaves`` is what of it
    stays when it is removed, "The 1 permission it gave stays. You can remove it in the
    list.", or null."""

    id: str
    name: str
    here: bool
    says: str
    leaves: str | None


@dataclass(frozen=True)
class StandingPermission:
    """One line that was always allowed from a device. ``line`` is exact, ``project`` the
    project's name, and ``says`` where, from which device and when."""

    id: str
    line: str
    project: str
    says: str


@dataclass(frozen=True)
class Devices:
    """The trusted devices, this one first, and what belongs to them.

    ``permissions`` are the newest first, null where they cannot be read, and
    ``unlisted`` is the sentence under them, true in each case. ``signing`` says who can
    sign, in a few words, and ``signers`` what its row opens.
    """

    asked: str
    devices: tuple[TrustedDevice, ...]
    permissions: tuple[StandingPermission, ...] | None
    unlisted: str
    signing: str
    signers: Opens
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class DevicePlanning:
    """A device more, or one less. ``device`` is null for ``trust`` alone."""

    act: Literal["trust", "remove"]
    device: str | None


@dataclass(frozen=True)
class DeviceCode:
    """What a new device needs, for the device that asked for it alone.

    ``open`` while it works, with the ``link``, the ``code`` and when it ``ends``, in
    seconds since 1970. ``used`` once a device was trusted with it, and ``over`` once it
    ended without one: then the three are null. ``says`` is one sentence in every state.
    """

    state: Literal["open", "used", "over"]
    link: str | None
    code: str | None
    ends: float | None
    says: str


@dataclass(frozen=True)
class CodeStopping:
    """"Stop, trust nothing": the code of this turn ends at once."""

    turn: str


@dataclass(frozen=True)
class PermissionAsked:
    """A permission as it is asked about. ``nonce`` takes it back, once, within two
    minutes, and ends the one this device was given before."""

    permission: StandingPermission
    nonce: str


@dataclass(frozen=True)
class PermissionBack:
    """The yes to "Ask me again for this?"."""

    id: str
    nonce: str


GET_DEVICES = Route("GET", "/devices", answer=Devices)
POST_DEVICE_PLAN = Route("POST", "/devices/plan", answer=Planned, request=DevicePlanning)
GET_DEVICE_CODE = Route("GET", "/devices/code", answer=DeviceCode)
POST_DEVICE_CODE_STOP = Route("POST", "/devices/code/stop", answer=DeviceCode,
                              request=CodeStopping)
GET_PERMISSION = Route("GET", "/devices/permission", answer=PermissionAsked)
POST_PERMISSION_REMOVE = Route("POST", "/devices/permission/remove", answer=Devices,
                               request=PermissionBack)
ROUTES = (GET_DEVICES, POST_DEVICE_PLAN, GET_DEVICE_CODE, POST_DEVICE_CODE_STOP,
          GET_PERMISSION, POST_PERMISSION_REMOVE)
