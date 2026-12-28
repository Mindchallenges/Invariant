"""The inspections of the app (ADR-045 I26B), sentence by sentence and state by state as
``interfaces/oracle-app/inspections`` has them, over the real reader and landings on record
(``inspections_page``)."""

from __future__ import annotations

import json
import os
import time

import pytest
from app_words import in_the_source_of, old_words
from inspections_page import (
    AGENT,
    COMMIT,
    DAY,
    HOUR,
    NOW,
    SECRET,
    TARGET,
    TITLES,
    LandedMac,
    cited,
    excepted,
    judged,
    passed,
    record,
)

from invariant.core.errors import StateError
from invariant.core.plainwords import plain
from invariant.core.queue import DONE, FAILED
from invariant.core.verdicts import evidence_lines
from invariant.oracle import (
    inspections,
    panel,
    reviewactions,
    reviews,
    slots,
    stepwords,
)
from invariant.oracle.contract.shared import Opens
from invariant.oracle.webactions import AUDIT_FILE

RULE = "parts.one-job"
NOTHING = "No calls for you here. The work has landed, and nothing changes if you do nothing."
ASKED = ("No calls for you here, and you sign none of it. It is what the agents found on work that "
         "has already landed.")
SEND = " If a finding looks wrong, send it back: a follow-up then goes first on its line."
UNREAD = ("What the agents found cannot be read now. Oracle asks again by itself, and nothing is "
          "lost.")


@pytest.fixture
def mac(tmp_path):
    return LandedMac(tmp_path)


@pytest.fixture
def two(tmp_path):
    return LandedMac(tmp_path, "Billing", "Website")


# -- the count under the lines ----------------------------------------------------------------


def _counts(mac):
    return list(mac.feature.counts(mac.reads()))


def test_the_count_says_how_many_landed_and_how_many_stand_out(mac):
    assert _counts(mac) == []
    mac.land(judged(RULE))
    (count,) = _counts(mac)
    assert (count.id, count.says) == ("landings", "1 landing in 14 days")
    assert count.opens == Opens("screen", "inspections", {})
    mac.land(judged(RULE, "fail"), sid="s2")
    assert _counts(mac)[0].says == "2 landings in 14 days, 1 worth a look"
    mac.project("Billing", days=1)
    mac.reader._found.clear()
    assert _counts(mac)[0].says == "2 landings in 1 day, 1 worth a look"


def test_where_nothing_can_be_read_there_is_no_count(mac):
    mac.land(judged(RULE))
    mac.down = True
    assert _counts(mac) == []


def test_the_feature_names_its_screens_and_the_host_draws_what_leads_there(mac):
    mac.land(judged(RULE))
    assert mac.feature.id == "oracle-reviews"
    assert mac.feature.screens == ("inspections", "landing")
    assert len(slots.counts([mac.feature], mac.reads())) == 1


# -- the first line of the list ------------------------------------------------------------------


def test_the_first_line_where_something_landed(mac):
    mac.land(judged(RULE))
    shown = mac.list()
    assert shown["says"] == ASKED + SEND
    assert (shown["kept"], shown["notes"]) == ("Landings are kept here for 14 days.", [])
    assert shown["technical"] == [{"name": "Set for each project with", "value": "oracle.reviews.days"}]


def test_nothing_is_said_to_go_back_where_no_project_keeps_a_backlog(two):
    two.project("Billing", backlog=False)
    two.land(judged(RULE))
    assert two.list()["says"] == ASKED
    two.land(judged(RULE), sid="s2", of="Website")
    assert two.list()["says"] == ASKED + SEND


def test_the_first_line_where_nothing_landed(mac):
    shown = mac.list()
    assert shown["says"] == "No calls for you here. Nothing has landed in the last 14 days."
    assert (shown["worth"], shown["clear"], shown["notes"], shown["more"]) == ([], [], [], None)
    assert shown["kept"] == "Landings are kept here for 14 days."


def test_the_first_line_says_no_more_than_the_shortest_time_tells(two):
    two.project("Website", days=1)
    shown = two.list()
    assert shown["says"] == "No calls for you here. Nothing has landed in the last day."
    assert shown["kept"] == "Landings are kept here for 1 to 14 days, as each project has it."


@pytest.mark.parametrize("how", ["every project", "the read"])
def test_the_first_line_where_nothing_can_be_read(two, how):
    two.land(judged(RULE))
    if how == "the read":
        two.down = True
    else:
        two.torn += ["Billing", "Website"]
    shown = two.list()
    assert shown["says"] == UNREAD
    assert (shown["worth"], shown["clear"], shown["notes"], shown["kept"]) == ([], [], [], None)
    said = {one["name"]: one["value"] for one in shown["technical"]}
    assert said == ({"Why": "the disk is gone"} if how == "the read" else {
        "Why, of Billing": "/work/Billing/config.yaml is torn",
        "Why, of Website": "/work/Website/config.yaml is torn"})


