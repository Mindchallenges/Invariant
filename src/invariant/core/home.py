"""The user's home for invariant, and the user level of the config (ADR-014 D3).

One directory lives outside every project, per user: ``~/.invariant``, which
``$INVARIANT_HOME`` moves (ADR-007). The oracle keeps its index there, and
the user level of the configuration is its ``config.yaml``:

.. code-block:: yaml

    version: 1
    store_naming: repo          # repo | url (ADR-014 ruling 14)
    defaults: {...}             # level 5a: below every project's own settings
    repos:                      # repo identity -> the store it uses (D2)
      <identity>: {store: <path>}
    chain:                      # the machine's own chain limits (ADR-027 D5)
      machine_cap: 10
      weekly_usage_max: 95      # the plan's weekly usage that holds auto-starts
    signing:                    # signed rulings (ADR-037 D2): the user's own
      wait_minutes: 10
      signers: [{name, key_id, public_key, rp_id, added}]
      revoked: [{key_id, revoked}]    # ADR-037 D13: never a signer again
      minimum_model: fable            # ADR-037 D22: the model line, null = the host's
      model_ladder: [haiku, sonnet, opus, fable]   # lowest first, null = the host's
    storage:                    # the limits of this machine's free space, in GB (ADR-051 D12)
      warn_below: 100
      starts_from: 50
      runs_from: 20
      tell_above: 10

The user level holds no project-specific keys except ``repos:`` (D3), so a
project's policy can never be set by one operator's home directory alone:
``defaults`` may not carry a ``project`` or ``records`` block, and an entry
under ``repos`` names a store and nothing else. Every malformed shape is
refused naming the file, because a value that loads and does nothing is the
silence this library exists to remove (BUG_050).

This module lives in core, not in the oracle, because the manifest reads it
and nothing in core may import the oracle; ``oracle.home`` asks it.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml

from . import yamlread
from .errors import LimitsCrossed, ManifestError
from .space import Limits

#: Overrides the home directory. The test suite sets it for every test so
#: that nothing reaches the real one.
HOME_ENV = "INVARIANT_HOME"

#: The directory name under the user's home when nothing overrides it.
DEFAULT_DIRNAME = ".invariant"

#: The user level of the config, inside the home.
USER_CONFIG = "config.yaml"

#: The ways a store's folder may be named (ADR-014 ruling 14).
STORE_NAMINGS = ("repo", "url")

#: The keys the user level may hold.
_TOP_KEYS = ("version", "store_naming", "defaults", "repos", "chain", "signing", "storage")

#: The keys of ``chain``: limits that hold for the whole machine, not for one
#: project, so they live here and nowhere else (ADR-027 D5). ``machine_cap``
#: is the most oracle-started sessions live at once across every project;
#: ``weekly_usage_max`` the plan's weekly usage, in percent, at or above which
#: nothing starts or is proposed on its own (ADR-027 ruling 10).
_CHAIN_KEYS = ("machine_cap", "weekly_usage_max")

#: The keys of ``storage``: the limits of the free space, each a whole number of GB
#: (ADR-051 D12), and the pairs of which the first may not be over the second.
_STORAGE_KEYS = tuple(one.name for one in fields(Limits))
_STORAGE_ORDER = (("runs_from", "starts_from"), ("starts_from", "warn_below"))

#: The keys of ``signing`` (ADR-037 D2): the signers whose passkeys may sign
#: a ruling, the keys revoked (D13), how long a ruling command waits for a
#: signature, and the model line a queue entry's model is judged against
#: (D22): the minimum model and the ladder, lowest first.
_SIGNING_KEYS = ("signers", "revoked", "wait_minutes", "minimum_model", "model_ladder")
#: The keys of one signer, each a non-empty string; ``added`` a date.
_SIGNER_KEYS = ("name", "key_id", "public_key", "rp_id", "added")
#: The keys of one revoked key (ADR-037 D13), each a non-empty string; ``revoked`` a date.
_REVOKED_KEYS = ("key_id", "revoked")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
#: The wait when none is written, and the most it may be, in minutes.
DEFAULT_WAIT_MINUTES = 10
MAX_WAIT_MINUTES = 120

#: Blocks no user default may set: they say what one project IS, and where
#: its records live, which only that project's own levels may say.
PROJECT_SPECIFIC = ("project", "records")

#: The keys an entry under ``repos`` may hold.
_REPO_ENTRY_KEYS = ("store",)


def invariant_home(env: Mapping[str, str] | None = None) -> Path:
    """``$INVARIANT_HOME`` when set and non-empty, else ``~/.invariant``.

    Resolved on every call rather than cached, so a process that changes the
    variable, a test chiefly, is answered with the value it set.
    """
    env = os.environ if env is None else env
    configured = env.get(HOME_ENV)
    if configured:
        return Path(configured).expanduser()
    return Path.home() / DEFAULT_DIRNAME


def user_config_path(env: Mapping[str, str] | None = None) -> Path:
    """Where the user level of the config is read from."""
    return invariant_home(env) / USER_CONFIG


def heavy_turn_folder(env: Mapping[str, str] | None = None) -> Path:
    """Where the turn all heavy runs of this machine share is kept
    (``core/heavyturn``, ADR-046 D18)."""
    return invariant_home(env) / "heavy-turn"


def display_path(path: Path) -> str:
    """``path`` for reading: under the user's home directory, spelled ``~/...``.

    Used for provenance labels, so ``config show`` prints the same label on
    every machine for the default location.
    """
    try:
        return "~/" + Path(path).relative_to(Path.home()).as_posix()
    except ValueError:
        return str(path)


@dataclass(frozen=True)
class UserConfig:
    """The user level of the config: level 5a and the repo-to-store map."""

    path: Path
    defaults: dict[str, Any] = field(default_factory=dict)
    repos: dict[str, dict[str, Any]] = field(default_factory=dict)
    store_naming: str = "repo"
    #: ``chain``, as written: the machine's chain limits (ADR-027 D5).
    chain: dict[str, Any] = field(default_factory=dict)
    #: ``signing``, as written and checked: the signers and the wait (ADR-037 D2).
    signing: dict[str, Any] = field(default_factory=dict)
    #: ``storage``, as written and checked: the limits of the free space (ADR-051 D12).
    storage: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        """The provenance label of every value this level supplies."""
        return f"user:{display_path(self.path)}"


def load_user_config(env: Mapping[str, str] | None = None) -> UserConfig:
    """Read and check the user level. A missing file is an empty level."""
    path = user_config_path(env)
    where = display_path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        # Absent, or under a home that is no directory, so it cannot exist.
        # Either way there is no user level, and an unusable home must not
        # change what any project resolves.
        return UserConfig(path=path)
    except (OSError, UnicodeDecodeError) as exc:         # the second: a write cut inside a letter
        raise ManifestError(f"the user config {where} cannot be read: {exc}") from exc
    return parse_user_config(text, path)


def parse_user_config(text: str, path: Path) -> UserConfig:
    """The user level ``text`` is, checked as the file's load checks it: what a
    writer asks of a text before it puts it there (ADR-045 I17)."""
    where = display_path(path)
    try:
        raw = yamlread.safe_load(text)
    except yaml.YAMLError as exc:
        raise ManifestError(f"the user config {where} is not valid YAML: {exc}") from exc
    if raw is None:
        return UserConfig(path=path)
    if not isinstance(raw, Mapping):
        raise ManifestError(f"the user config {where} must contain a mapping")
    return UserConfig(
        path=path,
        defaults=_defaults(raw, where),
        repos=_repos(raw, where),
        store_naming=_store_naming(raw, where),
        chain=_chain(raw, where),
        signing=_signing(raw, where),
        storage=_storage(raw, where),
    )


def accepted_keys() -> frozenset[str]:
    """Every dotted key of the user level that is a setting (ADR-045 I17).
    ``defaults`` is none: it is a level, which holds a project's keys."""
    blocks = {"chain": _CHAIN_KEYS, "signing": _SIGNING_KEYS, "storage": _STORAGE_KEYS}
    return frozenset({
        *(f"{block}.{key}" for block, keys in blocks.items() for key in keys),
        *(key for key in _TOP_KEYS if key not in blocks and key != "defaults"),
    })


