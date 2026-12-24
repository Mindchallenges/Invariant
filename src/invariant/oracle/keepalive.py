"""When a connection may carry another request (ADR-045 I4).

HTTP/1.1 keeps a connection open, and two things follow. Where a request ends
must have one reading, or what is left of it is taken for the next one; the
functions here say when it has none, and the listener then ends the
connection. And a connection nobody uses still holds a thread and a place, so
there is an end to how long (:data:`IDLE_TIMEOUT`), to how many
(:class:`Places`), and to all of them when the listener closes
(:class:`Idle`). ``oracle/web``'s handler asks; nothing here answers a request.
"""

from __future__ import annotations

import contextlib
import re
import socket
import struct
import threading
from collections.abc import Iterable, Iterator
from email import errors as email_errors
from typing import Any

#: Seconds a connection is kept open with nothing asked on it. Longer than the
#: page's five seconds between two reads, so a page that is open keeps one
#: connection, and short enough that one put away gives its places back.
IDLE_TIMEOUT = 15.0

#: What the header parser notes when it stopped before the headers did. The
#: rest of them would be read as a body, or as the next request.
_CUT_HEADERS = (email_errors.MissingHeaderBodySeparatorDefect,
                email_errors.FirstHeaderLineIsContinuationDefect,
                email_errors.MisplacedEnvelopeHeaderDefect)


def kept_connections(at_once: int) -> int:
    """How many places may be taken for a connection still to be kept: three
    in four, 24 of the 32. A browser opens six, so without this a few that are
    idle would hold every place; past it each answer ends its connection, and
    the last quarter always comes free again."""
    return at_once - at_once // 4


def is_last(version: str, connection: str | None) -> bool:
    """Whether the client ends the connection after this request: it speaks
    another HTTP than 1.1, or its ``Connection`` says so, alone or among other
    words."""
    return (version != "HTTP/1.1"
            or "close" in [word.strip().lower() for word in (connection or "").split(",")])


def headers_cut(headers: Any) -> bool:
    """Whether the parsed ``headers`` ended before the ones that were sent. An
    HTTP/0.9 request has none, in a plain mapping."""
    return any(isinstance(defect, _CUT_HEADERS) for defect in getattr(headers, "defects", ()))


def content_length(headers: Iterable[tuple[str, str]]) -> int | None:
    """The body's length: 0 when none is named, ``None`` when it is malformed
    or named twice, which would leave two readings of where the body ends."""
    named = [value.strip() for name, value in headers if name.lower() == "content-length"]
    if not named:
        return 0
    if len(named) > 1 or not re.fullmatch(r"[0-9]{1,15}", named[0]):
        return None
    return int(named[0])


class Places(threading.BoundedSemaphore):
    """The connections served at once: a place is taken for as long as a
    connection is open, asked on or not."""

    def __init__(self, at_once: int) -> None:
        super().__init__(at_once)
        self._at_once = at_once

    def crowded(self) -> bool:
        """Whether too many are taken to keep one more connection."""
        return self._at_once - self._value > kept_connections(self._at_once)


class Idle:
    """The connections with no request on them, so closing the listener ends
    each at once and not at the end of its idle time: the agent listens again
    on the same port in the same step."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._waiting: set[socket.socket] = set()
        self._closed = False

    @contextlib.contextmanager
    def waiting(self, connection: socket.socket) -> Iterator[bool]:
        """Count ``connection`` while its next request is awaited; ``False``
        once the listener is closed, when none is awaited any more."""
        with self._lock:
            if not self._closed:
                self._waiting.add(connection)
            open_ = not self._closed
        try:
            yield open_
        finally:
            with self._lock:
                self._waiting.discard(connection)

    def close(self) -> None:
        with self._lock:
            self._closed = True
            for connection in self._waiting:
                with contextlib.suppress(OSError):
                    # Closed with a reset: nothing is on its way, and a closed
                    # connection that lingers would keep the port taken.
                    connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER,
                                          struct.pack("ii", 1, 0))
                    # The socket's own shutdown, below TLS: the thread that is
                    # reading it still owns the TLS state.
                    socket.socket.shutdown(connection, socket.SHUT_RDWR)
