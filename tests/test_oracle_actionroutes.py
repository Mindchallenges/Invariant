"""The actions a stop's sheet adds: from an action to its command and its words,
in which state each is offered, and a confirm and a job as the app reads them
(ADR-045 I7). The chain's read is the recorded shape of ``test_oracle_reads``,
with the queue's ``digest`` beside it."""

from __future__ import annotations

import re
from http import HTTPStatus

import pytest
from app_words import old_words
from test_oracle_reads import BILLING, NOW, billing, entry, idle, row, start, state

from invariant.core.plainwords import plain
from invariant.oracle import (
    actionroutes,
    chainview,
    closehost,
    deeds,
    deedwords,
    stepwords,
    stopsheet,
    webactions,
)
from invariant.oracle.contract.actions import Confirm, Job
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import schema_of, to_json
from invariant.oracle.deeds import Deed, derive, offered
from invariant.oracle.routes import Call, Router
from invariant.oracle.webactions import Answer

RUNNING = entry("Q1", state="started", session="s1")
QUIET = row("s9", turn="idle")
HOST = QUIET["hosts"][0]


def read(entries=(), current=(), **more) -> dict:
    return state(entries, current, digest="d1g", **more)


def offers(given, action) -> list:
    return [o["arg"] for o in offered(given) if o["action"] == action]


def argv(given, action, arg, note="") -> str:
    plan = derive(given, action, arg, note)
    assert not isinstance(plan, str), plan
    return " ".join(plan.argv)


TRIALS = [entry("Q5", ref="BUG_9", state="failed"), entry("Q6", unmet=[("Q5", "never")]),
          entry("Q7", unmet=[("Q5", "never"), ("IDEA_3", "pending")]),
          entry("Q8", unmet=[("Q6", "pending")]), entry("Q9")]


class TestStartItNext:
    def test_it_goes_to_the_first_queued_place(self):
        given = read([entry("Q1", state="done"), entry("Q2"), entry("Q3"), entry("Q4")])
        assert offers(given, "first") == ["Q3", "Q4"]
        assert argv(given, "first", "Q4") == (
            "invariant queue move Q4 --to 2 --if-queued-at 4")


class TestWhatIsBehindAnother:
    def test_all_behind_one_that_failed_come_off_together(self):
        given = read(TRIALS)
        assert offers(given, "remove_behind") == ["Q5"]
        assert argv(given, "remove_behind", "Q5") == (
            "invariant queue remove Q6 Q7 Q8 --if-unchanged d1g")

    def test_not_while_one_waits_on_them_that_would_stay(self):
        given = read([entry("Q5"), entry("Q6", unmet=[("Q5", "pending")]),
                      entry("Q7", unmet=[("Q5", "pending")]), entry("Q8", unmet=[("Q6", "pending")])])
        assert offers(given, "remove_behind") == []

    def test_a_single_one_is_no_fold(self):
        given = read(TRIALS[:2])
        assert offers(given, "remove_behind") == [] == offers(given, "unwait_behind")

    def test_only_those_that_name_it_stop_waiting_for_it(self):
        assert argv(read(TRIALS), "unwait_behind", "Q5") == (
            "invariant queue unwait Q6 Q7 --on Q5 --if-unchanged d1g")


class TestStopWaiting:
    @pytest.mark.parametrize("which, command", [
        ("Q6", "invariant queue unwait Q6 --if-unchanged d1g"),
        ("Q7", "invariant queue unwait Q7 --on Q5 --if-unchanged d1g"),
        ("Q8", "invariant queue unwait Q8 --if-unchanged d1g")])
    def test_what_can_never_come_is_dropped_and_the_rest_kept(self, which, command):
        assert argv(read(TRIALS), "unwait", which) == command

    def test_where_all_may_still_come_all_are_dropped(self):
        given = read([entry("Q1"), entry("Q2", unmet=[("Q1", "pending"), ("IDEA_3", "pending")])])
        assert offers(given, "unwait") == ["Q2"]
        assert argv(given, "unwait", "Q2") == "invariant queue unwait Q2 --if-unchanged d1g"

    def test_in_a_circle_the_wait_that_closes_it_is_dropped(self):
        given = read([entry("Q2", unmet=[("Q3", "pending"), ("IDEA_3", "pending")]),
                      entry("Q3", unmet=[("Q2", "pending")])], loops=[{"entries": ["Q2", "Q3"]}])
        assert argv(given, "unwait", "Q2") == (
            "invariant queue unwait Q2 --on Q3 --if-unchanged d1g")

    def test_several_of_many_cannot_be_named_in_one_command(self):
        given = read([entry("Q2", unmet=[("Q8", "never"), ("Q9", "never"),
                                         ("IDEA_3", "pending")])])
        assert offers(given, "unwait") == []


