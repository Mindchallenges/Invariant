"""The signed route of a ruling (ADR-037 D1, D2, D7).

:class:`RulingSigning` is what ``_confirmed`` asks when no terminal can: it
picks the signer, finds the open request for the confirmation's digest or
files one and has it announced, waits for the signature the oracle page
stores, verifies it, spends its nonce and appends the record to the
project's log, or answers :class:`Declined` when the user declined the
request on the page (ADR-037 D29). :class:`SignerEnrolment` turns a registration the page filed
into a signer, once the user confirmed it at a terminal; :class:`SignerApproval`
does the same on the page, once a key already registered under the
registration's own name signed its approval (rulings 5 and 6, D12).
:class:`VerdictSigning` is the verdict request's flow (rulings 12 to 14,
D17): one request for a review's verdicts, waited for, verified over the
verdicts the owner kept, and committed only over the plan it signed.
:func:`revocable` is which key a revocation names, or why it is refused (D13).

They work over ports this module owns (:class:`SigningDesk`,
:class:`SignedLog`, :class:`PendingRegistrations`, :class:`NonceLedger`,
:class:`VerdictDesk`), with
the clock, the sleep, the notice and the signer writer injected by their
callers. Nothing here asks at a terminal, knows a file, or writes the ruling
itself.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from ..core.signing import (
    POLL_SECONDS,
    VERDICTS,
    Assertion,
    Confirmation,
    Decline,
    Registration,
    SignedRecord,
    Signer,
    SigningRefused,
    SigningRequest,
    VerdictDecision,
    verify_assertion,
)


class SigningDesk(Protocol):
    """Where requests and their signatures are kept (a Repository port)."""

    def find(self, digest: str, who: str) -> SigningRequest | None: ...

    def file(self, confirmation: Confirmation, *, who: str, keys: Sequence[str], rp_id: str,
             now: int) -> SigningRequest: ...

    def signature(self, request_id: str) -> tuple[Assertion, int] | None: ...

    def spend(self, request: SigningRequest, record_id: str) -> None: ...

    def declined(self, request_id: str) -> Decline | None: ...


class SignedLog(Protocol):
    """Where a project keeps its signed records (a Repository port)."""

    def append(self, record: SignedRecord) -> None: ...


class PendingRegistrations(Protocol):
    """The registrations the page filed (a Repository port)."""

    def registration(self, pending_id: str) -> dict[str, Any] | None: ...

    def drop_registration(self, pending_id: str) -> bool: ...


class NonceLedger(Protocol):
    """Where an approval's nonce is spent once (a Repository port, ADR-037 D12)."""

    def spend_nonce(self, nonce: str) -> None: ...


def pick_signer(
    signers: Sequence[Signer], by: str | None, *, flag: str = "--to"
) -> tuple[str, list[Signer]]:
    """Who signs (ADR-037 D7, ADR-040 D4): the signer ``by`` names, else the
    only one; the name and every key registered under it. ``flag`` is the
    command's option that named it, for the refusals: a ruling's ``--to``,
    a queue entry's ``--by``."""
    if not signers:
        raise SigningRefused("no signer is registered, so nothing can be signed")
    names = sorted({s.name for s in signers})
    if by is not None and by.strip():
        mine = [s for s in signers if s.name == by.strip()]
        if not mine:
            raise SigningRefused(
                f"{flag} {by.strip()!r} names no registered signer (registered: "
                f"{', '.join(names)}), so its ruling cannot carry their signature")
        return by.strip(), mine
    if len(names) > 1:
        raise SigningRefused(
            f"several signers are registered ({', '.join(names)}) and this command "
            f"names none; name the one asked with {flag}, or run it at a terminal")
    return names[0], list(signers)


@dataclass(frozen=True)
class Signed:
    """The signature arrived and verified; the record is in the log."""

    record: SignedRecord


@dataclass(frozen=True)
class Waiting:
    """The wait ended with no signature; the request stays open."""

    request: SigningRequest
    #: Why the announcement could not be made, when it could not.
    note: str = ""


@dataclass(frozen=True)
class Declined:
    """The user declined the request on the page (ADR-037 D29); nothing is
    written, and the request stays declined until it expires."""

    request: SigningRequest
    #: What the user said, ``None`` when nothing.
    note: str | None = None


