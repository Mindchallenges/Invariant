"""A passkey taken away on the word of another one (ADR-045 I19, I13).

``guidelines signer revoke <key>`` asks at a terminal; with ``--to <signer>`` it is this:
the plan is filed as a request that only the passkeys that stay can
sign, so the one that goes cannot sign for itself, and the last one is refused.
Whatever would keep the user's file from being written is found before anybody is
asked. The record is kept in this Mac's own log of signed rulings.

What it answers has ``written``, ``refused`` for whoever ran it, and ``says`` for a
person, since the app begins the same command.
"""

from __future__ import annotations

import datetime
import time
from collections.abc import Callable
from typing import Any

from ..core import home
from ..core.signing import Confirmation, SigningRefused, SigningRequest
from ..core.signingstore import LOG_NAME, RulingLog, signing_home
from ..core.stores import holds_comments
from ..domains.signing import Declined, Held, RulingSigning, Waiting, revocable
from .setting_wiring import wrote_in_mac_file

#: The command as a signed plan names it.
COMMAND = "guidelines signer revoke"

_GONE = "This passkey is not here any more."
_NOTES = ("Your own settings file holds notes of yours, which would be lost. Remove it at the Mac.")


def remove(key: str, to: str, *, announce: Callable[[SigningRequest], None] = lambda _: None,
           clock: Callable[[], float] = time.time, sleep: Callable[[float], None] = time.sleep,
           run: str | None = None) -> dict[str, Any]:
    """Ask ``to`` for the yes, wait for it, and take ``key`` away. ``run`` is the
    page's run it belongs to, whose user is looking: nobody is told of it then."""
    def refused(why: str, says: str | None = None, **more: Any) -> dict[str, Any]:
        return {"key": key, "written": False, "refused": why, "says": says, "signed": None, **more}

    config = home.load_user_config()
    signers = home.signers_of(config)
    try:
        gone = revocable(key, signers, home.revoked_of(config))
    except SigningRefused as exc:
        return refused(f"{exc}. This passkey is not here any more", _GONE)
    if holds_comments(config.path):
        return refused(f"{config.path} holds comments, and rewriting it would drop them", _NOTES)
    stay = [s for s in signers if s.key_id != gone.key_id]
    if not stay:
        return refused("this is the last passkey that can sign, so only a terminal removes it")

    def ready() -> str | None:
        """Whether it can still be written, once the signature is there."""
        now = home.load_user_config()
        if not any(s.key_id == gone.key_id for s in home.signers_of(now)):
            return "This passkey is not here any more"
        return str(_NOTES) if holds_comments(now.path) else None

    flow = RulingSigning(signing_home(), stay, announce, clock=clock, sleep=sleep,
                         wait_seconds=home.wait_minutes(config) * 60)
    plan = Confirmation(
        command=COMMAND, project="", files=(), question="Remove this passkey?",
        shown=(f"{COMMAND}: {gone.name}", f"  key: {gone.key_id}", f"  bound to: {gone.rp_id}",
               f"  added: {gone.added}",
               "  it verifies nothing from then on; what it signed before stays signed"),
        # Each of the page's runs is a plan of its own: a "Go back" answers for one of
        # them, where a command run again is told what its request was answered.
        payload={"key_id": gone.key_id, "name": gone.name, "added": gone.added,
                 **({"run": run} if run is not None else {})})
    try:
        outcome = flow.confirm(plan, by=to, run=run, ready=ready)
    except SigningRefused as exc:
        return refused(str(exc))
    if isinstance(outcome, Declined):
        return refused("declined", request=outcome.request.id, declined={"note": outcome.note})
    if isinstance(outcome, Waiting):
        return refused("not signed yet", request=outcome.request.id)
    if isinstance(outcome, Held):
        return refused(outcome.why, f"{outcome.why.rstrip('.')}.", request=outcome.request.id)
    record = outcome.record
    RulingLog(home.invariant_home() / LOG_NAME).append(record)
    today = datetime.datetime.now().astimezone().date().isoformat()
    written = home.revoke_signer(gone.key_id, today)
    if not written.written:
        return refused(str(written.reason), _NOTES)
    wrote_in_mac_file("signing.signers", "signing.revoked", by=record.who)
    return {"key": key, "written": True, "refused": None, "says": None, "signed": record.id}