class TestTryingAgain:
    def test_a_failed_one(self):
        assert offers(read(TRIALS), "retry") == ["Q5"]
        assert argv(read(TRIALS), "retry", "Q5") == "invariant queue retry Q5 --if-unchanged d1g"

    @pytest.mark.parametrize("its_state, again", [
        ("queued", False), ("started", False), ("done", False), ("failed", True)])
    def test_not_while_a_retry_is_there_or_landed(self, its_state, again):
        given = read([entry("Q5", state="failed"), entry("Q6", state=its_state, retry_of="Q5")])
        assert ("Q5" in offers(given, "retry")) is again

    @pytest.mark.parametrize("more, others", [
        ({"closed": True}, []), ({}, [entry("Q6", ref="BUG_1")]),
        ({}, [entry("Q6", ref="BUG_1", state="started")])])
    def test_not_what_is_over_or_in_hand_by_itself(self, more, others):
        given = read([entry("Q5", state="failed", **more), *others])
        assert offers(given, "retry") == []

    def test_a_model_that_asks_for_a_signature_is_told_before(self):
        given = read([entry("Q5", state="failed", model="large", signed={"by": "Ada"})])
        plan = derive(given, "retry", "Q5")
        assert "sign-off" in plan.sentence
        assert "sign-off" not in derive(read(TRIALS), "retry", "Q5").sentence


class TestPuttingItBack:
    def test_only_while_its_session_has_done_nothing(self):
        given = read([RUNNING], [start(work_free=True)])
        assert offers(given, "yield") == ["Q1"]
        assert argv(given, "yield", "Q1") == (
            f"invariant oracle chain yield {BILLING} --entry Q1")
        assert offers(read([RUNNING], [start()]), "yield") == []
        assert offers(read([RUNNING], [start(session=None, work_free=True)]), "yield") == []


class TestDoneAlready:
    def test_on_what_is_still_to_do_with_its_reason(self):
        given = read([*TRIALS, RUNNING, entry("Q2", state="done"), entry("Q3", mode="propose")])
        assert offers(given, "done") == ["Q6", "Q7", "Q8", "Q9", "Q1"]
        assert derive(given, "done", "Q9", " It is in. ").argv == (
            "invariant", "queue", "done", "Q9", "--reason=It is in.", "--if-unchanged", "d1g")

    @pytest.mark.parametrize("note", ["", "  \n "])
    def test_not_without_one(self, note):
        assert derive(read(TRIALS), "done", "Q9", note) == "Say first why it is done."

    def test_nor_with_a_long_one(self):
        assert derive(read(TRIALS), "done", "Q9", "x" * 281) == "Say it in fewer words."
        assert derive(read(TRIALS), "done", "Q9", "x" * 280).run == "It is done"


