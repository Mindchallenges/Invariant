"""The web page's confirm-first actions: a transport over ``oracle/actions``.

The rules are the TUI's (ADR-007 D18): ``step_for`` turns a row into a step,
``refusal`` says why it may not run, ``confirm_lines`` (``Actions.describe``,
with the launch previewed once) is the confirm text and ``Actions.perform`` is
the dispatch. Nothing here adds a rule about what may run. What a confirm from
another device needs on top is here (ADR-008 D8–D12):

* **The server decides what runs.** The page names a row by its stable key
  (:func:`~invariant.oracle.scan.row_key`) and nothing else. The server reads
  the row's project afresh, finds that row, and derives the step itself, for the
  confirm and again for the action. An ``argv``, ``cwd`` or environment sent
  by a client is never read.
* **A confirm is a nonce** (:class:`Confirms`). It is issued with the confirm
  view, bound to the device and the row, lives :data:`CONFIRM_TTL` seconds,
  is kept only in memory, and is spent by the first action that presents it,
  whoever presents it. It also remembers what it agreed to run
  (``command_of``): a step that changed in between is not run.
* **One action at a time per row** (:meth:`RemoteActions.act`). A second one
  on a row whose first is still running is refused, and at most
  :data:`MAX_RUNNING` run at once. Each runs in a thread of its own; the page
  polls for its result.
* **Every action is audited** (:class:`AuditLog`): a line when it starts and a
  line when it ends, in ``<oracle home>/web/actions.log``, owner-only from
  creation. An action that cannot be recorded does not run. A close's end
  line also names what happened to its tab by a fixed word
  (``closehost.outcome_word``, BUG_098), never by its output.

The confirm and every job also carry the words of whoever asks (:class:`Wording`):
the sheet's title, sentence and deed, and the result's headline (ADR-009 D3, D6).
A failed job's "Why" is :func:`summarise`'s: it reads the output for a line
invariant itself wrote and for the last meaningful line (``sheets.reason``).
It names a cause only from invariant's own line, and never guesses one
(ADR-009 D9). A close that succeeded also says what happened, from the last
line its command wrote (``sheets.outcome``, ADR-009 D15). The output
itself is kept as it was, behind "Show full output".

**Starting a new session** (IDEA_030, ADR-009 D16) is the one action that is
not a row's step. Its confirm names a registered project by its index key, a
label and an optional first message; the server asks the CLI's own start path
(``oracle/startsession.Starter``) what that would start, from its fresh read
and the index, and binds the nonce to the project, the label, the name and the
prompt it answered. The start carries the project and the nonce only: the
label and prompt are the ones the server confirmed, prepared again, and a name
that changed in between (another window took it) is not started. A start is a
job like any other, audited, one per project at a time; :meth:`observe` marks
it once a scan sees its window, so the panel can end its "Starting…" card.

**The chain's actions** (ADR-027 increment 3, ruling 14) take the same path
as a row's step: the confirm and the action name a chain action by its key
(``<project>|chain:<action>[:<entry>]``, ``oracle/chainview``) and nothing
else, the server reads the chain afresh with the reader the CLI injected and
derives the ``invariant`` argv itself (``chainview.derive``), and a step that
changed since the confirm is not run. One chain action runs per project at a
time. A server without a reader offers none of them. An action of a task's
sheet (ADR-045 I7, ``oracle/deeds``) is one of them, with two things of its
own: it may take the user's note, which the nonce binds with the step as an
overturn's does, and its sheet says its plan's own words.

**Overturn…** (ADR-040 D9, increment 4) takes the same path once more: the
confirm names a review verdict by its key (``oracle/reviewactions``) and
carries the person's note, the server reads the landing again through the
``Reviews`` port the CLI injected and derives ``invariant guidelines verdicts
overturn`` itself, and the nonce binds the step with the note, so the action
carries the key and the nonce only. A note with something private in it, by the
project's own patterns, gets no nonce (``private``, ADR-045 I26B). One overturn runs per landing at a time,
and a server without the port offers none.

**Open in Terminal** (ADR-042 D4, increment 5) takes the same path: the key
is a row's own with ``|attach`` after it (``oracle/attach``), the server reads
the row's project afresh and derives ``invariant oracle attach <host id>`` itself,
from the read alone, and its job is keyed by the row, so it is one action on
the row at a time. A chain action and an attach share one confirm and one act
(:meth:`RemoteActions._derived_confirm`, :meth:`RemoteActions._derived_act`).

**Before a restart, the actions drain** (BUG_089). When invariant changes
under the serving process, :meth:`RemoteActions.close` is called: from then
on no action or start is reserved, and the service restarts only once
:meth:`RemoteActions.running` is zero, so a confirmed action already running
is never cut off.

The oracle never answers a permission prompt, and neither does this: there is
no route to one, and ``refusal`` refuses a step on a row that waits on one.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http import HTTPStatus
from pathlib import Path
from typing import Any

from ..core.errors import InvariantError, StateError
from . import attach, chainview, panel, reviewactions, sheets
from .actions import (
    Actions,
    Outcome,
    Step,
    command_of,
    confirm_lines,
    refusal,
    step_for,
    terminal_request,
)
from .closehost import outcome_word
from .devices import Device
from .home import append_private
from .recommend import INFO, RUN, TERMINAL
from .reviews import Reviews
from .scan import row_key
from .startsession import MAX_PROMPT, START, Starter, find_started

#: The audit log, under the oracle home. A record, not derived state.
AUDIT_FILE = "web/actions.log"

#: How much of the audit log's end :meth:`AuditLog.last` reads: many lines.
TAIL_BYTES = 8192

#: Seconds a confirm view's nonce stays good.
CONFIRM_TTL = 120.0

#: Nonces kept at once; the oldest is dropped first.
MAX_PENDING = 64

#: Actions running at once, across every row.
MAX_RUNNING = 4

#: Finished actions remembered for the page.
MAX_KEPT = 20

#: Characters of a command's output kept: its tail, where the verdict is.
MAX_OUTPUT = 65536

#: Characters of a reason's quoted line; a longer one ends in "…".
MAX_REASON = 160

#: How invariant's CLI starts the line it writes for an error it raised.
OWN_PREFIX = "invariant: "

RUNNING = "running"
DONE = "done"


@dataclass(frozen=True)
class Answer:
    """An HTTP status and the JSON body that goes with it."""

    status: int
    body: dict[str, Any]


def find_row(document: dict[str, Any], key: str) -> dict[str, Any] | None:
    """The one row of ``document`` named ``key``; ``None`` for none or several."""
    found = [
        row
        for project in document.get("projects", [])
        for row in project.get("rows", [])
        if row_key(row) == key
    ]
    return found[0] if len(found) == 1 else None


def start_thread(work: Callable[[], None]) -> None:
    threading.Thread(target=work, daemon=True, name="oracle-web-action").start()


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def _tail(text: str) -> str:
    if len(text) <= MAX_OUTPUT:
        return text
    return f"[... {len(text) - MAX_OUTPUT} characters truncated ...]\n" + text[-MAX_OUTPUT:]


# -- the failure summary (ADR-009 D9) ------------------------------------------

_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
_TRACEBACK = "Traceback (most recent call last):"
_CHAINED = ("During handling of the above exception", "The above exception was the direct")
_FRAME = re.compile(r'^\s+File "|^\s*[\^~]+\s*$')
_PROGRESS = re.compile(
    r"[█▉▊▋▌▍▎▏━░▒▓]{3,}"  # a bar drawn in blocks
    r"|\[[=#>\-. ]{5,}\]"  # [=====>    ]
    r"|\[\s*\d{1,3}%\]\s*$"  # pytest's trailing [ 50%]
    r"|^\s*\d{1,3}%\|"  # tqdm's 45%|
)
_RULE = re.compile(r"^[=\-_*~]+$")
_RULED = re.compile(r"^[=\-_*]{3,}\s*(.*?)\s*[=\-_*]{3,}$")


@dataclass(frozen=True)
class Evidence:
    """What a job's output states, for its reason. Read, never inferred."""

    #: The message of the last line invariant wrote (``invariant: <message>``).
    own: str | None
    #: The last line that is not blank, a traceback frame, a progress bar or a rule.
    last: str | None
    #: Whether the output holds anything but whitespace.
    printed: bool = True


