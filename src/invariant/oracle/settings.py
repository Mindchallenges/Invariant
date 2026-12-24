"""The settings of every project and of this Mac, for the app (ADR-045 I17, I18).

The engine's half of the feature ``oracle-settings``. How a setting reads,
which way is looser and what a change would do is asked of the engine
(``core/settings``, ``domains/settings``); this words it for boards 5 to 8 and
begins the one command that writes. It writes nothing itself.

**Every project is resolved once for all its rows** and kept until one of its
files changes. One that cannot be read says so on its own button, and the
others are shown.

**A turn is a seal** over the device, the plan's digest and how many changes
the device has begun (:func:`turn_of`), so the same plan made twice is one
turn, and a second tap begins nothing.

**A row with no screen yet has a sheet that says so** (:data:`DOORS`): what it
is, that it is done at the Mac, and the lines to run there.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import shlex
import threading
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from http import HTTPStatus
from pathlib import Path
from typing import Any

from ..core import settings
from ..core.accepted import Unaccepted
from ..core.errors import InvariantError
from ..core.plainwords import plain
from ..core.settings import Facts, Found
from ..core.settings_orders import known_unset
from ..core.settings_values import NotAValue, as_typed, read, typed
from ..core.settings_words import unit_words
from ..core.signing import Signer, b64url
from ..domains.settingplaces import ON_THIS_MAC, MacPlace, Place
from ..domains.settingread import Reading, Standing
from ..domains.settings import (
    MOVED_BY_COMMAND,
    MOVED_BY_HAND,
    MOVED_ON,
    ONLY_SHOWN,
    NotAllowed,
    Plan,
    Settings,
    Wanted,
)
from .contract import settings as contract
from .contract.settings import Lock
from .contract.shared import (
    Change,
    ChangedStep,
    Detail,
    Opens,
    Planned,
    PlannedStep,
    SettingAsk,
    SigningOffer,
)
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup
from .signedruns import Busy, Run, SignedRuns
from .slots import Contribution

#: The feature's id, in the app and here, and its one screen there.
FEATURE = "oracle-settings"
SCREEN = "settings"

#: The most a plan may be, since a value can be a command or a mapping.
PLAN_CAP = 16 * 1024
#: The secret of this start of the web agent: a turn from before is none.
SECRET = secrets.token_bytes(32)
#: Plans remembered at once, the oldest let go first.
KEPT_PLANS = 200

ASKED = "No calls for you here, and nothing changes by itself."
UNCHECKED = ("Your call: your own settings on this Mac cannot be checked, so nothing starts by "
             "itself. Look at it on the Mac.")
UNTIL = "Until you do, nothing starts by itself."
#: How many settings that wait are named, before the rest is counted.
NAMED = 3
AT_THE_MAC = "At the Mac"
LOCK = "A lock means: making it safer is free, making it looser asks for your passkey."
LOOSER = "This makes it looser, so it needs your passkey."
ALWAYS = "Every change here needs your passkey."
NO_SECURE = "This page has no secure connection, so it cannot ask for your passkey."
NO_PASSKEY = "No passkey is registered for this page yet."
UNREAD = "Its settings cannot be read. Look at it on the Mac."
NO_PROJECT = "This project is not here any more."
NO_SETTING = "There is no such setting."
NO_TURN = "This change is not known any more. Nothing was written. Pick the value again."
NO_REQUEST = "Nothing waits for this passkey any more. Nothing was changed."
WENT_BACK = "You went back. Nothing was changed."
TOO_LATE = "Nobody signed in time. Nothing was changed."
FAILED = "It could not be changed. Look at it on the Mac."

_COUNTS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
           "eleven", "twelve")


@dataclass(frozen=True)
class Named:
    """One registered project: its key, how it is called and where it lies."""

    key: str
    name: str
    tint: int
    root: Path


@dataclass(frozen=True)
class Door:
    """A row of the screen that has no setting's sheet (I18), since what it is
    about has no screen yet (increment 19).

    ``says`` is what it is and ``how`` what to do about it, in which "{name}" is
    the project's. ``lines`` are what is run at the Mac, each with what it does;
    in angle brackets stands what the reader fills in. ``stands`` is said beside
    the name where the Mac gives no count. ``opens`` is the screen of today's
    page that has it already; such a row has no sheet. ``screen`` is the app's own
    screen, another feature's: the row leads there, and its sheet stays for an app
    built without it. ``mac`` marks what is the Mac's own and no project's.
    """

    id: str
    group: str
    name: str
    lock: Lock
    says: str = ""
    how: str = ""
    lines: tuple[Detail, ...] = ()
    stands: str | None = AT_THE_MAC
    opens: str | None = None
    screen: str | None = None
    mac: bool = False

    @property
    def leads(self) -> Opens | None:
        """What a tap on its row opens, else its sheet."""
        if self.screen is not None:
            return Opens("screen", self.screen, {})
        return None if self.opens is None else Opens("today", self.opens, {})


_WHO = "--by <your name> --reason <why>"
_IN_ITS_FOLDER = ("It is done at the Mac, in the folder of {name}. Fill in what stands in angle "
                  "brackets. It asks you once more before anything changes.")

#: The rows without a setting's sheet, in the order they stand before their
#: group's own. Declared rows, so no pattern: increment 19 takes one out for
#: each screen it builds.
DOORS = (
    Door("rules", "rules", "House rules in force", "none",
         "What every change in this project is held to.",
         "They have no screen here yet. They are read at the Mac, in the folder of {name}.",
         (Detail("Show them all", "invariant guidelines show"),)),
    Door("rule", "rules", "Add, loosen or retire a house rule", "always",
         "What every change in this project is held to, made stricter or looser.",
         _IN_ITS_FOLDER,
         (Detail("Add a rule", f"invariant guidelines add <file with the rule> {_WHO}"),
          Detail("Let a rule only warn",
                 f"invariant guidelines loosen <rule> --level warn {_WHO}"),
          Detail("Retire a rule for good", f"invariant guidelines retire <rule> {_WHO}"))),
    Door("pass", "rules", "Allow a pass", "always",
         "One file that a house rule does not hold for, until somebody takes the pass out.",
         _IN_ITS_FOLDER,
         (Detail("Give a file a pass", f"invariant guidelines except <rule> <file> {_WHO}"),)),
    Door("alerts", "phones", "Alerts on this device", "free",
         stands="On today’s page, under Settings", opens="settings", mac=True),
    Door("devices", "phones", "Trusted devices", "always",
         "Which devices may open Oracle.",
         "A device is trusted or removed at the Mac. One you remove is out at once.",
         (Detail("Show them all", "invariant oracle web devices"),
          Detail("Trust another device", "invariant oracle web pair"),
          Detail("Remove a device", "invariant oracle web revoke <its number in the list>")),
         mac=True),
    Door("signers", "phones", "Passkeys that can sign", "always",
         "The passkeys whose signature counts as yours.",
         "One is made where Oracle says who can sign, and approved or removed there or at the Mac.",
         (Detail("Show them all", "invariant guidelines signer list"),
          Detail("Allow a new passkey", "invariant guidelines signer add <its number in the list>"),
          Detail("Take a passkey back",
                 "invariant guidelines signer revoke <its number in the list>")),
         screen="signers", mac=True),
)
#: The settings that have their row among the doors.
_AMONG_DOORS = {"signing.signers"}


@dataclass(frozen=True)
class Ports:
    """What the composition root hands the feature."""

    projects: Callable[[], Sequence[Named]]
    standing: Callable[[Path], Standing]
    place: Callable[[Path], Place]
    mac: Callable[[], MacPlace]
    #: The files a project's settings are read from, beside its own.
    files: Callable[[Standing], Sequence[Path]]
    use: Settings
    runs: SignedRuns
    #: The registered signers, of whom those of this page's name may sign.
    signers: Callable[[], Sequence[Signer]]
    #: Checks and keeps a passkey's answer for a page of this name: why it does
    #: not hold, or ``None``.
    sign: Callable[[contract.SettingSignature, str | None], str | None]
    #: How ``invariant`` is started, before its own arguments.
    command: Sequence[str]
    #: What a door says beside its name, for one device and project.
    door: Callable[[str, str, Named], str | None] = lambda door, device, project: None
    #: What in the user's own file is looser than they allowed, which holds every
    #: start until they act.
    waits: Callable[[], Sequence[Unaccepted]] = tuple


@dataclass(frozen=True)
class _About:
    """What a turn stands for, for the answers about it."""

    plan: Plan
    wanted: Wanted
    where: str
    places: tuple[Place, ...]
    argv: tuple[str, ...]


@dataclass
class _Read:
    """One project as it was read, and the state of its files then."""

    stamp: tuple[Any, ...]
    standing: Standing | None
    rows: tuple[Reading, ...] = ()


def turn_of(device: str, digest: str, begun: int, secret: bytes) -> str:
    """The seal of one change from one device."""
    return hmac.new(secret, f"{device}\n{digest}\n{begun}".encode(), hashlib.sha256).hexdigest()


def counted(number: int) -> str:
    return _COUNTS[number] if number < len(_COUNTS) else str(number)


def asked_words(waits: Sequence[Unaccepted]) -> str:
    """The first sentence of the screen: whether anything there is the user's
    call, and which setting it is about."""
    if not waits:
        return ASKED
    if len(waits) == 1:
        one, = waits
        return (f"Your call: {_loosened(one)} "
                + ("Put it back, or sign it at the Mac. " if _on_mac(one) else
                   "It is your default for every project: put it back at the Mac. ") + UNTIL)
    names = [settings.find(one.key).name for one in waits]
    more = len(names) - NAMED
    named = names[:NAMED] + ([f"{more} more"] if more > 0 else [])
    return (f"Your call: {len(names)} settings on this Mac were loosened, and nobody confirmed "
            f"it: {', '.join(named[:-1])} and {named[-1]}. Put them back, or sign them at the Mac. {UNTIL}")


def _on_mac(one: Unaccepted) -> bool:
    return settings.find(one.key).entry.on == "mac"


def _loosened(one: Unaccepted) -> str:
    """What was loosened, from what to what, where a value reads as plain words."""
    return one.says if plain(one.says) else (
        f"{settings.find(one.key).name} was changed, and nobody confirmed it.")


def everywhere_words(number: int) -> str:
    return "both projects" if number == 2 else f"all {counted(number)} projects"


@dataclass
class SettingsPage:
    """The feature: its routes over :class:`Ports`."""

    ports: Ports
    secret: bytes = SECRET
    _read: dict[Path, _Read] = field(default_factory=dict)
    _plans: dict[str, tuple[str, _About]] = field(default_factory=dict)
    _lock: threading.RLock = field(default_factory=threading.RLock)

    def contribution(self) -> Contribution:
        """The feature as the host is handed it."""
        return Contribution(FEATURE, routes=self.routes(), screens=(SCREEN,))

    def routes(self) -> RouteGroup:
        return RouteGroup(contract.FEATURE.id, (
            Endpoint(contract.GET_SETTINGS, self._list, packs=True),
            Endpoint(contract.GET_SETTING, self._one),
            Endpoint(contract.POST_PLAN, self._plan, cap=PLAN_CAP),
            Endpoint(contract.POST_APPLY, self._apply),
            Endpoint(contract.GET_CHANGE, self._change),
            Endpoint(contract.POST_SIGN, self._sign),
            Endpoint(contract.POST_DECLINE, self._decline),
        ))

    # -- reading ---------------------------------------------------------------------

    def _standing(self, project: Named) -> _Read:
        """The project as it stands, read again once one of its files changed."""
        with self._lock:
            held = self._read.get(project.root)
            if held is not None and held.stamp == self._stamp(project, held.standing):
                return held
            try:
                standing = self.ports.standing(project.root)
                read_ = _Read((), standing, tuple(standing.rows()))
            except (InvariantError, OSError):
                read_ = _Read((), None)
            read_.stamp = self._stamp(project, read_.standing)
            self._read[project.root] = read_
            return read_

    def _stamp(self, project: Named, standing: Standing | None) -> tuple[Any, ...]:
        files = self.ports.files(standing) if standing is not None else (
            project.root / ".claude" / "invariant.yaml",)
        found = []
        for path in files:
            try:
                state = Path(path).stat()
                found.append((state.st_mtime_ns, state.st_size, state.st_ino))
            except OSError:
                found.append(None)
        return tuple(found)

    def _list(self, call: Call) -> Answer:
        projects = tuple(self.ports.projects())
        reads = {project.key: self._standing(project) for project in projects}
        buttons = tuple(contract.SettingsProject(
            p.key, p.name, p.tint, None if reads[p.key].standing is not None else UNREAD)
            for p in projects)
        asked, waits = self._waits()
        key = call.query.get("project") or (projects[0].key if projects else None)
        shown = next((p for p in projects if p.key == key), None)
        if shown is None:
            if key is None:
                return Data(contract.Settings(asked, (), None, LOCK, None, ()))
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        mine = reads[shown.key]
        if mine.standing is None:
            return Data(contract.Settings(asked, buttons, shown.key, LOCK, UNREAD, ()))
        others = [{row.key: row.says for row in reads[p.key].rows}
                  for p in projects if p.key != shown.key and reads[p.key].standing is not None]
        groups = tuple(group for group in (
            self._group(id_, title, mine.rows, others, call.device.id, shown, waits)
            for id_, title in settings.catalogue().groups.items()) if group.rows)
        return Data(contract.Settings(asked, buttons, shown.key, LOCK, None, groups))

    def _waits(self) -> tuple[str, frozenset[str]]:
        """The screen's first sentence, and which settings wait for the user."""
        try:
            waits = self.ports.waits()
        except (InvariantError, OSError, ValueError):
            return UNCHECKED, frozenset()
        return asked_words(waits), frozenset(one.key for one in waits)

    def _group(self, id_: str, title: str, readings: Sequence[Reading],
               others: Sequence[Mapping[str, str]], device: str, project: Named,
               waits: Collection[str]) -> contract.SettingsGroup:
        rows = [contract.SettingRow(
            f"door.{door.id}", door.name,
            self._count(door, device, project) or door.stands, None, door.lock, False, True,
            door.leads)
            for door in DOORS if door.group == id_]
        rows += [self._row(one, others, one.key in waits) for one in readings
                 if one.found.entry.group == id_ and one.key not in _AMONG_DOORS]
        behind = sum(1 for row in rows if not row.first)
        return contract.SettingsGroup(id_, title, f"{behind} more" if behind else None,
                                      tuple(rows))

    def _count(self, door: Door, device: str, project: Named) -> str | None:
        """How many there are of what a door is about, where that is known."""
        if door.id == "signers":
            return str(len(self.ports.signers()))
        return self.ports.door(door.id, device, project)

    @staticmethod
    def _row(one: Reading, others: Sequence[Mapping[str, str]], waits: bool
             ) -> contract.SettingRow:
        """``waits``: it is the user's call, so it never stands behind "more"."""
        entry, mac = one.found.entry, one.found.entry.on == "mac"
        said = None
        if not mac and others:
            shared = {other.get(one.key) for other in others}
            if len(shared) == 1 and (other := next(iter(shared))) not in (None, one.says):
                said = f"The other project{'s' if len(others) > 1 else ''}: {other}"
        return contract.SettingRow(
            one.key, one.title, one.says, said, entry.lock, mac, waits or one.found.first,  # type: ignore[arg-type]
            None)

    # -- one setting -------------------------------------------------------------------

    def _project(self, key: str) -> Named | None:
        return next((p for p in self.ports.projects() if p.key == key), None)

    def _one(self, call: Call) -> Answer:
        project = self._project(call.query.get("project", ""))
        if project is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        key = call.query.get("key", "")
        door = next((one for one in DOORS if f"door.{one.id}" == key and one.opens is None), None)
        if door is not None:
            return Data(self._door(door, call.device.id, project))
        found = settings.catalogue().find(key)
        if found is None or (found.entry.family and found.part is None):
            return Refused(HTTPStatus.NOT_FOUND, NO_SETTING)
        standing = self._standing(project).standing
        if standing is None:
            return Refused(HTTPStatus.CONFLICT, UNREAD)
        reading = standing.read(found.key)
        mac = found.entry.on == "mac"
        fixed = self._fixed(found, standing)
        facts = standing.facts
        value = reading.value
        if value is None and found.entry.shape == "list":
            value = known_unset(found, facts)
        by = "nothing" if fixed is not None else self._by(found, value, facts)
        count = len(self.ports.projects())
        place = self.ports.mac() if mac else self.ports.place(project.root)
        file = "~/.invariant/config.yaml" if mac else place.path.name
        technical = [Detail("Setting", found.key), Detail("File", file)]
        if found.entry.changed_by is not None:
            technical.append(Detail("At the Mac", found.entry.changed_by))
        return Data(contract.Setting(
            project=project.key, name=ON_THIS_MAC if mac else project.name, key=found.key,
            title=reading.title, says=found.says, value=reading.says,
            typed=None if value is None or fixed == ONLY_SHOWN else typed(found, value),
            by=by, choices=self._choices(found, reading, value, by, facts),
            unit=unit_words(found.entry) if by == "number" else None, source=reading.source,
            allowed=standing.allowed(reading, self._below(place, found)), fixed=fixed,
            everywhere=(None if mac or fixed is not None or count < 2
                        else f"Change it in {everywhere_words(count)}"),
            lock=found.entry.lock, technical=tuple(technical)))  # type: ignore[arg-type]

    def _door(self, door: Door, device: str, project: Named) -> contract.Setting:
        """A door's sheet. Its value is empty where the Mac gives no count, and it
        stands on no level a value could come from."""
        return contract.Setting(
            project=project.key, name=ON_THIS_MAC if door.mac else project.name,
            key=f"door.{door.id}", title=door.name, says=door.says,
            value=self._count(door, device, project) or "", typed=None, by="nothing", choices=(),
            unit=None, source="", allowed=None, fixed=door.how.format(name=project.name),
            everywhere=None, lock=door.lock, technical=door.lines)

    def _below(self, place: Place, found: Found) -> Any:
        """What would hold if the place did not set it, ``None`` if that cannot
        be told."""
        plan = self.ports.use.plan(Wanted(found.key, unset=True), [place])
        return plan.steps[0].becomes

    @staticmethod
    def _fixed(found: Found, standing: Standing) -> str | None:
        """Why it cannot be changed here, or ``None``."""
        entry = found.entry
        if not entry.settable:
            return ONLY_SHOWN
        if entry.changed_by is not None:
            return MOVED_BY_COMMAND
        if entry.moves:
            return MOVED_BY_HAND
        if entry.base == "enforcement.rules":
            return standing.manifest.floored().get(str(found.part))
        return None

    @staticmethod
    def _by(found: Found, value: Any, facts: Facts) -> str:
        entry = found.entry
        if entry.shape in ("choice", "switch"):
            return "choices"
        if entry.named and entry.shape == "text":
            return "choices"
        if entry.shape == "list":
            offered = [choice for choice, _ in _offered(found, facts)]
            return "several" if offered and all(one in offered for one in value or ()) else (
                "entries")
        if entry.shape == "mapping":
            return "mapping"
        return entry.shape

    @staticmethod
    def _choices(found: Found, reading: Reading, value: Any, by: str, facts: Facts
                 ) -> tuple[contract.SettingChoice, ...]:
        key, now = found.key, reading.value

        def one(says: str, choice: Any, send: str | None, holds: bool, becomes: Any
                ) -> contract.SettingChoice:
            return contract.SettingChoice(
                send, says, holds, not holds and settings.locked(key, now, becomes, facts))

        nothing = ()
        unset = found.entry.unset
        if unset is not None and found.entry.shape not in ("choice", "switch", "list", "mapping"):
            nothing = (one(settings.in_words(key, None, facts), None, None, now is None, None),)
        if by in ("number", "hours", "text"):
            return nothing
        if by == "choices":
            offered = _offered(found, facts)
            if now is not None and not any(settings.canonical(now) == settings.canonical(choice)
                                           for choice, _ in offered):
                offered = [*offered, (now, reading.says)]
            holding = known_unset(found, facts) if now is None and not nothing else now
            return (*nothing, *(one(says, choice, typed(found, choice),
                                    settings.canonical(choice) == settings.canonical(holding),
                                    choice)
                                for choice, says in offered))
        if by == "several":
            held = list(value or ())
            return tuple(
                contract.SettingChoice(str(choice), says, choice in held, settings.locked(
                    key, now, [x for x in held if x != choice] if choice in held
                    else [*held, choice], facts))
                for choice, says in _offered(found, facts))
        return ()

    # -- a change ------------------------------------------------------------------------

    def _plan(self, call: Call) -> Answer:
        asked: contract.Planning = call.request
        project = self._project(asked.project)
        if project is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        found = settings.catalogue().find(asked.key)
        if found is None or (found.entry.family and found.part is None):
            return Refused(HTTPStatus.NOT_FOUND, NO_SETTING)
        standing = self._standing(project).standing
        if standing is None:
            return Refused(HTTPStatus.CONFLICT, UNREAD)
        mac = found.entry.on == "mac"
        projects = [p for p in self.ports.projects() if asked.everywhere or p.key == project.key]
        where = "On this Mac" if mac else f"In {project.name}" if len(projects) == 1 else (
            f"In {everywhere_words(len(projects))}")
        unread: list[PlannedStep] = []
        places: list[Place] = []
        for one in [] if mac else projects:
            try:
                places.append(self.ports.place(one.root))
            except (InvariantError, OSError):
                unread.append(PlannedStep(one.name, UNREAD))
        if mac:
            places.append(self.ports.mac())
        try:
            wanted = self._wanted(asked, found, standing.facts, places)
        except NotAValue as exc:
            was = standing.read(asked.key).says
            return Data(Planned(None, str(exc), where, was, None, False, None, None, (), None))
        plan = self.ports.use.plan(wanted, places)
        if plan.refused is not None:
            return Data(Planned(None, plan.refused, where, plan.was_says, plan.becomes_says,
                                False, None, None, (), None))
        argv = self._argv(wanted, found, plan, None if mac else (
            projects if asked.everywhere else [project]), asked.everywhere, call.rp_id)
        turn = turn_of(call.device.id, plan.digest, self.ports.runs.begun(call.device.id),
                       self.secret)
        with self._lock:
            self._plans[turn] = (call.device.id, _About(plan, wanted, where, tuple(places), argv))
            while len(self._plans) > KEPT_PLANS:
                self._plans.pop(next(iter(self._plans)))
        steps = () if mac else (*(PlannedStep(s.name, s.left_out) for s in plan.steps), *unread)
        return Data(Planned(
            turn, None, where, plan.was_says, plan.becomes_says, plan.locked,
            (ALWAYS if found.entry.lock == "always" else LOOSER) if plan.locked else None,
            plan.warning, steps,
            self._offer(wanted, found, project, mac, asked.everywhere, call.rp_id)
            if plan.locked else None))

    def _wanted(self, asked: contract.Planning, found: Found, facts: Facts,
                places: Sequence[Place]) -> Wanted:
        """What is asked for. Nothing set is the value taken out; where one
        from below would show then, it is written down as nothing."""
        if asked.value is not None:
            return Wanted(asked.key, read(found, asked.value, facts))
        out = Wanted(asked.key, unset=True)
        steps = self.ports.use.plan(out, places).steps
        shows = any(step.becomes is not None for step in steps)
        return Wanted(asked.key, None) if shows else out

    def _argv(self, wanted: Wanted, found: Found, plan: Plan, projects: Sequence[Named] | None,
              everywhere: bool, rp_id: str | None) -> tuple[str, ...]:
        words = [*self.ports.command, "--json", "config", "set", wanted.key, *_value(wanted, found),
                 "--if-plan", plan.digest]
        if projects is not None:
            words += ["--all-projects"] if everywhere else ["--project", str(projects[0].root)]
        if plan.locked:
            words += ["--to", next((s.name for s in self._my_signers(rp_id)), "")]
        return tuple(words)

    def _my_signers(self, rp_id: str | None) -> list[Signer]:
        return [signer for signer in self.ports.signers() if signer.rp_id == rp_id]

    def _offer(self, wanted: Wanted, found: Found, project: Named, mac: bool, everywhere: bool,
               rp_id: str | None) -> SigningOffer:
        why = self._cannot_ask(rp_id)
        where = [] if mac else ["--all-projects"] if everywhere else ["--project",
                                                                      shlex.quote(project.name)]
        value = _value(wanted, found)
        line = " ".join(["invariant config set", wanted.key,
                         # Quoted so that no shell reads a word of it.
                         *map(shlex.quote, value),
                         *where, "--by <your name> --reason <why>"])
        return SigningOffer(why is None, why, line)

    def _cannot_ask(self, rp_id: str | None) -> str | None:
        """Why no passkey can be asked on this page, or ``None``."""
        if rp_id is None:
            return NO_SECURE
        return None if self._my_signers(rp_id) else NO_PASSKEY

    def _apply(self, call: Call) -> Answer:
        turn, device = call.request.turn, call.device.id
        run = self.ports.runs.find(turn, device)
        if run is not None:
            return Data(self._told(run, call.rp_id))
        with self._lock:
            whose, about = self._plans.get(turn, (None, None))
        if about is None or whose != device:
            return Refused(HTTPStatus.NOT_FOUND, NO_TURN)
        if about.plan.locked and (why := self._cannot_ask(call.rp_id)) is not None:
            return Refused(HTTPStatus.CONFLICT, why)
        try:
            if self.ports.use.plan(about.wanted, about.places).digest != about.plan.digest:
                return Refused(HTTPStatus.CONFLICT, MOVED_ON)
            run = self.ports.runs.begin(turn, device, about.argv, about)
        except (Busy, NotAllowed) as exc:
            return Refused(HTTPStatus.CONFLICT, str(exc))
        return Data(self._told(run, call.rp_id))

    def _change(self, call: Call) -> Answer:
        run = self.ports.runs.find(call.query.get("turn", ""), call.device.id)
        return Refused(HTTPStatus.NOT_FOUND, NO_TURN) if run is None else Data(self._told(run, call.rp_id))

    def _sign(self, call: Call) -> Answer:
        sent: contract.SettingSignature = call.request
        run = self.ports.runs.for_request(sent.request, call.device.id)
        if run is None:
            return Refused(HTTPStatus.CONFLICT, NO_REQUEST)
        why = self.ports.sign(sent, call.rp_id)
        if why is not None:
            return Refused(HTTPStatus.CONFLICT, why)
        return Data(self._told(run, call.rp_id))

    def _decline(self, call: Call) -> Answer:
        run = self.ports.runs.back(call.request.turn, call.device.id)
        return Refused(HTTPStatus.NOT_FOUND, NO_TURN) if run is None else Data(self._told(run, call.rp_id))

    # -- how it stands -------------------------------------------------------------------

    def _told(self, run: Run, rp_id: str | None) -> Change:
        about: _About = run.about
        if not run.over:
            request = self.ports.runs.asks(run)
            if request is not None:
                keys = {signer.key_id for signer in self._my_signers(rp_id)}
                return Change(run.turn, "asks", SettingAsk(
                    request.id, b64url(request.challenge()),
                    tuple(key for key in request.keys if key in keys), request.rp_id),
                    "It waits for your passkey.", None, ())
            signed = about.plan.locked and not self.ports.runs.signed(run)
            return Change(run.turn, "working", None, "Getting it ready to sign."
                          if signed else "Writing it down.", None, ())
        steps = tuple(ChangedStep(str(s.get("name")), bool(s.get("ok")), s.get("why"))
                      for s in run.said.get("steps") or () if "ok" in s)
        if run.said.get("written"):
            changed = [step.name for step in steps if step.ok]
            return Change(
                run.turn, "done", None, f"Changed to {about.plan.becomes_says}.",
                f"{self._where(changed, len(steps), about)}, from the next task on.", steps)
        said = {"declined": WENT_BACK, "late": TOO_LATE}.get(run.dropped or "")
        if said is None:
            why = next((step.why for step in steps if step.why), None) or run.said.get("refused")
            said = str(why) if why else FAILED
            said = said if said.endswith((".", "!", "?")) else f"{said}."
        return Change(run.turn, "not_done", None, said, None, steps)

    @staticmethod
    def _where(changed: Sequence[str], count: int, about: _About) -> str:
        if about.where == "On this Mac" or len(changed) == count:
            return about.where
        return "In " + (" and ".join([", ".join(changed[:-1]), changed[-1]])
                        if len(changed) > 1 else changed[0])


def _offered(found: Found, facts: Facts) -> list[tuple[Any, str]]:
    """The values that can be picked, each in words: the setting's choices, or
    the host's names it takes. A model that is never used is not offered where
    one is picked to work with."""
    entry = found.entry
    if entry.choices:
        return [(choice.value, choice.says) for choice in entry.choices]
    if not entry.named:
        return []
    names = facts.efforts if entry.ladder == "efforts" else facts.models
    if entry.key == "agents.local":
        return []
    if entry.ladder == "models":
        names = [name for name in names if not any(
            one.casefold() in name.casefold() for one in facts.forbidden)]
    return [(name, settings.in_words(found.key, [name] if entry.shape == "list" else name, facts))
            for name in names]


def _value(wanted: Wanted, found: Found) -> list[str]:
    """The value as the command takes it."""
    return as_typed(found, wanted.value, unset=wanted.unset)

