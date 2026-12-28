"""What the app says of a task, on its screen and on its card (ADR-045 I14, ruling 37).

Tables, each asked in its order: :data:`FIRST` is the first line, whether anything is
asked, which way there is to do it, and what comes if nothing is done; :data:`ROUTES` the parts of each route that is
shipped; :data:`CAUSES` what a card says of each cause; :data:`EVENTS` what happened.
:func:`choice` is the one message that tells an agent which way past a rule the user
chose. A new kind of wait, route or event is one more entry.

The causes, states and events keep the engine's names as keys. No sentence holds an id
or a command. Tables and pure functions, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Literal

from ..core.plainwords import plain
from .contract.shared import CardKind
from .reads import (  # noqa: F401 - how a time is said, for the screens too
    GONE,
    ITSELF,
    OPEN,
    REFUSED,
    REPLY,
    REPORT,
    RESUMED,
    at,
    lasted,
)
from .reads import UNTOLD as UNTOLD_
from .slots import ANSWERED_THERE, while_going

Tone = Literal["plain", "warn", "bad"]

NO_TASK = "This task is not on the line any more."
#: When the terminal a conversation runs in has to be started anew (``signals.INHERITED_ENV``).
START_ANEW = ("It may be drawn wrong and not be kept whole on the Mac. Once nothing is under way in "
              "Terminal there, quit it and open it again.")
CLOSED = "Its conversation is closed."
REOPENS = "Its conversation closed, and it reopens by itself."
RESUMES = "Its conversation closed, and it reopens once you resume the project."
IS_LEFT = "The agent is not in its conversation any more."
NOT_KNOWN = "It cannot be told whether its conversation is still open."
UNTOLD = f"{NOT_KNOWN} Look on the Mac."
#: The same where nothing is asked, so that it asks for nothing either.
TO_KNOW = f"{NOT_KNOWN} To know, look on the Mac."
#: The same while the line looks after it, and while the project is paused.
UNTOLD_YET = ("It cannot be told yet whether its conversation is still open. If it is closed, it "
              "reopens by itself.")
UNTOLD_PAUSED = f"{NOT_KNOWN} If it is closed, it reopens once you resume the project."
#: Where to act on a closed conversation nothing here can reopen.
ELSEWHERE_ON = "Go on with it in a new conversation on the Mac."
NOT_TOLD = "Its conversation is closed, so nothing can be sent to its agent."
NO_WRITING = "This page cannot write to the task’s conversation. Answer it on the Mac."
#: What a checkpoint goes by that has no title.
UNNAMED = "A checkpoint"


# -- the first line ------------------------------------------------------------------------

#: The ways to do what a first line asks for. Each is there or not (``Standing.ways``), and
#: ``taskscreen`` knows what each is on the screen.
SIGNOFF = "signoff"      #: the request's own screen
QUESTION = "question"    #: the filed question's own screen
TALK = "talk"            #: its conversation, which can be written to
LOOK = "look"            #: its conversation, which can be read
CHOOSE = "choose"        #: the ways past what stops it
LAND, INSPECT = "land", "inspect"
MEND = "mend"            #: a step that puts right what is wrong, or shows it
REOPEN = "reopen"


@dataclass(frozen=True)
class Standing:
    """What the first line is chosen by (a value): whether a sign-off waits, what the
    task asks, whether something stops it, whether its agent is at work or left work
    going, what calls (``Session.calls``), its window, how that comes back where it is not
    open and whether the line has the task, where to act on one that is gone, whether it has
    landed and how its folder is, whether its agent is not there any more, whether it waits
    for documents another task has, and the ways that are there."""

    signoff: bool
    asks: str | None
    stopped: bool
    turn: str | None
    causes: frozenset[tuple[str, str]]
    window: str
    back: str | None
    where: str
    ways: frozenset[str]
    on_line: bool = True
    landed: bool = False
    left: bool = False
    queued: bool = False
    folder: Literal["there", "gone", "none"] = "there"

    def has(self, kind: str, cause: str | None = None) -> bool:
        return any(kind == one and cause in (None, why) for one, why in self.causes)

    @property
    def busy(self) -> bool:
        return self.turn in ("busy", "background")

    @property
    def silent(self) -> bool:
        """Whether nothing was heard for longer than it should."""
        return self.has("stalled") or any(
            kind == "stuck" and cause != "reported" for kind, cause in self.causes)

    @property
    def goes_on(self) -> bool:
        """Whether its agent is known to go on, by itself or once what it left is done."""
        return self.open and self.busy and not self.silent

    @property
    def rests(self) -> bool:
        """Whether it is known that nothing changes by itself."""
        return (self.window != UNTOLD_ and self.back is None and not self.silent
                and not (self.open and self.busy))

    @property
    def open(self) -> bool:
        """Whether an agent is there."""
        return self.window == OPEN and not self.left

    @property
    def stands(self) -> str:
        """How a conversation that is not open is."""
        if self.window == OPEN:
            return IS_LEFT
        if self.window != GONE and self.has("untold"):
            return NOT_KNOWN
        return not_open(self.window, self.back)


def not_open(window: str, back: str | None) -> str:
    """How a conversation is that is not open: whether that is known, and how it comes
    ``back``."""
    if window != GONE:
        return {ITSELF: UNTOLD_YET, RESUMED: UNTOLD_PAUSED}.get(back or "", NOT_KNOWN)
    return {ITSELF: REOPENS, RESUMED: RESUMES}.get(back or "", CLOSED)


@dataclass(frozen=True)
class First:
    """One first line: when it holds, what it says, the way it needs, and its tone.

    ``way`` is what does what it asks for: without that way the line does not hold, so none
    asks for something that cannot be done here. ``None`` is a line that asks for nothing,
    or says itself what to do on the Mac. ``answers`` names the words of a way into the
    conversation (:data:`ANSWERS`). ``{stands}`` in it is how the conversation is and
    ``{where}`` where to act. ``there``: what it speaks of stands in the conversation too,
    which says so itself."""

    holds: Callable[[Standing], bool]
    says: str
    way: str | None = None
    tone: Tone = "warn"
    answers: str = ""
    there: bool = False

    @property
    def calls(self) -> bool:
        """Whether the user is called."""
        return self.tone != "plain"

    @property
    def asks(self) -> bool:
        return not self.says.startswith(NOTHING)

    @property
    def answered(self) -> bool:
        """Whether its way stands right under it. That is so where an agent waits, and where
        nothing goes on before its conversation is open again. What else can be done about a
        task is its suggested next step, after what is going on (board 21)."""
        return self.way in (TALK, QUESTION, REOPEN)


NOTHING = "No calls for you here."
#: How a way into the conversation is called there, by what is asked.
ANSWERS: Mapping[str, tuple[str, str]] = {
    "permission": (
        "Answer the agent",
        ("It asks for your permission in its conversation, where you see exactly what for.")),
    "question": ("Answer the agent", "It asks you something in its conversation."),
    REPORT: ("Write to the agent", "Tell it in its conversation how to go on."),
    "docs": ("Write to the agent", "Tell it in its conversation that it can go on."),
    "stopped": ("Write to the agent", "Tell it in its conversation what to do about it."),
    "refused": ("Write to the agent", "Tell it in its conversation to go on."),
    LOOK: ("Look at its conversation", "What it did last stands there."),
}
#: The words of the button into the conversation.
OPEN_IT = "Open the conversation"
#: The way to a sign-off from the conversation, and its button.
SIGN = ("Look at the sign-off", "What it asks you to sign, what follows, and what else you could choose.")
SIGN_IT = "Look at it"
#: The way to the task from its conversation, and its button. What it calls with is its line.
TASK, OPEN_TASK = "Look at its task", "Open the task"
#: What the scan says of a task that waits for documents another one has.
QUEUED = "docs_queued"
#: What the scan says of a task whose question was filed.
FILED = ("waiting", "filed")


def _in_conversation(holds: Callable[[Standing], bool], answers: str, says: str) -> tuple[First, ...]:
    """What is done by writing to an agent that is there: from here where that works, else on
    the Mac. ``{on}`` in ``says`` is where."""
    def there(standing: Standing) -> bool:
        return standing.open and holds(standing)

    return (First(there, says.replace("{on}", ""), TALK, answers=answers, there=True),
            First(there, says.replace("{on}", " on the Mac"), there=True))


def _wrong(standing: Standing) -> bool:
    """Whether something is wrong that wants a look: with the task itself, or with an agent
    that is there."""
    return standing.silent or standing.has("error") or standing.has("stranded")


#: What comes of doing nothing, where that is known (:attr:`Standing.rests`), and what goes on.
_STAYS = " If you do nothing, it stays as it is."
_GOES_ON = " Its agent goes on meanwhile."

#: What holds an agent comes first; then what is finished or wrong; then how it is. An agent
#: is said to wait only while its conversation is open.
FIRST: tuple[First, ...] = (
    First(lambda s: s.signoff and s.open,
          "The agent waits for your sign-off. What it asks for is not done before you answer.",
          SIGNOFF),
    First(lambda s: s.signoff and s.open,
          "The agent waits for your sign-off. Answer it on the Mac: what it asks for is not done "
          "before you do."),
    First(lambda s: s.signoff, "{stands} Its sign-off still waits for your answer.", SIGNOFF),
    First(lambda s: s.signoff,
          "{stands} Its sign-off still waits for your answer: give it on the Mac."),
    # It was filed, so that the agent can do meanwhile what does not hang on it.
    First(lambda s: s.asks == "filed" and s.open and s.busy,
          "The agent has asked you a question. What hangs on it waits for your answer.", QUESTION),
    First(lambda s: s.asks == "filed" and s.open,
          "The agent has asked you a question. It goes on once you have answered it.", QUESTION),
    First(lambda s: s.asks == "filed" and s.open,
          "The agent has asked you a question. Answer it in its conversation on the Mac."),
    First(lambda s: s.asks == "filed", "{stands} Its question to you is still open.", QUESTION),
    First(lambda s: s.asks == "filed",
          "{stands} Its question to you is still open: answer it on the Mac."),
    *(one for asked in ("permission", "question") for one in _in_conversation(
        lambda s, asked=asked: s.asks == asked, asked,  # type: ignore[misc]
        "The agent waits for your answer in its conversation{on}. Nothing more happens here "
        "until you give it.")),
    First(lambda s: s.asks == "answered" and s.open, ANSWERED_THERE, there=True),
    # Only the program's own word says so, and nobody here can read what it asks.
    First(lambda s: s.open and s.asks not in (None, "filed", *REPLY),
          "The agent waits for an answer that can only be given on the Mac. Nothing more happens "
          "here until you give it.", there=True),
    First(lambda s: s.open and s.stopped and s.asks in REPLY and TALK in s.ways,
          "The agent waits for you to choose. Nothing more happens here until you do.", CHOOSE,
          there=True),
    First(lambda s: s.open and s.stopped and s.asks in REPLY,
          "The agent waits for you to choose. Tell it on the Mac: nothing more happens here "
          "until you do.", CHOOSE, there=True),
    *_in_conversation(
        lambda s: s.stopped and s.asks in REPLY, "stopped",
        "A checkpoint stopped the agent, and the ways through cannot be read here. Nothing more "
        "happens here until you write to it{on}."),
    *_in_conversation(
        lambda s: s.asks == REPORT, REPORT,
        "The agent does not get on without you. Nothing more happens here until you write to "
        "it{on}."),
    *_in_conversation(
        lambda s: s.has("docs_granted"), "docs",
        "It can go on: the documents it needed are free now. Nothing more happens here until you "
        "write to its agent{on}, and until then no other task can have them."),
    *_in_conversation(
        lambda s: s.asks == REFUSED, "refused",
        "A checkpoint refused its last step, and the agent has stopped. Nothing more happens here "
        "until you write to it{on}."),
    First(lambda s: s.has("finished", "reviewed") and not s.stopped,
          "It is finished and can land.{stays}", LAND),
    First(lambda s: s.has("finished", "reviewed") and not s.stopped,
          "It is finished and can land. Land it on the Mac.{stays}"),
    First(lambda s: s.has("finished") and not s.stopped,
          "It is finished and can be inspected.{stays}", INSPECT),
    First(lambda s: s.has("finished") and not s.stopped,
          "It is finished and can be inspected. Do that on the Mac.{stays}"),
    First(_wrong, "It needs you to look.{stays}", MEND, "bad"),
    First(_wrong, "It needs you to look.{stays}", LOOK, "bad", answers=LOOK),
    First(_wrong, "It needs you to look on the Mac.{stays}", None, "bad"),
    First(lambda s: s.has("left"), f"{IS_LEFT} Look on the Mac.", there=True),
    First(lambda s: s.landed and s.folder == "there",
          f"{NOTHING} It has landed; only its folder and its branch are left.", None, "plain"),
    First(lambda s: s.landed and s.folder == "gone",
          f"{NOTHING} It has landed; its folder is gone already, and its branch may still be there.",
          None, "plain"),
    First(lambda s: s.landed,
          f"{NOTHING} It has landed, and has no folder of its own, so nothing of it is to be removed "
          "here.", None, "plain"),
    First(lambda s: s.window == GONE and s.back is not None and not s.has("untold"),
          f"{NOTHING} {{stands}}", None, "plain"),
    First(lambda s: s.window == UNTOLD_ and s.back is not None and not s.has("untold"),
          f"{NOTHING} {{stands}}", None, "plain"),
    # One the user opened and closed by hand, and that wants nothing, is no call.
    First(lambda s: s.window == GONE and not s.on_line and not s.causes,
          f"{NOTHING} Its conversation is closed.{{stays}}", REOPEN, "plain"),
    First(lambda s: s.window == GONE and not s.on_line and not s.causes,
          f"{NOTHING} Its conversation is closed.{{stays}}", None, "plain"),
    First(lambda s: s.window == GONE,
          "Its conversation is closed, so nothing is under way.{stays}", REOPEN),
    First(lambda s: s.window == GONE,
          "Its conversation is closed, so nothing is under way. {where}"),
    First(lambda s: s.window == UNTOLD_ and not s.on_line and not s.causes, f"{NOTHING} {TO_KNOW}",
          None, "plain"),
    First(lambda s: not s.open, UNTOLD, there=True),
    First(lambda s: s.stopped and s.busy,
          "The agent is at work on it. You need do nothing; if you like, choose below how it goes "
          "on.", CHOOSE, "plain"),
    First(lambda s: s.turn == "background",
          f"{NOTHING} The agent waits for work it left going, and then goes on.", None, "plain"),
    First(lambda s: s.busy, f"{NOTHING} The agent is at work.", None, "plain"),
    First(lambda s: s.queued,
          f"{NOTHING} It waits for documents another task holds. Its turn comes when they are "
          "free.", None, "plain"),
    First(lambda s: TALK in s.ways,
          f"{NOTHING} The agent has ended its turn and goes on when you write to it.", None,
          "plain"),
    First(lambda s: True, f"{NOTHING} The agent is not at work.", None, "plain"),
)


def first(standing: Standing) -> First:
    """The line that holds, with how its conversation is and where to act said in it."""
    found = next(one for one in FIRST
                 if one.holds(standing) and (one.way is None or one.way in standing.ways))
    says = found.says.format(
        stands=standing.stands, where=standing.where,
        stays=_STAYS if standing.rests else _GOES_ON if standing.goes_on else "")
    return replace(found, says=while_going(says) if standing.turn == "background" else says)


# -- what goes on --------------------------------------------------------------------------

#: Why the tests can be run again only where they ran.
ONLY_THERE = "Its tests can only be run again in its own conversation, on the Mac."
#: And why that is so, by the engine's reason, for who looks for it.
WHY_ONLY_THERE: Mapping[str, str] = {
    "rerun_unscoped": "no run of its own tests alone is on record, and not all tests are run from here",
    "rerun_unrecorded": "its last run was written down without the settings it had, so it cannot be repeated",
}
#: What is wrong, by its cause, beside what the first line says.
GOING: Mapping[tuple[str, str], str] = {
    ("error", "degraded"): "A check on the Mac failed in its conversation.",
    ("stranded", ""): "Its folder on the Mac is gone.",
    ("stalled", ""): "Nothing happens in its conversation, though it does not wait for an answer.",
    ("stalled", "limit"): "It stopped at a usage limit and can go on once that is over.",
    ("stalled", "error"): "Its last turn ended in an error, and nothing has happened since.",
    ("stuck", ""): "It shows no progress.",
    ("gate_blocked", ""): "A checkpoint refused its last step.",
    ("inherited_env", ""): START_ANEW,
}
AT_WORK = "The agent is at work in its conversation on the Mac."
WAITS = "The agent has stopped and waits in its conversation on the Mac."


def failures(count: int) -> str:
    return f"The last test run had {many(count, 'failure')}."


def reported(note: str | None) -> str | None:
    """The agent's own word, where its reader can follow it."""
    return f"It says: “{note}”" if note and plain(note) else None


