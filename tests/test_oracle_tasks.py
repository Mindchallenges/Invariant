"""A task's screen, its cards, its steps and where its notices lead (ADR-045 I14).

Each kind of task a Mac can have is recorded as the scan hands it on, and asked for
its screen, its card and its step together, over the web agent's own routes."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from app_words import in_the_source_of, old_words
from tasks_page import (
    BY_SESSION,
    HOST,
    KEY,
    OF,
    STOPPED,
    TaskMac,
    step,
)
from test_oracle_reads import (
    BILLING,
    NOW,
    Machine,
    entry,
    idle,
    iso,
    lost,
    offer,
    row,
    signal,
    start,
    state,
    window,
)

from invariant.cli import main as cli_main
from invariant.cli import task_wiring
from invariant.core import machines
from invariant.core.errors import StateError
from invariant.core.plainwords import plain
from invariant.oracle import (
    appaddress,
    callreads,
    chainstep,
    hostcards,
    panel,
    slots,
    stepwords,
    taskcards,
    taskscreen,
    taskwords,
    watcher,
    waywords,
)
from invariant.oracle.appaddress import Addresses
from invariant.oracle.chainstep import ChainStep
from invariant.oracle.contract import opening
from invariant.oracle.contract.shared import Action, Opens
from invariant.oracle.contract.tasks import Step
from invariant.oracle.hostcards import Dropped, Unheard
from invariant.oracle.lostwords import LOST_WORDS
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.reads import stop_key

LOOK = "It needs you to look. If you do nothing, it stays as it is."
#: Of one that is silent nobody knows what comes of doing nothing.
SILENT = "It needs you to look."
AT_THE_MAC = {"turn_state": "busy", "turn": "running"}


@dataclass(frozen=True)
class Kind:
    """One kind of task: what the scan says of it, and what its screen, its step
    and its card say."""

    row: dict
    says: str
    tone: str = "plain"
    step: str | None = None
    card: tuple[str, str] | None = None
    going: str | None = None
    waiting: str | None = None
    host: dict = field(default_factory=dict)
    #: Whether the line follows it.
    followed: bool = True
    #: The way to answer, where the agent waits or its conversation is closed.
    answer: str | None = None


KINDS = {
    "at work": Kind(AT_THE_MAC, "No calls for you here. The agent is at work."),
    "its turn is over": Kind(
        {"signals": [signal("your_turn")]},
        "No calls for you here. The agent has ended its turn and goes on when you write to it."),
    "it left work going": Kind(
        {"turn_state": "background", "background": {"agents": 1, "commands": 2}},
        "No calls for you here. The agent waits for work it left going, and then goes on.",
        going="The agent left 1 helper and 2 commands going, and waits for that."),
    "a permission": Kind(
        {"signals": [signal("waiting", "permission")],
         "recommendation": step("pipeline", "gates", "--id", "s1")},
        "The agent waits for your answer in its conversation. Nothing more happens here until "
        "you give it.", "warn", None,
        ("permission", "“Round the sums” asks for your permission."), waiting="permission",
        answer="Answer the agent"),
    "a question of its own": Kind(
        {"signals": [signal("waiting", "question")]},
        "The agent waits for your answer in its conversation. Nothing more happens here until "
        "you give it.", "warn", None,
        ("permission", "“Round the sums” asks you something."),
        waiting="question", answer="Answer the agent"),
    "a filed question": Kind(
        {"signals": [signal("waiting", "filed")]},
        "The agent has asked you a question. Answer it in its conversation on the Mac.", "warn"),
    "an input": Kind(
        {"signals": [signal("waiting", "input")]},
        "The agent waits for an answer that can only be given on the Mac. Nothing more happens "
        "here until you give it.", "warn", None,
        ("input", "“Round the sums” waits for an answer that can only be given on the Mac.")),
    "it does not get on": Kind(
        {"signals": [signal("stuck", "reported")],
         "report": {"outcome": "stuck", "note": "No key for the bank.", "at": iso(NOW - 60)},
         "recommendation": step("context", "--id", "s1")},
        "The agent does not get on without you. Nothing more happens here until you write to it.",
        "warn", "Show what it was told",
        ("stuck", ("“Round the sums” does not get on without you. It says: “No key for the "
                   "bank”.")), going="It says: “No key for the bank.”",
        answer="Write to the agent"),
    "stopped by a rule": Kind(
        {**STOPPED, "recommendation": step("pipeline", "gates", "--id", "s1")},
        "The agent waits for you to choose. Nothing more happens here until you do.", "warn",
        None, ("problem", "“Round the sums” cannot go on. Stopped by “Billing keeps to itself”."),
        going="A checkpoint refused its last step."),
    "it can be inspected": Kind(
        {"signals": [signal("finished", "ready")],
         "recommendation": step("session", "review", "--id", "s1")},
        "It is finished and can be inspected. If you do nothing, it stays as it is.", "warn",
        "Inspect it", ("finished", "“Round the sums” is finished and can be inspected.")),
    "it can land": Kind(
        {"signals": [signal("finished", "reviewed")],
         "recommendation": step("session", "merge", "--id", "s1")},
        "It is finished and can land. If you do nothing, it stays as it is.", "warn", "Land it",
        ("finished", "“Round the sums” is finished and can land.")),
    "its tests fail": Kind(
        {"signals": [signal("error", "tests")],
         "pipeline": {"methodology": "tdd", "state": "green", "last_test": {"failed": 3}},
         "recommendation": step("pipeline", "test", "--id", "s1", "--selector", "a")},
        LOOK, "bad", "Run the tests again", ("problem", "Tests fail in “Round the sums”."),
        going="The last test run had 3 failures."),
    "its tests can only be run on the Mac": Kind(
        {"signals": [signal("error", "tests")],
         "recommendation": step(kind="info", argv=[], reason="rerun_unscoped")},
        LOOK, "bad", "Look at its conversation", ("problem", "Tests fail in “Round the sums”."),
        going="Its tests can only be run again in its own conversation, on the Mac."),
    "a check of the Mac's failed": Kind(
        {"signals": [signal("error", "degraded")], "recommendation": step("doctor")},
        LOOK, "bad", "Check the setup",
        ("problem", "A check on the Mac failed in “Round the sums”."),
        going="A check on the Mac failed in its conversation."),
    "nothing happens": Kind(
        {"signals": [signal("stalled", "unknown")],
         "recommendation": step("context", "--id", "s1")},
        SILENT, "bad", "Show what it was told",
        ("problem", "Nothing happens in “Round the sums”, and it does not wait for an answer."),
        going="Nothing happens in its conversation, though it does not wait for an answer."),
    "no progress": Kind(
        {"signals": [signal("stuck")]}, SILENT, "bad", "Look at its conversation",
        ("problem", "“Round the sums” shows no progress."), going="It shows no progress."),
    "what it left going shows no progress": Kind(
        {"signals": [signal("stuck", "background")], "turn_state": "background",
         "background": {"agents": 1, "commands": 0}}, SILENT, "bad", "Look at its conversation",
        ("problem", "“Round the sums” shows no progress."), going="It shows no progress."),
    "the documents are free": Kind(
        {"signals": [signal("docs_granted")]},
        "It can go on: the documents it needed are free now. Nothing more happens here until "
        "you write to its agent, and until then no other task can have them.", "warn", None,
        ("docs", "“Round the sums” can go on: the documents it needed are free now."),
        answer="Write to the agent"),
    "it waits for documents": Kind(
        {"signals": [{**signal("docs_queued"), "alert": False}],
         "docs_lock": {"held": [], "waiting": {"unit": "u", "position": 1, "holder": "s9"}}},
        "No calls for you here. It waits for documents another task holds. Its turn comes "
        "when they are free."),
    "it stopped at a usage limit": Kind(
        {"signals": [signal("stalled", "limit")],
         "recommendation": step("context", "--id", "s1")},
        SILENT, "bad", "Show what it was told",
        ("problem", "“Round the sums” stopped at a usage limit. It can go on once that is over."),
        going="It stopped at a usage limit and can go on once that is over."),
    "its last turn ended in an error": Kind(
        {"signals": [signal("stalled", "error")],
         "recommendation": step("context", "--id", "s1")},
        SILENT, "bad", "Show what it was told",
        ("problem", ("The last turn of “Round the sums” ended in an error, and nothing has "
         "happened since.")),
        going="Its last turn ended in an error, and nothing has happened since."),
    "its folder is gone": Kind(
        {"signals": [signal("stranded")],
         "recommendation": step("session", "reap", "--dry-run")},
        LOOK, "bad", "See what a clean-up would leave behind",
        ("problem", "The folder of “Round the sums” is gone."), going="Its folder on the Mac is gone."),
    "its conversation is gone": Kind(
        {"signals": [signal("host_gone")], "recommendation": step(
            "session", "resume", "--id", "s1", "--force", kind="terminal")},
        "Its conversation is closed, so nothing is under way. If you do nothing, it stays as it "
        "is.", "warn", host={"alive": False}, answer="Reopen the conversation", followed=False,
        card=("lost", ("A task with no title: its conversation on the Mac closed, and nothing "
                       "reopens it by itself."))),
    "it was put aside": Kind(
        {"signals": [signal("parked")], "recommendation": step(
            "session", "resume", "--id", "s1", kind="terminal")},
        "Its conversation is closed, so nothing is under way. If you do nothing, it stays as it "
        "is.", "warn", host={"alive": False}, answer="Reopen the conversation", followed=False,
        card=("lost", ("A task with no title: its conversation on the Mac closed, and nothing "
                       "reopens it by itself."))),
    "it has landed": Kind(
        {"signals": [signal("teardown_pending")], "worktree": "/work/s1", "branch": "session/s1",
         "recommendation": step("session", "teardown", "--id", "s1")},
        "No calls for you here. It has landed; only its folder and its branch are left.",
        "plain", "Remove its folder and branch"),
}


@pytest.fixture
def make(tmp_path):
    made = []

    def one(**fields) -> TaskMac:
        made.append(TaskMac(tmp_path / str(len(made)), **fields))
        return made[-1]

    return one


def of(make, kind: Kind) -> TaskMac:
    return make(waiting=kind.waiting, host=kind.host, current=None if kind.followed else [], **{"turn": "ended", **kind.row})


# -- each kind of task ------------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS.values(), ids=KINDS)
def test_each_recorded_task_gives_its_screen_and_its_step(make, kind):
    task = of(make, kind).look()
    assert (task.key, task.name, task.title) == (KEY, "Billing", "Round the sums")
    assert (task.says, task.tone) == (kind.says, kind.tone)
    assert (task.step.title if task.step else None) == kind.step
    assert (task.answer.title if task.answer else None) == kind.answer
    assert kind.going is None or kind.going in task.going
    for said in (task.says, task.title, *task.going, *(one.says for one in task.more)):
        assert plain(said), said


@pytest.mark.parametrize("kind", KINDS.values(), ids=KINDS)
def test_each_recorded_task_gives_its_one_card(make, kind):
    """Of a conversation that is closed the line has it, where nothing reopens it."""
    mine = [(card.kind, card.says) for card in of(make, kind).cards() if card.session == "s1"]
    assert mine == ([kind.card] if kind.card else [])


#: The tasks with something to run: what only opens a conversation is not among them.
RUN = {name: k for name, k in KINDS.items()
       if {k.step, k.answer} - {None, *(title for title, _says in taskwords.ANSWERS.values())}}


@pytest.mark.parametrize("kind", RUN.values(), ids=RUN)
def test_the_step_that_is_due_is_asked_about_run_and_told(make, kind):
    mac = of(make, kind)
    task = mac.look()
    due = task.step or task.answer
    status, asked = mac.ask_app("/confirm", key=due.action.confirm)
    assert status == 200 and asked["refused"] is None, asked
    assert old_words([asked["title"], asked["sentence"], asked["run"]]) == [] and asked["title"].endswith("?")
    status, job = mac.ask_app("/act", {"key": asked["key"], "nonce": asked["nonce"]})
    assert status == 200 and job["ok"], job
    assert job["over"] == "Billing, Round the sums"
    assert plain(job["line"]) and job["line"].endswith(".") and old_words(
        [job["headline"], job["line"]]) == []
    if kind.row["recommendation"]["kind"] == "run":
        assert mac.ran == [tuple(kind.row["recommendation"]["argv"])]


def test_the_key_of_the_entry_and_of_the_conversation_find_the_same_task(make):
    mac = make(**AT_THE_MAC)
    one, other = mac.look(KEY), mac.look(BY_SESSION)
    assert other == replace(one, key=BY_SESSION) or other == one


@pytest.mark.parametrize("key", ["", "x", f"{BILLING}|stop:Q9", f"{BILLING}|stop:session:s9",
                                 f"{BILLING}|stop:Q2", "/gone|stop:Q1"])
def test_a_key_nobody_has_is_said_to_be_gone(make, key):
    mac = make(entries=[entry("Q1", session="s1", state="started"), entry("Q2")])
    assert mac.ask_app("/task", key=key) == (404, "This task is not on the line any more.")


@pytest.mark.parametrize("turn, says", [
    ({"turn_state": "busy", "turn": "running"}, "It needs you to look. Its agent goes on meanwhile."),
    ({"turn_state": "background", "background": {"agents": 1, "commands": 0}},
     "It needs you to look. Its agent goes on meanwhile."), ({}, LOOK)])
def test_no_first_line_denies_what_goes_on(make, turn, says):
    assert make(signals=[signal("error", "degraded")], **turn).look().says == says


@pytest.mark.parametrize("signals, card", [
    ([signal("finished", "reviewed")], 0), ([signal("error", "tests")], 0),
    ([signal("stuck", "reported")], 1), ([signal("docs_granted")], 1)])
def test_while_a_helper_goes_on_what_its_agent_may_still_change_calls_nobody(make, signals, card):
    mac = make(signals=signals, turn_state="background", background={"agents": 1, "commands": 0})
    task = mac.look()
    assert len(mac.cards()) == card and (task.tone == "warn") == bool(card)
    assert "Nothing more happens" not in task.says and "stays as it is" not in task.says


def test_a_task_opened_by_hand_has_its_screen_too(make):
    mac = make(entries=[entry("Q9")], current=[], **AT_THE_MAC)
    assert mac.look(BY_SESSION).title == "Round the sums"
    assert stop_key(BILLING, "session:s1") == BY_SESSION


# -- what stands on it ------------------------------------------------------------------------


def test_a_sign_off_that_waits_comes_before_all_else(make):
    mac = make(**STOPPED)
    assert mac.look().stopped and mac.look().signoff is None
    mac.asked = [{"id": "a1", "session": "s9"}, {"id": "b2", "session": "s1"}]
    task = mac.look()
    assert task.signoff == Opens("screen", "signoff", {"id": "b2"})
    assert task.says == ("The agent waits for your sign-off. What it asks for is not done before "
                         "you answer.") and task.tone == "warn"
    assert task.stopped == () and task.stopped_more == 0
    mac.features.pop()                                    # an app without the sign-offs
    assert mac.look().signoff is None
    assert mac.look().says.startswith("The agent waits for your sign-off. Answer it on the Mac:")


@pytest.mark.parametrize(("cause", "title", "words"), [
    ("permission", "Answer the agent",
     ("It asks for your permission in its conversation, where you see exactly what for.")),
    ("question", "Answer the agent", "It asks you something in its conversation."),
])
def test_where_the_agent_waits_the_way_is_to_answer(make, cause, title, words):
    mac = make(signals=[signal("waiting", cause)], waiting=cause,
               recommendation=step("pipeline", "test"))
    answer = mac.look().answer
    assert (answer.title, answer.says) == (title, words)
    assert (answer.action.words, answer.action.confirm) == ("Open the conversation", None)
    assert answer.action.opens == Opens("screen", "conversation", {"of": OF})
    mac.row["hosts"][0]["alive"] = False
    assert mac.look().answer is None, "nothing can be answered where nothing is open"


def test_a_question_it_filed_has_its_way_at_the_top(make):
    mac = make(signals=[signal("waiting", "filed")], waiting="input",
               recommendation=step("pipeline", "test"))
    asks = Step("Answer its question", "Which date?", Action(
        "question", "Open the question", None, Opens("screen", "question", {"id": "q1"}), None))
    assert mac.look().answer is None, "no feature here has the question"
    mac.features.append(slots.Contribution(
        "oracle-questions", screens=("question",), steps=lambda _session, _reads: (asks,)))
    task = mac.look()
    assert task.answer == asks and task.step is None and asks not in task.more
    assert task.says.startswith("The agent has asked you a question.")


def test_sign_offs_nobody_can_read_leave_the_task_as_it_is():
    """The first screen asks this of every task, so a broken home must not take it down."""
    def broken(_rp):
        raise StateError("x")

    assert task_wiring.waiting(SimpleNamespace(view=broken)) == {}


def test_its_last_words_and_where_its_conversation_is(make):
    mac = make(**AT_THE_MAC)
    mac.talked()
    task = mac.look()
    assert [(one.by, one.text) for one in task.last] == [
        ("you", "Yes, the dates first."), ("agent", "The dates are right now.")]
    assert (task.conversation, task.closed) == (OF, None)
    assert (task.can_tell, task.why_not) == (True, None)


def test_a_closed_conversation_says_why_there_is_none(make):
    task = make(host={"alive": False}, signals=[signal("host_gone")]).look()
    assert task.conversation is None and task.last == ()
    assert task.closed == "Its conversation is closed."
    assert not task.can_tell and task.why_not == (
        "Its conversation is closed, so nothing can be sent to its agent.")


def test_a_conversation_the_line_opens_again_asks_for_nothing(make):
    def closed(**lost_):
        return make(host={"alive": False}, signals=[signal("host_gone")],
                    current=[start(lost=lost(**lost_))]).look()

    due = closed(why="again", due=NOW + 60)
    assert (due.says, due.tone) == (
        "No calls for you here. Its conversation closed, and it reopens by itself.", "plain")
    spent = closed(why="spent")
    words, where = LOST_WORDS["spent"]
    assert spent.tone == "warn" and spent.going == (words,) and spent.says.endswith(where)
    # One opened and closed by hand is no call, whether or not it can be reopened from here.
    for advice in (None, step("session", "resume", "--id", "s1", "--force", kind="terminal")):
        by_hand = make(host={"alive": False}, entries=[entry("Q9")], current=[],
                       recommendation=advice)
        task = by_hand.look(BY_SESSION)
        assert (task.says, task.tone, by_hand.cards()) == (
            ("No calls for you here. Its conversation is closed. If you do nothing, it stays as it "
             "is."), "plain", ())
        assert (task.answer is not None) == (advice is not None)
        assert by_hand.read()["says"] == "This conversation is closed."
    # The line looks after one it lost without a word of why, too.
    assert make(host={"alive": False}, signals=[signal("host_gone")]).look().says == due.says
    yet = ("It cannot be told yet whether its conversation is still open. If it is closed, it "
           "reopens by itself.")
    untold = make(host={"alive": None}).look()
    assert (untold.says, untold.closed, untold.why_not) == (
        f"No calls for you here. {yet}", yet, yet)
    assert make(host={"alive": None}, current=[]).look().says == (
        "It cannot be told whether its conversation is still open. Look on the Mac.")


@pytest.mark.parametrize("route, state_, here, done", [
    ("tdd", "designing", "Design", []),
    ("tdd", "refactor", "Tests first, then the code", ["Design"]),
    ("tdd", "reviewing", "Checking", ["Design", "Tests first, then the code"]),
    ("bugfix", "reproducing", "Proving the bug", ["Looking at the bug"]),
    ("chore", "doing", "The work", []), ("docs", "drafting", "Writing", [])])
def test_how_far_it_is_along_its_route(make, route, state_, here, done):
    task = make(pipeline={"methodology": route, "state": state_, "last_test": {"failed": 3}},
                plan_done=5, plan_total=7).look()
    assert task.far.says == "5 of 7 parts of its plan are done."
    parts = {part.title: part for part in task.far.parts}
    assert [title for title, part in parts.items() if part.here] == [here]
    assert parts[here].says == "here now, 3 tests fail"
    assert [title for title, part in parts.items() if part.says == "done"] == done
    assert task.far.parts[-1] == replace(task.far.parts[-1], title="Landing", says="comes last")


def test_where_a_project_has_a_route_of_its_own_only_its_plan_is_counted(make):
    own = {"methodology": "ours", "state": "carving"}
    task = make(pipeline=own, plan_done=1, plan_total=1).look()
    assert (task.route, task.far.says, task.far.parts) == (
        "ours", "The one part of its plan is done.", ())
    assert make(pipeline=own).look().far is None
    known = make(pipeline={"methodology": "tdd", "state": "designing"}).look()
    assert (known.route, known.far.says) == ("a new feature", "It has reached “Design”.")


@pytest.mark.parametrize("lane, called", [
    ("tdd", "a new feature"), ("spec-first", "a design first"), ("bugfix", "a fix"),
    ("chore", "a small chore"), ("docs", "a change to the documents"),
    ("docs-project", "a project of documents only"), ("none", "no steps at all"),
    ("Ours", "Ours")])
def test_a_route_has_one_name_on_the_whole_screen(make, lane, called):
    """The settings', by which the user picked it; a project's own is a name and stays one."""
    task = make(pipeline={"methodology": lane}, entries=[
        entry("Q1", session="s1", state="started", methodology=lane)]).look()
    (own,) = task.facts
    assert task.route == called and own.name == "Route"
    assert own.value.lower() == called.lower() and own.value[:1].isupper()


def test_a_task_that_is_on_no_route_yet_names_none(make):
    assert make().look().route is None


def test_every_route_that_is_shipped_has_its_parts():
    assert set(taskwords.ROUTES) == set(machines.pipeline_ids())
    for name, route in taskwords.ROUTES.items():
        machine = machines.load_machine(name)
        told = [one for part in route for one in part.states]
        assert len(told) == len(set(told))
        assert set(machine.states) - set(machine.terminal) <= set(told), name


def test_what_happened_lately_and_the_result_that_can_be_found_again(make):
    mac = of(make, KINDS["its tests fail"])
    mac.row["plan_touched"] = NOW - 7200
    mac.ends = (1, "Three sums are wrong.")
    due = mac.look().step
    _, asked = mac.ask_app("/confirm", key=due.action.confirm)
    _, job = mac.ask_app("/act", {"key": asked["key"], "nonce": asked["nonce"]})
    assert (job["ok"], job["headline"]) == (False, "The tests did not pass")
    recent = mac.look().recent
    assert {one.says: one.job for one in recent} == {
        "The agent finished its turn": None, "The test run failed": job["id"],
        "Its plan was changed": None}
    assert [one.at for one in recent] == sorted((one.at for one in recent), reverse=True)
    assert mac.ask_app("/job", id=job["id"])[1] == job
    other = mac.pair("tablet")
    mac.token = other                                     # a result is its own device's
    assert all(one.job is None for one in mac.look().recent)


def test_what_more_can_be_done_and_which_feature_adds_it(make):
    mac = make(**AT_THE_MAC, chain={"offered": [offer("pause"), offer("close", "s1")]})
    mac.row["hosts"][0]["attach"] = "invariant-round-the-sums"
    mac.machine["projects"][0]["project"]["root"] = "/"
    more = {one.action.id: one for one in mac.look().more}
    assert list(more) == ["terminal", "pause", "line"]
    assert (more["terminal"].title, more["terminal"].says) == (
        "Open in Terminal", "Shows its conversation on the Mac’s screen.")
    assert more["pause"].title == "Pause after this task" and more["pause"].says == (
        "It goes on, and nothing else starts in Billing until you resume it.")
    assert (more["line"].title, more["line"].says, more["line"].action.opens) == (
        "Show it on the line", "Where it stands on Billing’s line.",
        Opens("screen", "project", {"project": BILLING}))
    status, asked = mac.ask_app("/confirm", key=more["terminal"].action.confirm)
    assert (status, asked["title"], asked["run"]) == (
        200, "Open it in Terminal?", "Open in Terminal")
    assert asked["sentence"] == (
        "A Terminal window opens on the Mac and shows this conversation. Closing that window "
        "later does not stop the agent.")


def test_what_it_runs_on_and_what_is_technical(make):
    task = make(**AT_THE_MAC, branch="session/s1", worktree="/work/billing-s1").look()
    assert [(one.name, one.value) for one in task.facts] == [
        ("Runs on", "large"), ("Effort", "Extra high")]
    named = {one.name: one.value for one in task.technical}
    assert named["Task"] == "s1" and named["Folder"] == "/work/billing-s1"
    assert named["Branch"] == "session/s1" and named["Conversation"] == OF


def test_what_it_has_of_the_documents_what_is_owed_and_its_program_are_technical(make):
    """Each as the engine has it: a unit, a step, a number (DEC_ADR_045_I27B)."""
    lock = {"held": [{"unit": "policy/docs", "since": NOW - 7200, "held_seconds": 7200,
                      "queue": ["s2", "s3"], "stale": "its holder's host process is not running"},
                     {"unit": "policy/rules", "since": NOW - 300, "held_seconds": 300, "queue": []},
                     {"unit": "policy/words", "since": None, "held_seconds": 0, "queue": ["s4"]}],
            "waiting": {"unit": "policy/looks", "position": 2, "holder": "s4"}}
    mac = make(docs_lock=lock, step_debts=[{"step": "install", "count": 2, "since": "4f1c2ab9e0d1"},
                                           {"step": "site", "count": 1, "since": None}])

    def named(*names):
        return [(one.name, one.value) for one in mac.look().technical if one.name in names]

    assert named("Documents it holds", "Documents it waits for", "Step owed") == [
        ("Documents it holds", ("policy/docs, for 2 hours; s2 and s3 wait for it; it can be taken "
         "over: its holder's host process is not running")),
        ("Documents it holds", "policy/rules, for 5 minutes"),
        ("Documents it holds", "policy/words; s4 waits for it"),
        ("Documents it waits for", "policy/looks, place 2, behind s4"),
        ("Step owed", "install, 2 times since 4f1c2ab: invariant step run install"),
        ("Step owed", "site, once: invariant step run site")]
    assert named("Program") == [("Program", "4242")]
    host = mac.row["hosts"][0]
    host["alive"] = False
    assert named("Program") == [("Program", "4242, gone")]
    host |= {"alive": None, "pid": None, "pid_conflict": [
        {"source": "attention", "pid": 4100, "alive": None},
        {"source": "record", "pid": 4242, "alive": True}]}
    assert named("Program") == [
        ("Program", ("2 are named for it: 4100 by attention, not known whether it is there; 4242 by "
         "record"))]
    host |= {"pid_conflict": []}
    assert named("Program") == [("Program", "its number is not on record")]
    mac.row["hosts"].clear()
    assert named("Program") == []


def test_which_conversations_it_had_when_it_was_active_and_why_it_cannot_be_read(make):
    mac = make(**AT_THE_MAC)
    named = {one.name: one.value for one in mac.look().technical}
    assert named["Conversation’s own id"] == HOST
    assert named["Last active"] == datetime.fromtimestamp(
        mac.row["last_activity"], timezone.utc).isoformat(timespec="seconds")
    assert "Earlier conversations" not in named and "Cannot be read" not in named
    mac.row["hosts"] += [{"host_session_id": one, "current": False, "alive": False}
                         for one in ("h-0", "h-1")]
    mac.row["error"] = "its plan is torn"
    mac.row["last_activity"] = None
    named = {one.name: one.value for one in mac.look().technical}
    assert (named["Conversation’s own id"], named["Earlier conversations"]) == (HOST, "h-0, h-1")
    assert named["Cannot be read"] == "its plan is torn" and "Last active" not in named
    mac.row["hosts"].clear()
    assert "Conversation’s own id" not in {one.name for one in mac.look().technical}


def test_terminal_that_has_to_be_started_anew_is_said_and_asks_for_nothing(make):
    marked = {**signal("inherited_env"), "alert": False}
    task = make(signals=[marked], **AT_THE_MAC).look()
    assert task.says == "No calls for you here. The agent is at work."
    assert ("It may be drawn wrong and not be kept whole on the Mac. Once nothing is under way in Terminal "
            "there, quit it and open it again.") in task.going
    assert make(signals=[marked], **AT_THE_MAC).cards() == ()


def test_one_on_no_line_that_nobody_can_tell_of_calls_nobody(make):
    """The leftovers say that nothing is asked, and so does its screen."""
    mac = make(entries=[entry("Q9")], current=[], turn_state="idle", host={"alive": None})
    task = mac.look(BY_SESSION)
    assert (task.says, task.tone) == (
        ("No calls for you here. It cannot be told whether its conversation is still open. To know, look on "
         "the Mac."), "plain")
    assert mac.cards() == ()


def test_a_task_that_waits_for_documents_and_is_at_work_is_at_work(make):
    """It does what it can do without them."""
    waits = {"signals": [{**signal("docs_queued"), "alert": False}]}
    assert make(**waits, **AT_THE_MAC).look().says == (
        "No calls for you here. The agent is at work.")
    assert make(**waits, turn_state="background", background={"agents": 1}).look().says == (
        "No calls for you here. The agent waits for work it left going, and then goes on.")


@pytest.mark.parametrize("cause, says", [
    ("limit", "A conversation with no name stopped at a usage limit."),
    ("error", "The last turn of a conversation with no name ended in an error")])
def test_a_card_of_a_task_with_no_name_is_a_sentence_too(make, cause, says):
    (card,) = make(signals=[signal("stalled", cause)], name=None).cards()
    assert card.says.startswith(says)


def test_a_route_of_its_own_stands_before_what_it_runs_on(make):
    own = {"session": "s1", "state": "started", "methodology": "tdd"}
    for more, facts in (({}, []), ({"model": "large"}, [("Runs on", "large")])):
        task = make(**AT_THE_MAC, entries=[entry("Q1", **own, **more)]).look()
        assert [(one.name, one.value) for one in task.facts] == [
            ("Route", "A new feature"), *facts]


def test_without_one_the_route_it_is_on_is_technical_alone(make):
    task = make(**AT_THE_MAC, entries=[entry("Q1", session="s1", state="started")]).look()
    assert task.facts == ()


# -- the words of a step ----------------------------------------------------------------------


def test_every_step_of_todays_page_has_the_apps_words():
    known = {key for _, key in panel._COMMANDS} | {"resume", "resume_force"}
    assert set(stepwords.STEPS) == known and len(known) == 14
    for named in stepwords.STEPS.values():
        said = [named.title, named.says, named.ask, named.sentence, named.run, named.done,
                named.headline, named.failed, named.failure, *named.ran]
        assert all(plain(one) for one in said) and named.ask.endswith("?")
        # A Terminal window is the thing itself, not a word for a conversation.
        assert old_words(one.replace("Terminal window", "").replace("that window", "")
                         for one in said) == []


def test_a_conversation_with_no_task_is_closed_in_the_apps_words():
    argv = ("invariant", "oracle", "close-host", "h-x", "--pid", "1", "--start", "x")
    sheet = stepwords.WORDING.step(window(), "Billing", argv, "run", "/", {}, None, now=NOW)
    assert (sheet["title"], sheet["deletes"]) == ("Close this conversation?",
                                                  ["The conversation in Billing"])
    unknown = ("invariant", "nothing", "known")
    assert stepwords.of(unknown) is None
    assert stepwords.WORDING.step(row(), "Billing", unknown, "run", "/", {}, None) is None


def test_a_sheet_says_the_same_in_the_whole_of_one_page(make):
    mac = of(make, KINDS["it has landed"])
    mac.row.update(worktree="/work/billing-s1", branch="session/s1")
    device = mac.store.devices()[0]
    old = mac.remote.confirm(device, OF).body["words"]
    _, new = mac.ask_app("/confirm", key=OF)
    assert (old["title"], new["title"]) == ("Remove the folder and branch?",
                                            "Remove its folder and branch?")
    assert old["deletes"] == ["The folder of Round the sums", "The branch of Round the sums"]
    assert new["ends"] == ["The folder of “Round the sums”", "The branch of “Round the sums”"]
    assert {one["name"]: one["value"] for one in new["technical"]}["Command"] == old["command"]


# -- the cards --------------------------------------------------------------------------------


def test_a_conversation_without_a_task_has_its_card_here_and_opens_its_own_screen(make):
    mac = make(**AT_THE_MAC)
    mac.rows.append({**window(), "signals": [signal("waiting", "permission")]})
    (card,) = mac.cards()
    assert (card.kind, card.says) == (
        "permission", "A conversation with no name asks for your permission.")
    assert card.session is None and card.still is None
    assert card.action.opens == Opens("screen", "conversation", {"of": f"{BILLING}|host:h-x"})


def test_where_a_card_leads(make):
    def leads(kind):
        (card,) = of(make, KINDS[kind]).cards()
        return card.action.opens

    at_its_screen = Opens("screen", "task", {"key": BY_SESSION})
    for kind in ("it does not get on", "it can land", "the documents are free",
                 "stopped by a rule", "its tests fail"):
        assert leads(kind) == at_its_screen, kind
    for kind in ("a permission", "an input"):
        assert leads(kind) == Opens("screen", "conversation", {"of": OF}), kind


#: The command that starts it anew, by which today's page says so too.
ANEW = ": invariant oracle install, and for this page invariant oracle install --web."


def test_what_is_the_macs_own_is_the_hosts_card(make):
    mac = make(**AT_THE_MAC)
    unread = {"kind": "error", "project": BILLING, "session_id": None, "hosts": [],
              "signals": [signal("error", "scan")]}
    mac.rows += [unread, {**unread, "session_id": "s9", "signals": [signal("error", "record")]}]
    mac.machine["oracle"] = {"skew": {"detail": "x"}}
    said = [(card.kind, card.says, card.where) for card in mac.cards()]
    assert said == [
        ("problem", "Oracle is older than what is installed on this Mac.",
         f"Start it anew on the Mac{ANEW}"),
        ("problem", "Billing cannot be read on the Mac.", "Look at it on the Mac."),
        ("problem", "A task of Billing cannot be read on the Mac.", "Look at it on the Mac.")]
    assert not any(card.action for card in mac.cards())
    # Where it notices the newer one by itself, there is nothing to be done.
    mac.machine["oracle"] = {"skew": {"reasons": ["changed"]}}
    assert mac.cards()[0].where == (
        f"It starts anew by itself, within a minute as a rule. If this stays, start it anew on the Mac{ANEW}")


def test_nothing_keeps_watch(make):
    """A page that is open still shows what calls; nobody is told (DEC_ADR_045_I27B)."""
    mac = make(**AT_THE_MAC)
    assert mac.cards() == ()
    mac.watched = lambda: False
    (card,) = mac.cards()
    assert (card.key, card.kind, card.says, card.action, card.where) == (
        "oracle|host:watch", "problem",
        ("Oracle keeps no watch on this Mac now, so you are not told when a task calls, and a line "
         "that stands still does not start by itself."), None,
        "Start its watch on the Mac: invariant oracle install.")
    assert card.project is card.name is card.session is card.since is card.still is None


@pytest.mark.parametrize("names, on", [
    (["Ada’s iPhone"], "Ada’s iPhone"), (["Ada’s iPhone", "Ada’s Mac"], "Ada’s iPhone and on Ada’s Mac"),
    (["One", "Two", "Three"], "One, on Two and on Three")])
def test_alerts_that_were_lost_and_reach_no_device(make, names, on):
    mac = make(**AT_THE_MAC)
    mac.unheard = lambda: Unheard(lost=tuple(Dropped(name, None) for name in names))
    mac.features.append(slots.Contribution("oracle-settings", screens=("settings",)))
    (card,) = mac.cards()
    where = f"They can be turned on again only in Oracle on {'that device' if len(names) == 1 else 'those devices'}."
    assert (card.key, card.kind, card.says, card.still, card.where) == (
        "oracle|host:alerts", "problem",
        f"Alerts reach no device. They were lost on {on}.",
        "Until they are on again, your calls show only here and on the Mac.", where)
    assert card.action == Action("settings", "Open this device’s settings", None,
                                 Opens("screen", "settings", {}), None)
    mac.features.pop()                                  # an app without its settings
    (card,) = mac.cards()
    assert (card.action, card.where) == (None, where)


@pytest.mark.parametrize("why, where", [
    ("part", ("This Mac cannot send alerts: a part they need is missing there. To see "
              "which, run on the Mac: invariant doctor.")),
    ("http", ("This page has no secure connection, so alerts cannot be turned on from here. To see why, run "
              "on the Mac: invariant oracle status."))])
def test_where_settings_cannot_put_the_alerts_right_the_card_says_why_instead(make, why, where):
    mac = make(**AT_THE_MAC)
    mac.unheard = lambda: Unheard(lost=(Dropped("Ada’s iPhone", None),), why=why)
    mac.features.append(slots.Contribution("oracle-settings", screens=("settings",)))
    (card,) = mac.cards()
    assert (card.action, card.where) == (None, where)
    assert card.says == "Alerts reach no device. They were lost on Ada’s iPhone."
    assert old_words([where]) == []


@pytest.mark.parametrize("stands, says", [
    ({"failing": ("Ada’s iPhone",)}, "The last alert did not arrive on Ada’s iPhone"),
    ({"failing": ("One", "Two")}, "The last alert did not arrive on One and Two"),
    ({"on": True, "why": "part"}, "Alerts are on, and this Mac can send none now"),
    ({"failing": ("One",), "on": True, "why": "part"}, "Alerts are on, and this Mac can send none now"),
    ({"none": True}, "No device gets alerts"), ({}, None), ({"why": "http"}, None),
    ({"lost": (Dropped("One", None),), "failing": ("Two",)}, None)])
def test_alerts_that_reach_no_device_and_were_not_lost_are_counted(make, stands, says):
    """As today's page has it in a quiet row (``panel._alerts``); nothing is asked by it."""
    mac = make(**AT_THE_MAC)
    mac.unheard = lambda: Unheard(**stands)
    mac.features.append(slots.Contribution("oracle-settings", screens=("settings",)))
    found = {one.id: one for one in slots.counts(mac.features, mac.reader.read())}
    assert (found["alerts"].says if "alerts" in found else None) == says
    if says:
        assert found["alerts"].opens == Opens("screen", "settings", {}) and mac.cards() == ()
        mac.features.pop()
        assert "alerts" not in {one.id for one in slots.counts(mac.features, mac.reader.read())}