def _defaults(raw: Mapping[str, Any], where: str) -> dict[str, Any]:
    for key in raw:
        if key not in _TOP_KEYS:
            raise ManifestError(
                f"the user config {where} has {key!r}, which is not one of "
                f"{', '.join(_TOP_KEYS)}. The user level holds defaults for every "
                f"project and the repo-to-store map, nothing project-specific."
            )
    version = raw.get("version", 1)
    if version != 1:
        raise ManifestError(
            f"the user config {where} is version {version}; this release "
            f"understands version 1"
        )
    defaults = raw.get("defaults") or {}
    if not isinstance(defaults, Mapping):
        raise ManifestError(f"the user config {where}: defaults must be a mapping")
    for key in PROJECT_SPECIFIC:
        if key in defaults:
            raise ManifestError(
                f"the user config {where} sets defaults.{key}, which is "
                f"project-specific: it belongs in the project's own level "
                f"(its store or its repo), never in one operator's home."
            )
    return dict(defaults)


def _repos(raw: Mapping[str, Any], where: str) -> dict[str, dict[str, Any]]:
    repos = raw.get("repos") or {}
    if not isinstance(repos, Mapping):
        raise ManifestError(
            f"the user config {where}: repos must be a mapping of repo identity "
            f"to {{store: <path>}}"
        )
    found: dict[str, dict[str, Any]] = {}
    for identity, entry in repos.items():
        if not isinstance(identity, str) or not identity.strip():
            raise ManifestError(
                f"the user config {where}: every key under repos must be an "
                f"identity, got {identity!r}"
            )
        if not isinstance(entry, Mapping):
            raise ManifestError(
                f"the user config {where}: repos.{identity} must be a mapping, "
                f"got {entry!r}"
            )
        for key in entry:
            if key not in _REPO_ENTRY_KEYS:
                raise ManifestError(
                    f"the user config {where}: repos.{identity} has {key!r}; an "
                    f"entry names its store and nothing else, so a project's "
                    f"policy is never set from one operator's home."
                )
        store = entry.get("store")
        if not isinstance(store, str) or not store.strip():
            raise ManifestError(
                f"the user config {where}: repos.{identity}.store must be a path"
            )
        found[identity] = dict(entry)
    return found


