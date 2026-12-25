"""Judgement verdicts: the record, the parsing of a submission, and D5's checks.

ADR-012 D5 and the A4 rulings (DN-1 to DN-12). A judgement guideline is
answered by a structured, cited verdict, which any host, a script or a person
submits through the CLI. This module holds the record, reads a submission into
:class:`Submitted` values, and holds the pure checks behind D5's predicates:

- **P1**, the rule exists and applies: it is a judgement guideline, it is
  judged against the ruleset the pipeline pinned (DN-6, as amended for
  BUG_115 by DEC_ADR_012_B115: a rule the pin lacks is judged against the
  tree's ruleset, and a rule the change edited cannot be judged; see
  :func:`judged_against`), the change meets
  its ``applies_to`` through a changed file present in the tree, under
  ``applies_to`` and not path-excepted (DN-3), the state is a review-role
  state, and the rule's phases name review, landing or always (DN-2);
- **P2**, a ``pass`` or ``fail`` rests on evidence of a kind the rule's
  ``evidence`` allows;
- **P3**, each citation is spelled project-relative and names a UTF-8 text
  file the change touched, present in the tree (DN-4, DN-5), with a line range
  inside it; for ``scope: diff`` one cited range meets a line the change added;
- **P4**, each test is a selector a recorded run in this pipeline named,
  exactly, and for a ``pass`` the latest such run is green (DN-8);
- **P5**, an ``na`` names a declared condition of the rule, and carries no
  citations and no tests; a mechanical one holds only when the engine finds
  it true over the change (``core/findings.na_answer``, A4.2);
- **P6**, the note is capped and privacy-scanned;
- **P7**, a ``pass`` or ``na`` on a rule the user overturned is judged over a
  change that differs from the one overturned (DEC_ADR_040_B203).

The user's overturn (ADR-040 D9, increment 4): :func:`overturnable` names the
latest verdict on a rule and why it may not be overturned, and
:func:`overturn_record` is the user's fail made from it, carrying the
engine-only keys ``overturned`` and ``change``. The rule then stands
``overturned``: a failure at any severity, read without the re-check, since it
is the user's word and not an agent's judgement, until a ``pass`` or ``na`` on
it is recorded over a change that differs from what was overturned (ADR-040
ruling 13). :func:`overturn_in_force` is the one reading of whether it stands,
and a grant passes it only when the user gave it over that overturn
(DEC_ADR_040_B203). :func:`overturn_note` checks the note,
and :func:`followup_title`, :func:`followup_body` and :func:`followup_brief`
word the follow-up an overturn after the landing files.

Pure (DN-1). The file bytes, the added lines, the test runs, the pin and the
privacy scan arrive as values or callables in :class:`Facts`; this module
does no file read, no ``git`` call and no clock read. ``core/rules`` makes
every read, from the tree in hand, in ``plan_verdicts``, and the
``guidelines.verdicts_complete`` gate (A4.3) reads the same :class:`Facts`.
Recording is ``domains/pipeline``'s.

At the gate, :func:`standings` asks which judgement rules the change owes a
verdict (:func:`owed`, DN-2 and DN-3), lets a mechanical N/A condition the
engine finds true answer a rule itself (D5 item 5), and checks the latest
recorded verdict on every other owed rule again with :func:`check`, so a
verdict whose citations, tests, N/A or ruleset no longer hold is stale, and a
stale verdict is a missing one (D5, "Staleness"). :func:`not_owed` is the one
reading of why a rule is or is not owed, and :func:`unowed` names the recorded
verdicts on rules the change no longer owes, for ``guidelines verdicts show``
(A4.4), which prints the gate's own read. A live grant naming a judgement
guideline passes every failure of it but the user's overturn, a warn one's
included (A4.5, DN-9), and :func:`unused_grants` names each grant that passes
nothing.

A refused verdict never enters evidence (ruling 6): a check answers the record
only when no predicate failed, and names every problem when one did. The
engine never reads the note (D5, item 6), and no check reads the acting agent
(D1 item 2, DN-12): :attr:`VerdictRecord.agent`, :attr:`VerdictRecord.model`
and the submission's :attr:`VerdictRecord.token` are audit only.
"""

from __future__ import annotations

from collections.abc import Callable, Container, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from difflib import get_close_matches
from typing import Any

from . import routes
from .findings import NaAnswer
from .guidelines import Guideline, NaCondition, Ruleset, digest_of, meets
from .manifest import project_relative
from .routes import Against, Stopped

#: What a verdict can say (D5).
STATUSES = ("pass", "fail", "na")
#: The phases that owe a verdict (DN-2): a rule seen only while designing is
#: applied by the design agent and answered by nobody.
OWED_PHASES = frozenset({"review", "landing", "always"})
#: The roles a state may carry for a verdict to be accepted there (DN-2,
#: widened by ADR-040 D6): the review role, or the judge role a project's own
#: machine may give a state. Asked of the state, never of who submitted.
ACCEPTING_ROLES = ("review", "judge")
#: Where the CLI's submissions come from. The acting agent, where the host
#: can name one, is stamped on afterwards (A4.8), and the surface stays this.
SURFACE_CLI = "cli"

#: The keys of one submitted object (D5's schema). ``ruleset`` and a
#: citation's ``blob`` are the engine's to record; a submission may carry
#: them, and then they must equal what the engine records.
_ENTRY_KEYS = frozenset(
    {"rule", "status", "citations", "tests", "na_condition", "note", "ruleset"}
)
_CITATION_KEYS = frozenset({"path", "lines", "blob"})

#: The predicate a problem of a submission's shape is named by.
SHAPE = "shape"
#: The predicate a refusal of the whole is named by when there is nothing to
#: check a verdict against: no session, no running pipeline, no ruleset.
PRECONDITION = "pipeline"
#: The predicate a refusal of the whole is named by when the submitted file
#: cannot be read, or is not JSON.
SUBMISSION = "submission"
#: Every name a refused submission gives a problem: the whole's two, a
#: shape problem, and D5's seven predicates. A host, a script or the
#: conformance harness compares these, never the prose (A4 increment 7).
PREDICATES = (PRECONDITION, SUBMISSION, SHAPE, "P1", "P2", "P3", "P4", "P5", "P6", "P7")
#: What a recorded verdict that cites nothing is stale by once the change
#: stands on another commit of the base branch (ADR-046 D17). Never a
#: submission's: a new verdict is about the ground it is given on.
GROUND = "ground"


@dataclass(frozen=True)
class Problem:
    """One reason a verdict is refused: the predicate, what failed, the fix."""

    predicate: str
    message: str
    fix: str

    def describe(self) -> str:
        return f"{self.predicate}: {self.message}; fix: {self.fix}"


@dataclass(frozen=True)
class Refusal:
    """One line of a refused submission, and the names a reader compares.

    ``line`` is what the refusal prints. ``predicate`` is one of
    :data:`PREDICATES`; ``entry`` (counted from 1) and ``rule`` say which
    entry it was asked of, and are ``None`` for a problem of the whole, or
    a rule an entry did not name.
    """

    predicate: str
    line: str
    entry: int | None = None
    rule: str | None = None

    def record(self) -> dict[str, Any]:
        """As plain data: what a refusal prints under ``--json``."""
        return {"entry": self.entry, "rule": self.rule, "predicate": self.predicate,
                "problem": self.line}


@dataclass(frozen=True)
class Cited:
    """A citation as submitted: a path and a line range, and a claimed blob."""

    path: str
    first: int
    last: int
    blob: str | None = None


@dataclass(frozen=True)
class Submitted:
    """One verdict as submitted, before any check."""

    rule: str
    status: str
    citations: tuple[Cited, ...] = ()
    tests: tuple[str, ...] = ()
    na_condition: str | None = None
    note: str | None = None
    #: The ruleset digest the submitter claims, which must be the tree's.
    ruleset: str | None = None


@dataclass(frozen=True)
class Citation:
    """A checked citation, with the blob of the cited file the engine read."""

    path: str
    first: int
    last: int
    #: ``digest_of`` the cited file's bytes in the tree at submission, so a
    #: later edit of the file makes the verdict stale (D5, "Staleness").
    blob: str

    def record(self) -> dict[str, Any]:
        return {"path": self.path, "lines": [self.first, self.last], "blob": self.blob}


