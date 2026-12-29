"""How a project's settings stand, in words (ADR-045 I17, I18).

What the Settings screen and ``config show`` read: every setting with its
value, where the value comes from, and whose word it rests on. One project is
resolved once for all its rows. Nothing here writes.
"""

from __future__ import annotations

import datetime
import functools
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..core import settings
from ..core.accepted import CONFIRMED, FIRST, SIGNED, Ledger
from ..core.home import UserConfig
from ..core.manifest import Manifest
from ..core.plainwords import plain
from ..core.settings import Facts, Found
from ..core.settings_signed import confirmed_for, signed_for
from ..core.settings_walk import value_of
from ..core.settings_words import named
from ..core.signing import Signer
from ..core.steps import step_name

BY_HAND = "Changed by hand. Nobody’s word is written down for it."
FROM_THE_START = "It stood like this when watching began."

#: Where a value comes from, by how the label of its level begins, in words.
_SOURCES = (
    ("user:", "Your default on this Mac."), ("store:", "Set in its store."),
    ("repo:", "Set in this project."), ("adapter:", "Comes with the project’s language."),
    ("profile:", "Comes with how strict the project is."), ("env:", "Set for this one command."),
)
_SHIPPED = "Comes with invariant."
_ON_MAC = "Set on this Mac."


def day_words(day: datetime.date, today: datetime.date) -> str:
    """ "12 December", with the year where it is another one: how the settings, the house
    rules and the trusted devices say a day."""
    return f"{day.day} {day:%B}" + (f" {day.year}" if day.year != today.year else "")


@dataclass(frozen=True)
class Reading:
    """One setting as it stands."""

    key: str
    found: Found
    #: What it is called, in plain words and never by an id.
    title: str
    value: Any
    says: str
    source: str
    #: Does a level of the configuration set it, rather than what it ships with?
    is_set: bool


