"""What each tick owes the questions agents asked (ADR-045 I8).

A step of the watcher beside the chain's. ``domains/questions`` says what is
owed (:meth:`~invariant.domains.questions.Questions.due`) and keeps that it was
done; this module does it: a notice for the user, a line for the agent, and
what is over is deleted.

**One line, and only where it is safe.** An agent that waits for its answer
needs none. One whose turn has ended is told to look, in its own window, once
an answer: only while that window is known to be open, its turn is over and it
shows no prompt, so nothing is typed over what somebody is asked there. What
is typed goes the way of every line of the oracle's own, noted first, so it
never counts as an answer (``oracle/typed``). A window that is gone gets
nothing; its session names what is unread when it is opened again.

**A notice names the project and never the question** (D22), and opens it.

**Told once a device has it** (DEC_ADR_045_B237). A Mac nobody sits at shows its
banner to nobody. So where a device is paired, the banner comes once and the
question stays owed until one received it; with no alerts on anywhere that
costs a look a tick, and a push that failed rests :data:`AGAIN_SECONDS`. With no
device paired the banner is all there is, and counts.

**Aloud once, and only at a standstill** (rulings 22 and 23). Where the user can
speak their answer, a question nobody answered is offered with one alert more,
which opens it ready to be heard. When is the use case's to say; this module
tells it since when an agent's turn is over. It is noted before it is sent,
so that one that cannot be sent is lost and never repeated: the notice went
out before it.

**A task that is over asks nothing any more.** A question whose session is not
among its project's live ones is closed, with a reason the user is shown. Only
a project that was read decides that, and only for a question that was there
before the read.

One duty that fails is logged and owed again; it keeps none of the others from
being done.
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from ..core.errors import InvariantError
from .appaddress import screen
from .notify import MAC, PUSH, NobodyToNotify, Notification, Notifier, NotifyError
from .scan import ROW_ERROR, ROW_SESSION
from .signals import TURN_BACKGROUND, TURN_BUSY, TURN_IDLE, WAITING, WAITING_FILED

if TYPE_CHECKING:
    from ..domains.questions import Duty, Questions

#: The line for each thing an agent is told; it runs the command and reads there.
LINES = {
    "point": "Your question is answered. Run invariant ask wait {id}.",
    "asked": "Your user asks back about your question. Run invariant ask wait {id}.",
}
#: A notice's two lines, for a new question and for one the user put off.
NOTICES = {
    "notice": "{project} asks you something.",
    "remind": "{project} still asks you something. You wanted to be reminded.",
}
#: What the offer to ask aloud adds, by how much stands still.
ALL_STILL = "Everything there stands still. Tap to hear it."
ONE_STILL = "Its task stands still. Tap to hear it."
TO_HEAR = "Tap to hear it."
ON_THE_PAGE = "Read it and answer in Oracle."
ON_THE_MAC = "Answer it in its conversation on the Mac."
#: What the user reads of a question whose task is over.
OVER = "Its task is over, so nothing waits for the answer any more."

#: The sound of a notice, the watcher's own.
SOUND = "Glass"
#: How long a line that could not be typed, or a push that failed, is let be, in seconds.
AGAIN_SECONDS = 60.0


def address(question: str) -> str:
    """Where the app shows a question."""
    return screen("question", id=question)


def spoken_address(question: str) -> str:
    """Where the app shows a question ready to be heard and answered by speaking."""
    return screen("question", id=question, speak="1")


def _stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


class QuestionStep:
    """Does what is owed to the questions, once a tick.

    ``type`` types a line into a terminal under its lock and answers a word and
    why; ``shown`` says whether a paired device can open a question in the app,
    ``speaks`` whether an answer can be spoken on this Mac, ``paired`` whether a
    device is paired at all, and ``reaches`` whether an alert reaches one.
    """

    def __init__(self, steps: Questions, notifier: Notifier | None,
                 type: Callable[[str, str], tuple[str, str]], shown: Callable[[], bool],
                 log: Callable[[str], None] = _stderr,
                 monotonic: Callable[[], float] = time.monotonic,
                 speaks: Callable[[], bool] = lambda: False,
                 paired: Callable[[], bool] = lambda: False,
                 reaches: Callable[[], bool] = lambda: True) -> None:
        self.steps = steps
        self.notifier = notifier
        self.type = type
        self.shown = shown
        self.log = log
        self.monotonic = monotonic
        self.speaks = speaks
        self.paired = paired
        self.reaches = reaches
        #: What could not be typed or pushed, and when each may be tried again.
        self._later: dict[tuple[str, str], float] = {}

    def step(self, document: Mapping[str, Any], now: float) -> list[dict[str, str]]:
        """Everything that is owed after this tick's read, ``{project, action,
        detail}`` for each thing that was done."""
        done: list[dict[str, str]] = []
        try:
            self._close_over(document, now, done)
            for duty in self.steps.due(
                    lambda one: turn_ended(document, one.project, one.session)):
                self._try(duty, document, done)
            self.steps.sweep()
        except (InvariantError, OSError) as exc:
            self.log(f"oracle watch: the questions cannot be looked at: {exc}")
        return done

    def _try(self, duty: Duty, document: Mapping[str, Any], done: list[dict[str, str]]) -> None:
        question = duty.question
        try:
            said = _DO[duty.kind](self, duty, document)
        except Exception as exc:  # noqa: BLE001 - owed again at the next tick
            self.log(f"oracle watch: question {question.id} is still owed its {duty.kind}: {exc}")
            return
        if said:
            done.append({"project": question.project_name, "action": "question",
                         "detail": f"{question.id}: {said}"})

    # -- what each duty is -------------------------------------------------------------

    def _tell_user(self, duty: Duty, document: Mapping[str, Any]) -> str:
        """Its notice goes out, then it is settled: one that failed is owed, and
        one this Mac alone showed is owed to a device."""
        reminds, at = duty.kind == "remind", self.monotonic()
        if self.notifier is None and not reminds:
            return ""                                   # --no-notify: owed, as an alert is
        if duty.on_the_mac and at < self._later.get((duty.question.id, PUSH), at):
            return ""
        received = self.notifier is None or self._received(self.notifier, duty)
        if duty.on_the_mac and not received:
            return ""                                   # as it stood: nothing is written
        self.steps.settle(duty, received=received)
        said = "its reminder" if reminds else "its notice"
        return said if received else f"{said}, on this Mac alone"

    def _received(self, notifier: Notifier, duty: Duty) -> bool:
        """Sends its notice, and whether that counts as told: a device received it,
        or no device is paired and this Mac is all there is."""
        question, shown = duty.question, self.shown()
        reminds = duty.kind == "remind" or "remind" in question.told
        notice = Notification(
            title=NOTICES["remind" if reminds else "notice"].format(project=question.project_name),
            message=ON_THE_PAGE if shown else ON_THE_MAC, sound=SOUND,
            opens=address(question.id) if shown else "/")
        if not self.paired():
            if not duty.on_the_mac:
                with suppress(NobodyToNotify):          # there is nobody to owe it to
                    notifier.notify(notice)
            return True
        failed: NotifyError | None = None
        if not duty.on_the_mac:
            try:
                notifier.notify(replace(notice, only=MAC))
            except NotifyError as exc:
                failed = exc
        try:
            notifier.notify(replace(notice, only=PUSH))
        except NotifyError as exc:
            if failed is not None:
                raise failed from exc                   # nobody saw it: owed whole
            if not isinstance(exc, NobodyToNotify):
                self._later[(question.id, PUSH)] = self.monotonic() + AGAIN_SECONDS
            return False
        self._later.pop((question.id, PUSH), None)
        return True

    def _offer_aloud(self, duty: Duty, document: Mapping[str, Any]) -> str:
        question = duty.question
        if (self.notifier is None or not self.shown() or not self.speaks()
                or not self.reaches()):
            return ""
        if not self.steps.settle(duty):
            return ""                                   # it was answered in this moment
        alone = not others_work(document, question.project, question.session)
        try:
            self.notifier.notify(Notification(
                title=NOTICES["notice"].format(project=question.project_name),
                message=TO_HEAR if not duty.still else ALL_STILL if alone else ONE_STILL,
                sound=SOUND, opens=spoken_address(question.id)))
        except NotifyError as exc:
            self.log(f"oracle watch: question {question.id} was not offered aloud: {exc}")
            return ""
        return "its offer to be answered aloud"

    def _tell_agent(self, duty: Duty, document: Mapping[str, Any]) -> str:
        question, at = duty.question, self.monotonic()
        tty = open_for_a_line(document, question.project, question.session)
        owed = (question.id, duty.kind)
        if tty is None or at < self._later.get(owed, at):
            return ""
        code, why = self.type(tty, LINES[duty.kind].format(id=question.id))
        if code != "typed":
            self._later[owed] = at + AGAIN_SECONDS
            raise InvariantError(f"its window could not be told ({code}: {why})")
        self._later.pop(owed, None)
        self.steps.settle(duty)
        return "its agent was told to look"

    def _delete(self, duty: Duty, document: Mapping[str, Any]) -> str:
        self.steps.settle(duty)
        return "deleted, its days are over"

    def _close_over(self, document: Mapping[str, Any], now: float,
                    done: list[dict[str, str]]) -> None:
        live = live_sessions(document)
        over = {(one.project, one.session): one.project_name
                for one in self.steps.shelf.shelf().questions
                if one.closed is None and one.filed < now and one.project in live
                and one.session not in live[one.project]}
        for (project, session), name in over.items():
            ended = self.steps.close_for(project, session, OVER)
            done.extend({"project": name, "action": "question", "detail": f"{one}: its task is over"}
                        for one in ended)


#: What is done for each kind of duty. A new kind is an entry.
_DO: Mapping[str, Callable[[QuestionStep, Any, Mapping[str, Any]], str]] = {
    "notice": QuestionStep._tell_user, "remind": QuestionStep._tell_user,
    "point": QuestionStep._tell_agent, "asked": QuestionStep._tell_agent,
    "offer": QuestionStep._offer_aloud, "delete": QuestionStep._delete,
}


def live_sessions(document: Mapping[str, Any]) -> dict[str, set[str]]:
    """The sessions of each project that was read whole: one that was not, or
    that has a row nobody could read, says of none that it is over."""
    found = {}
    for project in document.get("projects") or ():
        rows = project.get("rows") or ()
        if project.get("unread") is None and not any(r.get("kind") == ROW_ERROR for r in rows):
            found[project["project"]["key"]] = {
                r["session_id"] for r in rows if r.get("kind") == ROW_SESSION}
    return found


def open_for_a_line(document: Mapping[str, Any], project: str, session: str) -> str | None:
    """The terminal of the session's window where a line may be typed now: open,
    its turn over, and nothing asked there; else ``None``."""
    for found in document.get("projects") or ():
        for row in found.get("rows") or ():
            if (row.get("project"), row.get("session_id")) != (project, session):
                continue
            host = _host_of(row)
            asks = any(s.get("kind") == WAITING and s.get("cause") != WAITING_FILED
                       for s in row.get("signals") or ())
            if (host.get("alive") is True and not asks
                    and row.get("turn_state") in (TURN_IDLE, TURN_BACKGROUND)):
                return host.get("tty") or None
    return None


def _host_of(row: Mapping[str, Any]) -> Mapping[str, Any]:
    return next((h for h in row.get("hosts") or () if h.get("current")), {})


def turn_ended(document: Mapping[str, Any], project: str, session: str) -> float | None:
    """Since when the session's turn is over in a window that is open, else
    ``None``. One whose background work goes on is still at work, and one whose
    window is gone could not go on with an answer."""
    for row in _sessions(document, project):
        if row.get("session_id") == session:
            over = row.get("turn_state") == TURN_IDLE and _host_of(row).get("alive") is True
            return row.get("last_activity") if over else None
    return None


def others_work(document: Mapping[str, Any], project: str, session: str) -> bool:
    """Whether another session of the project is at work."""
    return any(row.get("session_id") != session and _host_of(row).get("alive") is True
               and row.get("turn_state") in (TURN_BUSY, TURN_BACKGROUND)
               for row in _sessions(document, project))


def _sessions(document: Mapping[str, Any], project: str) -> list[Mapping[str, Any]]:
    return [row for found in document.get("projects") or () for row in found.get("rows") or ()
            if row.get("kind") == ROW_SESSION and row.get("project") == project]
