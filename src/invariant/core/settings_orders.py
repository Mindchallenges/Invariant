"""Which of two values of a setting is looser (ADR-045 D5, D8, I16).

*Looser* loosens a check, spends more, or lets more run with nobody there. The
catalogue names each setting's order; :data:`_ORDERS` holds one comparison per
order (Strategy, ``patterns.rst#gof.strategy``). An order reads a value into
something it can weigh, and weighs two of them.

**It fails closed.** Two values that cannot be compared are looser: one entry
added and another taken away, a model on no rung of the ladder, a value of the
wrong shape, or "nothing set" where nobody said what that stands for. So a
mistake asks for a signature too many, never one too few.

**What another module knows is asked of it** (I16): how strong a level is, of
``core/rulings``; what a profile sets, of the profiles; which checks a kind of
work has, of ``core/machines``; the model ladder, of
``core/modelline``; an agent's kinds of work, of ``core/agents``. What core
cannot know, the host's models and effort levels and what "nothing set" stands
for there, comes in as :class:`Facts`. Nothing here reads a project.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from enum import Enum
from types import MappingProxyType
from typing import Any

from . import levels, machines, needs, rulings
from .agents import TIERS
from .errors import ManifestError
from .fsm import Machine
from .manifest import DEFAULTS, Level, _is_hours, profile_names
from .modelline import ModelLine, forbidden_entry
from .settings_catalogue import Choice, Entry, Found
from .storesync import SYNC_DEFAULTS


class Direction(str, Enum):
    """Where a change leads."""

    SAME = "same"
    TIGHTER = "tighter"
    LOOSER = "looser"
    #: Different, and neither: the setting has no order, or both values stand
    #: on one rung.
    OTHER = "other"


@dataclass(frozen=True)
class Comparison:
    """Where a change leads and, where it is looser, why, in plain words."""

    direction: Direction
    why: str = ""

    @property
    def looser(self) -> bool:
        return self.direction is Direction.LOOSER


@dataclass(frozen=True)
class Facts:
    """What a comparison needs and core cannot know (Value Object).

    With none of it every model and every effort is looser than every other,
    which is the safe way to know nothing.
    """

    #: The model ladder, lowest first: the user's, else the host's.
    models: Sequence[str] = ()
    #: The models that may never be used, as the change leaves them.
    forbidden: Sequence[str] = ()
    #: The host's effort levels, lowest first.
    efforts: Sequence[str] = ()
    #: Each kind of work the project may name with its checks
    #: (:func:`checks_of`): all of them or none. One left out counts as not
    #: known, since a project's own file may stand under a shipped name. With
    #: none given, the shipped ones are read as they are shipped.
    lanes: Mapping[str, Collection[str]] = field(default_factory=lambda: MappingProxyType({}))
    #: The words of the host's own names, where a big letter does not make one:
    #: "Extra high".
    words: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    #: What "nothing set" stands for, by key; a family's by its base, as a
    #: mapping of its parts.
    unset: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))


#: Facts nobody gave.
NO_FACTS = Facts()

_SAME = Comparison(Direction.SAME)
_TIGHTER = Comparison(Direction.TIGHTER)
_OTHER = Comparison(Direction.OTHER)

_UNREADABLE = "What it says cannot be read, so it counts as looser."
_UNKNOWN_UNSET = "What holds with nothing set is not known, so it counts as looser."
_BOTH_WAYS = "Something is added and something is taken away, so it counts as looser."
_NEVER_USED = "It is one of those that are never used."
_UNKNOWN_LANE = "Which checkpoints it has is not known, so it counts as looser."
_NOT_ON_LADDER = "It has no place in the order from small to big, so it counts as looser."


class _Incomparable(Exception):
    """A value its order cannot weigh; its text is the reason, in plain words."""


def _looser(why: str) -> Comparison:
    return Comparison(Direction.LOOSER, why)


# -- comparing -------------------------------------------------------------------------


def compare(found: Found, before: Any, after: Any, facts: Facts = NO_FACTS) -> Comparison:
    """Where the change from ``before`` to ``after`` leads.

    A family's own key holds all its parts at once, so each part is compared
    and the loosest answer stands. A part of a mapping is compared as the
    mapping holding only it.
    """
    entry = found.entry
    if entry.family and found.part is None:
        return _by_part(found, before, after, facts)
    if canonical(before) == canonical(after):
        return _SAME
    if not entry.family and found.part is not None:
        before, after = _holding(found.part, before), _holding(found.part, after)
    order = _ORDERS[entry.order]
    try:
        return order.weigh(_read(order, found, before, facts),
                           _read(order, found, after, facts), entry, facts)
    except _Incomparable as exc:
        return _looser(str(exc))


def _holding(part: str, value: Any) -> dict[str, Any]:
    return {} if value is None else {part: value}


def _by_part(found: Found, before: Any, after: Any, facts: Facts) -> Comparison:
    if canonical(before) == canonical(after):
        return _SAME
    if not all(isinstance(side, Mapping | None) for side in (before, after)):
        return _looser(_UNREADABLE)
    answers = [compare(part, was, now, facts) for part, was, now in parts(
        found, before, after, facts)]
    for direction in (Direction.LOOSER, Direction.TIGHTER, Direction.OTHER):
        for answer in answers:
            if answer.direction is direction:
                return answer
    return _SAME


def parts(found: Found, before: Any, after: Any,
          facts: Facts = NO_FACTS) -> Iterator[tuple[Found, Any, Any]]:
    """Each part of a family's two whole values, with both of its own."""
    known = facts.unset.get(found.entry.base)
    sides = [side if isinstance(side, Mapping) else {} for side in (before, after, known)]
    for part in dict.fromkeys(name for side in sides for name in side):
        yield (replace(found, key=f"{found.entry.base}.{part}", part=str(part),
                       member=found.entry.members.get(str(part))),
               sides[0].get(part), sides[1].get(part))


