"""ADR-045 I18B: a waiting task's model and effort, from what may be picked to the one
command that writes it.

The line and its choices are stood in for (``settings_page.OnTheLine``); the turns, the
runs, the signing requests and the passkey are the real ones.
"""

from __future__ import annotations

import shlex
from dataclasses import replace

import pytest
import yaml
from settings_page import Entry, Held, Page, a_signer
from settings_projects import make
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli
from invariant.cli import setting_wiring as wiring
from invariant.cli.model_choices import EntryChoices
from invariant.core.home import user_config_path
from invariant.core.joining import join
from invariant.core.plainwords import plain
from invariant.core.queue import editing, queue_path, read_queue
from invariant.core.signingstore import signing_home
from invariant.core.store import JsonStore
from invariant.oracle import taskmodel
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.shared import Action, Opens
from invariant.oracle.reads import NO_TITLE, Reads, Session, Task, Usage

NEEDS = "It is bigger than the project’s own, so it needs your passkey."
GONE = "This task is not on the line any more."
UNREAD = "What this task works with cannot be read. Look at it on the Mac."
MOVED_ON = "Something changed since this was shown. Nothing was written. Look again first."


@pytest.fixture
def page(tmp_path, monkeypatch):
    made = Page({"Billing": make(tmp_path / "billing", "Billing")}, a_signer(), monkeypatch)
    made.line.entries["Q7"] = Entry("Send the invoice again")
    return made


def change(page, **more):
    page.line.entries["Q7"] = replace(page.line.entries["Q7"], **more)


def refused(answer, status, sentence):
    assert (answer.status, answer.sentence) == (status, sentence)


def rows(choices):
    return [(c.value, c.says, c.more, "now" if c.now else "", "lock" if c.locked else "")
            for c in choices]


class TestTheScreen:
    def test_what_it_shows(self, page):
        shown = page.task()
        assert (shown.stop, shown.project, shown.name, shown.tint) == (
            "key-billing|stop:Q7", "key-billing", "Billing", 0)
        assert (shown.title, shown.says, shown.fixed) == (
            "Send the invoice again", "What this task works with once its turn comes.", None)
        assert [(d.name, d.value) for d in shown.technical] == [
            ("Queue entry", "Q7"), ("Work", "IDEA_007")]

    def test_the_lists_as_they_are_drawn(self, page):
        shown = page.task()
        assert rows(shown.models) == [
            (None, "As the project has it: Opus", None, "now", ""),
            ("sonnet", "Sonnet", "Smaller and faster.", "", ""),
            ("fable", "Fable", "Bigger. It spends more of the week’s budget.", "", "lock")]
        assert rows(shown.efforts) == [
            (None, "As the project has it: High", None, "now", ""), ("low", "Low", None, "", ""),
            ("medium", "Medium", None, "", ""), ("xhigh", "Extra high", None, "", "lock"),
            ("max", "Highest", None, "", "lock")]

    def test_one_that_can_be_changed_has_no_reason_and_one_that_cannot_has_nothing_else(self, page):
        """What the lists are for is untrue of a task whose turn came."""
        assert (page.task().says is None, page.task().fixed is None) == (False, True)
        change(page, state="started")
        assert (page.task().says is None, page.task().fixed is None) == (True, False)

    def test_what_the_task_has_is_there_though_it_is_the_projects_own(self, page):
        change(page, model="opus", effort="low")
        shown = page.task()
        assert rows(shown.models)[2] == ("opus", "Opus", None, "now", "")
        assert [c.value for c in shown.efforts if c.now] == ["low"]

    @pytest.mark.parametrize("state, says", [
        ("started", "It is under way, so it goes on with what it has."),
        ("done", "It is over, so nothing about it can be changed."),
        ("failed", "It is over, so nothing about it can be changed.")])
    def test_a_task_whose_turn_came(self, page, state, says):
        change(page, state=state)
        shown = page.task()
        assert (shown.fixed, shown.models, shown.efforts) == (says, (), ())
        refused(page.pick("sonnet", None), 409, says)

    def test_one_that_started_since_the_line_was_read(self, page, monkeypatch):
        monkeypatch.setattr(page.line, "waiting", lambda root, entry: None)
        says = "It does not wait for its turn any more, so nothing can be changed."
        assert page.task().fixed == says
        refused(page.pick("sonnet", None), 409, says)

    def test_one_no_line_has_and_a_suggestion(self, page, monkeypatch):
        refused(page.task("Q99"), 404, GONE)
        refused(page.pick("sonnet", None, "Q99"), 404, GONE)
        offered = Task("key-billing", None, "IDEA_1", "IDEA_1", "Offered", "queued", offered=True)
        monkeypatch.setattr(page.settings_page.tasks, "_entry_of",
                            lambda key: (page.line.project, offered))
        refused(page.task(), 404, GONE)
        # A project the oracle has no more.
        monkeypatch.setattr(page.settings_page.tasks, "_root_of", lambda key: None)
        refused(page.task(), 404, GONE)

    def test_a_line_that_cannot_be_read(self, page):
        planned = page.pick("sonnet", None)
        page.line.torn = True
        refused(page.task(), 409, UNREAD)
        refused(page.pick("sonnet", None), 409, UNREAD)
        refused(page.apply(planned.turn), 409, UNREAD)

    def test_it_says_it_in_plain_words(self):
        said = [value for name, value in vars(taskmodel).items()
                if name.isupper() and isinstance(value, str)]
        assert len(said) > 10 and all(plain(one) for one in said)


