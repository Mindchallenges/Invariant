"""A change begun from the page, from its turn to its end: one ``invariant`` command that
may wait for the passkey (ADR-045 I18, I18B, I19B, I26C).

A change of a setting is written by the command that writes it at the Mac, so
there is one writer. Where it needs the passkey the command files its request
and waits for minutes, which is why it does not run through ``RemoteActions``:
its places are few and meant for commands that end.

The command is told its run's number in its environment and files its request
with it. So the page finds the request that is its own, and nobody is notified
of what they are looking at. **One run at a time for a device.** Whoever does
not sign within three minutes is taken as gone: the request is declined and
the command ends. Each run is written in the audit twice, when it begins and
when it is over, under the name of what it is: a setting, a task's model (I18B),
or a passkey removed (I13). Each feature that begins such runs has its own.

What a command needs beside its arguments for as long as it runs, a rule's new words
in a private file (I19B), whoever begins it makes ``before`` it starts and puts away
``after`` it is over.

A run is a Command (``patterns.rst#gof.command``).

**A plan of any feature is kept here** as an :class:`Offered` and answered with a turn. The
app sends the turn back to begin the change, and four routes follow it to its end. They are
the feature's own (:class:`Followed`), since a plug-in's routes and types are its own; what
is done at each is here once (:class:`Turns`).

**A turn is a seal** over the device, the plan's digest and how many changes the device has
begun (:func:`turn_of`), so the same plan made twice is one turn, and a second tap begins
nothing. Two plans are one only where their digests are, so every kind but a setting's has
its own name in its digest.

``Turns`` names no pattern: it is one table of seals, each with what it stands for.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import subprocess
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from http import HTTPStatus
from typing import Any, Protocol

from ..core.errors import InvariantError
from ..core.signing import Signer, SigningRefused, SigningRequest, b64url
from .contract.core import Route
from .contract.shared import Change, ChangedStep, RunSignature, SettingAsk, SigningOffer
from .routes import Answer, Call, Data, Endpoint, Refused

#: How long the passkey is waited for, and how long a run is remembered once it
#: is over, so that a page that lost the connection still learns how it ended.
SIGN_SECONDS = 180
REMEMBERED_SECONDS = 900
#: How often a run is looked at, and how long its end is waited for on "Go back".
LOOK_SECONDS = 0.25
END_SECONDS = 10.0


#: The secret of this start of the web agent: a turn from before is none.
SECRET = secrets.token_bytes(32)
#: Plans remembered at once, the oldest let go first.
KEPT = 200

NO_SECURE = "This page has no secure connection, so it cannot ask for your passkey."
NO_PASSKEY = "No passkey is registered for this page yet. Make one under “Who can sign”."
NO_TURN = "This change is not known any more. Nothing was written. Try again."
NO_REQUEST = "Nothing waits for this passkey any more. Nothing was changed."
WAITS = "It waits for your passkey."
PREPARING = "Getting it ready to sign."
WRITING = "Writing it down."
FAILED = "It could not be changed. Look at it on the Mac."
#: What is said of a change that ended without a word of its command's.
_DROPPED = {"declined": "You went back. Nothing was changed.",
            "late": "Nobody signed in time. Nothing was changed."}


class Busy(InvariantError):
    """This device has begun another change that is not over."""


class Requests(Protocol):
    """The signing requests of this Mac, as ``core/signingstore`` keeps them: a
    Repository's port (``patterns.rst#enterprise.repository``)."""

    def open_requests(self, now: int) -> list[SigningRequest]: ...

    def signature(self, request_id: str) -> Any: ...

    def decline(self, request_id: str, note: str | None, *, at: int) -> SigningRequest: ...


class Process(Protocol):
    """A program while it runs: an Adapter's port (``patterns.rst#gof.adapter``)
    that :class:`Subprocess` fills."""

    def poll(self) -> int | None: ...

    def output(self) -> str: ...

    def end(self) -> None: ...


def _nothing() -> None:
    """What has nothing to make ready and nothing to put away."""


#: Starts a command with its environment besides the web agent's own.
Start = Callable[[Sequence[str], Mapping[str, str]], Process]


@dataclass
class Run:
    """One command and how it stands."""

    id: str
    turn: str
    device: str
    began: float
    #: What it is, for its two lines in the audit.
    named: str
    #: What the page says about the change, for its answers.
    about: Any
    process: Process
    #: The device's name when it began, since the device may be gone once it is over, and
    #: what it is of, where that is a project's.
    device_name: str | None = None
    row: str | None = None
    #: Called once, when it is over.
    after: Callable[[], None] = _nothing
    ended: float | None = None
    status: int | None = None
    said: Mapping[str, Any] = field(default_factory=dict)
    #: Why it ended without a word of the user's: ``declined`` or ``late``.
    dropped: str | None = None

    @property
    def over(self) -> bool:
        return self.ended is not None


