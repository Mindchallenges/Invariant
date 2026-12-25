"""A filed question's open dialog, from hook to hook (DEC_ADR_045_B236B, B236C).

A question an agent filed stands in Oracle and, where its host has one, in the
host's own dialog too. :class:`DialogDesk` is the Mediator
(``patterns.rst#gof.mediator``) between the two: it hears each hook, and

* notes on the question which call shows it, once the call may open;
* waits beside the open dialog and closes it when Oracle has the answer, or
  when the user asks back there or puts it off;
* keeps what was tapped, as the host reports it, and tells the agent which
  answer counts and the user when theirs came second;
* clears the note when the dialog is gone.

The host's dialog (:class:`HostDialog`), the question's steps and the window's
attention record are handed in, so this module names no host. Whatever fails
here costs neither the call its answer nor the user their dialog, and is handed
on to be recorded; an answer that could not be kept is told to the agent.
"""

from __future__ import annotations

import json
import signal
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from itertools import groupby
from typing import Any, Protocol

from ..core import dialogs as core
from ..core import questions as q
from ..core.dialogs import ASKED_BACK, Asked, Dialogs, Tapped
from ..core.errors import InvariantError
from ..core.questions import DIALOG, Question, asked_back
from ..domains.questions import GONE, OVER_TIME, News, Questions, Stood

#: How long a dialog stands before it is closed by itself: an hour less than its
#: hook may run, so that an agent is never left at one nobody can close.
STANDS_SECONDS = 23 * 3600.0

#: What the agent reads when its dialog is closed without an answer, by why, of the
#: questions that holds for. ``{what}`` names them where the dialog asked others too.
CLOSED = {
    ASKED_BACK: "Your user asks back about {what} in Oracle, so the dialog is closed and the "
                "question stays open. Run invariant ask wait {ids}: it says what was asked and "
                "how to reply.",
    q.ANSWERED: "Your user answered {what} in Oracle: read it with invariant ask wait {ids}.",
    q.TAKEN_BACK: "The question was taken back, so the dialog is closed. Nothing waits for an "
                  "answer: invariant ask show {ids} says why.",
    q.PUT_OFF: "Your user put {what} off in Oracle, so the dialog is closed and the question stays "
               "open. Do everything the answer cannot change, then run invariant ask wait {ids}.",
    OVER_TIME: "The dialog stood open for a day and nobody answered, so it is closed. The question "
               "stays open in Oracle. Do everything the answer cannot change, then run invariant "
               "ask wait {ids}.",
}
#: And of those that are still open beside them.
STILL_OPEN = ("Still open is {what}. Ask it again at once with your tool {tool}, with exactly this, "
              "and change no word:\n{call}")
AFTER_THE_REPLY = ("Still open is {what}. Reply first, since your user waits for that: the reply "
                   "prints the dialog that asks all of them again.")
KEPT = "Kept as the answer, and closed in Oracle:"
ORACLE_FIRST = "This is your user's whole answer, and the one that counts:"
SKIPPED = ("Your user left this without an answer, so it stays open in Oracle. Do everything the "
           "answer cannot change, then run invariant ask wait {id}: {question}")
NOT_KEPT = ("What your user picked in the dialog could not be kept in Oracle: {why} Run invariant ask "
            "show {id}. An answer given there counts. Where there is none, go on with what they "
            "picked, and take the question back with that as the reason: invariant ask withdraw "
            "{id} --reason \"<what they picked in the dialog>\"")


class HostDialog(Protocol):
    """A host's own question dialog (an Adapter's port, ``patterns.rst#gof.adapter``)."""

    @property
    def name(self) -> str: ...

    def asks(self, given: Any) -> tuple[Asked, ...]: ...

    def dialogs(self, questions: Sequence[Question], *, in_short: bool) -> tuple[dict, ...]: ...

    def again(self, given: Mapping[str, Any], parts: Sequence[int]) -> dict: ...

    def tapped(self, payload: Mapping[str, Any]) -> tuple[Tapped | None, ...]: ...

    def answered(self, given: Mapping[str, Any], lines: Sequence[str]) -> dict: ...

    def closed(self, words: str) -> dict: ...

    def told(self, response: Mapping[str, Any], *, agent: str, user: str) -> dict: ...


#: Writes to the window's attention record: hands ``(store, host id, pid source)`` on.
Record = Callable[[Callable[[Any, str, Any], Any]], None]


# -- which dialog an agent is told to open ----------------------------------------------------


def dialogs_for(dialog: HostDialog | None, questions: Sequence[Question], *, shown: bool,
                where: str, reaches: Callable[[], bool], closes: Callable[[], bool]) -> Dialogs:
    """The calls that ask ``questions``: none for a host without a tool, and none where
    ``questions.filed`` would refuse each of them (``core/dialogs.barred``)."""
    if dialog is None or core.barred(where, reaches=reaches, closes=closes) is not None:
        return Dialogs(dialog.name if dialog is not None else "", (), (), False)
    calls = dialog.dialogs(questions, in_short=shown)
    asked = [one for call in calls for one in dialog.asks(call)]
    return Dialogs(dialog.name, calls, tuple(
        one.id for one in questions if any(core.same(part, one) for part in asked)), not shown)


