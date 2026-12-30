"""Moving a project's records between its repository and a store (ADR-014 D12).

``invariant store migrate`` is the one route between a project's two homes
(ADR-020 D3): everything moves together, and the configuration has one home
at a time. This module owns what the move is, independent of hosts and
sessions:

- **The plan** (:func:`plan_to_store`): which records move and which paths
  they cover, the block the store gains, the target store, and every refusal,
  checked before anything is written. A refusal names each reason and exits
  2 (:class:`MigrateRefused`).
- **The history** (:func:`transfer`): ``git fast-export <rev> -- <paths>``
  from one home, its stream re-aimed at a temporary ref on the other's HEAD
  (:func:`retarget`, which honours every ``data <n>`` length), imported, and
  fast-forwarded onto. The same relative paths, so nothing is rewritten; the
  original commits, so ``git log -- <path>`` shows them. Usable both ways.
- **The marker** (:data:`MARKER`): one file in the state root naming the
  session that is moving the project, which ``Manifest.locate`` reads to name
  it when a store no longer lists the repository mid-move.
- **The carry** (:func:`carry_queue`, ADR-035 D10, increment 4): a queue
  move's merge carries the queue's history and working bytes into the data
  store, checks the copy and discards the main checkout's working changes,
  each step undone on a failure (:class:`CarryRefused`). The lock it runs
  under and the fast-forward after it are the CLI's.

The session that carries the move, its landing and the host wiring are the
CLI's to sequence: this module knows nothing of hosts (ADR-014 ruling 12).
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from typing import Any

import yaml

from . import git
from .errors import InvariantError, ManifestError, StateError, UsageError
from .home import display_path, invariant_home, load_user_config
from .identity import Identity, new_local_id, repo_identity, write_local_id
from .stores import (
    STORE_MANIFEST,
    STORES_DIR,
    StoreLink,
    commit_paths,
    holds_comments,
    holds_only_init_comment,
    lists,
    plan_store_path,
    read_store_manifest,
    repo_name,
)

#: The marker, in the state root: which session is moving this project.
MARKER = "migrate.json"

#: The temporary ref an import writes and the fast-forward then follows.
MIGRATE_REF = "refs/invariant/migrate"

#: The records that move with their files, in the order they are named.
PATH_RECORDS = ("docs", "backlog", "guidelines", "memory", "reports", "sweeps")

#: Where the host wiring goes in a store project (ADR-020 D1, D9).
WIRING_RECORDS = {"hooks": "local", "agents": "local"}

#: A store project's ``records``, as ``init`` writes them for the store home
#: and a move into a store makes them (ADR-020 D1): every data and policy
#: record in the store, the host wiring local to the clone.
STORE_HOME_RECORDS = {**dict.fromkeys(PATH_RECORDS, "store"), **WIRING_RECORDS}

#: Path keys that are no root of their own: ``paths.memory_index`` is a file
#: name inside ``paths.memory`` (``domains/memorystore``).
NOT_A_ROOT = ("paths.memory_index",)

#: The in-repo manifest, as git spells it.
MANIFEST_REL = ".claude/invariant.yaml"

#: The repository's pointer (ADR-014 D3), which only names a store.
POINTER_REL = ".invariant.yaml"

#: Keys a store project alone may set, which an in-repo manifest refuses at
#: load: ``sync`` (ADR-014 D7) and ``privacy.store`` (D8). ``--to repo``
#: leaves them behind, named, rather than write a manifest that cannot load.
STORE_ONLY = ("sync", "privacy.store")

#: How many paths one reason lists before it says how many more there are.
_LISTED = 12


class MigrateRefused(UsageError):
    """``store migrate`` refused, each reason named, nothing written (exit 2)."""

    def __init__(self, direction: str, reasons: Sequence[str]) -> None:
        self.reasons = list(reasons)
        lines = [
            f"store migrate --to {direction} is refused, and nothing was written:",
            *[f"  - {reason}" for reason in self.reasons],
        ]
        super().__init__("\n".join(lines))


# -- the marker -------------------------------------------------------------------


def read_marker(state_root: Path) -> dict[str, Any] | None:
    """The migration in progress, or ``None``; an unreadable file is none."""
    path = Path(state_root) / MARKER
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return raw if isinstance(raw, dict) and raw.get("session") else None


def write_marker(state_root: Path, data: Mapping[str, Any]) -> None:
    """Record the migration in progress, atomically."""
    root = Path(state_root)
    root.mkdir(parents=True, exist_ok=True)
    tmp = root / f".{MARKER}.tmp"
    tmp.write_text(json.dumps(dict(data), sort_keys=True), encoding="utf-8")
    os.replace(tmp, root / MARKER)


def clear_marker(state_root: Path, session: str) -> bool:
    """Remove the marker when it names ``session``; another's is kept."""
    marker = read_marker(state_root)
    if marker is None or marker.get("session") != session:
        return False
    (Path(state_root) / MARKER).unlink(missing_ok=True)
    return True


def marker_note(state_root: Path) -> str | None:
    """What a refusal adds while a migration is moving this project."""
    marker = read_marker(state_root)
    if marker is None:
        return None
    session = marker["session"]
    worktree = marker.get("worktree")
    return (
        f"store migrate --to {marker.get('to', '?')} is moving this project, in "
        f"session {session}: neither home is complete until its repository leg "
        f"lands. Review it in its worktree"
        + (f", {worktree}" if worktree else "")
        + f"; finish it with 'invariant session merge --id {session}' or "
        f"'invariant session resume --id {session}', which run here while the move "
        f"is under way (ADR-014 D6, ADR-020 D3)."
    )


# -- the stream -------------------------------------------------------------------

_DATA = re.compile(rb"^data (\d+)$")


def _rewrite(stream: bytes, ref: str, parent: str | None) -> tuple[bytes, int]:
    """:func:`retarget`, also counting the commits."""
    target = ref.encode()
    out: list[bytes] = []
    if parent:
        out.append(b"reset " + target + b"\nfrom " + parent.encode() + b"\n\n")
    commits = 0
    pos, size = 0, len(stream)
    dropping_from = False
    while pos < size:
        end = stream.find(b"\n", pos)
        line = stream[pos:] if end < 0 else stream[pos:end]
        nxt = size if end < 0 else end + 1
        data = _DATA.match(line)
        if data:
            length = int(data.group(1))
            if nxt + length > size:
                raise UsageError(
                    "the exported history is cut short: a data block claims "
                    f"{length} bytes past the stream's end, so nothing was imported"
                )
            out.append(line + b"\n" + stream[nxt:nxt + length])
            pos = nxt + length
            dropping_from = False
            continue
        if line.startswith(b"reset "):
            # The export's own branch resets: the stream is re-aimed at one
            # ref, which the prefix above already set to the target's HEAD.
            dropping_from = True
            pos = nxt
            continue
        if dropping_from and line.startswith(b"from "):
            dropping_from = False
            pos = nxt
            continue
        dropping_from = False
        if line.startswith(b"commit "):
            line = b"commit " + target
            commits += 1
        out.append(line + (b"\n" if end >= 0 else b""))
        pos = nxt
    return b"".join(out), commits


def retarget(stream: bytes, ref: str, parent: str | None) -> bytes:
    """Re-aim a ``git fast-export`` stream at ``ref``, on top of ``parent``.

    Every ``commit <ref>`` becomes ``commit <ref>``; the export's ``reset``
    lines, and the ``from`` that may follow one, are dropped; and with a
    ``parent`` the stream opens by resetting ``ref`` to it, so the first
    commit, which names no ``from``, continues from the parent and the rest
    follow their marks. A ``data <n>`` block is copied byte for byte, so a
    blob or a message that reads like a command (``reset ...``) is never
    taken for one. A block cut short refuses.
    """
    return _rewrite(stream, ref, parent)[0]


def transfer(
    source: Path, rev: str, paths: Sequence[str], target: Path, *, ref: str = MIGRATE_REF
) -> int:
    """Carry the history of ``paths`` at ``rev`` in ``source`` onto ``target``'s
    checked-out branch. A WRITE in ``target``. Returns the commits carried.

    The same relative paths; the original authors, dates and messages; only
    the commits that touch those paths, carrying only their blobs. The import
    goes to a temporary ref, the branch fast-forwards onto it, and the ref is
    deleted whatever happened. A fast-forward git refuses (a file in the way)
    moves nothing and refuses, naming git's reason. No paths carries nothing.
    """
    if not paths:
        return 0
    stream = git.fast_export(source, rev, paths)
    if stream is None:
        raise StateError(f"git could not export the history of {', '.join(paths)} at {rev}")
    parent = git.resolve_commit(target, "HEAD")
    if parent is None:
        raise StateError(f"{target} has no commit to carry the history onto")
    rewritten, commits = _rewrite(stream, ref, parent)
    if not commits:
        return 0
    try:
        imported, said = git.fast_import(target, rewritten)
        if not imported:
            raise StateError(f"git fast-import refused the history in {target}: {said}")
        moved, said = git.fast_forward(target, ref)
        if not moved:
            raise UsageError(
                f"the history of {', '.join(paths)} could not be laid onto {target}'s "
                f"branch, so nothing moved there: {said}"
            )
    finally:
        git.delete_ref(target, ref)
    return commits


# -- the plan ---------------------------------------------------------------------


