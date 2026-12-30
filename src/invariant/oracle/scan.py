"""The read-only scan: one snapshot of every session in every project.

``scan_project`` reads one registered project and returns its rows. Nothing it
does writes: sessions, pipelines and attention records are read through an
:class:`~invariant.core.store.InertStore` built on the project's state root (a
``KeptStore``, which opens one again only where it changed),
the manifest and the machines are only parsed, and git is only asked
``worktree list``. A scan that wrote would race every host in every project it
read, and the oracle's whole claim is that a project behaves the same whether
or not it is watched (ADR-007 D1).

**Rows.** Four kinds, so that the classifier and the recommender see one shape:

* ``session`` — a live invariant session (any state its machine does not call
  terminal), with every host session it has had nested under it: the current
  binding first, then the earlier ones, oldest first.
* ``host`` — an orphan host: an attention record or a recent transcript that no
  live session claims. A host bound only to a session that has since ended
  counts as an orphan, because a host outlives the session it finished.
* ``worktree`` — a linked worktree no live session records.
* ``error`` — a project, or one session record, that could not be read. One
  broken project becomes one error row and never hides the others.

**An older oracle is not an unreadable project** (BUG_089). Each
:func:`scan_all` asks the cache's :class:`~invariant.oracle.build.BuildWatch`
whether this process is older than the invariant installed under it. When it
is, a project whose load failed the way an older build fails is not an error
row: the snapshot is ``unread``, with the load's error, and the skew is said
once, for the whole read, by ``assess``. With only the rule-gap signal, that is
a manifest refusing a rule id the installed profiles name and this build
lacks; once the installed tree has moved, it is any failed load, because an
older build cannot tell a manifest it cannot read from one it reads wrongly.
A root with no manifest is the project's own, and stays an error row, and so
does a session record that cannot be read.

**No state name is written here.** Projects may shadow the session machine, so
where a session is in its life is derived from the machine's structure
(:func:`session_stages`): the merge is the state whose entry gates include
``session.ff_merge_target``, the reviewed stage is the one whose edges lead
into it, and so on outward.

**Host facts are injected.** Which transcripts belong to a project, and whether
a process is the host, are Claude Code knowledge. The CLI hands them in as a
:class:`HostProbe`, the shape ``CLI -. injects .-> CCTEL`` already has, so this
package imports nothing from ``hosts/`` (ADR-007 D11). Which live windows a
terminal can be attached to (ADR-042 increment 5) is the launch host's
knowledge, handed in the same way as a :class:`WindowProbe`: a live host with
a tty it names carries ``attach``, the name it is attached by.

**A session's own values are replayed, never shown** (BUG_093). A test run
records the placeholders its discovery resolved; a session's pipeline view
carries its newest scoped run as ``last_scoped``, each value under the
variable a replay exports for it (:func:`discovery_env`), and every value the
project's privacy patterns flag masked by ``core/privacy``'s own redaction
(:func:`mask_value`). Nothing this module returns holds such a value in the
clear. :func:`replay_values` reads it back from the session's record at the
moment a confirmed step runs, for that one run of that one pipeline only.

**Cheap on a second pass, and nothing in it old** (DEC_ADR_050_D7). :class:`ScanCache`
keeps nothing by its age. A record that did not change is not opened again, a
transcript that did not is not read again, and git, the process table and the
windows are asked once in each scan, side by side while the files are read.
"""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import asdict, dataclass, field
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any, Protocol

from ..core import doclock, git, onelook
from ..core import steps as steps_reader
from ..core.errors import InvariantError, ManifestError, StateError, UnknownRuleError
from ..core.fsm import Machine
from ..core.kept import KeptStores
from ..core.machines import ABANDON_ROLE
from ..core.manifest import Manifest
from ..core.privacy import PrivacyScanner
from ..core.store import InertStore, JsonStore
from ..core.suites import last_tests, whose
from ..domains.pipeline import PipelineDomain
from ..domains.session import Session, SessionDomain
from .attention import ATTENTION_DIR, AttentionStore
from .build import CHANGED, BuildWatch, Skew
from .index import ProjectEntry, ProjectIndex

ROW_SESSION = "session"
ROW_HOST = "host"
ROW_WORKTREE = "worktree"
ROW_ERROR = "error"

#: Where a session is in its life, derived from its machine's structure.
STAGE_EARLY = "early"
STAGE_WORKING = "working"
STAGE_REVIEWED = "reviewed"
STAGE_LANDED = "landed"
STAGE_ENDED = "ended"

#: The gate that defines the merge. Every session machine that merges gates
#: the merge on it, so it identifies the state without naming it.
MERGE_GATE = "session.ff_merge_target"

#: A host no live session claims is shown while it is alive, or for this long
#: after its last sign of life.
ORPHAN_WINDOW_SECONDS = 24 * 3600

#: Where a host's pid came from (IDEA_024, BUG_099), as ``HostView.pid_source``.
PID_ATTENTION = "attention"
#: An attention pid the process table and the host's own records vouch for:
#: a live ``claude`` with a start and a working directory, started before the
#: attention record was last written, and named by no other host's record.
PID_ATTENTION_PS = "attention+ps"
PID_RECORD = "record"
PID_BOTH = "both"
PID_CONFLICT = "conflict"

#: What could not be verified about a live orphan's attention pid, as
#: ``HostView.unverified`` (BUG_099). Each one keeps Close off the row and
#: names why on its card.
UNVERIFIED_PS = "ps"
UNVERIFIED_START = "start"
UNVERIFIED_NEWER = "newer"
UNVERIFIED_RECORDS = "records"
UNVERIFIED_OTHER = "other"
UNVERIFIED_CWD = "cwd"

#: The variable a step pins its session with: ``pipeline test`` takes no ``--id``.
SESSION_ENV = "INVARIANT_SESSION_ID"

#: What a discovered placeholder is exported as when a run is replayed. The
#: project's own discovery reads it, or not: core honours no such override.
DISCOVERY_ENV_PREFIX = "INVARIANT_"

_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class TranscriptIndex(Protocol):
    """A host's transcripts for one project."""

    def activity(self) -> dict[str, float]:
        """Host session id to its last conversational turn, as an epoch.

        The host decides what a turn is and what to answer when it finds none
        (Claude Code: the newest timestamped user or assistant entry, else the
        file's modification time).
        """
        ...

    def turn_ends(self) -> dict[str, dict[str, Any]]:
        """Host session id to how its last turn ended, for the hosts whose last
        turn was a failed request: ``{error, limit, resets_at}`` (ADR-027 D7).

        Optional: an index without it diagnoses no stall, and every stall
        reads as of no known cause.
        """
        ...

    def look_again(self) -> None:
        """Another scan begins: whose transcripts are the project's is to be asked
        anew. What is remembered of a transcript that did not change may stay.

        Optional: an index without it is made anew for each scan.
        """
        ...


class HostProcess(Protocol):
    """One running host process, as the host's own per-process record says.

    ``start`` is an opaque token the host also gives :class:`ProcessFacts`,
    so the two are compared for equality and never parsed here.
    """

    session_id: str
    pid: int
    name: str | None
    cwd: str | None
    started: float | None
    start: str | None
    #: The host's own word for what it is doing, as written; ``None`` when
    #: the record carries none. :func:`~invariant.oracle.signals.turn_state`
    #: decides what it means (BUG_087).
    status: str | None


class ProcessFacts(Protocol):
    """What the process table says about a live pid.

    ``started`` is the start as epoch seconds, read only to order it against
    an attention record's last write (BUG_099); a probe whose facts lack it
    leaves an attention pid unverified.
    """

    is_host: bool
    start: str | None
    tty: str | None


class HostProbe(Protocol):
    """What the agent host knows that the oracle does not.

    ``host_processes`` and ``process_facts`` are optional (IDEA_024): a probe
    without them, like one whose read raises, leaves liveness to the
    attention record's pid, as before the records were read.
    """

    def transcripts(self, root: Path) -> TranscriptIndex:
        """The transcripts of the project rooted at ``root``."""
        ...

    def is_host_process(self, pid: int) -> bool:
        """Whether the live process ``pid`` is the agent host."""
        ...

    def host_processes(self) -> Iterable[HostProcess]:
        """Every running host's per-process record. Raises when the source
        cannot be used (missing, unreadable, an unexpected shape)."""
        ...

    def facts_of_all(self, pids: Iterable[int]) -> Mapping[int, ProcessFacts]:
        """:meth:`process_facts` of each of ``pids`` that it can say it of, from one
        look at the process table (DEC_ADR_050_D7).

        Optional: without it each pid is asked by itself.
        """
        ...

    def process_facts(self, pid: int) -> ProcessFacts | None:
        """``pid``'s name check, start token and terminal, or ``None``."""
        ...

    def process_cwd(self, pid: int) -> str | None:
        """``pid``'s working directory, or ``None`` when it cannot be read.

        Optional, like the two above: asked only for a live orphan whose pid
        no per-process record describes (BUG_099). A probe without it leaves
        such a host's folder unread, so it is never offered Close.
        """
        ...

    def inherited_markers(self, pid: int) -> Iterable[str] | None:
        """The names of the variables the live host ``pid`` inherited from its
        terminal that change how it runs, ``()`` for none, ``None`` when
        that cannot be read (IDEA_035).

        Optional: a probe without it reports nothing. The host decides which
        names count and reads the host process's own environment; only the
        names reach the scan, never a value.
        """
        ...


