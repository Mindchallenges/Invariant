"""A passkey made in the test: a P-256 key that answers WebAuthn as a browser would.

ADR-037 increment 1. It writes real authenticator data, real client data and a
real CBOR attestation object, and signs with ``cryptography``, so the code
under test verifies exactly what a phone sends. Every value is synthetic.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import struct
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

RP_ID = "mac.example.ts.net"
ORIGIN = f"https://{RP_ID}:7341"

UP, UV, AT = 0x01, 0x04, 0x40


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def cbor(value: Any) -> bytes:
    """Just enough CBOR for an attestation object and a COSE key."""
    if value is False:
        return b"\xf4"
    if value is True:
        return b"\xf5"
    if value is None:
        return b"\xf6"
    if isinstance(value, int):
        return _head(0, value) if value >= 0 else _head(1, -1 - value)
    if isinstance(value, bytes):
        return _head(2, len(value)) + value
    if isinstance(value, str):
        raw = value.encode("utf-8")
        return _head(3, len(raw)) + raw
    if isinstance(value, list):
        return _head(4, len(value)) + b"".join(cbor(v) for v in value)
    if isinstance(value, dict):
        return _head(5, len(value)) + b"".join(cbor(k) + cbor(v) for k, v in value.items())
    raise TypeError(type(value))


def _head(major: int, n: int) -> bytes:
    if n < 24:
        return bytes([(major << 5) | n])
    if n < 256:
        return bytes([(major << 5) | 24, n])
    if n < 65536:
        return bytes([(major << 5) | 25]) + struct.pack(">H", n)
    if n < 2**32:
        return bytes([(major << 5) | 26]) + struct.pack(">I", n)
    return bytes([(major << 5) | 27]) + struct.pack(">Q", n)


class Authenticator:
    """One passkey on one phone."""

    def __init__(self, rp_id: str = RP_ID) -> None:
        self.rp_id = rp_id
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.credential = os.urandom(16)
        self.count = 0

    @property
    def key_id(self) -> str:
        return b64url(self.credential)

    @property
    def point(self) -> bytes:
        numbers = self.key.public_key().public_numbers()
        return b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")

    @property
    def public_key(self) -> str:
        return b64url(self.point)

    def cose(self) -> dict:
        numbers = self.key.public_key().public_numbers()
        return {1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, "big"),
                -3: numbers.y.to_bytes(32, "big")}

    def client_data(self, kind: str, challenge: bytes, origin: str = ORIGIN) -> bytes:
        return json.dumps({"type": kind, "challenge": b64url(challenge), "origin": origin,
                           "crossOrigin": False}).encode("utf-8")

    def auth_data(self, flags: int, rp_id: str | None = None, attested: bytes = b"") -> bytes:
        self.count += 1
        rp_hash = hashlib.sha256((rp_id or self.rp_id).encode("utf-8")).digest()
        return rp_hash + bytes([flags]) + struct.pack(">I", self.count) + attested

    def create(self, challenge: bytes, *, flags: int = UP | UV | AT, rp_id: str | None = None,
               origin: str = ORIGIN, kind: str = "webauthn.create", cose: dict | None = None,
               fmt: str = "none") -> tuple[bytes, bytes]:
        """``(attestation object, client data JSON)`` as ``credentials.create`` gives them."""
        attested = (b"\x00" * 16 + struct.pack(">H", len(self.credential)) + self.credential
                    + cbor(cose if cose is not None else self.cose()))
        data = self.auth_data(flags, rp_id, attested if flags & AT else b"")
        return (cbor({"fmt": fmt, "attStmt": {}, "authData": data}),
                self.client_data(kind, challenge, origin))

    def get(self, challenge: bytes, *, flags: int = UP | UV, rp_id: str | None = None,
            origin: str = ORIGIN, kind: str = "webauthn.get") -> dict[str, str]:
        """The assertion ``credentials.get`` gives, as the page posts it."""
        data = self.auth_data(flags, rp_id)
        client = self.client_data(kind, challenge, origin)
        signature = self.key.sign(data + hashlib.sha256(client).digest(),
                                  ec.ECDSA(hashes.SHA256()))
        return {"key_id": self.key_id, "authenticator_data": b64url(data),
                "client_data_json": b64url(client), "signature": b64url(signature)}
