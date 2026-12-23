"""The ``docs`` plug-in (ADR-033 ruling 25, ADR-047 D11).

Its entry, the only module the composition root imports: the handlers of
``invariant docs page new`` (``page``), ``docs move`` (``move``), ``docs
decision split`` (``decision``) and ``docs theme`` (``theme``). The rest of
the ``docs`` group is still in ``cli/main.py`` until it moves here (IDEA_072).
The host names no SDK surface, so nothing here imports host code: the
composition root hands each handler what it runs and the output function.
"""

from __future__ import annotations

from .decision import split_command
from .move import move_command
from .page import new_command
from .theme import theme_command

__all__ = ["move_command", "new_command", "split_command", "theme_command"]
