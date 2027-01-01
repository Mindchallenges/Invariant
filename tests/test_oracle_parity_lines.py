"""Items 6 and 8 of the parity list (ADR-045 I27, D17): every step is confirmed, run and
refused once the state moved, and every action the chain offers is offered in the app.

The chain's offers are the real ones (``chainview``), taken over recorded machines, and what
the app offers is read from its three places: a card, a stop's sheet, the project's screen.
"""

from __future__ import annotations

import copy
import shlex
from collections.abc import Iterable

import parity_lines
import pytest
from fresh_reader import FreshReader
from test_oracle_lines import STATES
from test_oracle_reads import (
    BILLING,
    Machine,
    billing,
    entry,
    idle,
    lost,
    offer,
    row,
    start,
    window,
)
from test_oracle_sheet_actions import (
    NOW,
    STEPS,
    VERDICT,
    Asked,
    begin,  # noqa: F401 - a fixture, by its name
)
from test_oracle_web_actions import PHONE

from invariant.core.errors import InvariantError, StateError
from invariant.core.settings_words import UNCHECKED
from invariant.core.space import GB, Space
from invariant.oracle import (
    actionroutes,
    chainview,
    deeds,
    deedwords,
    lines,
    linescreens,
    stepwords,
    stopsheet,
)
from invariant.oracle.contract.actions import Act
from invariant.oracle.contract.shared import Action, Card
from invariant.oracle.routes import Call, Refused
from invariant.oracle.stopkinds import judged_stops

# -- item 8: what the chain offers -----------------------------------------------------------


def _suggested(ref: str = "IDEA_3", entry_id: str | None = None) -> dict:
    return {"source": "queue" if entry_id else "backlog", "entry": entry_id, "ref": ref,
            "title": None, "brief": None, "mode": None, "since": None}


THREE = [entry("Q1"), entry("Q2"), entry("Q3")]
UNDER_WAY = [entry("Q0", state="started", session="s1")]
BATCH = {"next": "Q1", "limit": None, "withheld": None, "stopped": False, "failed": 0,
         "winding": False, "by_hand": False}
#: Beside the machines of a line's own table, a project as it stands whole.
WHOLE = {
    "paused": billing([*UNDER_WAY, *THREE], [start("Q0")], [row()], paused={"reason": "x"}),
    "paused, nothing under way": billing(THREE, paused={"reason": "x"}),
    "a batch": billing([*UNDER_WAY, *THREE], [start("Q0")], [row()], beside=BATCH),
    "a batch that stopped": billing([*UNDER_WAY, *THREE], [start("Q0")], [row()], beside={
        **BATCH, "stopped": True, "failed": 2}),
    "a batch that ends": billing([*UNDER_WAY, *THREE], [start("Q0")], [row()], beside={
        **BATCH, "winding": True}),
    "over the budget": billing(THREE, usage={"hold": "over"}),
    "the budget cannot be read": billing(THREE, usage={"hold": "unknown"}, offered_machine=[
        {"action": "greenlight", "arg": None, "key": "oracle|chain:greenlight"}]),
    "a conversation opened by hand": billing(THREE, rows=[row("s7")]),
    "held by one": billing(THREE, rows=[window()], idle=idle(
        "Q1", window={"name": None, "session": None})),
    "held, below a suggestion": billing(
        [entry("Q1", mode="propose"), entry("Q2"), entry("Q3")], rows=[window()],
        idle=idle("Q2", window={"name": None, "session": None})),
    "several behind one that failed": billing([
        entry("Q5", state="failed"), entry("Q6", unmet=[("Q5", "never")]),
        entry("Q7", unmet=[("Q5", "never")]), entry("Q8")]),
    "several that wait for one": billing([
        entry("Q1", waited_on=True), entry("Q2", unmet=[("Q1", "pending")]),
        entry("Q3", unmet=[("Q1", "pending")])]),
    "its tries are spent": billing([*UNDER_WAY, *THREE], [start("Q0", lost=lost("spent"))],
                                   [row(alive=False)]),
    "it waits for another": billing([entry("Q1", waited_on=True), entry("Q2", unmet=[
        ("Q1", "pending")]), entry("Q3")]),
    "a circle above the rest": billing(
        [entry("Q2", unmet=[("Q3", "pending"), ("IDEA_3", "pending")], held=True), entry("Q4"),
         entry("Q3", unmet=[("Q2", "pending")], held=True)],
        loops=[{"entries": ["Q2", "Q3"]}], hold={"entry": "Q2", "entries": ["Q2", "Q3"]}),
    "suggestions": billing([entry("Q1", mode="propose"), entry("Q2")], proposals=[
        _suggested(), _suggested("BUG_1", "Q1"), _suggested("BUG_1", "Q2")]),
}


