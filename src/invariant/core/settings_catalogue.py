"""The catalogue of settings: what each entry says, loaded and checked once.

ADR-045 D5, I16. ``data/settings/catalogue.yaml`` describes every key the
configuration accepts: its name and one sentence in plain words, its group,
the shape of its value, the words of its choices, which way is looser and its
lock. This module reads it into values and refuses a file that is not whole,
naming the entry, as ``core/questionnaire`` does for its own catalogue: a
setting with no lock, or an order nobody knows, would be a hole in the lock
rather than a missing word.

It answers one of ``core/settings``' four questions, which entry a key has
(:meth:`Catalogue.find`). How two values compare is ``core/settings_orders``',
and how one reads ``core/settings_words``'. It reads no project.
"""

from __future__ import annotations

import functools
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

import yaml

from . import onelook, yamlread
from .errors import ManifestError
from .manifest import DATA_DIR

#: The shipped catalogue.
CATALOGUE = DATA_DIR / "settings" / "catalogue.yaml"

#: Where a setting is written: a project's own level, or the user's file on
#: this Mac.
PLACES = ("project", "mac")
#: The shapes a value may have.
SHAPES = ("choice", "number", "hours", "switch", "list", "mapping", "text")
#: The orders: which way is looser. ``core/settings_orders`` compares each.
ORDERS = ("list", "level", "profile", "lane", "higher", "lower", "adding", "removing",
          "ladder", "span", "none")
#: The ladders the order ``ladder`` climbs.
LADDERS = ("models", "signing_line", "efforts", "tiers")
#: The locks (D5), and ``none`` for what is shown and never set (D8).
LOCKS = ("free", "looser", "always", "none")
#: What a number counts. ``core/settings_words`` words each.
UNITS = ("count", "more", "percent", "second", "minute", "hour", "day", "every_day",
         "line", "character", "gigabyte")
#: What a number of seconds may be typed and shown in, with how many each has.
SECONDS: Mapping[str, int] = {"second": 1, "minute": 60, "hour": 3600}

_TOP_KEYS = ("version", "groups", "settings")
_ENTRY_KEYS = ("key", "name", "says", "group", "on", "shape", "choices", "unit", "typed_in",
               "named", "proper", "unset",
               "order", "ladder", "lock", "warns", "first", "changed_by", "moves",
               "members")
_CHOICE_KEYS = ("value", "says", "warns")
_UNSET_KEYS = ("says", "which", "is", "warns")
_MEMBER_KEYS = ("name", "says", "first")

#: The shapes each order can compare.
_ORDERED_SHAPES: Mapping[str, tuple[str, ...]] = {
    "list": ("choice", "switch"),
    "level": ("choice",),
    "profile": ("choice",),
    "lane": ("choice",),
    "higher": ("number",),
    "lower": ("number",),
    "adding": ("list", "mapping", "text"),
    "removing": ("list", "mapping", "text"),
    "ladder": ("text", "choice"),
    "span": ("hours",),
    "none": SHAPES,
}

#: What "nothing set" can be under each order: a list has no end, a number is
#: never empty.
_ENDS = ("loosest", "safest", "default")
_ORDERED_UNSET: Mapping[str, tuple[str, ...]] = {
    "list": _ENDS, "level": _ENDS, "higher": _ENDS, "lower": _ENDS, "span": _ENDS,
    "adding": ("empty", "default"), "removing": ("empty", "default"),
    "profile": ("default",), "lane": ("default",), "ladder": ("default",),
}


@dataclass(frozen=True)
class Choice:
    """One value a setting may take, and what the user reads for it."""

    value: Any
    says: str
    #: What can go wrong with this one, where it is dangerous (ruling 34).
    warns: str | None = None


@dataclass(frozen=True)
class Unset:
    """What "nothing set" means: in words, and for the order."""

    says: str
    #: What stands behind the value that holds then, where it is known: "the
    #: usual one" makes "Opus, the usual one" of it.
    which: str | None = None
    #: ``loosest``, ``safest`` or ``empty``; ``default`` for some value, which
    #: the module that owns the key says, or the caller; ``None`` where the
    #: setting has no order.
    means: str | None = None
    #: What can go wrong with nothing set, where that is dangerous.
    warns: str | None = None


