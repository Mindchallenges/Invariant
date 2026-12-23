"""The ``pipeline`` plug-in (ADR-033 ruling 25, ADR-041 D11).

Its entry, the only module the composition root imports: the handlers of
``invariant pipeline build`` (``build``), ``invariant pipeline lint``
(``lint``) and ``invariant pipeline run`` (``run``). The rest of the ``pipeline`` group is still in ``cli/main.py``
until it moves here (IDEA_072). The host names no SDK surface, so nothing
here imports host code: the composition root hands each handler its runner,
the reason nothing is armed and the output function.
"""

from __future__ import annotations

from .build import build_command, build_lines
from .lint import lint_command, lint_lines
from .run import run_command

__all__ = ["build_command", "build_lines", "lint_command", "lint_lines", "run_command"]