def test_one_project_that_cannot_be_read_is_said_under_the_rest(two):
    two.torn.append("Website")
    missing = "Website cannot be read now, so its landings are missing here."
    shown = two.list()
    assert shown["says"] == ("No calls for you here. In what can be read, nothing has landed in "
                             "the last 14 days.")
    assert shown["notes"] == [missing]
    two.land(judged(RULE))
    shown = two.list()
    assert (shown["says"], shown["notes"]) == (ASKED + SEND, [missing])
    assert [one["name"] for one in shown["technical"]] == ["Set for each project with", "Why, of Website"]


def test_a_mac_with_no_project_has_no_landing(tmp_path):
    mac = LandedMac(tmp_path)
    mac.names = ()
    shown = mac.list()
    assert shown["says"] == "No calls for you here. Nothing has landed in the last 14 days."
    assert shown["kept"] == "Landings are kept here for 14 days."


def test_whatever_else_breaks_is_no_empty_list(mac):
    """A mistake in the engine is the host's to answer: it is never shown as "nothing"."""
    mac.reader.read = lambda document: 1 / 0
    assert mac.ask("/inspections", 500)


# -- what is worth a look ---------------------------------------------------------------------------


FAILED_ONE = "“A new test fails first” was not met."


@pytest.mark.parametrize("given, pill, more", [
    ({"verdicts": [judged(RULE, "fail")]}, "Landed with 1 fail",
     "“Each part has one job” was not met."),
    ({"verdicts": [judged("gone.rule", "fail")]}, "Landed with 1 fail",
     "A house rule that is gone was not met."),
    ({"verdicts": [judged(RULE, "fail"), judged("tests.first", "fail")]}, "Landed with 2 fails",
     "2 house rules were not met."),
    ({"records": [passed("ui.says-what")]}, "Landed under your pass",
     "You gave “Each screen says what is asked” a one-time pass."),
    ({"spent": ["ui.says-what", "ui.says-what"], "records": [passed("ui.says-what")]},
     "Landed under your pass", "You gave “Each screen says what is asked” a one-time pass."),
    ({"spent": [RULE, "tests.first", "code.names"]}, "Landed under your pass",
     ("You gave “Each part has one job”, “A new test fails first” and “Names are whole words” a "
      "one-time pass.")),
    ({"spent": ["test.new_test_fails"]}, "Landed under your pass",
     "You gave “A new test must fail first” a one-time pass."),
    ({"spent": ["gone.rule"]}, "Landed under your pass",
     "You gave a house rule that is gone a one-time pass."),
    ({"records": [{"grants": [{"outcome": "spent"}]}]}, "Landed under your pass",
     "You gave it a one-time pass."),
    ({"records": [excepted(RULE)]}, "Landed under your pass",
     "You allowed one place to break “Each part has one job”."),
    ({"records": [excepted(RULE, RULE), excepted(RULE)]}, "Landed under your pass",
     "You allowed 2 places to break “Each part has one job”."),
    ({"records": [excepted("gone.rule", "also.gone")]}, "Landed under your pass",
     "You allowed 2 places to break a house rule that is gone."),
    ({"forced": ["docs.updated"]}, "Landed under your pass", "You let it go past a checkpoint."),
    ({"forced": ["docs.updated", "test.all_pass"]}, "Landed under your pass",
     "You let it go past 2 checkpoints."),
    ({"records": [{"forced": True}]}, "Landed under your pass", "You let it go past a checkpoint."),
    ({"records": [excepted(RULE)], "spent": ["tests.first"], "forced": ["docs.updated"]},
     "Landed under your pass",
     ("You allowed one place to break “Each part has one job”. You gave “A new test fails first” "
      "a one-time pass. You let it go past a checkpoint.")),
    ({"verdicts": [judged("tests.first", "fail")], "forced": ["docs.updated"]},
     "Landed with 1 fail", f"{FAILED_ONE} You let it go past a checkpoint."),
])
def test_why_a_landing_is_worth_a_look(mac, given, pill, more):
    given = dict(given)
    mac.land(*given.pop("verdicts", ()), **given)
    shown = mac.list()
    (one,) = shown["worth"]
    assert (one["why"], one["more"], shown["clear"]) == (pill, more, [])
    assert _counts(mac)[0].says == "1 landing in 14 days, 1 worth a look"


