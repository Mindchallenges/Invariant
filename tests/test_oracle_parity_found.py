"""What going through every table of today's page brought to light, as the app says it now
(ADR-045 I27, the third round): each a line, a sentence or a technical detail that page has
and the app did not. ``tests/parity_*`` name these tests for it.
"""

from __future__ import annotations

import pytest
from app_words import old_words
from tasks_page import TaskMac, step
from test_oracle_leftovers import WEBSITE, Mac, folder, landed, one, talk, task
from test_oracle_parity_lines import Stepping
from test_oracle_reads import (
    BILLING,
    DAY,
    HOUR,
    NOW,
    billing,
    entry,
    idle,
    iso,
    lost,
    row,
    signal,
    start,
)

from invariant.core.plainwords import plain
from invariant.oracle import (
    actionroutes,
    chainstep,
    chainview,
    deeds,
    deedwords,
    hostcards,
    linescreens,
    moments,
    ownalerts,
    slots,
    stepwords,
    stopsheet,
    talkwords,
    taskwords,
)
from invariant.oracle import (
    talk as talking,
)
from invariant.oracle.contract.actions import Act
from invariant.oracle.hostcards import Dropped, HostCards, Unheard
from invariant.oracle.newtalk import STANDS
from invariant.oracle.reads import Older

#: The first line of the leftovers, up to what happens if one does nothing.
LEFT = "No calls for you here. These things stayed behind"
UNDER_WAY = [entry("Q1", state="started", session="s1"), entry("Q2")]
PAUSED = {"reason": "lunch", "by": "user"}


def named(details) -> dict[str, str]:
    return {one.name: one.value for one in details}


def sheet(machine, stop):
    return stopsheet.sheet(machine.read(), f"{BILLING}|stop:{stop}", lambda subject: ())


# -- the first line of the leftovers: what happens if one does nothing ---------------------------------


def followed(session="s1", project=WEBSITE, **more) -> dict:
    """The line follows it, though no task on the line has it any more."""
    return {project: {"current": [start(None, session, **more)]}}


