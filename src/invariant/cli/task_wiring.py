"""What the app's tasks and their conversations are lent of the host (ADR-045 I14), beside
``cli/main.py``, which hands over the feature's entry: only the composition root may import it.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from ..core import git
from ..core.errors import InvariantError
from ..oracle import actionroutes, deedwords, gates, stepwords, talkreads
from ..oracle.waywords import WayWords


def way_words() -> WayWords:
    """The engine's ways in the app's marks, for the sign-offs and the tasks alike."""
    return WayWords(deedwords.typeset)


def task_page(tasks: Any, *, document: Callable[[], Mapping[str, Any]],
              last: Callable[[], Mapping[str, Any]], reads: Callable[[], Any], talk: Any,
              sender: Any, remote: Any,
              features: Callable[[], Sequence[Any]], opening: Any,
              glance: Any = None, unlanded: Callable[[str], int | None] | None = None) -> Any:
    """The feature ``oracle-sessions`` as the host is handed it. ``tasks`` is its entry,
    ``oracle/tasks``, which puts its two pages together; ``document`` scans anew, as a sending
    needs it, and ``last`` is the scan the reads were made of. ``glance`` is what a screen of many tasks
    reads their conversations through. ``opening`` is what a new conversation
    is lent (``cli/talk_wiring``), handed on as it is. ``unlanded`` says how much in a folder
    never landed; without one git does (:func:`never_landed`)."""
    return tasks.contribution(
        reads, features, talk, sender, document=document, last=last, step=stepwords.of,
        ran=lambda device, key: actionroutes.ran(remote, device, key),
        declared=gates.declared, ways=way_words(), unlanded=unlanded or never_landed(),
        opening=opening, glance=glance)


#: For how long what git said of a folder is not asked again: a screen asks every few seconds. An answer's
#: age does not say this (DEC_ADR_050_D3).
LANDED_SECONDS = 60.0


def never_landed(clock: Callable[[], float] = time.monotonic) -> Callable[[str], int | None]:
    """How much in the folder at a path never landed on the branch its project's main copy is
    on (``git.unlanded``), kept for :data:`LANDED_SECONDS`."""
    kept: dict[str, tuple[float, int | None]] = {}

    def asked(path: str) -> int | None:
        now = clock()
        found = kept.get(path)
        if found is None or now - found[0] >= LANDED_SECONDS:
            main = git.main_checkout(Path(path))
            base = git.current_branch(main) if main is not None else None
            found = kept[path] = (now, git.unlanded(Path(path), base) if base else None)
        return found[1]

    return asked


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
