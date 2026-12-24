"""ADR-046 increment 8: which entry of a batch starts next, and why not the others (D5, D22).

The walk is pure: a queue, a batch and what is shared go in, the entry to start and a reason
for each one passed over come out. ``tests/test_adr_046_batchstep.py`` holds what the ledger
makes of it, ``tests/test_adr_046_rehearsal.py`` a whole batch over real worktrees.
"""

from __future__ import annotations

import itertools
import random

import pytest

from invariant.core.parts import Common
from invariant.core.queue import BACKLOG, DONE, FAILED, STARTED, Queue
from invariant.core.sharing import (
    BACKLOG_PLACE,
    KEEP,
    NEEDED_PLACE,
    PUT_BACK,
    Sharing,
    Sign,
)
from invariant.oracle import batch
from invariant.oracle.batch import Board
from invariant.oracle.chain import ChainSettings

NOW = 1_000_000.0
COMMON = Common(("docs/",), ())


class Project:
    """A queue and what its running tasks share, in memory."""

    def __init__(self) -> None:
        self.queue = Queue()
        self.shared = Sharing.begun(NOW, "", COMMON)
        self.own: list[str] = []
        self.settings = ChainSettings()
        self.items: dict[str, tuple[str, str]] = {}
        self.unreproduced: dict[str, int] = {}

    def add(self, ref: str, *parts: str, unknown: str | None = None, waits=None,
            backlog: bool = False, own: bool = True, **more) -> str:
        entry = self.queue.add(ref, added_by=BACKLOG if backlog else "user",
                               parts=list(parts) or None, looked=unknown,
                               waits_on=waits, **more)
        if own and not backlog:
            self.own.append(entry.id)
        return entry.id

    def runs(self, ref: str, *parts: str, waits: str = "", looking: bool = False,
             since: float = NOW, **more) -> str:
        """A task that was started, with what its session says of itself."""
        entry = self.add(ref, *parts, **more)
        self.starts(entry, looking=looking, since=since)
        self.shared.signs[entry] = Sign(waits=waits)
        return entry

    def starts(self, entry: str, looking: bool | None = None, since: float = NOW) -> None:
        found = self.queue.find(entry)
        self.queue.mark(entry, STARTED)
        self.shared.start(
            entry, name=found.ref, parts=found.parts, place=batch.place(self.queue, entry, self.own),
            looking=(not found.parts and not found.looked) if looking is None else looking,
            now=since, running=True)

    def by_hand(self, session: str, *files: str) -> None:
        self.shared.joined(session, session, NOW)
        for name in files:
            self.shared.reach(session, name)

    def choice(self, places: int = 1) -> batch.Choice:
        return batch.choose(Board(
            queue=self.queue, entries=tuple(self.own), shared=self.shared, places=places,
            settings=self.settings, items=self.items, unreproduced=self.unreproduced, now=NOW))

    def next(self, places: int = 1) -> str | None:
        found = self.choice(places).candidate
        return found.ref if found else None

    def said(self, ref: str) -> str:
        return {p.ref: p.why for p in self.choice().passed}[ref]


@pytest.fixture
def p() -> Project:
    return Project()


# -- each row of D5's table -----------------------------------------------------------


def test_an_entry_held_by_a_loop_is_passed_over_and_the_others_go_on(p):
    p.add("one", "one.py", waits=["Q2"])
    p.add("two", "two.py", waits=["Q1"])
    p.add("into", "into.py", waits=["Q1"])
    p.add("free", "free.py")
    assert p.next() == "free"
    said = p.said("one")
    assert "Q1 → Q2 → Q1" in said and "invariant queue wait-on Q1 --clear" in said
    assert "Q1 → Q2 → Q1" in p.said("into")