def _read(order: _Order, found: Found, value: Any, facts: Facts) -> Any:
    """``value`` as ``order`` weighs it, "nothing set" by what it stands for."""
    entry = found.entry
    if value is None:
        means = entry.unset.means if entry.unset is not None else None
        if means in order.ends:
            return order.ends[means](entry)
        if means == "empty":
            return frozenset()
        if entry.order != "none":
            value = stands_for(found, facts)
    if entry.key in _SPELLED_OUT:
        value = _SPELLED_OUT[entry.key](value)
    return order.read(value, entry)


def known_unset(found: Found, facts: Facts = NO_FACTS) -> Any:
    """The value that holds with nothing set, ``None`` where nobody said."""
    try:
        return stands_for(found, facts)
    except _Incomparable:
        return None


def stands_for(found: Found, facts: Facts) -> Any:
    """The value that holds with nothing set, as the caller or its owner says."""
    if found.key in facts.unset:
        return facts.unset[found.key]
    parts = facts.unset.get(found.entry.base)
    if found.entry.family and isinstance(parts, Mapping) and found.part in parts:
        return parts[found.part]
    owned = _OWNED.get(found.key)
    if owned is None:
        raise _Incomparable(_UNKNOWN_UNSET)
    return owned()


#: What "nothing set" stands for where a module of core owns the answer.
_OWNED: Mapping[str, Callable[[], Any]] = {
    "methodology.pipeline": lambda: DEFAULTS["methodology"]["pipeline"],
    "docs.levels": lambda: [asdict(level) for level in levels.DEFAULT_LEVELS],
    "docs.needs.types": lambda: [kind.to_dict() for kind in needs.default_types()],
    "docs.needs.refused_paths": lambda: list(needs.DEFAULT_REFUSED_PATHS),
    **{f"sync.{name}": (lambda value=value: value) for name, value in SYNC_DEFAULTS.items()},
}


def _levels(raw: Any) -> Any:
    """Levels with what each leaves out filled in, as the pages are sorted."""
    return raw if levels.level_problems(raw) else [
        asdict(level) for level in levels.parse_levels(raw)]


#: A setting whose entries may leave out what its owner fills in: two that say
#: the same are the same, however much of it is written.
_SPELLED_OUT: Mapping[str, Callable[[Any], Any]] = {"docs.levels": _levels}


def canonical(value: Any) -> str:
    """``value`` as one text, the same for the same value whatever the order a
    mapping was written in, and different for ``1`` and ``true``."""
    try:
        return json.dumps(value, sort_keys=True, default=str)
    except TypeError:  # keys of more than one type, which do not sort
        return repr(value)


# -- the listed choices ----------------------------------------------------------------


def _read_choice(value: Any, entry: Entry) -> int:
    choice = entry.choice(value)
    if choice is None:
        raise _Incomparable(_UNREADABLE)
    return entry.choices.index(choice)


def _weigh_choices(before: int, after: int, entry: Entry, facts: Facts) -> Comparison:
    if before == after:
        return _SAME
    return _looser("It is a freer choice than before.") if after > before else _TIGHTER


def _read_level(value: Any, entry: Entry) -> Level:
    try:
        return Level.parse(value)
    except ManifestError:
        raise _Incomparable(_UNREADABLE) from None


