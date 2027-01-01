"""ADR-045 I26C: a task is put on a line from the app. Every state of the sheet's three
tables, over the real turns, runs and signing desk (``adding_page``); each sentence is held
as ``interfaces/oracle-app/new-task`` has it."""

from __future__ import annotations

import json
from typing import ClassVar

import pytest
from adding_page import (
    BILLING,
    LINE,
    TITLE,
    UNREAD,
    WEBSITE,
    WORDS,
    Page,
    Slow,
    Works,
    entry,
)
from adding_recorded import TARGET, record
from app_words import in_the_source_of, old_words
from settings_page import a_signer
from test_oracle_reads import idle

from invariant.core.space import GB, Space
from invariant.oracle import adding
from invariant.oracle.contract.adding import ROUTES, AfterTask
from invariant.oracle.reads import stop_key
from invariant.oracle.routes import Refused
from invariant.oracle.signedruns import KEPT, SIGN_SECONDS

#: Pieces of its words, the name it goes by first.
NAMES = [TITLE, "never got it", "The address", "in the notes"]
ALWAYS = "This model always needs your passkey."
BIGGER = "It is bigger than the project’s own, so it needs your passkey."
FEWER = "This route has fewer checkpoints than the project’s own, so it needs your passkey."
BOTH = ("The route has fewer checkpoints and the model or the effort is bigger than the "
        "project’s own, so it needs your passkey.")
WARNS = "Nothing checks the work before it lands."


@pytest.fixture
def make(tmp_path):
    key = a_signer()

    def one(*line, **more) -> Page:
        return Page(tmp_path / "oracle", key, line=line or LINE, **more)

    return one


@pytest.fixture
def page(make):
    return make()


def many(n: int) -> list[dict]:
    return [entry(f"Q{at}", ref=f"BUG_{at + 20}") for at in range(1, n + 1)]


def sentence(answer) -> tuple[int, str]:
    assert isinstance(answer, Refused), answer
    return answer.status, answer.sentence


