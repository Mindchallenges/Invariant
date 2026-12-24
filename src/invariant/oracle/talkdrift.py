"""What the page's reads of running sessions could not read (ADR-029 increment 7).

Ruling 11: a shape Claude Code writes that the host layer does not know is
never shown wrong. The session shows "Can't read this session here — use the
Mac", send and answer are off for it, and ``doctor`` flags the drift with the
Claude Code version. This module is how ``doctor`` comes to know.

* :class:`NotingTalk` is a decorator on the ``SessionTalk`` the CLI hands the
  page and its ``Talker`` (patterns.rst ``gof.decorator``, DEC_ADR_029_D57).
  It forwards every call unchanged, an exception included, and after a read
  (``conversation``, ``earlier``, ``pending``, ``quiet``, ``rules``) notes what the read
  could not read: a conversation that stopped at a shape (its
  ``unreadable``), an ``Unreadable`` answer, or a read that raised. The
  typing methods note nothing.
* :class:`TalkDrift` is the ledger of those notes, in memory only: one entry
  per reason and Claude Code version, at most :data:`DRIFT_ENTRIES`, each
  dropped once it has not been met again for :data:`DRIFT_HOLD`. Its
  :meth:`TalkDrift.report` is what ``oracle/web.json`` carries as ``talk``
  (D58), handed to ``WebService`` as a function.

A note is the host's words for a shape, cut at :data:`REASON_CAP`, and the
version the read named (D16), never a session's text (ADR-009 D17); a read
that raised is noted by its exception's type, never its message. Nothing here
imports ``hosts/`` or writes a file.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .talk import Conversation, Look, Pick, SessionTalk, TalkHost, Unreadable

#: The most of a reason a note keeps, in characters.
REASON_CAP = 200

#: The most entries the ledger keeps; the least recently met goes first.
DRIFT_ENTRIES = 16

#: Seconds an entry is kept once the page has stopped meeting it.
DRIFT_HOLD = 24 * 3600.0

Note = Callable[[str, "str | None"], None]


def unread(value: Any) -> tuple[str, str | None] | None:
    """The reason and version of an ``Unreadable`` answer, else ``None``.

    The seam's ``Unreadable`` is a value with a ``reason`` text and a
    ``version`` (ADR-029 D16); a look, a prompt, the rules or nothing is not.
    A version that is not text is none.
    """
    reason = getattr(value, "reason", None)
    if not isinstance(reason, str) or not hasattr(value, "version"):
        return None
    version = value.version
    return reason, version if isinstance(version, str) else None


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class _Met:
    first: float
    last: float


class TalkDrift:
    """What the page could not read: each reason and version, when first and
    last met. Thread-safe: the page notes from its request threads and the
    loop reports from its own."""

    def __init__(self, clock: Callable[[], float] = time.time,
                 entries: int = DRIFT_ENTRIES, hold: float = DRIFT_HOLD) -> None:
        self._clock = clock
        self._entries = entries
        self._hold = hold
        self._met: dict[tuple[str, str | None], _Met] = {}
        self._lock = threading.Lock()

    def note(self, reason: str, version: str | None) -> None:
        """Note one read that could not read ``reason``, on ``version``."""
        text = reason if isinstance(reason, str) else str(reason)
        if len(text) > REASON_CAP:
            text = text[: REASON_CAP - 1] + "…"
        key = (text, version if isinstance(version, str) else None)
        now = self._clock()
        with self._lock:
            met = self._met.get(key)
            if met is not None:
                met.last = now
                return
            while len(self._met) >= self._entries:
                stale = min(self._met, key=lambda k: self._met[k].last)
                del self._met[stale]
            self._met[key] = _Met(now, now)

    def report(self) -> list[dict[str, Any]]:
        """The entries met within the hold, oldest first: ``reason``,
        ``version`` and ``since``, when first met. When each was last met is
        not reported, so a read every few seconds does not change it."""
        now = self._clock()
        with self._lock:
            for key in [k for k, m in self._met.items() if now - m.last >= self._hold]:
                del self._met[key]
            kept = sorted(self._met.items(), key=lambda item: item[1].first)
        return [{"reason": reason, "version": version, "since": _iso(met.first)}
                for (reason, version), met in kept]


class NotingTalk:
    """A ``SessionTalk`` that is ``talk``, and notes what its reads could not read.

    Every answer is ``talk``'s, handed back unchanged; a read that raises is
    noted and raised again. ``note(reason, version)`` is told each time.
    """

    def __init__(self, talk: SessionTalk, note: Note) -> None:
        self.talk = talk
        self._note = note

    def _read(self, read: Callable[[], Any]) -> Any:
        try:
            found = read()
        except Exception as exc:
            self._note(f"the host's read raised {type(exc).__name__}", None)
            raise
        noted = unread(found)
        if noted is not None:
            self._note(*noted)
        return found

    # -- the reads, noted -------------------------------------------------------------

    def _pieces(self, read: Callable[[], Any]) -> Any:
        found = self._read(read)
        stopped = unread(getattr(found, "unreadable", None))
        if stopped is not None:
            self._note(*stopped)
        return found

    def conversation(self, host: TalkHost) -> Conversation:
        return self._pieces(lambda: self.talk.conversation(host))

    def earlier(self, host: TalkHost, before: str) -> Conversation | None:
        return self._pieces(lambda: self.talk.earlier(host, before))

    def quiet(self, host: TalkHost) -> Look | Unreadable:
        return self._read(lambda: self.talk.quiet(host))

    def pending(self, host: TalkHost) -> Any:
        return self._read(lambda: self.talk.pending(host))

    def rules(self, host: TalkHost) -> Any:
        return self._read(lambda: self.talk.rules(host))

    # -- the rest, forwarded ----------------------------------------------------------

    def commands(self, host: TalkHost) -> Sequence[tuple[str, str]]:
        return self.talk.commands(host)

    def deliver(self, host: TalkHost, text: str) -> tuple[str, str]:
        return self.talk.deliver(host, text)

    def digest(self, kind: str, text: str) -> str:
        return self.talk.digest(kind, text)

    def refuses(self, kind: str, text: str) -> str | None:
        return self.talk.refuses(kind, text)

    def interrupt(self, host: TalkHost) -> tuple[str, str]:
        return self.talk.interrupt(host)

    def receipt(self, host: TalkHost, kind: str, since: float) -> Any:
        return self.talk.receipt(host, kind, since)

    def answer(self, host: TalkHost, pending: Any, picks: Sequence[Pick]) -> tuple[str, str]:
        return self.talk.answer(host, pending, picks)

    def answer_digest(self, pending: Any, picks: Sequence[Pick]) -> str:
        return self.talk.answer_digest(pending, picks)

    def answer_permission(self, host: TalkHost, pending: Any,
                          choice: int) -> tuple[str, str]:
        return self.talk.answer_permission(host, pending, choice)

    def permission_digest(self, pending: Any, choice: int) -> str:
        return self.talk.permission_digest(pending, choice)

    def remove_rule(self, settings: str, rule: str) -> tuple[str, str]:
        return self.talk.remove_rule(settings, rule)
