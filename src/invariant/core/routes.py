"""The ways past a block, each declared once (ADR-044 D1).

A check stops the work, and there are several ways to settle it: fix the cause,
let it through once, give a file a standing pass, and more. :data:`ROUTES` holds
each of them once: its words, its command, who may take it, and the rule that
says for one :class:`Case` whether it is open. :func:`choices` answers for a
case, :meth:`Choices.to_dict` is what every surface draws, and :func:`lines` is
what a terminal prints. A signing request keeps that data, and :func:`instead`
answers for it when the user asks for another of its ways (ADR-044 D8).

**Plain words and commands never share a field.** What a person reads holds no
command, option, id, path or markup, and nothing of the case but titles and
counts. What is typed stands in ``command``, ``undo_command`` and ``how``.

**Whether a way is open is not decided here.** The code that would refuse the
command refuses the way (:class:`Refusal`), and ``core/blocked`` asks it. So the
list and the commands cannot disagree, and a change to which rules allow a way
is no change to this module.

The terms are the ones the user picked (ADR-045 ruling 37). This module reads no
file and imports nothing of the engine: the facts reach it as a :class:`Case`.
"""

from __future__ import annotations

import json
import re
import shlex
import textwrap
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from enum import Enum

# -- what follows ----------------------------------------------------------------------


@dataclass(frozen=True)
class Follows:
    """What comes of it when something lands without a fix (a value).

    ``says`` begins with the short of it in a sentence of its own, and with
    "Permanent." exactly where ``permanent`` is true. ``adds`` is the rule's own
    sentence (ADR-044 D5), ``None`` until increment 3 builds it.
    """

    permanent: bool
    says: str
    adds: str | None = None

    def to_dict(self) -> dict:
        return {"permanent": self.permanent, "says": self.says, "adds": self.adds}


class Returns(Enum):
    """Whether what was let through comes back, by what a rule compares
    (ADR-044 D3). Each way of checking declares one, beside itself."""

    FILE = "file"
    CHANGE = "change"
    STEP = "step"
    MAIN = "main"
    ONCE = "once"
    HISTORY = "history"

    @property
    def follows(self) -> Follows:
        return _FOLLOWS[self]


_FOLLOWS = {
    Returns.FILE: Follows(False, (
        "It comes back. The rule reads the whole file, so the same finding stops the next "
        "change that touches it.")),
    Returns.CHANGE: Follows(False, (
        "It comes back. The next change that needs this checkpoint meets the same problem.")),
    Returns.STEP: Follows(False, (
        "It comes back. The rule is asked again the next time an agent does this.")),
    Returns.MAIN: Follows(True, (
        "Permanent. The rule compares a change with the main branch. Once this lands it counts "
        "as already there, and no later change is asked about it.")),
    Returns.ONCE: Follows(True, (
        "Permanent. Each change is asked about once. After this one lands, nobody is asked "
        "about it again, and later changes are inspected only on what they change themselves.")),
    Returns.HISTORY: Follows(True, (
        "Permanent. Once it is in the project's history, a later change can take it out of the "
        "file, but not out of the history.")),
}


# -- what stopped ------------------------------------------------------------------------


class Against(Enum):
    """What stands against a rule, or against a gate that cannot judge at all."""

    NEW = "new"
    UNREADABLE = "unreadable"
    UNJUDGED = "unjudged"
    STALE = "stale"
    FAILED = "failed"
    OVERTURNED = "overturned"
    #: A check of the engine's own that does not hold (ADR-044 I2).
    UNMET = "unmet"
    RULES_UNREAD = "rules-unread"
    LIST_UNREAD = "list-unread"
    CHANGE_UNREAD = "change-unread"


#: Where a gate cannot judge at all: why no way but the fix and the step is there.
_CANNOT_JUDGE = {
    Against.RULES_UNREAD: "The house rules cannot be read, so no other way can be judged.",
    Against.LIST_UNREAD: (
        "The list of known findings cannot be read, so no other way can be judged."),
    Against.CHANGE_UNREAD: (
        "The change cannot be compared with the main branch, so no other way can be judged."),
}

_FOUND = {
    Against.UNREADABLE: (
        "Something this rule has to read could not be read, or its test has not been run."),
    Against.UNJUDGED: "Nobody has inspected this rule for this change yet.",
    Against.STALE: "The work changed after it was inspected, so that inspection no longer counts.",
    Against.FAILED: "The inspection found that the rule does not hold.",
    Against.OVERTURNED: "You sent its finding back.",
    Against.UNMET: "What this checkpoint asks for is missing or not in order.",
    Against.RULES_UNREAD: "The house rules cannot be read.",
    Against.LIST_UNREAD: "The list of known findings cannot be read.",
    Against.CHANGE_UNREAD: "The change cannot be compared with the main branch.",
}


@dataclass(frozen=True)
class Place:
    """Where a finding is (a value)."""

    path: str
    line: int | None = None
    fingerprint: str | None = None

    def to_dict(self) -> dict:
        return {"path": self.path, "line": self.line, "fingerprint": self.fingerprint}


@dataclass(frozen=True)
class Plugin:
    """The plug-in a case is about (a value), and which question it asks: the
    user's approval of what it uses, or whether a build may leave it out."""

    id: str
    approve: bool = False
    essential: bool = False


@dataclass(frozen=True)
class Stopped:
    """One rule a gate failed on, or the gate itself, as that gate says it (a value)."""

    against: tuple[Against, ...]
    #: The house rule, ``None`` where it is about the gate itself.
    rule: str | None = None
    places: tuple[Place, ...] = ()
    #: The files a standing pass names; none where no such pass would help.
    files: tuple[str, ...] = ()
    #: Changed files that fall under the rule beside ``files``.
    left: int = 0
    #: What an inspector, or the user who sent a finding back, wrote.
    note: str = ""
    #: The gate's own fix lines for this rule.
    fixes: tuple[str, ...] = ()
    #: It would stop the work just the same if the rule only warned.
    holds_at_warn: bool = False
    #: Whether this comes back, where a gate has more than the one answer it declares.
    returns: Returns | None = None
    #: Everything it found is in a file, where a note can say it may stand.
    markable: bool = False
    #: The plug-in whose ruling settles all of it.
    plugin: Plugin | None = None


@dataclass(frozen=True)
class Refusal:
    """Why a command would not be taken, for two readers (ADR-044 D4; a value):
    ``plain`` for a person, ``text`` and ``fix`` for whoever typed it."""

    plain: str
    text: str
    fix: str = ""


