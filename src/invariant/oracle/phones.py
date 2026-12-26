"""The trusted devices, for the app (ADR-045 I19, I19B).

Part of the feature ``oracle-settings``. Who is trusted, what was always allowed from a
device and how a code stands is asked of :class:`DeviceDesk`, which gives facts; the words
are here. One more and one less go the settings' own way (``oracle/settingturns``), by the
commands ``invariant oracle web`` has. How this device's alerts stand is
``oracle/ownalerts``' to say.

**The link and the code are in the answer of the run that made them** and are kept by
nothing here: they are read out of it for the device that began it, and only while they
work.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable, Mapping, Sequence
from http import HTTPStatus
from typing import Any, Literal, Protocol

from ..core.errors import InvariantError
from ..core.signing import Signer
from ..domains.settingread import day_words
from .contract import devices as contract
from .contract.shared import Detail, Opens, Planned
from .routes import Answer, Call, Data, Endpoint, Refused
from .settingturns import ASKED
from .signedruns import Offered, Told, Turns

#: The app's screen for them, and the one of who can sign, which is another feature's.
SCREEN = "devices"
SIGNERS = "signers"
#: What its runs are called in the audit.
NAMED = "device"

#: What is run at the Mac, each with what it does.
LINES = (
    Detail("Show the trusted devices", "invariant oracle web devices"),
    Detail("Trust another device", "invariant oracle web pair"),
    Detail("Remove a device", "invariant oracle web revoke <its number in the list>"))
_TECHNICAL = (
    *LINES,
    Detail("Show the permissions", "invariant oracle web rules"),
    Detail("Take a permission back", "invariant oracle web rules remove <its number in the list>"),
    Detail("Show who can sign", "invariant guidelines signer list"))

ON_THIS_MAC = "On this Mac"
UNREAD = ("Which devices are trusted cannot be read now. Look at it on the Mac. Until then none can "
          "be added or removed here.")
NOT_TRUSTED = "This device is not trusted any more."

LISTED = "What was allowed at the Mac is not listed here. Left alone, each permission stays."
NONE_GIVEN = "None was given from a device. What was allowed at the Mac is not listed here."
NOT_LISTED = "They cannot be read now. Look at them on the Mac."
#: What stays of a device that is removed, where nobody can tell what it gave.
SOMETHING_STAYS = "What it was always allowed stays."
NOBODY_SIGNS = "Nobody can sign yet."

LETS_IN = "It lets one more device in, so it needs your passkey."
CAREFUL = "That device can then read every project and talk to its agents."
BECOMES_MORE = "One more is, as soon as it uses the code. The code works once, for five minutes."
CODE_THERE = "The code is there."
CODE_WORKS = "It works once, for five minutes."
NO_CODE = "No code was made, and no device is trusted. Try again, or make one at the Mac."
#: Why no code was made, by what the command says stood in its way.
_BLOCKED = {"no-address": (
    "This Mac has no address in your private network now, so no other device could open Oracle. "
    "Connect it, then try again.")}

NOT_YET = "The code is not made yet."
OPEN_THERE = ("On the other device, open this link, or type the code where Oracle asks for it. The "
              "device must be in your own private network.")
#: Not that no device was added: one that used it may be out again.
ENDED = "The code has ended. No device can use it any more."
LOST = ("This code cannot be shown any more. If nobody used it, it ends by itself within five "
        "minutes.")

SEES_NOTHING = "It is out, and sees nothing any more."
NOT_REMOVED = ("It could not be removed, so it still sees Oracle. Try again, or remove it at the "
               "Mac.")

NONE_READ = "What was always allowed cannot be read now. Look at it on the Mac."
NO_PERMISSION = "This permission is not there any more. The agent asks you already."
OPEN_FOR_LONG = "This was open for a while. Nothing was removed. Look again."
NOT_TAKEN_OUT = ("It could not be taken out, so the agent goes on using it. Take it out at the "
                 "Mac.")

#: How long after it was noted a device is still "here a moment ago": the Mac notes it every
#: ten minutes at most.
MOMENT = 15 * 60
#: How many letters stand before the dash of a code.
_HALF = 5

#: What became of taking a permission back: it is out; it was not there any more; the
#: nonce is not good any more, and nothing was done; the Mac could not take it out.
TakenBack = Literal["removed", "gone", "old", "failed"]


# -- what is asked of the Mac ---------------------------------------------------------


class KnownDevice(Protocol):
    """One trusted device (``patterns.rst#domain.value-object``). ``paired`` is when it was
    trusted, "2026-12-02T08:00:00+00:00", and ``seen`` when it was last here, in seconds
    since 1970, or ``None`` where that was never noted."""

    @property
    def id(self) -> str: ...

    @property
    def name(self) -> str: ...

    @property
    def paired(self) -> str: ...

    @property
    def seen(self) -> float | None: ...


class Permission(Protocol):
    """One line that was always allowed from a device (``patterns.rst#domain.value-object``).
    ``rule`` is the exact line, ``device`` the id of the one it was allowed from, which may
    not be trusted any more, and ``at`` when, as ``KnownDevice.paired`` is written."""

    @property
    def id(self) -> str: ...

    @property
    def rule(self) -> str: ...

    @property
    def project(self) -> str: ...

    @property
    def device(self) -> str: ...

    @property
    def device_name(self) -> str: ...

    @property
    def at(self) -> str: ...


class DeviceDesk(Protocol):
    """What is asked of this Mac about the trusted devices: an Adapter's port
    (``patterns.rst#gof.adapter``) that ``cli/device_wiring`` fills. A store that cannot be
    read raises :class:`~invariant.core.errors.InvariantError`, whose text is not for a
    person. ``pairing`` is the id of a code, as the command that made it answers it, and
    never the code."""

    def devices(self) -> Sequence[KnownDevice]:
        """Every trusted device, in the order they were trusted."""

    def permissions(self) -> Sequence[Permission]:
        """Every line that was always allowed from one, in the order they were."""

    def nonce(self, device: KnownDevice) -> str:
        """What lets ``device`` take one permission back, once, within two minutes. The one
        it was given before is good no more."""

    def take_back(self, device: KnownDevice, permission: str, nonce: str) -> TakenBack:
        """Take a permission back for ``device``, which uses its nonce up."""

    def trusted_with(self, pairing: str) -> KnownDevice | None:
        """The device that used this code, while it is trusted."""

    def is_open(self, pairing: str) -> bool:
        """Whether a device can still use this code."""

    def stop(self, pairing: str) -> None:
        """End this code and no other. One that is over already is no mistake."""


class Phones:
    """The trusted devices, one more, one less, and what was always allowed from one.

    ``signers`` are the registered ones. ``command`` is how ``invariant`` is started,
    before its own arguments.
    """

    def __init__(self, desk: DeviceDesk, signers: Callable[[], Sequence[Signer]], turns: Turns,
                 command: Sequence[str]) -> None:
        self._desk = desk
        self._signers = signers
        self._turns = turns
        self._command = tuple(command)

    def endpoints(self) -> tuple[Endpoint, ...]:
        return tuple(Endpoint(route, self._read(answer)) for route, answer in (
            (contract.GET_DEVICES, self._list),
            (contract.POST_DEVICE_PLAN, self._plan),
            (contract.GET_DEVICE_CODE, self._code),
            (contract.POST_DEVICE_CODE_STOP, self._stop),
            (contract.GET_PERMISSION, self._ask),
            (contract.POST_PERMISSION_REMOVE, self._take_back)))

    @staticmethod
    def _read(answer: Callable[[Call], Answer]) -> Callable[[Call], Answer]:
        """The answer, or that what the Mac keeps of them cannot be read."""
        def read(call: Call) -> Answer:
            try:
                return answer(call)
            except (InvariantError, OSError):
                return Refused(HTTPStatus.CONFLICT, UNREAD)
        return read

    # -- the list ------------------------------------------------------------------------

    def _list(self, call: Call) -> Answer:
        return Data(self._devices(call))

    def _devices(self, call: Call) -> contract.Devices:
        now = call.clock()
        given = self._given()
        known = sorted(self._desk.devices(), key=lambda one: one.id != call.device.id)
        return contract.Devices(
            asked=ASKED,
            devices=tuple(contract.TrustedDevice(
                one.id, one.name, one.id == call.device.id,
                _stands(one, one.id == call.device.id, now),
                _leaves(one, one.id == call.device.id, given))
                for one in known),
            permissions=None if given is None else tuple(
                _permission(one, now) for one in reversed(given)),
            unlisted=NOT_LISTED if given is None else LISTED if given else NONE_GIVEN,
            signing=who_signs([signer.name for signer in self._signers()]),
            signers=Opens("screen", SIGNERS, {}), technical=_TECHNICAL)

    def _given(self) -> Sequence[Permission] | None:
        """What was always allowed from one, or ``None`` where that cannot be read."""
        try:
            return self._desk.permissions()
        except (InvariantError, OSError):
            return None

    def _device(self, id_: str | None) -> KnownDevice | None:
        return next((one for one in self._desk.devices() if one.id == id_), None)

    # -- one more, one less -----------------------------------------------------------------

    def _plan(self, call: Call) -> Answer:
        asked: contract.DevicePlanning = call.request
        return {"trust": self._one_more, "remove": self._one_less}[asked.act](call)

    def _one_more(self, call: Call) -> Answer:
        count = len(self._desk.devices())
        turn = self._turns.offer(call.device.id, repr(("device-trust",)), Offered(
            (*self._command, "--json", "oracle", "web", "pair", "--to",
             self._turns.signer(call.rp_id)), True, NAMED, moved=lambda: None,
            done=lambda said: Told(CODE_THERE, CODE_WORKS),
            failed=lambda said: Told(_BLOCKED.get(str(said.get("blocked")), NO_CODE))))
        return Data(Planned(
            turn, None, ON_THIS_MAC, f"{_some(count, 'device')} {_are(count)} trusted.",
            BECOMES_MORE, True, LETS_IN, CAREFUL, (),
            self._turns.signing(call.rp_id, "invariant oracle web pair")))

    def _one_less(self, call: Call) -> Answer:
        gone = self._device(call.request.device)
        if gone is None:
            return Refused(HTTPStatus.NOT_FOUND, NOT_TRUSTED)

        def moved() -> str | None:
            try:
                return None if self._device(gone.id) is not None else NOT_TRUSTED
            except (InvariantError, OSError):
                return UNREAD

        turn = self._turns.offer(call.device.id, repr(("device-removal", gone.id)), Offered(
            (*self._command, "--json", "oracle", "web", "revoke", "--", gone.id), False, NAMED,
            moved=moved,
            done=lambda said: Told(f"“{gone.name}” is out. It sees nothing any more."),
            failed=lambda said: Told(NOT_TRUSTED if moved() == NOT_TRUSTED else NOT_REMOVED)))
        return Data(Planned(turn, None, ON_THIS_MAC, f"“{gone.name}” is trusted.", SEES_NOTHING,
                            False, None, None, (), None))

    # -- the code for a new one ----------------------------------------------------------------

    def _code(self, call: Call) -> Answer:
        said = self._made(call.query.get("turn", ""), call)
        return said if isinstance(said, Refused) else Data(self._stands_now(said, call.clock()))

    def _stop(self, call: Call) -> Answer:
        """End the code, then look: it may have been used a moment before."""
        said = self._made(call.request.turn, call)
        if isinstance(said, Refused):
            return said
        self._desk.stop(str(said["id"]))
        used = self._desk.trusted_with(str(said["id"]))
        return Data(contract.DeviceCode("over", None, None, None, ENDED) if used is None else (
            contract.DeviceCode("used", None, None, None, (
                f"It was used already: “{used.name}” is trusted now. If that is not yours, remove "
                "it in the list."))))

    def _made(self, turn: str, call: Call) -> Mapping[str, Any] | Refused:
        """What the run of this turn answered, where it made a code for this device."""
        run = self._turns.run_of(turn, call.device.id)
        if run is None or run.named != NAMED:
            return Refused(HTTPStatus.NOT_FOUND, LOST)
        if not run.over:
            return Refused(HTTPStatus.CONFLICT, NOT_YET)
        if not run.said.get("written"):
            return Refused(HTTPStatus.CONFLICT, NO_CODE)
        return run.said if run.said.get("code") else Refused(HTTPStatus.NOT_FOUND, LOST)

    def _stands_now(self, said: Mapping[str, Any], now: float) -> contract.DeviceCode:
        """How a code stands: used, over, or open with what a new device needs."""
        pairing = str(said["id"])
        used = self._desk.trusted_with(pairing)
        if used is not None:
            return contract.DeviceCode("used", None, None, None,
                                       f"“{used.name}” is trusted now. It sees every project.")
        ends = float(said["expires"])
        if now >= ends or not self._desk.is_open(pairing):
            return contract.DeviceCode("over", None, None, None, ENDED)
        code = str(said["code"])
        return contract.DeviceCode(
            "open", next(iter(said.get("links") or ()), None), f"{code[:_HALF]}-{code[_HALF:]}",
            ends, OPEN_THERE)

    # -- a permission ------------------------------------------------------------------------------

    def _ask(self, call: Call) -> Answer:
        given = self._given()
        if given is None:
            return Refused(HTTPStatus.CONFLICT, NONE_READ)
        found = next((one for one in given if one.id == call.query.get("id")), None)
        if found is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_PERMISSION)
        return Data(contract.PermissionAsked(_permission(found, call.clock()),
                                             self._desk.nonce(call.device)))

    def _take_back(self, call: Call) -> Answer:
        sent: contract.PermissionBack = call.request
        try:
            became = self._desk.take_back(call.device, sent.id, sent.nonce)
        except (InvariantError, OSError):
            became = "failed"
        return _REFUSED.get(became) or self._list(call)


#: What is answered where a permission was not taken back by this.
_REFUSED: Mapping[TakenBack, Refused] = {
    "gone": Refused(HTTPStatus.NOT_FOUND, NO_PERMISSION),
    "old": Refused(HTTPStatus.CONFLICT, OPEN_FOR_LONG),
    "failed": Refused(HTTPStatus.CONFLICT, NOT_TAKEN_OUT)}


# -- in words --------------------------------------------------------------------------------------


def _some(count: int, one: str) -> str:
    return f"{count} {one}{'' if count == 1 else 's'}"


def _are(count: int) -> str:
    return "is" if count == 1 else "are"


def _day(at: float) -> datetime.date:
    return datetime.datetime.fromtimestamp(at).astimezone().date()


def _when(day: datetime.date, today: datetime.date) -> str:
    """ "today", "yesterday", "on 2 December"."""
    near = {0: "today", 1: "yesterday"}.get((today - day).days)
    return near or f"on {day_words(day, today)}"


def _on(written: str) -> datetime.date | None:
    """The day of a time as the Mac keeps it, or ``None`` where that is none."""
    try:
        return datetime.datetime.fromisoformat(written).astimezone().date()
    except ValueError:
        return None


def _stands(one: KnownDevice, here: bool, now: float) -> str:
    """When a device was last here, and since when it is trusted."""
    today, since = _day(now), _on(one.paired)
    if here:
        seen = "In your hand now."
    elif one.seen is None:
        seen = None
    elif now - one.seen < MOMENT:
        seen = "Here a moment ago."
    else:
        seen = f"Last here {_when(_day(one.seen), today)}."
    trusted = f"Trusted since {day_words(since, today)}." if since is not None else "It is trusted."
    return " ".join(filter(None, (seen, trusted)))


def _leaves(one: KnownDevice, here: bool, given: Sequence[Permission] | None) -> str | None:
    """What stays of a device once it is removed. The one in the hand shows no list then."""
    if given is None:
        return SOMETHING_STAYS
    count = sum(each.device == one.id for each in given)
    if not count:
        return None
    stays, them = ("stays", "it") if count == 1 else ("stay", "them")
    how = (f"If you do not want that, remove {them} in the list first." if here
           else f"You can remove {them} in the list.")
    return f"The {_some(count, 'permission')} it gave {stays}. {how}"


def _permission(one: Permission, now: float) -> contract.StandingPermission:
    on = _on(one.at)
    when = f", {_when(on, _day(now))}" if on is not None else ""
    return contract.StandingPermission(
        one.id, one.rule, one.project, f"In {one.project}, from {one.device_name}{when}.")


def who_signs(names: Sequence[str]) -> str:
    """Who can sign, by their passkeys, which are what the Mac counts."""
    if not names:
        return NOBODY_SIGNS
    count, whose = _some(len(names), "passkey"), sorted(set(names), key=names.index)
    if len(whose) == 1:
        all_of = {1: "", 2: "both "}.get(len(names), "all ")
        return f"{count}, {all_of}{whose[0]}’s."
    return f"{count}, of {', '.join(whose[:-1])} and {whose[-1]}."
