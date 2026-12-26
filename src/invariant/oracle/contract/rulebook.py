"""A project's house rules, and changing one (ADR-045 I19, I19B).

``/rulebook?project=`` is the list, ``/rulebook/rule?project=&id=`` one rule whole, and
``/rulebook/lines?project=&id=&path=`` what in one file breaks it now. A
:class:`RulePlanning` gets a :class:`RulePlanned`, and what follows its ``turn`` is the
settings' own routes. Nothing is written by any of these.

An act reads its own fields of a :class:`RulePlanning` and leaves the others null, so
one route plans them all. What cannot be written as it is typed is no refusal of the
request but a plan with ``refused``, as a setting's is.

This feature's fourth subject, so it has routes and no ``FEATURE``: ``settings`` joins
them into its one file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .core import Route
from .shared import Detail, Planned, SettingsProject

#: What may be done to a rule that is there. ``hold`` is how it holds, looser or harder.
RuleDeed = Literal["pass", "hold", "words", "remove"]
#: How a rule holds: it stops the work, it only warns, or nobody looks.
RuleLevel = Literal["blocker", "warn", "off"]


# -- the list ----------------------------------------------------------------------


@dataclass(frozen=True)
class RuleRow:
    """One house rule in a list. ``says`` is what the user changed about it, or how it
    holds."""

    id: str
    title: str
    says: str


@dataclass(frozen=True)
class RuleTopic:
    """The rules of one topic, in the order they are written. ``says`` is how they hold,
    "Every one stops the work." or "1 only warns."."""

    id: str
    title: str
    says: str
    rules: tuple[RuleRow, ...]


@dataclass(frozen=True)
class RuleHold:
    """One way a rule can hold.

    ``more`` stands under it, "It still looks and reports, but stops nothing.", or is
    null. ``now`` says that it holds like that today. ``why_not`` says why it cannot hold
    like that, or null, and is said in the place of ``more``. There is no lock beside
    one, since every change of a rule asks for the passkey.
    """

    level: RuleLevel
    says: str
    more: str | None
    now: bool
    why_not: str | None


@dataclass(frozen=True)
class RuleAdding:
    """What "Add a rule" needs. ``holds`` are the ways a new rule can hold, none of them
    now. ``warning`` is what can go wrong, or null. ``why_not`` says why none can be
    added from here, or null, and then ``holds`` is empty."""

    holds: tuple[RuleHold, ...]
    warning: str | None
    why_not: str | None


@dataclass(frozen=True)
class Rulebook:
    """One project's house rules and the buttons of all projects.

    ``asked`` is the first sentence of the screen. Where the rules cannot be read, or
    there are none, ``unread`` says so in its place: one of the two is null. With
    ``unread`` there are no topics and no ``adding``. A project's button says whether its
    rules can be read. ``changed`` are the rules the user
    gave a pass, made looser or gave other words, the newest change first.
    """

    asked: str | None
    projects: tuple[SettingsProject, ...]
    project: str | None
    unread: str | None
    changed: tuple[RuleRow, ...]
    topics: tuple[RuleTopic, ...]
    adding: RuleAdding | None
    technical: tuple[Detail, ...]


# -- one rule ----------------------------------------------------------------------


@dataclass(frozen=True)
class RulePass:
    """One place that may break the rule. ``says`` is for how much of it, until when and
    by whom."""

    path: str
    says: str


@dataclass(frozen=True)
class RuleAct:
    """One row under "Change it".

    ``says`` stands under its title, and ``about`` on its sheet: what it means for how
    the rule holds now. ``warning`` is what can go wrong, or null. It is the plan's too,
    so it is there before anything is filled in and is said once. ``why_not`` says why it
    cannot be done to this rule and what to do instead, or null.
    """

    id: RuleDeed
    title: str
    says: str
    about: str
    warning: str | None
    why_not: str | None


@dataclass(frozen=True)
class Rule:
    """One house rule, whole.

    ``says`` is its first sentence, whether anything is asked and how it stays. ``asks``
    is what it asks, in its own words, and ``facts`` the plain table under it. ``holds``
    are the ways it can hold, the strictest first. ``places`` is where it holds, as it is
    written. ``one_line`` says whether a pass can be for one line of a file: only a rule
    that a program checks has such lines.
    """

    id: str
    project: str
    name: str
    tint: int
    topic: str
    title: str
    says: str
    asks: str
    facts: tuple[Detail, ...]
    passes: tuple[RulePass, ...]
    acts: tuple[RuleAct, ...]
    holds: tuple[RuleHold, ...]
    places: tuple[str, ...]
    one_line: bool
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class FoundLine:
    """One text that breaks the rule now. ``at`` are the lines it stands on, and ``mark``
    names the text, wherever that stands in the file: a pass for it is for each of them."""

    at: tuple[int, ...]
    text: str
    mark: str


@dataclass(frozen=True)
class FoundLines:
    """The lines of one file that break a rule now, the first fifty. ``says`` is said
    where there are none and why, or where there are more, else null."""

    says: str | None
    lines: tuple[FoundLine, ...]


# -- a change ----------------------------------------------------------------------


@dataclass(frozen=True)
class RulePlanning:
    """What is wanted of a house rule, or a new one.

    ``rule`` is null for ``add`` alone. Each act reads its own fields, and the others are
    null: ``pass`` a ``path`` and, for one line, its ``mark``; ``hold`` a ``level``;
    ``words`` what it ``asks`` and its ``places``, each null where it stays; ``add`` a
    ``title``, what it ``asks``, ``places`` and a ``level``. ``places`` is the whole list,
    with commas between them. ``reason`` is why, and is always asked for.
    """

    project: str
    act: Literal["pass", "hold", "words", "remove", "add"]
    rule: str | None
    path: str | None
    mark: str | None
    level: RuleLevel | None
    title: str | None
    asks: str | None
    places: str | None
    reason: str


def places_of(typed: str) -> tuple[str, ...]:
    """A :class:`RulePlanning`'s ``places``, one each. A comma inside of braces is part of
    a place."""
    return tuple(one.strip() for one in re.split(r",(?![^{}]*\})", typed) if one.strip())


@dataclass(frozen=True)
class RulePlanned(Planned):
    """A :class:`Planned` with the rule's name, a new one's too, and ``lines``, the exact
    lines that are signed. It asks for the passkey wherever it can be done at all, and
    ``was`` and ``becomes`` say everything that is signed, in words."""

    title: str
    lines: tuple[str, ...]


GET_RULEBOOK = Route("GET", "/rulebook", answer=Rulebook)
GET_RULE = Route("GET", "/rulebook/rule", answer=Rule)
GET_FOUND_LINES = Route("GET", "/rulebook/lines", answer=FoundLines)
POST_RULE_PLAN = Route("POST", "/rulebook/plan", answer=RulePlanned, request=RulePlanning)
ROUTES = (GET_RULEBOOK, GET_RULE, GET_FOUND_LINES, POST_RULE_PLAN)