@pytest.mark.parametrize("rules, pill, more", [
    ([RULE], "You sent 1 finding back", "Its follow-up is not done yet."),
    ([RULE, "code.names"], "You sent 2 findings back", "Their follow-ups are not done yet.")])
def test_what_was_sent_back_comes_before_every_other_reason(mac, rules, pill, more):
    mac.land(*map(judged, rules), judged("tests.first", "fail"))
    mac.sent_back(*rules)
    (one,) = mac.list()["worth"]
    assert (one["why"], one["more"]) == (pill, more)
    mac.followed_up()
    assert mac.list()["worth"][0]["why"] == "Landed with 1 fail"


def test_a_follow_up_that_failed_is_not_done_either(mac):
    mac.land(judged(RULE))
    mac.sent_back(RULE, state=FAILED)
    assert mac.list()["worth"][0]["more"] == "Its follow-up is not done yet."
    assert mac.finding()["stands"] == "back"


def test_an_earlier_fail_that_was_judged_again_is_no_reason(mac):
    mac.land(judged(RULE, "fail"), judged(RULE))
    assert mac.list()["worth"] == []


def test_a_card_says_whose_it_is_when_and_what(two):
    key = two.land(judged(RULE, "fail"), of="Website", ago=3 * HOUR, name="a-menu-for-the-shop")
    (one,) = two.list()["worth"]
    assert (one["landing"], one["project"], one["name"], one["tint"], one["title"], one["at"]) == (
        key, "/k/Website", "Website", 1, "A menu for the shop", NOW - 3 * HOUR)


@pytest.mark.parametrize("name, task, said", [
    ("round-the-sums", None, "Round the sums"),
    (None, "Round the sums. Then print them.", "Round the sums"),
    (None, None, "A conversation with no name")])
def test_a_landing_goes_by_words(mac, name, task, said):
    mac.land(judged(RULE), name=name, task=task)
    assert mac.landing()["title"] == said


def test_a_landing_is_called_as_its_stop_on_the_line_is(mac):
    from dataclasses import replace

    from invariant.oracle.reads import Task

    key = mac.land(judged(RULE))
    reads = mac.reads
    task = Task("/k/Billing", "Q1", None, "BUG_1", "Import the invoices", "done", landing=key)
    page = inspections.InspectionPage(
        lambda: replace(reads(), projects=(replace(reads().projects[0], tasks=(task,)),)),
        inspections.Lent(lambda: mac.reader.read(mac.document()), lambda key: (), 280))
    assert page.inspections().clear[0].landings[0].title == "Import the invoices"


def test_three_are_drawn_and_the_rest_fold(mac):
    for n in range(3):
        mac.land(judged(RULE, "fail"), sid=f"s{n}", ago=n * HOUR + 60)
    shown = mac.list()
    assert (len(shown["worth"]), shown["shown"], shown["more"]) == (3, 3, None)
    for n in range(3, 5):
        mac.land(judged(RULE, "fail"), sid=f"s{n}", ago=n * HOUR + 60)
    shown = mac.list()
    assert (len(shown["worth"]), shown["shown"], shown["more"]) == (5, 3, "2 more")
    assert [one["at"] for one in shown["worth"]] == sorted(
        (one["at"] for one in shown["worth"]), reverse=True)


# -- all clear ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("landings, says", [
    ([1], "1 landing, a pass"), ([1, 1, 1], "3 landings, every one a pass"),
    ([0], "1 landing, no rule to judge"), ([1, 0, 1], "3 landings, 1 with no rule to judge"),
    ([0, 0], "2 landings, 2 with no rule to judge")])
def test_what_a_row_of_days_says(mac, landings, says):
    for n, rules in enumerate(landings):
        mac.land(*[judged(RULE)] * rules, sid=f"s{n}", ago=HOUR)
    (days,) = mac.list()["clear"]
    assert (days["title"], days["says"]) == ("Today", says)


@pytest.mark.parametrize("verdicts, says", [
    ([judged(RULE), judged("code.names"), judged("ui.mockup", "na")], "2 pass, 1 not applicable"),
    ([judged(RULE)], "1 pass"), ([], "No house rule applied to it.")])
def test_what_a_landing_in_it_says(mac, verdicts, says):
    mac.land(*verdicts)
    (row,) = mac.list()["clear"][0]["landings"]
    assert (row["says"], row["name"], row["title"]) == (says, "Billing", "Round the sums")


def test_one_whose_rules_did_not_apply_is_no_pass(mac):
    mac.land(judged(RULE, "na"))
    assert mac.list()["clear"][0]["says"] == "1 landing, no rule to judge"


