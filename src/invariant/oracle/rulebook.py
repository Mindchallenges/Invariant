"""A project's house rules, for the app (ADR-045 I19, I19B).

Part of the feature ``oracle-settings``. What the rules are, why one may not be changed
and what a change would write is asked of :class:`RuleDesk`, which gives facts; every
sentence is ``oracle/rulewords``'. A change goes the settings' own way
(``oracle/settingturns``), by the command an agent would propose.

**What each act is stands in one table,** :data:`ACTS`: what has to be filled in, what can go
wrong with it by itself, why what was picked is not open, the look at its file, how it was
and how it becomes, and what is said once it is done. Planning goes through it and knows
none by name.

**A change is shown, sealed and looked at again.** What was drafted, the lines a pass is for
and the warning of a task under way are in the turn's digest, so whatever moves in between makes it another
change, and nobody signs without having been told.
"""

from __future__ import annotations

import datetime
import functools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol, get_args

from ..core.errors import InvariantError
from ..core.signing import Signer
from ..domains.settings import MOVED_ON
from . import rulewords as words
from .contract import rulebook as contract
from .contract.rulebook import RuleLevel, RulePlanning, places_of
from .contract.shared import Detail, SettingsProject
from .routes import Answer, Call, Data, Endpoint, Refused
from .settingturns import NO_PROJECT
from .signedruns import Offered, Told, Turns

if TYPE_CHECKING:
    from .settings import Named

#: The app's two screens for them.
RULES, RULE = "rules", "rule"
#: The most a plan may be: a rule's own words can be long.
PLAN_CAP = 16 * 1024

WHO = "--by <your name> --reason <why>"
#: What is run at the Mac, each with what ``rulewords`` says it does.
BEGIN = Detail(words.BEGIN, "invariant guidelines adopt")
WHAT_IS_WRONG = Detail(words.WHAT_IS_WRONG, "invariant check guidelines.ruleset_valid")
NEWER = Detail(words.NEWER, "invariant guidelines adopt")
SHOW = Detail(words.SHOW, "invariant guidelines show")
PAGES = Detail(words.PAGES, "invariant check guidelines.generated_current")
ADD = Detail(words.ADD, f"invariant guidelines add <file with the rule> {WHO}")
#: How the list a rule follows from is changed.
OF_A_LIST = {
    "layers": (
        Detail(words.LOOSER_LAYERS,
               f"invariant guidelines loosen layers --level <warn or off> {WHO}"),
        Detail(words.STRICTER_LAYERS,
               f"invariant guidelines tighten layers --level <warn or blocker> {WHO}")),
    "plug-ins": (SHOW,)}

#: Why no change can be written, as :class:`Drafted` says it: the rules say that already;
#: what was typed is none of theirs; something private is in it; the rules cannot be
#: changed in place; they have changes nobody kept; a merge or another change is under way
#: there; its history gives no answer; a task has the documents; a page made from the
#: rules was changed by hand; the pages cannot be made of the rules as they would be.
NoDraft = Literal["stands", "unfit", "private", "unwritable", "unsaved", "under-way",
                  "unanswered", "held", "pages", "unmade"]
NO_DRAFT: tuple[NoDraft, ...] = get_args(NoDraft)


# -- what is asked of the project -----------------------------------------------------


class RuleWord(Protocol):
    """One ruling on a rule or a pass (``patterns.rst#domain.value-object``): whose it is,
    and its day, "2026-12-10"."""

    @property
    def by(self) -> str: ...

    @property
    def date(self) -> str: ...


class Pass(Protocol):
    """One place that may break a rule (``patterns.rst#domain.value-object``).
    ``fingerprint`` is the mark of the one line it is for, ``None`` for the whole file, and
    ``ruled`` ``None`` where nobody ruled on it."""

    @property
    def path(self) -> str: ...

    @property
    def fingerprint(self) -> str | None: ...

    @property
    def ruled(self) -> RuleWord | None: ...


class Topic(Protocol):
    """One topic of the rules (``patterns.rst#domain.value-object``)."""

    @property
    def id(self) -> str: ...

    @property
    def title(self) -> str: ...


