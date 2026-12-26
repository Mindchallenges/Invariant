"""The user's notes on the documents (ADR-045 I24B): kept first, then handed to an agent.

``<oracle home>/web/notes.json``, the user's alone. Two programs write it, the web agent and
``invariant oracle notes``, so its lock is a file lock (``core/store``), never held while the line
is asked or written.

:class:`Notebook` is a Repository (``patterns.rst#enterprise.repository``). Who sorts the notes is
asked through :class:`Sorter`, a port of this module (an Adapter's, ``patterns.rst#gof.adapter``).
"""

from __future__ import annotations

import secrets
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any, Literal, Protocol

from ...core.errors import InvariantError, StateError
from ..exchange import log_failure
from ..home import PRIVATE_FILE_MODE, HomeStore, private_dir
from ..reads import DONE, FAILED, STARTED

FILE = Path("web") / "notes.json"
#: The shape of the file. One of another shape is neither read nor written over.
FORMAT = 1
#: How many tasks may end without a note being sorted before it is stopped.
ROUNDS = 2
#: How often what was handed over is looked at, and how long a note is kept once it is over.
LOOK_SECONDS = 60.0
KEPT_DAYS = 90
#: How often it is asked whether an item's work is over: the machine is read for it.
OVER_SECONDS = 3600.0
#: How long the end of the thread is waited for.
_CLOSE_SECONDS = 10.0
_DAY = 86400.0

#: Why nobody sorts a note any more: its task failed, two of them left it out, or the user took
#: that task off the line.
Stopped = Literal["failed", "twice", "off"]


class Sorter(Protocol):
    """Who has a project's notes sorted (an Adapter's port, ``patterns.rst#gof.adapter``).

    A line that cannot be read or written raises ``InvariantError`` or ``OSError`` from both.
    """

    def hand(self, project: str) -> str:
        """The open task that sorts the notes of ``project``, by its entry's id, added where
        there is none. Asking twice adds one."""

    def stands(self, project: str, entry: str) -> str | None:
        """How that entry stands, by the queue's own word; ``None`` once it is off the line."""


@dataclass(frozen=True)
class KeptNote:
    """A note as its file has it (``patterns.rst#domain.value-object``).

    ``asked`` is the entry that sorts it, ``rounds`` how many such ended without it and ``held``
    since when the line could not be written. ``item`` is what came of it, which was there before
    where it is ``covered``, or ``nothing`` says why none did. ``ended`` is when it was over.
    ``left_out``: private text stood around it in the document and is not kept with it.
    What the line and the item say is read when it is asked for and never kept.
    """

    id: str
    once: str
    project: str
    page: str
    need: str | None
    place: str | None
    heading: str
    quote: str
    words: str
    at: float
    device: str
    asked: str | None = None
    rounds: int = 0
    held: float | None = None
    stopped: Stopped | None = None
    item: str | None = None
    covered: bool = False
    nothing: str | None = None
    ended: float | None = None
    left_out: bool = False

    @property
    def sorted(self) -> bool:
        return self.item is not None or self.nothing is not None


class BeingSorted(InvariantError):
    """An agent sorts the note at this moment, so nothing of it is changed. ``back``: it was
    to be taken back."""

    def __init__(self, note: str, back: bool) -> None:
        super().__init__(f"an agent sorts the note {note} now")
        self.back = back


class HasItem(InvariantError):
    """The note became an item, which nothing done with the note changes."""


