"""The two counts that only today's page has a screen for (ADR-045 I5, I14). What waits on a
task is ``test_oracle_tasks``'."""

from __future__ import annotations

from app_words import in_the_source_of, old_words
from test_oracle_reads import BILLING, billing, window

from invariant.core.errors import StateError
from invariant.oracle import todaycards
from invariant.oracle.contract.shared import Count, Opens
from invariant.oracle.todaycards import TodayCards


def test_landings_and_leftovers_are_counted_and_open_their_screens():
    machine = billing(rows=[window(), {"kind": "worktree", "project": BILLING, "session_id": None,
                                       "path": "/work/x", "hosts": [], "signals": []}])
    landed = {"days": 14, "landings": [{"id": "a"}]}
    counts = TodayCards(lambda: machine.document, landings=lambda: landed).counts(machine.read())
    assert counts == [
        Count("landings", "1 landing in 14 days", Opens("today", "reviews", {})),
        Count("leftovers", "2 leftovers, nothing is asked", Opens("today", "leftovers", {}))]


def test_nothing_to_count_is_no_count():
    def broken():
        raise StateError("no")

    machine = billing()
    for landings in (None, lambda: {"days": 14, "landings": []}, broken):
        assert TodayCards(lambda: machine.document, landings=landings).counts(machine.read()) == []


def test_it_is_the_hosts_own_contribution_and_draws_no_card():
    counted = TodayCards(lambda: billing().document)
    made = counted.contribution()
    assert (made.id, made.routes, made.actions, made.cards) == ("today", None, None, None)
    assert made.counts == counted.counts


def test_no_word_the_app_left_behind_is_in_it():
    assert old_words(in_the_source_of(todaycards)) == []
