"""The ``config`` plug-in: ``config show`` and ``config set`` (ADR-045 I17).

Its entry, the only module the composition root imports. The host names no SDK
surface, so nothing here imports host code: the composition root hands the
commands their :class:`Ports`.
"""

from __future__ import annotations

from .changing import Ports, Typed, add_set_arguments, set_command
from .showing import add_show_arguments, show_command

__all__ = ["Ports", "Typed", "add_set_arguments", "add_show_arguments", "set_command",
           "show_command"]