@pytest.mark.parametrize("error", [StateError("x"), PermissionError("x")])
def test_what_nobody_can_read_of_the_mac_has_no_card(make, error):
    def broken():
        raise error

    mac = make(**AT_THE_MAC)
    mac.watched = mac.unheard = broken
    assert mac.cards() == ()
    assert "alerts" not in {one.id for one in slots.counts(mac.features, mac.reader.read())}


def test_what_is_wrong_with_the_mac_stands_together(make):
    mac = make(**AT_THE_MAC)
    mac.watched, mac.unheard = lambda: False, lambda: Unheard(lost=(Dropped("Ada’s iPhone", None),))
    mac.machine["oracle"] = {"skew": {"detail": "x"}}
    assert [card.key for card in mac.cards()] == [
        "oracle|host:older", "oracle|host:watch", "oracle|host:alerts"]


def test_nothing_todays_page_shows_is_missing_and_nothing_is_drawn_twice(make):
    """Every row under Needs you or Problems has one card, but for a conversation that
    closed, of which the line speaks."""
    mac = make(**AT_THE_MAC)
    for n, kind in enumerate(
            (one for one in KINDS.values() if one.card and one.followed), start=50):
        told = row(f"s{n}", turn="idle", **{k: v for k, v in kind.row.items() if k in ("signals", "gates")})
        # A refusal is signalled for its record's sake, so there is none without it.
        told["hosts"][0]["attention"] = {
            **(told["hosts"][0]["attention"] or {}), **kind.row.get("record", {})}
        mac.rows.append(told)
    document = mac.document()
    shown = {card["row"] for group in panel.view(document)["groups"]
             if group["id"] in (panel.NEEDS, panel.PROBLEMS) for card in group["cards"]}
    mac.reader.drop()
    reads = mac.reader.read()
    assert {call.key for call in reads.calls} == shown == {
        call.key for call in callreads.calls(document)}
    drawn = [card.key for feature in mac.features if feature.cards
             for card in feature.cards(reads)]
    assert len(drawn) == len(set(drawn)) and len(shown) == len(
        [key for key in drawn if "card:lost" not in key])


