"""What a task may run on and which route it may take, asked of its project and the host
(ADR-045 I18B, I26C).

:class:`EntryChoices` fills the port ``EntryDesk`` of the app's screen "A task's
model and effort": an Adapter (``patterns.rst#gof.adapter``). It imports no module
of that feature and words no sentence of it; ``cli/main`` hands it over. Whether a
change is signed again since the signature is for the task's route too, the queue's use
case says, which the command asks as well.

**Bigger is what the settings call looser** of "Main conversation" and "Effort"
(``core/settings``), measured against what the project itself has, never against
what the task has now. A route with **fewer checkpoints** is what they call looser of "Usual
route", measured the same way. So a task and the settings cannot disagree. Where the
user's signature starts is the model line's (``cli/signed_entries``).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Literal

from ..core import onelook, settings
from ..core.manifest import Manifest
from ..core.modelline import ModelLine, forbidden_entry
from ..core.queue import QUEUED, queue_digest
from ..core.settings import Direction, Facts
from ..core.settings_orders import known_unset
from .setting_facts import EFFORT_WORDS
from .setting_wiring import facts_of, settings_env
from .signed_entries import CliEntryModels

#: The project's own settings that a task's model, effort and route stand in for.
MODEL, EFFORT = "host.window_model", "host.window_effort"
ROUTE = "methodology.pipeline"

Size = Literal["same", "smaller", "bigger"]
_SIZES: dict[Direction, Size] = {Direction.LOOSER: "bigger", Direction.TIGHTER: "smaller"}
#: Of a route: the looser one has fewer checkpoints.
_ROUTE_SIZES: dict[Direction, Size] = {Direction.LOOSER: "smaller", Direction.TIGHTER: "bigger"}


@dataclass(frozen=True)
class Waiting:
    """A queued entry as it is now, with the whole queue's digest and those joined into it. With
    ``route_signed`` its signature is the user's yes to its route too. With nothing said it is a
    new task, which has nothing of its own yet."""

    model: str | None = None
    effort: str | None = None
    digest: str = ""
    joined: Sequence[Mapping[str, Any]] = ()
    route_signed: bool = False


@dataclass(frozen=True)
class Pick:
    """One model, effort or route as it is judged; ``value`` ``None`` is the project's own.
    ``warning`` is what can go wrong with it, where the settings warn of it."""

    value: str | None
    says: str
    size: Size
    now: bool
    locked: bool
    warning: str | None = None


@dataclass(frozen=True)
class Weighed:
    """What a change would do, before and after in words, and why it asks, if it does:
    ``fewer`` checkpoints, a ``bigger`` model or effort, a model the user ``always``
    signs for, or a signature that is for the route too (``route_signed``). ``warning`` is the
    route's."""

    was: str
    becomes: str
    bigger: bool
    always: bool
    fewer: bool = False
    warning: str | None = None
    route_signed: bool = False

    @property
    def asks(self) -> bool:
        return self.fewer or self.bigger or self.always or self.route_signed


def effort_words(level: str) -> str:
    """What one of the host's effort levels is called: "Extra high"."""
    return settings.in_words(EFFORT, level, Facts(words=EFFORT_WORDS))


class EntryChoices:
    """The entries of a project's queue and what each may run on. ``queue_of`` is the queue's
    use case for a project's folder."""

    def __init__(self, queue_of: Callable[[Path], Any]) -> None:
        self._queue_of = queue_of

    def waiting(self, root: Path, entry: str) -> Waiting | None:
        """The entry, read now; ``None`` where it is not queued any more."""
        line = self._queue_of(root)
        queue = line.list()
        found = next((e for e in queue.entries if e.id == entry and e.state == QUEUED), None)
        return None if found is None else Waiting(
            found.model, found.effort, queue_digest(queue), tuple(found.joined or ()),
            line.signed_for_its_route(found))

    def models(self, root: Path, waiting: Waiting) -> Sequence[Pick]:
        """The project's own first, then from the smallest, without those never used."""
        project = _Project.at(root)
        facts = project.facts
        names = [name for name in facts.models if forbidden_entry(name, facts.forbidden) is None]
        return project.picks(MODEL, names, waiting, ModelLine(tuple(facts.models)).rung,
                             lambda value: (value, waiting.effort))

    def efforts(self, root: Path, waiting: Waiting) -> Sequence[Pick]:
        """The same for the host's effort levels, as the queue takes them."""
        project = _Project.at(root)
        levels = list(project.levels)
        return project.picks(EFFORT, levels, waiting,
                             lambda level: levels.index(level) if level in levels else None,
                             lambda value: (waiting.model, value))

    def weigh(self, root: Path, waiting: Waiting,
              becomes: tuple[str | None, str | None]) -> Weighed:
        """What the task that is ``waiting`` would need for the model and the effort
        ``becomes``."""
        return _Project.at(root).weigh(waiting, becomes)

    def routes(self, root: Path) -> Sequence[Pick]:
        """The project's own first, then the others as the settings have them."""
        return _Project.at(root).routes()

    def weigh_all(self, root: Path, route: str | None, model: str | None,
                  effort: str | None) -> Weighed:
        """What a new task with these would need, beside one that has nothing of its own."""
        return _Project.at(root).weigh_all(route, model, effort)


