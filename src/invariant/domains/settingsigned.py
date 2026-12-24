"""The user's passkey as the way to allow a change of a setting (ADR-045 I17).

One of the two ways of ``domains/settings.Approval``, over the signed route
every ruling takes (``domains/signing``). Its request is found again by the
same change, so a command that was held, or that stopped waiting, goes on where
it was when it is run again.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..core.signing import SigningRefused
from .settings import Granted, NotAllowed, Plan, confirmation, parts_of, today
from .signing import Declined, Held, RulingSigning, Signed, Waiting

REASON = "Signed with the passkey."


@dataclass
class BySignature:
    """Asks for the passkey on the oracle page and waits for it."""

    flow: RulingSigning
    #: The signer asked, ``None`` for the only one.
    to: str | None = None
    reason: str | None = None
    #: The run of the oracle page this belongs to, whose user is looking.
    run: str | None = None

    def ask(self, plan: Plan, ready: Callable[[], str | None]) -> Granted:
        parts = self.flow.asked_before(parts_of(plan))
        try:
            outcome = self.flow.confirm(confirmation(plan, parts), by=self.to, parts=parts,
                                        run=self.run, ready=ready)
        except SigningRefused as exc:
            raise NotAllowed(str(exc)) from exc
        if isinstance(outcome, Signed):
            return Granted(by=outcome.record.who, date=today(), reason=self.reason or REASON,
                           record=outcome.record, parts=parts)
        raise _not_yet(outcome)


def _not_yet(outcome: Waiting | Declined | Held) -> NotAllowed:
    request = outcome.request.id
    if isinstance(outcome, Declined):
        said = f": {outcome.note}" if outcome.note else ""
        return NotAllowed(f"declined on the oracle page{said}", "declined", request)
    if isinstance(outcome, Held):
        return NotAllowed(outcome.why, "held", request)
    return NotAllowed("not signed yet", "waiting", request)
