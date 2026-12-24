"""Repro for BUG_210 -- see the work-item entry (invariant item show BUG_210).

With several tasks on one project's chain, the oracle page's Chain screen takes
the pause button away or says things that disagree with what the page knows.
Three points of the entry, each with its own test:

* point 1: one task whose tries to reopen its window are spent puts "Resume
  chain…" where "Pause chain…" was, while others run;
* point 2: a task whose last test run failed while Claude works on it is said to
  have stopped perhaps;
* point 3: a task whose window is open, its session not there yet, is still
  starting in the first line and running on its card.

Contract: "It is reopening, or starting for its first ten minutes, or running"
and, in the reopening task's own text, "pause the chain to keep it closed"
(``docs/architecture/functions/queue/lost-window.rst``); and what the page itself
says of a session at work on failed tests: "Nothing is asked of you while Claude
works on it. If you do nothing, it goes on."

Asserted (the symptom): what the screen shows and offers. Not asserted: what
offers or files it, nor the words that replace the wrong ones. The starts are put
on the ledger by the test. A precondition raises ``RuntimeError``, so none can
pass for the expected failure.
"""

from __future__ import annotations

import pytest
from test_adr_027_inc3 import NOW
from test_adr_046_ledger import (  # noqa: F401 - the fixture is used by name
    DUE,
    PAGE_KEY,
    SPENT,
    _row_of,
    _shown,
    _start,
    home,
)

from invariant.oracle import panel

PAUSE_KEY = f"{PAGE_KEY}|chain:pause"


def _expect(holds: bool, what: str) -> None:
    if not holds:
        raise RuntimeError(f"the repro's precondition does not hold: {what}")


def _buttons(shown) -> dict[str, str]:
    """Every button anywhere on the screen: its key and its text."""
    if isinstance(shown, list):
        return {key: text for part in shown for key, text in _buttons(part).items()}
    if not isinstance(shown, dict):
        return {}
    found = _buttons(list(shown.values()))
    if isinstance(shown.get("row"), str) and "text" in shown:
        found[shown["row"]] = shown["text"]
    return found


@pytest.mark.parametrize("others", [
    [_start(2)], [_start(2), _start(3, **DUE)],
], ids=["one-runs", "one-runs-one-reopens"])
def test_BUG_210_the_pause_button_stays_while_any_task_runs(home, others):  # noqa: F811
    _, without = _shown(home, others)
    _expect(PAUSE_KEY in _buttons(without), "the others alone can be paused")

    _, screen = _shown(home, [_start(1, **SPENT), *others])

    assert PAUSE_KEY in _buttons(screen)


def test_BUG_210_a_task_claude_works_on_is_not_said_to_have_stopped(home):  # noqa: F811
    row = _row_of(1, ("error", "tests"), turn="busy")
    _expect(panel.lead(row) == panel.WORDS["lead_problem_working"],
            "the page says of this session that Claude works on it and it goes on")

    _, screen = _shown(home, [_start(1), _start(2)], rows=[row])

    assert "may have stopped" not in screen["lead"]


def test_BUG_210_the_first_line_and_the_card_agree_on_a_window_without_a_session(
        home):  # noqa: F811
    _, screen = _shown(home, [_start(1, session=None, appeared_epoch=NOW - 60), _start(2)])
    card = next(c for c in screen["now_cards"]["cards"] if c["title"] == "Q1 · IDEA_1")

    still_starting = "1 task is still starting" in screen["lead"]
    running = card["line"] == "Running in a window on the Mac"

    assert not (still_starting and running), f"{screen['lead']!r} but {card['line']!r}"
