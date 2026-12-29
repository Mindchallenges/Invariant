"""What each stop of a project's line is, and what is said of it (ADR-045 D3, I5).

One recorded machine state for each row of D3's table, in its order, read
through ``oracle/reads`` as the app's routes will; then the folds, the
sentence over the line, several running stops, the keys, and what waits.
"""

from __future__ import annotations

import copy
import datetime
import itertools
import re
from typing import get_args

import pytest
from app_words import in_the_source_of, old_words
from test_oracle_reads import (
    BILLING,
    DAY,
    HOUR,
    NOW,
    Machine,
    billing,
    entry,
    idle,
    iso,
    lost,
    offer,
    row,
    signal,
    start,
    state,
    window,
)

from invariant.core.plainwords import plain
from invariant.oracle import (
    linecards,
    linehalts,
    lines,
    linescreens,
    linewords,
    lostwords,
    slots,
    stopkinds,
    stopsheet,
    waits,
)
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import schema_of, to_json
from invariant.oracle.contract.lines import Lines, Project, StopKind, Stops, StopSheet
from invariant.oracle.contract.shared import Action, Card, Opens
from invariant.oracle.history import Ended

FILED = signal("waiting", "filed")
STALLED = signal("stalled", "unknown")


def seen(machine: Machine):
    """The one project's line, drawn wide enough to hold everything."""
    reads = machine.read()
    return lines.line(reads, reads.projects[0], around=99)


def stops(machine: Machine) -> dict[str, tuple[str, str]]:
    """Each stop by the end of its key: its kind and how it stands."""
    line = seen(machine)
    return {s.key.partition("|stop:")[2]: (s.kind, s.says)
            for s in (*line.past, *line.now, *line.next)}


def sheet(machine: Machine, key: str, *more: Action) -> StopSheet:
    found = stopsheet.sheet(machine.read(), f"{BILLING}|stop:{key}", lambda subject: more)
    assert found is not None
    check(to_json(found), schema_of(StopSheet))
    return found


def ids(actions) -> list[str]:
    return [a.id for a in actions]


#: What is said of a task that waits, of what it was put on the line with.
_WAITING = {"What it is to do", "Put on the line by", "Serves", "Reproduction"}

#: A machine for each row of D3's table: the stop it makes, how it stands.
RUNS = [entry("Q1", state="started", session="s1")]
STATES = {
    "asks": (billing(RUNS, [start()], [row(signals=[FILED])]), "Q1", "asks you"),
    "asks for a permission": (
        billing(RUNS, [start()], [row(turn="waiting", signals=[signal("waiting", "permission")],
                                      waiting={"since": iso(NOW - 3 * HOUR)})]),
        "Q1", "asks for your permission since this morning"),
    "asks, by a wait nobody can read": (
        billing(RUNS, [start()], [row(signals=[signal("waiting", "input")])]), "Q1", "your call"),
    "asks, for free documents": (
        billing(RUNS, [start()], [row(turn="idle", signals=[signal("docs_granted")])]), "Q1",
        "your call"),
    "asks, by a refused step": (
        billing(RUNS, [start()], [row(turn="idle", signals=[signal("gate_blocked")])]), "Q1",
        "your call"),
    "asks, finished": (
        billing(RUNS, [start()], [row(turn="idle", signals=[signal("finished", "reviewed")])]),
        "Q1", "your call"),
    "asks, by its report": (
        billing(RUNS, [start()], [row(turn="idle", signals=[signal("stuck", "reported")],
                                      report={"outcome": "blocked", "note": "No key.",
                                              "at": iso(NOW - DAY)})]),
        "Q1", "your call since yesterday"),
    "reopening": (billing(RUNS, [start(lost=lost("again", NOW + 60))], [row(alive=False)]), "Q1",
                  "its conversation closed, reopening by itself"),
    "reopening, before the ledger knows": (
        billing(RUNS, [start()], [row(alive=False)]), "Q1",
        "its conversation closed, reopening by itself"),
    "reopening, not told": (billing(RUNS, [start()], [row(alive=None)]), "Q1",
                            "looking whether its conversation is still open"),
    "reopening, never bound": (billing(RUNS, [start(session=None)]), "Q1",
                               "its conversation did not open, it goes back on the line"),
    "stuck": (billing(RUNS, [start(lost=lost("spent"))], [row(alive=False)]), "Q1",
              "its conversation closed, your call"),
    "stuck, nothing follows it": (billing(RUNS, rows=[row(alive=False)]), "Q1",
                                  "its conversation closed, your call"),
    "stuck, paused": (
        billing(RUNS, [start()], [row(alive=False)], paused={"reason": "x"}), "Q1",
        "its conversation closed, it reopens once you resume"),
    "running": (billing(RUNS, [start()], [row()]), "Q1", "under way for 8 days"),
    "running, its window opens": (billing(RUNS, [start(session=None, starting=True, state="launching")]), "Q1",
                                  "its conversation opens"),
    "running, and still": (
        billing(RUNS, [start()], [row(turn="idle", signals=[STALLED],
                                      last_activity=NOW - 5 * HOUR)]),
        "Q1", "still for 5 hours"),
    "running, by hand": (billing(rows=[row("s7")]), "session:s7", "opened by hand"),
    "quiet": (billing(rows=[row("s7", turn="idle", signals=[STALLED],
                                last_activity=NOW - 10 * DAY)]),
              "session:s7", "idle for 10 days"),
    "never": (billing([entry("Q5", state="failed"), entry("Q6", unmet=[("Q5", "never")])]), "Q6",
              "cut off"),
    "never, behind one": (
        billing([entry("Q6", unmet=[("IDEA_2", "never")]), entry("Q7"),
                 entry("Q8", unmet=[("Q6", "pending")])]), "Q8", "cut off"),
    "never, a loop": (
        billing([entry("Q2", unmet=[("Q3", "pending")]), entry("Q9"),
                 entry("Q3", unmet=[("Q2", "pending")])],
                loops=[{"entries": ["Q2", "Q3"]}]), "Q3", "waits in a circle"),
    "held": (billing([entry("Q1"), entry("Q2")], rows=[window(), window("h-y")],
                     idle=idle("Q1", window={"name": None, "session": None})),
             "Q1", "held by 2 open conversations"),
    "waits": (billing([entry("Q1"), entry("Q2", unmet=[("Q1", "pending"),
                                                       ("IDEA_3", "pending")])]), "Q2",
              "after “Import the invoices” and 1 more"),
    "offer": (billing([entry("Q1", mode="propose")]), "Q1", "a suggestion: your yes starts it"),
    "offer from the backlog": (
        billing(proposals=[{"source": "backlog", "entry": None, "ref": "IDEA_3", "title": None,
                            "since": None}]), "item:IDEA_3", "a suggestion: your yes starts it"),
    "ready": (billing([entry("Q1"), entry("Q2")]), "Q1", "next to depart"),
    "ready, later": (billing([entry("Q1"), entry("Q2")]), "Q2", "ready to depart"),
    "failed": (billing([entry("Q1", state="failed")]), "Q1", "failed"),
    "failed, that day": (
        billing([entry("Q1", state="failed")],
                ends={"Q1": Ended(BILLING, "C1", "Q1", "", "", None, NOW - 6 * DAY, "failed")}),
        "Q1", "10 Dec, failed"),
    "finished": (billing([entry("Q1", state="done")]), "Q1", "finished"),
    "finished, that day": (
        billing([entry("Q1", state="done")],
                ends={"Q1": Ended(BILLING, "C1", "Q1", "", "", NOW - 4 * DAY - 21 * HOUR,
                                  NOW - 4 * DAY, "done")}), "Q1", "12 Dec, 21 h"),
    "finished, a year ago": (
        billing([entry("Q1", state="done")],
                ends={"Q1": Ended(BILLING, "C1", "Q1", "", "", NOW - 365 * DAY - 600,
                                  NOW - 365 * DAY, "done")}), "Q1", "16 Dec 2025, 10 min"),
}


