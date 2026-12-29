"""What the app's house rules ask of a project (ADR-045 I19B), beside ``cli/main.py``.

:class:`HouseRules` fills the port ``RuleDesk`` of ``oracle/rulebook``, which only the
composition root may import. It gives facts: how each rule stands, why the commands would
refuse to change it, and what a change would write, by the planners the commands use. A
sentence of the screen is the feature's, and nothing of a project is written here:
``cli/ruling_commit`` says whether it could be, as it does for the commands.

New words and new rules reach their command in a private file that is there while the
command runs and at no other time.
"""

from __future__ import annotations

import datetime
import re
import shlex
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Any

import yaml

from ..core import git, guidelines, onelook, routes, yamlread
from ..core.guidelines import (
    YOUR_OWN,
    Guideline,
    GuidelineException,
    Ruleset,
    Ruling,
    Section,
)
from ..core.manifest import project_relative
from ..core.rules import (
    RuleContext,
    breaks_in_file,
    change_tree,
    guidelines_tree,
    policy_relpath,
    ruleset_or_refuse,
)
from ..domains.guidelines import EditRefused, GuidelinesDomain, RulingEdit
from ..oracle.contract.rulebook import places_of
from .ruling_commit import Admit, not_now, shown
from .run_wiring import HandedFiles

#: Every way a rule can hold, the strictest first.
LEVELS = ("blocker", "warn", guidelines.OFF)


# -- the desk of the app's house rules ---------------------------------------------------


@dataclass(frozen=True)
class RuleAsKept:
    """One rule as the feature reads it (``oracle/rulebook.HouseRule``)."""

    id: str
    topic: str
    title: str
    asks: str
    level: str
    places: tuple[str, ...]
    but_not: tuple[str, ...]
    checked_by: str
    came: str
    passes: tuple[GuidelineException, ...]
    ruled: Ruling | None
    reworded: str | None
    refused: Mapping[str, str]


@dataclass(frozen=True)
class RulesAsKept:
    """A project's rules as the feature reads them (``oracle/rulebook.Book``)."""

    file: str
    keeps_rulings: bool
    topics: tuple[Section, ...]
    rules: tuple[RuleAsKept, ...]
    own_topic: str = YOUR_OWN["title"]
    removing: str = guidelines.REMOVING


@dataclass(frozen=True)
class BrokenLine:
    """One line that breaks a rule now (``oracle/rulebook.Break``)."""

    at: int
    text: str
    mark: str


def _nothing() -> None:
    """What needs nothing beside its arguments."""


@dataclass(frozen=True)
class RuleDraft:
    """A change as its command would make it (``oracle/rulebook.Drafted``)."""

    refused: str | None
    digest: str = ""
    lines: tuple[str, ...] = ()
    argv: tuple[str, ...] = ()
    line: str = ""
    before: Callable[[], None] = _nothing
    after: Callable[[], None] = _nothing


@dataclass(frozen=True)
class _Told:
    """A change as its command is told of it: the plan it makes, its name, its options and
    what follows them, and the text of the file it reads, if it reads one."""

    plan: Callable[..., RulingEdit]
    command: str
    options: tuple[str, ...] = ()
    named: tuple[str, ...] = ()
    text: str | None = None


