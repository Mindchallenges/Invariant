"""One ``invariant`` command that may wait for the passkey, begun from the page
(ADR-045 I18).

A change of a setting is written by the command that writes it at the Mac, so
there is one writer. Where it needs the passkey the command files its request
and waits for minutes, which is why it does not run through ``RemoteActions``:
its places are few and meant for commands that end.

The command is told its run's number in its environment and files its request
with it. So the page finds the request that is its own, and nobody is notified
of what they are looking at. **One run at a time for a device.** Whoever does
not sign within three minutes is taken as gone: the request is declined and
the command ends. Each run is written in the audit twice, when it begins and
when it is over, under the name of what it is: a setting, or a passkey removed
(I13). Each feature that begins such runs has its own.

A run is a Command (``patterns.rst#gof.command``).
"""

from __future__ import annotations

import json
import secrets
import subprocess
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from ..core.errors import InvariantError
from ..core.signing import SigningRefused, SigningRequest

#: How long the passkey is waited for, and how long a run is remembered once it
#: is over, so that a page that lost the connection still learns how it ended.
SIGN_SECONDS = 180
REMEMBERED_SECONDS = 900
#: How often a run is looked at, and how long its end is waited for on "Go back".
LOOK_SECONDS = 0.25
END_SECONDS = 10.0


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


#: Starts a command with its environment besides the web agent's own.
Start = Callable[[Sequence[str], Mapping[str, str]], Process]


@dataclass
class Run:
    """One command and how it stands."""

    id: str
    turn: str
    device: str
    began: float
    #: What the page says about the change, for its answers.
    about: Any
    process: Process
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
        #: What the runs are, for the audit's two lines.
        self._named = named
        self._lock = threading.Lock()
        self._runs: dict[str, Run] = {}
        self._begun: dict[str, int] = {}

    def begun(self, device: str) -> int:
        """How many changes this device has begun: part of the next turn's seal."""
        with self._lock:
            return self._begun.get(device, 0)

    def begin(self, turn: str, device: str, argv: Sequence[str], about: Any) -> Run:
        """Start the command ``turn`` stands for, once: the same turn again
        answers with the run it began. :class:`Busy` while another runs."""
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
            self._audit({"event": f"{self._named}-begun", "device": device, "run": run_id,
                         "argv": list(argv)})
            run = Run(run_id, turn, device, now, about,
                      self._start(argv, {self._variable: run_id}))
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
        self._audit({"event": f"{self._named}-over", "device": run.device, "run": run.id,
                     "status": status, "written": bool(run.said.get("written")),
                     "request": run.said.get("signed") or run.said.get("request")})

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