#: Wednesday 16 December 2026, noon, is now.
@pytest.mark.parametrize("ago, title", [
    (-HOUR, "Today"), (12 * HOUR - 1, "Today"), (12 * HOUR + 1, "Yesterday"),
    (36 * HOUR + 1, "Earlier this week"), (2.5 * DAY - 1, "Earlier this week"),
    (2.5 * DAY + 1, "Last week"), (9.5 * DAY - 1, "Last week"),
    (9.5 * DAY + 1, "Week of 30 November"), (16.5 * DAY + 1, "Week of 23 November")])
def test_the_days_are_the_macs_own(mac, ago, title):
    mac.project("Billing", days=60)
    mac.land(judged(RULE), ago=ago)
    assert [days["title"] for days in mac.list()["clear"]] == [title]


def test_a_month_in_the_middle_of_a_week_and_yesterday_on_a_monday(mac, monkeypatch):
    for zone in ("Pacific/Auckland", "America/Los_Angeles"):
        monkeypatch.setenv("TZ", zone)
        time.tzset()
        # Monday 1 February 2027 at one in the morning, there.
        now = time.mktime((2027, 2, 1, 1, 0, 0, 0, 0, -1))
        assert [inspections.days_of(now - ago, now) for ago in (0, 2 * HOUR, 2 * DAY, 8 * DAY)] == [
            "Today", "Yesterday", "Last week", "Week of 18 January"]
    monkeypatch.undo()
    time.tzset()


def test_the_newest_days_and_landings_come_first(mac):
    for n, ago in enumerate((DAY, HOUR, 2 * HOUR)):
        mac.land(judged(RULE), sid=f"s{n}", ago=ago)
    first, second = mac.list()["clear"]
    assert [row["at"] for row in first["landings"]] == [NOW - HOUR, NOW - 2 * HOUR]
    assert (first["title"], second["title"]) == ("Today", "Yesterday")


# -- what the numbers leave out ----------------------------------------------------------------------


def test_what_had_no_rule_and_what_does_not_say_which_change_it_is(mac):
    mac.land(commit=None)
    assert mac.list()["notes"] == ["This landing had no rule to judge.",
                                   "This landing does not say which change it is."]
    mac.land(judged(RULE), sid="s2")
    assert mac.list()["notes"] == ["1 of these landings had no rule to judge.",
                                   "1 of these landings does not say which change it is."]
    mac.land(commit=None, sid="s3")
    assert mac.list()["notes"] == ["2 of these landings had no rule to judge.",
                                   "2 of these landings do not say which change they are."]


def test_house_rules_that_cannot_be_read_take_only_the_names(two):
    two.project("Website", error="line 3 is no rule")
    key = two.land(judged(RULE, "fail"), of="Website", spent=["tests.first"])
    two.land(judged("gone.rule", "fail"), sid="s2")
    said = "The house rules of Website cannot be read, so its findings go without their names."
    shown = two.list()
    assert shown["notes"] == [said]
    assert {one["name"]: one["value"] for one in shown["technical"]} == {
        "Set for each project with": "oracle.reviews.days", "Why, of Website": "line 3 is no rule"}
    more = {one["name"]: one["more"] for one in shown["worth"]}
    assert more["Website"] == ("A house rule was not met. You gave a house rule a one-time pass.")
    assert more["Billing"] == "A house rule that is gone was not met."
    landing = two.landing(key)
    assert landing["notes"] == [said]
    assert landing["groups"][0]["findings"][0]["title"] == "A house rule"
    assert two.landing("/k/Billing|s2")["groups"][0]["findings"][0]["title"] == (
        "A house rule that is gone")


def test_a_line_that_cannot_be_read_is_said_and_its_landings_stay(mac):
    mac.land(judged(RULE))
    mac.torn_line()
    shown = mac.list()
    said = "The line of Billing cannot be read, so what you sent back may be missing here."
    assert (shown["says"], shown["notes"]) == (ASKED + SEND, [said])
    assert len(shown["clear"]) == 1
    assert [one["name"] for one in shown["technical"]][1:] == ["Why, of Billing"]
    landing = mac.landing()
    (found,) = landing["groups"][0]["findings"]
    assert landing["notes"] == [said]
    assert (found["stands"], found["back"], found["why_not"]) == (
        "pass", None, "Billing’s line cannot be read now, so nothing can be sent back from here.")