@dataclass(frozen=True)
class Step:
    """What was refused (a value): what a text calls it, the line that pushes it
    through, or why there is none, and what that line leaves behind."""

    name: str
    forced: str | None = None
    #: Why no line pushes it through.
    closed: str = "This step cannot be pushed through."
    #: One action and no step: a pass given before it lets the next one go.
    action: bool = False
    #: Where a step pushed through is kept, and what takes it back.
    kept: str = ("With the run, on this Mac, with your reason and each checkpoint it passed, and "
                 "named under Inspections once the work lands. The house rules do not show it.")
    undo: str = "None. Only a new change repairs the work."
    #: The project's own steps are due there, and a pushed one runs none.
    skips_steps: bool = True


#: One tool call, the end of a turn, or a run the command line asks about first.
AN_ACTION = Step("this action", action=True, closed=(
    "It stopped one action and no step, so there is none to push through."))


@dataclass(frozen=True)
class Stopping:
    """One thing that stops the refused step now (a value): its title, if it
    has one, and whether letting it through is permanent, if that is known."""

    title: str
    permanent: bool | None


@dataclass(frozen=True)
class Checkpoint:
    """The check of the engine's own a case is about (a value), and why it cannot
    be made to warn, if it cannot. Going down always asks the user."""

    id: str
    refusal: Refusal | None = None


@dataclass(frozen=True)
class Case:
    """One thing that stopped the work, with every fact an ``offer`` asks for
    (``patterns.rst#domain.value-object``). ``core/blocked`` makes them."""

    #: The checks that stopped on it, and what each said.
    gates: tuple[str, ...]
    stopped: Stopped
    returns: Returns
    says: tuple[str, ...] = ()
    #: The rule's own title, or the check's where the case is about the check.
    title: str = ""
    user_owned: bool = False
    #: The rule is answered by an inspection, not by the engine.
    judged: bool = False
    step: Step | None = None
    #: The rule comes from the layer map, so lowering it lowers the map.
    lowers_map: bool = False
    #: Why each command would be refused, ``None`` where it would be taken.
    override: Refusal | None = None
    exception: Refusal | None = None
    lowering: Refusal | None = None
    removal: Refusal | None = None
    known_list: Refusal | None = None
    #: What the list of known findings holds of this rule.
    known: tuple[Place, ...] = ()
    #: Who can sign on the oracle page, by name.
    signers: tuple[str, ...] = ()
    #: Everything that stops the same step now, this case among it.
    stopping: tuple[Stopping, ...] = ()
    plugin: Plugin | None = None
    checkpoint: Checkpoint | None = None

    @property
    def rule(self) -> str | None:
        return self.stopped.rule

    @property
    def cannot_judge(self) -> str | None:
        """Why the check could judge nothing, or ``None``."""
        return next((_CANNOT_JUDGE[a] for a in self.stopped.against if a in _CANNOT_JUDGE), None)

    @property
    def quoted(self) -> bool:
        """Whether :attr:`found` is an inspector's own words."""
        return self.stopped.against == (Against.FAILED,) and bool(self.stopped.note)

    @property
    def found(self) -> str:
        """What was found: the inspector's note, else a sentence for each kind
        of thing that stands against the rule."""
        if self.quoted:
            return self.stopped.note
        return " ".join(
            _places_found(len(self.stopped.places)) if kind is Against.NEW else _FOUND[kind]
            for kind in self.stopped.against)

    def against(self, *kinds: Against) -> bool:
        return any(kind in kinds for kind in self.stopped.against)

    def to_dict(self) -> dict:
        return {
            "gates": list(self.gates), "says": list(self.says), "rule": self.rule,
            "title": self.title or None, "owner": "user" if self.user_owned else "project",
            "against": [kind.value for kind in self.stopped.against],
            "places": [place.to_dict() for place in self.stopped.places],
            "found": self.found, "quoted": self.quoted,
            "step": self.step.name if self.step is not None else None,
        }


def _places_found(count: int) -> str:
    if count <= 1:
        return "It found a place that breaks this rule."
    return f"It found {count} places that break this rule."


# -- how each way is typed -----------------------------------------------------------------
#
# The one place that spells a way's command. A text elsewhere that has to name
# one (a refusal, a rule's own statement) takes it from here.

ONCE = "invariant override"
EXCEPT = "invariant guidelines except"
LOOSEN = "invariant guidelines loosen"
TIGHTEN = "invariant guidelines tighten"
RETIRE = "invariant guidelines retire"
APPROVE = "invariant guidelines plugins approve"
ESSENTIAL = "invariant guidelines plugins essential"
RULES_LOOSEN = "invariant rules loosen"
SET = "invariant config set"
_PRUNE = "invariant guidelines baseline --prune"
_WHY = "--reason '<why>'"

#: What ends a ruling's line in a text that knows neither who rules nor why.
RULED_BY = "--by <who> --reason <why>"


def override_line(rule: str) -> str:
    """The line that passes ``rule`` once."""
    return f"{ONCE} {rule} {_WHY}"


def withdraw_line(rule: str) -> str:
    """The line that takes a pass back that nothing has used."""
    return f"{ONCE} {rule} --clear"


def forced_line(state: str = "<state>") -> str:
    """The line that pushes a pipeline into ``state`` past its gates."""
    return f"invariant pipeline advance {state} --force {_WHY}"


def record_line(rule: str) -> str:
    """The line that puts what ``rule`` finds today on the known list."""
    return f"invariant guidelines baseline --record --rule {rule}"


def lowered_line(rule: str, level: str = "warn") -> str:
    """The line that lowers a house rule, or the layer map as ``layers``."""
    return f"{LOOSEN} {rule} --level {level} {RULED_BY}"


def raised_line(rule: str, level: str = "blocker") -> str:
    """The line that makes a house rule, or the layer map as ``layers``, hold again."""
    return f"{TIGHTEN} {rule} --level {level} {RULED_BY}"


def advance_to(state: str, *, landing: bool = False) -> Step:
    """A pipeline's step into ``state``."""
    return Step("this landing" if landing else "this step", forced_line(state))


_WITH_THE_TASK = ("With the task, on this Mac, with each checkpoint it passed, and named under "
                  "Inspections once the work lands. The house rules do not show it.")
_NO_REASON = f"{_WITH_THE_TASK} This step takes no reason, so none is kept."


def task_moves_to(state: str) -> Step:
    """A task's own step into ``state``, moved by hand."""
    return Step("this step", f"invariant session transition {state} --force {_WHY}",
                kept=_WITH_THE_TASK)


#: A task's own steps that have a command each.
REVIEWING = Step("this step", f"invariant session review --force {_WHY}", kept=_WITH_THE_TASK,
                 skips_steps=False)
MERGING = Step("this landing", "invariant session merge --force", kept=_NO_REASON)
PUSHING = Step("this step", "invariant session push --force", kept=_NO_REASON, skips_steps=False)
#: A step nothing pushes through: a copy made or taken away, a hand-over, a write.
HELD = Step("this step")