def test_a_wait_of_which_nobody_knows_more_is_still_said(make):
    (card,) = make(signals=[signal("waiting", "a later kind")]).cards()
    assert (card.kind, card.says) == (
        "input", "“Round the sums” waits for an answer that can only be given on the Mac.")


def test_the_most_pressing_cause_is_the_card(make):
    (card,) = make(signals=[signal("error", "tests"), signal("waiting", "permission")],
                   waiting="permission").cards()
    assert (card.kind, card.since) == ("permission", datetime.fromisoformat(
        "2026-11-20T10:01:00+00:00").timestamp())


def test_an_answer_to_a_conversation_that_is_closed_is_looked_at_on_the_screen(make):
    (card,) = make(signals=[signal("waiting", "input")], host={"alive": None}).cards()
    assert (card.action.words, card.action.opens.to) == ("Look at it", "task")


def test_what_an_agent_reported_is_said_only_where_it_is_plain(make):
    mac = make(signals=[signal("stuck", "reported")],
               report={"outcome": "stuck", "note": "run git push --force", "at": iso(NOW - 60)})
    assert mac.cards()[0].says == "“Round the sums” does not get on without you."
    assert not [said for said in mac.look().going if "force" in said]


def test_each_project_keeps_its_own_colour():
    other = "/work/web/.git"
    machine = Machine(state(), state(key=other, name="Website", root="/work/web"), rows={
        other: [{**row(signals=[signal("waiting", "input")]), "project": other}]})
    (card,) = taskcards.cards(machine.read(), SimpleNamespace(
        declared=lambda _gate: None, step=lambda _argv: None), ())
    assert (card.name, card.tint, card.project) == ("Website", 1, other)


