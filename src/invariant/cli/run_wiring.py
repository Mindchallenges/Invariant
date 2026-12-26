"""What every feature of the app that begins a command needs of this Mac (ADR-045 I18, I26C):
its runs over the page's own signing desk, the check of a passkey's answer, and the private
files a command reads words from.

Beside ``cli/main.py``, for the wiring of each such feature. How a command is started, and the
name its run's number has in its environment, are handed in.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..oracle.home import private_dir, write_private
from ..oracle.signedruns import NO_SECURE, SignedRuns, Start

#: Where those files are, in Oracle's folder.
FOLDER = Path("web") / "handed"

MISFIT = "This passkey did not fit. Nothing was signed. Try again."
_GIVEN = ("key_id", "authenticator_data", "client_data_json", "signature")


def signed_runs(signing: Any, start: Start, clock: Callable[[], float],
                audit: Callable[[Mapping[str, Any]], None], *, variable: str,
                named: str) -> SignedRuns:
    """The runs of one feature, called ``named`` in the audit where whoever begins one does not
    say. ``signing`` is the page's ``SigningPage``. A request of theirs has no card, since its
    user is looking at it; what the runs of other features say of theirs stands beside it, so it
    does not matter which feature was made first."""
    runs = SignedRuns(start, signing.desk, clock, audit, variable=variable, named=named)
    before = signing.looked_at
    signing.looked_at = lambda run: before(run) or runs.knows(run)
    return runs


def signs(signing: Any) -> Callable[[Any, str | None], str | None]:
    """The check of what a passkey gave, by the page's own desk: why it does not hold, or
    ``None``."""
    def sign(sent: Any, rp_id: str | None) -> str | None:
        if rp_id is None:
            return NO_SECURE
        status, _said = signing.sign({
            "request": sent.request,
            "assertion": {field: getattr(sent, field) for field in _GIVEN}}, rp_id)
        return None if status == 200 else MISFIT

    return sign


@dataclass(frozen=True)
class Handed:
    """One private file (``patterns.rst#domain.value-object``): where it will be, what puts it
    there right before its command starts, and what takes it away once that is over
    (``signedruns.Offered``)."""

    path: Path
    before: Callable[[], None]
    after: Callable[[], None]


class HandedFiles:
    """The private files the runs of one ``kind`` read words from, under Oracle's ``home``.

    What is in one is in no argument of a command, and so in no list of the Mac's programs and
    no line of the audit. A start of Oracle deletes those of its kind that one before left.
    """

    def __init__(self, home: Path, kind: str) -> None:
        self._folder = Path(home) / FOLDER
        self._kind = kind
        for left in (*self._folder.glob(f"{kind}-*"), *self._folder.glob(f".{kind}-*")):
            left.unlink(missing_ok=True)

    def hold(self, text: str) -> Handed:
        """A file for ``text``. Nothing is written before its ``before`` is called."""
        path = self._folder / f"{self._kind}-{secrets.token_hex(8)}.txt"

        def before() -> None:
            private_dir(path.parent)
            write_private(path, text.encode("utf-8"))

        def after() -> None:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass  # the next start of Oracle deletes it

        return Handed(path, before, after)
