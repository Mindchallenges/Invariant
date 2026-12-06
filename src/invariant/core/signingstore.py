"""Where signed rulings are kept (ADR-037 D4, D8).

Two stores, each one file layout and nothing else:

* :class:`SigningHome` is ``<invariant home>/signing/``: the signing requests
  ruling commands file, the signature the oracle page stores for each, the
  page's pending registrations (each with the nonce its approval signs,
  ADR-037 D12) and creation challenges, and the ledger of spent nonces, which
  requests and approvals share, and since ADR-037 increment 8 the requests
  the user declined (D29). It is machine-wide, beside the oracle's own records, because a
  ruling may be asked from any project's worktree and signed on one page.
  Every file is created owner-only in an owner-only directory, and every
  read-modify-write holds ``locks/signing.lock``.
* :class:`RulingLog` is a project's ``signed-rulings.jsonl``, beside its
  ruleset: one signed record a line, appended, never rewritten, each write
  admitted first by the callable its owner hands in (the docs lock in a
  store).

Neither verifies anything (``core/signing`` does) or decides when to write
(``domains/signing`` does).
"""

from __future__ import annotations

import json
import os
import re
import secrets
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import StateError
from .home import invariant_home
from .signing import (
    CHALLENGE_SECONDS,
    REQUEST_HOURS,
    RULING,
    VERDICTS,
    Assertion,
    Confirmation,
    Decline,
    SignedRecord,
    SigningRefused,
    SigningRequest,
    VerdictDecision,
    b64url,
    canonical_json,
    unb64url,
)
from .store import JsonStore

#: The signing home's directory under the invariant home.
SIGNING_DIR = "signing"
#: The log's file name, beside the ruleset (ADR-037 D4).
LOG_NAME = "signed-rulings.jsonl"

_PRIVATE_DIR = 0o700
_PRIVATE_FILE = 0o600
_LOCK = "signing"
_SPENT = "spent.json"
_ID = re.compile(r"[0-9a-f]{12}")


@dataclass(frozen=True)
class Issued:
    """A creation challenge the page asked for: its id and its bytes."""

    id: str
    challenge: bytes