class TestWhatAStopIs:
    @pytest.mark.parametrize("name", STATES)
    def test_one_recorded_state_a_row(self, name):
        machine, key, says = STATES[name]
        assert stops(machine)[key] == (name.partition(",")[0].partition(" ")[0], says)

    def test_every_kind_is_an_entry_in_the_tables_order(self):
        assert tuple(k.id for k in stopkinds.KINDS) == get_args(StopKind)
        assert {name.partition(",")[0].partition(" ")[0] for name in STATES} == set(
            get_args(StopKind))

    @pytest.mark.parametrize("name", STATES)
    def test_what_is_said_is_plain_words_and_whole_sentences(self, name):
        machine, key, _ = STATES[name]
        shown = sheet(machine, key)
        assert shown.means and all(plain(s) and s.endswith((".", "”")) for s in shown.means)
        assert shown.stands.endswith(".") and plain(shown.stands)
        line = seen(machine)
        assert plain(line.says) and plain(line.totals) and not line.says.endswith(".")

    @pytest.mark.parametrize("name", STATES)
    def test_it_never_says_under_way_without_a_window(self, name):
        machine, _, _ = STATES[name]
        windows = [s for s in machine.project().sessions if s.window == "open"]
        if not windows:
            said = seen(machine).says
            assert not said.startswith("Under way") and "tasks under way" not in said

    def test_the_first_that_holds_decides(self):
        """A lost job whose session asks is a question first; a reported one with a
        question filed asks the question."""
        assert stops(billing(RUNS, [start(lost=lost())], [row(alive=False, signals=[FILED])]))[
            "Q1"][0] == "asks"

    def test_a_kept_look_at_a_lost_window_that_is_back_is_running(self):
        assert stops(billing(RUNS, [start(lost=lost())], [row()]))["Q1"][0] == "running"

    def test_an_ended_tasks_session_that_goes_on_is_a_stop_of_its_own(self):
        found = stops(billing([entry("Q1", state="failed", session="s1")], rows=[row()]))
        assert found == {"Q1": ("failed", "failed"), "session:s1": ("running", "opened by hand")}

    def test_a_session_with_no_window_that_asks_nothing_is_no_stop(self):
        assert stops(billing(rows=[row("s7", alive=False)])) == {}

    def test_the_next_task_is_held_up_and_no_other(self):
        found = stops(STATES["held"][0])
        assert found["Q2"] == ("ready", "ready to depart")

    @pytest.mark.parametrize("more, says", [
        ({"paused": {"reason": "x"}}, "next to depart, once you resume"),
        ({"idle": idle(limit="hours")}, "next to depart, in its service hours"),
        ({"idle": idle(limit="daily_cap")}, "next to depart, tomorrow"),
        ({"idle": idle(limit="machine_cap")}, "next to depart, once a task elsewhere ends"),
        ({"idle": idle(limit="unallowed")}, "next to depart, your call"),
        ({"idle": idle(failed=2)}, "next to depart, your call"),
        ({"idle": idle(due_epoch=NOW + 60)}, "next to depart, it starts soon"),
        ({"usage": {"hold": "over"}}, "next to depart, once the week’s budget has room"),
        ({"usage": {"hold": "unknown"}}, "next to depart, your call"),
        ({"hold": {"entry": "Q9", "entries": ["Q8", "Q9"]}}, "next to depart, behind tasks that wait in a circle"),
    ])
    def test_what_keeps_a_ready_one(self, more, says):
        assert stops(billing([entry("Q1")], **more))["Q1"] == ("ready", says)


class TestTheLinesSentence:
    @pytest.mark.parametrize("machine, says, tone", [
        (STATES["running"][0], "Under way", "plain"),
        (STATES["running, its window opens"][0], "Opening a conversation", "plain"),
        (STATES["running, and still"][0], "Its conversation has been still for 5 hours", "plain"),
        (STATES["running, by hand"][0], "Under way, in a conversation opened by hand", "plain"),
        (STATES["asks"][0], "Your call: it needs your answer", "warn"),
        (STATES["asks, by its report"][0], "Your call", "warn"),
        (STATES["reopening"][0], "Its conversation closed, reopening by itself", "plain"),
        (STATES["stuck"][0], "Its conversation closed, your call", "bad"),
        (STATES["stuck, paused"][0], "Paused", "plain"),
        (STATES["held"][0], "Held by 2 open conversations", "bad"),
        (STATES["never"][0], "Nothing under way, 1 task cut off", "bad"),
        (STATES["never, a loop"][0], "Nothing under way, 2 tasks cut off", "bad"),
        (STATES["quiet"][0], "Nothing under way, a conversation is open", "plain"),
        (STATES["ready"][0], "Nothing under way", "plain"),
        (STATES["finished"][0], "Nothing to do", "plain"),
        (billing(), "Nothing to do", "plain"),
        (billing([entry("Q2")], idle=idle("Q2", due_epoch=NOW)), "Starting soon", "plain"),
        (billing([entry("Q2")], idle=idle("Q2", limit="hours")), "Waiting for its service hours", "plain"),
        (billing([entry("Q2")], idle=idle("Q2", limit="daily_cap")), "Done starting for today",
         "plain"),
        (billing([entry("Q2")], idle=idle("Q2", limit="machine_cap")),
         "Waiting for a task elsewhere to end", "plain"),
        (billing([entry("Q2")], idle=idle("Q2", limit="unallowed")),
         "Your call: a setting on this Mac was loosened", "warn"),
        (billing([entry("Q2")], idle=idle("Q2", failed=2)), "Nothing under way, your call", "warn"),
        (billing([entry("Q2")], paused={"reason": "x"}), "Paused", "plain"),
        (billing([entry("Q2")], usage={"hold": "over"}), "Waiting for the week’s budget",
         "plain"),
        (billing([entry("Q2")], usage={"hold": "unknown"}),
         "Your call: the week’s budget cannot be read", "warn"),
        (billing([entry("Q2")], hold={"entry": "Q9", "entries": ["Q8", "Q9"]}), "Held by tasks that wait in a circle",
         "bad"),
        (billing([*RUNS, entry("Q2")], [start()], [row()], paused={"reason": "x"}),
         "Under way, then paused", "plain"),
        (billing([*RUNS, entry("Q5", state="failed"),
                  *(entry(f"Q{n}", unmet=[("Q5", "never")]) for n in range(6, 13))],
                 [start()], [row()]), "Under way, 7 tasks cut off", "plain"),
        (billing([entry("Q1")], rows=[window()], kept=1,
                 idle=idle(window={"name": "x", "session": None})), "Held by an open conversation",
         "bad"),
        (billing([entry("Q1", mode="propose")], rows=[row(s, turn="idle", signals=[STALLED])
                                                      for s in ("s7", "s8")],
                 idle=idle(None, window={"name": "x", "session": "s7"})),
         "Nothing under way, 2 conversations are open", "plain"),
    ])
    def test_the_worst_of_its_stops(self, machine, says, tone):
        line = seen(machine)
        assert (line.says, line.tone) == (says, tone)

    def test_how_much_there_is_to_do(self):
        machine = billing([entry("Q1", state="done"), entry("Q2", state="failed"), *RUNS[:0],
                           entry("Q3", state="started", session="s1"), entry("Q4"),
                           entry("Q5", mode="propose")], [start("Q3")], [row()])
        assert seen(machine).totals == "2 to do, 1 finished, 1 suggestion"

    @pytest.mark.parametrize("entries, says, totals", [
        ([], "Nothing to do", ""),
        ([entry("Q1", state="done")], "Nothing to do", "1 finished"),
        ([entry("Q1", mode="propose"), entry("Q2", mode="propose")], "Nothing under way",
         "2 suggestions")])
    def test_what_there_is_none_of_is_not_counted(self, entries, says, totals):
        line = seen(billing(entries))
        assert (line.says, line.totals) == (says, totals)

    @pytest.mark.parametrize("name", STATES)
    def test_its_colour_is_that_of_the_stop_it_speaks_of(self, name):
        """One tone for one thing: a line is red only where its project stands still,
        and never plain over a red stop that holds it."""
        line = seen(STATES[name][0])
        red = {"stuck", "held", "never"} & {s.kind for s in (*line.now, *line.next)}
        assert (line.tone == "bad") == bool(red) or line.says == "Paused"

    @pytest.mark.parametrize("where, why", [
        ("queue", "Its line cannot be read on the Mac now."),
        ("ledger", "What is under way here cannot be read on the Mac now.")])
    def test_one_that_cannot_be_read_keeps_its_place_and_says_why(self, where, why):
        line = seen(billing(error="/torn", error_from=where))
        assert (line.says, line.tone, line.unread) == ("Cannot be read", "bad", why)
        assert (line.totals, line.rests, line.now) == ("", False, ())
        unread = Machine(state(), unread={BILLING: "older build"})
        assert seen(unread).unread == "It cannot be read on the Mac now."


class TestSeveralRunning:
    def machine(self, *rows, more=(), **given) -> Machine:
        entries = [entry(f"Q{n}", state="started", session=f"s{n}") for n in (1, 2, 3)]
        return billing([entry("Q9", state="done"), *entries, entry("Q4"), *more],
                       [start(f"Q{n}", f"s{n}") for n in (1, 2, 3)], rows, **given)

    def test_each_is_judged_on_its_own_and_they_stand_together(self):
        line = seen(self.machine(row("s1"), row("s2", signals=[FILED]), row("s3", alive=False)))
        assert [s.kind for s in line.now] == ["running", "asks", "reopening"]
        assert [s.kind for s in line.past] == ["finished"]
        assert [s.kind for s in line.next] == ["ready"]
        assert (line.says, line.tone) == ("2 tasks under way, your call on 1", "warn")

    @pytest.mark.parametrize("rows, gone, says, tone", [
        ("...", "", "3 tasks under way", "plain"),
        (".?.", "", "3 tasks under way, your call on 1", "warn"),
        ("??.", "", "3 tasks under way, your call on 2", "warn"),
        ("x..", "x", "2 tasks under way, your call on 1 other", "warn"),
        ("xx.", "xx", "1 task under way, your call on 2 others", "warn"),
        ("x?.", "x", "Your call on 2 of 3 tasks", "warn"),
        ("xx-", "xx", "Your call on 2 of 3 tasks", "bad"),
        ("xxx", "xxx", "Your call on 3 tasks", "bad"),
        ("..-", "", "2 tasks under way, 1 reopening", "plain"),
        (".--", "", "1 task under way, 2 reopening", "plain"),
        ("---", "", "3 conversations closed, reopening by themselves", "plain")])
    def test_they_are_counted(self, rows, gone, says, tone):
        """``.`` works, ``?`` asks, ``-`` has lost its window and is reopened, ``x``
        has lost it for good."""
        machine = self.machine(*(
            row(f"s{n}", alive=mark in ".?", signals=[FILED] if mark == "?" else [])
            for n, mark in enumerate(rows, 1)))
        for n in range(len(gone)):
            machine.chains["projects"][BILLING]["current"][n]["lost"] = lost()
        assert (seen(machine).says, seen(machine).tone) == (says, tone)
        assert len(says) <= 47                          # one row of a phone, or a little more

    def test_with_tasks_cut_off_beside_them_it_is_still_short(self):
        machine = self.machine(row("s1"), row("s2", signals=[FILED]), row("s3"), more=[
            entry("Q5", state="failed"),
            *(entry(f"Q{n}", unmet=[("Q5", "never")]) for n in (6, 7))])
        assert seen(machine).says == "3 tasks under way, your call on 1, 2 cut off"

    def test_none_says_that_only_one_may_work_at_a_time(self):
        machine = self.machine(row("s1"), row("s2"), row("s3"))
        said = " ".join(sheet(machine, "Q1").means)
        assert "when it is done" not in said and "under way in its own conversation" in said


