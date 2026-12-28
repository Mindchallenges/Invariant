"""One task, whole: how it stands, what stops it and what may be done (ADR-045 I14).

Part of the feature ``oracle-sessions``. Everything comes from the reads, and what only
the host knows is lent (:class:`Lent`): the last words of its conversation, a step's
words, what this device ran, the ways as values. Nothing here runs, types or evaluates.

**What stops it** (:func:`stopping`, DEC_ADR_044_I5). A checkpoint stops a task once a
step was refused for it, or its agent reported that it does not get on. What the
checkpoints answer now wins over that refusal: one that is no longer owed stops nothing.
Where they cannot be asked now, the refused ones speak from their declaration alone.

:class:`Lent` is an Adapters' port (``patterns.rst#gof.adapter``). The rest are pure
functions over the reads.
"""

from __future__ import annotations

import shlex
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from . import slots
from . import taskwords as words
from .contract.shared import Action, Detail, Opens, Ways
from .contract.tasks import Copied, Far, Happened, Part, Said, Step, Stopped, Task
from .reads import (
    GONE,
    OPEN,
    REPORT,
    Facts,
    Lost,
    Project,
    Reads,
    Session,
    Start,
    comes_back,
    followed,
    session_stop,
    silent,
)
from .reads import Task as Entry

#: How many of what stops it are drawn whole.
SHOWN = 3
#: The screen's name in the app, and of the one that shows a sign-off.
SCREEN, SIGNOFF = "task", "signoff"
#: What a prompt in the conversation is, which is answered there or on the Mac.
PROMPTS = frozenset({"permission", "question"})

#: One thing that stops the work, as ``core/routes.Choices.to_dict`` has it.
Stop = Mapping[str, Any]


class StepWords(Protocol):
    """What a step is called: its name, its button's words, and what it does."""

    @property
    def name(self) -> str: ...

    @property
    def title(self) -> str: ...

    @property
    def says(self) -> str: ...


class WayMaker(Protocol):
    """The engine's ways as the contract's values, in the app's marks."""

    @property
    def for_task(self) -> Callable[[str, str], str]: ...

    def said(self, text: str) -> str: ...

    def follows(self, found: Mapping[str, Any] | None) -> Any: ...

    def lines(self, offer: Mapping[str, Any], place: Callable[[str], str]) -> str: ...

    def ways(self, offers: Iterable[Mapping[str, Any]], withheld: Iterable[Mapping[str, str]],
             then: Callable[[Mapping[str, Any]], str], place: Callable[[str], str]) -> Ways: ...


@dataclass(frozen=True)
class Lent:
    """What a task's screen needs of others, a function each: ``heard`` of the feature's
    own conversation, the rest of the host.

    ``heard`` answers for a conversation, by its row's key, the last thing each of the two
    said, whether it can be written to now, and whether what is asked in it can be
    answered from here. ``step`` names a command, ``ran`` lists what
    a device ran on a row, ``declared`` answers for a checkpoint nobody can ask now.
    """

    heard: Callable[[str], tuple[tuple[Said, ...], bool, bool]]
    step: Callable[[Sequence[str]], StepWords | None]
    ran: Callable[[Any, str], Iterable[Happened]]
    declared: Callable[[str], Stop | None]
    ways: WayMaker


