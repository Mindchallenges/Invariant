"""Asking the questionnaire through a Prompter (ADR-017 D2, D3, D8).

`core/questionnaire` owns the catalogue and everything about it that is not
asking. This module asks: the level once, then each section in catalogue
order, each question shown with its default and where that comes from; every
answer is checked as the configuration it produces and asked again, with the
manifest's reason, when refused. A step the engine ships is asked by code:
the `commands` step here, the others by the caller, handed in as callables.
A scripted answer (`--set`, `--answers`, a flag) is applied as given and
checked as a typed one; with ``asking`` false an unscripted question keeps
its default. After the core, a run that may ask asks the advanced question
and then reviews where each answer goes, any one movable to another level
(D3.3); the `store` step names the one placement (D3). Nothing is written
while asking.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from ....core import questionnaire
from ....core.manifest import Manifest
from ...prompts import Prompter

#: What each level is, as the level question offers it (D4).
LEVEL_DESCRIPTIONS = {
    "user": "defaults: in ~/.invariant/config.yaml, for every project on this machine",
    "store": "the store's own level, shared by every repository it serves",
    "store-repo": "this repository's block in its store",
    "repo": "this project's own manifest",
}

#: The level question.
LEVEL_QUESTION = "Which level do these answers go to?"

#: The commands step's one question (D1: "change any?", default no).
COMMANDS_QUESTION = "Commands: change any of them?"

#: The one question that opens the advanced sections (D3.3, ruling 1).
ADVANCED_QUESTION = "Configure advanced settings?"

#: The review's questions (D3.3): whether to move an answer, which, where.
MOVE_QUESTION = "Move an answer to another level?"
WHICH_ANSWER = "Which answer?"


@dataclass
class Asked:
    """A run's answers so far, and the draft of the levels they make."""

    level: str
    draft: questionnaire.Draft
    answers: list[questionnaire.Answer] = field(default_factory=list)
    #: Every redirect said while asking (D4).
    notes: list[str] = field(default_factory=list)
    #: The keys a scripted answer was applied to (D8).
    applied: set[str] = field(default_factory=set)

    def value(self, key: str, fallback: Any = None) -> Any:
        """The last answer given for ``key``, else ``fallback``."""
        for answer in reversed(self.answers):
            if answer.key == key:
                return answer.value
        return fallback

    def keep(self, answer: questionnaire.Answer) -> None:
        """Keep ``answer``, placed in the draft unless it is the default it
        was shown with: that writes nothing (ruling 4), and the draft already
        resolves it, where a resolved value need not load as written (a
        store record's path reads back absolute)."""
        self.answers.append(answer)
        if answer.value != answer.default:
            self.draft = self.draft.placed(answer.key, answer.value, answer.level)

    def answered(self, key: str | None) -> bool:
        """Whether ``key`` has an answer in this run already."""
        return any(answer.key == key for answer in self.answers)

    def move(self, key: str, level: str) -> str | None:
        """Move the answer to ``key`` to ``level`` (D3.3): re-routed to the
        nearest level that may hold it (D4), and the whole candidate judged
        again. Returns the routing note, if any; refused as
        :class:`questionnaire.Refused`, the answer left where it was."""
        found = [i for i, answer in enumerate(self.answers) if answer.key == key]
        if not found:
            raise questionnaire.Refused(f"there is no answer to {key} to move")
        index = found[-1]
        old = self.answers[index]
        to, note = questionnaire.route(
            key, level, store_project=self.draft.base.store is not None
        )
        self.draft = self.draft.moved(key, old.value, old.level, to)
        self.answers[index] = replace(old, level=to)
        if note is not None:
            self.notes.append(note)
        return note