class SigningHome(JsonStore):
    """The owner-only signing state under the invariant home (ADR-037 D8)."""

    def __init__(self, root: Path) -> None:
        super().__init__(root, mode=_PRIVATE_FILE)

    def ensure_root(self) -> None:
        try:
            for directory in (self.root, self.root / "locks"):
                directory.mkdir(mode=_PRIVATE_DIR, parents=True, exist_ok=True)
                if directory.stat().st_mode & 0o077:
                    os.chmod(directory, _PRIVATE_DIR)
        except OSError as exc:
            raise StateError(f"cannot make the signing home {self.root}: {exc}") from exc

    def write(self, rel: str, data: Any) -> None:
        self.ensure_root()
        super().write(rel, data)

    # -- requests ------------------------------------------------------------------

    def file(
        self, confirmation: Confirmation, *, who: str, keys: Iterable[str], rp_id: str,
        now: int, kind: str = RULING,
    ) -> SigningRequest:
        """A new request for ``confirmation``, with a fresh nonce; ``kind`` is
        a ruling's or a review's verdicts' (ADR-037 D17)."""
        request = SigningRequest(
            id=secrets.token_hex(6), digest=confirmation.digest(),
            nonce=b64url(secrets.token_bytes(32)), who=who, when=int(now),
            expires=int(now) + REQUEST_HOURS * 3600, keys=tuple(keys), rp_id=rp_id,
            plan=confirmation.to_dict(), kind=kind,
        )
        with self.lock(_LOCK):
            self.write(f"requests/{request.id}.json", request.to_dict())
        return request

    def request(self, request_id: str) -> SigningRequest | None:
        if not isinstance(request_id, str) or not _ID.fullmatch(request_id):
            return None
        raw = self.read(f"requests/{request_id}.json")
        return None if raw is None else SigningRequest.from_dict(raw)

    def _requests(self) -> list[SigningRequest]:
        found = [self.request(rid) for rid in self.list_ids("requests")]
        return sorted((r for r in found if r is not None), key=lambda r: (r.when, r.id))

    def find(self, digest: str, who: str) -> SigningRequest | None:
        """The newest unspent request for ``digest`` and ``who``, expired or not."""
        matches = [r for r in self._requests()
                   if r.digest == digest and r.who == who and r.spent is None]
        return matches[-1] if matches else None

    def open_requests(self, now: int) -> list[SigningRequest]:
        """Every request the page may still sign, oldest first: neither spent,
        expired nor declined (ADR-037 D29)."""
        return [r for r in self._requests() if r.spent is None and r.expires >= now
                and not self.exists(f"declines/{r.id}.json")]

    def spend(self, request: SigningRequest, record_id: str) -> None:
        """Spend ``request``'s nonce once; :class:`SigningRefused` on a second time."""
        with self.lock(_LOCK):
            self._spend(request.nonce, f"the signature on request {request.id}")
            current = self.request(request.id) or request
            self.write(f"requests/{request.id}.json",
                       {**current.to_dict(), "spent": record_id})

    # -- the spent-nonce ledger ----------------------------------------------------

    def _nonces(self) -> list:
        ledger = self.read(_SPENT, {"nonces": []})
        nonces = ledger.get("nonces") if isinstance(ledger, dict) else None
        if not isinstance(nonces, list):
            raise StateError(f"{_SPENT} is not a ledger of spent nonces; inspect it")
        return nonces

    def _spend(self, nonce: str, what: str) -> None:
        nonces = self._nonces()
        if nonce in nonces:
            raise SigningRefused(f"{what} was spent already, so it writes nothing again")
        nonces.append(nonce)
        self.write(_SPENT, {"nonces": nonces})

    def spend_nonce(self, nonce: str) -> None:
        """Spend an approval's nonce once (ADR-037 D12); :class:`SigningRefused`
        on a second time. Requests and approvals share the one ledger."""
        with self.lock(_LOCK):
            self._spend(nonce, "this approval")

    def nonce_spent(self, nonce: str) -> bool:
        return nonce in self._nonces()

    # -- signatures ----------------------------------------------------------------

    def put_signature(self, request_id: str, assertion: Assertion, *, at: int,
                      kept: Iterable[str] | None = None) -> None:
        """Keep the one signature for ``request_id``, stored at ``at``; for a
        verdict request, beside the rule ids it was signed over (ADR-037 D18)."""
        with self.lock(_LOCK):
            if self.request(request_id) is None:
                raise SigningRefused(f"there is no signing request {request_id!r}")
            rel = f"signatures/{request_id}.json"
            if self.exists(rel):
                raise SigningRefused(f"request {request_id} is signed already")
            if self._sent_back(request_id):
                raise SigningRefused(f"request {request_id} was sent back")
            if self.exists(f"declines/{request_id}.json"):
                raise SigningRefused(f"request {request_id} was declined on the oracle page")
            stored: dict[str, Any] = {**assertion.to_dict(), "at": int(at)}
            if kept is not None:
                stored["kept"] = list(kept)
            self.write(rel, stored)

    def signature(self, request_id: str) -> tuple[Assertion, int] | None:
        raw = self.read(f"signatures/{request_id}.json")
        if raw is None:
            return None
        return Assertion.from_dict(raw), int(raw.get("at", 0))

    # -- a ruling's request declined (ADR-037 D29) --------------------------------------

    def decline(self, request_id: str, note: str | None, *, at: int) -> SigningRequest:
        """Keep the user's no on an open ruling's request, with their note.

        Under the signing lock, so a signature and a decline never both
        stand: refused for no such request, a verdict request (rejected or
        sent back instead), and one signed, spent, expired or declined
        already. The request is neither spent nor marked: :meth:`find` still
        answers it for its digest, and its waiting command reads the
        decline."""
        with self.lock(_LOCK):
            request = self.request(request_id)
            if request is None:
                raise SigningRefused(f"there is no signing request {request_id!r}")
            if request.kind != RULING:
                raise SigningRefused(f"request {request_id} is a review's verdicts; reject "
                                     f"them or send them back instead")
            if request.spent is not None:
                raise SigningRefused(f"request {request_id} was spent already")
            if self.exists(f"signatures/{request_id}.json"):
                raise SigningRefused(f"request {request_id} is signed already")
            if request.expires < at:
                raise SigningRefused(f"request {request_id} expired")
            rel = f"declines/{request_id}.json"
            if self.exists(rel):
                raise SigningRefused(f"request {request_id} was declined already")
            self.write(rel, Decline(at=int(at), note=note or None).to_dict())
        return request

    def declined(self, request_id: str) -> Decline | None:
        """The user's decline of ``request_id``, or ``None``."""
        if not isinstance(request_id, str) or not _ID.fullmatch(request_id):
            return None
        raw = self.read(f"declines/{request_id}.json")
        return Decline.from_dict(raw) if isinstance(raw, dict) else None

    # -- a verdict request's rejections (ADR-037 D18) ----------------------------------

    def _rejections_file(self, request_id: str) -> dict[str, Any]:
        raw = self.read(f"rejections/{request_id}.json", {})
        rejected = raw.get("rejected") if isinstance(raw, dict) else None
        return {"rejected": dict(rejected) if isinstance(rejected, dict) else {},
                "returned": raw.get("returned") if isinstance(raw, dict) else None}

    def _sent_back(self, request_id: str) -> bool:
        return self._rejections_file(request_id)["returned"] is not None

    def _open_verdicts(self, request_id: str) -> SigningRequest:
        request = self.request(request_id)
        if request is None:
            raise SigningRefused(f"there is no signing request {request_id!r}")
        if request.kind != VERDICTS:
            raise SigningRefused(f"request {request_id} is a ruling's; only a verdict is "
                                 f"rejected")
        if request.spent is not None or self.exists(f"signatures/{request_id}.json"):
            raise SigningRefused(f"request {request_id} is decided already")
        if self._sent_back(request_id):
            raise SigningRefused(f"request {request_id} was sent back")
        return request

    def reject(self, request_id: str, rule: str, note: str | None) -> None:
        """Keep the owner's note on one verdict, or with ``None`` keep the
        verdict again; refused once the request is decided."""
        with self.lock(_LOCK):
            request = self._open_verdicts(request_id)
            if rule not in request.rules:
                raise SigningRefused(f"request {request_id} holds no verdict on {rule!r}")
            current = self._rejections_file(request_id)
            if note is None:
                current["rejected"].pop(rule, None)
            else:
                current["rejected"][rule] = note
            self.write(f"rejections/{request_id}.json", current)

    def rejections(self, request_id: str) -> dict[str, str]:
        """Each rejected rule's note, in the order the request lists them."""
        rejected = self._rejections_file(request_id)["rejected"]
        request = self.request(request_id)
        order = request.rules if request is not None else tuple(rejected)
        return {rule: str(rejected[rule]) for rule in order if rule in rejected}

    def send_back(self, request_id: str, *, at: int) -> None:
        """Every verdict rejected: the request goes back unsigned."""
        with self.lock(_LOCK):
            request = self._open_verdicts(request_id)
            current = self._rejections_file(request_id)
            kept = [r for r in request.rules if r not in current["rejected"]]
            if kept:
                raise SigningRefused(
                    f"request {request_id} still keeps {', '.join(kept)}; reject them, or "
                    f"sign what is kept")
            current["returned"] = int(at)
            self.write(f"rejections/{request_id}.json", current)

    def decision(self, request_id: str) -> VerdictDecision | None:
        """What the owner decided on a verdict request, or ``None`` while
        nothing is decided."""
        request = self.request(request_id)
        if request is None:
            return None
        rejected = self.rejections(request_id)
        stored = self.read(f"signatures/{request_id}.json")
        if stored is not None:
            kept = stored.get("kept")
            kept = tuple(str(k) for k in kept) if isinstance(kept, list) else tuple(
                r for r in request.rules if r not in rejected)
            return VerdictDecision(Assertion.from_dict(stored), int(stored.get("at", 0)),
                                   kept, rejected)
        returned = self._rejections_file(request_id)["returned"]
        if returned is not None:
            return VerdictDecision(None, int(returned), (), rejected)
        return None

    # -- the page's registrations --------------------------------------------------

    def issue_challenge(self, *, now: int) -> Issued:
        """A new challenge, kept for ``CHALLENGE_SECONDS``. Every expired one
        goes first: the page fetches options before the tap (BUG_175), so a
        challenge an attempt left behind is never taken and would stay."""
        issued = Issued(id=secrets.token_hex(6), challenge=secrets.token_bytes(32))
        with self.lock(_LOCK):
            for old in self.list_ids("challenges"):
                raw = self.read(f"challenges/{old}.json")
                if not isinstance(raw, dict) or int(raw.get("expires", 0)) < now:
                    self.delete(f"challenges/{old}.json")
            self.write(f"challenges/{issued.id}.json", {
                "challenge": b64url(issued.challenge),
                "expires": int(now) + CHALLENGE_SECONDS})
        return issued

    def take_challenge(self, challenge_id: str, *, now: int) -> bytes | None:
        """The challenge once, if it has not expired; it is gone after."""
        if not isinstance(challenge_id, str) or not _ID.fullmatch(challenge_id):
            return None
        rel = f"challenges/{challenge_id}.json"
        with self.lock(_LOCK):
            raw = self.read(rel)
            if raw is None:
                return None
            self.delete(rel)
        if int(raw.get("expires", 0)) < now:
            return None
        return unb64url(raw.get("challenge"))

    def add_registration(
        self, *, name: str, key_id: str, public_key: str, rp_id: str, now: int
    ) -> dict[str, Any]:
        # The nonce an approval on the page signs (ADR-037 D12), filed with it.
        entry = {"id": secrets.token_hex(6), "name": name, "key_id": key_id,
                 "public_key": public_key, "rp_id": rp_id, "created": int(now),
                 "nonce": b64url(secrets.token_bytes(32))}
        with self.lock(_LOCK):
            self.write(f"registrations/{entry['id']}.json", entry)
        return entry

    def registration(self, pending_id: str) -> dict[str, Any] | None:
        if not isinstance(pending_id, str) or not _ID.fullmatch(pending_id):
            return None
        return self.read(f"registrations/{pending_id}.json")

    def registrations(self) -> list[dict[str, Any]]:
        found = [self.registration(pid) for pid in self.list_ids("registrations")]
        return sorted((r for r in found if r), key=lambda r: (r.get("created", 0), r["id"]))

    def drop_registration(self, pending_id: str) -> bool:
        with self.lock(_LOCK):
            return self.delete(f"registrations/{pending_id}.json")