def item_moves_to(item: str, status: str) -> Step:
    """A backlog item's move."""
    return Step("this step", f"invariant item transition {item} {status} --force {_WHY}",
                kept=("On the item in the backlog, with your reason. Which checkpoints it passed is "
                      "not written down."),
                undo="Move the item back.", skips_steps=False)


def for_task(line: str, task: str) -> str:
    """``line`` for the task ``task``, wherever it is typed. What comes after the
    two strokes is no option, so the task's stands before them. A setting is
    written in the folder it is typed in, and an item is no task's."""
    if line.startswith(SET):
        return f"cd <the task’s folder> && {line}"
    if line.startswith("invariant item "):
        return line
    words = shlex.split(line)
    if "--" not in words:
        return f"{line} --id {shlex.quote(task)}"
    at = words.index("--")
    return shlex.join([*words[:at], "--id", task, *words[at:]])


def _signature(case: Case) -> str:
    """What ends a line the user rules on: the signer asked, or, with nobody
    registered, the name typed at a terminal."""
    if not case.signers:
        return f"--by <who> {_WHY}"
    who = shlex.quote(case.signers[0]) if len(case.signers) == 1 else "<signer>"
    return f"--to {who} {_WHY} --json"


def as_itself(path: str) -> str:
    """``path`` where a pattern is taken: what a pattern would read in it stands
    for itself."""
    return re.sub(r"([\[*?])", r"[\1]", path)


def one_file(pattern: str) -> str | None:
    """The one path ``pattern`` means, or ``None`` where it names whatever fits."""
    if re.search(r"[\[*?]", re.sub(r"\[[\[*?]\]", "", pattern)):
        return None
    return re.sub(r"\[([\[*?])\]", r"\1", pattern)


def _as_itself(path: str) -> str:
    return shlex.quote(as_itself(path))


def _pruned(case: Case, dead: Callable[[Place], bool]) -> list[str]:
    """The line that prunes the known list, where a way leaves an entry of it
    that holds nothing: the gate that reads the list would stop on that."""
    return [_PRUNE] if any(dead(entry) for entry in case.known) else []


def _passed(case: Case) -> str:
    """What a one-time pass names: the house rule, or the check itself."""
    return case.rule or case.gates[0]


def _once(case: Case) -> list[str]:
    if case.user_owned:
        return [f"{ONCE} {case.rule} {_signature(case)}"]
    return [override_line(_passed(case))]


def _pass_for(case: Case, path: str, options: str) -> str:
    """The line that gives ``path`` a standing pass. One that begins like an
    option stands after the two strokes."""
    if path.startswith("-"):
        return f"{EXCEPT} {options} -- {case.rule} {_as_itself(path)}"
    return f"{EXCEPT} {case.rule} {_as_itself(path)} {options}"


def _line(case: Case) -> list[str]:
    marks = dict.fromkeys((place.path, place.fingerprint) for place in case.stopped.places)
    typed = [_pass_for(case, path, f"--fingerprint {stamp} {_signature(case)}")
             for path, stamp in marks]
    return typed + _pruned(case, lambda entry: (entry.path, entry.fingerprint) in marks)


def _file(case: Case) -> list[str]:
    typed = [_pass_for(case, path, _signature(case)) for path in case.stopped.files]
    return typed + _pruned(case, lambda entry: entry.path in case.stopped.files)


def _warn(case: Case) -> list[str]:
    target = "layers" if case.lowers_map else case.rule
    return [f"{LOOSEN} {target} --level {level} {_signature(case)}" for level in ("warn", "off")]


def _retire(case: Case) -> list[str]:
    return [f"{RETIRE} {case.rule} {_signature(case)}", *_pruned(case, lambda entry: True)]


def _check(case: Case) -> list[str]:
    assert case.checkpoint is not None  # its offer is open only then
    return [f"{SET} enforcement.rules.{case.checkpoint.id} warn {_signature(case)}"]


def _plugin(verb: str) -> Callable[[Case], list[str]]:
    def typed(case: Case) -> list[str]:
        assert case.plugin is not None  # its offer is open only then
        return [f"{verb} {case.plugin.id} {_signature(case)}"]
    return typed


# -- when each way is open -------------------------------------------------------------------
#
# An offer answers True (open), a sentence (not open, and why, shown) or False
# (another question, so not named). Each is a Specification
# (``patterns.rst#domain.specification``).

Answer = bool | str
Asked = Callable[[Case], Answer]

_UNREAD = "What nobody could read or run is never let through."


def _open_unless(refusal: Refusal | None) -> Answer:
    return True if refusal is None else refusal.plain


def _of_a_rule(offer: Asked) -> Asked:
    """An offer about a house rule: another question where a check stopped."""
    return lambda case: case.rule is not None and offer(case)


def _offer_once(case: Case) -> Answer:
    if case.rule is None:
        if case.checkpoint is None:
            return False
        if case.step is None or not case.step.action:
            return "A checkpoint at a step cannot be let through on its own."
        return _open_unless(case.override)
    if case.against(Against.UNREADABLE):
        return _UNREAD
    return _open_unless(case.override)


def _offer_line(case: Case) -> Answer:
    if case.exception is not None:
        return case.exception.plain
    if case.against(Against.UNREADABLE):
        return "What could not be read has no line to give a pass to."
    if case.stopped.places and all(place.fingerprint for place in case.stopped.places):
        return True
    return "This rule is about the whole change, not about a line."


def _offer_file(case: Case) -> Answer:
    if case.exception is not None:
        return case.exception.plain
    return True if case.stopped.files else _UNREAD


def _offer_warn(case: Case) -> Answer:
    if case.lowering is not None:
        return case.lowering.plain
    if case.against(Against.OVERTURNED) and case.stopped.holds_at_warn:
        return "You sent its finding back, and that holds for a rule that only warns as well."
    if case.stopped.holds_at_warn:
        return "A rule that only warns has to be inspected as well, so this would not be enough."
    return True


def _offer_known(case: Case) -> Answer:
    return not case.judged and _open_unless(case.known_list)


def _offer_check(case: Case) -> Answer:
    return case.checkpoint is not None and _open_unless(case.checkpoint.refusal)


def _offer_force(case: Case) -> Answer:
    if case.step is None:
        return "No step waits for this, so there is none to push through."
    return True if case.step.forced is not None else case.step.closed


# -- the words of a way that depend on the case ------------------------------------------------

@dataclass(frozen=True)
class Who:
    """Who may take a way (a value): in words, whether the user has to rule on
    it, and whether they can only do so at the Mac."""

    says: str
    asks: bool = False
    at_mac: bool = False


_AT_MAC = Who("Only you, at the Mac.", asks=True, at_mac=True)


def _ruler(case: Case) -> Who:
    return Who("You sign it.", asks=True) if case.signers else _AT_MAC


def _passes(case: Case) -> Who:
    return _ruler(case) if case.user_owned else Who("The agent may do it itself.")


