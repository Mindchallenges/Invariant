"""Overturn…, the one action on a landing's verdict (ADR-040 D9, increment 4).

The user may overturn any verdict an agent recorded (ruling 6). The page does
it as the Chain screen's queue actions are done: it names the action by a key
and nothing else, the server reads the landing again and derives the step
itself, and the step is an ``invariant`` command run on the Mac. The oracle
writes nothing itself.

* **The key**: ``<project>|review:overturn:<session>:<rule>``, which no row of
  the scan and no chain action can have (:func:`action_key`,
  :func:`parse_key`); one overturn runs per landing at a time
  (:func:`job_row`).
* **What is offered** (:func:`offers`): the latest verdict of each rule in a
  landing, where its status is ``pass`` or ``na``. A fail is not overturned
  (it only tightens), nor the user's own overturn, nor one whose follow-up has
  not landed, since the command refuses that (ADR-045 I26B).
* **The step** (:func:`derive`): from a fresh read of the landing through the
  ``Reviews`` port, ``invariant guidelines verdicts overturn <session> <rule>
  --note <text>`` in the project's root, as a ``chainview.Derived``, its facts
  carrying the rule's title the read gave, which the confirm names it by
  (ADR-043 increment 3).

The note is checked here for what the confirm can refuse at once: one line, 1 to
280 characters, and nothing private in it by the project's own patterns, where the
scan is lent (ADR-045 I26B). Nothing private is confirmed then, nor recorded, and
the reason never repeats what was found. The command checks all of it again.
Nothing here imports ``hosts/``, runs anything or words what the panel says.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from ..core.errors import InvariantError
from ..core.verdicts import OVERTURNABLE, OVERTURNED_KEY, overturn_note
from .chainview import CLI, Derived
from .reviews import Reviews, landing_id

#: The subject an overturn's key carries after the project.
SUBJECT = "review"
OVERTURN = "overturn"


def action_key(project: str, session: str, rule: str) -> str:
    """The key an overturn of ``rule`` in ``session``'s landing goes by."""
    return f"{project}|{SUBJECT}:{OVERTURN}:{session}:{rule}"


def parse_key(key: str) -> tuple[str, str, str] | None:
    """``(project, session, rule)`` for an overturn's key; ``None`` for any other."""
    project, sep, subject = key.rpartition("|")
    parts = subject.split(":", 3)
    if not sep or not project or len(parts) != 4 or parts[:2] != [SUBJECT, OVERTURN]:
        return None
    session, rule = parts[2], parts[3]
    if not session or not rule:
        return None
    return project, session, rule


def job_row(key: str) -> str:
    """What an overturn's job is keyed by: one overturn per landing at a time."""
    project, session, _rule = parse_key(key)  # type: ignore[misc]
    return f"{project}|{SUBJECT}:{session}"


def job_project(row: str) -> str | None:
    """Whose landing a job's ``row`` (:func:`job_row`) is of; ``None`` for any other's."""
    project, _, subject = row.rpartition("|")
    return project if project and subject.startswith(f"{SUBJECT}:") else None


def offers(project: str, session: str,
           verdicts: Sequence[Mapping[str, Any]]) -> list[str | None]:
    """Each verdict's overturn key, or ``None``: the latest of each rule, where
    its status is ``pass`` or ``na``, it is not the user's own overturn, and it is known
    that no follow-up of it is open."""
    latest = {v.get("rule"): n for n, v in enumerate(verdicts)}
    found: list[str | None] = []
    for n, verdict in enumerate(verdicts):
        rule = verdict.get("rule")
        offered = (isinstance(rule, str) and latest[rule] == n
                   and verdict.get("status") in OVERTURNABLE
                   and verdict.get("by") != "user" and verdict.get(OVERTURNED_KEY) is None
                   and verdict.get("followed", False) is False)
        found.append(action_key(project, session, rule) if offered else None)
    return found


#: The words of a text that must not be kept in the project at a root.
Private = Callable[[Path, str], Sequence[str]]


def derive(reviews: Reviews, document: Mapping[str, Any], key: str,
           note: str, private: Private | None = None) -> Derived | str:
    """The step ``key`` runs with ``note`` now, from a fresh read of its
    landing; a refusal's reason otherwise. ``private`` looks the note through."""
    parsed = parse_key(key)
    if parsed is None:
        return f"{key} is not an overturn"
    project, session, rule = parsed
    text, why = overturn_note(note, lambda _text: ())
    if text is None:
        return f"{why}; nothing is offered"
    place = _project(document, project)
    if place is None:
        return "that project is not registered any more, or the oracle cannot read it now"
    found = reviews.verdicts(document, landing_id(project, session))
    if found is None:
        return "that landing is not in the window any more; nothing is offered"
    # The rule goes by its title, as the landing's screen names it (guideline 5).
    latest = next((v for v in reversed(found) if v.get("rule") == rule), {})
    title = latest.get("title")
    if key not in offers(project, session, found):
        return f"{_why_not(latest, title or rule)}; nothing is offered"
    name, root = place
    why = _kept_out(text, root, private)
    if why is not None:
        return why
    argv = (CLI, "guidelines", "verdicts", OVERTURN, session, rule, "--note", text)
    return Derived(OVERTURN, rule, project, name, argv, root,
                   {"rule": rule, "title": title or rule, "session": session, "note": text})


def _why_not(latest: Mapping[str, Any], title: str) -> str:
    """Why the ``latest`` verdict on a rule is not offered."""
    followed = latest.get("followed", False)
    if followed:
        return f"{title} on that landing is overturned already, and its follow-up has not landed"
    if followed is None:
        return ("the project's queue cannot be read, so whether a follow-up is open is not "
                "known")
    return (f"the latest verdict on {title} in that landing is not one to overturn: a fail "
            f"already, or superseded since")


def _kept_out(note: str, root: str, private: Private | None) -> str | None:
    """Why ``note`` may not be sent, without a word of what was found in it; a project whose
    patterns cannot be read lets none through."""
    try:
        found = private(Path(root), note) if private is not None else ()
    except (InvariantError, OSError, ValueError):
        return "the note could not be looked through for private text; nothing is offered"
    return "something private is in the note; nothing is offered" if found else None


def _project(document: Mapping[str, Any], key: str) -> tuple[str, str] | None:
    """``(name, root)`` of the registered project ``key`` names in ``document``."""
    for project in document.get("projects") or []:
        entry = project.get("project") if isinstance(project, Mapping) else None
        if isinstance(entry, Mapping) and entry.get("key") == key and entry.get("root"):
            return str(entry.get("name") or key), str(entry["root"])
    return None
