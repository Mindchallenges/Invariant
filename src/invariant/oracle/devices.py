"""The devices paired with the oracle's web page, and how one gets paired.

The web page (``oracle/web``) is reachable only over the person's tailnet, and
that network is the first gate. This module is the second (ADR-008 D3): each
device holds a long-lived token, and a request without a valid one gets
nothing.

* **Pairing.** ``invariant oracle web pair`` on the Mac issues a one-time
  code. It is short enough to type, lives a few minutes, and is spent by the
  first redeem. Too many wrong codes in a row cancel every pending code.
* **Tokens.** Redeeming a code mints a 256-bit token that the device keeps as
  a cookie. The store keeps only its SHA-256, so the file cannot be replayed
  as a credential. A token is that random, so a fast hash is enough; the
  code's hash is weaker, which is why a code is single-use and short-lived.
* **Revoking** one device removes its hash and leaves the others alone.
* **Its name** is the one ``pair --name`` gave, else what its browser says it is when it
  uses the code, with a number for a second one (ADR-045 I19B). Nothing is allowed or
  refused by it.
* **Its code.** A code has an id beside it, which is no secret, and the device that used
  it keeps that id: so whoever asked for the code learns that it was used, or ends it.
* **When it was last here** is a note, written every ten minutes at most; where it cannot
  be written, nothing else is lost.
* **Its passkeys.** With a device stand the ids of the passkeys it made or signed
  with, and when it signed last (ADR-045 I13), so that a passkey can go by the
  name of the device that has it. They open nothing.

The store is ``<oracle home>/web/devices.json``. It is a source of truth, not
derived state, so it lives outside the watcher's ``oracle/`` directory, which
is safe to delete. Like the project index it refuses a newer version and a
malformed shape instead of rewriting them, keeps keys it does not know, and
is written under the home's lock. It is readable by its owner only, from
the moment it is created: ``web/`` is made ``0700`` and each write's temporary
file ``0600`` before a byte goes into it.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..core.errors import InvariantError, StateError, UsageError
from .home import PRIVATE_FILE_MODE, private_dir
from .index import HomeStore

DEVICES_FILE = "web/devices.json"
VERSION = 1

#: The cookie a paired browser sends.
COOKIE_NAME = "invariant_oracle"

#: How long a pairing code lives unless ``pair --ttl`` says otherwise.
PAIRING_TTL = 300.0

#: Wrong codes in a row that cancel every pending code.
MAX_FAILED_REDEEMS = 10

#: How long a device's last visit stays as it was noted.
SEEN_EVERY = 600.0

#: What a browser's own words about itself say the device is, the first that fits: an
#: iPhone's speak of a Mac too, and an Android device's of Linux.
_SAYS_IT_IS = (("iphone", "iPhone"), ("ipad", "iPad"), ("android", "Android device"),
               ("windows", "Windows computer"), ("macintosh", "Mac"), ("linux", "Linux computer"))

#: Crockford-style: no 0/O, no 1/I, so a code read off a screen is typed right.
CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
#: 10 characters of 32 is 50 bits.
CODE_LENGTH = 10

#: Bytes of entropy in a device token.
TOKEN_BYTES = 32

#: A token longer than this is not one of ours, and is not hashed.
MAX_TOKEN_LENGTH = 128


class PairingError(InvariantError):
    """A pairing code that is unknown, spent or expired."""


@dataclass(frozen=True)
class Pairing:
    """A code just issued. Only ``pair`` ever sees ``code`` in the clear; ``id`` names it
    to everybody else. ``name`` is ``None`` where its device is to say what it is."""

    id: str
    code: str
    name: str | None
    expires: float


@dataclass(frozen=True)
class HeldKey:
    """A passkey a device made or signed with (a value): its id, and when that
    device signed with it last, or ``None``."""

    id: str
    used: float | None


@dataclass(frozen=True)
class Device:
    """One paired device. The token's hash never leaves the store."""

    id: str
    name: str
    paired: str
    keys: tuple[HeldKey, ...] = ()
    #: The id of the code it used, ``None`` for one from before codes had any.
    pairing: str | None = None
    #: When it was last here, in seconds since 1970, ``None`` where that was never noted.
    seen: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "paired": self.paired, "seen": self.seen}


def _hash(secret: str) -> str:
    return "sha256:" + hashlib.sha256(secret.encode("utf-8")).hexdigest()


def normalise_code(code: str) -> str:
    """Upper case, without the spaces and dashes a person types between groups."""
    return "".join(ch for ch in code.upper() if ch.isalnum())


def display_code(code: str) -> str:
    """The code as it is shown and linked: two groups of five, ``AVR7Y-TBRDE``."""
    return f"{code[:5]}-{code[5:]}"