class TestWhatHappensIfNothingIsDone:
    @pytest.mark.parametrize("more", [
        {}, {"lost": lost("again", due=NOW + 900)}, {"lost": lost("again", due=NOW - 5)},
        {"starting": True}], ids=["closed just now", "the next try is not due yet", "it is", "it opens"])
    def test_one_that_reopens_by_itself(self, more):
        assert Mac(task(), chain=followed(**more)).look().says == (
            f"{LEFT}. If you do nothing, one task’s conversation reopens by itself.")

    def test_and_nothing_happens_to_the_rest(self):
        for rest in (folder(), talk(), landed()):
            assert Mac(task(), rest, chain=followed()).look().says == (
                f"{LEFT}. If you do nothing, one task’s conversation reopens by itself, and nothing "
                "happens to the rest.")

    def test_several_do(self):
        chain = {WEBSITE: {"current": [start(None, "s1"), start(None, "s3")]}}
        assert Mac(task(), task("s3"), folder(), chain=chain).look().says == (
            f"{LEFT}. If you do nothing, the conversations of 2 tasks reopen by themselves, and nothing "
            "happens to the rest.")

    def test_one_of_which_nobody_can_tell(self):
        assert Mac(task(alive=None), chain=followed()).look().says == (
            f"{LEFT}. If you do nothing, one task’s conversation reopens by itself if it is closed.")

    @pytest.mark.parametrize("more", [
        {"lost": lost("spent")}, {"spent": True}, {"lost": lost("no_conversation")}],
        ids=["three tries did not hold", "the third just closed again", "nothing of it was kept"])
    def test_one_oracle_opens_no_more(self, more):
        assert Mac(task(), chain=followed(**more)).look().says == (
            f"{LEFT}, and nothing happens if you leave them.")

    def test_a_line_that_starts_nothing_by_itself_reopens_it_all_the_same(self):
        chain = {WEBSITE: {**followed()[WEBSITE], "idle": None, "entries": [entry("Q9", mode="propose")]}}
        assert "reopens by itself." in Mac(task(), chain=chain).look().says

    def test_in_a_paused_project_nothing_until_it_is_resumed(self):
        chain = {WEBSITE: {**followed()[WEBSITE], "paused": PAUSED}}
        assert Mac(task(), folder(), chain=chain).look().says == (
            f"{LEFT}, and nothing happens if you leave them. One task’s conversation reopens once you "
            "resume Website.")

    def test_in_two_of_them(self):
        chain = {WEBSITE: {**followed()[WEBSITE], "paused": PAUSED},
                 BILLING: {**followed("s3", BILLING)[BILLING], "paused": PAUSED}}
        assert Mac(task(), task("s3", BILLING), chain=chain).look().says == (
            f"{LEFT}, and nothing happens if you leave them. The conversations of 2 tasks reopen once "
            "you resume their projects, Billing and Website.")

    def test_one_by_itself_and_one_once_you_resume(self):
        chain = {WEBSITE: followed()[WEBSITE],
                 BILLING: {**followed("s3", BILLING)[BILLING], "paused": PAUSED}}
        assert Mac(task(), task("s3", BILLING), chain=chain).look().says == (
            f"{LEFT}. If you do nothing, one task’s conversation reopens by itself. One task’s "
            "conversation reopens once you resume Billing.")

    def test_beside_what_an_open_conversation_holds(self):
        holds = {BILLING: {"entries": [entry("Q1")], "idle": idle(window={"name": None, "session": None})}}
        found = Mac(task(), talk("h-2", BILLING), chain={**followed(), **holds}).look()
        assert found.says == (
            "No calls for you here. But no task starts by itself in Billing while a conversation is open "
            "there. If you do nothing, one task’s conversation reopens by itself.")

    def test_one_that_has_landed_comes_back_no_more(self):
        assert Mac(landed(), chain=followed("s2", BILLING)).look().says == (
            f"{LEFT}, and nothing happens if you leave them.")

    def test_what_its_task_says_of_a_third_try_that_closed_again(self, tmp_path):
        """The engine needs a minute to say so itself."""
        mac = TaskMac(tmp_path, host={"alive": False}, current=[start(spent=True)])
        assert mac.look().says.startswith("Its conversation is closed, so nothing is under way.")
        machine = billing(UNDER_WAY, [start(spent=True)], [row(alive=False)])
        assert "itself" in sheet(machine, "Q1").means[0] and sheet(machine, "Q1").kind == "stuck"


def test_the_chain_says_when_its_tries_are_spent():
    three = [{"at_epoch": NOW}] * 3
    assert [chainview._current({"id": "C1", "reopens": tries})["spent"]
            for tries in ([], three[:2], three)] == [False, False, True]


# -- a start, and a conversation that is gone -------------------------------------------------------------


GONE = {"lost": lost("again", due=NOW + 300), "tries": 2, "name": "round-the-sums"}


class TestAStartUnderTheTechnicalDetails:
    def test_of_a_task_whose_conversation_is_gone(self, tmp_path):
        mac = TaskMac(tmp_path, host={"alive": False}, signals=[signal("host_gone")],
                      current=[start(**GONE)])
        found = named(mac.look().technical)
        assert {name: found[name] for name in (
            "Start", "Opened as", "Conversation gone since", "Why it is gone", "Tries to reopen it",
            "Next try")} == {
            "Start": "C1, running", "Opened as": "round-the-sums",
            "Conversation gone since": moments.at(NOW - HOUR), "Why it is gone": "again",
            "Tries to reopen it": "2", "Next try": moments.at(NOW + 300)}

    def test_and_of_its_stop(self):
        machine = billing(UNDER_WAY, [start(**GONE)], [row(alive=False)])
        found = named(sheet(machine, "Q1").technical)
        assert (found["Start"], found["Opened as"], found["Next try"]) == (
            "C1, running", "round-the-sums", moments.at(NOW + 300))
        assert (found["Why it is gone"], found["Tries to reopen it"]) == ("again", "2")

    def test_where_no_try_comes_any_more(self):
        machine = billing(UNDER_WAY, [start(lost=lost("spent"), tries=3)], [row(alive=False)])
        assert named(sheet(machine, "Q1").technical)["Next try"] == "none"

    def test_one_that_is_open_has_its_start_alone(self):
        found = named(sheet(billing(UNDER_WAY, [start()], [row()]), "Q1").technical)
        assert found["Start"] == "C1, running" and "Next try" not in found
        assert "Tries to reopen it" not in found


