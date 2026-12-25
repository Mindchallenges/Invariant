"""The ``ask`` plug-in: how an agent asks its user (ADR-045 D18, I8).

Its entry, the only module the composition root imports: the verbs of
``invariant ask`` (``command``), their words for the agent (``words``) and the
reading of what a question attaches (``sources``). The host names no SDK
surface, so nothing here imports host code: the composition root hands
:func:`ask_command` its :class:`Ports`.
"""

from __future__ import annotations

from .command import Ports, add_arguments, ask_command
from .sources import FolderSources
from .words import news_lines

__all__ = ["FolderSources", "Ports", "add_arguments", "ask_command", "news_lines"]