def test_with_other_tasks_under_way_only_this_one_stands_still(make):
    kind = KINDS["an input"]
    (alone,) = of(make, kind).cards()
    assert alone.still == "Nothing else starts in Billing until then."
    beside = make(current=[start(), start("Q2", "s2")], entries=[
        entry("Q1", session="s1", state="started"), entry("Q2", session="s2", state="started")],
        **kind.row)
    beside.rows.append(row("s2"))
    assert [c.still for c in beside.cards() if c.session == "s1"] == ["The other tasks go on."]


# -- a stop -----------------------------------------------------------------------------------


def test_a_stop_with_a_conversation_opens_the_task_and_any_other_its_sheet(make):
    mac = make(entries=[entry("Q1", session="s1", state="started"), entry("Q2")], **AT_THE_MAC)

    def stops():
        _, front = mac.ask_app("/lines")
        (line,) = front["lines"]
        return {stop["key"]: stop["opens"] for stop in [*line["now"], *line["next"]]}

    assert stops() == {KEY: "task", f"{BILLING}|stop:Q2": "sheet"}
    status, sheet = mac.ask_app("/stop", key=KEY)
    assert status == 200 and sheet["opens"] == "task"
    assert (sheet["actions"][0]["words"], sheet["actions"][0]["opens"]) == (
        "Open the task", {"kind": "screen", "to": "task", "query": {"key": KEY}})
    assert mac.ask_app("/stop", key=f"{BILLING}|stop:Q2")[1]["opens"] == "sheet"
    # An app that was built without the screen has the sheet, as before.
    mac.features.remove(mac.made)
    assert set(stops().values()) == {"sheet"}
    assert mac.ask_app("/stop", key=KEY)[1]["opens"] == "sheet"


