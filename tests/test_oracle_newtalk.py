"""ADR-045 I26D: a conversation is opened from the app. Every state of the sheet's tables, over
the real turns, runs and signing desk (``opening_page``); each sentence is held as
``interfaces/oracle-app/new-task``, its second half, has it, and what the sheet says of the line
against what the engine does there."""

from __future__ import annotations

import inspect
import json
from datetime import datetime, timezone
from typing import ClassVar

import pytest
from app_words import in_the_source_of, old_words
from opening_page import (
    BILLING,
    NAME,
    PARALLEL,
    PAUSED,
    SAID,
    UNREAD,
    WEBSITE,
    WINDOW,
    WORDS,
    Page,
    Slow,
    Works,
    by_hand,
    going,
)
from opening_recorded import TARGET, record
from settings_page import a_signer
from test_oracle_reads import row, window

from invariant.core.queue import Queue
from invariant.core.sharing import Sharing
from invariant.oracle import batch, chain, newtalk, startsession
from invariant.oracle.contract.opening import ROUTES
from invariant.oracle.reads import NO_NAME
from invariant.oracle.routes import Refused
from invariant.oracle.sessionreads import left_of
from invariant.oracle.signedruns import SIGN_SECONDS

SAYS = ("It opens on the Mac, in the project’s main folder. It stands beside the line and is yours: "
        "its agent does nothing before you write to it.")
NO_LONGER = "What a conversation in Billing works with cannot be read now. Look at it on the Mac."
OTHER_PROGRAM = ("Oracle cannot open a conversation in Billing: its agents work in another program. "
                 "Open one on the Mac.")
TAKEN = "Another conversation took that name. Nothing was opened. Look at the new one first."
MOVED = "Something changed since this was shown. Nothing was opened. Look again first."
FAILED = "The conversation did not open. Try again, or open one on the Mac."
ALL_THE_SAME = ("A conversation of that name is open on the Mac. Look under “Leftovers” before you open "
                "another one.")
#: Pieces of the first message.
PIECES = ["the slow report.", "a minute", "Monday", "Say first"]


@pytest.fixture
def make(tmp_path):
    key = a_signer()

    def one(**more) -> Page:
        return Page(tmp_path / "oracle", key, **more)

    return one


@pytest.fixture
def page(make):
    return make()


def sentence(answer) -> tuple[int, str]:
    assert isinstance(answer, Refused), answer
    return answer.status, answer.sentence


class TestWhatANewOneCanBe:
    def test_what_the_sheet_begins_with(self, page):
        shown = page.show()
        assert (shown.says, shown.unread) == (SAYS, None)
        assert (shown.project, shown.name, shown.tint) == (BILLING, "Billing", 0)
        assert (shown.most, shown.most_name) == (4000, 60)

    def test_the_models(self, page):
        shown = page.show()
        assert shown.model_says == (
            "Conversations in Billing run on Opus. A bigger one spends more of the week’s budget, so "
            "it needs your passkey.")
        assert [(m.value, m.says, m.more, m.now, m.locked) for m in shown.models] == [
            (None, "As the project has it: Opus", None, True, False),
            ("sonnet", "Sonnet", "Smaller and faster.", False, False),
            ("fable", "Fable", "Bigger. It spends more of the week’s budget.", False, True)]

    def test_where_none_is_bigger_nothing_is_said_of_it(self, make):
        shown = make(works=Works("fable")).show()
        assert shown.model_says == "Conversations in Billing run on Fable."

    def test_another_project_has_its_own(self, page):
        shown = page.show(WEBSITE)
        assert (shown.name, shown.tint, shown.models[0].says) == (
            "Website", 1, "As the project has it: Sonnet")

    @pytest.mark.parametrize(("state", "says"), [
        ({"unread": True}, ("Billing cannot be read now, so no conversation can be opened there from "
                            "here. Look at it on the Mac.")),
        ({"works": UNREAD}, ("What a conversation in Billing works with cannot be read now, so none can "
                             "be opened from here. Look at it on the Mac.")),
        ({"works": Works(ours=False)}, OTHER_PROGRAM)])
    def test_where_none_can_be_opened(self, make, state, says):
        shown = make(**state).show()
        assert (shown.says, shown.unread) == (says, says)
        assert (shown.models, shown.model_says, shown.name) == ((), "", "Billing")

    def test_a_line_that_cannot_be_read_is_no_reason(self, make):
        page = make(torn=True)
        assert (page.show().says, page.show().unread) == (SAYS, None)
        assert page.put().change.state == "done"

    def test_a_project_that_is_gone(self, page):
        gone = (404, "This project is not here any more.")
        assert sentence(page.show("/gone")) == sentence(page.plan(project="/gone")) == gone
        turn = page.plan().turn
        del page.roots[BILLING]
        assert sentence(page.show()) == gone
        assert sentence(page.open(turn)) == (409, gone[1])


