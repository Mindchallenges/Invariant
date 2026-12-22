"""The user's overturn of a recorded verdict (ADR-040 D9, ruling 6, increment 4).

An agent's guideline verdicts are recorded without a signature and overseen
after the fact: the user sees each on the oracle page's Recent reviews feed
and may overturn any. An overturn only tightens, so it takes a note and no
passkey. What it does depends on where the session stands:

* **Before the merge** the user's fail is appended to the running pipeline's
  verdicts (``core/verdicts.overturn_record``), so
  ``guidelines.blocking_verdicts`` holds the landing until the change differs
  from what was overturned and the rule passes again (ADR-040 ruling 13). The
  fail carries the digest of the change as it stands, which is what tells.
* **After the landing** a follow-up item is filed and queued auto at the head
  of the project's queue, through the :class:`FollowUp` port this module owns.

The CLI composes it: the session and pipeline domains of the project in hand,
the follow-up port over the work-item and queue domains, and the privacy scan.
Nothing here knows git, a backlog backend or the queue file.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from ..core import verdicts
from ..core.errors import InvariantError

#: The routes an overturn takes, by the session's state.
RECORDED = "recorded"
FILED = "filed"

#: The session transition a landing is.
_LANDED = "merged"
#: The states a session ends in without landing, once it never merged.
_ENDED = frozenset({"abandoned", "torn_down"})


class OverturnRefused(InvariantError):
    """An overturn that cannot be made; nothing was written."""

    exit_code = 1


class FollowUp(Protocol):
    """Where an overturn after the landing files its follow-up: the backlog
    and the queue of the project in hand (a port this domain owns, which the
    CLI implements as a Facade over the work-item and queue domains)."""

    def filed(self, title: str) -> str | None:
        """The id of an open item titled ``title``, else ``None``."""

    def file(self, title: str, body: str) -> str:
        """File an item; its id."""

    def queue(self, item: str, brief: str) -> str:
        """Queue ``item`` auto at the head with ``brief``; the entry's id."""


@dataclass(frozen=True)
class Overturned:
    """What an overturn did (a value): the route, the rule, the status it
    overturned, and the user's fail recorded, or the item and entry filed."""

    route: str
    session: str
    rule: str
    overturned: str
    state: str | None = None
    record: Mapping[str, Any] | None = None
    item: str | None = None
    entry: str | None = None
    title: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"route": self.route, "session": self.session, "rule": self.rule,
                "overturned": self.overturned, "state": self.state,
                "record": dict(self.record) if self.record is not None else None,
                "item": self.item, "entry": self.entry, "title": self.title}


class OverturnDomain:
    """Decides an overturn's route by the session's state and makes it."""

    def __init__(self, sessions, pipelines, follow_up: FollowUp,
                 scan: Callable[[str], Iterable[str]] = lambda text: ()) -> None:
        self.sessions = sessions
        self.pipelines = pipelines
        self.follow_up = follow_up
        #: Each privacy finding in a text, described; the CLI injects the
        #: project's scanner.
        self.scan = scan

    def overturn(self, session_id: str, rule: str, note: str) -> Overturned:
        text, why = verdicts.overturn_note(note, self.scan)
        if text is None:
            raise OverturnRefused(why)
        session = self.sessions.get(session_id)
        if session is None:
            raise OverturnRefused(f"no session {session_id!r} in this project; the oracle "
                                  f"page's review card names it")
        if any(isinstance(row, Mapping) and row.get("to") == _LANDED
               for row in session.history):
            return self._after(session, rule, text)
        if session.state in _ENDED:
            raise OverturnRefused(f"session {session_id} ended {session.state} without a merge: "
                                  f"it never landed, so there is nothing to overturn")
        return self._before(session, rule, text)

    def _before(self, session, rule: str, note: str) -> Overturned:
        pipeline = self.pipelines.current(session.id)
        if pipeline is None:
            raise OverturnRefused(f"no pipeline is running for session {session.id}, so the "
                                  f"user's fail has no pipeline to enter")
        if pipeline.state in self.pipelines.machine_for(pipeline).terminal:
            raise OverturnRefused(
                f"session {session.id}'s pipeline is {pipeline.state} and waits only for its "
                f"merge; overturn it once it has landed")
        asked = session.to_dict()
        latest, why = verdicts.overturnable(
            _listed(pipeline.evidence.get("verdicts")), rule,
            standing=self.pipelines.overturn_of(asked, rule))
        if latest is None:
            raise OverturnRefused(why)
        record = verdicts.overturn_record(
            latest, note, pipeline.state, change=self.pipelines.change_of(asked))
        self.pipelines.record_verdicts(session.id, [record])
        return Overturned(RECORDED, session.id, rule, str(verdicts.overturned_status(latest)),
                          state=pipeline.state, record=record)

    def _after(self, session, rule: str, note: str) -> Overturned:
        runs = [run.get("evidence") for run in self.pipelines.history(session.id)
                if isinstance(run, Mapping)]
        current = self.pipelines.current(session.id)
        if current is not None:
            runs.append(current.evidence)
        evidence = [e for e in runs if isinstance(e, Mapping)]
        rows = [v for e in evidence for v in _listed(e.get("verdicts"))]
        latest, why = verdicts.overturnable(rows, rule)
        if latest is None:
            raise OverturnRefused(why)
        title = verdicts.followup_title(rule, _commit(session, evidence), session.id)
        held = self.follow_up.filed(title)
        if held is not None:
            raise OverturnRefused(f"{rule} on that landing is overturned already: {held}")
        item = self.follow_up.file(
            title, verdicts.followup_body(rule, note, latest, session.id, session.name))
        entry = self.follow_up.queue(item, verdicts.followup_brief(rule, title, item, note))
        return Overturned(FILED, session.id, rule, str(latest.get("status")),
                          item=item, entry=entry, title=title)


def _commit(session, evidence: list[Mapping[str, Any]]) -> str | None:
    """The landed commit: the one ``session merge`` stamped last, else a store
    project's ``landing.repo``, else ``None``."""
    for found in reversed(evidence):
        landed = found.get("landed")
        if isinstance(landed, Mapping) and isinstance(landed.get("commit"), str):
            return landed["commit"]
    landing = session.landing if isinstance(session.landing, Mapping) else {}
    repo = landing.get("repo")
    return repo if isinstance(repo, str) and repo else None


def _listed(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []
