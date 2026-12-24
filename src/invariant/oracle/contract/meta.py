"""What this server is and offers: the host's own part of the contract."""

from __future__ import annotations

from dataclasses import dataclass

from .core import Feature, Route


@dataclass(frozen=True)
class Meta:
    """What the app needs to know about the server before it draws anything.

    ``signing`` and ``push`` say whether each is offered to this page now.
    ``warning`` is the sentence to show while the page is served without
    HTTPS, else null. ``plugins`` are the features built into the app, by id,
    and ``engine`` is invariant's own version.
    """

    signing: bool
    push: bool
    warning: str | None
    plugins: tuple[str, ...]
    engine: str


GET_META = Route("GET", "/meta", answer=Meta)

FEATURE = Feature("meta", None, (GET_META,))