# -- before a yes, and after it --------------------------------------------------------------------------


@pytest.fixture
def mac(tmp_path):
    return Stepping(tmp_path)


def asked(mac, name):
    return mac.ask("/confirm", key=mac.key(name), note="It has two handles.").value


class TestBeforeAYes:
    def test_removing_a_folder_and_a_branch_cannot_be_undone(self, mac):
        assert asked(mac, "teardown").sentence == (
            "Its work has landed, so neither is needed any more. This cannot be undone.")

    @pytest.mark.parametrize("name", [name for name in stepwords.STEPS if name != "teardown"])
    def test_no_other_step_says_so(self, mac, name):
        assert "undone" not in asked(mac, name).sentence

    @pytest.mark.parametrize("name", stepwords.STEPS)
    def test_as_whom_it_runs(self, mac, name):
        assert named(asked(mac, name).technical)["Runs as"] == (
            "you on the Mac, without the marks of another conversation")

    def test_a_folder_that_is_gone_is_not_among_what_goes(self, mac):
        key = mac.key("teardown")
        assert [one.split(" of ")[0] for one in asked(mac, "teardown").ends] == ["The folder", "The branch"]
        mac.row["stranded"] = True
        assert [one.split(" of ")[0] for one in mac.ask("/confirm", key=key).value.ends] == ["The branch"]

    def test_for_how_long_a_conversation_is_quiet_that_would_close(self):
        shown = stepwords.WORDING.step(
            {"kind": "host", "last_activity": NOW - 2 * DAY}, "Website",
            ("invariant", "oracle", "close-host", "h-1"), "run", "/", {}, None, now=NOW)
        assert shown["deletes"] == ["The conversation in Website, quiet for 2 days"]
        for last in (None, NOW - 5):
            (ends,) = stepwords.WORDING.step(
                {"kind": "host", "last_activity": last}, "Website",
                ("invariant", "oracle", "close-host", "h-1"), "run", "/", {}, None, now=NOW)["deletes"]
            assert ends == "The conversation in Website"


class TestHowLongItTook:
    def job(self, mac, name, seconds=2.4, status=0):
        shown = asked(mac, name)
        ticks = iter([10.0, 10.0 + seconds])
        mac.asked.remote.timer = lambda: next(ticks)
        mac.asked.status = status
        return mac.ask("/act", Act(mac.key(name), shown.nonce)).value

    @pytest.mark.parametrize("name", [name for name in stepwords.STEPS if not name.startswith("resume")])
    def test_a_step_that_ran(self, mac, name):
        assert self.job(mac, name).line == f"{stepwords.STEPS[name].done} It took 3 s."

    @pytest.mark.parametrize("name", stepwords.STEPS)
    def test_one_that_failed(self, mac, name):
        assert self.job(mac, name, status=1).line == (
            f"{stepwords.STEPS[name].failure} It stopped after 3 s.")

    def test_nothing_of_one_that_only_opened_a_terminal(self, mac):
        assert " s." not in self.job(mac, "resume").line

    def test_nothing_while_it_runs(self, mac):
        mac.asked.later = True
        assert self.job(mac, "tests").line == "Run the tests again"

    def test_after_what_a_close_did_too(self):
        told = {"headline": "Done", "line": "x", "outcome": "closed its tab in Terminal.",
                "took": "It took 3 s.", "why": ""}
        body = {"id": "j", "state": "done", "ok": True, "words": told}
        assert actionroutes.job(body).line.endswith(" It took 3 s.")

    def test_an_action_of_the_lines_that_failed(self):
        job = {"argv": [], "action": "pause", "state": "done", "ok": False, "elapsed": 0.2, "id": "j"}
        words = {**stepwords.WORDING.told(job), "why": "", "outcome": ""}
        assert actionroutes.job({**job, "words": words}).line == "Pause. It stopped after 1 s."


