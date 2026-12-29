"""The week's budget over the chain's own read, and its answers for the app's tests
(ADR-045 I26B).

    PYTHONPATH=src:tests python -m budget_recorded

writes them. ``test_oracle_budget`` records again and compares. No reading of this Mac is
looked at: each is made up here, and the hold it brings is the chain's own.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from test_oracle_reads import DAY, HOUR, NOW, Machine, billing, entry

from invariant.core.errors import InvariantError
from invariant.oracle import budget, chainview
from invariant.oracle.contract.core import to_json
from invariant.oracle.usage import PlanUsage

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/queues/tests/recorded.json"
#: The noon they are written at. ``NOW`` is noon where the test runs.
NOON = 1797422400.0
MINUTE = 60.0


def reading(weekly: float | None = 62.0, ago: float = 4 * MINUTE, begins: float | None = 3 * DAY,
            hours: float | None = 12.0, anew: float | None = 2 * HOUR) -> PlanUsage:
    """What was read ``ago`` seconds before now; the two limits start anew in ``begins`` and
    ``anew`` from now on."""
    return PlanUsage(weekly, begins and NOW + begins, hours, anew and NOW + anew, NOW - ago)


def mac(read: PlanUsage | None = None, cap: float | None = 80.0, given: float | None = None,
        torn: bool = False, machine: Machine | None = None) -> Machine:
    """A machine whose hold, and whose way past it, are what the chain makes of the reading.
    ``given`` is how long ago the user said go ahead; ``torn`` is a ledger nobody can read,
    and no ``cap`` a file of the user's that nobody can."""
    def limit() -> float:
        if cap is None:
            raise InvariantError("it is not valid YAML")
        return cap

    def ledger(home: Path) -> dict[str, Any]:
        if torn:
            raise InvariantError("it is torn")
        at = {"at": "then", "at_epoch": NOW - given} if given is not None else None
        return {"projects": {}, "usage": {"greenlight": at}}

    said = chainview.ChainReader(Path("/nowhere"), usage=lambda: read, cap=limit,
                                 clock=lambda: NOW, ledger=ledger).read({"projects": []})
    machine = machine or billing([entry("Q1")])
    machine.chains.update(usage=said["usage"], offered=said["offered"], error=said["error"])
    return machine


OLD = reading(ago=3 * HOUR)
#: Every case of the screen, and what differs within one.
STATES = {
    "room": lambda: mac(reading()),
    "reached": lambda: mac(reading(83.0)),
    "over": lambda: mac(reading(104.0), cap=100.0),
    "stale": lambda: mac(OLD),
    "restarted": lambda: mac(reading(ago=3 * DAY, begins=-HOUR)),
    "no_figure": lambda: mac(reading(None)),
    "never": lambda: mac(None),
    "torn": lambda: mac(OLD, torn=True),
    "ahead": lambda: mac(OLD, given=MINUTE),
    "ahead_never": lambda: mac(None, given=MINUTE),
    "no_project": lambda: mac(reading(hours=None), machine=Machine()),
}


def record() -> dict[str, Any]:
    told = {}
    for name, state in STATES.items():
        found = to_json(budget.budget(state().read()))
        if found["read"] is not None:
            found["read"] += NOON - NOW
        told[name] = found
    return told


def text_of(whole: dict[str, Any]) -> str:
    return json.dumps(whole, ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    TARGET.write_text(text_of(record()), encoding="utf-8")
