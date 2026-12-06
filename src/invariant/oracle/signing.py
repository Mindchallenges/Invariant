"""The oracle page's side of signed rulings (ADR-037 D9).

A ruling command run with no terminal files a signing request in the signing
home (``core/signingstore``) and waits. The page shows each open request whole,
what it would write, so the user sees what they sign, and signs it with the
passkey (``navigator.credentials.get``); it also creates that passkey
(``navigator.credentials.create``) and files a pending registration, which the
user adds at a terminal with ``invariant guidelines signer add``, or, for a
further key of a name already registered, approves here with one of that
name's keys (ADR-037 rulings 5 and 6, D12). Since increment 5 a review's
verdicts arrive as one request: each verdict may be rejected with a note, and
one signature covers the verdicts kept (rulings 12 and 13, D18). Since
increment 8 a ruling's request may be declined with an optional note and no
passkey, audited (rulings 25 to 27, D30).

:class:`SigningPage` is the Facade the web routes call: the Signatures view,
the creation options, and the attestation, the assertion and the approval
posted back, each checked with ``core/signing`` before it is kept. Each answer
is a status and a JSON body. It writes no ruling; it writes a signer only
through an approval that verified (``domains/signing.SignerApproval``), with
the writer and the audit its composer injects. It imports nothing from
``hosts/``.
"""

from __future__ import annotations

import datetime
import secrets
import time
from collections.abc import Callable, Mapping
from http import HTTPStatus
from typing import Any

from ..core.errors import StateError
from ..core.signing import (
    CHALLENGE_SECONDS,
    REQUEST_HOURS,
    VERDICTS,
    Assertion,
    Registration,
    Signer,
    SigningRefused,
    SigningRequest,
    b64url,
    read_registration,
    unb64url,
    verify_assertion,
)
from ..core.signingstore import SigningHome
from ..domains.signing import (
    ApprovalConflict,
    SignerApproval,
    approval_refusal,
    approvers,
)
from .panel import WORDS

#: The longest signer name a registration takes.
MAX_NAME = 64
#: The longest note a rejected verdict or a declined ruling carries back
#: (ADR-037 D18, D30).
MAX_NOTE = 280

Answer = tuple[int, dict[str, Any]]


def _local_date(seconds: int) -> str:
    """The Mac's local date at ``seconds``, as a signer's ``added`` is written."""
    return datetime.datetime.fromtimestamp(seconds, datetime.UTC).astimezone().date().isoformat()


def _error(status: int, message: str) -> Answer:
    return status, {"error": message}


def _cited(citation: Mapping[str, Any]) -> str:
    """A citation as one evidence line: ``path first-last``."""
    lines = citation.get("lines") or ["", ""]
    return f"{citation.get('path')} {lines[0]}-{lines[-1]}"