class TestClosingAWindow:
    def test_one_that_holds_the_queue_or_is_quiet(self):
        given = read([entry("Q1")], idle=idle(window={"name": "x", "session": "s9"}))
        assert deeds.closable(given, [QUIET]) == ["s9"]
        assert offers({**given, "closable": ["s9"]}, "close") == ["s9"]
        assert argv({**given, "closable": ["s9"]}, "close", "s9") == (
            "invariant oracle close-host --session s9")
        quiet = {**QUIET, "signals": [{"kind": "stalled", "cause": "unknown"}]}
        assert deeds.closable(read(), [quiet]) == ["s9"]

    @pytest.mark.parametrize("more", [
        {"turn_state": "busy"}, {"turn_state": "waiting"}, {"turn_state": "background"},
        {"hosts": []}, {"signals": [{"kind": "waiting", "cause": "permission"}]},
        {"hosts": [{**HOST, "alive": None}]},
        {"hosts": [{**HOST, "pid_source": "attention", "process_start": None}]}])
    def test_not_while_it_works_or_asks(self, more):
        given = read(idle=idle(window={"name": "x", "session": "s9"}))
        assert deeds.closable(given, [{**QUIET, **more}]) == []

    def test_not_one_another_session_uses_too(self):
        given = read(idle=idle(window={"name": "x", "session": "s9"}))
        other = row("s1", hosts=[{**HOST, "current": False}])
        assert deeds.closable(given, [QUIET, other]) == []

    def test_one_the_chain_follows_and_one_nobody_waits_for_stay(self):
        assert deeds.closable(read(), [QUIET]) == []
        given = read(current=[start(session="s9")],
                     idle=idle(window={"name": "x", "session": "s9"}))
        assert deeds.closable(given, [QUIET]) == []


class TestTheTable:
    def given(self) -> dict:
        suggested = [entry("Q20", mode="propose", behind=["Q21"]), entry("Q21", mode="propose", put_off={"until": None})]
        return {**read([*TRIALS, RUNNING, *suggested], [start(work_free=True)]), "closable": ["s9"],
                "today": "2026-12-16"}

    def test_every_action_is_offered_somewhere_with_plain_words(self):
        given = self.given()
        seen = {o["action"]: o for o in offered(given)}
        assert set(seen) == set(deeds.DEEDS) == {
            "first", "unwait", "unwait_behind", "remove_behind", "retry", "yield", "done", "close",
            "put_off_tomorrow", "put_off_week", "put_off_month", "put_off_open", "bring_back", "dismiss_all"}
        for action, offer in seen.items():
            assert offer["key"] == f"{BILLING}|chain:{action}:{offer['arg']}"
            plan = derive(given, action, offer["arg"], "Because.")
            assert plan.title.endswith("?") and plan.sentence.endswith(".")
            for said in (plan.title, plan.sentence, plan.run, *plan.ends):
                assert said and plain(said)

    def test_a_task_goes_by_its_title(self):
        plan = derive(self.given(), "first", "Q9", titles={"Q9": "Print the letters"})
        assert plan.title == "Make “Print the letters” next to depart?"
        assert derive(self.given(), "first", "Q9").title == "Make this task next to depart?"
        odd = derive(self.given(), "first", "Q9", titles={"Q9": "Print {all} of them"})
        assert odd.title == "Make “Print {all} of them” next to depart?"

    def test_what_closes_a_window_says_so(self):
        (ends,) = derive(self.given(), "close", "s9").ends
        assert ends == "The conversation, and what is written in it but not sent."
        assert derive(self.given(), "retry", "Q5").ends == ()

    @pytest.mark.parametrize("action, arg", [
        ("first", "Q99"), ("retry", "Q9"), ("yield", "Q9"), ("close", "s1"),
        ("remove_behind", "Q9"), ("unwait", "Q9"), ("move_up", "Q9")])
    def test_what_is_not_offered_is_refused_in_one_plain_sentence(self, action, arg):
        why = derive(self.given(), action, arg)
        assert isinstance(why, str) and why.endswith(".") and plain(why)

    def test_nothing_of_a_project_that_cannot_be_read(self):
        assert offered(read(error="torn")) == []

    def test_a_queue_whose_state_is_not_named_offers_only_what_needs_none(self):
        given = {**self.given(), "digest": None}
        assert {o["action"] for o in offered(given)} == {"first", "yield", "close"}

    def test_a_stops_sheet_draws_what_is_offered_here(self):
        machine = billing(TRIALS)
        given = machine.chains["projects"][BILLING]
        given["offered"] = offered({**given, "digest": "d1g"})

        def drawn(key):
            shown = stopsheet.sheet(machine.read(), f"{BILLING}|stop:{key}", lambda subject: ())
            return [a.id for a in shown.actions]
        assert drawn("behind:Q5") == ["retry", "unwait_behind", "remove_behind"]
        assert drawn("Q7") == ["retry", "unwait", "done"]
        assert drawn("Q5") == ["retry"]

    def test_each_entry_is_whole(self):
        assert all(isinstance(d, Deed) and d.id == k for k, d in deeds.DEEDS.items())


