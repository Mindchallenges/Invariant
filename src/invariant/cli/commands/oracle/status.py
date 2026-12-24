"""What ``oracle chain status`` says of a batch (ADR-046 D21): a head, a line for each task that runs,
what holds every start, and each entry that does not run yet with why."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

#: The first word of a line, by what a running task does.
_WORDS = {"running": "running", "asks": "asks you", "stuck": "stuck", "opening": "opening",
          "looking": "looking"}
_LOOKS = ": which files it changes"
#: What is said of a look nobody waits for any longer.
_LATE = "; it is late, and nobody waits for its answer any longer"
_ENDS = {
    "finished": "its own entries are finished; what still runs lands, then one task at a time again",
    "off": "switched off; what runs lands, then one task at a time again",
}
#: With nothing running it only has to be closed, which is tried again.
_OVER = "nothing runs any more; the oracle closes it at its next look, then one task at a time again"


def batch_head(batch: Mapping[str, Any]) -> str:
    """"side by side, 3 of 4 places taken, 6 to go"; of one that is ending, what stays."""
    stay = len(batch["passed"])
    then = (f"{batch['to_go']} to go" if not batch["winding"] else "ending" if not stay else
            f"{stay} {'entry stays' if stay == 1 else 'entries stay'} on the queue")
    return f"side by side, {batch['running']} of {batch['limit']} places taken, {then}"


def batch_lines(batch: Mapping[str, Any]) -> list[str]:
    lines = [_line(_WORDS[task["kind"]], _of(task)) for task in batch["tasks"]]
    if batch["hold"]:
        lines.append(_line("waiting", batch["hold"]["says"]))
    if batch["winding"]:
        lines.append(_line("ending", _ENDS[batch["winding"]] if batch["running"] else _OVER))
    word = "later" if batch["winding"] else "next"
    return lines + [_line(word, f"{p['ref']}: {_shorter(p['why'])}") for p in batch["passed"]]


def _line(word: str, said: str) -> str:
    return f"  {word:<9} {said}"


def _shorter(why: str) -> str:
    """The reason after a line that begins with "next" already."""
    return why.removeprefix("next, ").removeprefix("next: ")


def _of(task: Mapping[str, Any]) -> str:
    said = task["says"]
    if task["kind"] == "looking":
        return f"{task['ref']}{_LOOKS}{_LATE if said else ''}"
    since = f", {lasting(task['seconds'])}" if task["seconds"] is not None else ""
    return f"{task['ref']}{since}" + (f", {said}" if said else "")


def lasting(seconds: float) -> str:
    """How long, in whole minutes or hours."""
    minutes = int(seconds // 60)
    if minutes < 1:
        return "just now"
    if minutes < 120:
        return f"{minutes} minute{'' if minutes == 1 else 's'}"
    return f"{minutes // 60} hours"