def test_an_entry_that_waits_says_for_what_and_how_that_stands(p):
    p.runs("Numbers", "numbers.py")
    p.add("after", "after.py", waits=["Q1"])
    p.add("later", "later.py", waits=["Q2"])
    p.items = {"IDEA_7": ("open", "accepted")}
    p.add("item", "item.py", waits=["IDEA_7"])
    p.add("free", "free.py")
    assert p.next() == "free"
    assert p.said("after") == "waits on Numbers, which is running"
    assert p.said("later") == "waits on after, which has not started"
    assert p.said("item") == "waits on IDEA_7, which is accepted"


def test_below_a_look_one_that_said_its_files_waits_and_one_that_did_not_looks(p):
    p.runs("Theme", looking=True)
    p.add("declared", "a.py")
    p.add("silent")
    assert p.next() == "silent" and p.choice().candidate.looks
    assert p.said("declared") == "next, after Theme, which says its files first"


@pytest.mark.parametrize("late", [{"since": NOW - 15 * 60}, {"waits": "waits for you"},
                                  {"waits": "is stuck"}, {"waits": "has lost its window"}])
def test_a_look_that_is_late_or_cannot_answer_holds_nobody(p, late):
    p.runs("Theme", looking=True, **late)
    p.add("declared", "a.py")
    assert p.next() == "declared"


def test_one_that_said_nothing_looks_at_its_place_before_lower_ones_that_did(p):
    p.add("silent")
    p.add("declared", "a.py")
    found = p.choice()
    assert found.candidate.ref == "silent" and found.candidate.looks
    assert p.said("declared") == "next, after silent, which says its files first"


def test_one_that_cannot_say_stops_the_walk_and_runs_once_nobody_works(p):
    running = p.runs("Numbers", "numbers.py")
    p.add("everything", unknown="it renames every module")
    p.add("silent"), p.add("declared", "a.py"), p.add("mirrored", backlog=True)
    assert p.next() is None
    assert p.said("everything") == "next, by itself, once Numbers has landed"
    assert p.said("silent") == p.said("declared") == (
        "next, after everything, which runs by itself first")
    p.queue.mark(running, DONE)
    p.shared.over(running, landed=True)
    found = p.choice()
    assert found.candidate.ref == "everything" and not found.candidate.looks


@pytest.mark.parametrize("waits", ["waits for you", "is stuck", "has lost its window"])
def test_one_that_runs_by_itself_does_not_wait_for_one_that_asks_or_is_stuck(p, waits):
    p.runs("asks", "a.py", waits=waits)
    p.by_hand("hand", "h.py")
    p.add("everything", unknown="it renames every module")
    assert p.next() == "everything"


def test_while_one_runs_by_itself_nothing_starts_and_around_it_when_it_asks(p):
    alone = p.runs("everything", unknown="it renames every module")
    p.shared.reach(alone, "changed.py")
    p.add("free", "free.py"), p.add("same", "changed.py"), p.add("silent")
    assert p.next() is None
    assert {p.said(r) for r in ("free", "same", "silent")} == {
        "waits for everything, which runs by itself"}
    p.shared.signs[alone] = Sign(waits="waits for you")
    assert p.next() == "free"
    assert p.said("same") == "waits for everything, which is changing changed.py and waits for you"


def test_an_entry_whose_file_a_running_task_said_or_changed_waits_for_it(p):
    running = p.runs("Numbers", "core/items.py")
    p.shared.reach(running, "found/later.py")
    p.by_hand("hand work", "by/hand.py")
    for name in ("core/items.py", "found/later.py", "by/hand.py"):
        p.add(name, name)
    p.add("folder", "core/")
    p.add("common", "docs/page.rst")
    assert p.next() == "common"
    assert p.said("core/items.py") == "waits for Numbers, which is changing core/items.py"
    assert p.said("found/later.py") == "waits for Numbers, which is changing found/later.py"
    assert p.said("by/hand.py") == "waits for hand work, which is changing by/hand.py"
    assert "core/items.py" in p.said("folder")


