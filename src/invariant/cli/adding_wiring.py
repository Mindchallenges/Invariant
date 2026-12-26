"""What adding a task from the app asks of a project (ADR-045 I26C), beside ``cli/main.py``,
which hands the feature over: only the composition root may import it. So this gives facts, and
the feature has the words.

:class:`ProjectTasks` fills the port ``TaskDesk`` of ``oracle/adding``, an Adapter
(``patterns.rst#gof.adapter``). Which model is bigger and which route has fewer checkpoints is
``cli/model_choices``', and what is private in a text ``cli/note_wiring``'s.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from ..core import home as user_home
from ..core.errors import StateError
from ..core.queue import QUEUED, STARTED
from . import note_wiring, setting_wiring
from .model_choices import EntryChoices, Pick, Waiting, Weighed
from .run_wiring import Handed, HandedFiles, signed_runs, signs


class ProjectTasks:
    """The projects of this Mac as a new task needs them. ``home`` is Oracle's folder, where
    the words wait in a private file while their command runs, and ``queue_of`` the queue's use
    case for a project's folder."""

    def __init__(self, home: Path, queue_of: Callable[[Path], Any]) -> None:
        self._files = HandedFiles(home, "task")
        self._queue_of = queue_of
        choices = EntryChoices(queue_of)
        self._weigh = choices.weigh_all
        self._lists: Mapping[str, Callable[[Path], Sequence[Pick]]] = {
            "route": choices.routes,
            "model": lambda root: choices.models(root, Waiting()),
            "effort": lambda root: choices.efforts(root, Waiting())}

    def choices(self, root: Path, of: str) -> Sequence[Pick]:
        return self._lists[of](root)

    def weigh(self, root: Path, route: str | None, model: str | None,
              effort: str | None) -> Weighed:
        return self._weigh(root, route, model, effort)

    def starts(self, root: Path) -> bool:
        course = note_wiring.course(root)
        if course is None:
            raise StateError(f"the settings of {root} cannot be read")
        return course["starts"]

    def private(self, root: Path, words: str) -> tuple[str, ...]:
        return note_wiring.private(root, words)

    def there(self, root: Path, words: str) -> bool:
        """By the line as it stands on disk, which may be later than what was last read."""
        said = words.strip()
        return any(entry.state in (QUEUED, STARTED) and (entry.brief or "").strip() == said
                   for entry in self._queue_of(root).list().entries)

    def called(self, root: Path, words: str) -> str:
        return self._queue_of(root).called(words)

    def hold(self, words: str) -> Handed:
        return self._files.hold(words)


def lent(home: Path, *, signing: Any, audit: Callable[[Mapping[str, Any]], None],
         clock: Callable[[], float], fresh: Callable[[], None], queue_of: Callable[[Path], Any],
         root_of: Callable[[str], Path | None]) -> dict[str, Any]:
    """What ``oracle/adding`` is handed, by the names of its ``Lent``. ``signing`` is the page's
    ``SigningPage``, ``root_of`` the folder of a project's key, ``queue_of`` the queue's use
    case for a folder, and ``fresh`` drops what was read of the machine."""
    return {
        "desk": ProjectTasks(home, queue_of),
        "runs": signed_runs(signing, lambda argv, more: setting_wiring._start(argv, more), clock,
                            audit, variable=setting_wiring.RUN_ENV, named="task-added"),
        "signers": lambda: user_home.signers_of(user_home.load_user_config()),
        "sign": signs(signing), "command": (sys.executable, "-m", "invariant"),
        "root_of": root_of, "fresh": fresh}