# -- a task that waits for something else as well ----------------------------------------------------------


def waiting(*unmet):
    """The sheet and what is said after its yes, of a task that stops waiting for one of them."""
    machine = billing([entry("Q5", state="failed"), entry("Q6", unmet=list(unmet))])
    state = machine.chains["projects"][BILLING]
    state["digest"] = "d1g"
    state["offered"] = deeds.offered(state)
    key = machine.project().offer("unwait", "Q6")
    derived = chainview.derive(machine.chains, machine.document, key, "/", titles=lambda *_: "Tax table")
    told = stepwords.WORDING.told({"argv": list(derived.argv), "action": "unwait", "state": "done",
                                   "ok": True, "elapsed": 1.0})
    return stepwords.WORDING.chain(derived), told["line"]


class TestATaskThatStopsWaiting:
    def test_for_all_it_waited_for(self):
        shown, after = waiting(("Q5", "never"))
        assert shown["title"].endswith("without waiting?")
        assert shown["sentence"] == ("It no longer waits for what it waits for now, and starts when its "
                                     "turn comes. Nothing starts now.")
        assert after == "It waits for nothing any more, and starts when its turn comes."

    def test_for_one_thing_and_not_for_the_other(self):
        shown, after = waiting(("Q5", "never"), ("IDEA_3", "pending"))
        assert shown["title"].startswith("Let ") and shown["title"].endswith("wait for this no longer?")
        assert shown["sentence"] == (
            "It no longer waits for the one thing that would hold it for ever. What else it waits for "
            "stays, and it starts once that is done and its turn comes. Nothing starts now.")
        assert after == "It waits for that no longer. What else it waits for stays."

    def test_several_that_stop_waiting_for_one_thing(self):
        assert deedwords.done("unwait_behind", ("invariant", "queue", "unwait", "Q1", "--on", "Q5")) == (
            "They wait for that no longer. What else they wait for stays, and each starts when its turn "
            "comes.")

    def test_one_that_cannot_be_asked_that_any_more(self):
        """It waits for nothing then, or for more than one yes can say."""
        assert actionroutes.refusal({"error": deeds.DEEDS["unwait"].refused}) == (
            "What it waits for has changed since you looked. Nothing was done.")

    def test_todays_page_keeps_its_words(self):
        assert deeds.DEEDS["unwait"].sentence == (
            "It no longer waits for what it waits for now, and starts when its turn comes. Nothing "
            "starts now.")


# -- the Mac's own ------------------------------------------------------------------------------------------


def cards(**stands):
    found = HostCards(dict, watched=lambda: True, unheard=lambda: Unheard(**stands))
    return list(found.cards(billing().read()))