def test_a_part_kept_for_an_entry_above_is_not_taken_by_one_below(p):
    p.runs("Numbers", "a.py")
    p.add("first", "a.py", "b.py")
    p.add("second", "b.py", "c.py")
    p.add("third", "c.py")
    p.add("fourth", "d.py")
    assert p.next() == "fourth"
    assert p.said("second") == "b.py is kept for first, which stands above"
    assert p.said("third") == "c.py is kept for second, which stands above"


def test_nothing_is_kept_while_who_has_the_file_asks_or_is_stuck(p):
    p.runs("asks", "a.py", waits="waits for you")
    p.runs("works", "z.py")
    p.add("first", "a.py", "z.py", "b.py")
    p.add("second", "b.py")
    assert p.next() == "second"
    p.shared.signs["Q1"] = Sign()
    assert p.next() is None


def test_an_entry_with_nothing_in_its_way_starts(p):
    p.add("first", "a.py")
    p.add("second", "b.py")
    found = p.choice()
    assert found.candidate.ref == "first" and found.candidate.note is None
    assert p.said("second") == "next, as soon as there is a place and room"


def test_with_no_place_free_nothing_starts_and_what_is_ready_keeps_its_files(p):
    p.add("first", "a.py")
    p.add("second", "a.py", "b.py")
    found = p.choice(places=0)
    assert found.candidate is None
    assert found.kept == {"Q1": 1, "Q2": 2}


def test_an_entry_that_goes_ahead_is_told_of_whom_and_why(p):
    p.runs("Numbers", "a.py")
    p.add("first", "a.py")
    p.add("second", "b.py")
    note = p.choice().candidate.note
    assert note == ("Started ahead of others: Q2 first waits for Numbers, which is changing "
                    "a.py.")


def test_no_reason_names_what_an_entry_did_not_say(p):
    p.runs("Theme", looking=True), p.runs("Numbers", "a.py")
    p.add("silent"), p.add("everything", unknown="nobody can tell"), p.add("declared", "a.py")
    p.add("another"), p.add("waits", waits=["Q1"])
    for said in p.choice(places=0).passed:
        assert not any(word in said.why for word in (
            "not said", "unknown", "nobody can tell", "missing", "declared", "did not"))


def test_a_bug_that_is_not_proven_is_proven_first_and_a_model_goes_with_the_entry(p):
    p.unreproduced = {"BUG_1": 2}
    p.add("BUG_1", "a.py")
    found = p.choice().candidate
    assert found.reproduce and found.residue == 2 and found.entry == "Q1"


def test_a_proposal_and_an_entry_outside_the_batch_are_not_walked(p):
    p.add("proposed", "a.py", mode="propose")
    p.add("later", "b.py", own=False)
    assert p.next() is None
    assert [e.ref for e in p.choice().passed] == ["proposed"]


# -- tasks that came from the backlog by themselves (D22) -----------------------------------


@pytest.fixture
def full(p):
    """One of the batch's own works, and nothing else of its own can start."""
    p.runs("Numbers", "a.py")
    p.add("blocked", "a.py")
    return p


def test_a_free_place_none_of_its_own_can_take_goes_to_the_backlog(full):
    full.add("mirrored", "m.py", backlog=True)
    found = full.choice()
    assert found.candidate.ref == "mirrored" and found.fills
    assert "mirrored" not in {e.ref for e in found.passed}


@pytest.mark.parametrize("setting", ["propose", "off"])
def test_none_where_the_setting_does_not_let_them(full, setting):
    full.settings = ChainSettings(backlog=setting)
    full.add("mirrored", "m.py", backlog=True)
    assert full.next() is None


def test_none_beside_own_ones_that_only_ask_nor_after_the_last_own_one(p):
    asks = p.runs("asks", "a.py", waits="waits for you")
    p.add("mirrored", "m.py", backlog=True)
    assert p.next() is None
    p.shared.signs[asks] = Sign()
    assert p.next() == "mirrored"
    p.queue.mark(asks, DONE)
    p.shared.over(asks, landed=True)
    assert p.next() is None


