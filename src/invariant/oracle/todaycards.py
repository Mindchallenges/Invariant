"""What only today's page can act on, as cards of the new app (ADR-045 I5).

A sign-off, a prompt in a conversation, a task that stopped by itself and a
checkpoint that failed are answered on today's page until the app has screens
of its own for them. Their cards stand on the app's first screen all the same,
so that it never says that nothing waits while something does; each opens
today's page where it is answered. So do the two counts that ask for nothing,
the landings and the leftovers.

**What waits is today's page's to say** (``oracle/panel.group_of``), so that
the two pages can never differ in it. How it is said is this module's: the app
has its own words (ruling 37), one entry a cause in :data:`_CAUSES`. A window
that closed is no card here: the line's own feature knows whether it reopens by
itself, and speaks of it.

The host's own contribution, and it ends when the app answers these itself
(ADR-045 I14). Tables and pure functions over the reads, so no
pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..core.errors import InvariantError
from ..core.plainwords import plain
from . import panel, slots
from .contract.shared import Action, Card, CardKind, Count, Opens
from .reads import NO_NAME, Project, Reads
from .scan import ROW_ERROR, ROW_HOST, ROW_SESSION, row_key
from .sessionreads import opened_as
from .signals import (
    DOCS_GRANTED,
    ERROR,
    ERROR_RECORD,
    ERROR_SCAN,
    FINISHED,
    GATE_BLOCKED,
    STALLED,
    STRANDED,
    STUCK,
    STUCK_REPORTED,
    STUCK_WINDOW,
    WAITING,
    WAITING_FILED,
    WAITING_INPUT,
)

#: The contribution's id. It has no screen and no plug-in of the app.
FEATURE = "today"

#: Today's page's screens, as its address names them.
CONVERSATION = "conversation"
DETAIL = "detail"
SIGNATURE = "signature"
REVIEWS = "reviews"

Rows = Iterable[tuple[str, Mapping[str, Any]]]


@dataclass(frozen=True)
class Cause:
    """How one cause is said: the card's kind, its sentence with ``{who}`` for the
    task or the conversation, what the button says, and whether the answer is
    given in the conversation. ``waits``: the agent does nothing until then."""

    kind: CardKind
    says: str
    button: str = "Look at it"
    talks: bool = False
    waits: bool = False


#: Each cause today's page puts under Needs you or Problems, the first that
#: holds first. A signal with a cause of its own that is not here is said by
#: its kind alone; a new one is an entry.
_CAUSES: Mapping[tuple[str, str], Cause] = {
    (WAITING, "permission"): Cause("permission", "{who} asks for your permission.", "Answer",
                                   talks=True, waits=True),
    (WAITING, "question"): Cause("permission", "{who} asks you something.", "Answer",
                                 talks=True, waits=True),
    (WAITING, WAITING_INPUT): Cause("input", "{who} waits for your next message.",
                                    "Write to the agent", talks=True, waits=True),
    (STUCK, STUCK_REPORTED): Cause("stuck", "{who} does not get on without you.",
                                   "Write to the agent", talks=True, waits=True),
    (WAITING, ""): Cause("input", "{who} needs your answer.", "Answer", talks=True, waits=True),
    (FINISHED, "reviewed"): Cause("finished", "{who} is finished and can land."),
    (FINISHED, ""): Cause("finished", "{who} is finished and can be checked."),
    (DOCS_GRANTED, ""): Cause("docs", "{who} can go on: the documents it needed are free now.",
                              "Write to the agent", talks=True, waits=True),
    (ERROR, ERROR_SCAN): Cause("problem", "{project} cannot be read on the Mac."),
    (ERROR, ERROR_RECORD): Cause("problem", "A task of {project} cannot be read on the Mac."),
    (ERROR, "tests"): Cause("problem", "Tests fail in {who}."),
    (GATE_BLOCKED, ""): Cause("problem", "{who} is stopped by a checkpoint."),
    (ERROR, ""): Cause("problem", "A check on the Mac failed in {who}."),
    (STRANDED, ""): Cause("problem", "The folder of {who} is gone."),
    (STUCK, ""): Cause("problem", "{who} shows no progress."),
    (STALLED, ""): Cause("problem", "Nothing happens in {who}, and it does not wait for an answer."),
}
#: These are another feature's to say: the question's own card, and the line's.
_ELSEWHERE = frozenset({(WAITING, WAITING_FILED), (STUCK, STUCK_WINDOW)})

#: What each command asks a sign-off for, in the user's words.
_SIGNS: Mapping[str, str] = {
    "guidelines except": "a pass on a house rule",
    "guidelines loosen": "a looser house rule",
    "guidelines retire": "taking a house rule away",
    "guidelines add": "new house rules",
    "guidelines amend": "new words for house rules",
    "guidelines adopt": "the default house rules",
    "guidelines plugins essential": "a part that every build must have",
    "guidelines plugins approve": "what a part from outside may do",
    "override": "a one-time pass for a task",
    "queue add": "the model a new task runs on",
    "queue model": "the model a task runs on",
    "queue join": "several tasks done as one",
    "oracle chain parallel": "letting tasks be under way at the same time",
    "session next": "the model the next task runs on",
    "config set": "a changed setting",
}
_ANY_SIGN = "something only you can allow"


class TodayCards:
    """The cards and counts, from today's page's own reads.

    ``document`` is the scan's document the reads were made of, ``requests`` the
    open requests for a sign-off (``oracle/signing``), and ``landings`` the
    reviews' read. One that raises an :class:`InvariantError` is a card of its
    own or no count: it is then not known that nothing waits.
    """

    def __init__(self, document: Callable[[], Mapping[str, Any]],
                 requests: Callable[[], Iterable[Mapping[str, Any]]] = lambda: (),
                 landings: Callable[[], Mapping[str, Any]] | None = None) -> None:
        self._document = document
        self._requests = requests
        self._landings = landings

    def contribution(self) -> slots.Contribution:
        return slots.Contribution(FEATURE, cards=self.cards, counts=self.counts)

    def cards(self, reads: Reads) -> Sequence[Card]:
        document = self._document()
        found = [*self._signatures(reads), *_oracle(document)]
        for key, row in _rows(document):
            card = _card(reads, key, row)
            if card is not None:
                found.append(card)
        return found

    def _signatures(self, reads: Reads) -> Iterable[Card]:
        try:
            requests = list(self._requests())
        except InvariantError:
            return [_of_the_mac("signature", "problem", "The sign-offs asked of you cannot be read.",
                                None, "Look at it on the Mac.")]
        return [_signature(reads, request) for request in requests if not request.get("signed")]

    def counts(self, reads: Reads) -> Sequence[Count]:
        found = []
        landed = self._landed()
        if landed is not None:
            found.append(landed)
        left = _leftovers(self._document())
        if left:
            found.append(Count("leftovers", f"{_many(left, 'leftover')}, nothing is asked",
                               Opens("today", "leftovers", {})))
        return found

    def _landed(self) -> Count | None:
        try:
            read = self._landings() if self._landings is not None else None
        except InvariantError:
            return None
        n = len((read or {}).get("landings") or ())
        if not n:
            return None
        return Count("landings", f"{_many(n, 'landing')} in {_many(read['days'], 'day')}",  # type: ignore[index]
                     Opens("today", REVIEWS, {}))


# -- each card -----------------------------------------------------------------------------


def _rows(document: Mapping[str, Any]) -> Rows:
    for project in document.get("projects") or ():
        for row in project.get("rows") or ():
            yield project["project"]["key"], row


def cause_of(row: Mapping[str, Any]) -> tuple[str, Cause] | None:
    """What a row asks or suffers from as the app says it, where today's page
    puts it under Needs you or Problems; ``None`` for any other."""
    if panel.group_of(dict(row)) not in (panel.NEEDS, panel.PROBLEMS):
        return None
    found = {(str(s.get("kind") or ""), str(s.get("cause") or ""))
             for s in row.get("signals") or ()} - _ELSEWHERE
    plainly = {(kind, "") for kind, cause in found if (kind, cause) not in _CAUSES}
    for (kind, cause), said in _CAUSES.items():
        if (kind, cause) in found | plainly:
            return f"{kind}:{cause}" if cause else kind, said
    return None


def _card(reads: Reads, key: str, row: Mapping[str, Any]) -> Card | None:
    found, project = cause_of(row), reads.project(key)
    if found is None or project is None:
        return None
    named, cause = found
    session = project.session(row.get("session_id"))
    title = (session.title if session is not None
             else (opened_as(row) if row.get("kind") == ROW_HOST else None) or NO_NAME)
    who = f"“{title}”" if title != NO_NAME else title
    says = cause.says.format(who=who, project=project.name)
    note = session.note if session is not None and cause.kind == "stuck" else None
    if note and plain(note):
        says += f" It says: “{note.rstrip('.')}”."
    subject = row_key(dict(row))
    open_now = cause.talks and subject in panel.excerpt_hosts(
        {"projects": [{"rows": [dict(row)]}]})
    action = (None if row.get("kind") == ROW_ERROR else
              Action("today", cause.button if open_now or not cause.talks else "Look at it", None,
                     Opens("today", CONVERSATION if open_now else DETAIL, {"key": subject}), None))
    return Card(f"{key}|today:{named}:{subject.removeprefix(f'{key}|')}", cause.kind, key,
                project.name, project.tint, says[0].upper() + says[1:],
                _still(project, row) if cause.waits else None,
                session.asks_since if session is not None else None, action,
                None if action is not None else "Look at it on the Mac.",
                row.get("session_id") or None, ())


def _still(project: Project, row: Mapping[str, Any]) -> str | None:
    """What stands still meanwhile: the whole line where this is the only task
    it has under way."""
    if row.get("kind") != ROW_SESSION:
        return None
    return slots.meanwhile(project, f"Nothing else starts in {project.name} until then.")


def _signature(reads: Reads, request: Mapping[str, Any]) -> Card:
    """The card of one request for a sign-off. Its plan names the project as
    whoever clones it does, so it is found by the last part of that name."""
    name = str(request.get("project") or "").rstrip("/").rpartition("/")[2]
    known = next((p for p in reads.projects if p.name == name), None)
    what = _SIGNS.get(str(request.get("command") or ""), _ANY_SIGN)
    when = request.get("when")
    key = known.key if known is not None else slots.MACHINE
    return Card(
        f"{key}|today:{SIGNATURE}:{request.get('id')}", "signature",
        known.key if known is not None else None, name or None,
        known.tint if known is not None else None,
        f"{name or 'An agent'} asks for your sign-off: {what}.",
        "What it allows waits until you have signed.",
        float(when) if isinstance(when, (int, float)) else None,
        Action("sign", "Look at it", None,
               Opens("today", SIGNATURE, {"key": str(request.get("id") or "")}), None),
        None, None, ())


def _of_the_mac(subject: str, kind: CardKind, says: str, action: Action | None,
                where: str | None) -> Card:
    return Card(f"{slots.MACHINE}|today:{subject}", kind, None, None, None, says, None, None,
                action, where, None, ())


def _oracle(document: Mapping[str, Any]) -> Iterable[Card]:
    """Oracle's own condition: it is older than what is installed on the Mac."""
    if not (document.get("oracle") or {}).get("skew"):
        return ()
    action = Action("today", "Look at it", None,
                    Opens("today", DETAIL, {"key": panel.ORACLE_ROW}), None)
    return (_of_the_mac("oracle", "problem", "Oracle is older than what is installed on this Mac.",
                        action, None),)


def _leftovers(document: Mapping[str, Any]) -> int:
    return sum(1 for _, row in _rows(document) if panel.group_of(dict(row)) == panel.LEFTOVERS)


def _many(n: int, one: str) -> str:
    return f"{n} {one}" if n == 1 else f"{n} {one}s"