def test_the_conversation_that_holds_the_line_leads_to_its_task(make):
    mac = make(entries=[entry("Q2")], current=[], turn_state="idle",
               chain={"idle": idle("Q2", window={"session": "s1"})})

    def windows():
        _, sheet = mac.ask_app("/stop", key=f"{BILLING}|stop:Q2")
        return next(one["opens"] for one in sheet["actions"] if one["id"] == "windows")

    assert windows() == {"kind": "screen", "to": "task", "query": {"key": BY_SESSION}}
    # Without the tasks' feature neither its screen nor the leftovers are there.
    mac.features.remove(mac.made)
    _, sheet = mac.ask_app("/stop", key=f"{BILLING}|stop:Q2")
    assert "windows" not in [one["id"] for one in sheet["actions"]]


# -- the notices ------------------------------------------------------------------------------


THERE = Addresses(lambda: {"task", "conversation", "project", "signoff"})
TALK_AT = "/app/conversation/?of=%2Fwork%2Fbilling%2F.git%7C"
TASK_AT = "/app/task/?key=%2Fwork%2Fbilling%2F.git%7Cstop%3Asession%3As1"
PROJECT_AT = "/app/project/?project=%2Fwork%2Fbilling%2F.git"


def test_an_address_is_written_in_one_way_and_leads_only_to_a_screen_that_is_there():
    assert THERE.task(BILLING, "s1") == TASK_AT and THERE.project(BILLING) == PROJECT_AT
    assert THERE.conversation(OF) == f"{TALK_AT}s1"
    assert THERE.of("signoff", id="a1") == "/app/signoff/?id=a1"
    assert THERE.of("budget") == appaddress.FRONT == "/"
    assert Addresses(frozenset).task(BILLING, "s1") == "/"