def held(value, kind):
    check(to_json(value), schema_of(kind))
    return value


WORDS = {"title": "Take it off?", "sentence": "It never starts.", "button": "Take it off",
         "command": "invariant queue remove Q7", "place": "In Billing › main checkout",
         "cwd": "/work/billing", "env": ["A=b"], "deletes": ["A branch"], "names": ["one"],
         "checked": []}


class TestTheConfirmAsTheAppReadsIt:
    def body(self, **more) -> dict:
        return {"row": "k", "nonce": "n", "refused": None, "expires_in": 120, "words": WORDS,
                "lines": [], **more}

    def test_one_that_may_run(self):
        shown = held(actionroutes.confirm("k", self.body(), NOW), Confirm)
        assert (shown.title, shown.run, shown.nonce, shown.expires) == (
            "Take it off?", "Take it off", "n", NOW + 120)
        assert (shown.refused, shown.ends) == (None, ("A branch",))
        assert [(d.name, d.value) for d in shown.technical] == [
            ("Command", "invariant queue remove Q7"), ("Folder", "/work/billing"),
            ("With", "A=b"), ("Names", "one"),
            ("Runs as", "you on the Mac, without the marks of another conversation")]

    @pytest.mark.parametrize("why, said, technical", [
        ("Queued work waits on it.", "Queued work waits on it.", []),
        ("Q7 is not queued any more; nothing was changed",
         "It cannot be done as things stand now.",
         [("Why", "Q7 is not queued any more; nothing was changed")]),
        ("something private is in the note; nothing is offered",
         "Something private is in your note. Write it without.",
         [("Why", "something private is in the note; nothing is offered")])])
    def test_one_that_may_not_says_why_in_plain_words(self, why, said, technical):
        shown = held(actionroutes.confirm(
            "k", self.body(nonce=None, words=None, expires_in=None, refused=why), NOW), Confirm)
        assert (shown.run, shown.nonce, shown.expires, shown.refused) == (None, None, None, said)
        # The sheet's own sentence, so the reason beside it does not say it once more.
        assert (shown.title, shown.sentence) == ("This cannot be done now", "Nothing was done.")
        assert [(d.name, d.value) for d in shown.technical] == technical


def test_a_title_stays_as_it_was_written():
    """Only our own sentences have the app's marks."""
    title = "Read the bank's \"new\" file"
    words = {**WORDS, "title": f"Try “{title}” again?", "sentence": f"It's “{title}”."}
    shown = actionroutes.confirm("/b|chain:retry:Q1", {
        "nonce": "n", "words": words, "expires_in": 1, "subject": "Billing", "task": title}, NOW)
    assert (shown.title, shown.sentence) == (f"Try “{title}” again?", f"It’s “{title}”.")