def left_going(agents: int, commands: int) -> str | None:
    said = [many(n, one) for n, one in ((agents, "helper"), (commands, "command")) if n]
    return f"The agent left {' and '.join(said)} going, and waits for that." if said else None


def many(count: int, one: str) -> str:
    return f"{count} {one}" if count == 1 else f"{count} {one}s"


# -- how far it is ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Stretch:
    """One part of a route, by the states of it that belong there."""

    title: str
    states: tuple[str, ...]


_DESIGN = Stretch("Design", ("designing",))
_CHECKING = Stretch("Checking", ("reviewing",))
_LANDING = Stretch("Landing", ("committed",))
#: The parts of each route that ships with invariant, in their order, by the route's name. What
#: a route is called is the settings' to say, and the reads have it in words.
ROUTES: Mapping[str, tuple[Stretch, ...]] = {
    "tdd": (
        _DESIGN, Stretch("Tests first, then the code", ("red", "green", "refactor")), _CHECKING,
        _LANDING),
    "spec-first": (
        _DESIGN, Stretch("Written down", ("specified",)), Stretch("The code", ("implementing",)),
        _CHECKING, _LANDING),
    "bugfix": (
        Stretch("Looking at the bug", ("triaging",)),
        Stretch("Proving the bug", ("reproducing", "reproduced", "not_reproducible")),
        Stretch("The fix", ("fixing",)), Stretch("Checking", ("verifying",)), _LANDING),
    "chore": (Stretch("The work", ("doing",)), _CHECKING, _LANDING),
    "docs": (Stretch("Writing", ("drafting",)), _CHECKING, _LANDING),
    "docs-project": (Stretch("Writing", ("drafting",)), _CHECKING, _LANDING),
    "none": (Stretch("The work", ("working",)),),
}
DONE, LAST, HERE = "done", "comes last", "here now"


