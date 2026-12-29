"""What outlived its task, for the app (ADR-045 I26B, board 25).

Each row is the engine's own: a conversation as the scan sees it is judged by ``assess``, so its
state, its step and the reason why there is none are what the engine finds, and what the screen
says is held to that. No process, no git and no window of this Mac is asked.
"""

from __future__ import annotations

import dataclasses
from datetime import datetime, timezone

import pytest
from app_words import in_the_source_of, old_words
from fresh_reader import FreshReader
from tasks_page import HOST, TaskMac
from test_git import repo, sh, write  # noqa: F401 - the fixture is used by its name
from test_oracle_conversations import said as talked
from test_oracle_reads import BILLING, NOW, entry, idle, iso, start, state

from invariant.cli import task_wiring
from invariant.core.plainwords import plain
from invariant.oracle import (
    closehost,
    deedwords,
    leftovers,
    linewords,
    recommend,
    stepwords,
    taskcards,
)
from invariant.oracle.contract.leftovers import Leftovers
from invariant.oracle.contract.shared import Opens
from invariant.oracle.index import ProjectEntry
from invariant.oracle.scan import (
    PID_ATTENTION,
    PID_RECORD,
    ROW_HOST,
    ROW_SESSION,
    ROW_WORKTREE,
    HostView,
    PipelineView,
    ProjectSnapshot,
    Row,
)

HOUR, DAY = 3600.0, 86400.0
WEBSITE = "/work/website/.git"
NAMES = {BILLING: "Billing", WEBSITE: "Website", "/work/shop/.git": "Shop"}
BY_1 = "The command ended with the number 1."
QUIET = "Still open on the Mac, quiet for 2 days."
FIRST = "No calls for you here. These things stayed behind, and nothing happens if you leave them."
#: The tail of a row whose conversation has to be opened from Terminal anew.
ANEW = ("It may be drawn wrong and not be kept whole on the Mac. Once nothing is under way in Terminal there, "
        "quit it and open it again.")


def talk(host="h-1", project=WEBSITE, quiet=2 * DAY, name=None, owned=True, **more) -> Row:
    """A conversation no task belongs to; one of which all is known, unless ``more`` says else."""
    facts = {"pid": 4100, "alive": True, "pid_source": PID_RECORD, "process_start": "x",
             "tty": "ttys004", "rooted_here": True, "launched_name": name, **more}
    return Row(ROW_HOST, project, project_name=NAMES[project], root=project.removesuffix("/.git"),
               hosts=[HostView(host, **facts)],
               last_activity=None if quiet is None else NOW - quiet,
               previous_session="s-ended" if owned else None)


def folder(path="/work/billing-old", project=BILLING, branch="session/old") -> Row:
    return Row(ROW_WORKTREE, project, project_name=NAMES[project], path=path, branch=branch)


def ended(ago: float) -> dict:
    """What a conversation's record says once it was closed."""
    return {"ended": True, "turn": "ended", "turn_since": iso(NOW - ago)}


def task(session="s1", project=WEBSITE, name="a-menu-for-the-shop", alive=False, closed=2 * DAY,
         quiet=2 * DAY, hosts=None, **more) -> Row:
    """A task whose conversation was closed ``closed`` seconds ago, unless ``more`` says else;
    ``closed`` is ``None`` for one that never said so."""
    facts = {"worktree": f"/work/{session}", "branch": f"session/{session}",
             "host_ended": closed is not None, "state": "implementing", "stage": "working", **more}
    if hosts is None:
        hosts = [HostView(f"h-{session}", current=True, alive=alive, pid=None if alive is None else 5,
                          attention={"turn": "ended"} if closed is None else ended(closed))]
    return Row(ROW_SESSION, project, project_name=NAMES[project], root="/x", session_id=session,
               name=name, hosts=hosts, last_activity=None if quiet is None else NOW - quiet, **facts)


def landed(session="s2", project=BILLING, name="round-the-totals", **more) -> Row:
    """A task that has landed, with its folder and its branch."""
    return task(session, project, name, **{"state": "merged", "stage": "landed", **more})


def on_the_line(session, project) -> dict:
    """The line has it as under way."""
    return {project: {"entries": [entry("Q1", session=session, state="started")]}}


def asking(host="h-asks", project=WEBSITE) -> Row:
    """A conversation without a task that asks for a permission."""
    row = talk(host, project)
    row.hosts[0].attention = {"turn": "running", "waiting": {
        "kind": "permission", "since": datetime.fromtimestamp(NOW - 600, timezone.utc).isoformat()}}
    row.last_activity = NOW - 600
    return row