class TestWhatItCanBe:
    def test_the_sheet_says_what_is_asked_and_what_a_project_has(self, page):
        shown = page.show()
        assert shown.says == (
            "Say what should be done. The rest is filled in as Billing usually has it, and you can "
            "change it. Nothing goes on the line until you put it there.")
        assert (shown.project, shown.unread, shown.most) == (BILLING, None, 2000)
        assert [(p.key, p.name, p.tint, p.unread) for p in shown.projects] == [
            (BILLING, "Billing", 0, None), (WEBSITE, "Website", 1, None)]

    def test_the_routes(self, page):
        route = page.show().route
        assert route.says == ("Billing’s tasks take the route “A new feature”. One with fewer "
                              "checkpoints needs your passkey.")
        assert [(p.value, p.says, p.short, p.locked, p.warning, p.more) for p in route.picks][:3] == [
            (None, "As the project has it: A new feature", "a new feature", False, None, None),
            ("spec-first", "A design first", "a design first", True, None, None),
            ("bugfix", "A fix", "a fix", True, None, None)]
        last = route.picks[-1]
        assert (last.value, last.short, last.locked, last.warning) == (
            "none", "a task of the route “No steps at all”", True, WARNS)

    def test_the_models_and_the_efforts(self, page):
        shown = page.show()
        assert shown.model.says == (
            "Billing’s tasks run on Opus. A bigger one spends more of the week’s budget, so it "
            "needs your passkey.")
        assert [(p.value, p.says, p.more, p.short, p.locked) for p in shown.model.picks] == [
            (None, "As the project has it: Opus", None, "Opus", False),
            ("sonnet", "Sonnet", "Smaller and faster.", "Sonnet", False),
            ("fable", "Fable", "Bigger. It spends more of the week’s budget.", "Fable", True)]
        assert shown.effort.says == (
            "Billing’s tasks run at high effort. A higher one spends more of the week’s budget, so "
            "it needs your passkey.")
        assert [(p.value, p.says, p.more, p.short, p.locked) for p in shown.effort.picks] == [
            (None, "As the project has it: High", None, "high effort", False),
            ("low", "Low", None, "low effort", False),
            ("medium", "Medium", None, "medium effort", False),
            ("xhigh", "Extra high", None, "extra high effort", True),
            ("max", "Highest", None, "highest effort", True)]

    def test_a_list_with_nothing_that_asks_says_nothing_of_it(self, make):
        shown = make(works=Works("none", "fable", "max")).show()
        assert shown.route.says == "Billing’s tasks take the route “No steps at all”."
        assert shown.model.says == "Billing’s tasks run on Fable."
        assert shown.effort.says == "Billing’s tasks run at highest effort."

    @pytest.mark.parametrize(("count", "says"), [
        (0, "No task is ahead of it."), (1, "1 task is ahead of it now."),
        (12, "12 tasks are ahead of it now.")])
    def test_how_many_are_before_the_end(self, make, count, says):
        page = make()
        page.entries = [*many(count), entry("Q30", state="done"),
                        entry("Q31", mode="propose", ref="BUG_9")]
        page.reads()
        assert page.show().ahead == says

    def test_a_task_that_only_waits_for_a_tap_is_one(self, make):
        """Where a line starts nothing by itself its first task is offered; and a suggestion that
        was started is under way."""
        page = make(entry("Q1", mode="propose", state="started", session="s1"),
                    entry("Q2", ref="IDEA_2"), more={"proposals": [
                        {"source": "queue", "entry": "Q2", "ref": "IDEA_2", "title": None,
                         "brief": None, "mode": None, "since": None}]})
        shown = page.show()
        assert (shown.next, shown.ahead) == (
            "Next, after the task under way", "2 tasks are ahead of it now.")
        assert [one.title for one in shown.after] == ["Import the invoices", "Send the reminders"]

    @pytest.mark.parametrize(("going", "says"), [
        (0, "Next"), (1, "Next, after the task under way"),
        (2, "Next, after the tasks under way")])
    def test_how_the_first_place_is_called(self, make, going, says):
        line = [entry(f"Q{n}", state="started" if n <= going else "queued") for n in (1, 2, 3)]
        assert make(*line).show().next == says

    def test_which_tasks_it_may_stand_behind(self, make):
        """Those under way and to come; none that is cut off, waits in a circle, is only a
        suggestion, or is over."""
        circle = {"entries": ["Q6", "Q7"], "loop": "", "drop": "", "command": ""}
        page = make(entry("Q1", ref="BUG_1", state="started", session="s1"),
                    entry("Q2", ref="IDEA_2"), entry("Q3", state="done"),
                    entry("Q4", mode="propose"), entry("Q5", unmet=[("IDEA_9", "never")]),
                    entry("Q6", unmet=[("Q7", "pending")]), entry("Q7", unmet=[("Q6", "pending")]),
                    entry("Q8", unmet=[("Q5", "pending")]), more={"loops": [circle]})
        assert page.show().after == (
            AfterTask(stop_key(BILLING, "Q1"), "Import the invoices"),
            AfterTask(stop_key(BILLING, "Q2"), "Send the reminders"))

    def test_another_project_has_its_own(self, make):
        shown = make(website=Works("chore", "sonnet", "low", starts=False)).show(WEBSITE)
        assert (shown.project, shown.after, shown.next, shown.ahead) == (
            WEBSITE, (), "Next", "No task is ahead of it.")
        assert shown.model.picks[0].says == "As the project has it: Sonnet"
        assert shown.says.startswith("Say what should be done. The rest is filled in as Website ")