def _chain(raw: Mapping[str, Any], where: str) -> dict[str, Any]:
    chain = raw.get("chain") or {}
    if not isinstance(chain, Mapping):
        raise ManifestError(
            f"the user config {where}: chain must be a mapping, e.g. {{machine_cap: 10}}"
        )
    for key in chain:
        if key not in _CHAIN_KEYS:
            raise ManifestError(
                f"the user config {where}: chain.{key} is not a key this build reads; "
                f"it reads {', '.join('chain.' + k for k in _CHAIN_KEYS)}"
            )
    cap = chain.get("machine_cap")
    if cap is not None and (isinstance(cap, bool) or not isinstance(cap, int) or cap < 1):
        raise ManifestError(
            f"the user config {where}: chain.machine_cap is {cap!r}; give a whole "
            f"number of at least 1"
        )
    most = chain.get("weekly_usage_max")
    if most is not None and (isinstance(most, bool) or not isinstance(most, (int, float))
                             or not 0 < most <= 100):
        raise ManifestError(
            f"the user config {where}: chain.weekly_usage_max is {most!r}; give a "
            f"percentage above 0 and at most 100"
        )
    return dict(chain)


def _storage(raw: Mapping[str, Any], where: str) -> dict[str, Any]:
    """``storage``, checked (ADR-051 D12). A limit that is not set counts with its usual value."""
    storage = raw.get("storage") or {}
    if not isinstance(storage, Mapping):
        raise ManifestError(
            f"the user config {where}: storage must be a mapping, e.g. {{warn_below: 100}}"
        )
    for key, value in storage.items():
        if key not in _STORAGE_KEYS:
            raise ManifestError(
                f"the user config {where}: storage.{key} is not a key this build reads; "
                f"it reads {', '.join('storage.' + k for k in _STORAGE_KEYS)}"
            )
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 1):
            raise ManifestError(
                f"the user config {where}: storage.{key} is {value!r}; give a whole number of GB "
                f"of at least 1"
            )
    holds = asdict(_limits(storage))
    for lower, upper in _STORAGE_ORDER:
        if holds[lower] > holds[upper]:
            keys = {f"storage.{one}": holds[one] for one in (lower, upper)}
            raise LimitsCrossed(
                f"the user config {where}: storage.{lower} is {holds[lower]} GB and "
                f"storage.{upper} is {holds[upper]} GB; the first may not be over the second", *keys, keys)
    return dict(storage)


