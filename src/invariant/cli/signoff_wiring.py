"""The app's sign-offs put together (ADR-045 I13), beside ``cli/main.py``, which
hands over the feature's own module: only the composition root may import it.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..core.errors import StateError
from ..core.identity import repo_identity
from ..oracle import deedwords
from ..oracle.signedruns import SignedRuns
from . import setting_wiring

Audit = Callable[[Mapping[str, Any]], None]


def signoff_page(screen: Any, *, signing: Any, devices: Any, audit: Audit,
                 clock: Callable[[], float], reads: Callable[[], Any],
                 registered: Callable[[], Sequence[Any]]) -> Any:
    """The feature ``oracle-signing`` over the page's own desk. ``screen`` is its
    module, ``oracle/signoffs``; ``signing`` the page's ``SigningPage``, and
    ``devices`` the paired ones, which remember their passkeys. ``registered`` are
    the oracle's projects, by whose names a command takes one."""
    runs = SignedRuns(lambda argv, more: setting_wiring._start(argv, more), signing.desk, clock,
                      audit, variable=setting_wiring.RUN_ENV, named="signer-removal")
    # A request its user is looking at has no card: the settings said so of their
    # runs before, and this says it of its own.
    before = signing.looked_at
    signing.looked_at = lambda run: before(run) or runs.knows(run)
    return screen.feature(
        signing, devices, runs, _refusing(signing.desk, audit),
        (sys.executable, "-m", "invariant"), reads, deedwords.typeset,
        _names(registered))


def _names(registered: Callable[[], Sequence[Any]]) -> Callable[[str], str | None]:
    """How a command is told a project, from the identity a plan has of it: by its
    name where only it is called that, else by its folder. ``None`` for one that is
    not registered, or is twice."""
    @lru_cache
    def identity(root: str) -> str:
        found = repo_identity(Path(root))
        return found.key if found is not None else Path(root).name

    def named(project: str) -> str | None:
        entries = list(registered())
        mine = [one for one in entries if identity(str(one.root)) == project]
        if len(mine) != 1:
            return None
        alone = sum(one.name.casefold() == mine[0].name.casefold() for one in entries) == 1
        return mine[0].name if alone else str(mine[0].root)

    return named


def _refusing(desk: Any, audit: Audit) -> Callable[[str, Any], bool]:
    """"It is not mine": the waiting passkey goes at once, and the audit says who
    said so. A line that cannot be written brings nothing back."""
    def refuse(pending: str, device: Any) -> bool:
        entry = desk.registration(pending)
        if entry is None or not desk.drop_registration(pending):
            return False
        try:
            audit({"event": "signer-refused", "device": device.id, "device_name": device.name,
                   "pending": pending, "name": entry.get("name"), "key_id": entry.get("key_id")})
        except StateError:
            pass
        return True

    return refuse