def _offering(machine: Machine) -> Machine:
    """``machine`` with what the chain itself offers in the state it is in."""
    machine = copy.deepcopy(machine)
    for key, state in machine.chains["projects"].items():
        queued = [e for e in state["entries"] if e["state"] == "queued"]
        state["offered"] = chainview._offers(key, queued, state["paused"], state["current"],
                                             state["proposals"], state.get("beside"))
    return machine


def _drawn(machine: Machine) -> Iterable[Action]:
    """Every action the app draws of the lines: on a card or in the fold that holds it, on the
    sheet of each stop as the line has it, and on the project's screen."""
    reads, feature = machine.read(), linescreens.contribution()

    def on(card: Card) -> Iterable[Action]:
        yield from (card.action,) if card.action is not None else ()
        for one in card.holds:
            yield from on(one)

    for card in linescreens.front(reads, [feature]).waits:
        yield from on(card)
    for project in reads.projects:
        yield from linescreens.project(reads, project.key, [feature]).actions
        line = lines.line(reads, project, 99)
        for stop in (*line.past, *line.now, *line.next):
            yield from stopsheet.sheet(reads, stop.key, lambda subject: ()).actions


def _missing(machine: Machine) -> set[tuple[str, str]]:
    """What the chain offers and the app does not, with the kind of stop it would be on."""
    machine = _offering(machine)
    reads, drawn = machine.read(), {action.confirm for action in _drawn(machine)}
    kinds = {case.task.id or case.task.item: kind.id
             for project in reads.projects
             for case, kind in judged_stops(project, reads.usage, reads.at) if case.task}
    return {(offer.action, kinds.get(offer.arg, "")) for project in reads.projects
            for offer in (*project.offers, *reads.offers) if offer.key not in drawn}


#: Left out by name (I27): a task that is cut off starts nowhere on the line until the user has
#: decided, so moving it does nothing; and taking a suggestion off is what "Dismiss" runs.
LEFT_OUT = {("move_up", "never"), ("move_down", "never"), ("remove", "offer")}
#: What stands several to a stop is acted on as one (interfaces/oracle-app/screens): the stop
#: has "Take these off", and no single one of them is moved.
AS_ONE = {"several behind one that failed": {("remove", "never")},
          "several that wait for one": {
              ("remove", "waits"), ("move_up", "waits"), ("move_down", "waits")}}
#: And what the user let go with today's page: a suggestion is accepted first, and then moved
#: (ruling 48).
GONE = {("move_up", "offer"), ("move_down", "offer"), ("move_up", "held")}
MACHINES = {**{name: machine for name, (machine, *_) in STATES.items()}, **WHOLE}


@pytest.mark.parametrize("name", MACHINES)
def test_item_08_what_the_chain_offers_is_offered_in_the_app(name):
    assert _missing(MACHINES[name]) <= LEFT_OUT | AS_ONE.get(name, set()) | GONE


def test_item_08_what_is_left_out_is_still_offered_on_the_machines_here():
    """Or the reasons above would speak of nothing."""
    found = {name: _missing(machine) for name, machine in MACHINES.items()}
    assert set().union(*found.values()) == LEFT_OUT | GONE | set().union(*AS_ONE.values())
    assert all(pairs <= found[name] for name, pairs in AS_ONE.items())


