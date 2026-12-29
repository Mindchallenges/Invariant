"""What the app's reads say of the week's budget and of what outlived its task
(ADR-045 I26B)."""

from __future__ import annotations

import pytest
from test_oracle_reads import (
    BILLING,
    NOW,
    Machine,
    billing,
    offer,
    row,
    signal,
    state,
    window,
)

from invariant.oracle import chainview, panel
from invariant.oracle.reads import GONE, OPEN, UNTOLD, called
from invariant.oracle.scan import row_key
from invariant.oracle.sessionreads import Due, Left, left_of
from invariant.oracle.usage import PlanUsage

HOUR = 3600.0
CLOSE = {"kind": "run", "argv": ["invariant", "oracle", "close-host", "h-x", "--pid", "1"],
         "env": {}, "masked": [], "cwd": "/work/billing", "reason": "", "label": "", "detail": ""}


def orphan(cause="leftover", alive=True, advice=None, **more) -> dict:
    """A conversation without a task as the assessed scan has it."""
    return {**window(alive=alive), "signals": [
        {**signal("orphan_host", cause), "alert": False}], "last_activity": NOW - 2 * HOUR,
        "recommendation": advice, **more}


def folder(path="/work/billing-old", branch="session/old") -> dict:
    return {"kind": "worktree", "project": BILLING, "session_id": None, "hosts": [],
            "path": path, "branch": branch, "signals": [
                {**signal("leaked_worktree"), "alert": False}], "recommendation": {
                    "kind": "info", "argv": [], "reason": ""}}


class TestWhatIsLeft:
    def test_a_conversation_that_can_be_closed(self):
        found = left_of(orphan(advice=CLOSE))
        assert found == Left(
            BILLING, row_key(orphan()), False, None, True, "leftover", NOW - 2 * HOUR,
            Due("run", tuple(CLOSE["argv"]), {}, (), "/work/billing", ""), None, None, "h-x")

    @pytest.mark.parametrize("alive", [True, False, None])
    def test_whether_it_is_open(self, alive):
        assert left_of(orphan(alive=alive)).alive is alive

    def test_why_it_cannot_be_closed_is_the_engines_own_name(self):
        advice = {**CLOSE, "kind": "info", "argv": [], "reason": "close_cwd"}
        due = left_of(orphan(advice=advice)).due
        assert (due.kind, due.reason) == ("info", "close_cwd")

    def test_a_name_it_was_opened_with_is_its_title_where_it_is_plain(self):
        named = orphan()
        named["hosts"][0]["launched_name"] = "mend-the-header"
        assert left_of(named).title == "Mend the header"
        named["hosts"][0]["launched_name"] = "~/work/billing"
        assert left_of(named).title is None

    def test_a_folder(self):
        found = left_of(folder())
        assert (found.folder, found.path, found.branch, found.id) == (
            True, "/work/billing-old", "session/old", None)
        assert (found.alive, found.state, found.title) == (None, "", None)

    def test_two_programs_that_claim_it_are_a_state_of_their_own(self):
        torn = orphan(cause="unknown", alive=None)
        torn["hosts"][0]["pid_conflict"] = [{"pid": 1}, {"pid": 2}]
        assert left_of(torn).state == "conflict"

    @pytest.mark.parametrize("one", [
        row(), {"kind": "error", "project": BILLING, "session_id": None, "hosts": [],
                "signals": [signal("error", "scan")]},
        {**orphan(), "signals": [signal("waiting", "permission")]}])
    def test_a_task_a_failed_read_and_what_calls_are_none(self, one):
        assert left_of(one) is None

    def test_the_reads_have_every_one_that_todays_page_calls_a_leftover(self):
        calls = {**orphan(), "signals": [signal("waiting", "permission")]}
        calls["hosts"] = [{**calls["hosts"][0], "host_session_id": "h-y"}]
        rows = [row(), orphan(), folder(), calls]
        reads = billing(rows=rows).read()
        assert [one.key for one in reads.left] == [
            row_key(one) for one in rows if panel.group_of(dict(one)) == panel.LEFTOVERS]
        assert len(reads.left) == 2

    def test_a_project_that_cannot_be_read_has_none(self):
        machine = Machine(state(), unread={BILLING: "torn"}, rows={})
        assert machine.read().left == ()


