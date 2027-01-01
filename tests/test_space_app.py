"""How much is free, on the app's first screen, its lines and its sheets (ADR-051 D8, D9;
boards 38, 42 and 43)."""

from __future__ import annotations

import json

import pytest
import settings_recorded
from test_oracle_reads import BILLING, Machine, billing, entry, idle, offer, row, start

from invariant.core.plainwords import plain
from invariant.core.space import GB, Limits, Space
from invariant.oracle import linehalts, linescreens, slots, stopsheet
from invariant.oracle.adding import ITSELF
from invariant.oracle.contract.shared import Opens
from invariant.oracle.hostcards import HostCards, Unheard

ROOM = "Make room on the Mac: delete what you no longer need there."


def free(gb: float | None, **limits) -> Space:
    return Space(None if gb is None else int(gb * GB), Limits(**limits))


def host(unheard=Unheard) -> slots.Contribution:
    return HostCards(dict, watched=lambda: True, unheard=unheard).contribution()


#: A count that leads to the settings is there only with them.
SETTINGS = slots.Contribution("oracle-settings", screens=("settings",))


def front(machine: Machine, unheard=Unheard):
    return linescreens.front(machine.read(), [host(unheard), linescreens.contribution(), SETTINGS])


class TestTheRow:
    @pytest.mark.parametrize("gb, says, under", [
        (137, "137 GB free on the Mac", "You are told under 100 GB."),
        (86, "86 GB free on the Mac", "Under 50 GB no new task starts by itself."),
        (44, "44 GB free on the Mac", "New tasks wait until 50 GB are free."),
        (14, "14 GB free on the Mac", "New tasks wait until 50 GB are free, test runs until 20."),
        (None, "The space on the Mac cannot be read now", None)])
    def test_how_much_is_free_and_what_it_means(self, gb, says, under):
        first = front(billing([entry("Q1")], space=free(gb))).counts[0]
        assert (first.id, first.says, first.under) == ("space", says, under)
        assert first.opens == Opens("screen", "settings", {"key": "storage.warn_below"})

    def test_it_names_the_users_own_limits(self):
        first = front(billing(space=free(137, warn_below=130))).counts[0]
        assert first.under == "You are told under 130 GB."

    def test_it_is_the_first_of_the_counts(self):
        found = front(billing([entry("Q1")], usage={"weekly": 40.0}, space=free(300)),
                      lambda: Unheard(none=True)).counts
        assert [one.id for one in found][:2] == ["space", "alerts"]

    def test_where_nobody_asked_there_is_none(self):
        assert all(one.id != "space" for one in front(billing([entry("Q1")])).counts)


class TestTheCard:
    @pytest.mark.parametrize("gb, says, still", [
        (86, "86 GB are free on the Mac.", "Under 50 GB no new task starts by itself."),
        (44, "Only 44 GB are free on the Mac.", ("No new task starts by itself until 50 GB are free "
                                                 "again. What is under way goes on.")),
        (14, "Only 14 GB are free on the Mac.", (
            "No new task starts by itself until 50 GB are free again. What is under way goes on. Test "
            "runs and builds wait until 20 GB are free."))])
    def test_what_each_says(self, gb, says, still):
        (card,) = front(billing([entry("Q1")], space=free(gb))).waits
        assert (card.kind, card.says, card.still, card.where) == ("space", says, still, ROOM)
        assert (card.project, card.action, card.since) == (None, None, None)
        assert plain(card.says) and plain(card.still) and plain(card.where)

    @pytest.mark.parametrize("gb", [100, 137, None])
    def test_with_room_or_nobody_knowing_there_is_none(self, gb):
        found = front(billing([entry("Q1")], space=free(gb)))
        assert found.waits == () and found.nothing is not None

    def test_it_says_of_nothing_that_oracle_clears_it_away(self):
        for gb in (137, 86, 44, 14):
            found = front(billing([entry("Q1")], idle=idle(limit="space"), space=free(gb)))
            said = str(found).casefold()
            assert not any(word in said for word in ("clears", "removes", "removed", "clean-up"))

    def test_it_stands_after_what_holds_a_line_and_before_what_is_cut_off(self):
        machine = billing([entry("Q1"), entry("Q3", unmet=[("Q9", "never")])],
                          idle=idle(failed=2), offered=[offer("start", "Q1")], space=free(44))
        assert [card.kind for card in front(machine).waits][:2] == ["not_started", "space"]
        assert slots.PLACES["space"].rank < slots.PLACES["never"].rank and not slots.PLACES["space"].folds