def test_none_while_one_of_its_own_looks_or_is_ready(full):
    full.runs("Theme", looking=True)
    full.add("mirrored", "m.py", backlog=True)
    assert full.next() is None


def test_none_takes_a_file_one_of_its_own_still_needs(full):
    full.items = {"IDEA_1": ("open", "accepted")}
    full.add("waits", "w.py", waits=["IDEA_1"])
    for name in ("a.py", "w.py"):
        full.add(f"takes {name}", name, backlog=True)
    assert full.next() is None
    full.add("free", "m.py", backlog=True)
    assert full.next() == "free"


def test_nor_one_that_was_passed_over_because_its_file_is_with_a_stuck_task(p):
    p.runs("asks", "a.py", waits="waits for you")
    p.runs("works", "z.py")
    p.add("needs", "a.py", "b.py")
    p.add("mirrored", "b.py", backlog=True)
    assert p.next() is None


def test_they_go_in_their_order_and_one_that_is_blocked_keeps_its_files_from_those_below(full):
    full.add("first", "a.py", "m.py", backlog=True)
    full.add("second", "m.py", backlog=True)
    full.add("cannot say", backlog=True, unknown="it changes everything")
    full.add("silent", backlog=True)
    found = full.choice()
    assert found.candidate.ref == "silent" and found.candidate.looks
    assert found.kept["Q3"] == BACKLOG_PLACE + 3


def test_a_place_in_the_walk_puts_the_backlog_last_and_what_is_only_needed_before_it(full):
    waits = full.add("waits", "w.py", waits=["Q1"])
    mirrored = full.add("mirrored", "m.py", backlog=True)
    assert batch.place(full.queue, waits, full.own) == 3
    assert batch.place(full.queue, mirrored, full.own) == BACKLOG_PLACE + 4
    kept = full.choice().kept
    assert kept["Q2"] == 2 and kept[waits] == NEEDED_PLACE + 3


@pytest.mark.parametrize("held", ["it waits", "a stuck task has its file"])
def test_a_backlog_task_that_cannot_run_keeps_nothing_from_those_below_it(full, held):
    if held == "it waits":
        full.items = {"IDEA_1": ("open", "accepted")}
        full.add("first", "m.py", backlog=True, waits=["IDEA_1"])
    else:
        full.runs("asks", "x.py", waits="waits for you")
        full.add("first", "x.py", "m.py", backlog=True)
    second = full.add("second", "m.py", backlog=True)
    found = full.choice()
    assert found.candidate.entry == second and found.fills
    assert "first" not in {full.queue.find(e).ref for e in found.kept}
    # A look of the backlog that says the same file may keep it too.
    looks = full.runs("mirrored", looking=True, backlog=True)
    full.queue.mark(second, DONE)
    kept = full.choice(places=0).kept
    full.shared.keep({e: batch.kept_task(full.queue, e, at) for e, at in kept.items()})
    assert full.shared.answer(looks, ["m.py"], NOW).kind == KEEP


def test_one_that_needs_a_file_kept_for_an_entry_that_waits_itself_keeps_nothing(full):
    full.items = {"IDEA_1": ("open", "accepted")}
    own = full.add("own", "w.py", waits=["IDEA_1"])
    full.add("first", "w.py", "m.py", backlog=True)
    second = full.add("second", "m.py", backlog=True)
    found = full.choice()
    assert found.candidate.entry == second and own in found.kept
    assert [full.queue.find(e).ref for e in found.kept if e not in full.own] == ["second"]


def test_a_backlog_task_that_only_waits_for_its_turn_still_keeps_its_files(full):
    first = full.add("first", "a.py", "m.py", backlog=True)
    full.add("second", "m.py", backlog=True)
    found = full.choice()
    assert found.candidate is None and first in found.kept