def test_for_how_long_landings_are_kept(two):
    two.project("Billing", days=7)
    two.project("Website", days=30)
    two.land(judged(RULE))
    assert two.list()["kept"] == "Landings are kept here for 7 to 30 days, as each project has it."
    two.project("Website", days=7)
    two.reader._found.clear()
    assert two.list()["kept"] == "Landings are kept here for 7 days."


# -- one landing: the first line, how many, and the passes ----------------------------------------------


def test_one_landing(two):
    two.land(judged(RULE), of="Website", ago=2 * HOUR)
    shown = two.landing("/k/Website|s1")
    assert (shown["project"], shown["name"], shown["tint"], shown["title"], shown["at"]) == (
        "/k/Website", "Website", 1, "Round the sums", NOW - 2 * HOUR)
    assert (shown["says"], shown["passes"], shown["notes"], shown["most"]) == (NOTHING, [], [], 280)
    assert shown["counts"] == ["1 pass"]
    assert shown["sends"] == (
        "Sending it back files a follow-up with your note and puts it first on Website’s line. "
        "The work that landed stays as it is.")
    assert {one["name"]: one["value"] for one in shown["technical"]} == {
        "Commit": COMMIT, "Task": "s1"}


def test_one_to_which_no_house_rule_applied(mac):
    mac.land(commit=None)
    shown = mac.landing()
    assert shown["says"] == ("No calls for you here. The work has landed, and no house rule applied "
                             "to it.")
    assert (shown["groups"], shown["counts"]) == ([], [])
    assert {one["name"]: one["value"] for one in shown["technical"]} == {
        "Commit": "It was not kept.", "Task": "s1"}


def test_one_of_which_something_was_sent_back(mac):
    mac.land(judged(RULE), judged("code.names"), spent=["tests.first"])
    mac.sent_back(RULE)
    shown = mac.landing()
    assert shown["says"] == ("No calls for you here. The work has landed and stays, and a follow-up "
                             "for what you sent back is on the line.")
    assert shown["passes"] == ["You sent 1 finding back. Its follow-up is not done yet.",
                               "You gave “A new test fails first” a one-time pass."]
    mac.sent_back("code.names")
    assert mac.landing()["says"].endswith("and follow-ups for what you sent back are on the line.")
    assert mac.landing()["passes"][0] == (
        "You sent 2 findings back. Their follow-ups are not done yet.")
    mac.followed_up()
    assert mac.landing()["says"] == NOTHING
    assert mac.landing()["passes"] == ["You gave “A new test fails first” a one-time pass."]


def test_one_that_is_not_kept_or_cannot_be_read(two):
    gone = "This landing is not kept any more. No calls for you here."
    unread = "What was found on it cannot be read now. Oracle asks again by itself."
    key = two.land(judged(RULE))
    two.land(judged(RULE), of="Website")
    for other in ("/k/Billing|s9", "/k/Nobody|s1", "nonsense", ""):
        assert two.landing(other, 404) == gone
    assert two.ask("/landing", 404) == gone
    two.torn.append("Billing")
    two.reader._found.clear()
    assert two.landing(key, 503) == unread
    assert two.landing("/k/Website|s1")["groups"]
    two.down = True
    assert two.landing("/k/Website|s1", 503) == unread


def test_one_that_went_while_it_was_read(mac):
    mac.land(judged(RULE))
    mac.reader.verdicts = lambda document, landing: None
    assert mac.landing(status=404)

    def torn(document, landing):
        raise StateError("torn")

    mac.reader.verdicts = torn
    assert mac.landing(status=503)


def test_the_findings_stand_in_three_groups(mac):
    mac.land(judged("tests.first", "fail"), *(judged(rule) for rule in TITLES if rule not in
             ("tests.first", "ui.mockup")), judged("ui.mockup", "na"))
    shown = mac.landing()
    assert shown["counts"] == ["1 fail", "6 pass", "1 not applicable"]
    assert [(one["id"], one["title"], one["shown"], one["more"], len(one["findings"]))
            for one in shown["groups"]] == [
        ("fail", "Did not pass, 1", 1, None, 1), ("pass", "Passed, 6", 3, "3 more", 6),
        ("na", "Not applicable, 1", 3, None, 1)]


def test_no_fail_is_folded_away(mac):
    mac.land(*(judged(rule, "fail") for rule in TITLES))
    (group,) = mac.landing()["groups"]
    assert (group["shown"], group["more"]) == (len(TITLES), None)


# -- a finding, state by state -------------------------------------------------------------------------


def test_a_pass_can_be_sent_back(mac):
    mac.land(judged(RULE))
    found = mac.finding()
    assert (found["rule"], found["title"], found["stands"], found["says"]) == (
        RULE, "Each part has one job", "pass", None)
    assert (found["back"], found["why_not"]) == ("/k/Billing|review:overturn:s1:parts.one-job",
                                                 None)
    assert (found["found"], found["by"], found["before"]) == (
        "Found: “Each screen has one job.”", "An agent inspected it.", None)


