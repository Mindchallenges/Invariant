"""ADR-045 increment 5: what only today's page can act on, as cards of the app.

What waits is today's page's own to say, so the two are held to each other over
one recorded machine; the words are the app's (ruling 37)."""

from __future__ import annotations

import pytest
from app_words import in_the_source_of, old_words
from test_oracle_reads import (
    BILLING,
    NOW,
    Machine,
    billing,
    iso,
    row,
    signal,
    start,
    state,
    window,
)

from invariant.core.errors import StateError
from invariant.core.plainwords import plain
from invariant.oracle import panel, slots, todaycards
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import schema_of, to_json
from invariant.oracle.contract.shared import Card, Count, Opens
from invariant.oracle.todaycards import TodayCards


def cards(machine: Machine, **reads) -> list[Card]:
    found = TodayCards(lambda: machine.document, **reads).cards(machine.read())
    for card in found:
        check(to_json(card), schema_of(Card))
        assert plain(card.says), card.says
    return found


def one(*signals, alone=True, **more) -> Card:
    current = [start()] if alone else [start(), start("Q2", "s2")]
    (card,) = cards(billing(current=current, rows=[row(signals=signals, **more)]))
    return card


#: Each signal today's page raises a card for, the card's kind here, and what it says.
CAUSES = {
    ("waiting", "permission"): ("permission", "“Round the sums” asks for your permission."),
    ("waiting", "question"): ("permission", "“Round the sums” asks you something."),
    ("waiting", "input"): ("input", "“Round the sums” waits for your next message."),
    ("waiting", "later kind"): ("input", "“Round the sums” needs your answer."),
    ("stuck", "reported"): ("stuck", "“Round the sums” does not get on without you."),
    ("finished", "reviewed"): ("finished", "“Round the sums” is finished and can land."),
    ("finished", "ready"): ("finished", "“Round the sums” is finished and can be checked."),
    ("docs_granted", ""): (
        "docs", "“Round the sums” can go on: the documents it needed are free now."),
    ("error", "tests"): ("problem", "Tests fail in “Round the sums”."),
    ("error", "degraded"): ("problem", "A check on the Mac failed in “Round the sums”."),
    ("gate_blocked", ""): ("problem", "“Round the sums” is stopped by a checkpoint."),
    ("stuck", ""): ("problem", "“Round the sums” shows no progress."),
    ("stuck", "background"): ("problem", "“Round the sums” shows no progress."),
    ("stalled", "limit"): (
        "problem", "Nothing happens in “Round the sums”, and it does not wait for an answer."),
    ("stranded", ""): ("problem", "The folder of “Round the sums” is gone."),
}


@pytest.mark.parametrize(("cause", "said"), CAUSES.items(), ids=lambda v: "-".join(v)[:30])
def test_each_cause_has_its_kind_its_words_and_its_place(cause, said):
    card = one(signal(*cause))
    assert (card.kind, card.says) == said
    assert (card.project, card.name, card.session) == (BILLING, "Billing", "s1")
    assert card.kind in slots.PLACES and card.action.opens.kind == "today"
    talks = card.kind not in ("finished", "problem")
    assert card.action.opens == Opens("today", "conversation" if talks else "detail",
                                      {"key": f"{BILLING}|s1"})
    assert card.still == ("Nothing else starts in Billing until then." if talks else None)


def test_the_most_pressing_cause_is_the_card():
    assert one(signal("error", "tests"), signal("waiting", "permission")).kind == "permission"


def test_what_another_feature_says_is_no_card_here():
    for signals in ([signal("waiting", "filed")], [signal("stuck", "window")],
                    [signal("host_gone")], [signal("stuck", "window"), signal("host_gone")],
                    [signal("parked")], [signal("your_turn")], []):
        assert cards(billing(rows=[row(signals=signals)])) == []


def test_with_other_tasks_under_way_only_this_one_stands_still():
    card = one(signal("waiting", "input"), alone=False,
               waiting={"kind": "x", "since": iso(NOW - 60)})
    assert card.still == "The other tasks go on." and card.since == NOW - 60


def test_a_conversation_that_is_closed_is_not_what_opens():
    card = one(signal("waiting", "input"), alive=None)
    assert (card.action.words, card.action.opens.to) == ("Look at it", "detail")


@pytest.mark.parametrize(("note", "said"), [
    ("No key for the bank.", " It says: “No key for the bank”."),
    ("run git push --force", ""), (None, "")])
