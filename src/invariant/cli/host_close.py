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
which host to end. Since ADR-038 increment 1 the closer no longer runs a
detached mode of its own: :meth:`LandingCloser.schedule` starts the hand-over
(``cli/session_next``, through :meth:`DetachedCloser.hand_over`), which
launches the successor and, once it is bound, asks :func:`end_landed_window`
to end this window the way a handoff's closer does: the window's attention
record read against the landing's prompt stamp, the same ``claude`` (pid,
start, tty), then the end, forced once every guard holds (ADR-042 D2): the
SIGTERM, then SIGKILL after ``force_after`` seconds, the bound the
composition root reads from ``oracle.chain.kill_after``. The background
ledger, the carrier and the turn decide nothing, and nothing here launches a
successor. Every doubt keeps the window open.

The oracle's reaper (ADR-042 D5, increment 6) ends a window the same way:
:class:`ReapEnder` is its ``WindowEnder``, :func:`end_landed_window` behind
a check that the pid is still the Claude the scan saw.

The tab of a window invariant launched closes itself (D16): the seams carry
``terminal_tabs.self_closing``, which ``end_then_close_tab`` reads before the
signal, and the tab close is Terminal.app's port's fallback close.
"""

from __future__ import annotations

import os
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
from ..hosts import terminal_tabs
from ..hosts.claude_code import HOST_KIND as CLAUDE_CODE
from ..oracle.attention import AttentionStore
from ..oracle.closehost import HostSeams, end_then_close_tab, send_sigkill, send_sigterm
from ..oracle.scan import pid_exists

#: The module the detached hand-over runs (ADR-038 D1).
HAND_OVER_MODULE = "invariant.cli.session_next"


def claude_code_seams() -> HostSeams:
    """Claude Code's facts and effects for ending a window: the real ones.

    Its per-process records and ``ps`` through ``ClaudeCodeProbe``, ``kill
    0``, SIGTERM, SIGKILL for the forced end (ADR-042 D2), the parent chain
    that says whether Terminal owns the window, whether the window closes
    itself (``INVARIANT_TAB``, ADR-031 D16), and Terminal.app's port's close
    by tty. The suite never signals through these outside a child process
    whose ``ps``, ``osascript`` and signals it fakes.
    """
    probe = launch.ClaudeCodeProbe()
    return HostSeams(
        records=probe.host_processes,
        facts=probe.process_facts,
        alive=pid_exists,
        terminate=send_sigterm,
        in_terminal=launch.runs_in_terminal_app,
        close_tab=terminal_tabs.TerminalAppTabs().close,
        self_closing=terminal_tabs.self_closing,
        kill=send_sigkill,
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


# -- the landing closer (ADR-031 D4, D5; ADR-038 D1, D6) ----------------------------

USERS, ONGOING, UNREAD, ENDED, FAILED = session_records.LANDING_OUTCOMES[:5]


class HandOverOrdering(Protocol):
    """What the detached start needs of a hand-over's order: its argv
    (``cli/session_next.HandOverOrder``)."""

    def argv(self) -> list[str]: ...


class LandingStarter(Protocol):
    """What a landing closer needs of the process starter: the name ``ps``
    gives a pid, and starting the detached hand-over. ``DetachedCloser`` is
    the real one; the suite replaces it through ``_handoff_closer``."""

    def process_name(self, pid: int) -> str | None: ...

    def hand_over(self, order: HandOverOrdering) -> None: ...


class LandingCloser(Protocol):
    """One host kind's way of ending the window a final landing ran in.

    The strategy ``session teardown`` and ``session next`` are handed for
    the ``host.kind`` (``patterns.rst#gof.strategy``): which process is the
    landing's host, or why none is, and starting the hand-over that ends it
    once its successor runs (ADR-038 D1).
    """

    def host_to_end(self, host_id: str, recorded_pid: int | None) -> tuple[int | None, str]:
        """``(pid, "")`` for the host to end, or ``(None, why not)``."""
        ...

    def schedule(self, order: HandOverOrdering) -> None: ...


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

    def schedule(self, order: HandOverOrdering) -> None:
        self.starter.hand_over(order)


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
class WindowSeams:
    """What ending a landed window reads and does. All injected; the suite passes fakes.

    ``host`` is close-host's own (``ps``, liveness, the end); ``attention``
    reads a host's attention record as a document, ``None`` when there is
    none, raising when it cannot be read.
    """

    host: HostSeams
    attention: Callable[[str], dict | None]


def _prompts(record: Mapping[str, Any]) -> int:
    count = record.get("prompts")
    return count if isinstance(count, int) and not isinstance(count, bool) else 0


def _same(before: Any, after: Any) -> bool:
    return (after is not None and after.is_host and after.start == before.start
            and after.tty == before.tty)


def end_landed_window(pid: int, host_id: str | None, prompts: int | None,
                      seams: WindowSeams,
                      force_after: float | None = None) -> tuple[str, list[str]]:
    """End a landed window once its successor runs: ``(outcome, lines)`` (ADR-038 D6).

    The guard of ADR-031 D15, asked once the hand-over's successor is bound:
    ``ps`` describes the pid; no host or a ``null`` prompt stamp is
    ``unread``; the window's attention record, read once, missing or
    unreadable, is ``unread``, and a prompt above the stamp is ``users``.
    Otherwise the count is read again, the process must still be the same
    ``claude`` (pid, start, tty), and :func:`end_then_close_tab` ends it,
    forced after ``force_after`` seconds when given (ADR-042 D2): ``ended``,
    or ``failed`` when anything moved or the end raised.
    """
    before = seams.host.facts(pid)
    if before is None or not before.is_host:
        return FAILED, [f"process {pid} is not Claude; nothing was ended"]
    if not host_id or prompts is None:
        return UNREAD, ["the landing's stamp cannot be read; the window stays open"]
    settled = _look(seams, host_id, prompts)
    if settled is not None:
        return settled
    return _end(pid, seams, host_id, prompts, before, force_after)


def _look(seams: WindowSeams, host_id: str, prompts: int) -> tuple[str, list[str]] | None:
    """One read of the window's attention record: ``None`` when it settles
    nothing, else the outcome (``unread``, or ``users`` on a prompt above the
    stamp)."""
    try:
        record = seams.attention(host_id)
    except Exception as exc:  # noqa: BLE001 - an unreadable record is a doubt
        return UNREAD, [f"the window's attention record cannot be read ({exc})"]
    if record is None:
        return UNREAD, ["the window has no attention record; the window stays open"]
    if _prompts(record) > prompts:
        return USERS, ["the person typed in the window after the landing; it is theirs"]
    return None


def _end(pid: int, seams: WindowSeams, host_id: str, prompts: int,
         before: Any, force_after: float | None) -> tuple[str, list[str]]:
    """The last checks, then the end: the count again, the process still there
    and the same, the signal, forced after ``force_after`` when given."""
    settled = _look(seams, host_id, prompts)
    if settled is not None:
        return settled
    if not seams.host.alive(pid):
        return FAILED, [f"process {pid} has gone; nothing was ended"]
    after = seams.host.facts(pid)
    if not _same(before, after):
        return FAILED, [f"process {pid} is not the same Claude any more; nothing was ended"]
    try:
        return ENDED, end_then_close_tab(pid, after.tty, seams.host, force_after=force_after)
    except Exception as exc:  # noqa: BLE001 - whatever the end raised, it failed
        return FAILED, [str(exc)]


def attention_reader(state_root: str | Path) -> Callable[[str], dict | None]:
    """A host's attention record under ``state_root`` as a document, ``None``
    when there is none, raising when it cannot be read: ``WindowSeams.attention``."""
    attention = AttentionStore(JsonStore(Path(state_root)))

    def read_attention(host_id: str) -> dict | None:
        record = attention.read(host_id)
        return record.to_dict() if record is not None else None

    return read_attention


def window_seams(state_root: str | Path) -> WindowSeams:
    """The real seams for ending a landed window: Claude Code's host seams and
    the attention records under ``state_root``."""
    return WindowSeams(host=claude_code_seams(), attention=attention_reader(state_root))


class ReapEnder:
    """The oracle reaper's ``WindowEnder`` (ADR-042 D5, increment 6).

    The adapter (``patterns.rst#gof.adapter``) of :func:`end_landed_window`
    to the reaper's port: ``ps`` is asked first that the pid is still the
    Claude the scan saw (its start and tty), then the landed window's own
    end runs over ``host``, the seams the CLI hands it, and the attention
    records under the window's state root: the stamp read again, the same
    ``claude``, SIGTERM, then SIGKILL after ``force_after`` seconds. Every
    doubt keeps the window, as the hand-over's end keeps it.
    """

    def __init__(self, host: HostSeams,
                 attention: Callable[[str], Callable[[str], dict | None]] = attention_reader
                 ) -> None:
        self.host = host
        self.attention = attention

    def end(self, window: Any, prompts: int, force_after: float) -> tuple[str, list[str]]:
        """End ``window``'s Claude, guarded by ``prompts``: ``(outcome, lines)``."""
        facts = self.host.facts(window.pid)
        if (facts is None or not facts.is_host or facts.start != window.start
                or facts.tty != window.tty):
            return FAILED, [(f"process {window.pid} is not the Claude the scan saw; "
                             f"nothing was ended")]
        seams = WindowSeams(host=self.host, attention=self.attention(window.project))
        return end_landed_window(window.pid, window.host, prompts, seams,
                                 force_after=force_after)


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

    def hand_over(self, order: HandOverOrdering) -> None:
        """Start the hand-over for ``order``, detached (ADR-038 D1)."""
        self._start(order.argv(), module=HAND_OVER_MODULE)

    @staticmethod
    def _start(args: list[str], module: str = __name__) -> None:
        subprocess.Popen(
            [sys.executable, "-m", module, *args],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


def main(argv: list[str] | None = None,
         seams: Callable[[], HostSeams] = claude_code_seams) -> int:
    """The detached closer: ``<pid> <delay>``. Prints what it did; nobody reads it.

    Anything but two non-negative numbers, a pid above 0, is refused before
    anything is read or signalled.
    """
    args = sys.argv[1:] if argv is None else argv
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