@dataclass
class ToStorePlan:
    """Everything ``store migrate --to store`` will write, decided up front."""

    top: Path
    identity: Identity
    #: Written to the repository's local git config first: it had no identity.
    new_local_id: str | None
    base: str
    head: str
    store: Path
    new_store: bool
    #: ``store init``'s naming note (ruling 14), when the default name was taken.
    note: str | None
    #: Repository-relative files and folders that move, nested ones folded.
    roots: list[str]
    #: Every tracked file under ``roots`` at HEAD.
    moved: list[str]
    #: Each record's location in the store project.
    records: dict[str, str]
    #: Records that stay in the repository, each with the reason.
    kept: dict[str, str]
    #: ``store.repos.<identity>``: the manifest's keys and ``records``.
    block: dict[str, Any]
    #: Ignored files under ``roots`` that are left in the working tree.
    left: list[str] = field(default_factory=list)
    #: The repository has a remote: other clones lose the configuration.
    remote: str | None = None

    @property
    def key(self) -> str:
        return self.identity.key


def _listed(paths: Sequence[str]) -> str:
    shown = ", ".join(paths[:_LISTED])
    more = len(paths) - _LISTED
    return shown + (f" and {more} more" if more > 0 else "")


def _relative(value: Any) -> str | None:
    """``value`` as a repository-relative path, or ``None`` when it is
    absolute or climbs out."""
    text = str(value).strip()
    if not text or os.path.isabs(text) or PurePosixPath(text).is_absolute():
        return None
    parts = PurePosixPath(text).parts
    if ".." in parts:
        return None
    rel = PurePosixPath(*[p for p in parts if p not in ("", ".")]).as_posix()
    return None if rel in ("", ".") else rel


def _values(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, Mapping):
        return list(value.values())
    if isinstance(value, list | tuple):
        return list(value)
    return [value]


def _under(value: Any, base: Path) -> str | None:
    """``value`` spelled from ``base``: a relative path as written, an absolute
    one when it lies under ``base``; ``None`` when it climbs out."""
    text = str(value).strip()
    if text and (os.path.isabs(text) or PurePosixPath(text).is_absolute()):
        try:
            rel = Path(text).resolve().relative_to(Path(base).resolve()).as_posix()
        except (OSError, ValueError):
            return None
        return None if rel in ("", ".") else rel
    return _relative(text)


def docs_project(manifest: Any, base: Path | None = None) -> str | None:
    """The docs project's folder, spelled from ``base`` (the repository, or
    the store for a docs project kept there): the resolved
    ``docs.needs.srcdir``, else the folder above ``paths.docs``; ``None``
    where ``paths.docs`` is at the root or outside ``base``."""
    from .needs import srcdir_of  # local: needs imports manifest

    root = Path(base if base is not None else manifest.root)
    srcdir = srcdir_of(manifest)
    if srcdir is not None:
        try:
            rel = Path(srcdir).resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            rel = None
        if rel not in (None, "", "."):
            return rel
    docs = _under(manifest.get("paths.docs") or "", root)
    if docs is None:
        return None
    parent = PurePosixPath(docs).parent.as_posix()
    return None if parent in ("", ".") else parent


def _content_folder(
    folder: str | None, content_folders: Collection[str], reasons: list[str]
) -> None:
    """A reason when the docs project is a documentation repository's content
    folder (ADR-020 D8), in either direction."""
    if folder is not None and folder in content_folders:
        reasons.append(
            f"the docs project is {folder}/, a folder a documentation repository's "
            f"content lives in (ADR-020 D8): invariant's docs project takes "
            f"invariant-docs/, the same name in both homes. Move it to "
            f"invariant-docs/ and set docs.needs.srcdir and paths.docs, then migrate."
        )


def records_to_move(manifest: Any) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """``(records, kept, candidate roots)`` for a move into a store.

    Every data and policy record moves, and its path keys become
    store-relative with the same spelling, unless one of them is absolute or
    climbs out of the repository: such a record stays ``repo``, named with
    the key, since a store path must be store-relative (D1) and nothing of it
    lies in the repository to move. The docs record moves its docs project
    folder whole. ``hooks`` and ``agents`` become ``local`` (ADR-020 D1, D9).
    """
    from .manifest import RECORD_PATH_KEYS  # local: manifest imports this module lazily

    records: dict[str, str] = {}
    kept: dict[str, str] = {}
    roots: list[str] = []
    for record in PATH_RECORDS:
        found: list[str] = []
        outside = None
        for key in RECORD_PATH_KEYS.get(record, ()):
            if key in NOT_A_ROOT:
                continue
            for value in _values(manifest.get(key)):
                rel = _relative(value)
                if rel is None:
                    outside = f"{key} is {value}, outside the repository"
                    break
                found.append(rel)
            if outside:
                break
        if outside:
            records[record] = "repo"
            kept[record] = outside
            continue
        records[record] = "store"
        if record == "docs":
            folder = docs_project(manifest)
            if folder is not None:
                found.insert(0, folder)
        roots.extend(found)
    records.update(WIRING_RECORDS)
    return records, kept, roots


def _fold(roots: Sequence[str]) -> list[str]:
    """``roots`` once each, with a root under another folded into it."""
    out: list[str] = []
    for root in sorted(set(roots), key=lambda r: (len(PurePosixPath(r).parts), r)):
        if any(root == o or root.startswith(o + "/") for o in out):
            continue
        out.append(root)
    return sorted(out)


def _store_body(target: Path) -> dict[str, Any]:
    raw = yaml.safe_load((target / STORE_MANIFEST).read_text(encoding="utf-8")) or {}
    return dict(raw) if isinstance(raw, Mapping) else {}


def _held_units(target: Path, rels: Sequence[str]) -> list[str]:
    """Each unit of ``target``'s docs lock a path in ``rels`` falls under that
    a session holds or queues for, named with the session."""
    from .doclock import DocsLock, read_config, unit_of  # local: stores imports doclock

    config = read_config(target)
    lock = DocsLock(SimpleNamespace(store=SimpleNamespace(root=target)), config=config)
    record = lock.read()
    units = sorted({unit_of(rel, config) for rel in rels})
    found: list[str] = []
    for unit in units:
        entry = record["units"].get(unit) or {}
        holder = entry.get("holder")
        session = (record["leases"].get(holder or "") or {}).get("session")
        if session:
            found.append(f"{unit} is held by session {session}")
        elif entry.get("queue"):
            found.append(f"{unit} has sessions queued for it")
    return found


def _placed(manifest: Any, cwd: Path, direction: str) -> Path:
    """The repository's top level, or a refusal: the checks that hold in
    either direction about where the command runs (ADR-020 D3). A move runs
    in a project's main checkout, at its top level, since it starts its own
    session and worktree."""
    cwd = Path(cwd).resolve()
    top = git.toplevel(cwd)
    if not getattr(manifest, "located", True) or top is None:
        raise MigrateRefused(
            direction,
            [
                (
                    f"there is no project at {cwd}: no .claude/invariant.yaml and no "
                    f"store link. Run it in the project's main checkout."
                )
            ],
        )
    top = top.resolve()
    if cwd != top or Path(manifest.root).resolve() != top:
        raise MigrateRefused(
            direction,
            [f"run it at the repository's top level, {top}; it was run below it, in {cwd}"],
        )
    main = git.main_checkout(cwd)
    if main is None or main.resolve() != top:
        raise MigrateRefused(
            direction,
            [
                (
                    f"run it from the main checkout{f', {main}' if main else ''}, not "
                    f"from a linked worktree: the move starts its own session and worktree"
                )
            ],
        )
    return top


def _branch(top: Path, reasons: list[str]) -> tuple[str, str]:
    """``(branch, HEAD)`` of the main checkout, or a reason."""
    base = git.current_branch(top)
    head = git.resolve_commit(top, "HEAD")
    if not base or head is None:
        reasons.append(f"{top} has no branch checked out (detached HEAD, or no commit)")
    return base or "", head or ""