def test_item_08_every_action_of_the_chain_is_met_on_a_machine_here():
    offered = {offer.action for machine in MACHINES.values()
               for read in [_offering(machine).read()]
               for offer in (*read.offers, *read.projects[0].offers)}
    assert offered == set(chainview._ARGV) | {chainview.GREENLIGHT}


@pytest.mark.parametrize("name", [name for name in MACHINES if name.startswith("held")])
def test_item_08_a_held_task_has_the_ways_of_the_screens_page_in_its_order(name):
    machine = _offering(MACHINES[name])
    state = machine.chains["projects"][BILLING]
    state.update(digest="d1g", closable=[])
    state["offered"] += deeds.offered(state)
    held = next(stop for stop in lines.line(machine.read(), machine.read().projects[0], 99).next
                if stop.kind == "held")
    shown = stopsheet.sheet(machine.read(), held.key, lambda subject: ())
    assert [action.id for action in shown.actions] == [
        "windows", "start", "move_down", "done", "remove"]


def test_item_08_in_a_circle_each_task_may_drop_the_wait_that_closes_it():
    """Where they stand apart on it. Of neighbours, one stop, it is asked below."""
    machine = _offering(WHOLE["a circle above the rest"])
    state = machine.chains["projects"][BILLING]
    state["digest"] = "d1g"
    state["offered"] += deeds.offered(state)
    # The first waits for something else as well, and goes on doing so.
    for one, dropped in (("Q2", ["--on", "Q3"]), ("Q3", [])):
        shown = stopsheet.sheet(machine.read(), f"{BILLING}|stop:{one}", lambda subject: ())
        (drop,) = (action for action in shown.actions if action.id == "unwait")
        assert drop.words == "Start without it"
        found = chainview.derive(machine.chains, machine.document, drop.confirm, "/")
        assert found.argv == (
            "invariant", "queue", "unwait", one, *dropped, "--if-unchanged", "d1g")


def test_item_08_the_wait_that_ends_a_circle_is_dropped_and_it_is_gone(begin):  # noqa: F811
    """Over a real line, by its own command: the card, the circle's sheet, the yes, the line."""
    mac = begin("circle")

    def reads():
        return FreshReader(mac.document, mac.reader.read, ended=lambda _: {}, titles=lambda _: {},
                      clock=lambda: NOW).read()

    before = reads()
    assert [set(one) for one in before.projects[0].loops] == [{"Q1", "Q2"}]
    (card,) = [one for one in linescreens.front(before, [linescreens.contribution()]).waits
               if one.kind in ("loop", "circle")]
    shown = stopsheet.sheet(before, card.action.opens.to, lambda subject: ())
    drop, off = shown.actions
    assert (drop.id, drop.words, off.words) == ("unwait", "Start without it", "Take these off")
    assert shown.means[-1] == "The circle is gone once “a” no longer waits."
    asked = mac.remote.confirm(PHONE, drop.confirm, "", stepwords.WORDING).body
    assert asked["words"]["title"] == "Start “a” without waiting?"
    assert mac.remote.act(PHONE, drop.confirm, asked["nonce"], stepwords.WORDING).body["job"]["ok"]
    assert mac.ran[0][1:4] == ("queue", "unwait", "Q1")
    after = reads()
    assert after.projects[0].loops == () and after.projects[0].task("Q1").waits == ()
    assert after.projects[0].task("Q2").waits != ()          # nobody else's wait went


# -- item 6: a step, from its sheet to what became of it --------------------------------------------


@pytest.fixture
def mac(tmp_path):
    """A Mac with one task whose next step is the one asked for, and the app's own routes."""
    return Stepping(tmp_path)


