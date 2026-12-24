"""Who holds which file, and who lands after whom, while a project's tasks run side by side
(ADR-046 D13, D14, D15, D22).

The record is ``sharing.json`` in the project's shared state root. It is there while a batch
is on and at no other time::

    {"version": 1, "next": 2,
     "batch": {"since", "folder", "common": [...], "strict": [...]},
     "tasks": {"Q5": {"name", "session", "entry", "parts", "place", "since"[, "looking"]
                      [, "put_back"]}},
     "files": {"src/a.py": "Q5"},
     "after": [["Q7", "Q5"]],
     "kept":  {"Q9": {"name", "parts", "place"}},
     "patches": {"P1": {"asker", "holder", "files", "tests", "why", "state", ...}}}

A task is named by its queue entry, or by its session where somebody started it by hand.
Files are written from the project's folder. ``parts`` that are ``None`` are parts nobody
has said yet: such a task looks first (``looking``) or runs by itself.

:class:`Sharing` judges the record and changes it in memory. It takes no lock and writes
nothing: ``domains/sharing`` does both. What the two sides of a patch are told is worded in
``domains/telling``. Whether a session has landed, ended or waits is handed in as
:class:`Sign`, and a task that is over is taken out before anybody asks.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from .errors import StateError, UsageError
from .machines import LANDED_STATES
from .parts import Common, common_file, covers_file, overlap, same_name
from .store import JsonStore, PreservesUnknownKeys

#: The record, in the project's shared state root, and the folder its patches are kept in.
RECORD = "sharing.json"
PATCHES = "sharing"
#: The largest patch that travels.
MAX_PATCH_BYTES = 400 * 1024
#: A look that has not answered after this long is not waited for any longer (D22).
LATE_SECONDS = 15 * 60
#: A place in the walk of a batch (I8): its own entries stand at their place on the queue,
#: then comes what one of them needs that cannot run yet, then the tasks that came from the
#: backlog by themselves. Something is kept only from what stands behind it.
NEEDED_PLACE = 1_000_000
BACKLOG_PLACE = 2_000_000
#: How long a patch that is being put in is neither sent again nor withdrawn.
CLAIM_SECONDS = 60

ASKED, OFFERED, APPLIED = "asked", "offered", "applied"
LANDED, DECLINED, WITHDRAWN = "landed", "declined", "withdrawn"
#: The moves of a patch: the drawing of D14 and none beside it.
MOVES: Mapping[str, frozenset[str]] = {
    ASKED: frozenset({OFFERED, WITHDRAWN, DECLINED}),
    OFFERED: frozenset({OFFERED, APPLIED, DECLINED, WITHDRAWN}),
    APPLIED: frozenset({LANDED, DECLINED}),
}

#: What a look comes to (D22).
KEEP, PUT_BACK, ALONE, NOT_YET = "keep", "put back", "by itself", "not yet"
#: What an edit of a file comes to.
OWN, COMMON_FILE, FOR_IT, HELD = "own", "common", "asked", "held"

ALREADY_LANDING = "already landing"

#: What is said of a task that asks the user.
ASKS_YOU = "waits for you"
#: The reports with which a session waits: it cannot go on by itself. Each in words.
WAITING_REPORTS = {"needs-user": ASKS_YOU, "stuck": "is stuck", "blocked": "is stuck"}


@dataclass(frozen=True)
class Sign:
    """What can be said of the session a task runs in (a value)."""

    landed: bool = False
    ended: bool = False
    #: Why nobody waits for its answer, in words: it asks the user, is stuck, or has lost
    #: its window. Empty while it works.
    waits: str = ""


def sign_of(raw: Mapping[str, Any] | None) -> Sign:
    """The :class:`Sign` a session's own record gives. No record is a session that ended;
    one that was merged and abandoned afterwards has landed."""
    if not raw:
        return Sign(ended=True)
    state = raw.get("state")
    merged = any(isinstance(row, Mapping) and row.get("to") == "merged"
                 for row in raw.get("history") or ())
    if state in LANDED_STATES or (state == "abandoned" and merged):
        return Sign(landed=True)
    if state == "abandoned":
        return Sign(ended=True)
    reports = raw.get("reports") or ()
    last = reports[-1] if reports and isinstance(reports[-1], Mapping) else {}
    return Sign(waits=WAITING_REPORTS.get(str(last.get("outcome")), ""))


@dataclass(frozen=True)
class Task(PreservesUnknownKeys):
    """One running task, or the parts kept for an entry that does not run (a value)."""

    name: str = ""
    session: str | None = None
    entry: str | None = None
    #: What it changes, or ``None`` while nobody has said it.
    parts: tuple[str, ...] | None = ()
    #: Its place on the queue when it was noted.
    place: float | None = None
    since: float = 0.0
    looking: bool = False
    #: Its look ended with "put back": it holds nothing until its session is over.
    put_back: bool = False
    #: The key it is kept under; not written.
    key: str = ""
    _extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        body = super().to_dict()
        body.pop("key")
        body["parts"] = list(self.parts) if self.parts is not None else None
        return {k: v for k, v in body.items() if v is not False}

    @property
    def runs(self) -> bool:
        """Whether it holds what it said: it neither looks nor was put back."""
        return not self.looking and not self.put_back

    @property
    def by_itself(self) -> bool:
        """Whether it runs without having said its files."""
        return self.runs and self.parts is None

    @property
    def fills(self) -> bool:
        """Whether it came from the backlog by itself, to fill a free place (D22)."""
        return self.place is not None and self.place >= BACKLOG_PLACE


@dataclass
class Patch(PreservesUnknownKeys):
    """A change one task needs in a file another holds, from asked to landed (D14)."""

    asker: str
    holder: str
    files: list[str]
    why: str
    #: The names of both, for when one of them is over.
    asker_name: str = ""
    holder_name: str = ""
    at: float = 0.0
    state: str = ASKED
    tests: list[str] = field(default_factory=list)
    #: How often it was sent.
    version: int = 0
    #: Why it was declined.
    reason: str | None = None
    adapted: bool = False
    #: The holder took the file over, and invariant asked in the asker's name (D15).
    taken_over: bool = False
    #: Every task is judged by its files, so no change to them is sent: the asker lands its
    #: own, after the holder.
    stays: bool = False
    #: The sender's last test run when it sent it.
    run: dict[str, Any] | None = None
    #: When the holder began to put it in, while it does.
    applying: float | None = None
    #: How many test runs the holder had made when it took it.
    runs_before: int = 0
    #: What each side was told last, and what was typed into its window.
    told: dict[str, str] = field(default_factory=dict)
    typed: dict[str, str] = field(default_factory=dict)
    #: The key it is kept under; not written.
    id: str = ""
    _extra: dict[str, Any] = field(default_factory=dict)

    @property
    def open(self) -> bool:
        return self.state in (ASKED, OFFERED)

    @property
    def travels(self) -> tuple[str, ...]:
        """The files it may touch: those asked for and the tests named."""
        return (*self.files, *self.tests)

    def move(self, to: str) -> None:
        if to not in MOVES.get(self.state, frozenset()):
            raise UsageError(f"{self.id} is {self.state}: it cannot be {to} any more"
                             if self.state != ASKED else
                             f"{self.id} is only asked for, and no change was sent yet")
        self.state = to


@dataclass(frozen=True)
class Taken:
    """A part that is not free, and whose it is (a value)."""

    part: str
    by: str
    #: Kept for an entry above that waits for it, not held by a running task.
    kept: bool = False
    #: In place of the usual words, where it is about a task that runs by itself.
    said: str = ""
    #: What that task waits for itself, as :class:`Sign` words it; empty while it works.
    waits: str = ""

    def words(self) -> str:
        if self.said:
            return self.said
        if self.kept:
            return f"{self.part} is kept for {self.by}, which stands above"
        return f"{self.part} is being changed by {self.by}"

    def to_dict(self) -> dict[str, Any]:
        return {"part": self.part, "by": self.by, "kept": self.kept}


@dataclass(frozen=True)
class TakenUp:
    """A live session somebody started by hand for an entry that is still queued (a value)."""

    session: str
    name: str
    #: Its window is gone, or it never had one: nobody is known to work in it.
    gone: bool = False


@dataclass(frozen=True)
class Reached:
    """What an edit of one file comes to (a value)."""

    kind: str
    path: str = ""
    holder: Task | None = None

    @property
    def refused(self) -> bool:
        return self.kind == HELD


@dataclass(frozen=True)
class Asked:
    """What asking for some files came to: a need per holder, and what is said of the
    files that need none (a value)."""

    patches: tuple[Patch, ...] = ()
    told: tuple[str, ...] = ()


@dataclass(frozen=True)
class Answer:
    """What saying its files comes to for a task (a value)."""

    kind: str
    parts: tuple[str, ...] | None = None
    taken: tuple[Taken, ...] = ()
    #: The looks above that still have to answer.
    waits_for: tuple[str, ...] = ()


#: Said of a task that runs by itself, or waits to: nothing beside it is free.
_EVERYTHING = "every file"


class Sharing:
    """One project's record, judged and changed in memory."""

    def __init__(self, raw: Mapping[str, Any]) -> None:
        self._raw = dict(raw)
        try:
            batch = raw["batch"]
            self.since = float(batch["since"])
            self.folder = str(batch.get("folder") or "")
            self.common = Common(tuple(batch.get("common") or ()),
                                 tuple(batch.get("strict") or ()))
            self.tasks = {k: _task(k, v) for k, v in raw["tasks"].items()}
            self.kept = {k: _task(k, v) for k, v in raw["kept"].items()}
            self.files = {str(k): str(v) for k, v in raw["files"].items()}
            self.after = [(str(later), str(earlier)) for later, earlier in raw["after"]]
            self.patches = {k: _patch(k, v) for k, v in raw["patches"].items()}
            self.next = int(raw["next"])
        except (AttributeError, KeyError, TypeError, ValueError):
            raise StateError(
                f"{RECORD} in the project's state root says which task holds which file, and "
                f"it is not whole. Look at it; without it nobody knows what is shared"
            ) from None
        #: What can be said of a task's session now; nothing until somebody says it.
        self.signs: dict[str, Sign] = {}

    @classmethod
    def begun(cls, now: float, folder: str = "", common: Common | None = None) -> Sharing:
        """The record of a batch that has just been switched on."""
        common = common or Common()
        return cls({"version": 1, "next": 1, "tasks": {}, "kept": {}, "files": {}, "after": [],
                    "patches": {}, "batch": {"since": now, "folder": folder,
                                             "common": list(common.files),
                                             "strict": list(common.strict)}})

    def to_dict(self) -> dict[str, Any]:
        batch = {**self._raw["batch"], "since": self.since, "folder": self.folder,
                 "common": list(self.common.files), "strict": list(self.common.strict)}
        return {
            **self._raw, "version": 1, "next": self.next, "batch": batch,
            "tasks": {k: t.to_dict() for k, t in self.tasks.items()},
            "kept": {k: t.to_dict() for k, t in self.kept.items()},
            "files": dict(self.files), "after": [list(link) for link in self.after],
            "patches": {k: _patch_record(p) for k, p in self.patches.items()},
        }

    def settle(self, sign: Callable[[str], Sign]) -> Sharing:
        """Take out the tasks whose session is over, as ``sign`` has it, and keep what it
        says of the others."""
        for key, task in list(self.tasks.items()):
            if task.session is None:
                continue
            self.signs[key] = found = sign(task.session)
            if found.landed or found.ended:
                self.over(key, landed=found.landed)
        return self

    # -- names ---------------------------------------------------------------------------

    def in_repo(self, name: str) -> str:
        """``name``, written from the project's folder, as the repository has it."""
        return f"{self.folder}/{name}" if self.folder else name

    def inside(self, repo_name: str) -> str | None:
        """A file of the repository as the project names it; ``None`` for one outside it."""
        if not self.folder:
            return repo_name
        name = repo_name.removeprefix(f"{self.folder}/")
        return name if name != repo_name else None

    def name_in(self, worktree: str | Path, target: Path) -> str | None:
        """The project's name for ``target`` in ``worktree``, links on the way followed;
        ``None`` for what does not lie in it."""
        tree = Path(worktree) / self.folder
        try:
            return (tree / target).resolve().relative_to(tree.resolve()).as_posix()
        except (OSError, ValueError):
            return None

    # -- the tasks ---------------------------------------------------------------------

    def task_of(self, session: str | None) -> Task | None:
        """The task session ``session`` runs, if it is known here."""
        return next((t for t in self.tasks.values() if session and t.session == session), None)

    def joined(self, session: str, name: str, now: float) -> Task:
        """The task of a session started by hand, noted when it is first heard of."""
        return self.task_of(session) or self._put(
            session, Task(name=name, session=session, since=now))

    def start(self, key: str, *, name: str, parts: Sequence[str] | None, place: float | None,
              looking: bool, now: float, running: bool = False) -> Task:
        """Note a task of the queue with its parts, or refuse it with what is in the way.
        One that is ``running`` when the batch begins is taken in as it is."""
        if not looking and not running:
            taken = self.taken(key, parts, place)
            if taken:
                raise UsageError(f"{name} cannot start now: "
                                 + "; ".join(t.words() for t in taken))
        self.kept.pop(key, None)
        return self._put(key, Task(
            name=name, entry=key, parts=tuple(parts) if parts is not None else None,
            place=place, looking=looking, since=now))

    def bound(self, key: str, session: str) -> None:
        """The session that took up task ``key``. What it did before under its own name
        goes with it, but for a link that would close a circle: others may have asked for
        the parts of ``key`` while nobody knew that the two are one."""
        task = self.tasks.get(key)
        if task is None or task.session == session:
            return
        self.tasks[key] = replace(task, session=session)
        before = next((t for t in self.tasks.values()
                       if t.session == session and t.key != key), None)
        if before is None:
            return
        del self.tasks[before.key]
        self.files = {f: key if k == before.key else k for f, k in self.files.items()}
        for patch in self.patches.values():
            patch.asker = key if patch.asker == before.key else patch.asker
            patch.holder = key if patch.holder == before.key else patch.holder
            if patch.asker == patch.holder and patch.open:
                patch.move(WITHDRAWN)
        links, self.after = self.after, []
        # The links of the others first: those stand as they were.
        for later, earlier in sorted(links, key=lambda link: before.key in link):
            self._link(key if later == before.key else later,
                       key if earlier == before.key else earlier)
        self._drop_idle_links()

    def keep(self, kept: Mapping[str, Task]) -> None:
        """The parts kept for the entries that were passed over: all of them."""
        self.kept = {key: replace(task, key=key) for key, task in kept.items()}

    def only_kept(self, entries: Iterable[str]) -> None:
        """Let go what is kept for an entry that is none of ``entries``."""
        still = set(entries)
        self.kept = {k: t for k, t in self.kept.items() if k in still}

    def unfollowed(self, followed: Iterable[str]) -> None:
        """Let go the starts nobody follows and no session has taken up."""
        still = set(followed)
        for key, task in list(self.tasks.items()):
            if task.entry is not None and task.session is None and key not in still:
                self.over(key, landed=False)

    def _put(self, key: str, task: Task) -> Task:
        self.tasks[key] = task = replace(task, key=key)
        return task

    def halted(self, key: str) -> str:
        """Why nobody waits for task ``key``, empty while it works."""
        return self.signs.get(key, Sign()).waits

    # -- who holds a file ----------------------------------------------------------------

    def holder(self, path: str) -> Task | None:
        """The running task that holds ``path``: the one it was given to by name, else the
        first that said it changes it. Nobody holds a common file."""
        if self.is_common(path):
            return None
        named = self._named(path)
        if named is not None:
            return self.tasks.get(self.files[named])
        saying = [t for t in self.tasks.values()
                  if t.runs and any(covers_file(part, path) for part in t.parts or ())]
        return min(saying, key=lambda t: t.since) if saying else None

    def is_common(self, path: str) -> bool:
        return common_file(path, self.common)

    def is_strict(self, path: str) -> bool:
        """Whether every task is judged by ``path``: it is never sent in a patch."""
        return any(covers_file(part, path) for part in self.common.strict)

    def _named(self, path: str) -> str | None:
        return next((f for f in self.files if same_name(f, path)), None)

    def _give(self, path: str, key: str) -> None:
        self.files[self._named(path) or path] = key

    def reach(self, key: str, path: str) -> Reached:
        """What an edit of ``path`` by task ``key`` comes to; a file nobody holds is its
        own from now on."""
        if self.is_common(path):
            return Reached(COMMON_FILE, path)
        holder = self.holder(path)
        if holder is None:
            self._give(path, key)
        elif holder.key != key:
            return Reached(FOR_IT if self.may_change(key, path, holder.key) else HELD,
                           path, holder)
        return Reached(OWN, path)

    def may_change(self, key: str, path: str, holder: str) -> bool:
        """Whether task ``key`` asked ``holder`` for ``path`` and did not take it back."""
        return any(p.asker == key and p.holder == holder and p.state != WITHDRAWN
                   and any(same_name(f, path) for f in p.travels)
                   for p in self.patches.values())

    def unasked(self, key: str, changed: Iterable[str]) -> list[tuple[str, Task]]:
        """Those of the ``changed`` files that another task holds and ``key`` did not ask
        for: what the hook did not see."""
        found = []
        for path in changed:
            holder = self.holder(path)
            if (holder is not None and holder.key != key
                    and not self.may_change(key, path, holder.key)):
                found.append((path, holder))
        return found

    def taken(self, key: str, parts: Sequence[str] | None,
              place: float | None) -> tuple[Taken, ...]:
        """What of ``parts`` is not free for task ``key``; ``None``, a task that cannot say
        them, needs that no other task of the queue works and that none above it waits."""
        found: list[Taken] = []
        others = [t for t in self.tasks.values() if t.key != key]
        for task in others:
            if parts is None or task.by_itself:
                if task.entry is not None and task.runs and not self.halted(task.key):
                    found.append(Taken(
                        _EVERYTHING, task.name,
                        said=f"{task.name} runs by itself" if task.by_itself else
                        f"{task.name} still works, and this one runs by itself"))
            elif task.runs:
                found += [Taken(p, task.name, waits=self.halted(task.key))
                          for p in overlap(parts, task.parts or (), self.common)]
        if parts is not None:
            found += [Taken(path, self.tasks[whose].name, waits=self.halted(whose))
                      for path, whose in self.files.items()
                      if whose != key and whose in self.tasks
                      and any(covers_file(part, path) for part in parts)]
        for other in self.kept.values():
            if other.key == key or not _above(other.place, place):
                continue
            if other.parts is None:
                found.append(Taken(_EVERYTHING, other.name, kept=True,
                                   said=f"{other.name}, which stands above, runs by itself first"))
            elif parts is None:
                found.append(Taken(_EVERYTHING, other.name, kept=True,
                                   said=f"{other.name}, which stands above, goes first, and this one "
                                        f"runs by itself"))
            else:
                found += [Taken(p, other.name, kept=True)
                          for p in overlap(parts, other.parts, self.common)]
        return tuple(dict.fromkeys(found))

    # -- who lands after whom --------------------------------------------------------------

    def before(self, key: str) -> tuple[Task, ...]:
        """The running tasks that have to land, or end, before ``key`` lands."""
        return tuple(self.tasks[earlier] for later, earlier in self.after
                     if later == key and earlier in self.tasks)

    def lands_after(self, later: str, earlier: str) -> bool:
        """Whether ``later`` lands after ``earlier``, directly or through others."""
        reached, seen = [later], set()
        while reached:
            one = reached.pop()
            if one not in seen:
                seen.add(one)
                reached += [e for of, e in self.after if of == one]
        return earlier in seen - {later}

    def _link(self, later: str, earlier: str) -> None:
        """``later`` lands after ``earlier``, unless there is a way back: the last link of
        a circle is never made."""
        if (later != earlier and (later, earlier) not in self.after
                and not self.lands_after(earlier, later)):
            self.after.append((later, earlier))

    def _drop_idle_links(self) -> None:
        """A task that took back all it asked another for does not wait for it any more."""
        needs = {(p.asker, p.holder) for p in self.patches.values() if p.state != WITHDRAWN}
        self.after = [link for link in self.after if link in needs]

    def waits_words(self, key: str) -> list[str]:
        """Whom ``key`` lands after, and what each of those waits for itself."""
        words = []
        for task in self.before(key):
            behind = [t.name for t in self.before(task.key)]
            then = (f", which {self.halted(task.key)}" if self.halted(task.key)
                    else f", which lands after {' and '.join(behind)}" if behind else "")
            words.append(f"{task.name}{then}")
        return words

    # -- the patches --------------------------------------------------------------------------

    def ask(self, key: str, paths: Sequence[str], why: str, now: float) -> Asked:
        """Note that task ``key`` needs ``paths``: one need for each task that holds some.

        Where the holder lands after ``key`` already, ``key`` takes the file over and the
        need is the holder's: it sends what it changed. So a link is made only where there
        is no way back along the links, and no circle can come about (D15).
        """
        told: list[str] = []
        needed: dict[tuple[str, str, bool], list[str]] = {}
        for path in paths:
            holder = self.holder(path)
            if self.is_common(path):
                told.append(f"{path} is a common file: change it, there is nobody to ask")
            elif holder is None:
                self._give(path, key)
                told.append(f"nobody holds {path}: it is yours from now on")
            elif holder.key == key:
                told.append(f"{path} is yours already")
            elif self.may_change(key, path, holder.key):
                told.append(f"you asked {holder.name} for {path} already")
            elif self.lands_after(holder.key, key):
                self._give(path, key)
                needed.setdefault((holder.key, key, self.is_strict(path)), []).append(path)
                told.append(f"{path} is yours now: {holder.name} lands after you and is asked "
                            f"to send you what it changed in it")
            else:
                needed.setdefault((key, holder.key, self.is_strict(path)), []).append(path)
        made = []
        for (asker, holder_key, stays), files in needed.items():
            taken_over = holder_key == key
            # Taken over, it lands after already: kept as a link of its own, it stands
            # when a third one between the two is over.
            self._link(asker, holder_key)
            made.append(self._new_patch(asker, holder_key, files, why, now,
                                        taken_over=taken_over, stays=stays))
        return Asked(tuple(made), tuple(told))

    def _new_patch(self, asker: str, holder: str, files: list[str], why: str, now: float,
                   *, taken_over: bool, stays: bool) -> Patch:
        patch = Patch(
            asker=asker, holder=holder, files=files, why=why, at=now,
            taken_over=taken_over, stays=stays,
            asker_name=self.tasks[asker].name, holder_name=self.tasks[holder].name,
            id=f"P{self.next}")
        self.next += 1
        self.patches[patch.id] = patch
        return patch

    def patch_of(self, key: str, patch: str, side: str) -> Patch:
        """Patch ``patch`` for the one of its two sides that ``key`` is, else refused."""
        found = self.patches.get(patch)
        if found is None:
            known = ", ".join(self.patches) or "none"
            raise UsageError(f"there is no change {patch!r} here; there are: {known}")
        if getattr(found, side) != key:
            whose = found.asker_name if side == "asker" else found.holder_name
            raise UsageError(f"{patch} is {whose}'s to "
                             f"{'send or withdraw' if side == 'asker' else 'take or decline'}")
        return found

    def offer(self, key: str, patch: str, *, tests: Sequence[str], run: Mapping | None,
              landing: bool, now: float) -> Patch:
        """The change was sent, once more or for the first time. A holder that is landing
        already does not get it any more."""
        found = self._unclaimed(self.patch_of(key, patch, "asker"), now)
        found.move(OFFERED)
        found.tests = list(tests) or found.tests
        found.version += 1
        found.run = dict(run) if run else None
        if landing:
            found.move(DECLINED)
            found.reason = ALREADY_LANDING
        return found

    def claim(self, key: str, patch: str, now: float) -> Patch:
        """The holder begins to put it in: neither sent again nor withdrawn meanwhile."""
        found = self.patch_of(key, patch, "holder")
        if found.state != OFFERED:
            found.move(APPLIED)
        found.applying = now
        return found

    def unclaim(self, key: str, patch: str) -> None:
        self.patch_of(key, patch, "holder").applying = None

    def apply(self, key: str, patch: str, *, adapted: bool, runs: int, now: float) -> Patch:
        """It is in the holder's copy. The tests that came with it are the holder's now."""
        found = self.patch_of(key, patch, "holder")
        found.move(APPLIED)
        found.applying, found.adapted, found.runs_before = None, adapted, runs
        for name in found.tests:
            if not self.is_common(name):
                self._give(name, key)
        return found

    def decline(self, key: str, patch: str, why: str) -> Patch:
        found = self.patch_of(key, patch, "holder")
        if found.state == ASKED:
            raise UsageError(f"{patch} is only asked for, and no change was sent yet: there is "
                             f"nothing to decline, and it does not hold you")
        if found.state == APPLIED:
            raise UsageError(f"{patch} was taken already: it lands with your change")
        found.move(DECLINED)
        found.reason = why
        return found

    def withdraw(self, key: str, patch: str, now: float | None = None) -> Patch:
        found = self._unclaimed(self.patch_of(key, patch, "asker"), now)
        found.move(WITHDRAWN)
        self._drop_idle_links()
        return found

    @staticmethod
    def _unclaimed(patch: Patch, now: float | None) -> Patch:
        if (patch.applying is not None and now is not None
                and now - patch.applying < CLAIM_SECONDS):
            raise UsageError(f"{patch.holder_name} is taking it in just now: ask again in a "
                             f"minute how {patch.id} stands")
        return patch

    def owed_by(self, key: str) -> list[Patch]:
        """The changes sent to task ``key`` that it neither took nor declined."""
        return [p for p in self.patches.values() if p.holder == key and p.state == OFFERED]

    def shared_with(self, key: str) -> set[str]:
        """The files task ``key`` shared with another: what lines both changed may be
        brought together in."""
        return {f for p in self.patches.values() if key in (p.asker, p.holder)
                for f in p.travels}

    # -- a task is over ---------------------------------------------------------------------------

    def over(self, key: str, landed: bool) -> None:
        """Task ``key`` has landed, or ended without landing: it holds nothing and nobody
        waits for it. What was sent to it lands with it or is declined, and what it held
        goes to the first who asked for it and still has its own change to land."""
        task = self.tasks.pop(key, None)
        if task is None:
            return
        said = f"{task.name} landed first" if landed else f"{task.name} ended without landing"
        for patch in self.patches.values():
            if patch.holder == key and landed and patch.state == APPLIED:
                patch.move(LANDED)
            elif patch.holder == key and (patch.open or patch.state == APPLIED):
                patch.move(DECLINED)
                patch.reason, patch.applying = said, None
            elif patch.asker == key and patch.open:
                patch.move(WITHDRAWN)
        self.after = [link for link in self.after if key not in link]
        for path in [f for f, whose in self.files.items() if whose == key]:
            del self.files[path]
        for patch in self.patches.values():
            if patch.holder == key and patch.state == DECLINED and patch.asker in self.tasks:
                for path in patch.files:
                    if self.holder(path) is None and not self.is_common(path):
                        self._give(path, patch.asker)

    # -- a task says its files (D22) -----------------------------------------------------------------

    def answer(self, key: str, parts: Sequence[str] | None, now: float) -> Answer:
        """What it comes to that task ``key`` says its ``parts``, or with ``None`` that it
        cannot say them. A look is decided after the ones above it; a task that runs by
        itself gets what is free and is told the rest."""
        task = self.tasks[key]
        said = tuple(parts) if parts is not None else None
        if task.put_back:
            return Answer(PUT_BACK, task.parts)
        if task.by_itself:
            if said is None:
                raise UsageError(f"{task.name} runs by itself already: say its files once you "
                                 f"know them")
            taken = tuple(t for t in self.taken(key, said, None) if not t.kept)
            # Said last, so what lies in another's part stays the other's.
            self.tasks[key] = replace(task, parts=said, since=now)
            return Answer(KEEP, said, taken)
        if not task.looking:
            raise UsageError(f"{task.name} has said its files. One you find while building is "
                             f"yours when you change it first, and another task's is asked for "
                             f"with invariant session patch ask")
        above = [t.name for t in self.looks_above(key, task.place, now)]
        if above:
            return Answer(NOT_YET, said, waits_for=tuple(above))
        if task.fills and said is None:
            # It cannot fill a gap beside others, and keeps nobody waiting (D22).
            self.tasks[key] = replace(task, looking=False, put_back=True, parts=said)
            return Answer(PUT_BACK, said)
        taken = self.taken(key, said, task.place)
        if not taken:
            self.tasks[key] = replace(task, looking=False, parts=said)
            return Answer(KEEP if said is not None else ALONE, said)
        self.kept[key] = replace(task, looking=False, session=None, parts=said)
        self.tasks[key] = replace(task, looking=False, put_back=True, parts=said)
        return Answer(PUT_BACK, said, taken)

    def looks_above(self, key: str, place: float | None, now: float) -> list[Task]:
        """The looks above ``place`` that still have to answer before ``key`` may go on: not
        one that is late, stuck, asks or has lost its window."""
        return [t for t in self.tasks.values() if t.looking and t.key != key
                and _above(t.place, place) and not self.late(t, now)]

    def late(self, task: Task, now: float) -> bool:
        """Whether nobody waits any longer for the look ``task``."""
        return now - task.since >= LATE_SECONDS or bool(self.halted(task.key))


