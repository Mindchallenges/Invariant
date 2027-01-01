"""The ``queue`` plug-in (ADR-033 ruling 25, ADR-046 D20, ADR-045 I7, I18B).

Its entry, the only module the composition root imports: ``invariant queue parts``
and what ``queue add`` and ``queue list`` share with it (``parts``), ``queue join``
(``join``), the verbs a task's sheet runs, ``unwait``, ``retry`` and ``remove``, and
``model``, what an entry runs on, with the words ``queue list`` has for it
(``command``), and what is done with a suggestion (``suggested``). The rest of the ``queue`` group is still in ``cli/main.py`` until it moves here (IDEA_072). The host
names no SDK surface, so nothing here imports host code: the composition root hands
each handler what it runs, and :func:`queue_command` its :class:`Ports`.
"""

from __future__ import annotations

from .command import add_arguments, queue_command, retry_command, runs_words
from .join import join_command, joined_words
from .parts import changes_words, parts_command, said_changes
from .ports import GUARD, Ports
from .suggested import off_words

__all__ = ["GUARD", "Ports", "add_arguments", "changes_words", "join_command",
           "joined_words", "off_words", "parts_command", "queue_command", "retry_command", "runs_words",
           "said_changes"]