class WindowProbe(Protocol):
    """Which live windows a terminal can be attached to (ADR-042 increment 5).

    The port the scan reads the launch host's windows through: the oracle
    owns it, a host module adapts its own listing to it, and the CLI injects
    it into :class:`ScanCache` (``patterns.rst#enterprise.dependency-injection``).
    """

    def attachable(self) -> Mapping[str, str]:
        """Each attachable window's tty (``ttys012``) to the name it is attached by."""
        ...


def pid_exists(pid: int | None) -> bool:
    """Whether a process ``pid`` exists. Signal 0 sends nothing."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def lease_host_alive(lease: Mapping[str, Any]) -> bool | None:
    """Is a docs-lease holder's host process running? (ADR-014 D5)

    Read from the attention sidecar's ``pid`` in the holder's own state root,
    which the oracle owns: the CLI hands this to the session domain, and the
    scan asks it for the oracle's own view. ``None`` when it cannot be told,
    which never makes a lease stale.
    """
    host, root = lease.get("host"), lease.get("state_root")
    if not host or not root:
        return None
    try:
        record = AttentionStore(JsonStore(Path(root))).read(host)
    except Exception:  # noqa: BLE001 - an unreadable sidecar is no answer
        return None
    if record is None or not isinstance(record.pid, int):
        return None
    return pid_exists(record.pid)


def docs_lock_views(
    manifest: Manifest, sessions: Iterable[Session], now: float,
    alive: Callable[[dict], bool | None] | None = lease_host_alive,
) -> dict[str, dict[str, Any]]:
    """Each session's place in its store's docs lock, for its row (ADR-014 D5).

    ``{session id: {"held": [...], "waiting": ...}}`` for every session with
    a lease: per held unit its key, ``since``, ``held_seconds``, its queue (as
    session ids), ``stale`` and ``new`` (held with no open span on the store
    leg, so passed to it by a release since it last looked); ``waiting`` the
    unit it queues for, its ``position`` and ``holder``. Empty for an in-repo
    project. Read only.
    """
    if getattr(manifest, "store", None) is None:
        return {}
    lock = doclock.DocsLock(manifest, clock=lambda: now, alive=alive)
    record = lock.read()
    leases = record["leases"]
    views: dict[str, dict[str, Any]] = {}
    for session in sessions:
        lid = lock.lease_id(record, session.id)
        if lid is None:
            continue
        open_units = {
            span.get("unit")
            for leg in session.legs if leg.get("kind") == "store"
            for span in leg.get("lock_spans") or []
            if not span.get("released_at")
        }
        out = lock.outcome(session.id)
        stale = lock.staleness({"id": lid, **leases[lid]})
        held = []
        for unit in out.held:
            entry = record["units"].get(unit) or {}
            since = entry.get("since")
            held.append({
                "unit": unit,
                "since": since,
                "held_seconds": max(0, int(now - float(since))) if since else 0,
                "queue": [leases.get(q, {}).get("session") for q in entry.get("queue", [])],
                "stale": stale,
                "new": unit not in open_units,
            })
        views[session.id] = {"held": held, "waiting": out.waiting}
    return views


class ScanCache:
    """What a scan asks of others, once in it, and what stays true from one scan to the
    next: records and transcripts for as long as they are the same, and what a program
    was given when it was started for as long as it runs. Nothing is kept by its age
    (DEC_ADR_050_D7). :meth:`look` begins a scan."""

    def __init__(
        self,
        probe: HostProbe | None = None,
        pid_alive: Callable[[int | None], bool] = pid_exists,
        build: BuildWatch | None = None,
        windows: WindowProbe | None = None,
        asked: Callable[[], Mapping[tuple[str, str], int]] | None = None,
        dialogs: Callable[[], Mapping[tuple[str, str], str]] | None = None,
        records: KeptStores | None = None,
    ) -> None:
        self.probe = probe
        #: Each project's records, read again only where one changed.
        self.records = records if records is not None else KeptStores()
        #: How many filed questions each session waits on, by its project's key
        #: and its id (ADR-045 I8); ``None``, and none waits on any.
        self._asked = asked
        self.asks: Mapping[tuple[str, str], int] = {}
        #: How what each window's dialog asks stands, by its project's key and the host
        #: id (DEC_ADR_045_B236B); a window that is not in it is one nobody knows of.
        self._dialogs = dialogs
        self.dialogs: Mapping[tuple[str, str], str] = {}
        #: The attachable windows' port (ADR-042 increment 5); ``None``, and
        #: no window is attachable.
        self.windows = windows
        #: The installed tree this process started from: made with the cache,
        #: which a long-lived command makes when it starts (BUG_089).
        self.build = build if build is not None else BuildWatch()
        self.pid_alive = pid_alive
        #: Each project's transcript index, and which of them this scan asked.
        self._sources: dict[str, TranscriptIndex] = {}
        self._sources_asked: set[str] = set()
        #: What each program was given when it was started, by its pid, with the facts
        #: that tell it from another with that pid; and which were asked for in this scan.
        self._given: dict[int, tuple[ProcessFacts, list[str]]] = {}
        self._pids_asked: set[int] = set()
        #: Whether the last :meth:`host_processes` read was used, and why not.
        self.host_process_status: dict[str, Any] = _source_status(False, 0, "not read yet")

    def look_at_questions(self) -> None:
        """Read who waits on a filed question, once for a pass over every
        project, and how those stand that a dialog asks. Questions that cannot be
        read count as none here, and of no dialog is known how it stands: that is
        said where they are shown."""
        try:
            self.asks = dict(self._asked()) if self._asked is not None else {}
            self.dialogs = dict(self._dialogs()) if self._dialogs is not None else {}
        except InvariantError:
            self.asks, self.dialogs = {}, {}

    def look(self, roots: Iterable[Path], whole: bool = True) -> None:
        """A scan of the projects at ``roots`` begins, in the look its caller opened
        (``core/onelook``), which holds what it is told and ends with it. What it needs
        of git and of the process table is asked now, side by side, and found there when
        it is needed.

        What the last scan did not ask for is let go of, unless this one is not of the
        ``whole`` Mac: that says nothing of the projects it leaves out."""
        roots = list(roots)
        asked = set(self._pids_asked)
        if whole:
            self._pids_asked = set()
            self._given = {pid: given for pid, given in self._given.items() if pid in asked}
            self._sources = {root: source for root, source in self._sources.items()
                             if root in self._sources_asked}
            self._sources_asked = set()
            self.records.looked()
        for root in list(self._sources) if whole else [str(root) for root in roots]:
            again = getattr(self._sources.get(root), "look_again", None)
            if again is None:
                self._sources.pop(root, None)
            else:
                again()
        onelook.ahead([
            *(partial(ask, root) for root in roots for ask in (git.main_checkout, git.worktrees)),
            lambda: self._table(asked)])

    def _table(self, before: Collection[int] = ()) -> Mapping[int, ProcessFacts]:
        """The facts of every program the host's records name or the last scan asked
        about, from one look at the process table; empty where the probe has none."""
        def read() -> Mapping[int, ProcessFacts]:
            ask = getattr(self.probe, "facts_of_all", None)
            if ask is None:
                return {}
            named = {record.pid for records in self.host_processes().values()
                     for record in records}
            pids = {pid for pid in named | set(before) if self.pid_alive(pid)}
            try:
                return dict(ask(pids)) if pids else {}
            except Exception:  # noqa: BLE001 - each is then asked by itself
                return {}

        return onelook.once((id(self), "process table"), read) if onelook.is_open() else {}

    def _once(self, kind: str, key: Any, compute: Callable[[], Any]) -> Any:
        """``compute``'s answer, asked once in a scan and never remembered beyond it.
        Outside of one it is asked each time. An error is not remembered."""
        return onelook.once((id(self), kind, key), compute)

    def worktrees(self, root: Path) -> list[git.Worktree]:
        """``git worktree list`` for ``root``, as it is in this scan."""
        return self._once("worktrees", str(root), lambda: git.worktrees(root))

    def _transcripts(self, root: Path) -> TranscriptIndex:
        """The project's transcript index. It stays from scan to scan where it can look
        again, with what it remembers of transcripts that did not change."""
        self._sources_asked.add(str(root))
        if str(root) not in self._sources:
            self._sources[str(root)] = self.probe.transcripts(root)  # type: ignore[union-attr]
        return self._sources[str(root)]

    def transcript_activity(self, root: Path) -> dict[str, float]:
        """Host id to its last transcript turn, for the project at ``root``.

        A directory read plus a tail read of each transcript that changed since
        the last scan. No probe, or one that fails, answers nothing.
        """
        if self.probe is None:
            return {}
        try:
            return dict(self._transcripts(root).activity())
        except Exception:  # noqa: BLE001 - a host format we cannot read costs one column
            return {}

    def transcript_ends(self, root: Path) -> dict[str, dict[str, Any]]:
        """Host id to how its last turn ended, for the hosts that ended on a
        failed request (ADR-027 D7). From the same transcript source as
        :meth:`transcript_activity`; a probe or source without ``turn_ends``,
        or one that fails, answers nothing.
        """
        if self.probe is None:
            return {}
        try:
            ends = getattr(self._transcripts(root), "turn_ends", None)
            return dict(ends()) if callable(ends) else {}
        except Exception:  # noqa: BLE001 - a format we cannot read diagnoses nothing
            return {}

    def host_alive(self, pid: int | None) -> bool | None:
        """Whether ``pid`` is a live host; ``None`` when that cannot be asked.

        The process must exist, checked every time because that is cheap and a
        host can exit at any moment, and it must still be the host, because a
        pid is reused after its process exits (ADR-007 D7). The name is in the one
        look at the process table (:meth:`_table`), or asked for this pid alone.
        """
        if not isinstance(pid, int) or isinstance(pid, bool):
            return None
        self._pids_asked.add(pid)
        if not self.pid_alive(pid):
            return False
        if self.probe is None:
            return True
        known = self._table().get(pid)
        if known is not None:
            return bool(known.is_host)
        try:
            return bool(self._once("host", pid, lambda: self.probe.is_host_process(pid)))
        except Exception:  # noqa: BLE001 - an unanswerable check is unknown, not dead
            return None

    def host_processes(self) -> dict[str, list[HostProcess]]:
        """The host's per-process records by host session id, read once in a scan.

        :attr:`host_process_status` says whether the source was used. A probe
        without the read, or a read that raises, is "not used", and the scan
        then behaves exactly as it did before the records existed.
        """
        by_host, status = self._once("processes", None, self._read_host_processes)
        self.host_process_status = status
        return by_host

    def _read_host_processes(self) -> tuple[dict[str, list[HostProcess]], dict[str, Any]]:
        read = getattr(self.probe, "host_processes", None)
        if read is None:
            reason = "no host probe" if self.probe is None else "the host probe does not read them"
            return {}, _source_status(False, 0, f"not used: {reason}")
        by_host: dict[str, list[HostProcess]] = {}
        try:
            records = list(read())
            for record in records:
                by_host.setdefault(record.session_id, []).append(record)
        except Exception as exc:  # noqa: BLE001 - an undocumented format must cost only itself
            return {}, _source_status(False, 0, f"not used: {_describe(exc)}")
        return by_host, _source_status(
            True, len(records), f"{len(records)} per-process records read"
        )

    def attachable(self, tty: str | None) -> str | None:
        """The name the window on ``tty`` is attached by, or ``None``.

        The port's answer is read once in a scan for every tty. ``None``
        without a port or a tty, and for a read that raises or answers
        anything but a mapping: an unread listing attaches nothing.
        """
        if self.windows is None or not tty:
            return None
        try:
            found = self._once("windows", None, self.windows.attachable)
        except Exception:  # noqa: BLE001 - an unread listing is no attachable window
            return None
        name = found.get(tty) if isinstance(found, Mapping) else None
        return name if isinstance(name, str) and name else None

    def facts(self, pid: int) -> ProcessFacts | None:
        """What the process table says of a live ``pid``; ``None`` when it cannot say.

        From the one look at the table (:meth:`_table`), else asked for this pid
        alone, once in a scan. A probe without the read, or a read that raises,
        cannot say.
        """
        self._pids_asked.add(pid)
        known = self._table().get(pid)
        if known is not None:
            return known
        ask = getattr(self.probe, "process_facts", None)
        if ask is None:
            return None
        try:
            return self._once("facts", pid, lambda: ask(pid))
        except Exception:  # noqa: BLE001 - an unanswerable check is unknown, not dead
            return None

    def process_cwd(self, pid: int) -> str | None:
        """``pid``'s working directory in this scan; ``None`` when it cannot be read."""
        ask = getattr(self.probe, "process_cwd", None)
        if ask is None:
            return None
        try:
            cwd = self._once("cwd", pid, lambda: ask(pid))
        except Exception:  # noqa: BLE001 - an unread folder is unknown, never a guess
            return None
        return cwd if isinstance(cwd, str) and cwd else None

    def inherited(self, pid: int) -> list[str] | None:
        """The markers the live host ``pid`` inherited, sorted (IDEA_035).

        They are what the program was given when it was started, so they are asked once
        for each program, which its pid and its facts tell apart, and hold for as long as
        it runs. One nothing is known of is asked in each scan. ``[]`` is clean;
        ``None`` is a probe without the read, a read that raises, or one that cannot say.
        """
        ask = getattr(self.probe, "inherited_markers", None)
        if ask is None:
            return None
        facts = self.facts(pid)
        given = self._given.get(pid)
        if given is not None and facts is not None and given[0] == facts:
            return list(given[1])
        try:
            found = self._once("env", pid, lambda: ask(pid))
        except Exception:  # noqa: BLE001 - an unread environment is unknown, never clean
            return None
        if found is None:
            return None
        names = sorted(name for name in found if isinstance(name, str))
        if facts is not None and facts.start:
            self._given[pid] = (facts, names)
        return list(names)

    def process_alive(self, pid: int | None, start: str | None) -> tuple[bool | None, str | None]:
        """Whether a recorded pid is still that host, and its terminal.

        :meth:`host_alive`'s two checks, plus one: when the record and the
        process table both give a start, they must be equal, because a pid is
        reused after its process exits and a reused pid can be another
        ``claude``. A start either side cannot give is not compared. A live
        pid ``ps`` cannot describe is unknown.
        """
        if not isinstance(pid, int) or isinstance(pid, bool):
            return None, None
        self._pids_asked.add(pid)
        if not self.pid_alive(pid):
            return False, None
        if getattr(self.probe, "process_facts", None) is None:
            return self.host_alive(pid), None
        facts = self.facts(pid)
        if facts is None:
            return None, None
        if not facts.is_host:
            return False, None
        if start and facts.start and start != facts.start:
            return False, None
        return True, facts.tty


@dataclass
class HostView:
    """One host session, as the scan saw it."""

    host_session_id: str
    #: The session's live binding (always true on an orphan row); false for
    #: the hosts a session had before it.
    current: bool = True
    #: The host's pid, when its sources name one, or agree on one.
    pid: int | None = None
    #: ``None`` when no pid is known, or the sources disagree, so liveness
    #: could not be asked. ``False`` with no ``pid`` is an ended conversation
    #: whose process is gone (ADR-038 D17).
    alive: bool | None = None
    attention: dict[str, Any] | None = None
    attention_written: float | None = None
    transcript_written: float | None = None
    #: Where ``pid`` came from: ``attention``, ``record`` (Claude Code's
    #: per-process record), ``both`` when they agree, ``conflict`` when they
    #: do not; ``None`` with no pid at all (IDEA_024). ``attention+ps`` is a
    #: live orphan's attention pid that the process table verified, with no
    #: record to say so (BUG_099).
    pid_source: str | None = None
    #: On a conflict, every pid named, ``{source, pid, alive}`` each. The
    #: oracle never picks one silently.
    pid_conflict: list[dict[str, Any]] = field(default_factory=list)
    #: From the per-process record: the name the host was launched with, its
    #: working directory, when it started (epoch), and its start token, which
    #: a later check compares again against a reused pid.
    launched_name: str | None = None
    cwd: str | None = None
    started: float | None = None
    process_start: str | None = None
    #: The terminal the verified host runs on, from ``ps`` (``None`` without
    #: one, or when the pid came from the attention record alone).
    tty: str | None = None
    #: On a live orphan whose pid only the attention record names: what
    #: could not be verified about it (``ps``, ``start``, ``newer``,
    #: ``records``, ``other``, ``cwd``), else ``None`` (BUG_099).
    unverified: str | None = None
    #: On an orphan row: whether the record's ``cwd`` is this project's root,
    #: a folder under it or one of its worktrees; ``None`` without a ``cwd``.
    #: The evidence that ties the host to this project (ADR-009 D7, BUG_040).
    rooted_here: bool | None = None
    #: The per-process record's ``status`` (Claude Code: ``busy``, ``idle``,
    #: ``waiting``, ``shell`` while its turn is idle and a background shell
    #: runs), when the record joined this host; ``None`` otherwise.
    #: Fresher than the attention ``turn``, which a missed Stop leaves
    #: ``running`` for ever (BUG_087).
    status: str | None = None
    #: The names of the variables this live host inherited from Terminal.app
    #: that change how it runs (the probe's ``inherited_markers``: Claude
    #: Code's ``CLAUDE_CODE_CHILD_SESSION`` and ``COLORTERM``), ``[]`` for
    #: none, ``None`` when unread: not alive, a pid not verified as this
    #: host's, or a read that could not say (IDEA_035). Names only.
    inherited_env: list[str] | None = None
    #: How the host's last turn ended, when it ended on a failed request:
    #: ``{error, limit, resets_at}`` from the probe's transcripts
    #: (``TranscriptIndex.turn_ends``), else ``None``. What the ``stalled``
    #: signal's diagnosis reads (ADR-027 D7).
    turn_end: dict[str, Any] | None = None
    #: For a live host with a tty: the name a terminal attaches to its window
    #: by, when the window runs where one can (``WindowProbe``, ADR-042
    #: increment 5), else ``None``.
    attach: str | None = None
    #: How the filed questions its dialog asks stand, ``open`` or ``answered``;
    #: ``None`` where it shows none, or nobody knows (DEC_ADR_045_B236B).
    dialog: str | None = None


