"""What a signed ruling is, and how it is checked (ADR-037 D5).

A command that records the user's ruling on a guideline may be confirmed by a
signature from the user's passkey instead of a ``y`` at a terminal (ADR-037
ruling 1). This module holds every pure part of that: no file, no clock, no
network.

* **The planned confirmation** (:class:`Confirmation`) is what the command
  would do: its name, the project, each file it writes with the SHA-256 of its
  text before and after, the lines it shows, its question and its payload.
  Its digest is the SHA-256 of its canonical JSON, so a different plan is a
  different digest.
* **The challenge** the passkey signs is ``sha256(digest|nonce|who|when)``
  (:func:`challenge`): the plan, a one-use nonce, the signer and the request's
  time.
* **The WebAuthn checks.** :func:`read_registration` reads a passkey the page
  created (the attestation object and the client data) into a
  :class:`Credential`; :func:`verify_assertion` checks a signature the page
  posted against a signer's key. The CBOR an authenticator writes is read by
  :func:`read_cbor`; every cryptographic step is ``hashlib``'s or
  ``cryptography``'s (ADR-037 ruling 3).
* **A further key's approval** (ADR-037 D12). :class:`Registration` is a
  pending registration as a value: the plan a key of its own name signs to
  approve it, that plan's digest and D5's challenge over it, its expiry, and
  the signer it becomes.
* **A part** (ADR-045 I17). :class:`Part` is one project's share of a change
  that one signature allows in several. The signed plan names none of them,
  only each part's fingerprint, and each project's log gets its own part.
* **A decline** (ADR-037 D29, D31). :class:`Decline` is a ruling's request
  the user declined on the page, with their note; :class:`SigningDeclined`
  is the refusal a waiting command answers with for it.
* **The other ways** (ADR-044 D7, D8). A request may carry ``choices``, the
  ways its case can be settled, beside its plan and so in no digest,
  challenge or record; a decline may name the one the user wants instead.

Every refusal is a :class:`SigningRefused` naming why.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import secrets
import struct
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any
from urllib.parse import urlsplit

from . import routes
from .errors import InvariantError

#: How often a waiting command reads the signing home (ADR-037 D1).
POLL_SECONDS = 2.0
#: How long a signing request may be signed after it is filed (ADR-037 D1).
REQUEST_HOURS = 24
#: How long a creation challenge the page issued is good for (ADR-037 D8).
CHALLENGE_SECONDS = 300
#: The wait for a signature when the user config names none (ADR-037 ruling 1).
DEFAULT_WAIT_MINUTES = 10

#: The authenticator data's flags (WebAuthn, "Authenticator Data").
FLAG_UP = 0x01
FLAG_UV = 0x04
FLAG_AT = 0x40

#: COSE: key type EC2, algorithm ES256, curve P-256, and their labels.
_COSE_KTY, _COSE_ALG, _COSE_CRV, _COSE_X, _COSE_Y = 1, 3, -1, -2, -3
_EC2, _ES256, _P256 = 2, -7, 1

#: What a record id is: ``sr-`` and the request's twelve hex digits.
RECORD_PREFIX = "sr-"


class SigningRefused(InvariantError):
    """A signature, a registration or a request does not hold; nothing is written."""

    exit_code = 1


class SigningDeclined(SigningRefused):
    """The user declined the request on the oracle page (ADR-037 rulings 27
    and 28, D31): nothing is written, and ``note`` is what they said, if
    anything, ``route`` the way they want instead, if they named one. A caller
    tells it from every other refusal by its type."""

    def __init__(self, request: str, note: str | None = None,
                 route: Mapping[str, Any] | None = None) -> None:
        said = f": {note}" if note else ""
        super().__init__(f"declined on the oracle page{said}")
        self.request = request
        self.note = note or None
        self.route = route


# -- encodings ------------------------------------------------------------------------


def b64url(data: bytes) -> str:
    """``data`` in unpadded base64url, as WebAuthn spells bytes."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64url(text: Any) -> bytes:
    """The bytes of an unpadded base64url string; :class:`SigningRefused` otherwise."""
    if not isinstance(text, str):
        raise SigningRefused("a binary field is not a base64url string")
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except (binascii.Error, ValueError) as exc:
        raise SigningRefused(f"{text[:16]!r} is not base64url") from exc


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: Any) -> bytes:
    """Keys sorted, no whitespace, UTF-8: one spelling for one value."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


# -- the planned confirmation ---------------------------------------------------------


@dataclass(frozen=True)
class FileChange:
    """One file the command writes: its path, relative to the working
    directory, and the SHA-256 of its text before and after (``None`` where
    there is none)."""

    path: str
    before: str | None
    after: str | None

    def to_dict(self) -> dict[str, Any]:
        return {"path": self.path, "before": self.before, "after": self.after}


def file_change(path: str, before: str | None, after: str | None) -> FileChange:
    """A :class:`FileChange` from the two texts as the plan holds them."""

    def digest(text: str | None) -> str | None:
        return None if text is None else sha256_hex(text.encode("utf-8"))

    return FileChange(path=path, before=digest(before), after=digest(after))


@dataclass(frozen=True)
class Confirmation:
    """What a ruling command would do, as the user is asked to confirm it."""

    command: str
    project: str
    files: tuple[FileChange, ...]
    shown: tuple[str, ...]
    question: str
    payload: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "command": self.command, "project": self.project,
            "files": [f.to_dict() for f in self.files], "shown": list(self.shown),
            "question": self.question, "payload": json.loads(canonical_json(self.payload)),
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> Confirmation:
        return cls(
            command=raw["command"], project=raw["project"],
            files=tuple(FileChange(f["path"], f["before"], f["after"]) for f in raw["files"]),
            shown=tuple(raw["shown"]), question=raw["question"], payload=dict(raw["payload"]),
        )

    def canonical(self) -> bytes:
        return canonical_json(self.to_dict())

    def digest(self) -> str:
        return sha256_hex(self.canonical())


def challenge(digest: str, nonce: str, who: str, when: int) -> bytes:
    """What the passkey signs: ``sha256(digest|nonce|who|when)``."""
    return hashlib.sha256(f"{digest}|{nonce}|{who}|{int(when)}".encode()).digest()


# -- signers, requests and records -----------------------------------------------------


_SIGNER_KEYS = ("name", "key_id", "public_key", "rp_id", "added")


@dataclass(frozen=True)
class Signer:
    """A registered signer's key, as the user config holds it (ADR-037 D2)."""

    name: str
    key_id: str
    public_key: str
    rp_id: str
    added: str

    def to_dict(self) -> dict[str, str]:
        return {key: getattr(self, key) for key in _SIGNER_KEYS}

    @classmethod
    def from_dict(cls, raw: Any) -> Signer:
        return cls(**_strings(raw, _SIGNER_KEYS, "a signer"))


