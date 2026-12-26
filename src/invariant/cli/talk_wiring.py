"""What opening a conversation from the app asks of a project and of the Mac (ADR-045 I26D),
beside ``cli/main.py``, which hands the feature over: only the composition root may import it.
So this gives facts, and the feature has the words.

:class:`MacTalks` fills the port ``TalkDesk`` of ``oracle/newtalk``, an Adapter
(``patterns.rst#gof.adapter``). What would be opened is the ``Starter``'s to say, whom today's page
and the dashboard ask too; which model is bigger ``cli/model_choices``'; what is private in a text
``cli/note_wiring``'s; and what a program takes for a command its own talk seam's.
"""

from __future__ import annotations

import itertools
import sys
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core import home as user_home
from ..core.errors import StateError
from ..oracle import startsession
from ..oracle.scan import row_key
from ..oracle.startsession import Starter
from ..oracle.talk import KIND_MESSAGE, SessionTalk, current_host
from . import note_wiring, setting_wiring
from .model_choices import EntryChoices, Pick, Waiting, Weighed
from .run_wiring import Handed, HandedFiles, signed_runs, signs


@dataclass(frozen=True)
class Prepared:
    """A conversation as the command would open it now, out of the ``Starter``'s answer
    (``patterns.rst#domain.value-object``)."""

    name: str
    label: str
    taken: bool
    others: int
    unsaved: int | None
    command: str
    folder: str


def _unseen(letter: str) -> bool:
    """Whether nobody sees ``letter``: space, or a sign that only formats, such as U+FEFF,
    which a program may leave out before it looks at how a text begins."""
    return letter.isspace() or unicodedata.category(letter) == "Cf"


def _no_line(root: Path) -> Any:
    raise StateError(f"a new conversation asks nothing of the line of {root}")


class MacTalks:
    """The projects of this Mac as a new conversation needs them. ``home`` is Oracle's folder,
    where a first message waits in a private file while its command runs. ``can_start`` says
    whether the command starts the program of a project, and ``scanned`` is the machine's last
    scan, assessed."""

    def __init__(self, home: Path, *, starter: Starter, talk: SessionTalk,
                 can_start: Callable[[Path], bool],
                 scanned: Callable[[], dict[str, Any]]) -> None:
        self._files = HandedFiles(home, "conversation")
        self._starter = starter
        self._talk = talk
        self._can_start = can_start
        self._scanned = scanned
        self._choices = EntryChoices(_no_line)

    def opens(self, root: Path) -> bool:
        return self._can_start(root)

    def models(self, root: Path) -> Sequence[Pick]:
        return self._choices.models(root, Waiting())

    def weigh(self, root: Path, model: str | None) -> Weighed:
        return self._choices.weigh(root, Waiting(), (model, None))

    def starts(self, root: Path) -> bool:
        course = note_wiring.course(root)
        if course is None:
            raise StateError(f"the settings of {root} cannot be read")
        return course["starts"] or course["items_start"]

    def private(self, root: Path, text: str) -> tuple[str, ...]:
        return note_wiring.private(root, text)

    def takes(self, words: str) -> bool:
        """A stroke is the seam's to refuse only for some commands, since a message sent later
        may be one; a first message may not, and what begins with a dash is an option."""
        seen = "".join(itertools.dropwhile(_unseen, words))
        return (not seen.startswith(("-", "/"))
                and self._talk.refuses(KIND_MESSAGE, seen) is None)

    def prepared(self, project: str, label: str | None, words: str | None,
                 model: str | None) -> Prepared:
        found = self._starter.prepare_in(self._scanned(), project, label, words, model)
        free = startsession.session_name(found["project"]["name"], found["label"], set())
        facts = found["facts"]
        return Prepared(found["name"], found["label"], found["name"] != free,
                        facts["open_windows"], facts["uncommitted"], found["by_hand"], found["cwd"])

    def found(self, project: str, name: str) -> str | None:
        """Each row is looked at by the conversation its key opens, the one it is in now: a task
        that went on in another one still has the first among its own."""
        now = [{**one, "rows": [{**row, "hosts": [host] if (host := current_host(row)) else []}
                                for row in one.get("rows") or []]}
               for one in self._scanned().get("projects") or []]
        row = startsession.find_started({"projects": now}, project, name)
        return None if row is None else row_key(row)

    def hold(self, words: str) -> Handed:
        return self._files.hold(words)


def lent(home: Path, *, signing: Any, audit: Callable[[Mapping[str, Any]], None],
         clock: Callable[[], float], fresh: Callable[[], None], starter: Starter,
         talk: SessionTalk, can_start: Callable[[Path], bool],
         scanned: Callable[[], dict[str, Any]],
         root_of: Callable[[str], Path | None]) -> dict[str, Any]:
    """What ``oracle/newtalk`` is handed, by the names of its ``Lent``. ``signing`` is the page's
    ``SigningPage``, ``starter`` the one path a start is decided on, ``root_of`` the folder of a
    project's key, and ``fresh`` drops what was read of the machine."""
    return {
        "desk": MacTalks(home, starter=starter, talk=talk, can_start=can_start, scanned=scanned),
        "runs": signed_runs(signing, lambda argv, more: setting_wiring._start(argv, more), clock,
                            audit, variable=setting_wiring.RUN_ENV, named="conversation"),
        "signers": lambda: user_home.signers_of(user_home.load_user_config()),
        "sign": signs(signing), "command": (sys.executable, "-m", "invariant"),
        "root_of": root_of, "fresh": fresh, "most": startsession.MAX_PROMPT, "clock": clock}