@dataclass
class PipelineView:
    """The facts about a session's pipeline that the classifier reads."""

    methodology: str
    state: str
    task: str = ""
    terminal: bool = False
    #: Terminal and not the abandon state: the methodology ran to its end.
    landed: bool = False
    red_phase: str = "red"
    test_runs: int = 0
    last_test: dict[str, Any] | None = None
    #: How many transitions the pipeline has made, and when its record was
    #: last written (``st_mtime_ns``; ``None`` if it could not be read). Two
    #: of the facts the gate cache's fingerprint is made of: evidence is
    #: recorded without a transition, so the write time is what moves.
    transitions: int = 0
    written_ns: int | None = None
    #: The newest run that named selectors, as a replay would repeat it
    #: (BUG_093): ``run`` (its index in the record), ``started`` (the
    #: pipeline's), ``selectors``, ``recorded`` (whether the run kept what its
    #: discovery found), ``needs_discovery`` (whether the project's scoped test
    #: command has a placeholder only discovery supplies), ``env`` (each
    #: discovered value under its variable, masked where the privacy patterns
    #: flag it) and ``masked`` (those variables). ``None`` with no scoped run.
    last_scoped: dict[str, Any] | None = None


@dataclass
class Row:
    """One line of the oracle's list."""

    kind: str
    project: str
    project_name: str = ""
    root: str = ""
    session_id: str | None = None
    name: str | None = None
    state: str | None = None
    stage: str | None = None
    worktree: str | None = None
    branch: str | None = None
    origin: str | None = None
    stranded: bool = False
    host_ended: bool = False
    plan_done: int = 0
    plan_total: int = 0
    plan_complete: bool = False
    heartbeat: float | None = None
    plan_touched: float | None = None
    pipeline: PipelineView | None = None
    hosts: list[HostView] = field(default_factory=list)
    last_activity: float | None = None
    #: A ``worktree`` row's path.
    path: str | None = None
    error: str | None = None
    #: On a ``host`` row: live sessions in the project with no live host.
    adoptable: list[str] = field(default_factory=list)
    #: On a ``host`` row: the ended session it was last bound to, if any.
    previous_session: str | None = None
    #: On a ``host`` row: the project whose live session lists this host,
    #: when another registered project's does (:func:`mark_claims`). Such a
    #: row may be BUG_040's misattributed host, so nothing destructive is
    #: offered on it.
    claimed_elsewhere: str | None = None
    #: On a ``host`` row: how many OTHER live orphan hosts of the same project
    #: could take its one adoptable session (:func:`mark_rivals`). Attach is
    #: offered only when there are none, so the match is unique both ways.
    adopt_rivals: int = 0
    #: On a ``session`` row of a store project: its place in the store's docs
    #: lock (:func:`docs_lock_views`), or ``None`` with no lease.
    docs_lock: dict[str, Any] | None = None
    #: On a ``session`` row: the project's open step debts (ADR-021 D4), one
    #: ``{step, count, since}`` per step. Debts are the project's, so every
    #: live session row of the project carries them. Left out of the row's
    #: document when there are none, so a project with no steps reads as
    #: before.
    step_debts: list[dict[str, Any]] = field(default_factory=list)
    #: On a ``session`` row: the session's latest ``session report``,
    #: ``{outcome, note, at, state}`` (ADR-027 D11), or ``None`` when it has
    #: made none. Left out of the row's document when ``None``.
    report: dict[str, Any] | None = None
    #: On a ``session`` row: the project's ``oracle.chain.stall_after``, the
    #: hours it may go without activity before it reads ``stalled`` (ADR-027
    #: ruling 11). Left out of the row's document when ``None``.
    stall_after: float | None = None
    #: On a ``session`` row: how many questions it filed with ``invariant ask``
    #: wait for the user, one put off among them (ADR-045 I8). Left out of the
    #: row's document when there are none.
    asks: int = 0

    @property
    def current_host(self) -> HostView | None:
        return next((h for h in self.hosts if h.current), None)

    @property
    def subject(self) -> str:
        """What a signal's key names: a session, a host, a worktree, a project."""
        host = self.hosts[0].host_session_id if self.hosts else None
        return subject_of(self.kind, self.session_id, host, self.path)

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        if not out["step_debts"]:
            del out["step_debts"]
        if out["report"] is None:
            del out["report"]
        if out["stall_after"] is None:
            del out["stall_after"]
        if not out["asks"]:
            del out["asks"]
        for host in out["hosts"]:
            if host["dialog"] is None:
                del host["dialog"]
        return out


def _hours(value: Any) -> float | None:
    """A configured number of hours, or ``None`` for anything else."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def subject_of(kind: str, session_id: str | None, host: str | None, path: str | None) -> str:
    """A row's subject: its session, else its first host, worktree or project."""
    if session_id:
        return session_id
    if kind == ROW_HOST and host:
        return f"host:{host}"
    if kind == ROW_WORKTREE:
        return f"worktree:{path}"
    return "project"


def row_key(row: dict[str, Any]) -> str:
    """A row of the assessed document, named stably: ``project|subject``.

    A row's position moves from one scan to the next; its project and subject
    do not. This is what the web page's actions name a row by, so the server
    finds the same row again in its own fresh read.
    """
    hosts = row.get("hosts") or []
    host = hosts[0].get("host_session_id") if hosts else None
    subject = subject_of(row.get("kind", ""), row.get("session_id"), host, row.get("path"))
    return f"{row.get('project', '')}|{subject}"


def conversation_row(document: Mapping[str, Any], key: str) -> dict[str, Any] | None:
    """The row of the conversation ``key`` names; ``None`` for none or several.

    That is the row of this key. A conversation no task has is named by its host, and its
    row goes by the task once its agent begins one: then it is that task's row, as long as
    the task's current host is this one, in the same project and alive (ADR-045 I26D). What
    is done with a row of the oracle's asks for the row's own key instead.
    """
    rows = [row for project in document.get("projects") or []
            for row in project.get("rows") or []]
    found = [row for row in rows if row_key(row) == key]
    if not found:
        found = [row for row in rows if row.get("kind") == ROW_SESSION and any(
            host.get("current") and host.get("alive") is True and key == (
                f"{row.get('project', '')}|"
                f"{subject_of(ROW_HOST, None, host.get('host_session_id'), None)}")
            for host in row.get("hosts") or [])]
    return found[0] if len(found) == 1 else None