def _lowered_reach(case: Case) -> str:
    whole = "The whole project, every change from now on."
    if not case.lowers_map:
        return whole
    return ("Every rule about which layer may use which, not only this one. "
            "The whole project, every change from now on.")


def _also_stopped(case: Case) -> str:
    """What the forced step passes: all of it, the ones that stop it now by
    their title, or counted where they have none."""
    named = [f"“{one.title}”" for one in case.stopping if one.title]
    rest = len(case.stopping) - len(named)
    if rest and named:
        named.append(f"{rest} more")
    if not named:
        return "All of them, also what stops this step beside this."
    return f"All of them. These stop the step now: {_listed(named)}."


def _forced_reach(case: Case) -> str:
    every = "Every checkpoint of this step, not only this one."
    if case.step is None or not case.step.skips_steps:
        return every
    return f"{every} The project's own steps due there do not run at all."


def _of_the_step_itself(word: str) -> Callable[[Case], str]:
    return lambda case: str(getattr(case.step, word))


def _listed(named: Sequence[str]) -> str:
    return named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"


def _lines_of(case: Case) -> int:
    return len({(place.path, place.fingerprint) for place in case.stopped.places})


def _files_of(case: Case) -> int:
    return len(case.stopped.files)


def _each_of(what: str, count: Callable[[Case], int]) -> Callable[[Case], str | None]:
    """The note of a way that takes a pass for each of several."""
    def note(case: Case) -> str | None:
        many = count(case)
        return f"There are {many} {what}, and each needs a pass of its own." if many > 1 else None
    return note


def _file_note(case: Case) -> str | None:
    if case.judged and case.stopped.left:
        return ("If other files of this change fall under the rule, it is inspected again over "
                "those.")
    return _each_of("files", _files_of)(case)


# -- what follows each way -----------------------------------------------------------------------

def _as_the_case(case: Case) -> Follows:
    return case.returns.follows


def _of_a_pass(case: Case) -> Follows:
    if case.returns.follows.permanent:
        return Follows(True, (
            "Permanent. You can take the pass out later, but the rule will not ask about this "
            "change again: it has landed by then."))
    return Follows(False, (
        "It stays until somebody takes it out. Then the rule asks there again."))


def _of_a_lowering(case: Case) -> Follows:
    if case.returns.follows.permanent:
        return Follows(True, (
            "Permanent. This holds from now on, until it is raised again, and what lands in the "
            "meantime is never asked about."))
    return Follows(False, "It holds from now on. That ends when it is raised again.")


def _of_the_step(case: Case) -> Follows:
    """The case's own sentence with the forced step's: which of all it passes
    are permanent, by title."""
    own = case.returns.follows
    named = [f"“{one.title}”" for one in case.stopping if one.permanent and one.title]
    if named and not own.permanent:
        return Follows(True, (
            f"Permanent. Nobody is asked again about {_listed(named)}. The rest comes back with "
            f"the next change it is about."))
    if len(named) > 1:
        return replace(own, says=f"{own.says} That holds for {_listed(named)}.")
    return own


def _always(follows: Follows) -> Callable[[Case], Follows]:
    return lambda case: follows


# -- the ways ------------------------------------------------------------------------------------

Words = str | Callable[[Case], "str | None"]


def _nothing(case: Case) -> list[str]:
    return []


@dataclass(frozen=True)
class Route:
    """One way to settle a blocked decision: a row of :data:`ROUTES`. A word
    that depends on the case is a function of it."""

    id: str
    title: str
    does: str
    reach: Words
    skips: Words
    recorded: Words
    who: Who | Callable[[Case], Who]
    undo: Words
    good: str
    cost: str
    offer: Asked
    #: Its words in place of these where it lets one action past a check, and no change
    #: past a rule: what it reaches is another thing (DEC_ADR_045_I13B).
    of_an_action: Mapping[str, str] = field(default_factory=dict)
    #: Its words in place of these where one pass each is taken for several, and of how many
    #: a case makes it: never narrower than what its commands do (DEC_ADR_045_I13B).
    of_several: Mapping[str, str] = field(default_factory=dict)
    many: Callable[[Case], int] = lambda case: 1
    #: "Right when ...", on every way but the fix.
    when: str | None = None
    note: Words | None = None
    recommended: bool = False
    #: What to type, a line for each command.
    typed: Callable[[Case], list[str]] = _nothing
    #: Those lines are one or the other, and the first is what the title says.
    #: Else each of them is to be run.
    either: bool = False
    #: What takes it back, where one line does.
    untyped: Callable[[Case], str | None] = lambda case: None
    #: What follows; ``None`` on the fix alone.
    follows: Callable[[Case], Follows] | None = _as_the_case


_IN_THE_RULES = ("In the house rules, with your name, the date and your reason. It lands with "
                 "this change.")
_TAKEN_OUT = "A later change takes it out, with no signature."
_NOTHING_HELD = "Nothing is hidden; nothing is held either."
_ON_THE_PLUGINS = "In the project's list of plug-ins, with your name, the date and your reason."