def here(failed: int | None) -> str:
    """How the part it is at stands."""
    return HERE if failed is None else f"{HERE}, {failed} {'test fails' if failed == 1 else 'tests fail'}"


def planned(done: int, parts: int) -> str:
    if parts == 1:
        return "The one part of its plan is done." if done else "The one part of its plan is not done yet."
    return f"{done} of {parts} parts of its plan are done."


# -- what happened ----------------------------------------------------------------------------

EVENTS: Mapping[str, str] = {
    "permission": "The agent asked for your permission",
    "question": "The agent asked you a question",
    "blocked": "A checkpoint refused its last step",
    "degraded": "A check on the Mac failed",
    "turn_running": "The agent began to work",
    "turn_ended": "The agent finished its turn",
    "plan": "Its plan was changed",
}


# -- what stops it -----------------------------------------------------------------------------

#: What to say to an agent for the fix, by the step that was refused.
FIX_LANDING = "Fix what stops the landing."
FIX_STEP = "Fix what stops the next step."
FIX_LAST = "Fix what stopped your last step."


def fix(step: str | None) -> str:
    """``step`` is what the engine calls the step that was refused, ``None`` where nobody
    knows which it was."""
    return FIX_LAST if step is None else FIX_LANDING if step == "this landing" else FIX_STEP