class HouseRules:
    """``oracle/rulebook.RuleDesk`` over the projects' own files: an Adapter
    (``patterns.rst#gof.adapter``).

    ``home`` is Oracle's folder on this Mac, ``rules`` what a project's rules are read
    with, in its main checkout and never in a task's own, ``admit`` who holds its
    documents, and ``load`` how a ruleset is read (``oracle/keptrules`` reads one again
    only where it would be another).
    """

    def __init__(self, home: Path, *, rules: Callable[[Path], RuleContext],
                 admit: Callable[[Path], Admit], today: Callable[[], datetime.date],
                 load: Callable[..., Ruleset] = guidelines.load) -> None:
        self._files = HandedFiles(home, "rule")
        self._rules = rules
        self._admit = admit
        self._today = today
        self._load = load
        #: Each project's rules as the feature reads them, and the ruleset they were made of.
        self._books: dict[Path, tuple[Ruleset, RulesAsKept]] = {}

    # -- reading -------------------------------------------------------------------------

    def expects(self, roots: Sequence[Path]) -> None:
        """Git says where each one's records and rules lie, and is asked for all of them at once."""
        onelook.ahead(partial(ask, root) for root in roots for ask in (git.common_dir, git.toplevel))

    def book(self, root: Path) -> RulesAsKept | None:
        return self._as_read(root, self._rules(root))[1]

    def looks_at(self, root: Path, rule: str, path: str) -> bool | None:
        rules = self._rules(root)
        ruleset, _book = self._as_read(root, rules)
        spelled = project_relative(path)
        if spelled is None or not (change_tree(rules) / spelled).is_file():
            return None
        held = None if ruleset is None else ruleset.any_rule(rule)
        return held is not None and guidelines.covers(held, spelled)

    def breaks(self, root: Path, rule: str, path: str) -> Sequence[BrokenLine] | None:
        rules = self._rules(root)
        ruleset, _book = self._as_read(root, rules)
        spelled = project_relative(path)
        found = None if ruleset is None or spelled is None else breaks_in_file(
            rules, ruleset, rule, spelled)
        if not found:
            return None if found is None else []
        # Split as the evaluator counts them, so a line is the one it names.
        lines = (change_tree(rules) / str(spelled)).read_text(encoding="utf-8").split("\n")
        return [BrokenLine(one.line, lines[one.line - 1].strip(), one.fingerprint)
                for one in found]

    def _as_read(self, root: Path, rules: RuleContext
                 ) -> tuple[Ruleset | None, RulesAsKept | None]:
        """The rules as they are now, and the same as the feature reads them, which is made
        once for each ruleset."""
        ruleset = ruleset_or_refuse(rules, self._load)
        if ruleset is None:
            return None, None
        source = policy_relpath(rules, rules.manifest.get("guidelines.ruleset"))
        held = self._books.get(root)
        if held is not None and held[0] is ruleset and held[1].file == str(source):
            return held
        book = RulesAsKept(
            file=str(source), keeps_rulings=ruleset.version >= 2, topics=ruleset.sections,
            own_topic=next((one.title for one in ruleset.sections if one.id == YOUR_OWN["id"]),
                           YOUR_OWN["title"]),
            rules=tuple(_kept(ruleset, rule) for rule in _in_order(
                ruleset, guidelines_tree(rules) / str(source))))
        self._books[root] = (ruleset, book)
        return ruleset, book

    # -- a change --------------------------------------------------------------------------

    def draft(self, root: Path, wanted: Any, by: str) -> RuleDraft:
        rules, admit = self._rules(root), self._admit(root)
        ruleset, _book = self._as_read(root, rules)
        if ruleset is None:
            return RuleDraft("unfit")
        told = _TOLD[wanted.act](GuidelinesDomain(rules, admit=admit), ruleset, wanted)
        if isinstance(told, str):
            return RuleDraft(told)
        try:
            edit = told.plan(by=by or "<who>", reason=wanted.reason, today=self._today())
        except EditRefused:
            return RuleDraft("unfit")
        why = "unwritable" if edit.after is None else not_now(rules, edit, admit)
        words = self._files.hold(told.text) if told.text else None
        return RuleDraft(
            why, edit.digest(), tuple(shown(edit)),
            self._argv(root, wanted, told, edit, words and words.path), _line(root, told),
            *((words.before, words.after) if words else ()))

    @staticmethod
    def _argv(root: Path, wanted: Any, told: _Told, edit: RulingEdit, file: Path | None
              ) -> tuple[str, ...]:
        """The command held to this plan. What may begin with a stroke stands after two,
        and a reason is one word with its option."""
        return ("guidelines", told.command, *told.options, f"--project={root}", "--commit",
                f"--if-plan={edit.digest()}", f"--reason={wanted.reason}", "--",
                *(told.named if file is None else (str(file),)))


def _in_order(ruleset: Ruleset, path: Path) -> list[Guideline]:
    """Every rule, the switched off among them, as they are written; those that follow
    from a list come last."""
    if not ruleset.paused:
        return list(ruleset.rules)
    written = yamlread.safe_load(path.read_text(encoding="utf-8")).get("rules") or []
    at = {rule.get("id"): number for number, rule in enumerate(written)}
    return sorted((*ruleset.rules, *ruleset.paused),
                  key=lambda rule: at.get(rule.id, len(written)))


def _kept(ruleset: Ruleset, rule: Guideline) -> RuleAsKept:
    came = ("layers" if rule.layer is not None else "plug-ins" if rule.plugin_rule is not None
            else "default" if rule.origin is not None else "own")
    checked = ("agent" if rule.judged else "checkpoint" if rule.check.kind == "engine"
               else "program")
    return RuleAsKept(
        id=rule.id, topic=rule.section, title=rule.title, asks=rule.statement.strip(),
        level=rule.severity, places=rule.applies_to, but_not=rule.exclude, checked_by=checked,
        came=came, passes=tuple(map(_as_a_file, rule.exceptions)), ruled=rule.ruled,
        reworded=rule.amended[-1].on if rule.amended else None,
        refused=_refusals(ruleset, rule))


def _as_a_file(given: GuidelineException) -> GuidelineException:
    """A pass with the file it is for as a person knows it, not as a pattern spells it."""
    return replace(given, path=routes.one_file(given.path) or given.path)


def _refusals(ruleset: Ruleset, rule: Guideline) -> dict[str, str]:
    """Why each act would be refused, as the commands refuse it, in plain words."""
    found = {"pass": guidelines.exception_refusal(ruleset, rule),
             "words": guidelines.amending_refusal(ruleset, rule),
             "remove": guidelines.removal_refusal(ruleset, rule)}
    for level in LEVELS:
        if level != rule.severity:
            ask = (guidelines.lowering_refusal if _lower(level, rule.severity)
                   else guidelines.raising_refusal)
            found[level] = ask(ruleset, rule.id, level)
    return {act: refusal.plain for act, refusal in found.items() if refusal is not None}


