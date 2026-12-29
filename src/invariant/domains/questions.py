"""The steps a question goes through, and who may take each (ADR-045 D18 to
D22, I8).

:class:`Questions` has one method a step, for every place a question is asked,
shown or answered at: the command an agent runs, the page, and what the
watcher owes each tick. Each step is taken under the question's own lock, by
the rules of ``core/questions``; what an agent wrote is whole by those of
``core/questiondraft``.

**Only a person answers.** Whatever the user says (an answer, a question
back, "later", a photo) is taken from a channel only on evidence its
:class:`Witness` accepts: a paired device, or words the prompt hook heard in
the window after the question was asked. A channel nobody vouches for takes
nothing, so an agent has no way to answer by calling this with one. Nothing
answers by default and nothing expires: :meth:`Questions.due` names what is
over only after a person or its agent ended it.

**The first answer counts.** A second one changes nothing and is told what was
answered and where (:class:`Taken`).

**One line in the audit a step,** written before the step is and never with a
word, a caption or a picture in it: a step whose line cannot be written is not
taken, and one that then cannot be kept has a line that says so
(DEC_ADR_008_D13).

The shelf, the scan, the clock, the sleep, the settings, the audit, the
witnesses and the channels are handed in
(``patterns.rst#enterprise.dependency-injection``), so this module names no
file, no host and no page.
"""

from __future__ import annotations

import functools
import os
import secrets
import time
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Protocol

from ..core import dialogs, pictures
from ..core import questiondraft as drafts
from ..core import questions as core
from ..core.dialogs import ASKED_BACK
from ..core.errors import InvariantError, StateError, UsageError
from ..core.questiondraft import Draft, Lack
from ..core.questions import (
    AGENT,
    ANSWERED,
    OPEN,
    PUT_OFF,
    TAKEN_BACK,
    WAITING,
    WINDOW,
    YOU,
    Answer,
    Asker,
    NotNow,
    NotTaken,
    Question,
    QuestionSettings,
    Talk,
    Upload,
)

#: How often a wait looks, in seconds.
LOOK_SECONDS = 1.0

_DAY = 86_400.0

#: How long a phone that had a question open counts as having it open still.
ON_SCREEN_SECONDS = 60.0
#: An agent waits in turns, so between two of them it is not at work: this long
#: at most, or it did something else.
BETWEEN_WAITS = 180.0

#: Finds what no kept text may hold, each in words ("a key or a token").
Scan = Callable[[str], Sequence[str]]
#: Writes one line of the audit, or raises.
Audit = Callable[[Mapping[str, Any]], None]
Files = Mapping[str, tuple[str, bytes]]


# -- the refusals ----------------------------------------------------------------------

#: What ``told`` keeps of a notice this Mac alone showed: a device is still owed it.
ON_THE_MAC = "mac"


class Incomplete(InvariantError):
    """What an agent wrote is not whole. ``lacks`` holds each part that is
    missing or wrong with the number of its question, and the message all of
    them with what would do."""

    def __init__(self, head: str, lacks: Sequence[tuple[int, Lack]], *, several: bool) -> None:
        self.lacks = tuple(lacks)
        super().__init__("\n".join([head, *(
            f"  {f'Question {number}, ' if several else ''}{lack.part} {lack.says}. "
            f"{lack.would_do}".rstrip() for number, lack in self.lacks)]))


class NobodyAnswered(InvariantError):
    """Nothing shows that a person said this, so it is not taken."""


class NotYours(InvariantError):
    """An agent's step on a question another session asked."""


# -- the ports ---------------------------------------------------------------------------


class Shelf(Protocol):
    """Every question there is, and the ids of those that cannot be read."""

    @property
    def questions(self) -> tuple[Question, ...]: ...

    @property
    def unreadable(self) -> tuple[str, ...]: ...


class QuestionShelf(Protocol):
    """Where questions are kept (a Repository port,
    ``patterns.rst#enterprise.repository``)."""

    def get(self, question_id: str) -> Question: ...

    def shelf(self) -> Shelf: ...

    def create(self, question: Question, files: Files) -> None: ...

    def change(self, question_id: str, step: Callable[[Question], Question | None],
               *, files: Files | None = None) -> Question | None: ...

    def remove(self, question_id: str) -> None: ...

    def sweep(self) -> None: ...

    def look(self, question_id: str, now: float) -> None: ...

    def looked(self, question_id: str) -> float | None: ...


class Sources(Protocol):
    """Reads what a question attaches (an Adapter's port,
    ``patterns.rst#gof.adapter``). ``OSError`` and ``ValueError`` say, in words,
    that it cannot; of a file at most ``most`` bytes are read."""

    def file(self, name: str, most: int) -> bytes: ...

    def page(self, name: str, section: str | None) -> bytes: ...