@dataclass(frozen=True)
class VerdictRecord:
    """A verdict the checks accepted, as ``Pipeline.evidence["verdicts"]`` holds it.

    No clock time (the record is evidence about the change, not about when it
    was written). ``token`` is the submission's: one random value on every
    record one submission writes, set by ``domains/guidelines`` and printed
    by the command, so the host can find these records again (A4.8, the
    user's ruling b). ``agent`` is what the host then stamps there, once
    (DN-12, ruling a), and ``model`` is what that agent's own transcript
    showed it running on, stamped the same way (the A7 ruling 11). Each is
    written only when set, and no gate may ever read any of them (D1 item 2).
    """

    rule: str
    status: str
    citations: tuple[Citation, ...]
    tests: tuple[str, ...]
    na_condition: str | None
    note: str | None
    #: The ruleset digest the verdict was judged against: the pin, or the
    #: tree's for a rule the pin lacks (:func:`judged_against`).
    ruleset: str
    #: The pipeline state it was submitted in.
    state: str
    surface: str
    agent: str | None = None
    token: str | None = None
    model: str | None = None
    #: The digest of the change it was judged over (``core/git.change_digest``),
    #: read only to tell whether an overturn is answered; ``None`` where git
    #: could not say.
    change: str | None = None
    #: The commit of the base branch the change stood on when it was judged
    #: (ADR-046 D17); ``None`` where git could not say.
    point: str | None = None
    #: The commit a ``session sync`` had taken in, on a verdict made after it
    #: in the landing state.
    after_sync: str | None = None

    def record(self) -> dict[str, Any]:
        recorded: dict[str, Any] = {
            "rule": self.rule,
            "status": self.status,
            "citations": [c.record() for c in self.citations],
            "tests": list(self.tests),
            "na_condition": self.na_condition,
            "note": self.note,
            "ruleset": self.ruleset,
            "state": self.state,
            "surface": self.surface,
        }
        if self.change is not None:
            recorded[CHANGE_KEY] = self.change
        if self.point is not None:
            recorded[POINT_KEY] = self.point
        if self.after_sync is not None:
            recorded[AFTER_SYNC_KEY] = self.after_sync
        if self.agent is not None:
            recorded["agent"] = self.agent
        if self.token is not None:
            recorded["token"] = self.token
        if self.model is not None:
            recorded["model"] = self.model
        return recorded


@dataclass(frozen=True)
class Entry:
    """One entry of a submission, numbered from one, parsed or not."""

    index: int
    submitted: Submitted | None
    problems: tuple[Problem, ...] = ()


@dataclass(frozen=True)
class Parsed:
    """A whole submission: its entries, and problems of the whole."""

    entries: tuple[Entry, ...]
    problems: tuple[Problem, ...] = ()


#: ``added()``: every touched file with the lines the change added to it, or
#: ``None`` when git cannot say (no base recorded, no merge base, a leg it
#: could not read). Asked only for a ``scope: diff`` rule.
Added = Callable[[], "Mapping[str, Container[int]] | None"]


@dataclass(frozen=True)
class Facts:
    """Everything the checks read, gathered by ``core/rules`` (DN-1)."""

    #: The digest of the ruleset in the tree in hand.
    tree_digest: str
    #: The digest the pipeline pinned at start; ``None`` for no pin, or a pin
    #: with a null digest, and then the tree's digest stands (DN-6).
    pin: str | None
    #: The pipeline's current state and the roles the machine gives it.
    state: str
    roles: tuple[str, ...]
    #: The changed files present in the tree, project-relative; ``None`` when
    #: the changed set could not be established.
    touched: tuple[str, ...] | None
    #: ``read(rel)``: a touched file's bytes in the tree, or ``None``.
    read: Callable[[str], bytes | None]
    added: Added
    #: This pipeline's ``test_runs`` records, oldest first.
    test_runs: tuple[Any, ...] = ()
    note_max_chars: int = 280
    #: ``scan(note)``: each privacy finding in the note, described.
    scan: Callable[[str], Iterable[str]] = lambda text: ()
    surface: str = SURFACE_CLI
    #: Why the state's roles could not be read (a methodology that no longer
    #: loads); ``None`` when they could.
    roles_problem: str | None = None
    #: ``na(rule, condition, touched)``: the engine's answer to a mechanical
    #: N/A condition over the touched files (``core/findings.na_answer``,
    #: A4.2). ``None`` when it was not read, and an ``na`` naming a
    #: mechanical condition is then refused.
    na: Callable[[Guideline, NaCondition, tuple[str, ...]], NaAnswer] | None = None
    #: The pinned ruleset's rules by id, read where the pin's own bytes are
    #: (DEC_ADR_012_B115). ``None`` when the tree is the pin, nothing was
    #: pinned, or they could not be read; every rule is then judged by the
    #: digest alone, as DN-6 first ruled.
    pinned_rules: Mapping[str, Guideline] | None = None
    #: Why the pinned rules could not be read, named in the refusal.
    pinned_problem: str | None = None
    #: The digest of the session's change now, or ``None`` when git cannot say.
    change: Callable[[], str | None] = lambda: None
    #: ``overturn(rule)``: the user's overturn standing on the rule over the
    #: session's pipelines (:func:`overturn_in_force`), else ``None``.
    overturn: Callable[[str], Overturn | None] = lambda rule: None
    #: The commit of the base branch the change stands on now, or ``None``
    #: when git cannot say.
    point: Callable[[], str | None] = lambda: None
    #: The pipeline has landed and its session has not merged: a verdict is
    #: still taken, since the base branch may have come in since (ADR-046 D17).
    reopened: bool = False
    #: The commit the last ``session sync`` took in, where ``reopened``.
    after_sync: str | None = None


@dataclass(frozen=True)
class Checked:
    """One entry checked: the record when every predicate held, else why not."""

    index: int
    rule: str | None
    record: VerdictRecord | None
    problems: tuple[Problem, ...] = field(default=())

    def describe(self) -> list[str]:
        return [refusal.line for refusal in self.refusals()]

    def refusals(self) -> list[Refusal]:
        """Each problem as a refusal line, named by this entry and its rule."""
        named = f"entry {self.index} ({self.rule})" if self.rule else f"entry {self.index}"
        return [
            Refusal(problem.predicate, f"{named}: {problem.describe()}", self.index, self.rule)
            for problem in self.problems
        ]


# -- parsing ---------------------------------------------------------------------------


def _shape(message: str, fix: str = "write the entry in D5's schema") -> Problem:
    return Problem(SHAPE, message, fix)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_citation(number: int, raw: Any) -> tuple[Cited | None, list[Problem]]:
    where = f"citation {number}"
    if not isinstance(raw, Mapping):
        return None, [_shape(f"{where} is not an object",
                             'a citation is {"path": ..., "lines": [first, last]}')]
    problems = [
        _shape(f"{where} has unknown key {key}", "a citation holds path, lines and blob")
        for key in sorted(set(raw) - _CITATION_KEYS, key=str)
    ]
    path = raw.get("path")
    if not isinstance(path, str) or not path:
        problems.append(_shape(f"{where} names no path", "give the cited file's path"))
    lines = raw.get("lines")
    if not (isinstance(lines, list) and len(lines) == 2 and all(_is_int(n) for n in lines)):
        problems.append(_shape(f"{where}'s lines must be two integers, got {lines!r}",
                               "give the first and the last cited line"))
    blob = raw.get("blob")
    if blob is not None and not isinstance(blob, str):
        problems.append(_shape(f"{where}'s blob must be a string, got {blob!r}",
                               "leave the blob out; the engine records it"))
    if problems:
        return None, problems
    return Cited(path=path, first=lines[0], last=lines[1], blob=blob), []


def parse_entry(raw: Any) -> tuple[Submitted | None, tuple[Problem, ...]]:
    """One submitted object read into a :class:`Submitted`, or every reason not."""
    if not isinstance(raw, Mapping):
        return None, (_shape(f"the entry is not an object, got {type(raw).__name__}"),)
    problems = [
        _shape(f"unknown key {key}", f"an entry holds {', '.join(sorted(_ENTRY_KEYS))}")
        for key in sorted(set(raw) - _ENTRY_KEYS, key=str)
    ]
    rule = raw.get("rule")
    if not isinstance(rule, str) or not rule or len(rule.split()) != 1 or rule != rule.strip():
        problems.append(_shape("the entry names no rule", "give the judgement guideline's id"))
    status = raw.get("status")
    if status not in STATUSES:
        problems.append(_shape(f"status must be one of {', '.join(STATUSES)}, got {status!r}",
                               "answer pass, fail or na"))
    citations: list[Cited] = []
    raw_citations = raw.get("citations", [])
    if not isinstance(raw_citations, list):
        problems.append(_shape("citations must be a list", "give a list of citations"))
    else:
        for number, item in enumerate(raw_citations, start=1):
            cited, wrong = _parse_citation(number, item)
            problems.extend(wrong)
            if cited is not None:
                citations.append(cited)
    tests = raw.get("tests", [])
    if not (isinstance(tests, list) and all(isinstance(t, str) and t.strip() for t in tests)):
        problems.append(_shape("tests must be a list of selectors",
                               "give each test as the selector a recorded run named"))
        tests = []
    condition = raw.get("na_condition")
    if condition is not None and not (isinstance(condition, str) and condition):
        problems.append(_shape(f"na_condition must be null or a condition id, got {condition!r}",
                               "name one of the rule's claim conditions"))
    note = raw.get("note")
    if note is not None and not isinstance(note, str):
        problems.append(_shape(f"note must be null or a string, got {note!r}",
                               "write the note as text"))
    ruleset = raw.get("ruleset")
    if ruleset is not None and not isinstance(ruleset, str):
        problems.append(_shape(f"ruleset must be null or a digest, got {ruleset!r}",
                               "leave the ruleset out; the engine records it"))
    if problems:
        return None, tuple(problems)
    return Submitted(
        rule=rule, status=status, citations=tuple(citations), tests=tuple(tests),
        na_condition=condition, note=note, ruleset=ruleset,
    ), ()


