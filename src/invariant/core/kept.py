"""What was made of a text or a file, for as long as that is the same (DEC_ADR_050_D7).

Nothing here is kept by its age. :class:`Kept` keeps what a function makes of a text by the text
itself, so it cannot miss a change, and whoever decides something may use it. :class:`KeptStore` keeps
a record by its file's :func:`stamp`, so an unchanged one is not even opened; only the long-lived
readers of the oracle are handed one, and a command reads its records from the plain store.

**Everybody gets a value of their own.** What is kept is kept packed, and each asking unpacks it. So
no caller has to promise not to change it, and none can.

**Several threads** may ask at once. A lock is held around what is kept and never while something is
read or made: two that ask for the same at the same moment both make it, and it is the same.
"""

from __future__ import annotations

import os
import pickle
import stat
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from typing import Any, Generic, TypeVar

from .store import InertStore

T = TypeVar("T")

#: A file's stamp: its device and number, its size, and when its content and its entry changed last.
Stamp = tuple[int, int, int, int, int]

#: For so long after a change a file is read each time. A disk whose clock ticks coarsely gives two
#: writes one time; most tick in billionths of a second, none in more than two.
SETTLES_SECONDS = 2.0


class Kept(Generic[T]):
    """What ``make`` makes of a text, made once for each: a Proxy (``patterns.rst#gof.proxy``).

    ``make`` must need nothing but the text. What it raises is raised, and not kept. ``texts`` and
    ``characters`` say how much is held at most, texts and what was made of them together, and one that
    ``wanted`` later askings passed by is let go of, whatever the time.
    """

    def __init__(self, make: Callable[[str], T], *, texts: int = 4096,
                 characters: int = 32 * 1024 * 1024, wanted: int = 20_000) -> None:
        self._make = make
        self._texts = texts
        self._characters = characters
        self._wanted = wanted
        self._lock = threading.Lock()
        self._held: OrderedDict[str, tuple[bytes, int]] = OrderedDict()
        self._size = self._asked = 0

    def __len__(self) -> int:
        return len(self._held)

    def of(self, text: str) -> T:
        with self._lock:
            self._asked += 1
            found = self._held.get(text)
            if found is not None:
                self._held[text] = (found[0], self._asked)
                self._held.move_to_end(text)
            self._let_go()
        if found is not None:
            return pickle.loads(found[0])  # packed by this very object
        made = self._make(text)
        packed = _packed(made)
        if packed is not None and len(text) + len(packed) <= self._characters:
            with self._lock:
                self._forget(text)
                self._held[text] = (packed, self._asked)
                self._size += len(text) + len(packed)
                self._let_go()
        return made

    def _forget(self, text: str) -> None:
        gone = self._held.pop(text, None)
        if gone is not None:
            self._size -= len(text) + len(gone[0])

    def _let_go(self) -> None:
        while self._held:
            text, (_, asked) = next(iter(self._held.items()))
            if (len(self._held) <= self._texts and self._size <= self._characters
                    and self._asked - asked <= self._wanted):
                return
            self._forget(text)


def _packed(value: Any) -> bytes | None:
    """``value`` as it is kept; ``None`` for what cannot be, which is made each time."""
    try:
        return pickle.dumps(value, pickle.HIGHEST_PROTOCOL)
    except Exception:  # noqa: BLE001 - too deep, or no plain value
        return None


def stamp(path: Path | str) -> Stamp | None:
    """What the file at ``path`` is known again by; ``None`` where there is none.

    The size and the time of a file can be the old ones after a change: a write of the same length, a
    file put back with its time. Then its number is another, or the time of its entry, which the
    system alone sets. Take it *before* reading: what is written meanwhile has another.
    """
    try:
        found = os.stat(path)
    except (OSError, ValueError):
        return None
    return stamp_of(found) if stat.S_ISREG(found.st_mode) else None


def stamp_of(found: os.stat_result) -> Stamp:
    return (found.st_dev, found.st_ino, found.st_size, found.st_mtime_ns, found.st_ctime_ns)


def settled(of: Stamp, now: float) -> bool:
    """Whether a later change of the file would have to show in its stamp. One of the last moments may
    not, on a disk with a coarse clock, nor one under a clock that was set back since."""
    return now - max(of[3], of[4]) / 1e9 >= SETTLES_SECONDS


class KeptStore(InertStore):
    """A state root whose records are read again only where they changed: a Proxy
    (``patterns.rst#gof.proxy``) with the contract of every store. It writes nothing, as its base.

    ``looked`` says that a look at the project is over: what neither it nor the one before asked for is
    let go of, so a record that is gone goes.
    """

    def __init__(self, root: Path, *, clock: Callable[[], float] = time.time) -> None:
        super().__init__(root)
        self._clock = clock
        self._lock = threading.Lock()
        #: What was made of each record, by its name and by what that is; ``""`` is the record itself.
        self._held: dict[tuple[str, str], tuple[Stamp, bytes]] = {}
        self._asked: dict[tuple[str, str], int] = {}
        self._look = 0

    @property
    def held(self) -> int:
        """How many are kept, records and what was made of some. No ``len``: a store is one whether or not it holds any,
        and a domain that is handed none makes one that writes."""
        return len(self._held)

    def read(self, rel: str, default: Any = None) -> Any:
        return self._kept(rel, "", lambda found: found, lambda: default)

    def made(self, rel: str, what: str, make: Callable[[Any], T]) -> T:
        """Kept by the record's stamp too, and quicker to give than the whole record. What ``make``
        raises is raised, and not kept."""
        return self._kept(rel, what, make, lambda: make(None))

    def _kept(self, rel: str, what: str, make: Callable[[Any], T], missing: Callable[[], T]) -> T:
        key = (rel, what)
        with self._lock:
            self._asked[key] = self._look
            held = self._held.get(key)
        # One that is held was asked for by its name before, and is known by its file's number:
        # where that name leads now need not be followed to know it again.
        if held is not None and held[0] == stamp(f"{self.root}{os.sep}{rel}"):
            return pickle.loads(held[1])  # packed by this very object
        path = self._path(rel)
        now = stamp(path)
        packed = None
        try:
            if now is None:
                return missing()
            found = make(self._load(path, rel))
            packed = _packed(found) if settled(now, self._clock()) else None
            return found
        finally:
            with self._lock:
                if now is None or packed is None:
                    self._drop(key)
                else:
                    self._held[key] = (now, packed)

    def looked(self) -> None:
        with self._lock:
            self._look += 1
            for key in [key for key, look in self._asked.items() if look < self._look - 2]:
                self._drop(key)

    def _drop(self, key: tuple[str, str]) -> None:
        self._held.pop(key, None)
        self._asked.pop(key, None)


class KeptStores:
    """A :class:`KeptStore` for each state root one reader looks at. :meth:`looked` ends a look at all of
    them; a project two looks did not ask for goes with its records."""

    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._stores: dict[str, tuple[KeptStore, int]] = {}
        self._look = 0

    def __len__(self) -> int:
        return len(self._stores)

    def of(self, root: Path) -> KeptStore:
        key = str(root)
        found = self._stores.get(key)
        store = found[0] if found is not None else KeptStore(root, clock=self._clock)
        self._stores[key] = (store, self._look)
        return store

    def looked(self) -> None:
        self._look += 1
        for key, (store, look) in list(self._stores.items()):
            if look < self._look - 2:
                self._stores.pop(key, None)
            else:
                store.looked()
