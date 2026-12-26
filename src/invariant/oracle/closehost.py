"""Close a leftover Claude window: ``invariant oracle close-host`` (IDEA_027 inc 6).

The panel offers "Close…" on a leftover host only when every guard holds
(``recommend``; ADR-009 D7, D15). The command the confirm runs does not take
the page's word for any of it. At the moment it runs it checks again:

* Claude Code's per-process record for the pid still exists, names this host
  session, and carries the start the confirm was made against; or, for a
  window Claude Code keeps no record for, a fresh scan verifies the host's
  attention pid again, at that start (``attention+ps``, BUG_099);
* the pid is alive (``kill 0``), ``ps`` says it is ``claude``, it started at
  that start, and it runs on the terminal the confirm named;
* no live invariant session in any registered project lists the host.

Any mismatch is a plain refusal, and nothing is signalled. Then it asks
Claude to end with ONE SIGTERM and waits up to :data:`GRACE_SECONDS` for the
process to go, or the bound its caller passed, then SIGKILL (below). A
Claude that does not exit is reported, and its window is left as it is. Only once Claude has gone, and
only for a host that ran in macOS's Terminal.app, the tab it ran in is
closed, when nothing but its shell is left there (the window, when that tab
was its only one). Claude's own children share its tty and may outlive it by
a moment, so a tab that answers ``busy`` is asked again every
:data:`TAB_POLL_SECONDS` for up to :data:`TAB_SETTLE_SECONDS` (BUG_098).
Anything else leaves the window open and says why. That ending,
:func:`end_then_close_tab`, is also how ``session handoff`` ends the host that
ran it (BUG_100), behind a check of its own, and how a final landing ends its
window (ADR-031 D15).

The hand-over's end and the page's confirmed Close are forced (ADR-042 D2,
ruling 9): their callers pass ``force_after``, and a Claude still running
that many seconds after the SIGTERM gets SIGKILL, to that one pid, through
:attr:`HostSeams.kill`. Every other caller passes none and keeps the one
SIGTERM above. The bound is the caller's: nothing here reads a setting.

A window invariant launched closes its own tab once its Claude has ended
(ADR-031 D16): its ``claude`` carries ``INVARIANT_TAB=self_closing``, which
:attr:`HostSeams.self_closing` reads before the signal. Such a window gets no
tab close here, and the last line says it closes itself; every other window
keeps the tab close above, the fallback for windows invariant did not launch.
The mark is read for any window on a tty, not only one Terminal owns: a
window in a tmux session ends with its launch file and carries the same mark
(ADR-042 increment 4), so no app is asked to close it.

**A session's own window** (ADR-045 I7, ``close-host --session <id>``) is
closed by the same path. A leftover is closed because no session wants it; a
session's window is one somebody may want, so it is named by its session and
:func:`window_of` says from a fresh scan whether it may go: it is open, its
turn is over, it asks nothing, and Claude Code's own record names its process.
One the chain follows is refused, since the chain would open it again. The
session stays as it is, unfinished.

The last line is one of a fixed set of sentences, and :func:`outcome_word`
names which by its code, so the actions audit log can record what happened
without recording any output.

Every fact and every effect is a seam (:class:`HostSeams`): the record
reader, ``ps``, ``kill 0``, the signal, which app owns the window, and the
AppleScript runner. The oracle may not import ``hosts/``; the CLI joins the
Claude Code ones here (ADR-007 D11), and the suite passes fakes.
"""

from __future__ import annotations

import os
import re
import signal
import time
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from ..core.errors import InvariantError
from .scan import (
    PID_ATTENTION_PS,
    PID_BOTH,
    PID_RECORD,
    ROW_HOST,
    ROW_SESSION,
    HostProcess,
    ProcessFacts,
)
from .signals import TURN_IDLE, WAITING

#: Seconds to wait for Claude to exit after SIGTERM.
GRACE_SECONDS = 10.0

#: How often the exit is looked for while waiting.
POLL_SECONDS = 0.25

#: Seconds to wait for Claude to go after SIGKILL, in the forced end (ADR-042 D2).
KILL_WAIT_SECONDS = 5.0

#: Seconds a tab still ``busy`` after Claude has exited is asked again for:
#: long enough for Claude's own children (``caffeinate``, a language server)
#: to leave the tty after it, short beside :data:`GRACE_SECONDS` (BUG_098).
TAB_SETTLE_SECONDS = 5.0

