"""Thin git queries used by the session rules.

Everything here is a read unless the name says otherwise, and every function
degrades to a safe answer when git is absent or the directory is not a
repository — a rule that crashes is worse than a rule that abstains.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
from collections import OrderedDict
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple, TypeVar

from . import onelook

#: Whether the git calls made in this context must take no optional lock.
_NO_OPTIONAL_LOCKS: ContextVar[bool] = ContextVar("git_no_optional_locks", default=False)


@contextmanager
def without_optional_locks() -> Iterator[None]:
    """Run the git reads inside the block with ``GIT_OPTIONAL_LOCKS=0``.

    A plain ``git status`` or ``git diff`` may refresh the index's stat cache
    as a side effect, and that takes ``index.lock``. For a command run in its
    own turn, in its own worktree, that is the wanted, ordinary behaviour. A
    reader asking about a worktree somebody else is working in (the oracle's
    gate cache, ADR-007 D16) must not take that lock under them.

    The scope is a context variable rather than ``os.environ``: it reaches
    exactly the git calls made inside the block, in the thread that entered
    it, and changes nothing else in the process.
    """
    token = _NO_OPTIONAL_LOCKS.set(True)
    try:
        yield
    finally:
        _NO_OPTIONAL_LOCKS.reset(token)


#: The variables that tell git which repository to act on, ahead of the
#: directory it runs in (DEC_ADR_007_B174). Git hands them to every program it
#: starts (a hook, ``git bisect run``, ``git rebase --exec``), so a call
#: inheriting them acts on the caller's repository, whatever ``cwd`` it was
#: given. The list is git's own ``git rev-parse --local-env-vars``, which git
#: drops when it enters a submodule, less the two carrying ``git -c`` settings
#: (``GIT_CONFIG_PARAMETERS``, ``GIT_CONFIG_COUNT``), which git keeps there too.
REPOSITORY_ENV: tuple[str, ...] = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)


def repository_env(cwd: Path | str) -> dict[str, str]:
    """The environment for a git call in ``cwd``: ``cwd`` decides the repository.

    ``os.environ`` without :data:`REPOSITORY_ENV`, so a caller's ``GIT_DIR``
    and its kin never pick the repository (DEC_ADR_007_B174); then
    ``GIT_OPTIONAL_LOCKS=0`` inside :func:`without_optional_locks`.

    One exception, the pre-commit hook's own index: for ``git commit -a`` and
    ``git commit <paths>`` git stages into a temporary index and names it in
    ``GIT_INDEX_FILE``, and a hook reading the staged set without it reads
    the index the commit is not made from. It is kept when it lies directly
    in the git directory ``cwd`` resolves to, a linked worktree's included,
    and dropped anywhere else.
    """
    env = {k: v for k, v in os.environ.items() if k not in REPOSITORY_ENV}
    index = os.environ.get("GIT_INDEX_FILE")
    if index and _in_git_dir(Path(index), Path(cwd), env):
        env["GIT_INDEX_FILE"] = index
    if _NO_OPTIONAL_LOCKS.get():
        env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def _in_git_dir(index: Path, cwd: Path, env: dict[str, str]) -> bool:
    """Whether ``index`` lies directly in the git directory of ``cwd``'s repository."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--absolute-git-dir"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired, UnicodeDecodeError):
        return False
    if proc.returncode != 0 or not proc.stdout.strip():
        return False
    git_dir = Path(proc.stdout.strip())
    if not index.is_absolute():
        index = cwd / index
    return index.resolve().parent == git_dir.resolve()


def _run(args: list[str], cwd: Path, timeout: float | None = 30) -> tuple[int, str, str]:
    # UnicodeDecodeError belongs with the other two: ``text=True`` decodes in
    # ``communicate``, so a command whose output is not valid UTF-8 raises
    # from INSIDE the call rather than returning something to inspect. Every
    # caller here is written against "git could not answer", and a decode that
    # escapes turns that into a crashed rule — which this module's own
    # docstring rules out.
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=repository_env(cwd),
        )
    except (OSError, subprocess.TimeoutExpired):
        return 1, "", "git unavailable"
    except UnicodeDecodeError:
        return 1, "", "git output is not text"
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def _where(args: list[str], cwd: Path) -> tuple[int, str, str]:
    """:func:`_run` for the questions about where a folder belongs, which several readers of one
    look ask alike: asked once in it (``core/onelook``), and each time where none is open."""
    if not onelook.is_open():
        return _run(args, cwd)
    return onelook.once(("git", str(cwd), *args), lambda: _run_beside(args, cwd))


def _run_beside(args: list[str], cwd: Path) -> tuple[int, str, str]:
    """:func:`_run` for a look, which asks a dozen of these while other threads work. Started
    without a copy of this process, which stops all of them for some milliseconds each time: Python
    does so for a program named by its whole path that is given no folder to start in (git is
    told by ``-C``) and no list of files to close (Python's own are not handed on)."""
    git = shutil.which("git")
    if git is None:
        return _run(args, cwd)
    try:
        proc = subprocess.run(
            [git, "-C", str(cwd), *args], capture_output=True, text=True, timeout=30, check=False,
            env=repository_env(cwd), close_fds=False)
    except (OSError, subprocess.TimeoutExpired):
        return 1, "", "git unavailable"
    except UnicodeDecodeError:
        return 1, "", "git output is not text"
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def _run_bytes(args: list[str], cwd: Path, given: bytes | None = None,
               index: Path | None = None) -> tuple[int, bytes]:
    """Like :func:`_run`, undecoded and unstripped.

    Two properties the text form cannot offer, both load-bearing for reading a
    blob: bytes that are not text are an ANSWER here rather than a failure,
    and stripping would move every line number a scan of the result reports.
    ``given`` is what the command reads on its standard input, ``index`` the index
    it works on in place of the repository's own.
    """
    env = repository_env(cwd)
    if index is not None:
        env["GIT_INDEX_FILE"] = str(index)
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            input=given,
            timeout=30,
            check=False,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 1, b""
    return proc.returncode, proc.stdout


@dataclass(frozen=True)
class Worktree:
    path: Path
    branch: str | None
    is_main: bool


def is_repo(cwd: Path) -> bool:
    return _run(["rev-parse", "--is-inside-work-tree"], cwd)[1] == "true"


def current_branch(cwd: Path) -> str | None:
    """The branch ``cwd`` has checked out, or ``None`` when there is not one.

    ``rev-parse --abbrev-ref HEAD`` prints the literal ``HEAD`` on a detached
    head, which is an answer shaped like a branch name and is not one. It is
    folded into ``None`` here so that a caller taking the result as a ref —
    `session start` derives the base branch from it — cannot record a base no
    later command can resolve.
    """
    code, out, _ = _where(["rev-parse", "--abbrev-ref", "HEAD"], cwd)
    if code != 0 or not out or out == "HEAD":
        return None
    return out


def toplevel(cwd: Path) -> Path | None:
    code, out, _ = _where(["rev-parse", "--show-toplevel"], cwd)
    return Path(out) if code == 0 and out else None