@dataclass(frozen=True)
class Credential:
    """A passkey the page created, as :func:`read_registration` read it."""

    key_id: str
    public_key: str
    rp_id: str


_ASSERTION_KEYS = ("key_id", "authenticator_data", "client_data_json", "signature")


@dataclass(frozen=True)
class Assertion:
    """What ``navigator.credentials.get`` answered, every field base64url."""

    key_id: str
    authenticator_data: str
    client_data_json: str
    signature: str

    def to_dict(self) -> dict[str, str]:
        return {key: getattr(self, key) for key in _ASSERTION_KEYS}

    @classmethod
    def from_dict(cls, raw: Any) -> Assertion:
        return cls(**_strings(raw, _ASSERTION_KEYS, "an assertion"))


def _strings(raw: Any, keys: tuple[str, ...], what: str) -> dict[str, str]:
    if not isinstance(raw, Mapping):
        raise SigningRefused(f"{what} must be a mapping of {', '.join(keys)}")
    found = {key: raw.get(key) for key in keys}
    bad = [key for key, value in found.items() if not isinstance(value, str) or not value]
    if bad:
        raise SigningRefused(f"{what} needs {', '.join(bad)}, each a non-empty string")
    return found  # type: ignore[return-value]


_PART_TEXTS = ("project", "file", "digits")
#: The payload's key that holds the fingerprint of each part.
PARTS_KEY = "parts"
_PART_DIGITS = 16