@dataclass(frozen=True)
class Vouched:
    """A person said it: from which device, and when where that is known."""

    device: str = ""
    at: float | None = None


class Witness(Protocol):
    """Whether a person said ``words`` to ``question`` in one channel: each
    channel has its own way to know (``patterns.rst#gof.strategy``)."""

    def vouch(self, question: Question, words: str, evidence: Any) -> Vouched | None: ...


class WindowWords(Protocol):
    """What was typed in the window a question was asked from, or in the one
    its session was opened in again. A host knows it, each its own way
    (``patterns.rst#gof.strategy``)."""

    def heard(self, question: Question, words: str) -> float | None:
        """When a person last typed exactly ``words`` there; ``None`` where
        nobody did, or invariant typed them itself."""


class AnswerChannel(Protocol):
    """A place a question is shown and answered at (D20,
    ``patterns.rst#gof.strategy``). One with nothing to do does nothing."""

    @property
    def name(self) -> str: ...

    def offer(self, question: Question) -> None: ...

    def close(self, question: Question, why: str) -> None:
        """It was ``answered`` elsewhere, ``taken_back`` or ``put_off``."""


class TypedInWindow:
    """The window's witness: the words are the evidence, so an agent hands in
    what was typed and nothing it says of it counts."""

    def __init__(self, words: WindowWords) -> None:
        self.words = words

    def vouch(self, question: Question, words: str, evidence: Any) -> Vouched | None:
        if not words.strip():
            return None
        at = self.words.heard(question, words)
        return Vouched(at=at) if at is not None and at > question.filed else None


class PairedDevice:
    """The page's witness: ``evidence`` names the device whose request passed
    the page's own checks, and it is asked again whether that one is paired."""

    def __init__(self, paired: Callable[[str], bool]) -> None:
        self.paired = paired

    def vouch(self, question: Question, words: str, evidence: Any) -> Vouched | None:
        if not isinstance(evidence, str) or not evidence or not self.paired(evidence):
            return None
        return Vouched(device=evidence)


class TappedInDialog:
    """The witness of a host's own dialog: ``evidence`` is the call of the host's tool
    whose result holds the answer, and only the one that was let through to ask this
    very question counts (DEC_ADR_045_B236B). The host reports the result, so an agent
    has no word in it."""

    def vouch(self, question: Question, words: str, evidence: Any) -> Vouched | None:
        call = (question.dialog or {}).get("call")
        return Vouched() if isinstance(evidence, str) and evidence and evidence == call else None


# -- what a step answers --------------------------------------------------------------------


@dataclass(frozen=True)
class Filed:
    questions: tuple[Question, ...]
    #: Each place that could not be told, in words. The question stands.
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Taken:
    """What became of an answer. ``counted`` false: another came first, and
    ``question`` holds that one."""

    question: Question
    counted: bool
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class News:
    """What a wait ended with for one question: its answer, what the user
    asked back, or neither where it was taken back."""

    question: Question
    answered: bool
    asked: tuple[Talk, ...] = ()


@dataclass(frozen=True)
class Duty:
    """One thing owed outside the page (:meth:`Questions.due`)."""

    #: ``notice``: a new question. ``remind``: one put off is due again.
    #: ``point`` and ``asked``: its window is to be told that it is answered,
    #: or asked back. ``offer``: it may be asked aloud. ``delete``: it is over
    #: and its days are, too.
    kind: str
    question: Question
    #: Of an offer: whether its agent has nothing left to do without the answer.
    still: bool = False
    #: Of a notice: whether this Mac has shown it, so that only a device is owed it.
    on_the_mac: bool = False


#: Why waiting beside a dialog ended (:class:`Stood`), besides the state a question went to.
GONE = "gone"
OVER_TIME = "over"
#: How long a look beside a dialog may fail before it is said, in seconds.
FAILING_SECONDS = 60.0


@dataclass(frozen=True)
class Stood:
    """How waiting beside a host's open dialog ended (:meth:`Questions.stand`)."""

    #: ``answered``: all of them are. ``asked``, ``put_off``, ``taken_back``: one was,
    #: so the dialog is to be closed without an answer, as it is when its time is
    #: ``over``. ``gone``: nothing is open any more.
    why: str
    questions: tuple[Question, ...]


def _hour(at: float) -> int:
    """The hour of a time on this Mac's own clock."""
    return datetime.fromtimestamp(at, timezone.utc).astimezone().hour


