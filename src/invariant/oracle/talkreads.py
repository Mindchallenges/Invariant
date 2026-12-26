"""What a read of one conversation finds, as values (ADR-045 I15, ADR-029).

Two doors lead to a conversation: today's page (``oracle/web``) and the app
(``oracle/conversations``). Whose window a key names, what its transcript
says, what it waits for, what may be sent and what a sending is bound to is
worked out here once for both, so neither can show or allow what the other
does not. Each door words it for itself.

**In pieces.** :func:`pieces` makes of a host's entries what the app draws: a
text each, and tool calls next to each other as one piece. :func:`since` says
which of them a reader who has some already still needs. The Mac remembers
nothing for that: the reader brings the key of its last piece and the
``mark``, a digest of all it was served with the host's name for the last
entry in it. The last piece comes again with what is new, since steps may
have joined it.

The values are value objects (``patterns.rst#domain.value-object``), the rest
are pure functions over them. Nothing here imports ``hosts/``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any

from .callreads import LEFT as LEFT_PLACE
from .scan import ROW_HOST, ROW_SESSION, conversation_row, row_key
from .sessionreads import opened_as
from .signals import (
    TURN_BUSY,
    TURN_IDLE,
    TURN_WAITING,
    WAITING,
    WAITING_FILED,
    WAITING_INPUT,
)
from .talk import (
    CONVERSATION_ENTRIES,
    KIND_QUESTION,
    PROMPT_KINDS,
    ROLE_TOOL,
    ROLES,
    Conversation,
    Entry,
    Fingerprint,
    QuestionRead,
    Reply,
    SessionTalk,
    Talker,
    TalkHost,
    Turns,
    capped,
    current_host,
    cursor,
    fingerprint,
    live_host,
    offered,
    own_status,
    read_prompt,
    turns,
)

if TYPE_CHECKING:
    from .devices import Device

#: The most the pieces of one answer take, as JSON; the oldest go first, and are
#: asked for when the reader gets there.
PIECES_CAP = 480 << 10

#: How a conversation stands (:func:`stands`).
CLOSED = "closed"      #: no window of it is open
UNKNOWN = "unknown"    #: the Mac cannot tell whether one is
LEFT = "left"          #: the agent is not in that place any more
ASKS = "asks"          #: it waits on a prompt
READY = "ready"        #: it takes a message now
BUSY = "busy"
STILL = "still"        #: its record says that its turn goes on, and long nothing was heard of it


# -- whose conversation it is ----------------------------------------------------------


@dataclass(frozen=True)
class Window:
    """The conversation a row's key names: its row, its project's root and name,
    and what a sending to it is bound to, ``None`` while no window is open."""

    key: str
    row: Mapping[str, Any]
    project: str
    name: str
    fp: Fingerprint | None

    @property
    def live(self) -> bool:
        return self.fp is not None

    @property
    def untold(self) -> bool:
        """Whether nobody can tell that its window is open, or that it is not."""
        host = current_host(self.row)
        return self.fp is None and host is not None and host.get("alive") is None

    @property
    def session(self) -> str | None:
        """The session it works on, ``None`` for a window that has none."""
        found = self.row.get("session_id") if self.row.get("kind") == ROW_SESSION else None
        return found if isinstance(found, str) and found else None

    @property
    def opened_as(self) -> str | None:
        """The name it was opened with, as words; ``None`` where it has none."""
        return opened_as(self.row)

    @property
    def turn_waits(self) -> bool:
        """Whether its agent's turn waits for something, by its record."""
        return self.row.get("turn_state") == TURN_WAITING


def find(document: Mapping[str, Any], key: str) -> Window | None:
    """The window ``key`` names, by the key that was asked, also where a task has it by now
    (``scan.conversation_row``); ``None`` when the document has none.
    Only a session's and an unbound window's row has one to read."""
    row = conversation_row(document, key)
    if row is None:
        return None
    named = next(((project.get("project") or {}).get("name")
                  for project in document.get("projects", [])
                  if any(one is row for one in project.get("rows", []))), None)
    reads = row.get("kind") in (ROW_SESSION, ROW_HOST) and live_host(row) is not None
    return Window(key, row, str(row.get("project") or ""),
                  str(named or row.get("project_name") or ""), fingerprint(row) if reads else None)


# -- what is read of it ------------------------------------------------------------------


@dataclass(frozen=True)
class _Read:
    """A conversation nobody could read, or one there is nothing of."""

    entries: tuple[Entry, ...] = ()
    unreadable: Any = None


