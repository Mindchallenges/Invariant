"""``invariant session sync``'s handler (ADR-046 D17).

It runs the use case it is handed and says what came in and what the landing still waits
for because of it. The composition root injects the use case, the folder it was called in
and the function that prints (``patterns.rst#enterprise.dependency-injection``), so this
module imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def sync_command(
    args: Any,
    *,
    session: Any,
    landing: Any,
    cwd: Any,
    emit: Callable[[Any, dict, str], int],
) -> int:
    """Rebase the session's branch onto its base, from inside its worktree."""
    done = landing.sync(session, cwd)
    if not done.rebased:
        return emit(args, {"rebased": False, "behind": 0, "branch": done.branch},
                    f"{done.branch} already carries everything on {done.base}")
    return emit(args, {
        "rebased": True, "behind": done.behind, "branch": done.branch, "base": done.base,
        "came_in": list(done.came_in), "owed": [dict(o) for o in done.owed],
        "verdicts": {"carried": list(done.carried), "judge_again": list(done.judge_again)},
    }, "\n".join(_lines(done)))


def _lines(done: Any) -> list[str]:
    """What a sync took in, and what the landing still waits for because of it."""
    lines = [
        (f"{done.branch} rebased onto {done.base} — it was {done.behind} commit(s) behind and "
         f"now carries everything on it"),
        f"  {len(done.came_in)} file(s) came in",
    ]
    if done.carried:
        lines.append(f"  {len(done.carried)} verdict(s) carried over to their new place")
    if done.judge_again:
        lines.append(f"  to be judged again before it lands: {', '.join(done.judge_again)}")
    for owed in done.owed:
        lines.append(f"  owed before it lands: {owed['message']}")
        lines += [f"    {run}" for run in owed["run"]]
    return lines
