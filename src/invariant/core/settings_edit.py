"""What an edit of a settings file by hand would loosen (ADR-045 D7, I17),
which ``config.rulings_by_user`` asks before an agent's edit is made.

A file holds one level of the configuration or several: a repository's its
own, the user's file the Mac's keys and the defaults for every project, a
store's its own and one for each repository. Each is walked
(``core/settings_walk``) from the text before to the text after, with every
level around it as it is. What gets looser and is locked is refused, with the
line that asks the user for it, in the words of ``core/settings_lines``. No
word is looked for: an agent's edit cannot hold one.

It fails closed: a change that cannot be compared is refused.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any

import yaml

from . import git, rulings, settings_walk
from .errors import InvariantError, ManifestError
from .home import UserConfig, parse_user_config
from .manifest import MANIFEST_RELPATH, Manifest
from .settings import NO_FACTS, Facts
from .settings_lines import LOCKED, Answer, in_words, lines_for
from .settings_walk import Change, Resolved

#: What two values are compared by, ``None`` where nobody handed it in.
FactsOf = Callable[[Manifest | None], Facts] | None


@dataclass(frozen=True)
class _Level:
    """One level an edited file holds: how a text of it resolves, and where
    ``config set`` writes it (Value Object, ``patterns.rst#domain.value-object``)."""

    #: The level as the text of its file has it.
    raw: Callable[[str], Mapping[str, Any]]
    resolve: Callable[[Mapping[str, Any]], Resolved]
    more: str = ""
    #: Whose facts a comparison needs: the configuration's own, or none's.
    whose: Callable[[Any], Manifest | None] = lambda resolved: resolved


def refused(target: Path, before: str, after: str, *, manifest: Manifest,
            facts_of: FactsOf) -> Answer | None:
    """The refusal of an edit of ``target`` that loosens a locked setting,
    ``None`` for any other. An edit whose result does not load changes nothing
    that holds; the next one is then compared with what did load last."""
    try:
        if yaml.safe_load(before) == yaml.safe_load(after):
            return None
    except yaml.YAMLError:
        pass
    changes: dict[str, str] = {}
    lines: list[str] = []
    for level in _levels(manifest, target):
        try:
            own = level.raw(after)
            now = level.resolve(own)
        except ManifestError:
            continue
        was = _stood(level, target, before)
        if was is None:
            continue
        try:
            found, facts = _locked(level, was, now, facts_of)
        except InvariantError as exc:
            return _refusal(target, [f"what it changes cannot be compared: {exc}"], [])
        changes.update({change.key: in_words(change, facts) for change in found})
        lines += lines_for(found, own, level.more)
    if not changes:
        return None
    return _refusal(target, list(changes.values()), list(dict.fromkeys(lines)))


def _refusal(target: Path, says: list[str], lines: list[str]) -> Answer:
    return Answer(
        False,
        f"this edit changes {len(says)} locked setting(s) in {target.name}, and only the user "
        f"allows that: " + "; ".join(says),
        detail=LOCKED,
        fixes=tuple(lines) or ("leave the setting as it is",),
    )


def _locked(level: _Level, was: Resolved, now: Resolved, facts_of: FactsOf
            ) -> tuple[list[Change], Facts]:
    """The locked changes of an edit, and the facts they were compared with.
    Those are gathered only where something with a lock changed at all."""
    touched = settings_walk.changed(was, now, NO_FACTS)
    if all(change.found.entry.lock in ("free", "none") for change in touched):
        return [], NO_FACTS
    facts = NO_FACTS if facts_of is None else facts_of(level.whose(now))
    return settings_walk.locked(was, now, facts), facts


def _stood(level: _Level, target: Path, before: str) -> Resolved | None:
    """What held before the edit: the file as it stands, else as it was last
    committed, else nothing set. ``None`` where there was no file at all, since
    a first configuration has no value before it."""
    if target.exists():
        try:
            return level.resolve(level.raw(before))
        except ManifestError:
            kept = _last_committed(target) or ""
    else:
        kept = _last_committed(target)
        if kept is None:
            return None
    for text in (kept, ""):
        try:
            return level.resolve(level.raw(text))
        except ManifestError:
            continue
    return None


def _last_committed(target: Path) -> str | None:
    folder = next(parent for parent in target.resolve().parents if parent.is_dir())
    top = git.toplevel(folder)
    if top is None:
        return None
    return git.file_at(top, "HEAD", target.resolve().relative_to(top.resolve()).as_posix())


# -- the levels a file holds ------------------------------------------------------------


def _levels(manifest: Manifest, target: Path) -> Iterable[_Level]:
    """Every level read from ``target``: the user's file holds two, a store's
    its own and one for each repository."""
    if rulings.is_user_config(target):
        yield from _user_levels(target)
        return
    store = getattr(manifest, "store", None)
    if store is not None and target.resolve().parent == Path(store.root).resolve():
        yield from _store_levels(manifest, target)
        return
    root = target.resolve().parent.parent
    users = [(name, held) for name, held in manifest.levels if name.startswith("user:")]
    yield _Level(
        raw=partial(rulings.own_raw, prefix=()),
        # Whatever project it is, its records are placed under one root: only
        # what differs between two texts is asked.
        resolve=lambda raw: _collected(raw, root=root, path=target, below=users, store_root=root))


def _collected(raw: Mapping[str, Any], **more: Any) -> Manifest:
    with rulings.collecting():
        return Manifest.from_raw(raw, env={}, **more)


def _store_levels(manifest: Manifest, target: Path) -> Iterable[_Level]:
    """A store's own level, as a repository with nothing of its own has it, and
    each repository's block over it."""
    store = manifest.store
    users = [(name, held) for name, held in manifest.levels if name.startswith("user:")]
    last = manifest.levels[-1]

    def top_of(text: str) -> dict[str, Any]:
        return {name: held for name, held in rulings.own_raw(text, ()).items() if name != "store"}

    def resolve(top: Mapping[str, Any], block: Mapping[str, Any]) -> Manifest:
        with rulings.collecting():
            return manifest.over(
                [*users, (store.label, top), (store.repo_label, block), last], {})

    yield _Level(raw=top_of, resolve=lambda top: resolve(top, {}), more=" --level store")
    try:
        text = target.read_text(encoding="utf-8")
        top, repos = top_of(text), rulings.own_raw(text, ("store", "repos"))
    except (InvariantError, OSError, UnicodeDecodeError):
        top, repos = {}, {}
    for key in dict.fromkeys([str(store.key), *map(str, repos)]):
        yield _Level(
            raw=partial(rulings.own_raw, prefix=("store", "repos", key)),
            resolve=partial(resolve, top),
            more="" if key == str(store.key) else " --project <name>")


@dataclass(frozen=True)
class _MacsOwn:
    """The user's own keys as the walk reads a configuration: all of them set."""

    data: dict[str, Any]
    provenance: dict[str, str]

    def set_by_configuration(self, dotted: str) -> bool:
        return True


def _user_levels(target: Path) -> Iterable[_Level]:
    """The Mac's own keys, and the defaults the file gives every project, which
    are compared as what a project that sets nothing resolves to."""
    root = target.resolve().parent

    def config(text: str) -> UserConfig:
        return parse_user_config(text, target)

    def macs(raw: Mapping[str, Any]) -> _MacsOwn:
        named = [f"chain.{key}" for key in raw["chain"]]
        return _MacsOwn(dict(raw), dict.fromkeys([*named, "repos", "store_naming"], "user:"))

    def keys(text: str) -> dict[str, Any]:
        # `signing` is guarded whole (``core/rules``): asked once.
        held = config(text)
        return {name: getattr(held, name) for name in ("chain", "repos", "store_naming")}

    yield _Level(raw=keys, resolve=macs, whose=lambda _resolved: None)
    yield _Level(
        raw=lambda text: config(text).defaults,
        resolve=lambda raw: _collected(
            {}, root=root, path=root / MANIFEST_RELPATH, below=[("user:defaults", raw)],
            located=False),
        more=" --level user")