def _limits(storage: Mapping[str, Any]) -> Limits:
    return Limits(**{key: value for key, value in storage.items() if value is not None})


def space_limits(config: UserConfig) -> Limits:
    """The limits of the free space, the usual one for each that is not set (ADR-051 D12)."""
    return _limits(config.storage)


def _signing(raw: Mapping[str, Any], where: str) -> dict[str, Any]:
    """``signing``, checked (ADR-037 D2): every shape refused naming the file."""
    signing = raw.get("signing")
    if signing is None:
        return {}
    if not isinstance(signing, Mapping):
        raise ManifestError(
            f"the user config {where}: signing must be a mapping of "
            f"{', '.join(_SIGNING_KEYS)}"
        )
    for key in signing:
        if key not in _SIGNING_KEYS:
            raise ManifestError(
                f"the user config {where}: signing.{key} is not a key this build reads; it "
                f"reads {', '.join('signing.' + k for k in _SIGNING_KEYS)}"
            )
    signers = signing.get("signers")
    signers = [] if signers is None else signers
    if not isinstance(signers, list):
        raise ManifestError(f"the user config {where}: signing.signers must be a list")
    seen: set[str] = set()
    for position, signer in enumerate(signers, 1):
        at = f"the user config {where}: signing.signers entry {position}"
        if not isinstance(signer, Mapping) or set(signer) != set(_SIGNER_KEYS):
            raise ManifestError(
                f"{at} must hold exactly {', '.join(_SIGNER_KEYS)}; only "
                f"'invariant guidelines signer add' writes it"
            )
        bad = [k for k in _SIGNER_KEYS if not isinstance(signer[k], str) or not signer[k]]
        if bad:
            raise ManifestError(f"{at}: {', '.join(bad)} must each be a non-empty string")
        if not _DATE.fullmatch(signer["added"]):
            raise ManifestError(f"{at}: added {signer['added']!r} must be a date, YYYY-MM-DD")
        if signer["key_id"] in seen:
            raise ManifestError(f"{at}: key {signer['key_id']} is registered twice")
        seen.add(signer["key_id"])
    revoked = _revoked(signing.get("revoked"), where)
    both = sorted(seen & {entry["key_id"] for entry in revoked})
    if both:
        raise ManifestError(
            f"the user config {where}: key {both[0]} is both a signer and revoked; a revoked "
            f"key verifies nothing, so 'invariant guidelines signer revoke' removes it from "
            f"signing.signers"
        )
    wait = signing.get("wait_minutes")
    if wait is not None and (isinstance(wait, bool) or not isinstance(wait, (int, float))
                             or not 0 < wait <= MAX_WAIT_MINUTES):
        raise ManifestError(
            f"the user config {where}: signing.wait_minutes is {wait!r}; give a number of "
            f"minutes above 0 and at most {MAX_WAIT_MINUTES}"
        )
    _model_line(signing, where)
    checked = {**signing, "signers": [dict(s) for s in signers]}
    if "revoked" in signing:
        checked["revoked"] = [dict(entry) for entry in revoked]
    return checked