def parse_submission(data: Any) -> Parsed:
    """A bulk submission: a JSON list of D5 objects, each entry parsed."""
    if not isinstance(data, list):
        return Parsed(entries=(), problems=(
            _shape("a submission is a JSON list of verdict objects",
                   "wrap the verdicts in a list"),
        ))
    if not data:
        return Parsed(entries=(), problems=(
            _shape("the submission holds no verdict", "give at least one verdict"),
        ))
    entries = []
    for index, raw in enumerate(data, start=1):
        submitted, problems = parse_entry(raw)
        entries.append(Entry(index=index, submitted=submitted, problems=problems))
    return Parsed(entries=tuple(entries))


# -- P1, the rule exists and applies --------------------------------------------------------


def applies_problems(
    sub: Submitted,
    rule: Guideline | None,
    facts: Facts,
    ids: Sequence[str] = (),
    *,
    submitting: bool = True,
) -> list[Problem]:
    """P1. With no rule, or one that is not judgement, nothing else is asked.

    The review-role predicate is asked only at submission (DN-2): the gate
    checks a recorded verdict again at the landing, which is no review state,
    and the record was refused in any state the pipeline had since left.
    """
    if rule is None:
        near = get_close_matches(sub.rule, list(ids), n=1, cutoff=0.6)
        hint = f"did you mean {near[0]!r}? " if near else ""
        return [Problem(
            "P1", f"no guideline {sub.rule!r} in the ruleset",
            f"{hint}'invariant guidelines show' lists the guidelines",
        )]
    if rule.check.kind != "judgement":
        return [Problem(
            "P1",
            f"{rule.id} is a {rule.check.kind} guideline; the engine answers it, "
            f"and no verdict is asked for",
            "invariant check guidelines.mechanical_clean"
            if rule.check.kind != "engine" else f"invariant check {rule.check.rule}",
        )]
    problems: list[Problem] = []
    judged = judged_against(rule, facts)
    if judged is None:
        problems.append(_pin_problem(rule, facts))
    elif sub.ruleset is not None and sub.ruleset != judged:
        problems.append(Problem(
            "P1",
            f"the entry names ruleset {sub.ruleset}, and {rule.id} is judged against "
            f"{judged}",
            "leave the ruleset out; the engine records the one it judged against",
        ))
    if submitting:
        problems.extend(_role_problems(facts))
    if not set(rule.phases) & OWED_PHASES:
        problems.append(Problem(
            "P1",
            f"{rule.id}'s phases ({', '.join(rule.phases)}) name neither review, landing "
            f"nor always, so no verdict is owed",
            "answer only the guidelines the review owes",
        ))
    if facts.touched is None:
        problems.append(Problem(
            "P1",
            f"the changed set could not be established, so whether {rule.id} applies "
            f"cannot be said",
            "invariant session files add <path>, or check the session's base branch",
        ))
    elif not any(meets(rule, rel) for rel in facts.touched):
        problems.append(Problem(
            "P1",
            f"no changed file in the tree falls under {rule.id}'s applies_to "
            f"({', '.join(rule.applies_to)}) outside its path exceptions (DN-3)",
            "submit a verdict only for a guideline the change meets",
        ))
    return problems


def judged_against(rule: Guideline, facts: Facts) -> str | None:
    """The ruleset digest a verdict on ``rule`` is judged against, or ``None``.

    DN-6, as amended for BUG_115 (DEC_ADR_012_B115) and by ADR-037 ruling 11
    (DEC_ADR_037_D16): :func:`pinned_judgement` over the facts.
    """
    return pinned_judgement(rule, pin=facts.pin, tree_digest=facts.tree_digest,
                            pinned_rules=facts.pinned_rules)


def judged_alike(before: Guideline, now: Guideline) -> bool:
    """Does ``now`` hold the obligation ``before`` held (ADR-037 ruling 11)?

    A verdict answers a rule's statement over the files its ``applies_to``
    meets (less ``exclude``) by the evidence its ``check`` asks; those alone
    are compared. Exceptions, the ruled entry, severity, phases and prose may
    move the ruleset's digest without changing what a verdict answers.
    """
    return (before.statement == now.statement and before.applies_to == now.applies_to
            and before.exclude == now.exclude and before.check == now.check)


def pinned_judgement(
    rule: Guideline, *, pin: str | None, tree_digest: str,
    pinned_rules: Mapping[str, Guideline] | None,
) -> str | None:
    """The one judgement of the digest a verdict on ``rule`` is judged against.

    The pin governs every rule it holds, and nothing repins:

    - the tree is the pin (a null pin takes the tree's digest): the pin;
    - the tree moved, and the pinned rules were read: a rule the pin lacks
      holds no pinned obligation to dodge, so it is judged against the tree's
      ruleset; a rule the pin holds :func:`judged_alike` is judged against
      the pin; a rule whose statement, applies_to or check changed is
      ``None``, since the pinned rule it must be judged against is no longer
      in the tree;
    - the tree moved, and the pinned rules could not be read: ``None``.

    P1 asks it through :func:`judged_against`, and the turn hook through
    :func:`refused_on_pin`, so the two cannot disagree.
    """
    pinned = pin or tree_digest
    if tree_digest == pinned:
        return pinned
    if pinned_rules is None:
        return None
    before = pinned_rules.get(rule.id)
    if before is None:
        return tree_digest
    return pinned if judged_alike(before, rule) else None


def refused_on_pin(
    rules: Iterable[Guideline], *, pin: str | None, tree_digest: str,
    pinned_rules: Mapping[str, Guideline] | None,
) -> tuple[str, ...] | None:
    """The judgement rules a verdict is refused on by the pin, in order.

    ``()`` when the tree is the pin or every rule is judged; ``None`` when
    the tree moved and the pinned rules could not be read, so every verdict
    is refused (ADR-037 ruling 11, DEC_ADR_037_D16).
    """
    if (pin or tree_digest) == tree_digest:
        return ()
    if pinned_rules is None:
        return None
    return tuple(
        rule.id for rule in rules
        if rule.check.kind == "judgement"
        and pinned_judgement(rule, pin=pin, tree_digest=tree_digest,
                             pinned_rules=pinned_rules) is None
    )


def _pin_problem(rule: Guideline, facts: Facts) -> Problem:
    """P1's refusal of a rule that cannot be judged against the pin (DN-6)."""
    pinned = facts.pin or facts.tree_digest
    fresh = "finish this pipeline and start a fresh one under the edited ruleset"
    if facts.pinned_rules is None:
        unread = (
            f", whose rules cannot be read ({facts.pinned_problem})"
            if facts.pinned_problem else ""
        )
        return Problem(
            "P1",
            f"the ruleset in the tree is {facts.tree_digest}, and the pipeline pinned "
            f"{pinned}{unread}; a verdict is judged against the pin (DN-6)",
            f"restore the pinned ruleset, or {fresh}",
        )
    return Problem(
        "P1",
        f"the ruleset in the tree is {facts.tree_digest}, and it edits {rule.id}'s "
        f"statement, applies_to or check as the pipeline pinned it in {pinned}; a "
        f"verdict on a rule the pin holds is judged "
        f"against the pin (DN-6)",
        f"restore {rule.id} as the pinned ruleset holds it, or {fresh}",
    )


def _role_problems(facts: Facts) -> list[Problem]:
    """P1's role predicate (DN-2, widened by ADR-040 D6), asked at submission
    only. A landed pipeline whose session has not merged meets it (ADR-046 D17)."""
    if facts.reopened:
        return []
    if facts.roles_problem is not None:
        return [Problem(
            "P1", f"the state's roles cannot be read: {facts.roles_problem}",
            "invariant pipeline status",
        )]
    if not set(ACCEPTING_ROLES) & set(facts.roles):
        neither = " nor ".join(f"the {role}" for role in ACCEPTING_ROLES)
        return [Problem(
            "P1",
            f"state {facts.state!r} carries neither {neither} role; verdicts are "
            f"accepted only in a {' or '.join(ACCEPTING_ROLES)} state (DN-2)",
            "advance the pipeline to its review state, then submit",
        )]
    return []


# -- P2, evidence of an allowed kind --------------------------------------------------------


