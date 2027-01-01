"""``invariant session next``: a finished session hands over to its successor.

ADR-038 increment 1 (D1 to D6). A session that has landed takes the queue's
first runnable entry, or, with deliverables still open, its own continuation,
launches it, waits until the new window's invariant session is bound, and only
then ends its own window, asking first when the person typed in it. A launch
that raises, or a successor not bound in ``oracle.chain.bind_wait``, has its
window ended and is launched once more; a second failure marks the entry
failed, notifies the user and keeps this window. A successor window that is
busy when the wait runs out is never ended (ADR-042 D9): it is told to bind,
waited for once more, and, still unbound, left running with its entry failed
as needing attention. Nothing runnable, or a limit
that withholds it, keeps the window open and says why. Nothing is ever queued
as a triage or a retry, and nothing pauses the chain.

ADR-038 ruling 14 (BUG_195, D11 to D14): the choice may answer ``held``, an
entry above the would-be start held by a loop of waits; it is withheld as any
other, the line typed and the notice naming the loop and the wait to drop.
A successor started out of rank carries the choice's ``note``, which ends its
first prompt (``oracle/chain.render_prompt``).

ADR-038 D15 (BUG_196): the choice is made over the queue as the finished
session's own entry, settled, leaves it (``ChainStep.settled_inputs``), so an
entry waiting only on that one is runnable; the claim then settles it for real.

ADR-046 increment 8 (D7): while the project's tasks run side by side the choice is
``oracle/batchstep``'s. With nothing to start here while others run, the session settles its own
entry and ends its window; the last one of the batch finds it over and hands over as ever.

:class:`HandOver` is the Command (``patterns.rst#gof.command``): one object
per hand-over, run in place (``session next --wait``) or in a detached process
of its own (:func:`main`, started by the teardown or ``session next``), whose
:meth:`HandOver.run` takes its steps in a fixed order, a Template Method
(``patterns.rst#gof.template-method``) over :class:`HandOverHands`. The order
travels as a value, :class:`HandOverOrder` (``patterns.rst#domain.value-object``),
spelled as argv for the detached run and checked again when read back.

:class:`CliHandOverHands` is the Adapter (``patterns.rst#gof.adapter``) the
composition root builds (``cli/main._hand_over_hands``) over what the hand-over
joins: ``domains/queue``, the pure choice ``oracle/chain.successor``, the chain
ledger (``ChainStep.session_start`` and its siblings), ``oracle
start-session``'s launch, the host's per-process records, the window's end
(``cli/host_close``), the typer under the tab's typist lock and the notifier.
Each of those is injected; this module constructs none of them.
"""

from __future__ import annotations

import re
import sys
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Protocol

from ..core.errors import InvariantError, UsageError

#: How the hand-over ended, as the landing record keeps it (``domains/session``
#: ``LANDING_OUTCOMES``): ended, the person's window asked, nothing handed over,
#: the successor never bound, nothing could be read, the end failed.
ENDED = "ended"
ASKED = "asked"
WITHHELD = "withheld"
UNBOUND = "unbound"
UNREAD = "unread"
FAILED = "failed"
#: The window-end answer that means the person typed after the landing.
USERS = "users"

#: The verdict of a finished session that has nothing to start while others of its batch run
#: (``oracle/chain.LEAVES``, ADR-046 D7).
LEAVES = "leaves"

#: What the hand-over does for the session, by its state (D1, D5).
CONTINUE = "continue"
QUEUE = "queue"

#: How often the successor's binding is looked for, in seconds (D2).
POLL_SECONDS = 5

#: The short reasons a failed entry carries: a committed record, so never a
#: path or a launcher's message (those are the ``detail``).
LAUNCH_REASON = "the hand-over's launch failed twice"
UNBOUND_REASON = "no invariant session was bound to the hand-over's window, twice"
#: A busy successor window never bound, told and left running (ADR-042 D9).
ATTENTION_REASON = "unbound, needs attention: the hand-over's window was busy and was left running"

#: The waits that typed text would answer, so a nudge is not typed into them.
PROMPT_WAITS = ("permission", "question")