def window_closes(store: Any, host_id: str | None) -> bool:
    """Whether Oracle can close a dialog of this window, by its attention record."""
    from ..oracle.attention import AttentionStore

    try:
        record = AttentionStore(store).read(host_id) if host_id else None
    except (InvariantError, ValueError, OSError):
        return False
    return record is not None and record.closes_dialogs is True


# -- the hooks ----------------------------------------------------------------------------------


class _Ended(BaseException):
    """The host told this process that its dialog is gone."""


@contextmanager
def _told_when_it_goes() -> Iterator[None]:
    """SIGTERM, which a host sends when its user leaves the dialog, ends the wait
    instead of the process, so that what is noted can be cleared."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def ended(_number: int, _frame: Any) -> None:
        raise _Ended

    before = signal.signal(signal.SIGTERM, ended)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, before)


class DialogDesk:
    """One hook call's part in a filed question's dialog.

    ``steps`` makes the use case when it is needed, ``mine`` names the questions
    the session of this call has filed, ``record`` writes to the window's
    attention record, ``words`` says an answer whole to its agent, ``failed`` is told
    the event and what failed at it, and ``runs`` says whether the program whose
    dialog it is still does.
    """

    def __init__(self, dialog: HostDialog, window: str, *, steps: Callable[[], Questions],
                 mine: Callable[[], Sequence[Question]], record: Record,
                 words: Callable[[News], str], failed: Callable[[str, Exception], None],
                 runs: Callable[[], bool] = lambda: True) -> None:
        self.dialog = dialog
        self.window = window
        self._steps = steps
        self._mine = mine
        self._record = record
        self._words = words
        self._failed = failed
        self._runs = runs
        #: What is owed once the hook's answer is out.
        self._after: list[Callable[[], Any]] = []

    def heard(self, event: str, payload: Mapping[str, Any], response: dict) -> dict:
        """``response`` to ``event``, with what an open dialog adds to it. A call it
        hears of is one of the host's question tool."""
        hear = _HEARD.get(event)
        if hear is None:
            return response
        try:
            return hear(self, payload, response)
        except Exception as exc:  # noqa: BLE001 - the dialog is the user's, whatever fails here
            self._failed(event, exc)
            return response if event != "post-tool-use" else self.dialog.told(
                response, agent=NOT_KEPT.format(why=_sentence(exc), id="<id>"), user="")

    def printed(self) -> None:
        """The answer is out: an answer it carried was read."""
        for owed in self._after:
            try:
                owed()
            except Exception as exc:  # noqa: BLE001 - it stays unread, and its agent is told
                self._failed("post-tool-use", exc)
        self._after.clear()

    # -- one method an event

    def _opens(self, payload: Mapping[str, Any], response: dict) -> dict:
        """The call may open: note it on the questions it asks."""
        refused = (response.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"
        call = payload.get("tool_use_id")
        asked = () if refused or not isinstance(call, str) else core.filed(
            self.dialog.asks(payload.get("tool_input")), self._mine())
        if asked:
            self._steps().opened([one.id for one in asked], call=call, window=self.window)
            self._record(lambda store, host, _pid: store.asks_filed(host))
        return response

    def _beside(self, payload: Mapping[str, Any], response: dict) -> dict:
        """The dialog is open, and this process waits beside it."""
        steps, given = self._steps(), payload.get("tool_input") or {}

        def gone() -> bool:
            return not self._runs()

        def failing(exc: Exception) -> None:
            self._failed("permission-request", exc)

        try:
            with _told_when_it_goes():
                asked = steps.patiently(lambda: self._asked(steps, given), gone=gone,
                                        failing=failing)
                if not asked:
                    return response
                call = (asked[0].dialog or {})["call"]
                stood = steps.stand([one.id for one in asked], call=call, seconds=STANDS_SECONDS,
                                    gone=gone, failing=failing)
        except _Ended:
            # No other hook says that the user left it: its turn is over.
            self._record(lambda store, host, pid: store.turn_stopped(host, pid_source=pid))
            steps.shut(self.window)
            return response
        return self._close(steps, stood, given, call)

    def _asked(self, steps: Questions, given: Mapping[str, Any]) -> tuple[Question, ...]:
        """The questions the open dialog asks, by the note of the call that shows them:
        this event does not name its call."""
        asks = self.dialog.asks(given)
        for _call, each in groupby(steps.shown_by(self.window), lambda one: one.dialog["call"]):
            noted = tuple(each)
            if len(noted) == len(asks) and all(map(core.same, asks, noted)):
                return noted
        return ()

    def _close(self, steps: Questions, stood: Stood, given: Mapping[str, Any],
               call: str) -> dict:
        if stood.why == GONE:
            return {}
        if stood.why == q.ANSWERED:
            # Its result comes back like a tapped one, and there it is told and read.
            return self.dialog.answered(given, [
                core.said(one, one.answer) for one in stood.questions if one.answer is not None])
        steps.shut(self.window, call)
        self._record(lambda store, host, pid: store.answered(host, pid_source=pid))
        return self.dialog.closed(self._why(stood, given))

    def _why(self, stood: Stood, given: Mapping[str, Any]) -> str:
        """What the agent reads of a dialog that is closed without an answer: each of
        its questions by what became of it, and how to ask the rest again."""
        became: dict[str, list[int]] = {}
        for part, one in enumerate(stood.questions):
            became.setdefault(OVER_TIME if stood.why == OVER_TIME and one.state in q.WAITING
                              else ASKED_BACK if asked_back(one) and one.state in q.WAITING
                              else one.state, []).append(part)

        def says(words: str, parts: Sequence[int], **more: str) -> str:
            held = [stood.questions[part] for part in parts]
            return words.format(
                ids=" ".join(one.id for one in held), what="this" if len(stood.questions) == 1
                else " and ".join(f"“{one.question}”" for one in held), **more)

        left = became.pop(q.OPEN, [])
        lines = [says(CLOSED[why], became[why]) for why in CLOSED if why in became]
        if left and ASKED_BACK in became:
            lines.append(says(AFTER_THE_REPLY, left))
        elif left:
            lines.insert(0, says(STILL_OPEN, left, tool=self.dialog.name, call=json.dumps(
                self.dialog.again(given, left), ensure_ascii=False)))
        return "\n".join(lines)

    def _came_back(self, payload: Mapping[str, Any], response: dict) -> dict:
        """The dialog is closed: keep what was tapped, or say what came first."""
        call, given = payload.get("tool_use_id"), payload.get("tool_input")
        steps = self._steps()
        shown = steps.shown_by(self.window, call) if isinstance(call, str) else ()
        if not shown:
            # Filed, and its dialog is not on record: nothing vouches for what was tapped.
            lost = core.filed(self.dialog.asks(given), self._mine())
            return response if not lost else self.dialog.told(response, agent="\n".join(
                NOT_KEPT.format(why="its dialog was not on record.", id=one.id)
                for one in lost), user="")
        tapped = self.dialog.tapped(payload)
        told = [self._kept(steps, one, call, tapped[(one.dialog or {})["part"]]) for one in shown]
        steps.shut(self.window, call)
        return self.dialog.told(response, agent="\n".join(agent for agent, _user in told),
                                user="\n".join(user for _agent, user in told if user))

    def _kept(self, steps: Questions, one: Question, call: str,
              tapped: Tapped | None) -> tuple[str, str]:
        """What the agent and the user are told of one question that came back."""
        if tapped is None and one.answer is None:
            return SKIPPED.format(id=one.id, question=one.question), ""
        tapped = tapped or Tapped()
        try:
            done = steps.answer(one.id, channel=DIALOG, evidence=call, choices=tapped.choices,
                                words=tapped.words, after=0)
            news = steps.wait([one.id], seconds=0)
        except InvariantError as exc:
            return NOT_KEPT.format(why=_sentence(exc), id=one.id), ""
        self._after.append(lambda: steps.read(news))
        lead = KEPT if done.counted else ORACLE_FIRST
        agent = "\n".join([lead, *(self._words(each) for each in news)])
        return agent, "" if done.counted else self._second(done.question, tapped)

    @staticmethod
    def _second(one: Question, tapped: Tapped) -> str:
        """What the user reads whose tap came second; nothing where they left the question
        out, or the dialog was closed with an answer of it, since then it shows that one."""
        shown = {core.said(one, given) for given in one.answers}
        if one.answer is None or not tapped.text or tapped.text in shown:
            return ""
        where = q.ANSWERED_WHERE.get(one.answer.channel, "Answered")
        return (f"{where} first: {core.said(one, one.answer)}. What was picked here changed "
                "nothing.")

    def _over(self, _payload: Mapping[str, Any], response: dict) -> dict:
        """Its user spoke, or its turn or the window ended: no dialog is open."""
        self._steps().shut(self.window)
        return response


def _sentence(exc: Exception) -> str:
    said = str(exc) or type(exc).__name__
    return said if said.endswith((".", "!", "?")) else f"{said}."


#: What is done at each hook event. An event that is not here is none of a dialog's.
_HEARD: Mapping[str, Callable[[DialogDesk, Mapping[str, Any], dict], dict]] = {
    "pre-tool-use": DialogDesk._opens, "permission-request": DialogDesk._beside,
    "post-tool-use": DialogDesk._came_back, "user-prompt-submit": DialogDesk._over,
    "stop": DialogDesk._over, "session-end": DialogDesk._over,
}