#: What an inspector found where their own words are not for everybody.
NOT_HELD = "The inspection found that the rule does not hold."


def inspected(note: str) -> str:
    """An inspector's words as a quotation, where they are plain; they may name rules, files
    and states, and then stand under the technical details alone."""
    return f"The inspection says: “{note}”" if plain(note) else NOT_HELD


def then(*, fix: bool, asks: bool, at_mac: bool) -> str:
    """What comes after a way's button."""
    if at_mac:
        return "Once it has run at the Mac, write to the agent that it can go on."
    if fix:
        return "The agent goes on and fixes it. You sign nothing."
    return ("A choice that needs your signature comes back here for you to sign." if asks
            else "The agent does this itself. You sign nothing.")


def choice(title: str, way: str, section: str | None = None) -> str:
    """The message of one choice (ADR-044 D9). ``section`` is there where another rule
    that stops the task has the same title."""
    under = f", under {section}" if section else ""
    return (f"About “{title}”{under}: I choose “{way}”. Do it now. If it needs my signature, ask "
            "for my sign-off and wait. Take no other way past this rule.")


def stopped_by(titles: Sequence[str], count: int) -> str | None:
    """The one sentence a card gains: the first by its title and how many more."""
    if not titles:
        return None
    more = f" and {count - 1} more" if count > 1 else ""
    return f"Stopped by “{titles[0]}”{more}."


