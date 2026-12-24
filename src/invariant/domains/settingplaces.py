"""Where a setting is written: a project's own level, or the user's file on
this Mac (ADR-045 I17).

A :class:`Place` is one file with the way to one level in it. It reads and
writes the text exactly, resolves a text into the configuration it would make,
says why it cannot be written now, and commits what was written. It also says
where it is, and keeps the user's word (:class:`Word`) the way its file needs
it. The use case (``domains/settings``) knows only this and never asks which
kind it holds, so one project, five of them and the Mac's own file are changed
by the same steps.

Two kinds, each an Adapter (``patterns.rst#gof.adapter``) of what it stands
for: :class:`ProjectPlace` over a project's ``Manifest``, :class:`MacPlace`
over the user's file, for its own keys or for the defaults it gives every
project. That file passes no landing, so what the user allowed in it is kept by
a :class:`Watch`, a port ``domains/macsettings`` fills.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import yaml

from ..core import git, rulings
from ..core.accepted import Unaccepted
from ..core.errors import InvariantError, ManifestError
from ..core.home import (
    HOME_ENV,
    UserConfig,
    invariant_home,
    parse_user_config,
    user_config_path,
)
from ..core.identity import repo_identity
from ..core.inplace import Put, edited
from ..core.manifest import MANIFEST_RELPATH, Manifest
from ..core.settings import Facts, Found
from ..core.settings_walk import value_of
from ..core.signingstore import LOG_NAME
from ..core.store import JsonStore
from ..core.textfile import read_exact, write_exact
from .recordcommit import NoCommit, RecordCommitter

ON_THIS_MAC = "On this Mac"
#: The lock a change is written under, in the project's state or the Mac's home.
LOCK = "settings"

UNSAVED = "Its settings file has changes nobody has kept yet."
UNDER_WAY = "Something else is being written there right now."
UNANSWERED = "The project’s history cannot be read right now."


@dataclass(frozen=True)
class Word:
    """The user's yes to one setting's value, as a place keeps it (Value
    Object, ``patterns.rst#domain.value-object``)."""

    key: str
    value: Any
    by: str
    date: str
    reason: str
    #: The id of the signed record, ``None`` for a typed yes.
    record: str | None = None
    #: The keys of the rulings the load asks for with it (``core/rulings``).
    rulings: tuple[str, ...] = ()


class Place(Protocol):
    """One file a setting is written in, and the level of it."""

    key: str
    name: str
    #: The place in a sentence: "in Billing", "on this Mac".
    where: str
    identity: str
    path: Path
    prefix: tuple[str, ...]
    log: Path
    #: The level that was named, ``None`` for the place's own.
    level: str | None
    #: Whether it was named by the folder a command stands in, which may be a
    #: task's own, and not by the project's name.
    here: bool

    def read(self) -> str: ...

    def write(self, text: str) -> None: ...

    def held(self, text: str) -> Held: ...

    def owed(self, key: str) -> Unaccepted | None:
        """What stands here for ``key`` that the user never allowed."""

    def with_word(self, text: str, word: Word) -> str:
        """``text`` with what has to stand beside the value for its word."""

    def keep(self, word: Word) -> None:
        """Keep the word of a value that is written now."""

    def busy(self) -> str | None: ...

    def lock(self) -> AbstractContextManager: ...

    def commit(self, paths: Sequence[Path], message: str) -> str | None: ...


@dataclass(frozen=True)
class Held:
    """What a text makes of the settings: the value of each, what a comparison
    needs, the checks that cannot be lowered and what is loosened."""

    value: Callable[[Found], Any]
    facts: Facts
    floored: Mapping[str, str] = field(default_factory=dict)
    #: The keys of the rulings the configuration needs (``core/rulings``).
    loosened: frozenset[str] = frozenset()
    #: The rulings and confirmations it carries.
    ruled: Mapping[str, Any] = field(default_factory=dict)
    root: Path | None = None


#: The facts of a configuration, ``None`` for the Mac's own (``cli/setting_facts``).
FactsOf = Callable[[Manifest | None], Facts]


def plain_env(env: Mapping[str, str]) -> dict[str, str]:
    """The environment without its ways round the configuration: what is
    compared and written is what is configured."""
    return {HOME_ENV: env[HOME_ENV]} if env.get(HOME_ENV) else {}


def _level(text: str, prefix: Sequence[str]) -> dict[str, Any]:
    try:
        node: Any = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ManifestError(f"the file is not valid YAML: {exc}") from exc
    for step in prefix:
        node = node.get(step) if isinstance(node, Mapping) else None
    return dict(node) if isinstance(node, Mapping) else {}


@dataclass
class ProjectPlace:
    """A project's own level: its repository's file, or its block in its store."""

    manifest: Manifest
    facts_of: FactsOf
    committer: Callable[[Path], RecordCommitter] = lambda root: NoCommit()
    #: Raises where a store's documents are held by somebody else.
    admit: Callable[[list[Path]], None] | None = None
    level: str | None = None
    here: bool = False

    def __post_init__(self) -> None:
        self.target = rulings.own_level(self.manifest)
        store = self.manifest.store
        if self.level == "store" and store is not None:
            self.target = rulings.Target(self.target.path, (), store.label)
        elif self.level not in (None, self._own()):
            raise ManifestError(
                f"this project has no level {self.level!r}; it has "
                f"{', '.join([self._own(), *(['store'] if store is not None else []), 'user'])}")
        self.path, self.prefix = self.target.path, self.target.prefix
        self.key = str(Path(self.manifest.root).resolve())
        self.name = str(self.manifest.get("project.name"))
        self.where = f"in {self.name}"
        identity = repo_identity(Path(self.manifest.root))
        self.identity = identity.key if identity is not None else Path(self.manifest.root).name
        self.log = rulings.setting_log(self.manifest)

    def _own(self) -> str:
        return "repo" if self.manifest.store is None else "store-repo"

    def read(self) -> str:
        return read_exact(self.path) or ""

    def held(self, text: str) -> Held:
        """What the project resolves to with ``text`` in its file. A loosening
        without a ruling is let through: it is written with its ruling."""
        with rulings.collecting():
            resolved = self.manifest.with_level(self.target.label, _level(text, self.prefix))
        return Held(
            value=lambda found: value_of(resolved, found), facts=self.facts_of(resolved),
            floored=resolved.floored(),
            loosened=frozenset(one.key for one in rulings.loosenings(resolved)),
            ruled=rulings.recorded(resolved), root=Path(resolved.root))

    def write(self, text: str) -> None:
        write_exact(self.path, text)

    def owed(self, key: str) -> Unaccepted | None:
        """Nothing: what a project's file says is asked about when it lands."""
        return None

    def with_word(self, text: str, word: Word) -> str:
        """What the load and the landing ask for beside the value: a ruling for
        a lowered check, a typed yes for any other setting. A signed one is in
        the log."""
        ruled = (*self.prefix, "enforcement", "rulings")
        said: dict[str, Any] = {"by": word.by, "date": word.date, "reason": word.reason}
        signed = {rulings.SIGNED: word.record} if word.record is not None else {}
        changes = [Put((*ruled, key), {**said, **signed}) for key in word.rulings]
        if not changes and word.record is None:
            changes = [Put((*ruled, rulings.SETTING_PREFIX + word.key),
                           {**said, rulings.VALUE: word.value})]
        after = edited(text, changes)
        self.held(after)
        return after

    def keep(self, word: Word) -> None:
        """Nothing more: it stands beside the value, or in the log."""

    def busy(self) -> str | None:
        """Why nothing can be written there now, ``None`` where it can.

        Only a checkout that is committed to is held to its history. In a
        session's worktree the change lands with the session.
        """
        if self.admit is not None:
            try:
                self.admit([self.path, self.log])
            except InvariantError as exc:
                return str(exc)
        for top, paths in self._checkouts([self.path, self.log]).items():
            under_way, changed = git.under_way(top), git.changed_under(top, paths)
            if under_way is None or changed is None:
                return UNANSWERED
            if under_way:
                return UNDER_WAY
            if changed:
                return UNSAVED
        return None

    def _checkouts(self, paths: Sequence[Path]) -> dict[Path, list[str]]:
        """The main checkouts ``paths`` lie in, each with its own of them, in
        their order. A path in a worktree, or in no repository, is in none."""
        found: dict[Path, list[str]] = {}
        for path in paths:
            folder = next(p for p in Path(path).resolve().parents if p.is_dir())
            top = git.toplevel(folder)
            if top is None or git.in_linked_worktree(top) is not False:
                continue
            top = top.resolve()
            found.setdefault(top, []).append(Path(path).resolve().relative_to(top).as_posix())
        return found

    def lock(self) -> AbstractContextManager:
        return JsonStore(self.manifest.state_root).lock(LOCK)

    def commit(self, paths: Sequence[Path], message: str) -> str | None:
        """Commit ``paths``, a repository at a time, in their order, so a log
        is kept before the value that rests on it."""
        for top, own in self._checkouts(paths).items():
            said = self.committer(top).commit([top / rel for rel in own], message)
            if said is not None:
                return said
        return None


class Watch(Protocol):
    """What the user allowed in their own file (``domains/macsettings``)."""

    def owed(self, key: str) -> Unaccepted | None: ...

    def keep(self, word: Word) -> None: ...


@dataclass
class MacPlace:
    """The user's file on this Mac: its own keys, or with ``defaults`` what it
    gives every project that sets no value of its own."""

    facts_of: FactsOf
    env: Mapping[str, str]
    watch: Watch
    defaults: bool = False

    def __post_init__(self) -> None:
        self.path = user_config_path(self.env)
        self.prefix = ("defaults",) if self.defaults else ()
        self.key, self.name, self.identity = str(self.path), ON_THIS_MAC, "this Mac"
        self.where = "on this Mac"
        self.level, self.here = ("user" if self.defaults else None), False
        self.log = invariant_home(self.env) / LOG_NAME

    def read(self) -> str:
        return read_exact(self.path) or ""

    def held(self, text: str) -> Held:
        config = parse_user_config(text, self.path)
        if self.defaults:
            empty = empty_project(config, self.env)
            return Held(value=lambda found: value_of(empty, found), facts=self.facts_of(empty),
                        floored=empty.floored(), root=Path(empty.root))
        level = _level(text, ())
        return Held(value=lambda found: _dig(level, found.way), facts=self.facts_of(None))

    def write(self, text: str) -> None:
        """The file is the user's alone."""
        write_exact(self.path, text, private=True)

    def owed(self, key: str) -> Unaccepted | None:
        return self.watch.owed(key)

    def with_word(self, text: str, word: Word) -> str:
        """Nothing: the word is kept beside the file, not in it."""
        return text

    def keep(self, word: Word) -> None:
        self.watch.keep(word)

    def busy(self) -> str | None:
        return None

    def lock(self) -> AbstractContextManager:
        return JsonStore(invariant_home(self.env)).lock(LOCK)

    def commit(self, paths: Sequence[Path], message: str) -> str | None:
        return None


def empty_project(config: UserConfig, env: Mapping[str, str]) -> Manifest:
    """What a project that sets nothing of its own resolves to under ``config``:
    how far the user's defaults reach."""
    root = invariant_home(env)
    below = [(config.label, config.defaults)] if config.defaults else []
    with rulings.collecting():
        return Manifest.from_raw({}, root=root, path=root / MANIFEST_RELPATH, env={},
                                 below=below, located=False)


def _dig(node: Any, way: Sequence[str]) -> Any:
    for step in way:
        node = node.get(step) if isinstance(node, Mapping) else None
    return node