class SignedRuns:
    """The runs of this start of the web agent, by the turn that began each."""

    def __init__(self, start: Start, desk: Requests, clock: Callable[[], float],
                 audit: Callable[[Mapping[str, Any]], None], *, variable: str,
                 sleep: Callable[[float], None] | None = None, named: str = "setting") -> None:
        self._start = start
        self._desk = desk
        self._clock = clock
        self._audit = audit
        self._variable = variable
        self._sleep = sleep
        #: What a run is where whoever begins it does not say.
        self._named = named
        self._lock = threading.Lock()
        self._runs: dict[str, Run] = {}
        self._begun: dict[str, int] = {}

    def begun(self, device: str) -> int:
        """How many changes this device has begun: part of the next turn's seal."""
        with self._lock:
            return self._begun.get(device, 0)

    def begin(self, turn: str, device: str, argv: Sequence[str], about: Any, *,
              named: str | None = None, before: Callable[[], None] = _nothing,
              after: Callable[[], None] = _nothing, device_name: str | None = None,
              row: str | None = None) -> Run:
        """Start the command ``turn`` stands for, once: the same turn again
        answers with the run it began. ``named`` is what it is, for the audit, which has
        ``device_name`` and ``row``, what it is of, in both its lines.
        :class:`Busy` while another runs.

        ``before`` is called right before the command starts, and not at all where
        none does. ``after`` is called once it is over, whatever became of it, and
        where it could not start. Both are called while the runs are held, so
        neither begins one, and ``after`` raises nothing."""
        with self._lock:
            known = self._runs.get(turn)
            if known is not None:
                return known
            if any(run.device == device and not self._look(run).over
                   for run in self._runs.values()):
                raise Busy("Another change is still being made. Wait until it is done.")
            now = self._clock()
            self._runs = {key: run for key, run in self._runs.items()
                          if run.ended is None or now - run.ended < REMEMBERED_SECONDS}
            run_id = secrets.token_hex(8)
            named = named or self._named
            whose = {"device": device, "device_name": device_name,
                     **({"row": row} if row is not None else {})}
            self._audit({"event": f"{named}-begun", **whose, "run": run_id, "argv": list(argv)})
            try:
                before()
                process = self._start(argv, {self._variable: run_id})
            except BaseException:
                after()
                raise
            run = Run(run_id, turn, device, now, named, about, process, device_name, row, after)
            self._runs[turn] = run
            self._begun[device] = self._begun.get(device, 0) + 1
            return run

    def find(self, turn: str, device: str) -> Run | None:
        """The run a turn began on this device, looked at anew."""
        with self._lock:
            run = self._runs.get(turn)
            return self._look(run) if run is not None and run.device == device else None

    def asks(self, run: Run) -> SigningRequest | None:
        """The request ``run`` waits on, ``None`` once it is signed or over."""
        request = self._request(run)
        if run.over or request is None or self._desk.signature(request.id) is not None:
            return None
        return request

    def signed(self, run: Run) -> bool:
        """Did the user sign what ``run`` asked?"""
        request = self._request(run)
        return request is not None and self._desk.signature(request.id) is not None

    def knows(self, run_id: str | None) -> bool:
        """Is a request's run one of this page's, not over? Then its user looks
        at it, and it needs no card of its own. A request that only says so is
        shown like any other."""
        with self._lock:
            return any(run.id == run_id and not run.over for run in self._runs.values())

    def for_request(self, request_id: str, device: str) -> Run | None:
        """The run of this device that waits on a request."""
        with self._lock:
            runs = [run for run in self._runs.values() if run.device == device and not run.over]
        return next((run for run in runs
                     if (one := self._request(run)) is not None and one.id == request_id), None)

    def back(self, turn: str, device: str) -> Run | None:
        """"Go back": the request is declined and the command ends before this
        returns, so the next change can begin at once."""
        run = self.find(turn, device)
        if run is None or run.over:
            return run
        self._drop(run, "declined")
        until = self._clock() + END_SECONDS
        while not run.over and self._clock() < until:
            self._pause()
            self.find(turn, device)
        if not run.over:
            run.process.end()
            with self._lock:
                self._finish(run, -1)
        return run

    # -- looking at one ------------------------------------------------------------

    def _look(self, run: Run) -> Run:
        """Learn whether it ended, and end one nobody signs any more."""
        if run.over:
            return run
        status = run.process.poll()
        if status is not None:
            self._finish(run, status)
        elif run.dropped == "declined":
            self._drop(run, "declined")  # its request was not filed yet
        elif run.dropped is None and self._clock() - run.began > SIGN_SECONDS and (
                self.asks(run) is not None):
            self._drop(run, "late")
        return run

    def _request(self, run: Run) -> SigningRequest | None:
        return next((request for request in self._desk.open_requests(int(self._clock()))
                     if request.run == run.id), None)

    def _drop(self, run: Run, why: str) -> None:
        run.dropped = why
        request = self._request(run)
        if request is None:
            return
        try:
            self._desk.decline(request.id, None, at=int(self._clock()))
        except SigningRefused:
            run.dropped = None  # it was signed in the same moment: that stands

    def _finish(self, run: Run, status: int) -> None:
        run.ended, run.status = self._clock(), status
        try:
            said = json.loads(run.process.output())
        except ValueError:
            said = None
        run.said = said if isinstance(said, dict) else {}
        self._audit({"event": f"{run.named}-over", "device": run.device,
                     "device_name": run.device_name,
                     **({"row": run.row} if run.row is not None else {}), "run": run.id,
                     "status": status, "written": bool(run.said.get("written")),
                     "request": run.said.get("signed") or run.said.get("request")})
        run.after()

    def _pause(self) -> None:
        if self._sleep is not None:
            self._sleep(LOOK_SECONDS)
        else:
            threading.Event().wait(LOOK_SECONDS)