class Mac:
    """Some projects with their rows, read by the reader every screen has."""

    def __init__(self, *rows, projects=(BILLING, WEBSITE), unread=(), chain=None,
                 landings=None) -> None:
        self.landings = landings or {}
        self.snapshots = [ProjectSnapshot(
            ProjectEntry(key, key.removesuffix("/.git"), NAMES[key], "x"),
            [row for row in rows if row.project == key and key not in unread],
            unread="torn" if key in unread else None) for key in projects]
        self.chains = {"usage": {"hold": None, "weekly": None}, "projects": {
            key: state(**{"key": key, "name": NAMES[key], "root": "/x", **(chain or {}).get(key, {})})
            for key in projects if key not in unread}}
        self.asked: list[str] = []
        self.said: dict[str, str] = {}
        self.unlanded: dict[str, int | None] = {}

    def reads(self):
        return FreshReader(lambda: recommend.assess(self.snapshots, NOW), lambda _: self.chains,
                      ended=lambda _: {}, titles=lambda _: {}, landed=lambda _: self.landings,
                      clock=lambda: NOW).read()

    def look(self) -> Leftovers:
        def never(path):
            self.asked.append(path)
            return self.unlanded.get(path)
        return leftovers.leftovers(self.reads(), leftovers.Lent(
            step=stepwords.of, said=self.said.get, unlanded=never))


def one(*rows, **more):
    (found,) = Mac(*rows, **more).look().conversations
    return found


def held(project=WEBSITE) -> dict:
    """A line with a next task that an open conversation keeps from starting."""
    return {project: {"entries": [entry("Q1")], "idle": idle(window={"name": None, "session": None})}}


class TestHowAConversationStands:
    def test_open_quiet_and_all_is_known_of_it(self):
        found = one(talk())
        assert (found.title, found.says) == ("A conversation in Website", QUIET)
        assert (found.project, found.name, found.tint) == (WEBSITE, "Website", 1)
        assert (found.action.id, found.action.words, found.action.confirm, found.action.opens) == (
            "close", "Close it", found.key, None)
        assert found.opens == Opens("screen", "conversation", {"of": found.key})

    def test_one_that_never_had_a_task_is_closed_as_well(self):
        assert one(talk(owned=False)).action.words == "Close it"

    def test_the_one_task_without_a_conversation_could_be_its_own(self):
        row = talk(owned=False)
        row.adoptable = ["s4"]
        found = one(row)
        assert found.says == (f"{QUIET} It never had a task. One task in Website has no conversation; "
                              "this may be it.")
        assert (found.action.id, found.action.words, found.action.confirm) == (
            "adopt", "Give the conversation its task", found.key)

    def test_and_so_could_one_that_is_in_use(self):
        """The engine recommends it there too, and quiet it is not."""
        row = talk(quiet=60, owned=False)
        row.adoptable = ["s4"]
        found = one(row)
        assert found.says == ("In use on the Mac, or it was a moment ago. One task in Website has "
                              "no conversation; this may be it.")
        assert found.action.id == "adopt"

    @pytest.mark.parametrize("more", [
        {"quiet": 60}, {"quiet": HOUR - 1}, {"quiet": 600, "attention": {"turn": "running"}}])
    def test_in_use_or_used_within_the_last_hour(self, more):
        found = one(talk(**more))
        assert found.says == (
            "In use on the Mac, or it was a moment ago, so it is left alone. Whether it can be "
            "closed is looked at once it has been quiet for an hour.")
        assert found.action is None and found.opens is not None

    def test_closed_already(self):
        found = one(talk(alive=False, quiet=HOUR))
        assert found.says == ("It has closed already. It goes from this list by itself within a "
                              "day.")
        assert found.action is None and found.opens is None

    @pytest.mark.parametrize("more", [
        {"alive": None, "pid": None, "pid_source": None},
        {"alive": None, "pid": None, "pid_source": "conflict",
         "pid_conflict": [{"source": "attention", "pid": 3, "alive": True},
                          {"source": "record", "pid": 4, "alive": True}]}],
        ids=["nobody can tell", "two programs say that they are it"])
    def test_nobody_can_tell_whether_it_is_open(self, more):
        found = one(talk(**more))
        assert found.says == ("It cannot be told whether it is still open. Look at it on the Mac.")
        assert found.action is None and found.opens is None

    def test_open_and_nobody_knows_since_when_it_is_quiet(self):
        found = one(talk(quiet=None))
        assert found.says == ("Still open on the Mac. It cannot be closed from here: not all is "
                              "known of it. Close it on the Mac.")
        assert found.action is None and found.opens is not None

    def test_a_step_nobody_has_words_for_is_no_button(self):
        mac = Mac(talk())
        found = leftovers.leftovers(mac.reads(), leftovers.Lent(
            step=lambda argv: None, said=mac.said.get, unlanded=mac.unlanded.get))
        (row,) = found.conversations
        assert row.action is None and "It cannot be closed from here" in row.says