@dataclass(frozen=True)
class Member:
    """A part of a family that has words of its own."""

    name: str
    says: str
    first: bool = False


@dataclass(frozen=True)
class Entry:
    """One setting as the catalogue describes it (I16)."""

    key: str
    name: str
    says: str
    group: str
    shape: str
    order: str
    lock: str
    on: str = "project"
    choices: tuple[Choice, ...] = ()
    unit: str | None = None
    #: What a number of seconds is typed in, where a person thinks in more.
    typed_in: str | None = None
    #: Its values are names a program uses, which read as words with a capital.
    named: bool = False
    #: The words of its choices are proper names, big inside a sentence too.
    proper: bool = False
    unset: Unset | None = None
    ladder: str | None = None
    #: What can go wrong with any change that asks, where all are dangerous.
    warns: str | None = None
    first: bool = False
    changed_by: str | None = None
    #: Its files lie where it says and no command moves them: a person does,
    #: at the Mac, before the value is changed.
    moves: bool = False
    members: Mapping[str, Member] = field(default_factory=lambda: MappingProxyType({}))

    @property
    def family(self) -> bool:
        """Is this one entry for every key under :attr:`base`?"""
        return self.key.endswith(">")

    @property
    def base(self) -> str:
        """The key without its named parts: ``enforcement.rules`` for
        ``enforcement.rules.<check>``. A plain entry's is its key."""
        return self.key.split(".<", 1)[0]

    @property
    def settable(self) -> bool:
        """Is it a setting at all? A record, and the file's own version, are
        shown and never set (D8)."""
        return self.lock != "none"

    def choice(self, value: Any) -> Choice | None:
        """The choice ``value`` is, by its type too: ``1`` is not ``true``."""
        return next((c for c in self.choices
                     if type(c.value) is type(value) and c.value == value), None)


@dataclass(frozen=True)
class Found:
    """The entry a key has, and which part of it the key names.

    ``part`` is what stands in a family's named part (``test.all_pass``), or
    the way below a mapping's own key; ``None`` where the key is the entry's
    own. ``member`` holds the part's words where the catalogue has them; a
    part it does not know, such as a project's own step, keeps the family's,
    and the caller, who can ask it, puts its own title beside them.
    """

    key: str
    entry: Entry
    part: str | None = None
    member: Member | None = None

    @property
    def way(self) -> tuple[str, ...]:
        """The steps to it in a configuration, a check's own name one of them,
        dot and all."""
        base = tuple(self.entry.base.split("."))
        if self.part is None:
            return base
        named = self.entry.key.count("<")
        return (*base, *(self.part.split(".", named - 1) if named else self.part.split(".")))

    @property
    def name(self) -> str:
        return (self.member or self.entry).name

    @property
    def says(self) -> str:
        return (self.member or self.entry).says

    @property
    def first(self) -> bool:
        """Does its row stand on the board, not behind "<n> more"?"""
        return (self.member or self.entry).first


@dataclass(frozen=True)
class Catalogue:
    """Every setting, in the order the screen shows them, by group."""

    #: Group id -> its title, in the screen's order.
    groups: Mapping[str, str]
    entries: tuple[Entry, ...]

    def __iter__(self) -> Iterator[Entry]:
        return iter(self.entries)

    def find(self, key: str) -> Found | None:
        """The entry ``key`` has, or ``None``: nobody described it.

        A key of its own comes first, then the family with the longest way to
        it (``commands.<language>.<name>`` before ``commands.<name>``), then a
        family's own key, whose value is all its parts at once. Last, the
        nearest setting above it: ``steps.deploy.run`` is part of ``steps``.
        """
        own = self._by_name.get(key)
        if own is not None:
            return Found(key, own)
        families = [(entry, part) for entry in self._families
                    if (part := _part(entry, key)) is not None]
        if families:
            entry, part = max(families, key=lambda pair: pair[0].key.count("."))
            return Found(key, entry, part, entry.members.get(part))
        for entry in self._mappings:
            if key.startswith(entry.key + "."):
                return Found(key, entry, key[len(entry.key) + 1:])
        return None

    # A screen asks for some hundred settings of each project, so what does not change is
    # worked out once for the catalogue.

    @functools.cached_property
    def _by_name(self) -> Mapping[str, Entry]:
        """Each entry by its key, a family by the way to its parts; the first of a name."""
        named: dict[str, Entry] = {}
        for entry in self.entries:
            for name in (entry.key, entry.base) if entry.family else (entry.key,):
                named.setdefault(name, entry)
        return named

    @functools.cached_property
    def _families(self) -> tuple[Entry, ...]:
        return tuple(entry for entry in self.entries if entry.family)

    @functools.cached_property
    def _mappings(self) -> tuple[Entry, ...]:
        return tuple(e for e in self.entries if e.shape == "mapping" and not e.family)