class SigningPage:
    """What the page reads and posts for signed rulings (a Facade)."""

    def __init__(
        self,
        desk: SigningHome,
        signers: Callable[[], list[Signer]],
        clock: Callable[[], float] = time.time,
        *,
        revoked: Callable[[], Mapping[str, str]] = dict,
        write: Callable[[Signer], None] | None = None,
        audit: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.desk = desk
        self.signers = signers
        self.clock = clock
        #: The revoked keys, read at each use (ADR-037 D13).
        self.revoked = revoked
        #: Writes an approved signer into the user config; ``None`` approves nothing.
        self.write = write
        #: Records an approval as a confirmed action (DEC_ADR_009_D1, ADR-037 D12).
        self.audit = audit

    def _now(self) -> int:
        return int(self.clock())

    def view(self, rp_id: str | None) -> dict[str, Any]:
        """``view.signing`` for ``/api/state``: whether this server offers
        signing (only over HTTPS, its name the RP id), each open request
        whole, and each pending registration with its line."""
        if rp_id is None:
            return {"available": False, "line": WORDS["signing_http"], "requests": [],
                    "pending": [], "signers": 0, "registered": []}
        signers = self.signers()
        registered_keys = {s.key_id for s in signers}
        requests = []
        for request in self.desk.open_requests(self._now()):
            if request.kind == VERDICTS and self.desk.decision(request.id) is not None \
                    and self.desk.signature(request.id) is None:
                continue  # sent back: nothing is left to sign
            plan = request.plan
            shown = {
                "id": request.id, "kind": request.kind, "project": plan.get("project", ""),
                "command": plan.get("command", ""), "shown": list(plan.get("shown", [])),
                "question": plan.get("question", ""), "who": request.who,
                "rp_id": request.rp_id,
                # A revoked key is no key to offer (ADR-037 D13).
                "keys": [k for k in request.keys if k in registered_keys],
                "expires": request.expires,
                "signed": self.desk.signature(request.id) is not None,
            }
            if request.kind == VERDICTS:
                shown.update(self._verdicts(request))
            else:
                shown["challenge"] = b64url(request.challenge())
            requests.append(shown)
        pending = [self._pending(p, signers, rp_id) for p in self.desk.registrations()]
        # Each signer's name and date only, never its key (DEC_ADR_037_S1).
        registered = [{"name": s.name, "added": s.added} for s in signers]
        return {"available": True, "line": "", "requests": requests, "pending": pending,
                "signers": len(signers), "registered": registered}

    def options(self, rp_id: str) -> Answer:
        """The creation options ``navigator.credentials.create`` takes, and
        how many seconds their challenge lives: the page holds them before
        the tap (BUG_175) only while they can outlast the passkey sheet."""
        issued = self.desk.issue_challenge(now=self._now())
        return HTTPStatus.OK, {"challenge_id": issued.id, "challenge": b64url(issued.challenge),
                               "rp_id": rp_id, "user_id": b64url(secrets.token_bytes(16)),
                               "seconds": CHALLENGE_SECONDS}

    def register(self, sent: Mapping[str, Any], rp_id: str) -> Answer:
        """The passkey just created, checked and filed as a pending registration."""
        name = sent.get("name")
        name = name.strip() if isinstance(name, str) else ""
        if not name or len(name) > MAX_NAME:
            return _error(HTTPStatus.BAD_REQUEST,
                          f"give the signer a name of 1 to {MAX_NAME} characters")
        challenge = self.desk.take_challenge(str(sent.get("challenge_id", "")), now=self._now())
        if challenge is None:
            return _error(HTTPStatus.BAD_REQUEST,
                          "the registration's challenge expired; tap Register again")
        try:
            credential = read_registration(
                unb64url(sent.get("attestation_object")), unb64url(sent.get("client_data_json")),
                rp_id=rp_id, challenge=challenge)
        except SigningRefused as exc:
            return _error(HTTPStatus.BAD_REQUEST, str(exc))
        entry = self.desk.add_registration(
            name=name, key_id=credential.key_id, public_key=credential.public_key,
            rp_id=credential.rp_id, now=self._now())
        return HTTPStatus.OK, {
            "pending": entry["id"],
            "line": WORDS["signing_register_line"].replace("{id}", entry["id"])}

    def sign(self, sent: Mapping[str, Any], rp_id: str) -> Answer:
        """The assertion for one request, verified with the signer's key and kept."""
        request = self.desk.request(str(sent.get("request", "")))
        if request is None:
            return _error(HTTPStatus.NOT_FOUND, "there is no such signing request")
        if request.expires < self._now():
            return _error(HTTPStatus.CONFLICT,
                          f"the request expired ({REQUEST_HOURS} h); run the command again")
        if self.desk.signature(request.id) is not None:
            return _error(HTTPStatus.CONFLICT, "the request is signed already")
        if self.desk.declined(request.id) is not None:
            return _error(HTTPStatus.CONFLICT, "the request was declined")
        kept = None
        if request.kind == VERDICTS:
            if self.desk.decision(request.id) is not None:
                return _error(HTTPStatus.CONFLICT, "the request is decided already")
            kept = self._kept(request)
            if not kept:
                return _error(HTTPStatus.CONFLICT,
                              "every verdict is rejected, so nothing is signed; send it back")
        try:
            assertion = Assertion.from_dict(sent.get("assertion"))
            key = next((s for s in self.signers()
                        if s.key_id == assertion.key_id and s.key_id in request.keys), None)
            if key is None:
                raise SigningRefused(f"that passkey is not one of {request.who}'s")
            verify_assertion(assertion, key.public_key, rp_id=key.rp_id,
                             challenge=request.challenge(kept))
            self.desk.put_signature(request.id, assertion, at=self._now(), kept=kept)
        except SigningRefused as exc:
            return _error(HTTPStatus.BAD_REQUEST, str(exc))
        return HTTPStatus.OK, {"signed": True, "request": request.id}

    # -- a ruling declined (ADR-037 D29, D30) ---------------------------------------------

    def decline(self, sent: Mapping[str, Any], device: Any = None) -> Answer:
        """A ruling's request declined, with the user's note or none. No
        passkey: a decline writes nothing but itself, and ends the wait."""
        request = self.desk.request(str(sent.get("request", "")))
        if request is None:
            return _error(HTTPStatus.NOT_FOUND, "there is no such signing request")
        note = sent.get("note")
        if note is not None and not isinstance(note, str):
            return _error(HTTPStatus.BAD_REQUEST, "a decline's note is text")
        note = (note or "").strip() or None
        if note is not None and len(note) > MAX_NOTE:
            return _error(HTTPStatus.BAD_REQUEST,
                          f"say it in at most {MAX_NOTE} characters")
        try:
            self.desk.decline(request.id, note, at=self._now())
        except SigningRefused as exc:
            return _error(HTTPStatus.CONFLICT, str(exc))
        line: dict[str, Any] = {"event": "signing-declined"}
        if device is not None:
            line.update({"device": device.id, "device_name": device.name})
        line.update({"request": request.id, "command": request.plan.get("command", ""),
                     "project": request.plan.get("project", ""), "note": note})
        self._record(line)
        return HTTPStatus.OK, {"declined": True, "request": request.id, "note": note}

    # -- a review's verdicts (ADR-037 D17, D18) -------------------------------------------

    def _kept(self, request: SigningRequest) -> list[str]:
        rejected = self.desk.rejections(request.id)
        return [rule for rule in request.rules if rule not in rejected]

    def _verdicts(self, request: SigningRequest) -> dict[str, Any]:
        """A verdict request as the card shows it: every verdict with its
        evidence, note, what was read and the owner's rejection, the kept
        rule ids and the challenge over them."""
        rejected = self.desk.rejections(request.id)
        payload = request.plan.get("payload") or {}
        listed = []
        for verdict in payload.get("verdicts") or ():
            evidence = [_cited(c) for c in verdict.get("citations") or ()]
            evidence += [f"test {t}" for t in verdict.get("tests") or ()]
            if verdict.get("na_condition"):
                evidence.append(f"n/a {verdict['na_condition']}")
            listed.append({
                "rule": verdict.get("rule"), "status": verdict.get("status"),
                "evidence": evidence, "note": verdict.get("note"),
                "read": list(verdict.get("read") or ()),
                "rejected": rejected.get(str(verdict.get("rule"))),
            })
        kept = self._kept(request)
        return {"verdicts": listed, "kept": kept,
                "challenge": b64url(request.challenge(kept))}

    def _verdict_request(self, sent: Mapping[str, Any]) -> SigningRequest | Answer:
        """The undecided verdict request a POST names, or the answer refusing it."""
        request = self.desk.request(str(sent.get("request", "")))
        if request is None:
            return _error(HTTPStatus.NOT_FOUND, "there is no such signing request")
        if request.kind != VERDICTS:
            return _error(HTTPStatus.CONFLICT,
                          "that request is a ruling's; only a verdict is rejected")
        if request.expires < self._now():
            return _error(HTTPStatus.CONFLICT,
                          f"the request expired ({REQUEST_HOURS} h); the agent files it again")
        if request.spent is not None or self.desk.decision(request.id) is not None:
            return _error(HTTPStatus.CONFLICT, "the request is decided already")
        return request

    def reject(self, sent: Mapping[str, Any]) -> Answer:
        """One verdict rejected with the owner's note, or kept again with
        ``note: null``. No passkey: a rejection writes nothing (D18)."""
        request = self._verdict_request(sent)
        if isinstance(request, tuple):
            return request
        rule = sent.get("rule")
        if not isinstance(rule, str) or rule not in request.rules:
            return _error(HTTPStatus.BAD_REQUEST, "the request holds no verdict on that rule")
        note = sent.get("note")
        if note is not None:
            note = note.strip() if isinstance(note, str) else ""
            if not note or len(note) > MAX_NOTE:
                return _error(HTTPStatus.BAD_REQUEST,
                              f"write why in 1 to {MAX_NOTE} characters, so the agent can "
                              f"act on it")
        try:
            self.desk.reject(request.id, rule, note)
        except SigningRefused as exc:
            return _error(HTTPStatus.CONFLICT, str(exc))
        return HTTPStatus.OK, {"request": request.id, "rule": rule, "rejected": note}

    def send_back(self, sent: Mapping[str, Any]) -> Answer:
        """Every verdict rejected: the request goes back to the agent unsigned."""
        request = self._verdict_request(sent)
        if isinstance(request, tuple):
            return request
        try:
            self.desk.send_back(request.id, at=self._now())
        except SigningRefused as exc:
            return _error(HTTPStatus.CONFLICT, str(exc))
        return HTTPStatus.OK, {"returned": True, "request": request.id}

    # -- a further key, approved on the page (ADR-037 D12, D15) ---------------------------

    def _pending(self, entry: Mapping[str, Any], signers: list[Signer],
                 rp_id: str) -> dict[str, Any]:
        """A pending registration as the page shows it: its line, and when a
        key of its name may approve it here, what the tap needs and no more
        (never the new key, its id or its public key)."""
        shown: dict[str, Any] = {
            "id": entry["id"], "name": entry.get("name", ""),
            "line": WORDS["signing_register_line"].replace("{id}", entry["id"]),
            "approvable": False}
        if self.write is None:
            return shown
        try:
            registration = Registration.from_dict(entry)
            if approval_refusal(registration, signers, revoked=self.revoked(),
                                now=self._now(), spent=self.desk.nonce_spent,
                                rp_id=rp_id) is not None:
                return shown
            return {**shown, "approvable": True, "challenge": b64url(registration.challenge()),
                    "keys": [s.key_id for s in approvers(registration, signers, rp_id=rp_id)],
                    "rp_id": rp_id, "expires": registration.expires}
        except (SigningRefused, StateError):
            return shown

    def approve(self, sent: Mapping[str, Any], rp_id: str, device: Any = None) -> Answer:
        """The approval of a pending registration by a key of its name, verified,
        the signer written and the approval audited (rulings 5 and 6)."""
        pending_id = str(sent.get("pending", ""))
        if self.desk.registration(pending_id) is None:
            return _error(HTTPStatus.NOT_FOUND, "there is no such pending registration")
        line = WORDS["signing_register_line"].replace("{id}", pending_id)
        if self.write is None:
            return _error(HTTPStatus.CONFLICT,
                          f"this page approves no key; add it at a terminal on the Mac: {line}")
        signers = [s for s in self.signers() if s.rp_id == rp_id]
        now = self._now()
        approval = SignerApproval(self.desk, self.desk, self.write)
        try:
            enrolled = approval.approve(
                pending_id, Assertion.from_dict(sent.get("assertion")), signers=signers,
                revoked=self.revoked(), now=now,
                today=_local_date(now))
        except ApprovalConflict as exc:
            return _error(HTTPStatus.CONFLICT,
                          f"{exc}. Add it at a terminal on the Mac instead: {line}")
        except (SigningRefused, StateError) as exc:
            return _error(HTTPStatus.BAD_REQUEST, str(exc))
        signer = enrolled.signer
        self._audit(device, pending_id, signer)
        return HTTPStatus.OK, {"approved": True, "pending": pending_id, "name": signer.name}

    def _audit(self, device: Any, pending_id: str, signer: Signer) -> None:
        line: dict[str, Any] = {"event": "signer-approved"}
        if device is not None:
            line.update({"device": device.id, "device_name": device.name})
        line.update({"pending": pending_id, "name": signer.name, "key_id": signer.key_id})
        self._record(line)

    def _record(self, line: dict[str, Any]) -> None:
        """One audit line; one that cannot be written undoes nothing."""
        if self.audit is None:
            return
        try:
            self.audit(line)
        except StateError:
            pass
