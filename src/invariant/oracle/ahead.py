"""The machine read before it is asked for (DEC_ADR_050).

Every screen of the app is made from one read of the machine (``oracle/reads``), and such a
read takes a second or more. :class:`ReadAhead` makes it in the background while somebody
looks, and gives a request the last one at once, with the time it began at. It is a Proxy
(``patterns.rst#gof.proxy``) for the read: whoever asks gets values and does not see which read they
are of. That this could surprise is met by the age every answer says.

**What was done is seen by the next look.** :meth:`ReadAhead.drop` says that something was: from
then on only a read that began later is given out, and the thread begins it at once. A request
that changes something reads anew for itself. Whoever writes the page's audit calls it too, since a
message is typed and an action ends later than it was sent (``webactions.AuditLog``).

**Whoever waits is answered.** They get the first read that began after they asked, however old it
is by the time it is made, and are refused in plain words where none comes for fifteen seconds.

**One request, one read.** :func:`over`, a Decorator (``patterns.rst#gof.decorator``) that
the composition root puts around every route, opens the request, so that all of its answer is of the same moment,
and writes that moment on the answer. No feature has to think of either.

**A screen that asks for more than the read** is made of each new read as well, for as long as it is
open itself, and beside the thread that reads: one that takes long holds up no read and no other screen
(DEC_ADR_050_I5).

**It rests when nobody looks,** never begins a read while one runs, and ends with the page. Before
:meth:`ReadAhead.running` and after it, each request reads for itself, once.

What the machine is read from is a :class:`Source` it is handed (``oracle/lastlook``), and what a document says is
the maker's (``reads.Reader.read``). It knows neither.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager, nullcontext, suppress
from dataclasses import dataclass, field, replace
from http import HTTPStatus
from typing import Any, Protocol, TypeVar

from ..core import onelook
from .lastlook import Look
from .reads import Reads
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup

T = TypeVar("T")


@dataclass(frozen=True)
class Pace:
    """The figures of DEC_ADR_050_D1, in seconds."""

    #: The thread goes on for so long after the last look.
    looked: float = 300.0
    #: How often it is asked whether there is more to see.
    glance: float = 0.5
    #: After a read that failed it is tried again.
    own: float = 5.0
    #: A screen that asks for more than the read is open for so long after it was last asked for: three
    #: of the app's beats, since it asks every five seconds.
    open: float = 15.0
    #: The longest rest after a slow read.
    rest: float = 5.0
    #: Up to this age a read is given out at once.
    at_once: float = 30.0
    #: So long a newer one is waited for before an older is given out,
    patience: float = 3.0
    #: and never one that was made longer ago than this, or than a read takes.
    longest: float = 120.0
    #: Nobody waits longer: the app gives up on an answer then, so it would reach nobody.
    refuse: float = 15.0
    #: So long the page's end waits for a read that is under way.
    ends: float = 10.0


#: What a request is told that no read came for.
TOO_BUSY = "The Mac is too busy to answer this now. Look again in a moment."


class TooBusy(Exception):
    """No read of the machine came for as long as anybody waits for one."""


class Source(Protocol):
    """Where a document of the machine is from; the shape is this module's, and ``LastLook`` has it."""

    def take(self, after: float) -> Look: ...

    def due(self, since: float) -> bool: ...

    def prepare(self) -> None:
        """Do once, while nobody waits, what would make the first :meth:`take` after something was
        done a long one."""


@dataclass
class _Read:
    """One read, of which document, after how many deeds it began and as the how manieth, the
    screens made of it with whose turn each is, and once it is kept, when that was and how long it took."""

    look: Look
    reads: Reads
    deeds: int
    number: int
    kept: float = 0.0
    took: float = 0.0
    screens: dict[int, Any] = field(default_factory=dict)
    turns: dict[int, threading.RLock] = field(default_factory=dict)


@dataclass
class Asking:
    """One request: whether it reads anew, the read it was given, and when the oldest it was
    given began, ``None`` where it asked for none."""

    anew: bool
    given: _Read | None = None
    oldest: float | None = None