class TestTasksDoneAsOne:
    """What is picked holds for every task joined into it, and so does the signature."""

    @pytest.fixture
    def page(self, page):
        page.line.entries["Q8"] = Entry("Print the letters", state="done")
        change(page, joined=({"entry": "Q8", "ref": "IDEA_008"},
                             {"entry": "Q9", "ref": "IDEA_009", "brief": "Sort the letters. By day."}))
        return page

    def test_each_is_named_before_anything_is_picked(self, page):
        shown = page.task()
        assert (shown.title, shown.more, shown.joined) == (
            "Send the invoice again", "and 2 more tasks, done as one:",
            ("Print the letters", "Sort the letters"))
        assert shown.says == "What these tasks work with once their turn comes."
        assert [(d.name, d.value) for d in shown.technical][2:] == [
            ("Done with it", "Q8, IDEA_008"), ("Done with it", "Q9, IDEA_009")]

    def test_one_with_no_title_is_there_all_the_same(self, page):
        page.line.entries["Q8"] = Entry(NO_TITLE, state="done")
        change(page, joined=({"entry": "Q8", "ref": "IDEA_008"},))
        assert (page.task().more, page.task().joined) == (
            "and one more task, done as one:", (NO_TITLE,))

    def test_a_task_alone_says_nothing_of_others(self, page):
        change(page, joined=())
        assert (page.task().more, page.task().joined) == (None, ())

    def test_the_passkeys_step_and_the_end_say_for_how_many(self, page):
        planned = page.pick("fable", None)
        assert planned.where == "In Billing, for all 3 tasks"
        page.apply(planned.turn)
        page.sign(page.change(planned.turn).ask)
        done = page.change(planned.turn)
        assert (done.says, done.holds) == (
            "Changed to Fable, high effort, for all 3 tasks.",
            "In Billing, when their turn comes.")

    def test_of_two_it_says_both(self, page):
        change(page, joined=({"entry": "Q8", "ref": "IDEA_008"},))
        planned = page.pick("sonnet", None)
        assert planned.where == "In Billing, for both tasks"
        assert page.finish(planned.turn).says == "Changed to Sonnet, high effort, for both tasks."