class Subprocess:
    """A command of its own process, whose answer is kept in a file: a pipe
    nobody reads would hold it up."""

    def __init__(self, argv: Sequence[str], env: Mapping[str, str], cwd: str, out: Any) -> None:
        self._out = out
        self._process = subprocess.Popen(
            list(argv), cwd=cwd, env=dict(env), stdin=subprocess.DEVNULL, stdout=out,
            stderr=subprocess.DEVNULL, start_new_session=True)

    def poll(self) -> int | None:
        return self._process.poll()

    def output(self) -> str:
        self._out.seek(0)
        return self._out.read().decode("utf-8", "replace")

    def end(self) -> None:
        self._process.kill()
        self._process.wait()


# -- what a turn stands for ----------------------------------------------------------------


@dataclass(frozen=True)
class Told:
    """What is said once a change is over (``patterns.rst#domain.value-object``): a
    sentence, where it holds, and what became of each project's part. ``says`` is
    empty where nobody knows why nothing was done."""

    says: str
    holds: str | None = None
    steps: tuple[ChangedStep, ...] = ()


@dataclass(frozen=True)
class Offered:
    """A change as it was shown (``patterns.rst#domain.value-object``). The run it
    begins is the Command."""

    argv: tuple[str, ...]
    #: Whether it needs the passkey.
    locked: bool
    #: What its runs are called in the audit.
    named: str
    #: Why it is not what was shown any more, in one sentence, or ``None``.
    moved: Callable[[], str | None]
    #: What is said once it is done, and where it was not, out of the command's answer.
    done: Callable[[Mapping[str, Any]], Told]
    failed: Callable[[Mapping[str, Any]], Told]
    #: What its command needs beside its arguments, made right before it starts and put
    #: away once it is over (``SignedRuns.begin``).
    before: Callable[[], None] = lambda: None
    after: Callable[[], None] = lambda: None
    #: What it is of, by its key, where the audit is to say so.
    row: str | None = None


@dataclass(frozen=True)
class Followed:
    """The four routes one feature's turns go by (``patterns.rst#domain.value-object``): the
    yes, how it stands, what the passkey gave, and "Go back".

    ``answer`` makes what they answer, out of how the change stands and the run it is.
    ``gone`` is said of a turn nobody knows any more, whose change may have been made.
    ``unbegun`` is said of a yes whose turn is not known: it began nothing, and only who gives
    one can be told so. ``works`` is said while the command does it, once nothing is waited for.
    """

    apply: Route
    change: Route
    sign: Route
    decline: Route
    answer: Callable[[Change, Run], Any] = lambda change, run: change
    gone: str = NO_TURN
    works: str = WRITING
    unbegun: str = NO_TURN


def turn_of(device: str, digest: str, begun: int, secret: bytes) -> str:
    """The seal of one change from one device."""
    return hmac.new(secret, f"{device}\n{digest}\n{begun}".encode(), hashlib.sha256).hexdigest()


