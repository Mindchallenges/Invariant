"""What stayed behind: tasks whose conversation is closed, tasks that have landed, and the
conversations and folders that outlived their task (ADR-045 I26, I26B, ruling 47). Part of the
feature ``oracle-sessions``, whose schema file ``sessions`` holds, so it has a route and no
``FEATURE``. Every action here runs over the host's own routes, by its key."""

from __future__ import annotations

from dataclasses import dataclass

from .core import Route
from .shared import Action, Detail, Opens


@dataclass(frozen=True)
class LeftTask:
    """A task that nothing on the first screen leads to: its conversation is not open, or it
    has landed. ``says`` is how it stands and ``opens`` its own screen. ``action`` is what can
    be done with it, whose key is the task's as on that screen; null where ``says`` has why not."""

    key: str
    project: str
    name: str
    tint: int
    title: str
    says: str
    opens: Opens
    action: Action | None


@dataclass(frozen=True)
class LeftConversation:
    """A conversation without a task. ``says`` is how it stands and ``last`` the sentence of
    what its agent said last, or null. ``opens`` shows it while it is open, else null.
    ``action`` is what can be done with it, null where ``says`` has why not."""

    key: str
    project: str
    name: str
    tint: int
    title: str
    says: str
    last: str | None
    opens: Opens | None
    action: Action | None


@dataclass(frozen=True)
class LeftFolder:
    """A folder no task uses, and whether everything in it has landed."""

    key: str
    project: str
    name: str
    tint: int
    title: str
    says: str


@dataclass(frozen=True)
class Leftovers:
    """All of them. ``says`` is the first line, whatever could be read, and ``unread`` which
    projects could not be, or null. ``shown`` of each list are drawn and the rest stand behind
    its ``more``, which is null where there is no rest. ``how`` is how each kind goes, or null
    where nothing is left."""

    says: str
    unread: str | None
    shown: int
    closed: tuple[LeftTask, ...]
    more_closed: str | None
    landed: tuple[LeftTask, ...]
    more_landed: str | None
    conversations: tuple[LeftConversation, ...]
    more_conversations: str | None
    folders: tuple[LeftFolder, ...]
    more_folders: str | None
    how: str | None
    technical: tuple[Detail, ...]


GET_LEFTOVERS = Route("GET", "/leftovers", answer=Leftovers)