class TestWhereNothingCanBePut:
    ELSE = "Pick another project, or look at it on the Mac."
    MAC = "Look at it on the Mac."

    def empty(self, shown):
        assert (shown.then, shown.after, shown.ahead) == (None, (), "")
        assert not (*shown.route.picks, *shown.model.picks, *shown.effort.picks)
        return shown.says, shown.unread

    def test_a_line_that_cannot_be_read(self, make):
        says, why = self.empty(make(unread=(BILLING,)).show())
        assert says == ("The line of Billing cannot be read now, so nothing can be put on it. "
                        + self.ELSE)
        assert why == "Its line cannot be read now."

    def test_where_no_other_can_be_read(self, make):
        for page in (make(unread=(BILLING, WEBSITE)), make(unread=(BILLING,), website=UNREAD),
                     make(unread=(BILLING,), count=1)):
            assert self.empty(page.show())[0] == (
                f"The line of Billing cannot be read now, so nothing can be put on it. {self.MAC}")

    def test_what_its_tasks_work_with_cannot_be_read(self, make):
        says, why = self.empty(make(works=UNREAD).show())
        assert says == ("What a task in Billing works with cannot be read now, so nothing can be put "
                        f"on its line. {self.ELSE}")
        assert why == "What its tasks work with cannot be read now."
        assert [p.unread for p in make(works=UNREAD).show().projects] == [why, None]

    def test_what_is_broken_may_be_the_macs_own(self, make, monkeypatch):
        """Each project's own settings read, and no list can be made: none is named then."""
        page = make()

        def torn(root, of):
            raise UNREAD

        monkeypatch.setattr(page.desk, "choices", torn)
        assert self.empty(page.show())[0].endswith(f"on its line. {self.MAC}")
        assert self.empty(page.show(None))[0].endswith(f"on its line. {self.MAC}")
        assert all(one.unread is not None for one in page.show().projects), "none can be picked"

    def test_without_a_project_it_is_the_first_that_can_be_read(self, make):
        assert make().show(None).project == BILLING
        assert make(unread=(BILLING,)).show(None).project == WEBSITE
        assert make(works=UNREAD).show(None).project == WEBSITE
        assert make(unread=(BILLING, WEBSITE)).show(None).project == BILLING

    def test_no_project_is_on_the_list(self, make):
        shown = make(count=0).show(None)
        assert self.empty(shown) == (
            "No project is registered on this Mac, so there is no line to put a task on.", None)
        assert (shown.projects, shown.project) == ((), None)

    def test_a_project_that_is_gone(self, page):
        assert sentence(page.show("/gone")) == (404, "This project is not here any more.")
        assert sentence(page.plan(project="/gone")) == (404, "This project is not here any more.")
        turn = page.plan().turn
        del page.roots[BILLING]
        assert sentence(page.show()) == (404, "This project is not here any more.")
        assert sentence(page.apply(turn)) == (409, "This project is not here any more.")


UNTIL = " Until it starts you can move it or take it off."
THEN = {
    "it starts by itself": (
        {}, "It starts by itself when its turn comes.",
        " Until then you can move it or take it off."),
    "paused": ({"more": {"paused": {"at": "then"}}},
               "Nothing starts here until you resume it.", UNTIL),
    "the budget is unread": (
        {"usage": {"hold": "unknown"}},
        ("This week’s budget cannot be read, so nothing starts by itself until it can, or until "
         "you let it go ahead."), UNTIL),
    "the budget is used up": (
        {"usage": {"hold": "over"}},
        ("The budget you set for the week is used up. Nothing starts by itself until less of it is "
         "used, and once it cannot be read any more, Oracle asks you."), UNTIL),
    "too little is free": (
        {"space": Space(44 * GB)},
        "Nothing starts by itself until 50 GB are free on the Mac. Now it is 44.", UNTIL),
    "a setting was loosened": (
        {"more": {"idle": idle(limit="unallowed")}},
        ("One of your settings on this Mac was loosened, and nobody allowed it. Nothing starts by "
         "itself until you put it back, or sign it at the Mac."), UNTIL),
    "starts failed": (
        {"more": {"idle": idle(failed=2)}},
        "2 tasks did not start, so nothing more starts by itself until you start one.", UNTIL),
    "a circle": (
        {"more": {"hold": {"entries": ["Q2", "Q3"]}}},
        ("Tasks here wait for each other in a circle, and nothing below them starts until one "
         "stops waiting."), UNTIL),
    "started by hand": (
        {"works": Works(starts=False)},
        "Nothing on this line starts by itself: start the task there when you want it.", UNTIL),
    "by hand and paused": (
        {"works": Works(starts=False), "more": {"paused": {"at": "then"}}},
        ("Nothing on this line starts by itself, and it is paused. Resume it, then start the task "
         "there when you want it."), UNTIL),
}