@dataclass
class _Screen:
    make: Callable[[Reads], Any]
    while_open: bool = False
    asked: float | None = None


class ReadAhead:
    """``make`` turns a document and the time it began at into the values the features are given.
    ``clock`` is the Mac's own time, by which a read is as old as it is, and ``timer`` one
    that is never set."""

    def __init__(self, source: Source, make: Callable[[Mapping[str, Any], float], Reads], *,
                 clock: Callable[[], float] = time.time,
                 timer: Callable[[], float] = time.monotonic, pace: Pace | None = None) -> None:
        self._source = source
        self._make = make
        self._clock = clock
        self._timer = timer
        self._pace = pace or Pace()
        self._cond = threading.Condition()
        #: One read at a time, also where each request reads for itself.
        self._making = threading.Lock()
        self._here = threading.local()
        self._screens: list[_Screen] = []
        self._thread: threading.Thread | None = None
        #: What makes the screens that ask for more, one at a time.
        self._beside: threading.Thread | None = None
        self._kept: _Read | None = None
        self._failed: tuple[int, Exception | None] = (0, None)
        self._deeds, self._deed_at = 0, 0.0
        #: How many reads have begun.
        self._begun = 0
        self._looked: float | None = None
        self._rests_until = float("-inf")
        self._waiting = 0

    # -- what the features ask ---------------------------------------------------------

    def read(self) -> Reads:
        return self._given().reads

    def document(self) -> Mapping[str, Any]:
        """What :meth:`read` was made of."""
        return self._given().look.document

    def latest(self) -> Reads:
        """Whatever was read last, for a name that decides nothing."""
        kept = self._kept
        return kept.reads if kept is not None else self.read()

    def screen(self, make: Callable[[Reads], T], *, while_open: bool = False) -> Callable[[], T]:
        """A screen as a function of a read: made with each read while somebody asks for it,
        else when it is asked for, and once for each. ``while_open`` is one that asks for more than
        the read: it is made beside the thread, and only while it is open itself."""
        mine = _Screen(make, while_open)
        self._screens.append(mine)

        def shown() -> T:
            mine.asked = self._timer()
            return self._screen_of(self._given(), mine)

        return shown

    def _screen_of(self, of: _Read, screen: _Screen) -> Any:
        """``screen`` of this read, made by whoever needs it first: the others wait for that one."""
        with of.turns.setdefault(id(screen), threading.RLock()):
            if id(screen) not in of.screens:
                with self._made_of(of):
                    of.screens[id(screen)] = screen.make(of.reads)
            return of.screens[id(screen)]

    def drop(self) -> None:
        """Something was done, so what was read may be so no more. Nobody waits here for a
        read that is under way; it is only not given out."""
        with self._cond:
            self._deeds += 1
            self._deed_at = self._clock()
            self._rests_until = float("-inf")
            self._cond.notify_all()
        asking = self._asking()
        if asking is not None:
            asking.given = None

    # -- who looks -----------------------------------------------------------------------

    def looked(self) -> None:
        with self._cond:
            self._looked = self._timer()
            self._cond.notify_all()

    def opened(self) -> None:
        """A page of the app was asked for: its first screen is asked for next."""
        for screen in self._screens:
            if not screen.while_open:
                screen.asked = self._timer()
        self.looked()

    @contextmanager
    def asked(self, anew: bool) -> Iterator[Asking]:
        """One request, on the thread that answers it."""
        self._here.asking = asking = Asking(anew)
        self.looked()
        try:
            yield asking
        finally:
            self._here.asking = None

    def _asking(self) -> Asking | None:
        return getattr(self._here, "asking", None)

    # -- which read ------------------------------------------------------------------------

    def _given(self) -> _Read:
        making = getattr(self._here, "making", None)
        if making is not None:                      # a screen that is made with its read
            return making
        asking = self._asking()
        if asking is None:
            return self._get()
        if asking.anew:
            asking.anew = False
            self.drop()
        if asking.given is None:
            asking.given = self._get()
            at = asking.given.look.at
            asking.oldest = at if asking.oldest is None else min(asking.oldest, at)
        return asking.given

    def _get(self) -> _Read:
        """The last read where it will do, else the first that begins from now on; read here
        where no thread runs. Raises :class:`TooBusy` where none comes."""
        with self._cond:
            failures, deeds, begun, since = self._failed[0], self._deeds, self._begun, self._timer()
            while self._thread is not None:
                waited = self._timer() - since
                kept = self._good() or (self._last() if waited >= self._pace.patience else None)
                if kept is None and self._kept is not None and (
                        self._kept.number > begun and self._kept.deeds >= deeds):
                    kept = self._kept               # none can be newer, however long it took
                if kept is not None:
                    return kept
                times, why = self._failed
                if times != failures and why is not None:
                    raise why
                if waited >= self._pace.refuse:
                    raise TooBusy
                self._waiting += 1
                self._cond.notify_all()
                try:
                    self._cond.wait(max(0.01, (self._pace.patience if waited < self._pace.patience
                                               else self._pace.refuse) - waited))
                finally:
                    self._waiting -= 1
        with self._making:
            return self._new()

    def _standing(self) -> _Read | None:
        """What is kept, where nothing was done since."""
        kept = self._kept
        return kept if kept is not None and kept.deeds == self._deeds else None

    def _good(self) -> _Read | None:
        """What may be given out at once."""
        kept = self._standing()
        return (kept if kept is not None
                and 0 <= self._clock() - kept.look.at <= self._pace.at_once else None)

    def _last(self) -> _Read | None:
        """What may be given out where no newer comes: by when it was made, since on a Mac so busy
        that a read takes minutes each is old by then, and there is none better. The Mac's own time
        is asked too, since the timer stands still while a Mac sleeps."""
        kept = self._standing()
        if kept is None:
            return None
        most = max(self._pace.longest, kept.took)
        return (kept if self._timer() - kept.kept <= most
                and 0 <= self._clock() - kept.look.at <= most + kept.took else None)

    def _new(self) -> _Read:
        with self._cond:
            self._begun += 1
            deeds, after, number = self._deeds, self._deed_at, self._begun
        look = self._source.take(after)
        return _Read(look, self._make(look.document, look.at), deeds, number)

    # -- the thread ------------------------------------------------------------------------

    @contextmanager
    def running(self) -> Iterator[None]:
        """Reads ahead for as long as the page is served, beginning with one read."""
        thread = threading.Thread(target=self._work, name="oracle-ahead", daemon=True)
        with self._cond:
            self._thread = thread
        thread.start()
        try:
            yield
        finally:
            with self._cond:
                self._thread = self._kept = None
                self._cond.notify_all()
            thread.join(timeout=self._pace.ends)
            if self._beside is not None:
                self._beside.join(timeout=self._pace.ends)

    def _work(self) -> None:
        self._here.works = True
        prepared = False
        try:
            self.step()
            while self._thread is threading.current_thread():
                wait = self.waits()
                if wait is not None and wait <= 0:
                    self.step()
                    continue
                if not prepared:
                    prepared = True
                    with suppress(Exception):               # the first who needs it hears why
                        self._source.prepare()
                    continue
                with self._cond:
                    # Somebody may have come since it was asked, whose call nobody heard.
                    came = self._wanted() or wait is None and self._is_looked_at()
                    if self._thread is threading.current_thread() and not came:
                        self._cond.wait(wait)
        finally:
            with self._cond:
                if self._thread is threading.current_thread():      # whatever ended it: nobody waits for ever
                    self._thread = self._kept = None
                self._cond.notify_all()

    def _wanted(self) -> bool:
        """Whether somebody waits for a read, or has something done that none has seen."""
        if self._waiting and self._good() is None:
            return True
        return (self._kept is not None and self._kept.deeds != self._deeds
                and self._is_looked_at())

    def _is_looked_at(self) -> bool:
        return self._looked is not None and self._timer() - self._looked <= self._pace.looked

    def waits(self) -> float | None:
        """In how many seconds a read is due, or whether one is has to be asked again; 0 for
        now, ``None`` while nobody looks."""
        with self._cond:
            if self._wanted():
                return 0.0
            if not self._is_looked_at():
                return None
            rest = self._rests_until - self._timer()
            if rest > 0:
                return rest
            kept = self._kept
        # The source looks at a file, for which nobody shall wait. Where it fails, a read says why.
        try:
            due = kept is None or self._source.due(kept.look.at)
        except Exception:  # noqa: BLE001
            due = True
        return 0.0 if due else self._pace.glance

    def step(self) -> None:
        """One read, with the screens that are asked for."""
        began = self._timer()
        found, why = None, None
        try:
            with self._making:
                found = self._new()
            self._draw(found, self._asked_for(while_open=False))
        except Exception as exc:  # noqa: BLE001 - handed to who waits, and tried again
            why = exc
        with self._cond:
            if getattr(self._here, "works", False) and self._thread is not threading.current_thread():
                return                              # the page ended meanwhile
            took = self._timer() - began
            if found is not None:
                found.kept, found.took = self._timer(), took
            self._kept = found
            self._rests_until = self._timer() + (
                min(took, self._pace.rest) if found is not None else self._pace.own)
            if found is None:
                self._failed = (self._failed[0] + 1, why)
            self._cond.notify_all()
        if found is not None:
            self._draw_beside(found)

    @contextmanager
    def _made_of(self, of: _Read) -> Iterator[None]:
        """Whatever is asked for meanwhile on this thread is ``of`` this read: a screen is of one."""
        before = getattr(self._here, "making", None)
        self._here.making = of
        try:
            yield
        finally:
            self._here.making = before

    def _asked_for(self, while_open: bool) -> list[_Screen]:
        """The screens of this kind that somebody still asks for."""
        most = self._pace.open if while_open else self._pace.looked
        return [screen for screen in self._screens if screen.while_open == while_open
                and screen.asked is not None and self._timer() - screen.asked <= most]

    def _draw(self, of: _Read, screens: Iterable[_Screen]) -> None:
        if of.deeds != self._deeds:
            return                                      # none who asks from now on is given it
        with onelook.look():
            for screen in screens:
                with suppress(Exception):               # who asks makes it, and hears why
                    self._screen_of(of, screen)         # there already where another is made of it

    def _draw_beside(self, of: _Read) -> None:
        """The screens that ask for more, once the read is given out. While the last ones are still
        being made none is begun: whoever asks makes it then."""
        screens = self._asked_for(while_open=True)
        if screens and (self._beside is None or not self._beside.is_alive()):
            self._beside = threading.Thread(target=self._draw, args=(of, screens),
                                            name="oracle-ahead-open", daemon=True)
            self._beside.start()


def over(groups: Iterable[RouteGroup], ahead: ReadAhead) -> tuple[RouteGroup, ...]:
    """The groups, each request to one with one read. What changes something reads anew, and
    what was read is let go of after it: after a refusal too, which often says that the line is
    another by now. An answer says when the oldest read it rests on began."""
    def told(endpoint: Endpoint) -> Endpoint:
        changes = endpoint.route.method != "GET"

        def answer(call: Call) -> Answer:
            # What only shows is of one moment: what its feature asks beside the read is asked once.
            with ahead.asked(anew=changes) as asking, nullcontext() if changes else onelook.look():
                try:
                    found = endpoint.answer(call)
                except TooBusy:
                    return Refused(HTTPStatus.SERVICE_UNAVAILABLE, TOO_BUSY)
                finally:
                    if changes:
                        ahead.drop()
            return replace(found, at=asking.oldest) if isinstance(found, Data) else found

        return replace(endpoint, answer=answer)

    return tuple(replace(group, endpoints=tuple(map(told, group.endpoints))) for group in groups)