class HouseRule(Protocol):
    """One house rule as it is written (``patterns.rst#domain.value-object``).

    ``topic`` is its topic's id, ``places`` where it holds and ``but_not`` what is taken
    out of those. ``came`` says where it is from: the project's own, one every project
    starts with, or one that follows from the list of layers or of plug-ins. ``ruled`` is
    the last ruling on the rule itself, and ``reworded`` the day its words or places were
    last changed. ``refused`` says in plain words why it cannot have a ``pass``, other
    ``words``, a removal (``remove``), or each level it cannot hold at (``blocker``,
    ``warn``, ``off``); what can be done is not in it.
    """

    @property
    def id(self) -> str: ...

    @property
    def topic(self) -> str: ...

    @property
    def title(self) -> str: ...

    @property
    def asks(self) -> str: ...

    @property
    def level(self) -> RuleLevel: ...

    @property
    def places(self) -> Sequence[str]: ...

    @property
    def but_not(self) -> Sequence[str]: ...

    @property
    def checked_by(self) -> Literal["agent", "program", "checkpoint"]: ...

    @property
    def came(self) -> Literal["own", "default", "layers", "plug-ins"]: ...

    @property
    def passes(self) -> Sequence[Pass]: ...

    @property
    def ruled(self) -> RuleWord | None: ...

    @property
    def reworded(self) -> str | None: ...

    @property
    def refused(self) -> Mapping[str, str]: ...


class Book(Protocol):
    """A project's house rules as they were read (``patterns.rst#domain.value-object``).

    ``file`` is where they are, for what is technical. ``keeps_rulings`` is false for the
    older form, which has no place for one, so nothing in it can be changed from here.
    ``topics`` and ``rules`` are in the order they are written, those that are switched off
    among them. ``own_topic`` is the title of the topic a new rule goes into, whether it is
    there yet or not. ``removing`` is what can go wrong when a rule is removed, in the words
    the command has for it.
    """

    @property
    def file(self) -> str: ...

    @property
    def keeps_rulings(self) -> bool: ...

    @property
    def topics(self) -> Sequence[Topic]: ...

    @property
    def rules(self) -> Sequence[HouseRule]: ...

    @property
    def own_topic(self) -> str: ...

    @property
    def removing(self) -> str: ...


class Break(Protocol):
    """One line of a file that breaks a rule now (``patterns.rst#domain.value-object``).
    ``mark`` names its text, so two lines with the same text have the same."""

    @property
    def at(self) -> int: ...

    @property
    def text(self) -> str: ...

    @property
    def mark(self) -> str: ...


class Drafted(Protocol):
    """A change as its command would make it (``patterns.rst#domain.value-object``).

    ``refused`` says why it cannot be made, and is ``None`` where it can. ``lines`` are the
    exact lines that would be signed, there wherever they can be made. ``digest`` is the
    plan's, over the rules as they are, the entry and the act. ``argv`` is what ``invariant``
    is given to write it, held to that plan, without who is asked (``--to``), and ``line``
    what a person types for it at the Mac.
    """

    @property
    def refused(self) -> NoDraft | None: ...

    @property
    def digest(self) -> str: ...

    @property
    def lines(self) -> Sequence[str]: ...

    @property
    def argv(self) -> Sequence[str]: ...

    @property
    def line(self) -> str: ...

    def before(self) -> None:
        """Make what the command needs beside its arguments, right before it starts."""

    def after(self) -> None:
        """Put that away. It is called once more than needed at most, and raises nothing."""


class RuleDesk(Protocol):
    """What is asked of a project about its house rules: an Adapter's port
    (``patterns.rst#gof.adapter``) that ``cli/rule_wiring`` fills. ``root`` is the project's
    folder. Rules that cannot be read raise :class:`~invariant.core.errors.InvariantError`,
    whose text is not for a person, from every method."""

    def expects(self, roots: Sequence[Path]) -> None:
        """The books of these are asked for next, so what takes long of them may begin now, side
        by side. Nothing is answered, and nothing raised."""

    def book(self, root: Path) -> Book | None:
        """The rules as they are now; ``None`` where it has none."""

    def looks_at(self, root: Path, rule: str, path: str) -> bool | None:
        """Whether the rule looks at this file; ``None`` where the project has no such
        file."""

    def breaks(self, root: Path, rule: str, path: str) -> Sequence[Break] | None:
        """The lines of a file that break the rule now, in their order, without those that
        have a pass; ``None`` where nobody can tell, which is not the same as none. Asked
        only of a rule that a program checks."""

    def draft(self, root: Path, wanted: RulePlanning, by: str) -> Drafted:
        """What ``wanted`` would write. ``by`` is who is asked to sign it, or empty where
        nobody can be, and then nothing of the draft is ever run."""