class RulingSigning:
    """Ruling 1's flow, over its ports (ADR-037 D1)."""

    def __init__(
        self,
        desk: SigningDesk,
        signers: Sequence[Signer],
        announce: Callable[[SigningRequest], None],
        *,
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
        wait_seconds: float = 600.0,
        poll_seconds: float = POLL_SECONDS,
        waiting: Callable[[SigningRequest], None] | None = None,
        flag: str = "--to",
    ) -> None:
        self.desk = desk
        self.signers = list(signers)
        self.announce = announce
        self.clock = clock
        self.sleep = sleep
        self.wait_seconds = wait_seconds
        self.poll_seconds = poll_seconds
        #: Told the request before the wait begins, new or found (the CLI says it).
        self.waiting = waiting
        #: The command's option naming the signer, for the refusals.
        self.flag = flag

    def signer_keys(self, by: str | None) -> tuple[str, list[Signer]]:
        """Who signs (ADR-037 D7): the signer ``by`` names, else the only one."""
        return pick_signer(self.signers, by, flag=self.flag)

    def confirm(self, confirmation: Confirmation, *, by: str | None,
                log: SignedLog) -> Signed | Waiting | Declined:
        """The request for ``confirmation`` found or filed, announced when new,
        and waited for until it is signed, declined (ADR-037 D29) or the wait
        ends. A found request the user declined answers at once until it
        expires; then a new one is filed."""
        who, keys = self.signer_keys(by)
        now = int(self.clock())
        request = self.desk.find(confirmation.digest(), who)
        note = ""
        if request is not None and request.expires >= now:
            declined = self.desk.declined(request.id)
            if declined is not None:
                return Declined(request, declined.note)
        if request is None or (request.expires < now and self.desk.signature(request.id) is None):
            request = self.desk.file(confirmation, who=who, keys=[k.key_id for k in keys],
                                     rp_id=keys[0].rp_id, now=now)
            try:
                self.announce(request)
            except Exception as exc:  # noqa: BLE001 - the page still shows it; the wait goes on
                note = f"the request could not be announced: {exc}"
        if self.waiting is not None and self.desk.signature(request.id) is None:
            self.waiting(request)
        deadline = self.clock() + self.wait_seconds
        while True:
            stored = self.desk.signature(request.id)
            if stored is not None:
                return Signed(self._accept(request, keys, *stored, log=log))
            declined = self.desk.declined(request.id)
            if declined is not None:
                return Declined(request, declined.note)
            if self.clock() >= deadline:
                return Waiting(request, note)
            self.sleep(self.poll_seconds)

    def _accept(self, request: SigningRequest, keys: list[Signer], assertion: Assertion,
                at: int, *, log: SignedLog) -> SignedRecord:
        key = next((k for k in keys if k.key_id == assertion.key_id
                    and k.key_id in request.keys), None)
        if key is None:
            raise SigningRefused(
                f"request {request.id} was signed with a key that is not one of "
                f"{request.who}'s keys")
        if at > request.expires:
            raise SigningRefused(
                f"request {request.id} was signed after the request expired")
        verify_assertion(assertion, key.public_key, rp_id=key.rp_id,
                         challenge=request.challenge())
        record = request.record(assertion)
        self.desk.spend(request, record.id)
        log.append(record)
        return record


class VerdictDesk(Protocol):
    """Where verdict requests and the owner's decisions are kept (a Repository
    port, ADR-037 D19): the four operations :class:`VerdictSigning` needs."""

    def find(self, digest: str, who: str) -> SigningRequest | None: ...

    def file(self, confirmation: Confirmation, *, who: str, keys: Sequence[str], rp_id: str,
             now: int, kind: str = ...) -> SigningRequest: ...

    def decision(self, request_id: str) -> VerdictDecision | None: ...

    def spend(self, request: SigningRequest, record_id: str) -> None: ...


@dataclass(frozen=True)
class Decided:
    """The owner signed the verdicts kept; the signature verified, the nonce
    is not spent yet (:meth:`VerdictSigning.commit` spends it)."""

    request: SigningRequest
    record: SignedRecord
    kept: tuple[str, ...]
    rejected: Mapping[str, str]


@dataclass(frozen=True)
class Returned:
    """The owner rejected every verdict and sent the request back unsigned."""

    request: SigningRequest
    rejected: Mapping[str, str]


class PlanChanged(SigningRefused):
    """The plan is no longer the one signed; nothing is recorded (exit 2)."""

    exit_code = 2


#: What marks a request the owner sent back, where a record id would be.
RETURNED = "returned"


