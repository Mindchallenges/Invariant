"""Stores: where a project's records live outside its repository (ADR-014 D2).

A store is a git repository at any path, ``~/.invariant/stores/<name>`` by
default. Its root holds ``invariant.yaml``, the store level of the config
(D3, 5b), which declares the repos it serves under ``store.repos``. A repo
names its store through its pointer, ``.invariant.yaml`` at the repo root, or
through the user level's ``repos:`` map, keyed on the repo's identity (D4);
the first that answers wins. A store must list the repo's identity, or it is
refused naming both, so a wrong link cannot make one project's gates read
another project's docs.

This module reads stores and pointers and writes the user-level link. It
knows nothing of hosts (ruling 12) and does not resolve a configuration:
``Manifest.locate`` asks it where the levels are and merges them.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from . import git, yamlread
from .doclock import parse_docs_lock
from .errors import ManifestError, StateError
from .home import (
    UserConfig,
    display_path,
    invariant_home,
    load_user_config,
    user_config_path,
)
from .identity import Identity, new_local_id, repo_identity, write_local_id

#: The store level of the config, at the store's root.
STORE_MANIFEST = "invariant.yaml"

#: The repo pointer, at the repo's root (D3, 5c).
POINTER = ".invariant.yaml"

#: Where stores are created by default, inside the home.
STORES_DIR = "stores"

#: The keys a pointer may hold. Policy lives in the store, reviewed there.
POINTER_KEYS = ("version", "store", "records")

#: The ``store`` keys this build reads. ``docs_lock`` is D5 (increment 4a);
#: ``publish`` was dropped at acceptance.
STORE_KEYS = ("repos", "docs_lock")

#: An scp-like remote, ``user@host:path``.
_SCP_REMOTE = re.compile(r"^[\w.-]+@[\w.-]+:")


class StoreAbsent(ManifestError):
    """A store a link or pointer names whose folder is not on this machine.

    A ``ManifestError`` like any refusal of the lookup, so every caller that
    refuses it keeps doing so; told apart by the in-repo data store's lookup,
    which reads it as the record being unavailable here (ADR-035 D12).
    ``root`` is the folder that was named.
    """

    def __init__(self, message: str, root: Path) -> None:
        super().__init__(message)
        self.root = root


@dataclass(frozen=True)
class StoreLink:
    """A repo's store, as the lookup found it."""

    #: The store's root, its main checkout.
    root: Path
    #: The store's folder name, shown in provenance labels for reading only:
    #: a store is matched by identity, never by its name (ruling 14).
    name: str
    #: The identity of the repo that named it.
    identity: Identity | None
    #: The key the store lists the repo under: the identity's key, or its
    #: local ID when the link predates the origin.
    key: str
    #: ``pointer`` or ``user``: which level named the store.
    via: str
    #: The repo has an origin the link is not keyed on: it was linked by its
    #: local ID before a remote was added (D4). ``doctor`` says so.
    mismatch: bool = False

    @property
    def label(self) -> str:
        """The provenance label of the store's own level."""
        return f"store:{self.name}"

    @property
    def repo_label(self) -> str:
        """The provenance label of the store's block for this repo."""
        return f"store:{self.name}#{self.key}"


@dataclass(frozen=True)
class Pointer:
    """A repo's pointer: which store, and where its records live."""

    path: Path
    store: str | None
    #: The pointer's level of the config: its ``records`` block, if any.
    level: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class StoreLevels:
    """What a store contributes to a configuration (D3, 5b)."""

    link: StoreLink
    #: The store's own level, without its ``store`` block.
    top: dict[str, Any]
    #: ``store.repos.<key>``: the store's settings for this repo alone.
    repo: dict[str, Any]