class TestASmallerOne:
    def test_planned_saved_and_told(self, page):
        planned = page.pick("sonnet", None)
        assert (planned.where, planned.was, planned.becomes) == (
            "In Billing", "Opus, high effort", "Sonnet, high effort")
        assert (planned.locked, planned.says, planned.signing, planned.refused,
                planned.warning) == (False, None, None, None, None)
        assert page.runs == []
        done = page.finish(planned.turn)
        assert (done.state, done.says, done.holds) == (
            "done", "Changed to Sonnet, high effort.", "In Billing, when its turn comes.")
        assert page.line.entries["Q7"].model == "sonnet"
        assert [line["event"] for line in page.audit] == ["task-model-begun", "task-model-over"]

    def test_the_command_gets_both_and_the_line_it_was_shown_on(self, page):
        page.apply(page.pick("sonnet", None).turn)
        assert page.runs[0].argv[3:] == (
            "--json", "queue", "model", "Q7", "sonnet", "--clear-effort", "--if-unchanged",
            "digest-None-None-0", "--project", str(page.billing))
        page.apply(page.pick(None, "low").turn)
        assert page.runs[1].argv[4:9] == ("queue", "model", "Q7", "--clear", "--effort")

    def test_the_same_pick_is_one_turn_and_a_second_tap_begins_nothing(self, page):
        planned = page.pick("sonnet", None)
        assert page.pick("sonnet", None).turn == planned.turn
        assert page.pick("sonnet", "low").turn != planned.turn
        page.finish(planned.turn)
        assert page.apply(planned.turn).state == "done" and len(page.runs) == 1

    def test_what_it_has_already(self, page):
        planned = page.pick(None, None)
        assert (planned.turn, planned.refused) == (None, "It stands like this already.")
        assert (planned.was, planned.becomes, planned.locked) == (
            "Opus, high effort", "Opus, high effort", False)

    def test_what_is_no_choice_any_more(self, page):
        for pick in (("haiku", None), (None, "huge"), ("--help", None)):
            refused(page.pick(*pick), 409,
                    "This cannot be picked any more. Nothing was written. Look again first.")


class TestABiggerOne:
    @pytest.mark.parametrize("model, effort", [("fable", None), (None, "max"), ("fable", "low")])
    def test_it_asks_for_the_passkey(self, page, model, effort):
        planned = page.pick(model, effort)
        assert (planned.locked, planned.says) == (True, NEEDS)
        assert planned.signing.can and planned.signing.why_not is None

    def test_asked_signed_and_told(self, page):
        planned = page.pick("fable", "low")
        page.apply(planned.turn)
        assert page.runs[0].argv[-3:] == ("--by", "Ada", "--sign")
        asks = page.change(planned.turn)
        assert (asks.state, asks.ask.rp_id, len(asks.ask.keys)) == ("asks", RP_ID, 1)
        assert page.line.entries["Q7"].model is None
        page.sign(asks.ask)
        done = page.change(planned.turn)
        assert (done.state, done.says) == ("done", "Changed to Fable, low effort.")
        assert (page.line.entries["Q7"].model, page.line.entries["Q7"].effort) == ("fable", "low")

    def test_going_back_changes_nothing(self, page):
        planned = page.pick("fable", None)
        page.apply(planned.turn)
        back = page.ask("POST", "/settings/decline", contract.Declining(planned.turn))
        assert (back.state, back.says) == ("not_done", "You went back. Nothing was changed.")
        assert page.line.entries["Q7"] == Entry("Send the invoice again")

    def test_a_model_that_always_asks(self, page):
        """No bigger than the project's own, so the command asks by itself."""
        page.line.own = ("fable", "high")
        change(page, model="fable")
        planned = page.pick("fable", "low")
        assert (planned.locked, planned.says) == (True, "This model always needs your passkey.")
        page.apply(planned.turn)
        assert page.runs[0].argv[-2:] == ("--by", "Ada")

    def test_what_is_judged_is_what_would_hold(self, page):
        """A task that keeps its signed model is signed anew for a smaller effort."""
        change(page, model="fable", effort="high")
        assert page.pick("fable", "low").locked

    def test_where_no_passkey_can_be_asked(self, page):
        page.served.name = None
        planned = page.pick("fable", None)
        assert not planned.signing.can and "no secure connection" in planned.signing.why_not
        assert planned.signing.line == ("invariant queue model Q7 fable --clear-effort --project "
                                        "Billing --by <your name>")
        assert page.apply(planned.turn).status == 409 and page.runs == []
        # Below the user's own line the Mac asks nobody.
        assert page.pick(None, "max").signing.line == (
            "invariant queue model Q7 --clear --effort max --project Billing")

    def test_a_projects_name_is_one_word_of_the_line(self, page):
        page.line.project = replace(page.line.project, name="The shop")
        line = page.pick("fable", None).signing.line
        assert shlex.split(line.partition(" --by")[0])[-1] == "The shop"


AGAIN = "Your signature for this task covers its route too, so this needs your passkey again."