#: Every way, in the order it is shown (ADR-044 D2). A new one is one entry.
ROUTES: tuple[Route, ...] = (
    Route(
        id="fix", title="Fix the cause", recommended=True,
        does=("The agent changes the work until the rule holds. Nothing is let through and no "
              "rule changes."),
        reach="This change.", skips="Nothing.",
        recorded="In the change itself. No ruling is needed.",
        who=Who("The agent fixes it. You sign nothing."), undo="Nothing to undo.",
        good="The rule keeps its meaning, and the next change starts clean.",
        cost="It takes the agent more time, and sometimes a change of design.",
        offer=lambda case: True, follows=None,
    ),
    Route(
        id="mark", title="Mark it as safe to write down",
        does="Adds a note beside the text that says it may be written down.",
        reach=("That line. Where the note stands on a line of its own, the rest of that block and "
               "the whole of the next one."),
        skips="The privacy checkpoint, there only.",
        recorded="In the file, where every reader sees it.", who=Who("The agent does it."),
        undo="Take the note out.", good="It settles a false alarm where it stands.",
        cost="Real personal data marked this way goes into the history for good.",
        when="Right when the text only looks like personal data.",
        note=("It is written as a comment, at the end of that line, or on a line of its own above "
              "it."),
        offer=lambda case: case.stopped.markable,
        typed=lambda case: ["invariant: allow-privacy"],
    ),
    Route(
        id="once", title="Give it a one-time pass",
        does="Lets this change pass this one rule, once. The rule stays as it is.",
        reach="This rule, in this one landing. Every other rule still holds.",
        skips=("What this rule found, or its missing or failed inspection. What nobody could "
               "read or run is never let through."),
        recorded=("With the task, on this Mac, and named under Inspections once the work lands. "
                  "When you sign it, the project's log of signed rulings keeps it too. The house "
                  "rules do not show it."),
        who=_passes,
        undo=("Before the landing it can be taken back. After it, only a new change repairs the "
              "work."),
        good="It is the smallest step: one landing, and no rule changes.",
        cost=("The house rules do not show it. If the rule is wrong it stays wrong and stops the "
              "next change too."),
        when="Right when the rule is right and this one change has to go first.",
        offer=_offer_once, typed=_once,
        untyped=lambda case: withdraw_line(_passed(case)),
        of_an_action={
            "does": "Lets one action past this checkpoint, once. The checkpoint stays as it is.",
            "reach": ("The next action this checkpoint would stop, and no other. Every other "
                      "checkpoint still holds."),
            "skips": "What this checkpoint finds about that action.",
            "recorded": ("With the task, on this Mac, with the reason, and named under Inspections "
                         "once the work lands. The house rules do not show it."),
            "undo": ("Until an action has used it, it can be taken back. What that action did is not "
                     "undone with it."),
            "good": "It is the smallest step: one action, and no checkpoint changes.",
            "cost": ("If the checkpoint is wrong it stays wrong, and stops the next action too."),
            "when": "Right when the checkpoint is right and this one action really is different.",
        },
    ),
    Route(
        id="line", title="Give this line a standing pass",
        does="The rule stops asking about this exact text in this file.",
        reach=("This rule, this text, this file, in every change from now on, wherever in the "
               "file the text stands. If the text changes, the rule asks again."),
        skips="This finding only.", recorded=_IN_THE_RULES, who=_ruler, undo=_TAKEN_OUT,
        good="The narrowest pass that stays on record where everyone reads the rules.",
        cost="The pass outlives its reason until somebody takes it out.",
        when="Right when the rule is right and this one line really is different.",
        note=_each_of("lines", _lines_of), many=_lines_of,
        of_several={
            "title": "Give each of these lines a standing pass",
            "does": "The rule stops asking about each of these exact texts in its file.",
            "reach": ("This rule and each of these texts in its own file, in every change from now "
                      "on, wherever in that file it stands. If a text changes, the rule asks "
                      "again."),
            "skips": "These findings only.",
            "when": "Right when the rule is right and these lines really are different.",
        },
        offer=_of_a_rule(_offer_line), typed=_line, follows=_of_a_pass,
    ),
    Route(
        id="file", title="Give this file a standing pass",
        does="The rule stops asking about this file.",
        reach=("This rule, the whole file (or every file a pattern names), in every change from "
               "now on."),
        skips="Everything this rule would find there, later findings included.",
        recorded=_IN_THE_RULES, who=_ruler, undo=_TAKEN_OUT,
        good="It says openly that the rule does not fit this file.",
        cost="It also hides mistakes nobody has made yet.",
        when="Right when the rule does not fit what this file is for.", note=_file_note,
        many=_files_of,
        of_several={
            "title": "Give each of these files a standing pass",
            "does": "The rule stops asking about each of these files.",
            "reach": "This rule, each of these files whole, in every change from now on.",
            "good": "It says openly that the rule does not fit these files.",
            "when": "Right when the rule does not fit what these files are for.",
        },
        offer=_of_a_rule(_offer_file), typed=_file, follows=_of_a_pass,
    ),
    Route(
        id="warn", title="Make the rule only warn",
        does="The rule still looks and still reports, but stops nothing.",
        reach=_lowered_reach, skips=_NOTHING_HELD,
        recorded=("On the rule in the house rules, with your name, the date and your reason. It "
                  "lands with this change."),
        who=_ruler, undo="Raise the rule again in a later change, with no signature.",
        good="The rule keeps reporting, so you can see what it would have stopped.",
        cost="Every change may now break it. A warning is easy to pass by.",
        when=("Right when the rule is too strict as it stands, for this project and not only for "
              "this change."),
        note=("A rule can also be switched off and kept. To have that instead, say so when you "
              "ask."),
        offer=_of_a_rule(_offer_warn), typed=_warn, either=True, follows=_of_a_lowering,
    ),
    Route(
        id="retire", title="Remove the rule", does="Takes the rule out of the house rules.",
        reach="The whole project, for good.",
        skips="Everything the rule asked, in every change.",
        recorded=("In the project's list of removed rules, with your name, the date and your "
                  "reason. It lands with this change."),
        who=_ruler, undo="Only by adding it again as a new rule.",
        good="A rule that is wrong stops costing time.",
        cost="Nothing asks the question any more.",
        when="Right when the rule itself is wrong for this project.",
        offer=_of_a_rule(lambda case: _open_unless(case.removal)), typed=_retire,
        follows=_always(Follows(True, "Permanent. No later change is asked about this rule.")),
    ),
    Route(
        id="check", title="Make this checkpoint only warn",
        does="The checkpoint still runs and reports, but stops nothing.",
        reach="The whole project, every change from now on.", skips=_NOTHING_HELD,
        recorded=("In the project's configuration, with your name, the date and your reason. It "
                  "lands with this change."),
        who=_ruler, undo="Raise the checkpoint again in a later change, with no signature.",
        good="It fits a project the checkpoint was not made for.",
        cost="Every task after this one works without the checkpoint.",
        when="Right when the checkpoint does not fit this project at all.",
        offer=_offer_check, typed=_check, follows=_of_a_lowering,
    ),
    Route(
        id="baseline", title="Record today's findings as known",
        does="Writes down what this rule finds today, so only new findings stop the work.",
        reach="This rule, every finding in the project today.",
        skips="The findings written down, until each is fixed.",
        recorded=("In the project's list of known findings. It lands with this change, and the "
                  "list can only shrink after it."),
        who=Who("Only you, at the Mac. An agent must not do it for itself.", asks=True,
                at_mac=True),
        undo="Each entry goes when its finding is fixed.",
        good="A new rule can start on old code without a clean-up first.",
        cost="The old findings stay until somebody touches them.",
        when="Right when this change adds or rewrites the rule and the code is older than it.",
        offer=_of_a_rule(_offer_known), typed=lambda case: [record_line(str(case.rule))],
        follows=_always(Follows(False, (
            "They stay known until each is fixed. The list can only shrink."))),
    ),
    Route(
        id="approve", title="Approve what the plug-in needs",
        does="Approves what an outside plug-in says it uses.",
        reach="This plug-in, from now on. The approval ends when the plug-in asks for more.",
        skips="The question of its approval.", recorded=_ON_THE_PLUGINS, who=_ruler,
        undo=_TAKEN_OUT, good="It answers the question the rule asks, and is no way round it.",
        cost="You vouch for code from outside the project.",
        when="Right when you have looked at what it uses.",
        offer=lambda case: case.plugin is not None and case.plugin.approve,
        typed=_plugin(APPROVE),
        follows=_always(Follows(False, (
            "It stays until the plug-in asks for more. Then the rule asks you again."))),
    ),
    Route(
        id="essential", title="Keep the plug-in in every build",
        does=("Says that no build may leave this plug-in out, so it is never tested as locked."),
        reach="This plug-in, from now on.", skips="Its test as a locked plug-in.",
        recorded=_ON_THE_PLUGINS, who=_ruler, undo=_TAKEN_OUT,
        good="It answers the question the rule asks, and is no way round it.",
        cost="The plug-in can no longer be sold apart.",
        when="Right when the product makes no sense without it.",
        note=("The other tests that take a plug-in out run again after it, since the house rules "
              "changed."),
        offer=lambda case: case.plugin is not None and case.plugin.essential,
        typed=_plugin(ESSENTIAL),
        follows=_always(Follows(False, (
            "It stays until somebody takes it out. Then the test is due again."))),
    ),
    Route(
        id="force", title="Pass every checkpoint, this once",
        does="Takes this one step past every checkpoint that stops it.",
        reach=_forced_reach, skips=_also_stopped, recorded=_of_the_step_itself("kept"),
        who=_AT_MAC, undo=_of_the_step_itself("undo"),
        good="It always works, even when a checkpoint is itself broken.",
        cost="It lets through what you were not asked about too.",
        when="Right when a checkpoint is itself broken and the work cannot wait.",
        offer=_offer_force,
        typed=lambda case: [str(case.step.forced)] if case.step is not None else [],
        follows=_of_the_step,
    ),
)