def _read_yaml(path: Path, what: str) -> Any:
    try:
        return yamlread.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ManifestError(f"{what} {path} is not valid YAML: {exc}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise ManifestError(f"{what} {path} cannot be read: {exc}") from exc


def is_remote(value: str) -> bool:
    """Does ``value`` name a remote rather than a path on this machine?"""
    return "://" in value or bool(_SCP_REMOTE.match(value))


def read_pointer(top: Path) -> Pointer | None:
    """The pointer at ``top``, or ``None``. A pointer setting policy is refused."""
    path = Path(top) / POINTER
    if not path.is_file():
        return None
    raw = _read_yaml(path, "the pointer")
    if raw is None:
        raw = {}
    if not isinstance(raw, Mapping):
        raise ManifestError(f"the pointer {path} must contain a mapping")
    for key in raw:
        if key not in POINTER_KEYS:
            raise ManifestError(
                f"the pointer {path} sets {key!r}. A pointer holds only "
                f"{', '.join(POINTER_KEYS)} (ADR-014 D3): a store project's policy "
                f"lives in its store, where it is reviewed."
            )
    if raw.get("version", 1) != 1:
        raise ManifestError(
            f"the pointer {path} is version {raw['version']}; this release "
            f"understands version 1"
        )
    store = raw.get("store")
    if store is not None and not (isinstance(store, str) and store.strip()):
        raise ManifestError(f"the pointer {path}: store must be a path, got {store!r}")
    level = {"records": raw["records"]} if "records" in raw else {}
    return Pointer(path=path, store=store, level=level)


def find_store(
    top: Path, identity: Identity | None, pointer: Pointer | None, user: UserConfig
) -> StoreLink | None:
    """The store the repo at ``top`` names, or ``None`` when it names none.

    The pointer's ``store`` first, then the user level's entry for the
    identity, then, when the repo has an origin the user level does not
    know, its entry for the local ID (D4: a remote added after the link).
    A store that is named and absent is refused, naming ``store clone``: the
    first clone of a store on a machine is explicit (D7, ruling 18). A
    pointer naming a remote is found through the user level's entry for the
    identity, which ``store clone`` writes.
    """
    if pointer is not None and pointer.store is not None:
        value = pointer.store.strip()
        if is_remote(value):
            return _cloned(value, pointer, top, identity, user)
        if identity is None:
            raise ManifestError(
                f"the pointer {pointer.path} names a store, but the repository "
                f"at {top} has no identity: no origin and no invariant.id. Run "
                f"'invariant store link {value}' to write one."
            )
        path = Path(value).expanduser()
        root = path if path.is_absolute() else Path(top) / path
        return _existing(
            root, f"the pointer {pointer.path}", identity, identity.key, "pointer"
        )
    if identity is None:
        return None
    key, mismatch = identity.key, False
    entry = user.repos.get(key)
    if entry is None and identity.local_id and identity.local_id != key:
        key, mismatch = identity.local_id, True
        entry = user.repos.get(key)
    if entry is None:
        return None
    path = Path(entry["store"]).expanduser()
    root = path if path.is_absolute() else user.path.parent / path
    source = f"the user config {display_path(user.path)} (repos.{key})"
    return _existing(root, source, identity, key, "user", mismatch)


def _cloned(
    remote: str, pointer: Pointer, top: Path, identity: Identity | None, user: UserConfig
) -> StoreLink:
    """The local copy of the remote store a pointer names (D7).

    Found through the user level's entry for the repo's identity, which
    ``store clone`` registers. With none, nothing is cloned implicitly
    (ruling 18): the lookup stops, naming the command.
    """
    clone = f"invariant store clone {remote}"
    if identity is None:
        raise ManifestError(
            f"the pointer {pointer.path} names the store {remote}, but the "
            f"repository at {top} has no identity: no origin and no invariant.id"
        )
    key = identity.key
    entry = user.repos.get(key)
    if entry is None and identity.local_id:
        key, entry = identity.local_id, user.repos.get(identity.local_id)
    if entry is None:
        raise ManifestError(
            f"the pointer {pointer.path} names the store {remote}, which is not on "
            f"this machine. The first clone of a store is explicit and shows the "
            f"commands it declares before anything runs them (ADR-014 D7, ruling "
            f"18). Run '{clone}'."
        )
    path = Path(entry["store"]).expanduser()
    root = path if path.is_absolute() else user.path.parent / path
    source = f"the pointer {pointer.path}, cloned as the user config's repos.{key}"
    return _existing(root, source, identity, key, "pointer", remote=remote)


def _existing(
    root: Path,
    source: str,
    identity: Identity,
    key: str,
    via: str,
    mismatch: bool = False,
    remote: str | None = None,
) -> StoreLink:
    root = root.resolve()
    if not root.is_dir():
        clone = f"invariant store clone {remote or '<remote>'} --path {root}"
        raise StoreAbsent(
            f"the store {root}, named by {source}, does not exist on this machine. "
            f"The first clone of a store is explicit (ADR-014 D7, ruling 18): run "
            f"'{clone}'.",
            root,
        )
    if not (root / STORE_MANIFEST).is_file():
        raise ManifestError(
            f"{root}, named by {source}, has no {STORE_MANIFEST}, so it is no store"
        )
    return StoreLink(root=root, name=root.name, identity=identity, key=key, via=via,
                     mismatch=mismatch)


def read_store_manifest(root: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """A store's own level and its ``store.repos`` map, each checked."""
    path = Path(root) / STORE_MANIFEST
    raw = _read_yaml(path, "the store config")
    if raw is None:
        raw = {}
    if not isinstance(raw, Mapping):
        raise ManifestError(f"the store config {path} must contain a mapping")
    if "store_naming" in raw:
        raise ManifestError(
            f"the store config {path} sets store_naming. A store's folder is named "
            f"when 'invariant store init' creates it, before any store level "
            f"exists, so only the user level's store_naming is read."
        )
    block = raw.get("store") or {}
    if not isinstance(block, Mapping):
        raise ManifestError(f"the store config {path}: store must be a mapping")
    for key in block:
        if key not in STORE_KEYS:
            raise ManifestError(
                f"the store config {path} sets store.{key}, which this build does "
                f"not read; it reads {', '.join(STORE_KEYS)}"
            )
    # Checked at load, so an overlapping area is refused before any session
    # can take a unit of it (ADR-014 D5).
    parse_docs_lock(block.get("docs_lock"), path)
    repos = block.get("repos") or {}
    if not isinstance(repos, Mapping):
        raise ManifestError(
            f"the store config {path}: store.repos must be a mapping of repo "
            f"identity to its own settings"
        )
    checked: dict[str, dict[str, Any]] = {}
    for identity, settings in repos.items():
        settings = settings or {}
        if not isinstance(settings, Mapping):
            raise ManifestError(
                f"the store config {path}: store.repos.{identity} must be a mapping"
            )
        checked[str(identity)] = dict(settings)
    top = {key: value for key, value in raw.items() if key != "store"}
    return top, checked


def store_root_of(path: Path) -> Path | None:
    """The store a path lies in: the nearest git top level above it, when its
    ``invariant.yaml`` declares ``store.repos``; else ``None``.

    What the hook asks of a path no project claims (ADR-014 D5, increment 4b):
    a store path names no session, so a call into another project's store
    is recorded nowhere rather than taken for ungoverned. Read without a
    subprocess; a config that does not load answers ``None``, since this only
    names where a path lies and the refusal belongs to the load.
    """
    try:
        start = Path(path).resolve()
    except OSError:  # pragma: no cover - a resolve that cannot answer
        return None
    for candidate in (start, *start.parents):
        if not (candidate / ".git").exists():
            continue
        if not (candidate / STORE_MANIFEST).is_file():
            return None
        try:
            raw = yamlread.safe_load((candidate / STORE_MANIFEST).read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            return None
        block = raw.get("store") if isinstance(raw, Mapping) else None
        if isinstance(block, Mapping) and isinstance(block.get("repos"), Mapping):
            return candidate
        return None
    return None


def store_levels(link: StoreLink) -> StoreLevels:
    """The levels ``link``'s store contributes, refused unless it lists the repo."""
    top, repos = read_store_manifest(link.root)
    key = link.key
    if key not in repos and link.via == "pointer" and link.identity is not None:
        local = link.identity.local_id
        if local and local in repos:
            key = local
    if key not in repos:
        raise ManifestError(
            f"the store {link.root} does not list this repository ({link.key}) "
            f"under store.repos, so it is not read for it: a wrong link must not "
            f"make one project's gates read another's records. If this store "
            f"serves it, add '{link.key}: {{}}' under store.repos in "
            f"{link.root / STORE_MANIFEST}."
        )
    if key != link.key:
        link = StoreLink(link.root, link.name, link.identity, key, link.via, link.mismatch)
    return StoreLevels(link=link, top=top, repo=repos[key])


# -- naming (ruling 14) ---------------------------------------------------------


def repo_name(identity: Identity, top: Path) -> str:
    """The repo form: the origin's last segment, or the directory name."""
    if identity.origin:
        return identity.origin.rsplit("/", 1)[-1]
    return Path(top).name


def url_name(identity: Identity) -> str:
    """The URL form: the origin with slashes as underscores, else the local ID."""
    if identity.origin:
        return identity.origin.replace("/", "_")
    return (identity.local_id or identity.key).replace(":", "_")


def lists(root: Path, identity: Identity) -> bool:
    """Is ``root`` a store that already lists ``identity``?"""
    try:
        _top, repos = read_store_manifest(root)
    except ManifestError:
        return False
    return identity.key in repos or (identity.local_id or "") in repos


def plan_store_path(
    identity: Identity, top: Path, naming: str, parent: Path
) -> tuple[Path, str | None]:
    """Where ``store init`` creates the store, and what it must report.

    Under ``repo``, a name taken by another store, or by anything else, falls
    back to the URL form (the local ID with no remote) and the second string
    says so, naming both. A store that already lists this repo is refused:
    it wants linking, not creating.
    """
    names = [repo_name(identity, top), url_name(identity)] if naming == "repo" else [url_name(identity)]
    taken: list[Path] = []
    for name in names:
        candidate = parent / name
        if not candidate.exists():
            note = (
                f"{taken[0]} already exists for another repository, so this store "
                f"is named {name} instead (ruling 14)"
                if taken
                else None
            )
            return candidate, note
        if lists(candidate, identity):
            raise ManifestError(
                f"a store for this repository already exists at {candidate}; run "
                f"'invariant store link {candidate}' to use it"
            )
        taken.append(candidate)
    raise ManifestError(
        "no store name is free: " + ", ".join(str(p) for p in taken) + " already "
        "exist for other repositories. Pass a path: 'invariant store init <path>'."
    )


# -- writes ---------------------------------------------------------------------


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def ensure_local_id(top: Path) -> Identity:
    """The repo's identity, writing ``invariant.id`` first when it has none.

    Written even when a remote exists (D4), so a remote added or renamed
    later is still recognised.
    """
    identity = repo_identity(top)
    if identity is None or identity.local_id is None:
        write_local_id(top, new_local_id(Path(top).name))
        identity = repo_identity(top)
    if identity is None:  # pragma: no cover - a write git accepted and did not keep
        raise StateError(f"invariant.id written at {top} does not read back")
    return identity


def _user_raw(env: Mapping[str, str] | None) -> dict[str, Any]:
    load_user_config(env)  # refuses a malformed file before it is rewritten
    path = user_config_path(env)
    if not path.is_file():
        return {"version": 1}
    return dict(yaml.safe_load(path.read_text(encoding="utf-8")) or {"version": 1})


def _write_user(raw: Mapping[str, Any], env: Mapping[str, str] | None) -> None:
    _write_atomic(user_config_path(env), yaml.safe_dump(dict(raw), sort_keys=False))
    load_user_config(env)


@dataclass(frozen=True)
class Linked:
    identity: Identity
    store: Path
    key: str
    added: bool


def link_repo(top: Path, store: Path, env: Mapping[str, str] | None = None) -> Linked:
    """Link the repo at ``top`` to the store at ``store`` from the user level.

    Writes ``invariant.id`` if missing and the user level's ``repos`` entry.
    Refused, writing nothing to the user level,
    when the store does not list the repo or the repo is linked elsewhere.
    """
    root = Path(store).expanduser().resolve()
    if not (root / STORE_MANIFEST).is_file():
        raise ManifestError(f"{root} has no {STORE_MANIFEST}, so it is no store")
    identity = ensure_local_id(top)
    link = StoreLink(root, root.name, identity, identity.key, "user")
    store_levels(link)
    user = load_user_config(env)
    current = user.repos.get(identity.key)
    if current is not None:
        linked = Path(current["store"]).expanduser()
        linked = (linked if linked.is_absolute() else user.path.parent / linked).resolve()
        if linked != root:
            raise ManifestError(
                f"{identity.key} is already linked to {linked} in "
                f"{display_path(user.path)}; edit that entry to move it"
            )
    raw = _user_raw(env)
    repos = dict(raw.get("repos") or {})
    repos[identity.key] = {"store": display_path(root)}
    raw["repos"] = repos
    _write_user(raw, env)
    return Linked(identity=identity, store=root, key=identity.key, added=current is None)


def unlink_repo(
    keys: Sequence[str], store: Path, env: Mapping[str, str] | None = None
) -> list[str]:
    """Remove the user level's link of each of ``keys`` to ``store``: ``store
    link``'s inverse (ADR-020 D3). Returns the keys removed.

    Only an entry naming that store is removed, so a key linked elsewhere
    keeps its link, and every other key of the user config is kept. A
    ``repos`` left empty is dropped. Nothing to remove writes nothing.
    """
    root = Path(store).expanduser().resolve()
    user = load_user_config(env)
    removed: list[str] = []
    for key in dict.fromkeys(k for k in keys if k):
        entry = user.repos.get(key)
        if entry is None:
            continue
        path = Path(entry["store"]).expanduser()
        if (path if path.is_absolute() else user.path.parent / path).resolve() == root:
            removed.append(key)
    if not removed:
        return []
    raw = _user_raw(env)
    repos = {k: v for k, v in dict(raw.get("repos") or {}).items() if k not in removed}
    if repos:
        raw["repos"] = repos
    else:
        raw.pop("repos", None)
    _write_user(raw, env)
    return removed


def update_link(top: Path, env: Mapping[str, str] | None = None) -> Linked:
    """Re-key a link made by local ID onto the repo's origin (D4).

    The store must already list the origin: moving the key is the operator's
    explicit act, and the store's ``store.repos`` is reviewed in the store.
    """
    identity = repo_identity(top)
    user = load_user_config(env)
    if (
        identity is None
        or identity.origin is None
        or identity.origin in user.repos
        or not identity.local_id
        or identity.local_id not in user.repos
    ):
        raise ManifestError(
            "nothing to update: the link is already keyed on this repository's "
            "origin, or it has no origin, or it was never linked by its local ID"
        )
    entry = user.repos[identity.local_id]
    path = Path(entry["store"]).expanduser()
    root = (path if path.is_absolute() else user.path.parent / path).resolve()
    store_levels(StoreLink(root, root.name, identity, identity.origin, "user"))
    raw = _user_raw(env)
    repos = dict(raw.get("repos") or {})
    repos[identity.origin] = repos.pop(identity.local_id)
    raw["repos"] = repos
    _write_user(raw, env)
    return Linked(identity=identity, store=root, key=identity.origin, added=False)


def register_repos(
    keys: Sequence[str],
    store: Path,
    env: Mapping[str, str] | None = None,
    *,
    dry_run: bool = False,
) -> list[str]:
    """Link every identity in ``keys`` to ``store`` from the user level.

    ``store clone``'s registration (D7): the repos the store serves. All or
    nothing: an identity already linked to another store refuses the whole
    write, naming it, before anything is written. Returns the keys added; one
    already linked to this store is left as it is. ``dry_run`` checks and
    writes nothing.
    """
    root = Path(store).expanduser().resolve()
    user = load_user_config(env)
    added: list[str] = []
    for key in keys:
        current = user.repos.get(key)
        if current is None:
            added.append(key)
            continue
        linked = Path(current["store"]).expanduser()
        linked = (linked if linked.is_absolute() else user.path.parent / linked).resolve()
        if linked != root:
            raise ManifestError(
                f"{key} is already linked to {linked} in {display_path(user.path)}; "
                f"edit that entry to move it"
            )
    if added and not dry_run:
        raw = _user_raw(env)
        repos = dict(raw.get("repos") or {})
        for key in added:
            repos[key] = {"store": display_path(root)}
        raw["repos"] = repos
        _write_user(raw, env)
    return added


@dataclass(frozen=True)
class Created:
    store: Path
    note: str | None
    linked: Linked


def init_store(
    top: Path, path: Path | None = None, env: Mapping[str, str] | None = None
) -> Created:
    """Create a store for the repo at ``top`` and link it.

    The store is a new git repository holding ``invariant.yaml``, which names
    the project and lists the repo under ``store.repos``. It is left
    uncommitted, for the operator to review and commit in the store. The repo
    itself gains no tracked file.
    """
    identity = ensure_local_id(top)
    user = load_user_config(env)
    note = None
    if path is None:
        target, note = plan_store_path(
            identity, top, user.store_naming, invariant_home(env) / STORES_DIR
        )
    else:
        target = Path(path).expanduser().resolve()
        if target.exists() and any(target.iterdir()):
            if lists(target, identity):
                raise ManifestError(
                    f"a store for this repository already exists at {target}; run "
                    f"'invariant store link {target}' to use it"
                )
            raise ManifestError(f"{target} already exists and is not empty")
    target.mkdir(parents=True, exist_ok=True)
    made, said = git.init_repository(target)
    if not made:
        raise StateError(f"could not create a git repository at {target}: {said}")
    body = {
        "version": 1,
        "project": {"name": repo_name(identity, top)},
        "store": {"repos": {identity.key: {}}},
    }
    (target / STORE_MANIFEST).write_text(yaml.safe_dump(body, sort_keys=False), encoding="utf-8")
    return Created(store=target, note=note, linked=link_repo(top, target, env))


@dataclass(frozen=True)
class HomeStore:
    """The store a store-home ``init`` creates or links (ADR-020 D1), planned
    before anything is written, so a dry run can name it and a refusal
    comes before the first write."""

    #: Where the store is, or will be.
    root: Path
    #: The repository's identity. With no origin and no ``invariant.id`` yet,
    #: a provisional local ID: the real run writes its own (D4).
    identity: Identity
    #: ``True`` when ``root`` already holds a store listing this repository,
    #: which is linked rather than created.
    link: bool
    #: Why the default name was not taken, when it was not (ruling 14).
    note: str | None = None

    @property
    def key(self) -> str:
        return self.identity.key

    def describe(self) -> str:
        """The action line: the store created and linked, or linked."""
        if self.link:
            return f"link the store {self.root} as {self.key}"
        return f"create the store {self.root} and link it as {self.key}"


def plan_home_store(
    top: Path, path: Path | str | None = None, env: Mapping[str, str] | None = None
) -> HomeStore:
    """The store ``init`` makes the project's home (ADR-020 D1), writing
    nothing.

    ``path`` given: a store there that lists this repository is linked, an
    absent or empty directory gets a new one, and a store that does not list
    it or any other non-empty directory is refused, as ``store link`` and
    ``store init`` refuse them. No ``path``: the default parent, named by the
    user level's ``store_naming`` (ruling 14), where a name already holding a
    store that lists this repository is linked, a free one is created, and a
    name taken by anything else falls back to the URL form, as ``store init``
    does.
    """
    identity = repo_identity(top)
    if identity is None:
        local = new_local_id(Path(top).name)
        identity = Identity(key=local, origin=None, local_id=local)
    if path is not None:
        target = Path(path).expanduser().resolve()
        if (target / STORE_MANIFEST).is_file():
            store_levels(StoreLink(target, target.name, identity, identity.key, "user"))
            return HomeStore(root=target, identity=identity, link=True)
        if target.exists() and (not target.is_dir() or any(target.iterdir())):
            raise ManifestError(f"{target} already exists and is not empty, and holds no store")
        return HomeStore(root=target, identity=identity, link=False)
    user = load_user_config(env)
    parent = invariant_home(env) / STORES_DIR
    naming = user.store_naming
    names = [repo_name(identity, top), url_name(identity)] if naming == "repo" else [url_name(identity)]
    taken: list[Path] = []
    for name in names:
        candidate = parent / name
        if lists(candidate, identity):
            return HomeStore(root=candidate.resolve(), identity=identity, link=True)
        if not candidate.exists():
            note = (
                f"{taken[0]} already exists for another repository, so this store "
                f"is named {name} instead (ruling 14)"
                if taken
                else None
            )
            return HomeStore(root=candidate, identity=identity, link=False, note=note)
        taken.append(candidate)
    raise ManifestError(
        "no store name is free: " + ", ".join(str(p) for p in taken) + " already "
        "exist for other repositories. Name one: 'invariant init --store <path>'."
    )


def _merged(base: Mapping[str, Any], extra: Mapping[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, Mapping) and isinstance(out.get(key), Mapping):
            out[key] = _merged(out[key], value)
        else:
            out[key] = value
    return out


@dataclass(frozen=True)
class StoreWrite:
    """What :func:`write_store_settings` did with the store's file."""

    path: Path
    #: False when the file holds a comment and nothing was written.
    written: bool
    #: The YAML to merge in by hand when nothing was written, else ``None``.
    by_hand: str | None = None
    #: Why nothing was written; empty when it was.
    reason: str = ""


#: The comment `init` writes at the end of the manifest. A file whose only
#: comment lines are exactly these is treated as holding none: it is rewritten
#: merged and the comment is put back at its end (ADR-017 ruling 9).
INIT_COMMENT = (
    "# Everything else has a default. 'invariant config show --provenance'\n"
    "# prints the resolved configuration and where each value came from.\n"
)


def without(mapping: Mapping[str, Any], dotted: str) -> dict[str, Any]:
    """A copy of ``mapping`` without the key ``dotted``, and without any
    parent the removal leaves empty (ADR-017 ruling 12)."""
    head, _, rest = dotted.partition(".")
    out = dict(mapping)
    if head not in out:
        return out
    if not rest:
        del out[head]
        return out
    child = out[head]
    if not isinstance(child, Mapping):
        return out
    pruned = without(child, rest)
    if pruned:
        out[head] = pruned
    else:
        del out[head]
    return out


def _removed(mapping: Mapping[str, Any], keys: Sequence[str]) -> dict[str, Any]:
    out = dict(mapping)
    for key in keys:
        out = without(out, key)
    return out


#: A YAML comment: a ``#`` opening a line, or after whitespace. A ``#`` inside
#: a quoted value can read as one too, which errs towards not writing.
_COMMENT = re.compile(r"(?:^|\s)#")


def _comment_lines(path: Path) -> list[str]:
    return [
        line
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if _COMMENT.search(line)
    ]


def holds_comments(path: Path) -> bool:
    """Does the YAML file at ``path`` carry a comment a rewrite would drop?"""
    return bool(_comment_lines(path))


def holds_only_init_comment(path: Path) -> bool:
    """Are the file's only comment lines exactly `init`'s (ruling 9)?"""
    return _comment_lines(path) == INIT_COMMENT.splitlines()


def by_hand_block(
    key: str, top: Mapping[str, Any] | None, repo: Mapping[str, Any] | None
) -> str:
    """The settings to merge into a store's file by hand: ``top`` at its own
    level, ``repo`` under ``store.repos.<key>``, as one YAML document."""
    body: dict[str, Any] = dict(top or {})
    body["store"] = {"repos": {key: dict(repo or {})}}
    return yaml.safe_dump(body, sort_keys=False)


def write_store_settings(
    root: Path,
    key: str,
    *,
    top: Mapping[str, Any] | None = None,
    repo: Mapping[str, Any] | None = None,
    remove_repo: Sequence[str] = (),
    remove_top: Sequence[str] = (),
) -> StoreWrite:
    """Merge settings into the store at ``root`` (D3, 5b): ``top`` into the
    store's own level, ``repo`` into its ``store.repos.<key>`` block, and
    ``remove_repo`` and ``remove_top``, dotted keys, taken out of that block
    and of the store's own level (ADR-017 ruling 12).

    The settings `init` chose for one repository go in that repository's
    block, so a store serving several is not changed for the others
    (ADR-016 D4). Refused, writing nothing, when the store does not list
    ``key``. The file is rewritten whole, which would drop its comments, so a
    file holding any comment is never written: the result carries the block
    to add by hand, and why. A rewritten file is left uncommitted, for the
    operator to review in the store.
    """
    path = Path(root) / STORE_MANIFEST
    _top, repos = read_store_manifest(root)
    if key not in repos:
        raise ManifestError(
            f"the store {root} does not list {key} under store.repos, so nothing "
            f"is written for it"
        )
    if holds_comments(path):
        return StoreWrite(
            path=path,
            written=False,
            by_hand=by_hand_block(key, top, repo),
            reason=(
                f"{path} holds comments, and rewriting it would drop them, so "
                f"nothing was written to it"
                + _removal_note(
                    [*remove_top, *(f"store.repos.{key}.{k}" for k in remove_repo)]
                )
            ),
        )
    raw = _read_yaml(path, "the store config") or {}
    body = _removed(_merged(raw, top or {}), [k for k in remove_top if k != "store"])
    block = dict(body.get("store") or {})
    listed = dict(block.get("repos") or {})
    listed[key] = _removed(_merged(repos[key], repo or {}), remove_repo)
    block["repos"] = listed
    body["store"] = block
    _write_atomic(path, yaml.safe_dump(dict(body), sort_keys=False))
    return StoreWrite(path=path, written=True)


def _reads_as(text: str, expected: Mapping[str, Any]) -> bool:
    try:
        return yaml.safe_load(text) == expected
    except yaml.YAMLError:
        return False


def _removal_note(keys: Sequence[str], prefix: str = "") -> str:
    if not keys:
        return ""
    return "; remove " + ", ".join(f"{prefix}{key}" for key in keys) + " by hand as well"


def write_repo_settings(
    path: Path, settings: Mapping[str, Any], remove: Sequence[str] = ()
) -> StoreWrite:
    """Merge ``settings`` into a repository's own manifest at ``path`` (D3,
    5c), and take the dotted keys ``remove`` out of it (ADR-017 ruling 12).

    The same rule as :func:`write_store_settings`: a file holding no comment
    is rewritten whole, merged. A file whose only comment is the one `init`
    writes counts as holding none: it is rewritten merged and that comment is
    put back at its end (ADR-017 ruling 9). One holding any other comment is
    never rewritten, since that would drop it; instead, when nothing is to be
    removed and none of the top-level keys ``settings`` sets is in the file,
    the settings are appended as a block of their own, which leaves every
    byte already there as it was. The appended text is parsed back first and
    written only when it reads as exactly the merged settings. Otherwise
    nothing is written, and the result carries the block to add by hand and
    why (ADR-016 D7, `docs adopt`).
    """
    path = Path(path)
    raw = _read_yaml(path, "the manifest") or {}
    if not isinstance(raw, Mapping):
        raise ManifestError(f"{path} must contain a mapping")
    merged = _removed(_merged(raw, settings), remove)
    if not holds_comments(path) or holds_only_init_comment(path):
        body = yaml.safe_dump(merged, sort_keys=False)
        if holds_comments(path):
            body += "\n" + INIT_COMMENT
        _write_atomic(path, body)
        return StoreWrite(path=path, written=True)
    block = yaml.safe_dump(dict(settings), sort_keys=False)
    text = path.read_text(encoding="utf-8")
    appended = text + ("" if not text or text.endswith("\n") else "\n") + "\n" + block
    shared = sorted(set(settings) & set(raw))
    if not shared and not remove and _reads_as(appended, merged):
        _write_atomic(path, appended)
        return StoreWrite(path=path, written=True)
    if remove:
        why = "a key is to be removed: " + ", ".join(remove)
    elif shared:
        why = f"already sets {', '.join(shared)}"
    else:
        why = "would not read back as the merged settings with a block appended"
    return StoreWrite(
        path=path,
        written=False,
        by_hand=block,
        reason=(
            f"{path} holds comments, which a rewrite would drop, and {why}, so "
            f"nothing was written to it" + _removal_note(remove)
        ),
    )


def commit_paths(root: Path, paths: Sequence[Path | str], message: str) -> str | None:
    """Commit exactly ``paths`` in the store's main checkout at ``root``. A WRITE.

    ADR-035 D6 (increment 2): a data record written into a store is committed
    where it is written. Each path, absolute or relative to ``root``, must lie
    in the store; only those that ``git status`` reports changed are staged,
    by pathspec, and committed through ``core/git.commit_changed`` with the
    store's hooks run (never ``--no-verify``), so the store's privacy screen
    sees each commit. Nothing changed is no commit. Returns ``None`` when it
    committed or had nothing to commit, else why it did not, as a value: the
    caller has already written the record and never fails because of this.
    """
    base = Path(root).resolve()
    relative: list[str] = []
    for path in paths:
        given = Path(path)
        absolute = given if given.is_absolute() else base / given
        try:
            relative.append(absolute.resolve().relative_to(base).as_posix())
        except ValueError:
            return f"{given} is outside the store {base}; nothing was committed"
    return git.commit_changed(base, relative, message)