def evidence_problems(sub: Submitted, rule: Guideline) -> list[Problem]:
    """P2. A ``pass`` or ``fail`` rests on evidence the rule's ``evidence`` allows.

    A kind the rule does not allow is refused, not ignored: a test named on a
    citation-only rule would be recorded as evidence no check had weighed.
    """
    if sub.status == "na":
        return []
    evidence = rule.check.evidence
    cited, tested = bool(sub.citations), bool(sub.tests)
    wrong = {
        "citation": (not cited or tested, "a citation, and no test"),
        "test": (not tested or cited, "a test, and no citation"),
        "either": (not (cited or tested), "a citation or a test"),
        "both": (not (cited and tested), "a citation and a test"),
    }
    failed, wanted = wrong.get(evidence, (True, f"evidence {evidence!r}"))
    if not failed:
        return []
    return [Problem(
        "P2",
        f"{rule.id} takes evidence: {evidence}, so a {sub.status} rests on {wanted}",
        "cite with --cite <path> <first> <last>" if evidence == "citation"
        else "name a test with --test <selector>" if evidence == "test"
        else "give the evidence the rule declares",
    )]


# -- P3, each citation is real ---------------------------------------------------------------


def _line_count(text: str) -> int:
    """Lines split on line feeds, as findings count them; a last line without
    a line feed counts, and an empty file has none."""
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def citation_problems(
    sub: Submitted, rule: Guideline, facts: Facts, *, submitting: bool = True
) -> tuple[tuple[Citation, ...], list[Problem]]:
    """P3. Each citation checked, with its blob; the diff asked for ``scope: diff``.

    A blob that is not the file's is a submitter's slip at submission, and at
    the gate (``submitting=False``) the file changed after the verdict, which
    a fresh verdict answers (D5, "Staleness").
    """
    citations: list[Citation] = []
    problems: list[Problem] = []
    touched = set(facts.touched or ())
    for number, cited in enumerate(sub.citations, start=1):
        where = f"citation {number} ({cited.path}:{cited.first}-{cited.last})"
        canonical = project_relative(cited.path)
        if canonical != cited.path or canonical in (None, "."):
            fix = (f"spell it {canonical}" if canonical not in (None, ".")
                   else "cite a file inside the project, project-relative")
            problems.append(Problem("P3", f"{where} is not spelled project-relative", fix))
            continue
        if cited.path not in touched:
            problems.append(Problem(
                "P3", f"{where} is not a file the change touched in the tree (DN-4)",
                "cite a file the change touched",
            ))
            continue
        data = facts.read(cited.path)
        if data is None:
            problems.append(Problem("P3", f"{where}: the file could not be read",
                                    "cite a file that can be read"))
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            problems.append(Problem("P3", f"{where}: the file is not UTF-8 text",
                                    "cite a text file"))
            continue
        count = _line_count(text)
        if not 1 <= cited.first <= cited.last <= count:
            problems.append(Problem(
                "P3", f"{where} is not a range inside the file's {count} line(s)",
                "cite 1 <= first <= last <= the file's line count",
            ))
            continue
        blob = digest_of(data)
        if cited.blob is not None and cited.blob != blob:
            problems.append(Problem(
                "P3", f"{where} names blob {cited.blob}, and the file in the tree is {blob}",
                "leave the blob out; the engine records it",
            ) if submitting else Problem(
                "P3",
                f"{where}: the file is {blob} in the tree, and was {cited.blob} when the "
                f"verdict was recorded",
                f"answer {rule.id} again on the file as it is now: "
                f"invariant guidelines verdict {rule.id}",
            ))
            continue
        citations.append(Citation(cited.path, cited.first, cited.last, blob))
    # Asked over the citations that held, and only when one did: a verdict
    # with no valid citation is refused already, by the problems above.
    if rule.check.verdict_scope == "diff" and citations and sub.status != "na":
        problems.extend(_diff_problems(rule, citations, facts))
    return tuple(citations), problems


def _diff_problems(rule: Guideline, citations: list[Citation], facts: Facts) -> list[Problem]:
    added = facts.added()
    if added is None:
        return [Problem(
            "P3",
            f"{rule.id} is scope: diff, and the lines the change added are unanswerable: "
            f"no base recorded, no merge base, or a diff git could not give",
            "check the session's base branch is reachable",
        )]
    for citation in citations:
        lines = added.get(citation.path)
        if lines is not None and any(
            n in lines for n in range(citation.first, citation.last + 1)
        ):
            return []
    return [Problem(
        "P3",
        f"{rule.id} is scope: diff, and no valid cited range meets a line the change added",
        "cite a range that holds a line this change added",
    )]


# -- P4, each test is real ---------------------------------------------------------------------


def selector_problems(sub: Submitted, runs: Sequence[Any]) -> list[Problem]:
    """P4 (DN-8). A selector counts only when a recorded run named it exactly;
    a full run never vouches for a named test. For a ``pass`` the latest run
    naming it must be green: passed, and not read as red."""
    problems: list[Problem] = []
    for selector in sub.tests:
        naming = [
            run for run in runs
            if isinstance(run, Mapping)
            and isinstance(run.get("selectors"), list)
            and selector in run["selectors"]
        ]
        if not naming:
            problems.append(Problem(
                "P4",
                f"no recorded run in this pipeline named {selector}; a full run never "
                f"vouches for a named test (DN-8)",
                f"invariant pipeline test --selector {selector}",
            ))
            continue
        latest = naming[-1]
        if sub.status == "pass" and not (
            latest.get("passed") is True and not latest.get("read_as_red")
        ):
            problems.append(Problem(
                "P4", f"the latest run naming {selector} was not green",
                f"fix it, then: invariant pipeline test --selector {selector}",
            ))
    return problems


# -- P5, na is chosen, not written -----------------------------------------------------------------


def na_problems(sub: Submitted, rule: Guideline, facts: Facts) -> list[Problem]:
    """P5. An ``na`` names one of the rule's declared conditions, and nothing
    else of a verdict; a ``pass`` or ``fail`` names none. A claim is the
    agent's pick, recorded for audit. A mechanical condition holds only when
    the engine finds it true over the change (A4.2): false or unanswerable,
    and the ``na`` is refused, naming why."""
    claims = [c.id for c in rule.check.not_applicable_when if c.claim is not None]
    if sub.status != "na":
        if sub.na_condition is not None:
            return [Problem("P5", f"a {sub.status} names no na condition",
                            "drop --na-condition, or answer na")]
        return []
    if rule.owner == "user":
        # ADR-032 D7: only the user excepts such a rule, and only the
        # engine's mechanical conditions answer it N/A, at the gate.
        return [Problem(
            "P5",
            f"{rule.id} is owner: user, so no submitted na answers it: only the user "
            f"excepts it, and only the engine's mechanical N/A conditions answer it "
            f"N/A, on their own (ADR-032 D7)",
            f"answer pass or fail; to set a file aside, propose to the user: "
            f"{routes.EXCEPT} {rule.id} <path> {routes.RULED_BY}",
        )]
    problems: list[Problem] = []
    if sub.citations or sub.tests:
        problems.append(Problem("P5", "an na carries no citations and no tests",
                                "drop the citations and tests, or answer pass or fail"))
    declared = [c.id for c in rule.check.not_applicable_when]
    if not declared:
        problems.append(Problem(
            "P5", f"{rule.id} declares no not_applicable_when condition, so na is not available",
            "answer pass or fail",
        ))
        return problems
    if sub.na_condition is None:
        problems.append(Problem("P5", "an na names the condition it rests on",
                                f"name one of {', '.join(declared)}"))
        return problems
    condition = next(
        (c for c in rule.check.not_applicable_when if c.id == sub.na_condition), None
    )
    if condition is None:
        problems.append(Problem("P5", f"{rule.id} declares no condition {sub.na_condition!r}",
                                f"name one of {', '.join(declared)}"))
    elif condition.mechanical is not None:
        problems.extend(_mechanical_problems(rule, condition, facts, claims))
    return problems


def _mechanical_problems(
    rule: Guideline, condition: NaCondition, facts: Facts, claims: Sequence[str]
) -> list[Problem]:
    """A mechanical condition, put to the engine. It is asked only over a
    changed set that could be established; P1 names the one that could not."""
    otherwise = "answer pass or fail with the evidence the rule declares" + (
        f", or name a claim that is true ({', '.join(claims)})" if claims else ""
    )
    mechanical = f"{condition.id} is a mechanical condition"
    if facts.touched is None:
        return [Problem("P5", f"{mechanical}, and the changed set could not be established",
                        otherwise)]
    if facts.na is None:
        return [Problem("P5", f"{mechanical}, and the engine's answer to it was not read",
                        otherwise)]
    answer = facts.na(rule, condition, facts.touched)
    if answer.holds is True:
        return []
    if answer.holds is False:
        return [Problem(
            "P5", f"{mechanical}, and the engine finds it false over this change: "
            f"{answer.reason}", otherwise,
        )]
    return [Problem(
        "P5", f"{mechanical}, and the engine finds it unanswerable over this change: "
        f"{answer.reason}",
        otherwise,
    )]