def said_of(agent: str) -> str:
    """What a browser says its device is, "iPhone", else "Device"."""
    words = agent.lower()
    return next((name for word, name in _SAYS_IT_IS if word in words), "Device")


def _numbered(name: str, taken: set[str]) -> str:
    """``name``, or "iPhone 2" where a device has it already."""
    if name not in taken:
        return name
    number = 2
    while f"{name} {number}" in taken:
        number += 1
    return f"{name} {number}"


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


class DeviceStore:
    """``<home>/web/devices.json``: paired devices and pending codes."""

    def __init__(
        self,
        home: Path,
        clock: Callable[[], float] = time.time,
        token: Callable[[int], str] = secrets.token_urlsafe,
    ) -> None:
        self.home = Path(home)
        self.store = HomeStore(self.home, mode=PRIVATE_FILE_MODE)
        self.clock = clock
        self.token = token
        #: When each device's visit was last tried to be noted, so that a store that
        #: cannot be written is not asked at every request.
        self._noted: dict[str, float] = {}

    # -- reads -----------------------------------------------------------

    def _document(self) -> dict[str, Any]:
        return _checked(self.store.read(DEVICES_FILE, {}))

    def devices(self) -> list[Device]:
        return [_device(row) for row in self._document().get("devices", [])]

    def pending(self) -> int:
        now = self.clock()
        return sum(1 for p in self._document().get("pairings", []) if p.get("expires", 0) > now)

    def is_open(self, pairing: str) -> bool:
        """Whether the code with this id can still be used."""
        now = self.clock()
        return any(_is(p.get("id"), pairing) and p.get("expires", 0) > now
                   for p in self._document().get("pairings", []))

    def trusted_with(self, pairing: str) -> Device | None:
        """The device that used the code with this id, while it is paired."""
        return next((one for one in self.devices() if _is(one.pairing, pairing)), None)

    def verify(self, token: str | None) -> Device | None:
        """The device ``token`` belongs to, else ``None``.

        Fails closed: a store that cannot be read verifies nobody, so a broken
        file locks every device out rather than letting one in.
        """
        if not token or len(token) > MAX_TOKEN_LENGTH:
            return None
        try:
            rows = self._document().get("devices", [])
        except StateError:
            return None
        wanted = _hash(token)
        found = None
        for row in rows:
            # Compare against every row, so the time taken says nothing.
            if hmac.compare_digest(str(row.get("hash", "")), wanted):
                found = row
        return _device(found) if found is not None else None

    # -- writes ----------------------------------------------------------

    def _locked(self):
        private_dir((self.home / DEVICES_FILE).parent)
        return self.store.locked(DEVICES_FILE, {"version": VERSION})

    def issue(self, name: str | None = None, ttl: float = PAIRING_TTL) -> Pairing:
        """A new one-time code, for a device to be called ``name``, else what it says
        it is."""
        name = checked_wish(name, ttl)
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        ident = secrets.token_hex(8)
        now = self.clock()
        with self._locked() as document:
            _checked(document)
            pairings = _live(document, now)
            pairings.append({"id": ident, "hash": _hash(code), "name": name,
                             "expires": now + ttl})
        return Pairing(id=ident, code=code, name=name, expires=now + ttl)

    def stop(self, pairing: str) -> None:
        """End the code with this id and no other. One that is over is no mistake."""
        if not self.is_open(pairing):
            return
        with self._locked() as document:
            _checked(document)
            pairings = _live(document, self.clock())
            pairings[:] = [p for p in pairings if not _is(p.get("id"), pairing)]

    def redeem(self, code: str, agent: str = "") -> tuple[Device, str]:
        """Spend ``code``: a new device, and the token it is the only holder of.
        ``agent`` is what its browser says of itself, for its name alone."""
        wanted = _hash(normalise_code(code))
        now = self.clock()
        outcome: dict[str, Any] = {}
        with self._locked() as document:
            _checked(document)
            pairings = _live(document, now)
            match = next(
                (p for p in pairings if hmac.compare_digest(str(p.get("hash", "")), wanted)),
                None,
            )
            if match is None or not normalise_code(code):
                failed = int(document.get("failed", 0)) + 1
                document["failed"] = failed
                if failed >= MAX_FAILED_REDEEMS:
                    pairings.clear()
                    document["failed"] = 0
                outcome["error"] = (
                    "that pairing code is not valid: it is wrong, already used, or "
                    "expired. Run 'invariant oracle web pair' on the Mac for a new one"
                )
            else:
                pairings.remove(match)
                document["failed"] = 0
                devices = document.setdefault("devices", [])
                taken = {row.get("id") for row in devices}
                device_id = secrets.token_hex(4)
                while device_id in taken:
                    device_id = secrets.token_hex(4)
                token = self.token(TOKEN_BYTES)
                name = match.get("name") or _numbered(
                    said_of(agent), {str(row.get("name")) for row in devices})
                row = {"id": device_id, "name": name, "hash": _hash(token), "paired": _iso(now)}
                if match.get("id"):
                    row["pairing"] = match["id"]
                devices.append(row)
                outcome["device"], outcome["token"] = _device(row), token
        if "error" in outcome:
            raise PairingError(outcome["error"])
        return outcome["device"], outcome["token"]

    def here(self, device: Device) -> None:
        """Note that ``device`` is here, every :data:`SEEN_EVERY` at most. It is a note:
        where it cannot be written, whoever asked is answered all the same."""
        now = self.clock()
        last = max(device.seen or 0.0, self._noted.get(device.id, 0.0))
        if last and abs(now - last) < SEEN_EVERY:
            return
        self._noted[device.id] = now
        try:
            with self._locked() as document:
                for row in _checked(document).get("devices", []):
                    if row.get("id") == device.id:
                        row["seen"] = now
        except (InvariantError, OSError):
            pass

    def keep_key(self, device_id: str, key_id: str, used: float | None) -> None:
        """Remember that a device has the passkey ``key_id``: it signed with it at
        ``used``, or only made it where that is ``None``. One that is no longer
        paired has nothing to remember it with."""
        if not any(device.id == device_id for device in self.devices()):
            return
        with self._locked() as document:
            for row in _checked(document).get("devices", []):
                if row.get("id") == device_id:
                    kept = {key.id: key.used for key in _held(row)}
                    kept[key_id] = kept.get(key_id) if used is None else used
                    row["keys"] = kept

    def revoke(self, device_id: str) -> Device:
        """Forget one device. Its token stops working at its next request."""
        removed: list[dict[str, Any]] = []
        if not self.store.exists(DEVICES_FILE):
            raise UsageError(f"no paired device has the id {device_id!r}")
        with self._locked() as document:
            devices = _checked(document).get("devices", [])
            removed = [row for row in devices if row.get("id") == device_id]
            for row in removed:
                devices.remove(row)
        if not removed:
            raise UsageError(
                f"no paired device has the id {device_id!r}; "
                f"'invariant oracle web devices' lists them"
            )
        return _device(removed[0])