def plan_to_store(
    manifest: Any,
    cwd: Path,
    *,
    store: Path | None = None,
    content_folders: Collection[str] = (),
    wiring: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
) -> ToStorePlan:
    """Decide ``store migrate --to store``, or refuse naming every reason.

    ``manifest`` is the project ``cwd`` resolves; ``content_folders`` the
    folders a documentation repository's content lives in, which the docs
    project may not be (ADR-020 D8); ``wiring`` the repository-relative files
    of the committed host wiring the repository leg will change. Nothing is
    written: a refusal leaves the repository, the user level and every store
    as they were.
    """
    direction = "store"
    top = _placed(manifest, cwd, direction)
    if manifest.store is not None or manifest.location.kind != "repo":
        name = manifest.store.name if manifest.store is not None else "(a pointer)"
        raise MigrateRefused(
            direction,
            [f"the configuration is already in store {name}: this is a store project"],
        )

    # local: manifest imports this module lazily
    from .manifest import manifest_tracking

    reasons: list[str] = []
    tracking = manifest_tracking(top)
    if tracking != "committed":
        reasons.append(
            f"{MANIFEST_REL} is not committed at HEAD ({tracking or 'unreadable'}): the "
            f"move takes the committed configuration. Commit it first."
        )
    elif git.changed_under(top, [MANIFEST_REL]):
        reasons.append(
            f"{MANIFEST_REL} has uncommitted changes: the move takes the committed "
            f"configuration. Commit or discard them first."
        )
    base, head = _branch(top, reasons)

    records, kept, candidates = records_to_move(manifest)
    if records.get("docs") == "store":
        _content_folder(docs_project(manifest), content_folders, reasons)
    roots = _fold(
        [r for r in candidates if git.files_under(top, [r]) or (top / r).is_file()]
    )
    moved = git.files_under(top, roots) or []
    if roots and not moved:
        reasons.append("git could not list the files the move would carry")
    dirty = git.changed_under(top, [*roots, *wiring])
    if dirty is None:
        reasons.append("git could not say whether the paths the move changes are clean")
    elif dirty:
        reasons.append(
            "these paths the move would change carry uncommitted changes: "
            f"{_listed(sorted(dirty))}. Commit or discard them first."
        )
    left = git.files_under(top, roots, kind="ignored") or []

    identity = repo_identity(top)
    local_id = None
    if identity is None:
        local_id = new_local_id(top.name)
        identity = Identity(key=local_id, origin=None, local_id=local_id)
    user = load_user_config(env)
    linked = user.repos.get(identity.key)

    target, new_store, note = _target(identity, top, store, user, env, reasons)
    if target is not None and linked is not None:
        path = Path(linked["store"]).expanduser()
        path = (path if path.is_absolute() else user.path.parent / path).resolve()
        if path != target:
            reasons.append(
                f"{identity.key} is already linked to {path} in "
                f"{display_path(user.path)}; a project has one store"
            )

    top_level: dict[str, Any] = {}
    if target is not None and not new_store:
        top_level = _check_existing(target, identity, moved, roots, reasons)

    raw = yaml.safe_load((top / MANIFEST_REL).read_text(encoding="utf-8")) or {}
    block = {k: v for k, v in dict(raw).items() if k != "version"}
    block["records"] = {**(block.get("records") or {}), **records}
    if target is not None and not reasons:
        if new_store:
            top_level = {"project": {"name": repo_name(identity, top)}}
        _check_loads(manifest, top, target, identity, top_level, block, env, reasons)

    if reasons or target is None:
        raise MigrateRefused(direction, reasons)
    remotes = git.remotes(top) or []
    return ToStorePlan(
        top=top,
        identity=identity,
        new_local_id=local_id,
        base=base,
        head=head,
        store=target,
        new_store=new_store,
        note=note,
        roots=roots,
        moved=sorted(moved),
        records=records,
        kept=kept,
        block=block,
        left=sorted(left),
        remote=git.config_value(top, f"remote.{remotes[0]}.url") if remotes else None,
    )


def _target(
    identity: Identity,
    top: Path,
    store: Path | None,
    user: Any,
    env: Mapping[str, str] | None,
    reasons: list[str],
) -> tuple[Path | None, bool, str | None]:
    """``(target, new, naming note)``; ``target`` ``None`` with a reason."""
    if store is not None:
        target = Path(store).expanduser().resolve()
        if (target / STORE_MANIFEST).is_file():
            return target, False, None
        if target.exists() and (not target.is_dir() or any(target.iterdir())):
            reasons.append(
                f"{target} is no store (it has no {STORE_MANIFEST}) and is not empty: "
                f"name a store, or an empty or absent folder for a new one"
            )
            return None, False, None
        return target, True, None
    try:
        target, note = plan_store_path(
            identity, top, user.store_naming, invariant_home(env) / STORES_DIR
        )
    except ManifestError as exc:
        reasons.append(
            f"{exc}. The store already lists this repository ({identity.key}), "
            f"which would make a second home"
            if "already exists" in str(exc)
            else str(exc)
        )
        return None, False, None
    return target.resolve(), True, note


def _check_existing(
    target: Path,
    identity: Identity,
    moved: Sequence[str],
    roots: Sequence[str],
    reasons: list[str],
) -> dict[str, Any]:
    """Refusals that read an existing store; returns its own level."""
    try:
        top_level, _repos = read_store_manifest(target)
    except ManifestError as exc:
        reasons.append(str(exc))
        return {}
    if lists(target, identity):
        reasons.append(
            f"the store {target} already lists this repository ({identity.key}) under "
            f"store.repos, which would make a second home: link it with "
            f"'invariant store link {target}' instead"
        )
    path = target / STORE_MANIFEST
    if holds_comments(path) and not holds_only_init_comment(path):
        reasons.append(
            f"{path} holds comments that writing this repository's block would drop: "
            f"add the block by hand, or move the comments out, then migrate"
        )
    present = sorted(
        set(git.files_under(target, list(roots)) or [])
        | set(git.files_under(target, list(roots), kind="untracked") or [])
        | {rel for rel in moved if (target / rel).exists()}
    )
    if present:
        reasons.append(
            f"already in store {target.name}, and store migrate never writes over a "
            f"file or merges a folder: {_listed(present)}"
        )
    if git.changed_under(target, [STORE_MANIFEST]):
        reasons.append(f"{path} has uncommitted changes: commit them in the store first")
    try:
        held = _held_units(target, list(moved))
    except (ManifestError, StateError, UsageError) as exc:
        held = [f"the store's docs lock cannot be read: {exc}"]
    if held:
        reasons.append(
            "another session holds the docs lock on a path the move would write: "
            + "; ".join(held)
            + ". Wait for its release (ADR-014 D5)."
        )
    from .storesync import settings_of, standing  # local: storesync imports stores

    try:
        sync = settings_of(top_level.get("sync") or {})
    except ManifestError as exc:
        reasons.append(str(exc))
        return top_level
    out = standing(target, sync)
    if out.stops:
        reasons.append(
            " ".join(out.lines())
            + ("" if "invariant store pull" in " ".join(out.lines()) else
               " Run 'invariant store pull' first.")
        )
    return top_level


def _check_loads(
    manifest: Any,
    top: Path,
    target: Path,
    identity: Identity,
    top_level: Mapping[str, Any],
    block: Mapping[str, Any],
    env: Mapping[str, str] | None,
    reasons: list[str],
) -> None:
    """The configuration resolves from the store as written, or a reason."""
    from .manifest import Manifest  # local: manifest imports this module lazily

    link = StoreLink(target, target.name, identity, identity.key, "user")
    user = load_user_config(env)
    below = [(user.label, user.defaults)] if user.defaults else []
    below += [(link.label, dict(top_level)), (link.repo_label, dict(block))]
    try:
        Manifest.from_raw(
            {}, root=top, path=target / STORE_MANIFEST, env=env, below=below,
            store=link, label="repo:.invariant.yaml",
        )
    except ManifestError as exc:
        reasons.append(f"the configuration would not load from the store: {exc}")


# -- the plan back to the repository (ADR-020 D3) --------------------------------


@dataclass
class ToRepoPlan:
    """Everything ``store migrate --to repo`` will write, decided up front."""

    top: Path
    store: Path
    #: The key the store lists this repository under.
    key: str
    base: str
    head: str
    #: The store's HEAD, whose history the repository leg carries.
    store_head: str
    #: Store-relative files and folders that move back, nested ones folded.
    roots: list[str]
    #: Every tracked file under ``roots`` in the store.
    moved: list[str]
    #: Each record's location in the store project, before the move.
    records: dict[str, str]
    #: ``.claude/invariant.yaml`` as it will be written.
    body: dict[str, Any]
    #: The dotted keys copied from the store's own level, not its block.
    from_store_level: list[str]
    #: The dotted keys left behind: a store project's alone (``STORE_ONLY``).
    dropped: list[str]
    #: The committed pointer the repository leg removes, if any.
    pointer: str | None = None
    #: Ignored files under ``roots`` in the store, left in its working tree.
    left: list[str] = field(default_factory=list)
    #: The store lists no other repository once this one leaves.
    serves_none: bool = False


def _leaves(mapping: Mapping[str, Any], prefix: str = "") -> list[str]:
    """Every leaf of ``mapping`` as a dotted key."""
    out: list[str] = []
    for key, value in mapping.items():
        dotted = f"{prefix}{key}"
        if isinstance(value, Mapping) and value:
            out += _leaves(value, f"{dotted}.")
        else:
            out.append(dotted)
    return out


def _without_dotted(mapping: Mapping[str, Any], dotted: str) -> dict[str, Any]:
    """``mapping`` without ``dotted``, a parent left empty removed too."""
    head, _, rest = dotted.partition(".")
    out = dict(mapping)
    if head not in out:
        return out
    if not rest:
        del out[head]
    elif isinstance(out[head], Mapping):
        inner = _without_dotted(out[head], rest)
        if inner:
            out[head] = inner
        else:
            del out[head]
    return out


