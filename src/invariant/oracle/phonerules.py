"""Every "always allow" given from a phone, and its removal (ADR-029 increment 6).

ADR-029 ruling 12 made revocation the main control over what a paired phone
may do, and asked for one more: every "allow always" given from the page is
recorded, listed on the page and in the CLI, and removable (D9, D54). This
module is that list.

* **The record** is ``<oracle home>/web/phone-rules.json``, a record beside
  ``devices.json``: one entry per rule an always answered from the page left
  in a Claude settings file, with the device, the project, the session, the
  window, the exact rule, the file it is in and when (:class:`PhoneRules`). It
  is written by ``oracle/talk`` once an always's receipt found its rule
  (D53). A rule added at the Mac is never in it.
* **Removal** (:func:`remove`) asks the host to take the rule out of the file
  it is in, through the ``remove_rule`` it is handed (the CLI hands
  ``SessionTalk.remove_rule``), and then drops the entry; a rule already gone
  from the file is reported as gone and dropped too. This module never edits
  a settings file itself, and imports nothing from ``hosts/``.
* **The page's removal** (:class:`PhoneRuleDesk`) lists the rules with a
  removal nonce bound to the device, spent by the removal, and writes one
  audit line per removal without the rule's text.

Like ``devices.json`` the file is owner-only from creation, written under its
own lock, refused rather than rewritten when its version is newer or its shape
malformed, and keeps keys it does not know.
"""

from __future__ import annotations

import hmac
import secrets
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from http import HTTPStatus
from pathlib import Path
from typing import Any

from ..core.errors import StateError
from .home import PRIVATE_FILE_MODE, private_dir
from .index import HomeStore

RULES_FILE = "web/phone-rules.json"
VERSION = 1

#: How long the page's removal nonce stays good (ADR-008 D10's confirm).
REMOVAL_TTL = 120.0

#: What a removal came to: taken out of the settings and dropped; already gone
#: from the settings, and dropped; not taken out, and kept; no such entry.
REMOVED = "removed"
GONE = "gone"
FAILED = "failed"
UNKNOWN = "unknown"

#: The entry's fields besides its id and time (ADR-029 D9).
FIELDS = ("device", "device_name", "project", "session", "host", "rule", "settings")


@dataclass(frozen=True)
class PhoneRule:
    """One "always allow" given from a phone."""

    id: str
    device: str
    device_name: str
    project: str
    session: str
    host: str
    rule: str
    settings: str
    at: str

    def to_dict(self) -> dict[str, str]:
        return {"id": self.id, "device": self.device, "device_name": self.device_name,
                "project": self.project, "session": self.session, "host": self.host,
                "rule": self.rule, "settings": self.settings, "at": self.at}


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


def _rule(row: Mapping[str, Any]) -> PhoneRule:
    return PhoneRule(**{name: str(row.get(name) or "") for name in ("id", *FIELDS, "at")})


def _checked(document: Any) -> dict[str, Any]:
    """The stored document, or a refusal of any shape this build cannot read."""
    if not isinstance(document, dict):
        raise StateError(f"{RULES_FILE} is not a JSON object; inspect or remove it")
    version = document.get("version", VERSION)
    if version != VERSION:
        raise StateError(f"{RULES_FILE} is version {version}, and this build reads version "
                         f"{VERSION}; upgrade invariant rather than rewrite it")
    rows = document.get("rules", [])
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise StateError(f"{RULES_FILE} has a malformed rules list; inspect or remove it")
    return document


class PhoneRules:
    """``<home>/web/phone-rules.json``: the rules phones added."""

    def __init__(self, home: Path, clock: Callable[[], float] = time.time,
                 token: Callable[[], str] = lambda: secrets.token_hex(4)) -> None:
        self.home = Path(home)
        self.store = HomeStore(self.home, mode=PRIVATE_FILE_MODE)
        self.clock = clock
        self.token = token

    def rules(self) -> list[PhoneRule]:
        """Every entry, oldest first."""
        return [_rule(row) for row in _checked(self.store.read(RULES_FILE, {})).get("rules", [])]

    def for_device(self, device: str) -> list[PhoneRule]:
        """The entries ``device`` added, for ``oracle web revoke``."""
        return [rule for rule in self.rules() if rule.device == device]

    def _locked(self):
        private_dir((self.home / RULES_FILE).parent)
        return self.store.locked(RULES_FILE, {"version": VERSION})

    def add(self, entry: Mapping[str, Any]) -> PhoneRule:
        """Record ``entry``'s rule with a new id and the time now; one already
        listed for the same rule in the same file is replaced by it."""
        row = {name: str(entry.get(name) or "") for name in FIELDS}
        row["at"] = _iso(self.clock())
        with self._locked() as document:
            rows = _checked(document).setdefault("rules", [])
            taken = {str(r.get("id")) for r in rows}
            ident = self.token()
            while ident in taken:
                ident = self.token()
            rows[:] = [r for r in rows
                       if (r.get("rule"), r.get("settings")) != (row["rule"], row["settings"])]
            rows.append({"id": ident, **row})
        return _rule({"id": ident, **row})

    def drop(self, rule_id: str) -> PhoneRule | None:
        """Forget one entry; ``None`` when there is no such entry."""
        if not self.store.exists(RULES_FILE):
            return None
        dropped: list[dict[str, Any]] = []
        with self._locked() as document:
            rows = _checked(document).setdefault("rules", [])
            dropped = [r for r in rows if r.get("id") == rule_id]
            rows[:] = [r for r in rows if r.get("id") != rule_id]
        return _rule(dropped[0]) if dropped else None


