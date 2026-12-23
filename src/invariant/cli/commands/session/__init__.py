"""The ``session`` plug-in (ADR-033 ruling 25, ADR-046 D20).

Its entry, the only module the composition root imports: ``invariant session turn``
(``turn``), ``session sync`` (``sync``), ``session patch`` (``patch``) and ``session parts``
(``parts``). The rest of the ``session`` group is still in ``cli/main.py`` until it moves here
(IDEA_072). The host names no SDK surface, so nothing here imports host code: the composition
root hands each handler what it runs.
"""

from __future__ import annotations

from .parts import parts_command
from .patch import patch_command
from .sync import sync_command
from .turn import turn_command

__all__ = ["parts_command", "patch_command", "sync_command", "turn_command"]