#: The words every line typed into the finished window opens with.
SAYS = "invariant session next:"

_USAGE = ("usage: python -m invariant.cli.session_next <root> <session> <pid|-> <host|-> "
          "<prompts|-> <end 0|1> <final 0|1>")
_SESSION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_NONE = "-"


@dataclass(frozen=True)
class HandOverOrder:
    """What a hand-over is asked to do (D1): a value, carried as argv.

    ``root`` is the project's main checkout; ``session_id`` the finished
    session; ``pid`` its window's process (``None`` when there is no window
    to end); ``host`` that window's host session id; ``prompts`` the
    person's prompt count stamped at the landing (``None`` when it could not
    be read); ``end`` whether the window ends once the successor is bound
    (``oracle.chain.end_window``, ``--keep-open``); ``final`` whether this
    is a final landing, whose record takes the outcome.
    """

    root: str
    session_id: str
    pid: int | None
    host: str | None
    prompts: int | None
    end: bool
    final: bool

    def argv(self) -> list[str]:
        return [self.root, self.session_id, _NONE if self.pid is None else str(int(self.pid)),
                self.host or _NONE, _NONE if self.prompts is None else str(int(self.prompts)),
                "1" if self.end else "0", "1" if self.final else "0"]

    @classmethod
    def from_argv(cls, args: list[str]) -> HandOverOrder:
        """The order ``args`` spells; ``ValueError`` when malformed."""
        if len(args) != 7:
            raise ValueError("a hand-over order is seven arguments")
        root, session, pid, host, prompts, end, final = args
        if not root:
            raise ValueError("no project root")
        if not _SESSION_ID.match(session):
            raise ValueError(f"{session!r} is not a session id")
        if pid != _NONE and (not pid.isdigit() or int(pid) <= 0):
            raise ValueError(f"{pid!r} is not a process id")
        if prompts != _NONE and not prompts.isdigit():
            raise ValueError(f"{prompts!r} is not a prompt count")
        for name, flag in (("end", end), ("final", final)):
            if flag not in ("0", "1"):
                raise ValueError(f"{name} is 0 or 1, not {flag!r}")
        return cls(root=root, session_id=session,
                   pid=None if pid == _NONE else int(pid),
                   host=None if host == _NONE else host,
                   prompts=None if prompts == _NONE else int(prompts),
                   end=end == "1", final=final == "1")

    def to_dict(self) -> dict[str, Any]:
        return {"root": self.root, "session_id": self.session_id, "pid": self.pid,
                "host": self.host, "prompts": self.prompts, "end": self.end,
                "final": self.final}


def kind_of(session, machine) -> str:
    """What the hand-over does for ``session`` (D1, D5).

    Live with deliverables open: its own continuation. Ended (torn down, or
    any terminal state): the queue. Live with nothing open is refused: it has
    not landed, and its teardown is what hands over.
    """
    if session.state not in machine.terminal and session.plan_open:
        return CONTINUE
    if session.state in machine.terminal:
        return QUEUE
    raise UsageError(
        f"session {session.id} is {session.state} with no deliverable open: land it first "
        f"(merge, then teardown, which hands over to the next session), or add what is "
        f"still owed with invariant session plan add to continue it in a fresh window"
    )


