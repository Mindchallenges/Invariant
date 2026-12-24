"""A batch as somebody who asks sees it (ADR-046 D21): each task that runs and what it does, what
holds every start, and why each entry that waits does not run yet.

Pure over the ledger's part of a project and the record of the shared files. The words of a line
are the reader's (``cli/commands/oracle``); why an entry waits was worded by ``oracle/batch``, and is
said here as it stands (:func:`reasons`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from ..core.sharing import Sharing
from .batch import NEXT, PASSING
from .batchstep import FAILURES, ROOM, SCAN
from .chain import lost_line

#: What a running task does, the kinds a line begins with.
RUNNING, ASKS, STUCK, OPENING, LOOKING = "running", "asks", "stuck", "opening", "looking"

#: What a session's own report makes of its task (``core/sharing.WAITING_REPORTS``); a window that
#: is gone is stuck.
_HALTED = {"waits for you": ASKS, "is stuck": STUCK}


#: What is said of an entry that only waited for a batch that starts nothing any more. Whether it
#: starts by itself afterwards is ``oracle.chain.queue``'s to say.
_LEFT = ("stays on the queue; nothing new starts in this batch, and afterwards one task runs at a "
         "time")


#: The holds of the oracle's own starts: a session that finishes may still go on to the next.
_ITS_OWN = frozenset({FAILURES, SCAN})


def holds(hold: Mapping[str, Any]) -> str:
    """What a hold of the batch holds, and why."""
    what = ("the oracle starts nothing new now" if hold["kind"] in _ITS_OWN
            else "nothing new starts now")
    return f"{what}: {hold['why']}"


def reasons(state: Mapping[str, Any], whole: bool = True) -> dict[str, dict[str, Any]]:
    """Why each queued entry of a batch does not run yet, by its id, as it stands now: the walk's
    own reason, but no promise of a start where a switch-off, a pause or a limit prevents it. With
    ``whole`` each says what holds every start too; without, its reader has said that once."""
    found, hold = state["batch"], state["batch"].get("hold") or {}
    held = None if hold.get("kind") in (None, ROOM) else holds(hold)
    then = "as soon as something new may start" + (f": {hold.get('why')}" if whole else "")
    if state.get("paused"):
        held, then = "nothing new starts until the chain is resumed", "once the chain is resumed"

    def why(said: Mapping[str, Any]) -> str:
        if said["kind"] not in PASSING:
            return said["why"]
        if found["winding"]:
            return _LEFT
        if held is None:
            return said["why"]
        return f"next, {then}" if said["kind"] == NEXT else (
            f"{said['why']}; {held}" if whole else said["why"])

    return {entry: {**said, "why": why(said)} for entry, said in found["passed"].items()}


def view(state: Mapping[str, Any], shared: Sharing | None, now: float,
         runs: Callable[[str], str | None] = lambda session: None) -> dict[str, Any] | None:
    """The batch of a project's ``state``, or ``None`` with none on. ``runs`` is what a session's
    heavy run does about its turn."""
    found = state.get("batch")
    if not found:
        return None
    tasks = [_task(start, shared, now, runs) for start in state.get("current") or []]
    return {
        "limit": found["limit"], "since": found["since"], "by": found["by"],
        "winding": found["winding"], "running": len(tasks),
        "to_go": 0 if found["winding"] else len(found["passed"]),
        "hold": found["hold"] and {**found["hold"], "says": holds(found["hold"])}, "tasks": tasks,
        "passed": [{"entry": e, **said} for e, said in reasons(state, whole=False).items()],
    }


def _task(start: Mapping[str, Any], shared: Sharing | None, now: float,
          runs: Callable[[str], str | None]) -> dict[str, Any]:
    kind, says = _does(start, shared, now, runs)
    at = start.get("at_epoch")
    return {"kind": kind, "entry": start.get("entry"), "ref": start.get("ref"),
            "seconds": max(0.0, now - at) if isinstance(at, (int, float)) else None, "says": says}


def _does(start: Mapping[str, Any], shared: Sharing | None, now: float,
          runs: Callable[[str], str | None]) -> tuple[str, str | None]:
    """What a task does now, and one thing more to say of it."""
    if start.get("lost"):
        return STUCK, lost_line(start)
    session = start.get("session")
    if not session:
        return OPENING, None
    task = shared.tasks.get(str(start.get("entry"))) if shared is not None else None
    if task is not None and shared is not None:
        halted = shared.halted(task.key)
        if halted:
            return _HALTED.get(halted, STUCK), None if halted in _HALTED else halted
        if task.looking:
            return LOOKING, "late" if shared.late(task, now) else None
    turn = runs(str(session))
    return RUNNING, turn or ("by itself" if task is not None and task.by_itself else None)