class VerdictSigning:
    """Rulings 12 to 14: a review's verdicts signed for the ones the owner
    kept (ADR-037 D17), over :class:`VerdictDesk`."""

    def __init__(
        self,
        desk: VerdictDesk,
        signers: Sequence[Signer],
        announce: Callable[[SigningRequest], None],
        *,
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
        wait_seconds: float = 600.0,
        poll_seconds: float = POLL_SECONDS,
        waiting: Callable[[SigningRequest], None] | None = None,
    ) -> None:
        self.desk = desk
        self.signers = list(signers)
        self.announce = announce
        self.clock = clock
        self.sleep = sleep
        self.wait_seconds = wait_seconds
        self.poll_seconds = poll_seconds
        self.waiting = waiting

    def confirm(self, confirmation: Confirmation, *,
                by: str | None) -> Decided | Returned | Waiting:
        """The request for ``confirmation`` found or filed, announced when
        new, and waited for until the owner decides or the wait ends."""
        who, keys = pick_signer(self.signers, by)
        now = int(self.clock())
        request = self.desk.find(confirmation.digest(), who)
        note = ""
        if request is None or (request.expires < now and self.desk.decision(request.id) is None):
            request = self.desk.file(confirmation, who=who, keys=[k.key_id for k in keys],
                                     rp_id=keys[0].rp_id, now=now, kind=VERDICTS)
            try:
                self.announce(request)
            except Exception as exc:  # noqa: BLE001 - the page still shows it; the wait goes on
                note = f"the request could not be announced: {exc}"
        if self.waiting is not None and self.desk.decision(request.id) is None:
            self.waiting(request)
        deadline = self.clock() + self.wait_seconds
        while True:
            decision = self.desk.decision(request.id)
            if decision is not None:
                return self._accept(request, keys, decision)
            if self.clock() >= deadline:
                return Waiting(request, note)
            self.sleep(self.poll_seconds)

    def _accept(self, request: SigningRequest, keys: list[Signer],
                decision: VerdictDecision) -> Decided | Returned:
        if decision.assertion is None:
            self.desk.spend(request, RETURNED)
            return Returned(request, dict(decision.rejected))
        assertion = decision.assertion
        key = next((k for k in keys if k.key_id == assertion.key_id
                    and k.key_id in request.keys), None)
        if key is None:
            raise SigningRefused(
                f"request {request.id} was signed with a key that is not one of "
                f"{request.who}'s keys")
        if decision.at > request.expires:
            raise SigningRefused(f"request {request.id} was signed after the request expired")
        unknown = [rule for rule in decision.kept if rule not in request.rules]
        if unknown or not decision.kept:
            raise SigningRefused(
                f"request {request.id}'s signature keeps no verdict it holds")
        verify_assertion(assertion, key.public_key, rp_id=key.rp_id,
                         challenge=request.challenge(decision.kept))
        record = request.record(assertion, kept=decision.kept, rejected=decision.rejected)
        return Decided(request, record, tuple(decision.kept), dict(decision.rejected))

    def commit(self, decided: Decided, current: Confirmation) -> SignedRecord:
        """Spend the nonce once the plan in hand is the one signed; the record
        to keep. :class:`PlanChanged` (nothing spent) for another plan, and
        :class:`SigningRefused` for a nonce spent already."""
        if current.digest() != decided.request.digest:
            raise PlanChanged(
                f"the plan changed since it was signed (request {decided.request.id}): a "
                f"cited file, the pipeline or the proposal moved, so nothing was recorded")
        self.desk.spend(decided.request, decided.record.id)
        return decided.record


@dataclass(frozen=True)
class Enrolled:
    """A pending registration became a signer."""

    signer: Signer


class SignerEnrolment:
    """Ruling 2: a registration the page filed becomes a signer (ADR-037 D2)."""

    def __init__(self, pending: PendingRegistrations, write: Callable[[Signer], None]) -> None:
        self.pending_store = pending
        self.write = write

    def pending(self, pending_id: str) -> dict[str, Any]:
        entry = self.pending_store.registration(pending_id)
        if entry is None:
            raise SigningRefused(
                f"there is no pending registration {pending_id!r}; register on the oracle "
                f"page, then run the line it shows")
        return entry

    def add(self, pending_id: str, *, existing: Sequence[Signer], today: str,
            revoked: Mapping[str, str] | None = None) -> Enrolled:
        entry = self.pending(pending_id)
        refusal = _revoked_refusal(entry.get("key_id"), revoked or {})
        if refusal is not None:
            raise SigningRefused(refusal)
        if any(s.key_id == entry.get("key_id") for s in existing):
            raise SigningRefused(f"the key of registration {pending_id} is already registered")
        signer = Signer.from_dict({
            "name": entry.get("name"), "key_id": entry.get("key_id"),
            "public_key": entry.get("public_key"), "rp_id": entry.get("rp_id"),
            "added": today})
        self.write(signer)
        self.pending_store.drop_registration(pending_id)
        return Enrolled(signer)