class HandOverHands(Protocol):
    """Every step the hand-over takes outside itself (D1). The one client is
    :class:`HandOver`, which uses each; the real one is
    :class:`CliHandOverHands`, and the suite passes recorders."""

    def choose(self, order: HandOverOrder) -> Any:
        """The verdict (``oracle/chain.Verdict``): ``start`` with the candidate,
        or why nothing is handed over."""
        ...

    def claim(self, order: HandOverOrder, candidate: Any) -> dict[str, Any]:
        """The project's start, claimed in the ledger and its entry started:
        ``{"id", "entry", "reserved"}``; :class:`InvariantError` when another
        start holds the project."""
        ...

    def leaves(self, order: HandOverOrder) -> bool:
        """In a batch: settle this session's own start and say whether others of it run
        (ADR-046 D7). For the last one the batch is over, and the choice is asked again."""
        ...

    def launch(self, candidate: Any) -> dict[str, Any]:
        """Open the successor's window: ``{"name", "pid"}``; raises
        :class:`InvariantError` when none opened."""
        ...

    def launched(self, claim: dict[str, Any], opened: dict | None, error: str | None) -> None:
        ...

    def bound(self, order: HandOverOrder, candidate: Any, opened: dict[str, Any]) -> str | None:
        """The invariant session bound to the successor's window, else ``None``."""
        ...

    def alive(self, pid: int) -> bool: ...

    def busy(self, opened: dict[str, Any]) -> str | None:
        """Why the successor's window is busy, or ``None`` when it sat idle
        (ADR-042 D9): a busy window is never ended."""
        ...

    def nudge(self, order: HandOverOrder, candidate: Any, opened: dict[str, Any]) -> None:
        """Tell an unbound busy successor's window to bind (ADR-042 D9)."""
        ...

    def close(self, opened: dict[str, Any]) -> None:
        """End an unbound successor's window."""
        ...

    def settle(self, order: HandOverOrder, claim: dict[str, Any], candidate: Any,
               session: str, opened: dict[str, Any]) -> None:
        """Record the bind: the entry and the ledger."""
        ...

    def fail(self, order: HandOverOrder, claim: dict[str, Any], candidate: Any,
             reason: str, detail: str | None) -> None:
        """A second failure: the entry failed, the user told."""
        ...

    def end_window(self, order: HandOverOrder) -> tuple[str, list[str]]:
        """End the finished window: ``(outcome, lines)``, ``users`` when the
        person typed since the landing."""
        ...

    def ask(self, order: HandOverOrder, candidate: Any, opened: dict[str, Any]) -> None:
        """Ask the person's window to close, naming the running successor."""
        ...

    def tell(self, order: HandOverOrder, line: str) -> None:
        """One notice, and the line typed into the finished window."""
        ...

    def record(self, order: HandOverOrder, outcome: str) -> None:
        """The outcome on a final landing's record."""
        ...


@dataclass
class Result:
    """What one hand-over did: its outcome (``None`` when it launched and kept
    its window), the verdict, the successor's window and session, the lines."""

    outcome: str | None
    lines: list[str] = field(default_factory=list)
    verdict: Any = None
    candidate: Any = None
    successor: dict[str, Any] | None = None
    session: str | None = None

    def to_dict(self) -> dict[str, Any]:
        candidate = self.candidate
        return {
            "outcome": self.outcome,
            "verdict": getattr(self.verdict, "verdict", None),
            "candidate": ({"ref": candidate.ref, "entry": candidate.entry,
                           "resumes": getattr(candidate, "resumes", None)}
                          if candidate is not None else None),
            "successor": self.successor,
            "session": self.session,
            "lines": list(self.lines),
        }