def _clip(text: str) -> str:
    return text if len(text) <= MAX_REASON else text[: MAX_REASON - 1].rstrip() + "…"


def _lines(output: str) -> list[str]:
    """The output's lines as a terminal left them: colour gone, ``\\r`` overwrites applied."""
    lines = []
    for raw in output.split("\n"):
        parts = [p for p in _ANSI.sub("", raw).split("\r") if p.strip()]
        lines.append(parts[-1].rstrip() if parts else "")
    return lines


def evidence(output: str) -> Evidence:
    """The lines of ``output`` a reason may quote. Pure."""
    own = last = None
    in_traceback = False
    for line in _lines(output):
        if line.startswith(OWN_PREFIX) and line[len(OWN_PREFIX):].strip():
            own = line[len(OWN_PREFIX):].strip()
        if line.startswith(_TRACEBACK):
            in_traceback = True
            continue
        if in_traceback and line[:1].isspace():
            continue
        in_traceback = False
        text = line.strip()
        if (not text or _FRAME.match(line) or line.startswith(_CHAINED)
                or _PROGRESS.search(text) or _RULE.match(text)):
            continue
        ruled = _RULED.match(text)
        last = ruled[1] if ruled and ruled[1] else text
    return Evidence(own and _clip(own), last and _clip(last), bool(output.strip()))


def summarise(ok: bool | None, status: int | None, output: str) -> str:
    """A finished job's one plain line of reason; nothing for one that succeeded."""
    if ok:
        return ""
    found = evidence(output)
    return sheets.reason(status, found.own, found.last, found.printed)


# -- the nonce book ------------------------------------------------------------


