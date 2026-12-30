"""What is done with an entry nobody decided yet, on a queue in memory (BUG_287,
DEC_ADR_045_B287): until when it is put off, who waits for it, and its dismissal."""

from __future__ import annotations

from datetime import date

import pytest

from invariant.core import suggestions
from invariant.core.errors import StateError
from invariant.core.queue import MET, NEVER, Entry, Queue, carried_reason, parse, waits
from invariant.core.suggestions import PutOff

TODAY = date(2026, 12, 31)


def _queue(*given: tuple) -> Queue:
    """Entries from ``Q1`` on, each ``(ref, what it waits on, a suggestion?)``."""
    queue = Queue()
    for ref, on, suggested in given:
        queue.add(ref, added_by="user", waits_on=list(on), mode="propose" if suggested else None)
    return queue


def _ids(entries) -> list[str]:
    return [e.id for e in entries]


class TestUntilWhen:
    @pytest.mark.parametrize("said, off", [
        (None, None), ("2027-01-01", PutOff("2027-01-01")), ("open", PutOff(None)),
        # On its day it is counted again.
        ("2026-12-31", None), ("2026-12-30", None)])
    def test_it_is_put_off_up_to_its_day(self, said, off):
        assert suggestions.standing(Entry("Q1", "a", put_off=said), TODAY) == off

    @pytest.mark.parametrize("today, days", [
        (TODAY, ("2027-01-01", "2027-01-07", "2027-01-31")),
        # A month without that day ends sooner.
        (date(2027, 1, 31), ("2027-02-01", "2027-02-07", "2027-02-28")),
        (date(2026, 11, 30), ("2026-12-01", "2026-12-07", "2026-12-30"))])
    def test_the_day_each_way_means(self, today, days):
        assert list(suggestions.times(today).items()) == [
            *zip(("tomorrow", "week", "month"), days, strict=True), ("open", None)]


class TestTheRecord:
    def test_it_is_kept_and_left_out_while_it_is_not_put_off(self):
        queue = _queue(("a", (), True))
        assert "put_off" not in queue.to_dict()["entries"][0]
        queue.find("Q1").put_off = "2027-01-07"
        assert parse(queue.to_dict()).find("Q1").put_off == "2027-01-07"

    @pytest.mark.parametrize("said", ["soon", "2027-13-01", "7 January", 7, "2027-1-7", "20270107"])
    def test_what_is_no_day_is_refused(self, said):
        with pytest.raises(StateError, match="put_off"):
            parse({"entries": [{"id": "Q1", "ref": "a", "put_off": said}]})

    def test_it_goes_once_the_entry_is_started(self):
        queue = _queue(("a", (), True))
        queue.find("Q1").put_off = "open"
        assert queue.mark("Q1", "queued").put_off == "open"
        assert queue.mark("Q1", "started").put_off is None


class TestWhatWasDismissed:
    def test_it_is_kept_and_left_out_while_there_is_none(self):
        assert "dismissed" not in Queue().to_dict()
        queue = Queue(dismissed=["IDEA_9", "BUG_10", "IDEA_9"])
        assert parse(queue.to_dict()).dismissed == ["BUG_10", "IDEA_9"]

    @pytest.mark.parametrize("said", ["IDEA_1", [3]])
    def test_what_is_no_list_of_items_is_refused(self, said):
        with pytest.raises(StateError, match="dismissed"):
            parse({"entries": [], "dismissed": said})

    def test_putting_it_on_the_queue_takes_the_no_back(self):
        queue = Queue(dismissed=["IDEA_1", "IDEA_2"])
        queue.add("IDEA_1", added_by="user")
        assert queue.dismissed == ["IDEA_2"]


