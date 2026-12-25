"""The engine's ways as the app's values (ADR-045 I13, I14).

``core/routes`` says which ways past a block there are, as plain data. A sign-off
and a task's screen both show them, so the step from that data to the contract's
:class:`~.contract.shared.Ways` is here once, and the command line lends it to both.
What comes after a way's button and which line stands in its place differ between
the two, so each says that itself. A title in quotation marks stays as it was
written; every other word gets the app's marks.

:class:`WayWords` is an Adapter (``patterns.rst#gof.adapter``) between the two
shapes. It words nothing and decides nothing.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from ..core import routes
from .contract.shared import Follows, Way, Ways, Withheld

Offer = Mapping[str, Any]
#: Gives a sentence of the engine's the app's marks, ’ for an apostrophe.
Typeset = Callable[[str], str]

#: What stands in quotation marks: a title, which stays as it was written.
_TITLE = re.compile(r"(“[^”]*”)")
_SAID = ("title", "does", "reach", "skips", "recorded", "undo", "good", "cost")


class WayWords:
    """``typeset`` gives a sentence the app's marks."""

    def __init__(self, typeset: Typeset) -> None:
        self._typeset = typeset

    def for_task(self, line: str, task: str) -> str:
        """``line`` as it is typed for one task, wherever that is."""
        return routes.for_task(line, task)

    def said(self, text: str) -> str:
        """A sentence of the engine's as the app sets it."""
        return "".join(part if part.startswith("“") else self._typeset(part)
                       for part in _TITLE.split(text))

    def follows(self, found: Mapping[str, Any] | None) -> Follows | None:
        if found is None:
            return None
        adds = found.get("adds")
        return Follows(bool(found["permanent"]), self.said(found["says"]),
                       None if adds is None else self.said(adds))

    def lines(self, offer: Offer, place: Callable[[str], str]) -> str:
        """What to type for a way, each line put where it belongs by ``place``. Where its
        lines are one or the other only the first does what its title says, and whoever
        copies it would run them all."""
        typed = str(offer["command"] or "").splitlines()
        return "\n".join(map(place, typed[:1] if routes.route(offer["id"]).either else typed))

    def ways(self, offers: Iterable[Offer], withheld: Iterable[Mapping[str, str]],
             then: Callable[[Offer], str], place: Callable[[str], str]) -> Ways:
        """``offers`` in their order. ``then`` is what comes after a way's button, and
        ``place`` puts the line of one that is only at the Mac."""
        return Ways(tuple(self._way(offer, then(offer), place) for offer in offers),
                    tuple(Withheld(self.said(one["title"]), self.said(one["why"]))
                          for one in withheld))

    def _way(self, offer: Offer, then: str, place: Callable[[str], str]) -> Way:
        fix, note = bool(offer["recommended"]), offer["note"]
        return Way(
            **{key: self.said(str(offer[key])) for key in _SAID}, id=offer["id"], recommended=fix,
            at_mac=offer["at_mac"], when=self.said(str(offer["who"] if fix else offer["when"])),
            follows=None if fix else self.follows(offer["follows"]),
            note=None if note is None else self.said(note),
            line=self.lines(offer, place) if offer["at_mac"] else None, then=then)
