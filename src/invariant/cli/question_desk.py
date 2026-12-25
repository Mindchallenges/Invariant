"""Puts the questions of agents together for each place they are asked, shown,
answered and looked after at (ADR-045 I8).

``domains/questions.Questions`` names no file, no host and no page: what it
needs is handed in. Here it is, once for ``invariant ask``, the web agent and
the watcher, so that the three cannot disagree on what a secret is, which
settings a project has, or what counts as typed by a person. What only one of
them has (a paired device's word, a terminal to type into) it adds itself.

Everything here is Dependency Injection
(``patterns.rst#enterprise.dependency-injection``) but :class:`HeardInWindow`,
the window's Strategy (``patterns.rst#gof.strategy``), and
:class:`ProjectSettings`, which is a cache.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from ..core import questions as core
from ..core.dialogs import shown
from ..core.errors import InvariantError, StateError
from ..core.manifest import Manifest
from ..core.privacy import PrivacyScanner
from ..core.questions import (
    DIALOG,
    OPEN,
    PUT_OFF,
    WAITING,
    WINDOW,
    Question,
    QuestionSettings,
)
from ..core.questionstore import QuestionStore, question_store
from ..core.store import JsonStore
from ..domains.questions import (
    PairedDevice,
    Questions,
    TappedInDialog,
    TypedInWindow,
    Witness,
)

#: The feature of the app that shows a question; a build without it shows none.
FEATURE = "oracle-questions"
#: How long a project's settings are taken as they were, in seconds.
SETTINGS_SECONDS = 30.0

_SECRETS = PrivacyScanner(patterns=["tokens"])


# -- what a question may not hold, and what its project says of it -------------------------


def secrets_in(text: str) -> list[str]:
    """What no kept text may hold, in words (D22). A question may name a time, a
    person or a place: it stays on the Mac and the user's own devices. A key
    or a token is refused wherever it is kept."""
    return ["a key or a token"] if any(_SECRETS.scan_text(text)) else []


#: The settings that say something by being null.
_NULL_SAYS = frozenset({"voice_after", "voice_hours"})


def settings_of(manifest: Any) -> QuestionSettings:
    """``oracle.questions`` as the steps read it; what is not said there has the
    steps' own default. Where null says something itself, it is taken: never
    asked aloud, or at any hour."""
    said = manifest.get("oracle.questions") or {}
    found = {name: said[name] for name in QuestionSettings.__dataclass_fields__
             if name in said and (said[name] is not None or name in _NULL_SAYS)}
    if found.get("voice_hours") is not None:
        found["voice_hours"] = tuple(found["voice_hours"])
    return QuestionSettings(**found)


class ProjectSettings:
    """Each project's settings by its key, kept for :data:`SETTINGS_SECONDS`: the
    watcher asks for every question at every tick. A project that is not
    registered, or whose settings cannot be read, has the defaults, so that
    its questions are shown all the same."""

    def __init__(self, root_of: Callable[[str], str],
                 monotonic: Callable[[], float] = time.monotonic) -> None:
        self._root_of = root_of
        self._monotonic = monotonic
        self._held: dict[str, tuple[QuestionSettings, float]] = {}

    def __call__(self, project: str) -> QuestionSettings:
        now, held = self._monotonic(), self._held.get(project)
        if held is None or now - held[1] >= SETTINGS_SECONDS:
            try:
                found = settings_of(Manifest.locate(Path(self._root_of(project))))
            except (InvariantError, OSError):
                found = QuestionSettings()
            held = self._held[project] = (found, now)
        return held[0]


# -- what a person typed ---------------------------------------------------------------------


class HeardInWindow:
    """The words a window heard, by the prompt hook's record (``oracle/attention``).

    ``digest`` is the host's own fingerprint of a prompt and ``typed`` says
    whether the oracle typed a line itself. The windows asked are the one the
    question was filed from and those its session has been opened in since: the
    first is gone when a session was reopened.
    """

    def __init__(self, digest: Callable[[str], str], typed: Callable[[str], bool]) -> None:
        self.digest = digest
        self.typed = typed

    def heard(self, question: Question, words: str) -> float | None:
        from ..oracle.attention import AttentionStore

        said, times = self.digest(words), []
        if self.typed(words):
            return None
        store = JsonStore(Path(question.project))
        attention = AttentionStore(store)
        for host in self._windows(store, question):
            try:
                record = attention.read(host)
            except (StateError, ValueError):
                continue                                # one record hides no other
            for one in (record.heard if record is not None else None) or ():
                if isinstance(one, Mapping) and one.get("hash") == said:
                    times.append(_seconds(one.get("at")))
        return max((at for at in times if at is not None), default=None)

    @staticmethod
    def _windows(store: JsonStore, question: Question) -> list[str]:
        try:
            session = store.read(f"sessions/{question.session}.json") or {}
        except StateError:
            session = {}
        hosts = [question.host, session.get("host_session_id"), *(session.get("hosts") or ())]
        return list(dict.fromkeys(one for one in hosts if isinstance(one, str) and one))


def _seconds(at: Any) -> float | None:
    try:
        return datetime.fromisoformat(at).timestamp()
    except (TypeError, ValueError):
        return None


# -- the use case, put together ----------------------------------------------------------------


def steps(*, words: HeardInWindow, settings: Callable[[str], QuestionSettings],
          audit: Callable[[Mapping[str, Any]], None],
          paired: Callable[[str], bool] | None = None,
          store: QuestionStore | None = None) -> Questions:
    """The use case for one of its places. ``paired`` is given by the web agent
    alone: nowhere else is a device's word to be had."""
    from ..oracle.scan import pid_exists

    witnesses: dict[str, Witness] = {WINDOW: TypedInWindow(words), DIALOG: TappedInDialog()}
    if paired is not None:
        witnesses |= {core.ORACLE: PairedDevice(paired), core.VOICE: PairedDevice(paired)}
    return Questions(store or question_store(), scan=secrets_in, settings=settings, audit=audit,
                     witnesses=witnesses, alive=pid_exists)


