"""The proof that no locked setting got looser without the user's word
(ADR-045 D7, I17), which ``config.changes_signed`` asks at a landing.

The project's own level at the merge base and as the change leaves it are both
resolved over the same lower levels, without the environment's escapes, and
walked by ``core/settings_walk``. Each locked change needs a word the base does
not have: a signed record that verifies, names the key and the value and is
this project's, or a typed yes to that value. A lowered check, a freer profile
and a shadowed route have theirs where the load asks for it. What is committed
is judged besides the file as it lies there, since that is what a merge takes.

The user's own file passes no landing: what is looser there than they accepted
fails this too.

It fails closed: a base, a configuration, a log or a fact that cannot be read
is no yes. What the rule registry knows of a landing, which commits it is
compared with and how one is read, is handed in as a :class:`Landing`, so this
module does not import the registry.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Any

from . import git, rulings, settings, settings_walk
from .accepted import Unaccepted
from .errors import InvariantError, ManifestError, StateError
from .home import HOME_ENV, load_user_config, signers_of
from .identity import repo_identity
from .manifest import Manifest, ManifestLocation
from .settings import NO_FACTS, Facts, canonical
from .settings_lines import LOCKED, Answer, in_words, line_for, lines_for
from .settings_signed import confirmed_for, signed_for
from .settings_walk import Change
from .signing import Signer

#: What cannot be read, which here is never a yes.
_UNREAD = (InvariantError, OSError, UnicodeDecodeError)
_STANDS_ALREADY = (
    " Where the file says so already, take it out of there first: the command writes the value "
    "and the word together."
)

#: A file's bytes at a commit, ``None`` where it was none there. Raises
#: :class:`StateError` where git cannot say.
ReadAt = Callable[[git.Commit, str], bytes | None]


@dataclass(frozen=True)
class Landing:
    """What is about to land, as the registry knows it (Value Object,
    ``patterns.rst#domain.value-object``)."""

    manifest: Manifest
    #: The tree the change lies in.
    tree: Path
    #: Where the project's own level, and its records, were read before it.
    own: git.Commit
    policy: git.Commit
    location: ManifestLocation
    read: ReadAt
    #: What two values are compared by, ``None`` where nobody handed it in.
    facts_of: Callable[[Manifest | None], Facts] | None = None
    #: The session's own record of a move of the project's files, or ``None``.
    move: Any = None


def judged(landing: Callable[[], Landing | None],
           mac: Callable[[], Sequence[Unaccepted]] | None) -> Answer:
    """May it land? ``landing`` gives what lands, ``None`` with no session, and
    raises where there is nothing to compare with; ``mac`` gives what is looser
    in the user's own file than they accepted."""
    try:
        lands = landing()
        own = _Own("no session, so nothing lands") if lands is None else _own_level(lands)
        unasked = tuple(mac()) if mac is not None else ()
    except _UNREAD as exc:
        return _uncompared(str(exc))
    if not own.says and not unasked:
        watched = "" if mac is not None else (
            "The Mac's own settings were not looked at: nobody handed them in.")
        return Answer(True, own.otherwise, watched, applies=lands is not None)
    return Answer(
        False,
        f"{len(own.says) + len(unasked)} locked setting(s) changed and nobody allowed it: "
        + "; ".join([*own.says, *(one.says for one in unasked)]),
        detail=LOCKED + (_STANDS_ALREADY if own.says else ""),
        fixes=(*own.lines, *(line for one in unasked for line in _mac_lines(one))),
    )


def _uncompared(why: str) -> Answer:
    return Answer(
        False,
        f"the change's settings cannot be compared with those before it: they cannot be read: "
        f"{why}",
        detail="A locked setting that got looser would pass unseen, so this does not pass "
        "(ADR-045 D7).",
        fixes=("mend what cannot be read, then: invariant check config.changes_signed",),
    )


def _mac_lines(one: Unaccepted) -> tuple[str, ...]:
    """How to put a value of the user's own file back, and how to keep it."""
    found = settings.find(one.key)
    more = "" if found.entry.on == "mac" else " --level user"
    if found.entry.changed_by is not None:
        return (f"{found.entry.changed_by}  # the user's to run; or put it back by hand",)
    return (
        f"{line_for(found, one.was, more, to='')}  # puts it back",
        f"{line_for(found, one.now, more)}  # or keeps it, with your word",
    )


# -- the project's own level, before and after ------------------------------------------


@dataclass(frozen=True)
class _SettingsAt:
    """A project's settings at one point of its history, with what was kept
    beside them (Value Object)."""

    manifest: Manifest
    #: What its own level sets, as written.
    own: Mapping[str, Any]
    #: The signed records of its log, by their id.
    records: Mapping[str, tuple[Mapping[str, Any], ...]]
    #: Why that log cannot be read, or ``None``.
    fault: str | None = None

    @property
    def ruled(self) -> Mapping[str, Any]:
        return rulings.recorded(self.manifest)


@dataclass(frozen=True)
class _Own:
    """What the change loosens in the project's own level with nobody's word
    (Value Object)."""

    #: What holds where there is none.
    otherwise: str
    #: Each in one sentence, and the lines that settle them.
    says: tuple[str, ...] = ()
    lines: tuple[str, ...] = ()


def _own_level(landing: Landing) -> _Own:
    try:
        target = rulings.own_level(landing.manifest)
    except ManifestError:
        return _Own("the project has no settings of its own that a change could loosen")
    text = _text_at(landing, (landing.own,), landing.own.tree / landing.location.relpath)
    if text is None and landing.location.kind == "repo":
        return _Own("these are the first settings the project has")
    before = _settings_at(
        replace(landing.manifest, root=landing.tree), target.label,
        rulings.own_raw(text or "", target.prefix),
        partial(_text_at, landing, (landing.policy, landing.own)))
    says: dict[str, str] = {}
    lines: list[str] = []
    for after in _settings_left(landing):
        unallowed = [(change, why, facts) for change, why, facts in _unallowed(
            landing, before, after) if change.key not in says]
        says.update({change.key: in_words(change, facts) + (f" ({why})" if why else "")
                     for change, why, facts in unallowed})
        lines += lines_for([change for change, _why, _facts in unallowed], after.own)
    return _Own(f"every locked setting that got looser has the user's word, compared with "
                f"{landing.own.named}", tuple(says.values()), tuple(lines))


def _text_at(landing: Landing, commits: Sequence[git.Commit], path: Path) -> str | None:
    """The text of ``path`` at the first of ``commits`` whose tree it lies in,
    ``None`` where it was no file there."""
    for at in commits:
        try:
            rel = Path(path).resolve().relative_to(Path(at.tree).resolve()).as_posix()
        except ValueError:
            continue
        data = landing.read(at, rel)
        return None if data is None else data.decode("utf-8")
    raise StateError(f"{Path(path).name} lies outside the project, so its history is not known")


def _text_now(path: Path) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return None


def _resolved(manifest: Manifest, label: str, raw: Mapping[str, Any]) -> Manifest:
    """``manifest`` with ``raw`` as its own level. A loosening with no ruling is
    let through, since naming it is what is asked here; so is a level a store
    project has nothing of yet."""
    levels = [(name, raw if name == label else held) for name, held in manifest.levels]
    if label not in dict(levels):
        levels.insert(max(len(levels) - 1, 0), (label, raw))
    with rulings.collecting():
        return manifest.over(levels, {})


def _settings_at(manifest: Manifest, label: str, raw: Mapping[str, Any],
                 read: Callable[[Path], str | None]) -> _SettingsAt:
    """The settings ``raw`` makes, and the log beside them, read by ``read``."""
    resolved = _resolved(manifest, label, raw)
    try:
        text = read(rulings.setting_log(resolved))
    except _UNREAD as exc:
        return _SettingsAt(resolved, raw, {}, f"the log of signed changes cannot be read: {exc}")
    return _SettingsAt(resolved, raw, _records_of(text or ""))


def _records_of(text: str) -> dict[str, tuple[Mapping[str, Any], ...]]:
    """The records in a log's text by their id. A line that is none is passed
    over: what it may have allowed is then not allowed."""
    found: dict[str, tuple[Mapping[str, Any], ...]] = {}
    for line in text.splitlines():
        try:
            raw = json.loads(line)
        except ValueError:
            continue
        if isinstance(raw, dict) and isinstance(raw.get("id"), str):
            found[raw["id"]] = (*found.get(raw["id"], ()), raw)
    return found


def _settings_left(landing: Landing) -> Iterable[_SettingsAt]:
    """The settings as the change leaves them: as they lie in its tree and,
    where that is something else, as they are committed there."""
    env = {HOME_ENV: os.environ[HOME_ENV]} if os.environ.get(HOME_ENV) else {}
    with rulings.collecting():
        manifest = Manifest.locate(landing.tree, required=False, env=env)
    if not manifest.located or Path(manifest.root).resolve() != Path(landing.tree).resolve():
        # Nothing there says how the project is: its settings file was taken
        # away, and what the levels below it say is what holds.
        manifest = replace(landing.manifest, root=landing.tree)
    target = rulings.own_level(manifest)
    now = _text_now(target.path)
    yield _settings_at(
        manifest, target.label, rulings.own_raw(now or "", target.prefix), _text_now)
    place = Path(manifest.location.tree)
    tip = git.Commit(place, "HEAD", "what is committed")
    kept = _text_at(landing, (tip,), target.path)
    if kept is not None and (kept != now or not _is_kept(landing, manifest, tip)):
        yield _settings_at(
            manifest, target.label, rulings.own_raw(kept, target.prefix),
            lambda path: _text_at(landing, (tip,), path) if path.is_relative_to(place)
            else _text_now(path))


def _is_kept(landing: Landing, manifest: Manifest, tip: git.Commit) -> bool:
    """Is the log of signed changes committed as it lies there? One that lies
    elsewhere, or that nobody can read, is judged as it is."""
    log = rulings.setting_log(manifest)
    if not log.is_relative_to(tip.tree):
        return True
    try:
        return _text_now(log) == _text_at(landing, (tip,), log)
    except _UNREAD:
        return True


# -- the word that allows a change -------------------------------------------------------


@dataclass(frozen=True)
class _Word:
    """What a change adds that can say yes to a setting: its records and its
    rulings, each new since the base (Value Object)."""

    records: tuple[Mapping[str, Any], ...]
    ruled: Mapping[str, Any]
    #: What is loosened now, by the keys rulings have, and what of it was not
    #: before.
    loosened: frozenset[str]
    fresh: frozenset[str]
    signers: Sequence[Signer]
    #: What the project may be called in a record.
    projects: tuple[str, ...]
    #: Why no record can be told to hold, or ``None``.
    fault: str | None

    def why_not(self, change: Change) -> str | None:
        """Why nobody allowed ``change``, a reason or an empty text; ``None``
        where somebody did. One word is enough, whichever it is."""
        named = list(self._named(change))
        if any(confirmed_for(self.ruled, key, value) for key, value in named):
            return None
        ruled = [self.ruled.get(key) for key in self._own_keys(change)]
        if ruled and all(isinstance(one, Mapping) and rulings.SIGNED not in one
                         for one in ruled):
            return None
        why = self.fault
        for project in self.projects:
            for key, value in named:
                record, fault = signed_for(self.records, self.signers, project, key, value)
                if record is not None and self.fault is None:
                    return None
                why = why or fault
        return why or ""

    def _named(self, change: Change) -> Iterable[tuple[str, Any]]:
        """The key and the value a word may name: the setting's own, or the
        whole block it is a part of, where that holds this value for it."""
        yield change.key, change.becomes
        entry, part = change.found.entry, change.found.part
        if not entry.family or part is None:
            return
        whole = entry.base
        said = [value for raw in self.records for value in _signed_values(raw, whole)]
        typed = rulings.confirmed(self.ruled, whole)
        if typed is not None:
            said.append(typed.get(rulings.VALUE))
        for value in said:
            if isinstance(value, Mapping) and canonical(_part_of(value, part)) == canonical(
                    change.becomes):
                yield whole, value

    def _own_keys(self, change: Change) -> list[str]:
        """The keys the load keeps this loosening's ruling under."""
        base = change.found.entry.base
        if base == "methodology.extra_machines":
            return sorted(k for k in self.fresh if k.startswith(rulings.MACHINE_PREFIX))
        key = {"enforcement.rules": change.found.part,
               "enforcement.profile": rulings.PROFILE_KEY}.get(base)
        return [key] if key in self.loosened else []


def _signed_values(raw: Mapping[str, Any], key: str) -> list[Any]:
    plan = raw.get("plan")
    payload = plan.get("payload") if isinstance(plan, Mapping) else None
    values = payload.get("values") if isinstance(payload, Mapping) else None
    named = isinstance(payload, Mapping) and payload.get("key") == key
    return values if named and isinstance(values, list) else []


def _part_of(whole: Mapping[str, Any], part: str) -> Any:
    """One part of a whole block. A check's own name has a dot in it."""
    if part in whole:
        return whole[part]
    node: Any = whole
    for step in part.split("."):
        node = node.get(step) if isinstance(node, Mapping) else None
    return node


def _unallowed(landing: Landing, before: _SettingsAt, after: _SettingsAt
               ) -> list[tuple[Change, str, Facts]]:
    """The locked changes nobody allowed, each with why its word does not hold,
    where it has one, and the facts it was compared with."""
    facts = NO_FACTS if landing.facts_of is None else landing.facts_of(after.manifest)
    changes = [change for change in settings_walk.locked(before.manifest, after.manifest, facts)
               if not _moved_by_command(landing, change, before, after)]
    if not changes:
        return []
    word = _word(before, after, landing.tree)
    asked = [(change, word.why_not(change)) for change in changes]
    return [(change, why, facts) for change, why in asked if why is not None]


def _word(before: _SettingsAt, after: _SettingsAt, tree: Path) -> _Word:
    """What ``after`` says yes with that ``before`` did not have."""
    fault = before.fault or after.fault
    signers: Sequence[Signer] = ()
    try:
        signers = signers_of(load_user_config())
    except InvariantError as exc:
        fault = fault or str(exc)
    new = {key: lines for key, lines in after.records.items() if key not in before.records}
    twice = [key for key, lines in new.items() if len(lines) > 1]
    if twice:
        fault = fault or f"the log of signed changes holds record {twice[0]} more than once"
    identity = repo_identity(tree)
    main = git.main_checkout(tree)
    loosened, stood = ({(one.key, one.value) for one in rulings.loosenings(at.manifest)}
                       for at in (after, before))
    return _Word(
        records=tuple(lines[0] for lines in new.values()),
        ruled={key: said for key, said in after.ruled.items() if before.ruled.get(key) != said},
        loosened=frozenset(key for key, _value in loosened),
        fresh=frozenset(key for key, _value in loosened - stood),
        signers=signers, fault=fault,
        # Without an identity a record names the folder it was asked in.
        projects=((identity.key,) if identity is not None
                  else tuple(dict.fromkeys(Path(one).name for one in (tree, main) if one))),
    )


def _moved_by_command(landing: Landing, change: Change, before: _SettingsAt,
                      after: _SettingsAt) -> bool:
    """Did the command that moves a project's files change this? Its session
    says so until the move is finished (ADR-014 D12), and the command has rules
    of its own. A path that only reads from another root did not change."""
    move = landing.move
    if not isinstance(move, Mapping) or move.get("finished") is not None:
        return False
    entry = change.found.entry
    if entry.moves or entry.changed_by is not None:
        return True
    return _unrooted(change.was, before.manifest) == _unrooted(change.becomes, after.manifest)


def _unrooted(value: Any, manifest: Manifest) -> Any:
    """``value`` with each path under the project's store as the store has it."""
    if isinstance(value, Mapping):
        return {key: _unrooted(one, manifest) for key, one in value.items()}
    if isinstance(value, list):
        return [_unrooted(one, manifest) for one in value]
    root = manifest.store_root
    if isinstance(value, str) and root is not None and value.startswith(f"{root}/"):
        return value[len(f"{root}/"):]
    return value