@pytest.mark.parametrize("condition, says", [
    ("no_executable_change", "It does not apply here: no executable change."),
    ("no-new-screen", "It does not apply here: no new screen."),
    ("src/rates.py", "It does not apply here."), (None, "It does not apply here.")])
def test_what_does_not_apply_says_why_and_can_be_sent_back(mac, condition, says):
    mac.land(judged(RULE, "na", na_condition=condition))
    found = mac.finding()
    assert (found["stands"], found["says"]) == ("na", says) and found["back"]
    assert ({"name": "why it does not apply", "value": condition} in found["technical"]) is bool(
        condition)


def test_a_fail_cannot_be_sent_back(mac):
    mac.land(judged(RULE, "fail"))
    found = mac.finding()
    assert (found["stands"], found["back"], found["why_not"]) == (
        "fail", None, "A fail cannot be sent back: it already stands against the work.")


@pytest.mark.parametrize("status", ["pass", "na"])
def test_what_was_sent_back_is_offered_no_more_until_its_follow_up_is_done(mac, status):
    mac.land(judged(RULE, status), judged("code.names", status))
    mac.sent_back(RULE)
    (group,) = mac.landing()["groups"]
    back, other = group["findings"]
    assert (back["stands"], back["back"], back["why_not"]) == (
        "back", None, "You sent it back. Its follow-up is not done yet.")
    assert group["id"] == status and other["stands"] == status and other["back"]
    # Today's page offers it no more either.
    found = mac.reader.verdicts(mac.document(), "/k/Billing|s1")
    assert reviewactions.offers("/k/Billing", "s1", found)[0] is None
    rows = panel.landing_verdicts(found, reviewactions.offers("/k/Billing", "s1", found))
    assert sum(1 for row in rows["passed"]["rows"] if row["overturn"]) == 1
    mac.followed_up()
    assert mac.landing()["groups"][0]["findings"][0]["back"]


def test_without_a_backlog_nothing_can_be_sent_back(mac):
    mac.project("Billing", backlog=False)
    mac.land(judged(RULE), judged("code.names", "fail"))
    failed, found = (group["findings"][0] for group in mac.landing()["groups"])
    assert (found["back"], found["why_not"]) == (
        None, "Billing keeps no backlog, so nothing can be sent back from here.")
    assert failed["why_not"].startswith("A fail cannot be sent back")


def test_a_finding_that_names_no_house_rule(mac):
    mac.land(judged(None))
    found = mac.finding()
    assert (found["rule"], found["title"], found["back"], found["why_not"]) == (
        "", "A house rule that is gone", None,
        "It is not known which house rule this is, so it cannot be sent back.")


@pytest.mark.parametrize("note, said", [
    ("Each screen has one job.", "Found: “Each screen has one job.”"),
    ("A new\n  way in", "Found: “A new way in”."),
    ("It is in src/rates.py.",
     "What was found is in technical words. It stands under Technical details."),
    (None, "The agent wrote nothing about it."), ("  ", "The agent wrote nothing about it.")])
def test_what_was_found(mac, note, said):
    mac.land(judged(RULE, note=note))
    found = mac.finding()
    assert found["found"] == said
    named = {one["name"]: one["value"] for one in found["technical"]}
    assert named.get("what was written") == ((note or "").strip() or None)


def test_what_was_read_for_it_is_technical(mac):
    mac.land(judged(RULE, read=["src/rates.py", "docs/rates.rst"]))
    named = {one["name"]: one["value"] for one in mac.finding()["technical"]}
    assert named["what was read"] == "src/rates.py, docs/rates.rst"
    mac.land(judged(RULE), sid="s2")
    assert "what was read" not in {one["name"] for one in mac.finding("/k/Billing|s2")["technical"]}


def test_who_judged_it_before_and_what_that_rested_on(mac):
    """Today's page has it in one line of each earlier verdict (``panel._technical_line``)."""
    mac.land(cited(RULE, "fail", read=["src/rates.py"]), judged(RULE, "na", None, agent=None, model=None),
             judged(RULE))
    named = [(one["name"], one["value"]) for one in mac.finding()["technical"]
             if one["name"].startswith("before, ")]
    assert named == [
        ("before, fail", "src/rates.py 12 reads them, and tests/test_rates.py holds it."),
        ("before, fail, inspected by", "guideline-judge on model-x"),
        ("before, fail, what it cites", "\n".join(evidence_lines(cited(RULE, "fail")))),
        ("before, fail, what was read", "src/rates.py")]


