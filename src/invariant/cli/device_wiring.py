"""What the app's trusted devices ask of this Mac (ADR-045 I19B), beside ``cli/main.py``.

:class:`PairedDevices` fills the port ``DeviceDesk`` of ``oracle/phones``, which only the
composition root may import, over the store of the devices and the list of what was always
allowed from one. It gives facts and words nothing. It knows a code by its id alone.
"""

from __future__ import annotations

from collections.abc import Sequence
from http import HTTPStatus
from typing import Any

from ..oracle.devices import Device, DeviceStore
from ..oracle.phonerules import GONE, PhoneRule, PhoneRuleDesk

#: What the page's own desk answers a removal with, as the feature names it.
_TAKEN_BACK = {HTTPStatus.FORBIDDEN: "old", HTTPStatus.NOT_FOUND: "gone",
               HTTPStatus.CONFLICT: "failed"}


class PairedDevices:
    """``oracle/phones.DeviceDesk`` over this Mac's own files: an Adapter
    (``patterns.rst#gof.adapter``). ``rules`` is a desk of its own, so that a permission
    asked about in the app and today's page do not end each other's number."""

    def __init__(self, store: DeviceStore, rules: PhoneRuleDesk) -> None:
        self._store = store
        self._rules = rules

    def devices(self) -> Sequence[Device]:
        return self._store.devices()

    def permissions(self) -> Sequence[PhoneRule]:
        return self._rules.book.rules()

    def nonce(self, device: Any) -> str:
        return self._rules.listing(device)["nonce"]

    def take_back(self, device: Any, permission: str, nonce: str) -> str:
        status, body = self._rules.remove(device, permission, nonce)
        if status != HTTPStatus.OK:
            return _TAKEN_BACK[HTTPStatus(status)]
        return "gone" if body["outcome"] == GONE else "removed"

    def trusted_with(self, pairing: str) -> Device | None:
        return self._store.trusted_with(pairing)

    def is_open(self, pairing: str) -> bool:
        return self._store.is_open(pairing)

    def stop(self, pairing: str) -> None:
        self._store.stop(pairing)