def test_one_that_was_named_is_the_batchs_own_at_its_place(p):
    named = p.add("mirrored", "m.py", backlog=True)
    p.own.append(named)
    p.add("below", "m.py")
    assert p.next() == "mirrored" and not p.choice().fills


@pytest.mark.parametrize("waits", ["", "waits for you"])
def test_a_backlog_task_that_cannot_say_its_files_is_put_back_and_keeps_nothing(full, waits):
    looks = full.runs("mirrored", looking=True, backlog=True)
    full.shared.signs["Q1"] = Sign(waits=waits)
    answer = full.shared.answer(looks, None, NOW)
    assert answer.kind == PUT_BACK and looks not in full.shared.kept


def test_a_look_that_cannot_say_lets_a_ready_entry_above_it_go_first(p):
    p.add("ready", "a.py")
    looks = p.runs("silent", looking=True)
    kept = p.choice(places=0).kept
    p.shared.keep({e: batch.kept_task(p.queue, e, at) for e, at in kept.items()})
    answer = p.shared.answer(looks, None, NOW)
    assert answer.kind == PUT_BACK
    assert answer.taken[0].words() == (
        "ready, which stands above, goes first, and this one runs by itself")


def test_what_an_own_entry_needs_is_kept_from_the_answer_of_a_backlog_look(full):
    full.add("waits", "w.py", waits=["Q1"])
    looks = full.runs("mirrored", looking=True, backlog=True)
    mine = full.runs("own look", looking=True)
    kept = full.choice(places=0).kept
    full.shared.keep({e: batch.kept_task(full.queue, e, place) for e, place in kept.items()})
    assert full.shared.answer(mine, ["w.py"], NOW).kind == KEEP
    assert full.shared.answer(looks, ["m.py"], NOW).kind == KEEP
    full.shared.tasks.pop(mine)
    again = full.runs("another", looking=True, backlog=True)
    assert full.shared.answer(again, ["w.py"], NOW).kind == PUT_BACK


# -- nobody is overtaken ----------------------------------------------------------------------


def _one_batch(seed: int) -> None:
    """A batch played to its end: nothing asks or is late, so no entry may start after one
    below it that wants the same file, and never more than the limit run."""
    rng = random.Random(seed)
    p, files = Project(), ["a.py", "b.py", "c.py", "d.py"]
    wants: dict[str, tuple[str, ...]] = {}
    for n in range(8):
        chosen = tuple(sorted(rng.sample(files, rng.choice([1, 1, 2]))))
        kind = rng.choice(["says", "says", "looks", "looks", "cannot"])
        entry = p.add(f"t{n}", *(chosen if kind == "says" else ()),
                      unknown="nobody can tell" if kind == "cannot" else None)
        wants[entry] = tuple(files) if kind == "cannot" else chosen
    built: list[str] = []
    cannot = {e.id for e in p.queue.entries if e.looked} | {
        e for e in wants if rng.random() < 0.2 and not p.queue.find(e).parts}
    running: list[str] = []
    for _ in range(400):
        open_ = [e for e in p.queue.entries if e.state != DONE]
        if not open_:
            break
        moves = ["start"] * (len(running) < 3) + ["answer"] * any(
            p.shared.tasks[e].looking for e in running) + ["land"] * any(
            not p.shared.tasks[e].looking for e in running)
        move = rng.choice(moves or ["start"])
        found = p.choice(places=3 - len(running))
        if move == "start" or rng.random() < 0.3:
            # The step notes what is kept at its walk; an answer may come before the next one.
            p.shared.keep({e: batch.kept_task(p.queue, e, at) for e, at in found.kept.items()})
        if move == "start" and found.candidate is not None:
            entry = found.candidate.entry
            entry_ = p.queue.find(entry)
            p.queue.mark(entry, STARTED)
            p.shared.start(entry, name=entry_.ref, parts=entry_.parts,
                           place=batch.place(p.queue, entry, p.own),
                           looking=found.candidate.looks, now=NOW)
            running.append(entry)
            if not found.candidate.looks:
                built.append(entry)
        elif move == "answer":
            entry = rng.choice([e for e in running if p.shared.tasks[e].looking])
            says = None if entry in cannot else list(wants[entry])
            wants[entry] = tuple(files) if says is None else wants[entry]
            answer = p.shared.answer(entry, says, NOW)
            if answer.kind == PUT_BACK:
                p.queue.declare(entry, says, None if says else "nobody can tell")
                p.queue.requeue(entry)
                p.shared.over(entry, landed=False)
                running.remove(entry)
            elif not p.shared.tasks[entry].looking:
                p.queue.declare(entry, says, None if says else "nobody can tell")
                built.append(entry)
        elif move == "land":
            entry = rng.choice([e for e in running if not p.shared.tasks[e].looking])
            p.queue.mark(entry, DONE)
            p.shared.over(entry, landed=True)
            running.remove(entry)
        assert len(running) <= 3
    assert sorted(built) == sorted(wants), "every entry of the batch was built once"
    for upper, lower in itertools.combinations(sorted(wants, key=lambda e: int(e[1:])), 2):
        if set(wants[upper]) & set(wants[lower]):
            assert built.index(upper) < built.index(lower), (seed, upper, lower, built)