@dataclass(frozen=True)
class Confirm:
    nonce: str
    device: str
    row: str
    command: tuple[Any, ...]
    expires: float


class Confirms:
    """The confirms issued and not yet spent. In memory only."""

    def __init__(
        self,
        clock: Callable[[], float],
        token: Callable[[], str] | None = None,
        ttl: float = CONFIRM_TTL,
        cap: int = MAX_PENDING,
    ) -> None:
        self.clock = clock
        self.token = token or (lambda: secrets.token_urlsafe(24))
        self.ttl = ttl
        self.cap = cap
        self._book: dict[str, Confirm] = {}
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._book)

    def issue(self, device: str, row: str, step: Step) -> Confirm:
        return self.bind(device, row, command_of(step))

    def bind(self, device: str, row: str, command: tuple[Any, ...]) -> Confirm:
        """A nonce for ``device`` and ``row`` that agrees to run ``command``."""
        now = self.clock()
        confirm = Confirm(self.token(), device, row, command, now + self.ttl)
        with self._lock:
            for nonce in [n for n, c in self._book.items() if c.expires <= now]:
                del self._book[nonce]
            while len(self._book) >= self.cap:
                del self._book[next(iter(self._book))]
            self._book[confirm.nonce] = confirm
        return confirm

    def spend(self, nonce: str, device: str, row: str) -> tuple[tuple[Any, ...] | None, str | None]:
        """What the confirm agreed to run, or why it is no good. Spent either way."""
        with self._lock:
            confirm = self._book.pop(nonce, None) if nonce else None
        if confirm is None:
            return None, "this confirm is unknown or already used; nothing ran. Open it again"
        if confirm.expires <= self.clock():
            return None, "this confirm expired; nothing ran. Open it again"
        if confirm.device != device:
            return None, "this confirm was issued to another device; nothing ran"
        if confirm.row != row:
            return None, "this confirm is for another row; nothing ran"
        return confirm.command, None


# -- the audit log -------------------------------------------------------------


class AuditLog:
    """``<oracle home>/web/actions.log``: one JSON line per start and per end.

    It records what the page ran, which no other state can tell again, so it
    is a record and lives in ``web/`` beside the paired devices, not in the
    watcher's derived ``oracle/``. Only :meth:`last` reads it back, for
    ``oracle status`` and ``doctor`` (ADR-008 D17). It holds no token, nonce,
    environment or output; a close's end line carries only the fixed word for
    its outcome (``tab``, BUG_098).

    A line's ``argv`` is the command as it ran. For a ``start`` (ADR-009 D16)
    that is the ``claude`` line, so it carries the first message the new
    window was started with: the message is part of what ran, and nothing
    else records it.

    ``told`` is called after each line, one that could not be written too: something was done,
    or is about to be, so what was read of the machine may be so no more (DEC_ADR_050_D4).
    """

    def __init__(self, home: Path, clock: Callable[[], float] = time.time,
                 told: Callable[[], None] = lambda: None) -> None:
        self.path = Path(home) / AUDIT_FILE
        self.clock = clock
        self._told = told

    def record(self, entry: dict[str, Any]) -> None:
        line = {"at": _iso(self.clock()), **entry}
        try:
            append_private(self.path, json.dumps(line, sort_keys=True) + "\n")
        finally:
            self._told()

    def last(self) -> dict[str, Any] | None:
        """The last whole line of an action, or ``None`` when there is none to
        read. A line of something else (a question's step, a declined
        signature) names no command and is passed over.

        Reads only the file's tail, so a long log costs nothing. A line cut
        short by a killed write is skipped for the one before it.
        """
        try:
            with self.path.open("rb") as handle:
                handle.seek(0, os.SEEK_END)
                handle.seek(max(0, handle.tell() - TAIL_BYTES))
                tail = handle.read()
        except OSError:
            return None
        for line in reversed(tail.splitlines()):
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict) and entry.get("event") in ("start", DONE):
                return entry
        return None


# -- the actions ---------------------------------------------------------------


@dataclass
class Job:
    """One action from the page, running or done."""

    id: str
    device: str
    row: str
    subject: str
    kind: str
    argv: tuple[str, ...]
    cwd: str | None
    started: float
    remote_control: str | None = None
    state: str = RUNNING
    ok: bool | None = None
    status: int | None = None
    output: str = ""
    elapsed: float | None = None
    audit_error: str = ""
    why: str = ""
    #: What a successful close did, from its last line (ADR-009 D15).
    outcome: str = ""
    #: A start's project, by its index key; ``None`` for a row's step.
    project: str | None = None
    #: The keyed action it runs, by its name; ``None`` for a row's step. Two actions
    #: may run one command, so the app names a job by this (ADR-045 I7).
    action: str | None = None
    #: Whether a scan has seen a start's window alive (:meth:`RemoteActions.observe`).
    appeared: bool = False
    _began: float = field(default=0.0, repr=False)

    def to_dict(self, told: Callable[[dict[str, Any]], dict[str, Any]]) -> dict[str, Any]:
        """The job as whoever asked reads it: how it stands in the words ``told`` has."""
        body = {
            "id": self.id, "row": self.row, "subject": self.subject, "kind": self.kind,
            "argv": list(self.argv), "cwd": self.cwd, "started": self.started,
            "remote_control": self.remote_control, "state": self.state, "ok": self.ok,
            "status": self.status, "output": self.output, "elapsed": self.elapsed,
            "audit_error": self.audit_error, "project": self.project,
            "appeared": self.appeared, "action": self.action,
        }
        body["words"] = {**told(body), "why": self.why, "outcome": self.outcome}
        return body


