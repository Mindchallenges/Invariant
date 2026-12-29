"""Where questions are kept (ADR-045 D18, D22, I8).

``<invariant home>/questions/<id>/question.json`` holds a question and
``files/<SHA-256>.<ending>`` beside it what it shows and what was sent back.
The home is the machine's, as the signing requests' is: a question comes from
any project's worktree, is answered in one place, and outlives the window and
the worktree it was asked from. No project holds one, and none is committed.

**Its owner's alone.** Every directory is made 0700 and every file 0600, the
locks too: a question may say more of a project than anything committed.

**Whole or not at all.** A question is written beside its place with
everything it shows and then renamed into it, and a change replaces the record
in one step after the files it names. Each is on disk when the call returns,
the directory's own entry included, so "Kept" may be said then (D22).

**One lock a question,** ``locks/<id>.lock``: two answers at the same moment
are taken one after the other, and a question somebody holds keeps no other
waiting. :meth:`QuestionStore.change` is the only way to change one.

**A note that a phone has one open** lies beside them, ``open/<id>.json``: the
page writes it and the watcher, another process, reads it. It is no part of
the question, so it takes no lock, and it goes after a few minutes.

It decides nothing. What a step may do is ``core/questions``' and who may take
it ``domains/questions``'. A Repository
(``patterns.rst#enterprise.repository``).
"""

from __future__ import annotations

import os
import re
import shutil
import time
from collections.abc import Callable, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import onelook
from .errors import StateError, UsageError
from .home import invariant_home
from .questions import Question
from .store import JsonStore

#: The questions' directory under the invariant home.
QUESTIONS_DIR = "questions"

#: How long a step waits for a question somebody else holds. Every step under
#: the lock is a few small writes.
LOCK_SECONDS = 10.0

_PRIVATE_DIR = 0o700
_PRIVATE_FILE = 0o600
_ID = re.compile(r"[0-9a-f]{12}")
_SHA = re.compile(r"[0-9a-f]{64}")
_RECORD = "question.json"
_NEW = ".new-"
#: After this long, in seconds, a filing that did not finish never will.
_LEFT_BEHIND = 3600.0

_OPEN = "open"
#: A phone reads an open question every few seconds; that is noted this seldom.
_NOTED = 20.0
#: How long such a note is kept.
_NOTE_KEPT = 300.0

#: The ending of each type of file, and back. The type is what the content
#: was found to be, so a file's name can be trusted here and nowhere before.
_ENDINGS = {"png": "png", "jpeg": "jpg", "webp": "webp", "text": "txt"}
_TYPES = {ending: kind for kind, ending in _ENDINGS.items()}

#: The bytes to keep, by their SHA-256, each with its type.
Files = Mapping[str, tuple[str, bytes]]


class NoSuchQuestion(UsageError):
    """No question has this id: it never had one, or it is over and gone."""

    def __init__(self, question_id: Any) -> None:
        super().__init__(f"There is no question {question_id!r}.")


@dataclass(frozen=True)
class Shelf:
    """Every question there is, oldest first, and the ids of those that could
    not be read: one spoiled record hides no other."""

    questions: tuple[Question, ...]
    unreadable: tuple[str, ...]