def _part(entry: Entry, key: str) -> str | None:
    """What of ``key`` stands in ``entry``'s named parts, ``None`` for a key
    outside the family. The last part takes the rest, dots and all, since a
    check's own name has one."""
    if not key.startswith(entry.base + "."):
        return None
    rest = key[len(entry.base) + 1:]
    named = entry.key.count("<")
    pieces = rest.split(".", named - 1)
    return rest if len(pieces) == named and all(pieces) else None


# -- reading it ----------------------------------------------------------------------


def load(path: Path | None = None) -> Catalogue:
    """Read and check a catalogue, the shipped one unless ``path`` is given.

    Read once per file as it stands, since every surface asks it, many times, and in a look
    (``core/onelook``) looked at once.
    """
    path = CATALOGUE if path is None else Path(path)
    return onelook.once(("the settings' catalogue", path), lambda: _read(path, path.stat().st_mtime_ns))


@functools.lru_cache(maxsize=8)
def _read(path: Path, _mtime: int) -> Catalogue:
    where = f"the settings catalogue {path}"
    try:
        raw = yamlread.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ManifestError(f"{where} is not valid YAML: {exc}") from exc
    if not isinstance(raw, Mapping):
        raise ManifestError(f"{where} must contain a mapping")
    _known(where, raw, _TOP_KEYS)
    if raw.get("version") != 1:
        raise ManifestError(
            f"{where} is version {raw.get('version')}; this release understands version 1")
    groups = raw.get("groups")
    if not isinstance(groups, Mapping) or not all(_line(title) for title in groups.values()):
        raise ManifestError(f"{where}: groups must map a group's id to its title")
    settings = raw.get("settings")
    if not isinstance(settings, list):
        raise ManifestError(f"{where}: settings must be a list of entries")
    entries: dict[str, Entry] = {}
    for item in settings:
        entry = _entry(where, item, groups)
        if entry.key in entries:
            raise ManifestError(f"{where}: {entry.key} is described twice")
        entries[entry.key] = entry
    return Catalogue(MappingProxyType(dict(groups)), tuple(entries.values()))


def _entry(where: str, raw: Any, groups: Mapping[str, str]) -> Entry:
    if not isinstance(raw, Mapping) or not _line(raw.get("key")):
        raise ManifestError(f"{where}: every setting must be a mapping with a key, got {raw!r}")
    where = f"{where}: {raw['key']}"
    _known(where, raw, _ENTRY_KEYS)
    for name in ("name", "says"):
        if not _line(raw.get(name)):
            raise ManifestError(f"{where} needs {name}, one line in plain words")
    shape = _one_of(where, raw, "shape", SHAPES)
    order = _one_of(where, raw, "order", ORDERS)
    entry = Entry(
        key=raw["key"], name=raw["name"], says=raw["says"],
        group=_one_of(where, raw, "group", tuple(groups)),
        shape=shape, order=order,
        lock=_one_of(where, raw, "lock", LOCKS),
        on=_one_of(where, {"on": "project", **raw}, "on", PLACES),
        choices=_choices(where, raw.get("choices")),
        unit=_one_of(where, raw, "unit", UNITS) if shape == "number" else None,
        typed_in=(_one_of(where, raw, "typed_in", tuple(SECONDS)) if raw.get("unit") == "second"
                  and "typed_in" in raw else None),
        named=_flag(where, raw, "named"), proper=_flag(where, raw, "proper"),
        unset=_unset(where, raw.get("unset"), order),
        ladder=_one_of(where, raw, "ladder", LADDERS) if order == "ladder" else None,
        warns=_warns(where, raw),
        first=_flag(where, raw),
        changed_by=raw.get("changed_by"),
        moves=_flag(where, raw, "moves"),
        members=_members(where, raw.get("members")),
    )
    _sound(where, raw, entry)
    return entry