# -- the line ----------------------------------------------------------------------------------

UNTIL_LANDED = "unless work done in it has landed."
NOTHING_NEW = f"While yours is open, the line there starts nothing new, {UNTIL_LANDED}"
ONE = ("Yours holds up neither the task under way nor those that follow right behind it. Once none is "
       f"under way, the line there starts nothing new while yours is open, {UNTIL_LANDED}")
SEVERAL = ("Yours holds up neither the tasks under way nor those that follow right behind them. Once "
           f"none is under way, the line there starts nothing new while yours is open, {UNTIL_LANDED}")
TRACKS = ("Parallel tracks are switched on there. Once its agent has changed a file, a task that "
          "needs that file waits, and so does one whose files are not known.")
BY_HAND = "Nothing on the line there starts by itself, so yours holds up nothing."
UNTOLD = "What the line there does meanwhile cannot be told now."
OTHERS = ("While yours is open, the line there starts nothing new, unless work done in it or in another "
          "open one has landed.")
STILL = Works(starts=False)

LINES = {
    "nothing under way": ({}, 0, NOTHING_NEW),
    "others are open": ({}, 2, OTHERS),
    "a task under way": (going("s1"), 1, ONE),
    "two under way": (going("s1", "s2"), 2, SEVERAL),
    "a task somebody began by hand": ({"rows": (by_hand(),)}, 1, ONE),
    "one begun by hand whose conversation is gone": ({"rows": (by_hand(alive=False),)}, 0, NOTHING_NEW),
    "nor where nobody can tell": ({"rows": (by_hand(alive=None),)}, 0, NOTHING_NEW),
    "beside one of the line": ({**going("s1"), "rows": (row("s1"), by_hand(alive=False))}, 1, ONE),
    "the line's own is gone": ({**going("s1"), "rows": (row("s1", alive=False),)}, 0, ONE),
    "one of the line and one by hand": (
        {**going("s1"), "rows": (row("s1"), by_hand())}, 2, SEVERAL),
    "its conversation is not there yet": ({**going("s1"), "rows": ()}, 1, ONE),
    "parallel tracks": ({**going("s1", "s2"), "more": PARALLEL}, 2, TRACKS),
    "parallel tracks where nothing else starts": ({"works": STILL, "more": PARALLEL}, 0, TRACKS),
    "parallel tracks that come to their end": (
        {**going("s1", "s2"), "more": {"beside": {**PARALLEL["beside"], "winding": True}}}, 2, SEVERAL),
    "nothing starts by itself": ({"works": STILL}, 0, BY_HAND),
    "nor beside a task": ({"works": STILL, **going("s1")}, 1, BY_HAND),
    "the line cannot be read": ({"torn": True}, 0, UNTOLD),
    "nor where nothing starts": ({"torn": True, "works": STILL}, 0, UNTOLD),
}


@pytest.mark.parametrize("paused", [False, True], ids=["", "paused"])
@pytest.mark.parametrize(("machine", "others", "says"), LINES.values(), ids=LINES)
def test_what_an_open_one_does_to_the_line(make, machine, others, says, paused):
    more = {**machine.get("more", {}), **(PAUSED if paused else {})}
    page = make(**{**machine, "more": more})
    for n in range(others):
        page.desk.puts(BILLING, f"billing-other-{n}")
    plan = page.plan()
    assert plan.checked[2] == says
    assert plan.refused is None and plan.turn, "none of it keeps one from being opened"


def test_no_sentence_on_the_line_promises_a_start():
    """A paused line starts nothing either way, so each says only what an open one does to it."""
    for one in newtalk.BESIDE:
        assert "starts by itself when" not in one.says and "will start" not in one.says
        assert one.says.count(" starts ") == one.says.count(" starts nothing new") + (
            one.says.count("Nothing on the line there starts by itself"))