class TestAlertsThatWereLost:
    def test_on_which_device_since_when_and_that_it_is_done_there(self):
        (card,) = cards(lost=(Dropped("Ada’s iPhone", NOW - DAY),))
        assert card.says == (
            "Alerts reach no device. They have been lost on Ada’s iPhone since yesterday.")
        assert card.where == "They can be turned on again only in Oracle on that device."
        assert card.action.words == "Open this device’s settings"
        assert card.action.opens.to == "settings"

    def test_on_two(self):
        (card,) = cards(lost=(Dropped("Ada’s iPhone", NOW - DAY), Dropped("Ada’s Mac", NOW - 4 * DAY)))
        assert card.says.endswith(
            "They have been lost on Ada’s iPhone since yesterday and on Ada’s Mac since 12 Dec.")
        assert card.where == "They can be turned on again only in Oracle on those devices."

    def test_where_nobody_knows_since_when(self):
        (card,) = cards(lost=(Dropped("Ada’s iPhone", None),))
        assert card.says.endswith("They were lost on Ada’s iPhone.")

    def test_where_they_cannot_be_turned_on_that_is_said_and_no_button(self):
        for why, says in hostcards.WHY.items():
            (card,) = cards(lost=(Dropped("Ada’s iPhone", NOW),), why=why)
            assert (card.where, card.action) == (says, None)

    def test_what_says_which_part_is_missing(self):
        for says in (hostcards.WHY[hostcards.PART], ownalerts.NO_PART, ownalerts.UNREAD):
            assert says.endswith("run on the Mac: invariant doctor.")


SKEW = {"reasons": ["changed", "rules"], "started": {"digest": "a1b2"},
        "installed": {"digest": "c3d4"}, "rules": ["docs.page_size", "docs.page_level"]}


class TestAnOlderOracle:
    def test_what_it_runs_what_is_installed_and_what_it_does_not_know(self):
        machine = billing()
        machine.document["oracle"] = {"skew": SKEW}
        assert machine.read().older == Older("a1b2", "c3d4", ("docs.page_size", "docs.page_level"))
        shown = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
        assert named(shown.technical) == {
            "Oracle was started from": "a1b2", "Installed now": "c3d4",
            "Rules it does not know": "docs.page_size, docs.page_level"}

    def test_one_that_is_not_says_nothing_of_it(self):
        assert billing().read().older is None


# -- the lines -----------------------------------------------------------------------------------------------


class TestATaskThatHasLandedAndHoldsTheLine:
    @pytest.mark.parametrize("state, why", [
        ("ongoing", ("The last task has landed, and work still goes on in its conversation. Nothing starts "
                     "by itself until that is done.")),
        ("ending", ("The last task has landed, and its conversation is about to close. Nothing starts by "
                    "itself until then."))])
    def test_the_line_the_next_task_and_the_screen_say_so(self, state, why):
        machine = billing([entry("Q2")], landed=[{"entry": "Q1", "state": state, "outcome": None}])
        shown = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
        assert (shown.line.says, shown.asked) == (
            "Waiting for the last task’s conversation", f"No calls for you. {why}")
        assert sheet(machine, "Q2").means == ("It waits for its turn.", why)

    @pytest.mark.parametrize("window", [
        {"entry": "Q1", "state": "ending", "outcome": "ended"}, {"entry": "Q1", "state": "open"}])
    def test_one_that_is_over_or_kept_holds_nothing(self, window):
        machine = billing([entry("Q2")], landed=[window])
        assert machine.project().landing is None

    @pytest.mark.parametrize("state", ["ongoing", "ending"])
    def test_nothing_waits_for_it_while_tasks_run_side_by_side(self, state):
        """There the next one starts by itself, and what else holds that is said."""
        beside = {"next": "Q2", "limit": "hours", "withheld": "x", "stopped": False, "failed": 0,
                  "winding": False, "by_hand": False}
        for limit, says in (("hours", "Waiting for its service hours"), (None, "Nothing under way")):
            machine = billing([entry("Q2")], landed=[{"entry": "Q1", "state": state}],
                              beside={**beside, "limit": limit})
            shown = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
            assert shown.line.says == says
            assert "landed" not in " ".join((shown.asked, *sheet(machine, "Q2").means))
        ends = billing([entry("Q2")], landed=[{"entry": "Q1", "state": state}],
                       beside={**beside, "next": None, "limit": None, "winding": True})
        assert "The last task has landed" in sheet(ends, "Q2").means[-1]

    def test_a_task_under_way_is_what_the_line_speaks_of(self):
        machine = billing(UNDER_WAY, [start()], [row()], landed=[{"entry": "Q0", "state": "ongoing"}])
        assert linescreens.project(machine.read(), BILLING, [linescreens.contribution()]).line.says == "Under way"