def _sound(where: str, raw: Mapping[str, Any], entry: Entry) -> None:
    """Refuse an entry whose parts do not fit each other."""
    for name, value in (("unit", entry.unit), ("ladder", entry.ladder)):
        if name in raw and value is None:
            raise ManifestError(f"{where} has {name}, which its {entry.shape} does not use")
    if "typed_in" in raw and entry.typed_in is None:
        raise ManifestError(f"{where}: typed_in is for a number of seconds")
    if entry.shape not in _ORDERED_SHAPES[entry.order]:
        raise ManifestError(f"{where}: the order {entry.order} does not compare a {entry.shape}")
    if entry.lock == "looser" and entry.order == "none":
        raise ManifestError(f"{where} is locked when it gets looser, but has no order")
    warned = [entry, *entry.choices, *([entry.unset] if entry.unset is not None else [])]
    if entry.lock in ("free", "none") and any(part.warns for part in warned):
        raise ManifestError(f"{where} warns of a change that never asks, so nobody would read it")
    if entry.shape in ("choice", "switch") and not entry.choices:
        raise ManifestError(f"{where} needs its choices, each with its words")
    if entry.members and not entry.family:
        raise ManifestError(f"{where} has members, but its key names no part")
    if entry.changed_by is not None and not _line(entry.changed_by):
        raise ManifestError(f"{where}: changed_by must be one line, a command")
    if entry.moves and entry.changed_by is not None:
        raise ManifestError(f"{where} says a person moves, but a command moves them")


def _choices(where: str, raw: Any) -> tuple[Choice, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list) or not raw:
        raise ManifestError(f"{where}: choices must be a list")
    found = []
    for item in raw:
        if not isinstance(item, Mapping) or "value" not in item or not _line(item.get("says")):
            raise ManifestError(f"{where}: a choice needs its value and what it says, got {item!r}")
        _known(f"{where}: a choice", item, _CHOICE_KEYS)
        found.append(Choice(item["value"], item["says"], _warns(f"{where}: a choice", item)))
    return tuple(found)


def _unset(where: str, raw: Any, order: str) -> Unset | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping) or not _line(raw.get("says")):
        raise ManifestError(f"{where}: unset needs what it says, one line in plain words")
    _known(f"{where}: unset", raw, _UNSET_KEYS)
    means = (None if order == "none"
             else _one_of(f"{where}: unset", raw, "is", _ORDERED_UNSET[order]))
    if "which" in raw and not _line(raw["which"]):
        raise ManifestError(f"{where}: which must be one line of plain words")
    return Unset(raw["says"], raw.get("which"), means, _warns(f"{where}: unset", raw))


def _members(where: str, raw: Any) -> Mapping[str, Member]:
    if raw is None:
        return MappingProxyType({})
    if not isinstance(raw, Mapping):
        raise ManifestError(f"{where}: members must map a part to its words")
    found = {}
    for part, words in raw.items():
        at = f"{where}: member {part}"
        if (not isinstance(words, Mapping) or not _line(words.get("name"))
                or not _line(words.get("says"))):
            raise ManifestError(f"{at} needs a name and what it says")
        _known(at, words, _MEMBER_KEYS)
        found[str(part)] = Member(words["name"], words["says"], _flag(at, words))
    return MappingProxyType(found)


def _warns(where: str, raw: Mapping[str, Any]) -> str | None:
    said = raw.get("warns")
    if "warns" in raw and not _line(said):
        raise ManifestError(f"{where}: warns must be one sentence in plain words, got {said!r}")
    return said


def _flag(where: str, raw: Mapping[str, Any], name: str = "first") -> bool:
    value = raw.get(name, False)
    if not isinstance(value, bool):
        raise ManifestError(f"{where}: {name} must be true or false, got {value!r}")
    return value


def _one_of(where: str, raw: Mapping[str, Any], name: str, known: Sequence[str]) -> str:
    value = raw.get(name)
    if value not in known:
        raise ManifestError(f"{where}: {name} is {value!r}; use one of {', '.join(known)}")
    return value


def _known(where: str, raw: Mapping[str, Any], known: Sequence[str]) -> None:
    for name in raw:
        if name not in known:
            raise ManifestError(f"{where} has {name!r}, which is not one of {', '.join(known)}")


def _line(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value