# -- P6, the note is bounded and inert ---------------------------------------------------------------


def note_problems(sub: Submitted, facts: Facts) -> list[Problem]:
    """P6. At most ``note_max_chars`` characters, and no privacy finding."""
    if sub.note is None:
        return []
    problems: list[Problem] = []
    if len(sub.note) > facts.note_max_chars:
        problems.append(Problem(
            "P6",
            f"the note is {len(sub.note)} characters, over the cap of {facts.note_max_chars}",
            "shorten it; guidelines.verdicts.note_max_chars sets the cap",
        ))
    found = list(facts.scan(sub.note))
    if found:
        problems.append(Problem(
            "P6", f"the note fails the privacy scan ({'; '.join(found)})",
            "remove it from the note",
        ))
    return problems


# -- P7, an overturned rule is answered over a changed change ------------------------------------------


def overturn_problems(sub: Submitted, facts: Facts) -> list[Problem]:
    """P7. A ``pass`` or ``na`` on a rule the user overturned is judged over a
    change that differs from the one overturned (ADR-040 ruling 13). A
    ``fail`` is recorded as any is: it clears nothing."""
    if sub.status not in ANSWERS_AN_OVERTURN:
        return []
    overturn = facts.overturn(sub.rule)
    if overturn is None:
        return []
    change = facts.change()
    if overturn.answered_by(change):
        return []
    why = ("that overturn did not record the change it was made over" if not overturn.comparable
           else "the change cannot be read from the merge base" if change is None
           else "the change is still the one overturned")
    return [Problem(
        "P7", f"the user overturned {sub.rule} ({overturn.note}), and {why}, so a "
        f"{sub.status} does not answer it", overturn.fix(sub.rule))]


# -- one entry, and a whole submission -------------------------------------------------------------


def check(
    sub: Submitted,
    rule: Guideline | None,
    facts: Facts,
    ids: Sequence[str] = (),
    index: int = 0,
    *,
    submitting: bool = True,
) -> Checked:
    """Every predicate over one submitted verdict, every problem named.

    ``submitting=False`` is the gate's re-check of a recorded verdict: every
    predicate but the review-role one (DN-2) and P7, since the gate reads the
    overturn itself before it re-checks anything.
    """
    problems = applies_problems(sub, rule, facts, ids, submitting=submitting)
    if rule is None or rule.check.kind != "judgement":
        return Checked(index=index, rule=sub.rule, record=None, problems=tuple(problems))
    problems += evidence_problems(sub, rule)
    citations, cited = citation_problems(sub, rule, facts, submitting=submitting)
    problems += cited
    problems += selector_problems(sub, facts.test_runs)
    problems += na_problems(sub, rule, facts)
    problems += note_problems(sub, facts)
    if submitting:
        problems += overturn_problems(sub, facts)
    judged = judged_against(rule, facts)
    if problems or judged is None:
        return Checked(index=index, rule=sub.rule, record=None, problems=tuple(problems))
    return Checked(index=index, rule=sub.rule, record=VerdictRecord(
        rule=rule.id, status=sub.status, citations=citations, tests=sub.tests,
        na_condition=sub.na_condition, note=sub.note,
        ruleset=judged, state=facts.state, surface=facts.surface,
        change=facts.change(), point=facts.point(), after_sync=facts.after_sync,
    ))


def check_all(parsed: Parsed, ruleset: Ruleset, facts: Facts) -> tuple[Checked, ...]:
    """Each entry checked. One rule named twice is refused at the second entry,
    because which of the two answers the rule could not be said."""
    ids = tuple(r.id for r in ruleset.rules)
    first: dict[str, int] = {}
    results: list[Checked] = []
    for entry in parsed.entries:
        if entry.submitted is None:
            results.append(Checked(index=entry.index, rule=None, record=None,
                                   problems=entry.problems))
            continue
        result = check(entry.submitted, ruleset.by_id(entry.submitted.rule), facts, ids,
                       index=entry.index)
        seen = first.setdefault(entry.submitted.rule, entry.index)
        if seen != entry.index:
            twice = _shape(
                f"rule {entry.submitted.rule} is answered twice, here and in entry {seen}",
                "give one verdict per rule in a submission",
            )
            result = Checked(index=entry.index, rule=entry.submitted.rule, record=None,
                             problems=(twice, *result.problems))
        results.append(result)
    return tuple(results)


# -- the gate: which rules are owed, and how each stands (A4.3) ------------------------------------

#: How an owed rule stands at the gate.
#: ``current``: its latest verdict still holds. ``missing``: it has none.
#: ``stale``: its latest no longer holds, and is treated as missing (D5).
#: ``engine``: a mechanical N/A condition the engine finds true answers it.
CURRENT = "current"
MISSING = "missing"
STALE = "stale"
ENGINE = "engine"

#: ``overturned``: the user overturned a verdict on it (ADR-040 D9), a failure
#: at any severity until a pass or na over a changed change answers it.
OVERTURNED = "overturned"

#: The engine-only key of the user's fail: the status it overturned.
OVERTURNED_KEY = "overturned"
#: The engine-only key of a verdict's change, the digest it was judged over.
CHANGE_KEY = "change"
#: The engine-only keys of ADR-046 D17: the commit of the base branch the change
#: stood on, the one a sync had taken in, and what a sync that carried the
#: verdict over moved it between.
POINT_KEY = "point"
AFTER_SYNC_KEY = "after_sync"
CARRIED_KEY = "carried"
#: The engine-only key of a carried citation: its lines and blob before.
WAS_KEY = "was"
#: The statuses that answer an overturn, over a change that differs.
ANSWERS_AN_OVERTURN = ("pass", "na")

#: The keys of a record the engine writes and a submission may not carry.
#: ``signed`` is the retired verdict request's (ADR-037 D17, retired by
#: ADR-040 I5): nothing writes it now, but a record written before keeps it.
_RECORD_ONLY_KEYS = frozenset(
    {"state", "surface", "agent", "token", "model", "signed", OVERTURNED_KEY, CHANGE_KEY,
     POINT_KEY, AFTER_SYNC_KEY, CARRIED_KEY})


#: What each standing that can stop a gate is to ``core/routes``.
_AGAINST = {
    MISSING: Against.UNJUDGED,
    STALE: Against.STALE,
    CURRENT: Against.FAILED,
    OVERTURNED: Against.OVERTURNED,
}