def _weigh_levels(before: Level, after: Level, entry: Entry, facts: Facts) -> Comparison:
    if before is after:
        return _SAME
    if rulings.weaker(after, before):
        return _looser("The checkpoint holds back less than before.")
    return _TIGHTER


def _read_profile(value: Any, entry: Entry) -> str:
    if value not in profile_names():
        raise _Incomparable(_UNREADABLE)
    return str(value)


def _weigh_profiles(before: str, after: str, entry: Entry, facts: Facts) -> Comparison:
    """A profile is looser when it sets any check lower."""
    if rulings.profile_weaker(after, before):
        return _looser("Some checks hold back less than before.")
    return _TIGHTER if rulings.profile_weaker(before, after) else _SAME


# -- kinds of work -----------------------------------------------------------------------


def checks_of(lane: Machine) -> frozenset[str]:
    """Every check a kind of work asks for, at whatever step.

    ``lane`` is assembled as a task runs it (``machines.load_pipeline_machine``),
    since most checks are attached there and stand in no file.
    """
    return frozenset(check for state in lane.states.values()
                     for check in (*state.entry_gates, *state.exit_gates))


def _lane_checks(name: str, facts: Facts) -> frozenset[str]:
    if facts.lanes:
        if name in facts.lanes:
            return frozenset(facts.lanes[name])
        raise _Incomparable(_UNKNOWN_LANE)
    try:
        return checks_of(machines.load_pipeline_machine(None, name))
    except ManifestError:
        raise _Incomparable(_UNKNOWN_LANE) from None


def _weigh_lanes(before: str, after: str, entry: Entry, facts: Facts) -> Comparison:
    """Looser where a check is missing that the one before has, whatever it
    has besides (ruling 34)."""
    if before == after:
        return _SAME
    was, now = _lane_checks(before, facts), _lane_checks(after, facts)
    if was - now:
        return _looser("A checkpoint is missing that the one before has.")
    return _TIGHTER if now - was else _OTHER


# -- numbers ---------------------------------------------------------------------------


def _read_number(value: Any, entry: Entry) -> float:
    """A number, or one in quotation marks, which the checks read as well."""
    try:
        number = math.nan if isinstance(value, bool) else float(value)
    except (TypeError, ValueError):
        number = math.nan
    if not math.isfinite(number):
        raise _Incomparable(_UNREADABLE)
    return number


def _weigh_higher(before: float, after: float, entry: Entry, facts: Facts) -> Comparison:
    if before == after:
        return _SAME
    if after < before:
        return _TIGHTER
    return _looser("There is no limit any more." if math.isinf(after)
                   else "The number is larger than before.")


def _weigh_lower(before: float, after: float, entry: Entry, facts: Facts) -> Comparison:
    if before == after:
        return _SAME
    if after > before:
        return _TIGHTER
    return _looser("Nothing is asked any more." if math.isinf(after)
                   else "The number is smaller than before.")


# -- entries of a list or a mapping ------------------------------------------------------


def _read_entries(value: Any, entry: Entry) -> frozenset[str]:
    """What a list, a mapping or a single text holds, as a set: neither the
    order nor writing one twice changes what is let through."""
    if entry.shape == "list" and isinstance(value, (list, tuple)):
        return frozenset(canonical(item) for item in value)
    if entry.shape == "mapping" and isinstance(value, Mapping):
        return frozenset(
            canonical([str(part), item])
            for part, items in value.items()
            for item in (items if isinstance(items, (list, tuple)) else [items])
        )
    if entry.shape == "text" and isinstance(value, str) and value.strip():
        return frozenset({canonical(value)})
    raise _Incomparable(_UNREADABLE)


def _weigh_adding(before: frozenset, after: frozenset, entry: Entry, facts: Facts) -> Comparison:
    added, gone = after - before, before - after
    if added and gone:
        return _looser(_BOTH_WAYS)
    if added:
        return _looser("Something is added to it.")
    return _TIGHTER if gone else _SAME


def _weigh_removing(before: frozenset, after: frozenset, entry: Entry,
                    facts: Facts) -> Comparison:
    added, gone = after - before, before - after
    if added and gone:
        return _looser(_BOTH_WAYS)
    if gone:
        return _looser("Something is taken away from it.")
    return _TIGHTER if added else _SAME


# -- ladders ---------------------------------------------------------------------------


def _on_model_ladder(value: str, facts: Facts) -> int | None:
    return ModelLine(tuple(facts.models)).rung(value)


def _on_list(value: str, rungs: Sequence[str]) -> int | None:
    return list(rungs).index(value) if value in rungs else None


