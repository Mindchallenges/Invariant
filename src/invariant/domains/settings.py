"""Changing a setting: planned, allowed, written and committed (ADR-045 D6,
D7, I17).

:meth:`Settings.plan` says what a change would do in each place it is written,
and writes nothing. :meth:`Settings.apply` makes the plan again, asks for the
user's word where a step is locked, and writes. A plan has a digest over all it
would do, so what is written is what was shown, and what was signed.

**Nothing is held while a person is asked.** Once their word is there, every
place's lock is taken, in one order, the plan is made once more and each place
is asked whether it can be written. Only then is a signature spent
(:attr:`Approval`'s ``ready``). Of several projects those that can be written
go ahead, and the others are named.

**No value stands without its record.** The log of signed changes is written
and committed before the file that rests on it; a commit that is refused puts
both back as they were.

A planned change is a Command (``patterns.rst#gof.command``); wanted, step and
plan are value objects (``patterns.rst#domain.value-object``). Who allows it is
the port :class:`Approval`, a Strategy (``patterns.rst#gof.strategy``).
"""

from __future__ import annotations

import datetime
import hashlib
from collections.abc import Callable, Sequence
from contextlib import ExitStack
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Protocol

from ..core import rulings, settings
from ..core.errors import InvariantError, LimitsCrossed, ManifestError
from ..core.inplace import NotInPlace, Put, TakeOut, edited
from ..core.settings import Comparison, Direction, Found
from ..core.settings_orders import canonical
from ..core.settings_signed import COMMAND
from ..core.settings_values import as_typed
from ..core.signing import PARTS_KEY, Confirmation, Part, SignedRecord
from ..core.signingstore import RulingLog
from ..core.textfile import read_exact, write_exact
from .settingplaces import Held, Place, Word

QUESTION = "Change it?"

ONLY_SHOWN = "This is only shown. Nobody sets it by hand."
MOVED_BY_COMMAND = "Its files move with it, so it is changed at the Mac."
MOVED_BY_HAND = "Its files lie there. They are moved at the Mac."
NOT_THERE = "There is nothing in the new place. Move the files there first."
STANDS_ALREADY = "It stands like this already."
NOT_EVERYWHERE = "Not the same everywhere"
MOVED_ON = "Something changed since this was shown. Nothing was written. Look again first."
NOWHERE = "It cannot be written anywhere now."
#: A limit that would cross another one, by the end it stands at.
OVER = "This may not be more than “{other}”, which is {value}. Raise that one first."
UNDER = "This may not be less than “{other}”, which is {value}. Lower that one first."
REFUSED_COMMIT = "The project refused to keep the change: {said}"


@dataclass(frozen=True)
class Wanted:
    """What a setting is to become. ``unset`` lets the value below show again,
    which is not the same as setting it to nothing."""

    key: str
    value: Any = None
    unset: bool = False
    #: The files of a setting that says where they lie were moved already.
    files_moved: bool = False


@dataclass(frozen=True)
class Step:
    """One place's part of a change."""

    place: str
    name: str
    #: The place in a sentence (:class:`Place`).
    where: str
    identity: str
    file: str
    before: str
    #: The text as the change leaves it, before a ruling is written beside it.
    after: str | None
    was: Any
    becomes: Any
    was_says: str
    becomes_says: str | None
    comparison: Comparison | None
    locked: bool
    warning: str | None
    #: Why this change cannot be made here at all, or ``None``.
    refused: str | None = None
    #: Why it cannot be written right now, or ``None``.
    busy: str | None = None
    #: The rulings the load asks for with it (``core/rulings``).
    rulings: tuple[str, ...] = ()
    #: The level that was named, and whether the folder the command stands in is
    #: meant (:class:`Place`): with them the same change can be typed again.
    level: str | None = None
    here: bool = False

    @property
    def left_out(self) -> str | None:
        return self.refused or self.busy

    @property
    def goes(self) -> bool:
        """Is there something to write here now?"""
        return self.left_out is None