#: How often a ``busy`` tab is asked again while it settles.
TAB_POLL_SECONDS = 0.5

#: A host session id is a plain name before it reaches any output.
_PLAIN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

#: What the run ended in, by the tab closer's answer. The last line the
#: command prints, which the panel's result sheet shows as what happened.
#: No tab on the tty once Claude has ended is not a window left open: a
#: window invariant launched ends with its Claude, because the typed line
#: replaced its shell (IDEA_035), so ``no_tab`` says nothing was left.
OUTCOMES: dict[str, str] = {
    "closed_tab": "Claude ended, and its Terminal tab closed.",
    "closed_window": "Claude ended, and its Terminal window closed.",
    "no_tab": ("Claude ended, and no Terminal tab is left on {tty}: its window closed "
               "with it, or was already closed."),
    "not_running": ("Claude ended, and no Terminal tab is left on {tty}: its window closed "
                    "with it, or was already closed."),
    "not_allowed": (
        "Claude ended; macOS has not allowed the oracle to control Terminal, so the window "
        "was left open. Allow it in System Settings > Privacy & Security > Automation "
        "(Terminal, under the app that runs the oracle), then close this tab by hand."
    ),
    "self_closing": ("Claude ended; its window closes itself, as a window "
                     "invariant launched does."),
}

#: "Claude ended; the window was left open because …", by the reason.
LEFT_OPEN = "Claude ended; the window was left open because {why}."
_WHY_LEFT = {
    "no_tty": "it has no terminal (it runs over Remote Control or inside an editor)",
    "not_terminal": "it does not run in Terminal (another app, such as VS Code or iTerm, "
                    "owns it)",
    "unknown_app": "invariant could not tell which app owns it",
    "busy": "something else is running in its tab ({detail})",
    "tab_not_closable": "Terminal would not close one tab of several from a script ({detail})",
    "failed": "Terminal could not be asked ({detail})",
}

#: Why a session's window is not closed (:func:`window_of`), as :func:`_refuse` ends it.
_NOT_CLOSED = {
    "unknown": "no live session {session} is known on this Mac",
    "followed": ("a task runs in the window of session {session}, and it would be opened "
                 "again; put the task back on the queue, or say that it is done"),
    "closed": "its window is closed already",
    "untold": "it cannot be told whether its window is still open",
    "asks": "it asks something now; answer it in its window",
    "works": "it works now",
    "unverified": "Claude Code has no record of its process",
}

#: The prefix of every refusal: nothing was signalled or closed.
NOTHING_DONE = "nothing was done: "

DID_NOT_EXIT = (
    "Claude did not exit within {seconds} s of being asked to; nothing else was done. Its "
    "window is still open, and it was not forced."
)

DID_NOT_DIE = (
    "Claude did not exit within {seconds} s of being killed; nothing else was done. Its "
    "window is still open."
)


@dataclass(frozen=True)
class CloseRequest:
    """What the confirm agreed to close, every fact to be checked again."""

    host_id: str
    pid: int
    start: str
    tty: str | None = None


@dataclass
class HostSeams:
    """The host facts and effects closing needs. All injected."""

    #: Claude Code's per-process records, read afresh.
    records: Callable[[], Iterable[HostProcess]]
    #: ``ps`` on one pid: is it ``claude``, its start token, its tty.
    facts: Callable[[int], ProcessFacts | None]
    #: ``kill 0``: whether the pid exists.
    alive: Callable[[int], bool]
    #: Send SIGTERM to the pid.
    terminate: Callable[[int], None]
    #: Whether the pid runs under Terminal.app; ``None`` when unknown.
    in_terminal: Callable[[int], bool | None]
    #: Close the Terminal tab on a tty: ``(code, detail)``.
    close_tab: Callable[[str], tuple[str, str]]
    sleep: Callable[[float], None] = time.sleep
    monotonic: Callable[[], float] = time.monotonic
    #: Whether the pid's window closes its own tab once it has ended (its
    #: environment carries ``INVARIANT_TAB=self_closing``, ADR-031 D16). A
    #: seam set that cannot tell says no, and the tab close stands.
    self_closing: Callable[[int], bool] = lambda pid: False
    #: Send SIGKILL to the pid, the forced end's last step (ADR-042 D2). A
    #: seam set without one cannot force, and keeps the one SIGTERM.
    kill: Callable[[int], None] | None = None


