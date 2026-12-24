"""ADR-046 D21 and I8, BUG_209 and BUG_210: what the present page says and offers while tasks run side
by side. It draws the running tasks and nothing of the batch: no switch, no reason, no Start.
"""

from __future__ import annotations

import pytest
from test_adr_027_inc3 import NOW, _derive, _entries, _page_state, needs_js
from test_adr_046_ledger import (  # noqa: F401 - the fixture is used by name
    DUE,
    PAGE_KEY,
    SPENT,
    WAIT_1,
    _asking,
    _row_of,
    _shown,
    _start,
    home,
)
from test_queue_loops import _carried_loop

from invariant.oracle import batchstep, chainstep, chainview, panel

LOOP = ("One wait in the loop is yours to drop: until you do, nothing more starts here on its own.")
FAILED = _row_of(1, ("error", "tests"), turn="busy")
STOPPED = _row_of(2, ("stalled", "limit"), turn="idle")


def _batch(**more) -> dict:
    return {**batchstep.begun(["Q1", "Q2", "Q3"], 4, {"how": "mac"}, NOW), **more}


def _keys(screen) -> list[str]:
    return [c["row"].removeprefix(f"{PAGE_KEY}|chain:") for c in screen["controls"]]


@pytest.mark.parametrize(("rows", "lead"), [
    ([FAILED], ("No task asks you anything. 1 task may need a look, though Claude works on it. The "
                "other one goes on.")),
    ([_row_of(1, ("gate_blocked", "")), _row_of(2, ("error", "tests"))],
     "No task asks you anything. 2 tasks may need a look, though Claude works on them."),
    ([FAILED, STOPPED], "No task asks you anything. 2 tasks may need a look: 1 may have stopped."),
    ([FAILED, _asking(2)], WAIT_1 + " 1 more may need a look."),
], ids=["works", "both-work", "one-stopped", "beside-one-that-asks"])
def test_what_claude_works_on_may_need_a_look_and_has_not_stopped(home, rows, lead):  # noqa: F811
    _, screen = _shown(home, [_start(1), _start(2)], rows=rows)
    assert screen["lead"] == lead


@pytest.mark.parametrize(("starts", "rows", "lead"), [
    ([_start(4)], [], f"{LOOP} What runs goes on."),
    ([_start(4, **DUE), _start(5, **DUE)], [], f"{LOOP} What runs goes on."),
    ([_start(4), _start(5)], [_asking(4)], f"{WAIT_1} The other one goes on. {LOOP}"),
    ([_start(4), _start(5)], [_row_of(4, turn="idle")],
     f"1 task may need a look: it may have stopped. The other one goes on. {LOOP}"),
    ([_start(4, **SPENT)], [], ("It waits for you. Until its window is back, this work does not go "
                                f"on and no other starts. {LOOP}")),
], ids=["one-runs", "two-reopen", "one-asks", "one-stopped", "one-is-stuck"])
def test_a_loop_is_asked_for_beside_what_the_tasks_ask(home, starts, rows, lead):  # noqa: F811
    _, screen = _shown(home, starts, rows=rows, queue=_carried_loop())
    assert screen["lead"] == lead


def test_in_a_batch_a_loop_holds_its_own_entries_only(home):  # noqa: F811
    line, screen = _shown(home, [_start(4), _start(5)], queue=_carried_loop(), batch=_batch())
    assert screen["lead"] == panel._CHAIN["lead_running"] and "loop" not in line
    assert not any("nothing in" in said for said in screen["going_on"])


def test_one_task_of_a_batch_does_not_say_that_no_other_starts(home):  # noqa: F811
    _, screen = _shown(home, [_start(1)], rows=[_asking(1)], batch=_batch())
    assert screen["lead"] == WAIT_1


@pytest.mark.parametrize(("starts", "state", "keys"), [
    ([_start(1)], {}, ["pause"]),
    ([_start(1, **SPENT)], {}, ["renew"]),
    ([_start(1, **SPENT), _start(2)], {}, ["renew", "pause"]),
    ([_start(1, **SPENT), _start(2, **SPENT)], {}, ["renew"]),
    ([_start(1, **SPENT)], {"batch": _batch()}, ["renew", "pause"]),
    ([_start(1), _start(2)], {"paused": {"reason": "x", "by": "user", "since": "t"}}, ["resume"]),
    ([_start(1)], {"batch": _batch(hold={"kind": "failures", "why": "x"})}, ["resume", "pause"]),
])
def test_pause_stands_beside_resume_while_anything_goes_on(home, starts, state, keys):  # noqa: F811
    _, screen = _shown(home, starts, **state)
    assert _keys(screen) == keys
    assert [c["primary"] for c in screen["controls"]] == [k != "pause" for k in keys]