def task(reads: Reads, key: str, features: Sequence[slots.Contribution], lent: Lent,
         device: Any) -> Task | None:
    """The task ``key`` names; ``None`` where the line has none with a conversation on
    record."""
    found = reads.task_of(key)
    if found is None or reads.about(found[2]) is None:
        return None
    project, entry, session = found
    last, can_tell, can_answer = (lent.heard(session.key) if session.window == OPEN
                                  else ((), False, False))
    # A message waits until what is asked is answered, so it is no answer to it.
    now = _now(reads, found, features, lent, can_answer if session.asks in PROMPTS else can_tell)
    facts, first, stops, due, ways = now.facts, now.first, now.stops, now.due, now.ways
    way = _into(session, first) or ways.get(first.way or "")
    answer, step = (way, None) if first.answered else (None, way)
    if due is not None and not _same(due, answer):
        step = due.step
    # Where nothing is asked for, nothing is shown that could be answered.
    stops = stops if first.asks else ()
    untold = next((one for one in (words.UNTOLD_YET, words.UNTOLD_PAUSED, words.TO_KNOW)
                   if one in first.says),
                  words.UNTOLD)
    return Task(
        key=key, project=project.key, name=project.name, tint=project.tint, title=session.title,
        route=_on_route(session, facts), says=first.says, tone=first.tone,
        going=tuple(_going(now, session)),
        stopped=tuple(_stopped(one, lent.ways, session, facts, can_tell)
                      for one in stops[:SHOWN]),
        stopped_more=max(0, len(stops) - SHOWN), signoff=_signs(session.signoff, features),
        answer=answer,
        step=step, last=last,
        conversation=session.key if session.window == OPEN else None,
        closed=(None if session.window == OPEN else words.CLOSED if session.window == GONE
                else untold),
        can_tell=can_tell,
        why_not=(None if can_tell else words.NO_WRITING if session.window == OPEN
                 else words.NOT_TOLD if session.window == GONE else untold),
        far=_far(facts), more=(*now.others, *(one for one in now.added if one is not answer)),
        recent=_recent(facts, lent.ran(device, session.key)), facts=_facts(entry),
        technical=_technical(entry, session, facts, now.start))


# -- what the first line asks for -------------------------------------------------------------


@dataclass(frozen=True)
class Due:
    """The step the engine recommends, with what it goes by (a value)."""

    name: str
    step: Step


@dataclass(frozen=True)
class Now:
    """One task as its first line is chosen: what is so, what stops it, the ways there are,
    and the line itself (a value)."""

    facts: Facts
    stops: Sequence[Stop]
    due: Due | None
    others: tuple[Step, ...]
    added: Sequence[Step]
    ways: Mapping[str, Step | None]
    lost: Lost | None
    first: words.First
    start: Start | None


def _now(reads: Reads, found: tuple[Project, Entry | None, Session],
         features: Sequence[slots.Contribution], lent: Lent, talks: bool) -> Now:
    """How the task stands, for its screen, its card and its conversation alike. ``talks``:
    what is asked can be done in the conversation."""
    project, _entry, session = found
    facts: Facts = reads.about(session)  # type: ignore[assignment]
    stops = stopping(facts, session, lent.declared)
    due = due_step(project, session, facts, lent.step, stops)
    if session.signoff is not None:
        stops = ()      # its own screen has the ways
    back = comes_back(project, session)
    start = next((one for one in project.starts if one.session == session.id), None)
    lost = start.lost if start is not None and not session.landed else None
    added = slots.steps(features, session, reads)
    ways = _ways(session, _signs(session.signoff, features), stops, due, added, talks)
    first = words.first(words.Standing(
        session.signoff is not None, session.asks, bool(stops), session.turn,
        frozenset((sign.kind, sign.cause) for sign in session.calls), session.window, back,
        lost.where if lost is not None else words.ELSEWHERE_ON, frozenset(ways),
        session not in project.stayed, session.landed, session.left, any(sign.kind == words.QUEUED for sign in facts.signs),
        "none" if not facts.own_folder else
        "gone" if any(sign.kind == "stranded" for sign in facts.signs) else "there"))
    return Now(facts, stops, due, _terminal(session, facts, lent), added, ways, lost, first, start)


#: What each recommended step does for a first line. Any other only shows something.
_DOES = {"merge": words.LAND, "review": words.INSPECT, "tests": words.MEND, "doctor": words.MEND,
         "reap": words.MEND, "resume": words.REOPEN, "resume_force": words.REOPEN}
#: The steps of the line that bring a closed conversation back.
_AGAIN = frozenset({"renew", "resume"})


