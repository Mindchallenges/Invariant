"""The week's budget for the app (ADR-045 I26B, board 27): every case and every sentence of
its page, held to the chain's own read of a made-up reading."""

from __future__ import annotations

import datetime
import json

import pytest
from app_words import in_the_source_of, old_words
from budget_recorded import (
    DAY,
    HOUR,
    MINUTE,
    NOW,
    OLD,
    STATES,
    TARGET,
    mac,
    reading,
    record,
)
from test_oracle_reads import Machine, billing

from invariant.core.plainwords import plain
from invariant.oracle import (
    budget,
    linecards,
    linescreens,
    linewords,
    settings,
    slots,
    usage,
)
from invariant.oracle.contract.budget import Budget, Goes, Hours
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import read, schema_of, to_json
from invariant.oracle.contract.shared import Action, Opens

ASKS = Action("greenlight", "Go ahead without it", "oracle|chain:greenlight", None, None)
AGAIN = "It is read again when a conversation is used on the Mac."
HERE = "This is your call."


def room(stops: str) -> str:
    return (f"No calls for you. Nothing waits for this budget while it can be read and less than "
            f"{stops} is used. Once it cannot be read, Oracle asks you.")


def used_up(stops: str) -> str:
    return (f"No calls for you. No task starts by itself until less than {stops} is used. Once "
            "this cannot be read any more, Oracle asks you.")


def shown(*args, at: float = NOW, **more) -> Budget:
    machine = mac(*args, **more)
    machine.at = at
    found = budget.budget(machine.read())
    check(to_json(found), schema_of(Budget))
    return found


class TestTheFourCases:
    def test_there_is_room(self):
        found = shown(reading())
        assert (found.stands, found.says) == ("normal", room("80 %"))
        assert (found.used, found.share, found.limit, found.stops) == (62.0, "62 %", 80.0, "80 %")
        assert (found.goes, found.last, found.line, found.action, found.then) == (None,) * 5
        assert found.read == NOW - 4 * MINUTE

    def test_used_up_to_the_limit(self):
        found = shown(reading(83.0))
        assert (found.stands, found.says) == ("reached", used_up("80 %"))
        assert (found.used, found.share, found.stops) == (83.0, "83 %", "80 %")
        assert found.goes == Goes("The tasks under way go on.",
                                  "What you start by hand still starts.")
        assert (found.last, found.action, found.then) == (None,) * 3

    def test_it_cannot_be_read(self):
        found = shown(OLD)
        assert (found.stands, found.says) == (
            "unread", (f"{HERE} How much is used cannot be read, so nothing starts by itself until "
                       "it can, or until you say go ahead."))
        assert (found.used, found.share, found.read, found.reads, found.goes) == (None,) * 5
        assert (found.action, found.then) == (ASKS, "It counts until the next reading.")

    def test_go_ahead_was_said_and_nothing_was_read_since(self):
        """It is asked for once: after it the button is gone, though nothing can be read."""
        found = shown(OLD, given=MINUTE)
        assert (found.stands, found.says) == (
            "ahead", ("No calls for you. You let the lines go ahead without this budget, until it "
                      "is read again."))
        assert found.last == f"It was last 62 %, 3 hours ago. {AGAIN}"
        assert (found.used, found.share, found.read, found.reads, found.goes) == (None,) * 5
        assert (found.action, found.then) == (None, None)

    @pytest.mark.parametrize("weekly, stands", [(62.0, "normal"), (83.0, "reached")])
    def test_a_reading_after_it_ends_it(self, weekly, stands):
        assert shown(reading(weekly), given=HOUR).stands == stands

    def test_one_that_names_no_week_asks_again(self):
        assert shown(reading(None), given=HOUR).stands == "unread"

    @pytest.mark.parametrize("weekly, stands, share", [
        (0.0, "normal", "0 %"), (79.6, "normal", "79 %"), (80.0, "reached", "80 %"),
        (100.0, "reached", "100 %"), (104.0, "reached", "104 %")])
    def test_a_share_is_cut_and_never_rounded_up(self, weekly, stands, share):
        found = shown(reading(weekly))
        assert (found.stands, found.used, found.share) == (stands, weekly, share)

    @pytest.mark.parametrize("cap, stops", [(100.0, "100 %"), (82.5, "82.5 %"), (95, "95 %")])
    def test_a_limit_is_said_as_it_is_set(self, cap, stops):
        found = shown(reading(), cap=cap)
        assert (found.limit, found.stops) == (cap, stops)
        assert found.says == room(stops)
        assert shown(reading(cap), cap=cap).says == used_up(stops)

    @pytest.mark.parametrize("weekly", [0.0, 62.0, 83.0])
    def test_once_it_counts_no_more_oracle_asks_whatever_the_share(self, weekly):
        """So neither of the two sentences above may promise more than the reading does."""
        assert shown(reading(weekly)).says.endswith("Oracle asks you.")
        assert shown(reading(weekly, ago=31 * MINUTE)).action == ASKS

    @pytest.mark.parametrize("weekly, stands, share", [
        (82.0, "normal", "82 %"), (82.46, "normal", "82.4 %"), (82.5, "reached", "82.5 %"),
        (82.6, "reached", "82.6 %"), (104.0, "reached", "104 %")])
    def test_beside_a_limit_with_a_decimal_it_shows_its_own(self, weekly, stands, share):
        """Else "82 %" would stand beside "less than 82.5 %" and be above it."""
        machine = mac(reading(weekly), cap=82.5)
        found = budget.budget(machine.read())
        assert (found.stands, found.share) == (stands, share)
        ((count,), hours) = linecards.counts(machine.read()), found.hours
        assert count.says == f"{share} of this week’s budget used" and hours.share == "12 %"
        assert budget.budget(mac(reading(weekly, ago=3 * HOUR), cap=82.5).read()).last.startswith(
            f"It was last {share}, 3 hours ago.")

    def test_a_figure_is_cut_as_it_is_written(self):
        """4.35 is a hair less than that where it is kept."""
        assert (budget.share(4.35, 82.25), budget.share(29.0, 82.5)) == ("4.35 %", "29 %")

    def test_where_no_limit_is_told_it_is_all_of_it(self):
        assert budget.budget(billing(usage={"weekly": 5.0}).read()).stops == "100 %"