@dataclass
class ProjectSnapshot:
    """One project's rows, and how long reading them took."""

    project: ProjectEntry
    rows: list[Row] = field(default_factory=list)
    scanned_at: float = 0.0
    elapsed: float = 0.0
    #: Whether the host's per-process records were used for this read:
    #: ``{used, records, detail}``.
    host_processes: dict[str, Any] = field(default_factory=dict)
    #: The skew this read was made under, if this process is older than the
    #: installed invariant; the same for every project of one read.
    skew: Skew | None = None
    #: Why the project was not read, when the skew is the likelier cause: the
    #: load's error. An unread project has no rows, and no error row.
    unread: str | None = None
    #: Of a scan of this project alone (:func:`scan_of`): the project whose live session lists a
    #: host, by the host, for those that were not scanned with it.
    elsewhere: Mapping[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project": self.project.to_dict(),
            "rows": [r.to_dict() for r in self.rows],
            "scanned_at": self.scanned_at,
            "elapsed": self.elapsed,
            "host_processes": dict(self.host_processes),
            "unread": self.unread,
        }


def session_stages(machine: Machine) -> dict[str, str]:
    """Every state of a session machine, mapped to where it sits in a life.

    Derived from structure so that a project's own session machine is read by
    the same rule as the shipped one:

    * **ended** — terminal, or the abandon state;
    * **landed** — the merge (a state :data:`MERGE_GATE` guards) and every
      state reachable after it short of the end: the work is on the base and
      only teardown is owed;
    * **reviewed** — a state with an edge into the merge;
    * **working** — a state with an edge into a reviewed one;
    * **early** — everything else: registered, isolated.
    """
    states = machine.states

    def ended(state_id: str) -> bool:
        return machine.is_terminal(state_id) or ABANDON_ROLE in states[state_id].roles

    merges = {s.id for s in states.values() if MERGE_GATE in s.entry_gates}
    landed: set[str] = set()
    pending = list(merges)
    while pending:
        state_id = pending.pop()
        if state_id in landed or state_id not in states or ended(state_id):
            continue
        landed.add(state_id)
        pending.extend(states[state_id].next)

    def leads_into(targets: set[str], exclude: set[str]) -> set[str]:
        return {
            s.id
            for s in states.values()
            if s.id not in exclude and not ended(s.id) and targets.intersection(s.next)
        }

    reviewed = leads_into(merges, landed)
    working = leads_into(reviewed, landed | reviewed)

    stages: dict[str, str] = {}
    for state_id in states:
        if ended(state_id):
            stages[state_id] = STAGE_ENDED
        elif state_id in landed:
            stages[state_id] = STAGE_LANDED
        elif state_id in reviewed:
            stages[state_id] = STAGE_REVIEWED
        elif state_id in working:
            stages[state_id] = STAGE_WORKING
        else:
            stages[state_id] = STAGE_EARLY
    return stages


def scan_project(
    entry: ProjectEntry,
    clock: Callable[[], float] = time.time,
    cache: ScanCache | None = None,
    skew: Skew | None = None,
) -> ProjectSnapshot:
    """One project's rows. Anything that stops the read is one error row.

    Under ``skew``, a load that failed the way an older build fails leaves the
    project ``unread`` instead (:func:`_older_build_failure`).

    A scan of its own: nothing it says is older than its beginning.
    """
    cache = cache if cache is not None else ScanCache()
    with onelook.look():
        cache.look([Path(entry.root)])
        return _scan_project(entry, clock, cache, skew)


def _scan_project(entry: ProjectEntry, clock: Callable[[], float], cache: ScanCache,
                  skew: Skew | None) -> ProjectSnapshot:
    """One project's part of the scan that is under way."""
    started = time.perf_counter()
    now = clock()
    snapshot = ProjectSnapshot(project=entry, scanned_at=now, skew=skew)
    try:
        snapshot.rows = _ProjectReader(entry, now, cache).rows()
        snapshot.host_processes = dict(cache.host_process_status)
    except Exception as exc:  # noqa: BLE001 - one broken project must not hide the rest
        if _older_build_failure(exc, skew):
            snapshot.unread = _describe(exc)
            snapshot.elapsed = time.perf_counter() - started
            return snapshot
        snapshot.rows = [
            Row(
                kind=ROW_ERROR,
                project=entry.key,
                project_name=entry.name,
                root=entry.root,
                error=_describe(exc),
            )
        ]
    snapshot.elapsed = time.perf_counter() - started
    return snapshot


def scan_all(
    index: ProjectIndex,
    clock: Callable[[], float] = time.time,
    cache: ScanCache | None = None,
    select: str | None = None,
) -> list[ProjectSnapshot]:
    """Every registered project, or the one ``select`` names (key, root or name)."""
    entries = [index.match(select)] if select else index.list()
    cache = cache if cache is not None else ScanCache()
    with onelook.look():
        cache.look([Path(entry.root) for entry in entries])
        skew = cache.build.check()
        cache.look_at_questions()
        return [_scan_project(entry, clock, cache, skew) for entry in entries]


def scan_of(
    index: ProjectIndex,
    key: str,
    clock: Callable[[], float] = time.time,
    cache: ScanCache | None = None,
) -> list[ProjectSnapshot]:
    """The registered project that ``key`` is of, as :func:`scan_all` would say of it
    (DEC_ADR_050_I5); none where it is of none.

    ``key`` is an action's: it begins with its project's, whatever signs that has in it. The one fact
    that is another project's is whether a session there uses a host nobody here has
    (:func:`mark_claims`), so where there is such a host, the others' live sessions are read for the
    hosts they list, and nothing else of them. What is kept of the others stays kept.
    """
    entries = index.list()
    mine = [entry for entry in entries if key == entry.key or key.startswith(f"{entry.key}|")]
    if not mine:
        return []
    cache = cache if cache is not None else ScanCache()
    with onelook.look():
        cache.look([Path(entry.root) for entry in mine], whole=False)
        skew = cache.build.check()
        cache.look_at_questions()
        found = [_scan_project(entry, clock, cache, skew) for entry in mine]
        if any(row.kind == ROW_HOST for snapshot in found for row in snapshot.rows):
            elsewhere = _owners([entry for entry in entries if entry not in mine], clock(), cache)
            for snapshot in found:
                snapshot.elsewhere = elsewhere
        return found


def _owners(entries: Iterable[ProjectEntry], now: float, cache: ScanCache) -> dict[str, str]:
    """The hosts the live sessions of ``entries`` list, each with the first project that does."""
    owners: dict[str, str] = {}
    for entry in entries:
        for host in _listed_hosts(entry, now, cache):
            owners.setdefault(host, entry.name or entry.key)
    return owners


def _listed_hosts(entry: ProjectEntry, now: float, cache: ScanCache) -> list[str]:
    """Those of one project; none where it cannot be read, as it then has no rows either."""
    try:
        return _ProjectReader(entry, now, cache).listed_hosts()
    except Exception:  # noqa: BLE001 - as in a scan, one broken project hides no other
        return []


class _NoManifest(ManifestError):
    """The recorded root has no manifest: the project's own, whatever the build."""


def _older_build_failure(exc: BaseException, skew: Skew | None) -> bool:
    """Whether a failed load is likelier the oracle's age than the project's.

    Never without a skew, and never for a root with no manifest. Once the
    installed tree has moved, any other failure: the restarted oracle reads
    the project again and reports its own errors. With only the rule gaps, a
    manifest refusing one of those ids.
    """
    if skew is None or isinstance(exc, _NoManifest):
        return False
    if CHANGED in skew.reasons:
        return True
    return isinstance(exc, UnknownRuleError) and exc.rule_id in skew.gaps


# -- reading one project ------------------------------------------------------


@dataclass(frozen=True)
class _Known:
    """What a scan needs of every session on record, live or over: a value
    (``patterns.rst#domain.value-object``)."""

    id: str
    state: str
    worktree: str | None
    #: The hosts it had, as :func:`_hosts_of` orders them.
    hosts: tuple[str, ...]


def _known(session: Session) -> _Known:
    return _Known(session.id, session.state, session.worktree, tuple(_hosts_of(session)))


