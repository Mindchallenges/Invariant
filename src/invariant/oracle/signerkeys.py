"""Who can sign, for the app: the passkeys, what waits for a yes, and removing one
(ADR-045 I13, I19).

A passkey is the user's word, so nothing here decides about one: making and
approving are the page's own desk's (:class:`KeyDesk`), which checks each, and
removing is a command that another passkey signs, begun as a signed run
(``oracle/signedruns``). What this module adds is what a person can tell them
apart by. The Mac keeps a signer's name and a key's id and no more; the devices
that made or signed with a key are remembered with the device
(:class:`KeyBook`), so a key nobody has used since says only when it was added.

**A key's id is under Technical details and nowhere else.** The app sends it
back to name the key it means.
"""

from __future__ import annotations

import secrets
import threading
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any, Protocol

from ..core.errors import InvariantError
from ..core.signing import Signer, b64url
from .contract import signing as contract
from .contract.shared import Change, Detail, SettingAsk
from .routes import Answer, Call, Data, Endpoint, Refused
from .signedruns import Busy, Run, SignedRuns
from .signoffwords import day

NO_SECURE = "This page has no secure connection, so it cannot ask for your passkey."
NONE_MADE_HERE = "This page has no secure connection, so no passkey can be made here."
MISFIT = "This passkey did not fit. Nothing was signed. Try again."
NAME_IT = "Type your name, in at most 64 letters."
NOT_MADE = "No passkey was made. Try again."
NOT_WAITING = "This passkey does not wait for a yes any more."
AT_THE_MAC = "It can only be approved at the Mac now."
GONE = "This passkey is not here any more."
THE_LAST = ("This is the last passkey that can sign here. Without one nothing could be signed, so "
            "it is removed at the Mac alone.")
NO_TURN = "This change is not known any more. Nothing was changed."
NO_REQUEST = "Nothing waits for this passkey any more. Nothing was changed."
WENT_BACK = "You went back. Nothing was changed."
TOO_LATE = "Nobody signed in time. Nothing was changed."
FAILED = "It could not be removed. Look at it on the Mac."

_QUIET = "No calls for you here, and nothing changes by itself."
_NOBODY = "No device can sign yet. Make a passkey on this one to begin."
_ELSE = "Everything else here stays as it is until you change it."


class Kept(Protocol):
    """The passkeys that wait for a yes, as the signing home keeps them: a
    Repository's port (``patterns.rst#enterprise.repository``)."""

    def registrations(self) -> list[dict[str, Any]]: ...

    def registration(self, pending_id: str) -> dict[str, Any] | None: ...


class KeyDesk(Protocol):
    """What is asked of the page's signing about passkeys: an Adapter's port
    (``patterns.rst#gof.adapter``). Each answer is a status and a body."""

    @property
    def desk(self) -> Kept: ...

    @property
    def signers(self) -> Callable[[], Sequence[Signer]]: ...

    def view(self, rp_id: str | None) -> Mapping[str, Any]: ...

    def options(self, rp_id: str) -> tuple[int, Mapping[str, Any]]: ...

    def register(self, sent: Mapping[str, Any], rp_id: str) -> tuple[int, Mapping[str, Any]]: ...

    def approve(self, sent: Mapping[str, Any], rp_id: str, device: Any
                ) -> tuple[int, Mapping[str, Any]]: ...

    def sign(self, sent: Mapping[str, Any], rp_id: str) -> tuple[int, Mapping[str, Any]]: ...


class KeyBook(Protocol):
    """Which device has which passkey: an Adapter's port
    (``patterns.rst#gof.adapter``) over the paired devices. Each of ``devices``
    has an ``id``, a ``name`` and its ``keys``, each with ``id`` and ``used``."""

    def devices(self) -> Sequence[Any]: ...

    def keep_key(self, device_id: str, key_id: str, used: float | None) -> None: ...


def assertion(sent: contract.Signature) -> dict[str, str]:
    """What the passkey gave, as the desk takes it."""
    return {"key_id": sent.key_id, "authenticator_data": sent.authenticator_data,
            "client_data_json": sent.client_data_json, "signature": sent.signature}


def _at_the_mac(key_id: str) -> str:
    """The line that removes a passkey, which names its id. An id may begin with a stroke, so what
    comes after the two is no option."""
    return f"invariant guidelines signer revoke -- {key_id}"