def _ways(session: Session, signs: Opens | None, stops: Sequence[Stop], due: Due | None,
          added: Sequence[Step], talks: bool) -> dict[str, Step | None]:
    """The ways there are now to do what a first line may ask for, each with its step.
    ``None`` is one that is no step: the sign-off's screen, the ways past what stops it, and
    the conversation, whose words are the line's (:func:`_into`). ``talks``: what is asked
    can be done in it."""
    found: dict[str, Step | None] = {}
    if signs is not None:
        found[words.SIGNOFF] = None
    if any(stop["offers"] for stop in stops[:SHOWN]):
        found[words.CHOOSE] = None
    if session.window == OPEN:
        found |= {words.LOOK: None} | ({words.TALK: None} if talks else {})
    if due is not None and due.name in _DOES:
        found[_DOES[due.name]] = due.step
    for step in added:
        if step.action.id == "question":
            found[words.QUESTION] = step
        elif step.action.id in _AGAIN and session.window != OPEN:
            found[words.REOPEN] = step      # the line's own comes before any other
    return found


def _signs(signoff: str | None, features: Sequence[slots.Contribution]) -> Opens | None:
    """The screen of the sign-off that waits, where this app has it."""
    return (Opens("screen", SIGNOFF, {"id": signoff})
            if signoff is not None and slots.there(features, SIGNOFF) else None)


def outside(reads: Reads, session: Session, features: Sequence[slots.Contribution], lent: Lent
            ) -> Iterable[tuple[Literal["signoff", "question", "task", "look"], Step | None]]:
    """What waits for the user outside of the task's conversation, the first to be answered
    first, each with the way there or ``None`` where this app has none: a sign-off, a
    question it filed, and what the task itself calls with. Where this screen would send its
    reader into the conversation, that is where to look."""
    if session.signoff is not None:
        signs = _signs(session.signoff, features)
        yield "signoff", None if signs is None else Step(
            *words.SIGN, Action("signoff", words.SIGN_IT, None, signs, None))
    question = next((step for step in slots.steps(features, session, reads)
                     if step.action.id == "question"), None)
    if question is not None or any(
            (sign.kind, sign.cause) == words.FILED for sign in session.calls):
        yield "question", question
    key = session_stop(session.project, session.id)
    found = reads.task_of(key)
    first = (_now(reads, found, features, lent, True).first
             if found is not None and reads.about(session) is not None else None)
    if first is None or first.there or not first.calls:
        return
    if first.way == words.LOOK:
        yield "look", None
    else:
        yield "task", Step(words.TASK, first.says, Action(
            "task", words.OPEN_TASK, None, Opens("screen", SCREEN, {"key": key}), None))


def _into(session: Session, first: words.First) -> Step | None:
    """The way into the conversation, where that is what the first line speaks of."""
    if not first.answers:
        return None
    return Step(*words.ANSWERS[first.answers],
                Action("conversation", words.OPEN_IT, None,
                       slots.conversation(session.key), None))


def _same(due: Due, answer: Step | None) -> bool:
    """Whether the step is the answer already, or another way to the same."""
    return answer is not None and (answer is due.step or (
        _DOES.get(due.name) == words.REOPEN and answer.action.id in _AGAIN))


# -- how it stands --------------------------------------------------------------------------


def calls(reads: Reads, session: Session, features: Sequence[slots.Contribution],
          lent: Lent) -> bool:
    """Whether the task's screen calls for the user. Its card does so too, or there is
    none: a card never asks for what the screen behind it says nobody asks."""
    found = reads.task_of(session_stop(session.project, session.id))
    if found is None or reads.about(session) is None:
        return True
    return _now(reads, found, features, lent, True).first.calls


def _going(now: Now, session: Session) -> Iterable[str]:
    """What goes on, a sentence each: what is wrong, its agent's word, and where that is."""
    lost, facts, first = now.lost, now.facts, now.first
    if now.start is not None and now.start.proves:
        yield slots.PROVES_FIRST
    if facts.failed is not None:
        yield words.failures(facts.failed)
    if facts.due is not None and facts.due.reason.startswith("rerun_"):
        yield words.ONLY_THERE
    # That nothing happens is news only of an agent that is there.
    quiet = [sign for sign in facts.signs if silent(sign)]
    for kind, cause in [(sign.kind, sign.cause) for sign in facts.signs
                        if sign not in quiet or sign in session.calls]:
        if (kind, cause) not in words.ELSEWHERE and cause != "reported":
            said = words.GOING.get((kind, cause)) or (
                words.GOING.get((kind, "")) if kind != "error" else None)
            if said is not None:
                yield said
    note = words.reported(session.note) if session.asks == REPORT else None
    if note is not None:
        yield note
    if session.window != OPEN:
        if lost is not None:
            yield lost.words
            if lost.where not in first.says:
                yield lost.where
        elif "conversation" not in first.says:
            yield words.CLOSED if session.window == GONE else words.NOT_KNOWN
    elif session.left:
        if words.IS_LEFT not in first.says:
            yield words.IS_LEFT
    elif quiet or session.signoff is not None and session.turn == "busy":
        return          # nobody can tell then whether it is at work, or only waits
    elif session.turn == "background":
        yield words.left_going(*(facts.behind_it or (0, 0))) or words.AT_WORK
    else:
        yield words.AT_WORK if session.turn == "busy" else words.WAITS