def materialise(manifest: Any) -> tuple[dict[str, Any], list[str], list[str]]:
    """``(body, from the store's level, dropped)``: the in-repo manifest that
    resolves what the store resolves now (ADR-020 D3).

    Every key the store's own level and this repository's block set, the
    block winning, less ``store`` and ``records`` (an in-repo manifest's
    records are all ``repo``, the load-time default) and the keys only a
    store project may set (:data:`STORE_ONLY`), which are named. The user
    level is the operator's and is not copied.
    """
    from .manifest import _overlaid  # local: manifest imports this module lazily

    link = manifest.store
    levels = dict(manifest.levels)
    top = {k: v for k, v in (levels.get(link.label) or {}).items() if k != "store"}
    block = dict(levels.get(link.repo_label) or {})
    merged = _overlaid(top, block)
    for key in ("version", "store", "records"):
        merged.pop(key, None)
    dropped: list[str] = []
    for dotted in STORE_ONLY:
        node: Any = merged
        for part in dotted.split("."):
            node = node.get(part) if isinstance(node, Mapping) else None
        if node is None:
            continue
        if isinstance(node, Mapping) and node:
            dropped += [f"{dotted}.{leaf}" for leaf in _leaves(node)]
        else:
            dropped.append(dotted)
        merged = _without_dotted(merged, dotted)
    theirs, own = set(_leaves(top)), set(_leaves(block))
    from_top = sorted(k for k in _leaves(merged) if k in theirs and k not in own)
    return {"version": 1, **merged}, from_top, sorted(dropped)


def records_to_repo(manifest: Any) -> tuple[dict[str, str], list[str]]:
    """``(records, candidate roots)`` for a move out of the store.

    Every record kept in the store moves back with its files, at the same
    relative path: its path keys, read against the store, and for the docs
    record its docs project's folder whole. A record already in the
    repository stays where it is.
    """
    from .manifest import RECORD_PATH_KEYS  # local: manifest imports this module lazily

    store_root = Path(manifest.store.root)
    records: dict[str, str] = {}
    roots: list[str] = []
    for record in PATH_RECORDS:
        where = manifest.get(f"records.{record}") or "repo"
        records[record] = where
        if where != "store":
            continue
        found: list[str] = []
        for key in RECORD_PATH_KEYS.get(record, ()):
            if key in NOT_A_ROOT:
                continue
            found += [
                rel for value in _values(manifest.get(key))
                if (rel := _under(value, store_root)) is not None
            ]
        if record == "docs":
            folder = docs_project(manifest, store_root)
            if folder is not None:
                found.insert(0, folder)
        roots.extend(found)
    return records, roots


def _shared(manifest: Any, store: Path, key: str, roots: Sequence[str],
            env: Mapping[str, str] | None) -> list[str]:
    """Each other repository of the store whose records name a path under
    one of ``roots``, or one above it, with the path: moving it out would
    take that repository's records too."""
    from .manifest import Manifest  # local: manifest imports this module lazily

    try:
        top_level, repos = read_store_manifest(store)
    except ManifestError:
        return []
    user = load_user_config(env)
    below = [(user.label, user.defaults)] if user.defaults else []
    found: list[str] = []
    for other, block in sorted(repos.items()):
        if other == key:
            continue
        link = StoreLink(store, store.name, None, other, "user")
        try:
            theirs = Manifest.from_raw(
                {}, root=Path(manifest.root), path=store / STORE_MANIFEST, env=env,
                below=[*below, (link.label, dict(top_level)), (link.repo_label, dict(block))],
                store=link, label="repo:.invariant.yaml",
            )
        except ManifestError:
            continue
        for rel in records_to_repo(theirs)[1]:
            for root in roots:
                if rel == root or rel.startswith(root + "/") or root.startswith(rel + "/"):
                    found.append(f"{rel} is also a record of {other}")
    return sorted(set(found))


def confs_above(top: Path, folder: str) -> list[tuple[Path, str, str]]:
    """Each ``conf.py`` at or above the docs project's folder, strictly
    above the folder itself, in the tree at ``top``: ``(path, the folder
    spelled from it, the conf.py spelled from top)``. A content ``conf.py``
    reads every folder below it (ADR-020 D8)."""
    parts = PurePosixPath(folder).parts
    found = []
    for depth in range(len(parts)):
        here = PurePosixPath(*parts[:depth]).as_posix() if depth else ""
        conf = top / here / "conf.py" if here else top / "conf.py"
        if conf.is_file():
            below = PurePosixPath(*parts[depth:]).as_posix()
            found.append((conf, below, f"{here}/conf.py" if here else "conf.py"))
    return found


def conf_readers(
    top: Path, folder: str, conf_excludes: Callable[[Path, str], bool | None] | None,
    reasons: list[str],
) -> None:
    """A reason for each ``conf.py`` at or above the docs project's folder
    that would read it (ADR-020 D8): a content ``conf.py`` reads every
    folder below it, so it must exclude invariant's docs project. The one
    reading of the rule: ``store migrate --to repo`` refuses on it, ``init``
    does not offer the repository home on it, and ``doctor``'s ``docs
    folder`` row names it."""
    for conf, below, spelled in confs_above(top, folder):
        said = conf_excludes(conf, below) if conf_excludes is not None else None
        if said:
            continue
        how = "does not exclude it" if said is False else "cannot be read to tell"
        reasons.append(
            f"{spelled} would read {folder}/, the docs project, and {how} (ADR-020 "
            f"D8): add '{below}' to its exclude_patterns, e.g. exclude_patterns = "
            f"[..., \"{below}\"]. invariant never edits it."
        )


def plan_to_repo(
    manifest: Any,
    cwd: Path,
    *,
    content_folders: Collection[str] = (),
    conf_excludes: Callable[[Path, str], bool | None] | None = None,
    wiring: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
) -> ToRepoPlan:
    """Decide ``store migrate --to repo``, or refuse naming every reason.

    ``manifest`` is the store project ``cwd`` resolves; ``content_folders``
    the folders a documentation repository's content lives in;
    ``conf_excludes`` answers whether a ``conf.py`` keeps a folder out of
    its build (the ``sphinx`` adapter's, handed in by the CLI); ``wiring`` the
    repository-relative files the committed host wiring will add. Nothing
    is written: a refusal leaves the repository, the store and the user
    level as they were.
    """
    direction = "repo"
    top = _placed(manifest, cwd, direction)
    if manifest.store is None:
        raise MigrateRefused(
            direction,
            [
                "the configuration is already in the repository: this is an in-repo "
                "project"
                if manifest.location.kind == "repo"
                else "this project names no store: its pointer alone defines it, so "
                "there is nothing to move back"
            ],
        )
    store = Path(manifest.store.root).resolve()
    key = manifest.store.key
    reasons: list[str] = []
    base, head = _branch(top, reasons)
    store_head = git.resolve_commit(store, "HEAD")
    if store_head is None:
        reasons.append(f"the store {store} has no commit to carry the history from")

    records, candidates = records_to_repo(manifest)
    folder = docs_project(manifest, store) if records.get("docs") == "store" else None
    _content_folder(folder, content_folders, reasons)
    if folder is not None:
        conf_readers(top, folder, conf_excludes, reasons)
    roots = _fold(
        [r for r in candidates if git.files_under(store, [r]) or (store / r).is_file()]
    )
    moved = git.files_under(store, roots) or []
    if roots and not moved:
        reasons.append("git could not list the files the move would carry")
    dirty = git.changed_under(store, [*roots, STORE_MANIFEST])
    if dirty is None:
        reasons.append("git could not say whether the store's paths the move changes are clean")
    elif dirty:
        reasons.append(
            f"these paths in store {store.name} carry uncommitted changes: "
            f"{_listed(sorted(dirty))}. Commit or discard them in the store first."
        )
    path = store / STORE_MANIFEST
    if holds_comments(path) and not holds_only_init_comment(path):
        reasons.append(
            f"{path} holds comments that removing this repository's block would drop: "
            f"remove the block by hand, or move the comments out, then migrate"
        )
    left = git.files_under(store, roots, kind="ignored") or []

    present = sorted(
        {rel for rel in (MANIFEST_REL, *moved) if (top / rel).exists()}
        | set(git.files_under(top, list(roots)) or [])
        | set(git.files_under(top, list(roots), kind="untracked") or [])
        | set(git.files_under(top, list(roots), kind="ignored") or [])
    )
    if present:
        reasons.append(
            f"already in the repository, and store migrate never writes over a file "
            f"or merges a folder: {_listed(present)}"
        )
    in_way = sorted(
        rel for rel in wiring
        if (top / rel).exists() and git.exists_at(top, "HEAD", rel) is not True
        and git.is_ignored(top, rel) is False
    )
    if in_way:
        reasons.append(
            f"these files the committed wiring adds are in the main checkout, neither "
            f"tracked nor ignored, so the merge would stop on them: {_listed(in_way)}. "
            f"Move them out first."
        )
    pointer = None
    if (top / POINTER_REL).is_file():
        if git.exists_at(top, "HEAD", POINTER_REL) is True:
            pointer = POINTER_REL
            if git.changed_under(top, [POINTER_REL]):
                reasons.append(
                    f"{POINTER_REL} has uncommitted changes; the move removes it. "
                    f"Commit or discard them first."
                )
        else:
            reasons.append(
                f"{POINTER_REL} is not committed; the in-repo manifest will be found "
                f"first, so remove it, or commit it for the move to remove"
            )

    shared = _shared(manifest, store, key, roots, env)
    if shared:
        reasons.append(
            "the store's records are shared with another repository, so moving them "
            "out would take theirs too: " + "; ".join(shared)
        )
    try:
        held = _held_units(store, list(moved))
    except (ManifestError, StateError, UsageError) as exc:
        held = [f"the store's docs lock cannot be read: {exc}"]
    if held:
        reasons.append(
            "another session holds the docs lock on a path the move would remove: "
            + "; ".join(held)
            + ". Wait for its release (ADR-014 D5)."
        )
    from .storesync import settings, standing  # local: storesync imports stores

    out = standing(store, settings(manifest))
    if out.stops:
        reasons.append(
            " ".join(out.lines())
            + ("" if "invariant store pull" in " ".join(out.lines()) else
               " Run 'invariant store pull' first.")
        )

    body, from_top, dropped = materialise(manifest)
    if not reasons:
        _check_loads_in_repo(top, body, env, reasons)
    if reasons:
        raise MigrateRefused(direction, reasons)
    try:
        _top_level, repos = read_store_manifest(store)
    except ManifestError:  # pragma: no cover - the manifest loaded it a moment ago
        repos = {}
    return ToRepoPlan(
        top=top,
        store=store,
        key=key,
        base=base,
        head=head,
        store_head=store_head or "",
        roots=roots,
        moved=sorted(moved),
        records=records,
        body=body,
        from_store_level=from_top,
        dropped=dropped,
        pointer=pointer,
        left=sorted(left),
        serves_none=not [k for k in repos if k != key],
    )