class HandOver:
    """One hand-over, the Command: :meth:`run` takes its steps in order (D1)."""

    def __init__(self, order: HandOverOrder, hands: HandOverHands, bind_wait: int,
                 poll: float = POLL_SECONDS, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep, failover: int = 0) -> None:
        self.order = order
        self.hands = hands
        self.bind_wait = bind_wait
        self.poll = poll
        self.clock = clock
        self.sleep = sleep
        #: The further runnable entries tried after one fails (ADR-042 D10).
        self.failover = max(0, int(failover))

    def run(self) -> Result:
        failed: Result | None = None
        for _entry in range(1 + self.failover):
            verdict = self.hands.choose(self.order)
            if getattr(verdict, "verdict", None) == LEAVES:
                if self.hands.leaves(self.order):
                    return self._leave(verdict)
                verdict = self.hands.choose(self.order)
            if getattr(verdict, "verdict", None) != "start" or verdict.candidate is None:
                why = (verdict.reasons or ["nothing is runnable"])[-1]
                return (self._idle(failed, f"nothing else is runnable: {why}") if failed
                        else self._kept(f"nothing was started: {why}", verdict))
            candidate = verdict.candidate
            try:
                claim = self.hands.claim(self.order, candidate)
            except InvariantError as exc:
                if getattr(verdict, "beside", False) and self.hands.leaves(self.order):
                    return self._leave(replace(verdict, reasons=[str(exc)]))
                return (self._idle(failed, f"nothing else was started: {exc}") if failed
                        else self._kept(f"nothing was started: {exc}", verdict, candidate))
            candidate = replace(candidate, entry=claim.get("entry") or candidate.entry)
            opened, session, reason, detail = self._launch_and_bind(candidate, claim)
            if session is not None:
                result = self._bound(verdict, candidate, claim, opened, session)
                result.lines[:0] = failed.lines if failed else []
                return result
            failed = self._failed(verdict, candidate, claim, opened, reason, detail)
            if getattr(verdict, "beside", False):
                return self._left_to_the_oracle(failed)
            if reason == ATTENTION_REASON or getattr(candidate, "resumes", None):
                # A busy window left running, or this session's own
                # continuation: nothing else starts in its place (ADR-042 D10).
                self._record(UNBOUND)
                return failed
        return self._idle(failed, "no further entry is tried after a failure")

    def _failed(self, verdict, candidate, claim, opened, reason: str,
                detail: str | None) -> Result:
        """An entry that never bound: marked failed, said in this window (ruling 4)."""
        self.hands.fail(self.order, claim, candidate, reason, detail)
        line = _unbound_line(candidate, opened, reason, detail)
        self.hands.tell(self.order, f"{SAYS} {line}")
        return Result(UNBOUND, [line], verdict, candidate)

    def _idle(self, failed: Result, why: str) -> Result:
        """Failed over as far as allowed: the chain follows nothing now, so
        say how to start it, keep this window (ADR-042 D10)."""
        line = (f"the chain follows nothing now ({why}): start it from the oracle page's "
                f"Chain screen, or run invariant oracle chain start {self.order.root}. "
                f"This window stays open")
        self.hands.tell(self.order, f"{SAYS} {line}")
        self._record(UNBOUND)
        failed.lines.append(line)
        return failed

    def _leave(self, verdict) -> Result:
        """Others of the batch run and there is nothing to start here (ADR-046 D7): this window
        ends, but for one the person typed in."""
        why = (verdict.reasons or ["nothing is left for it"])[-1]
        lines = [f"nothing was started here: {why}. Other tasks of the batch are not finished yet"]
        result = Result(None, lines, verdict)
        if not self.order.end or self.order.pid is None:
            lines.append("this window stays open")
            return result
        outcome, said = self.hands.end_window(self.order)
        lines += said
        if outcome == USERS:
            outcome = ASKED
            self.hands.tell(self.order, f"{SAYS} {lines[0]}. You typed in this window after its "
                                        f"landing, so it stays open; it holds nothing")
            lines.append("the person typed in this window after its landing: it stays open")
        self._record(outcome)
        result.outcome = outcome
        return result

    def _left_to_the_oracle(self, failed: Result) -> Result:
        """In a batch a finished session tries one entry, and the oracle fills the place."""
        line = ("what comes next in this batch is the oracle's to start. This window stays open")
        self.hands.tell(self.order, f"{SAYS} {line}")
        self._record(UNBOUND)
        failed.lines.append(line)
        return failed

    def _bound(self, verdict, candidate, claim, opened, session) -> Result:
        """The successor is bound: settle it, then end this window or ask (D6)."""
        self.hands.settle(self.order, claim, candidate, session, opened)
        runs = (f"{opened.get('name')} (pid {opened.get('pid')}) runs {candidate.entry} "
                f"{candidate.ref}, bound to session {session}")
        lines = [runs]
        result = Result(None, lines, verdict, candidate, opened, session)
        if not self.order.end or self.order.pid is None:
            lines.append("this window stays open")
            return result
        outcome, said = self.hands.end_window(self.order)
        lines += said
        if outcome == USERS:
            self.hands.ask(self.order, candidate, opened)
            outcome = ASKED
            lines.append("the person typed in this window after its landing: it was asked "
                         "to close instead")
        self._record(outcome)
        result.outcome = outcome
        return result

    def _launch_and_bind(self, candidate, claim):
        """Launch, wait for the bind; once more on a failure. ``(opened,
        session, reason, detail)``: ``session`` ``None`` after two failures."""
        reason, detail, opened = LAUNCH_REASON, None, None
        for _attempt in (1, 2):
            try:
                opened = self.hands.launch(candidate)
            except InvariantError as exc:
                reason, detail = LAUNCH_REASON, str(exc) or type(exc).__name__
                self.hands.launched(claim, None, detail)
                continue
            self.hands.launched(claim, opened, None)
            session = self._await_bind(candidate, opened)
            if session is not None:
                return opened, session, None, None
            busy = self.hands.busy(opened)
            if busy is not None:
                return self._tell_and_wait(candidate, opened, busy)
            reason, detail = UNBOUND_REASON, None
            self.hands.close(opened)
        return opened, None, reason, detail

    def _tell_and_wait(self, candidate, opened, busy: str):
        """A busy window not bound in the wait (ADR-042 D9): told to bind and
        waited for once more; still unbound, it is left running."""
        self.hands.nudge(self.order, candidate, opened)
        session = self._await_bind(candidate, opened)
        if session is not None:
            return opened, session, None, None
        return opened, None, ATTENTION_REASON, busy

    def _await_bind(self, candidate, opened) -> str | None:
        """Poll until the successor's session is bound, its process is gone,
        or ``bind_wait`` has passed (D2)."""
        deadline = self.clock() + self.bind_wait
        while True:
            session = self.hands.bound(self.order, candidate, opened)
            if session is not None:
                return session
            pid = opened.get("pid")
            if isinstance(pid, int) and not self.hands.alive(pid):
                return None
            if self.clock() >= deadline:
                return None
            self.sleep(self.poll)

    def _kept(self, line: str, verdict, candidate=None) -> Result:
        """Nothing was handed over: say why, keep the window (rulings 7, 9)."""
        self.hands.tell(self.order, f"{SAYS} {line}. This window stays open.")
        self._record(WITHHELD)
        return Result(WITHHELD, [line, "this window stays open"], verdict, candidate)

    def _record(self, outcome: str) -> None:
        if self.order.final:
            self.hands.record(self.order, outcome)