@pytest.mark.parametrize("kind, cause, opens", [
    ("stuck", "", TASK_AT), ("stalled", "limit", TASK_AT), ("finished", "ready", TASK_AT),
    ("gate_blocked", "", TASK_AT), ("error", "tests", TASK_AT), ("error", "degraded", TASK_AT),
    ("stranded", "", TASK_AT), ("docs_granted", "", TASK_AT),
    ("waiting", "permission", f"{TALK_AT}s1"), ("waiting", "question", f"{TALK_AT}s1"),
    ("a later kind", "", TASK_AT)])
def test_an_alert_about_a_task_opens_it(kind, cause, opens):
    told = {**signal(kind, cause)}
    assert watcher._notification("Billing", row(), told, THERE).opens == opens


def test_an_alert_about_no_task_opens_its_project_its_conversation_or_the_front():
    unread = {**row(), "kind": "error", "session_id": None}
    assert watcher._notification("Billing", unread, signal("error", "scan"), THERE).opens == (
        PROJECT_AT)
    talk = {**window(), "signals": []}
    assert watcher._notification("Billing", talk, signal("waiting"), THERE).opens == (
        f"{TALK_AT}host%3Ah-x")
    assert watcher._notification("Billing", talk, signal("stuck"), THERE).opens == "/"