class Questions:
    """The use case of a question, one method a step (I8)."""

    def __init__(
        self,
        shelf: QuestionShelf,
        *,
        scan: Scan,
        settings: Callable[[str], QuestionSettings],
        audit: Audit,
        witnesses: Mapping[str, Witness],
        channels: Sequence[AnswerChannel] = (),
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
        alive: Callable[[int], bool] = lambda _process: True,
        process: int | None = None,
        new_id: Callable[[], str] = lambda: secrets.token_hex(6),
        hour: Callable[[float], int] = _hour,
    ) -> None:
        self.shelf = shelf
        self.scan = scan
        self.settings = settings
        self.audit = audit
        self.witnesses = dict(witnesses)
        self.channels = tuple(channels)
        self.clock = clock
        self.sleep = sleep
        #: Whether a process still runs: a wait that was killed waits no more.
        self.alive = alive
        self.process = os.getpid() if process is None else process
        self.new_id = new_id
        self.hour = hour

    # -- the agent asks ----------------------------------------------------------------

    def file(self, raws: Sequence[Mapping[str, Any]], asker: Asker, sources: Sources) -> Filed:
        """Keep every question of ``raws``, or none.

        :class:`Incomplete` names all that is wrong with all of them at once.
        Where the project has an incomplete question shown with a mark, only
        what cannot be shown, and a secret, still refuse it.
        """
        written = [self._draft(raw, sources) for raw in raws]
        lacks = [drafts.lacking(draft) for draft in written]
        found = [self._secrets(draft) for draft in written]
        marks = self.settings(asker.project).incomplete == "mark"
        if any(found) or any(lack.bars or not marks for each in lacks for lack in each):
            wrong = [(number, lack) for number, pair in enumerate(
                zip(lacks, found, strict=True), start=1) for each in pair for lack in each]
            self.audit({"event": "question-refused", "project": asker.project,
                        "session": asker.session,
                        "parts": sorted({lack.part for _number, lack in wrong})})
            raise Incomplete(
                "This is not complete, so it was not filed and your user has not seen it. "
                "Complete what is named here and file it again:", wrong, several=len(raws) > 1)
        made = self._built(written, lacks, asker)
        self._keep(made, written)
        return Filed(made, tuple(note for one in made for note in self._offer(one)))

    def _draft(self, raw: Mapping[str, Any], sources: Sources) -> Draft:
        return Draft(raw, self._loaded(raw, sources))

    @staticmethod
    def _loaded(raw: Mapping[str, Any], sources: Sources) -> tuple[drafts.Loaded, ...]:
        found = []
        for want in drafts.wanted(raw):
            try:
                if want.file:
                    data = sources.file(want.file, pictures.MAX_BYTES + 1)
                elif want.page:
                    data = sources.page(want.page, want.section)
                else:
                    raise ValueError("it names nothing to read")
            except (OSError, ValueError) as exc:
                found.append(drafts.unread(want, getattr(exc, "strerror", None) or str(exc)))
            else:
                found.append(drafts.loaded(want, data))
        return tuple(found)

    def _secrets(self, draft: Draft) -> tuple[Lack, ...]:
        """What may not be kept in any text (D22), said without repeating it."""
        texts = [(str(part), text) for part, value in draft.raw.items()
                 for text in _texts(value)]
        texts += [("attached", one.data.decode("utf-8", "replace"))
                  for one in draft.loaded if one.type == drafts.TEXT]
        known = {"words", *(part.name for part in drafts.PARTS)}
        return tuple(dict.fromkeys(
            Lack(part if part in known else "other keys", f"holds {what}", "Take it out.", True)
            for part, text in texts for what in self.scan(text)))

    def _built(self, written: Sequence[Draft], lacks: Sequence[tuple[Lack, ...]],
               asker: Asker) -> tuple[Question, ...]:
        several, now = len(written) > 1, self.clock()
        batch = self.new_id() if several else ""
        return tuple(
            drafts.build(draft, id=self.new_id(), asker=asker, filed=now, batch=batch,
                         place=f"{number} of {len(written)}" if several else "", lacks=lack)
            for number, (draft, lack) in enumerate(zip(written, lacks, strict=True), start=1))

    def _keep(self, made: Sequence[Question], written: Sequence[Draft]) -> None:
        kept: list[Question] = []
        try:
            for question, draft in zip(made, written, strict=True):
                line = _line("question-filed", question, lacks=len(question.lacks))
                self.audit(line)
                try:
                    self.shelf.create(question, drafts.files_of(draft))
                except StateError:
                    self._not_kept(line)
                    raise
                kept.append(question)
        except Exception:
            for question in kept:
                with suppress(StateError):
                    self.shelf.remove(question.id)
            raise

    def reply(self, question_id: str, more: Mapping[str, Any], sources: Sources, *,
              session: str) -> Question:
        """The agent's answer to what the user asked back, with the choices
        and the attachments it adds. It is never an answer to the question."""
        held = self._loaded(more, sources)

        def step(question: Question) -> Question:
            _own(question, session)
            state = core.moved(question, "reply")
            if not core.asked_back(question):
                raise NotNow("Nothing was asked back that waits for a reply.")
            if question.shown <= max((t.to for t in question.talk if t.by == AGENT), default=0):
                raise NotNow("What was asked back is not read yet: wait for the question first.")
            wrong = [*drafts.lacking_reply(question, more, held),
                     *self._secrets(Draft(more, held))]
            if wrong:
                raise Incomplete("The reply was not sent. Complete what is named here:",
                                 [(1, lack) for lack in wrong], several=False)
            whole = drafts.build(
                drafts.added(question, more, held), id=question.id, filed=question.filed,
                asker=Asker(question.project, question.project_name, question.session))
            said = Talk(AGENT, str(more["words"]).strip(), self.clock(), to=question.shown)
            return replace(question, state=state, choices=whole.choices,
                           attached=whole.attached, talk=(*question.talk, said))

        return self._change(
            question_id, "question-replied", step, files=drafts.files_of(Draft(more, held)),
            says=lambda question: {"words": _print(question.talk[-1].words)})

    def withdraw(self, question_id: str, reason: str, *, session: str) -> Question:
        """The agent no longer needs it, and says why, which the user is shown."""
        wrong = [*drafts.lacking_words("reason", reason, "Say why it is no longer needed."),
                 *(Lack("reason", f"holds {what}", "Take it out.") for what in self.scan(reason))]
        if wrong:
            raise Incomplete("It was not taken back. Complete what is named here:",
                             [(1, lack) for lack in wrong], several=False)

        def step(question: Question) -> Question:
            _own(question, session)
            return replace(question, state=core.moved(question, "withdraw"), closed=self.clock(),
                           reason=reason.strip(), until=None)

        gone = self._change(question_id, "question-taken-back", step)
        self._close(gone, "taken_back")
        return gone

    def close_for(self, project: str, session: str, reason: str) -> tuple[str, ...]:
        """End what a session that is given up still asked; the ids it ended.
        An answer nobody will read stays as it is, and its days begin."""
        ended = []
        for one in self.shelf.shelf().questions:
            if (one.project, one.session) != (project, session) or one.closed is not None:
                continue
            if one.state not in WAITING:
                self._mark(one.id, lambda q: replace(q, closed=self.clock()))
            else:
                self._close(self._change(one.id, "question-taken-back", lambda q: replace(
                    q, state=core.moved(q, "withdraw"), closed=self.clock(), reason=reason,
                    until=None)), "taken_back")
            ended.append(one.id)
        return tuple(ended)

    # -- the user says something -----------------------------------------------------------

    def answer(self, question_id: str, *, channel: str, evidence: Any = None,
               choices: Iterable[int] = (), words: str = "", files: Iterable[str] = (),
               after: int | None = None) -> Taken:
        """Take an answer from ``channel``, if a person gave it.

        ``after`` is how many answers whoever gives it has seen, which tells a
        change from a second first answer. A channel that cannot say gives
        ``None``: then words said later than the last answer, in the same
        place, change it.
        """
        person = self._person(self.shelf.get(question_id), channel, words, evidence)
        found: list[Question] = []

        def step(question: Question) -> Question | None:
            found.append(question)
            seen = _seen(question, channel, person) if after is None else after
            return core.taken(question, Answer(
                channel, self.clock(), tuple(choices), words, tuple(files), person.device),
                after=seen)

        made = self._change(question_id, "question-answered", step, says=_answered)
        if made is None:
            return Taken(found[-1], counted=False)
        return Taken(made, counted=True, notes=self._close(made, "answered", but=channel))

    def ask_back(self, question_id: str, words: str, *, channel: str,
                 evidence: Any = None) -> Question:
        """Keep what the user asks; the question stays as open as it was."""
        person = self._person(self.shelf.get(question_id), channel, words, evidence)
        if not words.strip():
            raise NotTaken("Nothing was asked.")

        def step(question: Question) -> Question:
            return replace(question, state=core.moved(question, "ask_back"),
                           talk=(*question.talk, Talk(YOU, words.strip(), self.clock())))

        return self._change(question_id, "question-asked-back", step, says=lambda question: {
            "channel": channel, "device": person.device,
            "words": _print(question.talk[-1].words)})

    def put_off(self, question_id: str, until: float | None, *, channel: str,
                evidence: Any = None) -> Question:
        """Remind the user at ``until``. ``None``, or a time that is past,
        opens one that was put off."""
        person = self._person(self.shelf.get(question_id), channel, "", evidence)
        if until is None or until <= self.clock():
            return self._mark(question_id, lambda q: replace(
                _opened(q), put_offs=q.put_offs + 1) if q.state == PUT_OFF else None)
        made = self._change(
            question_id, "question-put-off",
            lambda q: replace(q, state=core.moved(q, "put_off"), until=until,
                              put_offs=q.put_offs + 1),
            says=lambda _question: {"channel": channel, "device": person.device})
        self._close(made, "put_off")
        return made

    def attach(self, question_id: str, data: bytes, *, channel: str, evidence: Any = None,
               over: str | None = None) -> Upload:
        """Keep a picture for an answer that is still to come; ``over`` is the
        one of the question's it is drawn on."""
        self._person(self.shelf.get(question_id), channel, "", evidence)
        seen = pictures.look(data, kinds=pictures.FROM_USER)
        sha = core.fingerprint(seen.data)
        sent = Upload(sha, seen.kind, len(seen.data), self.clock(), seen.width, seen.height, over)
        there: list[Upload] = []

        def step(question: Question) -> Question | None:
            core.changeable(question, sent.at)
            there.extend(one for one in question.uploads if one.file == sha)
            if there:
                return None
            if over is not None and over not in {one.file for one in question.attached}:
                raise NotTaken("The picture it is drawn on is not there.")
            if len(question.uploads) >= drafts.MOST_FILES:
                raise NotTaken(f"An answer takes no more than {drafts.MOST_FILES} pictures.")
            if sum(one.size for one in question.uploads) + sent.size > drafts.MOST_BYTES:
                raise NotTaken("The pictures of this answer are too much together.")
            return replace(question, uploads=(*question.uploads, sent))

        self.shelf.change(question_id, step, files={sha: (seen.kind, seen.data)})
        return there[0] if there else sent

    def _person(self, question: Question, channel: str, words: str, evidence: Any) -> Vouched:
        witness = self.witnesses.get(channel)
        vouched = witness.vouch(question, words, evidence) if witness is not None else None
        if vouched is None:
            raise NobodyAnswered(
                "These words were not typed in this conversation after the question was "
                "asked, so they answer nothing. Hand in exactly what your user typed." if channel == WINDOW
                else "Nothing shows that a person said this, so it was not taken.")
        return vouched

    # -- the agent waits and reads -----------------------------------------------------------

    def wait(self, question_ids: Sequence[str], *, seconds: float) -> tuple[News, ...]:
        """What is new of ``question_ids``, as soon as something is: an answer
        that is not read, or what was asked back. All of them once none is
        open any more; nothing when ``seconds`` are over.

        It looks once a second. Nothing is read by it: the caller shows what
        came and then says so with :meth:`read`, so an answer nobody saw is
        never one that was read.
        """
        news = self._news(question_ids)
        if news:
            return news
        with self._waiting(question_ids, seconds) as until:
            while self.clock() < until:
                self.sleep(LOOK_SECONDS)
                news = self._news(question_ids)
                if news:
                    return news
            return ()

    @contextmanager
    def _waiting(self, question_ids: Sequence[str], seconds: float, *,
                 patient: bool = False) -> Iterator[float]:
        """This process waits for the answers, until the time it gives, and each
        question says so; a ``patient`` one waits also where that cannot be kept."""
        begun = self.clock()
        until = begun + seconds
        for one in question_ids:
            with suppress(*((InvariantError, OSError) if patient else ())):
                self._mark(one, lambda q: replace(q, waited=None, waiting={
                    "process": self.process, "since": begun, "first": _waits_since(q, begun),
                    "until": until}))
        try:
            yield until
        finally:
            for one in question_ids:
                with suppress(InvariantError, OSError):
                    self._mark(one, lambda q: self._waited(q, begun))

    def _waited(self, question: Question, begun: float) -> Question | None:
        """``question`` once this process's wait is over; ``None`` where
        another has begun to wait since."""
        mine = question.waiting or {}
        if (mine.get("process"), mine.get("since")) != (self.process, begun):
            return None
        return replace(question, waiting=None,
                       waited={"first": mine["first"], "until": self.clock()})

    def _news(self, question_ids: Sequence[str]) -> tuple[News, ...]:
        held = [self.shelf.get(one) for one in question_ids]
        every = [News(one, one.answer is not None, core.asked_back(one)) for one in held]
        fresh = [one for one in every if one.question.state == ANSWERED
                 or (one.asked and one.question.state in WAITING)]
        if fresh:
            return tuple(fresh)
        return tuple(every) if all(core.settled(one) for one in held) else ()

    def read(self, news: Iterable[News]) -> None:
        """``news`` was shown to the agent. An answer changed in between stays
        unread, and so does what was asked in between."""
        for one in news:
            shown, number = len(one.question.talk), len(one.question.answers)

            def step(question: Question, shown: int = shown, number: int = number) -> Question:
                last = number == len(question.answers) and question.state == ANSWERED
                return replace(
                    question, shown=max(question.shown, shown), read=max(question.read, number),
                    state=core.moved(question, "read") if last else question.state,
                    closed=self.clock() if last else question.closed)

            if one.question.state == ANSWERED:
                self._change(one.question.id, "question-read", step,
                             says=lambda _question, number=number: {"answer": number})
            elif one.asked:
                self._mark(one.question.id, step)

    # -- beside a host's own dialog -----------------------------------------------------------

    def opened(self, question_ids: Iterable[str], *, call: str, window: str) -> None:
        """A dialog of the host asks these now, in this order: ``call`` names it and
        ``window`` where it stands. One that somebody waits beside in another window is
        not taken over. Nobody decided anything, so it leaves no line."""
        asked = tuple(question_ids)
        note = {"call": call, "window": window, "since": self.clock(), "of": len(asked)}
        for part, one in enumerate(asked):
            self._mark(one, lambda q, part=part: None if dialogs.elsewhere(q, window, self.alive)
                       else replace(q, dialog={**note, "part": part}))

    def shown_by(self, window: str, call: str | None = None) -> tuple[Question, ...]:
        """The questions the dialogs of ``window`` ask, or its ``call`` does, each
        dialog's in its order and the last one's first."""
        return tuple(sorted(
            (one for one in self.shelf.shelf().questions
             if one.dialog is not None and one.dialog.get("window") == window
             and call in (None, one.dialog.get("call"))),
            key=lambda one: (-(one.dialog or {}).get("since", 0.0), (one.dialog or {}).get("part", 0))))

    def shut(self, window: str, call: str | None = None) -> None:
        """No dialog of ``window``, or none of its ``call``, is open any more."""
        for one in self.shown_by(window, call):
            self._mark(one.id, lambda q: replace(q, dialog=None))

    def patiently(self, look: Callable[[], Any], *, gone: Callable[[], bool],
                  failing: Callable[[Exception], None]) -> Any:
        """What ``look`` brings, made again each second while it fails, since a dialog
        nobody watches is one Oracle cannot close. ``failing`` is told once, when it
        has failed for a minute. ``None`` once it is ``gone`` meanwhile."""
        begun, said = self.clock(), False
        while True:
            try:
                return look()
            except (StateError, OSError) as exc:
                if not said and self.clock() - begun >= FAILING_SECONDS:
                    said = True
                    failing(exc)
            if gone():
                return None
            self.sleep(LOOK_SECONDS)

    def stand(self, question_ids: Sequence[str], *, call: str, seconds: float,
              gone: Callable[[], bool] = lambda: False,
              failing: Callable[[Exception], None] = lambda _exc: None) -> Stood:
        """Wait beside the dialog ``call`` that asks these, until it is to be closed or
        is gone: :meth:`shut` said so, or ``gone`` does. It counts as a wait like any
        other, so the agent stands still and nothing is typed into its window. A look
        that fails ends nothing (:meth:`patiently`)."""
        held: tuple[Question, ...] = ()
        with self._waiting(question_ids, seconds, patient=True) as until:
            while True:
                try:
                    held = self.patiently(
                        lambda: tuple(self.shelf.get(one) for one in question_ids),
                        gone=lambda: gone() or self.clock() >= until, failing=failing) or held
                except UsageError:
                    return Stood(GONE, held)            # there is no such question any more
                why = (self._stood(held, call) if held else None) or (GONE if gone() else None)
                if why is None and self.clock() >= until:
                    why = OVER_TIME
                if why is not None:
                    return Stood(why, held)
                self.sleep(LOOK_SECONDS)

    @staticmethod
    def _stood(held: Sequence[Question], call: str) -> str | None:
        if any((one.dialog or {}).get("call") != call for one in held):
            return GONE
        if all(one.answer is not None for one in held):
            return ANSWERED
        states = {one.state for one in held}
        return next((state for state in (TAKEN_BACK, PUT_OFF) if state in states),
                    ASKED_BACK if any(core.asked_back(one) for one in held) else None)

    def dialog_stays(self, one: Question) -> bool:
        """Whether a dialog still asks ``one`` with nobody beside it to close it."""
        return one.dialog is not None and not self._waits(one)

    def _waits(self, one: Question) -> bool:
        return one.waiting is not None and self.alive(one.waiting.get("process", 0))

    # -- what is owed each tick ---------------------------------------------------------------

    def due(self, ended: Callable[[Question], float | None] = lambda _question: None,
            ) -> tuple[Duty, ...]:
        """What is owed now, once each until :meth:`settle` says it is done.
        It changes nothing.

        ``ended`` says since when the turn of a question's agent is over,
        ``None`` while it works or where that is not known.
        """
        held = self.shelf.shelf().questions
        # One answer for each project in this step: most questions are over and only wait for their days.
        settings = functools.cache(self.settings)
        noticed, offered = _told_of(held, "notice"), _told_of(held, "offer")
        shown = _told_of(held, ON_THE_MAC)
        owed = []
        for one in held:
            kind, group = self._owed(one, settings(one.project)), one.batch or one.id
            if kind == "notice":
                if group in noticed and ON_THE_MAC not in one.told:
                    kind = None                         # filed together, one interruption
                else:
                    noticed[group] = self.clock()
            if kind is not None:
                owed.append(Duty(kind, one, on_the_mac=kind == "notice" and group in shown))
            elif group in noticed and group not in offered:
                still = self._still_since(one, ended(one))
                if self._may_be_offered(one, settings(one.project), still, noticed[group]):
                    offered[group] = self.clock()
                    owed.append(Duty("offer", one, still is not None))
        return tuple(owed)

    def seen(self, question_id: str) -> None:
        """A phone has the question open, so it is not offered aloud now."""
        self.shelf.look(question_id, self.clock())

    def _still_since(self, one: Question, ended: float | None) -> float | None:
        """Since when the agent has nothing left to do without the answer: it
        waits for it, or its turn is over. A turn that ended after waiting
        goes on where the waiting began."""
        if self._waits(one):
            return one.waiting.get("first", one.waiting.get("since"))
        return None if ended is None else _waits_since(one, ended)

    def _may_be_offered(self, one: Question, settings: QuestionSettings, still: float | None,
                        noticed: float) -> bool:
        """Whether ``one`` is to be asked aloud now (ruling 22): open, whole, the
        user's to answer and on nobody's screen; inside the hours; and
        unanswered for the minutes since the last that happened to it."""
        now = self.clock()
        since = one.filed if settings.voice_when == "waiting" else still
        if (since is None or settings.voice_after is None or one.state != OPEN or one.lacks
                or core.asked_back(one) or not core.inside(settings.voice_hours, self.hour(now))):
            return False
        last = max(since, noticed, one.told.get("remind", 0.0), *(said.at for said in one.talk))
        if now - last < settings.voice_after * 60:
            return False
        looked = self.shelf.looked(one.id)
        return looked is None or not 0 <= now - looked < ON_SCREEN_SECONDS

    def _owed(self, one: Question, settings: QuestionSettings) -> str | None:
        now = self.clock()
        if one.closed is not None:
            return "delete" if now - one.closed > settings.keep_days * _DAY else None
        waits = self._waits(one)
        if one.state == ANSWERED:
            told = one.told.get("point") == len(one.answers)
            return None if waits or told else "point"
        if one.state == PUT_OFF and one.until is not None and one.until <= now:
            return "remind"
        if core.asked_back(one) and not waits and one.told.get("asked") != len(one.talk):
            return "asked"
        first = settings.window_minutes * 60 if settings.where == "window_first" else 0
        if one.state == OPEN and (ON_THE_MAC in one.told or (
                "notice" not in one.told and now - one.filed >= first)):
            return "notice"
        return None

    def settle(self, duty: Duty, *, received: bool = True) -> bool:
        """``duty`` is done, or for ``remind`` and ``delete``: do it. Whether it
        was still owed, which an offer asks before it is made.

        A notice or a reminder that was not ``received`` was shown on this Mac
        alone: a device is still owed it, as a notice (DEC_ADR_045_B237)."""
        one = duty.question
        if duty.kind == "delete":
            self.shelf.remove(one.id)
        elif duty.kind == "remind":
            opened: list[Question] = []

            def step(question: Question) -> Question | None:
                if question.state != PUT_OFF:
                    return None
                opened.append(replace(
                    _opened(question), told=self._told(question, received, remind=self.clock())))
                return opened[0]

            self.shelf.change(one.id, step)
            for question in opened:
                self._offer(question)
            return bool(opened)
        elif duty.kind == "offer":
            # The one duty that asks for the user's ear, so it leaves a line.
            return self._change(one.id, "question-offered", lambda q: replace(
                q, told={**q.told, "offer": self.clock()})
                if q.state == OPEN and "offer" not in q.told else None,
                says=lambda _question: {"channel": core.VOICE}) is not None
        elif duty.kind == "notice":
            self._mark(one.id, lambda q: replace(q, told=self._told(q, received)))
        else:
            mark = {"point": len(one.answers), "asked": len(one.talk)}
            self._mark(one.id, lambda q: replace(
                q, told={**q.told, duty.kind: mark[duty.kind]}))
        return True

    def _told(self, question: Question, received: bool, **more: float) -> dict[str, float]:
        """What the user was told of ``question`` once it was told again: that a device
        has it, or that this Mac alone showed it."""
        told = {what: at for what, at in question.told.items() if what != ON_THE_MAC} | more
        if received:
            return {"notice": self.clock(), **told}
        return {**told, ON_THE_MAC: self.clock()}

    def sweep(self) -> None:
        """Clear what a filing that was killed left behind."""
        self.shelf.sweep()

    # -- how every step is written -------------------------------------------------------------

    def _change(self, question_id: str, event: str, step: Callable[[Question], Question | None],
                *, files: Files | None = None,
                says: Callable[[Question], Mapping[str, Any]] = lambda _question: {},
                ) -> Any:
        """``step`` under the question's lock, its line in the audit first."""
        written: list[Mapping[str, Any]] = []

        def under(question: Question) -> Question | None:
            changed = step(question)
            if changed is not None:
                line = _line(event, changed, **says(changed))
                self.audit(line)
                written.append(line)
            return changed

        try:
            return self.shelf.change(question_id, under, files=files)
        except StateError:
            if written:
                self._not_kept(written[0])
            raise

    def _mark(self, question_id: str, step: Callable[[Question], Question | None]) -> Question:
        """A change that is nobody's decision, so it has no line."""
        return self.shelf.change(question_id, step) or self.shelf.get(question_id)

    def _not_kept(self, line: Mapping[str, Any]) -> None:
        """The line is written and the step is not: say so, if that can be."""
        with suppress(Exception):
            self.audit({**line, "kept": False})

    # -- the other places --------------------------------------------------------------------

    def _offer(self, question: Question) -> tuple[str, ...]:
        return self._tell(self.channels, lambda channel: channel.offer(question))

    def _close(self, question: Question, why: str, *, but: str = "") -> tuple[str, ...]:
        return self._tell([one for one in self.channels if one.name != but],
                          lambda channel: channel.close(question, why))

    @staticmethod
    def _tell(channels: Iterable[AnswerChannel],
              what: Callable[[AnswerChannel], None]) -> tuple[str, ...]:
        """Tell each; one that is gone keeps no other from being told, and
        what was kept stands."""
        notes = []
        for channel in channels:
            try:
                what(channel)
            except Exception as exc:  # noqa: BLE001 - said in the notes; the step stands
                notes.append(f"{channel.name} could not be told: {exc}")
        return tuple(notes)