class TestTheOrderAndTheFolds:
    def test_finished_ones_stand_by_their_end_those_without_one_first(self):
        ends = {q: Ended(BILLING, q, q, "", "", None, NOW - days * DAY, "done")
                for q, days in (("Q1", 1), ("Q3", 5))}
        line = seen(billing([entry(q, state="done") for q in ("Q1", "Q2", "Q3", "Q4")], ends=ends))
        assert [s.key[-2:] for s in line.past] == ["Q2", "Q4", "Q3", "Q1"]

    def test_what_is_to_come_keeps_the_queues_order_then_the_backlogs(self):
        line = seen(billing([entry("Q3"), entry("Q2", unmet=[("Q3", "pending")]), entry("Q1")],
                            proposals=[{"source": "backlog", "entry": None, "ref": "IDEA_3",
                                        "title": None, "since": None}]))
        assert [s.key.partition("stop:")[2] for s in line.next] == ["Q3", "Q2", "Q1",
                                                                    "item:IDEA_3"]

    def trials(self, *after) -> Machine:
        return billing([entry("Q5", state="failed"),
                        *(entry(f"Q{n}", unmet=[("Q5", "never")]) for n in range(6, 13)), *after])

    def test_neighbours_with_one_cause_are_one_stop(self):
        (stop,) = seen(self.trials()).next
        assert (stop.key, stop.kind, stop.count, stop.title, stop.says) == (
            f"{BILLING}|stop:behind:Q5", "never", 7, "7 tasks", "cut off")

    def test_another_between_them_keeps_the_rest_apart_under_another_key(self):
        line = seen(self.trials(entry("Q20"), entry("Q21", unmet=[("Q5", "never")]),
                                entry("Q22", unmet=[("Q5", "never")])))
        assert [(s.key.partition("stop:")[2], s.count) for s in line.next] == [
            ("behind:Q5", 7), ("Q20", 1), ("behind:Q5:Q21", 2)]

    def test_another_cause_is_another_stop(self):
        line = seen(self.trials(entry("Q21", unmet=[("IDEA_2", "never")])))
        assert [s.count for s in line.next] == [7, 1]

    def test_those_that_wait_for_the_same_fold_and_ready_ones_do_not(self):
        line = seen(billing([entry("Q1"), entry("Q2"),
                             *(entry(f"Q{n}", unmet=[("Q1", "pending")]) for n in (3, 4))]))
        assert [(s.kind, s.count, s.says) for s in line.next] == [
            ("ready", 1, "next to depart"), ("ready", 1, "ready to depart"),
            ("waits", 2, "after “Import the invoices”")]

    def many(self) -> Machine:
        return billing([*(entry(f"Q{n}", state="done") for n in range(1, 91)),
                        *(entry(f"Q{n}") for n in range(91, 219))])

    def test_eight_each_way_are_drawn_and_the_rest_is_counted(self):
        reads = self.many().read()
        line = lines.line(reads, reads.projects[0])
        assert (len(line.past), len(line.next)) == (8, 8)
        assert (line.earlier.count, line.earlier.says) == (82, "82 earlier")
        assert (line.later.count, line.later.says) == (120, "120 more")
        assert line.earlier.at == line.past[0].key and line.later.at == line.next[-1].key

    def test_folding_comes_before_counting_out(self):
        machine = self.trials(*(entry(f"Q{n}") for n in range(20, 29)))
        reads = machine.read()
        line = lines.line(reads, reads.projects[0])
        assert line.next[0].count == 7 and line.later.count == 2
        assert line.earlier is None

    def test_more_of_a_side_from_the_last_that_was_drawn(self):
        reads = self.many().read()
        project = reads.projects[0]
        line = lines.line(reads, project)
        past = lines.more(reads, project, "past", line.earlier.at)
        check(to_json(past), schema_of(Stops))
        assert [s.key.rpartition("Q")[2] for s in past.stops] == [str(n) for n in range(63, 83)]
        assert (past.end.count, past.end.at) == (62, past.stops[0].key)
        later = lines.more(reads, project, "next", line.later.at)
        assert [s.key.rpartition("Q")[2] for s in later.stops] == [str(n) for n in range(99, 119)]
        assert (later.end.says, later.end.at) == ("100 more", later.stops[-1].key)
        end = lines.more(reads, project, "next", f"{BILLING}|stop:Q218")
        assert end == Stops((), None)

    def test_more_from_a_stop_that_is_there_no_more(self):
        reads = self.many().read()
        assert lines.more(reads, reads.projects[0], "next", f"{BILLING}|stop:Q999") is None
        assert lines.more(reads, reads.projects[0], "next", f"{BILLING}|stop:Q3") is None


class TestAStopsKey:
    def test_it_stays_through_a_state_and_a_move(self):
        key = "Q2"
        for machine in (billing([entry("Q1"), entry("Q2")]), billing([entry("Q2"), entry("Q1")]),
                        billing([entry("Q2", state="done")]),
                        billing([entry("Q2", state="started", session="s1")], [start("Q2")],
                                [row()])):
            assert key in stops(machine) and sheet(machine, key).key.endswith("|stop:Q2")

    def test_a_task_in_a_fold_still_has_its_own_sheet(self):
        machine = TestTheOrderAndTheFolds().trials()
        assert (sheet(machine, "Q7").title, sheet(machine, "behind:Q5").title) == (
            "Import the invoices", "7 tasks")

    @pytest.mark.parametrize("key", [
        f"{BILLING}|stop:Q99", f"{BILLING}|stop:session:s9", f"{BILLING}|stop:item:IDEA_9",
        f"{BILLING}|stop:behind:Q99", "/elsewhere|stop:Q1", f"{BILLING}|s1", "", "Q1"])
    def test_one_nobody_has_any_more(self, key):
        assert stopsheet.sheet(billing([entry("Q1")]).read(), key, lambda subject: ()) is None