#: What the scan could not verify, or what is so of the program, by the engine's reason.
WHY = {
    recommend.CLOSE_PS: ({"pid_source": PID_ATTENTION, "unverified": "ps"},
                         "its program could not be looked at"),
    recommend.CLOSE_START: ({"process_start": None},
                            "it is not known when its program started"),
    recommend.CLOSE_NEWER: ({"pid_source": PID_ATTENTION, "unverified": "newer"},
                            "its program may be a newer one"),
    recommend.CLOSE_RECORDS: ({"pid_source": PID_ATTENTION, "unverified": "records"},
                              "the records of the programs on the Mac could not be read"),
    recommend.CLOSE_OTHER: ({"pid_source": PID_ATTENTION, "unverified": "other"},
                            "another conversation is in its place now"),
    recommend.CLOSE_CWD: ({"rooted_here": None}, "its folder could not be read"),
    recommend.CLOSE_NOT_ROOTED: ({"rooted_here": False}, "it was started outside of this project"),
    recommend.CLOSE_CLAIMED: ({}, "a task of another project uses it"),
}


class TestWhyItCannotBeClosedFromHere:
    def test_each_reason_of_the_engine_has_its_words(self):
        """The two tables hold the same keys, so a new reason is noticed here."""
        engine = {value for name, value in vars(recommend).items() if name.startswith("CLOSE_")}
        assert engine == set(WHY) == set(leftovers.WHY)

    @pytest.mark.parametrize("reason", WHY)
    def test_it_is_said_with_what_is_to_be_done(self, reason):
        more, why = WHY[reason]
        claims = [Row(ROW_SESSION, BILLING, project_name="Billing", session_id="s2",
                      hosts=[HostView("h-1", alive=True)])] if reason == recommend.CLOSE_CLAIMED else []
        mac = Mac(talk(**more), *claims)
        (left,) = mac.reads().left
        assert left.due.reason == reason
        (found,) = mac.look().conversations
        assert found.says == (f"{QUIET} It cannot be closed from here: {why}. Close it on the Mac.")
        assert found.action is None and found.opens is not None


class TestWhatItGoesBy:
    @pytest.mark.parametrize("name, title", [
        ("mend-the-header", "“Mend the header”, a conversation in Website"),
        (None, "A conversation in Website"), ("~/work/website", "A conversation in Website"),
        ("mend-the-header-6b6315ec", "A conversation in Website")])
    def test_the_name_it_was_opened_with_where_it_is_plain_words(self, name, title):
        assert one(talk(name=name)).title == title

    @pytest.mark.parametrize("text, last", [
        ("The contact form is live. I ran all tests.", "Last said: “The contact form is live.”"),
        ("Shall I go on?\n\nIt is late.", "Last said: “Shall I go on?”"),
        ("## Done\n\nAll of it.", "Last said: “Done”"),
        ("The dates are **right** now.", "Last said: “The dates are right now.”"),
        ("```py\nprint(1)\n```", None), ("~~~\nDone\n~~~", None), ("---\n\nAll of it.", None),
        ("___\n\nAll of it.", None), ("| a | b |\n|---|---|", None),
        ("> | a | b |", None), ("- ```\n  Done", None),
        ("I changed src/app.py for it. Done.", None), ("Run `npm test`.", None), ("  ", None),
        (None, None)])
    def test_the_first_sentence_of_what_the_agent_said_last_where_it_is_plain(self, text, last):
        mac = Mac(talk())
        (left,) = mac.reads().left
        mac.said = {left.key: text}
        assert mac.look().conversations[0].last == last

    def test_a_long_one_is_cut(self):
        mac = Mac(talk())
        mac.said = {mac.reads().left[0].key: "word " * 60}
        last = mac.look().conversations[0].last
        assert len(last) < 100 and last.endswith("…”")


class TestAFolder:
    @pytest.mark.parametrize("never, says", [
        (0, "No task uses it. Everything in it has landed."),
        (1, "No task uses it. 1 change in it never landed."),
        (3, "No task uses it. 3 changes in it never landed."),
        (None, "No task uses it. It cannot be told whether everything in it has landed.")])
    def test_whether_everything_in_it_has_landed(self, never, says):
        mac = Mac(folder())
        mac.unlanded = {"/work/billing-old": never}
        (found,) = mac.look().folders
        assert (found.title, found.says, found.name, found.tint) == (
            "A folder in Billing", says, "Billing", 0)
        assert mac.asked == ["/work/billing-old"]

    def test_git_may_begin_with_all_of_them_before_the_first_is_asked(self):
        mac, told = Mac(folder("/work/a"), talk(), folder("/work/b")), []
        leftovers.leftovers(mac.reads(), leftovers.Lent(
            step=stepwords.of, said=mac.said.get, expects=lambda paths: told.append(list(paths)),
            unlanded=lambda path: told.append(path)))
        assert told == [["/work/a", "/work/b"], "/work/a", "/work/b"]

    def test_the_first_screen_asks_nothing_of_git(self):
        mac = Mac(folder())
        assert leftovers.count(mac.reads()).says == "1 leftover, nothing is asked"
        assert mac.asked == []


