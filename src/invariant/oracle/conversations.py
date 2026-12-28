"""A conversation with an agent in the app: its eight routes (ADR-045 I15).

The second door to what ADR-029 built. What a conversation says, what may be
sent to it and what a sending is bound to is ``oracle/talkreads``', the same
for today's page; the nonce, the fingerprint, the hold with its Undo, the
waiting for a turn's end, the typing, the receipt and the audit line are
``oracle/talk.Talker``'s, untouched. Here a key becomes a conversation in the
app's values and words (``talkwords``), and what the app sends is handed to
the talker. The web agent has checked the token, the origin and the body.

**Nothing of a conversation is kept.** A read answers what the reader still
needs (``talkreads.since``); what is further back is read when it is asked
for. Neither is written anywhere, nor packed: a compressed answer's length
tells what in it is alike, and these hold a nonce and what others wrote.

**A look takes the scan that was made,** whose age its answer says; a message about something
and the sheet of a permission begin with a scan of their own, as every sending does
(DEC_ADR_050_D4).

**What a message is about** is named and never worded by the app: a rule and
the way past it, or a note. ``about`` turns that into the sentence, or finds
that it does not hold any more, and then nothing is sent. What waits for the user outside
of a conversation ``outside`` names, with the way there: a sign-off or a question that was
filed, which are other features', or what the task itself calls with, which is this one's.

:class:`ConversationPage` is a Facade (``patterns.rst#gof.facade``) over the
reads, the talk seam and the talker, for the routes.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from http import HTTPStatus
from typing import Any, Literal

from ..core.questions import OPEN as OPEN_QUESTION
from . import talkwords as words
from .contract import sessions as contract
from .contract.tasks import Said, Step
from .reads import (
    NO_NAME,
    REPLY,
    WAITING_ANSWERED,
    Reads,
    Session,
    asked,
    calling,
    comes_back,
    session_stop,
    silent,
    untold,
)
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup
from .talk import (
    BODY_CAP,
    KIND_INTERRUPT,
    KIND_MESSAGE,
    KIND_PERMISSION,
    KIND_QUESTION,
    NONCE_TTL,
    PROMPT_KINDS,
    ROLE_TOOL,
    Glance,
    Reply,
    SessionTalk,
    Talker,
    TalkHost,
    current_host,
    filed_dialog,
    pending_view,
)
from .talkreads import (
    ASKS,
    BUSY,
    READY,
    STILL,
    Piece,
    Window,
    WindowRead,
    bind,
    confirm,
    find,
    mark_of,
    pieces,
    read,
    since,
    within,
)

#: The sentence of what a message is about in the conversation of a window, or
#: ``None`` where that does not hold any more.
Abouts = Callable[[Window, contract.About], "str | None"]

#: What waits for the user outside of the conversation of a session, the first to be
#: answered first, each with the way there or ``None`` where this app has none.
Outside = Callable[[Session, Reads],
                   Iterable[tuple[Literal["signoff", "question", "task", "look"], Step | None]]]


def _nothing(session: Session, reads: Reads) -> tuple[()]:
    """Nothing waits outside of a conversation, as nobody was named who knows."""
    return ()


def _none(window: Window, about: contract.About) -> str | None:
    """Nobody was named who words what a message is about: none is sent with it."""
    return None


class ConversationPage:
    """The conversations of this Mac for the app.

    ``document`` is the scan's assessed document, whose rows say what window a
    key names and how it stands, scanned anew, and ``last`` the one ``reads`` are made
    of, for a look; without it a look scans too. ``reads`` is the machine as the app's
    other screens see it, for a title, a colour and a filed question. ``talk``
    is the host's seam, ``glance`` its reads for a screen that shows many tasks (``talk``
    without one), and ``talker`` the one today's page sends through, so
    that the two share each conversation's order and its limits. ``about`` and
    ``outside`` are what the feature's tasks know of it (``tasks``).
    """

    def __init__(self, document: Callable[[], Mapping[str, Any]], reads: Callable[[], Reads],
                 talk: SessionTalk, talker: Talker, *,
                 last: Callable[[], Mapping[str, Any]] | None = None, glance: Glance | None = None,
                 about: Abouts = _none, outside: Outside = _nothing) -> None:
        self._document = document
        self._last = last or document
        self._glance = glance or talk
        self._reads = reads
        self._talk = talk
        self._talker = talker
        self._about = about
        self._outside = outside

    def endpoints(self) -> tuple[Endpoint, ...]:
        """The routes, for the feature's one group."""
        return (
            Endpoint(contract.GET_CONVERSATION, self._show),
            Endpoint(contract.GET_EARLIER, self._earlier),
            Endpoint(contract.POST_SEND, self._send, cap=BODY_CAP),
            Endpoint(contract.POST_STOP, self._stop),
            Endpoint(contract.POST_ANSWER, self._answer, cap=BODY_CAP),
            Endpoint(contract.GET_CHOICE, self._ask),
            Endpoint(contract.POST_CHOICE, self._choose),
            Endpoint(contract.POST_UNDO, self._undo),
        )

    def routes(self) -> RouteGroup:
        return RouteGroup(contract.FEATURE.id, self.endpoints())

    # -- whose it is -----------------------------------------------------------------

    def _window(self, call: Call) -> Window | Refused:
        """The conversation the query names, for a look."""
        return self._named(call, call.query.get("of", ""), self._last)

    def _named(self, call: Call, of: str,
               document: Callable[[], Mapping[str, Any]]) -> Window | Refused:
        try:
            window = find(document(), of)
        except Exception:  # noqa: BLE001 - said to the page, which asks again
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, words.MAC_UNREAD)
        if window is not None:
            return window
        return Refused(HTTPStatus.NOT_FOUND,
                       words.closed_with(self._talker.sends(call.device.id, of)))

    def _known(self, window: Window) -> tuple[str, int, Session | None]:
        """Its title, its project's colour and its session, as every screen has them."""
        return self._seen(window, self._reads())

    def _seen(self, window: Window, reads: Reads) -> tuple[str, int, Session | None]:
        project = reads.project(window.project)
        session = project.session(window.session) if project is not None else None
        return (session.title if session is not None else window.opened_as or NO_NAME,
                project.tint if project is not None else 0, session)

    def heard(self, document: Mapping[str, Any], key: str) -> tuple[tuple[Said, ...], bool, bool]:
        """For a task's screen: the last thing each of the two said, the older first,
        whether a message can be sent now, and whether what is asked can be answered. Nothing
        is bound to it, so a sending still begins with a read of its own, and ``document`` is
        one that was made already."""
        window = find(document, key)
        if window is None:
            return (), False, False
        found = read(window, self._glance, self._talker)
        last: dict[str, Said] = {}
        for piece in pieces(found.conversation).pieces:
            if piece.role != ROLE_TOOL and piece.text:
                last[piece.role] = Said(words.BY[piece.role], piece.text, piece.at)  # type: ignore[arg-type]
        may = words.allowed(found.stands, found.offered)
        # What a turn of which nothing is heard ends with, nobody can say, nor when.
        tells = may.write and found.stands != STILL
        return tuple(sorted(last.values(), key=lambda one: one.at)), tells, may.answer

    # -- reading -----------------------------------------------------------------------

    def _show(self, call: Call) -> Answer:
        window = self._window(call)
        if isinstance(window, Refused):
            return window
        reads = self._reads()
        title, tint, session = self._seen(window, reads)
        project = reads.project(window.project)
        waits = tuple(self._outside(session, reads)) if session is not None else ()
        back = (comes_back(project, session) if project is not None and session is not None
                else None)
        found = read(window, self._talk, self._talker)
        shown = within(pieces(found.conversation))
        new, joins = since(shown.pieces, call.query.get("after"), call.query.get("mark"))
        may = words.allowed(found.stands, found.offered, filed_dialog(window.row))
        prompt = found.asked
        # Nobody has to go on with one that has landed, or that nobody started from the line.
        rests = session is not None and (
            session.landed or project is not None and session in project.stayed)
        line = words.first(self._standing(window, session, found, may, waits, back, not rests))
        return Data(contract.Conversation(
            of=window.key,
            task=session_stop(window.project, window.session) if window.session else None,
            project=window.project, name=window.name, tint=tint, title=title,
            says=line.says, short=line.short, tone=line.tone,
            answer=waits[0][1] if waits else None,
            turns=_turns(new, found.stands == BUSY), joins=joins, mark=mark_of(shown.pieces),
            earlier=shown.earlier, unread=words.UNREAD if shown.unread else None,
            asks=words.prompt(
                pending_view(prompt),
                str(getattr(getattr(prompt, "question", None), "wants", "") or ""),
            ) if found.stands == ASKS else None,
            may=may,
            sends=tuple(self._sent(send)
                        for send in self._talker.sends(call.device.id, window.key)),
            commands=self._commands(window) if may.write else (),
            turn=bind(window, found, self._talker, call.device, title),
            boot=self._talker.boot))

    @staticmethod
    def _standing(window: Window, session: Session | None, found: WindowRead, may: contract.May,
                  waits: Sequence[tuple[str, Step | None]], back: str | None,
                  missed: bool) -> words.Standing:
        """What the first line is chosen by. One no task belongs to calls by its own row."""
        calls = session.calls if session is not None else calling(window.row)
        if session is None and not waits and any(asked(one) is None for one in calls):
            waits = ((words.LOOK, None),)
        if session is None and not waits and window.turn_waits and (
                (current_host(window.row) or {}).get("dialog") == OPEN_QUESTION):
            waits = ((words.QUESTION, None),)           # filed by a task it is not bound to
        waiting = window.fp.waiting if window.fp is not None else None
        kind, way = waits[0] if waits else (None, None)
        return words.Standing(
            found.stands,
            waiting if waiting in PROMPT_KINDS and not (  # type: ignore[arg-type]
                found.asked is not None and found.asked.other) else words.ANSWER,
            may.answer, may.write and found.stands != STILL,
            called=found.stands in (READY, STILL) and any(asked(one) in REPLY for one in calls),
            silent=any(map(silent, calls)), back=back, dialog=filed_dialog(window.row),
            answered=any(asked(one) == WAITING_ANSWERED for one in calls),
            asked_before=any(map(untold, calls)),
            missed=missed,
            behind=window.row.get("turn_state") == "background",
            outside=kind, way=way is not None)

    def _commands(self, window: Window) -> tuple[contract.Command, ...]:
        fp = window.fp
        listed = self._talk.commands(TalkHost(fp.host, fp.tty, fp.pid)) if fp is not None else ()
        return tuple(contract.Command(command, does) for command, does in listed)

    def _earlier(self, call: Call) -> Answer:
        window = self._window(call)
        if isinstance(window, Refused):
            return window
        if window.fp is None:
            return Refused(HTTPStatus.CONFLICT, words.not_open(window.untold))
        try:
            found = self._talk.earlier(TalkHost(window.fp.host), call.query.get("before", ""))
        except Exception:  # noqa: BLE001 - fail closed: it ends here, and says so
            return Data(contract.Earlier((), None, words.UNREAD))
        if found is None:
            return Refused(HTTPStatus.CONFLICT, words.MOVED)
        shown = within(pieces(found))
        return Data(contract.Earlier(_turns(shown.pieces, False), shown.earlier,
                                     words.UNREAD if shown.unread else None))

    # -- sending -------------------------------------------------------------------------

    def _send(self, call: Call) -> Answer:
        sending: contract.Sending = call.request
        text = sending.text
        if sending.about is not None:
            window = self._named(call, sending.of, self._document)
            if isinstance(window, Refused):
                return window
            said = self._about(window, sending.about)
            if said is None:
                return Refused(HTTPStatus.CONFLICT, words.CHANGED)
            text = f"{said}\n\n{text}" if text.strip() else said
        return self._posted(call, sending.of, sending.turn, KIND_MESSAGE, text=text)

    def _stop(self, call: Call) -> Answer:
        return self._posted(call, call.request.of, call.request.turn, KIND_INTERRUPT)

    def _answer(self, call: Call) -> Answer:
        """The host counts choices from nought, a person from one."""
        given = [{"choices": [number - 1 for number in reply.choices], "other": reply.other}
                 for reply in call.request.answers]
        return self._posted(call, call.request.of, call.request.turn, KIND_QUESTION, answers=given)

    def _ask(self, call: Call) -> Answer:
        window = self._named(call, call.query.get("of", ""), self._document)
        if isinstance(window, Refused):
            return window
        number = call.query.get("choice", "")
        choice = int(number) - 1 if re.fullmatch(r"[0-9]{1,3}", number) else None
        title, _, _ = self._known(window)
        reply = confirm(window, choice, self._talk, self._talker, call.device, title)
        if reply.status != HTTPStatus.OK:
            return Refused(reply.status, words.not_offered(reply.body["reason"], window.untold))
        return Data(words.asked(window, title, reply.body, call.clock() + NONCE_TTL))

    def _choose(self, call: Call) -> Answer:
        return self._posted(call, call.request.of, call.request.turn, KIND_PERMISSION,
                            choice=call.request.choice - 1)

    def _undo(self, call: Call) -> Answer:
        return self._replied(self._talker.cancel(call.device, call.request.id))

    def _posted(self, call: Call, of: str, turn: str, kind: str, text: str | None = None,
                **more: Any) -> Answer:
        return self._replied(self._talker.post(call.device, of, turn, kind, text, **more), text)

    def _replied(self, reply: Reply, text: str | None = None) -> Answer:
        """The talker's reply: how the sending stands, or why there is none. ``text`` goes
        back once to who sent it: a choice is worded here, and nothing keeps it."""
        if "send" not in reply.body:
            return Refused(reply.status, words.refused(reply.body["reason"]))
        return Data(self._sent(reply.body["send"], text))

    def _sent(self, send: Mapping[str, Any], text: str | None = None) -> contract.Sent:
        return words.sent(send, self._talker.inputs[send["kind"]].undo, text)


def _turns(shown: Sequence[Piece], busy: bool) -> tuple[contract.Turn, ...]:
    """The pieces as turns. Only the last can be under way, and only while the
    agent is busy: a call that waits for a permission is not."""
    return tuple(words.turn(piece, busy and n == len(shown) - 1 and piece.role == ROLE_TOOL
                            and piece.open) for n, piece in enumerate(shown))
