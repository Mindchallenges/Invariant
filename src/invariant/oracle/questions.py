"""An agent's question on the page: its eight routes, its card and its action on
a stop (ADR-045 D19 to D23, I9 to I11).

The engine's half of the feature ``oracle-questions``. What a question is, who
may answer it and which answer counts are ``core/questions``' and
``domains/questions``'; here they are put in the words and the values the app
reads, and what a phone sends is handed to them. The web agent has checked the
token, the origin and the body before anything here is called.

**The turn** is what every answer, question back and postponement carries: a
seal over the device, the question and how often the user has spoken to it
(:func:`turn_of`). So it is good for one sending and needs no list, a second
tap changes nothing, and the agent's reply does not spoil what the user is
writing. It is checked and the step taken in one go (``QuestionPage._turns``).

**Nothing is said to be kept before it is.** A refusal is one sentence, with
what became of what was sent.

**What was spoken** counts only as it was written down here: an answer that
names a recording is held to its text (:meth:`QuestionPage._as_spoken`), and
one the user corrected is sent as typed.

:class:`QuestionPage` is a Facade (``patterns.rst#gof.facade``) over the steps,
the files and the listener, for the routes; the rest are pure functions.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
from collections.abc import Callable, Iterable, Sequence
from contextlib import suppress
from datetime import datetime, timedelta, tzinfo
from http import HTTPStatus
from typing import TYPE_CHECKING, Any

from ..core import pictures
from ..core.errors import InvariantError, StateError
from ..core.pictures import PictureRefused
from ..core.questions import (
    ANSWERED,
    ANSWERED_WHERE,
    CHANGE_SECONDS,
    OPEN,
    ORACLE,
    PUT_OFF,
    READ,
    TAKEN_BACK,
    VOICE,
    WAITING,
    WINDOW,
    YOU,
    NotNow,
    NotTaken,
)
from ..core.questions import Question as Filed
from ..core.questionstore import NoSuchQuestion
from ..core.spoken import NotHeard, is_yes, match, written_out
from ..domains.questions import NobodyAnswered
from . import speech
from .contract import questions as contract
from .contract.shared import Action, Card, Detail, Opens
from .contract.tasks import Step
from .reads import Project, Session, Task
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup, Sent
from .slots import Contribution, meanwhile
from .speech import Busy, Hearing, Hearings, Listener, SoundRefused

if TYPE_CHECKING:
    from ..domains.questions import Questions as Steps
    from .reads import Reads, Subject

#: The feature's id, in the app and here.
FEATURE = "oracle-questions"
#: Its screen in the app.
SCREEN = "question"

#: The secret of this start of the web agent: a turn from before is none. One
#: for the process, since the agent makes its app again when the network moves.
SECRET = secrets.token_bytes(32)

#: The hours a reminder stands for (I9), and until when the evening is offered.
EVENING = 19
EVENING_UNTIL = 18
MORNING = 8

#: What the user may speak, whatever language a question is in.
LANGUAGES = ("en", "de")

ANSWER = "answer"
YES = "yes"

_MEDIA = {pictures.PNG: "image/png", pictures.JPEG: "image/jpeg", pictures.WEBP: "image/webp",
          "text": "text/plain; charset=utf-8"}

GONE = "This question is not here any more."
MOVED = "This question has changed since you looked at it. Nothing was sent. Look again first."
UNREAD = "This cannot be read on the Mac now. Try again in a moment."
UNKEPT = "This could not be kept on the Mac. Nothing was sent. Try again."
HEARD_GONE = "What you said is not here any more. Nothing was sent. Say it again."

#: What each refusal of a step is over HTTP; its sentence is its own.
_STATUS: tuple[tuple[type[InvariantError], int], ...] = (
    (NotNow, HTTPStatus.CONFLICT), (NotTaken, HTTPStatus.BAD_REQUEST),
    (NobodyAnswered, HTTPStatus.FORBIDDEN), (Busy, HTTPStatus.CONFLICT),
    (NotHeard, HTTPStatus.CONFLICT))
_WHY_STATUS = {"kind": HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "broken": HTTPStatus.BAD_REQUEST,
               "size": HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
               "long": HTTPStatus.REQUEST_ENTITY_TOO_LARGE}

_FIRST = {ORACLE: "in Oracle", WINDOW: "at the Mac", VOICE: "by speaking"}

#: The parts of a question as its reader would call them.
_PARTS = {
    "question": "The question itself", "about": "What this is about",
    "why_now": "Why it is asked now", "choices": "What each choice leads to",
    "open": "What kind of answer helps", "recommends": "What the agent recommends",
    "many": "Whether several may be taken", "language": "The language it is in",
    "attached": "Something it shows"}


# -- the turn --------------------------------------------------------------------------


def turn_of(device: str, question: Filed, secret: bytes) -> str:
    """The seal of the user's next sending to ``question`` from ``device``."""
    asked = sum(1 for said in question.talk if said.by == YOU)
    sealed = "\n".join((device, question.id, str(len(question.answers)), str(asked),
                        str(question.put_offs)))
    return hmac.new(secret, sealed.encode("utf-8"), hashlib.sha256).hexdigest()


