"""The tasks of the app: one task's screen, its cards, the choice of a way past what stops it
(ADR-045 I14, ADR-044 D9), and what outlived its task (I26B).

The engine's half of the feature ``oracle-sessions``, and its entry. ``taskscreen`` puts a
task together, ``taskcards`` its card and ``leftovers`` what no task has any more; here a
request is matched to one, and a choice the app names by a rule and a way becomes the sentence
its agent reads.

**The conversation is this feature's too** (``conversations``). It and the task need each
other: the one asks what a choice says and what waits beside a conversation, the other
what was said last. :func:`contribution` makes both, from what the host lends, and serves
them in one group, so that a build without the feature has nothing of either. The routes of a
conversation that is opened by hand (``newtalk``) are in it too; what those are lent is
``OpeningLent`` here, since the composition root takes this module alone.

**A choice is held to what is so now.** The same facts the screen is made of are asked
again, and where the rule does not stop the task any more, or has no such way, nothing is
worded and nothing is sent.

A feature is a declared list the composition root is handed (``slots.Contribution``), so no
pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from http import HTTPStatus
from typing import Any, Literal

from . import leftovers, slots, taskcards, taskscreen
from . import taskwords as words
from .contract import sessions as contract
from .contract.leftovers import GET_LEFTOVERS, Leftovers
from .contract.shared import Card, Count
from .contract.tasks import GET_TASK, Happened, Said, Step
from .conversations import ConversationPage
from .newtalk import Lent as OpeningLent
from .newtalk import OpeningTalks
from .reads import Reads, Session
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup
from .talk import Glance, SessionTalk, Talker

#: The feature's id, in the app and here.
FEATURE = "oracle-sessions"

#: Makes a screen, a function of a read, one that is made once for each read.
Once = Callable[[Callable[[Reads], Leftovers]], Callable[[], Leftovers]]


class TaskPage:
    """The feature over the machine's reads. ``features`` are all the host is handed, this
    one among them, asked at each request since each adds what can be done, and ``left`` what stayed
    behind, as a screen."""

    def __init__(self, reads: Callable[[], Reads],
                 features: Callable[[], Sequence[slots.Contribution]],
                 lent: taskscreen.Lent, left: Callable[[], Leftovers]) -> None:
        self._reads = reads
        self._features = features
        self._lent = lent
        self._left = left

    def contribution(self, conversation: Sequence[Endpoint] = ()) -> slots.Contribution:
        """The feature as the host is handed it, ``conversation``'s routes with it."""
        return slots.Contribution(
            FEATURE, cards=self.cards, counts=self.counts,
            screens=(taskscreen.SCREEN, slots.CONVERSATION, leftovers.SCREEN),
            routes=RouteGroup(contract.FEATURE.id, (
                Endpoint(GET_TASK, self._show), Endpoint(GET_LEFTOVERS, self._behind),
                *conversation)))

    def cards(self, reads: Reads) -> Iterable[Card]:
        return taskcards.cards(reads, self._lent, self._features())

    def counts(self, reads: Reads) -> Iterable[Count]:
        found = leftovers.count(reads)
        return () if found is None else (found,)

    def _behind(self, call: Call) -> Answer:
        return Data(self._left())

    def _show(self, call: Call) -> Answer:
        found = taskscreen.task(self._reads(), call.query.get("key", ""), self._features(),
                                self._lent, call.device)
        return Data(found) if found is not None else Refused(HTTPStatus.NOT_FOUND, words.NO_TASK)

    def outside(self, session: Session, reads: Reads
                ) -> Iterable[tuple[Literal["signoff", "question", "task", "look"], Step | None]]:
        """What waits for the user outside of the conversation of ``session``, with the way
        there."""
        return taskscreen.outside(reads, session, self._features(), self._lent)

    def sentence(self, project: str, session: str | None, rule: str, way: str) -> str | None:
        """What tells the agent of ``session`` that the user chose ``way`` past ``rule``;
        ``None`` where that does not hold any more."""
        reads = self._reads()
        found = reads.project(project)
        task = found.session(session) if found is not None else None
        facts = reads.about(task) if task is not None else None
        if task is None or facts is None or task.signoff is not None:
            return None
        for stop in taskscreen.stopping(facts, task, self._lent.declared):
            if taskscreen.rule_of(stop) != rule:
                continue
            chosen = next((one for one in taskscreen.open_ways(stop) if one["id"] == way), None)
            return None if chosen is None else words.choice(
                stop["case"]["title"] or words.UNNAMED, chosen["title"],
                stop["case"].get("section"))
        return None


def contribution(
    reads: Callable[[], Reads], features: Callable[[], Sequence[slots.Contribution]],
    talk: SessionTalk, talker: Talker, *,
    document: Callable[[], Mapping[str, Any]], last: Callable[[], Mapping[str, Any]],
    step: Callable[[Sequence[str]], taskscreen.StepWords | None],
    ran: Callable[[Any, str], Iterable[Happened]],
    declared: Callable[[str], taskscreen.Stop | None], ways: taskscreen.WayMaker,
    unlanded: Callable[[str], int | None], opening: OpeningLent, glance: Glance | None = None,
    expects: Callable[[Sequence[str]], None] = lambda paths: None, once: Once | None = None,
) -> slots.Contribution:
    """The feature as the host is handed it: its tasks and their conversations, with the
    routes of both. ``document`` scans anew, as a sending needs it, and ``last`` is the scan
    the reads were made of; ``talk`` and ``talker`` are what today's page reads and sends
    through, ``glance`` what a screen of many tasks reads through, and ``unlanded`` how much
    in a folder never landed, with ``expects``, which is told beforehand of which. ``once`` has the
    screen of what stayed behind made ahead while it is open; without it each request makes its own.
    ``opening`` is what a new conversation is lent (``newtalk.Lent``), and the rest what a
    task's screen is (``taskscreen.Lent``)."""
    talks = ConversationPage(
        document, reads, talk, talker, last=last, glance=glance,
        about=lambda window, about: None if about.rule is None else page.sentence(
            window.project, window.session, about.rule, about.way),
        outside=lambda session, seen: page.outside(session, seen))

    def heard(key: str) -> tuple[tuple[Said, ...], bool, bool]:
        return talks.heard(last(), key)

    behind = leftovers.Lent(step=step, unlanded=unlanded, expects=expects, said=lambda key: next(
        (one.text for one in heard(key)[0] if one.by == "agent"), None))
    made: Once = once or (lambda make: lambda: make(reads()))
    page = TaskPage(
        reads, features, taskscreen.Lent(heard=heard, step=step, ran=ran, declared=declared,
                                         ways=ways),
        made(lambda found: leftovers.leftovers(found, behind)))
    return page.contribution((*talks.endpoints(), *OpeningTalks(reads, opening).endpoints()))