def test_who_inspected_it(mac):
    mac.land(judged(RULE, agent=None, model=None))
    assert mac.finding()["by"] == "It is not known who inspected it."
    mac.land(judged(RULE, "fail", "Two things in one.", overturned="pass", agent=None), sid="s2")
    found = mac.finding("/k/Billing|s2")
    assert (found["by"], found["found"], found["stands"]) == (
        "You sent it back before it landed.", "You wrote: “Two things in one.”", "fail")
    mac.land(judged(RULE, "fail", "See src/rates.py.", overturned="pass"), sid="s3")
    assert mac.finding("/k/Billing|s3")["found"] == (
        "What you wrote is in technical words. It stands under Technical details.")


def test_how_it_stood_before(mac):
    mac.land(judged(RULE, "na"), judged(RULE, "fail", "Two jobs."), judged(RULE))
    found = mac.finding()
    assert found["before"] == (
        "It was inspected 2 times before this: not applicable, then fail.")
    assert found["stands"] == "pass" and mac.landing()["counts"] == ["1 pass"]
    assert {"name": "before, fail", "value": "Two jobs."} in found["technical"]
    mac.land(judged(RULE), judged(RULE), sid="s2")
    assert mac.finding("/k/Billing|s2")["before"] == (
        "It was inspected once more since: pass before.")


def test_what_is_technical_of_a_finding(mac):
    mac.land(cited(RULE))
    named = {one["name"]: one["value"] for one in mac.finding()["technical"]}
    assert named == {
        "house rule": RULE, "inspected by": f"{AGENT['agent']} on {AGENT['model']}",
        "what it cites": "src/rates.py 12-40\ntest tests/test_rates.py::test_reads",
        "what was written": "src/rates.py 12 reads them, and tests/test_rates.py holds it."}


# -- a finding sent back, over the host's own routes ---------------------------------------------------


def test_the_sheet_and_what_comes_of_a_yes(mac):
    mac.land(judged(RULE))
    key = mac.finding()["back"]
    asked = mac.confirm(key, "It has two.")
    assert (asked["title"], asked["place"], asked["run"]) == (
        "Send “Each part has one job” back?", "In Billing", "Send it back")
    assert asked["sentence"] == (
        "A follow-up with your note goes first on Billing’s line. The work that landed stays as it "
        "is. It makes things stricter, so it needs no passkey.")
    assert [one["name"] for one in asked["technical"]] == ["Command", "Folder", "Runs as"]
    done = mac.act(key, asked["nonce"])
    assert (done["headline"], done["why"], done["over"]) == ("Sent back", None, "Billing")
    assert done["line"].startswith(
        "Its follow-up stands first on the project’s line, with your note. It took ")
    assert mac.runner.calls[0][0] == ("invariant", "guidelines", "verdicts", "overturn", "s1", RULE,
                                      "--note", "It has two.")


@pytest.mark.parametrize("output, why", [
    ("invariant: parts.one-job on that landing is overturned already: IDEA_9",
     "It was sent back already, and its follow-up is not done yet. Nothing was done."),
    ("invariant: the disk is full", "It could not be done. The output says why.")])
def test_a_yes_that_came_to_nothing(mac, output, why):
    mac.land(judged(RULE))
    key = mac.finding()["back"]
    mac.runner.status, mac.runner.output = 1, output
    job = mac.act(key, mac.confirm(key, "It has two.")["nonce"])
    assert (job["headline"], job["ok"], job["why"]) == (
        "It was not sent back", False, f"{why} The command ended with the number 1.")
    assert job["line"].startswith("You can try again, or look at it on the Mac. It stopped after ")


def test_one_whose_rule_is_gone_is_asked_about_without_an_id(mac):
    mac.land(judged("gone.rule"))
    asked = mac.confirm(mac.finding()["back"], "It has two.")
    assert asked["title"] == "Send this finding back?"


def test_one_that_was_sent_back_on_another_device_meanwhile(mac):
    mac.land(judged(RULE))
    key = mac.finding()["back"]
    nonce = mac.confirm(key, "It has two.")["nonce"]
    mac.sent_back(RULE)
    said = "It was sent back already, and its follow-up is not done yet."
    asked = mac.confirm(key, "It has two.")
    assert (asked["sentence"], asked["refused"]) == ("Nothing was done.", said)
    assert mac.act(key, nonce, 409) == f"{said} Nothing was done."
    assert mac.runner.calls == []