@dataclass(frozen=True)
class Part:
    """One project's share of a signed change (a value object, ADR-045 I17):
    who it is, its file with the SHA-256 of the text before and after, and
    random digits, which keep a reader of one project's log from finding out
    another by trying names."""

    project: str
    file: str
    before: str | None
    after: str | None
    digits: str

    @classmethod
    def of(cls, project: str, file: str, before: str | None, after: str | None) -> Part:
        """The part of a file whose texts are ``before`` and ``after``."""
        change = file_change(file, before, after)
        return cls(project, file, change.before, change.after,
                   "".join(secrets.choice("0123456789") for _ in range(_PART_DIGITS)))

    def to_dict(self) -> dict[str, Any]:
        return {"project": self.project, "file": self.file, "before": self.before,
                "after": self.after, "digits": self.digits}

    @classmethod
    def from_dict(cls, raw: Any) -> Part:
        texts = _strings(raw, _PART_TEXTS, "a part")
        sums = {name: raw.get(name) for name in ("before", "after")}
        if any(value is not None and not isinstance(value, str) for value in sums.values()):
            raise SigningRefused("a part's before and after are each a fingerprint or null")
        return cls(**texts, **sums)

    def fingerprint(self) -> str:
        return sha256_hex(canonical_json(self.to_dict()))


_RECORD_TEXTS = ("id", "digest", "who", "nonce", "key_id", "authenticator_data",
                 "client_data_json", "signature")


@dataclass(frozen=True)
class SignedRecord:
    """One signed ruling, as the log keeps it (ADR-037 D5)."""

    id: str
    digest: str
    who: str
    when: int
    nonce: str
    key_id: str
    authenticator_data: str
    client_data_json: str
    signature: str
    plan: Mapping[str, Any]
    #: The share of the project whose log holds it, for a change over several.
    part: Part | None = None

    def with_part(self, part: Part) -> SignedRecord:
        """The record as the log of the project ``part`` is about keeps it."""
        return replace(self, part=part)

    def to_dict(self) -> dict[str, Any]:
        body = {
            "id": self.id, "digest": self.digest, "who": self.who, "when": self.when,
            "nonce": self.nonce, "key_id": self.key_id,
            "authenticator_data": self.authenticator_data,
            "client_data_json": self.client_data_json, "signature": self.signature,
            "plan": dict(self.plan),
        }
        return body if self.part is None else {**body, "part": self.part.to_dict()}

    @classmethod
    def from_dict(cls, raw: Any) -> SignedRecord:
        """The record a log line holds; :class:`SigningRefused` naming a field
        missing or mistyped (DEC_ADR_037_I2)."""
        if not isinstance(raw, Mapping):
            raise SigningRefused("a signed record must be a mapping")
        fields = _strings(raw, _RECORD_TEXTS, "a signed record")
        when, plan = raw.get("when"), raw.get("plan")
        if isinstance(when, bool) or not isinstance(when, int):
            raise SigningRefused("a signed record needs when, a whole number of seconds")
        if not isinstance(plan, Mapping):
            raise SigningRefused("a signed record needs plan, a mapping")
        part = Part.from_dict(raw["part"]) if raw.get("part") is not None else None
        return cls(when=when, plan=dict(plan), part=part, **fields)

    def assertion(self) -> Assertion:
        return Assertion(self.key_id, self.authenticator_data, self.client_data_json,
                         self.signature)