@dataclass(frozen=True)
class Removal:
    """What a removal came to (:data:`REMOVED`, :data:`GONE`, :data:`FAILED`
    or :data:`UNKNOWN`), the entry it named, and why it failed."""

    outcome: str
    rule: PhoneRule | None
    detail: str = ""


def remove(book: PhoneRules, rule_id: str,
           remove_rule: Callable[[str, str], tuple[str, str]]) -> Removal:
    """Take the entry's rule out of its settings file through ``remove_rule``,
    then drop the entry; a rule already gone from the file is dropped too, and
    one that could not be taken out keeps its entry (ADR-029 D54)."""
    found = next((rule for rule in book.rules() if rule.id == rule_id), None)
    if found is None:
        return Removal(UNKNOWN, None)
    try:
        code, detail = remove_rule(found.settings, found.rule)
    except Exception as exc:  # noqa: BLE001 - the entry stays and says why
        code, detail = FAILED, str(exc)
    if code not in (REMOVED, GONE):
        return Removal(FAILED, found, detail or code)
    book.drop(found.id)
    return Removal(code, found)


class PhoneRuleDesk:
    """The page's side of the phone-rule list (ADR-029 D54): the listing with
    a removal nonce bound to the device, and the removal that spends it,
    audited by the entry's id and outcome, never the rule."""

    def __init__(self, book: PhoneRules, remove_rule: Callable[[str, str], tuple[str, str]],
                 audit: Callable[[dict[str, Any]], None],
                 timer: Callable[[], float] = time.monotonic,
                 token: Callable[[], str] = lambda: secrets.token_urlsafe(12)) -> None:
        self.book = book
        self.remove_rule = remove_rule
        self.audit = audit
        self.timer = timer
        self.token = token
        self._nonces: dict[str, tuple[str, float]] = {}

    def count(self) -> int | None:
        """How many rules phones added; ``None`` when the list cannot be read."""
        try:
            return len(self.book.rules())
        except StateError:
            return None

    def listing(self, device: Any) -> dict[str, Any]:
        """Every phone's rules and a removal nonce for ``device``."""
        nonce = self.token()
        self._nonces[device.id] = (nonce, self.timer() + REMOVAL_TTL)
        try:
            rules, error = [rule.to_dict() for rule in self.book.rules()], None
        except StateError as exc:
            rules, error = [], str(exc)
        return {"rules": rules, "error": error, "nonce": nonce, "expires_in": REMOVAL_TTL}

    def remove(self, device: Any, rule_id: Any, nonce: Any) -> tuple[int, dict[str, Any]]:
        """Remove one rule for ``device``, spending its nonce: 200 with the
        outcome, 403 for a nonce that is not its live one, 404 for no such
        rule, 409 for one that could not be taken out."""
        held = self._nonces.pop(device.id, None)
        if (held is None or not isinstance(nonce, str) or not nonce
                or not hmac.compare_digest(held[0], nonce) or held[1] <= self.timer()):
            return HTTPStatus.FORBIDDEN, {"error": "this list is old or already used; nothing "
                                                   "was removed. It reads again"}
        done = remove(self.book, str(rule_id or ""), self.remove_rule)
        if done.outcome == UNKNOWN:
            return HTTPStatus.NOT_FOUND, {"error": "no such phone rule", "outcome": UNKNOWN}
        try:
            self.audit({"event": "rule-removed", "device": device.id,
                        "device_name": device.name, "id": done.rule.id,  # type: ignore[union-attr]
                        "outcome": done.outcome})
        except StateError:
            pass
        if done.outcome == FAILED:
            return HTTPStatus.CONFLICT, {"error": done.detail, "outcome": FAILED}
        return HTTPStatus.OK, {"outcome": done.outcome}