class TestAFileOfSettingsNobodyCanRead:
    """Nobody knows the limit then, and nothing starts at all: no figure stands in for it."""

    @pytest.mark.parametrize("last, given", [
        (reading(), None), (reading(99.0), None), (OLD, None), (OLD, MINUTE), (None, None),
        (reading(None), HOUR)])
    def test_it_says_so_before_all_else_and_names_no_limit(self, last, given):
        found = shown(last, cap=None, given=given)
        assert (found.stands, found.says) == ("unread", settings.UNCHECKED)
        assert (found.stops, found.setting) == ("Not known", None)
        assert (found.used, found.share, found.read, found.reads, found.goes) == (None,) * 5
        assert (found.action, found.then) == (None, None), "going ahead would not start anything"
        assert plain(found.says) and "%" not in found.says + found.stops

    def test_what_was_read_of_the_week_is_still_said(self):
        found = shown(reading(), cap=None)
        assert found.last == f"It was last 62 %, 4 minutes ago. {AGAIN}"
        assert found.begins == "The week starts anew on Saturday, in 3 days."
        assert found.hours.share == "12 %"
        ((count,), machine) = linecards.counts(mac(reading(), cap=None).read()), mac(cap=None)
        assert count.says == "62 % of the week’s budget used, 4 minutes ago"
        assert [one.action for one in machine.read().offers] == []