class TestTheEngineBehindThoseSentences:
    """What each says is so in ``chain.decide``, ``chain.successor`` and ``batch.choose``."""

    NOON: ClassVar = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)

    def line(self) -> Queue:
        queue = Queue()
        queue.add("IDEA_1", added_by="user", brief="Do it.")
        return queue

    def decide(self, windows=0, paused=None, **settings):
        return chain.decide(queue=self.line(), ready=[], settings=chain.ChainSettings(**settings),
                            live=[], windows=windows, now=self.NOON, paused=paused).verdict

    def successor(self, **settings):
        return chain.successor(queue=self.line(), ready=[], now=self.NOON,
                               settings=chain.ChainSettings(**settings)).verdict

    def test_an_idle_line_starts_nothing_beside_an_open_one(self):
        assert (self.decide(), self.decide(windows=1)) == (chain.START, chain.WAIT)

    def test_a_task_begun_by_hand_holds_an_idle_line_as_long_as_it_is_open(self):
        """The line does not wait for the end of one whose conversation is gone."""
        assert [startsession.open_windows({"rows": [by_hand(alive=alive)]})
                for alive in (True, False, None)] == [1, 0, 0]

    def test_work_that_landed_hands_over_whatever_else_is_open(self):
        """Also work in one opened by hand: nobody is asked what else is open."""
        assert self.successor() == chain.START
        assert "windows" not in inspect.signature(chain.successor).parameters
        assert "live" not in inspect.signature(chain.successor).parameters

    def test_a_line_that_starts_nothing_hands_over_nothing(self):
        assert self.successor(queue="propose", backlog="propose") == chain.IDLE

    def test_a_paused_line_starts_nothing_either_way(self):
        assert {self.decide(windows=n, paused="you") for n in (0, 1)} == {chain.PAUSED}

    def test_parallel_tracks_ask_for_files_and_not_for_what_is_open(self):
        """And they start their own whatever the line is set to."""
        queue = self.line()
        queue.entries[0].parts = ("src/a.py",)

        def starts(shared: Sharing):
            return batch.choose(batch.Board(
                queue=queue, entries=("Q1",), shared=shared, places=1,
                settings=chain.ChainSettings(queue="propose", backlog="propose"))).candidate

        shared = Sharing.begun(0.0)
        shared.joined("s-yours", "yours", 0.0)
        assert starts(shared).entry == "Q1", "one that changed nothing holds up nothing"
        shared.reach("s-yours", "src/a.py")
        assert starts(shared) is None


# -- the plan ------------------------------------------------------------------------------------


class TestThePlan:
    def test_one_that_asks_for_nothing(self, page):
        plan = page.plan()
        assert (plan.refused, plan.name, plan.marks, plan.locked) == (None, SAID, (), False)
        assert (plan.where, plan.was, plan.becomes) == (
            "In Billing", "Opus, high effort", "Opus, high effort")
        assert (plan.says, plan.warning, plan.signing, plan.steps) == (None, None, None, ())
        assert plan.checked == (
            f"It will go by “{SAID}”.", "The Mac knows of no other open conversation in Billing.",
            NOTHING_NEW, "The main folder has no unsaved changes.")
        assert [(one.name, one.value) for one in plan.technical] == [
            ("Command", f"agent --name {WINDOW}"), ("Folder", "billing")]
        assert plan.turn

    def test_with_nothing_typed_it_is_named_after_the_time(self, page):
        for nothing in (None, "", "  "):
            plan = page.plan(nothing, words=nothing)
            assert (plan.name, plan.refused) == ("Billing 1130 1053", None)
        assert page.plan(None).turn == page.plan(" ", words=" ").turn

    def test_a_name_another_one_has(self, page):
        page.desk.puts(BILLING, WINDOW)
        plan = page.plan()
        assert plan.name == f"{SAID} 2"
        assert plan.checked[0] == f"“{SAID}” is taken, so it will go by “{SAID} 2”."
        page.desk.puts(BILLING, f"{WINDOW}-2")
        assert page.plan().checked[0] == f"“{SAID}” is taken, so it will go by “{SAID} 3”."

    @pytest.mark.parametrize(("count", "says"), [
        (0, "The Mac knows of no other open conversation in Billing."),
        (1, "One conversation is already open in Billing."),
        (3, "3 conversations are already open in Billing.")])
    def test_the_others(self, page, count, says):
        for n in range(count):
            page.desk.puts(BILLING, f"billing-other-{n}")
        assert page.plan().checked[1] == says

    @pytest.mark.parametrize(("unsaved", "says"), [
        (0, "The main folder has no unsaved changes."), (1, "The main folder has 1 unsaved change."),
        (3, "The main folder has 3 unsaved changes."),
        (None, "It cannot be told whether the main folder has unsaved changes.")])
    def test_the_main_folder(self, page, unsaved, says):
        page.desk.unsaved = unsaved
        assert page.plan().checked[3] == says

    def test_a_bigger_model_asks_for_the_passkey(self, page):
        plan = page.plan(model="fable")
        assert (plan.locked, plan.says) == (
            True, "It is bigger than the project’s own, so it needs your passkey.")
        assert (plan.was, plan.becomes) == ("Opus, high effort", "Fable, high effort")
        assert (plan.signing.can, plan.signing.why_not) == (True, None)
        assert page.plan(model="sonnet").locked is False

    def test_a_model_that_always_asks(self, page):
        page.desk.always = ("sonnet", "fable")
        assert page.plan(model="sonnet").says == "This model always needs your passkey."
        assert page.plan(model="fable").says.startswith("It is bigger")

    @pytest.mark.parametrize(("served", "why"), [
        (None, "This page has no secure connection, so it cannot ask for your passkey."),
        ("elsewhere.example",
         "No passkey is registered for this page yet. Make one under “Who can sign”.")])
    def test_no_passkey_can_be_asked_here(self, page, served, why):
        page.served = served
        plan = page.plan(words=WORDS, model="fable")
        assert (plan.signing.can, plan.signing.why_not) == (False, why)
        assert plan.signing.line == (
            "invariant oracle start-session Billing --name 'Look at the slow report' --prompt-file "
            "<file with your message> --model fable")
        assert sentence(page.open(plan.turn)) == (409, why)
        assert page.commands == []

    def test_the_line_for_the_mac_without_a_message(self, page):
        assert page.plan(None, model="fable").signing.line == (
            "invariant oracle start-session Billing --name 1130-1053 --model fable")


