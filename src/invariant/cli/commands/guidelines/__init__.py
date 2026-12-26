"""The ``guidelines`` plug-in (ADR-032 D7, ADR-045 I19B).

Its entry, the only module the composition root imports: the six commands that record the
user's word on a house rule (``ruling``), and :func:`record`, by which the composition
root's two rulings on a plug-in are asked for and written alike. The rest of ``invariant
guidelines`` is still in ``cli/main.py`` until it moves here (IDEA_072). The host names no
SDK surface, so nothing here imports host code: the composition root hands each its
:class:`Ports`.
"""

from __future__ import annotations

from .ruling import Ports, add_arguments, record, ruling_command

__all__ = ["Ports", "add_arguments", "record", "ruling_command"]