def in_linked_worktree(cwd: Path) -> bool | None:
    """Whether ``cwd`` is a linked worktree rather than the main checkout.

    In a linked worktree the per-worktree git dir differs from the common one;
    in the main checkout they are the same path.

    ``None`` means the question could not be answered — git absent, or not a
    repository. It carries the same obligation as :func:`branch_files`'
    ``None``: a caller deciding whether to *relax* must treat it as "do not
    relax". This used to answer ``False``, which the merge gate read as
    "running from the main checkout" — a clean pass on an unreadable
    repository (AUD-07).
    """
    code_a, git_dir, _ = _run(["rev-parse", "--absolute-git-dir"], cwd)
    code_b, common, _ = _run(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    if code_a != 0 or code_b != 0 or not git_dir or not common:
        return None
    return Path(git_dir).resolve() != Path(common).resolve()


def common_dir(cwd: Path) -> Path | None:
    """The git directory shared by every worktree of this repository.

    The same absolute path from the main checkout and from every linked
    worktree, which is what makes it the right home for cross-worktree state.
    """
    code, out, _ = _where(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    return Path(out).resolve() if code == 0 and out else None


def main_checkout(cwd: Path) -> Path | None:
    """The main working tree's path, from anywhere in the repository."""
    code, common, _ = _where(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    if code != 0 or not common:
        return None
    git_common = Path(common).resolve()
    # The common git dir is <main>/.git for a normal clone.
    return git_common.parent if git_common.name == ".git" else None


def worktrees(cwd: Path) -> list[Worktree]:
    code, out, _ = _where(["worktree", "list", "--porcelain"], cwd)
    if code != 0:
        return []
    result: list[Worktree] = []
    path: Path | None = None
    branch: str | None = None
    first = True
    for line in out.splitlines() + [""]:
        if line.startswith("worktree "):
            path = Path(line[len("worktree "):])
            branch = None
        elif line.startswith("branch "):
            branch = line[len("branch "):].removeprefix("refs/heads/")
        elif line == "" and path is not None:
            result.append(Worktree(path=path, branch=branch, is_main=first))
            first = False
            path = None
    return result


def staged_files(cwd: Path, *, exclude_deleted: bool = False) -> list[Path] | None:
    """Paths currently staged, or ``None`` when git could not say.

    An empty list is a real answer — nothing is staged. ``None`` is the
    absence of one, and a caller deciding whether to *relax* must treat it as
    "do not relax": this used to answer ``[]`` on a git failure, which the
    file-set gate read as "0 staged file(s), all declared" (AUD-07).

    ``exclude_deleted`` drops the paths this commit REMOVES. A caller that
    names paths — the file-set gate — wants them; a caller that goes on to
    read each path's staged content does not, because a deleted path has no
    staged content, and reading its absence as "could not be read" would fail
    closed on every commit that deletes a file.
    """
    args = ["diff", "--cached", "--name-only"]
    if exclude_deleted:
        args.append("--diff-filter=d")
    code, out, _ = _run(args, cwd)
    return [Path(p) for p in out.splitlines() if p] if code == 0 else None


def staged_blob(cwd: Path, path: str) -> bytes | None:
    """The exact bytes staged for ``path``, or ``None`` when git could not
    produce them.

    Bytes rather than text, because what an UNDECODABLE blob means is policy
    and belongs to the caller: a scan for personal data reads it as "nothing
    that can leak in text form", which is the same answer
    ``PrivacyScanner.scan_file`` gives a binary file, while ``None`` here is
    the unanswered question that a caller must not read as a pass.
    """
    code, out = _run_bytes(["show", f":{path}"], cwd)
    return out if code == 0 else None


def changed_files(cwd: Path, since: str | None = None) -> list[Path]:
    args = ["diff", "--name-only"] + ([since] if since else [])
    code, out, _ = _run(args, cwd)
    tracked = [Path(p) for p in out.splitlines() if p] if code == 0 else []
    code, out, _ = _run(["diff", "--cached", "--name-only"], cwd)
    staged = [Path(p) for p in out.splitlines() if p] if code == 0 else []
    seen: dict[str, Path] = {}
    for path in [*tracked, *staged]:
        seen[str(path)] = path
    return sorted(seen.values(), key=str)


def uncommitted_count(cwd: Path) -> int | None:
    """How many paths ``git status`` reports as changed or untracked in ``cwd``.

    Ignored files do not count. ``None`` when git cannot answer: not a
    repository, or no git. A reader asking about a checkout somebody else may
    be working in wraps this in :func:`without_optional_locks`.
    """
    code, out, _ = _run(["status", "--porcelain", "--untracked-files=normal"], cwd)
    if code != 0:
        return None
    return len([line for line in out.splitlines() if line.strip()])


def unlanded(cwd: Path, base: str) -> int | None:
    """How much in the folder ``cwd`` never landed on ``base``: the commits of its branch
    that ``base`` has neither as they are nor as the same change, and the files nobody
    committed (DEC_ADR_045_I26B).

    A merge is no change of its own and does not count. ``None`` where git cannot answer.
    Somebody may work in the folder, so it asks :func:`without_optional_locks`.
    """
    with without_optional_locks():
        code, out, _ = _run(["cherry", "--end-of-options", base, "HEAD"], cwd)
        loose = uncommitted_count(cwd) if code == 0 else None
    if loose is None:
        return None
    return sum(line.startswith("+ ") for line in out.splitlines()) + loose


def branch_files(cwd: Path, base: str, tip: str = "HEAD") -> list[Path] | None:
    """Paths touched by commits on ``tip`` since ``base``.

    ``changed_files`` answers for the working tree and the index, which is the
    right question while work is in progress and the wrong one afterwards: a
    commit empties both. Any gate that runs at the END of a phase — when the
    work is, by construction, already committed — therefore sees nothing
    changed unless it also asks this.

    ``None`` means the question could not be answered: no base, an unknown
    ref, an unreadable repository. It carries the same obligation as
    :func:`unpushed_files` — a caller deciding whether to *relax* must treat
    ``None`` as "do not relax", because an unanswered question is not a
    negative answer, and reading it as one turns every unusual repository
    state into an open gate.
    """
    if not base:
        return None
    # ``tip`` defaults to HEAD because the caller is normally standing in the
    # branch's own worktree. It is passed explicitly when it is not: from the
    # main checkout at merge time HEAD *is* the base, and `base...HEAD` is
    # empty — an answer indistinguishable from "this branch changed nothing".
    #
    # Three dots: the merge base, not the tip. Diffing against the tip
    # attributes every commit the base gained since the branch left to this
    # branch, which on a busy base branch is most of the project.
    code, out, _ = _run(["diff", "--name-only", f"{base}...{tip}"], cwd)
    if code != 0:
        return None
    return [Path(p) for p in out.splitlines() if p]


def deleted_files(cwd: Path, base: str = "") -> list[Path] | None:
    """Paths this change REMOVED — working tree, index, and the branch's commits.

    Positive evidence of a deletion, which is a different question from "the
    file is not there". A path can be missing from disk because the change
    deleted it, or because whoever named it spelled it wrong, and only git can
    tell those apart. A caller that reads absence as deletion excuses the
    typo too.

    The commit leg is ``log``, not ``diff``: a path added and then removed on
    the same branch is absent from both endpoints of ``base...HEAD``, so the
    net diff never mentions it, while the commit that removed it still does.
    The cost is that a path deleted and later restored also appears here — so
    a caller must pair this with the file's actual absence, and the two
    together are what make the answer sound.

    Each leg is optional and contributes only what it can read: fewer legs
    mean fewer paths reported, which relaxes nothing. ``None`` is reserved for
    the case where no leg answered at all, and carries the same obligation as
    :func:`branch_files`' ``None`` — a caller deciding whether to *relax* must
    treat it as "do not relax".
    """
    found: set[str] = set()
    answered = False
    legs = [
        ["diff", "--diff-filter=D", "--name-only"],
        ["diff", "--cached", "--diff-filter=D", "--name-only"],
    ]
    if base:
        legs.append(
            [
                "log", "--diff-filter=D", "--name-only",
                "--pretty=format:", f"{base}..HEAD",
            ]
        )
    for args in legs:
        code, out, _ = _run(args, cwd)
        if code != 0:
            continue
        answered = True
        found.update(p for p in out.splitlines() if p.strip())
    if not answered:
        return None
    return [Path(p) for p in sorted(found)]


def file_at(cwd: Path, rev: str, path: str) -> str | None:
    """This path's contents at ``rev``, or ``None`` if they cannot be read.

    ``None`` covers every reason at once — no such revision, the path did not
    exist there, a binary blob that will not decode — and does so on purpose.
    A caller comparing two revisions of a file needs BOTH sides to say
    anything at all; distinguishing why one side is missing would only tempt
    it to proceed on one.
    """
    code, out, _ = _run(["show", f"{rev}:{path}"], cwd)
    if code != 0:
        return None
    return out


#: A commit named by its whole id. Any other name can move to another commit.
_WHOLE_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
#: How many answers about commits are kept, how many bytes of files among them, and how
#: long one of these may be. The page and the watcher run for days.
_KEPT_ANSWERS = 4096
_KEPT_IN_ALL = 64 * 1024 * 1024
_KEPT_BYTES = 1024 * 1024
_answers: OrderedDict[tuple[str, str, str, str], bool | bytes] = OrderedDict()
#: The page and the watcher ask from several threads.
_keeping = threading.Lock()
_kept_bytes = 0
_Answer = TypeVar("_Answer", bool, bytes)


def forget() -> None:
    """Let go of every answer that is kept. For tests that count what git is asked."""
    global _kept_bytes
    with _keeping:
        _answers.clear()
        _kept_bytes = 0


def _size(said: bool | bytes | None) -> int:
    return len(said) if isinstance(said, bytes) else 0


def _held(
    what: str, cwd: Path, rev: str, path: str, ask: Callable[[], _Answer | None]
) -> _Answer | None:
    """``ask``'s answer about what ``rev`` holds, asked once where that cannot change.

    What a commit holds is the same for ever, so a definite answer about one named by
    its whole id is kept: the checks of a landing ask of the same few hundred files,
    rule by rule (BUG_212). ``None`` is git unable to say, which a fetch may mend, and
    is never kept. The oldest go when there are too many.
    """
    if not _WHOLE_ID.fullmatch(rev):
        return ask()
    global _kept_bytes
    key = (what, os.path.abspath(cwd), rev, path)
    with _keeping:
        kept = _answers.get(key)
    if kept is not None:
        return kept     # type: ignore[return-value]
    said = ask()
    if said is not None and (isinstance(said, bool) or len(said) <= _KEPT_BYTES):
        with _keeping:
            _kept_bytes += _size(said) - _size(_answers.get(key))
            _answers[key] = said
            while len(_answers) > _KEPT_ANSWERS or _kept_bytes > _KEPT_IN_ALL:
                _kept_bytes -= _size(_answers.popitem(last=False)[1])
    return said


def _is_revision(cwd: Path, rev: str) -> bool:
    """Whether ``rev`` names a commit here. A name opening with ``-`` never
    reaches git, where it would be read as an option."""
    if not rev or rev.startswith("-"):
        return False
    code, _, _ = _run(["rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"], cwd)
    return code == 0


def merge_base(cwd: Path, base: str, tip: str = "HEAD") -> str | None:
    """The commit ``tip`` left ``base`` at, or ``None`` if git cannot say.

    The point a change is measured from: what the base gained after the
    branch left is not the branch's (the three-dot rule ``branch_files``
    keeps).
    """
    if not _is_revision(cwd, base) or not _is_revision(cwd, tip):
        return None
    code, out, _ = _run(["merge-base", base, tip], cwd)
    return out if code == 0 and out else None


def exists_at(cwd: Path, rev: str, path: str) -> bool | None:
    """Whether ``path`` was a file at ``rev``: ``True``, ``False``, or ``None``.

    The question :func:`file_at` cannot answer, because its ``None`` merges
    "the path was absent" with "the revision could not be read". A caller
    deciding that a file is NEW on a branch needs the first alone, and must
    read the second as unanswered. A directory is not a file. The path is
    read literally, never as a pathspec glob, from the top of the tree.
    """
    return _held("exists", cwd, rev, path, lambda: _asked_exists(cwd, rev, path))


def _asked_exists(cwd: Path, rev: str, path: str) -> bool | None:
    if not path or not _is_revision(cwd, rev):
        return None
    code, out = _run_bytes(
        ["--literal-pathspecs", "ls-tree", "--full-tree", "-z", rev, "--", path], cwd
    )
    if code != 0:
        return None
    for entry in out.split(b"\0"):
        meta, _, name = entry.partition(b"\t")
        if name.decode("utf-8", "surrogateescape") == path:
            return meta.split(b" ")[1:2] == [b"blob"]
    return False


def is_ignored(cwd: Path, path: str) -> bool | None:
    """Whether git ignores the untracked ``path``: ``True``, ``False``, or ``None``.

    Any ignore source counts: ``.gitignore``, ``.git/info/exclude`` or the
    global excludes file. A tracked path is never ignored. ``None`` is git
    unable to answer, outside a repository for one.
    """
    code, _, _ = _run(["check-ignore", "-q", "--", path], cwd)
    if code in (0, 1):
        return code == 0
    return None


def blob_at(cwd: Path, rev: str, path: str) -> bytes | None:
    """The exact bytes of ``path`` at ``rev``, unstripped, or ``None``.

    :func:`file_at` strips and decodes, which a comparison of two revisions
    tolerates and a reduction to executable text should not have to.
    """
    return _held("blob", cwd, rev, path, lambda: _asked_blob(cwd, rev, path))


def _asked_blob(cwd: Path, rev: str, path: str) -> bytes | None:
    if not path or not _is_revision(cwd, rev):
        return None
    code, out = _run_bytes(["show", f"{rev}:{path}"], cwd)
    return out if code == 0 else None


@dataclass(frozen=True)
class Commit:
    """A commit of a checkout, and what a sentence calls it (Value Object,
    ``patterns.rst#domain.value-object``)."""

    tree: Path
    point: str
    named: str


@dataclass(frozen=True)
class AddedLines:
    """The lines a change added to one file, by their working-tree numbers.

    ``whole`` is a file git does not track yet: every line it has is added,
    and none of them needs counting to say so.
    """

    lines: frozenset[int] = frozenset()
    whole: bool = False

    def __contains__(self, number: object) -> bool:
        return self.whole or number in self.lines


#: A hunk header of a zero-context diff: the new side's first line and count.
_HUNK = re.compile(rb"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
#: Git's C-style escapes in a quoted path.
_ESCAPES = {
    "a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r",
    '"': '"', "\\": "\\",
}


def changed_lines(cwd: Path, base: str) -> dict[str, AddedLines] | None:
    """Every file this change touched, and the lines it added to each.

    Measured from the merge base of ``base`` and ``HEAD`` to the working
    tree, so committed, staged and unstaged work all count, and what the base
    gained after the branch left does not. A file nobody tracks yet is
    counted whole. A file the change touched without adding a line (one it
    deleted, a binary, a line it only removed) is a key with no lines, so the
    keys answer "which files did this change touch" by git's own account,
    and the values answer "which lines did it add". Renames are not followed:
    a moved file's every line is added at its new path.

    Paths are spelled from the top of the tree, as every other diff answer
    in this module is. ``None`` when git cannot answer, which relaxes
    nothing.
    """
    mb = merge_base(cwd, base)
    top = toplevel(cwd)
    if mb is None or top is None:
        return None
    names = _changed_names(top, mb)
    if names is None:
        return None
    tracked, untracked = names
    code, patch = _run_bytes(
        [
            "-c", "core.quotePath=false", "diff", "--no-color", "--no-ext-diff", "--no-renames", "-U0",
            "--src-prefix=a/", "--dst-prefix=b/", mb, "--",
        ],
        top,
    )
    if code != 0:
        return None
    added = _added_by_patch(patch)
    if added is None:
        return None
    result = {name: AddedLines(lines=frozenset(added.get(name, ()))) for name in tracked}
    for name in untracked:
        result[name] = AddedLines(whole=True)
    return result


def _changed_names(top: Path, point: str) -> tuple[list[str], list[str]] | None:
    """The paths that differ from the commit ``point`` to the working tree,
    renames not followed, and those git does not track; ``None`` when git
    cannot answer."""
    code, tracked = _run_bytes(["diff", "--no-renames", "--name-only", "-z", point, "--"], top)
    if code != 0:
        return None
    code, untracked = _run_bytes(["ls-files", "--others", "--exclude-standard", "-z"], top)
    return None if code != 0 else (_nul_separated(tracked), _nul_separated(untracked))


def change_digest(cwd: Path, base: str) -> str | None:
    """One digest of the change itself: every file :func:`changed_lines` names,
    by path and by what is on disk now (its content, its executable bit, or
    that it is gone).

    Unlike :func:`tree_signature` it names no commit, so a commit, a squash or
    a rebase that leaves those files as they were, and an edit made and
    reverted, are the same change (DEC_ADR_040_B203). ``None`` when git cannot
    answer, which a caller asking whether a change differs must not read as
    "it does".
    """
    import hashlib

    mb, top = merge_base(cwd, base), toplevel(cwd)
    names = _changed_names(top, mb) if mb is not None and top is not None else None
    if names is None:
        return None
    digest = hashlib.sha256()
    for name in sorted({*names[0], *names[1]}):
        entry = _entry_digest(top / name)
        if entry is None:
            return None
        digest.update(name.encode("utf-8", "surrogateescape") + b"\0" + entry + b"\0")
    return digest.hexdigest()[:12]


# -- a change over a base branch that moved (ADR-046 D17) -------------------------

#: How every diff here is asked for: git's own words, no rename followed.
_PLAIN_DIFF = ("-c", "core.quotePath=false", "diff", "--no-color", "--no-ext-diff", "--no-renames")


class Hunk(NamedTuple):
    """One place where two versions of a file differ (a value): the first line
    and the count on the old side, and on the new one. A count of 0 on the old
    side is an insertion after that line."""

    old: int
    taken: int
    new: int
    put: int


@dataclass(frozen=True)
class Replayed:
    """What a :func:`replay` did (a value)."""

    ok: bool
    #: What git said when it stopped.
    said: str = ""
    #: The files where both sides changed the same lines.
    met: tuple[str, ...] = ()
    #: The branch and its commits are exactly as they were.
    undone: bool = True


def _raw_changes(cwd: Path, start: str, end: str) -> dict[str, tuple[str, str, str, str]] | None:
    """Per path that differs between two commits: its mode and git's name for
    its content, before and after. ``None`` when git cannot answer."""
    if not _is_revision(cwd, start) or not _is_revision(cwd, end):
        return None
    code, out = _run_bytes([*_PLAIN_DIFF, "--raw", "--no-abbrev", "-z", start, end, "--"], cwd)
    if code != 0:
        return None
    fields = _nul_separated(out)
    found: dict[str, tuple[str, str, str, str]] = {}
    for meta, path in zip(fields[::2], fields[1::2], strict=True):
        before, after, old, new = meta.removeprefix(":").split(" ")[:4]
        found[path] = (before, after, old, new)
    return found


def changed_blobs(cwd: Path, start: str, end: str) -> dict[str, tuple[str | None, str | None]] | None:
    """Every path that differs between the commits ``start`` and ``end``, with
    git's name for its content in each; ``None`` for a commit that lacks it.

    A rename is the old path gone and the new one there. ``None`` when git
    cannot answer.
    """
    raw = _raw_changes(cwd, start, end)
    if raw is None:
        return None
    return {path: (old if old.strip("0") else None, new if new.strip("0") else None)
            for path, (_before, _after, old, new) in raw.items()}


def own_change(cwd: Path, start: str, end: str) -> dict[str, tuple[str, ...]] | None:
    """What the commits from ``start`` to ``end`` do to each file they touch:
    its modes, then the lines they remove and add, each with its sign, in order.

    Where in the file the lines lie is left out, so the same change on a base
    that moved compares equal. A file git shows no lines of (a binary, a mode
    alone) is told by its content before and after. ``None`` when git cannot
    answer.
    """
    raw = _raw_changes(cwd, start, end)
    if raw is None:
        return None
    code, patch = _run_bytes(
        [*_PLAIN_DIFF, "-U0", "--src-prefix=a/", "--dst-prefix=b/", start, end, "--"], cwd)
    if code != 0:
        return None
    lines: dict[str, list[str]] = {}
    for path, body in _file_patches(patch):
        if path is None:
            return None
        lines[path] = [line.decode("utf-8", "surrogateescape") for line in body
                       if line[:1] in (b"-", b"+", b"\\")]
    return {path: (f"{before} {after}", *(lines.get(path) or (old, new)))
            for path, (before, after, old, new) in raw.items()}


def line_moves(
    cwd: Path, old: str, new: str, paths: Sequence[str]
) -> dict[str, tuple[Hunk, ...]] | None:
    """Where each of ``paths`` differs between two commits, first place first.
    A path that does not differ is left out. ``None`` when git cannot answer."""
    if not _is_revision(cwd, old) or not _is_revision(cwd, new):
        return None
    if not paths:
        return {}
    code, patch = _run_bytes(
        ["--literal-pathspecs", *_PLAIN_DIFF, "-U0", "--src-prefix=a/", "--dst-prefix=b/",
         old, new, "--", *paths], cwd)
    if code != 0:
        return None
    moves: dict[str, tuple[Hunk, ...]] = {}
    for path, body in _file_patches(patch):
        if path is None:
            return None
        found = [_BOTH_SIDES.match(line) for line in body]
        moves[path] = tuple(
            Hunk(int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1)) for m in found if m)
    return moves


#: A hunk header, both sides: the first line and the count, 1 where unsaid.
_BOTH_SIDES = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _file_patches(patch: bytes) -> Iterator[tuple[str | None, list[bytes]]]:
    """Each file of a zero-context patch that has hunks: its path, ``None`` for
    a header that cannot be spelled, and its hunks' lines, headers included."""
    path: str | None = None
    named, in_header = False, True
    body: list[bytes] = []
    for line in [*patch.split(b"\n"), b"diff --git "]:
        if line.startswith(b"diff --git "):
            if body:
                yield path, body
            path, body, named, in_header = None, [], False, True
        elif in_header and line[:4] in (b"--- ", b"+++ ") and not named:
            spelled = _patch_path(line[4:].replace(b"a/", b"b/", 1) if line[:4] == b"--- "
                                  else line[4:])
            # A new file has no old side and a deleted one no new side.
            if isinstance(spelled, str):
                path, named = spelled, True
        elif line.startswith(b"@@ ") or not in_header:
            in_header = False
            body.append(line)


def changed_since(cwd: Path, base: str) -> set[str] | None:
    """Every file that differs from the commit where the branch left ``base``, committed
    or not, those git does not track among them. ``None`` when git cannot answer."""
    top, point = toplevel(cwd), merge_base(cwd, base)
    names = _changed_names(top, point) if top is not None and point is not None else None
    return None if names is None else {*names[0], *names[1]}


# -- a change sent from one working tree to another (ADR-046 D14) --------------------


class Touched(NamedTuple):
    """One file a patch touches (a value), and what it does to it besides lines."""

    path: str
    #: Words for what is no change of lines: a binary, a mode, a link; empty for none.
    more: str = ""


#: What ``git apply --summary`` says of a file that is only made or taken away.
_PLAIN_SUMMARY = re.compile(r"(?:create|delete) mode 100644 ")


def patch_of(cwd: Path, base: str, paths: Sequence[str]) -> bytes | None:
    """What ``paths`` differ by from the commit ``base`` in the working tree in ``cwd``,
    new and deleted files included; empty where they do not. ``None`` when git cannot say.

    Read through an index of its own, made in the git folder and removed again, so what
    the session has staged stays as it is. A path that is nowhere is left out.
    """
    top = toplevel(cwd)
    code, folder = _run_bytes(["rev-parse", "--absolute-git-dir"], cwd)
    if top is None or code != 0:
        return None
    index = Path(folder.decode("utf-8", "surrogateescape").strip()) / f"patch-{os.getpid()}.index"
    known = [p for p in paths if os.path.lexists(top / p) or exists_at(top, base, p)]
    if not known:
        return b""
    try:
        for args in (["read-tree", base],
                     ["--literal-pathspecs", "add", "--all", "--force", "--", *known]):
            if _run_bytes(args, top, index=index)[0] != 0:
                return None
        code, patch = _run_bytes(
            ["--literal-pathspecs", *_PLAIN_DIFF, "--no-textconv", "--full-index", "--cached",
             "--src-prefix=a/", "--dst-prefix=b/", base, "--", *known], top, index=index)
        return patch if code == 0 else None
    finally:
        for left in (index, index.with_name(f"{index.name}.lock")):
            left.unlink(missing_ok=True)


def patch_touches(cwd: Path, patch: bytes) -> list[Touched] | None:
    """The files ``patch`` touches and what else than lines it does to them, as ``git
    apply`` reads it. ``None`` when git reads no patch in it."""
    top = toplevel(cwd)
    if top is None or not patch.strip():
        return None
    code, counted = _run_bytes(["apply", "--numstat", "-z", "-"], top, given=patch)
    whole = _odd_summary(top, patch)
    if code != 0 or whole is None or not counted:
        return None
    rows = [row.split("\t", 2) for row in _nul_separated(counted)]
    odd = {path: _odd_summary(top, patch, path) if whole else "" for _a, _t, path in rows}
    if whole and not any(odd.values()):
        odd = dict.fromkeys(odd, whole)  # git tells it of none by its name: of every one, then
    return [Touched(path, "; ".join(
        w for w in ("a binary" if added == "-" else "", _in_words(odd[path] or "")) if w))
        for added, _taken, path in rows]


def _odd_summary(top: Path, patch: bytes, path: str | None = None) -> str | None:
    """What ``git apply --summary`` says of ``patch``, or of the one file ``path`` in it,
    besides plain files made and taken away. ``None`` when git cannot say."""
    # A name is a pattern to git, so what would be special in it is taken as it is.
    named = re.sub(r"([\\*?\[])", r"\\\1", path or "")
    only = [] if path is None else [f"--include={named}"]
    code, summary = _run_bytes(
        ["-c", "core.quotePath=false", "apply", "--summary", *only, "-"], top, given=patch)
    if code != 0:
        return None
    lines = [line.strip() for line in summary.decode("utf-8", "surrogateescape").splitlines()]
    return "; ".join(line for line in lines if line and not _PLAIN_SUMMARY.match(line))


def _in_words(summary: str) -> str:
    """What ``git apply --summary`` says besides plain files, with what it means."""
    if not summary:
        return ""
    kind = "a link" if "mode 120000" in summary else (
        "another repository" if "mode 160000" in summary else "a mode or a name")
    return f"{kind} ({summary})"


def apply_patch(cwd: Path, patch: bytes, *, check: bool = False,
                reverse: bool = False) -> tuple[bool, str]:
    """Put ``patch`` into the working tree in ``cwd``, whole or not at all: whether it
    went, and what git said. A WRITE, unless ``check`` only asks whether it fits;
    ``reverse`` asks or does the opposite. The index is not touched."""
    top = toplevel(cwd)
    if top is None:
        return False, "this is no git working tree"
    way = [*(["--check"] if check else []), *(["--reverse"] if reverse else [])]
    try:
        proc = subprocess.run(
            ["git", "apply", "--whitespace=nowarn", *way, "-"], cwd=str(top),
            capture_output=True, input=patch, timeout=30, check=False, env=repository_env(top))
    except (OSError, subprocess.TimeoutExpired):
        return False, "git unavailable"
    return proc.returncode == 0, proc.stderr.decode("utf-8", "replace").strip()


def lines_added(patch: bytes) -> dict[str, list[str]] | None:
    """The lines ``patch`` adds, by file; ``None`` for a header that cannot be spelled."""
    found: dict[str, list[str]] = {}
    for path, body in _file_patches(patch):
        if path is None:
            return None
        found[path] = [line[1:].decode("utf-8", "replace") for line in body if line[:1] == b"+"]
    return found


def uncommitted_blobs(cwd: Path) -> dict[str, str | None] | None:
    """Every file that differs from the last commit or that git does not track,
    with git's name for the content it would commit; ``None`` for one that is
    gone. A link and a folder have no such name and get an empty one. Writes
    nothing. ``None`` when git cannot answer.
    """
    top = toplevel(cwd)
    names = _changed_names(top, "HEAD") if top is not None else None
    if top is None or names is None:
        return None
    found: dict[str, str | None] = {}
    files: list[str] = []
    for name in sorted({*names[0], *names[1]}):
        path = top / name
        if path.is_symlink() or path.is_dir():
            found[name] = ""
        elif not path.exists():
            found[name] = None
        elif "\n" in name:
            return None
        else:
            files.append(name)
    if files:
        code, out = _run_bytes(
            ["hash-object", "--stdin-paths"], top,
            given="".join(f"{name}\n" for name in files).encode("utf-8", "surrogateescape"))
        blobs = out.decode("ascii", "replace").split()
        if code != 0 or len(blobs) != len(files):
            return None
        found.update(zip(files, blobs, strict=True))
    return found


def _nul_separated(data: bytes) -> list[str]:
    return [p.decode("utf-8", "surrogateescape") for p in data.split(b"\0") if p]


def _added_by_patch(patch: bytes) -> dict[str, set[int]] | None:
    """The added line numbers per file, read from a zero-context patch.

    A ``+++`` line names the file only inside a header: in a hunk the same
    bytes are an added line whose text begins ``++``. ``None`` for a header
    this reader cannot spell, rather than lines filed under a wrong name.
    """
    added: dict[str, set[int]] = {}
    current: str | None = None
    in_header = False
    for line in patch.split(b"\n"):
        if line.startswith(b"diff --git "):
            in_header, current = True, None
            continue
        if in_header and line.startswith(b"+++ "):
            current = _patch_path(line[4:])
            if current is False:
                return None
            continue
        hunk = _HUNK.match(line)
        if hunk is None:
            continue
        in_header = False
        first, count = int(hunk.group(1)), int(hunk.group(2) or 1)
        if current and count:
            added.setdefault(current, set()).update(range(first, first + count))
    return added


def _patch_path(raw: bytes) -> str | None | bool:
    """A ``+++`` header's path: the name, ``None`` for /dev/null, ``False``
    when it cannot be read."""
    text = raw.decode("utf-8", "surrogateescape")
    if text == "/dev/null":
        return None
    if text.startswith('"'):
        text = _unquote(text)
        if text is None:
            return False
    else:
        # Git ends a name that has a space in it with a tab.
        text = text.removesuffix("\t")
    return text[2:] if text.startswith("b/") else False


def _unquote(text: str) -> str | None:
    """Git's C-style quoting undone: escapes and octal bytes, decoded as UTF-8."""
    if len(text) < 2 or not text.endswith('"'):
        return None
    body, out, i = text[1:-1], bytearray(), 0
    while i < len(body):
        char = body[i]
        if char != "\\":
            out += char.encode("utf-8", "surrogateescape")
            i += 1
            continue
        nxt = body[i + 1 : i + 2]
        if nxt in _ESCAPES:
            out += _ESCAPES[nxt].encode()
            i += 2
        elif re.fullmatch(r"[0-7]{3}", body[i + 1 : i + 4]):
            out.append(int(body[i + 1 : i + 4], 8))
            i += 4
        else:
            return None
    return out.decode("utf-8", "surrogateescape")


def renamed_files(cwd: Path, base: str) -> dict[str, str] | None:
    """Every rename git detects in this change, old path to new.

    Measured as :func:`changed_lines` measures, from the merge base of
    ``base`` and ``HEAD`` to the working tree, so a committed, a staged and an
    unstaged rename all count, and a rename the base made after the branch
    left does not. Detection is git's own (``-M``), asked explicitly so the
    answer does not depend on ``diff.renames``. A file nobody tracks is
    outside the diff, so a move whose destination is untracked is not a
    rename until it is staged. Copies are not renames.

    Paths are spelled from the top of the tree, read with ``-z`` so none is
    quoted. ``None`` when git cannot answer, or when the listing cannot be
    read, never a smaller answer: a
    rename missed reads as a deleted file and an added one.
    """
    mb = merge_base(cwd, base)
    top = toplevel(cwd)
    if mb is None or top is None:
        return None
    code, out = _run_bytes(
        ["diff", "-M", "--name-status", "-z", mb, "--"], top
    )
    if code != 0:
        return None
    fields = _nul_separated(out)
    renames: dict[str, str] = {}
    i = 0
    while i < len(fields):
        status = fields[i]
        width = 3 if status[:1] in ("R", "C") else 2
        if i + width > len(fields):
            return None
        if status[:1] == "R":
            renames[fields[i + 1]] = fields[i + 2]
        i += width
    return renames


def tracked_files(cwd: Path) -> list[str] | None:
    """Every file the index tracks, spelled from the top of the tree.

    What ``guidelines baseline --record`` scans: a staged new file counts, an
    untracked one does not, and a file deleted from the working tree but not
    from the index is still listed (the caller asks the tree whether it is a
    file). Read with ``-z``, so no path is quoted. ``None`` when git cannot
    answer, which relaxes nothing.
    """
    top = toplevel(cwd)
    if top is None:
        return None
    code, out = _run_bytes(["ls-files", "--cached", "-z"], top)
    if code != 0:
        return None
    return _nul_separated(out)


def resolve_commit(cwd: Path, rev: str) -> str | None:
    """The full hash of the commit ``rev`` names, or ``None`` if it names none.

    ``None`` also covers git being absent and ``cwd`` not being a repository,
    so a caller recording ``rev`` as evidence refuses rather than storing a
    string nothing can check. A name opening with ``-`` is never handed to git,
    where it would be read as an option.
    """
    rev = (rev or "").strip()
    if not rev or rev.startswith("-"):
        return None
    code, out, _ = _run(["rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"], cwd)
    return out if code == 0 and out else None


def tree_signature(cwd: Path) -> tuple[str, str] | None:
    """The tree in ``cwd`` as a step run judges it (ADR-021 D3): its commit,
    and a digest of everything uncommitted.

    The digest covers ``git diff HEAD`` (staged and unstaged alike, binary
    content included) and every untracked file git does not ignore, by path
    and content. Two trees with one commit and one digest hold the same
    files, so a run recorded over one counts for the other, and a run from
    before the last edit, committed or not, does not. ``None`` when git
    cannot answer: no repository, or no commit yet.

    It also covers what those two reads leave out (ADR-026 D1, a receipt never
    vouches for content it did not hash): an untracked file's executable bit,
    an untracked symlink's target, the contents of a submodule or an embedded
    repository (signed the same way, recursively), and a tracked file git is
    told not to look at (``--assume-unchanged``, ``--skip-worktree``), hashed
    from disk. A file ``.gitignore`` names stays out, and so does the index:
    staging changes no file on disk. A plain untracked file hashes as it
    always has, so a record taken before these were added still matches.
    """
    commit = resolve_commit(cwd, "HEAD")
    if commit is None:
        return None
    digest = _uncommitted_digest(Path(cwd), commit)
    return None if digest is None else (commit, digest)


def _uncommitted_digest(cwd: Path, commit: str | None) -> str | None:
    """The digest half of :func:`tree_signature`; ``None`` when git cannot
    answer. ``commit`` is ``None`` for a repository with no commit yet, which
    only an embedded repository is allowed to be."""
    import hashlib

    digest = hashlib.sha256()
    if commit is not None:
        code, diff = _run_bytes(
            ["diff", "HEAD", "--binary", "--no-color", "--no-ext-diff"], cwd
        )
        if code != 0:
            return None
        digest.update(diff)
    code, listed = _run_bytes(["ls-files", "--others", "--exclude-standard", "-z"], cwd)
    if code != 0:
        return None
    for rel in sorted(_nul_separated(listed)):
        entry = _entry_digest(cwd / rel)
        if entry is None:
            return None
        digest.update(b"\0untracked\0" + rel.encode("utf-8", "surrogateescape") + b"\0")
        digest.update(entry)
    code, tagged = _run_bytes(["ls-files", "-v", "-z"], cwd)
    if code != 0:
        return None
    hidden = sorted(
        rel[2:]
        for rel in _nul_separated(tagged)
        if len(rel) > 2 and (rel[0].islower() or rel[0] == "S")
    )
    for rel in hidden:
        entry = _entry_digest(cwd / rel)
        if entry is None:
            return None
        digest.update(b"\0hidden\0" + rel.encode("utf-8", "surrogateescape") + b"\0")
        digest.update(entry)
    code, staged = _run_bytes(["ls-files", "--stage", "-z"], cwd)
    if code != 0:
        return None
    for line in sorted(_nul_separated(staged)):
        if not line.startswith("160000 ") or "\t" not in line:
            continue
        rel = line.split("\t", 1)[1]
        if not (cwd / rel / ".git").exists():
            continue  # not checked out: git diff HEAD already names its commit
        inner = _nested_digest(cwd / rel)
        if inner is None:
            return None
        digest.update(b"\0submodule\0" + rel.encode("utf-8", "surrogateescape") + b"\0")
        digest.update(inner)
    return digest.hexdigest()


def _nested_digest(path: Path) -> bytes | None:
    """A submodule's or an embedded repository's state: its commit and digest."""
    commit = resolve_commit(path, "HEAD")
    inner = _uncommitted_digest(path, commit)
    if inner is None:
        return None
    return f"{commit or ''}\0{inner}".encode()


def _entry_digest(path: Path) -> bytes | None:
    """One file as the signature hashes it, without following a symlink.

    A plain file is the SHA-256 of its content, exactly as before; an
    executable one is marked; a symlink is its target; a directory, which
    ``ls-files --others`` lists only for an embedded repository, is that
    repository's own signature. ``None`` for a directory that is no
    repository, which no reading here can sign.
    """
    import hashlib
    import stat

    try:
        st = path.lstat()
    except OSError:
        return b"absent"
    if stat.S_ISLNK(st.st_mode):
        try:
            return b"symlink\0" + os.fsencode(os.readlink(path))
        except OSError:
            return b"unreadable"
    if stat.S_ISDIR(st.st_mode):
        if not (path / ".git").exists():
            return None
        inner = _nested_digest(path)
        return None if inner is None else b"repository\0" + inner
    try:
        content = hashlib.sha256(path.read_bytes()).digest()
    except OSError:
        return b"unreadable"
    if st.st_mode & 0o111:
        return b"executable\0" + content
    return content


def unpushed_files(cwd: Path) -> list[Path] | None:
    """Paths touched by commits the upstream does not have yet.

    ``None`` means the question could not be answered — no upstream configured,
    a detached head, an unreadable repository. A caller deciding whether to
    *relax* a rule must treat ``None`` as "do not relax": an unanswered
    question is not a negative answer, and reading it as one turns every
    unusual repository state into an open gate.
    """
    code, upstream, _ = _run(
        ["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], cwd
    )
    if code != 0 or not upstream.strip():
        return None
    code, out, _ = _run(["diff", "--name-only", f"{upstream.strip()}...HEAD"], cwd)
    if code != 0:
        return None
    return [Path(p) for p in out.splitlines() if p]


def branch_is_merged_into(cwd: Path, branch: str, target: str) -> bool:
    code, out, _ = _run(["branch", "--contains", branch, "--list", target], cwd)
    return code == 0 and bool(out.strip())


def is_ancestor(cwd: Path, ancestor: str, descendant: str) -> bool | None:
    """Is ``ancestor`` contained in ``descendant``'s history (or the same commit)?

    ``None`` when git cannot say: a name that resolves to no commit, or one
    opening with ``-``, which is never handed to git as an option. A landing
    record checked against git (ADR-014 D6) must stop on ``None``, never read
    it as "contained".
    """
    if not ancestor or not descendant or ancestor.startswith("-") or descendant.startswith("-"):
        return None
    if resolve_commit(cwd, ancestor) is None or resolve_commit(cwd, descendant) is None:
        return None
    code, _out, _err = _run(["merge-base", "--is-ancestor", ancestor, descendant], cwd)
    if code in (0, 1):
        return code == 0
    return None


def commit_lines(
    cwd: Path, start: str, end: str, paths: Sequence[str] = ()
) -> list[str] | None:
    """``<sha> <subject>`` for each commit in ``start..end``, newest first,
    kept to those touching ``paths`` when any are named; ``None`` when git
    cannot read the range."""
    if not start or not end or start.startswith("-") or end.startswith("-"):
        return None
    args = ["log", "--format=%H %s", f"{start}..{end}"]
    if paths:
        args += ["--", *paths]
    code, out, _err = _run(args, cwd)
    return None if code != 0 else [line for line in out.splitlines() if line.strip()]


def commits_ahead(cwd: Path, branch: str, upstream: str) -> int | None:
    code, out, _ = _run(["rev-list", "--count", f"{upstream}..{branch}"], cwd)
    if code != 0 or not out.isdigit():
        return None
    return int(out)


def commit_messages(cwd: Path, base: str, tip: str = "HEAD") -> str | None:
    """Every message of the commits on ``tip`` since ``base``, joined, or
    ``None`` when git cannot say (an unknown base, an unreadable repository)."""
    code, out, _err = _run(["log", "--format=%B", f"{base}..{tip}"], cwd)
    return out if code == 0 else None


def last_commit_message(cwd: Path) -> str:
    return _run(["log", "-1", "--format=%B"], cwd)[1]


def _status_lines(cwd: Path, args: list[str]) -> list[str] | None:
    """``git status --porcelain`` lines, unstripped: the first column is data."""
    code, out = _run_bytes(["status", "--porcelain", *args], cwd)
    if code != 0:
        return None
    return [line for line in out.decode("utf-8", "replace").splitlines() if line.strip()]


def tracked_changes(cwd: Path) -> list[str] | None:
    """Tracked paths whose working tree or index differs from ``HEAD``.

    Untracked files are not counted: a staged new file is (it is in the index),
    a file nobody has added is not. ``None`` when git cannot answer, which a
    caller deciding whether a tree is clean must read as "not known to be".
    """
    lines = _status_lines(cwd, ["--untracked-files=no"])
    return None if lines is None else [line[3:] for line in lines]


def status_paths(cwd: Path, pathspec: str) -> set[str] | None:
    """Every ``git status`` line under ``pathspec``, untracked files included.

    Lines rather than bare paths, so a file that was untracked before and is
    still untracked after an edit compares equal, while a tracked file that
    became modified does not. ``None`` when git cannot answer.
    """
    lines = _status_lines(cwd, ["--untracked-files=all", "--", pathspec])
    return None if lines is None else set(lines)


def tree_paths(cwd: Path, ref: str, directory: str) -> list[str] | None:
    """The file paths committed under ``directory`` at ``ref``.

    Read from the commit, never from the working tree, so an uncommitted file
    is not in the answer. An absent directory is an empty list; ``None`` means
    the ref could not be read.
    """
    if not ref or ref.startswith("-"):
        return None
    code, _, _ = _run(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd)
    if code != 0:
        return None
    prefix = directory.strip("/")
    code, out, _ = _run(
        ["ls-tree", "-r", "--name-only", "--full-tree", ref, "--", f"{prefix}/"], cwd
    )
    if code != 0:
        return None
    return [line for line in out.splitlines() if line.strip()]


def commit_only(
    cwd: Path, paths: list[str], message: str, *, force: bool = False
) -> tuple[bool, str]:
    """Commit exactly ``paths`` and nothing else that may be staged. A WRITE.

    One of this module's writes, each named as one (ADR-010 D9): the sweep commits
    its own record and the items it filed. The paths are added first, because
    ``--only`` refuses a path git does not yet track; ``--only`` then commits
    those paths alone, leaving anything else in the index where it was. It
    never pushes. ``force`` adds a path git ignores, which ``store migrate
    --to repo`` commits: the local wiring it makes committed is listed in
    ``.git/info/exclude`` until the move lands (ADR-020 D3). Returns
    ``(committed, git's own output)``.
    """
    if not paths:
        return False, "nothing to commit"
    code, out, err = _run(["add", *(["--force"] if force else []), "--", *paths], cwd)
    if code != 0:
        return False, err or out
    code, out, err = _run(["commit", "--only", "-m", message, "--", *paths], cwd)
    return code == 0, (out if code == 0 else (err or out))


def commit_changed(cwd: Path, paths: Sequence[str], message: str) -> str | None:
    """Commit those of ``paths`` that changed, and nothing else. A WRITE.

    ADR-035 D6 and ADR-036 D2: a data record committed where it is written,
    a data store's queue or a backlog in the main checkout. ``paths`` are
    pathspecs relative to ``cwd``; only what ``changed_under`` reports under
    them is committed, through :func:`commit_only`, so anything else the
    index holds stays staged and uncommitted. The checkout's hooks run (never
    ``--no-verify``). Nothing changed is no commit. Returns ``None`` when it
    committed or had nothing to commit, else why not, as a value: the caller
    has written the record already and never fails because of this.
    """
    if not paths:
        return None
    changed = changed_under(cwd, list(paths))
    if changed is None:
        return f"git could not say what changed in {cwd}; nothing was committed"
    if not changed:
        return None
    done, said = commit_only(cwd, sorted(set(changed)), message)
    return None if done else (said or "git refused the commit")


#: What git keeps in a checkout's own directory while something is under way.
_UNDER_WAY = ("MERGE_HEAD", "rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD", "REVERT_HEAD")


def under_way(cwd: Path) -> bool | None:
    """Is a merge, a rebase or another git command under way in this checkout,
    so that a commit now would be part of it, or be refused (ADR-045 I17)?
    ``None`` when git cannot answer."""
    code, out, _ = _run(["rev-parse", "--absolute-git-dir"], cwd)
    if code != 0 or not out:
        return None
    return any((Path(out) / name).exists() for name in (*_UNDER_WAY, "index.lock"))


def set_local_config(cwd: Path, key: str, value: str) -> tuple[bool, str]:
    """Set ``key`` in the repository's local git config. A WRITE.

    A write, named as one (ADR-014 D4): ``store link``
    records the repository's ``invariant.id`` here, which every linked
    worktree reads, a move keeps and a clone does not copy. Returns ``(set,
    git's own output)``.
    """
    code, out, err = _run(["config", "--local", key, value], cwd)
    return code == 0, (out if code == 0 else (err or out or f"git exited {code}"))


def init_repository(cwd: Path) -> tuple[bool, str]:
    """Make ``cwd`` a new git repository. A WRITE.

    Named as one (ADR-014 D2): ``store init`` creates a store, which is a git
    repository. Nothing is added or committed. Returns ``(made, git's own
    output)``.
    """
    code, out, err = _run(["init", "-q"], cwd)
    return code == 0, (out if code == 0 else (err or out or f"git exited {code}"))


def diff_names(cwd: Path, start: str, end: str) -> list[str] | None:
    """The paths that differ between the commits ``start`` and ``end``.

    Two endpoints, not a merge base: a docs-lock span (ADR-014 D5) is a stretch
    of the store's own main line, so what changed across it is the plain diff.
    ``None`` when git cannot answer.
    """
    if not start or not end or start.startswith("-") or end.startswith("-"):
        return None
    code, out = _run_bytes(["diff", "--name-only", "-z", start, end], cwd)
    return None if code != 0 else _nul_separated(out)


def dirty_paths(cwd: Path) -> list[str] | None:
    """Every path ``git status`` reports changed or untracked, each file named.

    Untracked directories are listed file by file, so a new file inside a
    docs-lock unit is seen as that file. ``None`` when git cannot answer.
    """
    code, out = _run_bytes(["status", "--porcelain", "-z", "--untracked-files=all"], cwd)
    if code != 0:
        return None
    entries = _nul_separated(out)
    paths: list[str] = []
    skip = False
    for entry in entries:
        if skip:
            skip = False
            continue
        if len(entry) < 4:
            continue
        paths.append(entry[3:])
        # A rename or copy carries its source as the next entry.
        if entry[0] in "RC":
            skip = True
    return paths


# -- a store's remote (ADR-014 D7) -------------------------------------------

#: What a call that talks to a remote runs under: no credential prompt, and an
#: ssh that never asks a question, so a remote that would ask counts as
#: unreachable instead of hanging the command (ADR-014 D7).
_REMOTE_ENV = {"GIT_TERMINAL_PROMPT": "0"}
_BATCH_SSH = "ssh -o BatchMode=yes"


def _remote_env(cwd: Path | str) -> dict[str, str]:
    env = {**repository_env(cwd), **_REMOTE_ENV}
    env.setdefault("GIT_SSH_COMMAND", _BATCH_SSH)
    return env


def _run_remote(args: list[str], cwd: Path, timeout: float) -> tuple[int, str, str]:
    """A git call that may reach a remote: no prompt, and ``timeout`` seconds.

    A time limit reached is git unable to answer, which is what a caller
    asking "could the remote be reached" must hear.
    """
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=_remote_env(cwd),
        )
    except subprocess.TimeoutExpired:
        return 1, "", f"no answer from the remote within {timeout:g}s"
    except (OSError, UnicodeDecodeError) as exc:
        return 1, "", f"git unavailable: {exc}"
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def config_value(cwd: Path, key: str) -> str | None:
    """One value of the repository's git config, or ``None`` when unset."""
    code, out, _ = _run(["config", "--get", key], cwd)
    return out if code == 0 and out else None


def remotes(cwd: Path) -> list[str] | None:
    """The repository's remotes by name; ``None`` when git cannot answer."""
    code, out, _ = _run(["remote"], cwd)
    return None if code != 0 else [line for line in out.splitlines() if line.strip()]


def ahead_behind(cwd: Path, upstream: str) -> tuple[int, int] | None:
    """How many commits ``HEAD`` has that ``upstream`` lacks, and the reverse.

    ``None`` when either cannot be read.
    """
    code, out, _ = _run(["rev-list", "--left-right", "--count", f"HEAD...{upstream}"], cwd)
    parts = out.split()
    if code != 0 or len(parts) != 2 or not all(p.isdigit() for p in parts):
        return None
    return int(parts[0]), int(parts[1])


def diff_text(cwd: Path, start: str, end: str, path: str) -> str | None:
    """The unified diff of one path between two commits; ``None`` when unreadable."""
    code, out = _run_bytes(["diff", "--no-color", start, end, "--", path], cwd)
    return None if code != 0 else out.decode("utf-8", "replace")


def fetch(cwd: Path, remote: str, timeout: float) -> tuple[bool, str]:
    """Fetch ``remote`` into its remote-tracking refs. A WRITE.

    Named as one (ADR-014 D7): the store's pull at session start, resume and
    ``docs lock``. It moves no branch and no working tree. It runs with no
    prompt and the time limit, so a remote asking for credentials, or not
    answering, fails here as unreachable. Returns ``(fetched, git's output)``.
    """
    code, out, err = _run_remote(["fetch", "--quiet", "--no-tags", remote], cwd, timeout)
    return code == 0, (out if code == 0 else (err or out or f"git exited {code}"))


def fast_forward(cwd: Path, rev: str) -> tuple[bool, str]:
    """Fast-forward the checked-out branch to ``rev``, never merging. A WRITE.

    Named as one (ADR-014 D7): a store that is behind its remote. Returns
    ``(moved, git's output)``.
    """
    code, out, err = _run(["merge", "--ff-only", "--quiet", rev], cwd)
    return code == 0, (out if code == 0 else (err or out or f"git exited {code}"))


def rebase(cwd: Path, onto: str) -> tuple[bool, str]:
    """Replay the checked-out branch's own commits onto ``onto``. A WRITE.

    Named as one (ADR-014 D7, ``store pull --replay``). A rebase that stops
    is aborted, so the branch is left where it was; the caller has already
    refused a file changed on both sides. Returns ``(replayed, git's output)``.
    """
    done = replay(cwd, onto)
    return done.ok, done.said


def replay(cwd: Path, onto: str) -> Replayed:
    """:func:`rebase`, saying which files stopped it. A WRITE.

    Nothing bounds its time: a rebase ended half way is one left half way.
    """
    code, out, err = _run(["rebase", "--quiet", onto], cwd, timeout=None)
    if code == 0:
        return Replayed(ok=True, said=out)
    _code, listed = _run_bytes(["diff", "--name-only", "--diff-filter=U", "-z"], cwd)
    stopped, _out, _err = _run(["rebase", "--abort"], cwd, timeout=None)
    return Replayed(ok=False, said=err or out or f"git exited {code}",
                    met=tuple(sorted(set(_nul_separated(listed)))),
                    # Nothing to abort is a rebase that never began.
                    undone=stopped == 0 or not _rebasing(cwd))


def _rebasing(cwd: Path) -> bool:
    """Whether a rebase stands half way in this worktree."""
    for folder in ("rebase-merge", "rebase-apply"):
        code, out, _err = _run(["rev-parse", "--git-path", folder], cwd)
        if code != 0 or (Path(cwd) / out).exists():
            return True
    return False


def clone(remote: str, dest: Path, timeout: float) -> tuple[bool, str]:
    """Clone ``remote`` into the new directory ``dest``. A WRITE.

    Named as one (ADR-014 D7, ``store clone``, ruling 18): the one route by
    which a store first reaches a machine. No prompt, and the time limit.
    Returns ``(cloned, git's output)``.
    """
    code, out, err = _run_remote(
        ["clone", "--quiet", remote, str(dest)], Path(dest).parent, timeout
    )
    return code == 0, (out if code == 0 else (err or out or f"git exited {code}"))


# -- a store's push and its screen (ADR-014 D8) --------------------------------


def local_config_value(cwd: Path, key: str) -> str | None:
    """One value of the repository's LOCAL git config, or ``None`` when unset.

    The store's privacy screen asks whether ``core.hooksPath`` is set there,
    where a global or system value cannot answer for it (ADR-014 D8).
    """
    code, out, _ = _run(["config", "--local", "--get", key], cwd)
    return out if code == 0 and out else None


def commits_to_publish(
    cwd: Path, tip: str, exclude: Sequence[str] = (), remote: str | None = None
) -> list[str] | None:
    """The commits ``tip`` reaches that a push would publish, oldest first.

    Excluded: every commit ``exclude`` names, and with ``remote`` every
    commit one of its remote-tracking refs reaches, which is what the remote
    is known to hold. A remote never fetched has no such refs, so the first
    push after linking a remote lists the whole unpublished history. With
    neither, the whole history ``tip`` reaches. ``None`` when git cannot
    read ``tip``, which a caller screening a push must read as a refusal.
    """
    if not _is_revision(cwd, tip):
        return None
    args = ["rev-list", "--reverse", tip]
    nots = [rev for rev in exclude if _is_revision(cwd, rev)]
    if remote:
        if remote.startswith("-"):
            return None
        nots.append(f"--remotes={remote}")
    if nots:
        args += ["--not", *nots]
    code, out, _ = _run(args, cwd)
    return None if code != 0 else [line for line in out.splitlines() if line.strip()]


def commit_paths(cwd: Path, sha: str) -> list[str] | None:
    """The paths whose content ``sha`` adds or changes, against its first parent.

    A root commit adds every file it holds. A deleted path carries no
    content, so it is not listed. ``None`` when git cannot read the commit.
    """
    # The two dashes: a file may be named as a commit is.
    if not _is_revision(cwd, sha):
        return None
    code, out, _ = _run(["rev-list", "--parents", "-n", "1", sha, "--"], cwd)
    if code != 0 or not out:
        return None
    parents = out.split()[1:]
    if not parents:
        code, raw = _run_bytes(["ls-tree", "-r", "--name-only", "-z", sha], cwd)
    else:
        code, raw = _run_bytes(
            ["diff", "--name-only", "-z", "--no-renames", "--diff-filter=d", parents[0], sha, "--"],
            cwd,
        )
    return None if code != 0 else _nul_separated(raw)


def paths_of_commits(cwd: Path, shas: Iterable[str]) -> dict[str, list[str]]:
    """The paths each of ``shas`` added or changed against its first parent, as
    :func:`commit_paths` reads one commit, for many at once (DEC_ADR_050_I3).

    Whole commit ids are put to one program, and each has an entry only where
    that program answers by the very name it was given: an annotated tag's own
    id, or a whole id with letters after it, can have none. Any other name is
    asked alone. The order of a commit's paths is not promised.

    One that git cannot read has no entry: history that was rewritten leaves
    such names behind, and another fetch may bring them back.
    """
    asked = list(dict.fromkeys(shas))
    # The program reads one whole id a line, and nothing else safely. A git that does not know
    # how to show a merge so refuses, and each is asked alone.
    whole = [sha for sha in asked if _WHOLE_ID.fullmatch(sha)]
    code, raw = _run_bytes(
        ["diff-tree", "--stdin", "--always", "--root", "-r", "--diff-merges=first-parent",
         "--no-renames", "--diff-filter=d", "--name-status", "-z"],
        cwd, "".join(f"{sha}\n" for sha in whole).encode()) if whole else (0, b"")
    if code == 1:
        return {}               # it did not answer at all, and would not one by one
    found = _named_by_commit(raw) if code == 0 else None
    said = {sha: found.get(sha) if found is not None and _WHOLE_ID.fullmatch(sha)
            else commit_paths(cwd, sha) for sha in asked}
    return {sha: names for sha, names in said.items() if names is not None}


def _named_by_commit(raw: bytes) -> dict[str, list[str]] | None:
    """The answer of ``diff-tree``: a commit's id, then a letter and a path for each file. So a
    file that is named as a commit is no commit. ``None`` for anything that does not read so."""
    said = iter(_nul_separated(raw))
    found: dict[str, list[str]] = {}
    names: list[str] | None = None
    for token in said:
        if _WHOLE_ID.fullmatch(token):
            names = found.setdefault(token, [])
            continue
        name = next(said, None)
        if names is None or name is None or not re.fullmatch("[A-Z]", token):
            return None
        names.append(name)
    return found


def commit_message(cwd: Path, sha: str) -> str | None:
    """The whole message of the commit ``sha``, or ``None`` when unreadable."""
    if not _is_revision(cwd, sha):
        return None
    code, raw = _run_bytes(["log", "-1", "--format=%B", sha], cwd)
    return None if code != 0 else raw.decode("utf-8", "replace")


def push(cwd: Path, remote: str, refspec: str, timeout: float) -> tuple[bool, str]:
    """Push ``refspec`` to ``remote``. A WRITE, and the one that publishes.

    Named as one (ADR-014 D8): ``store push`` and push after landing (D7)
    call it only after the store's privacy screen passed every outgoing
    commit. The store's ``pre-push`` hook runs the screen again. No prompt,
    and the time limit. Returns ``(pushed, git's output)``.
    """
    if not remote or remote.startswith("-") or refspec.startswith("-"):
        return False, f"refused to push {refspec!r} to {remote!r}"
    code, out, err = _run_remote(["push", "--quiet", remote, refspec], cwd, timeout)
    return code == 0, (out if code == 0 else (err or out or f"git exited {code}"))


# -- moving records with their history (ADR-014 D12) -------------------------

#: How long one history export or import may take. A store's records are
#: text, but a long history is still many commits.
TRANSFER_TIMEOUT_SECONDS = 600


def files_under(
    cwd: Path, paths: Sequence[str], *, kind: str = "tracked"
) -> list[str] | None:
    """The files under ``paths``, spelled from the top of the tree.

    ``kind`` is ``tracked`` (the index), ``untracked`` (neither tracked nor
    ignored) or ``ignored`` (untracked and ignored, a wholly ignored folder
    named once with its slash). No paths is an empty list, never every file.
    ``None`` when git cannot answer.
    """
    if not paths:
        return []
    if any(p.startswith("-") for p in paths):
        return None
    flags = {
        "tracked": ["--cached"],
        "untracked": ["--others", "--exclude-standard"],
        "ignored": ["--others", "--ignored", "--exclude-standard", "--directory"],
    }[kind]
    code, out = _run_bytes(["ls-files", "-z", *flags, "--", *paths], cwd)
    return None if code != 0 else _nul_separated(out)


def changed_under(cwd: Path, paths: Sequence[str]) -> list[str] | None:
    """Every path under ``paths`` that ``git status`` reports: changed,
    staged, deleted or untracked and not ignored. ``None`` when git cannot
    answer."""
    if not paths:
        return []
    if any(p.startswith("-") for p in paths):
        return None
    code, out = _run_bytes(
        ["status", "--porcelain", "-z", "--untracked-files=all", "--", *paths], cwd
    )
    if code != 0:
        return None
    found: list[str] = []
    skip = False
    for entry in _nul_separated(out):
        if skip:
            skip = False
            continue
        if len(entry) < 4:
            continue
        found.append(entry[3:])
        if entry[0] in "RC":
            skip = True
    return found


def fast_export(cwd: Path, rev: str, paths: Sequence[str]) -> bytes | None:
    """``git fast-export <rev> -- <paths>``: the history of ``paths`` alone.

    Only the commits that touch those paths, carrying only their blobs,
    linear wherever git's history simplification can make it so. Signed
    tags and commits are exported without their signatures, which a
    rewritten commit could not keep. ``None`` when git cannot answer.
    """
    if not rev or rev.startswith("-") or any(p.startswith("-") for p in paths):
        return None
    base = ["fast-export", "--signed-tags=strip", "--reencode=yes"]
    for extra in (["--signed-commits=strip"], []):
        try:
            proc = subprocess.run(
                ["git", *base, *extra, rev, "--", *paths],
                cwd=str(cwd),
                capture_output=True,
                timeout=TRANSFER_TIMEOUT_SECONDS,
                check=False,
                env=repository_env(cwd),
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        if proc.returncode == 0:
            return proc.stdout
        # An older git has no --signed-commits and strips by default.
        if not extra or b"signed-commits" not in proc.stderr:
            return None
    return None  # pragma: no cover - the loop returns


def fast_import(cwd: Path, stream: bytes) -> tuple[bool, str]:
    """Feed ``stream`` to ``git fast-import``. A WRITE.

    Named as one (ADR-014 D12): ``store migrate`` writes the exported
    history under a temporary ref, which it then fast-forwards onto and
    deletes. ``--quiet``, and refusing to move a ref it would not move
    forward. Returns ``(imported, git's output)``.
    """
    try:
        proc = subprocess.run(
            ["git", "fast-import", "--quiet"],
            cwd=str(cwd),
            input=stream,
            capture_output=True,
            timeout=TRANSFER_TIMEOUT_SECONDS,
            check=False,
            env=repository_env(cwd),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    said = proc.stderr.decode("utf-8", "replace").strip()
    return proc.returncode == 0, said


def delete_ref(cwd: Path, ref: str) -> bool:
    """Delete ``ref``. A WRITE, for the temporary ref an import leaves."""
    if not ref.startswith("refs/"):
        return False
    code, _, _ = _run(["update-ref", "-d", ref], cwd)
    return code == 0


def reset_soft(cwd: Path, rev: str) -> tuple[bool, str]:
    """Move the checked-out branch to ``rev``, leaving the index and the
    working tree as they are. A WRITE.

    Named as one (ADR-035 D10, increment 4): a queue move's carry that fails
    puts the data store's branch back to the commit it had before, and
    :func:`restore_paths` then puts back the files it wrote. Returns
    ``(moved, git's own output)``.
    """
    if not rev or rev.startswith("-"):
        return False, f"{rev!r} names no commit"
    code, out, err = _run(["reset", "-q", "--soft", rev, "--"], cwd)
    return code == 0, (out if code == 0 else (err or out or f"git exited {code}"))


def restore_paths(cwd: Path, rev: str, paths: Sequence[str]) -> tuple[bool, str]:
    """Put each of ``paths`` back as ``rev`` holds it, in the index and the
    working tree; one ``rev`` does not hold is removed from both. A WRITE.

    Named as one (ADR-035 D10, increment 4): the carry discards the main
    checkout's working changes to the queue and its page, and its undo puts
    the data store's copies back. Each path is read literally. Returns
    ``(restored, git's own output)``.
    """
    if not paths:
        return True, ""
    if not rev or rev.startswith("-") or any(p.startswith("-") for p in paths):
        return False, "a revision or path git would read as an option"
    held: list[str] = []
    gone: list[str] = []
    for path in paths:
        present = exists_at(cwd, rev, path)
        if present is None:
            return False, f"git could not read {path} at {rev}"
        (held if present else gone).append(path)
    if held:
        code, out, err = _run(["--literal-pathspecs", "checkout", rev, "--", *held], cwd)
        if code != 0:
            return False, err or out or f"git exited {code}"
    if gone:
        code, out, err = _run(
            ["--literal-pathspecs", "rm", "-q", "-f", "--ignore-unmatch", "--", *gone], cwd
        )
        if code != 0:
            return False, err or out or f"git exited {code}"
        for path in gone:
            (Path(cwd) / path).unlink(missing_ok=True)
    return True, ""