def closed(row=None, **more):
    """The one task of the first list."""
    (found,) = Mac(row or task(), **more).look().closed
    return found


def put_away(row=None, **more):
    """The one task of the second."""
    (found,) = Mac(row or landed(), **more).look().landed
    return found


class TestATaskWhoseConversationIsClosed:
    def test_when_it_was_closed_how_much_is_done_and_its_button(self):
        found = closed(task(plan_done=3, plan_total=5))
        assert (found.title, found.says) == (
            "“A menu for the shop”, a task in Website",
            "Its conversation was closed 2 days ago. 3 of 5 parts of its plan are done.")
        assert (found.project, found.name, found.tint) == (WEBSITE, "Website", 1)
        assert found.opens == Opens("screen", "task", {"key": f"{WEBSITE}|stop:session:s1"})
        assert (found.action.id, found.action.words, found.action.confirm, found.action.opens) == (
            "next", "Reopen the conversation", f"{WEBSITE}|s1", None)

    def test_one_that_ended_without_a_word(self):
        found = closed(task(closed=None, quiet=5 * HOUR))
        assert found.says == (
            "Its conversation ended without a word. It was last active 5 hours ago.")
        assert found.action.words == "Reopen the conversation"
        assert closed(task(closed=None, quiet=None)).says == "Its conversation ended without a word."

    def test_one_of_which_nobody_knows_when_it_was_closed(self):
        row = task()
        row.hosts[0].attention = None
        assert closed(row).says == "Its conversation is closed."

    def test_one_that_left_no_record_at_all(self):
        """Nobody knows how it ended then, and the engine recommends nothing."""
        row = task(closed=None)
        row.hosts[0].attention = None
        found = closed(row)
        assert found.says == ("Its conversation is closed. Go on with it in a new conversation on the "
                              "Mac.")
        assert found.action is None

    def test_one_with_no_conversation_on_record(self):
        found = closed(task(hosts=[], closed=None))
        assert found.says == ("No conversation of it is known. Go on with it in a new conversation on "
                              "the Mac.")
        assert found.action is None

    @pytest.mark.parametrize("said, button, says", [
        (2 * DAY, "Reopen the conversation", "Look on the Mac before you reopen it."),
        (None, None, "To know, look on the Mac.")])
    def test_one_of_which_nobody_can_tell(self, said, button, says):
        found = closed(task(alive=None, closed=said))
        assert found.says == (
            f"It cannot be told whether its conversation is still open. {says}")
        assert (found.action.words if found.action else None) == button

    def test_another_step_than_to_reopen_it_is_its_button_and_the_way_on_is_said(self):
        """Its record says that it still works; the engine then shows what it was told."""
        row = task(alive=None, closed=None, quiet=None,
                   pipeline=PipelineView("tdd", "green", last_test={"passed": False, "failed": 2},
                                         last_scoped={"selectors": ["a"], "recorded": True}))
        row.hosts[0].attention = {"turn": "running"}
        found = closed(row)
        assert found.says == ("It cannot be told whether its conversation is still open. To know, look "
                              "on the Mac.")
        assert found.action.words == "Run the tests again"

    def test_the_line_brings_it_back(self):
        """A start that follows it though no task on the line has it any more."""
        for paused, says in ((None, "it reopens by itself."),
                             ({"reason": "x", "by": "user"}, "it reopens once you resume the project.")):
            mac = Mac(task(), chain={WEBSITE: {"current": [start(None, "s1")], "paused": paused}})
            found = mac.look()
            assert found.closed[0].says == f"Its conversation closed, and {says}"
            assert found.closed[0].action is None
            assert found.says == (f"{FIRST} One task’s conversation reopens once you resume Website." if paused else (
                "No calls for you here. These things stayed behind. If you do nothing, one task’s "
                "conversation reopens by itself."))

    def test_a_name_that_is_no_plain_word_is_not_said(self):
        assert closed(task(name="src/app.py")).title == "A task in Website"

    @pytest.mark.parametrize("row, chain", [
        (task(alive=True, closed=None, quiet=60), {}),
        (task(), on_the_line("s1", WEBSITE)),
        (task(asks=1), {}), (task(stranded=True), {}),
        (task(alive=True, closed=None, quiet=60, state="merged", stage="landed"), {})],
        ids=["it is open", "its stop leads to it", "it asks something", "its folder is gone",
             "it has landed and is open"])
    def test_one_that_something_else_leads_to_is_not_listed(self, row, chain):
        mac = Mac(row, chain=chain)
        assert mac.look().closed == mac.look().landed == ()
        assert leftovers.count(mac.reads()) is None