@pytest.mark.parametrize(("machine", "comes", "until"), THEN.values(), ids=THEN)
def test_what_comes_of_it(make, machine, comes, until):
    """Under the button before, and once more after it is on the line, without its last
    sentence."""
    page = make(**machine)
    assert page.show().then == comes + until
    assert page.put().change.holds == comes


class TestThePlan:
    def test_one_that_asks_for_nothing(self, page):
        plan = page.plan()
        assert (plan.refused, plan.title, plan.marks) == (None, TITLE, ())
        assert (plan.where, plan.was, plan.becomes) == (
            "In Billing", "A new feature, Opus, high effort", "A new feature, Opus, high effort")
        assert (plan.locked, plan.says, plan.warning, plan.signing, plan.steps) == (
            False, None, None, None, ())
        assert plan.turn

    @pytest.mark.parametrize(("picked", "says", "warning", "becomes"), [
        ({"model": "fable"}, BIGGER, None, "A new feature, Fable, high effort"),
        ({"effort": "max"}, BIGGER, None, "A new feature, Opus, highest effort"),
        ({"route": "chore"}, FEWER, None, "A small chore, Opus, high effort"),
        ({"route": "none", "model": "sonnet"}, FEWER, WARNS, "No steps at all, Sonnet, high effort"),
        ({"route": "none", "effort": "xhigh"}, BOTH, WARNS,
         "No steps at all, Opus, extra high effort")])
    def test_why_it_asks_for_the_passkey(self, page, picked, says, warning, becomes):
        plan = page.plan(**picked)
        assert (plan.locked, plan.says, plan.warning, plan.becomes) == (True, says, warning, becomes)
        assert (plan.signing.can, plan.signing.why_not) == (True, None)

    def test_a_model_that_always_asks(self, page):
        page.desk.always = ("sonnet", "fable")
        assert page.plan(model="sonnet").says == ALWAYS
        assert page.plan(model="sonnet", route="chore").says == FEWER

    def test_smaller_ones_ask_for_nothing(self, page):
        plan = page.plan(model="sonnet", effort="low")
        assert (plan.locked, plan.becomes) == (False, "A new feature, Sonnet, low effort")

    @pytest.mark.parametrize(("served", "why"), [
        (None, "This page has no secure connection, so it cannot ask for your passkey."),
        ("elsewhere.example",
         "No passkey is registered for this page yet. Make one under “Who can sign”.")])
    def test_no_passkey_can_be_asked_here(self, page, served, why):
        page.served = served
        plan = page.plan(place="after", after="Q2", route="none", model="fable")
        assert (plan.signing.can, plan.signing.why_not) == (False, why)
        assert plan.signing.line == (
            "invariant queue add --brief-file <file with your words> --after Q2 --methodology none "
            "--model fable --project Billing --by <your name>")
        assert sentence(page.apply(plan.turn)) == (409, why)
        assert page.commands == []

    def test_the_line_for_the_mac_asks_for_a_name_only_where_the_command_does(self, page):
        page.served = None
        assert page.plan(effort="max", place="next").signing.line == (
            "invariant queue add --brief-file <file with your words> --next --effort max "
            "--project Billing")

    @pytest.mark.parametrize(("words", "wanted", "says"), [
        ("  \n ", {}, "Say first what should be done."),
        ("x" * 2001, {},
         "These words are too long: 2000 letters is the most. Shorten them."),
        (WORDS, {"place": "after", "after": "Q9"},
         "The task it was to stand behind is not to come any more. Pick another place."),
        (WORDS, {"place": "after"},
         "The task it was to stand behind is not to come any more. Pick another place."),
        *[(WORDS, one, "What was picked cannot be picked any more. Look at the choices again.")
          for one in ({"model": "llama"}, {"effort": "endless"}, {"route": "gone"},
                      {"route": "tdd"})]])
    def test_what_cannot_be_added(self, page, words, wanted, says):
        plan = page.plan(words, **wanted)
        assert (plan.refused, plan.turn, plan.title, plan.marks, plan.becomes) == (
            says, None, None, (), None)
        assert (plan.locked, plan.signing) == (False, None)

    def test_as_many_letters_as_may_be(self, page):
        assert page.plan(" " + "x" * 2000 + "\n").refused is None

    def test_private_words_are_marked_and_come_before_all_else(self, page):
        """The app keeps in its tab what came back without a mark, so none of the other reasons
        may hide that something is private."""
        page.desk.secret = ("ada@example.invalid", "+1 555 0100")
        for words in ("Write to ada@example.invalid.", "ada@example.invalid" + "x" * 2000):
            plan = page.plan(words, model="llama")
            assert plan.refused == (
                "There is something private in these words, such as an address or a key, so they "
                "cannot go on the line: it is kept with the project. Take out what is marked.")
            assert (plan.marks, plan.title, plan.turn) == (("ada@example.invalid",), None, None)

    def test_the_very_same_words_are_on_the_line(self, page):
        assert page.put().change.state == "done"
        says = "This task is on the line already, word for word. Change its words to add another."
        assert page.plan().refused == page.plan(f"  {WORDS}\n").refused == says
        assert page.plan(WORDS + " Today.").refused is None

    def test_a_name_that_another_task_has_gets_a_number(self, page):
        page.put()
        assert page.plan(WORDS + " Today.").title == f"{TITLE} 2"
        page.put(WORDS + " Today.")
        assert page.plan(WORDS + " Tomorrow.").title == f"{TITLE} 3"

    def test_its_name_is_what_the_line_would_call_it(self, page, monkeypatch):
        """It is made where the entry is written; which words give none is asked there."""
        asked = []
        monkeypatch.setattr(page.desk, "called", lambda *of: asked.append(of) or "The invoice")
        assert page.plan().title == "The invoice"
        assert asked == [(page.roots[BILLING], WORDS)]
        assert page.plan(WORDS, model="llama").title is None and len(asked) == 1

    @pytest.mark.parametrize("words", [
        "Send it.\0", "\0", "Send \ud800 it.", "Send it.\udfff" + "x" * 2000])
    def test_a_character_that_is_no_text(self, page, words):
        """No file could hold it, or the command would refuse it after the tap."""
        plan = page.plan(words)
        assert (plan.refused, plan.turn, plan.title, plan.marks) == (
            "There is a character in these words that cannot be sent. Type them again without it.",
            None, None, ())
        page.desk.secret = ("Send",)
        if "Send" in words:
            assert page.plan(words).marks == ("Send",), "private words come first here too"

    def test_a_project_that_cannot_be_read_any_more(self, page):
        turn = page.plan().turn
        page.desk.works[page.roots[BILLING]] = UNREAD
        says = "What a task in Billing works with cannot be read now. Look at it on the Mac."
        assert sentence(page.plan()) == sentence(page.apply(turn)) == (409, says)
        page.unread = (BILLING,)
        page.reads()
        assert sentence(page.plan()) == (
            409, ("The line of Billing cannot be read now, so nothing can be put on it. Look at it "
                  "on the Mac."))

    def test_a_plan_writes_nothing(self, page):
        for wanted in ({}, {"route": "none"}, {"model": "llama"}):
            page.plan(**wanted)
        assert (page.commands, page.audit, page.left(), page.handed) == ([], [], [], [])
        assert not (page.home / "web").exists()
        assert [one["id"] for one in page.entries] == ["Q1", "Q2", "Q3"]


