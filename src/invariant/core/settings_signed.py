"""Whether somebody's word allows a value of a setting (ADR-045 D7, I17).

What the landing, the hook and the page ask of what was kept beside a change:
a signed record, whose plan names the key and the value and whose part is this
project's, or a person's typed yes, which names the value it allows.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from . import rulings
from .settings_orders import canonical
from .signing import SignedRecord, Signer, SigningRefused, own_part, verify_record

#: The command a signed change of a setting is recorded under.
COMMAND = "config set"


def names(plan: Mapping[str, Any], key: str, value: Any) -> bool:
    """Is a signed plan about ``key`` becoming ``value``?"""
    payload = plan.get("payload")
    if plan.get("command") != COMMAND or not isinstance(payload, Mapping):
        return False
    values = payload.get("values")
    return payload.get("key") == key and isinstance(values, list) and (
        canonical(value) in map(canonical, values))


def signed_for(records: Iterable[Mapping[str, Any]], signers: Sequence[Signer], project: str,
               key: str, value: Any) -> tuple[SignedRecord | None, str | None]:
    """The newest record that allows ``key`` to be ``value`` in ``project``, or
    why the one that names it does not hold: altered, by a signer this Mac does
    not know, or another project's. ``(None, None)`` where none names it."""
    why = None
    for raw in reversed(list(records)):
        plan = raw.get("plan")
        if not isinstance(plan, Mapping) or not names(plan, key, value):
            continue
        try:
            record = SignedRecord.from_dict(raw)
            verify_record(record, signers)
            own_part(record, project)
        except SigningRefused as exc:
            why = why or str(exc)
            continue
        return record, None
    return None, why


def confirmed_for(ruled: Mapping[str, Any], key: str, value: Any) -> Mapping[str, Any] | None:
    """The typed yes that allows ``key`` to be ``value``, or ``None``: one to
    another value allows nothing."""
    found = rulings.confirmed(ruled, key)
    return found if found is not None and canonical(found.get(rulings.VALUE)) == canonical(
        value) else None