class TestARouteThatIsSignedFor:
    """One signature covers the route, the model and the effort, so another of the two is signed
    again, a smaller one too."""

    @pytest.fixture
    def page(self, page):
        change(page, model="opus", effort="medium", route_signed=True)
        return page

    def test_every_other_choice_has_the_lock(self, page):
        shown = page.task()
        assert [c.locked for c in shown.models] == [True, True, False, True]
        assert [c.value for c in shown.efforts if not c.locked] == ["medium"]

    @pytest.mark.parametrize("model, effort", [("sonnet", "medium"), (None, None), ("opus", "low")])
    def test_a_smaller_one_says_why(self, page, model, effort):
        planned = page.pick(model, effort)
        assert (planned.locked, planned.says, planned.signing.can) == (True, AGAIN, True)

    def test_a_bigger_one_says_that_it_is_bigger(self, page):
        assert page.pick("fable", "medium").says == NEEDS

    def test_what_it_has_is_no_change(self, page):
        assert page.pick("opus", "medium").refused == "It stands like this already."

    def test_asked_signed_and_told(self, page):
        planned = page.pick("sonnet", "medium")
        page.apply(planned.turn)
        assert page.runs[0].argv[-2:] == ("--by", "Ada"), "the command asks by itself"
        page.sign(page.change(planned.turn).ask)
        assert page.change(planned.turn).says == "Changed to Sonnet, medium effort."

    def test_where_no_passkey_can_be_asked(self, page):
        page.served.name = None
        planned = page.pick("sonnet", None)
        assert not planned.signing.can and "no secure connection" in planned.signing.why_not
        assert planned.signing.line == (
            "invariant queue model Q7 sonnet --clear-effort --project Billing --by <your name>")
        page.served.name = "elsewhere.example"
        assert "No passkey is registered" in page.pick("sonnet", None).signing.why_not

    def test_a_signature_that_came_since_it_was_shown(self, page):
        change(page, route_signed=False)
        planned = page.pick("sonnet", None)
        assert not planned.locked
        change(page, route_signed=True)
        refused(page.apply(planned.turn), 409, MOVED_ON)


class TestWhatMovedOn:
    @pytest.mark.parametrize("how, status, says", [
        ({"state": "started"}, 409, "It is under way, so it goes on with what it has."),
        ({"moved": 1}, 409, MOVED_ON), ({"model": "opus"}, 409, MOVED_ON)])
    def test_between_the_pick_and_the_tap(self, page, how, status, says):
        planned = page.pick("sonnet", None)
        change(page, **how)
        refused(page.apply(planned.turn), status, says)
        assert page.runs == []

    def test_a_project_that_was_changed_to_something_smaller(self, page):
        """What was free asks for the passkey now, so it is shown again first."""
        planned = page.pick("sonnet", "low")
        page.line.own = ("sonnet", "low")
        page.line.signed = ("sonnet",)
        refused(page.apply(planned.turn), 409, MOVED_ON)

    def test_off_the_line(self, page):
        planned = page.pick("sonnet", None)
        page.line.entries.clear()
        refused(page.apply(planned.turn), 409, GONE)

    def test_while_the_passkey_was_asked(self, page):
        """The command refuses, and what is said of it stays as it was found."""
        planned = page.pick("fable", None)
        page.apply(planned.turn)
        asks = page.change(planned.turn)
        change(page, moved=1)
        page.sign(asks.ask)
        told = page.change(planned.turn)
        assert (told.state, told.says) == ("not_done", MOVED_ON)
        page.line.entries.clear()
        assert page.change(planned.turn).says == MOVED_ON

    def test_a_command_that_failed_for_another_reason(self, page, monkeypatch):
        planned = page.pick("sonnet", None)
        monkeypatch.setattr("settings_page.Switched._go", lambda run: vars(run).update(
            said='{"written": false, "refused": "queue.json: no such option --x"}', status=1))
        assert page.finish(planned.turn).says == (
            "It could not be changed. Look at it on the Mac.")