class TestWhatCannotBeOpened:
    @pytest.mark.parametrize(("wanted", "says"), [
        ({"words": "x" * 4001}, ("This message is too long: 4000 letters is the most. Shorten it, or "
                                 "write the rest once the conversation is open.")),
        ({"words": "Look.\0"},
         "There is a character in these words that cannot be sent. Type them again without it."),
        ({"name": "Look \ud800"},
         "There is a character in these words that cannot be sent. Type them again without it."),
        *(({"words": words},
           "The agent would take the beginning of this message for a command. Begin with a word.")
          for words in ("/model fable", " \n/anything", "--model fable", "-p", "!ls", "#note",
                        "\ufeff/model fable")),
        *(({"name": name}, "The name needs a letter from a to z or a digit.")
          for name in ("?!", "-", "ßü", "报告")),
        ({"name": "x" * 61}, "This name is too long: 60 letters is the most. Shorten it."),
        ({"name": "git push"}, ("This name reads like a command or an id, so no list here could show it. "
                                "Take other words.")),
        ({"model": "llama"}, "What was picked cannot be picked any more. Look at the choices again."),
        ({"model": "opus"}, "What was picked cannot be picked any more. Look at the choices again.")])
    def test_why(self, page, wanted, says):
        plan = page.plan(**wanted)
        assert (plan.refused, plan.turn, plan.name, plan.marks, plan.becomes) == (
            says, None, None, (), None)
        assert (plan.checked, plan.technical, plan.locked, plan.signing) == ((), (), False, None)
        assert plan.was == "Opus, high effort"

    def test_as_many_letters_as_may_be(self, page):
        assert page.plan("x" * 60, words=" " + "x" * 4000 + "\n").refused is None

    def test_a_stroke_later_in_the_message_is_no_command(self, page):
        assert page.plan(words="Look at /reports first.").refused is None

    def test_private_words_are_marked_and_come_before_all_else(self, page):
        """The app keeps in its tab what came back with no mark, so no other reason hides that
        something is private."""
        page.desk.secret = ("ada@example.invalid", "+1 555 0100")
        for words in ("Write to ada@example.invalid.", "/ada@example.invalid" + "x" * 4000,
                      "ada@example.invalid\0"):
            plan = page.plan("?!", words=words, model="llama")
            assert plan.refused == (
                "There is something private in these words, such as an address or a key. A first "
                "message can be read in the Mac’s list of programs, so these cannot be one. Take out "
                "what is marked, or write them once the conversation is open.")
            assert (plan.marks, plan.turn) == (("ada@example.invalid",), None)

    def test_private_words_in_the_name(self, page):
        page.desk.secret = ("ada@example.invalid", "+1 555 0100")
        plan = page.plan("Call +1 555 0100", words=WORDS)
        assert plan.refused == (
            "There is something private in the name, such as an address or a key, and every list on "
            "the Mac shows it. Take out what is marked.")
        assert plan.marks == ("+1 555 0100",)
        both = page.plan("Call +1 555 0100", words="Write to ada@example.invalid.")
        assert both.marks == ("ada@example.invalid", "+1 555 0100")
        assert both.refused.startswith("There is something private in these words")

    @pytest.mark.parametrize(("state", "says"), [
        ({"unread": True}, NO_LONGER), ({"works": UNREAD}, NO_LONGER),
        ({"works": Works(ours=False)}, OTHER_PROGRAM)])
    def test_a_project_where_none_can_be_opened(self, make, state, says):
        assert sentence(make(**state).plan()) == (409, says)

    def test_a_project_that_cannot_be_read_any_more(self, page):
        turn = page.plan().turn
        page.desk.works[page.roots[BILLING]] = UNREAD
        assert sentence(page.open(turn)) == (409, NO_LONGER)
        assert page.commands == []

    def test_where_nobody_can_say_what_would_be_opened(self, page, monkeypatch):
        def torn(*_):
            raise UNREAD

        monkeypatch.setattr(page.desk, "prepared", torn)
        assert sentence(page.plan()) == (409, NO_LONGER)

    def test_a_plan_a_refusal_and_going_back_open_nothing(self, page):
        for wanted in ({"words": WORDS}, {"model": "fable"}, {"model": "llama"}):
            page.plan(**wanted)
        assert not (page.home / "web").exists()
        turn = page.plan(words=WORDS, model="fable").turn
        page.open(turn)
        page.back(turn)
        assert (page.handed, page.desk.open, page.left()) == ([], {}, [])


