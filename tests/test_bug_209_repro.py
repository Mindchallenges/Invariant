"""Repro for BUG_209 -- see the work-item entry (invariant item show BUG_209).

The oracle page's Chain screen, for a project whose chain follows one task, says
that nothing is asked of the user, or that the chain reopens a window by itself,
where neither is so:

* the task's session asks the user something, or has stopped at a usage limit;
* a loop of waits holds the queue until the user drops one, and the same screen
  gives the command for it (one task, and several that all run or all reopen);
* the user paused the chain after its task lost its window, and the oracle has
  not ticked since: the ledger still has the reason and the time of a next try.

Contract (the rule ``oracle.screen-says-what-is-asked``): "Its first lines say
whether anything is asked of the user, and what happens if they do nothing."
For the pause, ``docs/architecture/functions/queue/lost-window.rst``, "Paused
with its window gone": "It is reopened once you resume the chain."

Asserted (the symptom): the sentences the screen shows. Not asserted: the
suspected cause (that ``_chain_lead`` chooses by the chain's status alone), nor
the words that replace the wrong ones. A precondition raises ``RuntimeError``, so
none can pass for the expected failure.
"""

from __future__ import annotations

import pytest
from test_adr_027_inc3 import NOW, _view
from test_adr_046_ledger import (  # noqa: F401 - the fixture is used by name
    DUE,
    PAGE_KEY,
    _asking,
    _row_of,
    _shown,
    _start,
    home,
)
from test_queue_loops import _carried_loop

from invariant.oracle import chainstep

NOTHING_ASKED = "Nothing is asked of you"
REOPENS_ITSELF = "The chain reopens it by itself"


def _expect(holds: bool, what: str) -> None:
    if not holds:
        raise RuntimeError(f"the repro's precondition does not hold: {what}")


@pytest.mark.parametrize("row", [
    _asking(1), _row_of(1, ("stalled", "limit"), turn="idle"),
], ids=["asks", "stopped-at-a-usage-limit"])
def test_BUG_209_one_task_that_asks_or_has_stopped_is_not_said_to_ask_nothing(
        home, row):  # noqa: F811
    _, beside = _shown(home, [_start(1), _start(2)], rows=[row])
    _expect(NOTHING_ASKED not in beside["lead"],
            "beside a second task, the first line says that this one needs the user")

    _, screen = _shown(home, [_start(1)], rows=[row])

    assert NOTHING_ASKED not in screen["lead"]


@pytest.mark.parametrize("starts", [
    [_start(4)], [_start(4), _start(5)], [_start(4, **DUE), _start(5, **DUE)],
], ids=["one-running", "two-running", "two-reopening"])
def test_BUG_209_a_loop_that_waits_for_the_user_is_not_said_to_ask_nothing(
        home, starts):  # noqa: F811
    _, screen = _shown(home, starts, queue=_carried_loop())
    _expect(any("Until one wait in it is dropped" in said for said in screen["going_on"]),
            "the text below the first line asks the user to drop one wait")

    assert NOTHING_ASKED not in screen["lead"]


def test_BUG_209_a_chain_paused_since_its_task_lost_its_window_reopens_nothing_by_itself(
        home):  # noqa: F811
    _, before = _shown(home, [_start(1, **DUE)])
    _expect(any(REOPENS_ITSELF in said for said in before["going_on"]),
            "unpaused, the chain does reopen it by itself")

    chainstep.pause(home, PAGE_KEY, "lunch", NOW)
    screen = _view(home, rows=[_row_of(1)])["chain"]["projects"][PAGE_KEY]
    _expect(screen["chips"][0]["text"] == "Paused", "the page reads the pause")

    assert REOPENS_ITSELF not in " ".join(screen["going_on"])