def test_a_pause_that_would_hold_nothing_is_refused_for_what_is_so(home):  # noqa: F811
    _shown(home, [_start(1, **SPENT)])
    ledger = chainstep.read_ledger(home)["projects"]
    said = _derive(home, f"{PAGE_KEY}|chain:pause", ledger=ledger)
    assert "already paused" not in said and "resume the chain" in said
    _shown(home, [_start(1)], paused={"reason": "x", "by": "user", "since": "t"})
    ledger = chainstep.read_ledger(home)["projects"]
    assert _derive(home, f"{PAGE_KEY}|chain:pause", ledger=ledger) == "the chain is already paused"


def test_a_window_whose_session_has_not_started_says_so_on_its_card(home):  # noqa: F811
    _, screen = _shown(home, [_start(1, session=None, appeared_epoch=NOW - 60), _start(2)])
    assert [c["line"] for c in screen["now_cards"]["cards"]] == [
        "Its window is open on the Mac, and its session has not started yet",
        "Running in a window on the Mac"]


def test_a_batch_that_runs_nothing_just_now_asks_nothing_and_offers_no_start(home):  # noqa: F811
    line, screen = _shown(home, [], queue=_entries(("a", {}), ("b", {})), batch=_batch(next="Q1"))
    assert line == "Chain: starting soon · 2 queued"
    assert screen["chips"] == [{"text": "Starting soon", "tone": "idle"}]
    assert screen["lead"] == ("Nothing is asked of you. The next work starts by itself as soon as it "
                              "can.")
    assert screen["going_on"][0] == (
        f"Nothing is running in {screen['title']} just now. The next work in its queue starts by itself "
        "as soon as it can. Pause the chain to keep it from starting.")
    assert _keys(screen) == ["pause"] and screen["now_cards"]["cards"] == []


@pytest.mark.parametrize(("failed", "said"), [
    (1, "1 entry did not start"), (3, "3 entries in a row did not start")])
def test_a_batch_whose_entries_do_not_start_waits_for_a_resume(home, failed, said):  # noqa: F811
    stopped = {"batch": _batch(hold={"kind": "failures", "why": "x"}),
               "tried": {"entries": {}, "failed": failed}}
    asks = f"{said}. Until you resume the chain, no other starts by itself."
    line, screen = _shown(home, [], queue=_entries(("a", {})), **stopped)
    assert line == "Chain: not running · 1 queued" and screen["lead"] == asks
    assert screen["chips"][0]["tone"] == "needs"
    assert f"{said}, so nothing more starts by itself until you resume" in screen["going_on"][0]
    _, screen = _shown(home, [_start(2)], **stopped)
    assert screen["lead"] == (f"{said}. Until you resume the chain, a free place stays empty; a task "
                              "that finishes may still go on to the next.")


def test_an_idle_chain_says_one_entry_that_did_not_start_as_one(home):  # noqa: F811
    from invariant.oracle import chain

    idle = {"failed": 1, "work": "Q1 a", "project": "demo", "window": None, "withheld": None}
    assert chain.idle_line(idle).startswith("Q1 a is next, but 1 entry did not start, so ")
    _, screen = _shown(home, [], queue=_entries(("a", {})), idle=idle)
    assert ". 1 entry did not start, so nothing more" in screen["going_on"][0]


@pytest.mark.parametrize(("batch", "lead"), [
    ({}, "1 task waits for you. It may not go on until you see to it."),
    ({"winding": "off"}, ("It waits for you. Until its window is back, this work does not go on and "
                          "no other starts."))], ids=["goes-on", "ending"])
def test_one_lost_task_of_a_batch_holds_no_other(home, batch, lead):  # noqa: F811
    _, screen = _shown(home, [_start(1, **SPENT)], batch=_batch(**batch), queue=_entries(("a", {})))
    assert screen["lead"] == lead


