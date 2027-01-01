"""What the machine says of each project, as values (ADR-045 I5).

The reads there are (the scan's assessed rows, the chain as ``oracle/chainview``
reads it, the history, the backlog's titles) are documents made for other
pages. :class:`Reader` turns them into the frozen values below, and a feature is
given those. When that is done, and which read a request gets, is ``oracle/ahead``'s. So a feature decides what it
shows without knowing a document's keys, and this module, which knows them,
decides nothing: it says what is so, and never what that means for the user.

**Nothing is guessed.** What a read does not say is ``None`` here, or
:data:`UNTOLD` for a window. A project that cannot be read has no task, no
start and no session, and says where the reading failed.

A feature takes from here how a stop is named, too (:func:`stop_key`,
:func:`session_stop`, of ``titles``), since three write one.

The values are value objects (``patterns.rst#domain.value-object``). It reads
through what it is given, writes nothing, and imports nothing from ``hosts/``.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from functools import partial
from typing import Any, Literal

from ..core import onelook
from ..core.errors import InvariantError
from ..core.plainwords import plain
from ..core.queue import (  # noqa: F401 - BLIND_RUNS is handed on to the features
    BACKLOG,
    BLIND_RUNS,
    CARRIED,
    DELIVERED,
    DONE,
    FAILED,
    NEVER,
    PROPOSE,
    QUEUED,
    SORTING,
    STARTED,
    increments_of,
    is_entry_id,
)
from ..core.queue import ITEM_CLOSED as CLOSED
from ..core.queue import ITEM_OPEN as OPEN_ITEM
from ..core.space import Space, why_nothing_starts
from ..core.suggestions import PutOff, times  # noqa: F401 - handed on to the features
from . import chain, projectreads
from .callreads import (  # noqa: F401
    DOCS,
    LEFT,
    REFUSED,
    REPLY,
    REPORT,
    Call,
    asked,
    calling,
    calls,
    silent,
    untold,
)
from .history import Ended
from .lostwords import LOST_WORDS, UNKNOWN
from .moments import (  # noqa: F401 - handed on to the features
    at,
    back_on,
    dated,
    day,
    lasted,
    local,
    since,
    whole_day,
)
from .scan import ROW_SESSION, row_key
from .sessionreads import (  # noqa: F401
    CONFLICT,
    Facts,
    Left,
    Sign,
    about,
    left_of,
    signs_of,
    spelled,
    window_of,
)
from .signals import TEARDOWN_PENDING, WAITING_ANSWERED
from .titles import (  # noqa: F401 - session_stop and stop_key are handed on to the features
    sentence,
    session_stop,
    short,
    stop_key,
    stop_of,
    titled,
    whole_title,
)
from .usage import UNCHECKED
from .waits import Waiting, never_behind

#: A session's window: seen alive, seen gone, or neither can be told.
OPEN = "open"
GONE = "gone"
UNTOLD = "untold"

#: Why the chain has no window where that is not that it closed.
_NOT_CLOSED = frozenset({chain.LOST_BESIDE, chain.LOST_UNKNOWN, chain.LOST_UNSTARTED})

#: How a conversation that is not open comes back (:func:`comes_back`).
ITSELF, RESUMED = "itself", "resumed"

#: How the conversation of a task that has landed holds the line (``Project.landing``), by the
#: chain's words, and what it says of one that is over.
Landing = Literal["ongoing", "ending"]
LANDINGS, _OVER = ("ongoing", "ending"), "ended"

#: The limit (``Idle.limit``) that is a loosened setting of the Mac's own, by the
#: chain's name for it. A feature takes it from here, since the chain is not lent.
UNALLOWED = chain.UNALLOWED

#: Where a project that cannot be read could not be read.
FROM_SCAN = "scan"

NO_TITLE = "A task with no title"
NO_NAME = "A conversation with no name"
#: As many colours as the design has, in the order the projects are registered.
TINTS = 5
#: How a work item stands (:class:`Item`), handed on to the features.
ITEM_STANDINGS = (OPEN_ITEM, DELIVERED, CLOSED)
#: What stands between the needs an item names in one field.
_BETWEEN = re.compile(r"[,;\s]+")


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
class Item:
    """A work item: its title, how it stands (:data:`OPEN_ITEM`, :data:`DELIVERED` or
    :data:`CLOSED`), the needs it says decide it, and its whole ``text`` as it was written."""

    title: str
    stands: str
    designs: tuple[str, ...] = ()
    text: str = ""


@dataclass(frozen=True)
class Task:
    """An entry of the queue, or work the chain proposes from the backlog.

    ``id`` is the entry's and ``item`` the proposal's; one of the two is set.
    ``offered``: nobody decided that it is done, it is only suggested. ``aside``: that is its
    own mode, so the line goes past it. ``mirrored``: the backlog put it on the line, which
    then starts it by a setting of its own. ``by_hand``: by that setting, or the line's own, only
    the user starts it.
    ``loop`` are the entries that wait for each other, this one among them, and
    ``behind`` is the id of what keeps it from ever starting (``waits``).
    ``carried``: a later task has what this one left. ``landing`` is its
    landing's key while the reviews still show it, and ``commit`` what it landed as, where that
    was kept. ``route``, ``model`` and ``effort`` are its own, or ``None`` as the project has
    them, the route and the effort in words ("A new feature", "Extra high"). ``serves`` is
    the work item it is for where its ``ref`` is none, and ``increments`` are those of a
    decision's record it carries. ``brief`` is what its agent is told first, ``by`` who put it on
    the line (``user``, ``oracle``, ``backlog``, else a session's id), and ``blind`` how often a
    look at its bug saw nothing, of :data:`BLIND_RUNS` times it is looked at. ``retry_of`` is
    the entry whose failed work it does again, and ``triage_of`` the one it looks into.

    Of a suggestion (BUG_287): until when it is ``put_off``, ``None`` once it is counted,
    ``awaited``, the entries that wait for it, and ``behind_it``, the suggestions that wait for
    it or for one of these. ``whole`` is its title uncut, where it is read in full.
    """

    project: str
    id: str | None
    item: str | None
    ref: str
    title: str
    state: str
    offered: bool = False
    aside: bool = False
    mirrored: bool = False
    by_hand: bool = False
    waits: tuple[Wait, ...] = ()
    loop: tuple[str, ...] = ()
    behind: str | None = None
    session: str | None = None
    route: str | None = None
    model: str | None = None
    effort: str | None = None
    signed: str | None = None
    reason: str | None = None
    retried: bool = False
    carried: bool = False
    ended: Ended | None = None
    since: float | None = None
    landing: str | None = None
    commit: str | None = None
    serves: str | None = None
    increments: tuple[str, ...] = ()
    brief: str | None = None
    by: str | None = None
    blind: int = 0
    retry_of: str | None = None
    triage_of: str | None = None
    put_off: PutOff | None = None
    awaited: tuple[str, ...] = ()
    behind_it: tuple[str, ...] = ()
    whole: str = ""

    @property
    def suggested(self) -> bool:
        """Whether nobody decided it yet, whatever else it waits for."""
        return self.offered and self.state == QUEUED

    @property
    def sorts_notes(self) -> bool:
        """Whether it is the one that sorts the user's notes, and builds nothing."""
        return self.ref == SORTING


@dataclass(frozen=True)
class Lost:
    """Why a followed job has no window: the chain's word for it, what happened and
    where to act in the app's (``lostwords``), whether a try to reopen it is
    due by itself, since when it is gone, and when the next try is."""

    why: str
    words: str
    where: str
    due: bool
    since: float | None
    next: float | None = None


@dataclass(frozen=True)
class Start:
    """A start the chain follows, each judged on its own (ADR-046 D8). ``state`` is the
    chain's word for it and ``name`` what its conversation was opened as. ``tries`` is how often
    that was reopened, and ``spent`` that it is not tried once more, which the chain itself says
    a minute later. ``proves``: a bug is proved first."""

    id: str
    entry: str | None
    session: str | None
    starting: bool
    lost: Lost | None
    since: float | None
    state: str | None = None
    name: str | None = None
    tries: int = 0
    spent: bool = False
    proves: bool = False

    @property
    def comes(self) -> bool:
        """Whether its conversation opens, or opens again, by itself."""
        return self.starting or (self.lost.due if self.lost is not None else not self.spent)


@dataclass(frozen=True)
class Session:
    """A session that has not ended. ``key`` is its row's on today's page.

    ``calls`` is all that calls for the user now (``callreads.calling``), what is said
    first at its beginning: whoever says that a task calls takes it from there. ``asks``
    is what its agent waits for of it, ``note`` its own words for it. ``quiet``: nothing
    happened for longer than it should. ``signoff`` is the request for the user's
    signature that waits for it. ``landed``: its work is in, and only what it left on the
    Mac is to go. ``left``: its conversation is open and no agent is in it any more.
    ``route`` is the one it is on, in words, ``None`` while it is on none. ``landed_at`` is when
    it landed, where the inspections still know it.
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
    calls: tuple[Sign, ...] = ()
    signoff: str | None = None
    landed: bool = False
    left: bool = False
    route: str | None = None
    landed_at: float | None = None


@dataclass(frozen=True)
class Idle:
    """What a chain that follows nothing waits for: the entry that is ``next``, an
    open window and whose session's it is, a limit by its name and what the chain
    says of it (``withheld``), how many starts in a row did not come up, and
    whether it starts by itself soon. ``sole`` says that the limit is all that holds it, as far as
    the chain knows; where it does not say, it may be more. Of a project whose tasks run side by side it is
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
    sole: bool = False


@dataclass(frozen=True)
class Pause:
    """Who paused a project, since when and why, as the chain's record has it; ``None`` where an
    older one does not say."""

    by: str | None
    since: float | None
    reason: str | None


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
    tasks run side by side for now, and more may start; not so in a batch that is ending.
    ``items`` is its backlog by id, empty where it cannot be read. ``pause`` is who paused it,
    since when and why, while it is ``paused``. ``landing`` is how the conversation of a task that
    has landed still holds the line: work in it is ``ongoing``, or it is ``ending``."""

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
    items: Mapping[str, Item] = field(default_factory=dict)
    pause: Pause | None = None
    landing: Landing | None = None

    @property
    def stayed(self) -> tuple[Session, ...]:
        """The sessions that nothing on the first screen leads to (ADR-045 ruling 47): not known
        to be open, nothing of them calls, and landed or of no task that is under way on the
        line. Any other has its card, or a stop around now."""
        on_line = {found.id for task in self.tasks if task.state == STARTED
                   and (found := self.session_of(task)) is not None}
        return tuple(one for one in self.sessions
                     if one.window != OPEN and not one.calls and one.signoff is None
                     and (one.landed or one.id not in on_line))

    @property
    def alone(self) -> bool:
        """Whether nothing else starts here while what runs goes on: one task at a time."""
        return len(self.starts) <= 1 and not self.beside

    def task(self, entry: str | None) -> Task | None:
        return next((t for t in self.tasks if entry is not None and t.id == entry), None)

    def session(self, session: str | None) -> Session | None:
        return next((s for s in self.sessions if s.id == session), None)

    def session_of(self, task: Task) -> Session | None:
        """The session a task that was started is worked on in."""
        start = self.start_of(task.id)
        return self.session((start.session if start is not None else None) or task.session)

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
    user's own file is looser than they allowed, or nobody can say that none is, which
    ``unchecked`` tells: these settings cannot be read, and ``hold`` is ``unchecked`` too where
    the limit is not known for it.

    ``five_hour`` is the plan's second share, ``resets`` and ``five_hour_resets`` are when
    each starts anew, ``read_at`` is when both were read, and ``cap`` the share at which the
    lines stop. ``ahead`` says that the user let the lines go on without it and that no reading
    came since, and ``ahead_since`` when they did. All but the first three are ``None`` where
    the read does not say.

    ``space`` is a third thing that can hold them all: how much is free on this machine, against the
    user's own limits (ADR-051 D8). ``None`` where nobody was asked."""

    hold: str | None
    weekly: float | None
    loosened: bool = False
    unchecked: bool = False
    resets: float | None = None
    five_hour: float | None = None
    five_hour_resets: float | None = None
    read_at: float | None = None
    cap: float | None = None
    ahead: bool = False
    ahead_since: float | None = None
    space: Space | None = None

    @property
    def short(self) -> bool:
        """Whether nothing starts by itself for want of space."""
        return self.space is not None and self.space.holds_starts


@dataclass(frozen=True)
class Older:
    """What Oracle was ``started`` from and what is ``installed`` now, each a build by its
    digest, while the two differ, and the rules it ``lacks``."""

    started: str | None
    installed: str | None
    lacks: tuple[str, ...]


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
    #: The rows that wait for the user or suffer from something (``callreads``).
    calls: tuple[Call, ...] = ()
    #: What outlived its task and calls for nobody (``sessionreads.left_of``), in the scan's order.
    left: tuple[Left, ...] = ()
    #: That Oracle is older than what is installed on this Mac.
    older: Older | None = None

    def task_of(self, key: str) -> tuple[Project, Task | None, Session] | None:
        """The task a stop's key names, by its entry or by its session, with the entry it
        has on the line; ``None`` where no conversation of it is on record."""
        named, by_session, entry = stop_of(key)
        project = self.project(named)
        if project is None:
            return None
        under_way = [(task, project.session_of(task)) for task in project.tasks
                     if task.state == STARTED]
        if by_session is not None:
            session = project.session(by_session)
            task = next((task for task, one in under_way
                         if one is not None and one.id == by_session), None)
        else:
            task, session = next(((task, one) for task, one in under_way if task.id == entry),
                                 (None, None))
        return (project, task, session) if session is not None else None

    def entry_of(self, key: str) -> tuple[Project, Task] | None:
        """The task a stop's key names by its entry, however it stands; ``None`` where the
        key names no entry or the line has it no more."""
        named, _, entry = stop_of(key)
        project = self.project(named)
        task = project.task(entry) if project is not None else None
        return (project, task) if task is not None else None

    def about(self, session: Session) -> Facts | None:
        return self.facts.get((session.project, session.id))

    def project(self, key: str) -> Project | None:
        return next((p for p in self.projects if p.key == key), None)

    def offer(self, action: str) -> str | None:
        """The key of an action on the machine itself, while it is offered."""
        return _offered(self.offers, action, None)


def comes_back(project: Project, session: Session) -> str | None:
    """How the conversation of ``session`` comes back where it is not open: by itself, once
    the user resumes the project, or not at all, as where its work has landed."""
    return None if session.landed else _back(project.starts, project.paused, session.id, session.window)


def _back(starts: Iterable[Start], paused: bool, session: str, window: str) -> str | None:
    start = next((one for one in starts if one.session == session), None)
    if start is None or window == OPEN:
        return None
    lost = start.lost
    if paused and (lost is None or lost.due or lost.why == "paused"):
        return RESUMED
    return ITSELF if start.comes else None


def followed(start: Start | None) -> tuple[tuple[str, str | None], ...]:
    """What the chain keeps of a start, by its name in the technical details: every screen that
    has them says it alike. How its conversation comes back is there once it is gone."""
    if start is None:
        return ()
    lost = start.lost
    return (
        ("Start", ", ".join(filter(None, (start.id, start.state)))), ("Opened as", start.name),
        ("Conversation gone since", at(lost.since) if lost is not None else None),
        ("Why it is gone", lost.why if lost is not None else None),
        ("Tries to reopen it", str(start.tries) if lost is not None or start.tries else None),
        ("Next try", (at(lost.next) or "none") if lost is not None else None))


#: What a stop is of: a feature adds its actions to either.
Subject = Task | Session


def _offered(offers: Collection[Offer], action: str, arg: str | None) -> str | None:
    return next((o.key for o in offers if (o.action, o.arg) == (action, arg)), None)


# -- from the documents ------------------------------------------------------------------


def backlog(root: str) -> dict[str, Item]:
    """Each work item of the project at ``root``; empty when its backlog cannot be
    read, since a line without titles is still a line."""
    try:
        found = projectreads.backlog_of(root)
    except (InvariantError, OSError, ValueError):
        return {}
    return {i.id: Item(i.title, found.standings[i.id][0], _designs(i.fields), (i.body or "").strip())
            for i in found.items}


def _designs(fields: Mapping[str, Any] | None) -> tuple[str, ...]:
    said = (fields or {}).get("decided_by")
    named = said if isinstance(said, (list, tuple)) else _BETWEEN.split(str(said or ""))
    return tuple(str(need) for need in named if need)


def item_titles(root: str) -> dict[str, str]:
    """Each work item's title in the project at ``root``, as :func:`backlog` has it."""
    return {key: item.title for key, item in backlog(root).items()}


class Reader:
    """Makes the app's values of one document of the machine, one at a time.

    ``chains`` is the chain over the scan's assessed document (``chainview.ChainReader.read``); ``ended`` a project's newest end by
    entry (``history.History.of``); ``lost_words`` what is said of each reason
    a window is gone, with where to act; ``landings`` the keys of the landings the reviews
    still show, each with its commit where that is a mapping, and ``landed`` when each was, in
    seconds; ``loosened`` the keys of the user's own settings nobody allowed; ``space`` how much is
    free, asked with each read. ``items`` is a project's backlog, which its titles are
    taken from; whoever hands over ``titles`` alone has no items.
    ``effort_words`` says what one of the host's effort levels is called, and ``route_words``
    what a route is.
    ``seen`` gives a row as its conversation shows it now, which may be later than its
    record, so that every feature reads the same of it; ``signoffs`` the open requests
    for the user's signature, by the session each is for.
    """

    def __init__(self, chains: Callable[[Mapping[str, Any]], Mapping[str, Any]], *,
                 ended: Callable[[str], Mapping[str, Ended]],
                 lost_words: Mapping[str, tuple[str, str]] = LOST_WORDS,
                 titles: Callable[[str], Mapping[str, str]] | None = None,
                 items: Callable[[str], Mapping[str, Item]] | None = None,
                 landings: Callable[[Mapping[str, Any]], Collection[str]] = lambda document: (),
                 landed: Callable[[Mapping[str, Any]], Mapping[str, float]] = lambda document: {},
                 loosened: Callable[[], Iterable[str]] = tuple,
                 space: Callable[[], Space | None] = lambda: None,
                 seen: Callable[[Mapping[str, Any]], Mapping[str, Any]] = lambda row: row,
                 signoffs: Callable[[], Mapping[str, str]] = dict,
                 effort_words: Callable[[str], str] = str,
                 route_words: Callable[[str], str] = str) -> None:
        self._chains = chains
        self._ended = ended
        self._lost_words = lost_words
        self._titles = titles
        self._items = items or (backlog if titles is None else lambda root: {})
        self._landings = landings
        self._landed = landed
        self._loosened = loosened
        self._space = space
        self._seen = seen
        self._signoffs = signoffs
        self._effort_words = effort_words
        self._route_words = route_words

    def read(self, document: Mapping[str, Any], now: float) -> Reads:
        """What ``document`` says, whose scan began at ``now``. What is read beside it is no older: it
        is a look of its own, in which each of its readers asks what it needs (DEC_ADR_050_D3, D9)."""
        with onelook.look():
            return self._read(document, now)

    def _read(self, document: Mapping[str, Any], now: float) -> Reads:
        onelook.ahead(partial(projectreads.places_of, str(root))
                      for found in document.get("projects") or ()
                      if (root := (found.get("project") or {}).get("root")))
        chains = self._chains(document)
        landings, landed = self._landings(document), self._landed(document)
        document = {**document, "projects": [
            {**found, "rows": [self._seen(row) for row in found.get("rows") or ()]}
            for found in document.get("projects") or ()]}
        signoffs, space = self._signoffs(), self._space()
        projects = tuple(
            self._project(n, found, chains, landings, landed, signoffs, now, space)
            for n, found in enumerate(document.get("projects") or ()))
        loosened, unread = self._loose()
        return Reads(now, projects, _usage(chains["usage"], bool(loosened), unread, space),
                     _offers(chains.get("offered")),
                     {(str(row.get("project")), row["session_id"]): about(row)
                      for found in document.get("projects") or ()
                      for row in found.get("rows") or ()
                      if row.get("kind") == ROW_SESSION and row.get("session_id")},
                     loosened, calls(document),
                     tuple(left for found in document.get("projects") or ()
                           if found.get("unread") is None for row in found.get("rows") or ()
                           if (left := left_of(row)) is not None), _older(document))

    def _loose(self) -> tuple[tuple[str, ...], bool]:
        """Which they are, and whether nobody can say. None is named then, and they
        hold the chain all the same, as the chain has it."""
        try:
            keys = tuple(self._loosened())
        except (InvariantError, OSError, ValueError):
            return (), True
        return keys, False

    def _project(self, n: int, found: Mapping[str, Any], chains: Mapping[str, Any],
                 landings: Collection[str], landed: Mapping[str, float],
                 signoffs: Mapping[str, str], now: float, space: Space | None) -> Project:
        named = found["project"]
        key, name, tint = named["key"], named.get("name") or "", n % TINTS
        state = chains["projects"].get(key)
        if found.get("unread") is not None or state is None:
            return Project(key, name, tint, FROM_SCAN, str(found.get("unread") or "not read"))
        if state.get("error"):
            return Project(key, name, tint, state.get("error_from") or FROM_SCAN, state["error"])
        rows = [row for row in found.get("rows") or ()
                if row.get("kind") == ROW_SESSION and row.get("session_id")]
        windows = {row["session_id"]: _window(row) for row in rows}
        starts = tuple(self._start(start, windows.get(start.get("session") or ""))
                       for start in state["current"])
        paused = state["paused"] is not None
        items, titles = self._backlog_of(named.get("root") or "")
        return Project(
            key, name, tint, items=items,
            tasks=_tasks(key, state, titles,
                         self._ended(key), landings, self._effort_words, self._route_words),
            starts=starts,
            sessions=tuple(_session(
                key, row, windows[row["session_id"]], signoffs.get(row["session_id"]),
                _back(starts, paused, row["session_id"], windows[row["session_id"]]) == ITSELF,
                self._route_words, landed.get(f"{key}|{row['session_id']}"))
                           for row in rows),
            loops=tuple(tuple(loop["entries"]) for loop in state["loops"]),
            holding=tuple((state["hold"] or {}).get("entries") or ()),
            paused=paused,
            idle=_as_now(_idle(state["idle"]) or _batch(state.get("beside")), space),
            windows=state["windows"],
            offers=_offers(state["offered"]),
            beside=not (state.get("beside") or {"winding": True})["winding"],
            pause=_pause(state["paused"]), landing=_landing(state.get("landed") or ()))

    def _backlog_of(self, root: str) -> tuple[Mapping[str, Item], Mapping[str, str]]:
        """The items of the backlog and what each is called, out of one read of it."""
        items = self._items(root)
        return items, (self._titles(root) if self._titles is not None
                       else {key: item.title for key, item in items.items()})

    def _start(self, start: Mapping[str, Any], window: str | None) -> Start:
        """The chain keeps why it lost a conversation for some minutes after that has changed.
        That it closed is not said once nobody can tell of it, nor the other way round."""
        lost = start.get("lost")
        why = str(lost.get("why")) if lost else ""
        if (window == UNTOLD and why not in _NOT_CLOSED
                or window == GONE and why == chain.LOST_UNKNOWN):
            lost = None
        return Start(
            str(start.get("id")), start.get("entry"), start.get("session"),
            bool(start.get("starting")),
            Lost(why, *self._lost_words.get(why, self._lost_words[UNKNOWN]), lost.get("next_epoch") is not None,
                 _number(lost.get("since_epoch")), _number(lost.get("next_epoch"))) if lost else None,
            _number(start.get("at_epoch")), start.get("state") or None, start.get("name") or None,
            int(start.get("tries") or 0), bool(start.get("spent")), bool(start.get("reproduce")))


def _landing(landed: Iterable[Mapping[str, Any]]) -> Landing | None:
    """How the first of them that is not over holds the line; one that is kept open does not."""
    return next((one["state"] for one in landed if one.get("state") in LANDINGS
                 and one.get("outcome") != _OVER), None)


def _older(document: Mapping[str, Any]) -> Older | None:
    skew = (document.get("oracle") or {}).get("skew")
    return None if not skew else Older(
        (skew.get("started") or {}).get("digest"), (skew.get("installed") or {}).get("digest"),
        tuple(map(str, skew.get("rules") or ())))


def _pause(paused: Mapping[str, Any] | None) -> Pause | None:
    return None if paused is None else Pause(
        paused.get("by") or None, _epoch(paused.get("since")), paused.get("reason") or None)


def _usage(said: Mapping[str, Any], loosened: bool, unread: bool, space: Space | None) -> Usage:
    unchecked = unread or said.get("hold") == UNCHECKED
    return Usage(
        said.get("hold"), said.get("weekly"), loosened or unchecked, unchecked,
        resets=_number(said.get("weekly_resets_at")), five_hour=_number(said.get("five_hour")),
        five_hour_resets=_number(said.get("five_hour_resets_at")),
        read_at=_number(said.get("read_at")), cap=_number(said.get("cap")),
        ahead=bool(said.get("greenlight")) and said.get("hold") is None,
        ahead_since=_epoch(said.get("greenlight")), space=space)


def _offers(offered: Any) -> tuple[Offer, ...]:
    return tuple(Offer(o["action"], o.get("arg"), o["key"]) for o in offered or ())


def _tasks(project: str, state: Mapping[str, Any], titles: Mapping[str, str],
           ends: Mapping[str, Ended], landings: Collection[str],
           effort_words: Callable[[str], str], route_words: Callable[[str], str]
           ) -> tuple[Task, ...]:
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
            aside=e.get("mode") == PROPOSE, mirrored=e.get("added_by") == BACKLOG,
            by_hand=bool(e.get("by_hand")),
            waits=waits[e["id"]], loop=loops.get(e["id"], ()),
            behind=never_behind(waiting, e["id"]),
            session=e.get("session"),
            route=route_words(e["methodology"]) if e.get("methodology") else None,
            model=e.get("model"),
            effort=effort_words(e["effort"]) if e.get("effort") else None,
            signed=signed.get("by") if isinstance(signed, Mapping) else None,
            reason=e.get("reason"), retried=e["id"] in retried,
            carried=e["state"] == DONE and str(e.get("reason") or "").startswith(CARRIED),
            ended=_end_of(e, ends), since=proposed.get(e["id"]),
            landing=landing if landing in landings else None,
            commit=landings.get(landing) if isinstance(landings, Mapping) else None,
            serves=e.get("serves"), increments=increments_of(e.get("increment")),
            brief=e.get("brief") or None, by=e.get("added_by"), blind=int(e.get("blind") or 0),
            retry_of=e.get("retry_of"), triage_of=e.get("triage_of"),
            put_off=PutOff(**e["put_off"]) if e.get("put_off") else None,
            awaited=tuple(e.get("awaited") or ()), behind_it=tuple(e.get("behind") or ()),
            whole=whole_title(e, titles) or NO_TITLE))
    for p in state["proposals"]:
        if not p.get("entry"):
            tasks.append(Task(project, None, p["ref"], p["ref"],
                              titles.get(p["ref"]) or p.get("title") or NO_TITLE, QUEUED,
                              offered=True, since=_epoch(p.get("since")), by=p.get("source"),
                              whole=titles.get(p["ref"]) or p.get("title") or NO_TITLE))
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