# -- the name --------------------------------------------------------------------------------------


class TestItsOneName:
    def test_it_is_what_every_list_says_of_it(self, page):
        """The sheet before and after, and the list of what is left over, of a window the
        command opened."""
        for name in (NAME, "“Rechnungen” für März", "BUG_12", "Q7", None):
            plan = page.plan(name)
            opened = page.begins(plan.turn)
            made = window("h-new")
            made["hosts"][0]["launched_name"] = page.commands[-1].argv[
                page.commands[-1].argv.index("--if-named") + 1]
            assert left_of(made).title == plan.name
            assert opened.change.says == f"“{plan.name}” is open on the Mac."
            assert plan.checked[0] == f"It will go by “{plan.name}”."

    def test_a_project_no_list_can_say_the_name_of(self, page):
        """Nobody typed it, so nobody is told to take other words."""
        page.desk.named[BILLING] = "git push"
        plan = page.plan(None)
        assert (plan.name, plan.refused) == (NO_NAME, None)
        assert plan.checked[0] == f"It will go by “{NO_NAME}”."

    def test_one_named_after_the_time_keeps_the_time_that_was_shown(self, page):
        plan = page.plan(None)
        page.clock.now += 60
        assert page.plan(None).name == "Billing 1130 1054"
        assert page.begins(plan.turn).change.says == "“Billing 1130 1053” is open on the Mac."
        argv = page.commands[0].argv
        assert argv[argv.index("--name") + 1:][:3] == ("1130-1053", "--if-named", "billing-1130-1053")

    def test_a_dash_in_front_is_no_option_of_the_command(self, page):
        assert page.put("--sign -x report").change.says == "“Billing sign x report” is open on the Mac."
        assert page.commands[0].told(page.commands[0].argv[3:]).name == "sign -x report"

    @pytest.mark.parametrize("name", [NAME, None])
    def test_taken_between_the_plan_and_the_tap(self, page, name):
        plan = page.plan(name)
        page.desk.puts(BILLING, page.desk.prepared(BILLING, name, None, None).name)
        assert sentence(page.open(plan.turn)) == (409, TAKEN)
        assert page.commands == []
        assert page.plan(name).name == f"{plan.name} 2", "looked at anew, with the name it has now"

    def test_a_number_that_another_one_took(self, page):
        page.desk.puts(BILLING, WINDOW)
        plan = page.plan()
        page.desk.puts(BILLING, f"{WINDOW}-2")
        assert sentence(page.open(plan.turn)) == (409, TAKEN)

    def test_a_name_that_is_free_again_was_taken_by_nobody(self, page):
        page.desk.puts(BILLING, WINDOW)
        plan = page.plan()
        page.desk.open.clear()
        assert sentence(page.open(plan.turn)) == (409, MOVED)

    def test_a_project_that_has_another_name_now(self, page):
        turn = page.plan().turn
        page.desk.named[BILLING] = "Bills"
        assert sentence(page.open(turn)) == (409, MOVED)

    @pytest.mark.parametrize("name", ["Look", "?!", "ßü", "É", "7", "_", " a ", "報告 2", "-"])
    def test_what_a_name_needs_is_the_makers_own_rule(self, page, name):
        from invariant.core.errors import UsageError
        from invariant.domains.session import handoff_name

        try:
            handoff_name("", name=name)
            fits = True
        except UsageError:
            fits = False
        assert (page.plan(name).refused is None) == fits