def _check_loads_in_repo(
    top: Path, body: Mapping[str, Any], env: Mapping[str, str] | None, reasons: list[str]
) -> None:
    """The materialised manifest loads in the repository, or a reason."""
    from .manifest import Manifest  # local: manifest imports this module lazily

    user = load_user_config(env)
    below = [(user.label, user.defaults)] if user.defaults else []
    try:
        Manifest.from_raw(dict(body), root=top, path=top / MANIFEST_REL, env=env, below=below)
    except ManifestError as exc:
        reasons.append(f"the configuration would not load from the repository: {exc}")


# -- the writes -------------------------------------------------------------------


def write_store(plan: ToStorePlan) -> str | None:
    """The store leg's configuration: this repository's block. A WRITE.

    A new store is created with its own level naming the project and the
    block, and committed at once, since a store with no commit gives the
    docs lock no sha to start a span at; the commit's sha is returned. In an
    existing store the block is written and left for :func:`commit_store`,
    after the history.
    """
    if plan.new_local_id is not None:
        write_local_id(plan.top, plan.new_local_id)
    if plan.new_store:
        plan.store.mkdir(parents=True, exist_ok=True)
        made, said = git.init_repository(plan.store)
        if not made:
            raise StateError(f"could not create a git repository at {plan.store}: {said}")
        body = {
            "version": 1,
            "project": {"name": repo_name(plan.identity, plan.top)},
            "store": {"repos": {plan.key: plan.block}},
        }
        _write_yaml(plan.store / STORE_MANIFEST, body)
        return commit_store(plan, f"invariant store migrate: the store for {plan.key}")
    body = _store_body(plan.store)
    store_block = dict(body.get("store") or {})
    repos = dict(store_block.get("repos") or {})
    repos[plan.key] = plan.block
    store_block["repos"] = repos
    body["store"] = store_block
    _write_yaml(plan.store / STORE_MANIFEST, body)
    return None


def commit_store(plan: ToStorePlan, message: str | None = None) -> str:
    """Commit the store's ``invariant.yaml``. A WRITE. Returns the sha."""
    message = message or f"invariant store migrate: {plan.key} keeps its records here"
    return _commit_store_manifest(plan.store, message)


def _commit_store_manifest(store: Path, message: str) -> str:
    """Commit the store's ``invariant.yaml`` alone. A WRITE. Returns the sha."""
    done, said = git.commit_only(store, [STORE_MANIFEST], message)
    if not done:
        raise StateError(f"could not commit {STORE_MANIFEST} in {store}: {said}")
    sha = git.resolve_commit(store, "HEAD")
    if sha is None:  # pragma: no cover - a commit git made and cannot name
        raise StateError(f"the commit in {store} cannot be read back")
    return sha


def remove_from_repo(plan: ToStorePlan, worktree: Path, changed: Sequence[str]) -> str:
    """The repository leg, in the session's worktree: the manifest and every
    moved root removed, with ``changed`` (the wiring the host took out)
    committed alongside. A WRITE on the session's branch. Returns the sha."""
    import shutil

    worktree = Path(worktree)
    paths = [MANIFEST_REL, *plan.roots]
    for rel in paths:
        path = worktree / rel
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    message = (
        f"invariant store migrate --to store: the configuration and records move "
        f"to store {plan.store.name}"
    )
    done, said = git.commit_only(worktree, sorted({*paths, *changed}), message)
    if not done:
        raise StateError(f"could not commit the repository leg in {worktree}: {said}")
    sha = git.resolve_commit(worktree, "HEAD")
    if sha is None:  # pragma: no cover - a commit git made and cannot name
        raise StateError(f"the commit in {worktree} cannot be read back")
    return sha


def _write_yaml(path: Path, body: Mapping[str, Any]) -> None:
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(yaml.safe_dump(dict(body), sort_keys=False), encoding="utf-8")
    os.replace(tmp, path)


def lay_repo_leg(plan: ToRepoPlan, worktree: Path) -> int:
    """The repository leg's files, in the session's worktree, not yet
    committed: the records' history carried from the store onto its branch
    (each original commit, the same relative paths), the materialised
    ``.claude/invariant.yaml`` written and the pointer removed. A WRITE.
    Returns the commits carried."""
    worktree = Path(worktree)
    commits = transfer(plan.store, plan.store_head, plan.roots, worktree)
    target = worktree / MANIFEST_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    _write_yaml(target, plan.body)
    if plan.pointer is not None:
        (worktree / plan.pointer).unlink(missing_ok=True)
    return commits


def commit_repo_leg(plan: ToRepoPlan, worktree: Path, wiring: Sequence[str]) -> str:
    """Commit the repository leg on the session's branch: the manifest, the
    pointer's removal and ``wiring``, the committed host wiring, which the
    main checkout's ``.git/info/exclude`` still lists, so it is added with
    force. A WRITE. Returns the sha."""
    paths = sorted({MANIFEST_REL, *([plan.pointer] if plan.pointer else []), *wiring})
    message = (
        f"invariant store migrate --to repo: the configuration and records move "
        f"back from store {plan.store.name}"
    )
    done, said = git.commit_only(Path(worktree), paths, message, force=True)
    if not done:
        raise StateError(f"could not commit the repository leg in {worktree}: {said}")
    sha = git.resolve_commit(Path(worktree), "HEAD")
    if sha is None:  # pragma: no cover - a commit git made and cannot name
        raise StateError(f"the commit in {worktree} cannot be read back")
    return sha


def remove_from_store(plan: ToRepoPlan) -> str:
    """The store leg: this repository's block and its records removed from
    the store, its own level left as it is (ADR-020 D3). A WRITE in the
    store's main checkout. Only tracked files go; an ignored one stays,
    named by the plan. Returns the commit's sha."""
    store = plan.store
    for rel in plan.moved:
        (store / rel).unlink(missing_ok=True)
    for rel in sorted({str(PurePosixPath(m).parent) for m in plan.moved},
                      key=lambda d: d.count("/"), reverse=True):
        current = store / rel
        while current != store and current.is_dir() and not any(current.iterdir()):
            current.rmdir()
            current = current.parent
    body = _store_body(store)
    store_block = dict(body.get("store") or {})
    repos = dict(store_block.get("repos") or {})
    repos.pop(plan.key, None)
    store_block["repos"] = repos
    body["store"] = store_block
    _write_yaml(store / STORE_MANIFEST, body)
    message = f"invariant store migrate --to repo: {plan.key} takes its records back"
    done, said = git.commit_only(store, [STORE_MANIFEST, *plan.moved], message)
    if not done:
        raise StateError(f"could not commit the store leg in {store}: {said}")
    sha = git.resolve_commit(store, "HEAD")
    if sha is None:  # pragma: no cover - a commit git made and cannot name
        raise StateError(f"the commit in {store} cannot be read back")
    return sha



# -- the queue into a data store (ADR-035 D10, increment 3) --------------------

#: The toctree line the Sphinx starter writes for the plan page (ADR-035 D8):
#: the one spelling the move takes out of the docs index.
STARTER_PLAN_LINE = "   plan"

#: The plan page's document name, as a toctree or ``:doc:`` names it.
_PLAN_DOCUMENT = "plan"

_RECORDS_LINE = re.compile(r"^records:[ \t]*(#.*)?$")
_TOP_KEY = re.compile(r"^[^\s#]")


@dataclass(frozen=True)
class QueueAlreadyMoved:
    """The project's own level already places the records in a data store
    (ADR-035 D10: a second run says so and exits 0)."""

    records: list[str]
    #: The data store as this machine finds it, or ``None``.
    store: Path | None
    #: Why the data store is not on this machine, when it is not.
    unavailable: str | None = None