class Notebook:
    """The notes of this user, for every project and device.

    ``sorter`` hands them over; a program that only reads and answers has none. ``over`` says
    whether an item's work is over, by a project's key and the item's id, ``None`` where nobody
    can tell. A file that cannot be read or written is a ``StateError`` from every method, and
    nothing of it is lost.
    """

    def __init__(self, home: Path, sorter: Sorter | None = None,
                 over: Callable[[str, str], bool | None] = lambda project, item: None,
                 clock: Callable[[], float] = time.time) -> None:
        self._store = HomeStore(home, mode=PRIVATE_FILE_MODE)
        self._folder = home / FILE.parent
        self._sorter = sorter
        self._over = over
        self._clock = clock
        self._asked_over: float | None = None
        self._wake = threading.Event()
        self._closing = False
        self._thread: threading.Thread | None = None

    # -- what is in it ----------------------------------------------------------------------

    def notes(self) -> tuple[KeptNote, ...]:
        """Every note, in the order they were kept."""
        return _notes(self._store.read(str(FILE)))

    def of(self, project: str) -> tuple[KeptNote, ...]:
        return tuple(note for note in self.notes() if note.project == project)

    def unsorted(self, project: str) -> Sequence[KeptNote]:
        """The notes of ``project`` nobody has sorted, the oldest first."""
        return sorted((note for note in self.of(project) if not note.sorted),
                      key=lambda note: note.at)

    def get(self, note: str) -> KeptNote | None:
        return next((one for one in self.notes() if one.id == note), None)

    # -- what the user does -----------------------------------------------------------------

    def keep(self, once: str, *, project: str, page: str, need: str | None, place: str | None,
             heading: str, quote: str, words: str, device: str,
             left_out: bool = False) -> KeptNote:
        """Keep a note, and have it handed over soon. ``once`` a second time is the same note,
        with the words it has now where those are others."""
        known = next((one for one in self.notes() if one.once == once), None)
        if known is None:
            with self._editing() as notes:
                known = next((one for one in notes.values() if one.once == once), None)
                if known is None:
                    made = KeptNote(secrets.token_hex(6), once, project, page, need, place,
                                    heading, quote, words, self._clock(), device,
                                    left_out=left_out)
                    _again(notes, project)
                    notes[made.id] = made
            if known is None:
                self._wake.set()
                return made
        return known if known.words == words else self.change(known.id, words) or known

    def change(self, note: str, words: str) -> KeptNote | None:
        """Give a note other words; one nobody sorts any more is handed over again. ``None``
        where there is no such note. Raises :class:`BeingSorted` or :class:`HasItem`."""
        self._free(note)
        with self._editing() as notes:
            found = _open(notes, note)
            if found is not None:
                if found.stopped or found.sorted:
                    _again(notes, found.project)
                    found = _anew(found)
                notes[note] = found = replace(found, words=words)
        self._wake.set()
        return found

    def take_back(self, note: str) -> None:
        """The note is gone; that it was gone already is no fault. Raises as :meth:`change`."""
        self._free(note, back=True)
        with self._editing() as notes:
            if _open(notes, note) is not None:
                del notes[note]

    def again(self, note: str) -> KeptNote | None:
        """Have a note that was stopped sorted after all, with the others of its project that
        were: one task sorts them all. One that was not stopped stays as it is."""
        with self._editing() as notes:
            found = notes.get(note)
            if found is not None and found.stopped:
                _again(notes, found.project)
            found = notes.get(note)
        self._wake.set()
        return found

    def _free(self, note: str, back: bool = False) -> None:
        """Refuse what an agent works on now. A line nobody can read keeps no note."""
        found = self.get(note)
        if (self._sorter is None or found is None or found.sorted or found.stopped
                or found.asked is None):
            return
        stands = None
        with suppress(InvariantError, OSError):
            stands = self._sorter.stands(found.project, found.asked)
        if stands == STARTED:
            raise BeingSorted(note, back)

    # -- what came of it --------------------------------------------------------------------

    def became(self, note: str, item: str, covered: bool) -> None:
        """An item came of the note, or one that was there covers it."""
        self._answered(note, item=item, covered=covered)

    def nothing(self, note: str, why: str) -> None:
        """No item came of it."""
        self._answered(note, nothing=why, ended=self._clock())

    def _answered(self, note: str, **came: Any) -> None:
        with self._editing() as notes:
            found = notes.get(note)
            if found is None:
                raise StateError(f"there is no note {note} any more; nothing was written")
            if found.sorted:
                if any(getattr(found, name) != said for name, said in came.items()
                       if name != "ended"):
                    raise StateError(f"note {note} has its answer already; nothing was written")
                return
            notes[note] = replace(found, held=None, stopped=None, **{"ended": None, **came})

    # -- handing over -----------------------------------------------------------------------

    def look(self) -> None:
        """See what became of the tasks that sort notes, hand over what nobody sorts, and let
        go what was over long ago. The line is asked and written without the file's lock."""
        notes = self.notes()
        if not notes:
            return
        if self._sorter is not None:
            for project in dict.fromkeys(note.project for note in notes if not note.sorted):
                try:
                    self._follow(project)
                    self._hand(project)
                except (InvariantError, OSError) as exc:     # the others are looked at all the same
                    log_failure(exc)
        self._let_go(notes)

    def _follow(self, project: str) -> None:
        """What each task that was asked for came to, for the notes that are still unsorted."""
        asked = {note.asked for note in self.unsorted(project)
                 if note.asked is not None and note.stopped is None}
        came: dict[str, str | None] = {}
        for entry in asked:
            with suppress(InvariantError, OSError):       # it waits, and is asked for again
                came[entry] = self._sorter.stands(project, entry)  # type: ignore[union-attr]
        ended = {entry: how for entry, how in came.items() if how in (None, DONE, FAILED)}
        if ended:
            self._each(project, lambda note: _after(note, ended[note.asked], self._clock())
                       if note.asked in ended and note.stopped is None else note)

    def _hand(self, project: str) -> None:
        """Ask for the task that sorts the notes nobody was asked for."""
        def waits(note: KeptNote) -> bool:
            return note.asked is None and note.stopped is None

        if not any(map(waits, self.unsorted(project))):
            return
        entry: str | None = None
        try:
            entry = self._sorter.hand(project)  # type: ignore[union-attr]
        except (InvariantError, OSError):       # said on the note, and tried at the next look
            now = self._clock()
            if all(note.held for note in filter(waits, self.unsorted(project))):
                return
            self._each(project, lambda note: replace(note, held=note.held or now)
                       if waits(note) else note)
            return
        self._each(project, lambda note: replace(note, asked=entry, held=None)
                   if waits(note) else note)

    def _each(self, project: str, change: Callable[[KeptNote], KeptNote]) -> None:
        """``change`` for every note of ``project`` that is unsorted by now."""
        with self._editing() as notes:
            for key, note in notes.items():
                if note.project == project and not note.sorted:
                    notes[key] = change(note)

    def _let_go(self, notes: Sequence[KeptNote]) -> None:
        now = self._clock()
        over: dict[str, bool] = {}
        if self._asked_over is None or not 0 <= now - self._asked_over < OVER_SECONDS:
            self._asked_over = now
            for note in notes:
                if note.item is not None:
                    said = self._over(note.project, note.item)
                    if said is not None and said == (note.ended is None):
                        over[note.id] = said
        old = {note.id for note in notes
               if note.ended is not None and now - note.ended > KEPT_DAYS * _DAY}
        if not over and not old:
            return
        with self._editing() as kept:
            for key, note in list(kept.items()):
                if key in over:
                    kept[key] = replace(note, ended=now if over[key] else None)
                elif key in old and note.ended is not None and now - note.ended > KEPT_DAYS * _DAY:
                    del kept[key]

    # -- the thread of its own --------------------------------------------------------------

    def start(self, every: float = LOOK_SECONDS) -> None:
        """Look at once, after every note, and each ``every`` seconds, until :meth:`close`.
        Never in the thread that builds documents: that one may take half an hour."""
        self._thread = threading.Thread(target=self._work, args=(every,), daemon=True,
                                        name="notes")
        self._thread.start()

    def _work(self, every: float) -> None:
        while not self._closing:
            self._wake.clear()
            try:
                self.look()
            except Exception as exc:  # noqa: BLE001 - said, and tried again at the next look
                log_failure(exc)
            if not self._closing:
                self._wake.wait(every)

    def close(self) -> None:
        self._closing = True
        self._wake.set()
        if self._thread is not None:
            self._thread.join(timeout=_CLOSE_SECONDS)

    # -- the file ---------------------------------------------------------------------------

    @contextmanager
    def _editing(self) -> Iterator[dict[str, KeptNote]]:
        """The notes by their ids, to be changed under the file's lock and written whole. Where
        nothing was changed nothing is written."""
        private_dir(self._folder)
        with self._store.lock(str(FILE)):
            raw = self._store.read(str(FILE))
            notes = {note.id: note for note in _notes(raw)}
            before = dict(notes)
            yield notes
            if notes == before:
                return
            # What a newer program keeps of a note stays with it.
            more = {one["id"]: one for one in raw["notes"]} if raw else {}
            self._store.write(str(FILE), {**(raw or {}), "format": FORMAT, "notes": [
                {**more.get(key, {}), **asdict(note)} for key, note in notes.items()]})