# -- what is technical ---------------------------------------------------------------------------


def held(unit: str, seconds: float | None, waits: Sequence[str], stale: str | None) -> str:
    """Documents it holds, in the engine's names for them and for whoever waits."""
    said = [unit if seconds is None else f"{unit}, for {lasted(seconds)}"]
    if waits:
        *first, last = waits
        said.append(f"{', '.join(first)} and {last} wait for it" if first else f"{last} waits for it")
    if stale:
        said.append(f"it can be taken over: {stale}")
    return "; ".join(said)


def queued(unit: str, place: int, holder: str | None) -> str:
    return f"{unit}, place {place}" + (f", behind {holder}" if holder else "")


def owed(step: str, count: int, since: str | None) -> str:
    """A step the project owes, and how it is run on the Mac."""
    often = "once" if count == 1 else f"{count} times"
    return (f"{step}, {often}{f' since {since[:7]}' if since else ''}: "
            f"invariant step run {step}")


#: Whether a program is there, after its number.
_IS_THERE = {True: "", False: ", gone", None: ", not known whether it is there"}


def program(named: Sequence[tuple[int | None, bool | None, str | None]]) -> str:
    """What a conversation runs in: its number, whether it is there, and who names it where
    several are named."""
    if len(named) > 1:
        return f"{len(named)} are named for it: " + "; ".join(
            f"{pid} by {source}{_IS_THERE[alive]}" for pid, alive, source in named)
    ((pid, alive, _),) = named
    return "its number is not on record" if pid is None else f"{pid}{_IS_THERE[alive]}"