# -- from the tap to the end -----------------------------------------------------------------------


class TestFromTheTapToTheEnd:
    def test_the_command_that_opens_it(self, page):
        """Nothing of the message is in it: it is in a file."""
        page.held = Slow
        begun = page.open(page.plan(words=f" {WORDS}\n", model="sonnet").turn)
        assert (begun.change.state, begun.change.says, begun.conversation, begun.waits) == (
            "working", "Opening it on the Mac.", None, False)
        (command,), (file,) = page.commands, page.left()
        path = page.home / "web" / "handed" / file
        assert command.argv == (
            "python", "-m", "invariant", "--json", "oracle", "start-session", BILLING, "--name", NAME,
            "--if-named", WINDOW, "--prompt-file", str(path), "--model", "sonnet")
        assert path.read_text(encoding="utf-8") == WORDS

    def test_without_a_message_there_is_no_file(self, page):
        page.held = Slow
        page.open(page.plan().turn)
        assert page.commands[0].argv[6:] == (BILLING, "--name", NAME, "--if-named", WINDOW)
        assert page.left() == [] and not (page.home / "web").exists()

    def test_once_it_is_there(self, page):
        done = page.put(words=WORDS)
        assert (done.change.state, done.change.says, done.change.holds) == (
            "done", f"“{SAID}” is open on the Mac.", None)
        assert (done.conversation, done.waits) == (f"{BILLING}|host:h-{WINDOW}", False)
        assert page.handed == [WORDS]

    def test_until_it_is_there(self, page):
        page.seen = False
        turn = page.plan().turn
        page.open(turn)
        for seconds, looked_for in ((0, True), (59, True), (61, False)):
            now = page.opened(turn)
            assert now.conversation is None and now.waits is looked_for, seconds
            assert (now.change.says, now.change.holds) == (
                (f"“{SAID}” opens on the Mac now.", "As soon as it is there you can open it from here.")
                if looked_for else
                ((f"“{SAID}” was opened, and cannot be seen from here. Look at it on the Mac: it may wait "
                  "there for a login, or for your word that it may work in that folder."), None))
            page.clock.now += 59 if seconds == 0 else 2
        page.desk.puts(BILLING, WINDOW)
        late = page.opened(turn)
        assert (late.change.says, late.conversation) == (
            f"“{SAID}” is open on the Mac.", f"{BILLING}|host:h-{WINDOW}")

    def test_its_key_may_change(self, page):
        turn = page.plan().turn
        page.begins(turn)
        page.desk.open[BILLING][WINDOW] = f"{BILLING}|s7"
        assert page.opened(turn).conversation == f"{BILLING}|s7"

    def test_one_that_was_closed_since_is_not_said_to_be_opening(self, page):
        turn = page.plan().turn
        assert page.begins(turn).conversation
        page.desk.open.clear()
        now = page.opened(turn)
        assert (now.conversation, now.waits) == (None, False)
        assert now.change.says == (
            f"“{SAID}” was opened, and cannot be seen from here. Look at it on the Mac.")

    def test_one_whose_task_went_on_in_another_leads_to_no_other(self, page):
        turn = page.plan().turn
        page.begins(turn)
        page.desk.goes_on(BILLING, WINDOW, "s7", to="billing-another")
        now = page.opened(turn)
        assert (now.conversation, now.waits) == (None, False)

    def test_where_nobody_can_look_it_is_not_there(self, page):
        turn = page.plan().turn
        page.open(turn)
        page.desk.blind = True
        assert (page.opened(turn).conversation, page.opened(turn).waits) == (None, True)

    def test_the_reads_are_made_anew_once(self, page):
        turn = page.plan().turn
        page.open(turn)
        for _ in range(3):
            page.opened(turn)
        assert page.read_anew == 1

    def test_the_same_plan_is_one_turn_and_the_second_tap_opens_no_second_one(self, page):
        first = page.plan(words=WORDS).turn
        assert page.plan(words=f"{WORDS} ").turn == first
        page.open(first)
        page.open(first)
        assert len(page.commands) == 1 and len(page.desk.open[BILLING]) == 1
        assert page.plan(words=WORDS).name == f"{SAID} 2", "a third is told that the name is taken"

    def test_a_yes_is_for_one_alone(self, page):
        """Another name, message, model, project or device is another turn."""
        turns = {page.plan().turn, page.plan("Look").turn, page.plan(words=WORDS).turn,
                 page.plan(words=WORDS + "!").turn, page.plan(model="sonnet").turn,
                 page.plan(model="fable").turn, page.plan(project=WEBSITE).turn,
                 page.plan(device="tablet").turn}
        assert len(turns) == 8
        assert sentence(page.open(page.plan(device="tablet").turn))[0] == 404

    @pytest.mark.parametrize(("change", "says"), [
        (lambda page: page.desk.works.update({page.roots[BILLING]: Works("sonnet", "low")}),
         "What was picked cannot be picked any more. Look at the choices again."),
        (lambda page: page.desk.works.update({page.roots[BILLING]: Works(effort="low")}), MOVED),
        (lambda page: page.desk.works.update({page.roots[BILLING]: Works("fable")}), MOVED),
        (lambda page: setattr(page.desk, "always", ("sonnet",)), MOVED),
        (lambda page: page.desk.works.update({page.roots[BILLING]: Works(ours=False)}),
         OTHER_PROGRAM)])
    def test_what_is_not_what_was_shown_any_more(self, page, change, says):
        """A model that became bigger meanwhile among it: it would run without the passkey."""
        turn = page.plan(model="sonnet").turn
        change(page)
        assert sentence(page.open(turn)) == (409, says)
        assert page.commands == []

    def test_the_project_s_own_became_a_bigger_one(self, page):
        """With nothing picked the command would take it, unasked and unseen."""
        turn = page.plan().turn
        page.desk.works[page.roots[BILLING]] = Works("fable")
        assert sentence(page.open(turn)) == (409, MOVED)

    def test_what_stands_beside_it_was_no_condition(self, page):
        turn = page.plan().turn
        page.desk.puts(BILLING, "billing-other")
        page.desk.unsaved, page.torn = 7, True
        page.reads()
        assert page.begins(turn).change.state == "done"

    def test_another_change_of_this_device_is_not_over(self, page):
        page.held = Slow
        page.open(page.plan().turn)
        assert sentence(page.open(page.plan("Another").turn)) == (
            409, "Another change is still being made. Wait until it is done.")

    def test_one_that_did_not_open(self, page):
        page.fails = "before"
        done = page.put(words=WORDS)
        assert (done.change.state, done.change.says, done.conversation, done.waits) == (
            "not_done", FAILED, None, False)
        assert page.left() == [] and page.read_anew == 1

    def test_why_it_did_not_is_what_is_so_now(self, page):
        page.held = Slow
        turn = page.plan(model="sonnet").turn
        page.open(turn)
        page.fails = "before"
        page.desk.works[page.roots[BILLING]] = Works("sonnet")
        page.commands[0].goes()
        says = page.opened(turn).change.says
        assert says == "What was picked cannot be picked any more. Look at the choices again."
        page.desk.works[page.roots[BILLING]] = Works()
        assert page.opened(turn).change.says == says, "it ended for one reason"

    @pytest.mark.parametrize("seen", [True, False])
    def test_the_command_failed_and_it_is_open_all_the_same(self, page, seen):
        """Also before the scan has it: its name is taken by then, and by nobody else."""
        page.fails, page.seen = "after", seen
        done = page.put()
        assert (done.change.state, done.change.says) == ("not_done", ALL_THE_SAME)

    def test_a_command_that_does_not_start_leaves_no_file(self, page):
        def broken(*_):
            raise OSError("no such file")

        page.held = broken
        with pytest.raises(OSError):
            page.open(page.plan(words=WORDS).turn)
        assert page.left() == [] and page.read_anew == 1

    def test_a_turn_nobody_knows(self, page):
        assert sentence(page.open("x" * 64)) == (
            404, "What was shown is not known here any more. Nothing was opened. Try again.")
        says = ("It is not known here any more whether the conversation opened. Look under “Leftovers” "
                "before you open another one.")
        assert sentence(page.opened("x" * 64)) == sentence(page.back("x" * 64)) == (404, says)