class TestWhyItCannotBeRead:
    @pytest.mark.parametrize("ago, said", [
        (31 * MINUTE, "31 minutes"), (3 * HOUR, "3 hours"), (3 * DAY, "3 days")])
    def test_the_last_reading_is_too_old(self, ago, said):
        assert shown(reading(ago=ago)).last == f"It was last 62 %, {said} ago. {AGAIN}"

    @pytest.mark.parametrize("begins", [-HOUR, -0.5])
    def test_the_week_has_started_anew_since(self, begins):
        found = shown(reading(ago=3 * DAY, begins=begins))
        assert found.last == ("It was last 62 %, 3 days ago, and the week has started anew since. "
                              + AGAIN)
        assert found.begins is None

    def test_it_had_no_figure_for_the_week(self):
        found = shown(reading(None))
        assert found.last == ("The last reading, 4 minutes ago, did not say how much of the week "
                              f"is used. {AGAIN}")
        assert (found.line, found.action) == (None, ASKS)

    def test_it_was_never_read_on_this_mac(self):
        found = shown(None)
        assert found.last == ("There is no reading of it on this Mac. Set it up there once, and it "
                              "is read whenever a conversation is used:")
        assert found.line == "invariant hooks statusline"
        assert (found.action, found.begins, found.hours) == (ASKS, None, None)

    def test_a_record_nobody_can_read_is_no_reading_either(self, tmp_path):
        """The engine tells the two apart no more, so the sentence is true of both."""
        kept = tmp_path / usage.USAGE_FILE
        kept.parent.mkdir(parents=True)
        for torn in ("{", '{"weekly": 5}'):
            kept.write_text(torn, encoding="utf-8")
            assert usage.read_usage(tmp_path) is None

    def test_and_was_let_go_ahead(self):
        """No reading there is ends it, and it was not read before: so it is not "again"."""
        found = shown(None, given=9 * DAY)
        assert (found.stands, found.action) == ("ahead", None)
        assert found.says.endswith("You let the lines go ahead without this budget, until it is "
                                   "read.")
        assert found.line == "invariant hooks statusline"

    @pytest.mark.parametrize("last", [OLD, None, reading(None)])
    def test_where_its_own_notes_cannot_be_read_nobody_can_say_it_from_here(self, last):
        found = shown(last, torn=True)
        assert (found.stands, found.action, found.then) == (
            "unread", None, "It cannot be let go ahead from here now. Look at it on the Mac.")


def at(day: int, hour: int, minute: int = 0) -> float:
    """A time of the Mac's own calendar in December 2026; ``NOW`` is Wednesday the 16th, noon."""
    return datetime.datetime(2026, 12, day, hour, minute).astimezone().timestamp()


class TestWhenTheWeekStartsAnew:
    @pytest.mark.parametrize("then, said", [
        (at(16, 17), "today, in 5 hours"), (at(16, 12, 20), "today, in 20 minutes"),
        (at(17, 8), "tomorrow, in 20 hours"), (at(17, 23), "tomorrow, in 35 hours"),
        (at(18, 1), "on Friday, in 2 days"), (at(18, 13), "on Friday, in 2 days"),
        (at(19, 9), "on Saturday, in 3 days"), (at(21, 9), "on Monday, in 5 days"),
        (at(23, 9), "on Wednesday, in 7 days")])
    def test_by_the_macs_own_calendar(self, then, said):
        assert shown(reading(begins=then - NOW)).begins == f"The week starts anew {said}."

    @pytest.mark.parametrize("begins", [None, -HOUR, -0.5])
    def test_nothing_where_it_is_not_known_or_past(self, begins):
        """A week that has started anew changes nothing before it is read."""
        found = shown(reading(83.0, begins=begins))
        assert (found.begins, found.stands) == (None, "reached")

    @pytest.mark.parametrize("given", [None, MINUTE])
    def test_it_is_said_too_where_the_share_is_not_known(self, given):
        """Whoever decides whether to go ahead reads how long the week still is."""
        assert shown(OLD, given=given).begins == "The week starts anew on Saturday, in 3 days."