@pytest.mark.parametrize("seed", range(150))
def test_in_no_order_is_an_entry_built_after_one_below_it_that_wants_the_same_file(seed):
    _one_batch(seed)


# -- what is in a batch (D4, ruling 7) ------------------------------------------------------------


def test_everything_queued_but_the_backlogs_and_the_proposals(p):
    p.runs("runs", "a.py"), p.add("queued"), p.add("mirrored", backlog=True)
    p.add("proposed", mode="propose")
    found = batch.members(p.queue, None, p.items)
    assert found.entries == ("Q1", "Q2") and found.joined == ()
    assert [(e, why) for e, _ref, why in found.left_out] == [
        ("Q4", "a proposal, which only you start")]


def test_what_an_entry_waits_for_joins_it_with_what_that_waits_for(p):
    p.items = {"IDEA_3": ("open", "accepted")}
    p.add("base")
    p.add("IDEA_3", backlog=True)
    p.add("middle", waits=["Q1", "IDEA_3"])
    p.add("named", waits=["Q3"])
    p.add("other")
    found = batch.members(p.queue, ["Q4"], p.items)
    assert found.entries == ("Q1", "Q2", "Q3", "Q4") and found.joined == ("Q1", "Q2", "Q3")


def test_what_carries_the_rest_of_a_finished_one_and_the_retry_of_a_failed_one_join(p):
    p.add("left some"), p.add("failed")
    p.add("the rest"), p.add("failed", retry_of="Q2")
    p.queue.mark("Q1", DONE, reason="the rest is carried by Q3")
    p.queue.mark("Q2", FAILED, reason="x")
    p.add("named", waits=["Q1", "Q2"])
    assert batch.members(p.queue, ["Q5"], p.items).entries == ("Q3", "Q4", "Q5")


def test_a_label_that_serves_the_item_joins_and_a_named_proposal_is_left_out(p):
    p.items = {"IDEA_3": ("open", "accepted")}
    p.add("a label", serves="IDEA_3"), p.add("named", waits=["IDEA_3"])
    p.add("proposed", mode="propose")
    found = batch.members(p.queue, ["Q2", "Q3"], p.items)
    assert found.entries == ("Q1", "Q2") and [e for e, _, _ in found.left_out] == ["Q3"]


def test_an_entry_that_took_another_of_the_batch_in_belongs_to_it(p):
    p.add("lead"), p.add("joined")
    p.queue.mark("Q2", DONE, reason="the rest is carried by Q1")
    p.queue.find("Q1").joined = [{"entry": "Q2", "ref": "joined"}]
    assert batch.members(p.queue, ["Q2"], p.items, still=True).entries == ("Q1",)