def test_something_private_in_the_note_gets_no_yes_and_is_nowhere(mac):
    mac.land(judged(RULE))
    asked = mac.confirm(mac.finding()["back"], f"It is {SECRET}.")
    assert (asked["nonce"], asked["run"]) == (None, None)
    assert asked["refused"] == "Something private is in your note. Write it without."
    assert SECRET not in json.dumps(asked) and not (mac.home / AUDIT_FILE).exists()
    assert not any(SECRET in file.read_text("utf-8") for file in mac.folder.rglob("*")
                   if file.is_file())


@pytest.mark.parametrize("meanwhile", ["a fail", "a line that is torn", "out of the days"])
def test_one_that_stands_otherwise_by_now(mac, meanwhile):
    mac.land(judged(RULE))
    key = mac.finding()["back"]
    if meanwhile == "a fail":
        mac.land(judged(RULE), judged(RULE, "fail"), ago=HOUR)
    elif meanwhile == "a line that is torn":
        mac.torn_line()
    else:
        mac.land(judged(RULE), ago=40 * DAY)
    asked = mac.confirm(key, "It has two.")
    assert asked["nonce"] is None
    assert asked["refused"] == "It cannot be done as things stand now."


# -- the words --------------------------------------------------------------------------------------------


def _said(value):
    """Every text a person reads of an answer: all but the ids, and what is technical."""
    if isinstance(value, list):
        return [text for one in value for text in _said(one)]
    if isinstance(value, dict):
        return [text for key, one in value.items() for text in _said(one)
                if key not in ("landing", "project", "rule", "back", "technical", "id", "stands",
                               "key", "nonce", "output", "state")]
    return [value] if isinstance(value, str) else []


def test_no_answer_holds_an_id_an_agent_or_an_old_word_outside_the_technical(tmp_path):
    whole = record(tmp_path)
    said = [text for part in whole.values() for text in _said(list(part.values()))]
    assert len(said) > 100
    assert [text for text in said if not plain(text)] == []
    assert old_words(said) == []
    assert not any(word in text for text in said for word in (*AGENT.values(), COMMIT, *TITLES))


def test_the_source_has_none_of_the_old_words():
    assert old_words(in_the_source_of(inspections)) == []


def test_todays_page_keeps_its_own_words_on_its_sheet(mac):
    from invariant.oracle import webactions

    derived = reviewactions.derive(mac.reader, mac.document(), _key(mac), "It has two.")
    given = (derived.name, derived.facts, derived.argv, derived.cwd)
    assert webactions.TODAY.sent_back is panel.overturn_confirm_words
    assert webactions.TODAY.sent_back(*given, now=NOW)["title"] == (
        "Overturn the verdict on Each part has one job?")
    sheet = stepwords.WORDING.sent_back(*given, now=NOW)
    assert old_words([sheet["title"], sheet["sentence"], sheet["button"], sheet["place"]]) == []


def _key(mac):
    mac.land(judged(RULE))
    return mac.finding()["back"]


# -- what the reader gains -----------------------------------------------------------------------------------


def test_a_done_follow_up_and_another_landings_count_for_nothing(mac):
    mac.land(judged(RULE))
    mac.sent_back(RULE, state=DONE)
    mac.sent_back(RULE, sid="s2", commit="b" * 40)
    (found,) = mac.reader.verdicts(mac.document(), "/k/Billing|s1")
    assert found["followed"] is False
    mac.torn_line()
    os.utime(mac.folder / "Billing.json", (NOW + 99, NOW + 99))
    (found,) = mac.reader.verdicts(mac.document(), "/k/Billing|s1")
    assert found["followed"] is None and found["title"] == "Each part has one job"


def test_the_list_is_cheap_to_read_again(mac, monkeypatch):
    """It is read with every look at the first screen."""
    mac.land(judged(RULE), records=[excepted(RULE)])
    mac.sent_back(RULE)
    mac.list()
    opened = []
    monkeypatch.setattr(reviews, "_read_json", opened.append)
    monkeypatch.setattr(reviews, "read_queue", opened.append)
    mac.list()
    _counts(mac)
    assert opened == []


# -- what the app's tests read --------------------------------------------------------------------------------


def test_the_recorded_answers_are_the_engines(tmp_path):
    again = ("the inspections' answers have changed. Record them again: "
             "PYTHONPATH=src:tests python -m inspections_page")
    kept = json.loads(TARGET.read_text(encoding="utf-8"))
    for part, answers in record(tmp_path).items():
        assert set(kept[part]) == set(answers), again
        for name, answer in answers.items():
            assert kept[part][name] == answer, f"{part} {name}: {again}"