#: Each ladder: where a value stands on it, ``None`` for nowhere.
_RUNGS: Mapping[str, Callable[[str, Facts], int | None]] = {
    "models": _on_model_ladder,
    "signing_line": _on_model_ladder,
    "efforts": lambda value, facts: _on_list(value, facts.efforts),
    "tiers": lambda value, facts: _on_list(value, TIERS),
}


def _read_name(value: Any, entry: Entry) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _Incomparable(_UNREADABLE)
    return value.strip()


def _weigh_ladder(before: str, after: str, entry: Entry, facts: Facts) -> Comparison:
    """A higher rung is looser: it spends more, or fewer tasks ask.

    A model that is never used is looser wherever it stands, since a low rung
    would otherwise let it in freely. That holds for a model something runs
    on, not for the line a signature is asked from: the lowest is its safest.
    """
    if before == after:
        return _SAME
    if entry.ladder == "models" and forbidden_entry(after, tuple(facts.forbidden)) is not None:
        return _looser(_NEVER_USED)
    rung = _RUNGS[str(entry.ladder)]
    was, now = rung(before, facts), rung(after, facts)
    if was is None or now is None:
        return _looser(_NOT_ON_LADDER)
    if now == was:
        return _OTHER
    return _looser("It is a bigger one than before.") if now > was else _TIGHTER


# -- hours -----------------------------------------------------------------------------


_DAY = frozenset(range(24))


def _read_hours(value: Any, entry: Entry) -> frozenset[int]:
    """The hours of the day inside ``[start, end]``, past midnight where it
    starts later than it ends, as the oracle reads them (``chain.in_hours``)."""
    if not _is_hours(value):
        raise _Incomparable(_UNREADABLE)
    start, end = value
    if start < end:
        return frozenset(range(start, end))
    return frozenset(h for h in _DAY if h >= start or h < end)


def _weigh_hours(before: frozenset, after: frozenset, entry: Entry, facts: Facts) -> Comparison:
    if before == after:
        return _SAME
    return _TIGHTER if after < before else _looser("Some of these hours were not in it before.")


# -- the table -------------------------------------------------------------------------


@dataclass(frozen=True)
class _Order:
    """One way of comparing: how a value is read, how two are weighed, and
    what the ends are, where it has any. The catalogue gives "nothing set" an
    end only under an order that has them."""

    read: Callable[[Any, Entry], Any]
    weigh: Callable[[Any, Any, Entry, Facts], Comparison]
    ends: Mapping[str, Callable[[Entry], Any]] = field(default_factory=dict)


#: Each order of the catalogue and its comparison.
_ORDERS: Mapping[str, _Order] = {
    "list": _Order(_read_choice, _weigh_choices, {
        "safest": lambda entry: 0, "loosest": lambda entry: len(entry.choices) - 1}),
    "level": _Order(_read_level, _weigh_levels, {
        "safest": lambda entry: Level.BLOCK, "loosest": lambda entry: Level.OFF}),
    "profile": _Order(_read_profile, _weigh_profiles),
    "lane": _Order(_read_name, _weigh_lanes),
    "higher": _Order(_read_number, _weigh_higher, {
        "safest": lambda entry: -math.inf, "loosest": lambda entry: math.inf}),
    "lower": _Order(_read_number, _weigh_lower, {
        "safest": lambda entry: math.inf, "loosest": lambda entry: -math.inf}),
    "adding": _Order(_read_entries, _weigh_adding),
    "removing": _Order(_read_entries, _weigh_removing),
    "ladder": _Order(_read_name, _weigh_ladder),
    "span": _Order(_read_hours, _weigh_hours, {
        "safest": lambda entry: frozenset(), "loosest": lambda entry: _DAY}),
    "none": _Order(lambda value, entry: value, lambda before, after, entry, facts: _OTHER),
}


# -- the choice a value amounts to -------------------------------------------------------


def choice_of(found: Found, value: Any, facts: Facts = NO_FACTS) -> Choice | None:
    """The choice ``value`` amounts to, ``None`` for none.

    Mostly the one it is. A bare ``off`` that YAML read as false is that level,
    and a project's own kind of work with no check at all amounts to the
    shipped one with none, whatever it is called.
    """
    entry = found.entry
    exact = entry.choice(value)
    if exact is not None:
        return exact
    try:
        if entry.order == "level":
            return entry.choice(_read_level(value, entry).value)
        if entry.order == "lane" and not _lane_checks(_read_name(value, entry), facts):
            return next((c for c in entry.choices if not _lane_checks(c.value, NO_FACTS)), None)
    except _Incomparable:
        pass
    return None
