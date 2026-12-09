"""Homebrew, as ``init`` installs a program a launch host needs with it (ADR-042 D6).

A module of its own, because Homebrew is not tmux, nor any other program it
installs: it changes when Homebrew's commands do, and only then. The CLI hands
a :class:`Homebrew` to the launch host's program (``hosts/tmux.TmuxProgram``),
which installs through it; nothing here asks the person anything, and ``brew``
is run only for an install the person said yes to.

Every ``brew`` call goes through :class:`Homebrew`, its ``run`` and ``which``
injected, so the suite asserts the argv and never runs ``brew``.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from typing import Any

#: The program, found on ``PATH``.
BREW = "brew"

#: What :meth:`Homebrew.install` answers when ``brew`` could not be run at all:
#: the shell's "command not found".
NOT_RUN = 127


class Homebrew:
    """Homebrew behind one facade (``patterns.rst#gof.facade``).

    Finding ``brew`` on ``PATH`` and running ``brew install <formula>`` stand
    behind two calls, :meth:`path` and :meth:`install`. ``run`` is
    ``subprocess.run`` and ``which`` finds the program; each defaults to this
    process's own.
    """

    def __init__(self, run: Callable[..., Any] = subprocess.run,
                 which: Callable[[str], str | None] | None = None) -> None:
        self.run = run
        self.which = which if which is not None else shutil.which

    def path(self) -> str | None:
        """The ``brew`` on ``PATH``, or ``None``."""
        return self.which(BREW)

    def install(self, formula: str) -> int:
        """Run ``brew install <formula>``: its exit code, or :data:`NOT_RUN`.

        Homebrew's own output goes to the terminal, uncaptured, and the call
        has no timeout: an install may take minutes, and the person watches it.
        """
        binary = self.path()
        if binary is None:
            return NOT_RUN
        try:
            proc = self.run([binary, "install", formula], check=False)
        except OSError:
            return NOT_RUN
        return proc.returncode
