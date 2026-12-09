"""The reaper: invariant's own launched Claude ended once its session has (ADR-042 D5).

A window invariant launched runs in a detached tmux session it named
``invariant-<name>`` (ADR-042 increment 4), and its hand-over ends it once the
successor is bound (D2). The reaper is the backstop for the windows that were
not ended: a step of the watcher, after the chain step, on every tick
(:need:`DEC_ADR_042_I6`).

**Only invariant's own** (ruling 4). A candidate is read from the tick's own
``assess`` document: an orphan ``host`` row whose ``previous_session`` names
the ended session it was last bound to, no live session in any project
claiming it, its host alive with a pid the process table vouches for, a start
and a tty, its ``attach`` the name of one of invariant's own tmux sessions
(the scan's ``WindowProbe``), and its turn idle. Before any is judged the
:class:`ReapWindows` port is asked once, afresh, which live panes those
sessions have; a window no longer in the same session is kept. A Claude in a
Terminal window or in a tmux session invariant did not name is never a
candidate.

**What the project's own end would end, and every abandoned session's
window.** :func:`judge` reads what the ended session's record says
(:func:`read_ending`) and keeps every window a standing ruling, a setting or
a doubt keeps: the person's typing after the end (ruling 3), the waiting
window (ADR-038 ruling 9), an unbound successor's finished window (ADR-038
ruling 4), ``--keep-open`` and, for a torn-down session,
``oracle.chain.end_window``, a hand-over that may still be running, and
anything that cannot be read. An abandoned session's window is always ended,
whatever ``end_window`` says and whether or not a queue entry names it,
unless the person typed into it after the abandon (ruling 10). A session
whose record is gone is kept: with no record there is no end to read the
person's typing against, and ruling 10 leaves such a window to the user.

**The end is the hand-over's.** :class:`WindowEnder`, which the CLI
implements over ``cli/host_close.end_landed_window``: the same Claude by pid,
start and tty, the stamp read again, SIGTERM, then SIGKILL after the
project's ``oracle.chain.kill_after``. Only once it has ended is the tmux
session ended (:meth:`ReapWindows.close`). One line per window the reaper
asked to end goes to the actions audit log through the ``audit`` it is
handed; a kept window writes nothing. A window asked once is not asked again
for :data:`RETRY_SECONDS`.

The oracle imports nothing of ``hosts/``: both ports are ``typing.Protocol``
shapes the CLI injects (``patterns.rst#enterprise.dependency-injection``).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from ..core.machines import ABANDON_ROLE
from ..core.manifest import Manifest
from ..core.queue import queue_path, read_queue
from ..core.store import InertStore
from ..domains.session import SessionDomain
from .chain import ChainSettings
from .scan import PID_ATTENTION_PS, PID_BOTH, PID_RECORD, ROW_HOST, row_key
from .signals import TURN_IDLE

#: Seconds after the end (or after a hand-over's wait) before a window is
#: reaped: its last words reach Remote Control, and a hand-over just past its
#: wait is not raced.
REAP_GRACE_SECONDS = 60.0

#: Seconds a window the reaper asked to end rests before it is asked again,
#: so a Claude that will not die is not signalled every tick.
RETRY_SECONDS = 600.0

#: The pid sources the process table vouches for (``oracle/scan``).
VOUCHED = (PID_RECORD, PID_BOTH, PID_ATTENTION_PS)

#: The landing exits whose window the project's own end would end (ADR-031
#: D3): an exit scheduled, or no window the teardown's closer could name.
#: ``kept_open``, ``off`` and ``not_chained`` keep the window.
ENDING_EXITS = ("scheduled", "no_closer")

#: The landing outcomes that keep the window (ADR-042 ruling 3; ADR-038
#: rulings 4, 9 and 10; ADR-031 D8): the person typed, or was asked; the
#: project's waiting window; the successor never bound; work ran on.
KEPT_OUTCOMES = ("users", "asked", "withheld", "unbound", "ongoing")

#: ``oracle.chain.end_window``'s values (ADR-031 D3) under which a session's
#: windows are ended: every session's, or a chained one's.
END_ALL = "all"
END_CHAINED = "chained"

#: The end's outcome after which the tmux session is ended (``cli/host_close``).
ENDED = "ended"
FAILED = "failed"


@dataclass(frozen=True)
class Window:
    """A candidate: one live Claude in one of invariant's own tmux sessions
    (``patterns.rst#domain.value-object``). ``project`` is the project's key,
    its state root; ``attach`` the tmux session it runs in; ``row`` its row's
    key in the document."""

    project: str
    root: str
    project_name: str
    session: str
    host: str
    pid: int
    start: str
    tty: str
    attach: str
    row: str


@dataclass(frozen=True)
class Ending:
    """What the ended session's record says, read afresh
    (``patterns.rst#domain.value-object``): whether it has ended and whether
    it was abandoned, its final landing, when the record last moved, and the
    project's settings for the end of a window."""

    ended: bool
    abandoned: bool
    landing: Mapping[str, Any] | None
    heartbeat: float | None
    end_window: str
    chained: bool
    kill_after: float


@dataclass(frozen=True)
class Verdict:
    """Reap or keep, why, and the prompt count the end is guarded by."""

    reap: bool
    why: str
    prompts: int | None = None


class ReapWindows(Protocol):
    """The reaper's tmux port, which the CLI injects (``hosts/tmux.TmuxSessions``)."""

    def attachable(self) -> Mapping[str, str]:
        """Each live pane of invariant's own tmux sessions: its tty to its session."""
        ...

    def close(self, name: str) -> bool:
        """End one of invariant's own tmux sessions by its name: whether one was."""
        ...


class WindowEnder(Protocol):
    """The reaper's end, which the CLI injects (``cli/host_close.ReapEnder``)."""

    def end(self, window: Window, prompts: int, force_after: float) -> tuple[str, list[str]]:
        """End the window's Claude guarded by ``prompts``: ``(outcome, lines)``."""
        ...


def _keep(why: str) -> Verdict:
    return Verdict(False, why)


def _count(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _epoch(value: Any) -> float | None:
    """An attention record's ISO time as epoch seconds; UTC when it names no zone."""
    if not isinstance(value, str) or not value:
        return None
    try:
        when = datetime.fromisoformat(value)
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.timestamp()


# -- the candidates ---------------------------------------------------------------------------


def candidates(document: Mapping[str, Any]) -> list[tuple[Window, dict | None]]:
    """Every candidate in an ``assess`` document, with its attention record.

    An orphan host row naming the ended session it was last bound to, claimed
    by no live session elsewhere, idle; its host alive, with a pid the
    process table vouches for, a start, a tty and an ``attach`` name.
    """
    found = []
    for project in document.get("projects") or []:
        for row in project.get("rows") or []:
            window = _window_of(row)
            if window is not None:
                attention = row["hosts"][0].get("attention")
                found.append((window, attention if isinstance(attention, dict) else None))
    return found


def _window_of(row: Mapping[str, Any]) -> Window | None:
    if (row.get("kind") != ROW_HOST or not row.get("previous_session")
            or row.get("claimed_elsewhere") or row.get("turn_state") != TURN_IDLE
            or not row.get("hosts")):
        return None
    host = row["hosts"][0]
    pid = host.get("pid")
    if (host.get("alive") is not True or _count(pid) is None or pid <= 0
            or host.get("pid_source") not in VOUCHED or host.get("unverified")):
        return None
    facts = [host.get(key) for key in ("host_session_id", "process_start", "tty", "attach")]
    if not all(isinstance(value, str) and value for value in facts):
        return None
    host_id, start, tty, attach = facts
    return Window(project=str(row.get("project") or ""), root=str(row.get("root") or ""),
                  project_name=str(row.get("project_name") or ""),
                  session=str(row["previous_session"]), host=host_id, pid=pid, start=start,
                  tty=tty, attach=attach, row=row_key(row))


# -- the judgement ----------------------------------------------------------------------------


def judge(window: Window, attention: Mapping[str, Any] | None, ending: Ending | None,
          now: float) -> Verdict:
    """Whether to end ``window``: pure over what the record and the window say.

    A final landing naming the window's host is judged by the landing; an
    abandon always reaps, whatever ``end_window`` says (ruling 10); any
    other end (a teardown with work open, an earlier window of the session)
    by the project's ``end_window``. Either is then judged by the time the
    record last moved. Every doubt keeps the window.
    """
    if ending is None:
        return _keep("its session has no record, so nothing says when it ended")
    if not ending.ended:
        return _keep("its session is live")
    if attention is None:
        return _keep("the window has no attention record to read")
    landing = ending.landing
    if isinstance(landing, Mapping) and landing.get("host") == window.host:
        return _landed(landing, attention, now)
    return _ended(ending, attention, now)


def _landed(landing: Mapping[str, Any], attention: Mapping[str, Any], now: float) -> Verdict:
    exit_ = landing.get("exit")
    if exit_ not in ENDING_EXITS:
        return _keep(f"its landing kept the window ({exit_})")
    outcome = landing.get("outcome")
    if outcome in KEPT_OUTCOMES:
        return _keep(f"its landing's outcome keeps the window ({outcome})")
    if outcome is None:
        at = _number(landing.get("at"))
        wait = _number(landing.get("wait")) or 0.0
        if at is None or now < at + wait + REAP_GRACE_SECONDS:
            return _keep("its hand-over may still end it")
    stamp = _count(landing.get("prompts"))
    if stamp is None:
        return _keep("the landing's prompt stamp cannot be read")
    if (_count(attention.get("prompts")) or 0) > stamp:
        return _keep("the person typed in it after its landing")
    return Verdict(True, f"its session was torn down and its hand-over did not end it "
                         f"({outcome or 'no outcome'})", stamp)


def _ended(ending: Ending, attention: Mapping[str, Any], now: float) -> Verdict:
    """No landing for this host: an abandon always reaps (ruling 10), a
    teardown where the project's ``end_window`` ends its windows; then the
    time the record last moved, which the abandon or the teardown stamped."""
    if not ending.abandoned and not (
            ending.end_window == END_ALL
            or (ending.end_window == END_CHAINED and ending.chained)):
        what = ("not a chained session" if ending.end_window == END_CHAINED
                else "invariant ends no window there")
        return _keep(f"{what} (oracle.chain.end_window: {ending.end_window})")
    end = "was abandoned" if ending.abandoned else "ended"
    beat = ending.heartbeat
    if not beat:
        return _keep(f"when its session {end} cannot be read")
    if now < beat + REAP_GRACE_SECONDS:
        return _keep(f"its session {end} moments ago")
    prompted = _epoch(attention.get("prompted"))
    if prompted is None:
        return _keep("when its last prompt began cannot be read")
    if prompted > beat:
        return _keep(f"the person typed in it after its session {end}")
    why = ("its session was abandoned" if ending.abandoned
           else "its session ended with no landing to end its window")
    return Verdict(True, why, _count(attention.get("prompts")) or 0)


# -- what the record says ---------------------------------------------------------------------


def read_ending(root: str | Path, session_id: str) -> Ending | None:
    """What session ``session_id`` of the project at ``root`` says of its end.

    Read through an inert store, as ``oracle/chain``'s readers read, so
    nothing is written; ``None`` when no record is there. Whether a queue
    entry names the session is asked only of a session not abandoned under
    ``end_window: chained`` (an abandon is reaped whatever the queue says,
    ruling 10), and a queue that cannot be read is not chained: the window
    stays.
    """
    manifest = Manifest.locate(Path(root))
    sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
    session = sessions.get(session_id)
    if session is None:
        return None
    machine = sessions.machine
    abandoned = session.state in machine.states_with_role(ABANDON_ROLE)
    end_window = str(manifest.get("oracle.chain.end_window") or END_CHAINED)
    landing = session.final_landing
    return Ending(
        ended=abandoned or session.state in machine.terminal,
        abandoned=abandoned,
        landing=dict(landing) if landing is not None else None,
        heartbeat=_number(session.heartbeat) or None,
        end_window=end_window,
        chained=(not abandoned and end_window == END_CHAINED
                 and _chained(manifest, session_id)),
        kill_after=float(ChainSettings.from_manifest(manifest).kill_after),
    )


def _chained(manifest: Manifest, session_id: str) -> bool:
    """Whether a queue entry, in any state, names the session (ADR-038 D6)."""
    try:
        queue = read_queue(queue_path(manifest))
    except Exception:  # noqa: BLE001 - an unreadable queue errs toward an open window
        return False
    return any(entry.session == session_id for entry in queue.entries)


# -- the step ---------------------------------------------------------------------------------


class Reaper:
    """The watcher's reaper: one :meth:`step` per tick, after the chain step.

    ``windows`` and ``ender`` are the ports the CLI injects; ``audit`` takes
    one line per window asked to end (the actions audit log's ``record``);
    ``ending`` reads what a session's record says (:func:`read_ending`).
    """

    def __init__(self, windows: ReapWindows, ender: WindowEnder,
                 audit: Callable[[dict[str, Any]], None],
                 ending: Callable[[str, str], Ending | None] = read_ending,
                 retry_after: float = RETRY_SECONDS) -> None:
        self.windows = windows
        self.ender = ender
        self.audit = audit
        self.ending = ending
        self.retry_after = retry_after
        #: When each window (host, pid) was last asked to end.
        self._asked: dict[tuple[str, int], float] = {}

    def step(self, document: Mapping[str, Any], now: float) -> list[dict[str, Any]]:
        """End every candidate the judgement reaps: ``{project, action, detail}`` each."""
        found = candidates(document)
        if not found:
            return []
        try:
            live = dict(self.windows.attachable())
        except Exception:  # noqa: BLE001 - tmux that cannot say keeps every window
            return []
        actions = []
        for window, attention in found:
            if live.get(window.tty) != window.attach:
                continue
            asked = self._asked.get((window.host, window.pid))
            if asked is not None and now - asked < self.retry_after:
                continue
            ending = self._read(window)
            verdict = judge(window, attention, ending, now)
            if verdict.reap:
                self._asked[(window.host, window.pid)] = now
                actions.append(self._end(window, verdict, ending.kill_after))
        return actions

    def _read(self, window: Window) -> Ending | None:
        """What the window's session says of its end; ``None`` when it cannot
        be read, which keeps the window as no record does."""
        try:
            return self.ending(window.root, window.session)
        except Exception:  # noqa: BLE001 - a record that cannot be read keeps it
            return None

    def _end(self, window: Window, verdict: Verdict, force_after: float) -> dict[str, Any]:
        try:
            outcome, lines = self.ender.end(window, verdict.prompts or 0, force_after)
        except Exception as exc:  # noqa: BLE001 - whatever the end raised, it failed
            outcome, lines = FAILED, [str(exc)]
        closed = False
        if outcome == ENDED:
            try:
                closed = self.windows.close(window.attach) is True
            except Exception:  # noqa: BLE001 - a session tmux will not end stays
                closed = False
        self._record(window, outcome, closed)
        said = lines[-1] if lines else outcome
        return {
            "project": window.project_name or window.project,
            "action": "reaped" if outcome == ENDED else "not reaped",
            "detail": f"the window {window.attach} of session {window.session[:8]}: "
                      f"{verdict.why}; {said}",
        }

    def _record(self, window: Window, outcome: str, closed: bool) -> None:
        with suppress(Exception):  # an audit that cannot be written stops no end
            self.audit({
                "event": "reap", "kind": "reap", "row": window.row,
                "project": window.project_name, "session": window.session,
                "host": window.host, "window": window.attach, "pid": window.pid,
                "outcome": outcome, "closed": closed,
            })