def test_a_feature_that_is_left_out_takes_its_addresses_with_it(monkeypatch):
    names = ("oracle-queues", "oracle-sessions", "oracle-signing")
    built = lambda: names
    assert task_wiring.screens(cli_main._ORACLE_FEATURES, built) == {
        "project", "task", "conversation", "signoff"}
    left = {name: one for name, one in cli_main._ORACLE_FEATURES.items()
            if name != "oracle-sessions"}
    assert task_wiring.screens(left, built) == {"project", "signoff"}
    assert task_wiring.screens(cli_main._ORACLE_FEATURES, tuple) == frozenset()


def test_a_chain_notice_keeps_its_address_until_it_is_sent(tmp_path):
    """It may go out a tick later. One from before has none, and opens the front."""
    sent = RecordingNotifier()
    chain = ChainStep(tmp_path, None, sent, addresses=THERE)
    chain._names = {BILLING: "Billing"}
    ledger: dict = {"notices": [{"title": "invariant: Billing", "message": "old"}]}
    chain._notice(ledger, "Billing", "idle", "Nothing starts.", sound=None)
    chain._notice(ledger, "Billing", "not reopened", "It closed.", sound=None, session="s1")
    chain._notice(ledger, "chain", "held", "The week.", sound=None)
    chain._names["/other"] = "Billing"                    # two projects of one name
    chain._notice(ledger, "Billing", "idle", "Whose?", sound=None)
    with chain.store.lock(chainstep.LEDGER_FILE):
        chain.store.write(chainstep.LEDGER_FILE,
                          {"version": chainstep.LEDGER_VERSION, "projects": {}, **ledger})
    chain._deliver()
    assert [one.opens for one in sent.sent] == ["/", PROJECT_AT, TASK_AT, "/", "/"]