@dataclass(frozen=True)
class Plan:
    """A change in every place it is made in."""

    wanted: Wanted
    found: Found
    steps: tuple[Step, ...]

    @property
    def locked(self) -> bool:
        return any(step.locked for step in self.steps if step.refused is None)

    @property
    def warning(self) -> str | None:
        return next((s.warning for s in self.steps if s.refused is None and s.warning), None)

    @property
    def was_says(self) -> str:
        said = dict.fromkeys(step.was_says for step in self.steps)
        return next(iter(said)) if len(said) == 1 else NOT_EVERYWHERE

    @property
    def becomes_says(self) -> str | None:
        return next((s.becomes_says for s in self.steps if s.becomes_says is not None), None)

    @property
    def refused(self) -> str | None:
        """Why nothing at all can be written, ``None`` where something can."""
        if any(step.goes for step in self.steps):
            return None
        said = dict.fromkeys(step.left_out for step in self.steps)
        return next(iter(said)) if len(said) == 1 else NOWHERE

    @property
    def digest(self) -> str:
        """One text for all it would do. Whether a place is busy is no part of
        it: that may pass while the user is asked."""
        return hashlib.sha256(canonical({
            "key": self.wanted.key, "unset": self.wanted.unset,
            "value": canonical(self.wanted.value), "warning": self.warning,
            "steps": [[s.place, s.before, s.after, canonical(s.was), canonical(s.becomes),
                       s.locked, s.refused] for s in self.steps],
        }).encode("utf-8")).hexdigest()

    @property
    def line(self) -> str:
        """What changes, in one line, naming no project."""
        return f"{self.found.name}: {self.was_says} -> {self.becomes_says}"


@dataclass(frozen=True)
class Granted:
    """The user's word: whose, how, and what is kept of it."""

    by: str
    date: str
    reason: str
    record: SignedRecord | None = None
    parts: tuple[Part, ...] = ()


class NotAllowed(InvariantError):
    """Nobody allowed it, so nothing was written. ``said`` is why; ``kind`` is
    ``declined``, ``waiting`` (the request is still open), ``held`` (signed,
    and a place is busy) or ``refused``."""

    exit_code = 1

    def __init__(self, said: str, kind: str = "refused", request: str | None = None) -> None:
        super().__init__(said)
        self.said, self.kind, self.request = said, kind, request


class Approval(Protocol):
    """How the user says yes: typed at a terminal, or with the passkey.

    ``ready`` is called once their word is there and before it is used up. It
    answers why nothing can be written, and then it stays unused.
    """

    def ask(self, plan: Plan, ready: Callable[[], str | None]) -> Granted: ...


@dataclass(frozen=True)
class Written:
    """What became of one place's part."""

    place: str
    name: str
    ok: bool
    why: str | None = None


@dataclass(frozen=True)
class Done:
    """A change that was made, wherever it could be."""

    plan: Plan
    steps: tuple[Written, ...]
    granted: Granted | None = None

    @property
    def ok(self) -> bool:
        return any(step.ok for step in self.steps)


def _crossed(key: str, crossed: LimitsCrossed) -> str:
    """Why ``key`` cannot be changed so: the other limit by its name, and what to do first."""
    says, other = (OVER, crossed.upper) if key == crossed.lower else (UNDER, crossed.lower)
    return says.format(other=settings.find(other).entry.name,
                       value=settings.in_words(other, crossed.holds[other]))