class TestATaskThatHasLanded:
    def test_when_what_is_left_and_its_button(self):
        found = put_away(landings={f"{BILLING}|s2": NOW - DAY})
        assert (found.title, found.says) == (
            "“Round the totals”, a task in Billing",
            "It landed yesterday. Its folder and branch are still on the Mac.")
        assert (found.action.words, found.action.confirm) == (
            "Remove its folder and branch", f"{BILLING}|s2")
        assert found.opens == Opens("screen", "task", {"key": f"{BILLING}|stop:session:s2"})

    @pytest.mark.parametrize("ago, says", [
        (HOUR, "It landed today."), (5 * DAY, "It landed 5 days ago."), (None, "It has landed.")])
    def test_when_is_said_as_far_as_it_is_known(self, ago, says):
        landings = {} if ago is None else {f"{BILLING}|s2": NOW - ago}
        assert put_away(landings=landings).says.startswith(f"{says} Its folder")

    def test_its_folder_is_gone(self):
        assert put_away(landed(stranded=True)).says == (
            "It has landed. Its folder is gone from the Mac already; its branch may still be there.")

    def test_one_that_never_had_a_folder_has_nothing_to_remove(self):
        found = put_away(landed(worktree=None, branch=None))
        assert found.says == ("It has landed. It has no folder of its own, so nothing of it is to be "
                              "removed here.")
        assert found.action is None

    def test_nobody_can_tell_whether_its_conversation_is_open(self):
        found = put_away(landed(alive=None))
        assert found.says.endswith(
            "still on the Mac. It cannot be told whether its conversation is still open.")
        assert found.action.words == "Remove its folder and branch"

    def test_it_is_listed_on_its_line_too(self):
        """Its stop is among the finished ones then, not around now."""
        assert put_away(chain=on_the_line("s2", BILLING)).action is not None

    def test_where_nothing_here_removes_it_where_is_said(self):
        tests = PipelineView("tdd", "green", last_test={"passed": False, "failed": 2})
        for more, button in (({}, None), ({"last_scoped": {"selectors": ["a"], "recorded": True}},
                                         "Run the tests again")):
            found = put_away(landed(pipeline=dataclasses.replace(tests, **more)))
            assert found.says == ("It has landed. Its folder and branch are still on the Mac. Remove "
                                  "them on the Mac.")
            assert (found.action.words if found.action else None) == button
        gone = put_away(landed(pipeline=tests, stranded=True))
        assert gone.says.endswith("may still be there. Put it away on the Mac.")


def test_every_sentence_of_a_task_is_plain_and_none_is_an_old_word():
    rows = [task(), task("s3", alive=None), task("s4", hosts=[], closed=None), landed(),
            landed("s5", stranded=True), landed("s6", worktree=None)]
    found = Mac(*rows).look()
    said = [text for one in (*found.closed, *found.landed) for text in (one.title, one.says)]
    assert len(said) == 12 and all(map(plain, said)) and old_words(said) == []


class TestTerminalHasToBeStartedAnew:
    def test_a_conversation_says_so_while_it_is_open(self):
        assert one(talk(inherited_env=["COLORTERM"])).says == f"{QUIET} {ANEW}"
        assert one(talk(inherited_env=[])).says == QUIET

    def test_after_why_it_cannot_be_closed_too(self):
        found = one(talk(inherited_env=["COLORTERM"], rooted_here=False))
        assert found.says.endswith(f"Close it on the Mac. {ANEW}")


