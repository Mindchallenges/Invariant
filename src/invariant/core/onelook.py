"""A look: one short read of many things that belong to one moment (DEC_ADR_050_D9).

A read of the machine asks the same of a project five times over, by as many readers. Each asks through
:func:`once` and knows of no other. In a look the first one asks, and the others are given what it was
told; without one, each asks for itself. A look ends with the ``with`` that opened it, so nothing it was
told is ever older than its beginning. It is of the thread that opened it and of the helpers it began,
and of no other, whatever context a thread is handed when somebody starts it.

Who opens one only reads: the oracle's scan, the read made of it, a request that shows something. A
command, a gate, a landing opens none, and a request that changes something neither.

It names no pattern: a table of answers with the life of one call.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Hashable, Iterable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import Context, ContextVar, copy_context
from typing import Any, TypeVar

T = TypeVar("T")

#: How many questions are asked side by side. They wait for a program each, so more than the
#: processor has parts would do; a small Mac shall not start fifty at once.
AT_ONCE = 8


class _Look:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.told: dict[Hashable, Future[Any]] = {}
        self.helpers: ThreadPoolExecutor | None = None
        #: The threads that are in it, by their numbers. Each lives as long as the look or longer, so no
        #: other can come by its number meanwhile. A number is given again later, so none is kept beyond it.
        self.threads = {threading.get_ident()}

    def begin(self, ask: Callable[[], Any]) -> None:
        """``ask`` on another thread, which is in this look as well."""
        with self.lock:
            if self.helpers is None:
                self.helpers = ThreadPoolExecutor(AT_ONCE, thread_name_prefix="one-look")
        self.helpers.submit(self._helped, copy_context(), ask)

    def _helped(self, context: Context, ask: Callable[[], Any]) -> None:
        self.threads.add(threading.get_ident())
        context.run(ask)


_LOOK: ContextVar[_Look | None] = ContextVar("one_look", default=None)


def _here() -> _Look | None:
    """The look this thread is in. A thread somebody starts inside one may be handed its context,
    and always is under a free-threaded Python, and it can live longer than the look."""
    mine = _LOOK.get()
    return mine if mine is not None and threading.get_ident() in mine.threads else None


@contextmanager
def look() -> Iterator[None]:
    """A look of its own, inside another too: whoever begins anew asks anew."""
    mine = _Look()
    token = _LOOK.set(mine)
    try:
        yield
    finally:
        _LOOK.reset(token)
        if mine.helpers is not None:
            mine.helpers.shutdown(wait=True)
        mine.threads.clear()


@contextmanager
def same_look() -> Iterator[None]:
    """The look that is open, or one of its own where none is."""
    if _here() is not None:
        yield
        return
    with look():
        yield


def is_open() -> bool:
    """Whether this thread is in a look."""
    return _here() is not None


def once(key: Hashable, ask: Callable[[], T]) -> T:
    """What ``ask`` answers, asked once for ``key`` in this look. An error is raised to whoever waited
    for it, and the next one asks again. ``ask`` may ask through here for others, never for ``key`` or
    for one whose own asking leads back to it: it would wait for itself."""
    mine = _here()
    if mine is None:
        return ask()
    with mine.lock:
        told = mine.told.get(key)
        first = told is None
        if first:
            told = mine.told[key] = Future()
    if first:
        try:
            told.set_result(ask())
        except BaseException as exc:
            with mine.lock:
                mine.told.pop(key, None)
            told.set_exception(exc)
            raise
    return told.result()


def ahead(asks: Iterable[Callable[[], Any]]) -> None:
    """Begin what is needed later in this look: each of ``asks`` goes through :func:`once`, and who needs
    it finds it there or waits for it. One that fails is asked again by who needs it."""
    mine = _here()
    if mine is not None:
        for ask in asks:
            mine.begin(ask)
