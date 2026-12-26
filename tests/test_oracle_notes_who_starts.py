"""Who starts a note's tasks, as the note and its sheet say it, held to what the engine does
(ADR-045 I24B): every setting of the line with every setting of the backlog, over
``oracle/chain.decide`` and a line in memory. Nothing is started.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone

import pytest
from notes_page import NOON, SORTING, NoteMac, entry, start
from test_oracle_reads import BILLING

from invariant.core.queue import BACKLOG, DONE, PROPOSE, QUEUED, STARTED, USER, Queue
from invariant.domains.queue import ORACLE
from invariant.oracle import chain
from invariant.oracle.chain import AUTO, OFF, ChainSettings, Ready
from invariant.oracle.chainview import _entry
from invariant.oracle.documents.feature import Course
from invariant.oracle.reads import OPEN_ITEM, Item

SETTINGS = [(line, backlog) for line in (AUTO, PROPOSE, OFF) for backlog in (AUTO, PROPOSE, OFF)]
#: What stands before it: the user's own, the backlog's, and one that is only suggested.
YOURS, ITS, SUGGESTED = {"added_by": USER}, {"added_by": BACKLOG}, {"added_by": USER, "mode": PROPOSE}
BEFORE = [(), (YOURS,), (ITS,), (SUGGESTED,), (ITS, YOURS), (YOURS, SUGGESTED, ITS), (YOURS, YOURS)]


def decided(queue: Queue, line: str, backlog: str, ready=()):
    return chain.decide(queue=queue, ready=ready, settings=ChainSettings(queue=line, backlog=backlog),
                        live=[], windows=0, now=datetime.fromtimestamp(NOON, timezone.utc))


def comes(queue: Queue, line: str, backlog: str, target: str) -> int | None:
    """How many go before ``target`` until the engine starts it by itself, or ``None`` where it
    never does. One that waits for the user is started by them, and is over then."""
    for before in range(len(queue.entries) + 1):
        verdict = decided(queue, line, backlog)
        found = verdict.candidate
        if found is None or found.entry is None:
            return None
        if found.entry == target:
            return before if (verdict.verdict, verdict.mode) == (chain.START, AUTO) else None
        queue.find(found.entry).state = DONE
    raise AssertionError("the line never ends")


def show(mac: NoteMac, queue: Queue, line: str, backlog: str) -> None:
    """The line as the oracle has it after a step: with what that suggests."""
    verdict = decided(queue, line, backlog)
    offered = [one.entry for one in verdict.proposals]
    if verdict.verdict == chain.START and verdict.mode == PROPOSE and verdict.candidate.entry:
        offered.append(verdict.candidate.entry)
    mac.course = Course(True, True, starts=line == AUTO, items_start=backlog == AUTO)
    mac.entries = [_entry(entry, n) for n, entry in enumerate(queue.entries, 1)]
    mac.state = {"proposals": [{"source": "queue", "entry": entry, "ref": "x", "since": None}
                               for entry in offered]}


def tasks(count: int, one: str) -> str:
    return f"{count} task{'' if count == 1 else 's'} {'is' if count == 1 else 'are'} before {one}."


@pytest.mark.parametrize("line, backlog", SETTINGS)
@pytest.mark.parametrize("how", [ITS, YOURS], ids=["from the backlog", "put there by the user"])
def test_an_item_says_what_the_engine_does(tmp_path, line, backlog, how):
    mac = NoteMac(tmp_path)
    note = mac.keep()["note"]["id"]
    mac.book.became(note, "IDEA_7", False)
    mac.items = {"IDEA_7": Item("Tokens last an hour", OPEN_ITEM)}
    for before in BEFORE:
        queue = Queue()
        for number, more in enumerate(before):
            queue.add(f"IDEA_{number}", **more)
        target = queue.add("IDEA_7", **how).id
        show(mac, queue, line, backlog)
        said = mac.note()["says"]
        waits = comes(queue, line, backlog, target)
        assert said == "In the backlog, and on the line. " + (
            "It starts when you start it." if waits is None else
            tasks(waits, "it") if waits else "It stands first on the line."), before


@pytest.mark.parametrize("line, backlog", SETTINGS)
def test_a_note_that_waits_says_what_the_engine_does(tmp_path, line, backlog):
    mac = NoteMac(tmp_path)
    mac.keep()
    for before in BEFORE:
        queue = Queue()
        for number, more in enumerate(before):
            queue.add(f"IDEA_{number}", **more)
        target = queue.add(SORTING, added_by=ORACLE).id
        mac.book._each(BILLING, lambda one, asked=target: replace(one, asked=asked))
        show(mac, queue, line, backlog)
        running = mac.note()["says"]
        mac.state["paused"] = {"by": "user"}
        paused = mac.note()["says"]
        waits = comes(queue, line, backlog, target)
        if waits is None:
            assert running == "Waits to be sorted, once you start “Sort your notes” on the line."
            assert paused == ("Waits to be sorted, once you resume the line and start “Sort your "
                              "notes” there.")
            continue
        assert running == "Waits to be sorted. " + (
            tasks(waits, "that") if waits else "That starts by itself soon."), before
        assert paused == ("Waits to be sorted. The line is paused, so that waits until you resume "
                          "it.")


@pytest.mark.parametrize("mirror", [True, False])
@pytest.mark.parametrize("line, backlog", SETTINGS)
def test_the_sheet_promises_what_the_engine_does(tmp_path, line, backlog, mirror):
    mac = NoteMac(tmp_path)
    mac.course = Course(True, mirror, starts=line == AUTO, items_start=backlog == AUTO)
    promised = mac.notes()["becomes"]
    sorting, item = Queue(), Queue()
    by_itself = comes(sorting, line, backlog, sorting.add(SORTING, added_by=ORACLE).id) is not None
    assert ("once you start that on the line" in promised) is not by_itself
    if mirror:
        starts = comes(item, line, backlog, item.add("IDEA_7", added_by=BACKLOG).id) is not None
        assert "gives it a place on the line" in promised
        assert promised.endswith("It starts when you start it.") is not starts
        return
    # It gets no entry, and the engine takes it from the backlog where nothing is on the line.
    verdict = decided(item, line, backlog, [Ready("IDEA_7", "Tokens last an hour", "accepted")])
    starts = (verdict.verdict, verdict.mode) == (chain.START, AUTO)
    assert promised.endswith("It starts by itself once nothing is left to start on the line.") is starts
    assert promised.endswith("It goes on the line when you put it there.") is not starts
    item.add("IDEA_8", added_by=USER)
    assert item.entries[0].state == QUEUED
    assert decided(item, line, backlog, [Ready("IDEA_7", "x", "accepted")]).candidate.entry == "Q1"


#: A line whose tasks run side by side, and one whose batch takes nothing more.
SIDE_BY_SIDE = {"next": "Q9", "limit": None, "withheld": None, "failed": 0, "stopped": False,
                "winding": False}
ENDING = {**SIDE_BY_SIDE, "next": None, "winding": True}


@pytest.mark.parametrize("beside, running", [
    (SIDE_BY_SIDE, 0), (SIDE_BY_SIDE, 1), (SIDE_BY_SIDE, 2), (ENDING, 2), (ENDING, 3)],
    ids=["none under way", "one under way", "two under way", "ending with two", "ending with three"])
def test_on_parallel_tracks_a_note_promises_no_earlier_turn(tmp_path, beside, running):
    """What is added while a batch runs waits for its end, also where nothing of it is under
    way because somebody has the files, and while its last tasks finish."""
    mac = NoteMac(tmp_path)
    mac.keep()
    mac.book.look()
    asked = mac.book.get(mac.notes()["notes"][0]["id"]).asked
    mac.entries = [entry(asked, ref=SORTING, added_by=ORACLE)]
    mac.entries += [entry(f"Q7{n}", ref=f"BUG_{n}", state=STARTED, session=f"s{n}")
                    for n in range(running)]
    mac.starts = [start(f"Q7{n}", f"s{n}") for n in range(running)]
    mac.state = {"beside": beside}
    assert mac.note()["says"] == ("Waits to be sorted. Its turn comes at the latest when the "
                                  "parallel tracks are done.")