class Settings:
    """The use case, over the places it is given."""

    # -- planning -------------------------------------------------------------------

    def plan(self, wanted: Wanted, places: Sequence[Place]) -> Plan:
        """What ``wanted`` would do in each of ``places``. Writes nothing."""
        found = settings.find(wanted.key)
        return Plan(wanted, found, tuple(self._step(wanted, found, place) for place in places))

    def _step(self, wanted: Wanted, found: Found, place: Place) -> Step:
        before = place.read()
        held = place.held(before)
        was = held.value(found)
        step = Step(
            place=place.key, name=place.name, where=place.where, identity=place.identity,
            file=place.path.name, before=before, after=None, was=was, becomes=None,
            was_says=settings.in_words(wanted.key, was, held.facts), becomes_says=None,
            comparison=None, locked=False, warning=None, level=place.level, here=place.here)
        refused = self._not_here(wanted, found, held)
        if refused is not None:
            return replace(step, refused=refused)
        try:
            after, now, needed = self._after(wanted, found, place, before, held)
            owed = place.owed(wanted.key)
        except LimitsCrossed as exc:
            return replace(step, refused=_crossed(wanted.key, exc))
        except (NotInPlace, ManifestError) as exc:
            return replace(step, refused=str(exc))
        becomes, facts = now.value(found), now.facts
        comparison = settings.compare(wanted.key, was, becomes, facts)
        stands = comparison.direction is Direction.SAME
        if owed is not None and settings.locked(wanted.key, owed.was, becomes, facts):
            # Judged from what the user allowed, not from what stands there unasked.
            was = owed.was
            comparison = settings.compare(wanted.key, was, becomes, facts)
            step = replace(step, was=was, was_says=settings.in_words(wanted.key, was, facts))
            after = before if stands else after
            stands = False
        step = replace(
            step, becomes=becomes, becomes_says=settings.in_words(wanted.key, becomes, facts),
            comparison=comparison)
        if stands:
            return replace(step, refused=STANDS_ALREADY)
        return replace(
            step, after=after, rulings=needed, busy=place.busy(),
            locked=settings.locked(wanted.key, was, becomes, facts),
            warning=settings.warning(wanted.key, was, becomes, facts))

    @staticmethod
    def _not_here(wanted: Wanted, found: Found, held: Held) -> str | None:
        entry = found.entry
        if not entry.settable:
            return ONLY_SHOWN
        if entry.changed_by is not None:
            return MOVED_BY_COMMAND
        if entry.base == "enforcement.rules" and found.part in held.floored:
            return held.floored[found.part]
        if entry.moves and not wanted.unset:
            if not wanted.files_moved:
                return MOVED_BY_HAND
            if entry.shape == "text" and not (
                    (held.root or Path()) / str(wanted.value)).exists():
                return NOT_THERE
        return None

    @staticmethod
    def _after(wanted: Wanted, found: Found, place: Place, before: str, held: Held
               ) -> tuple[str, Held, tuple[str, ...]]:
        """The text with the change, what it makes of the settings, and the
        rulings the load asks for with it.

        A ruling that no longer matches what stands there is refused by the
        load, so the change takes it out: the check it allowed is up again. So
        is the typed yes to the value that goes.
        """
        way = (*place.prefix, *found.way)
        text = edited(before, [TakeOut(way) if wanted.unset else Put(way, wanted.value)])
        ruled = (*place.prefix, "enforcement", "rulings")
        kept = [str(key) for key in held.ruled]
        bare = edited(text, [TakeOut((*ruled, key)) for key in kept])
        now = place.held(bare)
        gone = [key for key in kept
                if key == rulings.SETTING_PREFIX + wanted.key
                or (key not in now.loosened and not key.startswith(rulings.SETTING_PREFIX))]
        text = edited(text, [TakeOut((*ruled, key)) for key in gone])
        needed = {key for key in now.loosened if key not in kept and key not in held.loosened}
        if found.entry.base == "enforcement.rules" and found.part in now.loosened:
            needed.add(str(found.part))
        if found.entry.base == "enforcement.profile" and rulings.PROFILE_KEY in now.loosened:
            needed.add(rulings.PROFILE_KEY)
        return text, now, tuple(sorted(needed))

    # -- applying -------------------------------------------------------------------

    def apply(self, plan: Plan, places: Sequence[Place], approval: Approval) -> Done:
        """Make ``plan`` again and write it, once the user allowed what is
        locked in it. :class:`NotAllowed` where nobody did, or where it is not
        the plan that was shown any more."""
        now = self._again(plan, places)
        if now.refused is not None:
            return self._nothing(now)
        with ExitStack() as locks:
            state: dict[str, Plan] = {}

            def ready() -> str | None:
                """Hold every place and look at each once more."""
                with ExitStack() as taking:
                    for place in sorted(places, key=lambda place: place.key):
                        taking.enter_context(place.lock())
                    state["plan"] = self._again(plan, places)
                    if state["plan"].refused is not None:
                        return state["plan"].refused
                    locks.push(taking.pop_all())
                return None

            granted = approval.ask(now, ready) if now.locked else None
            if granted is None and ready() is not None:
                return self._nothing(state["plan"])
            now = state["plan"]
            by_key = {place.key: place for place in places}
            return Done(now, tuple(self._write(step, by_key[step.place], now, granted)
                                   for step in now.steps), granted)

    @staticmethod
    def _nothing(plan: Plan) -> Done:
        return Done(plan, tuple(Written(s.place, s.name, False, s.left_out) for s in plan.steps))

    def _again(self, plan: Plan, places: Sequence[Place]) -> Plan:
        now = self.plan(plan.wanted, places)
        if now.digest != plan.digest:
            raise NotAllowed(MOVED_ON, "moved")
        return now

    def _write(self, step: Step, place: Place, plan: Plan, granted: Granted | None) -> Written:
        if not step.goes:
            return Written(step.place, step.name, False, step.left_out)
        yes = granted if step.locked else None
        word = None if yes is None else Word(
            plan.wanted.key, step.becomes, yes.by, yes.date, yes.reason,
            None if yes.record is None else yes.record.id, step.rulings)
        text = str(step.after)
        if word is not None:
            text = place.with_word(text, word)
        log_before = read_exact(place.log)
        try:
            if yes is not None and yes.record is not None:
                part = next(p for p in yes.parts if p.project == step.identity)
                RulingLog(place.log).append(yes.record.with_part(part))
            place.write(text)
            said = place.commit([place.log, place.path], f"Settings: {plan.found.name}")
        except BaseException:
            self._put_back(step, place, log_before)
            raise
        if said is not None:
            self._put_back(step, place, log_before)
            # What was staged for it goes too, or every later change would be refused.
            place.commit([place.log, place.path], f"Taken back: {plan.found.name}")
            return Written(step.place, step.name, False, REFUSED_COMMIT.format(said=said))
        if word is not None:
            place.keep(word)
        return Written(step.place, step.name, True)

    @staticmethod
    def _put_back(step: Step, place: Place, log_before: str | None) -> None:
        place.write(step.before)
        if log_before is None:
            place.log.unlink(missing_ok=True)
        else:
            write_exact(place.log, log_before)