class TestTheSheet:
    def test_it_says_what_it_means_and_what_comes_if_nothing_is_done(self):
        machine = billing([*RUNS, entry("Q2")], [start()], [row()])
        assert sheet(machine, "Q1").means == (
            "It is under way in its own conversation on the Mac.",
            "The next task starts by itself when it is done.")
        assert sheet(STATES["running"][0], "Q1").means == (
            "It is under way in its own conversation on the Mac.",)
        paused = billing([*RUNS, entry("Q2")], [start()], [row()], paused={"reason": "x"})
        assert sheet(paused, "Q1").means[1] == "Nothing else starts here until you resume it."

    def test_a_never_starting_one_names_what_failed(self):
        assert sheet(STATES["never"][0], "Q6").means == (
            "It waits for “Import the invoices”, which failed.",
            "It waits for ever unless you decide.")
        fold = sheet(TestTheOrderAndTheFolds().trials(), "behind:Q5")
        assert fold.means == ("They wait for “Import the invoices”, which failed.",
                              "They wait for ever unless you decide.")
        assert (fold.stands, fold.count if hasattr(fold, "count") else 7) == (
            "Cut off.", 7)

    @pytest.mark.parametrize("unmet, says", [
        (("Q77", "never"), "It waits for a task that was taken off the line."),
        (("IDEA_2", "never"),
         "It waits for “Send the reminders”, which was given up."),
        (("IDEA_404", "never"), "It waits for work that was given up or is gone.")])
    def test_a_never_starting_one_whose_cause_is_gone(self, unmet, says):
        assert sheet(billing([entry("Q6", unmet=[unmet])]), "Q6").means[0] == says

    def test_a_lost_window_is_told_with_where_to_act(self):
        assert sheet(STATES["stuck"][0], "Q1").means == (
            "Its conversation closed, and three tries to reopen it did not hold.",
            "On the Mac, go on with the task in a new conversation.")
        assert sheet(STATES["stuck, nothing follows it"][0], "Q1").means == (
            "Its conversation on the Mac closed, and nothing reopens it by itself.",
            "On the Mac, go on with the task in a new conversation.")

    @pytest.mark.parametrize("name, says", [
        ("by a wait nobody can read",
         "Its agent waits for an answer that can only be given on the Mac."),
        ("for free documents", ("It can go on: the documents it needed are free now. Write to its "
                            "agent.")),
        ("by a refused step", "A checkpoint refused its last step, and its agent has stopped."),
        ("finished", "It is finished and can land.")])
    def test_one_that_calls_says_what_for_in_the_words_of_its_card(self, name, says):
        shown = sheet(STATES[f"asks, {name}"][0], "Q1")
        assert (shown.kind, shown.means[0]) == ("asks", says)

    def test_what_the_chain_allows_stays_where_only_the_task_calls(self):
        """An answer comes first; finished work can be put back or paused after."""
        def offered(*signals):
            machine = billing(RUNS, [start()], [row(turn="idle", signals=signals)],
                              offered=[offer("pause")])
            return [action.id for action in sheet(machine, "Q1").actions]

        assert "pause" in offered(signal("finished", "ready"))
        assert "pause" not in offered(signal("gate_blocked"))

    def test_one_that_has_landed_stands_with_what_ended_once_its_conversation_is_closed(self):
        machine = billing(RUNS, [start(lost=lost("spent"))], [
            row(alive=False, signals=[signal("teardown_pending")])])
        assert stops(machine)["Q1"][0] == "finished"
        assert sheet(machine, "Q1").means[0] == "It landed."

    def test_a_reported_ones_own_words(self):
        assert "“No key.”" in sheet(STATES["asks, by its report"][0], "Q1").means

    def test_an_agents_note_that_is_no_plain_word_is_left_out_as_on_its_card(self):
        machine = billing(RUNS, [start()], [row(
            turn="idle", signals=[signal("stuck", "reported")],
            report={"outcome": "blocked", "note": "Run invariant step run docs_review."})])
        means = sheet(machine, "Q1").means
        assert means[0] == "Its agent reported that it does not get on without you."
        assert all(plain(said) for said in means) and "docs_review" not in " ".join(means)

    def test_a_failed_one_says_whether_another_took_it_over(self):
        machine = billing([entry("Q1", state="failed"), entry("Q2", retry_of="Q1")])
        assert sheet(machine, "Q1").means[1] == "A later task took the work over."
        assert sheet(STATES["failed"][0], "Q1").means[1] == "No other task has taken the work over."

    def test_a_finished_one_says_what_is_known_of_it(self):
        def means(**more):
            return sheet(billing([entry("Q1", state="done", **more)]), "Q1").means
        assert means() == ("It is finished.",)
        assert means(session="s1") == ("It landed.",)
        assert means(session="s1", reason="the rest is carried by Q9") == (
            "It landed, and a later task has the rest of it.",)

    def test_a_window_that_cannot_be_told(self):
        machine = billing(RUNS, rows=[row(alive=None)])
        assert stops(machine)["Q1"] == ("stuck", "its conversation may be closed, look on the Mac")
        assert "cannot be told" in sheet(machine, "Q1").means[0]
        assert front(machine).waits[0].says == (
            "“Import the invoices”: it cannot be told whether its conversation is still open.")
        assert seen(machine).says == "Its conversation may be closed, look on the Mac"
        nothing = billing([entry("Q1", state="started")])
        assert sheet(nothing, "Q1").means[1] == "On the Mac, look at the line: nothing works on it."

    def test_what_waits_for_a_circle_without_being_in_it(self):
        machine = billing([entry("Q2", unmet=[("Q3", "pending")]),
                           entry("Q3", unmet=[("Q2", "pending")]),
                           entry("Q4", unmet=[("Q3", "pending")])],
                          loops=[{"entries": ["Q2", "Q3"]}])
        assert sheet(machine, "Q4").means[0] == "It waits for tasks that wait in a circle."
        assert sheet(machine, "Q2").means[0] == "It and 1 other wait for each other in a circle."
        assert sheet(machine, "behind:Q2").means[0] == (
            "They wait for each other in a circle, or for one that does.")

    def test_a_circle_names_the_one_that_ends_it(self):
        """With its button before the one that takes them off (DEC_ADR_045_I27B)."""
        machine = billing([entry("Q2", unmet=[("Q3", "pending")]), entry("Q3", ref="IDEA_2", unmet=[("Q2", "pending")])],
                          loops=[{"entries": ["Q2", "Q3"]}],
                          offered=[offer("unwait", "Q2"), offer("unwait", "Q3"), offer("remove_behind", "Q2")])
        shown = sheet(machine, "behind:Q2")
        assert [(a.id, a.words, a.confirm) for a in shown.actions] == [
            ("unwait", "Start without it", f"{BILLING}|chain:unwait:Q2"),
            ("remove_behind", "Take these off", f"{BILLING}|chain:remove_behind:Q2")]
        assert shown.means == (
            "They wait for each other in a circle.", "They wait for ever unless you decide.",
            "The circle is gone once “Import the invoices” no longer waits.")
        # The first that can let go, and nothing is said where none can.
        for left, named in ((["Q3"], "“Send the reminders”"), ([], None)):
            state = machine.chains["projects"][BILLING]
            state["offered"] = [offer("unwait", one) for one in left]
            shown = sheet(machine, "behind:Q2")
            assert [a.id for a in shown.actions] == ["unwait"] * len(left)
            assert (named in shown.means[-1]) if named else len(shown.means) == 2

    def test_held_up_says_how_many_and_what_ends_it(self):
        assert sheet(STATES["held"][0], "Q1").means == (
            "2 conversations are open in Billing, and only one task may be under way at a time.",
            "Once they are closed, this task starts by itself after ten minutes.")

    def test_what_is_offered_is_drawn_in_the_kinds_order(self):
        machine = billing([entry("Q1"), entry("Q2"), entry("Q3")], offered=[
            offer("remove", "Q2"), offer("move_down", "Q2"), offer("move_up", "Q2"),
            offer("move_up", "Q3"), offer("pause"), offer("first", "Q2")])
        shown = sheet(machine, "Q2", Action("design", "Read its design", None,
                                            Opens("screen", "documents", {}), None))
        assert ids(shown.actions) == ["first", "design", "move_up", "move_down", "remove"]
        assert shown.actions[0].words == "Make it next"
        assert shown.actions[0].confirm == f"{BILLING}|chain:first:Q2"

    def test_what_a_feature_adds_that_no_kind_names_comes_last(self):
        machine = billing([entry("Q1")], offered=[offer("remove", "Q1")])
        more = Action("map", "Show it on a map", None, Opens("screen", "map", {}), None)
        assert ids(sheet(machine, "Q1", more).actions) == ["remove", "map"]

    @pytest.mark.parametrize("kind", ["ready", "waits", "held"])
    def test_the_change_of_what_it_runs_on_has_its_place(self, kind):
        """The settings' feature adds it; without it nothing is drawn."""
        change = Action("model", "Change model or effort", None,
                        Opens("screen", "model", {}), None)
        where = {
            "ready": ([entry("Q1"), entry("Q2"), entry("Q3")], {},
                      ["first", "model", "move_up", "move_down", "remove"]),
            "waits": ([entry("Q1"), entry("Q2", unmet=[("Q1", "pending")]), entry("Q3")], {},
                      ["model", "move_up", "move_down", "remove"]),
            "held": ([entry("Q2")], {"idle": idle("Q2", window={"name": "x", "session": None}),
                                     "windows": 1}, ["windows", "model"])}
        entries, more, order = where[kind]
        machine = billing(entries, **more, offered=[] if kind == "held" else [
            *(offer(action, "Q2") for action in ("remove", "move_down", "move_up")),
            *([offer("first", "Q2")] if kind == "ready" else [])])
        shown = sheet(machine, "Q2", change)
        assert (shown.kind, ids(shown.actions)) == (kind, order)
        assert "model" not in ids(sheet(machine, "Q2").actions)

    def test_nothing_offered_is_nothing_drawn(self):
        assert sheet(billing([entry("Q1")]), "Q1").actions == ()

    def test_a_running_one(self):
        machine = billing(RUNS, [start()], [row()], offered=[
            offer("pause"), offer("yield", "Q1"), offer("done", "Q1")])
        shown = sheet(machine, "Q1")
        assert ids(shown.actions) == ["conversation", "pause", "yield", "done"]
        assert shown.actions[0].opens == Opens("screen", "conversation", {"of": f"{BILLING}|s1"})
        assert shown.actions[-1].note == "reason" and shown.actions[1].note is None

    def test_the_tries_that_are_spent(self):
        machine = billing(RUNS, [start(lost=lost("spent"))], [row(alive=False)],
                          offered=[offer("renew")])
        (renew,) = sheet(machine, "Q1").actions
        assert (renew.id, renew.words) == ("renew", "Try to reopen it")
        assert sheet(machine, "Q1").means == (
            "Its conversation closed, and three tries to reopen it did not hold.",
            "“Try to reopen it” tries three times more.")

    def test_spent_tries_under_a_pause_begin_again_with_resume(self):
        machine = billing(RUNS, [start(lost=lost("spent"))], [row(alive=False)],
                          offered=[offer("resume")], paused={"reason": "x"})
        assert sheet(machine, "Q1").means[1] == "“Resume” tries three times more."
        assert front(machine).waits[0].action.id == "resume"

    @pytest.mark.parametrize("why, alive, says", [
        ("no_conversation", False, "its conversation closed, your call"),
        ("beside", False, "it has no conversation of its own, your call"),
        ("unknown", None, "its conversation may be closed, look on the Mac"),
        ("unstarted", None, "its conversation may be closed, look on the Mac")])
    def test_only_a_window_known_to_be_gone_is_said_to_be(self, why, alive, says):
        machine = billing(RUNS, [start(lost=lost(why))], [row(alive=alive)],
                          offered=[offer("renew")])
        assert stops(machine)["Q1"] == ("stuck", says)
        # Only spent tries are tried again, whatever else is offered.
        assert front(machine).waits[0].action is None
        assert front(machine).waits[0].where == sheet(machine, "Q1").means[1]
        assert ids(sheet(machine, "Q1").actions) == []

    @pytest.mark.parametrize("why", ["again", "spent", "no_conversation", "paused"])
    def test_what_the_chain_knew_before_nobody_could_tell_is_not_said(self, why):
        """It keeps that for some minutes. That the conversation closed is not known then."""
        machine = billing(RUNS, [start(lost=lost(why))], [row(alive=None)])
        assert stops(machine)["Q1"] == (
            "reopening", "looking whether its conversation is still open")
        machine.chains["projects"][BILLING].update(
            paused={"reason": "x"}, offered=[offer("resume")])
        assert stops(machine)["Q1"] == (
            "stuck", "it cannot be told whether its conversation is still open")
        assert sheet(machine, "Q1").means == (
            "It cannot be told whether its conversation is still open.",
            "If it is closed, it reopens once you resume the project.")
        assert front(machine).waits == ()

    def test_a_folds_actions_are_on_what_it_waits_for(self):
        trials = TestTheOrderAndTheFolds().trials()
        trials.chains["projects"][BILLING]["offered"] = [
            offer("remove_behind", "Q5"), offer("unwait_behind", "Q5"), offer("retry", "Q5"),
            offer("remove", "Q6"), offer("unwait", "Q6")]
        assert [(a.id, a.words) for a in sheet(trials, "behind:Q5").actions] == [
            ("retry", "Try the failed task again"), ("unwait_behind", "Start them without it"),
            ("remove_behind", "Take these off")]
        assert [(a.id, a.words) for a in sheet(trials, "Q6").actions] == [
            ("retry", "Try the failed task again"), ("unwait", "Start without it"),
            ("remove", "Take it off")]

    def test_windows_are_shown_and_closed(self):
        machine = billing([entry("Q1")], rows=[row("s9", turn="idle")],
                          idle=idle(window={"name": "x", "session": "s9"}),
                          offered=[offer("close", "s9")])
        shown = sheet(machine, "Q1")
        assert [(a.id, a.words) for a in shown.actions] == [
            ("windows", "Show the conversation"), ("close", "Close the conversation")]
        assert shown.actions[0].opens == Opens("screen", "task", {
            "key": f"{BILLING}|stop:session:s9"})
        nobodys = sheet(STATES["held"][0], "Q1").actions[0]
        assert (nobodys.words, nobodys.opens) == (
            "Show the conversations", Opens("screen", "leftovers", {}))

    def test_a_landing_that_is_still_shown(self):
        machine = billing([entry("Q1", state="done", session="s1"),
                           entry("Q2", state="failed", session="s2")],
                          landings=[f"{BILLING}|s1", f"{BILLING}|s2"],
                          offered=[offer("retry", "Q2")])
        (changed,) = sheet(machine, "Q1").actions
        assert (changed.words, changed.opens) == (
            "See what changed", Opens("screen", "landing", {"id": f"{BILLING}|s1"}))
        assert [a.words for a in sheet(machine, "Q2").actions] == ["See why it failed",
                                                                  "Try it again"]

    @pytest.mark.parametrize("given, said", [
        ({}, {"Put on the line by": "you"}),
        ({"brief": "Import the invoices."}, {"Put on the line by": "you"}),
        ({"brief": "Import the invoices, by day.\nThen stop.", "added_by": "oracle"},
         {"What it is to do": "Import the invoices, by day.\nThen stop.",
          "Put on the line by": "Oracle"}),
        ({"added_by": "backlog", "serves": "IDEA_2"},
         {"Put on the line by": "the backlog", "Serves": "IDEA_2"}),
        ({"added_by": "s7", "blind": 1},
         {"Put on the line by": "another task", "Reproduction": "it saw nothing 1 of 2 times"}),
        ({"added_by": None}, {})])
    def test_what_a_waiting_task_was_put_on_the_line_with(self, given, said):
        """Each only where it is known, and its words only where they are more than its title."""
        for machine in (billing([entry("Q1", **given)]),
                        billing([entry("Q5", state="failed"),
                                 entry("Q1", unmet=[("Q5", "never")], **given)])):
            shown = {d.name: d.value for d in sheet(machine, "Q1").technical}
            assert {name: shown[name] for name in shown if name in _WAITING} == said
        started = billing([entry("Q1", state="done", **given)])
        assert not {d.name for d in sheet(started, "Q1").technical} & _WAITING

    def test_what_a_waiting_task_tries_again_or_looks_into(self):
        failed = entry("Q5", state="failed")
        for given, name in (({"retry_of": "Q5"}, "Tried again after"), ({"triage_of": "Q5"}, "Looks into")):
            shown = {d.name: d.value for d in sheet(billing([failed, entry("Q1", **given)]), "Q1").technical}
            assert shown[name] == "“Import the invoices”, Q5"
            # What it names may be off the line by now.
            gone = {d.name: d.value for d in sheet(billing([entry("Q1", **given)]), "Q1").technical}
            assert gone[name] == "Q5"
        plain_one = {d.name for d in sheet(billing([failed, entry("Q1")]), "Q1").technical}
        assert not plain_one & {"Tried again after", "Looks into"}

    def test_who_suggested_one(self):
        """It is on no line, so nobody put it there."""
        backlog = billing(proposals=[{"source": "backlog", "entry": None, "ref": "IDEA_3",
                                      "title": None, "since": None}])
        for machine, of, by in ((backlog, "item:IDEA_3", "the backlog"),
                                (billing([entry("Q1", mode="propose", added_by="s7")]), "Q1",
                                 "another task")):
            shown = {d.name: d.value for d in sheet(machine, of).technical}
            assert shown["Suggested by"] == by and "Put on the line by" not in shown

    def test_the_facts_and_what_is_technical(self):
        machine = billing([entry("Q2", effort="Highest"),
                           entry("Q1", ref="BUG_1", state="failed", model="large", session="s1",
                                 signed={"by": "Ada"}, reason="exit 3")])
        shown = sheet(machine, "Q1")
        assert [(d.name, d.value) for d in shown.facts] == [("Runs on", "large"),
                                                            ("Signed by", "Ada")]
        assert {("Queue entry", "Q1"), ("Work", "BUG_1")} <= {(d.name, d.value) for d in shown.technical}
        assert ("Reason", "exit 3") in [(d.name, d.value) for d in shown.technical]
        assert [(d.name, d.value) for d in sheet(machine, "Q2").facts] == [("Effort", "Highest")]
        assert sheet(STATES["ready"][0], "Q1").facts == ()

    def test_a_route_of_its_own_stands_before_what_it_runs_on(self):
        machine = billing([entry("Q1", methodology="A new feature", model="large", effort="High"),
                           entry("Q2", methodology="A small chore"), entry("Q3")])
        assert [(d.name, d.value) for d in sheet(machine, "Q1").facts] == [
            ("Route", "A new feature"), ("Runs on", "large"), ("Effort", "High")]
        assert [(d.name, d.value) for d in sheet(machine, "Q2").facts] == [
            ("Route", "A small chore")]
        assert sheet(machine, "Q3").facts == ()


