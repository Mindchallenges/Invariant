"""Where a screen of the app is, for whoever leads there from outside it (ADR-045 I14).

A notice opens a screen of the app by its address, and this is the one place that
knows how one is written. **Nothing leads to a screen that is not there:** the app
may not be built, or built without the feature the screen belongs to, and then the
address is the front's. Which screens there are is told by the command line, which
puts the features together; none is known here by its feature.

:func:`screen` writes one, for whoever has asked already whether the screen is there.
Functions and one question before them, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from urllib.parse import urlencode

from .titles import session_stop

FRONT = "/"
_APP = "/app"


def screen(name: str, /, **query: str) -> str:
    """The address of the app's screen ``name``, told ``query``, whether or not it is there."""
    asked = f"?{urlencode(query)}" if query else ""
    return f"{_APP}/{name}/{asked}"


class Addresses:
    """The addresses of the screens ``screens`` names, asked anew for each, since an
    app may be built while the watcher is at work."""

    def __init__(self, screens: Callable[[], Collection[str]]) -> None:
        self._screens = screens

    def of(self, name: str, /, **query: str) -> str:
        """Where the screen ``name`` is, told ``query``; the front where it is not there."""
        if name not in self._screens():
            return FRONT
        return screen(name, **query)

    def task(self, project: str, session: str) -> str:
        """The screen of the task a session is of, whether or not it has an entry."""
        return self.of("task", key=session_stop(project, session))

    def conversation(self, of: str) -> str:
        """The screen of a conversation, by its row's key, whether or not a task has it."""
        return self.of("conversation", of=of)

    def project(self, key: str) -> str:
        return self.of("project", project=key)
