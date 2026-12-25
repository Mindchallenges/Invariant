"""What waits on a task, or in a conversation that belongs to none, as cards (ADR-045 I14).

Part of the feature ``oracle-sessions``. Which rows call for the user is the reads' to say
(``Reads.calls``), and what each cause says is ``taskwords``'. A card is drawn once: what
the line or a question's own feature says of a task is not said here again. One sentence
more names what stops it. A task whose screen calls for nobody has none
(``taskscreen.calls``). Pure functions over the reads, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from . import slots, taskscreen
from . import taskwords as words
from .contract.shared import Action, Card, Opens
from .reads import NO_NAME, Call, Project, Reads, Session, session_stop

#: The button of a card whose screen has more to say than one answer.
LOOK = "Look at it"


def cards(reads: Reads, lent: taskscreen.Lent,
          features: Sequence[slots.Contribution]) -> Iterable[Card]:
    """The cards, in the reads' order. ``features`` say which screens this app has."""
    for call in reads.calls:
        project = reads.project(call.project)
        if project is None or call.kind == "unread":
            continue
        session = project.session(call.session)
        said = words.cause_of([(sign.kind, sign.cause) for sign in (
            session.calls if session is not None else call.causes)])
        if said is None:
            continue
        if session is not None and not taskscreen.calls(reads, session, features, lent):
            continue
        # Its own card says of a sign-off, and nothing else of the task goes on before it.
        if session is not None and session.signoff is not None and not said[1].talks:
            continue
        yield _card(project, reads, call, *said, lent, features)


def _card(project: Project, reads: Reads, call: Call, named: tuple[str, str],
          cause: words.Cause, lent: taskscreen.Lent,
          features: Sequence[slots.Contribution]) -> Card:
    session = project.session(call.session)
    title = session.title if session is not None else call.title or NO_NAME
    who = f"“{title}”" if title != NO_NAME else title
    stops, count = _stops(reads, session, lent)
    says = (cause.named if cause.named and stops else cause.says).format(who=who)
    if session is not None and cause.kind == "stuck":
        note = words.reported((session.note or "").rstrip(".") or None)
        says += f" {note}." if note else ""
    if stops:
        says += f" {words.stopped_by(stops, count)}"
    subject = call.key.removeprefix(f"{project.key}|")
    opens = _opens(project, session, call, cause, features)
    # The conversation is asked whether it can be answered there, or would send to the Mac.
    there = opens.to == slots.CONVERSATION and cause.button != LOOK and lent.heard(call.key)[2]
    return Card(
        f"{project.key}|task:{'.'.join(filter(None, named))}:{subject}", cause.kind, project.key,
        project.name, project.tint, says[0].upper() + says[1:],
        (slots.meanwhile(project, f"Nothing else starts in {project.name} until then.")
         if cause.waits and session is not None else None),
        session.asks_since if session is not None else None,
        Action("task", cause.button if there else LOOK, None, opens, None),
        None, session.id if session is not None else None, ())


def _opens(project: Project, session: Session | None, call: Call, cause: words.Cause,
           features: Sequence[slots.Contribution]) -> Opens:
    """The conversation, where the answer is given in it and it is open; else the task's
    screen. One no task belongs to has no other screen, and where it cannot be read today's
    page has it."""
    key = call.key
    if call.readable and (cause.talks or session is None):
        return slots.conversation(features, key)
    if session is None:
        return Opens("today", "detail", {"key": key})
    return Opens("screen", taskscreen.SCREEN, {"key": session_stop(project.key, session.id)})


def _stops(reads: Reads, session: Session | None, lent: taskscreen.Lent
           ) -> tuple[Sequence[str], int]:
    """What stops the task, by title, and how much there is. Nothing while a sign-off of it
    waits: that has a card of its own."""
    facts = reads.about(session) if session is not None else None
    if session is None or facts is None or session.signoff is not None:
        return (), 0
    found = taskscreen.stopping(facts, session, lent.declared)
    return [one["case"]["title"] for one in found if one["case"]["title"]], len(found)