@dataclass(frozen=True)
class _Project:
    """One project's own model, effort and route, and what others are measured by."""

    facts: Facts
    line: ModelLine
    levels: tuple[str, ...]
    own: dict[str, str]

    @classmethod
    def at(cls, root: Path) -> _Project:
        """The project as it is now; worked out once in a look, which asks it for each list."""
        return onelook.once(("model, effort and route", str(root)), lambda: cls._read(root))

    @classmethod
    def _read(cls, root: Path) -> _Project:
        manifest = _located(root)
        facts, entries = facts_of(manifest), CliEntryModels(manifest)
        return cls(facts, entries.line(), entries.efforts(), {
            key: manifest.get(key) or known_unset(settings.find(key), facts)
            for key in (MODEL, EFFORT, ROUTE)})

    def picks(self, key: str, names: Sequence[str], waiting: Waiting,
              place: Callable[[str], int | None],
              both: Callable[[str | None], tuple[str | None, str | None]]) -> tuple[Pick, ...]:
        """``names`` but the project's own, and what the task has ``now`` whatever it is.
        ``place`` is where one stands from the smallest, and ``both`` one beside what
        the task has now for the other setting."""
        now = waiting.model if key == MODEL else waiting.effort
        found = [name for name in names if name != self.own[key] and name != now]
        if now is not None:
            found.append(now)
        found.sort(key=lambda name: (place(name) is None, place(name) or 0))
        return tuple(Pick(
            value, self._words(key, value), self._size(key, value), value == now,
            value != now and self.weigh(waiting, both(value)).asks)
            for value in (None, *found))

    def weigh(self, waiting: Waiting, becomes: tuple[str | None, str | None]) -> Weighed:
        model, effort = becomes
        return Weighed(
            self._both(waiting.model, waiting.effort), self._both(*becomes),
            "bigger" in (self._size(MODEL, model), self._size(EFFORT, effort)),
            self.line.needs_signature(model), route_signed=waiting.route_signed)

    def routes(self) -> tuple[Pick, ...]:
        own = self.own[ROUTE]
        others = [str(choice.value) for choice in settings.find(ROUTE).entry.choices]
        return tuple(Pick(value, self._words(ROUTE, value),
                          self._size(ROUTE, value, _ROUTE_SIZES), value is None,
                          self._fewer(value), self._warning(value))
                     for value in (None, *(one for one in others if one != own)))

    def weigh_all(self, route: str | None, model: str | None, effort: str | None) -> Weighed:
        both = self.weigh(Waiting(), (model, effort))
        return replace(both, was=f"{self._words(ROUTE, None)}, {both.was}",
                       becomes=f"{self._words(ROUTE, route)}, {both.becomes}",
                       fewer=self._fewer(route), warning=self._warning(route))

    def _fewer(self, route: str | None) -> bool:
        """Whether ``route`` has fewer checkpoints than the project's own."""
        own = self.own[ROUTE]
        return settings.compare(ROUTE, own, route or own, self.facts).looser

    def _warning(self, route: str | None) -> str | None:
        own = self.own[ROUTE]
        return settings.warning(ROUTE, own, route or own, self.facts)

    def _size(self, key: str, value: str | None,
              sizes: Mapping[Direction, Size] = _SIZES) -> Size:
        own = self.own[key]
        return sizes.get(
            settings.compare(key, own, value or own, self.facts).direction, "same")

    def _words(self, key: str, value: str | None) -> str:
        return settings.in_words(key, value or self.own[key], self.facts)

    def _both(self, model: str | None, effort: str | None) -> str:
        """ "Opus, high effort"."""
        level = self._words(EFFORT, effort)
        return f"{self._words(MODEL, model)}, {level[:1].lower()}{level[1:]} effort"


def _located(root: Path) -> Manifest:
    return Manifest.locate(root, env=settings_env())