@dataclass(frozen=True)
class WindowRead:
    """One read of a window: its entries, the newest of them as today's page has
    them, what it waits for, what may be done with it, and how it stands."""

    conversation: Conversation
    turns: Turns
    asked: QuestionRead | None
    offered: Mapping[str, Any]
    stands: str


def asked(window: Window, talk: SessionTalk) -> QuestionRead | None:
    """The question or permission prompt the window waits on, read now; ``None``
    when its record says neither waits (ADR-029 D44, D51)."""
    fp = window.fp
    if fp is None or fp.waiting not in PROMPT_KINDS:
        return None
    return read_prompt(talk, TalkHost(fp.host, fp.tty, fp.pid), fp.waiting)


def answered(asked: QuestionRead | None) -> bool:
    """Whether a prompt its record names was looked for and is not there any more."""
    return asked is not None and asked.nothing


def seen(row: Mapping[str, Any], talk: SessionTalk, talker: Talker) -> Mapping[str, Any]:
    """The scan's row as its conversation shows it now, for ``reads.Reader``.

    A record that names a prompt is written later than an answer given at the Mac: where
    the program has no word of its own for how it stands, the prompt is looked for, and one
    that is gone is no wait: the agent went on. One nobody could look for is still asked.
    And a typing may have found that no agent is there any more, which no scan sees; that
    never stands in the place of what is asked.
    """
    window = Window(str(row_key(dict(row))), row, "", "", fingerprint(row))
    fp = window.fp
    if row.get("kind") not in (ROW_SESSION, ROW_HOST) or fp is None:
        return row
    others = [sign for sign in row.get("signals") or ()
              if sign.get("kind") != WAITING or sign.get("cause") == WAITING_FILED]
    status, gone = own_status(current_host(row) or {}), False
    if status is None and fp.waiting in PROMPT_KINDS:
        found = asked(window, talk)
        gone = answered(found)
        if found is not None and found.other:       # the record does not know what is asked
            return {**row, "signals": [
                {"kind": WAITING, "cause": WAITING_INPUT, "alert": True}, *others]}
    if status == "waiting" or status is None and fp.asking and not gone:
        return row
    if talker.left(fp):
        return {**row, "turn_state": TURN_IDLE, "signals": [
            *others, {"kind": LEFT_PLACE, "cause": "", "alert": True}]}
    return {**row, "turn_state": TURN_BUSY, "signals": others} if gone else row


def stands(window: Window, asked: QuestionRead | None, left: bool) -> str:
    """How the conversation stands, one of :data:`CLOSED` to :data:`STILL`.

    The program's own status says whether it waits. Without one its record does, and
    that is written later than an answer given at the Mac: a prompt nobody finds any
    more asks nothing.
    """
    fp = window.fp
    if fp is None:
        return UNKNOWN if window.untold else CLOSED
    status = own_status(current_host(window.row) or {})
    waits = status == "waiting" if status is not None else fp.asking and not answered(asked)
    if waits:
        return ASKS
    if left:
        return LEFT
    if fp.ready:
        return READY
    return STILL if status is None and window.row.get("turn_state") == TURN_IDLE else BUSY


def read(window: Window, talk: SessionTalk, talker: Talker | None = None) -> WindowRead:
    """The window read now. A read that raises, for any reason, is unreadable and
    shows nothing (ADR-029 ruling 11). Without a ``talker`` nothing may be sent,
    and what the window waits for is not asked."""
    conversation: Conversation = _Read()
    if window.fp is not None:
        try:
            conversation = talk.conversation(TalkHost(window.fp.host))
        except Exception:  # noqa: BLE001 - fail closed: the page says it cannot read it
            conversation = _Read(unreadable=True)
    shown = turns(conversation)
    if talker is None:
        return WindowRead(conversation, shown, None, offered(window.live, shown.unreadable),
                          stands(window, None, False))
    prompt = asked(window, talk)
    return WindowRead(conversation, shown, prompt,
                      talker.offered(window.fp, window.live, shown.unreadable, prompt),
                      stands(window, prompt, window.fp is not None and talker.left(window.fp)))


def bind(window: Window, found: WindowRead, talker: Talker, device: Device,
         title: str) -> str | None:
    """The nonce of the next sending, bound to what ``found`` saw; ``None`` where
    nothing may be sent. The question is bound with it where it may be answered,
    since an answer names its choices by their place in it."""
    may = found.offered
    if window.fp is None or not (may["send"] or may["interrupt"] or may["answer"]):
        return None
    prompt = found.asked
    bound = (prompt.question if may["answer"] and prompt is not None
             and prompt.kind == KIND_QUESTION else None)
    return talker.issue(device.id, window.key, window.fp, window.project, window.name, title,
                        pending=bound)