def _above(place: float | None, other: float | None) -> bool:
    """Whether ``place`` on the queue is above ``other``; one with no place is below all."""
    if place is None:
        return False
    return other is None or place < other


def _task(key: str, raw: Any) -> Task:
    task = Task.from_dict(raw)
    return replace(task, key=key, parts=tuple(task.parts) if task.parts is not None else None)


def _patch(key: str, raw: Any) -> Patch:
    patch = Patch.from_dict(raw)
    patch.id = key
    return patch


def _patch_record(patch: Patch) -> dict[str, Any]:
    body = patch.to_dict()
    body.pop("id")
    return body


def read(store: JsonStore) -> Sharing | None:
    """The record as it was written, or ``None`` with no batch on; one that is not whole
    raises. A project with no batch costs one look whether the file is there."""
    if not store.exists(RECORD):
        return None
    raw = store.read(RECORD)
    if not isinstance(raw, dict):
        raise StateError(f"{RECORD} in the project's state root is no record")
    return Sharing(raw) if raw.get("batch") else None


def read_settled(store: JsonStore) -> Sharing | None:
    """The record as a rule reads it: the tasks whose session is over taken out, as each
    session's own record says. Writes nothing."""
    found = read(store)
    return None if found is None else found.settle(
        lambda session: sign_of(store.read(f"sessions/{session}.json")))