# -- its steps ----------------------------------------------------------------------------------


def due_step(project: Project, session: Session, facts: Facts,
             step: Callable[[Sequence[str]], StepWords | None],
             stops: Sequence[Stop] | None = None) -> Due | None:
    """The step the engine recommends for the task, for its screen and for its row among the
    leftovers alike; ``None`` where none can run. ``step`` names a command, and ``stops`` is
    what stops the task, which is worked out where it is not given."""
    # None runs while an answer is waited for.
    if facts.due is None or any(sign.kind == "waiting" for sign in facts.signs):
        return None
    named = step(facts.due.argv) if facts.due.kind in ("run", "terminal") else None
    stopped = stopping(facts, session, lambda _gate: None) if stops is None else stops
    # What stops it is on its screen already.
    if named is None or stopped and named.name == "gates":
        return None
    # Two of them would open, or one nobody needs any more.
    if _DOES.get(named.name) == words.REOPEN and (
            session.landed or comes_back(project, session) is not None):
        return None
    # There is no folder its button could speak of.
    if named.name == "teardown" and not facts.own_folder:
        return None
    return Due(named.name, _step(named, "next", session.key))


def _terminal(session: Session, facts: Facts, lent: Lent) -> tuple[Step, ...]:
    """Its conversation in a terminal, where it can be shown in one."""
    opens = lent.step(("invariant", "oracle", "attach")) if facts.attach is not None else None
    return () if opens is None else (_step(opens, "terminal", facts.attach),)


def _step(named: StepWords, action: str, key: str) -> Step:
    return Step(named.title, named.says, Action(action, named.title, key, None, None))


# -- what stops it --------------------------------------------------------------------------------


def stopping(facts: Facts, session: Session,
             declared: Callable[[str], Stop | None]) -> tuple[Stop, ...]:
    """What stops the task, each with the ways past it as far as they are known now."""
    if not facts.refused and session.asks != REPORT:
        return ()       # what a task owes next on its route is no stop
    answered = facts.asked if not facts.stops_old else frozenset()
    found = list(facts.choices) if answered else []
    found += [declared(gate) or _unknown(gate) for gate in facts.refused if gate not in answered]
    return tuple(found)


def _unknown(gate: str) -> Stop:
    """A checkpoint nobody here has a word of, as a project's own may be."""
    return {"case": {"gates": [gate], "rule": None, "title": None, "found": None, "step": None,
                     "says": []}, "follows": None, "offers": None, "withheld": []}


def rule_of(stop: Stop) -> str:
    """What goes back with a choice: the house rule's id, or the checkpoint's own."""
    case = stop["case"]
    return str(case["rule"] or case["gates"][0])


def open_ways(stop: Stop) -> list[Mapping[str, Any]]:
    """The ways the agent can be told of: not one that is only at the Mac."""
    return [offer for offer in stop["offers"] or () if not offer["at_mac"]]