def confirm(window: Window, choice: Any, talk: SessionTalk, talker: Talker, device: Device,
            title: str) -> Reply:
    """A permission's choice, by its place in the prompt, asked about: the prompt
    read fresh and a nonce for this choice alone, or why not (ADR-029 D50)."""
    return talker.confirm(device, window.key, window.fp, window.live, False, asked(window, talk),
                          choice, window.project, window.name, title)


# -- in pieces ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Piece:
    """A text, or tool calls next to each other: ``lines`` holds one for each.
    ``keys`` are its entries', whose first is its own, ``open`` says that the
    last is a call with no result yet. ``cut``: the text was longer, or the calls began further back."""

    keys: tuple[str, ...]
    role: str
    text: str
    at: float
    cut: bool
    lines: tuple[str, ...] = ()
    open: bool = False

    @property
    def key(self) -> str:
        return self.keys[0]


@dataclass(frozen=True)
class Pieces:
    """Pieces oldest first, the key to ask what is before them by, and whether the
    reading ends there: at a shape nobody knows, or as far back as a read goes."""

    pieces: tuple[Piece, ...]
    earlier: str | None
    unread: bool


def pieces(conversation: Conversation) -> Pieces:
    """The newest :data:`CONVERSATION_ENTRIES` entries as pieces.

    Tool calls the window's edge would part are taken whole as far as the host
    read them, so that their number does not fall while the agent goes on.
    """
    entries = list(conversation.entries)
    start = max(0, len(entries) - CONVERSATION_ENTRIES)
    while start and entries[start].role == entries[start - 1].role == ROLE_TOOL:
        start -= 1
    known = next((n + 1 for n in range(len(entries) - 1, start - 1, -1)
                  if entries[n].role not in ROLES), None)
    if known is not None:
        return Pieces(_grouped(entries[known:], more=True), None, True)
    earlier = _key(entries[start]) if start else getattr(conversation, "before", None)
    ends = conversation.unreadable is not None or not getattr(conversation, "whole", True)
    unread = not start and ends and earlier is None
    return Pieces(_grouped(entries[start:], more=bool(start) or ends), earlier or None, unread)


def _key(entry: Entry) -> str:
    return str(getattr(entry, "key", "") or "")


def _grouped(entries: Sequence[Entry], more: bool) -> tuple[Piece, ...]:
    """The entries as pieces; ``more`` says that something is before them."""
    out: list[Piece] = []
    for n, entry in enumerate(entries):
        text, cut = capped(entry)
        if entry.role != ROLE_TOOL:
            out.append(Piece((_key(entry),), entry.role, text, entry.at, cut))
            continue
        running = bool(getattr(entry, "open", False))
        if out and out[-1].role == ROLE_TOOL:
            before = out.pop()
            out.append(Piece((*before.keys, _key(entry)), ROLE_TOOL, "", entry.at, before.cut,
                             (*before.lines, text), running))
        else:
            out.append(Piece((_key(entry),), ROLE_TOOL, "", entry.at, not n and more, (text,),
                             running))
    return tuple(out)


def within(found: Pieces, cap: int = PIECES_CAP) -> Pieces:
    """The newest of ``found`` that take at most ``cap`` bytes; the last one
    always, and what is left out is what comes before."""
    room, start = cap, len(found.pieces)
    while start:
        room -= len(json.dumps(asdict(found.pieces[start - 1])))
        if room < 0 and start < len(found.pieces):
            break
        start -= 1
    return found if not start else Pieces(found.pieces[start:], found.pieces[start].key or None,
                                          False)


def mark_of(shown: Sequence[Piece]) -> str:
    """The name of what is shown: equal pieces have equal ones."""
    digest = cursor({"pieces": [asdict(piece) for piece in shown]})
    return f"{digest}~{shown[-1].keys[-1] if shown else ''}"


def since(shown: Sequence[Piece], after: str | None,
          mark: str | None) -> tuple[tuple[Piece, ...], str | None]:
    """What a reader who has the piece ``after`` and the ``mark`` still needs, and
    the piece the first of it takes the place of.

    Nothing new is no piece and ``after``. A place that is not among them any
    more, or that was not this reader's, is all of them and ``None``.
    """
    if after and mark == mark_of(shown) and shown:
        return (), after
    last = (mark or "").partition("~")[2]
    if after and last:
        for n, piece in enumerate(shown):
            # Steps whose beginning is out of reach by now go by another key.
            if last in piece.keys and (piece.key == after or piece.cut):
                return tuple(shown[n:]), after
    return tuple(shown), None