class TestTheJobAsTheAppReadsIt:
    def body(self, **more) -> dict:
        """A job in the app's words, as ``RemoteActions`` hands it out, with what ``words``
        its command said."""
        said = {"why": "", "outcome": "", **more.pop("words", {})}
        job = {"id": "j1", "row": "k", "argv": [], "state": "done", "ok": True, "elapsed": 1.2,
               "output": "ok\n", **more}
        return {**job, "words": {**stepwords.WORDING.told(job), **said}}

    def test_each_state(self):
        done = held(actionroutes.job(self.body()), Job)
        assert (done.ok, done.why, done.headline, done.output) == (True, None, "Done in 2 s",
                                                                   "ok\n")
        running = held(actionroutes.job(self.body(state="running", ok=None)), Job)
        assert (running.state, running.ok, running.headline, running.why) == (
            "running", None, "Under way…", None)
        failed = held(actionroutes.job(self.body(ok=False, words={"why": "Failed, exit 3."})), Job)
        assert (failed.ok, failed.headline) == (False, "It did not work")

    @pytest.mark.parametrize("why, said", [
        ("invariant said: the queue changed since this was confirmed; nothing was changed",
         "The line changed since you looked. Nothing was done."),
        ("Failed, exit 1. refused: not signed. Nothing was written.",
         "Its sign-off did not come in time. Nothing was done."),
        ("Failed, exit 1. declined on the oracle page: too dear. Nothing was written.",
         "You declined its sign-off. Nothing was done."),
        ("invariant said: nothing was done: a live invariant session uses this Claude window now",
         "A task uses it now, so it was left open. Nothing was done."),
        ("invariant said: nothing was done: process 4100 now belongs to another Claude session",
         "Another conversation is in its place now, so it was left alone. Nothing was done."),
        ("invariant said: nothing was done: process 4100 has already exited",
         "It had ended by itself before that. Nothing was done."),
        ("invariant said: solid.open-closed on that landing is overturned already: IDEA_9",
         "It was sent back already, and its follow-up is not done yet. Nothing was done."),
        ("invariant said: the note carries phone (555***); write it without",
         "Something private is in your note. Write it without. Nothing was done."),
        ("invariant said: Q5 is started, not failed", deedwords.NOT_DONE), ("", deedwords.NOT_DONE)])
    def test_a_failure_is_said_in_the_apps_words(self, why, said):
        assert actionroutes.job(self.body(ok=False, words={"why": why})).why == said

    @pytest.mark.parametrize("status, ends", [
        (3, " The command ended with the number 3."), (-9, " The command ended with the number -9."),
        (None, "")])
    def test_the_number_a_failed_command_ended_with_is_in_its_reason(self, status, ends):
        job = held(actionroutes.job(self.body(ok=False, status=status)), Job)
        assert job.why == f"{deedwords.NOT_DONE}{ends}"
        assert plain(job.why) and old_words([job.why]) == []
        assert actionroutes.job(self.body(status=0)).why is None

    def test_what_a_reopened_conversation_goes_by_in_the_agents_own_app(self):
        """Only once it is open: of one that failed or is under way nothing is there to be found."""
        argv = ["invariant", "session", "resume", "--id", "s1"]
        named = {"argv": argv, "kind": "terminal", "action": None, "remote_control": "round-the-sums"}
        done = stepwords.STEPS["resume"].done
        assert actionroutes.job(self.body(**named)).line == (
            f"{done} In the agent’s own app it is called “round-the-sums”.")
        assert actionroutes.job(self.body(**{**named, "remote_control": None})).line == done
        for more in ({"ok": False}, {"ok": None, "state": "running"}):
            assert "round-the-sums" not in actionroutes.job(self.body(**named, **more)).line

    @pytest.mark.parametrize("ok, why, said", [
        (True, "", "The Mac could not write down how this ended."),
        (False, "invariant said: refused: not signed",
         ("Its sign-off did not come in time. Nothing was done. The Mac could not write down how "
          "this ended."))])
    def test_an_end_the_mac_could_not_write_down_is_said_whatever_it_was(self, ok, why, said):
        job = held(actionroutes.job(self.body(
            ok=ok, words={"why": why},
            audit_error="the audit line for its end could not be written: disk full")), Job)
        assert job.why == said and (job.ok, job.state) == (ok, "done")
        assert old_words([job.why]) == [] and plain(job.why)

    @pytest.mark.parametrize("line, said", [
        (closehost.OUTCOMES["closed_tab"], deedwords.CLOSED),
        (closehost.OUTCOMES["self_closing"], deedwords.CLOSED),
        (closehost.OUTCOMES["not_allowed"], deedwords.LEFT_OPEN),
        (closehost.LEFT_OPEN.format(why="Terminal could not be asked (x)"), deedwords.LEFT_OPEN)])
    def test_what_a_close_did_stands_in_its_line(self, line, said):
        assert actionroutes.job(self.body(words={"outcome": line})).line == said

    @pytest.mark.parametrize("line, said", [
        (closehost.OUTCOMES["closed_tab"], stepwords.STEPS["close"].done),
        (closehost.OUTCOMES["not_allowed"], deedwords.LEFT_OPEN),
        (closehost.LEFT_OPEN.format(why="Terminal could not be asked (x)"), deedwords.LEFT_OPEN),
        ("", stepwords.STEPS["close"].done)])
    def test_and_in_that_of_the_recommended_step_too(self, line, said):
        """As the job has it: cut for its length."""
        job = self.body(argv=["invariant", "oracle", "close-host", "h1"],
                        words={"outcome": webactions._clip(line)})
        assert actionroutes.job(job).line == f"{said} It took 2 s."

    def test_no_sentence_stands_twice_where_a_step_failed(self):
        for step in stepwords.STEPS.values():
            for _, why in (*deedwords.WHYS, ("", deedwords.NOT_DONE)):
                said = [one.rstrip(".") for one in f"{step.failure} {why}".split(". ")]
                assert len(set(said)) == len(said), (step.name, why)

    @pytest.mark.parametrize("more", [{"state": "running", "ok": None}, {"ok": False}])
    def test_until_it_is_done_it_is_called_by_its_action(self, more):
        after = ". It stopped after 2 s." if more["ok"] is False else ""
        assert actionroutes.job(self.body(action="first", **more)).line == f"Make it next{after}"
        assert actionroutes.job(self.body(action="move_up", **more)).line == f"Move it up{after}"
        assert actionroutes.job(self.body(action=None, **more)).line == f"This step{after}"

    def test_once_it_is_done_it_says_what_happened(self):
        assert actionroutes.job(self.body(action="first")).line == "It is next to depart now."
        assert actionroutes.job(self.body(action="close")).line == deedwords.CLOSED
        assert actionroutes.job(self.body(action=None)).line == "This step"

    def test_every_action_says_what_happened_and_not_its_buttons_words(self):
        actions = {**deedwords.SHEETS, **deeds.DEEDS}
        assert set(deedwords.DONE) == set(actions)
        for action, said in deedwords.DONE.items():
            assert said.endswith(".") and plain(said)
            assert said.rstrip(".").lower() != actions[action].run.lower()