def _window(row: Mapping[str, Any]) -> str:
    """How the window of a session is; one that never had any has none now."""
    host = window_of(row)
    return {True: OPEN, False: GONE}.get(host.get("alive"), UNTOLD) if host else GONE


def _session(project: str, row: Mapping[str, Any], window: str, signoff: str | None,
             reopens: bool, route_words: Callable[[str], str],
             landed_at: float | None = None) -> Session:
    host = window_of(row)
    lane = (row.get("pipeline") or {}).get("methodology")
    wants, signs = calling(row, reopens), signs_of(row)
    asks = next(filter(None, map(asked, wants)), None)
    record = host.get("attention") or {}
    report = (row.get("report") or {}) if asks == REPORT else {}
    began = (report.get("at") if asks == REPORT else (record.get("blocked") or {}).get("since")
             if asks == REFUSED else (record.get("waiting") or {}).get("since")
             if asks not in (None, DOCS, WAITING_ANSWERED) else None)
    return Session(
        project, row["session_id"], row_key(dict(row)),
        called(row.get("name"), row["session_id"], (row.get("pipeline") or {}).get("task")), window,
        row.get("turn_state"), asks, report.get("note") or None, _epoch(began),
        _number(row.get("last_activity")), any(map(silent, wants)),
        int(row.get("plan_done") or 0), int(row.get("plan_total") or 0), wants, signoff,
        any(sign.kind == TEARDOWN_PENDING for sign in signs), any(s.kind == LEFT for s in signs),
        route_words(lane) if lane else None, landed_at)


def called(name: str | None, session: str, task: str | None) -> str:
    """What a session goes by, one that has ended too: the name its window was given,
    spelled as words, else its task's first sentence."""
    words = re.sub(r"[-_\s]+", " ", (name or "").removesuffix(session))
    for said in (words.strip(), sentence(task)):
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
                int(idle.get("failed") or 0), idle.get("due_epoch") is not None,
                sole=bool(idle.get("sole")))


def _batch(beside: Mapping[str, Any] | None) -> Idle | None:
    """What holds the next start of a batch, where an idle chain's hold is read."""
    return None if beside is None else Idle(
        beside["next"], False, None, beside["limit"], beside["withheld"], beside["failed"], False,
        stopped=beside["stopped"])


def _as_now(idle: Idle | None, space: Space | None) -> Idle | None:
    """``idle`` with what it says of too little space said of ``space``, which this read asked: the
    chain's own sentence has the number of its last step."""
    if idle is None or space is None or idle.limit != chain.SPACE:
        return idle
    return replace(idle, withheld=why_nothing_starts(space) if space.holds_starts else None)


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