@dataclass(frozen=True)
class Standing:
    """A project's settings with the Mac's own, resolved once."""

    manifest: Manifest
    config: UserConfig
    facts: Facts
    signers: Sequence[Signer] = ()
    #: The project's identity, its log's records and the Mac's, as raw lines.
    identity: str = ""
    records: Sequence[Mapping[str, Any]] = ()
    mac_records: Sequence[Mapping[str, Any]] = ()
    ledger: Ledger | None = None
    today: datetime.date = field(default_factory=lambda: datetime.datetime.now().astimezone()
                                 .date())

    def rows(self) -> Iterator[Reading]:
        """Every setting, in the catalogue's order, a family by its parts."""
        for entry in settings.catalogue():
            if not entry.family:
                yield self.read(entry.key)
                continue
            base = value_of(self.manifest, settings.find(entry.base))
            parts = dict.fromkeys(entry.members)
            if entry.key.count("<") == 1:
                parts.update(dict.fromkeys(self._own_parts(entry.base, base)))
            for part in parts:
                yield self.read(f"{entry.base}.{part}")

    def _own_parts(self, base: str, held: Any) -> Iterator[str]:
        """The parts a project has that the catalogue has no words for: its own
        steps, a command of a further language."""
        for part, value in (held.items() if isinstance(held, Mapping) else ()):
            if isinstance(value, Mapping):
                yield from (f"{part}.{name}" for name in value)
            else:
                yield str(part)
        if base == "enforcement.rules":
            yield from (f"step.{name}" for name in self.manifest.get("steps") or {})

    def read(self, key: str) -> Reading:
        found = settings.find(key)
        mac = found.entry.on == "mac"
        value = self._macs(found) if mac else self._projects(found)
        source, is_set = self._source(found, value, mac)
        return Reading(key, found, self._title(found), value,
                       settings.in_words(key, value, self.facts), source, is_set)

    def _title(self, found: Found) -> str:
        """The setting's name. A part the catalogue has no words for is named by
        what the project says of it, so that two rows are never called the same."""
        if found.part is None or found.member is not None:
            return found.name
        step = step_name(found.part) if found.entry.base == "enforcement.rules" else None
        if step is not None:
            body = (self.manifest.get("steps") or {}).get(step)
            said = body.get("summary") if isinstance(body, Mapping) else None
            return str(said) if said and plain(str(said)) else (
                f"A checkpoint of this project: {named(step, False)}")
        if found.entry.key.count("<") == 2:
            language, _, job = found.part.partition(".")
            known = settings.find(f"{found.entry.base}.{job}")
            return f"{known.name}, for {named(language, True)}"
        return f"{found.entry.name}: {named(found.part, False)}"

    def _macs(self, found: Found) -> Any:
        node: Any = {"chain": self.config.chain, "signing": self.config.signing,
                     "repos": self.config.repos or None,
                     "store_naming": self.config.store_naming}
        for step in found.way:
            node = node.get(step) if isinstance(node, Mapping) else None
        return node or None if isinstance(node, (list, Mapping)) else node

    def _projects(self, found: Found) -> Any:
        value = value_of(self.manifest, found)
        if value is None and found.entry.base == "enforcement.rules" and found.part:
            return self.manifest.rule_level(found.part).value
        return value

    def _source(self, found: Found, value: Any, mac: bool) -> tuple[str, bool]:
        if mac:
            return (_SHIPPED, False) if value is None else (_ON_MAC, True)
        labels = self._labels.get(".".join(found.way), ())
        label = next((one for one in labels if one.startswith(("repo:", "store:"))),
                     next((one for one in labels if one.startswith("user:")),
                          labels[0] if labels else ""))
        said = next((words for start, words in _SOURCES if label.startswith(start)), _SHIPPED)
        return said, label.startswith(("user:", "store:", "repo:"))

    @functools.cached_property
    def _labels(self) -> Mapping[str, Sequence[str]]:
        """Where each value of the configuration came from, by its key and by every key above
        it, in the order of the configuration."""
        found: dict[str, list[str]] = {}
        for key, label in self.manifest.provenance.items():
            steps = key.split(".")
            for depth in range(1, len(steps) + 1):
                found.setdefault(".".join(steps[:depth]), []).append(label)
        return found

    # -- whose word it rests on -----------------------------------------------------

    def allowed(self, reading: Reading, below: Any = None) -> str | None:
        """Whose word a value rests on, ``None`` where it needs nobody's.

        ``below`` is what would hold if nobody had set it: a value that is
        looser than that, with no word kept for it, was changed by hand.
        """
        if not reading.is_set or reading.found.entry.lock in ("free", "none"):
            return None
        key, value = reading.key, reading.value
        mac = reading.found.entry.on == "mac"
        record, _ = signed_for(self.mac_records if mac else self.records, self.signers,
                               "this Mac" if mac else self.identity, key, value)
        if record is not None:
            return f"Signed by {record.who} on {self._day_of(record.when)}."
        said = self._accepted(key, value) if mac else self._ruled(reading)
        if said is not None:
            return said
        if reading.found.entry.lock == "looser" and settings.compare(
                key, below, value, self.facts).looser:
            return BY_HAND
        return None

    def _accepted(self, key: str, value: Any) -> str | None:
        one = self.ledger.accepted.get(key) if self.ledger is not None else None
        if one is None or settings.canonical(one.value) != settings.canonical(value):
            return None
        if one.how == FIRST:
            return FROM_THE_START
        verb = {SIGNED: "Signed by", CONFIRMED: "Confirmed at the Mac by"}[one.how]
        return f"{verb} {one.by} on {self._day(one.when)}."

    def _ruled(self, reading: Reading) -> str | None:
        ruled = (self.manifest.data.get("enforcement") or {}).get("rulings") or {}
        ruling = confirmed_for(ruled, reading.key, reading.value)
        if ruling is None:
            own = {"enforcement.rules": reading.found.part, "enforcement.profile": "profile"}
            ruling = ruled.get(own.get(reading.found.entry.base))
        if not isinstance(ruling, Mapping):
            return None
        verb = "Signed by" if ruling.get("signed") else "Confirmed at the Mac by"
        return f"{verb} {ruling['by']} on {self._day(str(ruling['date']))}."

    def _day_of(self, at: int) -> str:
        return self._said(datetime.datetime.fromtimestamp(at).astimezone().date())

    def _day(self, date: str) -> str:
        try:
            return self._said(datetime.date.fromisoformat(date))
        except ValueError:
            return date

    def _said(self, day: datetime.date) -> str:
        return day_words(day, self.today)
