"""``invariant pipeline run``'s handler (ADR-046 D18).

It takes the words behind ``--`` for the command and answers the exit code of
the runner it is handed, which waits for the turn all heavy runs share, runs
the command as it is and records nothing. The composition root injects the
runner and what an empty command is refused with
(``patterns.rst#enterprise.dependency-injection``), so this module imports no
host code.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any


def run_command(
    args: Any, *, run: Callable[[Sequence[str]], int], refuse: Callable[[str], Exception]
) -> int:
    """Run ``args.words`` and answer its exit code."""
    words = list(args.words)
    if words[:1] == ["--"]:
        words = words[1:]
    if not words:
        raise refuse("say what to run: invariant pipeline run -- <command>")
    return run(words)
