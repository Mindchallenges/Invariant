"""The settings' use cases put together (ADR-045 I17): which places a change is
made in, who allows it, and how a project's settings stand.

Beside ``cli/main.py`` rather than in it, because the command and the oracle's
Settings screen are wired from the same pieces.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from ..core import home
from ..core.accepted import CONFIRMED
from ..core.errors import InvariantError, UsageError
from ..core.identity import repo_identity
from ..core.manifest import Manifest
from ..core.rulings import setting_log
from ..core.settings import Facts
from ..core.signingstore import LOG_NAME, RulingLog, signing_home
from ..domains.macsettings import MacSettings
from ..domains.recordcommit import RecordCommitter
from ..domains.settingplaces import MacPlace, Place, ProjectPlace, plain_env
from ..domains.settingread import Standing
from ..domains.settings import Settings, today
from ..domains.settingsigned import BySignature
from ..domains.signing import RulingSigning
from .setting_facts import setting_facts

#: The run of the oracle page a command belongs to (ADR-045 I18), which it
#: files its request with.
RUN_ENV = "INVARIANT_SETTING_RUN"


def settings_env() -> dict[str, str]:
    """The environment a change is made under: without its ways round the
    configuration, which would stand in front of what is changed."""
    return plain_env(os.environ)


def facts_of(manifest: Manifest | None) -> Facts:
    return setting_facts(manifest, settings_env())


def mac_settings() -> MacSettings:
    return MacSettings(facts_of, settings_env())


def unallowed() -> list[str]:
    """What is looser in the user's own file than they allowed, each in one
    sentence: what the chain asks before anything starts by itself."""
    return [one.says for one in mac_settings().watched(today())]


def wrote_in_mac_file(*keys: str, by: str | None = None) -> None:
    """Keep the user's yes to what a command of its own just wrote in their
    file: a passkey, a linked store. ``by`` is who, else whoever runs it.

    The command is done by now, so a list that cannot be read is said and
    does not undo it.
    """
    who = by or os.environ.get("USER") or "the user"
    try:
        watch = mac_settings()
        for key in keys:
            watch.accept_as_it_stands(key, CONFIRMED, who, today())
    except (InvariantError, OSError) as exc:
        print(f"note: {exc}. What was just written may be asked about again.", file=sys.stderr)


def mac_place(defaults: bool = False) -> MacPlace:
    """The user's own file, whose watch keeps their word."""
    return MacPlace(facts_of, settings_env(), mac_settings(), defaults=defaults)


def project_place(root: Path, committer: Callable[[Path], RecordCommitter],
                  level: str | None = None, admit: Any = None, here: bool = False
                  ) -> ProjectPlace:
    """A project's own level. One that commits to its main checkout, whose
    projects are read there and not in some session's worktree."""
    return ProjectPlace(Manifest.locate(root, env=settings_env()), facts_of, committer,
                        level=level, admit=admit, here=here)


def places_for(
    args: Any, mac: bool, *, committer: Callable[[Path], RecordCommitter],
    registered: Callable[[], Sequence[Any]], admit: Any = None,
) -> tuple[list[Place], list[tuple[str, str]]]:
    """The places the arguments name, and the projects that could not be read."""
    if mac:
        if args.level not in (None, "user"):
            raise UsageError(f"{args.key} is written in your file on this Mac alone")
        return [mac_place()], []
    if args.level == "user":
        if args.project or args.all_projects:
            raise UsageError("--level user is your default for every project, so it names none")
        return [mac_place(defaults=True)], []
    if not args.project and not args.all_projects:
        return [project_place(Path.cwd(), committer, args.level, admit, here=True)], []
    entries = list(registered())
    if not args.all_projects:
        entries = [_named(name, entries) for name in args.project]
    places: list[Place] = []
    unread: list[tuple[str, str]] = []
    for entry in entries:
        try:
            places.append(project_place(Path(entry.root), committer, args.level))
        except (InvariantError, OSError) as exc:
            unread.append((entry.name, str(exc)))
    if not places:
        raise UsageError("no project could be read: " + "; ".join(
            f"{name}: {why}" for name, why in unread) if unread else "no project is registered")
    return places, unread


def _named(name: str, entries: Sequence[Any]) -> Any:
    path = Path(name).expanduser()
    found = [e for e in entries if e.name.casefold() == name.casefold()
             or (path.is_absolute() and Path(e.root).resolve() == path.resolve())]
    if len(found) == 1:
        return found[0]
    names = ", ".join(sorted(e.name for e in entries)) or "none"
    raise UsageError(f"{'several projects are' if found else 'no registered project is'} called "
                     f"{name!r}; registered: {names}")


