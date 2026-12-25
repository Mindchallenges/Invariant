"""The app's tasks put together (ADR-045 I14), beside ``cli/main.py``, which hands over the
feature's own module: only the composition root may import it.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ..core.errors import InvariantError
from ..oracle import actionroutes, deedwords, gates, stepwords, talkreads
from ..oracle.conversations import ConversationPage
from ..oracle.waywords import WayWords


def way_words() -> WayWords:
    """The engine's ways in the app's marks, for the sign-offs and the tasks alike."""
    return WayWords(deedwords.typeset)


def task_page(tasks: Any, *, document: Callable[[], Mapping[str, Any]],
              last: Callable[[], Mapping[str, Any]], reads: Callable[[], Any], talk: Any,
              sender: Any, remote: Any,
              features: Callable[[], Sequence[Any]]) -> Any:
    """The feature ``oracle-sessions`` as the host is handed it. ``tasks`` is its module,
    ``oracle/tasks``; ``document`` scans anew, as a sending needs it, and ``last`` is the
    scan the reads were made of. The conversation's page and the feature need each other:
    the one asks what a choice says and what waits beside a conversation, the other what was
    said last."""
    talks = ConversationPage(
        document, reads, talk, sender,
        about=lambda window, about: None if about.rule is None else page.sentence(
            window.project, window.session, about.rule, about.way),
        outside=lambda session, seen: page.outside(session, seen))
    page = tasks.TaskPage(reads, features, tasks.taskscreen.Lent(
        heard=lambda key: talks.heard(last(), key), step=stepwords.of,
        ran=lambda device, key: actionroutes.ran(remote, device, key),
        declared=gates.declared, ways=way_words()))
    return page.contribution(talks.endpoints())


def reads_more(talk: Any, sender: Any, signing: Any) -> dict[str, Callable[..., Any]]:
    """What the reader of the machine is told beside the scan, so that every feature reads
    the same of a task: what its conversation shows now, and the sign-off that waits."""
    return {"seen": lambda row: talkreads.seen(row, talk, sender),
            "signoffs": lambda: waiting(signing)}


def waiting(signing: Any) -> dict[str, str]:
    """The open sign-offs by the session each plan names; empty where they cannot be read,
    of which their own feature has a card."""
    found: dict[str, str] = {}
    try:
        for asked in signing.view(None)["requests"]:
            request = signing.desk.request(asked["id"])
            payload = (request.plan.get("payload") or {}) if request is not None else {}
            if payload.get("session"):
                found.setdefault(str(payload["session"]), str(asked["id"]))
    except InvariantError:
        pass
    return found


def screens(features: Mapping[str, Any], built: Callable[[], Sequence[str]]) -> frozenset[str]:
    """The screens a notice may open: those of the features that have a line in the command
    line's table and are in the built app."""
    there = frozenset(built())
    return frozenset(screen for name, feature in features.items() if name in there
                     for screen in feature.opened)