class TestTheLines:
    def shown(self, **more):
        machine = billing([entry("Q1"), entry("Q2")], idle=idle(limit="space"),
                          offered=[offer("start", "Q1")], **more)
        return linescreens.project(machine.read(), BILLING, [host(), linescreens.contribution()])

    def test_the_sentence_where_nothing_is_under_way(self):
        found = self.shown(space=free(44))
        assert found.line.says == "The next task waits until there is space"
        assert found.asked == ("Nothing starts here by itself until 50 GB are free on the Mac. Now it is "
                               "44. Make room there, or start the next task yourself.")

    @pytest.mark.parametrize("gb", [50, 86, None])
    def test_with_room_it_is_not_said(self, gb):
        assert "space" not in self.shown(space=free(gb)).line.says

    def test_with_a_task_under_way_nobody_is_told_to_start_another(self):
        """The chain offers no start then, so none is spoken of."""
        machine = billing([entry("Q1", session="s1", state="started"), entry("Q2")], [start()], [row()],
                          space=free(44))
        found = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
        assert found.line.says == "Under way"
        assert found.asked == ("Nothing starts here by itself until 50 GB are free on the Mac. Now it is "
                               "44. Make room there.")

    @pytest.mark.parametrize("more, says", [
        ({"paused": {"reason": "x"}}, "Paused"),
        ({"hold": {"entry": "Q9", "entries": ["Q8", "Q9"]}}, "Held by tasks that wait in a circle"),
        ({"idle": idle(failed=2)}, "Nothing under way, your call"),
        ({"loosened": ["storage.starts_from"]}, "Your call: a setting on this Mac was loosened"),
        ({"idle": idle(limit="unallowed")}, "Your call: a setting on this Mac was loosened"),
        ({"usage": {"hold": "unchecked"}}, "Your call: your settings cannot be checked"),
        ({"usage": {"hold": "unknown"}}, "The next task waits until there is space"),
        ({"usage": {"hold": "over"}}, "The next task waits until there is space")])
    def test_what_stands_before_it_and_behind_it(self, more, says):
        machine = billing([entry("Q1")], space=free(44), **more)
        shown = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
        assert shown.line.says == says

    @pytest.mark.parametrize("entries, more", [
        ([entry("Q1", by_hand=True), entry("Q2", by_hand=True)], {}),
        ([entry("Q1", by_hand=True, mode="propose"), entry("Q2", by_hand=True)], {}),
        ([entry("Q1", by_hand=True, unmet=[("Q9", "pending")])], {})],
        ids=["all", "behind a suggestion", "it waits for another too"])
    def test_a_line_that_starts_nothing_by_itself_waits_for_no_space(self, entries, more):
        """Only the user starts its next task, and that start is not held."""
        def shown(gb):
            return linescreens.project(billing(entries, space=free(gb), **more).read(), BILLING,
                                       [linescreens.contribution()])

        short, roomy = shown(44), shown(300)
        assert (short.line.says, short.line.tone, short.asked) == (
            roomy.line.says, roomy.line.tone, roomy.asked) == (
            "Nothing under way", "plain", "No calls for you here.")
        assert [one.says for one in short.line.next] == [one.says for one in roomy.line.next]

    def test_a_line_says_it_where_the_next_one_starts_by_itself(self):
        """What came from the backlog starts by a setting of its own."""
        found = billing([entry("Q1", by_hand=True), entry("Q2")], idle=idle("Q2", limit="space"),
                        space=free(44)).read()
        shown = linescreens.project(found, BILLING, [linescreens.contribution()])
        assert shown.line.says == "The next task waits until there is space"

    def test_a_line_with_nothing_to_start_says_nothing_of_it(self):
        shown = linescreens.project(billing(space=free(44)).read(), BILLING, [])
        assert "space" not in shown.line.says


#: What a sheet says of the free space: the next task's where it waits for nothing else, and any other's.
PROMISE = "It starts by itself once 50 GB are free on the Mac. Now it is {free}."
NOTHING = "Nothing starts by itself until 50 GB are free on the Mac. Now it is {free}."
UNDER_WAY = {"current": [start()], "rows": [row()]}
TURN = "It waits for its turn."


def _held(limit: str, gb, **more) -> dict:
    """An idle line that ``limit`` holds: the chain asks for the space first, and says then
    only whether that is all."""
    return idle(limit="space", sole=False) if gb is not None and gb < 50 else idle(limit=limit, **more)


def _next(gb, **more) -> Machine:
    short = gb is not None and gb < 50
    return billing([entry("Q1")], idle=idle(limit="space" if short else None, sole=short),
                   offered=[offer("start", "Q1")], space=free(gb), **more)


def _behind(gb, *others, **more) -> Machine:
    return billing([entry("Q1", session="s1", state="started"), *others], space=free(gb), **UNDER_WAY, **more)