class Stepping:
    def __init__(self, tmp_path) -> None:
        self.row = {**row("s1", worktree=str(tmp_path), branch="session/s1", root="/r"),
                    "project_name": "Billing"}
        self.row["hosts"][0]["attach"] = "round-the-sums"
        self.asked = Asked(tmp_path / "home", {"projects": [{
            "project": {"key": BILLING, "name": "Billing", "root": str(tmp_path)},
            "rows": [self.row]}]})
        self.asked.remote.actions.terminal = self.opens
        self.cwd = str(tmp_path)

    def opens(self, step) -> str:
        if self.asked.status:
            raise InvariantError(self.asked.output)
        return self.asked.opens(step)

    def key(self, name: str) -> str:
        if name in KEYED:
            return KEYED[name]
        words, more = STEPS[name]
        self.row["recommendation"] = {
            "label": name, "kind": more.get("kind", "run"), "argv": ["invariant", *words],
            "cwd": self.cwd, "env": more.get("env", {}), "detail": "", "masked": []}
        return f"{BILLING}|s1"

    def moves(self, name: str) -> None:
        """What was asked about is another by now."""
        if name == "attach":
            self.row["hosts"][0]["alive"] = False
        elif name == "overturn":
            self.asked.verdicts = lambda document, landing: [{**VERDICT, "status": "fail"}]
        else:
            self.row["recommendation"]["argv"] = ["invariant", "session", "review", "--id", "s2"]

    def ask(self, path: str, request=None, **query):
        routes = {e.route.path: e for e in actionroutes.group(self.asked.remote).endpoints}
        return routes[path].answer(Call(PHONE, {}, query, request, b"", lambda: NOW))


KEYED = {"attach": f"{BILLING}|s1|attach",
         "overturn": f"{BILLING}|review:overturn:s1:solid.open-closed"}


@pytest.mark.parametrize("name", stepwords.STEPS)
class TestItem06:
    def confirmed(self, mac, name):
        shown = mac.ask("/confirm", key=mac.key(name), note="It has two handles.").value
        assert shown.nonce and shown.refused is None
        return shown

    def test_item_06_it_is_confirmed_and_runs_as_its_sheet_says(self, mac, name):
        step, shown = stepwords.STEPS[name], self.confirmed(mac, name)
        assert (shown.run, shown.sentence.endswith(".")) == (step.run, True)
        assert mac.asked.ran == []
        job = mac.ask("/act", Act(mac.key(name), shown.nonce)).value
        called = (" In the agent’s own app it is called “round-the-sums-s1”."
                  if name.startswith("resume") else "")
        # What only opens a terminal took no time of its own.
        took = "" if name.startswith("resume") else " It took 3 s."
        assert (job.state, job.ok, job.headline, job.line, job.why) == (
            "done", True, step.headline, step.done + called + took, None)
        command = next(one.value for one in shown.technical if one.name == "Command")
        assert [shlex.join(argv) for argv in mac.asked.ran] == [
            command.removeprefix("INVARIANT_SESSION_ID=s1 ")]

    def test_item_06_once_the_state_moved_nothing_runs_and_it_says_so(self, mac, name):
        shown = self.confirmed(mac, name)
        key = mac.key(name)
        mac.moves(name)
        refused = mac.ask("/act", Act(key, shown.nonce))
        assert isinstance(refused, Refused) and refused.sentence.endswith("Nothing was done.")
        assert mac.asked.ran == []

    def test_item_06_why_it_failed_is_said_with_the_whole_output(self, mac, name):
        shown, step = self.confirmed(mac, name), stepwords.STEPS[name]
        mac.asked.status = 1
        mac.asked.output = "one\ntwo\ninvariant: refused: not signed\n"
        job = mac.ask("/act", Act(mac.key(name), shown.nonce)).value
        assert (job.ok, job.headline, job.line) == (
            False, step.failed,
            f"{step.failure} It stopped after {1 if name.startswith('resume') else 3} s.")
        # What opens a terminal gives no number of its own.
        number = "" if name.startswith("resume") else (
            " The command ended with the number 1.")
        assert job.why == f"Its sign-off did not come in time. Nothing was done.{number}"
        assert job.output == mac.asked.output

    def test_item_06_a_terminal_has_the_line_it_is_opened_with(self, mac, name):
        """Behind "Exact command and folder", as on today's sheet."""
        shown = self.confirmed(mac, name)
        named = {one.name: one.value for one in shown.technical}
        opens = STEPS[name][1].get("kind") == "terminal" if name in STEPS else False
        assert ("Opened with" in named) == opens
        assert not opens or named["Opened with"] != named["Command"]

    def test_item_06_an_end_nobody_could_write_down_is_said_too(self, mac, name):
        shown, record = self.confirmed(mac, name), mac.asked.remote.audit.record

        def torn(line):
            if line["event"] == "done":
                raise StateError("disk full")
            record(line)
        mac.asked.remote.audit.record = torn
        job = mac.ask("/act", Act(mac.key(name), shown.nonce)).value
        assert (job.ok, job.why) == (True, "The Mac could not write down how this ended.")

    def test_item_06_what_became_of_it_is_found_after_the_page_was_loaded_again(self, mac, name):
        shown, step = self.confirmed(mac, name), stepwords.STEPS[name]
        mac.asked.later = True
        job = mac.ask("/act", Act(mac.key(name), shown.nonce)).value
        assert (job.state, job.headline, job.line) == ("running", deedwords.UNDER_WAY, step.run)
        for work in mac.asked.deferred:
            work()
        assert mac.ask("/job", id=job.id).value.headline == step.headline
        if name != "overturn":  # that one is of a landing, and its follow-up is on the line
            (told,) = actionroutes.ran(mac.asked.remote, PHONE, f"{BILLING}|s1")
            assert (told.job, told.says) == (job.id, step.ran[0])