def route(way: str) -> Route:
    """The way ``way`` names."""
    return next(one for one in ROUTES if one.id == way)


@dataclass(frozen=True)
class Deed:
    """What a signed ruling does, in words that need no case (a value): the
    words of the way it is, or its own where it is none. ``like`` is the way
    whose sentence of what follows holds for it."""

    id: str
    like: str
    title: str
    does: str
    reach: str
    skips: str
    recorded: str
    undo: str
    good: str
    cost: str
    when: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


_FROM_NOW_ON = "The whole project, every change from now on."
_RAISED = "Raise them again in a later change, with no signature."


def _deed(like: str, name: str | None = None, **words: str) -> Deed:
    """The way ``like`` as a deed, with ``words`` in place of its own."""
    way = route(like)
    own = {key: getattr(way, key) for key in (
        "title", "does", "reach", "skips", "recorded", "undo", "good", "cost", "when")}
    return Deed(name or like, like, **{**own, **words})


_ALL_LAYERS = "all the rules about which layer may use which"
_WITH_THE_LAYERS = ("With the layers in the house rules, with your name, the date and your reason. "
                    "It lands with this change.")

_LATER = ", in every change from now on, also in what is added later."


def _text_in(name: str, title: str, where: str) -> Deed:
    """A pass for a mark: it is an exact text, wherever it stands in what the path
    covers, and never known to stand on one line alone."""
    return _deed("line", name, title=title,
                 does=f"The rule stops asking about this exact text in {where}.",
                 reach=("This rule and this text, wherever it stands there, in every change from "
                        "now on. If the text changes, the rule asks again."),
                 skips="Every finding of this text there.",
                 good="The narrowest pass that stays on record where everyone reads the rules.",
                 when="Right when the rule is right and this text really is different.")


def _holding(name: str, title: str, does: str, **words: str) -> Deed:
    """A rule, or the layer map, that holds again or harder (DEC_ADR_045_I19B). It is
    no way past a block, so none of :data:`ROUTES`, and no request for it carries ways
    beside it; it is recorded where a lowering is."""
    return _deed("warn", name, title=title, does=does, reach=_FROM_NOW_ON,
                 **{"skips": "Nothing. It asks more than until now.",
                    "undo": "Make it looser again, with your signature.",
                    "cost": "What landed while it was looser is never asked about.", **words})


#: Everything a ruling can do, by its id. Several are no way of a case: the layer map
#: is every layer rule, a path is itself and everything beneath it, a mark is a text
#: and no line, and a rule that is off does not warn. **What is not known to be narrow
#: is worded wide** (DEC_ADR_045_I13B).
DEEDS: Mapping[str, Deed] = {deed.id: deed for deed in (
    _deed("once"), _deed("retire"), _deed("approve"),
    _text_in("line", "Give one exact text in one file a standing pass", "one file"),
    _text_in("text-files", "Give one exact text a standing pass in every file a pattern names",
             "every file the pattern names"),
    _text_in("text-under", "Give one exact text a standing pass in everything under a path",
             "that path and everything beneath it"),
    _deed("file", "under", title="Give everything under a path a standing pass",
          does="The rule stops asking about that path and everything beneath it.",
          reach=f"This rule, everything there{_LATER}",
          good="It says openly that the rule does not fit what stands there.",
          when="Right when the rule does not fit what that path is for."),
    _deed("essential"), _deed("warn", reach=_FROM_NOW_ON),
    _deed("file", reach="This rule, the whole file, in every change from now on."),
    _deed("file", "files", title="Give every file a pattern names a standing pass",
          does="The rule stops asking about every file the pattern names.",
          reach=f"This rule, every such file{_LATER}",
          good="It says openly that the rule does not fit these files.",
          when="Right when the rule does not fit what these files are for."),
    _deed("warn", "off", title="Switch the rule off", reach=_FROM_NOW_ON,
          does=("The rule no longer looks or reports. It stays in the house rules and can be "
                "raised again."),
          skips="Everything the rule asked, and nobody is told.",
          good="The rule is kept, and so is why it is off.",
          cost="Nobody sees what it would have stopped.",
          when="Right when the rule cannot be held for now, and is wanted again."),
    _deed("warn", "layers-warn", title=f"Make {_ALL_LAYERS} only warn", reach=_FROM_NOW_ON,
          does=("Every rule about which layer may use which still looks and still reports, but "
                "stops nothing."),
          recorded=_WITH_THE_LAYERS, undo=_RAISED,
          good="They keep reporting, so you can see what they would have stopped.",
          cost="Every change may now break the layers. A warning is easy to pass by.",
          when=("Right when the layers as they are drawn are too strict for this project, and not "
                "only for this change.")),
    _deed("warn", "layers-off", title=f"Switch {_ALL_LAYERS} off", reach=_FROM_NOW_ON,
          does=("No rule about which layer may use which looks or reports any more. They stay in "
                "the house rules and can be raised again."),
          skips="Everything about which layer may use which, and nobody is told.",
          recorded=_WITH_THE_LAYERS, undo=_RAISED,
          good="The layers stay drawn, and so does why they are not held.",
          cost="Every change may now break the layers, and nobody sees it.",
          when="Right when the layers cannot be held for now, and are wanted again."),
    _holding("hold-warn", "Make the rule warn again",
             "The rule looks and reports again, but stops nothing.",
             good="You see again what breaks it.",
             when="Right when you want to see what breaks it before it stops anything."),
    _holding("hold", "Make the rule stop the work",
             "Whatever breaks the rule stops the work from now on.",
             good="Nothing that breaks it lands without you.",
             when="Right when the rule is meant to be kept."),
    _holding("layers-hold-warn", f"Make {_ALL_LAYERS} warn again",
             ("Every rule about which layer may use which looks and reports again, but stops "
              "nothing."),
             recorded=_WITH_THE_LAYERS,
             good="You see again what breaks the layers.",
             when="Right when you want to see what breaks them before they stop anything."),
    _holding("layers-hold", f"Make {_ALL_LAYERS} stop the work",
             "Whatever breaks the layers stops the work from now on.",
             recorded=_WITH_THE_LAYERS,
             good="Nothing that breaks the layers lands without you.",
             when="Right when the layers are meant to be kept."),
)}