#: Every way a stop can stand: the machine for so much free space, the stop, what its sheet says before it
#: speaks of the space, and what it says in that sentence's place with room. ``None``: it never speaks of it.
STATES = {
    "running": (lambda gb: _behind(gb, entry("Q2")), "Q1",
                ("It is under way in its own conversation on the Mac.",),
                "The next task starts by itself when it is done."),
    "next, behind one under way": (lambda gb: _behind(gb, entry("Q2")), "Q2", (TURN,),
                                   "It starts when its turn comes."),
    "next": (_next, "Q1", None, None),
    "next, and the chain has not looked yet": (
        lambda gb: billing([entry("Q1")], space=free(gb)), "Q1", (TURN,), None),
    "next, and nobody knows whether a conversation is open": (
        lambda gb: _next(gb, windows=None), "Q1", None, None),
    "second": (lambda gb: billing([entry("Q1"), entry("Q2")], idle=idle(
        limit="space" if gb is not None and gb < 50 else None, sole=True), space=free(gb)), "Q2",
        (TURN,), None),
    "waits for another": (
        lambda gb: billing([entry("Q1"), entry("Q2", unmet=[("Q1", "pending")])], space=free(gb)), "Q2",
        ("It waits for “Import the invoices”.",),
        "It starts by itself once it has landed and its turn comes."),
    "held by an open conversation": (
        lambda gb: billing([entry("Q1")], idle=idle(window={"name": "x"}), windows=1, space=free(gb)), "Q1",
        ("A conversation is open in Billing, and only one task may be under way at a time.",),
        "Once it is closed, this task starts by itself after ten minutes."),
    "a fold": (
        lambda gb: billing([entry("Q1"), *(entry(f"Q{n}", unmet=[("Q1", "pending")]) for n in (2, 3))],
                           space=free(gb)), "behind:Q1:Q2",
        ("They wait for “Import the invoices”.",),
        "They start by themselves, one after another, once it has landed."),
    "outside the service hours": (
        lambda gb: billing([entry("Q1")], idle=_held("hours", gb), space=free(gb)), "Q1", (TURN,),
        "Work starts here only in the service hours you set."),
    "the day's starts used up": (
        lambda gb: billing([entry("Q1")], idle=_held("daily_cap", gb), space=free(gb)), "Q1", (TURN,),
        "This project has had its starts for today."),
    "as many elsewhere as allowed": (
        lambda gb: billing([entry("Q1")], idle=_held("machine_cap", gb), space=free(gb)), "Q1", (TURN,),
        "As many tasks are under way on the Mac as you allow."),
    "the budget used up": (lambda gb: _next(gb, usage={"hold": "over"}), "Q1", (TURN,), (
        "The budget you set for the week is used up. Nothing starts by itself until less of it is used, "
        "and once it cannot be read any more, Oracle asks you.")),
    "the budget not read": (lambda gb: _next(gb, usage={"hold": "unknown"}), "Q1", (TURN,), (
        "This week’s budget cannot be read, so nothing starts by itself until it can, or until you let it "
        "go ahead.")),
    "next, and only the user starts it": (
        lambda gb: billing([entry("Q1", by_hand=True)], space=free(gb)), "Q1", (TURN,), None),
    "a batch with nothing under way": (
        lambda gb: billing([entry("Q1")], space=free(gb), beside={
            "next": "Q1", "limit": "space" if gb is not None and gb < 50 else None, "withheld": None,
            "stopped": False, "failed": 0, "winding": False, "by_hand": False}), "Q1", (TURN,), None),
}
#: The states in which something else is said whatever is free, as with room.
SILENT = {
    "paused": lambda gb: _next(gb, paused={"reason": "x"}),
    "a setting was loosened": lambda gb: _next(gb, loosened=["storage.starts_from"]),
    "the settings cannot be checked": lambda gb: _next(gb, usage={"hold": "unchecked"}),
    "starts that did not come up": lambda gb: billing(
        [entry("Q1")], idle=idle(failed=2), space=free(gb)),
    "a circle": lambda gb: _next(gb, hold={"entry": "Q9", "entries": ["Q8", "Q9"]}),
    "a suggestion": lambda gb: billing([entry("Q1", mode="propose")], space=free(gb)),
}
FREE = [300, 86, 50, 44, 14, None]