class _ProjectReader:
    """The read of one project, over an inert store on its state root."""

    def __init__(self, entry: ProjectEntry, now: float, cache: ScanCache) -> None:
        root = Path(entry.root)
        # Loaded from the recorded root only: walking upward from a root that
        # lost its manifest would read some enclosing project's instead.
        if not Manifest.is_project_root(root):
            raise _NoManifest(
                f"no manifest at {root}; 'invariant oracle projects prune' drops it"
            )
        self.entry = entry
        self.root = root
        self.now = now
        self.cache = cache
        self.manifest = Manifest.locate(root)
        self.store = cache.records.of(Path(entry.key))
        self.sessions = SessionDomain(self.manifest, store=self.store)
        self.pipelines = PipelineDomain(self.manifest, store=self.store)
        self.attention = AttentionStore(self.store)
        self.stages = session_stages(self.sessions.machine)
        self._transcripts: dict[str, float] = {}
        self._ends: dict[str, dict[str, Any]] = {}
        self._processes: dict[str, list[HostProcess]] = {}
        self._privacy: PrivacyScanner | None = None
        self._docs: dict[str, dict[str, Any]] = {}
        self._debts: list[dict[str, Any]] = []

    def _row(self, kind: str, **fields: Any) -> Row:
        return Row(
            kind=kind,
            project=self.entry.key,
            project_name=self.entry.name,
            root=self.entry.root,
            **fields,
        )

    def rows(self) -> list[Row]:
        records, errors = self._records()
        live = self._live(records, errors)
        self._transcripts = self.cache.transcript_activity(self.root)
        self._ends = self.cache.transcript_ends(self.root)
        self._processes = self.cache.host_processes()
        self._docs = self._docs_lock(live)
        self._debts = steps_reader.debt_summary(steps_reader.open_debts(self.store))
        session_rows = [self._session_row(s) for s in live]
        rows = session_rows + self._orphans(records, live) + self._leaked(live) + errors
        for row in rows:
            for host in row.hosts:
                if host.alive is True and host.tty:
                    host.attach = self.cache.attachable(host.tty)
        return rows

    def _records(self) -> tuple[list[_Known], list[Row]]:
        """Every session on record, each read on its own so one bad file is one row, and of
        each what a scan needs of all: most are over, and only a live one is read whole."""
        records: list[_Known] = []
        errors: list[Row] = []
        for session_id in self.store.list_ids("sessions"):
            try:
                known = self.sessions.told(session_id, "known", _known)
            except (InvariantError, TypeError, ValueError) as exc:
                errors.append(self._row(ROW_ERROR, session_id=session_id, error=_describe(exc)))
                continue
            if known is not None:
                records.append(known)
        return records, errors

    def listed_hosts(self) -> list[str]:
        """The hosts its live sessions list, from their records alone."""
        records, errors = self._records()
        return [host for session in self._live(records, errors) for host in _hosts_of(session)]

    def _live(self, records: list[_Known], errors: list[Row]) -> list[Session]:
        """Those that are not over, each read whole; one that broke since is one row too."""
        live: list[Session] = []
        for one in records:
            if self._is_over(one.state):
                continue
            try:
                session = self.sessions.get(one.id)
            except (InvariantError, TypeError, ValueError) as exc:
                errors.append(self._row(ROW_ERROR, session_id=one.id, error=_describe(exc)))
                continue
            if session is not None and not self._is_over(session.state):
                live.append(session)
        return live

    def _is_over(self, state: str) -> bool:
        return self.stages.get(state, STAGE_EARLY) == STAGE_ENDED

    def _docs_lock(self, live: list[Session]) -> dict[str, dict[str, Any]]:
        """The live sessions' docs-lock views; none when the store cannot be read."""
        try:
            return docs_lock_views(self.manifest, live, self.now)
        except (InvariantError, OSError, TypeError, ValueError):
            return {}

    # -- sessions ----------------------------------------------------------

    def _session_row(self, session: Session) -> Row:
        hosts = [
            self._host(host_id, current=(host_id == session.host_session_id))
            for host_id in _hosts_of(session)
        ]
        return self._row(
            ROW_SESSION,
            session_id=session.id,
            name=session.name,
            state=session.state,
            stage=self.stages.get(session.state, STAGE_EARLY),
            worktree=session.worktree,
            branch=session.branch,
            origin=session.origin,
            stranded=session.is_stranded,
            host_ended=session.host_ended,
            plan_done=session.plan_done_count,
            plan_total=session.plan_total,
            plan_complete=session.plan_complete,
            heartbeat=session.heartbeat or None,
            plan_touched=session.plan_touched or None,
            pipeline=self._pipeline(session.id),
            hosts=hosts,
            docs_lock=self._docs.get(session.id),
            step_debts=[dict(row) for row in self._debts],
            report=dict(session.reports[-1]) if session.reports else None,
            stall_after=_hours(self.manifest.get("oracle.chain.stall_after")),
            asks=self.cache.asks.get((self.entry.key, session.id), 0),
            last_activity=_latest(
                [session.heartbeat, session.plan_touched]
                + [h.attention_written for h in hosts]
                + [h.transcript_written for h in hosts]
            ),
        )

    def _pipeline(self, session_id: str) -> PipelineView | None:
        try:
            pipeline = self.pipelines.current(session_id)
        except (InvariantError, TypeError, ValueError):
            return None
        if pipeline is None:
            return None
        evidence = pipeline.evidence if isinstance(pipeline.evidence, dict) else {}
        runs = evidence.get("test_runs")
        runs = runs if isinstance(runs, list) else []
        scanner = self._scanner()
        view = PipelineView(
            methodology=pipeline.methodology,
            state=pipeline.state,
            task=pipeline.task,
            test_runs=len(runs),
            transitions=len(pipeline.history) if isinstance(pipeline.history, list) else 0,
            written_ns=_mtime_ns(self.store.root / self.pipelines.relpath(session_id)),
        )
        self._tell_tests(view, pipeline.started, runs, scanner)
        try:
            machine = self.pipelines.machine_for(pipeline)
        except InvariantError:
            return view
        state = machine.states.get(pipeline.state)
        view.terminal = machine.is_terminal(pipeline.state)
        view.landed = view.terminal and state is not None and ABANDON_ROLE not in state.roles
        if machine.red_phase and machine.red_phase != view.red_phase:
            view.red_phase = machine.red_phase
            self._tell_tests(view, pipeline.started, runs, scanner)
        return view

    def _tell_tests(
        self, view: PipelineView, started: float, runs: list[Any], scanner: PrivacyScanner
    ) -> None:
        """The run the view tells and the scoped one a replay would repeat.

        The last run, unless another ecosystem's last one is red: that one
        stands until its own next run, whatever ran after it, and it is its own
        scoped run that is offered again (DEC_ADR_045_I3). With one ecosystem
        both are the newest there are.
        """
        declared = self.manifest.declared_ecosystems
        last = runs[-1] if runs and isinstance(runs[-1], dict) else None
        reds = {
            ecosystem: run
            for ecosystem, run in last_tests({"test_runs": runs}, declared).items()
            if len(declared) > 1
            and run.get("passed") is False
            and not run.get("read_as_red")
            and run.get("phase") != view.red_phase
        }
        owner = None
        if reds:
            owner = next((eco for eco, run in reds.items() if run is last), next(iter(reds)))
            last = dict(reds[owner])
        view.last_test = _shown_run(last, scanner) if last is not None else None
        mine = [
            run if owner is None or not isinstance(run, dict)
            or whose(run.get("ecosystem"), declared) == owner else None
            for run in runs
        ]
        view.last_scoped = self._last_scoped(started, mine, scanner)

    def _scanner(self) -> PrivacyScanner:
        if self._privacy is None:
            self._privacy = privacy_scanner(self.manifest)
        return self._privacy

    def _last_scoped(
        self, started: float, runs: list[Any], scanner: PrivacyScanner
    ) -> dict[str, Any] | None:
        """The newest run that named selectors, as :attr:`PipelineView.last_scoped`;
        an entry of ``runs`` that is no run is passed over."""
        for index in range(len(runs) - 1, -1, -1):
            run = runs[index]
            if not isinstance(run, dict):
                continue
            selectors = [s for s in run.get("selectors") or () if isinstance(s, str) and s]
            if not selectors:
                continue
            discovered = run.get("discovered")
            recorded = isinstance(discovered, dict)
            env, masked = shown_env(discovered if recorded else {}, scanner)
            ecosystem = run.get("ecosystem")
            ecosystem = ecosystem if isinstance(ecosystem, str) and ecosystem else None
            return {
                "run": index,
                "started": started,
                "selectors": selectors,
                "recorded": recorded,
                "needs_discovery": bool(self.manifest.discovers_for("test_one", ecosystem)),
                "env": env,
                "masked": masked,
            }
        return None

    # -- hosts -------------------------------------------------------------

    def _host(self, host_id: str, current: bool) -> HostView:
        record, written = self._attention_of(host_id)
        pid = record.get("pid") if record else None
        pid = pid if isinstance(pid, int) and not isinstance(pid, bool) else None
        view = HostView(
            host_session_id=host_id,
            current=current,
            attention=record,
            attention_written=written,
            transcript_written=self._transcripts.get(host_id),
            turn_end=self._ends.get(host_id),
            dialog=self.cache.dialogs.get((self.entry.key, host_id)),
        )
        self._liveness(view, pid, self._processes.get(host_id, []))
        self._inherited(view)
        return view

    def _inherited(self, view: HostView) -> None:
        """Read what a live host inherited, once its pid is known to be its own.

        A pid the per-process record verified (``record``, ``both``) is read.
        A pid only the attention record names is read when ``ps`` says it is
        ``claude`` and it started before that record's last write: the
        ordering BUG_099 vouches with, so a reused pid's environment is never
        taken for this host's. That is the case that matters, because a host
        that inherited ``CLAUDE_CODE_CHILD_SESSION`` writes no record. A probe
        without the read costs nothing more, so a session's host still costs
        no ``ps`` beyond its name check there.
        """
        if view.alive is not True or view.pid is None:
            return
        if getattr(self.cache.probe, "inherited_markers", None) is None:
            return
        if view.pid_source == PID_ATTENTION:
            facts = self.cache.facts(view.pid)
            started = getattr(facts, "started", None)
            written = view.attention_written
            if (facts is None or not facts.is_host or not isinstance(started, (int, float))
                    or written is None or started > written):
                return
        view.inherited_env = self.cache.inherited(view.pid)

    def _liveness(self, view: HostView, pid: int | None, records: list[HostProcess]) -> None:
        """Join the attention record's pid with the per-process records.

        One source names the pid, or both agree on it: that pid, and its
        liveness, the record's check being the stronger one when there is a
        record. They disagree, or two records are both alive: no pid and
        unknown liveness, with every candidate listed (IDEA_024). Neither
        names one and the record says the conversation ended: its last pid
        answers (:meth:`_after_the_end`).
        """
        found = [(r, *self.cache.process_alive(r.pid, r.start)) for r in records]
        live = [f for f in found if f[1] is True]
        if len(live) > 1:
            view.pid_source = PID_CONFLICT
            view.pid_conflict = [_candidate("record", r.pid, a) for r, a, _ in live]
            return
        chosen = live[0] if live else max(found, key=lambda f: f[0].started or 0.0, default=None)
        if chosen is None:
            if pid is not None:
                view.pid, view.alive = pid, self.cache.host_alive(pid)
                view.pid_source = PID_ATTENTION
            elif view.attention and view.attention.get("ended"):
                view.alive = self._after_the_end(view.attention)
            return
        process, alive, tty = chosen
        if pid is not None and pid != process.pid:
            view.pid_source = PID_CONFLICT
            view.pid_conflict = [
                _candidate("attention", pid, self.cache.host_alive(pid)),
                _candidate("record", process.pid, alive),
            ]
            return
        view.pid, view.alive, view.tty = process.pid, alive, tty
        view.pid_source = PID_BOTH if pid is not None else PID_RECORD
        view.launched_name, view.cwd = process.name, process.cwd
        view.started, view.process_start = process.started, process.start
        view.status = process.status

    def _after_the_end(self, record: dict[str, Any]) -> bool | None:
        """``False`` when the process behind an ended conversation is gone, else
        ``None`` (ADR-038 D17).

        The ended flag is no proof: ``SessionEnd`` fires on ``/clear`` too,
        where the process goes on under another conversation. Gone is
        ``last_pid`` not running, not the host's program, or started after
        the end: a reused pid. Never ``True``: a process that still runs is
        not known to hold this conversation.
        """
        pid = record.get("last_pid")
        if self.cache.host_alive(pid) is False:
            return False
        facts = self.cache.facts(pid) if isinstance(pid, int) else None
        started, ended = getattr(facts, "started", None), _epoch(record.get("turn_since"))
        if isinstance(started, (int, float)) and ended is not None and started > ended:
            return False
        return None

    def _verify_attention(self, view: HostView) -> None:
        """Vouch for a live orphan's attention pid with the process's own facts.

        No per-process record ties the pid to the host, so the evidence is
        read here, once in a scan, and only for these rows (BUG_099):

        * ``ps``: it is ``claude``, with a start and its terminal;
        * it started before the attention record was last written, so the
          host that wrote the pid is this process and not a later one on a
          reused pid;
        * Claude Code's records were read, and none names the pid for
          another host;
        * its working directory, for ``rooted_here``.

        All of it read: ``attention+ps``. The first that fails is named in
        ``unverified`` and the pid stays ``attention``. A process ``ps``
        says is not ``claude`` is a reused pid, so the host is not alive.
        """
        pid = view.pid
        facts = self.cache.facts(pid)
        if facts is None:
            view.unverified = UNVERIFIED_PS
            return
        if not facts.is_host:
            view.alive = False
            return
        started = getattr(facts, "started", None)
        if not facts.start or not isinstance(started, (int, float)):
            view.unverified = UNVERIFIED_START
            return
        view.process_start, view.tty = facts.start, facts.tty
        written = view.attention_written
        if written is None or started > written:
            view.unverified = UNVERIFIED_NEWER
            return
        if not self.cache.host_process_status.get("used"):
            view.unverified = UNVERIFIED_RECORDS
            return
        if any(r.pid == pid for records in self._processes.values() for r in records):
            view.unverified = UNVERIFIED_OTHER
            return
        cwd = self.cache.process_cwd(pid)
        if cwd is None:
            view.unverified = UNVERIFIED_CWD
            return
        view.cwd = cwd
        view.pid_source = PID_ATTENTION_PS

    def _attention_of(self, host_id: str) -> tuple[dict[str, Any] | None, float | None]:
        try:
            path = self.store.root / self.attention.relpath(host_id)
        except ValueError:
            return None, None
        written = _mtime(path)
        if written is None:
            return None, None
        try:
            record = self.attention.read(host_id)
        except (InvariantError, TypeError, ValueError):
            return None, written
        if record is None:
            return None, written
        shown = record.to_dict()
        # What a window heard is the answer's witness, and no reader's of a row.
        shown.pop("heard", None)
        return shown, written

    def _orphans(self, records: list[_Known], live: list[Session]) -> list[Row]:
        """Hosts no live session claims, while alive or recently heard from.

        A host bound only to a session that has ended is one of them, and the
        row names that session. A record whose host said ``SessionEnd`` is not:
        that host is over.
        """
        live_ids = {s.id for s in live}
        claimed = {h for s in live for h in _hosts_of(s)}
        ended_owner = {
            h: s.id for s in records if s.id not in live_ids for h in s.hosts
        }
        adoptable = [
            s.id
            for s in live
            if not s.is_stranded and (not s.host_session_id or s.host_ended)
        ]
        candidates = set(self.store.list_ids(ATTENTION_DIR)) | set(self._transcripts)
        homes: list[Path] | None = None
        rows = []
        for host_id in sorted(candidates - claimed):
            view = self._host(host_id, current=True)
            if view.attention and view.attention.get("ended"):
                continue
            if view.pid_source == PID_ATTENTION and view.alive is True:
                self._verify_attention(view)
            if view.cwd:
                homes = homes if homes is not None else self._homes(records)
                view.rooted_here = _inside(view.cwd, homes)
            last = _latest([view.attention_written, view.transcript_written])
            recent = last is not None and self.now - last <= ORPHAN_WINDOW_SECONDS
            if not (view.alive or recent):
                continue
            rows.append(
                self._row(
                    ROW_HOST,
                    hosts=[view],
                    last_activity=last,
                    adoptable=list(adoptable),
                    previous_session=ended_owner.get(host_id),
                )
            )
        return rows

    def _homes(self, records: list[_Known]) -> list[Path]:
        """Where a host of this project may have been started: the root, the
        worktrees git lists, and the worktree every session recorded."""
        paths = [self.root] + [Path(s.worktree) for s in records if s.worktree]
        try:
            listed = [Path(w.path) for w in self.cache.worktrees(self.root)]
        except Exception:  # noqa: BLE001 - the root and the records still answer
            listed = []
        return [Path(_resolved(str(p))) for p in paths + listed]

    # -- worktrees ---------------------------------------------------------

    def _leaked(self, live: list[Session]) -> list[Row]:
        """Linked worktrees on disk that no live session records."""
        owned = {_resolved(s.worktree) for s in live if s.worktree}
        rows = []
        for worktree in self.cache.worktrees(self.root):
            if worktree.is_main:
                continue
            path = _resolved(str(worktree.path))
            if path in owned or not Path(path).is_dir():
                continue
            rows.append(self._row(ROW_WORKTREE, path=path, branch=worktree.branch))
        return rows


