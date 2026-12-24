"""What `configure` asks before it loosens a locked setting (ADR-045 I17).

The answers are given one by one; what needs the user's word among them is
asked once, for all of it together, before anything is written. The word is
kept beside the values as a typed confirmation, as `config set` keeps it. A run
that may not ask writes none of it and names the command that asks for the
passkey instead.

Beside the ``configure`` plug-in, which is handed :func:`allow`: what is locked
is the settings', not the questionnaire's.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from ..core import questionnaire, rulings, settings
from ..core.errors import UsageError
from ..core.settings import Facts
from ..core.settings_walk import Change, locked
from ..domains.settingplaces import Word
from ..domains.settings import today
from .prompts import Prompter

QUESTION = "These loosen what is locked. Change them?"


@dataclass(frozen=True)
class Locks:
    """What the composition root hands in: the facts of a comparison, and who
    keeps the user's word for their own file."""

    facts_of: Callable[[Any], Facts]
    keep: Callable[[Word], None]


@dataclass(frozen=True)
class Allowed:
    """The write plan with the user's word in it, and what of it belongs to the
    user's own file, told once that is written."""

    plan: questionnaire.WritePlan
    words: tuple[Word, ...] = ()
    keep: Callable[[Word], None] | None = None

    def written(self) -> None:
        """The plan is written: keep the user's word for their own file."""
        for word in self.words:
            self.keep(word)  # type: ignore[misc]


def allow(draft: questionnaire.Draft, plan: questionnaire.WritePlan, prompter: Prompter | None,
          locks: Locks) -> Allowed:
    """``plan`` once the user allowed what is locked in it. :class:`UsageError`
    where they did not, or where nobody can be asked."""
    before = questionnaire.Draft(draft.base).manifest(env={})
    with rulings.collecting():
        after = draft.manifest(env={})
    facts = locks.facts_of(after)
    changes = locked(before, after, facts)
    if not changes:
        return Allowed(plan)
    if prompter is None:
        raise UsageError(_nobody(changes))
    by, reason = _asked(changes, prompter, facts)
    users = {key for write in plan.writes if write.level == "user"
             for key in _dotted(write.sets)}
    own = [change for change in changes if change.key not in users]
    said = {"by": by, "date": today(), "reason": reason}
    needed = {one.key for one in rulings.loosenings(after)} - {
        one.key for one in rulings.loosenings(before)}
    entries: dict[str, Any] = {key: dict(said) for key in sorted(needed)}
    for change in own:
        name = change.found.part if change.found.entry.base == "enforcement.rules" else (
            rulings.PROFILE_KEY if change.key == "enforcement.profile" else None)
        if name not in needed:
            entries[rulings.SETTING_PREFIX + change.key] = {**said, rulings.VALUE: change.becomes}
    return Allowed(
        _with(plan, entries, questionnaire.default_target(draft.base)) if entries else plan,
        tuple(Word(change.key, change.becomes, **said) for change in changes
              if change.key in users), locks.keep)


def _asked(changes: Sequence[Change], prompter: Prompter, facts: Facts) -> tuple[str, str]:
    for change in changes:
        prompter.say(f"{change.found.name}: {settings.in_words(change.key, change.was, facts)} -> "
                     f"{settings.in_words(change.key, change.becomes, facts)}")
    for warning in dict.fromkeys(
            settings.warning(change.key, change.was, change.becomes, facts) for change in changes):
        if warning is not None:
            prompter.say(f"!! WARNING: {warning}")
    if prompter.choose(QUESTION, [("no", "write nothing"), ("yes", "change them")], "no") != "yes":
        raise UsageError("nothing was written: you said no to what is locked")
    by, reason = prompter.ask("Who allows it?"), prompter.ask("Why?")
    if not by or not reason:
        raise UsageError("nothing was written: a change of what is locked says who allows it, "
                         "and why")
    return by, reason


def _nobody(changes: Sequence[Change]) -> str:
    return ("nothing was written: these need the user's word, and nobody can be asked here. Run "
            "each with their passkey instead: " + "; ".join(
                f"invariant config set {change.key} <value> --to <signer>" for change in changes))


def _dotted(node: Mapping[str, Any], prefix: str = "") -> list[str]:
    found = []
    for key, value in node.items():
        found.append(f"{prefix}{key}")
        if isinstance(value, Mapping):
            found += _dotted(value, f"{prefix}{key}.")
    return found


def _with(plan: questionnaire.WritePlan, entries: Mapping[str, Any], level: str
          ) -> questionnaire.WritePlan:
    """The plan with the rulings among what the project's own level gains."""
    writes = [write for write in plan.writes if write.level != level]
    own = plan.at(level)
    enforcement = dict(own.sets.get("enforcement") or {})
    enforcement["rulings"] = {**(enforcement.get("rulings") or {}), **entries}
    writes.append(replace(own, sets={**own.sets, "enforcement": enforcement}))
    return replace(plan, writes=tuple(writes))
