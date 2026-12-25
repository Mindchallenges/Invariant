"""The tasks of the app: one task's screen, its cards, and the choice of a way past what
stops it (ADR-045 I14, ADR-044 D9).

The engine's half of the feature ``oracle-sessions``, and its entry. ``taskscreen`` puts a
task together and ``taskcards`` its card; here a request is matched to one, and a choice
the app names by a rule and a way becomes the sentence its agent reads. The conversation's
own routes are handed in, and served in this feature's one group, so that nothing of
either is left where the feature is.

**A choice is held to what is so now.** The same facts the screen is made of are asked
again, and where the rule does not stop the task any more, or has no such way, nothing is
worded and nothing is sent.

A feature is a declared list the composition root is handed (``slots.Contribution``), so no
pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from http import HTTPStatus
from typing import Literal

from . import slots, taskcards, taskscreen
from . import taskwords as words
from .contract import sessions as contract
from .contract.shared import Card
from .contract.tasks import GET_TASK, Step
from .reads import Reads, Session
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup

#: The feature's id, in the app and here.
FEATURE = "oracle-sessions"


class TaskPage:
    """The feature over the machine's reads. ``features`` are all the host is handed, this
    one among them, asked at each request since each adds what can be done."""

    def __init__(self, reads: Callable[[], Reads],
                 features: Callable[[], Sequence[slots.Contribution]],
                 lent: taskscreen.Lent) -> None:
        self._reads = reads
        self._features = features
        self._lent = lent

    def contribution(self, conversation: Sequence[Endpoint] = ()) -> slots.Contribution:
        """The feature as the host is handed it, ``conversation``'s routes with it."""
        return slots.Contribution(
            FEATURE, cards=self.cards,
            screens=(taskscreen.SCREEN, slots.CONVERSATION),
            routes=RouteGroup(contract.FEATURE.id, (Endpoint(GET_TASK, self._show),
                                                    *conversation)))

    def cards(self, reads: Reads) -> Iterable[Card]:
        return taskcards.cards(reads, self._lent, self._features())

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