@dataclass(frozen=True)
class Standing:
    """One owed judgement rule at the gate, and the answer it has."""

    rule: str
    severity: str
    standing: str
    #: The answering verdict's status: the current one's, or, for ``engine``,
    #: ``na``. ``None`` for a rule with no verdict that holds.
    status: str | None = None
    #: For ``engine``: the condition that holds and the engine's reason.
    reason: str = ""
    #: For ``stale``: every predicate the latest verdict now fails.
    problems: tuple[Problem, ...] = ()
    #: For ``engine``: the status of a pass or fail recorded on the rule,
    #: which the gate sets aside because the rule is not applicable.
    set_aside: str | None = None
    #: The reason of the live grant naming this rule that passes its failure
    #: in this evaluation (ADR-012 ruling 4, DN-9, A4.5); ``None`` when no
    #: grant passed anything here.
    override: str | None = None
    #: It holds the landing whatever the rule's severity: the user's overturn
    #: (ADR-040 D9). The gates read the flag, never the standing's kind.
    holds_any_severity: bool = False
    #: The standing's own fix line, which a gate gives in place of its
    #: default; empty where the default fits.
    fix: str = ""
    #: Why a grant not given over this standing passes it nothing: the user's
    #: overturn (DEC_ADR_040_B203). Empty where any live grant passes it.
    refuses_grant: str = ""
    #: What a blocked decision is shown from (ADR-044 I1): the changed files
    #: the rule falls on, those its verdict cites, and that verdict's note.
    files: tuple[str, ...] = ()
    cited: tuple[str, ...] = ()
    note: str = ""

    @property
    def failing(self) -> bool:
        """What the rule's answer alone would do to the gate: no verdict that
        holds, or a current fail at blocker severity. A grant does not change
        it; it is what a grant that passes the rule decided."""
        if self.standing in (MISSING, STALE, OVERTURNED):
            return True
        return self.standing == CURRENT and self.status == "fail" and self.severity == "blocker"

    @property
    def overridden(self) -> bool:
        """A grant passes this rule's failure here, named, never counted."""
        return self.override is not None

    @property
    def blocks(self) -> bool:
        """It fails the gate: failing, and passed by no grant."""
        return self.failing and not self.overridden

    @property
    def warns(self) -> bool:
        """A current fail at warn severity, passed by no grant: reported,
        never blocking (D5)."""
        return (
            self.standing == CURRENT and self.status == "fail"
            and self.severity != "blocker" and not self.overridden
        )

    def describe(self) -> str:
        told = self._answer()
        if self.override is not None:
            told += (
                f"; passed by override, granted with `{routes.ONCE} {self.rule}` "
                f"(reason: {self.override})"
            )
        return told

    def _answer(self) -> str:
        if self.standing == MISSING:
            return f"{self.rule}: no verdict"
        if self.standing == STALE:
            why = "; ".join(p.describe() for p in self.problems)
            return f"{self.rule}: the latest verdict no longer holds ({why})"
        if self.standing == OVERTURNED:
            return f"{self.rule}: overturned by the user ({self.reason})"
        if self.standing == ENGINE:
            told = f"{self.rule}: na, answered by the engine ({self.reason})"
            if self.set_aside is not None:
                told += f"; the {self.set_aside} recorded on it is set aside"
            return told
        if self.status == "fail":
            return f"{self.rule}: fail at {self.severity}"
        return f"{self.rule}: {self.status}"

    def stopped(self, *, fix: str, holds_at_warn: bool) -> Stopped:
        """This rule as what stopped a gate (ADR-044 I1). A standing pass
        names the files a failed verdict cites, and else every file the rule
        falls on, since a verdict is owed for as long as one is left."""
        cited = tuple(rel for rel in self.cited if rel in self.files)
        files = cited if self.standing == CURRENT and cited else self.files
        return Stopped(
            against=(_AGAINST[self.standing],), rule=self.rule,
            files=files, left=len(self.files) - len(files), note=self.note, fixes=(fix,),
            holds_at_warn=holds_at_warn,
        )

    def unpassed(self) -> str:
        """What the rule's answer alone says, without the grant's clause: the
        failure a grant passed, as the spend names it."""
        return self._answer()

    def record(self) -> dict[str, Any]:
        """The standing as plain data: what ``guidelines verdicts show --json``
        prints for an owed rule, and what the landing keeps (A4.6, DN-7)."""
        return {
            "rule": self.rule, "severity": self.severity, "standing": self.standing,
            "status": self.status, "reason": self.reason,
            "problems": [
                {"predicate": p.predicate, "message": p.message, "fix": p.fix}
                for p in self.problems
            ],
            "set_aside": self.set_aside, "blocks": self.blocks, "warns": self.warns,
            "override": self.override, "overridden": self.overridden,
        }


def not_owed(rule: Guideline, facts: Facts) -> str | None:
    """Why the change owes ``rule`` no verdict, or ``None`` when it owes one.

    The one reading of DN-2 and DN-3, which :func:`owed` asks too, so a rule
    ``guidelines verdicts show`` calls not owed is one the gate does not ask
    about. A rule is owed when it is a judgement guideline, its phases name
    review, landing or always (DN-2), and a changed file present in the tree
    meets it (DN-3, ``guidelines.meets``): under ``applies_to``, not
    path-excepted; a deleted file owes nothing. With no changed set nothing
    is owed, and the gate refuses first.
    """
    if rule.check.kind != "judgement":
        return f"it is a {rule.check.kind} guideline, which the engine answers"
    if not set(rule.phases) & OWED_PHASES:
        return (
            f"its phases ({', '.join(rule.phases)}) name neither review, landing "
            f"nor always"
        )
    if facts.touched is None:
        return "the changed set could not be established"
    if not any(meets(rule, rel) for rel in facts.touched):
        return (
            f"no changed file in the tree falls under its applies_to "
            f"({', '.join(rule.applies_to)}) outside its path exceptions"
        )
    return None


def owed(ruleset: Ruleset, facts: Facts) -> tuple[Guideline, ...]:
    """The judgement rules this change owes a verdict, in ruleset order:
    every rule :func:`not_owed` finds no reason for."""
    return tuple(rule for rule in ruleset.rules if not_owed(rule, facts) is None)


def resubmitted(record: Mapping[str, Any]) -> tuple[Submitted | None, tuple[Problem, ...]]:
    """A recorded verdict read back as the submission it was, to check again.

    The keys only the engine writes (``state``, ``surface``, ``agent``,
    ``token``, ``model``, a carried citation's ``was``) are dropped. The recorded ``ruleset`` and blobs stay, so the checks compare
    them with the tree in hand: that is what makes a drifted ruleset or an
    edited cited file stale.
    """
    given = {k: v for k, v in record.items() if k not in _RECORD_ONLY_KEYS}
    if isinstance(given.get("citations"), (list, tuple)):
        given["citations"] = [
            {k: v for k, v in c.items() if k != WAS_KEY} if isinstance(c, Mapping) else c
            for c in given["citations"]
        ]
    return parse_entry(given)


def _engine_answer(rule: Guideline, facts: Facts) -> NaAnswer | None:
    """The first mechanical N/A condition the engine finds true, or ``None``.

    False or unanswerable never sets a rule aside; nor does no answer read.
    A claim is never put to the engine.
    """
    if facts.na is None or facts.touched is None:
        return None
    for condition in rule.check.not_applicable_when:
        if condition.mechanical is None:
            continue
        answer = facts.na(rule, condition, facts.touched)
        if answer.holds is True:
            return answer
    return None


def standing_of(
    rule: Guideline,
    records: Sequence[Any],
    facts: Facts,
    grants: Mapping[str, str] | None = None,
    over: Container[str] = (),
) -> Standing:
    """How one owed rule stands: answered by the engine, or by its latest
    recorded verdict checked again, or not at all; and whether a grant
    passes it.

    The user's overturn answers it first, for as long as it stands
    (``facts.overturn``). Else the latest record does: it is the submitter's
    current word, and an earlier one it superseded is never brought back,
    even when the latest has gone stale.

    A live grant naming the rule (``grants`` maps a guideline id to its
    reason) passes every failure of it in this evaluation, a warn rule's
    included (DN-9): no verdict, a stale one, and a current fail at either
    severity. It passes nothing where nothing failed: a current pass or
    ``na``, and a rule the engine's N/A answers, since the engine's answer
    stands over any record and any grant (the A4.3 ruling). A standing that
    ``refuses_grant``, the user's overturn, is passed only where ``over``
    names the rule: its grant was given over that overturn
    (DEC_ADR_040_B203).
    """
    found = replace(
        _standing_of(rule, records, facts),
        files=tuple(rel for rel in facts.touched or () if meets(rule, rel)))
    reason = (grants or {}).get(rule.id)
    if reason is None or not (found.failing or found.warns):
        return found
    if found.refuses_grant and rule.id not in over:
        return found
    return replace(found, override=reason)


#: Why a grant not given over the user's overturn passes it nothing.
_NOT_OVER_THE_OVERTURN = (
    "the user overturned its verdict and this grant was not given over that "
    "overturn; the work is reworked and the rule judged again first"
)


def _standing_of(rule: Guideline, records: Sequence[Any], facts: Facts) -> Standing:
    overturn = facts.overturn(rule.id)
    if overturn is not None:
        # The user's word, not an agent's judgement: no re-check, and no
        # engine N/A sets it aside (ADR-040 D9, it only tightens).
        return Standing(rule=rule.id, severity=rule.severity, standing=OVERTURNED,
                        status="fail", reason=overturn.note, holds_any_severity=True,
                        fix=overturn.fix(rule.id), note=overturn.note,
                        refuses_grant=_NOT_OVER_THE_OVERTURN)
    mine = [r for r in records if isinstance(r, Mapping) and r.get("rule") == rule.id]
    latest = mine[-1] if mine else None
    answer = _engine_answer(rule, facts)
    if answer is not None:
        status = latest.get("status") if latest is not None else None
        return Standing(
            rule=rule.id, severity=rule.severity, standing=ENGINE, status="na",
            reason=f"{answer.condition} holds: {answer.reason}" if answer.reason
            else f"{answer.condition} holds",
            set_aside=status if status in ("pass", "fail") else None,
        )
    if latest is None:
        return Standing(rule=rule.id, severity=rule.severity, standing=MISSING)
    sub, shape = resubmitted(latest)
    if sub is None:
        return Standing(rule=rule.id, severity=rule.severity, standing=STALE, problems=shape)
    result = check(sub, rule, facts, submitting=False)
    problems = (*result.problems, *_ground_problems(sub, latest, facts))
    if problems:
        return Standing(
            rule=rule.id, severity=rule.severity, standing=STALE, problems=problems,
        )
    return Standing(
        rule=rule.id, severity=rule.severity, standing=CURRENT, status=sub.status,
        cited=tuple(dict.fromkeys(cited.path for cited in sub.citations)), note=sub.note or "",
    )