#: Which way each ruling's command takes.
_TAKEN_BY = {ONCE: "once", EXCEPT: "file", LOOSEN: "warn", TIGHTEN: "hold", RETIRE: "retire",
             APPROVE: "approve", ESSENTIAL: "essential"}


#: The deed of a pass, by what its path covers: whole, and for one exact text there.
_WHOLE = {"file": "file", "pattern": "files", "beneath": "under"}
_TEXTS = {"file": "line", "pattern": "text-files", "beneath": "text-under"}


def taken_by(command: str, about: Mapping) -> Deed | None:
    """What a ruling does, by its command as a signed plan names it and what the
    plan says it is ``about``; ``None`` for one that is no way, and for a plan
    that does not say."""
    way = _TAKEN_BY.get(f"invariant {command}")
    if way is None or not about:
        return None
    if way == "warn":
        way = "off" if about.get("level") == "off" else "warn"
        return DEEDS[f"layers-{way}" if "map" in about else way]
    if way == "hold":
        way = "hold-warn" if about.get("level") == "warn" else "hold"
        return DEEDS[f"layers-{way}" if "map" in about else way]
    if way == "file":
        # Only what the command saw to be one file is one: any other path may hold more.
        covers = about.get("covers") or (
            "pattern" if one_file(str(about.get("path"))) is None else "beneath")
        way = (_TEXTS if about.get("fingerprint") else _WHOLE)[covers]
    return DEEDS[way]


def at_a_terminal(command: str, about: Mapping, *, who: str, reason: str) -> str:
    """The same ruling typed by the user: on what the plan is ``about``, with
    ``who`` rules in place of the signer asked."""
    on = [next(str(about[key]) for key in ("map", "plugin", "rule") if about.get(key)),
          *([str(about["path"])] if about.get("path") else [])]
    options = [word for option in ("fingerprint", "level") if about.get(option)
               for word in (f"--{option}", str(about[option]))]
    options += ["--by", who, "--reason", reason]
    # A path may begin like an option; what comes after the two strokes is none.
    ends = [*options, "--", *on] if any(one.startswith("-") for one in on) else [*on, *options]
    return shlex.join(["invariant", *command.split(), *ends])


# -- the answer for one case -------------------------------------------------------------------------


@dataclass(frozen=True)
class Offer:
    """One open way, its words filled in (a value). ``command`` is what to
    type, a line for each command; ``None`` on the fix, whose ``how`` holds the
    check's own fix lines. ``asks`` says the user has to rule, ``at_mac`` that
    they can only do so there."""

    id: str
    title: str
    when: str | None
    recommended: bool
    does: str
    follows: Follows | None
    reach: str
    skips: str
    recorded: str
    who: str
    asks: bool
    at_mac: bool
    undo: str
    good: str
    cost: str
    note: str | None
    command: str | None
    undo_command: str | None
    how: tuple[str, ...]

    def to_dict(self) -> dict:
        data = {key: getattr(self, key) for key in (
            "id", "title", "when", "recommended", "does", "reach", "skips", "recorded", "who",
            "asks", "at_mac", "undo", "good", "cost", "note", "command", "undo_command")}
        return {**data, "how": list(self.how),
                "follows": None if self.follows is None else self.follows.to_dict()}


@dataclass(frozen=True)
class Withheld:
    """A way somebody would look for that is not open here, and why (a value)."""

    title: str
    why: str

    def to_dict(self) -> dict:
        return {"title": self.title, "why": self.why}


@dataclass(frozen=True)
class Choices:
    """The answer for one case (a value): what follows if the work lands
    without a fix, the open ways, and the others with their reason."""

    case: Case
    follows: Follows
    offers: tuple[Offer, ...]
    withheld: tuple[Withheld, ...]

    def to_dict(self) -> dict:
        """The plain data every surface draws."""
        return {
            "case": self.case.to_dict(), "follows": self.follows.to_dict(),
            "offers": [way.to_dict() for way in self.offers],
            "withheld": [way.to_dict() for way in self.withheld],
        }


#: Two commands that would clear the check by reaching far past the case. They
#: are no ways, and are named once, last (ADR-044 D4).
_TOO_FAR = Withheld("Switch every rule off for a while",
                    "It would let through far more than this.")
_TOO_FAR_FOR_A_RULE = Withheld("Make the checkpoint of all house rules only warn",
                               "No rule would stop anything any more.")


def _said(words: Words | None, case: Case) -> str | None:
    return words(case) if callable(words) else words


def _offered(route: Route, case: Case) -> Offer:
    if case.rule is None and route.of_an_action:
        route = replace(route, **route.of_an_action)
    if route.many(case) > 1:
        route = replace(route, **route.of_several)
    who = route.who(case) if callable(route.who) else route.who
    return Offer(
        id=route.id, title=route.title, when=route.when, recommended=route.recommended,
        does=route.does, follows=None if route.follows is None else route.follows(case),
        reach=str(_said(route.reach, case)), skips=str(_said(route.skips, case)),
        recorded=str(_said(route.recorded, case)), who=who.says, asks=who.asks,
        at_mac=who.at_mac, undo=str(_said(route.undo, case)), good=route.good, cost=route.cost,
        note=_said(route.note, case), command="\n".join(route.typed(case)) or None,
        undo_command=route.untyped(case),
        how=case.stopped.fixes if route.recommended else (),
    )


def choices(case: Case) -> Choices:
    """What can be done about ``case``: each way asked in turn."""
    offers: list[Offer] = []
    withheld: list[Withheld] = []
    for route in ROUTES:
        answer = route.offer(case)
        if answer is True:
            offers.append(_offered(route, case))
        elif answer:
            withheld.append(Withheld(route.title, str(answer)))
    if case.cannot_judge is not None:
        withheld.insert(0, Withheld("Every other way", case.cannot_judge))
    withheld.append(_TOO_FAR)
    if case.rule is not None:
        withheld.append(_TOO_FAR_FOR_A_RULE)
    return Choices(case, case.returns.follows, tuple(offers), tuple(withheld))