# -- one subject's routes -----------------------------------------------------------------


@dataclass(frozen=True)
class _Of:
    """A project with its rules as they are now, and who is looking
    (``patterns.rst#domain.value-object``)."""

    project: Named
    book: Book
    #: The one name every passkey that can sign goes by, or ``None``.
    you: str | None
    today: datetime.date

    def rule(self, id_: str | None) -> HouseRule | None:
        return next((one for one in self.book.rules if one.id == id_), None)


@dataclass(frozen=True)
class _Wanted:
    """A change that was asked for and can be drafted (``patterns.rst#domain.value-object``).
    ``rule`` is ``None`` for a new one alone. ``line`` is the text a pass for one line is for,
    and ``at`` where it stands now."""

    of: _Of
    asked: RulePlanning
    rule: HouseRule | None
    line: str | None = None
    at: tuple[int, ...] = ()

    @property
    def title(self) -> str:
        return self.asked.title or "" if self.rule is None else self.rule.title


@dataclass(frozen=True)
class _Act:
    """What may be done to the rules, as :data:`ACTS` has it. ``needs`` are the fields that
    have to be filled in beside the reason, and of ``some`` one at least."""

    was: Callable[[_Wanted], str]
    becomes: Callable[[_Wanted], str]
    done: Callable[[_Wanted], str]
    needs: tuple[str, ...] = ()
    some: tuple[str, ...] = ()
    #: Whether it makes a rule, so that there is none yet.
    new: bool = False
    #: Whether the rule asks for less from then on.
    looser: Callable[[_Wanted], bool] = lambda it: False
    #: What can go wrong with it whatever is under way.
    alone: Callable[[Book], str | None] = lambda book: None
    #: Why what was picked is not open, though the act itself is.
    not_open: Callable[[_Wanted], str | None] = lambda it: None
    #: A look at the project before anything is drafted: the change with what was found
    #: there, or why it can be none.
    looked: Callable[[RuleDesk, _Wanted], tuple[_Wanted, str | None]] = lambda desk, it: (it, None)
    #: Its own words for why nothing can be written.
    unlike: Mapping[NoDraft, str] = field(default_factory=dict)
    #: Where it holds once it is done, and from when.
    holds: Callable[[_Wanted], str] = lambda it: words.from_the_next(it.of.project.name)

    def missing(self, asked: RulePlanning) -> str | None:
        """The first field that is still to be filled in, or ``None``."""
        given = [one for one in self.some if getattr(asked, one) is not None]
        return next((one for one in (*self.needs, *given, "reason")
                     if not getattr(asked, one)), None)

    def nothing(self, asked: RulePlanning) -> bool:
        """Whether it would leave everything as it is."""
        return bool(self.some) and all(getattr(asked, one) is None for one in self.some)


@dataclass(frozen=True)
class _Judged:
    """A change as it is judged now (``patterns.rst#domain.value-object``). ``draft`` is
    ``None`` where it did not come to one."""

    it: _Wanted
    draft: Drafted | None
    refused: str | None
    warning: str | None

    @property
    def asked(self) -> RulePlanning:
        return self.it.asked

    @property
    def digest(self) -> str:
        """What a turn is a seal of: whatever is said of the change, so that nobody signs
        what is not so any more. The name in front keeps it from being another kind of
        plan's."""
        return repr(("house-rule", self.asked.project, self.draft and self.draft.digest,
                     self.warning, self.it.line, self.it.at))


def _rule(it: _Wanted) -> HouseRule:
    assert it.rule is not None  # only a new rule has none
    return it.rule


def _held(it: _Wanted) -> str:
    return words.HOLDS[_rule(it).level]


def _level(it: _Wanted) -> RuleLevel:
    assert it.asked.level is not None  # an act that reads it needs it
    return it.asked.level


def _lower(it: _Wanted) -> bool:
    return words.LEVELS.index(_level(it)) > words.LEVELS.index(_rule(it).level)


def _way_not_open(it: _Wanted) -> str | None:
    return next((way.why_not for way in words.holds(_rule(it)) if way.level == it.asked.level),
                None)


def _words_were(it: _Wanted) -> str:
    rule = _rule(it)
    return _in_words(rule.asks if it.asked.asks is not None else None,
                     rule.places if it.asked.places is not None else ())


