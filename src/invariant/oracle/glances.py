"""What many windows are asked for one read of the machine, each for a second at most
(DEC_ADR_050_D5, BUG_243).

Where a session's record names a prompt and its program says nothing itself, the window is
looked at (``talkreads.seen``, and what a card says of a conversation). That look starts a
program on the Mac, and one that hangs held up every screen of the app.

:class:`Glances` is a Proxy (``patterns.rst#gof.proxy``) for the talk seam, of the two
functions such a read asks (``talk.Glance``). It gives up on a window after a second, by
an exception as any other failed look has one, and does not ask it again before the slow answer
is back. So a window that hangs costs one second once, and its row alone. What is open in the
app, and what is sent, ask the seam itself and wait as long as it takes.
"""

from __future__ import annotations

import threading
from concurrent.futures import Future
from typing import Any

from .talk import Conversation, Glance, TalkHost

#: How long a window is waited for, in seconds. One that is well answers in a tenth of it.
MOST = 1.0


class TooSlow(Exception):
    """The window did not answer in time, or has not yet answered an earlier look."""


class Glances:
    def __init__(self, talk: Glance, most: float = MOST) -> None:
        self._talk = talk
        self._most = most
        self._lock = threading.Lock()
        #: The windows whose answer has not come back.
        self._out: set[str] = set()

    def conversation(self, host: TalkHost) -> Conversation:
        """What was said is a file of the Mac's own, so it is waited for."""
        return self._talk.conversation(host)

    def pending(self, host: TalkHost) -> Any:
        with self._lock:
            if host.host_id in self._out:
                raise TooSlow(host.host_id)
            self._out.add(host.host_id)
        answer: Future[Any] = Future()
        threading.Thread(target=self._ask, args=(host, answer), name="oracle-glance",
                         daemon=True).start()
        try:
            return answer.result(self._most)
        except TimeoutError as exc:
            raise TooSlow(host.host_id) from exc

    def _ask(self, host: TalkHost, answer: Future[Any]) -> None:
        try:
            found, failed = self._talk.pending(host), None
        except Exception as exc:  # noqa: BLE001 - handed to who asked, as the seam raised it
            found, failed = None, exc
        with self._lock:
            self._out.discard(host.host_id)
        if failed is not None:
            answer.set_exception(failed)
        else:
            answer.set_result(found)