_FIELDS = frozenset(field.name for field in fields(KeptNote))


def _notes(raw: Any) -> tuple[KeptNote, ...]:
    """The notes of the file as it was read. What of it nobody understands is said without a
    word of what is in it: it is the user's."""
    if raw is None:
        return ()
    try:
        if raw["format"] != FORMAT:
            raise StateError(f"{FILE} has a shape this program does not know")
        return tuple(KeptNote(**{name: said for name, said in one.items() if name in _FIELDS})
                     for one in raw["notes"])
    except (KeyError, TypeError, AttributeError) as exc:
        raise StateError(f"{FILE} cannot be read as notes ({type(exc).__name__})") from None


def _open(notes: dict[str, KeptNote], note: str) -> KeptNote | None:
    """The note, which may still be changed: one with an item is not."""
    found = notes.get(note)
    if found is not None and found.item is not None:
        raise HasItem(f"note {note} became an item")
    return found


def _anew(note: KeptNote) -> KeptNote:
    """The note as it was kept: nobody is asked for it, and nothing came of it."""
    return replace(note, asked=None, rounds=0, held=None, stopped=None, nothing=None, ended=None)


def _again(notes: dict[str, KeptNote], project: str) -> None:
    """The stopped notes of ``project`` wait once more: the task that comes sorts them too. Only
    what the user does leads here, so a note nobody can sort goes round no further by itself."""
    for key, note in notes.items():
        if note.project == project and note.stopped:
            notes[key] = _anew(note)


def _after(note: KeptNote, how: str | None, now: float) -> KeptNote:
    """An unsorted note once the task that was to sort it is over, or off the line."""
    if how == DONE and note.rounds + 1 < ROUNDS:
        return replace(note, asked=None, rounds=note.rounds + 1)
    stopped: Stopped = "twice" if how == DONE else "failed" if how == FAILED else "off"
    return replace(note, rounds=note.rounds + (how == DONE), stopped=stopped, ended=now)
