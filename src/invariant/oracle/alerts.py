"""How each paired device stands with alerts, and why a subscription ended (BUG_237).

A device gets alerts through its push subscriptions (``oracle/push``). One can
end without its user knowing, so "no subscription" says too little: this module
tells apart a device that lost its alerts, one whose user turned them off, and
one nothing is known of. The page, doctor and the check on an agent's question
all read :func:`standings`, so they cannot disagree on whether the user is
reached.

Values and two functions over them; it reads no file and names no endpoint and
no key. What the page says of it is ``oracle/panel``'s.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

# -- why a subscription ended -----------------------------------------------------------

#: The push service answered that it is gone.
GONE = "gone"
#: The user turned alerts off on the device.
TURNED_OFF = "off"
#: The device was removed.
REVOKED = "revoked"
#: The same browser subscribed again as another device: it was paired anew.
MOVED = "moved"
#: The device had as many as it may, and this was the oldest.
FULL = "full"


@dataclass(frozen=True)
class Ended:
    """One subscription that ended (``patterns.rst#domain.value-object``): whose, why,
    how many the device has ``left``, and the push service's answer where it gave one."""

    device: str
    why: str
    left: int
    status: int | None = None


# -- how a device stands ------------------------------------------------------------------

#: It gets alerts: its last one arrived, or none was sent yet.
ON = "on"
#: They are on, and the last one did not arrive.
FAILING = "failing"
#: The push service ended them.
LOST = "lost"
#: The user turned them off.
OFF = "off"
#: Its browser was paired anew, as another device, and took them along.
MOVED_ON = "moved"
#: It has none, and nothing is known of any it had.
NEVER = "never"

#: What a device with none left stands at, by why its last one ended.
_AFTER = {GONE: LOST, TURNED_OFF: OFF, MOVED: MOVED_ON}


@dataclass(frozen=True)
class Standing:
    """How one paired device stands (``patterns.rst#domain.value-object``)."""

    name: str
    state: str
    #: When it came to stand so, where that is known, and what failed.
    at: str | None = None
    error: str | None = None


def standings(names: Mapping[str, str], subscriptions: Iterable[Mapping[str, Any]],
              ended: Mapping[str, Any]) -> tuple[Standing, ...]:
    """How each device of ``names`` (its id to its name) stands, from every
    subscription there is and from why each device's last one ``ended``."""
    held: dict[str, list[Mapping[str, Any]]] = {}
    for row in subscriptions:
        held.setdefault(str(row.get("device")), []).append(row)
    return tuple(_standing(name, held.get(device) or [], ended.get(device))
                 for device, name in names.items())


def _standing(name: str, rows: list[Mapping[str, Any]], note: Any) -> Standing:
    if any(not row.get("last_error") for row in rows):
        return Standing(name, ON)
    if rows:
        return Standing(name, FAILING, rows[-1].get("last_error_at"), rows[-1]["last_error"])
    note = note if isinstance(note, Mapping) else {}
    return Standing(name, _AFTER.get(note.get("why"), NEVER), note.get("at"))


def reaches(found: Iterable[Standing]) -> bool:
    """Whether an alert reaches the user on one of these devices."""
    return any(one.state == ON for one in found)