def _revoked_refusal(key_id: Any, revoked: Mapping[str, str]) -> str | None:
    if key_id in revoked:
        return (f"key {key_id} was revoked on {revoked[key_id]}, and a revoked key is never "
                f"a signer again")
    return None


def approvers(registration: Registration, signers: Sequence[Signer], *,
              rp_id: str | None = None) -> list[Signer]:
    """The keys that may approve ``registration`` (ruling 6): its own name's,
    bound to ``rp_id`` when one is given (the page serves one RP id)."""
    return [s for s in signers
            if s.name == registration.name and (rp_id is None or s.rp_id == rp_id)]


def approval_refusal(
    registration: Registration, signers: Sequence[Signer], *, revoked: Mapping[str, str],
    now: int, spent: Callable[[str], bool] = lambda nonce: False, rp_id: str | None = None,
) -> str | None:
    """Why the page may not approve ``registration`` now, or ``None`` when it
    may (ADR-037 D12): filed with a nonce, not spent, not expired, its key
    neither revoked nor registered, and a key of its name to sign it."""
    if registration.nonce is None:
        return (f"registration {registration.id} was filed before a key could be approved "
                f"on the page")
    if spent(registration.nonce):
        return f"the approval of registration {registration.id} was spent already"
    if registration.expires < now:
        return f"registration {registration.id} expired for approval on the page"
    refusal = _revoked_refusal(registration.key_id, revoked)
    if refusal is not None:
        return refusal
    if any(s.key_id == registration.key_id for s in signers):
        return f"the key of registration {registration.id} is registered already"
    if not approvers(registration, signers, rp_id=rp_id):
        return (f"no key of {registration.name!r} is registered here, so its first key is "
                f"added at a terminal")
    return None


class ApprovalConflict(SigningRefused):
    """The registration cannot be approved now, or the signer could not be
    written; the terminal line still adds it."""


class SignerApproval:
    """Rulings 5 and 6: a further key of a registered name, approved by a
    signature from one of that name's keys (ADR-037 D12)."""

    def __init__(self, pending: PendingRegistrations, ledger: NonceLedger,
                 write: Callable[[Signer], None]) -> None:
        self.pending_store = pending
        self.ledger = ledger
        self.write = write

    def approve(self, pending_id: str, assertion: Assertion, *, signers: Sequence[Signer],
                revoked: Mapping[str, str], now: int, today: str) -> Enrolled:
        """Check, verify, spend, write, drop, in that order; nothing is written
        unless the signature verified and its nonce was spent here first."""
        entry = self.pending_store.registration(pending_id)
        if entry is None:
            raise SigningRefused(f"there is no pending registration {pending_id!r}")
        registration = Registration.from_dict(entry)
        refusal = approval_refusal(registration, signers, revoked=revoked, now=now)
        if refusal is not None:
            raise ApprovalConflict(refusal)
        key = next((s for s in approvers(registration, signers)
                    if s.key_id == assertion.key_id), None)
        if key is None:
            raise SigningRefused(
                f"that passkey is not one of {registration.name}'s, and only a key of the "
                f"same name approves a further one")
        verify_assertion(assertion, key.public_key, rp_id=key.rp_id,
                         challenge=registration.challenge())
        try:
            self.ledger.spend_nonce(registration.nonce)  # type: ignore[arg-type]
        except SigningRefused as exc:
            raise ApprovalConflict(str(exc)) from exc
        signer = registration.signer(today)
        try:
            self.write(signer)
        except SigningRefused as exc:
            raise ApprovalConflict(str(exc)) from exc
        self.pending_store.drop_registration(pending_id)
        return Enrolled(signer)


def revocable(key_id: str, signers: Sequence[Signer], revoked: Mapping[str, str]) -> Signer:
    """The signer whose key ``key_id`` names (ADR-037 D13); :class:`SigningRefused`
    for a key already revoked, or one no signer holds, naming the keys."""
    if key_id in revoked:
        raise SigningRefused(f"key {key_id} was revoked on {revoked[key_id]} already")
    for signer in signers:
        if signer.key_id == key_id:
            return signer
    if not signers:
        raise SigningRefused(f"no signer is registered, so no signer holds key {key_id}")
    keys = ", ".join(f"{s.key_id} ({s.name})" for s in signers)
    raise SigningRefused(f"no signer holds key {key_id}; the registered keys: {keys}")