def _mapping_or_none(raw: Any) -> dict[str, Any] | None:
    """What stands beside a plan or a decline, ``None`` where there is none:
    what is signed does not rest on it, so nothing is refused for its sake."""
    return dict(raw) if isinstance(raw, Mapping) else None


@dataclass(frozen=True)
class SigningRequest:
    """A confirmation waiting for its signature (ADR-037 D1, D8)."""

    id: str
    digest: str
    nonce: str
    who: str
    when: int
    expires: int
    keys: tuple[str, ...]
    rp_id: str
    plan: Mapping[str, Any]
    #: The record id once a command spent the request, else ``None``.
    spent: str | None = None
    #: Each project's share, for a change over several: on this Mac alone.
    parts: tuple[Part, ...] = ()
    #: The run of the oracle page that filed it, whose user is looking at it.
    run: str | None = None
    #: The ways its case can be settled, as ``core/routes`` answers them, with
    #: ``way``, the id of the one asked for. Not part of the plan (ADR-044 D7).
    choices: Mapping[str, Any] | None = None

    def instead(self, way: str) -> dict[str, Any]:
        """The way the user asks for in place of this request's (ADR-044 D8);
        :class:`SigningRefused` where it cannot be asked for."""
        asked = routes.instead(self.choices, way, request=self.id, who=self.who)
        if isinstance(asked, str):
            raise SigningRefused(asked)
        return asked

    def challenge(self) -> bytes:
        """What the passkey signs: D5's challenge over the plan's digest."""
        return challenge(self.digest, self.nonce, self.who, self.when)

    def record(self, assertion: Assertion) -> SignedRecord:
        return SignedRecord(
            id=RECORD_PREFIX + self.id, digest=self.digest, who=self.who, when=self.when,
            nonce=self.nonce, key_id=assertion.key_id,
            authenticator_data=assertion.authenticator_data,
            client_data_json=assertion.client_data_json, signature=assertion.signature,
            plan=dict(self.plan),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "digest": self.digest, "nonce": self.nonce, "who": self.who,
            "when": self.when, "expires": self.expires, "keys": list(self.keys),
            "rp_id": self.rp_id, "plan": dict(self.plan), "spent": self.spent,
            **({"parts": [part.to_dict() for part in self.parts]} if self.parts else {}),
            **({"run": self.run} if self.run is not None else {}),
            **({"choices": dict(self.choices)} if self.choices is not None else {}),
        }

    @classmethod
    def from_dict(cls, raw: Any) -> SigningRequest:
        """The request a file holds; a ``kind`` an earlier version wrote for
        the retired verdict request (ADR-040 I5) is not read."""
        try:
            return cls(
                id=str(raw["id"]), digest=str(raw["digest"]), nonce=str(raw["nonce"]),
                who=str(raw["who"]), when=int(raw["when"]), expires=int(raw["expires"]),
                keys=tuple(str(k) for k in raw["keys"]), rp_id=str(raw["rp_id"]),
                plan=dict(raw["plan"]), spent=raw.get("spent"),
                parts=tuple(Part.from_dict(part) for part in raw.get("parts") or ()),
                run=raw.get("run"), choices=_mapping_or_none(raw.get("choices")),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise SigningRefused(f"a signing request cannot be read: {exc}") from exc


@dataclass(frozen=True)
class Decline:
    """A ruling's request declined on the page (ADR-037 D29): when, the user's
    note, ``None`` when they wrote none, and the way they want instead, ``None``
    when they named none (ADR-044 D8). A value object."""

    at: int
    note: str | None = None
    #: ``id``, ``title`` and ``command``, as :meth:`SigningRequest.instead` answers.
    route: Mapping[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        body = {"at": int(self.at), "note": self.note}
        return body if self.route is None else {**body, "route": dict(self.route)}

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> Decline:
        note = raw.get("note")
        return cls(at=int(raw.get("at", 0)), note=note if isinstance(note, str) and note
                   else None, route=_mapping_or_none(raw.get("route")))


_REGISTRATION_TEXTS = ("id", "name", "key_id", "public_key", "rp_id")


@dataclass(frozen=True)
class Registration:
    """A passkey the page filed, waiting to become a signer (ADR-037 D2, D12).

    Its *approval* is what a key already registered under the same name signs
    on the page (ruling 5): the plan ``{approve, name, key_id, public_key,
    rp_id}``, digested as D5 digests a planned confirmation, and D5's
    challenge over that digest, the registration's ``nonce``, its ``name`` and
    its ``created`` time. A registration filed before increment 3 carries no
    nonce and has no challenge; ``guidelines signer add`` still takes it."""

    id: str
    name: str
    key_id: str
    public_key: str
    rp_id: str
    created: int
    nonce: str | None = None

    @classmethod
    def from_dict(cls, raw: Any) -> Registration:
        fields = _strings(raw, _REGISTRATION_TEXTS, "a pending registration")
        created, nonce = raw.get("created"), raw.get("nonce")
        if isinstance(created, bool) or not isinstance(created, int):
            raise SigningRefused("a pending registration needs created, a whole number of "
                                 "seconds")
        if nonce is not None and (not isinstance(nonce, str) or not nonce):
            raise SigningRefused("a pending registration's nonce must be a non-empty string")
        return cls(created=created, nonce=nonce, **fields)

    @property
    def expires(self) -> int:
        """Until when the page may approve it (D5's expiry, ``REQUEST_HOURS``)."""
        return self.created + REQUEST_HOURS * 3600

    def plan(self) -> dict[str, str]:
        return {"approve": self.id, "name": self.name, "key_id": self.key_id,
                "public_key": self.public_key, "rp_id": self.rp_id}

    def digest(self) -> str:
        return sha256_hex(canonical_json(self.plan()))

    def challenge(self) -> bytes:
        """What an approving key signs; :class:`SigningRefused` with no nonce."""
        if self.nonce is None:
            raise SigningRefused(
                f"registration {self.id} carries no nonce (it was filed before a key could "
                f"be approved on the page), so only a terminal can add it")
        return challenge(self.digest(), self.nonce, self.name, self.created)

    def signer(self, today: str) -> Signer:
        return Signer(name=self.name, key_id=self.key_id, public_key=self.public_key,
                      rp_id=self.rp_id, added=today)


# -- CBOR -----------------------------------------------------------------------------


def read_cbor(data: bytes) -> Any:
    """The one CBOR item ``data`` holds, every byte of it (RFC 8949, the
    definite-length subset an authenticator writes)."""
    value, end = cbor_item(data, 0)
    if end != len(data):
        raise SigningRefused("the CBOR holds bytes after its item")
    return value


def cbor_item(data: bytes, at: int) -> tuple[Any, int]:
    """The CBOR item at ``at`` and the offset after it."""
    if at >= len(data):
        raise SigningRefused("the CBOR ends early")
    head = data[at]
    major, info = head >> 5, head & 0x1F
    at += 1
    if major == 7:
        simple = {20: False, 21: True, 22: None}
        if info not in simple:
            raise SigningRefused(f"the CBOR holds a simple value or float ({info}) it may not")
        return simple[info], at
    if info < 24:
        n = info
    elif info in (24, 25, 26, 27):
        size = 1 << (info - 24)
        if at + size > len(data):
            raise SigningRefused("the CBOR ends early")
        n = int.from_bytes(data[at:at + size], "big")
        at += size
    else:
        raise SigningRefused("the CBOR holds an indefinite length, which is not read")
    if major == 0:
        return n, at
    if major == 1:
        return -1 - n, at
    if major in (2, 3):
        if at + n > len(data):
            raise SigningRefused("the CBOR ends early")
        raw = data[at:at + n]
        if major == 2:
            return raw, at + n
        try:
            return raw.decode("utf-8"), at + n
        except UnicodeDecodeError as exc:
            raise SigningRefused("the CBOR holds a text that is not UTF-8") from exc
    if major == 4:
        items = []
        for _ in range(n):
            item, at = cbor_item(data, at)
            items.append(item)
        return items, at
    if major == 5:
        mapping: dict[Any, Any] = {}
        for _ in range(n):
            key, at = cbor_item(data, at)
            if isinstance(key, (dict, list)):
                raise SigningRefused("the CBOR holds a map key that is not a scalar")
            mapping[key], at = cbor_item(data, at)
        return mapping, at
    raise SigningRefused(f"the CBOR holds a tag ({major}), which is not read")


# -- WebAuthn -------------------------------------------------------------------------


def origin_matches(origin: Any, rp_id: str) -> bool:
    """``origin`` is ``https`` on the RP id's host, on any port."""
    if not isinstance(origin, str):
        return False
    parts = urlsplit(origin)
    return parts.scheme == "https" and (parts.hostname or "") == rp_id.lower()


def _client_data(raw: bytes, kind: str, rp_id: str, expected: bytes) -> None:
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise SigningRefused("the client data is not JSON") from exc
    if not isinstance(data, dict):
        raise SigningRefused("the client data is not a JSON object")
    if data.get("type") != kind:
        raise SigningRefused(f"the client data's type is {data.get('type')!r}, not {kind}")
    if data.get("challenge") != b64url(expected):
        raise SigningRefused("the client data answers another challenge")
    if not origin_matches(data.get("origin"), rp_id):
        raise SigningRefused(
            f"the client data's origin {data.get('origin')!r} is not https on {rp_id}")


def _authenticator_flags(data: bytes, rp_id: str) -> int:
    if len(data) < 37:
        raise SigningRefused("the authenticator data is shorter than 37 bytes")
    if data[:32] != hashlib.sha256(rp_id.encode("utf-8")).digest():
        raise SigningRefused(f"the authenticator data's RP id hash is not {rp_id}'s")
    flags = data[32]
    if not flags & FLAG_UP:
        raise SigningRefused("the authenticator saw no user presence")
    if not flags & FLAG_UV:
        raise SigningRefused("the authenticator did no user verification")
    return flags


def _cose_point(key: Any) -> bytes:
    if not isinstance(key, dict) or key.get(_COSE_KTY) != _EC2:
        raise SigningRefused("the credential's key is not an EC2 key")
    if key.get(_COSE_ALG) != _ES256 or key.get(_COSE_CRV) != _P256:
        raise SigningRefused("the credential's key is not ES256 on P-256")
    x, y = key.get(_COSE_X), key.get(_COSE_Y)
    if not (isinstance(x, bytes) and isinstance(y, bytes) and len(x) == len(y) == 32):
        raise SigningRefused("the credential's key does not carry two 32-byte coordinates")
    point = b"\x04" + x + y
    _public_key(point)
    return point


def _public_key(point: bytes):
    from cryptography.hazmat.primitives.asymmetric import ec

    try:
        return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), point)
    except ValueError as exc:
        raise SigningRefused("the public key is not a point on P-256") from exc