def test_one_that_asks_in_a_batch_that_is_ending_is_followed_by_nobody(home):  # noqa: F811
    _, screen = _shown(home, [_start(1)], [_asking(1)], batch=_batch(winding="off"))
    assert screen["lead"].endswith("this work may not go on and no other starts.")


@pytest.mark.parametrize(("kind", "chip", "lead"), [
    ("hours", "Waiting for a limit", "waits for the hours work may start in here"),
    ("daily_cap", "Waiting for a limit", "has had its starts for today"),
    ("machine_cap", "Waiting for a limit", "As many sessions run on the Mac as you allow"),
    ("room", "Starting soon", "as soon as it can"), ("scan", "Starting soon", "as soon as it can"),
    ("shared", "Starting soon", "as soon as it can")])
def test_a_limit_that_holds_a_batch_has_its_own_words(home, kind, chip, lead):  # noqa: F811
    held = _batch(hold={"kind": kind, "why": "x"}, next="Q1")
    _, screen = _shown(home, [], queue=_entries(("a", {})), batch=held)
    assert screen["chips"][0]["text"] == chip and lead in screen["lead"]


def test_the_words_of_the_card_are_true_of_a_switch_on_an_entry_more_and_a_limit():
    title, does = panel._RULINGS["oracle chain parallel"]
    assert title == "Sign tasks side by side" and "below" not in does


def test_pause_and_resume_say_what_they_do_whether_one_task_runs_or_several():
    pause, resume = (panel._CHAIN_STEPS[a].sentence for a in (chainview.PAUSE, chainview.RESUME))
    assert pause == ("Nothing more starts in {project} on its own until you resume it. What runs "
                     "already goes on.")
    assert resume == ("Queued work in {project} starts on its own again. Nothing that failed is "
                      "retried.")


def test_a_batch_a_loosened_setting_holds_says_so(home):  # noqa: F811
    held = _batch(hold={"kind": "unallowed", "why": "x"}, next="Q1")
    line, screen = _shown(home, [], queue=_entries(("a", {})), batch=held)
    assert "starting soon" not in line and _keys(screen) == ["pause"]
    assert screen["lead"].startswith("One of your settings on this Mac was loosened")


def test_the_read_says_of_a_batch_which_entry_is_next_and_what_holds_it():
    held = _batch(hold={"kind": "hours", "why": "until 8"}, next="Q2")
    assert chainview._beside({"batch": held}) == {
        "next": "Q2", "limit": "hours", "withheld": "until 8", "stopped": False, "failed": 0,
        "winding": False, "by_hand": False}
    stopped = _batch(hold={"kind": "failures", "why": "x"}, next="Q2")
    assert chainview._beside({"batch": stopped, "tried": {"failed": 3}}) == {
        "next": "Q2", "limit": None, "withheld": "x", "stopped": True, "failed": 3,
        "winding": False, "by_hand": False}
    assert chainview._beside({"batch": _batch(winding="off")}) == {
        "next": None, "limit": None, "withheld": None, "stopped": False, "failed": 0,
        "winding": True, "by_hand": False}
    assert chainview._beside({}) is None


def test_a_pause_corrects_what_the_ledger_says_of_a_lost_window_at_once(home):  # noqa: F811
    _shown(home, [_start(1, **DUE)])
    chainstep.pause(home, PAGE_KEY, "lunch", NOW)
    [start] = chainstep.read_ledger(home)["projects"][PAGE_KEY]["current"]
    assert start["lost"]["why"] == "paused" and start["lost"]["next_epoch"] is None
    assert "it is reopened once the chain is resumed" in chainstep.lost_lines({"current": [start]})
    chainstep.resume(home, PAGE_KEY, NOW)
    [start] = chainstep.read_ledger(home)["projects"][PAGE_KEY]["current"]
    assert "lost" not in start


@needs_js
def test_the_script_draws_both_buttons(home):  # noqa: F811
    from test_oracle_webpage import _run

    state = _page_state(home, None)
    screen = state["view"]["chain"]["projects"][PAGE_KEY]
    screen["controls"] = _shown(home, [_start(1, **SPENT), _start(2)])[1]["controls"]
    result = _run({"/api/state": [200, state]}, r"""
  withClass(screen(), "chain-open")[0].fire("click");
  say(texts(screen(), "chain-control"));""")
    assert result == ["Resume chain…", "Pause chain…"]