@dataclass
class SignerKeys:
    """Board 20 and its routes. ``refuse`` drops a waiting passkey for a device
    and says whether it was there; ``command`` is how ``invariant`` is started,
    before its own arguments."""

    desk: KeyDesk
    book: KeyBook
    runs: SignedRuns
    refuse: Callable[[str, Any], bool]
    command: Sequence[str]

    def __post_init__(self) -> None:
        self._lock = threading.Lock()
        #: The removal each device began last: which key, and its turn.
        self._begun: dict[str, tuple[str, str]] = {}

    def endpoints(self) -> tuple[Endpoint, ...]:
        return (
            Endpoint(contract.GET_SIGNERS, self._list),
            Endpoint(contract.POST_BEGIN, self._begin),
            Endpoint(contract.POST_ADD, self._add),
            Endpoint(contract.POST_APPROVE, self._approve),
            Endpoint(contract.POST_REFUSE, self._refuse),
            Endpoint(contract.POST_REMOVE, self._remove),
            Endpoint(contract.GET_REMOVAL, self._removal),
            Endpoint(contract.POST_REMOVAL_SIGN, self._sign_removal),
            Endpoint(contract.POST_REMOVAL_STOP, self._stop_removal),
        )

    def note(self, call: Call, key_id: str, *, signed: bool = True) -> None:
        """Remember that this device has the key. What it was for is done, so a
        store that cannot be written costs nothing but the name."""
        try:
            self.book.keep_key(call.device.id, key_id, call.clock() if signed else None)
        except InvariantError:
            return

    def can_wait(self) -> Iterable[tuple[str, str, float]]:
        """Each waiting passkey some device of the user's could say yes to: its id,
        the name it signs with, and since when."""
        for entry in self.desk.desk.registrations():
            if self._asks(entry, entry.get("rp_id")) is not None:
                yield entry["id"], str(entry.get("name") or ""), float(entry.get("created") or 0)

    # -- the list ------------------------------------------------------------------------

    def _list(self, call: Call) -> Answer:
        return Data(self._signers(call))

    def _signers(self, call: Call) -> contract.Signers:
        signers, devices = list(self.desk.signers()), list(self.book.devices())
        holding = {s.key_id: [(d, k) for d in devices for k in d.keys if k.id == s.key_id]
                   for s in signers}
        now = call.clock()
        keys = tuple(contract.SigningKey(
            signer=s.key_id, name=s.name, devices=tuple(d.name for d, _ in holding[s.key_id]),
            here=any(d.id == call.device.id for d, _ in holding[s.key_id]),
            added=day(s.added, now),
            last=max((k.used for _, k in holding[s.key_id] if k.used is not None), default=None))
            for s in signers)
        waiting = tuple(self._new(entry, devices, call.rp_id)
                        for entry in self.desk.desk.registrations())
        return contract.Signers(
            says=self._says(len(waiting), bool(keys)),
            here=contract.Here(call.rp_id is not None,
                               None if call.rp_id is not None else NONE_MADE_HERE,
                               any(key.here for key in keys)),
            waiting=waiting, keys=keys,
            technical=tuple(Detail(
                f"To remove {s.name}’s passkey of {day(s.added, now)} at the Mac",
                _at_the_mac(s.key_id)) for s in signers))

    @staticmethod
    def _says(waiting: int, any_key: bool) -> str:
        if waiting:
            return (f"One device waits for your yes. {_ELSE}" if waiting == 1
                    else f"{waiting} devices wait for your yes. {_ELSE}")
        return _QUIET if any_key else _NOBODY

    def _new(self, entry: Mapping[str, Any], devices: Sequence[Any], rp_id: str | None
             ) -> contract.NewKey:
        key_id = entry.get("key_id")
        made = next((d.name for d in devices if any(k.id == key_id for k in d.keys)), None)
        return contract.NewKey(
            pending=entry["id"], name=str(entry.get("name") or ""), device=made,
            at=float(entry.get("created") or 0), ask=self._asks(entry, rp_id),
            line=f"invariant guidelines signer add {entry['id']}")

    def _asks(self, entry: Mapping[str, Any], rp_id: str | None) -> SettingAsk | None:
        """What a passkey is asked to say yes to the new one, where one can."""
        if rp_id is None:
            return None
        shown = next((one for one in self.desk.view(rp_id)["pending"]
                      if one["id"] == entry["id"]), None)
        if shown is None or not shown["approvable"]:
            return None
        return SettingAsk(entry["id"], shown["challenge"], tuple(shown["keys"]), rp_id)

    # -- a new one ---------------------------------------------------------------------------

    def _begin(self, call: Call) -> Answer:
        if call.rp_id is None:
            return Refused(HTTPStatus.CONFLICT, NONE_MADE_HERE)
        _status, said = self.desk.options(call.rp_id)
        return Data(contract.Making(
            said["challenge_id"], said["challenge"], said["rp_id"], said["user_id"],
            call.clock() + said["seconds"]))

    def _add(self, call: Call) -> Answer:
        sent: contract.Made = call.request
        if call.rp_id is None:
            return Refused(HTTPStatus.CONFLICT, NONE_MADE_HERE)
        if not 0 < len(sent.name.strip()) <= 64:
            return Refused(HTTPStatus.BAD_REQUEST, NAME_IT)
        status, said = self.desk.register(
            {"name": sent.name, "challenge_id": sent.challenge_id,
             "attestation_object": sent.attestation_object,
             "client_data_json": sent.client_data_json}, call.rp_id)
        if status != HTTPStatus.OK:
            return Refused(HTTPStatus.CONFLICT, NOT_MADE)
        made = self.desk.desk.registration(said["pending"])
        if made is not None:
            self.note(call, made["key_id"], signed=False)
        return self._list(call)

    def _approve(self, call: Call) -> Answer:
        sent: contract.Signature = call.request
        if call.rp_id is None:
            return Refused(HTTPStatus.CONFLICT, NO_SECURE)
        status, _said = self.desk.approve(
            {"pending": sent.request, "assertion": assertion(sent)}, call.rp_id, call.device)
        if status != HTTPStatus.OK:
            return {HTTPStatus.NOT_FOUND: Refused(HTTPStatus.NOT_FOUND, NOT_WAITING),
                    HTTPStatus.CONFLICT: Refused(HTTPStatus.CONFLICT, AT_THE_MAC)}.get(
                        HTTPStatus(status), Refused(HTTPStatus.CONFLICT, MISFIT))
        self.note(call, sent.key_id)
        return self._list(call)

    def _refuse(self, call: Call) -> Answer:
        if not self.refuse(call.request.pending, call.device):
            return Refused(HTTPStatus.NOT_FOUND, NOT_WAITING)
        return self._list(call)

    # -- one removed ----------------------------------------------------------------------------

    def _remove(self, call: Call) -> Answer:
        if call.rp_id is None:
            return Refused(HTTPStatus.CONFLICT, NO_SECURE)
        signers, device = list(self.desk.signers()), call.device.id
        gone = next((s for s in signers if s.key_id == call.request.signer), None)
        if gone is None:
            return Refused(HTTPStatus.NOT_FOUND, GONE)
        stay = [s for s in signers if s.key_id != gone.key_id and s.rp_id == call.rp_id]
        if not stay:
            return Refused(HTTPStatus.CONFLICT, THE_LAST)
        who = next((s.name for s in stay if s.name == gone.name), stay[0].name)
        with self._lock:
            of, turn = self._begun.get(device, ("", ""))
            going = self.runs.find(turn, device)
            if going is not None and not going.over and of == gone.key_id:
                return Data(self._told(going, call.rp_id))
            turn = secrets.token_hex(32)
            try:
                run = self.runs.begin(turn, device, (
                    *self.command, "--json", "guidelines", "signer", "revoke", f"--to={who}",
                    "--", gone.key_id), gone, device_name=call.device.name)
            except Busy as exc:
                return Refused(HTTPStatus.CONFLICT, str(exc))
            self._begun[device] = (gone.key_id, turn)
        return Data(self._told(self.runs.find(turn, device) or run, call.rp_id))

    def _removal(self, call: Call) -> Answer:
        run = self.runs.find(call.query.get("turn", ""), call.device.id)
        return Refused(HTTPStatus.NOT_FOUND, NO_TURN) if run is None else (
            Data(self._told(run, call.rp_id)))

    def _sign_removal(self, call: Call) -> Answer:
        sent: contract.Signature = call.request
        if call.rp_id is None:
            return Refused(HTTPStatus.CONFLICT, NO_SECURE)
        run = self.runs.for_request(sent.request, call.device.id)
        if run is None:
            return Refused(HTTPStatus.CONFLICT, NO_REQUEST)
        status, _said = self.desk.sign(
            {"request": sent.request, "assertion": assertion(sent)}, call.rp_id)
        if status != HTTPStatus.OK:
            return Refused(HTTPStatus.CONFLICT, MISFIT)
        self.note(call, sent.key_id)
        return Data(self._told(run, call.rp_id))

    def _stop_removal(self, call: Call) -> Answer:
        run = self.runs.back(call.request.turn, call.device.id)
        return Refused(HTTPStatus.NOT_FOUND, NO_TURN) if run is None else (
            Data(self._told(run, call.rp_id)))

    def _told(self, run: Run, rp_id: str | None) -> Change:
        """How a removal stands."""
        if not run.over:
            request = self.runs.asks(run)
            if request is None:
                says = "Writing it down." if self.runs.signed(run) else "Getting it ready to sign."
                return Change(run.turn, "working", None, says, None, ())
            mine = {s.key_id for s in self.desk.signers() if s.rp_id == rp_id}
            return Change(run.turn, "asks", SettingAsk(
                request.id, b64url(request.challenge()),
                tuple(key for key in request.keys if key in mine), request.rp_id),
                "It waits for your passkey.", None, ())
        if run.said.get("written"):
            return Change(run.turn, "done", None, "It can sign nothing any more.",
                          "What it signed before stays signed.", ())
        said = {"declined": WENT_BACK, "late": TOO_LATE}.get(run.dropped or "")
        return Change(run.turn, "not_done", None, said or str(run.said.get("says") or FAILED),
                      None, ())
