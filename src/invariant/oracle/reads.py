"""What the machine says of each project, as values (ADR-045 I5).

The reads there are (the scan's assessed rows, the chain as ``oracle/chainview``
reads it, the history, the backlog's titles) are documents made for other
pages. :class:`Reader` turns them into the frozen values below, once for every
device and route, and a feature is given those. So a feature decides what it
shows without knowing a document's keys, and this module, which knows them,
decides nothing: it says what is so, and never what that means for the user.

**Nothing is guessed.** What a read does not say is ``None`` here, or
:data:`UNTOLD` for a window. A project that cannot be read has no task, no
start and no session, and says where the reading failed.

The values are value objects (``patterns.rst#domain.value-object``). It reads
through what it is given, writes nothing, and imports nothing from ``hosts/``.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from ..core.errors import InvariantError
from ..core.plainwords import plain
from ..core.queue import CARRIED, DONE, FAILED, NEVER, PROPOSE, QUEUED, is_entry_id
from . import chain
from .history import Ended
from .lostwords import LOST_WORDS, UNKNOWN
from .scan import ROW_SESSION, row_key
from .sessionreads import Facts, about
from .signals import STALLED, STUCK, STUCK_REPORTED, WAITING
from .titles import sentence, short, titled
from .waits import Waiting, never_behind

#: One read serves every device and route for this long, and the titles longer:
#: a backlog is many files and its titles seldom change.
READ_SECONDS = 2.0
TITLE_SECONDS = 60.0

#: A session's window: seen alive, seen gone, or neither can be told.
OPEN = "open"
GONE = "gone"
UNTOLD = "untold"

#: What a session asks, beside the causes the ``waiting`` signal names
#: (``permission``, ``question``, ``input``, and ``filed`` for a question filed
#: with invariant): it reported that it does not get on without the user.
REPORT = "report"

#: The limit (``Idle.limit``) that is a loosened setting of the Mac's own, by the
#: chain's name for it. A feature takes it from here, since the chain is not lent.
UNALLOWED = chain.UNALLOWED

#: Where a project that cannot be read could not be read.
FROM_SCAN = "scan"

NO_TITLE = "A task with no title"
NO_NAME = "A conversation with no name"
#: As many colours as the design has, in the order the projects are registered.
TINTS = 5


# -- the values ------------------------------------------------------------------------


@dataclass(frozen=True)
class Wait:
    """One thing a task waits on that is not met: an entry or a work item, whether
    it can never be met, and its title where there is one."""

    on: str
    never: bool
    title: str | None

    @property
    def of_queue(self) -> bool:
        """Whether it is an entry, there or taken off, and no work item."""
        return is_entry_id(self.on)


@dataclass(frozen=True)
class Task:
    """An entry of the queue, or work the chain proposes from the backlog.

    ``id`` is the entry's and ``item`` the proposal's; one of the two is set.
    ``offered``: nobody decided that it is done, it is only suggested.
    ``loop`` are the entries that wait for each other, this one among them, and
    ``behind`` is the id of what keeps it from ever starting (``waits``).
    ``carried``: a later task has what this one left. ``landing`` is its
    landing's key while the reviews still show it.
    """

    project: str
    id: str | None
    item: str | None
    ref: str
    title: str
    state: str
    offered: bool = False
    waits: tuple[Wait, ...] = ()
    loop: tuple[str, ...] = ()
    behind: str | None = None
    session: str | None = None
    model: str | None = None
    signed: str | None = None
    reason: str | None = None
    retried: bool = False
    carried: bool = False
    ended: Ended | None = None
    since: float | None = None
    landing: str | None = None


@dataclass(frozen=True)
class Lost:
    """Why a followed job has no window: the chain's word for it, what happened and
    where to act in the app's (``lostwords``), and whether a try to reopen it is
    due by itself."""

    why: str
    words: str
    where: str
    due: bool
    since: float | None


@dataclass(frozen=True)
class Start:
    """A start the chain follows, each judged on its own (ADR-046 D8)."""

    id: str
    entry: str | None
    session: str | None
    starting: bool
    lost: Lost | None
    since: float | None


@dataclass(frozen=True)
class Session:
    """A session that has not ended. ``key`` is its row's on today's page.

    ``asks`` is what it wants of the user, ``note`` its own words for it.
    ``quiet``: nothing happened for longer than the project allows.
    """

    project: str
    id: str
    key: str
    title: str
    window: str
    turn: str | None
    asks: str | None
    note: str | None
    asks_since: float | None
    idle_since: float | None
    quiet: bool
    done: int
    parts: int


@dataclass(frozen=True)
class Idle:
    """What a chain that follows nothing waits for: the entry that is ``next``, an
    open window and whose session's it is, a limit by its name and what the chain
    says of it (``withheld``), how many starts in a row did not come up, and
    whether it starts by itself soon. Of a project whose tasks run side by side it is
    there while they run too: the entry the walk names, what holds the next start, and
    whether it ``stopped`` starting until a resume (ADR-046 I8)."""

    next: str | None
    window: bool
    session: str | None
    limit: str | None
    withheld: str | None
    failed: int
    due: bool
    stopped: bool = False


@dataclass(frozen=True)
class Offer:
    """An action the chain allows now, by the key it is confirmed by."""

    action: str
    arg: str | None
    key: str


@dataclass(frozen=True)
class Project:
    """One registered project. ``windows`` is how many of its open windows hold
    the chain, ``None`` where that is not known. ``unread`` says where reading
    it failed and ``error`` how, which is technical. ``loops`` are the entries
    that wait for each other, circle by circle, and ``holding`` the circle that
    keeps the whole project from starting anything, if one does. ``beside``: its
    tasks run side by side for now, and more may start; not so in a batch that is ending."""

    key: str
    name: str
    tint: int
    unread: str | None = None
    error: str | None = None
    tasks: tuple[Task, ...] = ()
    starts: tuple[Start, ...] = ()
    sessions: tuple[Session, ...] = ()
    loops: tuple[tuple[str, ...], ...] = ()
    holding: tuple[str, ...] = ()
    paused: bool = False
    idle: Idle | None = None
    windows: int | None = None
    offers: tuple[Offer, ...] = ()
    beside: bool = False

    @property
    def alone(self) -> bool:
        """Whether nothing else starts here while what runs goes on: one task at a time."""
        return len(self.starts) <= 1 and not self.beside

    def task(self, entry: str | None) -> Task | None:
        return next((t for t in self.tasks if entry is not None and t.id == entry), None)

    def session(self, session: str | None) -> Session | None:
        return next((s for s in self.sessions if s.id == session), None)

    def start_of(self, entry: str | None) -> Start | None:
        return next((s for s in self.starts if entry is not None and s.entry == entry), None)

    def offer(self, action: str, arg: str | None = None) -> str | None:
        """The key of ``action`` on ``arg``, while the chain offers it."""
        return _offered(self.offers, action, arg)


@dataclass(frozen=True)
class Usage:
    """The week's allowance: how much is used, in percent, and what holds every
    project because of it (``oracle/usage``'s ``over`` or ``unknown``), with the
    other thing that holds them all: ``loosened``, whether a setting in the
    user's own file is looser than they allowed, or nobody can say that none is."""

    hold: str | None
    weekly: float | None
    loosened: bool = False


@dataclass(frozen=True)
class Reads:
    """Everything a feature is given: one moment of the machine."""

    at: float
    projects: tuple[Project, ...]
    usage: Usage
    offers: tuple[Offer, ...] = ()
    #: Each session's facts (``sessionreads``), by its project and its id.
    facts: Mapping[tuple[str, str], Facts] = field(default_factory=dict)
    #: The settings in the user's own file that are looser than they allowed, by
    #: their keys, as far as that is known.
    loosened: tuple[str, ...] = ()

    def about(self, session: Session) -> Facts | None:
        return self.facts.get((session.project, session.id))

    def project(self, key: str) -> Project | None:
        return next((p for p in self.projects if p.key == key), None)

    def offer(self, action: str) -> str | None:
        """The key of an action on the machine itself, while it is offered."""
        return _offered(self.offers, action, None)


#: What a stop is of: a feature adds its actions to either.
Subject = Task | Session


def _offered(offers: Collection[Offer], action: str, arg: str | None) -> str | None:
    return next((o.key for o in offers if (o.action, o.arg) == (action, arg)), None)


# -- from the documents ------------------------------------------------------------------


def item_titles(root: str) -> dict[str, str]:
    """Each work item's title in the project at ``root``; empty when its backlog
    cannot be read, since a line without titles is still a line."""
    from ..core.manifest import Manifest
    from ..domains.workitem import WorkItemDomain

    try:
        return {i.id: i.title for i in WorkItemDomain(Manifest.locate(Path(root))).list()}
    except (InvariantError, OSError, ValueError):
        return {}


class Reader:
    """Reads the machine for the app, one read at a time and kept for
    :data:`READ_SECONDS`.

    ``document`` is the scan's assessed document and ``chains`` the chain over
    it (``chainview.ChainReader.read``); ``ended`` a project's newest end by
    entry (``history.History.of``); ``lost_words`` what is said of each reason
    a window is gone, with where to act; ``landings`` the keys of the landings the reviews
    still show; ``loosened`` the keys of the user's own settings nobody allowed.
    """

    def __init__(self, document: Callable[[], Mapping[str, Any]],
                 chains: Callable[[Mapping[str, Any]], Mapping[str, Any]], *,
                 ended: Callable[[str], Mapping[str, Ended]],
                 clock: Callable[[], float],
                 lost_words: Mapping[str, tuple[str, str]] = LOST_WORDS,
                 titles: Callable[[str], Mapping[str, str]] = item_titles,
                 landings: Callable[[Mapping[str, Any]], Collection[str]] = lambda document: (),
                 loosened: Callable[[], Iterable[str]] = tuple) -> None:
        self._document = document
        self._chains = chains
        self._ended = ended
        self._lost_words = lost_words
        self._clock = clock
        self._titles = titles
        self._landings = landings
        self._loosened = loosened
        self._lock = threading.Lock()
        self._kept: Reads | None = None
        self._changes = self._kept_of = 0
        self._kept_titles: dict[str, tuple[Mapping[str, str], float]] = {}

    def read(self) -> Reads:
        with self._lock:
            now = self._clock()
            if (self._kept is None or self._kept_of != self._changes
                    or not 0 <= now - self._kept.at < READ_SECONDS):
                self._kept_of = self._changes
                self._kept = self._read(now)
            return self._kept

    def drop(self) -> None:
        """What was read may be so no more: something was done from the app. Nobody
        waits here for a read that is under way; it is only not kept."""
        self._changes += 1

    def _read(self, now: float) -> Reads:
        document = self._document()
        chains = self._chains(document)
        landings = self._landings(document)
        projects = tuple(
            self._project(n, found, chains, landings, now)
            for n, found in enumerate(document.get("projects") or ()))
        usage = chains["usage"]
        loosened, held = self._loose()
        return Reads(now, projects, Usage(usage.get("hold"), usage.get("weekly"), held),
                     _offers(chains.get("offered")),
                     {(str(row.get("project")), row["session_id"]): about(row)
                      for found in document.get("projects") or ()
                      for row in found.get("rows") or ()
                      if row.get("kind") == ROW_SESSION and row.get("session_id")},
                     loosened)

    def _loose(self) -> tuple[tuple[str, ...], bool]:
        """Which they are, and whether they hold the chain. Where they cannot be
        read none is named, and they hold it all the same, as the chain has it."""
        try:
            keys = tuple(self._loosened())
        except (InvariantError, OSError, ValueError):
            return (), True
        return keys, bool(keys)

    def _project(self, n: int, found: Mapping[str, Any], chains: Mapping[str, Any],
                 landings: Collection[str], now: float) -> Project:
        named = found["project"]
        key, name, tint = named["key"], named.get("name") or "", n % TINTS
        state = chains["projects"].get(key)
        if found.get("unread") is not None or state is None:
            return Project(key, name, tint, FROM_SCAN, str(found.get("unread") or "not read"))
        if state.get("error"):
            return Project(key, name, tint, state.get("error_from") or FROM_SCAN, state["error"])
        rows = found.get("rows") or ()
        return Project(
            key, name, tint,
            tasks=_tasks(key, state, self._titles_of(named.get("root") or "", now),
                         self._ended(key), landings),
            starts=tuple(self._start(start) for start in state["current"]),
            sessions=tuple(_session(key, row) for row in rows
                           if row.get("kind") == ROW_SESSION and row.get("session_id")),
            loops=tuple(tuple(loop["entries"]) for loop in state["loops"]),
            holding=tuple((state["hold"] or {}).get("entries") or ()),
            paused=state["paused"] is not None,
            idle=_idle(state["idle"]) or _batch(state.get("beside")),
            windows=state["windows"],
            offers=_offers(state["offered"]),
            beside=not (state.get("beside") or {"winding": True})["winding"])

    def _titles_of(self, root: str, now: float) -> Mapping[str, str]:
        kept = self._kept_titles.get(root)
        if kept is None or not 0 <= now - kept[1] < TITLE_SECONDS:
            kept = self._kept_titles[root] = (self._titles(root), now)
        return kept[0]

    def _start(self, start: Mapping[str, Any]) -> Start:
        lost = start.get("lost")
        why = str(lost.get("why")) if lost else ""
        return Start(
            str(start.get("id")), start.get("entry"), start.get("session"),
            bool(start.get("starting")),
            Lost(why, *self._lost_words.get(why, self._lost_words[UNKNOWN]), lost.get("next_epoch") is not None,
                 _number(lost.get("since_epoch"))) if lost else None,
            _number(start.get("at_epoch")))


def _offers(offered: Any) -> tuple[Offer, ...]:
    return tuple(Offer(o["action"], o.get("arg"), o["key"]) for o in offered or ())


def _tasks(project: str, state: Mapping[str, Any], titles: Mapping[str, str],
           ends: Mapping[str, Ended], landings: Collection[str]) -> tuple[Task, ...]:
    """The queue's entries in its order, then what the backlog proposes."""
    entries = state["entries"]
    named = {e["id"]: titled(e, titles) or NO_TITLE for e in entries}
    proposed = {p["entry"]: _epoch(p.get("since")) for p in state["proposals"] if p.get("entry")}
    retried = {e.get("retry_of") for e in entries}
    loops = {entry: tuple(loop["entries"]) for loop in state["loops"]
             for entry in loop["entries"]}
    waits = {e["id"]: _waits(e, named, titles) for e in entries}
    waiting = {e["id"]: Waiting(tuple((w.on, w.never) for w in waits[e["id"]]),
                                loops.get(e["id"], ()))
               for e in entries if e["state"] == QUEUED}
    tasks = []
    for e in entries:
        landing = f"{project}|{e.get('session')}"
        signed = e.get("signed")
        tasks.append(Task(
            project, e["id"], None, e["ref"], named[e["id"]], e["state"],
            offered=e.get("mode") == PROPOSE or e["id"] in proposed,
            waits=waits[e["id"]], loop=loops.get(e["id"], ()),
            behind=never_behind(waiting, e["id"]),
            session=e.get("session"), model=e.get("model"),
            signed=signed.get("by") if isinstance(signed, Mapping) else None,
            reason=e.get("reason"), retried=e["id"] in retried,
            carried=e["state"] == DONE and str(e.get("reason") or "").startswith(CARRIED),
            ended=_end_of(e, ends), since=proposed.get(e["id"]),
            landing=landing if landing in landings else None))
    for p in state["proposals"]:
        if not p.get("entry"):
            tasks.append(Task(project, None, p["ref"], p["ref"],
                              titles.get(p["ref"]) or p.get("title") or NO_TITLE, QUEUED,
                              offered=True, since=_epoch(p.get("since"))))
    return tuple(tasks)


def _waits(entry: Mapping[str, Any], named: Mapping[str, str],
           titles: Mapping[str, str]) -> tuple[Wait, ...]:
    """What the entry still waits on. A read that names only what, and not how
    each stands, says nothing of never, so none is said to be."""
    unmet = entry.get("unmet")
    if unmet is None:
        unmet = [{"on": on} for on in entry.get("waits_on") or ()]
    return tuple(Wait(w["on"], w.get("state") == NEVER, named.get(w["on"]) or titles.get(w["on"]))
                 for w in unmet)


def _end_of(entry: Mapping[str, Any], ends: Mapping[str, Ended]) -> Ended | None:
    """The entry's end where the history knows the one that decided it: a start
    that was put back ended too, and not the task with it."""
    ended = ends.get(entry["id"])
    return (ended if ended is not None and entry["state"] in (DONE, FAILED)
            and ended.how == entry["state"] else None)


def _session(project: str, row: Mapping[str, Any]) -> Session:
    host = next((h for h in row.get("hosts") or () if h.get("current")), {})
    window = {True: OPEN, False: GONE}.get(host.get("alive"), UNTOLD) if host else GONE
    signals = row.get("signals") or ()
    waits = next((s.get("cause") for s in signals if s.get("kind") == WAITING), None)
    reported = any((s.get("kind"), s.get("cause")) == (STUCK, STUCK_REPORTED) for s in signals)
    report = (row.get("report") or {}) if reported and not waits else {}
    waiting = ((host.get("attention") or {}).get("waiting") or {}) if waits else {}
    return Session(
        project, row["session_id"], row_key(dict(row)), _session_title(row), window,
        row.get("turn_state"), waits or (REPORT if reported else None),
        report.get("note") or None, _epoch(waiting.get("since") or report.get("at")),
        _number(row.get("last_activity")), any(s.get("kind") == STALLED for s in signals),
        int(row.get("plan_done") or 0), int(row.get("plan_total") or 0))


def _session_title(row: Mapping[str, Any]) -> str:
    """The name its window was given, spelled as words, else its task's first
    sentence."""
    name = re.sub(r"[-_\s]+", " ", (row.get("name") or "").removesuffix(row["session_id"]))
    task = sentence((row.get("pipeline") or {}).get("task"))
    for said in (name.strip(), task):
        if said and plain(said):
            return short(said[0].upper() + said[1:])
    return NO_NAME


def _idle(idle: Mapping[str, Any] | None) -> Idle | None:
    if not idle:
        return None
    work = str(idle.get("work") or "").partition(" ")[0]
    window = idle.get("window") or {}
    return Idle(work if is_entry_id(work) else None, bool(idle.get("window")),
                window.get("session"), idle.get("limit"), idle.get("withheld") or None,
                int(idle.get("failed") or 0), idle.get("due_epoch") is not None)


def _batch(beside: Mapping[str, Any] | None) -> Idle | None:
    """What holds the next start of a batch, where an idle chain's hold is read."""
    return None if beside is None else Idle(
        beside["next"], False, None, beside["limit"], beside["withheld"], beside["failed"], False,
        stopped=beside["stopped"])


def _number(value: Any) -> float | None:
    return (float(value) if isinstance(value, (int, float)) and not isinstance(value, bool)
            else None)


def _epoch(value: Any) -> float | None:
    """A time as the records write them, an ISO text or seconds."""
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value).timestamp()
        except ValueError:
            return None
    return _number(value)
