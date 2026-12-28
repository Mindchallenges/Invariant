"""ADR-046 increment 8 on the lines of the new app: what a line, a sheet and a card say of a
project whose tasks run side by side is true, and nobody is told that nothing else starts.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from test_oracle_lines import RUNS, front, ids, sheet, stops
from test_oracle_reads import BILLING, entry, lost, offer, row, signal, start, state
from test_oracle_reads import Machine as Recorded

from invariant.oracle import linescreens, questions, taskcards

FILED = signal("waiting", "filed")


def beside(next=None, limit=None, withheld=None, stopped=False, failed=0, winding=False) -> dict:
    return {"next": next, "limit": limit, "withheld": withheld, "stopped": stopped,
            "failed": failed or (2 if stopped else 0), "winding": winding}


def batch(entries, current=(), rows=(), said=None, **more) -> Recorded:
    """A machine whose one project runs a batch, as ``chainview`` reads it."""
    return Recorded(state(entries, current, beside=said or beside(), **more),
                    rows={BILLING: rows})


def screen(machine):
    return linescreens.project(machine.read(), BILLING, (linescreens.contribution(),))


ONE_ASKS = batch(RUNS, [start()], [row(signals=[FILED])])
MEANWHILE = "Tasks that need none of its files do not wait for it."


def still(machine) -> str:
    """What the card and the page of its question say."""
    return questions.stands_still(machine.read().project(BILLING), "Billing")


def test_one_task_alone_in_a_batch_holds_no_other():
    """It has no others that go on beside it, and a pause or a limit may hold them."""
    assert sheet(ONE_ASKS, "Q1").means[-1] == MEANWHILE
    assert screen(ONE_ASKS).asked.endswith(f"one thing. {MEANWHILE}")
    assert still(ONE_ASKS) == f"Only this task stands still until you answer. {MEANWHILE}"
    asks = batch(RUNS, [start()], [row(signals=[signal("waiting", "input")])]).read()
    [own] = taskcards.cards(asks, SimpleNamespace(declared=lambda _gate: None,
                                                  step=lambda _argv: None), ())
    assert own.still == MEANWHILE
    [card] = front(batch(RUNS, [start(lost=lost("spent"))], [row(alive=False)],
                         offered=[offer("renew"), offer("pause")])).waits
    assert card.kind == "lost" and card.still is None


def test_in_a_batch_that_is_ending_one_task_at_a_time_is_true_again():
    machine = batch([*RUNS, entry("Q2")], [start()], [row(signals=[FILED])], beside(winding=True))
    assert sheet(machine, "Q1").means[-1] == "Nothing else starts in Billing until it goes on."
    assert still(machine) == "Nothing else starts in Billing until you answer."
    two = batch([*RUNS, entry("Q2", state="started", session="s2")], [start(), start("Q2", "s2")],
                [row(signals=[FILED]), row("s2")], beside(winding=True))
    assert sheet(two, "Q1").means[-1] == "The other tasks go on."


def test_the_next_task_does_not_wait_for_the_one_under_way():
    machine = batch([*RUNS, entry("Q2")], [start()], [row()], beside(next="Q2"))
    assert sheet(machine, "Q1").means == ("It is under way in its own conversation on the Mac.",)
    assert screen(machine).asked == "No calls for you here."


def test_next_to_depart_is_the_one_the_walk_names():
    entries = [*RUNS, entry("Q2"), entry("Q3")]
    named = stops(batch(entries, [start()], [row()], beside(next="Q3")))
    assert (named["Q2"], named["Q3"]) == (("ready", "waits for its turn"), ("ready", "next to depart"))
    none = stops(batch(entries, [start()], [row()]))
    assert none["Q2"][1] == none["Q3"][1] == "waits for its turn"
    assert sheet(batch([entry("Q2")]), "Q2").means == ("It waits for its turn.",
                                                       "It starts when its turn comes.")


def test_what_waits_for_one_thing_does_not_start_one_after_another():
    waits = [entry(f"Q{n}", unmet=[("Q1", "pending")]) for n in (2, 3)]
    assert sheet(batch([*RUNS, *waits], [start()], [row()]), "behind:Q1").means[-1] == (
        "They start by themselves once it has landed.")


@pytest.mark.parametrize(("limit", "says"), [
    ("hours", "Waiting for its service hours"), ("machine_cap", "Waiting for a task elsewhere to end"),
    ("unallowed", "Your call: a setting on this Mac was loosened"), ("room", "Nothing under way")])
def test_what_holds_a_batch_has_the_words_of_an_idle_chain(limit, says):
    machine = batch([entry("Q2")], said=beside(next="Q2", limit=limit, withheld="why"))
    assert front(machine).lines[0].says == says


@pytest.mark.parametrize("current", [(), (start(),)], ids=["nothing-runs", "one-runs"])
def test_a_batch_that_stopped_starting_is_the_users_call_and_its_card_resumes(current):
    machine = batch([*(RUNS if current else ()), entry("Q2")], current, [row()] if current else (),
                    beside(next="Q2", stopped=True), offered=[offer("resume"), offer("pause")])
    [card] = front(machine).waits
    assert card.kind == "not_started"
    still = "no free place is filled" if current else "nothing more starts by itself"
    assert card.says == f"2 tasks did not start, so {still} until you resume."
    assert (card.action.id, card.action.words) == ("resume", "Resume")
    assert card.action.confirm == offer("resume")["key"]
    assert stops(machine)["Q2"][1] == "next to depart, once you resume"
    if not current:
        assert front(machine).lines[0].says == "Nothing under way, your call"
    assert ids(screen(machine).actions) == ["pause", "resume"]


def test_one_task_that_did_not_start_is_said_as_one():
    machine = batch([entry("Q2")], said=beside(next="Q2", stopped=True, failed=1),
                    offered=[offer("resume")])
    [card] = front(machine).waits
    assert card.says.startswith("1 task did not start, so nothing more starts")


def test_a_stopped_batch_with_a_lost_window_is_seen_to_from_the_task():
    """There the chain offers the tries of that window, which start the batch again too."""
    machine = batch([*RUNS, entry("Q2")], [start(lost=lost("spent"))], [row(alive=False)],
                    beside(next="Q2", stopped=True), offered=[offer("renew"), offer("pause")])
    lost_card, stopped = sorted(front(machine).waits, key=lambda c: c.kind)
    assert (lost_card.action.id, stopped.action.id) == ("renew", "choose")


def test_an_entry_joined_into_another_is_not_said_to_have_landed():
    joined = entry("Q1", state="done", reason="the rest is carried by Q2")
    machine = batch([joined, entry("Q2")])
    assert stops(machine)["Q1"] == ("finished", "part of another task")
    assert sheet(machine, "Q1").means == ("Another task does its work too.",)
    landed = batch([{**joined, "session": "s1"}, entry("Q2")])
    assert sheet(landed, "Q1").means == ("It landed, and a later task has the rest of it.",)
