"""``--sign`` of ``oracle start-session``: a conversation the user signs before it opens
(ADR-045 I26D).

No line and no file of a project keeps anything of a conversation, so its record goes to this
Mac's log of what was signed. The signature is asked for over the route a queue entry's model
takes (``cli/signed_entries``), which looks once more whether the name is still free before it
is spent. Whether one is needed is the app's to say: nobody at the Mac is asked.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import Any

from ..core import home
from ..core.signing import Confirmation, SignedRecord
from ..core.signingstore import LOG_NAME, RulingLog
from .setting_wiring import RUN_ENV
from .signed_entries import CliEntryModels

COMMAND = "oracle start-session"


def signed(manifest: Any, prepared: Mapping[str, Any], *, by: str | None,
           free: Callable[[], str | None]) -> SignedRecord:
    """The user's signature for the conversation ``prepared`` describes, spent and in this
    Mac's log; :class:`~invariant.core.signing.SigningRefused` without one. ``free`` says why
    its name is not free any more, ``None`` while it is: then the signature is kept unspent.

    All that is signed is shown, the first message line by line, but for the number of the
    page's run."""
    models = CliEntryModels(manifest)
    name, model, effort, words = (prepared[key] for key in ("name", "model", "effort", "prompt"))
    run = os.environ.get(RUN_ENV) or None
    record = models.sign(Confirmation(
        command=COMMAND, project=models.project(), files=(), question="Open this conversation?",
        shown=(f"open a new conversation: {name}", f"  model: {model}", f"  effort: {effort}",
               *(("  its first message:", *(f"    {line}" for line in words.split("\n")))
                 if words else ())),
        # Each of the page's runs is a plan of its own, so a "Go back" answers for one of them.
        payload={"name": name, "model": model, "effort": effort,
                 **({"words": words} if words else {}),
                 **({"run": run} if run is not None else {})}), by, ready=free)
    RulingLog(home.invariant_home() / LOG_NAME).append(record)
    return record