def _ground_problems(sub: Submitted, record: Mapping[str, Any], facts: Facts) -> list[Problem]:
    """Why a verdict that cites nothing no longer stands on its ground: the
    change is on another commit of the base branch than the one it was judged
    on, and no sync carried it over (ADR-046 D17). A verdict that cites is told
    by the files it cites. One recorded without the key is read as before."""
    point = record.get(POINT_KEY)
    if sub.citations or not isinstance(point, str):
        return []
    now = facts.point()
    if now is None or now == point:
        return []
    return [Problem(
        GROUND,
        f"it cites nothing, so it speaks of the whole change, which stood on {point[:12]} "
        f"of the base branch when it was judged and stands on {now[:12]} now",
        f"answer {sub.rule} again: invariant guidelines verdict {sub.rule}",
    )]


def standings(
    ruleset: Ruleset,
    records: Sequence[Any],
    facts: Facts,
    grants: Mapping[str, str] | None = None,
    over: Container[str] = (),
) -> tuple[Standing, ...]:
    """Every owed judgement rule's standing, in ruleset order (D5, "The gate"),
    each failure a live grant passes marked with its reason; ``over`` holds
    the rules whose grant the user gave over the overturn that stands."""
    return tuple(
        standing_of(rule, records, facts, grants, over) for rule in owed(ruleset, facts)
    )


@dataclass(frozen=True)
class Unused:
    """A live grant naming a judgement guideline that passes nothing here."""

    rule: str
    reason: str
    #: Why it passes nothing: the answer holds, nothing is owed, or the user
    #: overturned the verdict and the grant was not given over that.
    why: str

    def describe(self) -> str:
        return (
            f"override held for {self.rule} (reason: {self.reason}), unused here: "
            f"{self.why}, so nothing spends it; withdraw it with "
            f"{routes.withdraw_line(self.rule)}"
        )


def unused_grants(
    found: Sequence[Standing], grants: Mapping[str, str]
) -> tuple[Unused, ...]:
    """Each grant in ``grants`` that passes none of ``found``, in grant order.

    A grant is named whether used or not, so a held one is never silent: one
    on a rule whose latest verdict holds, one on a rule the engine answers,
    one on a rule this change does not owe a verdict, and one the standing
    refuses.
    """
    by_rule = {s.rule: s for s in found}
    unused: list[Unused] = []
    for rule_id, reason in grants.items():
        s = by_rule.get(rule_id)
        if s is not None and s.overridden:
            continue
        if s is None:
            why = "the change does not owe it a verdict"
        elif s.refuses_grant:
            why = s.refuses_grant
        elif s.standing == ENGINE:
            why = "the engine answers it"
        else:
            why = "its latest verdict holds"
        unused.append(Unused(rule=rule_id, reason=reason, why=why))
    return tuple(unused)


# -- a base branch that came in (ADR-046 D17) -----------------------------------------------------


@dataclass(frozen=True)
class Ground:
    """What a ``session sync`` did to the ground verdicts stand on (a value)."""

    #: The commits of the base branch the change stood on, before and after.
    origin: str
    onto: str
    #: The files of the session's own change that is the same as before, that
    #: is another now, and that is no longer part of it.
    same: frozenset[str] = frozenset()
    changed: frozenset[str] = frozenset()
    gone: frozenset[str] = frozenset()
    #: The digest of each cited file (``digest_of``), before and after.
    before: Mapping[str, str | None] = field(default_factory=dict)
    after: Mapping[str, str | None] = field(default_factory=dict)
    #: Where each cited file differs: the first line and the count before, then
    #: after, as ``core/git.line_moves`` answers.
    moves: Mapping[str, Sequence[tuple[int, int, int, int]]] = field(default_factory=dict)

    @property
    def whole(self) -> bool:
        """The session's own change is the same in every file."""
        return not self.changed and not self.gone


@dataclass(frozen=True)
class CarriedOver:
    """What a sync does to the recorded verdicts (a value)."""

    #: The records to append, each in place of one whose ground did not move.
    records: tuple[dict[str, Any], ...] = ()
    #: The rules whose latest verdict no longer stands.
    judge_again: tuple[str, ...] = ()

    @property
    def carried(self) -> tuple[str, ...]:
        return tuple(str(r.get("rule")) for r in self.records)


def _latest_words(rows: Sequence[Any]) -> list[Mapping[str, Any]]:
    """The latest record on each rule, but for the user's overturns, which
    stand until they are answered, and for what cannot be read."""
    latest = {
        row["rule"]: row for row in rows
        if isinstance(row, Mapping) and isinstance(row.get("rule"), str)
    }
    return [row for row in latest.values()
            if row.get(OVERTURNED_KEY) is None and resubmitted(row)[0] is not None]


def cited_files(rows: Sequence[Any]) -> tuple[str, ...]:
    """The files the latest verdicts cite: what a sync has to look at."""
    return tuple(sorted({
        str(c["path"]) for row in _latest_words(rows) for c in _sequence(row.get("citations"))}))


def moved_range(
    first: int, last: int, moves: Sequence[tuple[int, int, int, int]]
) -> tuple[int, int] | None:
    """Where the lines ``first`` to ``last`` went, or ``None`` when they do not
    read the same any more as one range: one of them was changed or taken out,
    or something was put between them."""
    shift = 0
    for old, taken, _new, put in moves:
        if not taken:
            if first <= old < last:
                return None
            above = old < first
        else:
            if old <= last and first <= old + taken - 1:
                return None
            above = old < first
        if above:
            shift += put - taken
    return first + shift, last + shift


def carried_over(rows: Sequence[Any], ground: Ground) -> CarriedOver:
    """Which of the latest verdicts still stand on the same ground, and where.

    One that cites stands when, in every file it cites, the session's change is
    the same and every cited range still reads the same; a file that is no
    longer in the session's change is dropped, and one with none left does not
    stand. One that cites nothing speaks of the whole change, so it stands when
    that is the same in every file. One nothing touched needs no new record.
    """
    records: list[dict[str, Any]] = []
    again: list[str] = []
    for row in _latest_words(rows):
        stands, moved = (_cited_ground if row.get("citations") else _whole_ground)(row, ground)
        if not stands:
            again.append(str(row["rule"]))
        elif moved is not None:
            records.append({
                **row, "citations": moved, POINT_KEY: ground.onto,
                CARRIED_KEY: {"from": ground.origin, "onto": ground.onto},
            })
    return CarriedOver(records=tuple(records), judge_again=tuple(again))


#: Whether a verdict still stands, and its citations where the sync moved it;
#: ``None`` for one the sync did not touch.
_Moved = tuple[bool, "list[dict[str, Any]] | None"]


def _whole_ground(row: Mapping[str, Any], ground: Ground) -> _Moved:
    point = row.get(POINT_KEY)
    if point is None:
        return True, None
    return point == ground.origin and ground.whole, []


def _cited_ground(row: Mapping[str, Any], ground: Ground) -> _Moved:
    kept: list[dict[str, Any]] = []
    moved = False
    for citation in row["citations"]:
        path, (first, last), blob = citation["path"], citation["lines"], citation.get("blob")
        now = ground.after.get(path)
        if ground.before.get(path) != blob or path in ground.changed:
            return False, None
        if path in ground.gone:
            moved = True
        elif now == blob:
            kept.append(dict(citation))
        else:
            place = moved_range(first, last, ground.moves.get(path, ()))
            if now is None or place is None:
                return False, None
            moved = True
            kept.append({"path": path, "lines": list(place), "blob": now,
                         WAS_KEY: {"lines": [first, last], "blob": blob}})
    return bool(kept), kept if moved else None


# -- recorded verdicts the change no longer owes (A4.4) ----------------------------------------


@dataclass(frozen=True)
class Unowed:
    """Verdicts recorded on a rule the change does not owe one, and why not.

    The gate never reads them; ``guidelines verdicts show`` lists them so a
    verdict that stopped counting does not vanish without a word.
    """

    rule: str
    #: The latest record's status as recorded; ``None`` when it is not text.
    status: str | None
    #: How many records name the rule.
    recorded: int
    reason: str

    def describe(self) -> str:
        said = self.status if self.status is not None else "an unreadable record"
        return f"{self.rule}: {said}, {self.recorded} recorded; not owed: {self.reason}"


def unowed(ruleset: Ruleset, records: Sequence[Any], facts: Facts) -> tuple[Unowed, ...]:
    """Each rule with a recorded verdict that the change does not owe one, in
    the order each was first recorded. A record naming no rule names nothing.
    Why it is not owed is :func:`not_owed`'s answer, or the rule is gone from
    the ruleset."""
    owing = {rule.id for rule in owed(ruleset, facts)}
    by_rule: dict[str, list[Mapping[str, Any]]] = {}
    for record in records:
        if isinstance(record, Mapping) and isinstance(record.get("rule"), str):
            by_rule.setdefault(record["rule"], []).append(record)
    found: list[Unowed] = []
    for rule_id, mine in by_rule.items():
        if rule_id in owing:
            continue
        rule = ruleset.by_id(rule_id)
        reason = (
            f"no guideline {rule_id!r} in the ruleset" if rule is None
            else not_owed(rule, facts) or ""
        )
        status = mine[-1].get("status")
        found.append(Unowed(
            rule=rule_id, status=status if isinstance(status, str) else None,
            recorded=len(mine), reason=reason,
        ))
    return tuple(found)


