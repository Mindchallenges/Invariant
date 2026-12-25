"""What is wrong with the Mac or with a project, and with no task (ADR-045 I14).

The host's own contribution to the first screen, there whichever features are:
Oracle is older than what is installed, or a project or a task's record cannot be
read. Nothing of it can be put right from a phone but by looking, so a card says
where. Pure over the reads and the scan's own word on itself: no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from . import slots
from .callreads import UNREAD
from .contract.shared import Action, Card, Opens
from .panel import ORACLE_ROW
from .reads import Reads

#: The contribution's id. It has no screen and no plug-in of the app.
FEATURE = "host"

OLDER = "Oracle is older than what is installed on this Mac."
#: What cannot be read, by the cause of its signal.
_UNREAD = {"record": "A task of {project} cannot be read on the Mac."}
_PROJECT = "{project} cannot be read on the Mac."


class HostCards:
    """The cards. ``document`` is the scan's document the reads were made of."""

    def __init__(self, document: Callable[[], Mapping[str, Any]]) -> None:
        self._document = document

    def contribution(self) -> slots.Contribution:
        return slots.Contribution(FEATURE, cards=self.cards)

    def cards(self, reads: Reads) -> Iterable[Card]:
        found = []
        if (self._document().get("oracle") or {}).get("skew"):
            found.append(Card(
                f"{slots.MACHINE}|host:older", "problem", None, None, None, OLDER, None, None,
                Action("today", "Look at it", None, Opens("today", "detail", {"key": ORACLE_ROW}),
                       None), None, None, ()))
        for call in reads.calls:
            project = reads.project(call.project)
            if call.kind != UNREAD or project is None:
                continue
            cause = next((sign.cause for sign in call.causes), "")
            found.append(Card(
                f"{call.key}|host:{cause}", "problem", project.key, project.name, project.tint,
                _UNREAD.get(cause, _PROJECT).format(project=project.name), None, None, None,
                slots.ELSEWHERE, call.session, ()))
        return found