class Turns:
    """The turns of this start of the web agent, and the routes that follow one.

    ``signers`` are the registered ones, of whom those of the page's name may
    sign. ``sign`` checks and keeps a passkey's answer for a page of a name: why
    it does not hold, or ``None``.
    """

    def __init__(self, runs: SignedRuns, signers: Callable[[], Sequence[Signer]],
                 sign: Callable[[RunSignature, str | None], str | None],
                 followed: Followed, secret: bytes = SECRET) -> None:
        self._runs = runs
        self._signers = signers
        self._sign_it = sign
        self._followed = followed
        self._secret = secret
        self._lock = threading.Lock()
        self._offers: dict[str, tuple[str, Offered]] = {}

    # -- for whoever plans -------------------------------------------------------------

    def offer(self, device: str, digest: str, offered: Offered) -> str:
        """Keep what was shown to ``device``, and the turn that begins it."""
        turn = turn_of(device, digest, self._runs.begun(device), self._secret)
        with self._lock:
            self._offers[turn] = (device, offered)
            while len(self._offers) > KEPT:
                self._offers.pop(next(iter(self._offers)))
        return turn

    def signer(self, rp_id: str | None) -> str:
        """Who is asked on a page of this name; empty where nobody can be."""
        return next((signer.name for signer in self._mine(rp_id)), "")

    def signing(self, rp_id: str | None, line: str) -> SigningOffer:
        """Whether a change can be signed on this page now, with the ``line`` that
        makes it at the Mac."""
        why = self._cannot_ask(rp_id)
        return SigningOffer(why is None, why, line)

    def run_of(self, turn: str, device: str) -> Run | None:
        """The run this turn began on this device, for what its command answered and the
        change does not say; ``None`` where it began none, or it is not remembered."""
        return self._runs.find(turn, device)

    # -- the routes --------------------------------------------------------------------

    def endpoints(self) -> tuple[Endpoint, ...]:
        by = self._followed
        return (Endpoint(by.apply, self._apply), Endpoint(by.change, self._change),
                Endpoint(by.sign, self._sign), Endpoint(by.decline, self._decline))

    def _apply(self, call: Call) -> Answer:
        turn, device = call.request.turn, call.device.id
        run = self._runs.find(turn, device)
        if run is not None:
            return self._answered(run, call)
        with self._lock:
            whose, offered = self._offers.get(turn, (None, None))
        if offered is None or whose != device:
            return Refused(HTTPStatus.NOT_FOUND, self._followed.unbegun)
        why = (self._cannot_ask(call.rp_id) if offered.locked else None) or offered.moved()
        if why is not None:
            return Refused(HTTPStatus.CONFLICT, why)
        try:
            run = self._runs.begin(turn, device, offered.argv, offered, named=offered.named,
                                   before=offered.before, after=offered.after,
                                   device_name=call.device.name, row=offered.row)
        except Busy as exc:
            return Refused(HTTPStatus.CONFLICT, str(exc))
        return self._answered(run, call)

    def _change(self, call: Call) -> Answer:
        return self._how(self._runs.find(call.query.get("turn", ""), call.device.id), call)

    def _sign(self, call: Call) -> Answer:
        sent = call.request
        run = self._runs.for_request(sent.request, call.device.id)
        if run is None:
            return Refused(HTTPStatus.CONFLICT, NO_REQUEST)
        why = self._sign_it(sent, call.rp_id)
        if why is not None:
            return Refused(HTTPStatus.CONFLICT, why)
        return self._answered(run, call)

    def _decline(self, call: Call) -> Answer:
        return self._how(self._runs.back(call.request.turn, call.device.id), call)

    # -- how it stands -----------------------------------------------------------------

    def _how(self, run: Run | None, call: Call) -> Answer:
        return (Refused(HTTPStatus.NOT_FOUND, self._followed.gone) if run is None
                else self._answered(run, call))

    def _answered(self, run: Run, call: Call) -> Answer:
        return Data(self._followed.answer(self._told(run, call.rp_id), run))

    def _told(self, run: Run, rp_id: str | None) -> Change:
        offered: Offered = run.about
        if not run.over:
            return self._under_way(run, offered, rp_id)
        if run.said.get("written"):
            told = offered.done(run.said)
            return Change(run.turn, "done", None, told.says, told.holds, told.steps)
        told = offered.failed(run.said)
        said = _DROPPED.get(run.dropped or "") or told.says or FAILED
        return Change(run.turn, "not_done", None,
                      said if said.endswith((".", "!", "?")) else f"{said}.", None, told.steps)

    def _under_way(self, run: Run, offered: Offered, rp_id: str | None) -> Change:
        request = self._runs.asks(run)
        if request is None:
            waits = offered.locked and not self._runs.signed(run)
            return Change(run.turn, "working", None, PREPARING if waits else self._followed.works, None, ())
        keys = {signer.key_id for signer in self._mine(rp_id)}
        return Change(run.turn, "asks", SettingAsk(
            request.id, b64url(request.challenge()),
            tuple(key for key in request.keys if key in keys), request.rp_id), WAITS, None, ())

    # -- who may sign ------------------------------------------------------------------

    def _mine(self, rp_id: str | None) -> list[Signer]:
        return [signer for signer in self._signers() if signer.rp_id == rp_id]

    def _cannot_ask(self, rp_id: str | None) -> str | None:
        """Why no passkey can be asked on this page, or ``None``."""
        if rp_id is None:
            return NO_SECURE
        return None if self._mine(rp_id) else NO_PASSKEY