def read_registration(
    attestation_object: bytes, client_data_json: bytes, *, rp_id: str, challenge: bytes
) -> Credential:
    """A passkey the page created, checked (ADR-037 D9): the client data's
    type, challenge and origin, the RP id hash, the user present, user
    verified and attested-data flags, and the COSE key. The attestation
    statement is not checked: a key is trusted once the user adds it."""
    _client_data(client_data_json, "webauthn.create", rp_id, challenge)
    try:
        attestation = read_cbor(attestation_object)
    except SigningRefused as exc:
        raise SigningRefused(f"the attestation object cannot be read: {exc}") from exc
    if not isinstance(attestation, dict) or not isinstance(attestation.get("authData"), bytes):
        raise SigningRefused("the attestation object carries no authenticator data")
    data = attestation["authData"]
    flags = _authenticator_flags(data, rp_id)
    if not flags & FLAG_AT:
        raise SigningRefused("the authenticator data carries no attested credential")
    if len(data) < 55:
        raise SigningRefused("the authenticator data's attested credential is cut short")
    (length,) = struct.unpack(">H", data[53:55])
    credential = data[55:55 + length]
    if len(credential) != length or not length:
        raise SigningRefused("the authenticator data's credential id is cut short")
    key, _end = cbor_item(data, 55 + length)
    return Credential(key_id=b64url(credential), public_key=b64url(_cose_point(key)),
                      rp_id=rp_id)