# -- parts of the steps ----------------------------------------------------------------------


def _own(question: Question, session: str) -> None:
    if question.session != session:
        raise NotYours("Another task asked this question, so only that one can do this.")


def _opened(question: Question) -> Question:
    return replace(question, state=core.moved(question, "remind"), until=None)


def _waits_since(question: Question, at: float) -> float:
    """Since when an agent that waits or stops at ``at`` has done nothing else.
    A wait that was killed says when it would have ended at the latest."""
    last = question.waited or question.waiting or {}
    between = at - last.get("until", float("-inf"))
    return last["first"] if "first" in last and between <= BETWEEN_WAITS else at


def _told_of(questions: Iterable[Question], what: str) -> dict[str, float]:
    """When the user was told of each question, those filed together as one."""
    found: dict[str, float] = {}
    for one in questions:
        if what in one.told:
            found.setdefault(one.batch or one.id, one.told[what])
    return found


def _seen(question: Question, channel: str, person: Vouched) -> int:
    """How many answers somebody has seen who cannot say it: all of them where
    they speak again, later, where the last one was given; else none."""
    last = question.answer
    again = (last is not None and last.channel == channel and person.at is not None
             and person.at > last.at)
    return len(question.answers) if again else 0


def _texts(value: Any) -> Iterable[str]:
    """Every text in a part, however deep it stands."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for one in value.values():
            yield from _texts(one)
    elif isinstance(value, (list, tuple)):
        for one in value:
            yield from _texts(one)


def _print(words: str) -> dict[str, Any]:
    """What the audit may say of words: how many letters, and their
    fingerprint."""
    return {"length": len(words), "sha256": core.words_hash(words)}


def _line(event: str, question: Question, **more: Any) -> dict[str, Any]:
    return {"event": event, "question": question.id, "project": question.project,
            "session": question.session, **more}


def _answered(question: Question) -> dict[str, Any]:
    given = question.answers[-1]
    return {"channel": given.channel, "device": given.device, "answer": len(question.answers),
            "choices": list(given.choices), "files": len(given.files),
            **({"words": _print(given.words)} if given.words else {})}