class TestTheFirstLine:
    def test_something_is_left(self):
        found = Mac(talk(), folder()).look()
        assert (found.says, found.unread) == (FIRST, None)

    def test_nothing_is_left(self):
        found = Mac().look()
        assert found.says == "No calls for you here. Nothing is left over."
        assert (found.unread, found.how, found.technical) == (None, None, ())

    def test_an_open_conversation_keeps_the_next_task_of_its_project_from_starting(self):
        found = Mac(talk(), folder(), chain=held()).look()
        assert found.says == ("No calls for you here. But no task starts by itself in Website while "
                              "a conversation is open there.")

    def test_and_so_in_two_projects(self):
        found = Mac(talk(), talk("h-2", BILLING), chain={**held(), **held(BILLING)}).look()
        assert "no task starts by itself in Billing and Website while" in found.says

    @pytest.mark.parametrize("rows, chain", [
        ((talk(),), {}), ((talk(alive=False),), held()), ((talk("h-2", BILLING),), held())],
        ids=["it has nothing to come", "it is closed", "it is another project's"])
    def test_one_that_holds_nothing_is_not_said_to(self, rows, chain):
        assert Mac(*rows, chain=chain).look().says == FIRST

    def test_the_one_that_holds_it_asks_something_and_is_not_in_the_list(self):
        found = Mac(asking(), chain=held()).look()
        assert found.conversations == ()
        assert found.says == ("No task starts by itself in Website while a conversation is open there, "
                              "and that one asks you something: its card is above the lines.")

    def test_that_card_is_there(self):
        mac = Mac(asking(), chain=held())
        lent = type("Lent", (), {"heard": staticmethod(lambda key: ((), True, True))})()
        (card,) = taskcards.cards(mac.reads(), lent, ())
        assert (card.kind, card.project) == ("permission", WEBSITE)

    def test_one_in_which_something_is_wrong_is_not_said_to_ask(self):
        row = asking()
        row.hosts[0].attention = {"turn": "ended", "degraded": {"since": "2026-12-16T10:00:00+00:00"}}
        mac = Mac(row, chain=held())
        assert [sign.kind for sign in mac.reads().calls[0].causes] == ["error"]
        assert mac.look().says == (
            "No task starts by itself in Website while a conversation is open there, and that one "
            "needs you to look: its card is above the lines.")

    def test_one_asks_and_another_is_left_over(self):
        mac = Mac(asking(), talk("h-2", BILLING), chain={**held(), **held(BILLING)})
        assert mac.look().says == (
            "No task starts by itself in Billing and Website while a conversation is open there. The "
            "one in Website asks you something: its card is above the lines.")

    def test_two_that_ask(self):
        for rows, where in (((asking(), asking("h-2", BILLING)), "Billing and Website"),
                            ((asking(), asking("h-2")), "Website")):
            chain = {**held(), **(held(BILLING) if "Billing" in where else {})}
            assert Mac(*rows, chain=chain).look().says == (
                f"No task starts by itself in {where} while a conversation is open there, and those "
                "ask you something: their cards are above the lines.")

    def test_where_one_asks_and_another_does_not_the_list_has_what_holds_the_project(self):
        found = Mac(asking(), talk("h-2"), chain=held()).look()
        assert len(found.conversations) == 1
        assert found.says == ("No calls for you here. But no task starts by itself in Website while "
                              "a conversation is open there.")

    def test_a_project_that_cannot_be_read(self):
        found = Mac(talk(), folder(), unread=[BILLING]).look()
        assert found.says == FIRST
        assert found.unread == "What is left over in Billing cannot be read now."

    def test_nothing_is_left_in_what_can_be_read(self):
        found = Mac(unread=[BILLING]).look()
        assert found.says == "No calls for you here. Nothing is left over in the other project."
        assert found.unread == "What is left over in Billing cannot be read now."

    def test_a_project_whose_tasks_alone_cannot_be_read(self):
        """Its line is torn; what outlived a task is read all the same."""
        torn = {BILLING: {"error": "torn", "error_from": "queue"}}
        found = Mac(folder(), landed(), chain=torn).look()
        assert (found.says, len(found.folders), found.landed) == (FIRST, 1, ())
        assert found.unread == "Which tasks of Billing stayed behind cannot be read now."
        assert Mac(chain=torn).look().says == (
            "No calls for you here. Nothing is left over in the other project.")
        both = Mac(chain=torn, unread=[WEBSITE]).look()
        assert both.says == "No calls for you here. Nothing is left over in what can be read."
        assert both.unread == ("What is left over in Website cannot be read now. Which tasks of Billing "
                               "stayed behind cannot be read now.")

    def test_several_that_cannot_be_read(self):
        found = Mac(unread=[BILLING, WEBSITE], projects=NAMES).look()
        assert found.unread == "What is left over in Billing and Website cannot be read now."
        assert "in the other project." in found.says

    def test_no_project_can_be_read(self):
        found = Mac(unread=[BILLING, WEBSITE]).look()
        assert (found.says, found.unread, found.how) == (
            "What is left over cannot be read now. Oracle asks again by itself.", None, None)