class TestTheActionOnAStop:
    READS = Reads(0.0, (), Usage(None, None))

    def actions(self, page, subject):
        return list(page.settings_page.contribution().actions(subject, self.READS))

    def test_it_opens_the_screen(self, page):
        task = Task("/made/up/billing", "Q7", None, "IDEA_7", "Send it", "queued")
        assert self.actions(page, task) == [Action(
            "model", "Change model or effort", None,
            Opens("screen", "model", {"stop": "/made/up/billing|stop:Q7"}), None)]
        assert page.settings_page.contribution().screens == (
            "settings", "model", "devices", "rules", "rule")

    @pytest.mark.parametrize("how", [
        {"state": "started"}, {"state": "done"}, {"state": "failed"}, {"offered": True},
        {"id": None, "item": "IDEA_7"}, {"behind": "Q3"}, {"loop": ("Q7", "Q8")}])
    def test_it_is_not_there_where_nothing_can_be_changed(self, page, how):
        task = Task("/made/up/billing", "Q7", None, "IDEA_7", "Send it", "queued")
        assert self.actions(page, replace(task, **how)) == []

    def test_nor_on_a_conversation(self, page):
        session = Session("/made/up/billing", "s1", "k", "T", "open", None, None, None, None,
                          None, False, 0, 0)
        assert self.actions(page, session) == []


class Signs(Held):
    """The real command, which waits for the passkey where it names who signs."""

    signed_with = "--by"