class TestFromTheTapToTheEnd:
    def test_the_command_that_puts_it_there(self, page):
        """The words are in a file and in no argument."""
        page.held = Slow
        turn = page.plan(place="next", model="sonnet", effort="low").turn
        begun = page.apply(turn)
        assert (begun.change.state, begun.change.says, begun.stop, begun.off) == (
            "working", "Writing it down.", None, None)
        (command,), (file,) = page.commands, page.left()
        path = page.home / "web" / "handed" / file
        assert command.argv == (
            "python", "-m", "invariant", "--json", "queue", "add", "--brief-file", str(path),
            "--next", "--model", "sonnet", "--effort", "low", "--project",
            str(page.roots[BILLING]))
        assert path.read_text(encoding="utf-8") == WORDS

    @pytest.mark.parametrize(("place", "after", "flags"), [
        ("end", None, ()), ("next", None, ("--next",)), ("after", "Q2", ("--after", "Q2"))])
    def test_each_place_is_told_in_words(self, page, place, after, flags):
        page.put(place=place, after=after)
        assert page.commands[0].argv[8:-2] == flags

    def test_a_task_named_for_another_place_is_not_sent(self, page):
        page.put(place="next", after="Q2")
        assert "--after" not in page.commands[0].argv

    @pytest.mark.parametrize(("place", "after", "says"), [
        ("end", None, "stands at the end, after 3 others."),
        ("next", None, "comes next, after the task under way."),
        ("after", "Q2", "stands behind “Send the reminders” and waits until that has landed.")])
    def test_where_it_stands(self, page, place, after, says):
        done = page.put(place=place, after=after)
        assert (done.change.state, done.change.says) == ("done", f"“{TITLE}” {says}")
        assert done.change.steps == ()

    @pytest.mark.parametrize(("line", "place", "says"), [
        ([entry("Q1")], "end", "stands at the end, after 1 other."),
        ([entry("Q1", state="done")], "end", "is the only task on the line."),
        ([entry("Q1", state="started"), entry("Q2", state="started")], "next",
         "comes next, after the tasks under way."),
        ([entry("Q1")], "next", "comes next.")])
    def test_where_it_stands_on_other_lines(self, make, line, place, says):
        assert make(*line).put(place=place).change.says == f"“{TITLE}” {says}"

    def test_its_stop_and_what_takes_it_off_again(self, page):
        done = page.put()
        assert done.stop == stop_key(BILLING, "Q4")
        assert (done.off.id, done.off.words, done.off.confirm) == (
            "remove", "Take it off again", f"{BILLING}|chain:remove:Q4")

    def test_the_line_goes_on_after_it(self, page):
        """What is asked again later is said as it is then."""
        turn = page.plan().turn
        page.apply(turn)
        page.entries[-1]["state"] = "started"
        page.reads()
        later = page.added(turn)
        assert (later.change.says, later.change.holds, later.off) == (
            f"“{TITLE}” is under way.", None, None)
        assert later.stop == stop_key(BILLING, "Q4")
        page.entries[-1]["state"] = "done"
        page.reads()
        assert page.added(turn).change.says == f"“{TITLE}” was put on the line."

    @pytest.mark.parametrize(("place", "after"), [("end", None), ("next", None), ("after", "Q2")])
    def test_a_place_it_has_no_more_is_not_claimed(self, page, place, after):
        turn = page.plan(place=place, after=after).turn
        page.apply(turn)
        page.entries = [entry("Q8"), *(one | {"unmet": []} for one in page.entries), entry("Q9")]
        page.reads()
        done = page.added(turn).change
        assert (done.says, done.holds) == (
            f"“{TITLE}” was put on the line.", "It starts by itself when its turn comes.")

    def test_a_line_that_cannot_be_read_after_it(self, page):
        turn = page.plan().turn
        page.apply(turn)
        page.unread = (BILLING,)
        page.reads()
        done = page.added(turn)
        assert (done.change.says, done.change.holds, done.off) == (
            f"“{TITLE}” was put on the line.", None, None)
        assert done.stop == stop_key(BILLING, "Q4")

    def test_settings_that_cannot_be_read_after_it(self, page):
        turn = page.plan().turn
        page.apply(turn)
        page.desk.works[page.roots[BILLING]] = UNREAD
        done = page.added(turn).change
        assert (done.says, done.holds) == (f"“{TITLE}” stands at the end, after 3 others.", None)

    def test_the_line_that_moved_meanwhile_is_no_reason(self, page):
        turn = page.plan(place="next").turn
        page.entries.insert(1, entry("Q7", ref="BUG_9"))
        page.reads()
        assert page.begins(turn).change.says == f"“{TITLE}” comes next, after the task under way."

    def test_a_name_taken_meanwhile_is_not_signed_unseen(self, page):
        """What the passkey step shows is what is signed, so it is shown again. One that asks
        for nothing goes on, with the number the line gives it."""
        signed, free = page.plan(model="fable"), page.plan()
        assert signed.title == free.title == TITLE
        page.entries.append(entry("Q7", ref=TITLE))
        page.reads()
        assert sentence(page.apply(signed.turn)) == (
            409, "Something changed since this was shown. Nothing was written. Look again first.")
        assert page.commands == []
        assert page.plan(model="fable").title == f"{TITLE} 2"
        assert page.begins(free.turn).change.says == f"“{TITLE} 2” stands at the end, after 4 others."

    def test_the_reads_are_made_anew_once(self, page):
        turn = page.plan().turn
        page.apply(turn)
        for _ in range(3):
            page.added(turn)
        assert page.read_anew == 1

    def test_a_second_tap_adds_nothing(self, page):
        first, second = page.plan().turn, page.plan().turn
        assert first == second
        page.apply(first)
        page.apply(first)
        assert len(page.commands) == 1 and len(page.entries) == 4

    def test_the_same_of_another_device_and_another_project_is_another_turn(self, page):
        turns = {page.plan().turn, page.plan(device="tablet").turn,
                 page.plan(project=WEBSITE).turn, page.plan(WORDS + " ").turn,
                 page.plan(place="next").turn, page.plan(place="after", after="Q2").turn}
        assert len(turns) == 6
        assert sentence(page.apply(page.plan(device="tablet").turn))[0] == 404

    def test_another_change_of_this_device_is_not_over(self, page):
        page.held = Slow
        page.apply(page.plan().turn)
        other = page.plan(WORDS + " Today.").turn
        assert sentence(page.apply(other)) == (
            409, "Another change is still being made. Wait until it is done.")

    @pytest.mark.parametrize(("change", "says"), [
        (lambda page: page.desk.lines.update({page.roots[BILLING]: [WORDS]}),
         "This task is on the line already, word for word. Change its words to add another."),
        (lambda page: page.entries.pop(1),
         "The task it was to stand behind is not to come any more. Pick another place."),
        (lambda page: page.desk.works.update({page.roots[BILLING]: Works(model="sonnet")}),
         "What was picked cannot be picked any more. Look at the choices again."),
        (lambda page: page.desk.works.update({page.roots[BILLING]: Works(effort="low")}),
         "Something changed since this was shown. Nothing was written. Look again first.")])
    def test_what_is_not_what_was_shown_any_more(self, page, change, says):
        turn = page.plan(place="after", after="Q2", model="sonnet").turn
        change(page)
        page.reads()
        assert sentence(page.apply(turn)) == (409, says)
        assert page.commands == []

    def test_one_that_could_not_be_written(self, page):
        """The command's own reason has ids and options in it, so it is not said."""
        page.fails = True
        done = page.put()
        assert (done.change.state, done.change.says, done.stop, done.off) == (
            "not_done", "The task was not put on the line. Try again, or look at it on the Mac.",
            None, None)
        assert page.left() == [] and page.read_anew == 1

    def test_why_it_could_not_is_what_is_so_now(self, page):
        page.fails = True
        turn = page.plan(place="after", after="Q2").turn
        page.held = Slow
        page.apply(turn)
        page.entries[1]["state"] = "done"
        page.commands[0].goes()
        says = page.added(turn).change.says
        assert says == "The task it was to stand behind is not to come any more. Pick another place."
        page.entries[1]["state"] = "queued"
        page.reads()
        assert page.added(turn).change.says == says, "it ended for one reason"

    def test_a_command_that_does_not_start(self, page):
        def broken(*_):
            raise OSError("no such file")

        page.held = broken
        with pytest.raises(OSError):
            page.apply(page.plan().turn)
        assert page.left() == []

    def test_a_turn_nobody_knows(self, page):
        assert sentence(page.apply("x" * 64)) == (
            404, "This change is not known any more. Nothing was written. Try again.")
        says = "It is not known here any more how this went. Look on the line whether the task is there."
        assert sentence(page.added("x" * 64)) == sentence(page.back("x" * 64)) == (404, says)

    def test_only_so_many_plans_are_kept(self, page):
        """One is asked for at each pause in typing."""
        first = page.plan("a").turn
        for n in range(KEPT):
            page.plan(f"a {n}")
        assert sentence(page.apply(first))[0] == 404