class TestTheLists:
    def test_those_that_can_be_closed_first_then_the_longest_quiet(self):
        rows = [talk("h-1", quiet=60), talk("h-2", quiet=2 * HOUR), talk("h-3", quiet=3 * DAY),
                talk("h-4", quiet=5 * DAY, rooted_here=False), talk("h-5", quiet=None),
                talk("h-6", quiet=HOUR, alive=False)]
        found = Mac(*rows).look()
        assert [row.key.rpartition(":")[2] for row in found.conversations] == [
            "h-3", "h-2", "h-4", "h-6", "h-1", "h-5"]

    @pytest.mark.parametrize("many, more", [(1, None), (3, None), (4, "1 more"), (5, "2 more")])
    def test_three_and_then_how_many_more(self, many, more):
        rows = [talk(f"h-{n}") for n in range(many)] + [folder(f"/work/f{n}") for n in range(many)]
        rows += [task(f"s{n}") for n in range(many)] + [landed(f"t{n}") for n in range(many)]
        found = Mac(*rows).look()
        assert (len(found.closed), len(found.landed)) == (many, many)
        assert (found.more_closed, found.more_landed) == (more, more)
        assert (found.shown, len(found.conversations), len(found.folders)) == (3, many, many)
        assert (found.more_conversations, found.more_folders) == (more, more)

    def test_the_tasks_something_can_be_done_with_first_then_the_longest_quiet(self):
        rows = [task("s1", quiet=HOUR), task("s2", quiet=3 * DAY), task("s3", hosts=[], closed=None),
                task("s4", quiet=None)]
        assert [row.key.rpartition("|")[2] for row in Mac(*rows).look().closed] == [
            "s2", "s1", "s4", "s3"]

    @pytest.mark.parametrize("rows, how", [
        ((talk(), folder(), landed()), "{folder} Closing and removing always ask first."),
        ((talk(), folder()), "{folder} Closing always asks first."),
        ((talk(),), "Closing always asks first."), ((landed(),), "Removing always asks first."),
        ((folder(),), "{folder}"), ((talk(alive=False),), None), ((task(),), None),
        ((landed(worktree=None),), None)])
    def test_how_each_kind_goes(self, rows, how):
        """Each only where there is such a thing."""
        how = how and how.replace("{folder}", "A folder without a task is removed at the Mac.")
        assert Mac(*rows).look().how == how

    def test_ids_and_branches_stand_in_the_technical_details_alone(self):
        found = Mac(talk("a1b2c3d4", name="mend-the-header"), folder()).look()
        assert [(d.name, d.value) for d in found.technical] == [
            ("“Mend the header”, a conversation in Website", "a1b2c3d4"),
            ("A folder in Billing", "billing-old, session/old")]
        for row in (*found.conversations, *found.folders):
            assert plain(row.title) and plain(row.says)

    def test_a_tasks_id_and_branch_stand_there_too(self):
        found = Mac(task(), landed(branch=None)).look()
        assert [(d.name, d.value) for d in found.technical] == [
            ("“A menu for the shop”, a task in Website", "s1, session/s1"),
            ("“Round the totals”, a task in Billing", "s2")]

    def test_a_folder_with_no_branch_goes_by_its_name(self):
        assert [d.value for d in Mac(folder(branch=None)).look().technical] == ["billing-old, on no branch"]


class TestTheCount:
    def test_it_says_how_many_and_opens_the_screen(self):
        found = leftovers.count(Mac(*(talk(f"h-{n}") for n in range(5)), folder("/a"), folder("/b")).reads())
        assert (found.id, found.says, found.opens) == (
            "leftovers", "7 leftovers, nothing is asked", Opens("screen", "leftovers", {}))

    def test_it_counts_the_tasks_of_both_lists(self):
        reads = Mac(task(), landed(), folder()).reads()
        assert leftovers.count(reads).says == "3 leftovers, nothing is asked"

    def test_there_is_none_where_nothing_is_left_or_all_that_is_calls(self):
        assert leftovers.count(Mac().reads()) is None
        assert leftovers.count(Mac(asking()).reads()) is None


@pytest.mark.parametrize("seconds", [HOUR, 1.99 * HOUR, 47 * HOUR, 2 * DAY, 40 * DAY])
def test_how_long_is_said_as_a_line_says_it(seconds):
    assert f"quiet for {linewords.span(seconds)}." in one(talk(quiet=seconds)).says


def test_the_module_says_none_of_the_old_words():
    assert old_words(in_the_source_of(leftovers)) == []


# -- over the web agent's routes ----------------------------------------------------------


@pytest.fixture
def mac(tmp_path):
    """A Mac whose one conversation no task has any more, and one folder."""
    made = TaskMac(tmp_path, never_landed=lambda path: 1, current=[], entries=[])
    (row,) = recommend.assess([ProjectSnapshot(
        ProjectEntry(BILLING, "/work/billing", "Billing", "x"), [talk(HOST, BILLING)])], NOW)["projects"][0]["rows"]
    (left,) = recommend.assess([ProjectSnapshot(
        ProjectEntry(BILLING, "/work/billing", "Billing", "x"), [folder()])], NOW)["projects"][0]["rows"]
    row["hosts"][0]["attention"] = made.row["hosts"][0]["attention"]
    row["recommendation"]["cwd"] = str(tmp_path)        # a step runs only in a folder that is there
    made.rows[:] = [row, left]
    return made


