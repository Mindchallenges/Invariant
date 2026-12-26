"""The settings of every project and of this Mac, for the app (ADR-045 I17, I18),
and the entry of their feature (I18B).

The engine's half of the feature ``oracle-settings``. How a setting reads,
which way is looser and what a change would do is asked of the engine
(``core/settings``, ``domains/settings``); this words it for boards 5 to 8 and
begins the one command that writes. It writes nothing itself.

**Every project is resolved once for all its rows** and kept until one of its
files changes. One that cannot be read says so on its own button, and the
others are shown.

**How a change goes on** once it is planned is no setting's own: the turn it is
given and what follows it are ``oracle/signedruns``'. The feature's
other subjects are ``oracle/taskmodel``'s, ``oracle/ownalerts``', ``oracle/rulebook``'s
and ``oracle/phones``'; this hands them in with its own.

**A row that is no setting leads to its own screen** (:data:`DOORS`). Its sheet stays for
an app built without that screen: what it is, that it is done at the Mac, and the lines
to run there.
"""

from __future__ import annotations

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
from ..core.signing import Signer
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
    ChangedStep,
    Detail,
    Opens,
    Planned,
    PlannedStep,
    SigningOffer,
)
from .ownalerts import AlertDesk, OwnAlerts
from .phones import LINES as DEVICE_LINES
from .phones import SCREEN as DEVICES
from .phones import DeviceDesk, Phones
from .reads import Project, Task
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup
from .rulebook import ADD, RULE, RULES, SHOW, WHO, Rulebooks, RuleDesk
from .settingturns import ASKED, FOLLOWED, NO_PROJECT
from .signedruns import Offered, SignedRuns, Told, Turns
from .slots import Contribution
from .taskmodel import SCREEN as TASK_MODEL
from .taskmodel import EntryDesk, TaskModels

#: The feature's id, in the app and here, and its first screen there.
FEATURE = "oracle-settings"
SCREEN = "settings"

#: The most a plan may be, since a value can be a command or a mapping.
PLAN_CAP = 16 * 1024

UNCHECKED = ("Your call: your own settings on this Mac cannot be checked, so nothing starts by "
             "itself. Look at it on the Mac.")
UNTIL = "Until you do, nothing starts by itself."
#: How many settings that wait are named, before the rest is counted.
NAMED = 3
LOCK = "A lock means: making it safer is free, making it looser asks for your passkey."
LOOSER = "This makes it looser, so it needs your passkey."
ALWAYS = "Every change here needs your passkey."
UNREAD = "Its settings cannot be read. Look at it on the Mac."
NO_SETTING = "There is no such setting."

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
    """A row of the screen that has no setting's sheet (I18): what it is about has a
    place of its own in the app.

    ``says`` is what it is and ``how`` what to do about it, in which "{name}" is
    the project's. ``lines`` are what is run at the Mac, each with what it does;
    in angle brackets stands what the reader fills in. ``stands`` is said beside
    the name where the Mac gives no count. ``screen`` is the app's own screen: the
    row leads there, for the project it is a row of unless it is the Mac's, and its
    sheet stays for an app built without it. ``sheet`` is false where the app draws one
    of its own, over routes of its own. ``mac`` marks what is the Mac's own and no
    project's.
    """

    id: str
    group: str
    name: str
    lock: Lock
    says: str = ""
    how: str = ""
    lines: tuple[Detail, ...] = ()
    stands: str | None = None
    screen: str | None = None
    sheet: bool = True
    mac: bool = False

    def leads(self, project: str) -> Opens | None:
        """What a tap on its row opens, else its sheet."""
        return None if self.screen is None else Opens(
            "screen", self.screen, {} if self.mac else {"project": project})


_IN_ITS_FOLDER = ("It is done at the Mac, in the folder of {name}. Fill in what stands in angle "
                  "brackets. It asks you once more before anything changes.")

_UNREAD_THERE = "Cannot be read"