class TestThePasskey:
    PICKED: ClassVar = {"route": "none", "model": "fable", "effort": "max"}

    def test_one_signature_for_all_that_asks(self, page):
        turn = page.plan(**self.PICKED).turn
        begun = page.begins(turn).change
        assert (begun.state, begun.says) == ("asks", "It waits for your passkey.")
        argv = page.commands[0].argv
        assert argv[-3:] == ("--sign", "--by", "Ada") and argv.count("--sign") == 1
        assert argv[8:-5] == ("--methodology", "none", "--model", "fable", "--effort", "max")
        page.sign(begun.ask)
        done = page.added(turn)
        assert (done.change.state, done.stop) == ("done", stop_key(BILLING, "Q4"))
        assert len(page.commands) == 1 and page.left() == []

    def test_before_its_request_is_there(self, page):
        page.held = Slow
        assert page.apply(page.plan(**self.PICKED).turn).change.says == "Getting it ready to sign."

    def test_a_passkey_that_does_not_fit(self, page):
        turn = page.plan(**self.PICKED).turn
        ask = page.begins(turn).change.ask
        assert sentence(page.sign(ask, signature="AAAA")) == (
            409, "This passkey did not fit. Nothing was signed. Try again.")
        assert page.added(turn).change.ask == ask
        page.sign(ask)
        assert page.added(turn).change.state == "done"

    def test_go_back(self, page):
        turn = page.plan(**self.PICKED).turn
        page.apply(turn)
        assert len(page.left()) == 1
        back = page.back(turn)
        assert (back.change.state, back.change.says, back.stop) == (
            "not_done", "You went back. Nothing was changed.", None)
        assert (page.left(), page.handed, len(page.entries)) == ([], [], 3)
        assert page.plan(**self.PICKED).turn != turn, "it can be asked for again"

    def test_nobody_signs_in_time(self, page):
        turn = page.plan(**self.PICKED).turn
        page.apply(turn)
        page.clock.now += SIGN_SECONDS + 1
        page.added(turn)
        late = page.added(turn).change
        assert (late.state, late.says) == (
            "not_done", "Nobody signed in time. Nothing was changed.")
        assert (page.left(), len(page.entries)) == ([], 3)

    def test_its_request_has_no_card(self, page):
        """Its user is looking at it."""
        page.apply(page.plan(**self.PICKED).turn)
        assert page.signing.looked_at(page.commands[0].env["INVARIANT_SETTING_RUN"])