# -- when to be reminded -----------------------------------------------------------------


def _local(at: float, zone: tzinfo | None) -> datetime:
    return datetime.fromtimestamp(at, zone)


def _hour(at: datetime) -> str:
    return f"{at.hour}:{at.minute:02}"


def reminders(now: float, zone: tzinfo | None = None) -> dict[str, tuple[float, str]]:
    """Each time the user can pick now, with its words: an hour from now, this
    evening while it is still to come, and tomorrow morning."""
    today = _local(now, zone)
    whole = today.replace(minute=0, second=0, microsecond=0)
    hour, evening = today + timedelta(hours=1), whole.replace(hour=EVENING)
    tomorrow = (whole + timedelta(days=1)).replace(hour=MORNING)
    found = {"hour": (now + 3600, f"In one hour, at {_hour(hour)}")}
    if today.hour < EVENING_UNTIL:
        found["evening"] = (evening.timestamp(), f"This evening, at {_hour(evening)}")
    found["tomorrow"] = (tomorrow.timestamp(), f"Tomorrow, at {_hour(tomorrow)}")
    return found


def put_off_says(until: float | None, now: float, zone: tzinfo | None = None) -> str:
    """The sentence of a question that is put off."""
    if until is None:
        return "You asked to be reminded later."
    then, today = _local(until, zone), _local(now, zone)
    days = (then.date() - today.date()).days
    part = {(EVENING, 0): "evening", (MORNING, 0): "morning"}.get((then.hour, then.minute))
    if part is not None and days == 0:
        when = f"this {part}"
    elif part is not None and days == 1:
        when = f"tomorrow {part}"
    else:
        when = f"at {_hour(then)}"
    return f"You asked to be reminded {when}."


# -- the words -----------------------------------------------------------------------------


def stands_still(project: Project | None, name: str) -> str:
    """What stands still until the user answers; one whose project is not read is taken to
    hold it up."""
    nothing = f"Nothing else starts in {name} until you answer."
    said = nothing if project is None else meanwhile(project, nothing)
    return said if said == nothing else f"Only this task stands still until you answer. {said}"


def _lacks(question: Filed) -> tuple[str, ...]:
    """What its writer left out, by what its reader would call it, each once."""
    named = dict.fromkeys(_PARTS.get(str(one.get("part")), "Something in it")
                          for one in question.lacks)
    return tuple(f"{name} is missing or not whole." for name in named)


# -- the contract's values -------------------------------------------------------------------


def _choices(question: Filed) -> tuple[contract.Choice, ...]:
    best = question.recommends
    return tuple(contract.Choice(
        number, one.title, one.leads_to, one.picture,
        best.why if best is not None and best.choice == number else None,
        "It will ask for your sign-off afterwards." if one.signature else None)
        for number, one in enumerate(question.choices, start=1))


def _open(question: Filed) -> contract.OpenAnswer | None:
    if question.open is None:
        return None
    best = question.recommends
    return contract.OpenAnswer(question.open.helps, question.open.example,
                               (best.answer or "") if best else "", best.why if best else "")


def _answer(question: Filed, now: float, stays: bool) -> contract.Answered | None:
    given = question.answer
    if given is None:
        return None
    until = question.answers[0].at + CHANGE_SECONDS
    return contract.Answered(
        given.choices, given.words, given.files, ANSWERED_WHERE.get(given.channel, "Answered"),
        given.at, until if now <= until else None,
        "The agent has it and goes on." if question.state == READ
        else "Kept. If its dialog is still open in the conversation on the Mac, close it there: "
        "then the agent reads this." if stays
        else "Kept. The agent reads it when it is back.")


def _following(question: Filed, held: Iterable[Filed]) -> str | None:
    """The next of those filed together that is still open: after this one,
    else from the first."""
    together = [one for one in held if question.batch and one.batch == question.batch]
    place = next((n for n, one in enumerate(together) if one.id == question.id), 0)
    return next((one.id for one in (*together[place + 1:], *together[:place])
                 if one.state in WAITING), None)