#: The rows without a setting's sheet, in the order they stand before their
#: group's own. Declared rows, so no pattern.
DOORS = (
    Door("rules", "rules", "House rules in force", "none",
         "What every change in this project is held to.",
         "They are read at the Mac, in the folder of {name}.", (SHOW,), stands=_UNREAD_THERE,
         screen=RULES),
    Door("rule", "rules", "Add, loosen or retire a house rule", "always",
         "What every change in this project is held to, made stricter or looser.",
         _IN_ITS_FOLDER,
         (ADD,
          Detail("Let a rule only warn",
                 f"invariant guidelines loosen <rule> --level warn {WHO}"),
          Detail("Retire a rule for good", f"invariant guidelines retire <rule> {WHO}")),
         screen=RULES),
    Door("pass", "rules", "Allow a pass", "always",
         "One file that a house rule does not hold for, until somebody takes the pass out.",
         _IN_ITS_FOLDER,
         (Detail("Give a file a pass", f"invariant guidelines except <rule> <file> {WHO}"),),
         screen=RULES),
    Door("alerts", "phones", "Alerts on this device", "free",
         stands=_UNREAD_THERE, sheet=False, mac=True),
    Door("devices", "phones", "Trusted devices", "always",
         "Which devices may open Oracle.",
         "A device is trusted or removed at the Mac. One you remove is out at once.",
         DEVICE_LINES, stands=_UNREAD_THERE, screen=DEVICES, mac=True),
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
    #: The task a stop's key names, however it stands: ``Reads.entry_of`` over a fresh read.
    entry_of: Callable[[str], tuple[Project, Task] | None]
    #: What is asked about a waiting task beside that, about one device's alerts, about a
    #: project's house rules and about the trusted devices.
    entries: EntryDesk
    alerts: AlertDesk
    rules: RuleDesk
    phones: DeviceDesk
    #: How many tasks are under way in the project of this key, ``None`` where nobody can
    #: tell.
    under_way: Callable[[str], int | None]
    #: What a door says beside its name, for one device and project.
    door: Callable[[str, str, Named], str | None] = lambda door, device, project: None
    #: What in the user's own file is looser than they allowed, which holds every
    #: start until they act.
    waits: Callable[[], Sequence[Unaccepted]] = tuple


@dataclass(frozen=True)
class _About:
    """A planned setting, for what is said of it later."""

    plan: Plan
    wanted: Wanted
    where: str
    places: tuple[Place, ...]


@dataclass
class _Read:
    """One project as it was read, and the state of its files then."""

    stamp: tuple[Any, ...]
    standing: Standing | None
    rows: tuple[Reading, ...] = ()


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
    _read: dict[Path, _Read] = field(default_factory=dict)
    _lock: threading.RLock = field(default_factory=threading.RLock)

    def __post_init__(self) -> None:
        #: What follows any plan of the feature, not only a setting's.
        self.turns = Turns(self.ports.runs, self.ports.signers, self.ports.sign, FOLLOWED)
        self.tasks = TaskModels(self.ports.entries, self.ports.entry_of, self._root_of,
                                self.turns, self.ports.command)
        self.alerts = OwnAlerts(self.ports.alerts)
        self.rules = Rulebooks(self.ports.rules, self.ports.projects, self.ports.signers,
                               self.ports.under_way, self.turns, self.ports.command)
        self.phones = Phones(self.ports.phones, self.ports.signers, self.turns,
                             self.ports.command)
        #: The doors the feature itself knows more of than its composition root.
        self._stands: Mapping[str, Callable[[str], str | None]] = {
            "alerts": self.alerts.row, "signers": lambda device: str(len(self.ports.signers()))}

    def contribution(self) -> Contribution:
        """The feature as the host is handed it."""
        return Contribution(FEATURE, routes=self.routes(),
                            screens=(SCREEN, TASK_MODEL, DEVICES, RULES, RULE),
                            actions=self.tasks.actions)

    def routes(self) -> RouteGroup:
        return RouteGroup(contract.FEATURE.id, (
            Endpoint(contract.GET_SETTINGS, self._list, packs=True),
            Endpoint(contract.GET_SETTING, self._one),
            Endpoint(contract.POST_PLAN, self._plan, cap=PLAN_CAP),
            *self.turns.endpoints(), *self.tasks.endpoints(), *self.alerts.endpoints(),
            *self.rules.endpoints(), *self.phones.endpoints(),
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
            door.leads(project.key))
            for door in DOORS if door.group == id_]
        rows += [self._row(one, others, one.key in waits) for one in readings
                 if one.found.entry.group == id_ and one.key not in _AMONG_DOORS]
        behind = sum(1 for row in rows if not row.first)
        return contract.SettingsGroup(id_, title, f"{behind} more" if behind else None,
                                      tuple(rows))

    def _count(self, door: Door, device: str, project: Named) -> str | None:
        """How many there are of what a door is about, or how it stands, where that is
        known."""
        own = self._stands.get(door.id)
        return self.ports.door(door.id, device, project) if own is None else own(device)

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

    def _root_of(self, key: str) -> Path | None:
        project = self._project(key)
        return project.root if project is not None else None

    def _one(self, call: Call) -> Answer:
        project = self._project(call.query.get("project", ""))
        if project is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        key = call.query.get("key", "")
        door = next((one for one in DOORS if f"door.{one.id}" == key and one.sheet), None)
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
        about = _About(plan, wanted, where, tuple(places))
        turn = self.turns.offer(call.device.id, plan.digest, Offered(
            argv, plan.locked, "setting", moved=lambda: self._moved(about),
            done=lambda said: _done(said, about), failed=_failed))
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
            words += ["--to", self.turns.signer(rp_id)]
        return tuple(words)

    def _offer(self, wanted: Wanted, found: Found, project: Named, mac: bool, everywhere: bool,
               rp_id: str | None) -> SigningOffer:
        where = [] if mac else ["--all-projects"] if everywhere else ["--project",
                                                                      shlex.quote(project.name)]
        value = _value(wanted, found)
        line = " ".join(["invariant config set", wanted.key,
                         # Quoted so that no shell reads a word of it.
                         *map(shlex.quote, value),
                         *where, "--by <your name> --reason <why>"])
        return self.turns.signing(rp_id, line)

    def _moved(self, about: _About) -> str | None:
        """Why the plan is not what was shown any more, or ``None``."""
        try:
            now = self.ports.use.plan(about.wanted, about.places)
        except NotAllowed as exc:
            return str(exc)
        return None if now.digest == about.plan.digest else MOVED_ON


# -- how a change ended ----------------------------------------------------------------


def _steps(said: Mapping[str, Any]) -> tuple[ChangedStep, ...]:
    return tuple(ChangedStep(str(s.get("name")), bool(s.get("ok")), s.get("why"))
                 for s in said.get("steps") or () if "ok" in s)


def _done(said: Mapping[str, Any], about: _About) -> Told:
    steps = _steps(said)
    changed = [step.name for step in steps if step.ok]
    return Told(f"Changed to {about.plan.becomes_says}.",
                f"{_where(changed, len(steps), about)}, from the next task on.", steps)


def _failed(said: Mapping[str, Any]) -> Told:
    steps = _steps(said)
    why = next((step.why for step in steps if step.why), None) or said.get("refused")
    return Told(str(why) if why else "", None, steps)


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