def test_a_suggestion_that_cannot_be_started_now():
    beside = "Another task here is not finished yet. Once none is left, it can be started."
    suggested = [*UNDER_WAY[:1], entry("Q2", mode="propose")]
    # One under way, one whose conversation is closed, and two.
    for others, rows in (([start()], [row()]), ([start(lost=lost("spent"))], [row(alive=False)]),
                         ([start(), start("Q3", "s3")], [row(), row("s3")])):
        assert sheet(billing(suggested, others, rows), "Q2").means[-1] == beside
    assert beside not in sheet(billing(suggested[1:]), "Q2").means


def test_what_a_project_whose_starts_failed_asks():
    """Said where no card says it."""
    machine = billing([entry("Q2")], idle=idle("Q2", failed=2))
    assert linescreens.project(machine.read(), BILLING, []).asked == (
        "Your call: start the next task. Until you do, nothing here is under way.")


def test_what_an_open_conversation_holds_is_said_of_any_that_is_ready():
    machine = billing([entry("Q2"), entry("Q3")], rows=[row("s7")],
                      idle=idle("Q2", window={"name": None, "session": "s7"}))
    assert sheet(machine, "Q3").means == (
        "It waits for its turn.", "Nothing starts by itself while another conversation is open here.")


def test_a_bug_that_is_proved_first(tmp_path):
    says = slots.PROVES_FIRST
    assert says == "It proves the bug first, before anything is mended." and plain(says)
    machine = billing([entry("Q1", state="started"), entry("Q2")],
                      [start(session=None, starting=True, reproduce=True)])
    assert says in sheet(machine, "Q1").means
    assert says in TaskMac(tmp_path / "a", current=[start(reproduce=True)]).look().going
    assert says not in TaskMac(tmp_path / "b", current=[start()]).look().going


def test_what_each_task_of_a_circle_waits_for():
    machine = billing([
        entry("Q2", unmet=[("Q3", "pending"), ("IDEA_3", "pending")], held=True),
        entry("Q3", unmet=[("Q2", "pending")], held=True)],
        loops=[{"entries": ["Q2", "Q3"]}], hold={"entry": "Q2", "entries": ["Q2", "Q3"]})
    (card,) = [one for one in linescreens.front(machine.read(), [linescreens.contribution()]).waits]
    shown = stopsheet.sheet(machine.read(), card.action.opens.to, lambda subject: ())
    assert named(shown.technical) == {
        "Queue entry": "Q2, Q3", "Waits on": "Q2: Q3, IDEA_3; Q3: Q2"}


# -- a task ---------------------------------------------------------------------------------------------------


class TestATaskThatHasLanded:
    @pytest.mark.parametrize("given, says, step_", [
        ({}, "It has landed; only its folder and its branch are left.", "Remove its folder and branch"),
        ({"stranded": True}, ("It has landed; its folder is gone already, and its branch may still be "
                              "there."), "Remove its folder and branch"),
        ({"worktree": None, "branch": None}, (
            "It has landed, and has no folder of its own, so nothing of it is to be removed here."), None)])
    def test_its_screen_and_its_row_say_and_offer_the_same(self, tmp_path, given, says, step_):
        fields = {"worktree": "/work/s1", "branch": "session/s1", **given}
        signals = [{**signal("teardown_pending"), "alert": False}]
        if fields.pop("stranded", False):
            signals.append({**signal("stranded"), "alert": False})
        mac = TaskMac(tmp_path, host={"alive": False}, signals=signals, recommendation=step(
            "session", "teardown", "--id", "s1"), **fields)
        shown = mac.look()
        assert shown.says == f"No calls for you here. {says}"
        assert (shown.step.title if shown.step else None) == step_
        (row_,) = mac.ask_app("/leftovers")[1]["landed"]
        assert (row_["action"]["words"] if row_["action"] else None) == step_


