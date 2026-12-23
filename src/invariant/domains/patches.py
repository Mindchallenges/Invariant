"""The change one task sends another, from asked to taken (ADR-046 D14).

``core/sharing`` knows the moves and who may make them, ``domains/sharing`` keeps the record.
Here the patch itself is made from the sender's copy, checked on both sides, kept as
``sharing/<id>.patch`` in the state root and put into the holder's copy. It is another agent's
text: only what git says it does to the files asked for is let through, and git runs with no
lock held, so a patch being put in is marked first.
"""

from __future__ import annotations

import os
import unicodedata
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from ..core import git
from ..core.errors import GateFailure, InvariantError, StateError, UsageError
from ..core.parts import check, names_a_place, same_name
from ..core.privacy import PrivacyScanner
from ..core.sharing import DECLINED, MAX_PATCH_BYTES, PATCHES, Asked, Patch, Sharing
from .session import vet_line


class DoesNotFit(InvariantError):
    """The change does not fit the holder's copy. Nothing was changed."""

    exit_code = 1


@dataclass(frozen=True)
class Applied:
    """What taking a change in did (a value)."""

    patch: Patch
    #: The state the holder's pipeline went back to, or ``None`` where it stayed.
    pipeline: str | None = None


class PatchesDomain:
    """The commands of ``session patch``."""

    def __init__(self, sharing, sessions, pipelines,
                 landing: Callable[[str], bool] = lambda session_id: False) -> None:
        self.sharing = sharing
        self.sessions = sessions
        self.pipelines = pipelines
        #: Whether a session's turn to land has begun.
        self.landing = landing

    @property
    def manifest(self):
        return self.sharing.manifest

    # -- the sender's side ------------------------------------------------------------------

    def ask(self, session, paths: Sequence[str], why: str) -> Asked:
        """Say that ``session`` needs ``paths``, which opens the guard for them."""
        why = self._reason(why)
        with self.sharing.changing() as shared:
            names = [self._name(shared, session, path) for path in paths]
            return shared.ask(self.sharing.joined(shared, session).key,
                              list(dict.fromkeys(names)), why, self.sharing.clock())

    def offer(self, session, patch_id: str | None, tests: Sequence[str]) -> Patch:
        """Send the change of ``session`` to the files it asked for, and the ``tests``."""
        shared, key = self._seen(session)
        patch = (shared.patch_of(key, patch_id, "asker") if patch_id
                 else self._only_open(shared, key))
        named = [self._name(shared, session, test) for test in tests]
        self._refuse_tests(shared, key, patch, named)
        tests = named or patch.tests
        if patch.stays:
            raise UsageError(
                f"every task is judged by {', '.join(patch.files)}, so it is not sent. "
                f"{patch.holder_name} knows that you need it; land your change to it yourself, "
                f"after that task")
        if patch.open:
            data = self._made(shared, session, patch, [*patch.files, *tests])
        else:
            data = b""  # refused below, in the words of its state
        run = self.pipelines.last_run(session.id)
        landing = self._is_landing(shared, patch.holder)
        with self.sharing.changing() as shared:
            done = shared.offer(key, patch.id, tests=tests, run=run, landing=landing,
                                now=self.sharing.clock())
            if done.state != DECLINED:
                self._keep(done.id, data)
        return done

    def withdraw(self, session, patch_id: str) -> Patch:
        """``session`` does not need it any more."""
        with self.sharing.changing() as shared:
            return shared.withdraw(self.sharing.joined(shared, session).key, patch_id,
                                   self.sharing.clock())

    # -- the holder's side ----------------------------------------------------------------------

    def apply(self, session, patch_id: str, adapted: bool) -> Applied:
        """Take the change into ``session``'s copy, whole or not at all; ``adapted`` only
        notes that ``session`` made it in its own words."""
        with self.sharing.changing() as shared:
            key = self.sharing.joined(shared, session).key
            shared.claim(key, patch_id, self.sharing.clock())
        try:
            state = (self._back_to_build(session, patch_id) if adapted
                     else self._put_in(shared, session, shared.patches[patch_id]))
            runs = self.pipelines.runs_made(session.id)
            with self.sharing.changing() as now:
                patch = now.apply(key, patch_id, adapted=adapted, runs=runs,
                                  now=self.sharing.clock())
        except BaseException:
            with self.sharing.changing() as now:
                now.unclaim(key, patch_id)
            raise
        self.sessions.add_files(session.id, [shared.in_repo(n) for n in patch.travels])
        return Applied(patch, state)

    def decline(self, session, patch_id: str, why: str) -> Patch:
        """The sender lands it itself, after ``session``."""
        why = self._reason(why)
        with self.sharing.changing() as shared:
            return shared.decline(self.sharing.joined(shared, session).key, patch_id, why)

    # -- both --------------------------------------------------------------------------------------

    def listed(self) -> Sharing | None:
        """The record, for a list; ``None`` with no batch on."""
        return self.sharing.look()

    def shown(self, patch_id: str) -> tuple[Patch, str]:
        """One need and its patch as it was sent, empty while nothing was."""
        shared = self.sharing.look()
        patch = shared.patches.get(patch_id) if shared is not None else None
        if patch is None:
            raise UsageError(f"there is no change {patch_id!r} here")
        try:
            return patch, self._kept(patch_id).read_text("utf-8", "replace")
        except FileNotFoundError:
            return patch, ""

    # -- what a patch may be --------------------------------------------------------------------------

    def _made(self, shared: Sharing, session, patch: Patch, names: Sequence[str]) -> bytes:
        tree = self._tree(session)
        base = git.merge_base(tree, session.base)
        data = (git.patch_of(tree, base, [shared.in_repo(n) for n in names])
                if base is not None else None)
        if data is None:
            raise StateError("git cannot say what this session changed; nothing was sent")
        if not data:
            raise UsageError(f"nothing has changed in {', '.join(names)}; change it in your own "
                             f"copy first, or take the need back: invariant session patch "
                             f"withdraw {patch.id}")
        self._vet(shared, tree, data, names)
        return data

    def _vet(self, shared: Sharing, tree: Path, data: bytes, names: Sequence[str]) -> None:
        """Refuse a patch that is anything but lines of text in ``names``, asked on both
        sides: of git, which will put it in, of the disk and of the project's patterns."""
        if len(data) > MAX_PATCH_BYTES:
            raise UsageError(f"the change is larger than {MAX_PATCH_BYTES // 1024} KB, and is "
                             f"not sent that way")
        touched = git.patch_touches(tree, data)
        if touched is None:
            raise UsageError("there is no patch in it that git can read")
        allowed = {_composed(shared.in_repo(n)) for n in names}
        for one in touched:
            if _composed(one.path) not in allowed:
                raise UsageError(f"it touches {one.path}, which nobody asked for")
            if one.more:
                raise UsageError(f"it does more to {one.path} than change lines: {one.more}")
            self._refuse_place(tree, one.path)
        added = git.lines_added(data)
        if added is None:
            raise UsageError("a file name in it cannot be read")
        scanner = PrivacyScanner.from_manifest(self.manifest)
        found = [f"  {name}: {finding.describe()}" for name, lines in added.items()
                 for finding in scanner.scan_text("\n".join(lines), path=Path(name))]
        if found:
            raise GateFailure("\n".join([
                ("the change carries personal or operational data in the lines it adds, so it "
                "does not travel (the line numbers count those lines):"), *found]))

    @staticmethod
    def _refuse_place(tree: Path, name: str, folder: bool = False) -> None:
        """Refuse a name that is no plain file (or ``folder``) inside ``tree``, or lies
        behind a link."""
        here = tree
        for part in Path(name).parts:
            if part in ("..", os.sep) or part.casefold() == ".git":
                raise UsageError(f"{name} is outside this session's copy")
            here = here / part
            if here.is_symlink():
                raise UsageError(f"{name} is or lies behind a link; a link does not travel")
        if here.is_dir() and not folder:
            raise UsageError(f"{name} is a folder")

    # -- putting it in ------------------------------------------------------------------------------------

    def _put_in(self, shared: Sharing, session, patch: Patch) -> str | None:
        tree = self._tree(session)
        try:
            data = self._kept(patch.id).read_bytes()
        except OSError as exc:
            raise StateError(f"the change {patch.id} cannot be read: {exc}") from exc
        self._vet(shared, tree, data, patch.travels)
        fits, said = git.apply_patch(tree, data, check=True)
        if not fits and git.apply_patch(tree, data, check=True, reverse=True)[0]:
            return self._back_to_build(session, patch.id)  # it is in this copy already
        if fits:
            state = self._back_to_build(session, patch.id)
            fits, said = git.apply_patch(tree, data)
            if fits:
                return state
        raise DoesNotFit("\n".join([
            f"{patch.id} does not fit your copy, and nothing was changed:",
            *(f"  {line}" for line in said.splitlines()),
            f"  Look at it: invariant session patch show {patch.id}",
            (f"  Then make the change in your own words and say so: invariant session patch "
            f"apply {patch.id} --adapted"),
            (f"  or leave it to {patch.asker_name}: invariant session patch decline {patch.id} "
            f"--why \"<one line>\""),
        ]))

    def _back_to_build(self, session, patch_id: str) -> str | None:
        """Out of the review: the change moves the tree that was being judged."""
        fresh = self.sessions.require(session.id)
        return self.pipelines.back_to_build(
            fresh.to_dict(), reason=f"a change of another task came in ({patch_id})",
            cwd=self._tree(session))

    def _is_landing(self, shared: Sharing, holder: str) -> bool:
        """Whether task ``holder`` lands already: its turn has begun, it was reviewed, or its
        pipeline stands in its landing state and none of its deliverables is open."""
        task = shared.tasks.get(holder)
        session = self.sessions.get(task.session) if task is not None and task.session else None
        if session is None:
            return False
        return (session.state == "reviewed" or self.landing(session.id)
                or (not session.plan_open and self.pipelines.landing(session.id)))

    # -- names and files ------------------------------------------------------------------------------------

    def _seen(self, session) -> tuple[Sharing, str]:
        """The record and ``session``'s task in it, as they stand now."""
        with self.sharing.changing() as shared:
            return shared, self.sharing.joined(shared, session).key

    @staticmethod
    def _only_open(shared: Sharing, key: str) -> Patch:
        found = [p for p in shared.patches.values() if p.asker == key and p.open]
        found = [p for p in found if not p.stays] or found
        if len(found) == 1:
            return found[0]
        if not found:
            raise UsageError("no need of this session is open: say which files you need first, "
                             "invariant session patch ask <path>... --why \"<one line>\"")
        raise UsageError("name the one you mean: "
                         + ", ".join(f"{p.id} ({', '.join(p.files)})" for p in found))

    @staticmethod
    def _refuse_tests(shared: Sharing, key: str, patch: Patch, tests: Iterable[str]) -> None:
        for name in tests:
            if shared.is_common(name) or shared.is_strict(name):
                raise UsageError(f"{name} is no test file of this change, so it is not sent")
            holder = shared.holder(name)
            if holder is not None and holder.key not in (key, patch.holder):
                raise UsageError(f"{name} is held by {holder.name}: ask for it first, invariant "
                                 f"session patch ask {name} --why \"<one line>\"")

    def _name(self, shared: Sharing, session, path: str) -> str:
        """``path`` as the project names it, spelled as on the disk; no folder, no pattern
        and nothing outside the project."""
        tree = self._tree(session) / shared.folder
        written = str(path)
        if os.path.isabs(written):
            written = shared.name_in(session.worktree, Path(written)) or written
        name = _on_disk(tree, check(written))
        if not names_a_place(name) or name.endswith("/") or (tree / name).is_dir():
            raise UsageError(f"{path} is no single file; name each file you need")
        # The place, not the file: a link may be asked for, and is refused when it is sent.
        self._refuse_place(self._tree(session), str(Path(shared.in_repo(name)).parent), folder=True)
        if ".git" in name.casefold().split("/"):
            raise UsageError(f"{path} is git's own, not a file of the project")
        return name

    @staticmethod
    def _tree(session) -> Path:
        if not session.worktree or not Path(session.worktree).is_dir():
            raise UsageError(f"session {session.name} has no worktree, so there is no copy to "
                             f"change")
        return Path(session.worktree)

    def _reason(self, why: str) -> str:
        return vet_line(self.manifest, why, noun="reason", one_line="a reason is one line.",
                        refused="nothing was written", again="say it again")

    def _kept(self, patch_id: str) -> Path:
        return Path(self.sharing.store.root) / PATCHES / f"{patch_id}.patch"

    def _keep(self, patch_id: str, data: bytes) -> None:
        path = self._kept(patch_id)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fresh = path.with_name(f".{path.name}.{os.getpid()}.tmp")
            fresh.write_bytes(data)
            os.replace(fresh, path)
        except OSError as exc:
            raise StateError(f"cannot keep the change {patch_id}: {exc}") from exc


def _composed(name: str) -> str:
    return unicodedata.normalize("NFC", name)


def _on_disk(tree: Path, name: str) -> str:
    """``name`` in the letters the disk has for it, as far as it is there."""
    here, found = tree, []
    for part in name.split("/"):
        try:
            there = os.listdir(here)
        except OSError:
            there = []
        found.append(part if part in there
                     else next((n for n in there if same_name(n, part)), part))
        here = here / found[-1]
    return "/".join(found)