def send_sigterm(pid: int) -> None:
    """SIGTERM to one process. Never 0, a negative pid or a bool, which name a group."""
    _signal_one(pid, signal.SIGTERM)


def send_sigkill(pid: int) -> None:
    """SIGKILL to one process, the forced end's (ADR-042 D2). Never a group."""
    _signal_one(pid, signal.SIGKILL)


def _signal_one(pid: int, sig: signal.Signals) -> None:
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        raise ValueError(f"not a single process: {pid!r}")
    os.kill(pid, sig)


def window_of(row: Mapping[str, Any]) -> CloseRequest | str:
    """The open window of the session a scan's ``row`` is of, or which of
    :data:`_NOT_CLOSED` keeps it (ADR-045 I7)."""
    host = next((h for h in row.get("hosts") or () if h.get("current")), None)
    if host is None or host.get("alive") is False:
        return "closed"
    if host.get("alive") is not True:
        return "untold"
    if any(s.get("kind") == WAITING for s in row.get("signals") or ()):
        return "asks"
    if row.get("turn_state") != TURN_IDLE:
        return "works"
    pid, start = host.get("pid"), host.get("process_start")
    if host.get("pid_source") not in (PID_RECORD, PID_BOTH) or not pid or not start:
        return "unverified"
    return CloseRequest(host["host_session_id"], pid, start, host.get("tty"))


def close_session(document: Mapping[str, Any], session: str, seams: HostSeams,
                  followed: Collection[str] = (),
                  force_after: float | None = None) -> list[str]:
    """End the Claude of live session ``session``, then close its tab: the lines to
    print (ADR-045 I7).

    ``document`` is a fresh :func:`~invariant.oracle.recommend.assess` of every
    registered project, ``followed`` the sessions the chain follows. Everything
    :func:`close_host` checks is checked, and another live session that lists
    the window refuses it.
    """
    rows = [row for project in document.get("projects", []) for row in project.get("rows", [])
            if row.get("kind") == ROW_SESSION and row.get("session_id") == session]
    window = ("followed" if session in followed else window_of(rows[0]) if len(rows) == 1
              else "unknown")
    if isinstance(window, str):
        raise _refuse(_NOT_CLOSED[window].format(session=session))
    return close_host(window, seams,
                      lambda: binding_refusal(document, window.host_id, besides=session),
                      force_after=force_after)


def binding_refusal(document: Mapping[str, Any], host_id: str,
                    besides: str | None = None) -> str | None:
    """Why ``host_id`` may not be closed: a live session somewhere lists it,
    other than the one ``besides`` names, whose window it is.

    ``document`` is a fresh :func:`~invariant.oracle.recommend.assess` of
    every registered project. Its session rows are the live sessions, and
    each lists every host it has had; any of them is one that may still be
    wanted, including BUG_040's host working on another repository's session.
    """
    for project in document.get("projects", []):
        for row in project.get("rows", []):
            if row.get("kind") != ROW_SESSION or (
                    besides is not None and row.get("session_id") == besides):
                continue
            if any(h.get("host_session_id") == host_id for h in row.get("hosts") or []):
                name = row.get("project_name") or (project.get("project") or {}).get("name")
                session = str(row.get("session_id") or "")[:8]
                return (f"a live invariant session uses this Claude window now ({name}, "
                        f"session {session})")
    return None


def attention_refusal(document: Mapping[str, Any], host_id: str, pid: int,
                      start: str) -> str | None:
    """Why no record is needed to close ``host_id`` on ``pid``, or why it is.

    ``document`` is a fresh :func:`~invariant.oracle.recommend.assess`. With
    no per-process record for the pid, the scan's own verification stands in
    for it (BUG_099): the host's orphan row must name this pid, verified by
    the process table (``attention+ps``), at the start the confirm showed.
    ``None`` when it does; else the refusal.
    """
    for project in document.get("projects", []):
        for row in project.get("rows", []):
            if row.get("kind") != ROW_HOST:
                continue
            host = (row.get("hosts") or [{}])[0]
            if host.get("host_session_id") != host_id:
                continue
            if (host.get("pid") == pid and host.get("pid_source") == PID_ATTENTION_PS
                    and host.get("process_start") == start):
                return None
            return (f"Claude Code has no record of process {pid}, and the window's own "
                    f"record no longer verifies it as this Claude")
    return f"Claude Code has no record of process {pid}, and nothing else names it any more"


def _refuse(why: str) -> InvariantError:
    return InvariantError(NOTHING_DONE + why)