# -- the user's overturn (ADR-040 D9, increment 4) ------------------------------------------------

#: The note's bound, the ruling's own (ruling 6), not ``note_max_chars``.
OVERTURN_NOTE_MAX = 280
#: The statuses an overturn turns into the user's fail: it only tightens.
OVERTURNABLE = ("pass", "na")


def overturnable(
    records: Sequence[Any], rule: str, standing: Overturn | None = None
) -> tuple[Mapping[str, Any] | None, str | None]:
    """The latest record on ``rule`` in ``records``, the one the change stood
    on, or ``None`` and why it may not be overturned: none recorded, a fail
    already, or the user's overturn already. ``standing`` is the overturn that
    stands on the rule: one that recorded no change is made again, from its
    own record, since nothing else can clear it (DEC_ADR_040_B203)."""
    if standing is not None:
        if not standing.comparable:
            return standing.record, None
        return None, f"the user overturned {rule} already; the session reworks it"
    mine = [r for r in records if isinstance(r, Mapping) and r.get("rule") == rule]
    if not mine:
        return None, f"no verdict on {rule} is recorded in this session"
    latest = mine[-1]
    if latest.get(OVERTURNED_KEY) is not None:
        return None, f"the user overturned {rule} already; the session reworks it"
    if latest.get("status") not in OVERTURNABLE:
        return None, (f"the latest verdict on {rule} is a {latest.get('status')} already; "
                      f"an overturn only tightens")
    return latest, None


@dataclass(frozen=True)
class Overturn:
    """The user's overturn standing on a rule (a value)."""

    #: The user's fail as recorded.
    record: Mapping[str, Any]
    #: What a grant given over it records as its ``over``.
    name: str
    #: Every change the user overturned on the rule in this session.
    changes: frozenset[str]

    @property
    def note(self) -> str:
        return str(self.record.get("note") or "")

    @property
    def comparable(self) -> bool:
        """It recorded the change it was made over, so another can differ."""
        return self.record.get(CHANGE_KEY) is not None

    def answered_by(self, change: Any) -> bool:
        """Is a pass or na over ``change`` an answer to it (ADR-040 ruling
        13)? Never over a change that is unknown, or that was overturned."""
        return self.comparable and change is not None and change not in self.changes

    def fix(self, rule: str) -> str:
        """What to do next: the rework its note names, routed by the rule's fix
        kind, then a verdict over the changed change."""
        rework = (f"rework what the user's overturn names ({self.note}), routed by {rule}'s "
                  f"fix kind, then judge ")
        if not self.comparable:
            return (f"ask the user to overturn it again, which records the change: invariant "
                    f"guidelines verdicts overturn <session> {rule} --note '<why>'; then {rework}"
                    f"it again")
        return (f"{rework}the changed work again: invariant guidelines verdict {rule} "
                f"--status pass --note '<why>' --cite <path> <first> <last> (refused while the change is still what was overturned; a fail "
                f"does not clear the overturn)")


def overturn_in_force(
    placed: Iterable[tuple[str, Any]], rule: str, change: Callable[[], str | None]
) -> Overturn | None:
    """The user's overturn that stands on ``rule``, or ``None`` (ADR-040 ruling
    13, DEC_ADR_040_B203).

    ``placed`` is the session's verdict records in the order recorded, each
    with the name of its place, which no other shares, so no clock is
    compared. ``change()`` is the digest of the change now. An overturn is
    answered by a later ``pass`` or ``na`` whose record says it was judged
    over a change none of the rule's overturns was made on: neither the one
    the overturned verdict was judged over, nor the one that stood when the
    user overturned it. It stands again once the change is put back to one
    of those, or cannot be read.
    """
    last: Overturn | None = None
    answered = False
    previous: Mapping[str, Any] = {}
    for name, record in placed:
        if not isinstance(record, Mapping) or record.get("rule") != rule:
            continue
        if record.get(OVERTURNED_KEY) is not None:
            known = {c for c in (previous.get(CHANGE_KEY), record.get(CHANGE_KEY)) if c}
            last = Overturn(record=record, name=name,
                            changes=known | (last.changes if last else frozenset()))
            answered = False
        elif last is not None and record.get("status") in ANSWERS_AN_OVERTURN:
            answered = answered or last.answered_by(record.get(CHANGE_KEY))
        previous = record
    if last is None or (answered and last.answered_by(change())):
        return None
    return last


def overturn_record(
    latest: Mapping[str, Any], note: str, state: str, change: str | None = None
) -> dict[str, Any]:
    """The user's fail on ``latest``'s rule, recorded in ``state``: its
    citations with their blobs, its tests and ruleset, the user's note,
    ``overturned``, the status it overturned, and ``change``, the digest of
    the change as it stands, left out where git cannot say."""
    return {
        "rule": latest.get("rule"),
        "status": "fail",
        "citations": [dict(c) for c in _sequence(latest.get("citations")) if isinstance(c, Mapping)],
        "tests": list(_sequence(latest.get("tests"))),
        "na_condition": None,
        "note": note,
        "ruleset": latest.get("ruleset"),
        "state": state,
        "surface": SURFACE_CLI,
        OVERTURNED_KEY: overturned_status(latest),
        **({} if change is None else {CHANGE_KEY: change}),
    }


def overturned_status(latest: Mapping[str, Any]) -> Any:
    """The status an overturn of ``latest`` overturns: its own, or, for the
    user's fail made again, the one that fail overturned."""
    return latest.get(OVERTURNED_KEY) or latest.get("status")


def overturn_note(
    note: Any, scan: Callable[[str], Iterable[str]]
) -> tuple[str | None, str | None]:
    """The note with its ends trimmed, or ``None`` and why it is refused: one
    line of 1 to :data:`OVERTURN_NOTE_MAX` characters, with no privacy
    finding (``scan`` describes each)."""
    text = note.strip() if isinstance(note, str) else ""
    if not text:
        return None, "the note is empty; write why, so the session can act on it"
    if "\n" in text or "\r" in text:
        return None, "the note is more than one line; write it on one"
    if len(text) > OVERTURN_NOTE_MAX:
        return None, f"the note is {len(text)} characters; at most {OVERTURN_NOTE_MAX}"
    found = list(scan(text))
    if found:
        return None, f"the note carries {found[0]}; write it without"
    return text, None


def evidence_lines(verdict: Mapping[str, Any]) -> list[str]:
    """A verdict's evidence as lines: each citation as ``path first-last``,
    each test, and the N/A condition."""
    lines = []
    for citation in _sequence(verdict.get("citations")):
        if isinstance(citation, Mapping):
            span = list(_sequence(citation.get("lines"))) or ["", ""]
            lines.append(f"{citation.get('path')} {span[0]}-{span[-1]}")
    lines += [f"test {t}" for t in _sequence(verdict.get("tests"))]
    if verdict.get("na_condition"):
        lines.append(f"n/a {verdict['na_condition']}")
    return lines


def followup_title(rule: str, commit: str | None, session: str) -> str:
    """The follow-up item's title: the rule, on the landed commit's first 12
    characters, else on the session for a landing that recorded none."""
    where = commit[:12] if commit else f"session {session}"
    return f"Overturned verdict: {rule} on {where}"


def followup_body(rule: str, note: str, verdict: Mapping[str, Any], session: str,
                  name: str) -> str:
    """The follow-up item's body: the note, the overturned verdict's status
    and evidence, and the session it landed in. Who judged it is not read
    here (no check reads the acting agent, D1 item 2); the feed shows it."""
    cited = evidence_lines(verdict) or ["nothing cited"]
    return "\n".join([
        (f"The user overturned the {verdict.get('status')} recorded on {rule} in session "
         f"{name} ({session}) after its landing."),
        "",
        f"The user's note: {note}",
        "",
        "The overturned verdict's evidence:",
        "",
        *(f"- {line}" for line in cited),
    ])


def followup_brief(rule: str, title: str, item: str, note: str) -> str:
    """The queue entry's brief, one line: what was overturned, the note, and
    the route by the rule's fix kind (ADR-040 D7)."""
    return (f"{title}: the user overturned this verdict after the landing. The user's note: "
            f"{note} Read invariant item show {item}, then fix the landed change so {rule} "
            f"holds, routed by the rule's fix kind (invariant guidelines show names it): "
            f"design to feature-architect, docs first; local to the lander; then the judge "
            f"judges the rule again and the lander lands it.")


def _sequence(value: Any) -> Sequence[Any]:
    return value if isinstance(value, (list, tuple)) else ()