@pytest.mark.parametrize("action", ["pause", "move_up", "first"])
def test_how_long_an_action_took_is_said_once_it_is_done(action):
    """Of a step its headline says more than that."""
    job = {"argv": [], "action": action, "state": "done", "ok": True, "elapsed": 2.4}
    assert stepwords.WORDING.told(job)["headline"] == "Done in 3 s"
    for more in ({"state": "running", "ok": None}, {"ok": False}):
        assert " s" not in stepwords.WORDING.told({**job, **more})["headline"]


def test_the_work_a_task_is_goes_by_its_own_name_under_the_technical_details():
    shown = stopsheet.sheet(billing([entry("Q1", ref="IDEA_2")]).read(), f"{BILLING}|stop:Q1",
                            lambda subject: ())
    assert ("Work", "IDEA_2") in [(one.name, one.value) for one in shown.technical]


# -- how a line can stand -------------------------------------------------------------------------------

_TWO = [entry("Q1"), entry("Q2")]
_BY_HAND = "Under way, in a conversation opened by hand"
_CALLS = "One call for you here."
_QUIET = "No calls for you here."
#: Each way today's page has the chain stand, on a machine that stands so: the line's sentence and
#: whether anything is asked, on its project's screen.
HOLDS = {
    "running": (billing([*UNDER_WAY, *THREE], [start("Q0")], [row()]), "Under way",
                "No calls for you here. The next task starts by itself when this one is done."),
    "starting": (MACHINES["running, its window opens"], "Opening a conversation", _QUIET),
    "starting_next": (billing(_TWO, beside=BATCH), "Nothing under way", _QUIET),
    "starting_soon": (billing(_TWO, idle=idle(due_epoch=1.0)), "Starting soon",
                      "No calls for you. The next task starts by itself after ten quiet minutes."),
    "reopening": (MACHINES["reopening"], "Its conversation closed, reopening by itself",
                  "No calls for you. The conversation reopens by itself."),
    "stuck": (MACHINES["stuck"], "Its conversation closed, your call", _CALLS),
    "not_running": (billing(_TWO, idle=idle(failed=2)), "Nothing under way, your call", _CALLS),
    "stopped": (billing(_TWO, beside={**BATCH, "stopped": True, "failed": 2}),
                "Nothing under way, your call", _CALLS),
    "batch_ending": (billing(_TWO, beside={**BATCH, "next": None, "winding": True}),
                     "Nothing under way", _QUIET),
    "hand_held": (billing(_TWO, rows=[row("s7")], beside={
        **BATCH, "next": None, "by_hand": True}), _BY_HAND, _QUIET),
    "not_yet": (billing(_TWO, beside={**BATCH, "next": None}), "Nothing under way", _QUIET),
    "waiting": (billing(_TWO), "Nothing under way", _QUIET),
    "idle": (billing(), "Nothing to do", _QUIET),
    "paused": (WHOLE["paused, nothing under way"], "Paused",
               "No calls for you here. Nothing starts until you resume it."),
    "unread": (billing(error="torn", error_from="queue"), "Cannot be read",
               "Nothing can be done here until it can be read again."),
    "unread/unchecked": (
        billing(error="torn", error_from="queue", usage={"hold": "unchecked", "cap": None}), "Cannot be read",
        "Nothing can be done here until it can be read again."),
    "loop_held": (WHOLE["a circle above the rest"], "Held by tasks that wait in a circle", _CALLS),
    "window_held": (MACHINES["held"], "Held by 2 open conversations",
                    "No calls for you. While those conversations stay open, the tasks on the line wait."),
    # The task of another conversation, which stands on the line itself.
    "limit_held": (billing(_TWO, rows=[row("s7")], idle=idle(withheld="it is live")), _BY_HAND, _QUIET),
    "limit_held/hours": (billing(_TWO, idle=idle(limit="hours")), "Waiting for its service hours",
                         ("No calls for you. The tasks on the line wait for the service hours, then "
                         "start by themselves.")),
    "limit_held/daily_cap": (
        billing(_TWO, idle=idle(limit="daily_cap")), "Done starting for today",
        ("No calls for you. This project has had its starts for today; the tasks on the line start by "
        "themselves tomorrow.")),
    "limit_held/machine_cap": (
        billing(_TWO, idle=idle(limit="machine_cap")), "Waiting for a task elsewhere to end",
        ("No calls for you. As many tasks are under way on the Mac as you allow; the tasks on the line "
        "start by themselves once one ends.")),
    "limit_held/unallowed": (
        billing(_TWO, idle=idle(limit="unallowed"), loosened=["chain.weekly_usage_max"]),
        "Your call: a setting on this Mac was loosened",
        ("Your call: one of your settings on this Mac was loosened, and nobody allowed it. Put it back, "
        "or sign it at the Mac. Until you do, nothing here starts by itself.")),
    "limit_held/space": (
        billing(_TWO, idle=idle(limit="space"), space=Space(44 * GB), offered=[offer("start", "Q1")]), "The next task waits until there is space",
        ("Nothing starts here by itself until 50 GB are free on the Mac. Now it is 44. Make room there, or "
        "start the next task yourself.")),
    "held": (WHOLE["the budget cannot be read"], *(_UNKNOWN := (
        "Your call: the week’s budget cannot be read",
        ("Your call: this week’s budget cannot be read. Until it can, or you let the work go ahead, "
        "nothing here starts by itself.")))),
    "held/unknown": (WHOLE["the budget cannot be read"], *_UNKNOWN),
    "held/unchecked": (billing(_TWO, usage={"hold": "unchecked", "cap": None}),
                       "Your call: your settings cannot be checked", UNCHECKED),
    "held/over": (WHOLE["over the budget"], "Waiting for the week’s budget",
                  ("No calls for you. The budget you set for the week is used up, so nothing here starts "
                  "by itself until less of it is used. Once it cannot be read any more, Oracle asks you.")),
}


@pytest.mark.parametrize("name", HOLDS)
def test_a_line_says_how_it_stands_and_whether_anything_is_asked(name):
    machine, says, asked = HOLDS[name]
    shown = linescreens.project(machine.read(), BILLING, [linescreens.contribution()])
    assert (shown.line.says, shown.asked) == (says, asked)


def test_every_way_the_chain_can_stand_is_met_here():
    assert set(HOLDS) == set(parity_lines.TABLE["hold"])