class TestOverARealLine:
    """Once with the command and the choices as they are, so that what stands in for them
    above cannot say something else."""

    @pytest.fixture
    def page(self, page, monkeypatch):
        monkeypatch.chdir(page.billing)
        monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
        assert cli.main(["queue", "add", "round-the-sums", "--brief", "Round the sums."]) == 0
        monkeypatch.setattr(page.settings_page.tasks, "_desk", EntryChoices(cli._queue_at))
        monkeypatch.setattr(cli, "_registered_queue", lambda named: cli._queue_of(
            cli.Manifest.locate(page.roots["Billing"] if named == str(page.billing) else named)))
        page.line.entries = {"Q1": Entry("Round the sums")}
        page.switched = Signs
        return page

    def entry(self, page):
        found = read_queue(queue_path(cli.Manifest.locate(page.billing))).entries[0]
        return found.model, found.effort, found.signed and found.signed["by"]

    def test_the_lists_are_worded_alike(self, page):
        shown = page.task("Q1")
        for choices in (shown.models, shown.efforts):
            assert choices[0].says.startswith("As the project has it: ") and choices[0].now
            assert any(one.locked for one in choices) and not all(one.locked for one in choices)
        assert {c.more for c in shown.models} <= {
            None, "Smaller and faster.", "Bigger. It spends more of the week’s budget."}

    def test_a_smaller_one_is_written_at_once(self, page):
        smaller = next(c for c in page.task("Q1").models if c.more == "Smaller and faster.")
        planned = page.pick(smaller.value, "low", "Q1")
        done = page.finish(planned.turn)
        assert (done.state, done.says) == ("done", f"Changed to {planned.becomes}.")
        assert self.entry(page) == (smaller.value, "low", None)

    def test_a_bigger_one_is_signed_for_with_its_effort(self, page):
        bigger = next(c for c in page.task("Q1").efforts if c.locked)
        planned = page.pick(None, bigger.value, "Q1")
        assert planned.locked and planned.says == NEEDS
        page.apply(planned.turn)
        asks = page.change(planned.turn)
        assert (asks.state, self.entry(page)) == ("asks", (None, None, None))
        page.sign(asks.ask)
        done = page.change(planned.turn)
        assert (done.state, done.says) == ("done", f"Changed to {planned.becomes}.")
        assert self.entry(page) == (None, bigger.value, "Ada")

    def test_what_is_signed_is_every_task_the_screen_named(self, page):
        for name in ("print-them", "sort-them"):
            assert cli.main(["queue", "add", name, "--brief", f"{name}."]) == 0
        manifest = cli.Manifest.locate(page.billing)
        with editing(lambda: queue_path(manifest), JsonStore(manifest.state_root)) as queue:
            join(queue, ["Q1", "Q2", "Q3"])
        page.line.entries.update(Q2=Entry("Print the letters", state="done"),
                                 Q3=Entry("Sort the letters", state="done"))
        shown = page.task("Q1")
        assert shown.joined == ("Print the letters", "Sort the letters")
        planned = page.pick(None, next(c for c in shown.efforts if c.locked).value, "Q1")
        assert planned.where == "In Billing, for all 3 tasks"
        page.apply(planned.turn)
        asks = page.change(planned.turn)
        signed = signing_home().request(asks.ask.request).plan["payload"]
        assert [one["entry"] for one in signed["joined"]] == ["Q2", "Q3"]
        page.sign(asks.ask)
        assert page.change(planned.turn).says == (
            f"Changed to {planned.becomes}, for all 3 tasks.")

    def test_a_line_that_changed_meanwhile_is_refused_by_the_command_too(self, page, monkeypatch):
        planned = page.pick(None, "low", "Q1")
        turns = page.settings_page.turns
        device, offered = turns._offers[planned.turn]
        turns._offers[planned.turn] = device, replace(offered, moved=lambda: None)
        assert cli.main(["queue", "add", "another", "--brief", "Another."]) == 0
        told = page.finish(planned.turn)
        assert (told.state, told.says) == ("not_done", MOVED_ON)
        assert self.entry(page) == (None, None, None)

    # -- a route of its own ------------------------------------------------------------

    def signed_add(self, page, *flags):
        """``queue add --sign`` as the user signs it, at the real command."""
        run = Signs(("", "", "", "--json", "queue", "add", "send-it", "--brief", "Send it.", *flags,
                     "--sign", "--by", "Ada", "--project", str(page.billing)), {wiring.RUN_ENV: "a-run"}, page.clock)
        run.poll()
        (request,) = signing_home().open_requests(int(page.clock()))
        status, _ = page.signing.sign({"request": request.id, "assertion": page.key.get(
            request.challenge())}, RP_ID)
        assert status == 200 and run.poll() == 0
        page.line.entries["Q2"] = Entry("Send it")

    def of(self, page, entry="Q2"):
        found = read_queue(queue_path(cli.Manifest.locate(page.billing))).find(entry)
        return found.model, found.effort, found.methodology, bool(found.signed)

    def two_signers(self):
        path = user_config_path()
        config, other = yaml.safe_load(path.read_text()), Authenticator()
        config["signing"]["signers"].append({
            "name": "Bo", "key_id": other.key_id, "public_key": other.public_key,
            "rp_id": "another.example", "added": "2026-01-03"})
        path.write_text(yaml.safe_dump(config))

    @pytest.mark.parametrize("signers", [1, 2])
    def test_a_smaller_one_of_a_signed_route_is_signed_again(self, page, signers):
        """With several signers the command must be told who, or it fails after the tap."""
        self.signed_add(page, "--methodology", "chore", "--effort", "max")
        if signers == 2:
            self.two_signers()
        smaller = next(c for c in page.task("Q2").models if c.more == "Smaller and faster.")
        assert smaller.locked
        planned = page.pick(smaller.value, "low", "Q2")
        assert (planned.locked, planned.says) == (True, AGAIN)
        page.apply(planned.turn)
        asks = page.change(planned.turn)
        assert (asks.state, self.of(page)) == ("asks", (None, "max", "chore", True))
        page.sign(asks.ask)
        assert page.change(planned.turn).state == "done"
        assert self.of(page) == (smaller.value, "low", "chore", True)

    @pytest.mark.parametrize("fields", [
        {}, {"methodology": "chore", "confirmed": {"by": "Ada"}}, {"methodology": "tdd"}],
        ids=["none", "a typed yes", "one that needs none"])
    def test_a_route_without_a_signature_changes_nothing(self, page, fields):
        """And the free way asks nobody, however many signers there are."""
        self.two_signers()
        manifest = cli.Manifest.locate(page.billing)
        with editing(lambda: queue_path(manifest), JsonStore(manifest.state_root)) as queue:
            for name, value in fields.items():
                setattr(queue.find("Q1"), name, value)
        smaller = next(c for c in page.task("Q1").models if c.more == "Smaller and faster.")
        assert not smaller.locked
        assert page.finish(page.pick(smaller.value, "low", "Q1").turn).state == "done"
        assert self.of(page, "Q1") == (smaller.value, "low", fields.get("methodology"), False)

    def test_a_signature_for_a_route_that_needs_none_is_dropped_with_what_it_was_for(self, page):
        self.signed_add(page, "--methodology", "tdd", "--effort", "max")
        planned = page.pick(None, "low", "Q2")
        assert not planned.locked and page.finish(planned.turn).state == "done"
        assert self.of(page) == (None, "low", "tdd", False)