class TestWhatASheetPromises:
    """That a task starts by itself is said only where it is true, whatever a stop is and however much
    is free (board 43)."""

    def sheet(self, machine, key="Q1"):
        return stopsheet.sheet(machine.read(), f"{BILLING}|stop:{key}", lambda subject: ())

    @pytest.mark.parametrize("gb", FREE)
    @pytest.mark.parametrize("name", STATES)
    def test_each_state_with_each_space(self, name, gb):
        make, key, first, otherwise = STATES[name]
        machine = make(gb)
        found = self.sheet(machine, key)
        assert found is not None and found.key.endswith(key)
        short = gb is not None and gb < 50
        first = first or (TURN,)
        if name == "next" and short:
            assert found.means == (TURN, PROMISE.format(free=gb))
            assert found.stands == "Next to depart, once there is space."
        elif short:
            assert found.means == (*first, NOTHING.format(free=gb))
            assert "once there is space" not in found.stands
        else:
            assert "GB" not in " ".join(found.means) and "space" not in found.stands
            assert otherwise is None or found.means[-1] == otherwise
        assert all(plain(one) for one in (*found.means, found.stands))

    @pytest.mark.parametrize("gb", FREE)
    @pytest.mark.parametrize("name", SILENT)
    def test_where_something_else_is_said_first_the_space_changes_nothing(self, name, gb):
        found, roomy = self.sheet(SILENT[name](gb)), self.sheet(SILENT[name](300))
        assert (found.means, found.stands) == (roomy.means, roomy.stands)
        assert "GB" not in str(found.means)

    @pytest.mark.parametrize("name", [one for one in STATES if one not in (
        "running", "next, behind one under way", "second", "waits for another", "a fold",
        "next, and only the user starts it")])
    def test_where_more_than_the_space_holds_it_the_line_makes_no_promise_either(self, name):
        stands = self.sheet(STATES[name][0](44), STATES[name][1]).stands
        assert ("once there is space" in stands) == (name == "next")
        assert name.startswith(("next", "held")) or "not before there is space" in stands

    @pytest.mark.parametrize("gb", FREE)
    @pytest.mark.parametrize("entries", [[], [entry("Q1")]], ids=["an empty line", "one before it"])
    def test_a_task_that_is_added_is_promised_nothing(self, entries, gb):
        """The chain has not looked at the line with it, so nobody knows what else holds it."""
        reads = billing(entries, space=free(gb)).read()
        said = linehalts.comes(reads.projects[0], reads.usage, ITSELF)
        assert said == (NOTHING.format(free=gb) if gb is not None and gb < 50 else ITSELF)

    def test_the_next_task_can_still_be_started_by_hand(self):
        assert "Start it now" in [one.words for one in self.sheet(_next(44)).actions]


class TestTheNumber:
    """Every sentence of a screen has the number of the same read."""

    HELD = ("only 47 GB are free on this machine, and nothing starts or is proposed on its own until 50 are "
            "(storage.starts_from); a start by hand still runs")

    def held_by(self, gb, **more) -> tuple[str, list[str]]:
        reads = billing([entry("Q1")], space=free(gb) if gb != "nobody" else None, **more).read()
        found = linescreens.project(reads, BILLING, [linescreens.contribution()])
        return found.asked, [one.value for one in found.technical if one.name == "What holds it"]

    @pytest.mark.parametrize("more", [
        {"idle": idle(limit="space", withheld=HELD)},
        {"beside": {"next": "Q1", "limit": "space", "withheld": HELD, "stopped": False, "failed": 0,
                    "winding": False, "by_hand": False}}], ids=["an idle line", "side by side"])
    def test_what_holds_it_is_said_with_the_number_of_now(self, more):
        asked, (held,) = self.held_by(44, **more)
        assert "Now it is 44." in asked and held == self.HELD.replace("47", "44")
        assert self.held_by(60, **more)[1] == [], "there is room by now, so nothing of it holds"
        assert self.held_by("nobody", **more)[1] == [self.HELD], "nobody asked, so it stands as it was said"

    def test_what_another_limit_says_stays_as_it_is(self):
        more = {"idle": idle(limit="hours", withheld="outside oracle.chain.hours")}
        assert self.held_by(86, **more)[1] == ["outside oracle.chain.hours"]


class TestTheSettings:
    """A limit that would cross another is refused where it is typed, in the screen's words."""

    @pytest.mark.parametrize("key, typed, says", [
        ("starts_from", "120", ("This may not be more than “Tell me when less is free than”, which is "
                                "100 GB. Raise that one first.")),
        ("runs_from", "60", ("This may not be more than “New tasks need this much space”, which is "
                             "50 GB. Raise that one first.")),
        ("warn_below", "40", ("This may not be less than “New tasks need this much space”, which is "
                              "50 GB. Lower that one first."))])
    def test_the_other_one_is_named_with_what_to_do_first(self, tmp_path, monkeypatch, key, typed, says):
        page = settings_recorded._page(tmp_path, monkeypatch)
        planned = page.plan(f"storage.{key}", typed, False, project=settings_recorded.key_of("Billing"))
        assert (planned.refused, planned.turn) == (says, None)
        assert plain(planned.refused)


def test_the_count_says_what_stands_under_it():
    from invariant.oracle.contract.core import to_json
    from invariant.oracle.contract.shared import Count

    assert json.loads(json.dumps(to_json(Count("a", "b", None)))) == {
        "id": "a", "says": "b", "opens": None, "under": None}