#: The feature a loosened setting is opened with; its screen is all the lines ask of it.
SETTINGS = slots.Contribution("oracle-settings", screens=("settings",))


def front(machine: Machine, *features) -> Lines:
    found = linescreens.front(machine.read(), (linescreens.contribution(), SETTINGS, *features))
    check(to_json(found), schema_of(Lines))
    return found


class TestWhatWaits:
    def cards(self, machine):
        return [(c.kind, c.says, c.still) for c in front(machine).waits]

    def test_nothing(self):
        found = front(STATES["running"][0])
        assert (found.nothing, found.waits) == ("No calls for you.", ())

    def test_what_cannot_be_read_is_not_said_to_be_nothing(self):
        found = front(billing(error="torn", error_from="queue"))
        assert found.nothing == "No calls for you in what can be read."

    def test_a_lost_window(self):
        machine = billing(RUNS, [start(lost=lost("spent"))], [row(alive=False)],
                          offered=[offer("renew")])
        (card,) = front(machine).waits
        assert (card.kind, card.session, card.since) == ("lost", "s1", NOW - HOUR)
        assert card.says == ("“Import the invoices”: its conversation closed, and three tries to reopen "
                             "it did not hold. “Try to reopen it” tries three times more.")
        assert card.still == "Nothing else starts in Billing until it is back."
        assert (card.action.id, card.where) == ("renew", None)

    def test_a_lost_window_nothing_here_can_bring_back(self):
        (card,) = front(STATES["stuck"][0]).waits
        assert card.action is None and card.where == "On the Mac, go on with the task in a new conversation."
        assert card.says == ("“Import the invoices”: its conversation closed, and three tries to reopen "
                             "it did not hold.")
        (card,) = front(STATES["stuck, nothing follows it"][0]).waits
        assert card.where == "On the Mac, go on with the task in a new conversation."

    @pytest.mark.parametrize("name", ["reopening", "stuck, paused", "held", "asks", "quiet"])
    def test_no_card_of_the_lines_for(self, name):
        """A window that comes back by itself, the user's own pause, open windows;
        and what asks, which has its card from the feature that can answer it."""
        assert front(STATES[name][0]).waits == ()

    def test_a_question_nobody_has_a_card_for_is_not_said_to_be_nothing(self):
        assert front(STATES["asks"][0]).nothing == "Your calls are on their projects’ lines."

    def test_tasks_behind_one_that_failed_are_one_card(self):
        machine = TestTheOrderAndTheFolds().trials(
            entry("Q20"), entry("Q21", unmet=[("Q5", "never")]))
        (card,) = front(machine).waits
        assert card.says == ("8 tasks are cut off, because “Import the invoices” before them "
                             "failed.")
        assert card.still == "They wait until you decide; the rest goes on."
        assert (card.action.words, card.action.opens) == (
            "Choose what to do", Opens("stop", f"{BILLING}|stop:behind:Q5", {}))
        assert sheet(machine, "behind:Q5").title == "8 tasks"

    def test_one_alone_opens_its_own_sheet(self):
        (card,) = front(STATES["never"][0]).waits
        assert card.action.opens.to == f"{BILLING}|stop:Q6"
        assert card.says == ("“Import the invoices” is cut off, because “Import the "
                             "invoices” before it failed.")
        assert card.still == "It waits until you decide; the rest goes on."

    def test_a_loop(self):
        assert self.cards(STATES["never, a loop"][0]) == [
            ("loop", "2 tasks wait for each other in a circle, so they are cut off.",
             "They wait until you decide; the rest goes on.")]

    def circles(self, holding=None, running=()) -> Machine:
        pairs = [(f"Q{n}", f"Q{n + 1}") for n in range(1, 11, 2)]
        entries = [entry(one, unmet=[(other, "pending")]) for pair in pairs
                   for one, other in (pair, pair[::-1])]
        hold = {"entry": "Q90", "entries": list(pairs[holding])} if holding is not None else None
        return billing([*running, *entries], loops=[{"entries": list(p)} for p in pairs],
                       hold=hold)

    def test_circles_beside_which_the_project_goes_on_fold(self):
        found = front(self.circles()).waits
        assert [(c.kind, len(c.holds)) for c in found] == [("loop", 0)] * 3 + [("loop", 2)]

    def test_the_one_that_holds_the_project_stands_by_itself(self):
        found = front(self.circles(holding=4)).waits
        assert [(c.kind, len(c.holds)) for c in found] == [("circle", 0)] + [("loop", 0)] * 3 + [
            ("loop", 1)]
        assert found[0].still == "Nothing else starts in Billing until one stops waiting."
        assert found[0].says == ("2 tasks wait for each other in a circle, so they are cut off.")
        assert found[0].action.opens.to == f"{BILLING}|stop:behind:Q9"

    def test_the_weeks_allowance(self):
        machine = billing([entry("Q1")], usage={"hold": "unknown"},
                          offered_machine=[offer("greenlight", project="oracle")])
        (card,) = front(machine).waits
        assert (card.kind, card.project, card.name, card.tint) == ("go_ahead", None, None, None)
        assert (card.says, card.still) == (
            ("This is your call. This week’s budget cannot be read, so nothing starts by itself "
             "until it can, or until you say go ahead."), None)
        assert (card.action.words, card.action.confirm) == ("Go ahead", "oracle|chain:greenlight")

    def test_an_offer(self):
        proposals = [{"source": "backlog", "entry": None, "ref": "IDEA_3", "title": None,
                      "since": iso(NOW - DAY)}]
        machine = billing([entry("Q1", mode="propose")], proposals=proposals, offered=[
            offer("accept", "Q1"), offer("add_item", "IDEA_3")])
        cards = front(machine).waits
        assert [(c.says, c.action.words, c.since) for c in cards] == [
            ("“Print the letters” was suggested. It never starts unless you take it.",
             "Put it on the line", NOW - DAY),
            ("“Import the invoices” was suggested. It never starts unless you take it.",
             "Put it on the line", None)]

    def test_one_without_a_title_is_no_quotation(self):
        found = front(billing([entry("Q5", ref="BUG_404", state="failed"),
                               entry("Q6", ref="BUG_404", unmet=[("Q5", "never")]),
                               entry("Q7", ref="BUG_404", mode="propose")])).waits
        assert [c.says for c in found] == [
            "A task with no title is cut off, because a task with no title before it failed.",
            "A task with no title was suggested. It never starts unless you take it."]

    def test_an_offer_only_the_sheet_can_take(self):
        (card,) = front(billing([entry("Q1", mode="propose")])).waits
        assert (card.action.id, card.action.opens.kind) == ("choose", "stop")

    def test_the_weeks_figure(self):
        assert [(c.id, c.says, c.opens) for c in front(billing(usage={"weekly": 15.6})).counts
                ] == [("allowance", "15 % of this week’s budget used",
                       Opens("screen", "budget", {}))]
        assert front(billing()).counts == ()

    def test_the_cards_of_others_stand_among_them(self):
        other = slots.Contribution("signs", screens=("signature",), cards=lambda reads: [
            Card("k", "signature", BILLING, "Billing", 0, "Sign it.", None, None,
                       Action("sign", "Sign", None, Opens("screen", "signature", {}), None),
                       None, None, ())])
        assert [c.kind for c in front(STATES["never"][0], other).waits] == ["signature", "never"]