def _check(request: CloseRequest, seams: HostSeams, bound: Callable[[], str | None],
           vouched: Callable[[], str | None] | None) -> None:
    """Every guard, again, at the moment of the close. Raises on the first that fails."""
    pid = request.pid
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        raise _refuse(f"a process id must be a positive number, not {pid!r}")
    if not _PLAIN.fullmatch(request.host_id or ""):
        raise _refuse(f"{request.host_id!r} is not a host id")
    try:
        records = [r for r in seams.records() if r.pid == pid]
    except Exception as exc:  # an unreadable source is a refusal, never a guess
        raise _refuse(f"Claude Code's per-process records cannot be read ({exc})") from exc
    if records:
        record = records[0]
        if record.session_id != request.host_id:
            raise _refuse(f"process {pid} now belongs to another Claude session")
        if record.start != request.start:
            raise _refuse(f"process {pid} is a newer process than the Claude window confirmed")
    else:
        why = (vouched() if vouched is not None
               else f"Claude Code has no record of process {pid} any more")
        if why:
            raise _refuse(why)
    if not seams.alive(pid):
        raise _refuse(f"process {pid} has already exited")
    facts = seams.facts(pid)
    if facts is None:
        raise _refuse(f"the process table cannot describe process {pid}")
    if not facts.is_host:
        raise _refuse(f"process {pid} is not Claude any more")
    if facts.start != request.start:
        raise _refuse(f"process {pid} started at another time than the Claude window "
                      f"confirmed, so it is another process")
    if facts.tty != request.tty:
        raise _refuse(f"process {pid} runs on another terminal than the one confirmed")
    why = bound()
    if why:
        raise _refuse(why)


def _wait_for_exit(pid: int, seams: HostSeams, seconds: float = GRACE_SECONDS) -> bool:
    deadline = seams.monotonic() + seconds
    while True:
        if not seams.alive(pid):
            return True
        if seams.monotonic() >= deadline:
            return False
        seams.sleep(POLL_SECONDS)


def _settled_close(tty: str, seams: HostSeams) -> tuple[str, str]:
    """Ask Terminal to close the tab, again while it is ``busy``, up to the bound.

    Only ``busy`` is asked again: every other answer is final. The script
    itself still closes only a tab where nothing but the login shell is left.
    """
    deadline = seams.monotonic() + TAB_SETTLE_SECONDS
    while True:
        code, detail = seams.close_tab(tty)
        if code != "busy" or seams.monotonic() >= deadline:
            return code, detail
        seams.sleep(TAB_POLL_SECONDS)


def _tab_outcome(tty: str | None, app: bool | None, seams: HostSeams) -> str:
    """The last line: the tab closed, or why the window was left open."""
    if not tty:
        return LEFT_OPEN.format(why=_WHY_LEFT["no_tty"])
    if app is not True:
        return LEFT_OPEN.format(why=_WHY_LEFT["not_terminal" if app is False else "unknown_app"])
    code, detail = _settled_close(tty, seams)
    if code in OUTCOMES:
        return OUTCOMES[code].format(tty=tty)
    reason = _WHY_LEFT.get(code, _WHY_LEFT["failed"])
    why = reason.format(detail=detail or code, tty=tty)
    return LEFT_OPEN.format(why=why)


def outcome_word(line: str | None) -> str | None:
    """The code of the outcome ``line`` says, from :data:`OUTCOMES` and the left-open reasons.

    ``None`` for a line that is not one of them. Only the fixed words before a
    reason's detail are compared, so the detail (process names, an error) is
    never part of the answer. ``not_running`` reads as ``no_tab``: both say
    the same sentence. A line that was cut for its length ends in "…" and is known
    by what is left, where that begins one sentence and no other (ADR-045 I26B).
    """
    if not line:
        return None
    sentences = [*OUTCOMES.items(),
                 *((code, LEFT_OPEN.format(why=reason)) for code, reason in _WHY_LEFT.items())]
    for code, sentence in sentences:
        fixed, placeholder, _ = sentence.partition("{")
        if line == sentence or (placeholder and line.startswith(fixed)):
            return code
    begun = [code for code, sentence in sentences
             if line.endswith("…") and sentence.startswith(line[:-1])]
    return begun[0] if len(begun) == 1 else None