def _unbound_line(candidate, opened, reason: str, detail: str | None) -> str:
    """What the finished window is told when no successor bound (ruling 4; ADR-042 D9)."""
    if reason == ATTENTION_REASON:
        name = (opened or {}).get("name")
        return (f"{candidate.entry} {candidate.ref} runs in {name}, but no invariant session "
                f"is bound to it ({detail}); it was left running, and its "
                f"entry is marked failed: unbound, needs attention. This window stays open")
    return (f"{candidate.entry} {candidate.ref} did not start: {reason}"
            + (f" ({detail})" if detail else "") + ". It is marked failed; this "
            "window stays open")


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


#: What makes a window busy, read off its attention record (ADR-042 D9), in
#: order: the first sign that holds names it. A further sign is an entry here.
_BUSY_SIGNS: tuple[tuple[Callable[[Mapping[str, Any]], bool], Callable[[Mapping], str]], ...] = (
    (lambda r: isinstance(r.get("waiting"), Mapping) and bool(r["waiting"].get("kind")),
     lambda r: f"it is waiting on the person ({r['waiting']['kind']})"),
    (lambda r: r.get("turn") == "running", lambda r: "a turn is running"),
    (lambda r: bool(r.get("background")),
     lambda r: "background work it started is running"),
    (lambda r: _is_count(r.get("prompts")) or bool(r.get("turn")),
     lambda r: "it has prompted and run"),
)


def busy_window(record: Mapping[str, Any] | None) -> str | None:
    """Why a window is busy, judged from its host's attention record, or
    ``None`` when nothing on it says it ever did anything (ADR-042 D9)."""
    if not isinstance(record, Mapping):
        return None
    for holds, says in _BUSY_SIGNS:
        if holds(record):
            return says(record)
    return None


# -- the real hands ---------------------------------------------------------------