def heard(question: Filed, hearing: Hearing) -> contract.Heard:
    """What was made of a recording, for ``question``."""
    if hearing.written is None:
        state = speech.WORKING if hearing.state == speech.WORKING else speech.NOTHING
        return contract.Heard(hearing.id, state, "", (), "", None, False, hearing.why)
    text = hearing.written.text
    if hearing.use == YES:
        return contract.Heard(hearing.id, speech.DONE, text, (), "", None, is_yes(text), None)
    titles = [one.title for one in question.choices]
    picked = match(text, titles, many=question.many)
    return contract.Heard(hearing.id, speech.DONE, text, picked.choices, picked.words,
                          f"I would write down: {written_out(picked, titles)}", False, None)


# -- the feature as the host is handed it --------------------------------------------------------


def contribution(page: QuestionPage) -> Contribution:
    """The feature as the host is handed it."""
    return Contribution(FEATURE, routes=page.routes(), cards=page.cards, actions=page.actions,
                        steps=page.asked_by, screens=(SCREEN,))


class QuestionPage:
    """The page's side of every question on this Mac.

    ``file`` reads a file of a question, ``reads`` is the machine as the lines
    read it, for a project's name and colour, and ``start`` runs what takes
    longer than a request. ``zone`` is the Mac's own unless a test says.
    """

    def __init__(self, steps: Steps, *, file: Callable[[str, str], tuple[str, bytes] | None],
                 reads: Callable[[], Reads], listener: Listener,
                 start: Callable[[Callable[[], None]], None] = speech.beside,
                 zone: tzinfo | None = None, secret: bytes = SECRET) -> None:
        self.steps = steps
        self.file = file
        self.reads = reads
        self.hearings = Hearings(listener, start=start)
        self.zone = zone
        self.secret = secret
        #: Held from the look at a turn until its step is taken.
        self._turns = threading.Lock()
        #: The questions a picture is being kept for.
        self._sending: set[str] = set()

    def routes(self) -> RouteGroup:
        def endpoint(route: Any, handler: Callable[[Call], Answer],
                     cap: int | None = None) -> Endpoint:
            unkept = UNREAD if route.method == "GET" else UNKEPT
            return Endpoint(route, lambda call: _refusing(handler, call, unkept), cap)

        return RouteGroup(contract.FEATURE.id, (
            endpoint(contract.GET_QUESTION, self._show),
            endpoint(contract.GET_FILE, self._file),
            endpoint(contract.POST_ANSWER, self._answer),
            endpoint(contract.POST_ASK_BACK, self._ask_back),
            endpoint(contract.POST_LATER, self._later),
            endpoint(contract.POST_FILE, self._attach, pictures.MAX_BYTES),
            endpoint(contract.POST_SPEECH, self._listen, speech.MOST_BYTES),
            endpoint(contract.GET_SPEECH, self._heard)))

    # -- reading

    def _get(self, call: Call) -> Filed:
        return self.steps.shelf.get(call.parts["id"])

    def _called(self, question: Filed, reads: Reads) -> tuple[str, int]:
        """A project's name and its colour; a question outlives its project."""
        found = reads.project(question.project)
        return (found.name, found.tint) if found is not None else (question.project_name, 0)

    def _show(self, call: Call) -> Answer:
        one = self._get(call)
        if one.state in WAITING:
            # So that nobody is called to a question they have before them. A
            # note that cannot be written costs one alert too many.
            with suppress(InvariantError):
                self.steps.seen(one.id)
        return Data(self.shown(one, call))

    def shown(self, one: Filed, call: Call) -> contract.Question:
        """``one`` as the device that asks reads it now."""
        now, reads = call.clock(), self.reads()
        name, tint = self._called(one, reads)
        why_not = self.hearings.listener.why_not()
        return contract.Question(
            id=one.id, project=one.project, name=name, tint=tint, asked=one.filed,
            question=one.question,
            asks=stands_still(reads.project(one.project), name) if one.state in WAITING
            else "No calls for you here any more.",
            about=one.about, why_now=one.why_now, choices=_choices(one), open=_open(one),
            many=one.many,
            attached=tuple(contract.Attached(
                a.file, a.kind, a.caption, a.width, a.height,  # type: ignore[arg-type]
                a.page, a.section)
                for a in one.attached),
            talk=tuple(
                contract.Said(said.by, said.words, said.at)  # type: ignore[arg-type]
                for said in one.talk),
            place=one.place or None, following=_following(one, self.steps.shelf.shelf().questions)
            if one.batch else None,
            lacks=_lacks(one), state=one.state,  # type: ignore[arg-type]
            later=tuple(contract.Reminder(when, words)  # type: ignore[arg-type]
                        for when, (_at, words) in reminders(now, self.zone).items()),
            put_off=put_off_says(one.until, now, self.zone) if one.state == PUT_OFF else None,
            answer=_answer(one, now, self.steps.dialog_stays(one)),
            taken_back=one.reason if one.state == TAKEN_BACK else None,
            speaking=contract.Speaking(why_not is None, why_not, one.language),
            technical=(Detail("Question", one.id), Detail("Task", one.session),
                       Detail("Project", one.project)),
            turn=turn_of(call.device.id, one, self.secret))

    def _file(self, call: Call) -> Answer:
        found = self.file(self._get(call).id, call.parts["file"])
        if found is None:
            return Refused(HTTPStatus.NOT_FOUND, "This is not here any more.")
        return Sent(found[1], _MEDIA[found[0]])

    # -- what the user sends

    def _in_turn(self, call: Call, step: Callable[[Filed], Filed | Refused]) -> Answer:
        """``step`` if the sending's turn is the question's next one."""
        with self._turns:
            question = self._get(call)
            sent = call.request.turn.encode("utf-8")
            if not hmac.compare_digest(
                    sent, turn_of(call.device.id, question, self.secret).encode("utf-8")):
                return self._out_of_turn(question)
            done = step(question)
        return done if isinstance(done, Refused) else Data(self.shown(done, call))

    @staticmethod
    def _out_of_turn(question: Filed) -> Refused:
        if question.state in (ANSWERED, READ):
            return _second(question)
        if question.state == TAKEN_BACK:
            return Refused(HTTPStatus.CONFLICT,
                           "The question was taken back. Your words were not sent.")
        return Refused(HTTPStatus.CONFLICT, MOVED)

    def _answer(self, call: Call) -> Answer:
        sent = call.request

        def step(question: Filed) -> Filed | Refused:
            channel = ORACLE
            if sent.spoken is not None:
                why = self._as_spoken(question, call)
                if why is not None:
                    return Refused(HTTPStatus.CONFLICT, why)
                channel = VOICE
            done = self.steps.answer(
                question.id, choices=sent.choices, words=sent.words, files=sent.files,
                channel=channel, evidence=call.device.id, after=len(question.answers))
            if not done.counted:
                return _second(done.question)
            if sent.spoken is not None:
                self.hearings.drop(sent.spoken)
            return done.question

        return self._in_turn(call, step)

    def _as_spoken(self, question: Filed, call: Call) -> str | None:
        """Why the answer is not what was heard, or ``None`` where it is."""
        sent = call.request
        hearing = self.hearings.find(sent.spoken, _owner(call), call.clock())
        if hearing is None or hearing.use != ANSWER or hearing.written is None:
            return HEARD_GONE
        was = heard(question, hearing)
        if (was.choices, was.words) != (tuple(sent.choices), sent.words):
            return ("This is not what was heard. Nothing was sent. Say it again, or send it as "
                    "typed.")
        return None

    def _ask_back(self, call: Call) -> Answer:
        return self._in_turn(call, lambda question: self.steps.ask_back(
            question.id, call.request.words, channel=ORACLE, evidence=call.device.id))

    def _later(self, call: Call) -> Answer:
        when = call.request.when

        def step(question: Filed) -> Filed | Refused:
            until = None
            if when != "now":
                found = reminders(call.clock(), self.zone).get(when)
                if found is None:
                    return Refused(HTTPStatus.CONFLICT,
                                   "It is evening already. Pick another time.")
                until = found[0]
            return self.steps.put_off(question.id, until, channel=ORACLE,
                                      evidence=call.device.id)

        return self._in_turn(call, step)

    def _attach(self, call: Call) -> Answer:
        question = self._get(call)
        with self._turns:
            if question.id in self._sending:
                return Refused(HTTPStatus.CONFLICT,
                               "One is still being sent. Try again in a moment.")
            self._sending.add(question.id)
        try:
            kept = self.steps.attach(question.id, call.body, channel=ORACLE,
                                     evidence=call.device.id, over=call.query.get("over") or None)
        finally:
            with self._turns:
                self._sending.discard(question.id)
        return Data(contract.Kept(kept.file, kept.type, kept.width or 0, kept.height or 0))

    # -- speaking

    def _listen(self, call: Call) -> Answer:
        use = call.query.get("of") or ANSWER
        if use not in (ANSWER, YES):
            return Refused(HTTPStatus.BAD_REQUEST, "What was sent could not be read.")
        question = self._get(call)
        languages = tuple(dict.fromkeys((question.language.split("-")[0], *LANGUAGES)))
        return Data(heard(question, self.hearings.begin(
            call.body, languages, owner=_owner(call), use=use, now=call.clock())))

    def _heard(self, call: Call) -> Answer:
        question = self._get(call)
        found = self.hearings.find(call.parts["heard"], _owner(call), call.clock())
        if found is None:
            return Refused(HTTPStatus.NOT_FOUND, HEARD_GONE)
        return Data(heard(question, found))

    # -- the first screen and a stop

    def cards(self, reads: Reads) -> Sequence[Card]:
        """One card a task, for the first of its questions that is open, else
        the first put off; and one where a question cannot be read, since then
        it is not known that nothing waits."""
        try:
            shelf = self.steps.shelf.shelf()
        except StateError:
            return (_unread("The questions of your agents cannot be read."),)
        cards = [self._card(one, reads) for one in _first_of_each(shelf.questions)]
        if shelf.unreadable:
            cards.append(_unread("A question of an agent cannot be read."))
        return cards

    def _card(self, one: Filed, reads: Reads) -> Card:
        name, tint = self._called(one, reads)
        later = one.state == PUT_OFF
        still = (put_off_says(one.until, reads.at, self.zone) if later
                 else stands_still(reads.project(one.project), name))
        return Card(f"{one.project}|question:{one.id}", "later" if later else "question",
                    one.project, name, tint, f"{name} asks: {one.question}", still, one.filed,
                    _opens(one, "Answer"), None, one.session, ())

    def actions(self, subject: Subject, reads: Reads) -> Sequence[Action]:
        """"Open the question" on the stop of the task that asks one."""
        task = subject.session if isinstance(subject, Task) else subject.id
        return tuple(_opens(one, OPEN_IT) for one in self._of(subject.project, task))

    def asked_by(self, session: Session, reads: Reads) -> Sequence[Step]:
        """The way to what a task asks, on its own screen."""
        return tuple(Step(ANSWER, one.question, _opens(one, OPEN_IT))
                     for one in self._of(session.project, session.id))

    def _of(self, project: str, task: str | None) -> Sequence[Filed]:
        """What a task asks now, each lot by its first; nothing where that cannot be read."""
        if task is None:
            return ()
        try:
            held = self.steps.shelf.shelf().questions
        except StateError:
            return ()
        return [one for one in _first_of_each(held)
                if (one.project, one.session) == (project, task)]