@dataclass
class QueueToStorePlan:
    """Everything ``store migrate --to store --records queue`` will write,
    decided up front (ADR-035 D10)."""

    top: Path
    identity: Identity
    #: Written to the repository's local git config first: it had no identity.
    new_local_id: str | None
    base: str
    head: str
    records: list[str]
    store: Path
    new_store: bool
    #: ``store init``'s naming note (ruling 14), when the default name was taken.
    note: str | None
    #: The store's ``invariant.yaml`` gains ``store.repos.<identity>: {}``.
    add_block: bool
    #: The project's own level, repository-relative, and its text with the key.
    manifest_rel: str
    manifest_text: str
    #: The queue file, repository-relative: deleted, and the same path in the store.
    queue_rel: str
    #: The plan page the repository leg deletes, when ``HEAD`` tracks it.
    page_rel: str | None = None
    #: The docs index the repository leg edits, and its text without the line.
    index_rel: str | None = None
    index_text: str | None = None
    #: An index that lists the page in a way the move does not edit.
    index_named: str | None = None
    #: The store's first remote's URL, when an existing store has one.
    remote: str | None = None

    @property
    def key(self) -> str:
        return self.identity.key

    @property
    def deleted(self) -> list[str]:
        """The files the repository leg deletes."""
        return [self.queue_rel, *([self.page_rel] if self.page_rel else [])]

    @property
    def paths(self) -> list[str]:
        """Exactly what the repository leg's commit carries."""
        return sorted(
            {self.manifest_rel, *self.deleted, *([self.index_rel] if self.index_text else [])}
        )

    @property
    def store_page(self) -> str:
        """The plan page's store-relative path: beside the queue (ADR-035 D8)."""
        return _page_beside(self.queue_rel)


def _page_beside(queue_rel: str) -> str:
    """``plan.rst`` in the queue file's own directory (ADR-035 D8)."""
    from .queue import PLAN_PAGE  # local: queue imports needs, which imports manifest

    parent = PurePosixPath(queue_rel).parent
    return PLAN_PAGE if parent.as_posix() == "." else (parent / PLAN_PAGE).as_posix()


def with_record_location(text: str, record: str, where: str) -> str | None:
    """``text``, a manifest, with ``records.<record>: <where>`` set by a line
    edit, so every other byte stays as it was; ``None`` where no line edit
    gives exactly that (a flow-style ``records``, a file that is no mapping).

    A ``<record>:`` line under a block-style ``records:`` is replaced, else
    one is inserted under it, else a ``records:`` block is appended. The
    result is parsed back, and answered only when it reads as the file with
    that one value set.
    """
    try:
        raw = yaml.safe_load(text) if text.strip() else {}
    except yaml.YAMLError:
        return None
    if not isinstance(raw, Mapping):
        return None
    current = raw.get("records")
    if current is not None and not isinstance(current, Mapping):
        return None
    want = {**dict(raw), "records": {**dict(current or {}), record: where}}
    entry = f"{record}: {where}\n"
    lines = text.splitlines(keepends=True)
    if "records" not in raw:
        tail = "" if not text or text.endswith("\n") else "\n"
        out = f"{text}{tail}records:\n  {entry}"
    else:
        starts = [n for n, line in enumerate(lines) if _RECORDS_LINE.match(line.rstrip("\r\n"))]
        if len(starts) != 1:
            return None
        start = starts[0]
        end = start + 1
        while end < len(lines) and not _TOP_KEY.match(lines[end]):
            end += 1
        children = [
            n for n in range(start + 1, end)
            if lines[n].strip() and not lines[n].lstrip().startswith("#")
        ]
        indent = (
            lines[children[0]][: len(lines[children[0]]) - len(lines[children[0]].lstrip())]
            if children else "  "
        )
        same = [
            n for n in children
            if re.match(rf"^{re.escape(indent)}{re.escape(record)}:(\s|$)", lines[n])
        ]
        if same:
            lines[same[0]] = indent + entry
        else:
            lines.insert(start + 1, indent + entry)
        out = "".join(lines)
    try:
        return out if yaml.safe_load(out) == want else None
    except yaml.YAMLError:
        return None


def without_starter_plan(text: str) -> str | None:
    """The docs index ``text`` without the starter's toctree line for the
    plan page (:data:`STARTER_PLAN_LINE`), and without a toctree that line
    alone filled; ``None`` where no top-level toctree holds that line
    (ADR-035 D8). Pure: the caller reads and writes the file."""
    lines = text.splitlines(keepends=True)
    for start, line in enumerate(lines):
        if line.rstrip("\r\n") != ".. toctree::":
            continue
        end = start + 1
        while end < len(lines) and (not lines[end].strip() or lines[end][0] in " \t"):
            end += 1
        entries = [
            n for n in range(start + 1, end)
            if lines[n].strip() and not lines[n].strip().startswith(":")
        ]
        starter = [n for n in entries if lines[n].rstrip("\r\n") == STARTER_PLAN_LINE]
        if not starter:
            continue
        if len(entries) > 1:
            del lines[starter[0]]
        else:
            first = start
            if end >= len(lines):
                while first > 0 and not lines[first - 1].strip():
                    first -= 1
            del lines[first:end]
        return "".join(lines)
    return None


def lists_plan(text: str) -> bool:
    """Whether the docs index ``text`` names the plan page as a document, by
    a toctree entry or a ``:doc:`` role, in any spelling."""
    from .docformat import RstReader

    return any(
        link.document and link.target.strip().strip("/").removeprefix("./") == _PLAN_DOCUMENT
        for link in RstReader().links(text)
    )