class TestWhatIsReadAfterAChange:
    """The app looks at the line as soon as an action is over, and must not be told
    what was so before it."""

    def groups(self, state="done"):
        self.dropped = []
        body = {"id": "j1", "row": "k", "argv": [], "state": state, "ok": state == "done" or None, "output": "",
                "words": {"headline": "Done", "line": "", "why": "", "outcome": ""}}

        class Remote:
            def job(self, device, job_id, wording):
                return body

            def act(self, device, key, nonce, wording):
                return Answer(HTTPStatus.CONFLICT, {"error": "It moved."})

        return actionroutes.group(Remote(), lambda: self.dropped.append("job"))

    def call(self, group, method, path, request=None):
        endpoint, parts = Router([group]).find(method, path)
        return endpoint.answer(Call(None, parts, {}, request, b"", lambda: NOW))

    @pytest.mark.parametrize("state, dropped", [("done", ["job"]), ("running", [])])
    def test_a_job_that_has_ended(self, state, dropped):
        self.call(self.groups(state), "GET", "/job")
        assert self.dropped == dropped

    def test_a_job_is_named_before_what_was_read_is_let_go_of(self):
        """Else its first look would wait for a new read, for a name (DEC_ADR_050_D4)."""
        told = []

        class Remote:
            def job(self, device, job_id, wording):
                return {"id": "j1", "row": "k|x", "argv": [], "state": "done", "ok": True, "output": "",
                        "words": {"headline": "Done", "line": "", "why": "", "outcome": ""}}

        class Nothing:
            projects = ()

        group = actionroutes.group(Remote(), lambda: told.append("dropped"),
                                   lambda: told.append("read") or Nothing())
        self.call(group, "GET", "/job")
        assert told == ["read", "dropped"]