def _words_become(it: _Wanted) -> str:
    rule, places = _rule(it), places_of(it.asked.places or "")
    gone = [one for one in rule.places if one not in places] if places else []
    return _in_words(
        it.asked.asks, places, words.not_there(gone) if gone else None,
        words.HOLDS_NOBODY if rule.level == "off" else None,
        words.goes_on(rule) if it.asked.asks is None else words.goes_on_unread(rule))


def _words_hold(it: _Wanted) -> str:
    name = it.of.project.name
    return words.not_yet(name) if _rule(it).level == "off" else words.from_the_next(name)


def _in_words(asks: str | None, places: Sequence[str], *more: str | None) -> str:
    return "\n".join(filter(None, (
        asks, words.it_holds_in(places) if places else None, *more)))


# -- a look at the project -----------------------------------------------------------------


def _not_there(desk: RuleDesk, of: _Of, rule: HouseRule, path: str) -> str | None:
    """Why a file is none the rule could get a pass for, or ``None``."""
    looks = desk.looks_at(of.project.root, rule.id, path)
    if looks is None:
        return words.NO_FILE.format(project=of.project.name)
    return None if looks else words.NOT_LOOKED_AT


def _found(desk: RuleDesk, of: _Of, rule: HouseRule, path: str
           ) -> tuple[contract.FoundLine, ...] | None:
    """What breaks the rule in a file, the same text once with each of its lines; ``None``
    where nobody can tell."""
    breaks = desk.breaks(of.project.root, rule.id, path)
    if breaks is None:
        return None
    at: dict[str, tuple[str, list[int]]] = {}
    for one in breaks:
        at.setdefault(one.mark, (one.text, []))[1].append(one.at)
    return tuple(contract.FoundLine(tuple(lines), text, mark)
                 for mark, (text, lines) in at.items())


def _with_its_file(desk: RuleDesk, it: _Wanted) -> tuple[_Wanted, str | None]:
    """A pass with the text it is for, or why it can be none."""
    rule, path, mark = _rule(it), it.asked.path or "", it.asked.mark
    why = _not_there(desk, it.of, rule, path)
    if why is not None:
        return it, why
    held = {one.fingerprint for one in rule.passes if one.path == path}
    if None in held:
        return it, words.HAS_PASS
    if mark is None:
        return it, None
    if mark in held:
        return it, words.LINE_HAS_PASS
    if not _has_lines(rule):
        return it, words.NO_LINES
    found = _found(desk, it.of, rule, path)
    if found is None:
        return it, words.NOT_TOLD
    line = next((one for one in found if one.mark == mark), None)
    return (it, words.LINE_MOVED) if line is None else (
        replace(it, line=line.text, at=line.at), None)


#: Each act: how it was, how it becomes, what is said once it is written, and what else has
#: to be known of it.
ACTS: Mapping[str, _Act] = {
    "pass": _Act(
        was=lambda it: words.asks_here(it.asked.path or ""),
        becomes=lambda it: words.asks_nothing(it.asked.path or "", it.line, it.at),
        done=lambda it: words.may_break(it.asked.path or "", it.line, it.at), needs=("path",),
        looser=lambda it: True, looked=_with_its_file, unlike=words.OF_A_PASS),
    "hold": _Act(
        was=_held,
        becomes=lambda it: _in_words(words.HOLDS[_level(it)], (), words.goes_on(_rule(it))),
        done=lambda it: words.together(words.HOLDS_NOW[_level(it)], words.goes_on(_rule(it))),
        needs=("level",), looser=_lower, not_open=_way_not_open),
    "words": _Act(
        was=_words_were, becomes=_words_become,
        done=lambda it: words.words_now(_rule(it), it.asked.asks,
                                        places_of(it.asked.places or "")),
        some=("asks", "places"), holds=_words_hold),
    "remove": _Act(
        was=_held,
        becomes=lambda it: _in_words(words.GONE_FOR_GOOD, (), words.goes_on(_rule(it))),
        done=lambda it: words.together(words.REMOVED, words.goes_on(_rule(it))),
        looser=lambda it: True, alone=lambda book: book.removing),
    "add": _Act(
        was=lambda it: words.NO_SUCH_RULE,
        becomes=lambda it: _in_words(
            it.asked.asks, places_of(it.asked.places or ""), words.HOLDS[_level(it)],
            words.stands_under(it.of.book.own_topic)),
        done=lambda it: words.ADDED, needs=("title", "asks", "places", "level"), new=True,
        # A rule that nobody looks at is none to begin with.
        not_open=lambda it: words.MISSING["level"] if it.asked.level == "off" else None)}