def by_signature(
    to: str | None, reason: str | None, *, announce: Callable, clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> BySignature:
    """The passkey's way, over the signers and the wait of the user's file."""
    config = home.load_user_config()
    minutes = home.wait_minutes(config)

    def waiting(request: Any) -> None:
        print("\n".join([
            *request.plan["shown"],
            (f"waiting for a signature: request {request.id} asks {request.who} to sign it on "
             f"the oracle page (up to {minutes:g} min)")]), file=sys.stderr, flush=True)

    flow = RulingSigning(signing_home(), home.signers_of(config), announce, clock=clock,
                         sleep=sleep, wait_seconds=minutes * 60, waiting=waiting)
    return BySignature(flow, to=to, reason=reason, run=os.environ.get(RUN_ENV) or None)


def standing_of(manifest: Manifest) -> Standing:
    """How a project's settings stand, with whose word each rests on."""
    env = settings_env()
    config = home.load_user_config(env)
    identity = repo_identity(Path(manifest.root))
    return Standing(
        manifest=manifest, config=config, facts=facts_of(manifest),
        signers=home.signers_of(config),
        identity=identity.key if identity is not None else Path(manifest.root).name,
        records=_records(_log(manifest)),
        mac_records=_records(home.invariant_home(env) / LOG_NAME),
        ledger=mac_settings().ledger())


def _log(manifest: Manifest) -> Path | None:
    try:
        return setting_log(manifest)
    except InvariantError:
        return None  # a pointer alone keeps no level, so no log beside it


def _records(path: Path | None) -> list[Mapping[str, Any]]:
    if path is None:
        return []
    return [raw for lines in RulingLog(path).records().by_id.values() for raw in lines]


# -- the oracle's Settings screen ---------------------------------------------------------


def settings_page(
    screen: Any, *, registered: Callable[[], Sequence[Any]],
    committer: Callable[[Path], RecordCommitter], signing: Any,
    audit: Callable[[Mapping[str, Any]], None],
    clock: Callable[[], float], door: Callable[[str, str, Any], str | None] | None = None,
) -> Any:
    """The feature ``oracle-settings`` over the same pieces as the command.
    ``screen`` is its module, ``oracle/settings``, which only the composition
    root may import (DEC_ADR_045_I4B). ``signing`` is the page's
    ``SigningPage``, which checks a passkey's answer; ``registered`` the
    oracle's list of projects."""
    from ..oracle.reads import TINTS
    from ..oracle.signedruns import SignedRuns

    def projects() -> list[Any]:
        return [screen.Named(e.key, e.name, at % TINTS, Path(e.root))
                for at, e in enumerate(registered())]

    def sign(sent: Any, name: str | None) -> str | None:
        if name is None:
            return "This page has no secure connection, so it cannot ask for your passkey."
        fields = ("key_id", "authenticator_data", "client_data_json", "signature")
        status, _said = signing.sign({
            "request": sent.request,
            "assertion": {field: getattr(sent, field) for field in fields}}, name)
        return None if status == 200 else "This passkey did not fit. Nothing was signed. Try again."

    # What a run asks has no card of its own: its user is looking at it.
    runs = SignedRuns(_start, signing.desk, clock, audit, variable=RUN_ENV)
    signing.looked_at = runs.knows
    more = {} if door is None else {"door": door}
    return screen.SettingsPage(screen.Ports(
        projects=projects,
        standing=lambda root: standing_of(Manifest.locate(root, env=settings_env())),
        place=lambda root: project_place(root, committer),
        mac=mac_place,
        files=_files, use=Settings(), runs=runs,
        signers=lambda: home.signers_of(home.load_user_config()), sign=sign,
        command=(sys.executable, "-m", "invariant"),
        # Looked at, never begun: opening a page keeps nobody's yes.
        waits=lambda: mac_settings().problems(), **more))


def _files(standing: Standing) -> list[Path]:
    """The files a project's settings are read from."""
    env, manifest = settings_env(), standing.manifest
    lanes = [Path(manifest.root) / str(entry)
             for entry in manifest.get("methodology.extra_machines") or []]
    log = _log(manifest)
    own = [Path(manifest.path)]
    if manifest.store is not None:
        own.append(Path(manifest.store.root) / "invariant.yaml")
    return [*own, *([log] if log is not None else []), *lanes, home.user_config_path(env),
            home.invariant_home(env) / LOG_NAME, mac_settings().path]


def _start(argv: Sequence[str], more: Mapping[str, str]) -> Any:
    """Start a change in a folder of no project, so that only what it names is
    changed, with its answer kept in a file of its own."""
    import tempfile

    from ..oracle.signedruns import Subprocess

    root = home.invariant_home()
    root.mkdir(parents=True, exist_ok=True)
    return Subprocess(argv, {**os.environ, **more}, str(root), tempfile.TemporaryFile())