class TestTheRoute:
    def test_what_the_app_reads(self, mac):
        mac.talk.conversations[HOST] = talked(
            ("assistant", "The contact form is live. More follows."), ("user", "Close it then."))
        status, found = mac.ask_app("/leftovers")
        assert status == 200
        (row,), (left,) = found["conversations"], found["folders"]
        assert (row["title"], row["last"]) == (
            "A conversation in Billing", "Last said: “The contact form is live.”")
        assert left["says"] == "No task uses it. 1 change in it never landed."
        assert row["key"] == f"{BILLING}|host:{HOST}"

    def test_the_feature_has_the_screen_and_the_count(self, mac):
        assert mac.made.screens == ("task", "conversation", "leftovers")
        (count,) = mac.made.counts(mac.reader.read())
        assert count.says == "2 leftovers, nothing is asked"

    def test_its_answer_is_not_packed(self, mac):
        (endpoint,) = [one for one in mac.made.routes.endpoints if one.route.path.endswith("/leftovers")]
        assert not endpoint.packs

    def asks(self, mac) -> dict:
        """The sheet its button opens."""
        (row,) = mac.ask_app("/leftovers")[1]["conversations"]
        status, asked = mac.ask_app("/confirm", key=row["action"]["confirm"])
        assert status == 200 and mac.ran == []
        return asked

    def yes(self, mac, asked):
        return mac.ask_app("/act", {"key": asked["key"], "nonce": asked["nonce"]})

    def test_closing_it_asks_first(self, mac):
        asked = self.asks(mac)
        assert (asked["title"], asked["run"], asked["ends"]) == (
            "Close this conversation?", "Close the conversation", ["The conversation in Billing"])
        assert asked["place"].startswith("In Billing")
        assert asked["sentence"] == (
            "The agent ends, and then its place on the Mac closes. The conversation is kept there "
            "and can be opened again. No task uses it, and that is looked at once more when you "
            "confirm.")
        assert [d["name"] for d in asked["technical"]][:2] == ["Command", "Folder"]
        status, _ = self.yes(mac, asked)
        assert status == 200
        assert mac.ran[0][:4] == ("invariant", "oracle", "close-host", HOST)

    def test_giving_it_its_task_has_the_sheet_that_step_has_everywhere(self, mac):
        mac.rows[0]["recommendation"].update(argv=["invariant", "session", "adopt", HOST, "--id", "s4"])
        assert self.asks(mac)["title"] == stepwords.STEPS["adopt"].ask

    @pytest.mark.parametrize("became, says", [
        ({"kind": "info", "argv": []},
         "It is not as it was when you looked, so it was left alone. Nothing was done."),
        ({"argv": ["invariant", "oracle", "close-host", HOST, "--pid", "9"]},
         "It is not as it was when you looked, so it was left alone. Nothing was done."),
        (None, "It is not there any more. Nothing was done.")],
        ids=["it was used since", "another program is in it", "it is gone"])
    def test_one_that_is_not_as_it_was_is_left_alone(self, mac, became, says):
        asked = self.asks(mac)
        if became is None:
            del mac.rows[0]
        else:
            mac.rows[0]["recommendation"].update(became)
        assert self.yes(mac, asked) == (409, says) and mac.ran == []

    @pytest.mark.parametrize("ends, headline, line, why", [
        ((0, closehost.OUTCOMES["closed_tab"]), "Done", "The conversation is closed.", None),
        ((0, closehost.OUTCOMES["not_allowed"]), "Done",
         deedwords.LEFT_OPEN, None),
        ((1, "nothing was done: a live invariant session uses this Claude window now (B, session s)"),
         "It did not close", None, "A task uses it now, so it was left open. Nothing was done. " + BY_1),
        ((1, "nothing was done: process 3 now belongs to another Claude session"), "It did not close",
         None, "Another conversation is in its place now, so it was left alone. Nothing was done. " + BY_1),
        ((1, "Claude did not exit within 10 s of being asked to; nothing else was done."),
         "It did not close", None,
         "The agent did not end in time, so the conversation is still open. " + BY_1)],
        ids=["closed", "its tab is still open", "a task uses it", "another is in its place",
             "it did not end in time"])
    def test_what_became_of_it(self, mac, ends, headline, line, why):
        mac.ends = ends
        _, begun = self.yes(mac, self.asks(mac))
        status, job = mac.ask_app("/job", id=begun["id"])
        assert (status, job["headline"], job["why"]) == (200, headline, why)
        assert line is None or job["line"].startswith(f"{line} It took ")

# -- what is asked of git -------------------------------------------------------------------


class TestWhatNeverLanded:
    def test_a_folder_is_asked_about_as_it_is_now(self, repo, tmp_path):  # noqa: F811
        sh(repo, "checkout", "-q", "master")
        tree = tmp_path / "old"
        sh(repo, "worktree", "add", "-q", str(tree), "work")
        assert task_wiring.never_landed(str(tree)) == 0
        write(tree, "new.py", "n\n")
        assert task_wiring.never_landed(str(tree)) == 1

    def test_what_landed_is_told_by_the_main_copys_branch(self, repo, tmp_path):  # noqa: F811
        tree = tmp_path / "old"
        sh(repo, "worktree", "add", "-q", "-b", "side", str(tree))
        write(tree, "one.py", "1\n")
        sh(tree, "add", "-A")
        sh(tree, "commit", "-qm", "one")
        assert task_wiring.never_landed(str(tree)) == 1
        sh(repo, "merge", "-q", "--ff-only", "side")
        assert task_wiring.never_landed(str(tree)) == 0

    def test_where_it_cannot_be_told_there_is_no_answer(self, repo, tmp_path):  # noqa: F811
        never = task_wiring.never_landed
        assert never(str(tmp_path / "gone")) is None
        tree = tmp_path / "old"
        sh(repo, "worktree", "add", "-q", "-b", "side", str(tree))
        sh(repo, "checkout", "-q", "--detach")
        assert never(str(tree)) is None
