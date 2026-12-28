"""The facts of a task's row (ADR-045 I14): the same ones today's page works out
of it, as values and with no word of its own."""

from __future__ import annotations

import pytest
from test_oracle_reads import HOUR, NOW, iso, row, signal, window

from invariant.oracle import panel
from invariant.oracle.sessionreads import (
    Due,
    Event,
    Held,
    Owed,
    Program,
    Queued,
    Sign,
    Stopper,
    about,
    opened_as,
    spelled,
)

RICH = row(
    waiting={"kind": "permission", "since": iso(NOW - 60)}, turn="background",
    signals=[signal("waiting", "permission")], plan_done=3, plan_total=7,
    plan_touched=NOW - 2 * HOUR, branch="session/s1", worktree="/work/billing-s1",
    background={"agents": 1, "commands": 2},
    pipeline={"methodology": "tdd", "state": "green", "terminal": False,
              "last_test": {"failed": 3}},
    recommendation={"kind": "run", "argv": ["invariant", "pipeline", "test"], "env": {"A": "b"},
                    "masked": ["A"], "cwd": "/work/billing-s1", "reason": ""},
    gates={"stale": True, "owed": [
        {"rule_id": "solid.open-closed", "message": "Three places change.", "blocks": True,
         "to": ["landed"]},
        {"rule_id": "docs.short", "message": "Only advice.", "blocks": False, "to": []}]})
RICH["hosts"][0]["attention"] |= {
    "turn": "running", "turn_since": iso(NOW - 600),
    "blocked": {"since": iso(NOW - 300), "rules": ["b", "a"]},
    "degraded": {"since": iso(NOW - 400)}}


def test_a_row_gives_its_facts():
    facts = about(RICH)
    assert (facts.route, facts.state, facts.over, facts.done, facts.parts) == (
        "tdd", "green", False, 3, 7)
    assert facts.signs == (Sign("waiting", "permission", True),)
    assert (facts.failed, facts.refused, facts.behind_it) == (3, ("a", "b"), (1, 2))
    assert facts.due == Due("run", ("invariant", "pipeline", "test"), {"A": "b"}, ("A",),
                            "/work/billing-s1", "")
    assert facts.stops == (Stopper("solid.open-closed", "Three places change.", ("landed",)),)
    assert facts.stops_old and (facts.branch, facts.folder) == ("session/s1", "/work/billing-s1")
    assert facts.events == (Event("permission", NOW - 60), Event("blocked", NOW - 300),
                            Event("degraded", NOW - 400), Event("turn_running", NOW - 600),
                            Event("plan", NOW - 2 * HOUR))


def test_todays_page_tells_the_same_events_at_the_same_times():
    shown = panel._recent(RICH, "k", [])
    assert [e["at"] for e in shown] == [e.at for e in about(RICH).events]
    assert [e["text"] for e in shown] == [panel._RECENT[e.kind] for e in about(RICH).events]


def test_a_row_that_says_nothing_gives_nothing():
    facts = about({"kind": "session"})
    assert facts.route is facts.failed is facts.due is facts.behind_it is facts.attach is None
    assert facts.events == facts.stops == facts.signs == facts.refused == ()
    assert facts.folder is facts.branch is facts.waits_for is None and not facts.over
    assert facts.holds == facts.owes == facts.programs == ()


LOCK = {"held": [{"unit": "policy/docs", "since": NOW - 7200, "held_seconds": 7200,
                  "queue": ["s2", None, "s3"], "stale": "its holder is gone", "new": False},
                 {"unit": "policy/rules", "since": None, "held_seconds": 0, "queue": []}],
        "waiting": {"unit": "policy/words", "position": 2, "holder": "s4"}}


def test_what_it_has_of_the_documents_and_what_it_waits_for():
    facts = about(row(docs_lock=LOCK))
    assert facts.holds == (Held("policy/docs", 7200.0, ("s2", "s3"), "its holder is gone"),
                           Held("policy/rules", None, (), None))
    assert facts.waits_for == Queued("policy/words", 2, "s4")
    assert about(row(docs_lock={"held": [], "waiting": None})).waits_for is None


def test_the_steps_its_project_owes():
    owed = [{"step": "install", "count": 2, "since": "4f1c2ab9e0d1"}, {"step": "site"}]
    assert about(row(step_debts=owed)).owes == (Owed("install", 2, "4f1c2ab9e0d1"),
                                                Owed("site", 1, None))


def test_the_program_its_conversation_is_in():
    assert about(row()).programs == (Program(4100, True, None),)
    assert about(row(alive=None)).programs == (Program(4100, None, None),)
    two = row(alive=None)
    two["hosts"][0] |= {"pid": None, "pid_conflict": [
        {"source": "attention", "pid": 4100, "alive": False},
        {"source": "record", "pid": 4242, "alive": True}]}
    assert about(two).programs == (Program(4100, False, "attention"),
                                   Program(4242, True, "record"))


def test_its_conversations_when_the_last_one_ended_and_what_of_it_cannot_be_read():
    now = about(row())
    assert (now.conversations, now.ended, now.error) == (("h-s1",), None, None)
    was = row(error="its plan is torn")
    was["hosts"][0]["attention"] = {"ended": True, "turn_since": iso(NOW - 600)}
    was["hosts"].insert(0, {"host_session_id": "h-0", "current": False, "alive": False})
    facts = about(was)
    assert facts.conversations == ("h-s1", "h-0")           # the one it is in, then the others
    assert (facts.ended, facts.error) == (NOW - 600, "its plan is torn")
    assert about({"kind": "session"}).conversations == ()


def test_a_folder_of_its_own_is_told_from_the_projects():
    assert about(row(worktree="/w/s1", root="/w")).own_folder is True
    assert about(row(root="/w")).own_folder is False


@pytest.mark.parametrize("since", [None, "no time", True, []])
def test_a_time_nobody_can_read_is_no_event(since):
    assert about(row(waiting={"kind": "question", "since": since})).events == ()


def test_the_window_in_a_terminal_is_offered_by_its_key():
    found = row()
    found["hosts"][0]["attach"] = "invariant-round-the-sums"
    assert about(found).attach == panel.at.offer(found) is not None


@pytest.mark.parametrize("name, says", [
    ("look-at_the slow report", "Look at the slow report"), (None, None), ("", None),
    ("src/app/main.py", None)])
def test_a_window_no_task_has_goes_by_the_name_it_was_opened_with(name, says):
    found = window()
    found["hosts"][0]["launched_name"] = name
    assert opened_as(found) == says
    assert spelled(name) == says        # so whoever opens it can say it before it is there