class TestWhoWaitsForIt:
    def test_by_its_id_or_by_its_item(self):
        queue = _queue(("IDEA_1", (), True), ("b", ("Q1",), True), ("c", ("IDEA_1",), False),
                       ("d", ("IDEA_2",), True))
        assert _ids(suggestions.awaiting(queue, ["Q1"])) == ["Q2", "Q3"]

    def test_through_a_task_that_left_its_rest_to_it_or_that_it_tries_again(self):
        queue = _queue(("a", (), False), ("b", (), True), ("c", ("Q1",), True), ("d", (), False),
                       ("e", ("Q4",), False))
        queue.mark("Q1", "done", reason=carried_reason(["Q2"]))
        queue.mark("Q4", "failed", reason="x")
        queue.add("d", added_by="user", retry_of="Q4", mode="propose")
        assert _ids(suggestions.awaiting(queue, ["Q2"])) == ["Q3"]
        assert _ids(suggestions.awaiting(queue, ["Q6"])) == ["Q5"]

    def test_only_the_waits_that_are_asked_about_count(self):
        """One that is met already is no wait any more."""
        queue = _queue(("IDEA_1", (), True), ("b", ("IDEA_1",), True), ("c", ("Q1",), True))
        assert _ids(suggestions.awaiting(queue, ["Q1"], {"Q3": ["Q1"]})) == ["Q3"]

    def test_one_that_does_not_wait_for_its_turn_is_not_named(self):
        """It waits for nothing now; what becomes of its wait is the dismissal's."""
        queue = _queue(("a", (), True), ("b", ("Q1",), False))
        queue.mark("Q2", "started")
        assert suggestions.awaiting(queue, ["Q1"]) == []

    def test_those_behind_it_are_the_whole_chain_of_suggestions(self):
        queue = _queue(("a", (), True), ("b", ("Q1",), True), ("c", ("Q2",), True),
                       ("on the line", ("Q1",), False), ("e", ("Q4",), True), ("f", (), True))
        assert _ids(suggestions.behind(queue, "Q1")) == ["Q2", "Q3"]
        assert suggestions.behind(queue, "Q6") == []

    def test_a_circle_ends(self):
        queue = _queue(("a", ("Q2",), True), ("b", ("Q1",), True))
        assert _ids(suggestions.behind(queue, "Q1")) == ["Q2"]


class TestTheDismissal:
    def test_only_this_one_and_the_others_let_go_of_that_wait_alone(self):
        queue = _queue(("IDEA_1", (), True), ("b", ("Q1", "Q4"), True), ("c", ("IDEA_1",), False),
                       ("d", (), False))
        gone, freed = suggestions.dismiss(queue, ["Q1"])
        assert (_ids(gone), _ids(freed), _ids(queue.entries)) == (
            ["Q1"], ["Q2", "Q3"], ["Q2", "Q3", "Q4"])
        assert [e.waits_on for e in queue.entries] == [["Q4"], None, None]

    def test_with_those_behind_it_and_the_task_on_the_line_only_stops_waiting(self):
        queue = _queue(("a", (), True), ("b", ("Q1",), True), ("on the line", ("Q2",), False),
                       ("d", ("Q3",), True))
        gone, freed = suggestions.dismiss(queue, ["Q1", "Q2"])
        assert (_ids(gone), _ids(freed)) == (["Q1", "Q2"], ["Q3"])
        assert [(e.id, e.waits_on) for e in queue.entries] == [("Q3", None), ("Q4", ["Q3"])]

    def test_nothing_waits_for_ever_for_a_rest_that_went_to_it(self):
        """What waited for the finished task goes on waiting for the rest of its rest."""
        queue = _queue(("a", (), False), ("b", (), True), ("c", (), False), ("d", ("Q1", "Q3"), True),
                       ("e", ("Q1",), False))
        queue.mark("Q1", "done", reason=carried_reason(["Q2", "Q3"]))
        suggestions.dismiss(queue, ["Q2"])
        assert [queue.find(e).waits_on for e in ("Q4", "Q5")] == [["Q3"], ["Q3"]]
        queue.mark("Q3", "done")
        assert {w.state for w in waits(queue, queue.find("Q5"), {})} == {MET}

    @pytest.mark.parametrize("state", ["started", "failed"])
    def test_one_under_way_or_failed_lets_go_too(self, state):
        """Put back on the line it would wait for ever, and a retry takes over a failed one's."""
        queue = _queue(("IDEA_1", (), True), ("b", ("Q1", "Q3"), False), ("c", (), False))
        queue.mark("Q2", state, reason="x" if state == "failed" else None)
        _gone, freed = suggestions.dismiss(queue, ["Q1"])
        assert _ids(freed) == ["Q2"] and queue.find("Q2").waits_on == ["Q3"]
        queue.requeue("Q2")
        assert [w.state for w in waits(queue, queue.find("Q2"), {})] == ["pending"]

    def test_what_is_over_keeps_its_record(self):
        queue = _queue(("a", (), True), ("b", ("Q1",), False))
        queue.mark("Q2", "done")
        assert suggestions.dismiss(queue, ["Q1"])[1] == []
        assert queue.find("Q2").waits_on == ["Q1"]

    def test_a_wait_that_never_led_to_it_is_left_as_it_is(self):
        queue = _queue(("a", (), True), ("b", ("Q9", "Q1"), True))
        suggestions.dismiss(queue, ["Q1"])
        assert queue.find("Q2").waits_on == ["Q9"]
        assert [w.state for w in waits(queue, queue.find("Q2"), {})] == [NEVER]
