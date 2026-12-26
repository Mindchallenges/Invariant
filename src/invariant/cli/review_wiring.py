"""What the app's inspections are lent of the reads of the landings (ADR-045 I26B), beside
``cli/main.py``, which hands the feature's entry over: only the composition root may import it.
So this gives facts and the feature has the words.

These are functions over the port ``Reviews`` and name no pattern.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from ..core.verdicts import OVERTURN_NOTE_MAX
from ..oracle import reviewactions
from ..oracle.reviews import Reviews


def lent(reviews: Reviews, document: Callable[[], Mapping[str, Any]]) -> dict[str, Any]:
    """``landings``: all of the last days, as ``Reviews.read`` has them. ``findings``: one
    landing's, each with the key it is sent back by or ``None``; ``None`` for a landing that is
    not kept. ``most``: the letters of a note. ``document`` is the scan the app's reads were
    made of, so all of a page is of one moment. A read that fails raises what it raised: the
    feature says it."""
    def findings(landing: str) -> Sequence[tuple[Mapping[str, Any], str | None]] | None:
        found = reviews.verdicts(document(), landing)
        if found is None:
            return None
        project, _, session = landing.rpartition("|")
        return tuple(zip(found, reviewactions.offers(project, session, found), strict=True))

    return {"landings": lambda: reviews.read(document()), "findings": findings,
            "most": OVERTURN_NOTE_MAX}