def of_one(offer: Mapping) -> dict:
    """``offer`` in the words for one file or line: a request asks for one, whichever of
    several the case has."""
    way = route(offer["id"])
    return {**offer, **{key: getattr(way, key) for key in way.of_several}}


# -- another way asked for -------------------------------------------------------------------------------


def instead(given: Mapping | None, way: str, *, request: str, who: str) -> dict | str:
    """The way ``way`` of what a signing request carries, asked for in place of
    the one ``request`` asks ``who`` to sign: its id, its title and the line to
    run, whose reason names that request, so that it is another plan and asked
    about anew. A sentence where it cannot be asked for (ADR-044 D8)."""
    if given is None:
        return "this request carries no other ways to choose from"
    if way == given["way"]:
        return "this request asks for that way already"
    offer = next((one for one in given["offers"] if one["id"] == way), None)
    if offer is None:
        return f"this request does not offer a way called {way!r}"
    if offer["at_mac"]:
        return f"“{offer['title']}” can be taken only at the Mac"
    typed = (offer["command"] or "").splitlines()
    if route(way).either:
        typed = typed[:1]
    reason = shlex.quote(f"asked for on the oracle page, in place of request {request}")
    command = "\n".join(typed).replace(_WHY, f"--reason {reason}")
    return {"id": way, "title": offer["title"],
            "command": command.replace("<signer>", shlex.quote(who)) or None}


def next_step(asked: Mapping) -> str:
    """What :func:`instead` answered, told to whoever ran the declined command."""
    if asked["command"] is None:
        return "The user wants it fixed."
    typed = asked["command"].splitlines()
    run = (f"Run: {typed[0]}" if len(typed) == 1
           else "\n  ".join(["Run, one after the other:", *typed]))
    return f"The user asks for “{asked['title']}” instead. {run}"


# -- the block a terminal prints -----------------------------------------------------------------------

_WIDTH = 96
#: How many lines of one way are printed; ``--json`` holds them all.
_SHOWN = 3


def _filled(text: str, indent: str) -> list[str]:
    return textwrap.wrap(text, _WIDTH, initial_indent=indent, subsequent_indent=f"{indent}  ",
                         break_long_words=False, break_on_hyphens=False)


def _first_sentence(text: str) -> str:
    return text.split(". ", 1)[0].rstrip(".") + "."


def _head(found: Mapping) -> list[str]:
    """What stops the work, what it found and what follows."""
    case = found["case"]
    where = case["step"] or "the work"
    if case["rule"] is None:
        told = [f"“{case['title'] or ''}” ({', '.join(case['gates'])}) stops {where}."]
    else:
        whose = "yours" if case["owner"] == "user" else "the project's"
        told = [f"“{case['title'] or ''}” ({case['rule']}) stops {where}. The rule is {whose}."]
    told += _filled(f"It says: {case['found']}" if case["quoted"] else case["found"], "  ")
    told += _filled(f"If it lands without a fix: {found['follows']['says']}", "  ")
    return told


def _typed(ways: Sequence[Mapping]) -> list[str]:
    """What to type for one way, over every rule that shares it."""
    typed = list(dict.fromkeys(
        line for way in ways for line in (way["command"] or "").splitlines()))
    who = ways[0]["who"].rstrip(".")
    if len(typed) == 1:
        return [f"      {who}: {typed[0]}"]
    rest = len(typed) - _SHOWN - 1
    if len(ways) == 1 and rest > 0:
        # The last one may be another command, the one that prunes the list.
        *same, last = typed
        prune = [last] if last == _PRUNE else []
        more = len(typed) - len(prune) - _SHOWN
        typed = [*same[:_SHOWN], f"and {more} more like it", *prune]
    return [f"      {who}:", *(f"        {line}" for line in typed)]


def _way(ways: Sequence[Mapping], case_follows: Mapping) -> list[str]:
    way = ways[0]
    if way["recommended"]:
        how = [line for each in ways for line in each["how"]]
        return [f"  * {way['title']} [{way['id']}] (recommended)",
                *(f"      {line}" for line in how or [way["does"]])]
    told = [f"  - {way['title']} [{way['id']}]"]
    for name, text in (("Reach", way["reach"]), ("Skips", way["skips"]),
                       ("Recorded", way["recorded"]), ("Cost", _first_sentence(way["cost"]))):
        told += _filled(f"{name}: {text}", "      ")
    if way["follows"] is not None and way["follows"] != case_follows:
        told += _filled(f"After it: {way['follows']['says']}", "      ")
    if way["note"]:
        told += _filled(way["note"], "      ")
    return [*told, *_filled(str(way["when"]), "      "), *_typed(ways)]


#: What differs between two cases that read the same: what is typed.
_OWN = ("command", "undo_command", "how")


def _reads_as(found: Mapping) -> str:
    """What two cases have to share for one block: all but what is typed."""
    same = [{key: said for key, said in way.items() if key not in _OWN}
            for way in found["offers"]]
    return json.dumps([found["follows"], found["case"]["rule"] is None, same, found["withheld"]],
                      sort_keys=True)


def lines(many: Iterable[Choices]) -> list[str]:
    """The block a refused step prints (:func:`drawn`)."""
    return drawn(found.to_dict() for found in many)


def drawn(many: Iterable[Mapping]) -> list[str]:
    """The block over the plain data, as a signing request keeps it: for each
    rule what stops the work, the ways, and the ones that are not open. Rules
    whose ways read the same share one, each with its own lines to type."""
    shared: dict[str, list[Mapping]] = {}
    for found in many:
        shared.setdefault(_reads_as(found), []).append(found)
    told: list[str] = []
    for group in shared.values():
        if told:
            told.append("")
        for found in group:
            told += _head(found)
        told.append("")
        for ways in zip(*(found["offers"] for found in group), strict=True):
            told += _way(ways, group[0]["follows"])
        told.append("  Not offered:")
        for closed in group[0]["withheld"]:
            told += _filled(f"{closed['title']}: {closed['why']}", "    ")
    return told


def denied(many: Iterable[Choices]) -> list[str]:
    """The ways past what a hook refused, two lines each: a host caps what a denial
    may say (ADR-044 D6). The fix lines are not repeated: they stand in the verdict
    before it."""
    told: list[str] = []
    for found in many:
        told += _filled(f"“{found.case.title}”. If it is let through: {found.follows.says}", "")
        for offer in found.offers:
            if offer.recommended:
                continue
            told.append(" ".join(part for part in (
                f"  - {offer.title}. {offer.when}", offer.note) if part))
            typed = (offer.command or "").splitlines()[:1]
            told += [f"      {offer.who.rstrip('.')}: {line}" for line in typed]
    return told