def typed(value: Any) -> str:
    """``value`` as a person would type it back: a list comma-separated, a
    bool yes or no, nothing for none."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return questionnaire.shown(value)


def heading(question: questionnaire.Question) -> str:
    """The question as asked: its prompt, then its default and provenance."""
    return (
        f"{question.prompt} (now {questionnaire.shown(question.default)}, "
        f"from {question.provenance})"
    )


def ask_level(prompter: Prompter, manifest: Manifest, exclude: Iterable[str] = ()) -> str:
    """D3.1: the level the answers go to, offered as the project has them,
    less ``exclude``: `init`'s store home does not offer `repo`, a pointer it
    does not write (ADR-020 D4)."""
    left = set(exclude)
    options = [
        (t, LEVEL_DESCRIPTIONS[t]) for t in questionnaire.targets(manifest) if t not in left
    ]
    return prompter.choose(LEVEL_QUESTION, options, questionnaire.default_target(manifest))


def ask_sections(
    prompter: Prompter,
    catalogue: questionnaire.Catalogue,
    asked: Asked,
    sections: Iterable[str],
    *,
    given: Mapping[str, questionnaire.Scripted] | None = None,
    prefill: Mapping[str, tuple[Any, str]] | None = None,
    steps: Mapping[str, Callable[[Asked], None]] | None = None,
    asking: bool = True,
    skip: Mapping[str, str] | None = None,
) -> Asked:
    """D3.2: ask ``sections`` in order, into ``asked``.

    ``given`` maps a key to an answer a flag already gave (D8): it is not
    asked, and is checked as a typed answer is; a refusal is raised as
    :class:`questionnaire.Refused`. ``prefill`` maps a key to a default the
    configuration does not resolve by itself and its provenance (D10).
    ``steps`` are the handlers of the steps the caller asks itself. With
    ``asking`` false (``--yes``, or no terminal) a question without a given
    answer is not asked and keeps its default, which writes nothing.
    ``skip`` maps a key another step answers to why: it is said, not asked.
    A question already answered in this run, one a level lists in two
    sections, is asked once (D11), and a choice with one option that is
    already its value is said, not asked.
    """
    given = given or {}
    prefill = prefill or {}
    steps = steps or {}
    skip = skip or {}
    for sid in sections:
        section = catalogue.sections[sid]
        prompter.say(f"-- {section.title}")
        for entry in section.questions:
            if entry.kind == "step" and entry.id in steps:
                steps[entry.id](asked)
                continue
            questions = questionnaire.resolve_entry(
                asked.draft.manifest(), asked.level, sid, entry
            )
            if entry.kind == "step" and entry.id == "commands":
                _commands(prompter, questions, asked, given, asking)
                continue
            for question in questions:
                if question.key is None or asked.answered(question.key):
                    continue
                if question.key in skip:
                    prompter.say(f"{question.key}: {skip[question.key]}")
                    continue
                if _only_choice(question):
                    prompter.say(
                        f"{question.key}: {questionnaire.shown(question.default)} "
                        f"(the only choice here)"
                    )
                    continue
                if question.key in prefill:
                    value, label = prefill[question.key]
                    question = replace(question, default=value, provenance=label)
                if question.key in given:
                    apply_given(prompter, question, asked, given[question.key])
                elif asking:
                    ask_one(prompter, question, asked)
    return asked


def _only_choice(question: questionnaire.Question) -> bool:
    """A choice with one option, which is already its value: nothing to ask."""
    return (
        question.kind == "choice"
        and question.choices is not None
        and len(question.choices) == 1
        and question.choices[0] == question.default
    )


def ask_advanced(
    prompter: Prompter,
    catalogue: questionnaire.Catalogue,
    asked: Asked,
    **sections: Any,
) -> bool:
    """D3.3: "Configure advanced settings?", default no; yes asks the
    advanced sections in order, through `ask_sections` with ``sections``'
    keywords. Returns whether they were asked."""
    if not catalogue.advanced:
        return False
    titles = ", ".join(catalogue.sections[sid].title for sid in catalogue.advanced)
    answer = prompter.choose(
        ADVANCED_QUESTION,
        [("no", "keep them as they resolve"), ("yes", f"ask them: {titles}")],
        "no",
    )
    if answer != "yes":
        return False
    ask_sections(prompter, catalogue, asked, catalogue.advanced, **sections)
    return True


def review(
    prompter: Prompter,
    asked: Asked,
    levels: Sequence[str],
    listed: Callable[[questionnaire.Answer], bool] | None = None,
) -> None:
    """D3.3: where each answer goes. Every answer the plan writes, with its
    level, then "move an answer to another level?", default no, until no;
    ``levels`` are those the run offers, and ``listed`` picks the answers
    the review lists (`init` leaves out its own)."""
    while True:
        answers = [a for a in asked.answers if listed is None or listed(a)]
        rows, _plan = questionnaire.placed(asked.draft.base, answers)
        if not rows:
            prompter.say("where each answer goes: nothing to write")
            return
        prompter.say(
            "\n".join(
                [
                    "where each answer goes:",
                    *(
                        f"  {row.key}: {questionnaire.shown(row.value)} at {row.level}"
                        + (", removed there: the levels below resolve it" if row.removed else "")
                        for row in rows
                    ),
                ]
            )
        )
        move = prompter.choose(
            MOVE_QUESTION,
            [("no", "write them as listed"), ("yes", "move one to another level")],
            "no",
        )
        if move != "yes":
            return
        key = prompter.choose(
            WHICH_ANSWER,
            [(row.key, f"{questionnaire.shown(row.value)} at {row.level}") for row in rows],
            rows[0].key,
        )
        current = next(row.level for row in rows if row.key == key)
        level = prompter.choose(
            f"Which level for {key}?",
            [(t, LEVEL_DESCRIPTIONS[t]) for t in levels],
            current if current in levels else levels[0],
        )
        try:
            note = asked.move(key, level)
        except questionnaire.Refused as exc:
            prompter.say(f"refused: {exc}")
            continue
        if note is not None:
            prompter.say(note)


def store_step(prompter: Prompter, asked: Asked, root: Path | None) -> None:
    """The `store` step (D3): it asks no path of its own. The store is the
    home's, one per project, so it names the placement the records under
    `store` use, or says no record is under one."""
    records = asked.draft.manifest().get("records") or {}
    under = [record for record, location in records.items() if location == "store"]
    if not under or root is None:
        prompter.say("store: no record is under store here, so no store is placed")
        return
    prompter.say(
        f"store: the records under store ({', '.join(under)}) live in the store "
        f"{root}: one store per project"
    )


def apply_rest(
    prompter: Prompter,
    catalogue: questionnaire.Catalogue,
    asked: Asked,
    given: Mapping[str, questionnaire.Scripted],
) -> Asked:
    """Every given answer the sections asked did not reach, applied in
    catalogue order: a scripted answer to a section not asked this run
    (``--set session.push=true`` beside the core) is still an answer (D8)."""
    rest = [key for key in given if key not in asked.applied]
    if not rest:
        return asked
    questions = questionnaire.resolve(
        catalogue, asked.draft.manifest(), asked.level, list(catalogue.sections)
    )
    for question in questions:
        if question.key in rest and question.key not in asked.applied:
            apply_given(prompter, question, asked, given[question.key])
    return asked


def destination(
    prompter: Prompter,
    question: questionnaire.Question,
    asked: Asked,
    target: str | None = None,
) -> str:
    level, note = questionnaire.route(
        str(question.key),
        target or asked.level,
        store_project=asked.draft.base.store is not None,
    )
    if note is not None:
        prompter.say(note)
        asked.notes.append(note)
    return level


def apply_given(
    prompter: Prompter,
    question: questionnaire.Question,
    asked: Asked,
    given: questionnaire.Scripted,
) -> None:
    """A flag's answer to ``question``, checked as a typed one is (D6, D8),
    at its own level when it names one; refused as
    :class:`questionnaire.Refused`, naming the flag, the value and why."""
    value, flag = questionnaire.reused(question, given.value), given.flag
    if given.level is not None:
        offered = questionnaire.targets(asked.draft.base)
        if given.level not in offered:
            raise questionnaire.Refused(
                f"{flag}: the level {given.level!r} is not one this project has; "
                f"it has {', '.join(offered)}"
            )
    level = destination(prompter, question, asked, given.level)
    reason = questionnaire.check(question, value, asked.draft, level)
    if reason is not None:
        raise questionnaire.Refused(f"{flag} {typed(value)}: {reason}")
    prompter.say(f"{question.key}: {questionnaire.shown(value)} (given by {flag})")
    asked.applied.add(str(question.key))
    asked.keep(questionnaire.Answer(question.key, value, level, question.default))


def ask_one(prompter: Prompter, question: questionnaire.Question, asked: Asked) -> None:
    """One question, asked until its answer is accepted (D6).

    The default shown is accepted as it is: it is what the configuration
    resolves to now, and accepting it writes nothing (ruling 4). Judging it
    again would ask forever after a default that fails a check load does not
    make, a hand-written command of the wrong shape (ruling 13), at a
    terminal whose end of input answers every question with its default.
    """
    level = destination(prompter, question, asked)
    while True:
        try:
            value = _read(prompter, question)
        except questionnaire.Refused as exc:
            prompter.say(f"refused: {exc}")
            continue
        if value == question.default:
            break
        reason = questionnaire.check(question, value, asked.draft, level)
        if reason is None:
            break
        prompter.say(f"refused: {reason}")
    asked.keep(questionnaire.Answer(str(question.key), value, level, question.default))


def _read(prompter: Prompter, question: questionnaire.Question) -> Any:
    """The answer to ``question``: a choice chosen, any other kind typed."""
    if question.kind == "choice" and question.choices:
        keys = [str(c) for c in question.choices]
        default = str(question.default) if str(question.default) in keys else keys[0]
        return prompter.choose(heading(question), [(k, "") for k in keys], default)
    if question.kind == "bool":
        options = [("yes", ""), ("no", "")]
        return prompter.choose(heading(question), options, typed(bool(question.default))) == "yes"
    shown = typed(question.default)
    text = prompter.ask(heading(question), shown)
    if text.strip() == shown.strip():
        # The default as shown is the default, whatever its kind reads back
        # as: `{}` typed back is not the mapping it shows.
        return question.default
    return questionnaire.parse_answer(question, text)


def _commands(
    prompter: Prompter,
    questions: list[questionnaire.Question],
    asked: Asked,
    given: Mapping[str, questionnaire.Scripted] | None = None,
    asking: bool = True,
) -> None:
    """The commands step (D1): every command of every declared ecosystem in
    one table with its default and provenance, then "change any?", default
    no; yes walks them one by one. Empty keeps a command's default. A
    project declares at least one ecosystem, so the table is never empty.

    A scripted command is applied first and left out of the table; with
    ``asking`` false nothing more is shown or asked (D8)."""
    given = given or {}
    for question in questions:
        if question.key in given:
            apply_given(prompter, question, asked, given[question.key])
    questions = [q for q in questions if q.key not in given]
    if not asking or not questions:
        return
    width = max(len(str(q.key)) for q in questions)
    values = [questionnaire.shown(q.default) for q in questions]
    value_width = max(len(v) for v in values)
    prompter.say(
        "\n".join(
            [
                "commands (default, and where it comes from):",
                *(
                    f"  {q.key:<{width}}  {v:<{value_width}}  {q.provenance}"
                    for q, v in zip(questions, values, strict=True)
                ),
            ]
        )
    )
    change = prompter.choose(
        COMMANDS_QUESTION,
        [("no", "keep them"), ("yes", "walk them one by one")],
        "no",
    )
    if change != "yes":
        return
    for question in questions:
        ask_one(prompter, replace(question, prompt=str(question.key)), asked)


class Defaults:
    """The prompter of a run that may not ask (``--yes``, or no terminal):
    every choice and question takes its default, and what is said is kept
    for the run's report."""

    def __init__(self) -> None:
        self.said: list[str] = []

    def say(self, text: str) -> None:
        self.said.append(text)

    def choose(self, question: str, options, default: str) -> str:
        return default

    def ask(self, question: str, default: str = "") -> str:
        return default


def say_notes(prompter: Prompter, notes: Iterable[str]) -> list[str]:
    """Say each plan note (ruling 12) and return them for the report."""
    said = list(notes)
    for note in said:
        prompter.say(note)
    return said

