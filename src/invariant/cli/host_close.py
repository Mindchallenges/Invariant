"""Ending a Claude window: Claude Code's seams, and the handoff's detached closer.

Two commands end a Claude window, and both end it one way,
:func:`~invariant.oracle.closehost.end_then_close_tab`: one SIGTERM, a
bounded wait, and only once Claude has gone, only on a tty and only under
Terminal.app, the tab closed when nothing but its shell is left, asked again
while it settles. ``oracle close-host`` (IDEA_027 increment 6) reaches it
after checking a leftover window again; ``session handoff`` (IDEA_009,
BUG_100) reaches it for the host that ran the handoff, once its successor is
alive.

The oracle may not import ``hosts/`` and ``hosts/`` may not import the
oracle, so the join lives here, in the CLI layer: :func:`claude_code_seams`
is the one place Claude Code's process facts and effects are put into
:class:`~invariant.oracle.closehost.HostSeams`. The handoff's closer cannot
run in the command that schedules it, which returns at once so its output is
shown; :class:`DetachedCloser` starts this module as a process of its own,
in a session of its own, and :func:`main` is that process.

A final landing ends its window too (ADR-031 D4, D5, increment 1): ``session
teardown`` asks the host kind's :class:`LandingCloser` (``LANDING_CLOSERS``)
which host to end, and starts this module in its landing mode with a
:class:`LandingOrder`. :func:`watch_landing` waits for the landing's own work
to end, judges the window with ``signals.turn_state`` over its attention and
per-process records, ends the same ``claude`` only when nothing else is open
and nobody typed since the landing, and :func:`end_landed_host` writes the
one outcome through ``domains/session``. Every doubt keeps the window open.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from ..core.errors import InvariantError
from ..core.store import JsonStore
from ..domains import session as session_records
from ..hosts import claude_code_launch as launch
from ..hosts.claude_code import HOST_KIND as CLAUDE_CODE
from ..oracle import signals
from ..oracle.attention import AttentionStore
from ..oracle.closehost import HostSeams, end_then_close_tab, send_sigterm
from ..oracle.scan import HostView, pid_exists


def claude_code_seams() -> HostSeams:
    """Claude Code's facts and effects for ending a window: the real ones.

    Its per-process records and ``ps`` through ``ClaudeCodeProbe``, ``kill
    0``, SIGTERM, the parent chain that says whether Terminal owns the window,
    and the AppleScript that closes its tab. The suite never calls this
    outside a child process whose ``ps``, ``osascript`` and signals it fakes.
    """
    probe = launch.ClaudeCodeProbe()
    return HostSeams(
        records=probe.host_processes,
        facts=probe.process_facts,
        alive=pid_exists,
        terminate=send_sigterm,
        in_terminal=launch.runs_in_terminal_app,
        close_tab=launch.TerminalTabCloser().close,
    )


def end_handed_off_host(pid: int, delay: float, seams: HostSeams,
                        sleep: Callable[[float], None] = time.sleep) -> list[str]:
    """Wait ``delay`` seconds, then end the Claude that ran a handoff, and its tab.

    ``ps`` describes the pid at once, while the handoff that scheduled this has
    just seen it as ``claude``, and again after the wait. Only the same
    process is ended: still ``claude``, started at the same moment, on the
    same terminal. A pid reused in the meantime, or one ``ps`` cannot
    describe, is left alone and nothing is signalled. The rest is
    :func:`end_then_close_tab`, the panel's Close's own rules.
    """
    before = seams.facts(pid)
    sleep(delay)
    after = seams.facts(pid)
    if before is None or after is None or not (before.is_host and after.is_host):
        return [f"left process {pid} alone: it is not Claude any more"]
    if after.start != before.start or after.tty != before.tty:
        return [f"left process {pid} alone: it is another process than the one handed off"]
    return end_then_close_tab(pid, after.tty, seams)


class HostCloser(Protocol):
    """The seam that ends the launching host. A test passes an inert recorder."""

    def process_name(self, pid: int) -> str | None: ...

    def close(self, pid: int, delay: int) -> None: ...


# -- the landing closer (ADR-031 D4, D5) ------------------------------------------

#: Seconds between two looks at a landed window once the first look is over.
LOOK_SECONDS = 5

#: The words the landing mode takes, and what each argument is.
LANDING_MODE = "landing"
_LANDING_USAGE = "usage: host_close landing <pid> <state root> <session> <prompts|-> <wait>"
_SESSION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_UNREAD = "-"

USERS, ONGOING, UNREAD, ENDED, FAILED = session_records.LANDING_OUTCOMES


@dataclass(frozen=True)
class LandingOrder:
    """What ``session teardown`` hands the detached landing closer (ADR-031 D4).

    A value (``patterns.rst#domain.value-object``): the pid to end, the
    session and its state root, the prompt stamp (``None`` when it could not
    be read) and the wait in seconds. It travels as argv, so it is checked
    again when it is read back.
    """

    pid: int
    session_id: str
    state_root: str
    prompts: int | None
    wait: int

    def argv(self) -> list[str]:
        return [LANDING_MODE, str(int(self.pid)), self.state_root, self.session_id,
                _UNREAD if self.prompts is None else str(int(self.prompts)),
                str(int(self.wait))]

    @classmethod
    def from_argv(cls, args: list[str]) -> LandingOrder:
        """The order the arguments after ``landing`` name; ``ValueError`` when malformed."""
        if len(args) != 5:
            raise ValueError("a landing order is five arguments")
        pid, root, session, prompts, wait = args
        if not pid.isdigit() or int(pid) <= 0:
            raise ValueError(f"{pid!r} is not a process id")
        if not root:
            raise ValueError("no state root")
        if not _SESSION_ID.match(session):
            raise ValueError(f"{session!r} is not a session id")
        if prompts != _UNREAD and not prompts.isdigit():
            raise ValueError(f"{prompts!r} is not a prompt count")
        if not wait.isdigit() or int(wait) <= 0:
            raise ValueError(f"{wait!r} is not a wait in seconds")
        return cls(pid=int(pid), session_id=session, state_root=root,
                   prompts=None if prompts == _UNREAD else int(prompts), wait=int(wait))


class LandingStarter(Protocol):
    """What a landing closer needs of the process starter: the name ``ps``
    gives a pid, and starting the detached landing mode. ``DetachedCloser``
    is the real one; the suite replaces it through ``_handoff_closer``."""

    def process_name(self, pid: int) -> str | None: ...

    def close_landing(self, order: LandingOrder) -> None: ...


class LandingCloser(Protocol):
    """One host kind's way of ending the window a final landing ran in.

    The strategy ``session teardown`` is handed for its ``host.kind``
    (``patterns.rst#gof.strategy``): which process is the landing's host,
    or why none is, and starting the closer that ends it.
    """

    def host_to_end(self, host_id: str, recorded_pid: int | None) -> tuple[int | None, str]:
        """``(pid, "")`` for the host to end, or ``(None, why not)``."""
        ...

    def schedule(self, order: LandingOrder) -> None: ...


class ClaudeCodeLandingCloser:
    """Claude Code's landing closer: the process ``CLAUDE_PID`` names (D4).

    Accepted only when ``ps`` names it ``claude`` and it is the landing's own
    host: Claude Code's per-process record for the pid names that host
    session, or, with no record naming the pid, the host's own attention
    record does (its hooks wrote it from ``CLAUDE_PID``). A subagent's shell
    call carries its window's ``CLAUDE_PID``, so a reviewer's teardown names
    the window that ran it.
    """

    def __init__(self, starter: LandingStarter, environ: Mapping[str, str] | None = None,
                 records: Callable[[], list[Any]] | None = None) -> None:
        self.starter = starter
        self.environ = environ if environ is not None else os.environ
        self.records = records if records is not None else self._probe_records

    @staticmethod
    def _probe_records() -> list[Any]:
        return launch.ClaudeCodeProbe().host_processes()

    def host_to_end(self, host_id: str, recorded_pid: int | None) -> tuple[int | None, str]:
        pid = launch.host_pid(self.environ)
        if pid is None:
            raw = (self.environ.get(launch.HOST_PID_ENV) or "").strip()
            why = (f"{launch.HOST_PID_ENV} is not set" if not raw
                   else f"{launch.HOST_PID_ENV}={raw!r} names no process")
            return None, why
        name = self.starter.process_name(pid)
        if not launch.is_claude_process_name(name):
            return None, (f"{launch.HOST_PID_ENV} {pid} names {name or 'no running process'}, "
                          f"not claude")
        try:
            owners = {r.session_id for r in self.records() if r.pid == pid}
        except Exception:  # noqa: BLE001 - an unreadable source names nobody
            owners = set()
        if owners:
            if owners == {host_id}:
                return pid, ""
            return None, f"process {pid} is another Claude session's window"
        if recorded_pid == pid:
            return pid, ""
        return None, f"nothing names process {pid} as this session's window"

    def schedule(self, order: LandingOrder) -> None:
        self.starter.close_landing(order)


#: The landing closer of each host kind, by ``host.kind``. A host kind with no
#: entry has no closer, and its final landings record ``no_closer``.
LANDING_CLOSERS: dict[str, Callable[[LandingStarter], LandingCloser]] = {
    CLAUDE_CODE: ClaudeCodeLandingCloser,
}


def landing_closer(kind: str | None, starter: LandingStarter) -> LandingCloser | None:
    """``kind``'s landing closer over ``starter``, or ``None`` when it has none."""
    factory = LANDING_CLOSERS.get(kind or "")
    return factory(starter) if factory is not None else None


@dataclass
class LandingSeams:
    """What the landing mode reads and writes. All injected; the suite passes fakes.

    ``host`` is close-host's own (``ps``, liveness, the per-process records,
    the end); ``landing`` reads the record's final landing afresh;
    ``attention`` reads a host's attention record as a document, ``None``
    when there is none, raising when it cannot be read; ``write`` records the
    outcome; ``wall`` is the clock ``turn_state`` is asked at.
    """

    host: HostSeams
    landing: Callable[[], dict | None]
    attention: Callable[[str], dict | None]
    write: Callable[[str], None]
    wall: Callable[[], float] = time.time


def _ledger(record: Mapping[str, Any]) -> set[str]:
    background = record.get("background")
    return set(background) if isinstance(background, dict) else set()


def _prompts(record: Mapping[str, Any]) -> int:
    count = record.get("prompts")
    return count if isinstance(count, int) and not isinstance(count, bool) else 0


def _own_task(carrier: Any, stamped: set[str]) -> tuple[bool, str | None]:
    """Whether the carrier is known, and the stamped entry it names (D5).

    ``main`` is known and names none; a task whose entry the stamp holds is
    known and names it; anything else, ``null`` included, is unknown.
    """
    kind = carrier.get("kind") if isinstance(carrier, dict) else None
    if kind == session_records.CARRIER_MAIN:
        return True, None
    task = carrier.get("id") if isinstance(carrier, dict) else None
    if kind == session_records.CARRIER_TASK and task in stamped:
        return True, task
    return False, None


def _status(seams: HostSeams, pid: int, host_id: str) -> str | None:
    """Claude Code's own word for the pid, when its per-process record names it."""
    try:
        records = list(seams.records())
    except Exception:  # noqa: BLE001 - no status is the attention record's turn
        return None
    return next((r.status for r in records if r.pid == pid and r.session_id == host_id), None)


def _same(before: Any, after: Any) -> bool:
    return (after is not None and after.is_host and after.start == before.start
            and after.tty == before.tty)


def watch_landing(order: LandingOrder, seams: LandingSeams) -> tuple[str, list[str]]:
    """Watch the landed window until one outcome is known: ``(outcome, lines)``.

    D5's table. The first look is ``CLOSE_DELAY_SECONDS`` after the start,
    once the host's hook has written the carrier; then one every
    :data:`LOOK_SECONDS` until ``wait`` has passed. Nothing is ended but the
    same ``claude``, idle, with nothing else open and no prompt since the
    landing, read again just before the signal.
    """
    host = seams.host
    before = host.facts(order.pid)
    if before is None or not before.is_host:
        return FAILED, [f"process {order.pid} is not Claude; nothing was ended"]
    began = host.monotonic()
    deadline = began + max(order.wait, launch.CLOSE_DELAY_SECONDS)
    host.sleep(launch.CLOSE_DELAY_SECONDS)
    landing = seams.landing()
    host_id = landing.get("host") if landing else None
    stamp = landing.get("background") if landing else None
    if (not host_id or order.prompts is None or landing.get("prompts") is None
            or not isinstance(stamp, list)):
        return UNREAD, ["the landing's stamp cannot be read; the window stays open"]
    stamped = set(stamp)
    known, own = _own_task(landing.get("carrier"), stamped)
    other = stamped - {own} if known else stamped
    if other:
        return ONGOING, [(f"other work was open at the landing "
                          f"({', '.join(sorted(other))}); the window stays open")]
    while True:
        record, settled = _look(seams, host_id, order.prompts)
        if settled is not None:
            return settled
        if not host.alive(order.pid):
            return FAILED, [f"process {order.pid} has gone; nothing was ended"]
        ledger = _ledger(record)
        view = HostView(host_session_id=host_id, pid=order.pid, alive=True,
                        attention=dict(record), status=_status(host, order.pid, host_id))
        state = signals.turn_state(view, None, seams.wall())
        if own is None or own not in ledger:
            if ledger - stamped or state == signals.TURN_WAITING:
                return ONGOING, ["other work began after the landing; the window stays open"]
            if state == signals.TURN_IDLE:
                return _end(order, seams, host_id, before)
        if host.monotonic() >= deadline:
            return ONGOING, ["the landing's own work was not over in time; the window stays open"]
        host.sleep(LOOK_SECONDS)


def _look(seams: LandingSeams, host_id: str,
          prompts: int) -> tuple[dict | None, tuple[str, list[str]] | None]:
    """One read of the window's attention record: ``(record, None)``, or the
    outcome it settles (``unread``, or ``users`` on a prompt above the stamp)."""
    try:
        record = seams.attention(host_id)
    except Exception as exc:  # noqa: BLE001 - an unreadable record is a doubt
        return None, (UNREAD, [f"the window's attention record cannot be read ({exc})"])
    if record is None:
        return None, (UNREAD, ["the window has no attention record; the window stays open"])
    if _prompts(record) > prompts:
        return None, (USERS, ["the person typed in the window after the landing; it is theirs"])
    return record, None


def _end(order: LandingOrder, seams: LandingSeams, host_id: str,
         before: Any) -> tuple[str, list[str]]:
    """The last checks, then the end: the count again, the same process, the signal."""
    _record, settled = _look(seams, host_id, order.prompts)
    if settled is not None:
        return settled
    after = seams.host.facts(order.pid)
    if not _same(before, after):
        return FAILED, [f"process {order.pid} is not the same Claude any more; nothing was ended"]
    try:
        return ENDED, end_then_close_tab(order.pid, after.tty, seams.host)
    except Exception as exc:  # noqa: BLE001 - whatever the end raised, it failed
        return FAILED, [str(exc)]


def end_landed_host(order: LandingOrder, seams: LandingSeams) -> tuple[str, list[str]]:
    """Watch, then write the one outcome. A write that fails is said, never raised."""
    outcome, lines = watch_landing(order, seams)
    try:
        seams.write(outcome)
    except Exception as exc:  # noqa: BLE001 - nobody reads this process's errors
        lines.append(f"the outcome {outcome} could not be recorded ({exc})")
    return outcome, [*lines, f"landing: {outcome}"]


def landing_seams(order: LandingOrder) -> LandingSeams:
    """The real landing seams for ``order``: Claude Code's host seams, and the
    session record and attention records under its state root."""
    store = JsonStore(Path(order.state_root))
    attention = AttentionStore(store)

    def read_attention(host_id: str) -> dict | None:
        record = attention.read(host_id)
        return record.to_dict() if record is not None else None

    return LandingSeams(
        host=claude_code_seams(),
        landing=lambda: session_records.landing_of(store, order.session_id),
        attention=read_attention,
        write=lambda outcome: session_records.record_landing_outcome(
            store, order.session_id, outcome),
    )


class DetachedCloser:
    """Ends the launching host through this module, run as a detached process.

    The process runs in its own session (``start_new_session``), so it
    outlives this command, is not in the process group the host's tool runner
    tears down when the command returns, and is not on the terminal whose tab
    it closes. It holds none of this command's streams: an inherited stdout
    would keep the host's tool call open until the wait ended, which is the
    output being held back rather than printed first. It is this
    interpreter, so it runs this installation of invariant.
    """

    def process_name(self, pid: int) -> str | None:
        return launch.process_name(pid)

    def close(self, pid: int, delay: int) -> None:
        self._start([str(int(pid)), str(int(delay))])

    def close_landing(self, order: LandingOrder) -> None:
        """Start the landing mode for ``order`` (ADR-031 D4)."""
        self._start(order.argv())

    @staticmethod
    def _start(args: list[str]) -> None:
        subprocess.Popen(
            [sys.executable, "-m", __name__, *args],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


def _landing_main(args: list[str],
                  seams: Callable[[LandingOrder], LandingSeams]) -> int:
    try:
        order = LandingOrder.from_argv(args)
    except ValueError as exc:
        print(f"{_LANDING_USAGE}\n  {exc}", file=sys.stderr)
        return 2
    _outcome, lines = end_landed_host(order, seams(order))
    print("\n".join(lines))
    return 0


def main(argv: list[str] | None = None,
         seams: Callable[[], HostSeams] = claude_code_seams,
         landing: Callable[[LandingOrder], LandingSeams] | None = None) -> int:
    """The detached closer: ``<pid> <delay>``, or ``landing <order>``. Prints what
    it did; nobody reads it.

    Anything but two non-negative numbers, a pid above 0, is refused before
    anything is read or signalled; so is a landing order that does not read.
    """
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == [LANDING_MODE]:
        return _landing_main(args[1:], landing if landing is not None else landing_seams)
    if len(args) != 2 or not all(a.isdigit() for a in args) or int(args[0]) <= 0:
        print("usage: host_close <pid> <delay>", file=sys.stderr)
        return 2
    pid, delay = int(args[0]), int(args[1])
    try:
        lines = end_handed_off_host(pid, delay, seams())
    except InvariantError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