def test_no_word_of_the_users_is_kept_beside_the_line(page, capfd):
    """Not in the audit, not in an argument, and nothing but its name in an answer."""
    page.put(route="none")
    page.fails = True
    page.put(WORDS + " Today.")
    assert [one["event"] for one in page.audit] == [
        "task-added-begun", "task-added-over"] * 2
    assert not any(name in repr((page.audit, [one.argv for one in page.commands]))
                   for name in NAMES)
    answers = repr([page.plan(WORDS + " Then rest."), page.added(page.plan().turn or "x"),
                    page.show()])
    assert not any(name in answers.replace(TITLE, "") for name in NAMES[1:])
    said = capfd.readouterr()
    assert not any(name in said.out + said.err for name in NAMES)


def test_the_routes_are_the_contracts_and_none_packs(page):
    ends = adding.AddingTasks(lambda: page.kept, page.lent).endpoints()
    assert {(e.route.method, e.route.path) for e in ends} == {(r.method, r.path) for r in ROUTES}
    assert not any(e.packs for e in ends)
    assert {e.route.path: e.cap for e in ends if e.cap} == {"/adding/plan": 16 * 1024}


def test_its_words_are_the_apps():
    said = [one for one in in_the_source_of(adding) if not one.startswith("invariant ")]
    assert old_words(said) == []


def test_as_many_letters_as_the_line_takes():
    from invariant.domains.queue import BRIEF_MAX

    assert adding.MOST == BRIEF_MAX


def test_the_answers_the_apps_tests_read_are_these(tmp_path):
    again = ("the answers have changed. Record them again: "
             "PYTHONPATH=src:tests python -m adding_recorded")
    kept, now = json.loads(TARGET.read_text(encoding="utf-8")), record(tmp_path)
    assert {part: set(found) for part, found in kept.items()} == {
        part: set(found) for part, found in now.items()}, again
    for part, answers in now.items():
        for name, answer in answers.items():
            assert kept[part][name] == answer, f"{part}, {name}: {again}"