def test_a_job_says_whose_it_was():
    """A task's by its title, and a landing's by its project, whose task has ended."""
    machine = billing([RUNNING], [start()], [row("s1")])

    class Remote:
        at = ""

        def job(self, device, job_id, wording):
            return {"id": "j1", "row": self.at, "argv": [], "state": "running", "ok": None,
                    "output": "", "words": {"headline": "", "line": "", "why": "", "outcome": ""}}

    remote = Remote()
    endpoint, parts = Router([actionroutes.group(remote, reads=machine.read)]).find("GET", "/job")
    for remote.at, whose in ((machine.read().projects[0].sessions[0].key, "Billing, "),
                             (f"{BILLING}|review:s7", "Billing"), ("/gone|review:s7", None),
                             (f"{BILLING}|chain:pause", None)):
        over = endpoint.answer(Call(None, parts, {}, None, b"", lambda: NOW)).value.over
        assert over == whose or whose is not None and over.startswith(whose) and "s1" not in over


#: What ruling 37 replaced: no sentence of an action says one of these.
_GONE = re.compile(r"\b(?:queues?|queued|sessions?|claude|windows?|chain|proposals?|signature|"
                   r"invariant|allowance)\b", re.IGNORECASE)


class TestTheAppsOwnWords:
    def test_no_sentence_says_what_the_user_renamed(self):
        said = [text for d in deeds.DEEDS.values()
                for text in (d.title, d.sentence, d.run, d.refused, d.note or "", *d.ends)]
        said += [text for s in deedwords.SHEETS.values() for text in (s.title, s.sentence, s.run)]
        said += [*deedwords.OUTCOMES.values(), *deedwords.DONE.values(), deedwords.LEFT_OPEN, deedwords.NOT_DONE,
                 deedwords.UNDER_WAY, deedwords.FAILED, *(s for _, s in deedwords.WHYS),
                 deeds.NOTE_TOO_LONG, actionroutes.NOT_NOW, actionroutes.REFUSED,
                 actionroutes.NO_JOB]
        assert [text for text in said if _GONE.search(text)] == []
        assert all(plain(text) for text in said)

    def test_every_action_of_the_chain_has_a_sheet_in_them(self):
        assert set(deedwords.SHEETS) == set(chainview._ARGV) | {chainview.GREENLIGHT}

    def test_a_sheet_names_the_task_and_the_project(self):
        asked = deedwords.sheet("move_up", "Billing", "Print {project}")
        assert asked.title == "Move “Print {project}” up?"
        assert "Billing’s line" in asked.sentence
        assert deedwords.sheet("pause", "Billing", None).title == "Pause Billing?"
        assert deedwords.sheet("retry", "Billing", None) is None


@pytest.mark.parametrize("body, said", [
    ({"error": "This is running already."}, "This is running already."),
    ({"error": "Q7 moved; nothing ran"}, "It cannot be done as things stand now. Nothing was done."),
    ({"error": "the recommended step changed since it was confirmed; nothing ran. Open it again"},
     "It is not as it was when you looked, so it was left alone. Nothing was done."),
    ({"error": "an info step has no action"},
     "It is not as it was when you looked, so it was left alone. Nothing was done."),
    ({"error": "nothing is recommended for this row any more; nothing ran"},
     "It is not as it was when you looked, so it was left alone. Nothing was done."),
    ({"error": "that row is not there any more; nothing ran"},
     "It is not there any more. Nothing was done."),
    ({"error": "something private is in the note; nothing is offered"},
     "Something private is in your note. Write it without. Nothing was done."),
    ({"error": "Plain words on that landing is overturned already, and its follow-up has not "
               "landed; nothing is offered; nothing ran"},
     "It was sent back already, and its follow-up is not done yet. Nothing was done."),
    ({}, "It cannot be done as things stand now. Nothing was done.")])
def test_a_refusal_is_one_plain_sentence(body, said):
    assert actionroutes.refusal(body) == said

