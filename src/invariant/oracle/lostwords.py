"""Why a job has no window, in the new app's words (ADR-045 I5).

One entry for each reason of ``oracle/chain.LOST_WORDS``: what happened, and
where to act or what comes by itself. Today's page has a table of its own,
which sends its reader to its Chain screen; the app has none, and what its
button does is said beside the button (``stopkinds``), only where there is
one. ``oracle/reads`` hands an entry on with the job it is about.
"""

from __future__ import annotations

from collections.abc import Mapping

_CLOSED = "Its conversation closed before the work was done."
_RESUME = "On the Mac, go on with the task in a new conversation."
_NEVER_STARTED = ("It cannot be told whether its conversation is still open, and its work never "
                  "started.")

LOST_WORDS: Mapping[str, tuple[str, str]] = {
    "again": (_CLOSED, "It reopens by itself in a few minutes."),
    "paused": (_CLOSED, "It reopens once you resume the project."),
    "spent": ("Its conversation closed, and three tries to reopen it did not hold.", _RESUME),
    "no_conversation": ("Its conversation closed, and nothing of it was kept to reopen.", _RESUME),
    "no_hand": ("Its conversation closed, and the Mac cannot reopen it by itself.", _RESUME),
    "succeeded": ("Its conversation closed, and its work was started again after that.", _RESUME),
    "beside": ("Another conversation took its place on the Mac, or is open in its folder.",
               "On the Mac, go on in that one or close it."),
    "unknown": ("It cannot be told whether its conversation is still open.",
                "Look on the Mac: if it is closed, go on with the task in a new conversation."),
    "unstarted": (_NEVER_STARTED,
                  "Close that conversation on the Mac and the task goes back on the line."),
}
#: The reason that says nothing is known, for one this build does not know.
UNKNOWN = "unknown"