def _lower(level: str, now: str) -> bool:
    return LEVELS.index(level) > LEVELS.index(now)


# -- what each act tells its command ------------------------------------------------------


def _pass(domain: GuidelinesDomain, ruleset: Ruleset, wanted: Any) -> _Told | str:
    """One file, or with a mark one line of it. A path is taken as it is, never as a
    pattern: what a pattern would read in it stands for itself."""
    spelled = project_relative(wanted.path or "")
    if spelled in (None, "."):
        return "unfit"
    path = routes.as_itself(str(spelled))
    held = ruleset.any_rule(wanted.rule)
    if held is not None and any(one.path == path and one.fingerprint in (None, wanted.mark)
                                for one in held.exceptions):
        return "stands"
    return _Told(
        lambda **said: domain.plan_except(wanted.rule, path, fingerprint=wanted.mark, **said),
        "except", (f"--fingerprint={wanted.mark}",) if wanted.mark else (), (wanted.rule, path))


def _hold(domain: GuidelinesDomain, ruleset: Ruleset, wanted: Any) -> _Told | str:
    now = guidelines.severity_of(ruleset, wanted.rule)
    if now is None:
        return "unfit"
    if now == wanted.level:
        return "stands"
    lower = _lower(wanted.level, now)
    plan = domain.plan_loosen if lower else domain.plan_tighten
    return _Told(lambda **said: plan(wanted.rule, level=wanted.level, **said),
                 "loosen" if lower else "tighten", (f"--level={wanted.level}",), (wanted.rule,))


def _words(domain: GuidelinesDomain, ruleset: Ruleset, wanted: Any) -> _Told | str:
    held = ruleset.any_rule(wanted.rule)
    if held is None:
        return "unfit"
    changed: dict[str, Any] = {}
    if wanted.asks is not None and wanted.asks.split() != held.statement.split():
        changed["statement"] = wanted.asks
    if wanted.places is not None:
        places = _places(wanted.places)
        if places is None:
            return "unfit"
        if set(places) != set(held.applies_to):
            changed["places"] = places
    if not changed:
        return "stands"
    text = _yaml({"own_words": True, "rules": [{"id": held.id, **changed}]})
    return _Told(lambda **said: domain.plan_amend(text, **said), "amend", text=text)


def _remove(domain: GuidelinesDomain, ruleset: Ruleset, wanted: Any) -> _Told | str:
    return _Told(lambda **said: domain.plan_retire(wanted.rule, **said), "retire",
                 named=(wanted.rule,))


def _add(domain: GuidelinesDomain, ruleset: Ruleset, wanted: Any) -> _Told | str:
    """A rule in the user's words: judged by an agent, in design and in review, by what a
    change cites. It names no case in which nothing is owed, since the app says that every
    change in its places is held to it, and one of comments alone is such a change."""
    places = _places(wanted.places or "")
    if places is None or not (wanted.title and wanted.asks):
        return "unfit"
    rule = {
        "id": _id_of(wanted.title, ruleset), "section": YOUR_OWN["id"], "title": wanted.title,
        "statement": wanted.asks, "severity": wanted.level, "owner": "user",
        "phases": ["design", "review"], "applies_to": places,
        "check": {"kind": "judgement", "evidence": "citation", "scope": "diff"}}
    there = any(one.id == YOUR_OWN["id"] for one in ruleset.sections)
    text = _yaml({**({} if there else {"sections": [YOUR_OWN]}), "rules": [rule]})
    return _Told(lambda **said: domain.plan_add(text, **said), "add", text=text)


_TOLD: Mapping[str, Callable[[GuidelinesDomain, Ruleset, Any], _Told | str]] = {
    "pass": _pass, "hold": _hold, "words": _words, "remove": _remove, "add": _add}


def _places(typed: str) -> list[str] | None:
    """The places as they are typed, each once; ``None`` where one of them names nothing in
    the project."""
    places = list(dict.fromkeys(places_of(typed)))
    fit = [one for one in places
           if project_relative(one) not in (None, ".") and not re.search(r"\s", one)]
    return places if places and fit == places else None


def _id_of(title: str, ruleset: Ruleset) -> str:
    """An id made from a rule's name, with a number where one had it before."""
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    name = "-".join(re.findall(r"[a-z0-9]+", plain)) or "rule"
    taken = {one.id for one in (*ruleset.rules, *ruleset.paused, *ruleset.retired)}
    found, number = f"{YOUR_OWN['id']}.{name}", 1
    while found in taken:
        number += 1
        found = f"{YOUR_OWN['id']}.{name}-{number}"
    return found


def _yaml(document: Mapping[str, Any]) -> str:
    return yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=88)


def _line(root: Path, told: _Told) -> str:
    """What a person types for it at the Mac."""
    named = (shlex.join(told.named) if told.text is None else "<file with the change>")
    dashes = "-- " if any(one.startswith("-") for one in told.named) else ""
    return " ".join([
        "invariant guidelines", told.command, *(shlex.quote(one) for one in told.options),
        f"--project {shlex.quote(str(root))} --commit --by <your name> --reason <why>",
        dashes + named])