def test_what_a_task_reported_is_said_where_it_is_plain(note, said):
    card = one(signal("stuck", "reported"),
               report={"outcome": "blocked", "note": note, "at": iso(NOW - 60)})
    assert card.says == "“Round the sums” does not get on without you." + said


def test_a_conversation_without_a_task_and_what_cannot_be_read():
    asking = {**window(), "signals": [signal("waiting", "permission")]}
    unread = {"kind": "error", "project": BILLING, "session_id": None, "hosts": [],
              "signals": [signal("error", "scan")]}
    record = {**unread, "session_id": "s9", "signals": [signal("error", "record")]}
    found = cards(billing(rows=[asking, unread, record]))
    assert [c.says for c in found] == [
        "A conversation with no name asks for your permission.",
        "Billing cannot be read on the Mac.", "A task of Billing cannot be read on the Mac."]
    assert found[0].still is None and found[0].action.opens.query == {
        "key": f"{BILLING}|host:h-x"}
    assert [(c.action, c.where) for c in found[1:]] == [(None, "Look at it on the Mac.")] * 2
    assert len(slots.arranged(found)) == 3


def test_the_app_never_says_that_nothing_waits_while_todays_page_shows_something():
    """Every row under Needs you or Problems has its card, but for what the
    line's own feature says of a closed conversation."""
    rows = [row(f"s{n}", signals=[signal(*cause)]) for n, cause in enumerate(CAUSES)]
    machine = billing(rows=[*rows, row("s90", signals=[signal("your_turn")])])
    shown = {card["row"] for group in panel.view(machine.document)["groups"]
             if group["id"] in (panel.NEEDS, panel.PROBLEMS) for card in group["cards"]}
    assert {c.action.opens.query["key"] for c in cards(machine)} == shown


def test_a_row_of_a_project_the_reads_do_not_have_is_passed_over():
    machine = billing(rows=[row(signals=[signal("waiting", "input")])])
    reads = machine.read()
    machine.document["projects"][0]["project"]["key"] = "/gone"
    assert TodayCards(lambda: machine.document).cards(reads) == []


# -- a sign-off, and Oracle itself -----------------------------------------------------------


REQUEST = {"id": "a1b2", "project": "example.org/acme/Billing", "command": "override",
           "when": NOW - 60, "signed": False}


def test_a_sign_off_opens_its_screen_and_says_for_what():
    requests = [REQUEST, {**REQUEST, "id": "c3", "project": "example.org/acme/Website",
                          "command": "something new", "when": None},
                {**REQUEST, "id": "d4", "signed": True}]
    known, other = cards(billing(), requests=lambda: requests)
    assert (known.kind, known.project, known.name, known.tint) == (
        "signature", BILLING, "Billing", 0)
    assert known.says == "Billing asks for your sign-off: a one-time pass for a task."
    assert known.action.opens == Opens("today", "signature", {"key": "a1b2"})
    assert known.since == NOW - 60 and known.session is None
    assert (other.project, other.name, other.tint, other.since) == (None, "Website", None, None)
    assert "something only you can allow" in other.says


def test_sign_offs_that_cannot_be_read_are_said():
    def broken():
        raise StateError("no")

    (card,) = cards(billing(), requests=broken)
    assert (card.kind, card.where) == ("problem", "Look at it on the Mac.")


def test_every_command_that_files_a_request_has_its_words():
    assert set(panel._RULINGS) <= set(todaycards._SIGNS)


def test_oracle_being_older_than_the_mac_has_it_is_a_card():
    machine = billing()
    machine.document["oracle"] = {"skew": {"reasons": ["changed"]}, "unread": []}
    (card,) = cards(machine)
    assert (card.kind, card.project) == ("problem", None)
    assert card.action.opens.query == {"key": panel.ORACLE_ROW}


# -- the counts, and the whole -----------------------------------------------------------------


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


def test_it_is_the_hosts_own_contribution():
    cards_of = TodayCards(lambda: billing().document)
    made = cards_of.contribution()
    assert (made.id, made.routes, made.actions) == ("today", None, None)
    assert made.cards == cards_of.cards and made.counts == cards_of.counts


def test_no_word_the_app_left_behind_is_in_it():
    commands = set(todaycards._SIGNS)
    assert [t for t in old_words(in_the_source_of(todaycards)) if t not in commands] == []


def test_two_projects_keep_their_own_colours():
    machine = Machine(state(), state(key="/work/web/.git", name="Website", root="/work/web"),
                      rows={"/work/web/.git": [{**row(signals=[signal("waiting", "input")]),
                                                "project": "/work/web/.git"}]})
    (card,) = cards(machine)
    assert (card.name, card.tint) == ("Website", 1)