@dataclass
class HandOverParts:
    """What :class:`CliHandOverHands` joins, each injected by the composition root.

    ``session`` reads the finished session's record afresh; ``sessions`` a
    fresh ``SessionDomain`` of the project (for the bind); ``queue`` the
    project's ``QueueDomain``; ``step`` the chain step (its ledger);
    ``limits`` the pause, the usage hold, the free space's hold (``space``, which a session's own
    continuation passes over, ADR-051 D8) and the caps as
    ``{"paused", "usage", "space", "started_today", "machine_live", "machine_cap"}``;
    ``inputs`` the project's inputs as the finished session's own entry,
    settled, leaves them (``ChainStep.settled_inputs``); ``start`` opens a
    window, ``(key, label, prompt, entry) -> {"name", "pid"}``, on the
    entry's model (ADR-037 D26); ``host_of`` the host
    session id a process runs, from the host's per-process records; ``alive``
    whether a pid exists; ``end_process`` ends a successor's window by pid;
    ``end_window`` the finished window's end (``cli/host_close``);
    ``facts`` a pid's ``(start, tty)``; ``type`` types a line into a tab
    under its typist lock; ``notify`` posts one notice; ``record`` writes the
    landing outcome; ``activity`` a host session's attention record as a
    document, ``None`` when there is none (ADR-042 D9); ``failover`` the
    further runnable entries the hand-over tries after one fails (D10);
    ``beside`` what it starts, or that it leaves, while tasks run side by side.
    """

    key: str
    name: str
    root: str
    session: Callable[[], Any]
    machine: Any
    sessions: Callable[[], Any]
    queue: Callable[[], Any]
    step: Any
    limits: Callable[[], dict[str, Any]]
    inputs: Callable[[], Any]
    start: Callable[[str, str, str, str | None], dict[str, Any]]
    host_of: Callable[[int], str | None]
    alive: Callable[[int], bool]
    end_process: Callable[[int], list[str]]
    end_window: Callable[[HandOverOrder], tuple[str, list[str]]]
    facts: Callable[[int], tuple[str | None, str | None]]
    type: Callable[[str, str], tuple[str, str]]
    notify: Callable[[str], None]
    record: Callable[[str], None]
    continue_prompt: str = ""
    activity: Callable[[str], dict | None] = lambda host_id: None
    #: The further runnable entries tried after one fails (ADR-042 D10).
    failover: int = 0
    #: The project's batch (``oracle/batchstep.BatchStep``, ADR-046 D7); ``None`` in
    #: parts built without it, which hand over one at a time.
    beside: Any = None
    clock: Callable[[], float] = time.time
    said: list[str] = field(default_factory=list)