class QuestionStore(JsonStore):
    """The questions of this machine, one directory each."""

    def __init__(self, root: Path) -> None:
        super().__init__(root, mode=_PRIVATE_FILE)

    # -- reading ---------------------------------------------------------------------

    def get(self, question_id: str) -> Question:
        """The question, or :class:`NoSuchQuestion`; :class:`StateError` for a
        record that cannot be read."""
        raw = self.read(f"{_known(question_id)}/{_RECORD}")
        if raw is None:
            raise NoSuchQuestion(question_id)
        return Question.from_dict(raw)

    def shelf(self) -> Shelf:
        """Looked through once in a look that only shows something (``core/onelook``): the first
        screen alone asks for it seven times."""
        return onelook.once(("the questions", str(self.root)), self._shelf)

    def _shelf(self) -> Shelf:
        try:
            ids = sorted(p.name for p in self.root.iterdir() if _ID.fullmatch(p.name))
        except FileNotFoundError:
            ids = []
        except OSError as exc:
            raise StateError(f"cannot read the questions: {exc}") from exc
        found, unreadable = [], []
        for one in ids:
            try:
                found.append(self.get(one))
            except NoSuchQuestion:
                continue                                   # it went while this was read
            except StateError:
                unreadable.append(one)
        return Shelf(tuple(sorted(found, key=_order)), tuple(unreadable))

    def file_path(self, question_id: str, sha: str) -> Path | None:
        """Where a file of the question is, or ``None``. Both names are held to
        their form first, so an address can lead nowhere else."""
        if not _is(_ID, question_id) or not _is(_SHA, sha):
            return None
        directory = self.root / question_id / "files"
        return next((path for ending in _TYPES
                     if (path := directory / f"{sha}.{ending}").is_file()), None)

    def file(self, question_id: str, sha: str) -> tuple[str, bytes] | None:
        """A file's type and its bytes, or ``None``."""
        path = self.file_path(question_id, sha)
        if path is None:
            return None
        try:
            return _TYPES[path.suffix[1:]], path.read_bytes()
        except OSError as exc:
            raise StateError(f"cannot read a file of question {question_id}: {exc}") from exc

    def looked(self, question_id: str) -> float | None:
        """When a phone last had the question open, or ``None``."""
        try:
            at = self.read(self._note(question_id)).get("at")
        except (StateError, AttributeError):
            return None                                    # a note, and nothing hangs on it
        return float(at) if isinstance(at, (int, float)) else None

    @staticmethod
    def _note(question_id: str) -> str:
        return f"{_OPEN}/{_known(question_id)}.json"

    # -- writing ---------------------------------------------------------------------

    def look(self, question_id: str, now: float) -> None:
        """Note that a phone has the question open."""
        last = self.looked(question_id)
        if last is None or not 0 <= now - last < _NOTED:
            self._private(self.root, self.root / _OPEN)
            self.write(self._note(question_id), {"at": now})

    def ensure_root(self) -> None:
        self._private(self.root, self.root / "locks")

    def write(self, rel: str, data: Any) -> None:
        super().write(rel, data)
        try:
            _settle(self._path(rel).parent)
        except OSError as exc:
            raise StateError(f"cannot say that {rel} is kept: {exc}") from exc

    @contextmanager
    def lock(self, rel: str, timeout: float | None = None):
        self.ensure_root()
        path = self._path(f"locks/{Path(rel).stem}.lock")
        try:
            os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, _PRIVATE_FILE))
        except OSError as exc:
            raise StateError(f"cannot make the lock for {rel}: {exc}") from exc
        with super().lock(rel, LOCK_SECONDS if timeout is None else timeout):
            yield

    def create(self, question: Question, files: Files) -> None:
        """Keep a new question with everything it shows, or nothing of it."""
        place = self.root / _known(question.id)
        self.ensure_root()
        new = self.root / f"{_NEW}{question.id}"
        try:
            self._private(new)
            self._put(new, files)
            self.write(f"{new.name}/{_RECORD}", question.to_dict())
            # A directory is renamed onto an empty one alone, so an id that is
            # taken is refused here and not written over.
            os.rename(new, place)
            _settle(self.root)
        except OSError as exc:
            raise StateError(f"cannot keep the question: {exc}") from exc
        finally:
            shutil.rmtree(new, ignore_errors=True)

    def change(self, question_id: str, step: Callable[[Question], Question | None],
               *, files: Files | None = None) -> Question | None:
        """``step`` applied to the question under its lock, and written.

        What ``step`` raises is raised, and ``None`` from it changes nothing;
        either way nothing is written. ``files`` are kept before the record
        that names them.
        """
        if not (self.root / _known(question_id)).is_dir():
            raise NoSuchQuestion(question_id)              # and no lock is left for it
        with self.lock(question_id):
            changed = step(self.get(question_id))
            if changed is None:
                return None
            self._put(self.root / question_id, files or {})
            self.write(f"{question_id}/{_RECORD}", changed.to_dict())
            return changed

    def remove(self, question_id: str) -> None:
        """The question and everything it holds, gone; so is its lock, whose
        id no other question will have."""
        with self.lock(_known(question_id)):
            place, gone = self.root / question_id, self.root / f"{_NEW}{question_id}"
            try:
                if place.exists():
                    # Out of sight in one step, so nobody reads half of it.
                    os.rename(place, gone)
                    shutil.rmtree(gone)
                self._path(self._note(question_id)).unlink(missing_ok=True)
                self._path(f"locks/{question_id}.lock").unlink(missing_ok=True)
            except OSError as exc:
                raise StateError(f"cannot delete question {question_id}: {exc}") from exc

    def sweep(self) -> None:
        """Clear away what a filing or a removal that was killed left behind,
        and the notes nobody needs any more."""
        for note in (self.root / _OPEN).glob("*.json"):
            with suppress(OSError):
                if time.time() - note.stat().st_mtime > _NOTE_KEPT:
                    note.unlink()
        for left in self.root.glob(f"{_NEW}*"):
            with suppress(OSError):
                if time.time() - left.stat().st_mtime > _LEFT_BEHIND:
                    shutil.rmtree(left)

    def _put(self, directory: Path, files: Files) -> None:
        """Write ``files`` into the question at ``directory``. A file is named
        by its content, so one that is there already is the same."""
        if not files:
            return
        inside = directory / "files"
        try:
            self._private(inside)
            for sha, (kind, data) in files.items():
                path = inside / f"{sha}.{_ENDINGS[kind]}"
                tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
                tmp.unlink(missing_ok=True)
                fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             _PRIVATE_FILE)
                with os.fdopen(fd, "wb") as handle:
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(tmp, path)
            _settle(inside)
            _settle(directory)
        except OSError as exc:
            raise StateError(f"cannot keep what the question shows: {exc}") from exc

    @staticmethod
    def _private(*directories: Path) -> None:
        try:
            for directory in directories:
                directory.mkdir(mode=_PRIVATE_DIR, parents=True, exist_ok=True)
                if directory.stat().st_mode & 0o077:
                    os.chmod(directory, _PRIVATE_DIR)
        except OSError as exc:
            raise StateError(f"cannot make {directory}: {exc}") from exc


def question_store(env: Mapping[str, str] | None = None) -> QuestionStore:
    """The questions under the one resolution of the invariant home."""
    return QuestionStore(invariant_home(env) / QUESTIONS_DIR)


def _order(question: Question) -> tuple[float, int, str]:
    """By when it was filed, and among those filed together by its place
    ("10 of 12" after "2 of 12")."""
    number = question.place.split(" ")[0]
    return question.filed, int(number) if number.isdecimal() else 0, question.id


def _is(form: re.Pattern[str], value: Any) -> bool:
    return isinstance(value, str) and form.fullmatch(value) is not None


def _known(question_id: Any) -> str:
    if not _is(_ID, question_id):
        raise NoSuchQuestion(question_id)
    return question_id


def _settle(directory: Path) -> None:
    """Have ``directory``'s own entries on disk: a rename is there after a
    power cut only once the directory that holds it was written too."""
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