def shown_on_the_page(devices: Callable[[], Iterable[Any]]) -> bool:
    """Whether a paired device can open a question whole: one is paired, and the
    app that is built here has the feature."""
    from ..oracle.appfiles import FOLDER, RECORD

    try:
        built = json.loads((FOLDER / RECORD).read_text(encoding="utf-8")).get("plugins") or ()
        return FEATURE in built and any(True for _ in devices())
    except (OSError, ValueError, AttributeError, InvariantError):
        return False


def filed_questions(plugins: Collection[str], store: QuestionStore | None = None,
                    ) -> dict[tuple[str, str], list[dict[str, str | None]]]:
    """What each session waits on, by its project's key and its id, for today's page:
    each question's ``text`` and where the app ``opens`` it, those put off last.
    ``plugins`` are the served app's; without the feature a question opens nowhere."""
    from ..oracle.questionstep import address

    held = (store or question_store()).shelf().questions
    found: dict[tuple[str, str], list[dict[str, str | None]]] = {}
    for state in (OPEN, PUT_OFF):
        for one in held:
            if one.state == state:
                found.setdefault((one.project, one.session), []).append(
                    {"text": one.question,
                     "opens": address(one.id) if FEATURE in plugins else None})
    return found


def waiting_counts(store: QuestionStore | None = None) -> dict[tuple[str, str], int]:
    """How many questions each session waits on, by its project's key and its id."""
    return dict(Counter((one.project, one.session)
                        for one in (store or question_store()).shelf().questions
                        if one.state in WAITING))


def dialogs_shown(store: QuestionStore | None = None) -> dict[tuple[str, str], str]:
    """How what each window's dialog asks stands (``core/dialogs.shown``), for the scan."""
    return shown((store or question_store()).shelf().questions)


def asks_now(project: str, session: str) -> bool:
    """Whether ``session`` waits on a question it filed. No, where they cannot be read:
    its own report still says that it asks."""
    try:
        return bool(waiting_counts().get((project, session)))
    except (InvariantError, OSError):
        return False


def standing_lines(project: str, session: str, store: QuestionStore | None = None) -> list[str]:
    """A line for each question ``session`` still has to do with, for its agent;
    none where they cannot be read, since nothing an agent is told first may
    stop it."""
    try:
        return list(core.standing(
            one for one in (store or question_store()).shelf().questions
            if (one.project, one.session) == (project, session)))
    except (InvariantError, OSError):
        return []


# -- what `invariant ask` is handed --------------------------------------------------------------


def window_form(question: Question, *, shown: bool, where: str,
                path_of: Callable[[str, str], str]) -> str:
    """A question as its window shows it: in short while the page has the whole."""
    if shown:
        return core.short(question, where=where)
    return core.whole(question, lambda sha: path_of(question.id, sha))


def path_in(store: QuestionStore) -> Callable[[str, str], str]:
    return lambda question, sha: str(store.file_path(question, sha) or "")