def _one_line(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value


def _model_line(signing: Mapping[str, Any], where: str) -> None:
    """``minimum_model`` and ``model_ladder``, checked (ADR-037 D22): what each
    says is the host's, so only the shape is judged."""
    minimum = signing.get("minimum_model")
    if minimum is not None and not _one_line(minimum):
        raise ManifestError(
            f"the user config {where}: signing.minimum_model is {minimum!r}; give one line "
            f"of text, the model at and above which a queue entry needs your signature"
        )
    ladder = signing.get("model_ladder")
    if ladder is None:
        return
    if not isinstance(ladder, list) or not all(_one_line(rung) for rung in ladder):
        raise ManifestError(
            f"the user config {where}: signing.model_ladder is {ladder!r}; give a list of "
            f"models, each one line of text, lowest first"
        )
    folded = [rung.strip().casefold() for rung in ladder]
    twice = sorted({rung for rung in folded if folded.count(rung) > 1})
    if twice:
        raise ManifestError(
            f"the user config {where}: signing.model_ladder names {', '.join(twice)} twice; "
            f"each rung is named once, ignoring case"
        )


def _revoked(revoked: Any, where: str) -> list:
    """``signing.revoked``, checked (ADR-037 D13): each ``{key_id, revoked}``."""
    revoked = [] if revoked is None else revoked
    if not isinstance(revoked, list):
        raise ManifestError(f"the user config {where}: signing.revoked must be a list")
    seen: set[str] = set()
    for position, entry in enumerate(revoked, 1):
        at = f"the user config {where}: signing.revoked entry {position}"
        if not isinstance(entry, Mapping) or set(entry) != set(_REVOKED_KEYS):
            raise ManifestError(
                f"{at} must hold exactly {', '.join(_REVOKED_KEYS)}; only "
                f"'invariant guidelines signer revoke' writes it"
            )
        bad = [k for k in _REVOKED_KEYS if not isinstance(entry[k], str) or not entry[k]]
        if bad:
            raise ManifestError(f"{at}: {', '.join(bad)} must each be a non-empty string")
        if not _DATE.fullmatch(entry["revoked"]):
            raise ManifestError(f"{at}: revoked {entry['revoked']!r} must be a date, YYYY-MM-DD")
        if entry["key_id"] in seen:
            raise ManifestError(f"{at}: key {entry['key_id']} is revoked twice")
        seen.add(entry["key_id"])
    return revoked


def revoked_of(config: UserConfig) -> dict[str, str]:
    """The revoked keys, each key id with the date it was revoked (ADR-037 D13)."""
    return {entry["key_id"]: entry["revoked"] for entry in config.signing.get("revoked") or []}


def signers_of(config: UserConfig) -> list:
    """The registered signers (``core/signing.Signer``), in the order written."""
    from .signing import Signer

    return [Signer.from_dict(s) for s in config.signing.get("signers") or []]


def minimum_model_of(config: UserConfig) -> str | None:
    """The minimum model a queue entry needs a signature at (ADR-037 D22), or
    ``None`` when unset: the CLI then takes the host adapter's."""
    minimum = config.signing.get("minimum_model")
    return minimum.strip() if minimum is not None else None


def model_ladder_of(config: UserConfig) -> tuple[str, ...] | None:
    """The model ladder, lowest first (ADR-037 D22), or ``None`` when unset:
    the CLI then takes the host adapter's."""
    ladder = config.signing.get("model_ladder")
    return tuple(rung.strip() for rung in ladder) if ladder is not None else None


def wait_minutes(config: UserConfig) -> float:
    """How long a ruling command waits for a signature, in minutes."""
    return config.signing.get("wait_minutes") or DEFAULT_WAIT_MINUTES


def add_signer(signer, env: Mapping[str, str] | None = None):
    """Append ``signer`` (``core/signing.Signer``) under ``signing.signers``
    (ADR-037 D2), every other key kept, under ``write_user_defaults``' comment
    rule: a file holding a comment is never rewritten, and the block to add
    by hand is answered instead. Returns a ``core.stores.StoreWrite``.
    ``core/signing.SigningRefused``, before anything is written, for a key
    revoked or registered already (ADR-037 D13): either would be a user
    config its load refuses."""
    from .signing import SigningRefused
    from .stores import StoreWrite, _write_atomic, holds_comments

    current = load_user_config(env)
    path = current.path
    entry = signer.to_dict()
    revoked = revoked_of(current)
    if entry["key_id"] in revoked:
        raise SigningRefused(
            f"key {entry['key_id']} was revoked on {revoked[entry['key_id']]}, and a revoked "
            f"key is never a signer again")
    if any(s.key_id == entry["key_id"] for s in signers_of(current)):
        raise SigningRefused(f"key {entry['key_id']} is registered already")
    if path.is_file() and holds_comments(path):
        return StoreWrite(
            path=path, written=False,
            by_hand=yaml.safe_dump({"signing": {"signers": [entry]}}, sort_keys=False),
            reason=(f"{display_path(path)} holds comments, and rewriting it would drop "
                    f"them, so nothing was written to it"),
        )
    raw = dict(yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.is_file() else {}
    raw.setdefault("version", 1)
    signing = dict(raw.get("signing") or {})
    signing["signers"] = [*(signing.get("signers") or []), entry]
    raw["signing"] = signing
    _write_atomic(path, yaml.safe_dump(raw, sort_keys=False))
    load_user_config(env)
    return StoreWrite(path=path, written=True)


def revoke_signer(key_id: str, today: str, env: Mapping[str, str] | None = None):
    """Move ``key_id`` from ``signing.signers`` to ``signing.revoked`` with
    ``today`` (ADR-037 D13), every other key kept, under ``write_user_defaults``'
    comment rule: a file holding a comment is never rewritten, and the change
    to make by hand is answered instead. ``core/signing.SigningRefused`` for a
    key no signer holds. Returns a ``core.stores.StoreWrite``."""
    from .signing import SigningRefused
    from .stores import StoreWrite, _write_atomic, holds_comments

    current = load_user_config(env)
    path = current.path
    if not any(s.key_id == key_id for s in signers_of(current)):
        raise SigningRefused(f"no signer holds key {key_id}")
    entry = {"key_id": key_id, "revoked": today}
    if holds_comments(path):
        return StoreWrite(
            path=path, written=False,
            by_hand=yaml.safe_dump({"signing": {"revoked": [entry]}}, sort_keys=False),
            reason=(f"{display_path(path)} holds comments, and rewriting it would drop "
                    f"them, so nothing was written to it; remove the signers entry with "
                    f"key_id {key_id} by hand as well"),
        )
    raw = dict(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    signing = dict(raw.get("signing") or {})
    signing["signers"] = [s for s in signing.get("signers") or [] if s.get("key_id") != key_id]
    signing["revoked"] = [*(signing.get("revoked") or []), entry]
    raw["signing"] = signing
    _write_atomic(path, yaml.safe_dump(raw, sort_keys=False))
    load_user_config(env)
    return StoreWrite(path=path, written=True)


def _store_naming(raw: Mapping[str, Any], where: str) -> str:
    naming = raw.get("store_naming", "repo")
    if naming not in STORE_NAMINGS:
        raise ManifestError(
            f"the user config {where}: store_naming is {naming!r}; use one of "
            f"{', '.join(STORE_NAMINGS)}"
        )
    return str(naming)


def write_user_defaults(
    settings: Mapping[str, Any],
    remove: Sequence[str] = (),
    env: Mapping[str, str] | None = None,
):
    """Merge ``settings`` into the user level's ``defaults:``, and take the
    dotted keys ``remove`` out of it (ADR-017 D5, ruling 12).

    The comment rule the store and repo writers keep: a file holding a
    comment is never rewritten, since a rewrite would drop it, and the result
    carries the ``defaults:`` block to add by hand and why. Otherwise the file
    is rewritten merged, every other key (``repos:`` included) kept, and read
    back through :func:`load_user_config`. A malformed file is refused before
    anything is written. Returns a ``core.stores.StoreWrite``.
    """
    # `core/stores` imports this module at load, so its writer pieces are
    # imported here, at call time.
    from .stores import StoreWrite, _removed, _write_atomic, holds_comments
    from .stores import _merged as merged_with

    current = load_user_config(env)
    path = current.path
    if path.is_file() and holds_comments(path):
        removal = (
            "; remove " + ", ".join(f"defaults.{key}" for key in remove) + " by hand as well"
            if remove
            else ""
        )
        return StoreWrite(
            path=path,
            written=False,
            by_hand=yaml.safe_dump({"defaults": dict(settings)}, sort_keys=False),
            reason=(
                f"{display_path(path)} holds comments, and rewriting it would drop "
                f"them, so nothing was written to it{removal}"
            ),
        )
    raw = dict(yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.is_file() else {}
    raw.setdefault("version", 1)
    defaults = _removed(merged_with(raw.get("defaults") or {}, settings), remove)
    if defaults:
        raw["defaults"] = defaults
    else:
        raw.pop("defaults", None)
    _write_atomic(path, yaml.safe_dump(raw, sort_keys=False))
    load_user_config(env)
    return StoreWrite(path=path, written=True)