def verify_assertion(
    assertion: Assertion, public_key: str, *, rp_id: str, challenge: bytes
) -> None:
    """Check a signature the page posted (ADR-037 D5); :class:`SigningRefused`
    naming the first thing that does not hold."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec

    client = unb64url(assertion.client_data_json)
    data = unb64url(assertion.authenticator_data)
    _client_data(client, "webauthn.get", rp_id, challenge)
    _authenticator_flags(data, rp_id)
    key = _public_key(unb64url(public_key))
    try:
        key.verify(unb64url(assertion.signature), data + hashlib.sha256(client).digest(),
                   ec.ECDSA(hashes.SHA256()))
    except InvalidSignature as exc:
        raise SigningRefused("the signature does not verify with the signer's key") from exc



# -- a logged record, verified again at the landing (DEC_ADR_037_I2) -------------------


def read_record(raw: Any) -> SignedRecord:
    """A :class:`SignedRecord` from one line of the log; :class:`SigningRefused`
    naming what is missing or mistyped."""
    return SignedRecord.from_dict(raw)


def own_part(record: SignedRecord, project: str) -> Part:
    """The share of ``project`` in a record its log holds (ADR-045 I17), once
    :func:`verify_record` said the record holds; :class:`SigningRefused` where
    it has none, is another project's, or was not signed for."""
    part = record.part
    if part is None:
        raise SigningRefused(f"record {record.id} names no part, so it is not this project's")
    if part.project != project:
        raise SigningRefused(f"record {record.id} is another project's")
    payload = record.plan.get("payload")
    covered = payload.get(PARTS_KEY) if isinstance(payload, Mapping) else None
    if not isinstance(covered, list) or part.fingerprint() not in covered:
        raise SigningRefused(
            f"record {record.id}'s part is not one the signature covers, so it was changed "
            f"after it was signed")
    return part