# -- the cards ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Cause:
    """How one cause is said: the card's kind, its sentence with ``{who}`` for the task
    or the conversation, what the button says, and whether the answer is given in the
    conversation. ``waits``: the agent does nothing until then. ``named`` is said
    instead where what stops it is named after it."""

    kind: CardKind
    says: str
    button: str = "Look at it"
    talks: bool = False
    waits: bool = False
    named: str | None = None


#: Only the program says that it waits: what for cannot be read here.
_ON_THE_MAC = "{who} waits for an answer that can only be given on the Mac."
#: Each cause. One with a cause of its own that is not here is said by its kind alone.
CAUSES: Mapping[tuple[str, str], Cause] = {
    ("waiting", "permission"): Cause("permission", "{who} asks for your permission.", "Answer",
                                     talks=True, waits=True),
    ("waiting", "question"): Cause("permission", "{who} asks you something.", "Answer",
                                   talks=True, waits=True),
    ("waiting", "input"): Cause("input", _ON_THE_MAC, talks=True, waits=True),
    ("waiting", "answered"): Cause("input", "You answered the question of {who}. If its dialog "
                                   "is still open on the Mac, close it there."),
    ("stuck", "reported"): Cause("stuck", "{who} does not get on without you.", waits=True),
    ("waiting", ""): Cause("input", _ON_THE_MAC, talks=True, waits=True),
    ("finished", "reviewed"): Cause("finished", "{who} is finished and can land."),
    ("finished", ""): Cause("finished", "{who} is finished and can be inspected."),
    ("docs_granted", ""): Cause("docs", "{who} can go on: the documents it needed are free now.",
                                waits=True),
    ("error", "tests"): Cause("problem", "Tests fail in {who}."),
    ("gate_blocked", ""): Cause("problem", "{who} is stopped by a checkpoint.",
                                named="{who} cannot go on."),
    ("error", ""): Cause("problem", "A check on the Mac failed in {who}."),
    ("stranded", ""): Cause("problem", "The folder of {who} is gone."),
    ("left", ""): Cause("problem", "The agent of {who} is not in its conversation any more."),
    ("untold", ""): Cause("problem", "{who} asked for something, and it cannot be told whether its "
                                     "conversation is still open."),
    ("stuck", ""): Cause("problem", "{who} shows no progress."),
    ("stalled", ""): Cause("problem",
                           "Nothing happens in {who}, and it does not wait for an answer."),
    ("stalled", "limit"): Cause("problem", "{who} stopped at a usage limit. It can go on once that "
                                "is over."),
    ("stalled", "error"): Cause("problem", "The last turn of {who} ended in an error, and nothing "
                                "has happened since."),
}
#: These are another feature's to say: the question's own card, and the line's.
ELSEWHERE = frozenset({("waiting", "filed"), ("stuck", "window")})


def cause_of(causes: Sequence[tuple[str, str]]) -> tuple[tuple[str, str], Cause] | None:
    """The one that is said of ``causes``, the first of them, or ``None`` where another
    feature says it."""
    for named in causes:
        if named in ELSEWHERE:
            return None
        key = named if named in CAUSES else (named[0], "")
        if key in CAUSES:
            return key, CAUSES[key]
    return None