def _hosts_of(session: Session) -> list[str]:
    """The current binding first, then the earlier ones, oldest first."""
    ordered = [session.host_session_id, *session.hosts]
    seen: list[str] = []
    for host_id in ordered:
        if host_id and isinstance(host_id, str) and host_id not in seen:
            seen.append(host_id)
    return seen


def _inside(path: str, homes: list[Path]) -> bool:
    """Whether ``path`` is one of ``homes`` or under one, by whole components."""
    target = Path(_resolved(path))
    return any(target == home or home in target.parents for home in homes)


def mark_claims(snapshots: Iterable[ProjectSnapshot]) -> None:
    """Name, on each orphan host row, the project whose live session lists it.

    A project's own live sessions never leave an orphan, so a host a live
    session lists is one another project attributed to it: a host started in
    one repository that works on another's session (BUG_040). Such a row is
    never offered anything destructive (ADR-009 D7). Each scan reads one
    project, so this joins them once they are all read. A snapshot that was made alone
    brings with it what the others say (:func:`scan_of`).
    """
    snapshots = list(snapshots)
    owners: dict[str, str] = {}
    for snapshot in snapshots:
        for row in snapshot.rows:
            if row.kind == ROW_SESSION:
                for host in row.hosts:
                    owners.setdefault(host.host_session_id, row.project_name or row.project)
    for snapshot in snapshots:
        for row in snapshot.rows:
            if row.kind == ROW_HOST and row.hosts:
                host = row.hosts[0].host_session_id
                row.claimed_elsewhere = owners.get(host) or snapshot.elsewhere.get(host)