def checked_wish(name: str | None, ttl: float) -> str | None:
    """The name a code is asked for with, without the space round it; refused where it is
    blank, or the code would not live."""
    if not ttl > 0:
        raise UsageError(f"a pairing code must live a positive time, not {ttl:g}s")
    if name is None:
        return None
    if not name.strip():
        raise UsageError("a device needs a name")
    return name.strip()


def _is(ident: Any, wanted: str) -> bool:
    """Whether a kept id is the one asked for; a code from before has none."""
    return bool(ident) and ident == wanted


def _live(document: dict[str, Any], now: float) -> list[dict[str, Any]]:
    """The pending codes, with the expired ones dropped in place."""
    pairings = document.setdefault("pairings", [])
    pairings[:] = [p for p in pairings if p.get("expires", 0) > now]
    return pairings


def _device(row: dict[str, Any]) -> Device:
    return Device(id=str(row.get("id", "")), name=str(row.get("name", "")),
                  paired=str(row.get("paired", "")), keys=_held(row),
                  pairing=str(row["pairing"]) if row.get("pairing") else None,
                  seen=_time(row.get("seen")))


def _time(kept: Any) -> float | None:
    """A time as it is kept, ``None`` for anything else."""
    return (float(kept) if isinstance(kept, (int, float)) and not isinstance(kept, bool)
            else None)


def _held(row: dict[str, Any]) -> tuple[HeldKey, ...]:
    """A row's passkeys. They only name a device, so a shape this build does not
    know says none of them and locks nobody out."""
    kept = row.get("keys")
    if not isinstance(kept, dict):
        return ()
    return tuple(HeldKey(str(key), _time(used)) for key, used in kept.items())


def _checked(document: Any) -> dict[str, Any]:
    """The stored document, or a refusal of any shape this build cannot read."""
    if not isinstance(document, dict):
        raise StateError(f"{DEVICES_FILE} is not a JSON object; inspect or remove it")
    version = document.get("version", VERSION)
    if version != VERSION:
        raise StateError(
            f"{DEVICES_FILE} is version {version}, and this build reads version "
            f"{VERSION}; upgrade invariant rather than rewrite it"
        )
    for key in ("devices", "pairings"):
        rows = document.get(key, [])
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise StateError(f"{DEVICES_FILE} has a malformed {key} list; inspect or remove it")
    return document