def close_host(request: CloseRequest, seams: HostSeams,
               bound: Callable[[], str | None],
               vouched: Callable[[], str | None] | None = None,
               force_after: float | None = None) -> list[str]:
    """End the confirmed Claude, then close its Terminal tab. The lines to print.

    ``bound`` answers whether a live session anywhere lists the host
    (:func:`binding_refusal` over a fresh read). ``vouched`` answers, for a
    pid no per-process record names, whether a fresh scan still verifies it
    as this host (:func:`attention_refusal`); without it such a pid is
    refused. A failed check raises before anything is signalled. With
    ``force_after`` (the page's confirmed Close, ADR-042 ruling 9) a Claude
    still running that many seconds after the SIGTERM gets SIGKILL, as
    :func:`end_then_close_tab` does; without it a Claude that does not exit
    raises after the one SIGTERM, and nothing else is done.
    """
    _check(request, seams, bound, vouched)
    pid = request.pid
    lines = [
        f"checked just now: process {pid} is Claude, window {request.host_id[:8]}, "
        f"started {request.start}" + (f", on {request.tty}" if request.tty else "")
    ]
    return lines + end_then_close_tab(pid, request.tty, seams, force_after=force_after)


def end_then_close_tab(pid: int, tty: str | None, seams: HostSeams,
                       force_after: float | None = None) -> list[str]:
    """Ask a checked Claude to end, wait for it, then close its tab. The lines to print.

    The one way invariant ends a Claude window, shared by ``oracle close-host``
    and the handoff's closer (BUG_100); the caller has already checked that
    ``pid`` is the Claude it means. Whether Terminal.app owns the window is
    read from the parent chain BEFORE the signal, while the chain exists.
    One SIGTERM and the bounded wait: a Claude still running after it raises,
    and its window is not touched, unless the caller passed ``force_after``
    and the seams can kill (the hand-over's end, ADR-042 D2), when it waits
    that long instead and then sends SIGKILL to the pid (:func:`_force`).
    Only once Claude has gone, only with a tty and only under Terminal.app,
    the tab is asked to close, again while it settles (BUG_098), unless the
    window closes itself (ADR-031 D16), which is also read before the
    signal, for any window on a tty (a tmux session's too, ADR-042
    increment 4); a read that fails is the tab close.
    """
    app = seams.in_terminal(pid) if tty else None
    closes_itself = _closes_itself(pid, seams) if tty else False
    lines: list[str] = []
    began = seams.monotonic()
    try:
        seams.terminate(pid)
    except ProcessLookupError:
        lines.append(f"process {pid} had already exited")
    except PermissionError as exc:
        raise _refuse(f"this user may not signal process {pid}") from exc
    else:
        lines.append(_await_end(pid, seams, began, force_after))
    lines.append(OUTCOMES["self_closing"] if closes_itself else _tab_outcome(tty, app, seams))
    return lines


def _await_end(pid: int, seams: HostSeams, began: float, force_after: float | None) -> str:
    """Wait for a signalled Claude to exit, forcing it when asked and able: the line."""
    kill = seams.kill if force_after is not None else None
    grace = force_after if kill is not None else GRACE_SECONDS
    if _wait_for_exit(pid, seams, grace):
        return (f"asked Claude (process {pid}) to end; it exited after "
                f"{seams.monotonic() - began:.1f} s")
    if kill is None:
        raise InvariantError(DID_NOT_EXIT.format(seconds=int(grace)))
    return _force(pid, seams, kill, grace, began)


def _force(pid: int, seams: HostSeams, kill: Callable[[int], None], grace: float,
           began: float) -> str:
    """SIGKILL to the one pid still running after ``grace`` (ADR-042 D2), then
    the bounded wait for it to go: the line, or a raise when it does not."""
    try:
        kill(pid)
    except ProcessLookupError:
        return f"asked Claude (process {pid}) to end; it exited as it was about to be killed"
    except PermissionError as exc:
        raise _refuse(f"this user may not signal process {pid}") from exc
    if not _wait_for_exit(pid, seams, KILL_WAIT_SECONDS):
        raise InvariantError(DID_NOT_DIE.format(seconds=int(KILL_WAIT_SECONDS)))
    return (f"asked Claude (process {pid}) to end; it was still running {grace:g} s after "
            f"it was asked to end, so it was killed (SIGKILL), and exited after "
            f"{seams.monotonic() - began:.1f} s")


def _closes_itself(pid: int, seams: HostSeams) -> bool:
    try:
        return seams.self_closing(pid) is True
    except Exception:  # noqa: BLE001 - a doubt keeps the fallback close
        return False