def test_with_which_word_an_agent_reported(tmp_path):
    for said in ("stuck", "blocked", "needs-user"):
        mac = TaskMac(tmp_path / said, signals=[signal("stuck", "reported")],
                      report={"outcome": said, "note": None, "at": iso(NOW)})
        assert named(mac.look().technical)["What it reported"] == said
    assert "What it reported" not in named(TaskMac(tmp_path / "x").look().technical)


@pytest.mark.parametrize("reason, why", taskwords.WHY_ONLY_THERE.items())
def test_why_its_tests_can_be_run_only_there(tmp_path, reason, why):
    mac = TaskMac(tmp_path, signals=[signal("error", "tests")],
                  recommendation=step(kind="info", argv=[], reason=reason))
    assert named(mac.look().technical)["Why its tests run only there"] == why


def test_documents_that_are_free_are_kept_from_others(tmp_path):
    says = TaskMac(tmp_path, signals=[signal("docs_granted")]).look().says
    assert says == ("It can go on: the documents it needed are free now. Nothing more happens here until "
                    "you write to its agent, and until then no other task can have them.")


def test_nobody_is_asked_to_look_after_no_calls(tmp_path):
    mac = TaskMac(tmp_path, host={"alive": None}, entries=[entry("Q9")], current=[])
    shown = mac.look(f"{BILLING}|stop:session:s1")
    assert shown.says == ("No calls for you here. It cannot be told whether its conversation is still open. "
                          "To know, look on the Mac.")
    assert shown.closed in shown.says and shown.why_not in shown.says


# -- a conversation -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("what, says", [
    (talking.CHANGED_WINDOW, "Another conversation is in its place now."),
    (talking.CHANGED_PROCESS, "The agent was started anew in it."),
    (talking.CHANGED_TERMINAL, "It moved to another place on the Mac."),
    (talking.CHANGED_TURN, "The agent has begun a new turn.")])
def test_what_about_a_conversation_changed(what, says):
    send = {"id": "1", "row": "r", "kind": talking.KIND_MESSAGE, "state": talking.REFUSED,
            "reason": talking.WHY_CHANGED, "what": what, "at": NOW}
    assert talkwords.sent(send, True).says == (
        f"Not sent: the conversation has changed since you looked. {says}")


def test_every_change_there_is_has_its_words():
    assert set(talkwords.WHAT_CHANGED) == {
        value for name, value in vars(talking).items() if name.startswith("CHANGED_")}


class TestAConversationThatIsLeft:
    def test_one_that_never_had_a_task(self):
        assert one(talk(owned=False)).says == (
            "Still open on the Mac, quiet for 2 days. It never had a task.")
        assert "never" not in one(talk()).says

    def test_the_two_programs_that_claim_it_are_technical(self):
        row_ = talk(alive=None, pid=None, pid_source="conflict", pid_conflict=[
            {"source": "attention", "pid": 3, "alive": True}, {"source": "record", "pid": 4, "alive": None}])
        (detail,) = Mac(row_).look().technical
        assert detail.value == ("h-1, programs: 2 are named for it: 3 by attention; 4 by record, not known "
                                "whether it is there")

    def test_a_folder_on_no_branch(self):
        (detail,) = Mac(folder(branch=None)).look().technical
        assert detail.value == "billing-old, on no branch"


def test_one_that_cannot_be_seen_may_wait_for_a_login_or_for_trust():
    def says(seen):
        return next(one.says for one in STANDS if one.holds(False, False, seen)).format(name="“x”")

    assert says(True) == "“x” was opened, and cannot be seen from here. Look at it on the Mac."
    assert says(False) == ("“x” was opened, and cannot be seen from here. Look at it on the Mac: it may wait "
                           "there for a login, or for your word that it may work in that folder.")