class TestThePasskey:
    BIGGER: ClassVar = {"words": WORDS, "model": "fable"}

    def test_one_that_is_signed(self, page):
        turn = page.plan(**self.BIGGER).turn
        begun = page.begins(turn)
        assert (begun.change.state, begun.change.says) == ("asks", "It waits for your passkey.")
        assert page.commands[0].argv[-5:] == ("--model", "fable", "--sign", "--by", "Ada")
        assert page.handed == [] and page.desk.open == {}
        page.sign(begun.change.ask)
        done = page.opened(turn)
        assert (done.change.says, page.handed) == (f"“{SAID}” is open on the Mac.", [WORDS])
        assert len(page.commands) == 1 and page.left() == []

    def test_before_its_request_is_there_and_once_it_is_signed(self, page):
        page.held = Slow
        assert page.open(page.plan(**self.BIGGER).turn).change.says == "Getting it ready to sign."

    def test_a_passkey_that_does_not_fit(self, page):
        turn = page.plan(**self.BIGGER).turn
        ask = page.begins(turn).change.ask
        assert sentence(page.sign(ask, signature="AAAA")) == (
            409, "This passkey did not fit. Nothing was signed. Try again.")
        page.sign(ask)
        assert page.opened(turn).change.state == "done"

    def test_go_back(self, page):
        turn = page.plan(**self.BIGGER).turn
        page.open(turn)
        assert len(page.left()) == 1
        back = page.back(turn)
        assert (back.change.state, back.change.says, back.conversation) == (
            "not_done", "You went back. Nothing was changed.", None)
        assert (page.left(), page.handed, page.desk.open) == ([], [], {})
        assert page.plan(**self.BIGGER).turn != turn, "it can be asked for again"

    def test_nobody_signs_in_time(self, page):
        turn = page.plan(**self.BIGGER).turn
        page.open(turn)
        page.clock.now += SIGN_SECONDS + 1
        page.opened(turn)
        late = page.opened(turn).change
        assert (late.state, late.says) == ("not_done", "Nobody signed in time. Nothing was changed.")
        assert (page.left(), page.desk.open) == ([], {})

    def test_a_name_taken_while_the_passkey_was_asked(self, page):
        """The command says itself that it opened nothing, so it is not taken for its own."""
        turn = page.plan(**self.BIGGER).turn
        ask = page.begins(turn).change.ask
        page.desk.puts(BILLING, WINDOW)
        page.sign(ask)
        done = page.opened(turn)
        assert (done.change.state, done.change.says) == ("not_done", TAKEN)
        assert len(page.desk.open[BILLING]) == 1 and page.left() == []

    def test_its_request_has_no_card(self, page):
        """Its user is looking at it."""
        page.open(page.plan(**self.BIGGER).turn)
        assert page.signing.looked_at(page.commands[0].env["INVARIANT_SETTING_RUN"])