class TestTheRest:
    SAID = "A second limit of your plan. It starts anew in 2 hours. The lines do not wait for it."

    def test_the_last_five_hours(self):
        assert shown(reading()).hours == Hours(12.0, "12 %", self.SAID)
        assert shown(reading(None)).hours == Hours(12.0, "12 %", self.SAID)

    def test_the_lines_do_not_wait_for_them(self):
        found = shown(reading(hours=100.0))
        assert (found.stands, found.hours.share) == ("normal", "100 %")

    def test_when_they_start_anew_is_not_always_known(self):
        assert shown(reading(anew=None)).hours.says == (
            "A second limit of your plan. The lines do not wait for it.")

    @pytest.mark.parametrize("last", [
        reading(hours=None), reading(anew=-1.0), OLD, reading(ago=31 * MINUTE)],
        ids=["not told", "over", "long ago", "too old"])
    def test_they_are_not_there_where_nobody_knows_them_now(self, last):
        assert shown(last).hours is None

    def test_how_long_a_reading_counts_is_the_chains_own_figure(self):
        assert budget.COUNTS_FOR == usage.STALE_SECONDS == 30 * MINUTE
        assert shown(reading(ago=30 * MINUTE)).stands == "normal"
        assert shown(reading(ago=30 * MINUTE)).hours is not None

    def test_what_it_counts_and_how_long_a_reading_does(self):
        found = shown(reading())
        assert found.counts == ("It counts everything on your plan, also what you do outside "
                                "Oracle. How much one project used is not known, so it is not "
                                "shown.")
        assert found.reads == ("A reading counts for half an hour, and a conversation used on the "
                               "Mac brings a new one.")

    def test_it_opens_its_setting(self):
        found = shown(reading())
        assert found.setting == Opens("screen", "settings", {
            "project": "/work/billing/.git", "key": "chain.weekly_usage_max"})
        assert shown(reading(), machine=Machine()).setting is None

    def test_another_hold_on_every_line_is_none_of_this_screens(self):
        found = shown(reading(), machine=billing(loosened=["session.push"]))
        assert found.stands == "normal" and found.says.startswith("No calls for you.")


class TestTheCountOnTheFirstScreen:
    def counts(self, state):
        return [(c.id, c.says, c.opens) for c in linecards.counts(STATES[state]().read())]

    @pytest.mark.parametrize("state", ["room", "reached", "over", "no_project"])
    def test_it_says_the_same_share_and_opens_the_screen(self, state):
        share = budget.budget(STATES[state]().read()).share
        assert self.counts(state) == [("allowance", f"{share} of this week’s budget used",
                                       Opens("screen", "budget", {}))]

    @pytest.mark.parametrize("state, ago", [
        ("stale", "3 hours"), ("torn", "3 hours"), ("ahead", "3 hours"), ("restarted", "3 days")])
    def test_what_is_not_so_any_more_is_said_with_its_age(self, state, ago):
        """The screen says that it cannot be read, and the week may be another by now."""
        ((_, says, _),) = self.counts(state)
        assert says == f"62 % of the week’s budget used, {ago} ago"

    @pytest.mark.parametrize("state", ["never", "no_figure", "ahead_never"])
    def test_without_a_figure_there_is_none(self, state):
        assert self.counts(state) == []

    def test_its_screen_is_the_lines(self):
        assert budget.SCREEN in linescreens.SCREENS
        feature = linescreens.contribution()
        (count,) = slots.counts([feature], STATES["room"]().read())
        assert slots.leads([feature], count.opens)


class TestWhatIsSaid:
    @pytest.mark.parametrize("state", STATES)
    def test_every_sentence_is_plain_and_ends(self, state):
        found = budget.budget(STATES[state]().read())
        texts = [found.says, found.begins, found.last, found.then, found.reads, found.counts,
                 found.goes and found.goes.first, found.goes and found.goes.rest,
                 found.hours and found.hours.says]
        for text in filter(None, texts):
            assert plain(text) and text[-1] in ".:", text

    @pytest.mark.parametrize("module", [budget, linewords])
    def test_none_of_the_old_words(self, module):
        assert old_words(in_the_source_of(module)) == []


def test_the_recorded_answers_are_the_engines():
    kept = json.loads(TARGET.read_text(encoding="utf-8"))
    assert kept == record(), ("the budget's answers have changed. Record them again: "
                              "PYTHONPATH=src:tests python -m budget_recorded")
    for answer in kept.values():
        assert to_json(read(Budget, answer)) == answer
