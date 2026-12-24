"""The Mac's last accepted values, and what is looser than them (ADR-045 I17).

The user's own file passes no landing, so a looser value there meets no check
of its own. The values the user said yes to are kept beside it, each with how:
signed, confirmed at the Mac, or found there when watching began. What is
looser than that, and nobody confirmed, is a problem with a sentence of its
own. It finds a change and does not prevent one: whoever may write one file
may write the other.

Values and their text, nothing else. Reading and writing the file, which only
its owner may read, is the caller's, a Repository
(``patterns.rst#enterprise.repository``) over :func:`parsed` and
:func:`written`. A file that is not whole accepts nothing: it is refused, never
read in part.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from . import settings
from .errors import ManifestError
from .settings import NO_FACTS, Facts

#: The file's name, beside the user's own settings.
FILE = "accepted.json"

#: How a value was accepted: with the passkey, by the typed confirmation at the
#: Mac, or as what stood there when watching began.
SIGNED, CONFIRMED, FIRST = "signed", "confirmed", "first"

_FIELDS = ("value", "how", "by", "when", "record")
_NOT_WHOLE = "the list of accepted values cannot be read"


@dataclass(frozen=True)
class Accepted:
    """One value the user said yes to (Value Object)."""

    key: str
    value: Any
    how: str
    when: str
    #: Who; ``None`` only for what stood there first.
    by: str | None = None
    #: The signed record, for a signed one.
    record: str | None = None

    def __post_init__(self) -> None:
        if (self.how not in (SIGNED, CONFIRMED, FIRST)
                or (self.how != FIRST and not self.by)
                or (self.how == SIGNED and not self.record)):
            raise ManifestError(f"{_NOT_WHOLE}: {self.key} does not say who accepted it, and how")


@dataclass(frozen=True)
class Ledger:
    """Every accepted value, by its key."""

    accepted: Mapping[str, Accepted] = field(default_factory=lambda: MappingProxyType({}))

    def with_(self, *accepted: Accepted) -> Ledger:
        """This one with later yeses in the place of those before."""
        return Ledger({**self.accepted, **{one.key: one for one in accepted}})


@dataclass(frozen=True)
class Unaccepted:
    """A value that is looser than the accepted one."""

    key: str
    #: The accepted value, or what holds where nobody set one.
    was: Any
    now: Any
    #: What is wrong, in one plain sentence.
    says: str
    #: What can go wrong with it, where it is dangerous (ruling 34).
    warning: str | None
    accepted: Accepted | None


# -- its text --------------------------------------------------------------------------


def parsed(text: str | None) -> Ledger | None:
    """The ledger ``text`` holds. ``None`` for no file: watching has not begun,
    and :func:`begun` takes what stands."""
    if text is None:
        return None
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise ManifestError(f"{_NOT_WHOLE}: {exc}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("accepted", {}), dict):
        raise ManifestError(_NOT_WHOLE)
    if raw.get("version") != 1:
        raise ManifestError(f"the list of accepted values is version {raw.get('version')}; "
                            f"this release understands version 1")
    if "accepted" not in raw:
        raise ManifestError(_NOT_WHOLE)
    found = {}
    for key, body in raw["accepted"].items():
        if not isinstance(body, dict) or set(body) != set(_FIELDS):
            raise ManifestError(f"{_NOT_WHOLE}: {key}")
        found[key] = Accepted(key=key, **body)
    return Ledger(found)


def written(ledger: Ledger) -> str:
    """The ledger as the text of its file, the same for the same one."""
    body = {key: {name: getattr(one, name) for name in _FIELDS}
            for key, one in sorted(ledger.accepted.items())}
    return json.dumps({"version": 1, "accepted": body}, indent=2, ensure_ascii=False) + "\n"


# -- what it says ------------------------------------------------------------------------


def begun(now: Mapping[str, Any], when: str) -> Ledger:
    """The first ledger: each locked setting as it stands."""
    return Ledger({key: Accepted(key=key, value=value, how=FIRST, when=when)
                   for key, value in now.items()
                   if settings.find(key).entry.lock in ("looser", "always")})


def unaccepted(ledger: Ledger, now: Mapping[str, Any], without: Mapping[str, Any] | None = None,
               facts: Facts = NO_FACTS) -> list[Unaccepted]:
    """What is looser than accepted, in the order the screen shows it.

    ``now`` holds the settings the user's file sets, each with the value that
    holds; ``without`` what would hold if the file did not set them, by the
    same keys, where that is not simply nothing set. A key that was never
    accepted, and one taken out again, are held to that.
    """
    without = without or {}
    found = []
    for key in dict.fromkeys([*ledger.accepted, *now]):
        if settings.catalogue().find(key) is None:
            continue
        accepted = ledger.accepted.get(key)
        was = accepted.value if accepted is not None else without.get(key)
        value = now[key] if key in now else without.get(key)
        if settings.locked(key, was, value, facts):
            found.append(Unaccepted(key, was, value, _says(key, was, value),
                                    settings.warning(key, was, value, facts), accepted))
    order = {entry.key: place for place, entry in enumerate(settings.catalogue())}
    return sorted(found, key=lambda one: order[settings.find(one.key).entry.key])


def _says(key: str, was: Any, now: Any) -> str:
    name = settings.find(key).name
    before, after = settings.in_words(key, was), settings.in_words(key, now)
    how = "was changed" if before == after else f"went from {before} to {after}"
    return f"{name} {how}, and nobody confirmed it."