def mark_rivals(snapshot: ProjectSnapshot) -> None:
    """Count, on each orphan host row, the other live orphans after its session.

    A host row lists the project's adoptable sessions; a session two live
    orphan hosts both list cannot be attached to both. Each row with exactly
    one adoptable session gets ``adopt_rivals``: how many other host rows of
    this project are known alive (``alive is True``) and list that session
    too. A host that is gone, or whose liveness is unknown, competes for
    nothing.
    """
    live = [
        row for row in snapshot.rows
        if row.kind == ROW_HOST and row.hosts and row.hosts[0].alive is True
    ]
    for row in snapshot.rows:
        if row.kind != ROW_HOST or len(row.adoptable) != 1:
            continue
        target = row.adoptable[0]
        row.adopt_rivals = sum(1 for other in live if other is not row and target in other.adoptable)


# -- a session's own values: replayed, never shown (BUG_093) -------------------


def privacy_scanner(manifest: Manifest) -> PrivacyScanner:
    """The project's own privacy patterns; when they cannot be built, a mask on all.

    A value is masked when the patterns flag it, so a scanner that cannot be
    made must not read as "nothing flagged": it fails closed, masking every
    value whole with the same redaction.
    """
    try:
        return PrivacyScanner.from_manifest(manifest)
    except (ValueError, re.error):
        return PrivacyScanner(patterns=(), extra=(r".+",))


def mask_value(scanner: PrivacyScanner, value: str) -> str | None:
    """``value`` with every span the patterns flag redacted, or ``None`` if none is.

    The redaction is ``core/privacy``'s own (each finding's ``redacted``: a
    short prefix kept, the rest blocked out), so the oracle shows a flagged
    value the way ``privacy scan`` reports one.
    """
    findings = scanner.scan_text(value)
    if not findings:
        return None
    by_line: dict[int, list[Any]] = {}
    for finding in findings:
        by_line.setdefault(finding.line, []).append(finding)
    lines = []
    for number, line in enumerate(value.splitlines(), start=1):
        parts, at = [], 0
        for finding in sorted(by_line.get(number, ()), key=lambda f: (f.column, -len(f.raw))):
            start = finding.column - 1
            if start < at:
                continue  # inside a span already redacted
            parts += [line[at:start], finding.redacted]
            at = start + len(finding.raw)
        lines.append("".join(parts) + line[at:])
    return "\n".join(lines)


def discovery_env(key: str) -> str | None:
    """The variable a replay exports a discovered ``key`` as, or ``None``.

    ``None`` for a key that is no variable name, and for one that would be
    the session pin itself, which a replay never lets a recorded value set.
    """
    if not isinstance(key, str) or not _ENV_NAME.fullmatch(key):
        return None
    name = DISCOVERY_ENV_PREFIX + key.upper()
    return None if name == SESSION_ENV else name


def shown_env(
    discovered: Mapping[str, Any], scanner: PrivacyScanner
) -> tuple[dict[str, str], list[str]]:
    """Each discovered value under its variable, as shown; and the masked names."""
    env: dict[str, str] = {}
    masked: list[str] = []
    for key, value in sorted(discovered.items()):
        name = discovery_env(key)
        if name is None or not isinstance(value, str):
            continue
        shown = mask_value(scanner, value)
        env[name] = value if shown is None else shown
        if shown is not None:
            masked.append(name)
    return env, masked


def _shown_run(run: dict[str, Any], scanner: PrivacyScanner) -> dict[str, Any]:
    """A recorded run as the document carries it: no flagged value in the clear.

    Its ``discovered`` values are masked, and so is each one where the
    resolved ``command`` spells it.
    """
    discovered = run.get("discovered")
    if not isinstance(discovered, dict):
        return dict(run)
    shown = dict(run)
    shown["discovered"] = {}
    command = run.get("command")
    for key, value in discovered.items():
        masked = mask_value(scanner, value) if isinstance(value, str) else None
        shown["discovered"][key] = value if masked is None else masked
        if masked is not None and value and isinstance(command, str):
            command = command.replace(value, masked)
    if isinstance(command, str):
        shown["command"] = command
    return shown


def replay_values(replay: Mapping[str, Any], names: Iterable[str],
                  shown: Mapping[str, str]) -> dict[str, str]:
    """The real values behind ``names``, read from the run ``replay`` names.

    ``replay`` is the step's reference to one recorded run: the project
    (``project``, its state root, and ``root``), the ``session``, the
    pipeline's ``started`` and the run's index, ``run``. A run is appended and
    never rewritten, and ``started`` tells one pipeline of a session from the
    next, so the reference names one set of values for good. Each value must
    still mask to what was ``shown``. Anything else is a :class:`StateError`
    and nothing runs: the person confirmed that run's values, no other.
    """
    try:
        root, key = Path(str(replay["root"])), Path(str(replay["project"]))
        session_id, started, index = str(replay["session"]), replay["started"], replay["run"]
    except (KeyError, TypeError) as exc:
        raise StateError(f"the step names no recorded run to take its values from ({exc})") from None
    if not Manifest.is_project_root(root):
        raise StateError(f"no manifest at {root}; the recorded values cannot be read")
    manifest = Manifest.locate(root)
    pipeline = PipelineDomain(manifest, store=InertStore(key)).current(session_id)
    if pipeline is None or pipeline.started != started:
        raise StateError(
            "the session's pipeline is not the one whose run was confirmed; "
            "open the step again")
    runs = (pipeline.evidence or {}).get("test_runs") or []
    run = runs[index] if isinstance(index, int) and 0 <= index < len(runs) else None
    discovered = run.get("discovered") if isinstance(run, dict) else None
    if not isinstance(discovered, dict):
        raise StateError("the confirmed run's values are not on record; open the step again")
    by_name = {discovery_env(k): v for k, v in discovered.items() if isinstance(v, str)}
    scanner = privacy_scanner(manifest)
    values: dict[str, str] = {}
    for name in names:
        value = by_name.get(name)
        if value is None or mask_value(scanner, value) != shown.get(name):
            raise StateError(
                f"{name} on record no longer matches what was confirmed; open the step again")
        values[name] = value
    return values


def _latest(values: Iterable[float | None]) -> float | None:
    present = [float(v) for v in values if v]
    return max(present) if present else None


def _mtime(path: Path) -> float | None:
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def _mtime_ns(path: Path) -> int | None:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return None


def _resolved(path: str) -> str:
    try:
        return str(Path(path).resolve())
    except OSError:
        return path


def _describe(exc: BaseException) -> str:
    return str(exc) or type(exc).__name__


def _source_status(used: bool, records: int, detail: str) -> dict[str, Any]:
    return {"used": used, "records": records, "detail": detail}


def _epoch(value: Any) -> float | None:
    """An attention record's time as an epoch; ``None`` for anything else."""
    try:
        return datetime.fromisoformat(value).timestamp() if isinstance(value, str) else None
    except ValueError:
        return None


def _candidate(source: str, pid: int, alive: bool | None) -> dict[str, Any]:
    return {"source": source, "pid": pid, "alive": alive}