LOOSER = ("Week’s budget went from 80 % to 95 %, and nobody confirmed it. "
          "Nothing starts by itself until you put it back, or sign it at the Mac.")

#: A machine for each thing only the user ends, by the kind of its card.
CALLS = {
    "go_ahead": lambda: billing([entry("Q1")], usage={"hold": "unknown"},
                                offered_machine=[offer("greenlight", project="oracle")]),
    "loosened": lambda: billing([entry("Q1")], idle=idle(limit="unallowed", withheld=LOOSER),
                                loosened=["chain.weekly_usage_max"]),
    "not_started": lambda: billing([entry("Q1")], idle=idle(failed=2),
                                   offered=[offer("start", "Q1")]),
}


#: More lines a hold can lie over than ``STATES`` has: a next task that is ready,
#: waits, is held by a window or by a limit, beside one that runs or with none.
HELD_LINES = {
    "one runs, one is ready": lambda: billing([*RUNS, entry("Q2")], [start()], [row()]),
    "one runs, one waits": lambda: billing(
        [*RUNS, entry("Q2", unmet=[("Q1", "pending")])], [start()], [row()]),
    "one runs, many wait": lambda: billing(
        [*RUNS, *(entry(f"Q{n}", unmet=[("Q1", "pending")]) for n in range(2, 12))],
        [start()], [row()]),
    "none runs, one is ready": lambda: billing([entry("Q1"), entry("Q2")], idle=idle(due_epoch=NOW)),
    "a window holds it": lambda: billing(
        [entry("Q1")], rows=[window()], idle=idle(window={"name": "x", "session": None})),
    **{f"a limit holds it: {limit}": lambda limit=limit: billing([entry("Q1")],
                                                                idle=idle(limit=limit))
       for limit in ("hours", "daily_cap", "machine_cap")},
    **{name: lambda state=state: copy.deepcopy(state[0]) for name, state in STATES.items()},
}


#: What keeps every task from starting by itself: a hold on every line, or on this one.
HOLDS = {
    "loosened": lambda machine, line: setattr(machine, "loosened", ["chain.weekly_usage_max"]),
    "unknown": lambda machine, line: machine.chains["usage"].update(hold="unknown"),
    "over": lambda machine, line: machine.chains["usage"].update(hold="over"),
    "unchecked": lambda machine, line: machine.chains["usage"].update(hold="unchecked", cap=None),
    "paused": lambda machine, line: line.update(paused={"reason": "x"}),
    "circle": lambda machine, line: line.update(hold={"entry": "Q9", "entries": ["Q8", "Q9"]}),
    # A failed start is an idle line's: with one under way there is none.
    "failed": lambda machine, line: line["current"] or line.update(idle=idle(failed=2)),
}