def test_nothing_of_the_message_is_kept(page, capfd):
    """Not in the audit, not in an argument, and in no answer after the yes."""
    answers = [page.put(words=WORDS), page.put(words=WORDS, model="fable")]
    page.fails = "before"
    answers.append(page.put(words=WORDS))
    page.fails = ""
    turn = page.plan(words=WORDS, model="fable").turn
    answers += [page.begins(turn), page.back(turn), page.opened(turn), page.open("x" * 64)]
    assert [one["event"] for one in page.audit] == ["conversation-begun", "conversation-over"] * 4
    said = capfd.readouterr()
    kept = repr((page.audit, [one.argv for one in page.commands], answers)) + said.out + said.err
    assert not any(piece in kept for piece in PIECES)
    assert page.left() == []


def test_the_file_of_a_start_before_is_gone(page, make):
    page.held = Slow
    page.open(page.plan(words=WORDS).turn)
    assert len(page.left()) == 1
    assert make().left() == []


def test_the_routes_are_the_contracts_and_none_packs(page):
    ends = newtalk.OpeningTalks(lambda: page.kept, page.lent).endpoints()
    assert {(e.route.method, e.route.path) for e in ends} == {(r.method, r.path) for r in ROUTES}
    assert not any(e.packs for e in ends)
    assert {e.route.path: e.cap for e in ends if e.cap} == {"/conversation/new/plan": 40 * 1024}


def test_a_whole_message_fits_in_what_a_plan_takes(page):
    """Even where each of its letters takes four bytes, and as the app writes it."""
    sent = {"project": BILLING, "name": "字" * 60, "words": "🙂" * 4000, "model": "fable"}
    assert len(json.dumps(sent, ensure_ascii=False).encode()) < newtalk.CAP


def test_its_words_are_the_apps():
    said = [one for one in in_the_source_of(newtalk) if not one.startswith("invariant ")]
    assert old_words(said) == []


def test_the_answers_the_apps_tests_read_are_these(tmp_path):
    again = ("the answers have changed. Record them again: "
             "PYTHONPATH=src:tests python -m opening_recorded")
    kept, now = json.loads(TARGET.read_text(encoding="utf-8")), record(tmp_path)
    assert {part: set(found) for part, found in kept.items()} == {
        part: set(found) for part, found in now.items()}, again
    for part, answers in now.items():
        for name, answer in answers.items():
            assert kept[part][name] == answer, f"{part}, {name}: {again}"