def test_a_sign_off_that_is_asked_for_opens_its_own_screen(monkeypatch):
    sent = RecordingNotifier()
    monkeypatch.setattr(cli_main, "_oracle_notifier", lambda: sent)
    monkeypatch.setattr(cli_main, "_app_addresses", lambda: THERE)
    cli_main._signing_announce(SimpleNamespace(id="a1", plan={"project": "x"}))
    assert sent.sent[0].opens == "/app/signoff/?id=a1"


# -- the words ---------------------------------------------------------------------------------


@pytest.mark.parametrize("module", [taskwords, taskscreen, taskcards, hostcards, waywords])
def test_the_app_says_none_of_the_old_words(module):
    # The first line of board 22, as the user approved it.
    said = [text.replace("The agent waits for you to choose.", "")
            for text in in_the_source_of(module)]
    assert old_words(said) == []


def test_no_two_features_say_a_cause_and_none_is_left_unsaid():
    kinds = {kind for kind, _ in taskwords.CAUSES}
    assert kinds >= {"waiting", "stuck", "finished", "docs_granted", "error", "gate_blocked",
                     "stranded", "stalled"}
    assert ("waiting", "filed") not in taskwords.CAUSES
    assert ("stuck", "window") not in taskwords.CAUSES


def test_a_new_conversation_is_this_features_too(make):
    """What it can be, its plan and how it ended are served with the task (ADR-045 I26D)."""
    mac = make()
    gone = (404, "This project is not here any more.")
    assert mac.ask_app("/conversation/new", project="/gone") == gone
    asked = {"project": "/gone", "name": None, "words": None, "model": None}
    assert mac.ask_app("/conversation/new/plan", asked) == gone
    served = {(one.route.method, one.route.path) for one in mac.made.routes.endpoints}
    assert served >= {(one.method, one.path) for one in opening.ROUTES}