class CliHandOverHands:
    """The Adapter over the project's records, the ledger and the host (D1)."""

    def __init__(self, parts: HandOverParts) -> None:
        self.parts = parts
        self.settings = None

    def choose(self, order: HandOverOrder):
        from ..oracle import chain

        parts = self.parts
        session = parts.session()
        kind = kind_of(session, parts.machine)
        inputs = parts.inputs()
        self.settings = inputs.settings
        limits = parts.limits()
        held = limits.get("usage")
        if kind == QUEUE and limits.get("space"):
            held = limits["space"]
        continuation = None
        if kind == QUEUE and parts.beside is not None:
            beside = parts.beside.next_for(parts.key, parts.name, parts.root, session.id,
                                                parts.clock(), held)
            if beside is not None:
                return beside
        if kind == CONTINUE:
            continuation = chain.Candidate(
                "queue", session.name, brief=parts.continue_prompt.format(session=session.name),
                resumes=session.id)
        now = datetime.fromtimestamp(parts.clock(), timezone.utc).astimezone()
        return chain.successor(
            queue=inputs.queue, ready=inputs.ready, settings=inputs.settings, now=now,
            paused=limits.get("paused"), started_today=limits.get("started_today") or 0,
            machine_live=limits.get("machine_live") or 0,
            machine_cap=limits.get("machine_cap"), usage_hold=held,
            unreproduced=getattr(inputs, "unreproduced", None),
            items=getattr(inputs, "items", None), continuation=continuation)

    def claim(self, order: HandOverOrder, candidate) -> dict[str, Any]:
        parts = self.parts
        if candidate.resumes:
            queue = parts.queue()
            entry = queue.add_continuation(candidate.resumes, candidate.ref,
                                           candidate.brief or "")
            candidate = replace(candidate, entry=entry.id)
            # A model declined on the oracle page (ADR-037 D32): the hand-over
            # goes ahead on the default model, and the user is told. Nothing is
            # typed into this window, which is about to close.
            for line in queue.told:
                self._notice(f"{entry.id} {candidate.ref}: {line}")
        return parts.step.session_start(parts.key, parts.name, parts.root, candidate,
                                        self._settings(), order.session_id, parts.clock())

    def leaves(self, order: HandOverOrder) -> bool:
        parts = self.parts
        return parts.beside is not None and parts.beside.leaves(
            parts.key, parts.name, parts.root, order.session_id, parts.clock())

    def launch(self, candidate) -> dict[str, Any]:
        from ..oracle import chain

        prompt = (candidate.brief if candidate.resumes
                  else chain.render_prompt(self._settings(), candidate))
        return self.parts.start(self.parts.key, chain.label_for(candidate), prompt,
                                candidate.entry)

    def launched(self, claim, opened, error) -> None:
        self.parts.step.session_launched(self.parts.key, claim, opened, self.parts.clock(),
                                         error=error)

    def bound(self, order: HandOverOrder, candidate, opened) -> str | None:
        pid = opened.get("pid")
        if not isinstance(pid, int):
            return None
        host = self.parts.host_of(pid)
        if not host:
            return None
        session = self.parts.sessions().by_host_session(host)
        if session is None and candidate.looks:
            # A look may be answered, put back and over before it is looked for (ADR-046 I8).
            session = next((s for s in self.parts.sessions().list()
                            if s.host_session_id == host), None)
        if session is None:
            return None
        if candidate.resumes:
            return session.id if session.id == candidate.resumes else None
        return session.id if session.id != order.session_id else None

    def alive(self, pid: int) -> bool:
        return self.parts.alive(pid)

    def busy(self, opened) -> str | None:
        pid = opened.get("pid")
        if not isinstance(pid, int) or not self.parts.alive(pid):
            return None
        host = self.parts.host_of(pid)
        if not host:
            return None
        try:
            record = self.parts.activity(host)
        except Exception:  # noqa: BLE001 - a record that cannot be read is a doubt
            return "its attention record cannot be read"
        return busy_window(record)

    def nudge(self, order, candidate, opened) -> None:
        pid, name = opened.get("pid"), opened.get("name")
        waiting = self._waiting(pid)
        if waiting in PROMPT_WAITS:
            self._notice(f"{candidate.entry} {candidate.ref}: {name} is not bound to an "
                         f"invariant session and waits on a {waiting}, so nothing was typed "
                         f"into it; it was left running")
            return
        line = (f"{SAYS} this window's invariant session is not bound to it, so its "
                f"hand-over cannot see it running. If this task's session already exists "
                f"(invariant session status names it), run invariant session resume <its "
                f"name> as a command of its own; else run invariant session start "
                f"{candidate.ref}-{candidate.entry}. Then carry on.")
        why = self._type_into(pid, line) if isinstance(pid, int) else "its process is not known"
        what = f"{candidate.entry} {candidate.ref}:"
        if why is None:
            self._notice(f"{what} told {name} (pid {pid}) to bind its invariant session; it is "
                         f"left running")
            return
        self._notice(f"{what} {name} (pid {pid}) is not bound to an invariant session and could "
                     f"not be told: {why}. It is left running. In that window, run invariant "
                     f"session resume <its name>, or invariant session start "
                     f"{candidate.ref}-{candidate.entry} where it has no session yet")

    def _waiting(self, pid) -> str | None:
        host = self.parts.host_of(pid) if isinstance(pid, int) else None
        try:
            record = self.parts.activity(host) if host else None
        except Exception:  # noqa: BLE001 - unreadable: no wait is known
            return None
        waiting = record.get("waiting") if isinstance(record, Mapping) else None
        return waiting.get("kind") if isinstance(waiting, Mapping) else None

    def close(self, opened) -> None:
        pid = opened.get("pid")
        if not isinstance(pid, int):
            return
        try:
            self.parts.said.extend(self.parts.end_process(pid))
        except InvariantError as exc:
            self.parts.said.append(f"the unbound window (pid {pid}) was not ended: {exc}")

    def settle(self, order, claim, candidate, session, opened) -> None:
        queue = self.parts.queue()
        entry = claim.get("entry")
        if candidate.resumes:
            queue.mark(entry, "done", reason=f"resumed in {opened.get('name')}")
        elif not (candidate.looks and self._is_over(session)):
            queue.mark(entry, "started", session=session)
        self.parts.step.session_bound(self.parts.key, claim, session)

    def _is_over(self, session: str) -> bool:
        """Whether ``session`` has ended already: the chain step then settles its entry."""
        sessions = self.parts.sessions()
        found = sessions.get(session)
        return found is not None and found.state in sessions.machine.terminal

    def fail(self, order, claim, candidate, reason, detail) -> None:
        self.parts.step.session_failed(self.parts.key, claim, reason, self.parts.clock(),
                                       detail)

    def end_window(self, order: HandOverOrder) -> tuple[str, list[str]]:
        return self.parts.end_window(order)

    def ask(self, order: HandOverOrder, candidate, opened) -> None:
        start, tty = self.parts.facts(order.pid) if order.pid else (None, None)
        close = (f"invariant oracle close-host {order.host} --pid {order.pid} "
                 f"--start {start}" + (f" --tty {tty}" if tty else ""))
        line = (f"{SAYS} the next session {opened.get('name')} is running "
                f"({candidate.entry} {candidate.ref}). The person typed in this window after "
                f"its landing, so it was not closed: ask them whether it may close, and on "
                f"their yes run: {close}")
        self.tell(order, line)

    def _notice(self, line: str) -> None:
        """One notice, kept in what the hand-over said; one that fails is said."""
        self.parts.said.append(line)
        try:
            self.parts.notify(line)
        except Exception as exc:  # noqa: BLE001 - a notice that fails is said, not raised
            self.parts.said.append(f"the notice was not sent ({exc})")

    def tell(self, order: HandOverOrder, line: str) -> None:
        line = " ".join(line.split())  # one line: a typed line break would submit it early
        self._notice(line)
        if order.pid is None:
            return
        self._type_into(order.pid, line)

    def _type_into(self, pid: int, line: str) -> str | None:
        """Type one line into ``pid``'s tab; why it was not typed, which is said, or ``None``."""
        _start, tty = self.parts.facts(pid)
        if not tty:
            self.parts.said.append("this window's tab cannot be found; nothing was typed")
            return "its tab cannot be found"
        try:
            code, detail = self.parts.type(tty, line)
        except Exception as exc:  # noqa: BLE001 - a line that cannot be typed is said
            code, detail = "failed", str(exc)
        if code != "typed":
            self.parts.said.append(f"the line was not typed ({code}"
                                   + (f": {detail})" if detail else ")"))
            return detail or code
        return None

    def record(self, order: HandOverOrder, outcome: str) -> None:
        try:
            self.parts.record(outcome)
        except Exception as exc:  # noqa: BLE001 - nobody reads a detached run's errors
            self.parts.said.append(f"the outcome {outcome} could not be recorded ({exc})")

    def _settings(self):
        if self.settings is None:
            self.settings = self.parts.inputs().settings
        return self.settings


def main(argv: list[str] | None = None) -> int:
    """The detached hand-over: ``<order>``. Prints what it did; nobody reads it.

    An order that does not read runs nothing (exit 2). The run itself is the
    CLI's (``cli/main.run_hand_over``), the composition root's.
    """
    args = sys.argv[1:] if argv is None else argv
    try:
        order = HandOverOrder.from_argv(args)
    except ValueError as exc:
        print(f"{_USAGE}\n  {exc}", file=sys.stderr)
        return 2
    from . import main as cli

    try:
        result = cli.run_hand_over(order)
    except InvariantError as exc:
        print(f"invariant: {exc}", file=sys.stderr)
        return 1
    print("\n".join(result.lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