class Rulebooks:
    """A project's house rules: the list, one rule, the lines of a file, and each change.

    ``projects`` are the registered ones, ``signers`` who can sign, and ``under_way`` says
    how many tasks are under way in the project of a key, or ``None`` where nobody can
    tell. ``command`` is how ``invariant`` is started, before its own arguments.
    """

    def __init__(self, desk: RuleDesk, projects: Callable[[], Sequence[Named]],
                 signers: Callable[[], Sequence[Signer]],
                 under_way: Callable[[str], int | None], turns: Turns,
                 command: Sequence[str]) -> None:
        self._desk = desk
        self._projects = projects
        self._signers = signers
        self._under_way = under_way
        self._turns = turns
        self._command = tuple(command)

    def endpoints(self) -> tuple[Endpoint, ...]:
        return (Endpoint(contract.GET_RULEBOOK, self._list, packs=True),
                Endpoint(contract.GET_RULE, self._one),
                Endpoint(contract.GET_FOUND_LINES, self._lines),
                Endpoint(contract.POST_RULE_PLAN, self._plan, cap=PLAN_CAP))

    # -- reading -----------------------------------------------------------------------

    def _book_of(self, project: Named) -> tuple[Book | None, str | None]:
        """A project's rules, and why they cannot be read; neither where it has none."""
        try:
            return self._desk.book(project.root), None
        except (InvariantError, OSError):
            return None, words.UNREAD.format(project=project.name)

    def _of(self, project: Named, now: float) -> _Of | Refused:
        """The same with who is looking, or why there is nothing to show."""
        book, unread = self._book_of(project)
        if unread is not None:
            return Refused(HTTPStatus.CONFLICT, unread)
        if book is None:
            return Refused(HTTPStatus.CONFLICT, words.NONE.format(project=project.name))
        names = {signer.name for signer in self._signers()}
        return _Of(project, book, names.pop() if len(names) == 1 else None,
                   datetime.datetime.fromtimestamp(now).astimezone().date())

    def _named(self, key: str) -> Named | None:
        return next((one for one in self._projects() if one.key == key), None)

    def _asked_for(self, call: Call, project: str) -> _Of | Refused:
        """The rules of the project that was asked for."""
        named = self._named(project)
        if named is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        return self._of(named, call.clock())

    def _list(self, call: Call) -> Answer:
        projects = tuple(self._projects())
        key = call.query.get("project") or (projects[0].key if projects else None)
        if key is None:
            return Data(contract.Rulebook(None, (), None, words.NOBODY, (), (), None, ()))
        if all(one.key != key for one in projects):
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        self._desk.expects([one.root for one in projects])
        buttons = tuple(SettingsProject(one.key, one.name, one.tint, self._book_of(one)[1])
                        for one in projects)
        shown, unread = next((project, button.unread) for project, button in zip(
            projects, buttons, strict=True) if project.key == key)
        of = self._of(shown, call.clock())
        if isinstance(of, Refused):
            return Data(contract.Rulebook(
                None, buttons, key, of.sentence, (), (), None,
                (BEGIN if unread is None else WHAT_IS_WRONG,)))
        return Data(self._book(of, buttons))

    def _book(self, of: _Of, buttons: tuple[SettingsProject, ...]) -> contract.Rulebook:
        book = of.book
        changed = sorted(((said, rule) for rule in book.rules
                          if (said := words.changed(rule, of.you, of.today)) is not None),
                         key=lambda one: one[0][1], reverse=True)
        topics = ((topic, [rule for rule in book.rules if rule.topic == topic.id])
                  for topic in book.topics)
        return contract.Rulebook(
            asked=words.ASKED if book.keeps_rulings else words.ONLY_READ, projects=buttons,
            project=of.project.key, unread=None,
            changed=tuple(contract.RuleRow(rule.id, rule.title, said)
                          for (said, _), rule in changed),
            topics=tuple(contract.RuleTopic(
                topic.id, topic.title, words.topic([rule.level for rule in rules]),
                tuple(contract.RuleRow(rule.id, rule.title, words.HOLDS[rule.level])
                      for rule in rules)) for topic, rules in topics if rules),
            adding=contract.RuleAdding(words.NEW_HOLDS, self._careful(of, "add"), None)
            if book.keeps_rulings else contract.RuleAdding((), None, words.OLDER),
            technical=(Detail(words.FILE, book.file), SHOW,
                       *((ADD, PAGES) if book.keeps_rulings else (NEWER,))))

    def _careful(self, of: _Of, act: str) -> str | None:
        """What can go wrong with a change there, from the moment its sheet opens."""
        return words.careful(of.project.name, self._under_way(of.project.key),
                             ACTS[act].alone(of.book))

    # -- one rule ------------------------------------------------------------------------

    def _one(self, call: Call) -> Answer:
        of = self._asked_for(call, call.query.get("project", ""))
        if isinstance(of, Refused):
            return of
        rule = of.rule(call.query.get("id"))
        if rule is None:
            return Refused(HTTPStatus.NOT_FOUND, words.GONE)
        project, book = of.project, of.book
        topic = next((one.title for one in book.topics if one.id == rule.topic), "")
        return Data(contract.Rule(
            id=rule.id, project=project.key, name=project.name, tint=project.tint, topic=topic,
            title=rule.title, says=words.stays(rule.level, book.keeps_rulings), asks=rule.asks,
            facts=words.facts(rule, project.name, of.you, of.today),
            passes=tuple(contract.RulePass(one.path, words.standing(one, of.you, of.today))
                         for one in rule.passes),
            acts=self._acts(of, rule), holds=words.holds(rule),
            places=tuple(rule.places), one_line=_has_lines(rule),
            technical=(Detail(words.ID, rule.id), Detail(words.FILE, book.file),
                       *(Detail(words.HOLDS_IN, one) for one in rule.places),
                       *(Detail(words.NOT_IN, one) for one in rule.but_not),
                       *self._at_the_mac(of, rule))))

    @staticmethod
    def _at_the_mac(of: _Of, rule: HouseRule) -> tuple[Detail, ...]:
        """What is run at the Mac where it cannot be changed from here."""
        if not of.book.keeps_rulings:
            return (NEWER,)
        return (*OF_A_LIST.get(rule.came, (SHOW,)), PAGES)

    def _acts(self, of: _Of, rule: HouseRule) -> tuple[contract.RuleAct, ...]:
        return tuple(contract.RuleAct(
            act, row.title(rule), row.says(rule, _has_lines(rule)), row.about(rule),
            None if why else self._careful(of, act), why)
            for act, row in words.ROWS.items()
            for why in (words.closed(act, rule, of.book.keeps_rulings),))

    # -- the lines of a file ----------------------------------------------------------------

    def _lines(self, call: Call) -> Answer:
        of = self._asked_for(call, call.query.get("project", ""))
        if isinstance(of, Refused):
            return of
        rule = of.rule(call.query.get("id"))
        if rule is None:
            return Refused(HTTPStatus.NOT_FOUND, words.GONE)
        path = _path(call.query.get("path", ""))
        try:
            why = words.NO_LINES if not _has_lines(rule) else _not_there(self._desk, of, rule, path)
            found = () if why is not None else _found(self._desk, of, rule, path)
        except (InvariantError, OSError):
            return Refused(HTTPStatus.CONFLICT, words.UNREAD.format(project=of.project.name))
        if found is None:
            found, why = (), words.NOT_TOLD
        elif why is None and not found:
            why = words.NOTHING_BREAKS
        return Data(contract.FoundLines(why or words.first_of(len(found)), found[:words.MOST]))

    # -- a change ----------------------------------------------------------------------------

    def _plan(self, call: Call) -> Answer:
        asked: RulePlanning = call.request
        by = self._turns.signer(call.rp_id)
        try:
            found = self._judged(asked, by, call.clock())
        except (InvariantError, OSError):
            return self._unread(asked.project)
        return found if isinstance(found, Refused) else Data(self._planned(call, found, by))

    def _unread(self, key: str) -> Refused:
        named = self._named(key)
        return (Refused(HTTPStatus.NOT_FOUND, NO_PROJECT) if named is None
                else Refused(HTTPStatus.CONFLICT, words.UNREAD.format(project=named.name)))

    def _judged(self, asked: RulePlanning, by: str, now: float) -> _Judged | Refused:
        """The change as it is now: what it would write, or why it cannot be made."""
        named = self._named(asked.project)
        if named is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        of = self._of(named, now)
        if isinstance(of, Refused):
            return of
        act = ACTS[asked.act]
        rule = None if act.new else of.rule(asked.rule)
        if rule is None and not act.new:
            return Refused(HTTPStatus.NOT_FOUND, words.GONE)
        it = _Wanted(of, _as_meant(asked, rule), rule)
        warning = self._careful(of, asked.act)
        why = self._cannot(it)
        if why is None:
            it, why = act.looked(self._desk, it)
        if why is not None:
            return _Judged(it, None, why, warning)
        draft = self._desk.draft(named.root, it.asked, by)
        if draft.refused is not None:
            why = words.not_drafted(draft.refused, it.asked, named.name, act.unlike)
        return _Judged(it, draft, why, warning)

    @staticmethod
    def _cannot(it: _Wanted) -> str | None:
        """Why the change cannot be drafted: nothing may be changed here, this rule may
        not, or it is not filled in."""
        asked, act, keeps = it.asked, ACTS[it.asked.act], it.of.book.keeps_rulings
        if it.rule is None:
            why = None if keeps else words.OLDER
        else:
            why = words.closed(asked.act, it.rule, keeps)  # type: ignore[arg-type]
        why = why or act.not_open(it)
        if why is not None:
            return why
        if act.nothing(asked):
            return words.STANDS_ALREADY
        empty = act.missing(asked)
        return None if empty is None else words.MISSING[empty]

    def _planned(self, call: Call, judged: _Judged, by: str) -> contract.RulePlanned:
        it, draft, act = judged.it, judged.draft, ACTS[judged.it.asked.act]
        turn, signing = None, None
        if judged.refused is None and draft is not None:
            why = functools.cache(lambda: self._moved(judged, by, call.clock) or "")
            turn = self._turns.offer(call.device.id, judged.digest, Offered(
                self._argv(judged, by), True, "house-rule",
                moved=lambda: self._moved(judged, by, call.clock),
                done=lambda said: Told(act.done(it), act.holds(it)),
                # The command's own reason names ids and options, so it is not said here.
                failed=lambda said: Told(why()), before=draft.before, after=draft.after))
            signing = self._turns.signing(call.rp_id, draft.line)
        return contract.RulePlanned(
            turn, judged.refused, words.within(it.of.project.name), act.was(it) if draft is not None else "",
            act.becomes(it) if draft is not None else None, turn is not None,
            None if turn is None else words.ALLOWS_MORE if act.looser(it) else words.EVERY_CHANGE,
            judged.warning, (), signing, it.title, tuple(draft.lines) if draft is not None else ())

    def _argv(self, judged: _Judged, by: str) -> tuple[str, ...]:
        """The one command that writes it, held to what was shown. What comes after the two
        strokes is no option, so who is asked stands before them."""
        assert judged.draft is not None  # nothing is offered without one
        argv = [*self._command, "--json", *judged.draft.argv]
        at = argv.index("--") if "--" in argv else len(argv)
        return (*argv[:at], "--to", by, *argv[at:])

    def _moved(self, judged: _Judged, by: str, clock: Callable[[], float]) -> str | None:
        """Why the change is not what was shown any more, or ``None``."""
        try:
            now = self._judged(judged.asked, by, clock())
        except (InvariantError, OSError):
            return self._unread(judged.asked.project).sentence
        if isinstance(now, Refused):
            return now.sentence
        return now.refused or (None if now.digest == judged.digest else MOVED_ON)


def _has_lines(rule: HouseRule) -> bool:
    """Whether one line of a file can break it: only what a program checks has such."""
    return rule.checked_by == "program"


def _path(typed: str) -> str:
    """A file as it was typed, without what a phone puts around it."""
    return typed.strip().removeprefix("./")


def _as_meant(asked: RulePlanning, rule: HouseRule | None) -> RulePlanning:
    """What was typed, without what is around it and without what stays as it is."""
    def text(typed: str | None) -> str | None:
        return None if typed is None else typed.strip()
    asks, places = text(asked.asks), text(asked.places)
    if rule is not None:
        asks = None if asks == rule.asks.strip() else asks
        places = None if places is not None and places_of(places) == tuple(rule.places) else places
    return replace(asked, path=None if asked.path is None else _path(asked.path),
                   title=text(asked.title), asks=asks, places=places, reason=asked.reason.strip())