def verify_record(record: SignedRecord, signers: Sequence[Signer]) -> Signer:
    """Verify a logged record on its own (ADR-037 D5, DEC_ADR_037_I2): its
    plan digests to its digest, ``who`` holds the key it was signed with, and
    the assertion verifies with that key over the challenge. The signer's key
    that verified it; :class:`SigningRefused` naming the first thing that does
    not hold."""
    try:
        digest = Confirmation.from_dict(record.plan).digest()
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise SigningRefused(f"record {record.id}'s plan cannot be read: {exc!r}") from exc
    if digest != record.digest:
        raise SigningRefused(
            f"record {record.id}'s plan does not digest to its digest, so the plan was "
            f"altered after it was signed")
    names = [s for s in signers if s.name == record.who]
    if not names:
        raise SigningRefused(
            f"record {record.id} is signed by {record.who!r}, who is not among the signers "
            f"of this machine's user config (signing.signers), so it cannot be verified here")
    key = next((s for s in names if s.key_id == record.key_id), None)
    if key is None:
        raise SigningRefused(
            f"record {record.id} was signed with a key that is not one of "
            f"{record.who}'s registered keys")
    try:
        verify_assertion(record.assertion(), key.public_key, rp_id=key.rp_id,
                         challenge=challenge(record.digest, record.nonce,
                                             record.who, record.when))
    except SigningRefused as exc:
        raise SigningRefused(
            f"record {record.id} does not verify over its challenge: {exc}") from exc
    return key