class TestWhatOnlyTheUserEnds:
    """A line that says "Your call" has its card, and nothing over the lines says
    that no call is there (guideline 6)."""

    def test_each_halt_that_calls_is_walked(self):
        assert set(CALLS) == {halt.calls for halt in linehalts.HALTS if halt.calls}
        for halt in linehalts.HALTS:
            says = halt.says(billing([entry("Q1")]).read().projects[0]).casefold()
            assert ("your call" in says) == (halt.calls is not None), says

    @pytest.mark.parametrize("kind", CALLS)
    def test_it_has_its_card(self, kind):
        found = front(CALLS[kind]())
        assert "your call" in found.lines[0].says.casefold()
        (card,) = found.waits
        assert (card.kind, found.nothing) == (kind, None)
        assert card.action is not None and plain(card.says)
        assert card.still is None or plain(card.still)

    @pytest.mark.parametrize("kind", CALLS)
    def test_without_its_card_it_is_still_no_quiet_day(self, kind):
        found = linescreens.front(CALLS[kind]().read(), ())
        assert (found.nothing, found.waits) == ("Your calls are on their projects’ lines.", ())

    def loose(self, *projects, loosened=("chain.weekly_usage_max",), **more):
        held = idle(limit="unallowed", withheld=LOOSER, **more)
        return Machine(*(state([entry("Q1")], idle=held, key=f"/{name}", name=name)
                         for name in projects), loosened=loosened)

    def test_a_loosened_setting_is_one_card_for_the_mac(self):
        (card,) = front(self.loose("A", "B")).waits
        assert (card.key, card.project, card.name) == ("oracle|card:loosened", None, None)
        assert (card.says, card.still) == (LOOSER, "The tasks on every line wait.")
        assert card.action == Action("settings", "Look at it", None, Opens(
            "screen", "settings", {"project": "/A", "key": "chain.weekly_usage_max"}), None)

    def test_without_the_settings_feature_the_card_stays_and_says_where(self):
        """The feature can be left out of the app, and the lines stand still all the same."""
        found = linescreens.front(self.loose("A").read(), (linescreens.contribution(),))
        (card,) = found.waits
        assert (card.kind, card.action, card.where) == ("loosened", None, "Look at it on the Mac.")
        assert found.nothing is None

    @pytest.mark.parametrize("loosened", [(), ("session.push",), ("no.such.setting",)])
    def test_only_a_setting_of_the_macs_own_is_opened_itself(self, loosened):
        """A default for every project would open as this one project's own."""
        (card,) = front(self.loose("A", loosened=loosened)).waits
        assert card.action.opens.query == {"project": "/A"}

    def test_what_the_chain_waited_for_before_is_not_its_cause(self):
        """The chain looks once a minute; until then it names an older limit."""
        machine = billing([entry("Q1")], idle=idle(limit="hours", withheld="Work starts at 8 o’clock."),
                          loosened=["chain.weekly_usage_max"])
        (card,) = front(machine).waits
        assert card.says.startswith("One of your settings on this Mac was loosened, and nobody")

    @pytest.mark.parametrize("withheld", [
        None, "Your own settings on this Mac cannot be checked: accepted.json is torn."])
    def test_what_is_no_plain_word_is_said_as_the_line_says_it(self, withheld):
        machine = billing([entry("Q1")], idle=idle(limit="unallowed", withheld=withheld))
        (card,) = front(machine).waits
        assert card.says.startswith("One of your settings on this Mac was loosened, and nobody")

    @pytest.mark.parametrize("withheld", [
        None, "Week’s budget went from 80 % to 95 %, and nobody confirmed it.", "Your own settings are torn at /a/b.yaml."])
    def test_settings_nobody_can_read_are_not_called_loosened(self, withheld):
        machine = billing([entry("Q1")], idle=idle(limit="unallowed", withheld=withheld),
                          usage={"hold": "unchecked", "cap": None})
        found = front(machine)
        (card,) = found.waits
        assert (card.kind, card.says) == ("loosened", (
            "Your own settings on this Mac cannot be checked, so nothing starts by itself. Look at "
            "it on the Mac."))
        assert found.lines[0].says == "Your call: your settings cannot be checked"
        shown = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
        assert "loosened" not in str(shown.asked) and "cannot be checked" in str(shown.asked)

    @pytest.mark.parametrize("tasks", [[*RUNS, entry("Q2")], RUNS])
    def test_a_loosened_setting_is_a_call_while_a_task_is_under_way(self, tasks):
        """It holds what comes next, and the user is told as soon as it does."""
        found = front(billing(tasks, [start()], [row()], loosened=["chain.weekly_usage_max"]))
        (card,) = found.waits
        assert (card.kind, found.nothing, found.lines[0].says) == ("loosened", None, "Under way")
        assert card.says.startswith("One of your settings on this Mac was loosened, and nobody")
        assert card.action.opens.query["key"] == "chain.weekly_usage_max"

    @pytest.mark.parametrize("more, asked, means", [
        ({"loosened": ["chain.weekly_usage_max"]},
         "Your call: one of your settings on this Mac was loosened, and nobody allowed it.",
         "One of your settings on this Mac was loosened, and nobody allowed it."),
        ({"usage": {"hold": "unknown"}}, "Your call: this week’s budget cannot be read.",
         "This week’s budget cannot be read, so nothing starts by itself until it can"),
        ({"usage": {"hold": "over"}},
         ("No calls for you. The budget you set for the week is used up, so nothing here starts by "
          "itself until less of it is used. Once it cannot be read any more, Oracle asks you."),
         ("The budget you set for the week is used up. Nothing starts by itself until less of it is "
          "used, and once it cannot be read any more, Oracle asks you.")),
        ({}, "No calls for you here. The next task starts by itself when this one is done.",
         "The next task starts by itself when it is done."),
    ])
    def test_no_next_task_is_promised_while_something_holds_every_line(self, more, asked, means):
        machine = billing([*RUNS, entry("Q2")], [start()], [row()], **more)
        assert linescreens.project(machine.read(), BILLING, ()).asked.startswith(asked)
        reads = machine.read()
        case = next(case for case, kind in stopkinds.judged_stops(reads.projects[0], reads.usage, reads.at)
                    if kind.id == "running")
        assert stopkinds.kind_named("running").means(case)[-1].startswith(means)

    def said(self, machine):
        """Every sentence of the first screen, of each project's, and of each stop's sheet."""
        reads = machine.read()
        first = front(machine)
        yield from (first.nothing or "", *(line.says for line in first.lines))
        yield from (text or "" for card in first.waits for text in (card.says, card.still))
        for project in reads.projects:
            yield linescreens.project(reads, project.key, ()).asked
            line = lines.line(reads, project, around=99)
            for stop in (*line.past, *line.now, *line.next):
                found = stopsheet.sheet(reads, stop.key, lambda subject: ())
                yield from (stop.says, *(found.means if found is not None else ()))

    def held(self, state, holds):
        machine = HELD_LINES[state]()
        for hold in holds:
            HOLDS[hold](machine, machine.chains["projects"][BILLING])
        if holds == ("failed",) and machine.chains["projects"][BILLING]["current"]:
            pytest.skip("a task is under way")
        return machine

    @pytest.mark.parametrize("holds", [
        *((hold,) for hold in HOLDS), *itertools.combinations(HOLDS, 2)], ids="+".join)
    @pytest.mark.parametrize("state", HELD_LINES)
    def test_no_sentence_promises_a_start_while_it_is_held(self, state, holds):
        """Walked, not listed: the next screen that promises one fails here."""
        machine = self.held(state, holds)
        for text in self.said(machine):
            for sentence in text.split(". "):
                promise = re.search(r"\bstarts? (by (itself|themselves)|when its turn)|Nothing holds it",
                                    sentence)
                held_back = re.match(r"(Until|No)", sentence) or re.search(
                    r"[Nn]othing (new |here |more )*starts|room", sentence)
                assert promise is None or held_back, (state, sentence)

    @pytest.mark.parametrize("name", ["asks", "asks for a permission", "asks, by its report",
                                      "stuck", "running", "reopening"])
    def test_a_ready_task_behind_another_is_not_said_to_be_held_by_nothing(self, name):
        """What is under way may ask, or be lost, and then nothing else starts."""
        machine = copy.deepcopy(STATES[name][0])
        line = machine.chains["projects"][BILLING]
        line["entries"] = [*line["entries"], entry("Q77")]
        assert stopsheet.sheet(machine.read(), f"{BILLING}|stop:Q77", lambda subject: ()).means == (
            "It waits for its turn.", "It starts when its turn comes.")

    @pytest.mark.parametrize("holds", itertools.combinations(HOLDS, 2), ids="+".join)
    @pytest.mark.parametrize("state", HELD_LINES)
    def test_each_card_speaks_of_its_own_cause(self, state, holds):
        machine = self.held(state, holds)
        own = {"go_ahead": "budget cannot be read", "loosened": (
            "settings on this Mac cannot be checked" if "unchecked" in holds
            else "nobody (allowed|confirmed) it"),
               "not_started": "did not start"}
        machine.chains["offered"] = [offer("greenlight", project="oracle")]
        cards = {card.kind: card.says for card in front(machine).waits if card.kind in own}
        for kind, says in cards.items():
            assert re.search(own[kind], says), (state, kind, says)
        assert ("loosened" in cards) == bool({"loosened", "unchecked"} & set(holds))

    def test_tasks_that_did_not_start(self):
        (card,) = front(CALLS["not_started"]()).waits
        assert (card.project, card.name) == (BILLING, "Billing")
        assert card.says == ("2 tasks did not start, so nothing more starts by itself until you "
                             "start one.")
        assert card.still == "The tasks on the line wait."
        assert (card.action.words, card.action.confirm) == (
            "Start the next task", offer("start", "Q1")["key"])

    @pytest.mark.parametrize("machine", [
        billing([entry("Q1")], idle=idle(failed=2, window={"name": None})),
        billing([entry("Q1", unmet=[("IDEA_3", "pending")])], idle=idle("Q9", failed=1))])
    def test_where_none_can_be_started_the_next_ones_sheet_says_what_holds_it(self, machine):
        (card,) = front(machine).waits
        assert (card.action.words, card.action.opens) == (
            "Choose what to do", Opens("stop", f"{BILLING}|stop:Q1", {}))

    def test_a_suggestion_is_not_what_is_started(self):
        machine = billing([entry("Q1", mode="propose"), entry("Q2")], idle=idle("Q2", failed=1),
                          offered=[offer("start", "Q1"), offer("start", "Q2")])
        card = next(c for c in front(machine).waits if c.kind == "not_started")
        assert card.action.confirm == offer("start", "Q2")["key"]