def plan_queue_to_store(
    manifest: Any,
    cwd: Path,
    records: Sequence[str],
    *,
    store: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> QueueToStorePlan | QueueAlreadyMoved:
    """Decide ``store migrate --to store --records <records>`` (ADR-035 D10),
    or refuse naming every reason. Nothing is written.

    Where it runs, a store project (:need:`IDEA_053`) and a record outside
    ``DATA_STORE_RECORDS`` are refused first and alone; every other reason
    is collected. A project whose own level already places every record in a
    data store answers :class:`QueueAlreadyMoved`.
    """
    from .manifest import DATA_STORE_RECORDS, data_store_records  # local: lazy cycle

    records = list(dict.fromkeys(r.strip() for r in records if r.strip()))
    direction = f"store --records {','.join(records)}"
    top = _placed(manifest, cwd, direction)
    if manifest.store is not None:
        raise MigrateRefused(
            direction,
            [
                (
                    f"the configuration is already in store {manifest.store.name}: "
                    f"--records moving single records within a store project is "
                    f"IDEA_053, not built"
                )
            ],
        )
    if manifest.location.kind != "repo":
        raise MigrateRefused(
            direction,
            [
                (
                    "this project is defined by its pointer, not an in-repo manifest: "
                    "--records moves a record of an in-repo project into a data store"
                )
            ],
        )
    outside = [r for r in records if r not in DATA_STORE_RECORDS]
    if outside or not records:
        raise MigrateRefused(
            direction,
            [
                (
                    f"{', '.join(outside) or 'no record'} is not a record an in-repo "
                    f"project may keep in a data store: DATA_STORE_RECORDS holds "
                    f"{', '.join(DATA_STORE_RECORDS)} (ADR-035 D4). 'invariant store "
                    f"migrate --to store' moves every record, the configuration with them"
                )
            ],
        )

    rel = manifest.location.relpath
    own = top / rel
    try:
        raw = yaml.safe_load(own.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise MigrateRefused(direction, [f"{rel} cannot be read: {exc}"]) from exc
    if set(records) <= set(data_store_records(raw if isinstance(raw, Mapping) else {})):
        data = getattr(manifest, "data_store", None)
        reasons_away = getattr(manifest, "unavailable_records", {}) or {}
        return QueueAlreadyMoved(
            records=records,
            store=Path(data.root) if data is not None else None,
            unavailable=next((reasons_away[r] for r in records if r in reasons_away), None),
        )

    from .manifest import manifest_tracking  # local: lazy cycle
    from .queue import DEFAULT_PATH, plan_page

    reasons: list[str] = []
    tracking = manifest_tracking(top, rel)
    committed = _text_at(top, "HEAD", rel) if tracking == "committed" else None
    if tracking != "committed":
        reasons.append(
            f"{rel} is not committed at HEAD ({tracking or 'unreadable'}): the "
            f"repository leg edits the committed file. Commit it first."
        )
    elif git.changed_under(top, [rel]):
        reasons.append(
            f"{rel} has uncommitted changes: the repository leg edits the committed "
            f"file. Commit or discard them first."
        )
    base, head = _branch(top, reasons)
    marker = read_marker(manifest.state_root)
    if marker is not None:
        reasons.append(
            f"store migrate is already moving this project, in session "
            f"{marker['session']}: finish it with 'invariant session merge --id "
            f"{marker['session']}', or abandon it, first"
        )

    value = manifest.get("paths.queue") or DEFAULT_PATH
    queue_rel = _under(value, top)
    if queue_rel is None or git.exists_at(top, "HEAD", queue_rel) is not True:
        reasons.append(
            f"the queue file {value} is absent: it is not tracked at HEAD inside the "
            f"repository, so there is no committed queue to move"
        )
    manifest_text = None
    if committed is not None:
        manifest_text = committed
        for record in records:
            manifest_text = (
                with_record_location(manifest_text, record, "store")
                if manifest_text is not None else None
            )
        if manifest_text is None:
            reasons.append(
                f"{rel} cannot take records.queue: store by a line edit (its records "
                f"block is not a block mapping): set 'records: {{queue: store}}' by "
                f"hand, commit it, and the next run says the move is made"
            )

    page_rel = index_rel = index_text = index_named = None
    page, _why = plan_page(manifest)
    if page is not None:
        page_rel = _under(page, top)
        if page_rel is not None and git.exists_at(top, "HEAD", page_rel) is not True:
            page_rel = None
        index = _under(Path(page).parent / "index.rst", top)
        text = _text_at(top, "HEAD", index) if index is not None else None
        if text is not None:
            edited = without_starter_plan(text)
            if edited is not None:
                index_rel, index_text = index, edited
            elif lists_plan(text):
                index_named = index

    identity = repo_identity(top)
    local_id = None
    if identity is None:
        local_id = new_local_id(top.name)
        identity = Identity(key=local_id, origin=None, local_id=local_id)
    user = load_user_config(env)
    linked = user.repos.get(identity.key)
    linked_path = None
    if linked is not None:
        path = Path(linked["store"]).expanduser()
        linked_path = (path if path.is_absolute() else user.path.parent / path).resolve()

    target, new_store, note = _queue_target(identity, top, store, linked_path, user, env,
                                           reasons)
    if target is not None and linked_path is not None and linked_path != target:
        reasons.append(
            f"{identity.key} is already linked to {linked_path} in "
            f"{display_path(user.path)}; a project has one store"
        )
    add_block, remote = new_store, None
    if target is not None and not new_store:
        add_block, remote = _check_data_store(target, identity, reasons)
    if target is not None and queue_rel is not None:
        _check_store_page(target, queue_rel, reasons)

    if reasons or target is None or manifest_text is None or queue_rel is None:
        raise MigrateRefused(direction, reasons)
    return QueueToStorePlan(
        top=top,
        identity=identity,
        new_local_id=local_id,
        base=base,
        head=head,
        records=records,
        store=target,
        new_store=new_store,
        note=note,
        add_block=add_block,
        manifest_rel=rel,
        manifest_text=manifest_text,
        queue_rel=queue_rel,
        page_rel=page_rel,
        index_rel=index_rel,
        index_text=index_text,
        index_named=index_named,
        remote=remote,
    )


def _text_at(top: Path, rev: str, rel: str) -> str | None:
    """``rel``'s text at ``rev``, every byte kept, or ``None`` where git cannot
    show it or it is not UTF-8. The queue move edits what it reads and writes
    it back, so it reads the blob (``core/git.blob_at``), never the stripped
    ``file_at``, whose tail would be lost (ADR-035 increment 5)."""
    blob = git.blob_at(top, rev, rel)
    if blob is None:
        return None
    try:
        return blob.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _queue_target(
    identity: Identity,
    top: Path,
    store: Path | None,
    linked: Path | None,
    user: Any,
    env: Mapping[str, str] | None,
    reasons: list[str],
) -> tuple[Path | None, bool, str | None]:
    """``(target, new, naming note)`` for a data store: ``--store``, else the
    store the user level links the repository to, else the default path."""
    if store is None and linked is not None:
        store = linked
    if store is not None:
        return _target(identity, top, store, user, env, reasons)
    try:
        target, note = plan_store_path(
            identity, top, user.store_naming, invariant_home(env) / STORES_DIR
        )
    except ManifestError as exc:
        reasons.append(f"{exc}, or pass it as --store")
        return None, False, None
    return target.resolve(), True, note


def _check_data_store(
    target: Path, identity: Identity, reasons: list[str]
) -> tuple[bool, str | None]:
    """Refusals that read an existing store as a data store; returns
    ``(the block is to be added, the store's remote URL)``."""
    try:
        top_level, repos = read_store_manifest(target)
    except ManifestError as exc:
        reasons.append(str(exc))
        return False, None
    keys = [k for k in (identity.key, identity.local_id) if k and k in repos]
    mine = repos[keys[0]] if keys else None
    if mine:
        reasons.append(
            f"the store {target} lists this repository ({identity.key}) with settings "
            f"({', '.join(sorted(mine))}): it is this repository's home, not a data "
            f"store, whose block is empty (ADR-035 D5)"
        )
    homes = sorted(k for k, block in repos.items() if block and k not in keys)
    if top_level.get("project") is not None or homes:
        named = (
            "its own level names a project" if top_level.get("project") is not None
            else f"it holds the configuration of {', '.join(homes)}"
        )
        reasons.append(
            f"the store {target} is a home store ({named}): a data store's commit at "
            f"each queue write would enter its docs lock's spans (ADR-035 D6). Name "
            f"another store, or none for a new one"
        )
    add = not keys
    path = target / STORE_MANIFEST
    if add and holds_comments(path) and not holds_only_init_comment(path):
        reasons.append(
            f"{path} holds comments that adding this repository's block would drop: "
            f"add '{identity.key}: {{}}' under store.repos by hand and commit it, then "
            f"migrate"
        )
    if add and git.changed_under(target, [STORE_MANIFEST]):
        reasons.append(f"{path} has uncommitted changes: commit them in the store first")
    from .storesync import settings_of, standing  # local: storesync imports stores

    try:
        sync = settings_of(top_level.get("sync") or {})
    except ManifestError as exc:
        reasons.append(str(exc))
        sync = None
    if sync is not None:
        out = standing(target, sync)
        if out.stops:
            said = " ".join(out.lines())
            reasons.append(
                said + ("" if "invariant store pull" in said
                        else " Run 'invariant store pull' first.")
            )
    remotes = git.remotes(target) or []
    remote = git.config_value(target, f"remote.{remotes[0]}.url") if remotes else None
    return add, remote


def _check_store_page(target: Path, queue_rel: str, reasons: list[str]) -> None:
    """A reason when a ``plan.rst`` beside the queue's store path is not the
    managed page, which the store's first render would write over."""
    from . import guidelines as managed

    page = target / _page_beside(queue_rel)
    if not page.is_file():
        return
    try:
        marker, _body = managed.split_managed(page.read_text(encoding="utf-8"), "sphinx")
    except (OSError, UnicodeDecodeError):
        marker = None
    if marker is None:
        reasons.append(
            f"{page} exists without invariant's managed marker: the plan page is "
            f"rendered there beside the queue, and never over a page written by hand. "
            f"Move it out of the store first"
        )


def write_data_store(plan: QueueToStorePlan) -> None:
    """The data store's ``invariant.yaml``: created, with ``version`` and
    ``store.repos.<identity>: {}``, or that block added to an existing store.
    A WRITE, left for :func:`commit_data_store`. Nothing where the store
    already lists the repository."""
    if plan.new_local_id is not None:
        write_local_id(plan.top, plan.new_local_id)
    if plan.new_store:
        plan.store.mkdir(parents=True, exist_ok=True)
        made, said = git.init_repository(plan.store)
        if not made:
            raise StateError(f"could not create a git repository at {plan.store}: {said}")
        _write_yaml(
            plan.store / STORE_MANIFEST, {"version": 1, "store": {"repos": {plan.key: {}}}}
        )
        return
    if not plan.add_block:
        return
    body = _store_body(plan.store)
    store_block = dict(body.get("store") or {})
    repos = dict(store_block.get("repos") or {})
    repos[plan.key] = {}
    store_block["repos"] = repos
    body["store"] = store_block
    _write_yaml(plan.store / STORE_MANIFEST, body)


def commit_data_store(plan: QueueToStorePlan) -> str | None:
    """Commit what :func:`write_data_store` wrote, through the store's hooks.
    A WRITE. The sha, or ``None`` where nothing was written."""
    if not (plan.new_store or plan.add_block):
        return None
    what = ", ".join(plan.records)
    return _commit_store_manifest(
        plan.store, f"invariant store migrate --records {what}: the data store for {plan.key}"
    )


def remove_queue_from_repo(plan: QueueToStorePlan, worktree: Path) -> str:
    """The repository leg, in the session's worktree: the own level with the
    key, the queue file and the page deleted, the index without the plan
    line, committed as exactly those paths. A WRITE on the session's branch.
    Returns the sha."""
    worktree = Path(worktree)
    (worktree / plan.manifest_rel).write_text(plan.manifest_text, encoding="utf-8")
    for rel in plan.deleted:
        (worktree / rel).unlink(missing_ok=True)
    if plan.index_rel is not None and plan.index_text is not None:
        (worktree / plan.index_rel).write_text(plan.index_text, encoding="utf-8")
    what = ", ".join(plan.records)
    message = (
        f"invariant store migrate --to store --records {what}: the {what} moves to "
        f"data store {plan.store.name}"
    )
    done, said = git.commit_only(worktree, plan.paths, message)
    if not done:
        raise StateError(f"could not commit the repository leg in {worktree}: {said}")
    sha = git.resolve_commit(worktree, "HEAD")
    if sha is None:  # pragma: no cover - a commit git made and cannot name
        raise StateError(f"the commit in {worktree} cannot be read back")
    return sha


# -- the carry at a queue move's merge (ADR-035 D10, increment 4) -----------------

#: The store commit that holds the main checkout's working bytes (D10 step 2).
CARRY_MESSAGE = "Queue: carried over at the move"

#: What each step of the carry does, as a refusal names it.
CARRY_STEPS = {
    1: "carry the history",
    2: "write the working copies",
    3: "check the copy",
    4: "discard the main checkout's working changes",
}


class CarryRefused(UsageError):
    """A step of the carry failed: the store is put back, nothing merged (exit 2)."""

    def __init__(self, step: int, reason: str, store_head: str | None = None) -> None:
        self.step = step
        self.reason = reason
        at = f"; the data store's branch is at {store_head[:12]}" if store_head else ""
        super().__init__(
            f"session merge refused at step {step} of the queue's carry "
            f"({CARRY_STEPS[step]}): {reason}{at}, and nothing was merged. Run "
            f"'invariant session merge' again once the cause is fixed."
        )


@dataclass(frozen=True)
class Carried:
    """What a carry did (D10 steps 1 to 4): a value."""

    #: The base's commit the history was carried from.
    base: str
    #: The store's commit once the carry was done.
    store: str
    #: The history's commits carried in step 1.
    commits: int
    #: The roots step 2 wrote over the store's copies, repository-relative.
    wrote: list[str]
    #: The main checkout's working bytes of each root, read in step 2.
    held: dict[str, bytes] = field(default_factory=dict)


def carry_rels(queue_rel: str, roots: Sequence[str]) -> list[str]:
    """The roots whose history and bytes are carried: the queue, and the page
    only where it lies beside the queue, the store's page (ADR-035 D8); a page
    elsewhere would be a copy nothing reads, so the landing's render writes
    the store's instead."""
    beside = _page_beside(queue_rel)
    return [rel for rel in roots if rel == queue_rel or rel == beside]


def carry_queue(
    top: Path, base: str, store: Path, queue_rel: str, roots: Sequence[str],
    *, since: tuple[str, str] | None = None,
) -> Carried:
    """Carry a queue move's queue into the data store (D10 steps 1 to 4).
    WRITES in the store and the main checkout ``top``.

    1. the history of the carried roots (:func:`carry_rels`) at ``base``,
       which ``top`` must have checked out, onto the store's branch: only the
       commits after ``since``'s base commit where both of ``since``'s
       commits are still on their branches, else the whole history;
    2. ``top``'s working bytes of each carried root written over the store's
       copy where they differ, and committed (:data:`CARRY_MESSAGE`);
    3. the store's queue checked against ``top``'s (:func:`queue_differences`);
    4. ``top``'s working changes to every root discarded, in one git command.

    A failure at any step puts the store's branch and its copies of the roots
    back to the commit before step 1 and raises :class:`CarryRefused` naming
    the step; a step 4 that stopped part way has the bytes it held written
    back. The caller holds the queue's lock throughout.
    """
    top, store = Path(top), Path(store)
    rels = carry_rels(queue_rel, roots)
    pre = git.resolve_commit(store, "HEAD")
    if pre is None:
        raise CarryRefused(1, f"the data store {store} has no commit to carry onto")
    if queue_rel not in roots:
        raise CarryRefused(
            1, f"the move's session deletes {', '.join(roots) or 'nothing'}, not the "
            f"queue file {queue_rel} the main checkout reads", pre,
        )
    branch = git.current_branch(top)
    if branch != base:
        raise CarryRefused(
            1, f"the main checkout is on {branch or 'a detached head'}, not the base "
            f"{base} this merge fast-forwards; switch it to {base} first", pre,
        )
    dirty = git.changed_under(store, list(roots))
    if dirty is None or dirty:
        named = ", ".join(dirty) if dirty else "the queue's paths"
        raise CarryRefused(
            1, f"the data store carries uncommitted changes to {named}; commit or "
            f"remove them there first", pre,
        )
    head = git.resolve_commit(top, base)
    if head is None:
        raise CarryRefused(1, f"the base {base} names no commit", pre)

    try:
        # Step 2's input, read before anything is written: a queue missing
        # from the working tree refuses with nothing to undo.
        held = _working_bytes(top, roots, queue_rel)
    except (InvariantError, OSError) as exc:
        raise CarryRefused(2, str(exc), pre) from exc
    step = 1
    try:
        commits = transfer(top, _carry_range(top, store, head, since), rels, store)
        step = 2
        wrote = _write_over(store, rels, held)
        if wrote:
            note = commit_paths(store, wrote, CARRY_MESSAGE)
            if note:
                raise StateError(f"the store refused the commit: {note}")
        step = 3
        problems = queue_differences(store / queue_rel, top / queue_rel)
        if problems:
            raise StateError("; ".join(problems))
        step = 4
        _discard(top, base, list(roots))
    except (InvariantError, OSError) as exc:
        undone = _undo(store, pre, list(roots))
        if step == 4:
            restore_working(top, Carried(head, pre, 0, [], held))
        reason = str(exc) + (f"; {undone}" if undone else "")
        raise CarryRefused(step, reason, pre) from exc
    after = git.resolve_commit(store, "HEAD") or pre
    return Carried(head, after, commits, wrote, held)


def _carry_range(top: Path, store: Path, head: str, since: tuple[str, str] | None) -> str:
    """The revision step 1 exports: ``<since base>..<head>`` where an earlier
    carry's commits are still on both branches, else ``head``, everything."""
    if since is not None:
        done_base, done_store = since
        if git.is_ancestor(top, done_base, head) and git.is_ancestor(store, done_store, "HEAD"):
            return f"{done_base}..{head}"
    return head


def _working_bytes(top: Path, roots: Sequence[str], queue_rel: str) -> dict[str, bytes]:
    """The main checkout's working bytes of each root; the queue must be there."""
    held: dict[str, bytes] = {}
    for rel in roots:
        path = top / rel
        if path.is_file():
            held[rel] = path.read_bytes()
        elif rel == queue_rel:
            raise StateError(
                f"the main checkout has no {rel} in its working tree; put it back "
                f"with 'git checkout -- {rel}'"
            )
    return held


def _write_over(store: Path, rels: Sequence[str], held: Mapping[str, bytes]) -> list[str]:
    """Write the held bytes over the store's copies that differ: the paths written."""
    wrote: list[str] = []
    for rel in rels:
        data = held.get(rel)
        if data is None:
            continue
        target = store / rel
        if target.is_file() and target.read_bytes() == data:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        wrote.append(rel)
    return wrote


def _discard(top: Path, base: str, rels: list[str]) -> None:
    """Step 4: the main checkout's working changes to ``rels`` discarded."""
    done, said = git.restore_paths(top, base, rels)
    if not done:
        raise StateError(f"git could not discard them: {said}")


def _undo(store: Path, pre: str, rels: list[str]) -> str | None:
    """Put the store's branch and its copies of ``rels`` back at ``pre``;
    ``None``, or what could not be undone and how to finish it by hand."""
    moved, said = git.reset_soft(store, pre)
    if moved:
        moved, said = git.restore_paths(store, pre, rels)
    if moved:
        return None
    return (
        f"and the store could not be put back ({said}): reset it by hand with "
        f"'git reset --hard {pre}' in {store}"
    )


def restore_working(top: Path, carried: Carried) -> list[str]:
    """Write the main checkout's held working bytes back where they no longer
    match: after a step 4 that stopped part way, and after a fast-forward that
    failed (the move is not merged, so the chain still reads them there).
    A WRITE in ``top``. Returns the paths written."""
    wrote: list[str] = []
    for rel, data in carried.held.items():
        path = Path(top) / rel
        if path.is_file() and path.read_bytes() == data:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        wrote.append(rel)
    return wrote


def queue_differences(carried: Path, working: Path) -> list[str]:
    """How the store's queue at ``carried`` differs from the main checkout's at
    ``working`` (D10 step 3): each difference named, none when equal.

    The digest, the entries' ids and states in order, ``next``, ``mirrored``, ``dismissed``,
    and the keys this build does not know, at the top and on each entry.
    """
    from dataclasses import fields as dataclass_fields

    from .queue import Entry, parse, queue_digest  # local: queue imports needs

    raws: list[dict[str, Any]] = []
    for path in (carried, working):
        try:
            raws.append(json.loads(Path(path).read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            return [f"the queue at {path} cannot be read: {exc}"]
    try:
        queues = [
            parse(raw, f"the queue at {path}")
            for raw, path in zip(raws, (carried, working), strict=True)
        ]
    except InvariantError as exc:
        return [str(exc)]
    one, two = queues
    out: list[str] = []
    if queue_digest(one) != queue_digest(two):
        out.append(f"queue_digest {queue_digest(one)} is not {queue_digest(two)}")
    if [(e.id, e.state) for e in one.entries] != [(e.id, e.state) for e in two.entries]:
        out.append("the entries' ids and states differ")
    if one.next != two.next:
        out.append(f"next is {one.next}, not {two.next}")
    if one.mirrored != two.mirrored:
        out.append("mirrored differs")
    if one.dismissed != two.dismissed:
        out.append("dismissed differs")
    known = {"version", "next", "entries", "mirrored", "dismissed"}
    if {k: v for k, v in raws[0].items() if k not in known} != {
        k: v for k, v in raws[1].items() if k not in known
    }:
        out.append("the queue's unknown keys differ")
    entry_known = {f.name for f in dataclass_fields(Entry)}

    def unknown(raw: dict[str, Any]) -> dict[str, dict[str, Any]]:
        return {
            str(row.get("id")): {k: v for k, v in row.items() if k not in entry_known}
            for row in raw.get("entries") or [] if isinstance(row, dict)
        }

    first, second = unknown(raws[0]), unknown(raws[1])
    for entry_id in sorted(set(first) | set(second)):
        if first.get(entry_id) != second.get(entry_id):
            out.append(f"entry {entry_id}'s unknown keys differ")
    return out