def _refusing(handler: Callable[[Call], Answer], call: Call, unkept: str) -> Answer:
    """``handler``'s answer, or its refusal as one sentence; ``unkept`` is that
    of a disk or a lock that did not do its part."""
    try:
        return handler(call)
    except NoSuchQuestion:
        return Refused(HTTPStatus.NOT_FOUND, GONE)
    except StateError:
        return Refused(HTTPStatus.SERVICE_UNAVAILABLE, unkept)
    except (PictureRefused, SoundRefused) as exc:
        return Refused(_WHY_STATUS[exc.why], str(exc))
    except tuple(kind for kind, _status in _STATUS) as exc:
        return Refused(next(status for kind, status in _STATUS if isinstance(exc, kind)), str(exc))


def _second(question: Filed) -> Refused:
    given = question.answer
    where = _FIRST.get(given.channel, "elsewhere") if given is not None else "elsewhere"
    return Refused(HTTPStatus.CONFLICT,
                   f"It was answered {where} first. Your words were not sent.")


def _owner(call: Call) -> tuple[str, ...]:
    return call.device.id, call.parts["id"]


ANSWER = "Answer its question"
OPEN_IT = "Open the question"


def _opens(one: Filed, words: str) -> Action:
    return Action("question", words, None, Opens("screen", SCREEN, {"id": one.id}), None)


def _first_of_each(questions: Iterable[Filed]) -> list[Filed]:
    """Each task's first question that is open, before those put off."""
    found: dict[tuple[str, str], Filed] = {}
    held = list(questions)
    for state in (OPEN, PUT_OFF):
        for one in held:
            if one.state == state:
                found.setdefault((one.project, one.session), one)
    return list(found.values())


def _unread(says: str) -> Card:
    return Card("oracle|question:unread", "problem", None, None, None, says, None, None, None,
                "Look at it on the Mac.", None, ())