@dataclass(frozen=True)
class Wording:
    """Who words an action: a Strategy (``patterns.rst#gof.strategy``), given with each
    question, since one :class:`RemoteActions` serves both pages (ADR-045 I14, I27). Each
    answers a sheet's document but the last: ``step`` a row's step, which may have no words,
    ``attach`` Open in Terminal, ``sent_back`` an overturn and ``chain`` a chain action by its
    ``chainview.Derived``. ``told`` is a job's document in words: its headline and its line."""

    step: Callable[..., dict[str, Any] | None]
    attach: Callable[..., dict[str, Any]]
    sent_back: Callable[..., dict[str, Any]]
    chain: Callable[..., dict[str, Any]]
    told: Callable[[dict[str, Any]], dict[str, Any]]


#: Today's page's words. The app's are ``oracle/stepwords.WORDING``.
TODAY = Wording(panel.confirm_words, panel.attach_confirm_words, panel.overturn_confirm_words,
                panel.chain_words, panel.result_words)


class RemoteActions:
    """The confirm view and the action behind the page, on ``Actions``."""

    def __init__(
        self,
        actions: Actions,
        fresh: Callable[[str], dict[str, Any]],
        audit: AuditLog,
        clock: Callable[[], float] = time.time,
        timer: Callable[[], float] = time.monotonic,
        spawn: Callable[[Callable[[], None]], None] = start_thread,
        token: Callable[[], str] | None = None,
        ttl: float = CONFIRM_TTL,
        starter: Starter | None = None,
        chains: chainview.ChainReader | None = None,
        reviews: Reviews | None = None,
        private: reviewactions.Private | None = None,
    ) -> None:
        self.actions = actions
        #: The CLI's start path; ``None`` and the page offers no start.
        self.starter = starter
        #: The chain's reader (ADR-027 increment 3); ``None`` and the page shows no
        #: chain and offers none of its actions.
        self.chains = chains
        #: The Recent reviews feed's port (ADR-040 increment 4); ``None`` and
        #: the page offers no overturn.
        self.reviews = reviews
        #: What of a note is private in a project; ``None`` and only the command looks.
        self.private = private
        #: A fresh read of the project the key it is given is of, as a read of the whole machine would
        #: say of it: the ``assess`` document, scanned now (DEC_ADR_050_I5).
        self.fresh = fresh
        self.audit = audit
        self.clock = clock
        self.timer = timer
        self.spawn = spawn
        self.token = token or (lambda: secrets.token_urlsafe(12))
        self.confirms = Confirms(clock, self.token, ttl)
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        #: Why no new action is taken, once the service is draining to restart.
        self.closing: str | None = None

    def close(self, reason: str) -> int:
        """Take no new action from now on; the number still running."""
        with self._lock:
            self.closing = reason
            return sum(1 for j in self._jobs.values() if j.state == RUNNING)

    def running(self) -> int:
        """How many actions and starts are still running."""
        with self._lock:
            return sum(1 for j in self._jobs.values() if j.state == RUNNING)

    def _document(self, key: str) -> tuple[dict[str, Any] | None, str | None]:
        try:
            return self.fresh(key), None
        except Exception as exc:  # noqa: BLE001 - shown to the page; the next read runs
            return None, f"the machine could not be read ({type(exc).__name__}: {exc})"

    def _read(self, key: str) -> tuple[dict[str, Any] | None, str | None]:
        document, failed = self._document(key)
        return (find_row(document, key) if document is not None else None), failed

    def read_chains(self, document: dict[str, Any]) -> dict[str, Any] | None:
        """The chain as ``document``'s projects stand, for the page; ``None`` without a reader."""
        return self.chains.read(document) if self.chains is not None else None

    def confirm(self, device: Device, key: str, note: str = "",
                wording: Wording = TODAY) -> Answer:
        """What the confirm view shows for row ``key``, and its nonce if it may run.

        ``lines`` are the TUI's confirm, word for word; ``words`` are the same
        step in the panel's words, for the bottom sheet (ADR-009 D6). A chain
        action's key is confirmed by :meth:`_chain_confirm`, an overturn's,
        with its ``note``, by :meth:`_overturn_confirm`: whichever of
        :meth:`_keyed` claims the key. ``wording`` words the sheet for the page that asks.
        """
        body: dict[str, Any] = {"row": key, "nonce": None, "refused": None, "lines": [],
                                "kind": None, "subject": "", "expires_in": None,
                                "words": None}
        keyed = self._keyed(key)
        if keyed is not None:
            return keyed[0](device, key, note, body, wording)
        row, failed = self._read(key)
        if failed:
            return Answer(HTTPStatus.SERVICE_UNAVAILABLE, {**body, "refused": failed})
        if row is None:
            return Answer(HTTPStatus.NOT_FOUND, {
                **body, "refused": "that row is not there any more; the page will catch up"})
        step = step_for(row)
        if step is None:
            return Answer(HTTPStatus.OK, {**body, "refused": "nothing is recommended for this row"})
        body.update(kind=step.kind, subject=step.subject)
        reason = refusal(step, row)
        if reason:
            return Answer(HTTPStatus.OK, {**body, "refused": reason})
        if step.kind == INFO:
            return Answer(HTTPStatus.OK, {**body, "lines": [t for t in (step.label, step.detail) if t]})
        launch = self.actions.launch_line(step)
        lines = confirm_lines(step, launch)
        words = wording.step(row, row.get("project_name") or "", step.argv, step.kind,
                                    step.cwd, step.env, launch, now=self.clock(),
                                    masked=step.masked)
        if step.kind == TERMINAL:
            name, _ = terminal_request(step)
            lines.append(
                f"the window opens on the Mac whether or not anyone is at it; pick the "
                f"session up from Claude Code's Remote Control as {name}"
            )
        confirm = self.confirms.issue(device.id, key, step)
        return Answer(HTTPStatus.OK, {**body, "lines": lines, "nonce": confirm.nonce,
                                      "expires_in": self.confirms.ttl, "words": words})

    def act(self, device: Device, key: str, nonce: str, wording: Wording = TODAY) -> Answer:
        """Run row ``key``'s step, which ``nonce`` confirmed, if it still may; the job in the
        words of ``wording``."""
        command, why = self.confirms.spend(nonce, device.id, key)
        if why:
            return _refused(HTTPStatus.FORBIDDEN, why)
        keyed = self._keyed(key)
        if keyed is not None:
            return keyed[1](device, key, command, wording)
        row, failed = self._read(key)
        if failed:
            return _refused(HTTPStatus.SERVICE_UNAVAILABLE, f"{failed}; nothing ran")
        if row is None:
            return _refused(HTTPStatus.CONFLICT, "that row is not there any more; nothing ran")
        step = step_for(row)
        if step is None:
            return _refused(HTTPStatus.CONFLICT,
                            "nothing is recommended for this row any more; nothing ran")
        reason = refusal(step, row)
        if reason:
            return _refused(HTTPStatus.CONFLICT, reason)
        if step.kind == INFO:
            return _refused(HTTPStatus.CONFLICT, "an info step has no action; nothing ran")
        if command_of(step) != command:
            return _refused(HTTPStatus.CONFLICT,
                            "the recommended step changed since it was confirmed; nothing "
                            "ran. Open it again to see what would run")
        name = terminal_request(step)[0] if step.kind == TERMINAL else None
        return self._launch(device, key, step, wording, remote_control=name)

    def _launch(self, device: Device, row: str, step: Step, wording: Wording,
                remote_control: str | None = None, action: str | None = None) -> Answer:
        """Run a confirmed ``step`` as a job keyed by ``row``: reserved, audited
        before it runs (an action that cannot be recorded does not run), then
        spawned. A row step's, a chain action's and an overturn's one path."""
        job = self._reserve(device, row, step.subject, step.kind, step.argv, step.cwd,
                            remote_control=remote_control, action=action)
        if isinstance(job, str):
            return _refused(HTTPStatus.CONFLICT, job)
        try:
            self.audit.record(self._entry("start", job, device))
        except StateError as exc:
            with self._lock:
                del self._jobs[job.id]
            return _refused(HTTPStatus.SERVICE_UNAVAILABLE,
                            f"the action could not be recorded in the audit log ({exc}); "
                            f"nothing ran")
        self.spawn(lambda: self._run(job, step, device))
        return Answer(HTTPStatus.ACCEPTED, {"job": self.job(device, job.id, wording)})

    # -- the chain's actions (ADR-027 increment 3) -------------------------------

    def _chain_step(self, key: str, note: str = "",
                    named: bool = False) -> tuple[Any, str | None, int]:
        """The step chain action ``key`` runs now with ``note``, from a fresh read;
        else why not. ``named`` is for a sheet, which says the task's title.

        Returns ``(derived, None, 200)``, or ``(None, reason, status)``.
        """
        if self.chains is None:
            return None, "the chain's actions are not offered here", HTTPStatus.NOT_FOUND
        document, failed = self._document(key)
        if failed:
            return None, failed, HTTPStatus.SERVICE_UNAVAILABLE
        project = chainview.parse_key(key)[0]  # type: ignore[index]
        read = self.chains.read(document, only=project)
        derived = chainview.derive(
            read, document, key, self.chains.home, note=note,
            **({"titles": self.chains.title_of} if named else {}))
        if isinstance(derived, str):
            return None, derived, HTTPStatus.CONFLICT
        return derived, None, HTTPStatus.OK

    @staticmethod
    def _as_step(derived: chainview.Derived) -> Step:
        return Step(label=derived.action, kind=RUN, argv=derived.argv, cwd=derived.cwd,
                    subject=derived.name)

    def _keyed(self, key: str) -> tuple[Callable[..., Answer], Callable[..., Answer]] | None:
        """The confirm and the act of the keyed action ``key`` names, a chain
        action, an overturn or an Open in Terminal; ``None`` for a scan row's key. A further kind
        of keyed action is one more entry here, not a branch in
        :meth:`confirm` and :meth:`act`."""
        kinds = (
            (chainview.parse_key, self._chain_confirm, self._chain_act),
            (reviewactions.parse_key, self._overturn_confirm, self._overturn_act),
            (attach.parse_key, self._attach_confirm, self._attach_act),
        )
        for parse, confirm, act in kinds:
            if parse(key) is not None:
                return confirm, act
        return None

    def _chain_confirm(self, device: Device, key: str, note: str,
                       body: dict[str, Any], wording: Wording) -> Answer:
        """A chain action's confirm; the nonce binds ``note`` beside the step, since
        the act derives the step again and must do it with the same note."""
        return self._derived_confirm(
            device, key, body, lambda key: self._chain_step(key, note, named=True),
            lambda derived: wording.chain(derived, now=self.clock()),
            bound=lambda step: (note, command_of(step)))

    def _chain_act(self, device: Device, key: str, command: tuple[Any, ...],
                   wording: Wording) -> Answer:
        note, agreed = command
        return self._derived_act(device, key, agreed, lambda key: self._chain_step(key, note),
                                 chainview.job_row, "the chain changed since it was confirmed",
                                 wording)

    # -- Open in Terminal (ADR-042 increment 5) ------------------------------------

    def _attach_step(self, key: str) -> tuple[Any, str | None, int]:
        """The step attach ``key`` runs now, from a fresh read; else why not,
        as :meth:`_chain_step` answers."""
        document, failed = self._document(key)
        if failed:
            return None, failed, HTTPStatus.SERVICE_UNAVAILABLE
        derived = attach.derive(document, key)
        if isinstance(derived, str):
            return None, derived, HTTPStatus.CONFLICT
        return derived, None, HTTPStatus.OK

    def _attach_confirm(self, device: Device, key: str, _note: str,
                        body: dict[str, Any], wording: Wording) -> Answer:
        return self._derived_confirm(device, key, body, self._attach_step,
                                     lambda d: wording.attach(
                                         d.name, d.facts, d.argv, d.cwd, now=self.clock()))

    def _attach_act(self, device: Device, key: str, command: tuple[Any, ...],
                    wording: Wording) -> Answer:
        return self._derived_act(device, key, command, self._attach_step, attach.job_row,
                                 "the window changed since it was confirmed", wording)

    # -- a step derived from a fresh read: its confirm and its act -----------------

    def _derived_confirm(self, device: Device, key: str, body: dict[str, Any],
                         step_of: Callable[[str], tuple[Any, str | None, int]],
                         words_of: Callable[[Any], dict[str, Any]],
                         bound: Callable[[Step], tuple[Any, ...]] = command_of) -> Answer:
        """The confirm of a keyed action whose step ``step_of`` derives from a
        fresh read, worded by ``words_of``; a nonce for what ``bound`` says of
        that step."""
        derived, why, status = step_of(key)
        if derived is None:
            return Answer(status if status != HTTPStatus.CONFLICT else HTTPStatus.OK,
                          {**body, "refused": why})
        step = self._as_step(derived)
        body.update(kind=step.kind, subject=step.subject, task=derived.task)
        reason = refusal(step, {})
        if reason:
            return Answer(HTTPStatus.OK, {**body, "refused": reason})
        confirm = self.confirms.bind(device.id, key, bound(step))
        return Answer(HTTPStatus.OK, {**body, "lines": confirm_lines(step, None),
                                      "nonce": confirm.nonce,
                                      "expires_in": self.confirms.ttl,
                                      "words": words_of(derived)})

    def _derived_act(self, device: Device, key: str, command: tuple[Any, ...],
                     step_of: Callable[[str], tuple[Any, str | None, int]],
                     row_of: Callable[[str], str], changed: str, wording: Wording) -> Answer:
        """Run the step ``step_of`` derives again, if it is the one ``command``
        confirmed, as a job keyed by ``row_of(key)``; ``changed`` says why not."""
        derived, why, status = step_of(key)
        if derived is None:
            # A task's action says why in a sentence of its own, whole as it is.
            return _refused(status, str(why) if str(why).endswith(".") else f"{why}; nothing ran")
        step = self._as_step(derived)
        reason = refusal(step, {})
        if reason:
            return _refused(HTTPStatus.CONFLICT, reason)
        if command_of(step) != command:
            return _refused(HTTPStatus.CONFLICT,
                            f"{changed}; nothing ran. Open it again to see what would run")
        return self._launch(device, row_of(key), step, wording, action=derived.action)

    # -- Overturn… on a review verdict (ADR-040 increment 4) ----------------------

    def _overturn_step(self, key: str, note: str) -> tuple[Any, str | None, int]:
        """The step overturn ``key`` runs with ``note`` now, from the landing
        read again; else why not, as :meth:`_chain_step` answers."""
        if self.reviews is None:
            return None, "the reviews' actions are not offered here", HTTPStatus.NOT_FOUND
        document, failed = self._document(key)
        if failed:
            return None, failed, HTTPStatus.SERVICE_UNAVAILABLE
        derived = reviewactions.derive(self.reviews, document, key, note, self.private)
        if isinstance(derived, str):
            return None, derived, HTTPStatus.CONFLICT
        return derived, None, HTTPStatus.OK

    def _overturn_confirm(self, device: Device, key: str, note: str,
                          body: dict[str, Any], wording: Wording) -> Answer:
        derived, why, status = self._overturn_step(key, note)
        if derived is None:
            return Answer(status if status != HTTPStatus.CONFLICT else HTTPStatus.OK,
                          {**body, "refused": why})
        step = self._as_step(derived)
        body.update(kind=step.kind, subject=step.subject)
        words = wording.sent_back(derived.name, derived.facts, derived.argv, derived.cwd,
                                  now=self.clock())
        confirm = self.confirms.bind(
            device.id, key, (reviewactions.OVERTURN, derived.facts["note"], command_of(step)))
        return Answer(HTTPStatus.OK, {**body, "lines": confirm_lines(step, None),
                                      "nonce": confirm.nonce,
                                      "expires_in": self.confirms.ttl, "words": words})

    def _overturn_act(self, device: Device, key: str, command: tuple[Any, ...],
                      wording: Wording) -> Answer:
        if not command or command[0] != reviewactions.OVERTURN:
            return _refused(HTTPStatus.FORBIDDEN,
                            "this confirm is not an overturn; nothing ran")
        _, note, agreed = command
        derived, why, status = self._overturn_step(key, note)
        if derived is None:
            return _refused(status, f"{why}; nothing ran")
        step = self._as_step(derived)
        if command_of(step) != agreed:
            return _refused(HTTPStatus.CONFLICT,
                            "the verdict changed since it was confirmed; nothing ran. Open it "
                            "again to see what would run")
        return self._launch(device, reviewactions.job_row(key), step, wording)

    def _reserve(self, device: Device, key: str, subject: str, kind: str,
                 argv: tuple[str, ...], cwd: str | None, remote_control: str | None = None,
                 project: str | None = None, action: str | None = None) -> Job | str:
        with self._lock:
            if self.closing:
                return self.closing
            running = [j for j in self._jobs.values() if j.state == RUNNING]
            if any(j.row == key for j in running):
                return "an action on this row is already running; wait for its result"
            if len(running) >= MAX_RUNNING:
                return f"{len(running)} actions are already running; wait for one to finish"
            job = Job(self.token(), device.id, key, subject, kind, argv, cwd, self.clock(),
                      remote_control=remote_control, project=project, action=action,
                      _began=self.timer())
            self._jobs[job.id] = job
            done = [j for j in self._jobs.values() if j.state == DONE]
            for old in done[: max(0, len(self._jobs) - MAX_KEPT)]:
                del self._jobs[old.id]
        return job

    def _run(self, job: Job, step: Step, device: Device) -> None:
        try:
            outcome = self.actions.perform(step)
        except Exception as exc:  # noqa: BLE001 - the page shows it; the server goes on
            outcome = Outcome(False, f"{type(exc).__name__}: {exc}")
        self._finish(job, outcome, device)

    def _finish(self, job: Job, outcome: Outcome, device: Device) -> None:
        with self._lock:
            job.state, job.ok, job.status = DONE, outcome.ok, outcome.status
            job.output = _tail(outcome.text)
            job.why = summarise(outcome.ok, outcome.status, job.output)
            job.outcome = sheets.outcome(job.argv, outcome.ok, evidence(job.output).last)
            job.elapsed = round(self.timer() - job._began, 3)
        try:
            self.audit.record(self._entry("done", job, device))
        except StateError as exc:
            job.audit_error = f"the audit line for its end could not be written: {exc}"

    # -- starting a new session (ADR-009 D16) -------------------------------------

    def confirm_start(self, device: Device, key: str, label: str, prompt: str,
                      model: str = "") -> Answer:
        """What the "New session" sheet shows for project ``key``, with its nonce.

        ``label`` blank takes the time; ``prompt`` blank is none; ``model``
        blank takes the configured window model, and the nonce binds the
        model the sheet shows (DEC_ADR_030_D6). The project
        is resolved from the index by the CLI's path, never from a path the
        client sent, and every refusal is the command's own. Nothing runs.
        """
        body: dict[str, Any] = {"project": key, "nonce": None, "refused": None,
                                "expires_in": None, "words": None, "name": None,
                                "label": label}
        if len(prompt) > MAX_PROMPT:
            return Answer(HTTPStatus.OK, {**body, "refused": (
                f"the first message is longer than {MAX_PROMPT} characters; shorten it")})
        document, failed = self._document(key)
        if failed:
            return Answer(HTTPStatus.SERVICE_UNAVAILABLE, {**body, "refused": failed})
        try:
            prepared = self.starter.prepare_in(  # type: ignore[union-attr]
                document, key, label.strip() or None, prompt or None, model.strip() or None)
        except InvariantError as exc:
            return Answer(HTTPStatus.OK, {**body, "refused": str(exc)})
        command = (START, key, prepared["label"], prepared["name"], prepared["prompt"],
                   prepared.get("model"), prepared.get("effort"))
        confirm = self.confirms.bind(device.id, _start_row(key), command)
        return Answer(HTTPStatus.OK, {
            **body, "nonce": confirm.nonce, "expires_in": self.confirms.ttl,
            "name": prepared["name"], "label": prepared["label"],
            "words": panel.start_words(prepared, prepared["project"].get("name") or "")})

    def start(self, device: Device, key: str, nonce: str) -> Answer:
        """Start what ``nonce`` confirmed for project ``key``, if it still would."""
        command, why = self.confirms.spend(nonce, device.id, _start_row(key))
        if why:
            return _refused(HTTPStatus.FORBIDDEN, why)
        if not command or command[0] != START:
            return _refused(HTTPStatus.FORBIDDEN, "this confirm is not a start; nothing ran")
        _, _, label, name, prompt, model, effort = command
        document, failed = self._document(key)
        if failed:
            return _refused(HTTPStatus.SERVICE_UNAVAILABLE, f"{failed}; nothing ran")
        prepared, moved = self.starter.again(  # type: ignore[union-attr]
            document, key, label, name, prompt, model, effort)
        if prepared is None:
            return _refused(HTTPStatus.CONFLICT, str(moved))
        job = self._reserve(device, _start_row(key), prepared["project"].get("name") or "",
                            START, tuple(prepared["argv"]), prepared["cwd"],
                            remote_control=name, project=key)
        if isinstance(job, str):
            return _refused(HTTPStatus.CONFLICT, job)
        try:
            self.audit.record(self._entry("start", job, device))
        except StateError as exc:
            with self._lock:
                del self._jobs[job.id]
            return _refused(HTTPStatus.SERVICE_UNAVAILABLE,
                            f"the start could not be recorded in the audit log ({exc}); "
                            f"nothing ran")
        self.spawn(lambda: self._run_start(job, prepared, device))
        return Answer(HTTPStatus.ACCEPTED, {"job": self.job(device, job.id)})

    def _run_start(self, job: Job, prepared: dict[str, Any], device: Device) -> None:
        try:
            outcome = Outcome(True, self.starter.launch(prepared))  # type: ignore[union-attr]
        except InvariantError as exc:
            # The CLI's own error line, so "Why" quotes invariant (ADR-009 D9).
            outcome = Outcome(False, f"{OWN_PREFIX}{exc}")
        except Exception as exc:  # noqa: BLE001 - the page shows it; the server goes on
            outcome = Outcome(False, f"{type(exc).__name__}: {exc}")
        self._finish(job, outcome, device)

    def observe(self, document: dict[str, Any]) -> None:
        """Mark each start whose window ``document`` shows alive, by its name.

        Once marked, the panel stops counting the minute the window has to
        appear in, so a window that appeared and then closed is not reported
        as one that never came.
        """
        with self._lock:
            for job in self._jobs.values():
                if (job.kind == START and not job.appeared
                        and find_started(document, job.project or "", job.remote_control)):
                    job.appeared = True

    @staticmethod
    def _entry(event: str, job: Job, device: Device) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "event": event, "job": job.id, "device": device.id, "device_name": device.name,
            "row": job.row, "kind": job.kind, "argv": list(job.argv), "cwd": job.cwd,
        }
        if event == DONE:
            entry.update(exit=job.status, ok=job.ok, elapsed=job.elapsed)
            tab = outcome_word(job.outcome)
            if tab is not None:
                entry["tab"] = tab
        return entry

    def job(self, device: Device, job_id: str,
            wording: Wording = TODAY) -> dict[str, Any] | None:
        """One action's state, for the device that started it only."""
        with self._lock:
            job = self._jobs.get(job_id)
            return (job.to_dict(wording.told) if job is not None and job.device == device.id
                    else None)

    def recent(self, device: Device, wording: Wording = TODAY) -> list[dict[str, Any]]:
        """The device's remembered actions, newest first."""
        with self._lock:
            return [j.to_dict(wording.told) for j in reversed(self._jobs.values())
                    if j.device == device.id]


def _refused(status: int, error: str) -> Answer:
    return Answer(status, {"error": error})


def _start_row(key: str) -> str:
    """What a start's nonce and job are keyed by: one start per project at a time."""
    return f"{key}|{START}"