# -- the week's budget ------------------------------------------------------------------------------------------


def test_when_go_ahead_was_given():
    from invariant.oracle import budget
    machine = billing(usage={"hold": None, "weekly": 62.0, "read_at": NOW - 3 * HOUR,
                             "greenlight": iso(NOW - 2 * HOUR), "cap": 80.0})
    assert budget.budget(machine.read()).last.startswith("You said so 2 hours ago. It was last 62 %")


# -- what stands on the first screen, and where -------------------------------------------------------------------


def test_the_counts_stand_on_the_first_screen(tmp_path):
    """Over the web agent's own route: each that a feature has, with what it opens."""
    mac = TaskMac(tmp_path, current=[], entries=[entry("Q9")], host={"alive": False})
    mac.chains["usage"].update(weekly=15.0)
    status, front = mac.ask_app("/lines")
    assert status == 200
    assert [(one["id"], one["says"]) for one in front["counts"]] == [
        ("allowance", "15 % of this week’s budget used"), ("leftovers", "1 leftover, nothing is asked")]


def test_a_project_it_cannot_read_says_so_on_its_line_and_why():
    from test_oracle_reads import Machine, state
    machine = Machine(state(), unread={BILLING: "its settings name a rule nobody knows"})
    shown = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
    assert (shown.line.says, shown.line.unread) == ("Cannot be read", "It cannot be read on the Mac now.")
    assert named(shown.technical) == {"Cannot be read": "its settings name a rule nobody knows"}


@pytest.mark.parametrize("state, stop, line, means", [
    (chainstep.LAUNCHING, "Its conversation opens.", "Opening a conversation",
     "A conversation opens for it on the Mac."),
    (chainstep.RUNNING, "Its conversation is open, the task has not begun.",
     "Its conversation is open, the task has not begun",
     "Its conversation is open on the Mac, and the task has not begun yet.")])
def test_one_whose_conversation_opens_and_one_that_is_open_and_has_not_begun(state, stop, line, means):
    opening = start(session=None, starting=True, state=state)
    machine = billing([entry("Q1", state="started")], [opening])
    shown = sheet(machine, "Q1")
    assert (shown.stands, shown.means[0]) == (stop, means)
    assert linescreens.project(machine.read(), BILLING, []).line.says == line


def test_of_several_only_those_that_open_are_said_to():
    def says(*states):
        named = [f"Q{n}" for n, _ in enumerate(states)]
        return linescreens.project(billing(
            [entry(one, state="started") for one in named],
            [start(one, None, starting=True, state=state) for one, state in zip(named, states, strict=True)]
        ).read(), BILLING, []).line.says
    opens, is_open = chainstep.LAUNCHING, chainstep.RUNNING
    assert says(opens, opens) == "Opening 2 conversations"
    assert says(opens, is_open) == "Opening a conversation"
    assert says(is_open, is_open) == "2 conversations are open, their tasks have not begun"


@pytest.mark.parametrize("folder_, says", [
    ("worktree", "In Billing, in the task’s own folder"), ("root", "In Billing, in its main copy")])
def test_where_a_step_runs(mac, folder_, says):
    mac.row.update({"worktree": None, "root": None, folder_: mac.cwd})
    assert asked(mac, "tests").place == says


# -- every new sentence ------------------------------------------------------------------------------------------


def test_every_new_sentence_is_in_the_apps_words():
    said = [*(says for says in taskwords.WHY_ONLY_THERE.values()), *talkwords.WHAT_CHANGED.values(),
            *hostcards.WHY.values(), slots.PROVES_FIRST, actionroutes.RUNS_AS,
            *(one.says for one in STANDS), *(one.says for one in taskwords.FIRST if "landed" in one.says)]
    assert len(said) > 15 and old_words(said) == []