def signing_home(env=None) -> SigningHome:
    """The signing home under the one resolution of the invariant home."""
    return SigningHome(invariant_home(env) / SIGNING_DIR)


@dataclass(frozen=True)
class LogRecords:
    """The log as read (DEC_ADR_037_I2): each record's raw line by its id, in
    the order written, and how many non-empty lines did not read as one."""

    by_id: Mapping[str, tuple[Mapping[str, Any], ...]]
    unreadable: int


class RulingLog:
    """A project's append-only ``signed-rulings.jsonl`` (ADR-037 D4)."""

    def __init__(self, path: Path, admit: Callable[[list[Path]], None] | None = None) -> None:
        self.path = Path(path)
        self.admit = admit

    def append(self, record: SignedRecord) -> None:
        if self.admit is not None:
            self.admit([self.path])
        line = canonical_json(record.to_dict()).decode("utf-8")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError as exc:
            raise StateError(f"cannot append to {self.path}: {exc}") from exc

    def records(self) -> LogRecords:
        """Every line read, kept raw for ``core/signing.read_record``; no file
        is no record. A line that is not a JSON object naming an ``id`` is
        counted, never raised: the landing names it only for a ruling that
        needs it. :class:`StateError` when the file exists and cannot be read."""
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return LogRecords({}, 0)
        except (OSError, UnicodeDecodeError) as exc:
            raise StateError(f"cannot read {self.path}: {exc}") from exc
        found: dict[str, list[Mapping[str, Any]]] = {}
        unreadable = 0
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except ValueError:
                raw = None
            if not isinstance(raw, dict) or not isinstance(raw.get("id"), str):
                unreadable += 1
                continue
            found.setdefault(raw["id"], []).append(raw)
        return LogRecords({k: tuple(v) for k, v in found.items()}, unreadable)