class TestTheFirstScreen:
    def test_projects_with_nothing_to_do_are_counted_past_three(self):
        def machine(n):
            return Machine(*(state(name=f"P{k}", key=f"/{k}") for k in range(n)),
                           state([entry("Q1")]))
        assert front(machine(3)).resting is None
        found = front(machine(4))
        assert found.resting == "4 projects have nothing to do"
        assert [line.rests for line in found.lines] == [True] * 4 + [False]
        assert [line.tint for line in found.lines] == [0, 1, 2, 3, 4]

    def test_a_past_alone_rests(self):
        assert seen(STATES["finished"][0]).rests is True
        assert seen(STATES["quiet"][0]).rests is False

    def test_none_is_registered(self):
        assert front(Machine()) == Lines("No calls for you.", (), (), None, ())


class TestAProjectsScreen:
    def project(self, machine, *features) -> Project:
        found = linescreens.project(machine.read(), BILLING, (linescreens.contribution(), *features))
        check(to_json(found), schema_of(Project))
        return found

    def test_one_nobody_has(self):
        assert linescreens.project(billing().read(), "/elsewhere", ()) is None

    def test_twenty_each_way(self):
        found = self.project(TestTheOrderAndTheFolds().many())
        assert (len(found.line.past), len(found.line.next)) == (20, 20)

    @pytest.mark.parametrize("machine, asked", [
        (billing([*RUNS, entry("Q2")], [start()], [row()]),
         "No calls for you here. The next task starts by itself when this one is done."),
        (STATES["running"][0], "No calls for you here."),
        (STATES["asks"][0], ("Billing asks you one thing. Nothing else starts here until you "
                             "answer.")),
        (STATES["stuck"][0], "One call for you here."),
        (STATES["reopening"][0],
         "No calls for you. The conversation reopens by itself."),
        (STATES["held"][0], ("No calls for you. While those conversations stay open, the tasks on "
                             "the line wait.")),
        (billing([entry("Q1")], idle=idle(due_epoch=NOW)),
         "No calls for you. The next task starts by itself after ten quiet minutes."),
        (billing([entry("Q1")], idle=idle(limit="hours")),
         ("No calls for you. The tasks on the line wait for the service hours, then start by "
          "themselves.")),
        (billing([entry("Q1")], idle=idle(limit="unallowed")),
         ("Your call: one of your settings on this Mac was loosened, and nobody allowed it. Put "
          "it back, or sign it at the Mac. Until you do, nothing here starts by itself.")),
        (billing([entry("Q1")], idle=idle(failed=3)), "One call for you here."),
        (billing([entry("Q1")], paused={"reason": "x"}),
         "No calls for you here. Nothing starts until you resume it."),
        (STATES["never"][0], "One call for you here."),
        (billing(), "No calls for you here."),
        (billing(error="torn", error_from="queue"),
         "Nothing can be done here until it can be read again."),
    ])
    def test_whether_anything_is_asked(self, machine, asked):
        assert self.project(machine).asked == asked

    def asking(self, reads):
        return [Card(f"{BILLING}|question:q1", "question", BILLING, "Billing", 0,
                     "Billing asks: which one?", "Nothing else starts in Billing until you answer.",
                     None, Action("question", "Answer", None, Opens("screen", "question", {}), None),
                     None, "s1", ())]

    def test_what_a_card_asks_is_not_said_over_it_too(self):
        other = slots.Contribution("oracle-questions", cards=self.asking)
        found = self.project(STATES["asks"][0], other)
        assert found.asked == "One call for you here."
        assert found.waits[0].still == "Nothing else starts in Billing until you answer."

    def test_a_fold_counts_what_it_holds(self):
        machine = billing([entry(f"Q{n}", mode="propose") for n in range(1, 6)])
        found = self.project(machine)
        assert (len(found.waits), found.asked) == (4, "5 calls for you here.")

    def test_a_call_no_card_has_is_said_whatever_else_waits(self):
        machine = billing([entry("Q1"), entry("Q6", unmet=[("IDEA_2", "never")])],
                          idle=idle(limit="unallowed"))
        assert self.project(machine).asked.startswith("Your call: one of your settings on this")

    def test_a_call_a_card_has_is_only_counted(self):
        machine = billing([entry("Q1"), entry("Q6", unmet=[("IDEA_2", "never")])],
                          idle=idle(failed=2))
        assert self.project(machine).asked == "2 calls for you here."

    def test_what_is_only_suggested_is_counted_where_nothing_is_to_start(self):
        machine = billing([entry("Q1", mode="propose")], usage={"hold": "unknown"})
        assert self.project(machine).asked == "One call for you here."

    def test_how_far_the_running_task_is(self):
        machine = billing(RUNS, [start()], [row(plan_done=5, plan_total=7)])
        assert self.project(machine).parts == "5 of 7 parts done"
        assert self.project(STATES["running"][0]).parts is None
        assert self.project(STATES["ready"][0]).parts is None

    def technical(self, machine):
        return [(d.name, d.value) for d in self.project(machine).technical]

    def test_what_is_technical_of_it(self):
        assert self.technical(billing()) == []
        assert self.technical(billing(paused={
            "by": "user", "since": "2026-12-16T10:00:00+00:00", "reason": "lunch"})) == [
                ("Paused by", "you"), ("Paused since", "2026-12-16T10:00:00+00:00"),
                ("Why it is paused", "lunch")]
        assert self.technical(billing(paused={"by": "report", "reason": None, "since": None})) == [
            ("Paused by", "report")]
        assert self.technical(billing([entry("Q1")], idle=idle(
            limit="hours", withheld="outside 8 to 18"))) == [("What holds it", "outside 8 to 18")]

    def test_what_cannot_be_read_of_it_and_of_its_tasks(self):
        assert self.technical(billing(error="line 3 is torn", error_from="queue")) == [
            ("Cannot be read", "line 3 is torn")]
        assert self.technical(billing(error="no such book", error_from="ledger")) == [
            ("Cannot be read", "no such book")]
        torn = {"kind": "error", "project": BILLING, "session_id": "s9", "hosts": [],
                "signals": [signal("error", "record")], "error": "its plan is torn"}
        assert self.technical(billing(rows=[torn])) == [("Cannot be read", "s9: its plan is torn")]
        whole = {**torn, "session_id": None, "error": "no such folder"}
        assert self.technical(billing(rows=[whole])) == [("Cannot be read", "no such folder")]

    def test_its_cards_and_its_pause(self):
        never = STATES["never"][0]
        both = Machine(never.chains["projects"][BILLING] | {"offered": [offer("pause")]},
                       state([entry("Q6", unmet=[("IDEA_2", "never")])], key="/b", name="B"))
        found = self.project(both)
        assert [c.project for c in found.waits] == [BILLING]
        assert [(a.id, a.words) for a in found.actions] == [("pause", "Pause")]
        paused = billing(paused={"reason": "x"}, offered=[offer("resume")])
        assert [a.words for a in self.project(paused).actions] == ["Resume"]


#: What stands under Technical details, where the engine's own names are looked for.
TECHNICAL = {"Queue entry", "Session"}


@pytest.mark.parametrize("module", [linecards, linehalts, lines, linescreens, linewords,
                                    lostwords, slots, stopkinds, stopsheet, waits],
                         ids=lambda module: module.__name__.rpartition(".")[2])
def test_no_old_word_in_what_is_said(module):
    """Ruling 37: the app's own words, in every sentence a line, a stop, a sheet and
    a card can say. A name under Technical details is the engine's."""
    assert set(old_words(in_the_source_of(module))) <= (
        TECHNICAL if module is stopsheet else set())


def test_the_day_a_time_is_said_by():
    noon = datetime.datetime(2026, 12, 16, 12, 0).astimezone().timestamp()
    said = {hours: linewords.since(noon - hours * HOUR, noon) for hours in (1, 24, 48)}
    assert said == {1: "since this morning", 24: "since yesterday", 48: "since 14 Dec"}
    evening = noon + 8 * HOUR
    assert linewords.since(noon + HOUR, evening) == "since this afternoon"
    assert linewords.since(evening - HOUR, evening) == "since this evening"


@pytest.mark.parametrize("seconds, said", [
    (5, "less than a minute"), (60, "1 minute"), (3000, "50 minutes"), (3600, "1 hour"),
    (47 * HOUR, "47 hours"), (48 * HOUR, "2 days")])
def test_how_long_something_took(seconds, said):
    assert linewords.span(seconds) == said