def _stopped(stop: Stop, ways: WayMaker, session: Session, facts: Facts, can_tell: bool) -> Stopped:
    case, offers = stop["case"], stop["offers"]

    def place(line: str) -> str:
        """The line for this task's own tree, wherever it is typed."""
        typed = ways.for_task(line, session.id)
        return (typed.replace("<the task’s folder>", shlex.quote(facts.folder)) if facts.folder
                else typed)

    def copied(offer: Mapping[str, Any]) -> Copied:
        return (Copied(offer["id"], words.fix(case.get("step")), False) if offer["recommended"]
                else Copied(offer["id"], ways.lines(offer, place), True))

    found, quoted = case.get("found"), bool(case.get("quoted"))
    says = words.inspected(found) if found and quoted else ways.said(found) if found else None
    return Stopped(
        title=case["title"] or words.UNNAMED, rule=rule_of(stop), found=says, follows=ways.follows(stop["follows"]),
        ways=None if offers is None else ways.ways(offers, stop["withheld"], _then, place),
        copies=() if can_tell else tuple(map(copied, offers or ())),
        technical=tuple(Detail(name, value) for name, value in (
            ("Rule", case["rule"]), ("Checkpoint", ", ".join(case["gates"])),
            ("What it said", " ".join(case.get("says") or ())),
            ("What the inspection said", found if says == words.NOT_HELD and quoted else None))
            if value))


def _then(offer: Mapping[str, Any]) -> str:
    return words.then(fix=offer["recommended"], asks=offer["asks"], at_mac=offer["at_mac"])


# -- how far it is, what happened, and what it is -----------------------------------------------


def _on_route(session: Session, facts: Facts) -> str | None:
    """The route it is on, as it stands inside the heading's sentence: "a new feature". One
    that has no words but its own name keeps that as it is written."""
    said = session.route
    return said if said is None or said == facts.route else said[:1].lower() + said[1:]


def _far(facts: Facts) -> Far | None:
    parts = words.ROUTES.get(facts.route or "", ())
    at = next((n for n, part in enumerate(parts) if facts.state in part.states), None)
    if at is None and not facts.parts:
        return None
    says = (words.planned(facts.done, facts.parts) if facts.parts
            else f"It has reached “{parts[at].title}”.")  # type: ignore[index]
    return Far(says, () if at is None else tuple(
        Part(part.title, _part(n, at, len(parts), facts.failed), n == at)
        for n, part in enumerate(parts)))


def _part(n: int, at: int, parts: int, failed: int | None) -> str | None:
    if n == at:
        return words.here(failed)
    return words.DONE if n < at else words.LAST if n == parts - 1 else None


def _recent(facts: Facts, ran: Iterable[Happened]) -> tuple[Happened, ...]:
    told = [Happened(words.EVENTS[event.kind], event.at, None) for event in facts.events
            if event.kind in words.EVENTS]
    return tuple(sorted([*told, *ran], key=lambda one: -one.at))


def _facts(entry: Entry | None) -> tuple[Detail, ...]:
    if entry is None:
        return ()
    said = (("Route", entry.route), ("Runs on", entry.model), ("Effort", entry.effort),
            ("Signed by", entry.signed))
    return tuple(Detail(name, value) for name, value in said if value is not None)


def _technical(entry: Entry | None, session: Session, facts: Facts,
               start: Start | None) -> tuple[Detail, ...]:
    waits = facts.waits_for
    return tuple(Detail(name, value) for name, value in (
        ("Task", session.id), ("Place on the line", entry.id if entry is not None else None),
        ("Work", entry.ref if entry is not None else None), ("Route", facts.route),
        ("State", facts.state), ("Folder", facts.folder), ("Branch", facts.branch),
        ("Conversation", session.key), *followed(start),
        ("Conversation’s own id", next(iter(facts.conversations), None)),
        ("Earlier conversations", ", ".join(facts.conversations[1:])),
        ("Last active", words.at(session.idle_since)),
        ("Program", words.program([(one.pid, one.alive, one.source) for one in facts.programs])
         if facts.programs else None),
        *(("Documents it holds", words.held(one.unit, one.seconds, one.waits, one.stale))
          for one in facts.holds),
        ("Documents it waits for",
         words.queued(waits.unit, waits.position, waits.holder) if waits is not None else None),
        *(("Step owed", words.owed(one.step, one.count, one.since)) for one in facts.owes),
        ("What it reported", facts.reported if session.asks == REPORT else None),
        ("Why its tests run only there",
         words.WHY_ONLY_THERE.get(facts.due.reason) if facts.due is not None else None),
        ("Cannot be read", facts.error))
        if value)