# -- the plan as it is signed ----------------------------------------------------------


def parts_of(plan: Plan) -> tuple[Part, ...]:
    """Each place's share of a plan, for the signature to cover."""
    return tuple(Part.of(step.identity, step.file, step.before, step.after)
                 for step in plan.steps if step.refused is None)


def confirmation(plan: Plan, parts: Sequence[Part]) -> Confirmation:
    """The plan as the passkey signs it. It names no project: the record lies
    in a history others may read."""
    count = len(parts)
    shown = [*([f"WARNING: {plan.warning}"] if plan.warning else []), plan.line,
             *([f"In {count} projects."] if count > 1 else [])]
    values: list[Any] = []
    for step in plan.steps:
        if step.refused is None and canonical(step.becomes) not in map(canonical, values):
            values.append(step.becomes)
    return Confirmation(
        command=COMMAND, project="", files=(), shown=tuple(shown), question=QUESTION,
        payload={
            "key": plan.wanted.key, "name": plan.found.name, "values": values,
            "was": plan.was_says, "becomes": plan.becomes_says, "warning": plan.warning,
            "typed": as_typed(plan.found, plan.wanted.value, unset=plan.wanted.unset),
            "level": next((step.level for step in plan.steps), None),
            "here": any(step.here for step in plan.steps),
            "projects": count, PARTS_KEY: [part.fingerprint() for part in parts],
        })


def today() -> str:
    return datetime.datetime.now().astimezone().date().isoformat()