class TestWhatASessionGoesBy:
    @pytest.mark.parametrize("name, session, task, title", [
        ("round-the-sums-s1", "s1", None, "Round the sums"),
        (None, "s1", "Mend the roof. Now.", "Mend the roof"),
        ("s1", "s1", "BUG_12", "A conversation with no name")])
    def test_its_name_as_words_else_its_tasks_first_sentence(self, name, session, task, title):
        assert called(name, session, task) == title

    def test_a_row_goes_by_the_same(self):
        (found,) = billing(rows=[row()]).project().sessions
        assert found.title == called("round-the-sums-s1", "s1", None)


USAGE = {"hold": "over", "weekly": 83.0, "weekly_resets_at": NOW + 9, "five_hour": 12.0,
         "five_hour_resets_at": NOW + 5, "read_at": NOW - 240, "cap": 80.0, "greenlight": None,
         "why": None, "age": None}


class TestTheWeeksBudget:
    def test_all_that_was_read_of_it(self):
        usage = billing(usage=USAGE).read().usage
        assert (usage.hold, usage.weekly, usage.resets, usage.five_hour, usage.five_hour_resets,
                usage.read_at, usage.cap, usage.ahead) == (
            "over", 83.0, NOW + 9, 12.0, NOW + 5, NOW - 240, 80.0, False)

    def test_what_a_read_does_not_say_is_none(self):
        usage = billing().read().usage
        assert (usage.weekly, usage.resets, usage.read_at, usage.cap, usage.ahead) == (
            None, None, None, None, False)

    @pytest.mark.parametrize("hold, greenlight, ahead", [
        (None, "2026-12-16T11:00:00+00:00", True), (None, None, False), ("unknown", None, False)])
    def test_whether_the_user_let_the_lines_go_on_and_nothing_was_read_since(
            self, hold, greenlight, ahead):
        usage = billing(usage={**USAGE, "hold": hold, "greenlight": greenlight}).read().usage
        assert usage.ahead is ahead

    @pytest.mark.parametrize("reading, given, hold, ahead", [
        (PlanUsage(62.0, NOW + 9, 12.0, NOW + 5, NOW - 240), None, None, False),
        (PlanUsage(62.0, NOW + 9, 12.0, NOW + 5, NOW - 3 * HOUR), None, "unknown", False),
        (PlanUsage(62.0, NOW + 9, 12.0, NOW + 5, NOW - 3 * HOUR), NOW - 60, None, True),
        (PlanUsage(62.0, NOW + 9, 12.0, NOW + 5, NOW - 240), NOW - HOUR, None, False),
        (None, NOW - 60, None, True), (None, None, "unknown", False)])
    def test_the_chain_says_it_of_a_real_reading(self, tmp_path, reading, given, hold, ahead):
        """Asked of the chain's own reader, whose document the values are made of."""
        ledger = {"projects": {}, "usage": {"greenlight": given and {
            "at": "then", "at_epoch": given}}}
        chains = chainview.ChainReader(tmp_path, usage=lambda: reading, cap=lambda: 80.0,
                                       clock=lambda: NOW, ledger=lambda home: ledger)
        said = chains.read({"projects": []})["usage"]
        assert said["weekly_resets_at"] == (reading and NOW + 9)
        assert said["five_hour_resets_at"] == (reading and NOW + 5)
        machine = billing()
        machine.chains["usage"] = said
        usage = machine.read().usage
        assert (usage.hold, usage.ahead, usage.cap) == (hold, ahead, 80.0)


def test_go_ahead_is_offered_for_the_mac():
    machine = billing(offered_machine=[offer("greenlight", project="oracle")])
    assert machine.read().offer("greenlight") == "oracle|chain:greenlight"


def test_the_names_of_how_a_conversation_is_stay_the_reads():
    assert (OPEN, GONE, UNTOLD) == ("open", "gone", "untold")
