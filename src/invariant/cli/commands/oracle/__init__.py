"""The ``oracle`` plug-in (ADR-033 ruling 25, ADR-046 D20).

Its entry, the only module the composition root imports: ``invariant oracle chain parallel``
(``parallel``) and the lines ``oracle chain status`` prints for a project whose tasks run side by
side (``status``). The rest of the ``oracle`` group is still in ``cli/main.py`` until it moves here
(IDEA_072). The host names no SDK surface, so nothing here imports host code: the composition root
hands each handler what it runs.
"""

from __future__ import annotations

from .parallel import Hands, parallel_command
from .status import batch_head, batch_lines

__all__ = ["Hands", "batch_head", "batch_lines", "parallel_command"]
