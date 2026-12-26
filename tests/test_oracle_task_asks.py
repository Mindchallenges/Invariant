"""Where somebody waits for the user, the way to answer stands right below a task's first
line; what else can be done is its suggested next step (DEC_ADR_045_I14B, board 21).

Every state a task can have is made as a product: what it asks, whether something stops it
and whether its ways are known, how its conversation is, whether its agent is at work, and
which features this app has. The step that is recommended is the engine's own for each. The
rule is asked of what the screen says and holds, never of the table it is made from."""

from __future__ import annotations

import itertools

import pytest
from tasks_page import GATE, KEY, OF, STOPPED, TaskMac, found, gates, refused
from test_adr_044_routes import PATH, RULE, SHAPES
from test_oracle_reads import NOW, billing, entry, iso, lost, offer, row, signal, start
from test_oracle_signals import session_row

from invariant.core import blocked, routes
from invariant.core.plainwords import plain
from invariant.core.routes import Against, Stopped
from invariant.oracle import signals as sig
from invariant.oracle import slots, stepwords, taskcards, taskscreen
from invariant.oracle.contract.shared import Action, Opens
from invariant.oracle.contract.tasks import Step
from invariant.oracle.deedwords import typeset
from invariant.oracle.recommend import recommend
from invariant.oracle.waywords import WayWords

NOTHING = "No calls for you here."
TALK = Opens("screen", "conversation", {"of": OF})
#: What it asks: the signals of it, and the wait its record holds.
ASKED = {
    "nothing": (), "a sign-off": (), "a filed question": (("waiting", "filed"),),
    "a permission": (("waiting", "permission"),), "a question": (("waiting", "question"),),
    "a message": (("waiting", "input"),), "it reported": (("stuck", "reported"),),
    "free documents": (("docs_granted", ""),), "to inspect": (("finished", "ready"),),
    "to land": (("finished", "reviewed"),), "failing tests": (("error", "tests"),),
    "a failed check": (("error", "degraded"),), "a lost folder": (("stranded", ""),),
    "a standstill": (("stalled", "unknown"),), "landed": (("teardown_pending", ""),),
}
STOPS = {"nothing stops it": None, "its ways are known": gates(found()), "nobody knows them": None}
WINDOWS = {"open": (True, None), "gone": (False, None), "put aside": (False, None),
           "not known": (None, None), "reopening": (False, lost(why="again", due=NOW + 60)),
           "given up": (False, lost(why="spent")), "another there": (False, lost(why="beside"))}
QUESTION = Step("Answer its question", "Which date?", Action(
    "question", "Open the question", None, Opens("screen", "question", {"id": "q1"}), None))
STATES = list(itertools.product(ASKED, STOPS, WINDOWS, (False, True), (False, True), (False, True)))


def advised(signs) -> dict | None:
    """The step the engine recommends for just these signals."""
    found_ = recommend(session_row(pipeline=None), [
        sig.Signal(kind, sig.HIGH, True, "", "k", cause) for kind, cause in signs])
    return found_.to_dict() if found_ is not None else None


def screen(*state):
    return taskscreen.task(*made(*state), None)


def made(asked, stopped, window, busy, featured, writable):
    """The reads of one state, its task's key, the features of the app and what is lent."""
    alive, gone_for = WINDOWS[window]
    signs = list(ASKED[asked])
    if stopped != "nothing stops it":
        signs.append(("gate_blocked", ""))
    if window == "put aside":
        signs.append(("parked", ""))
    elif alive is False:
        signs.append(("host_gone", ""))
    if window in ("given up", "another there"):
        signs.append(("stuck", "window"))
    waits = next((cause for kind, cause in signs if kind == "waiting" and cause != "filed"), None)
    told = row(alive=alive, turn="busy" if busy else "idle", signals=[signal(*s) for s in signs],
               waiting={"kind": waits, "since": iso(NOW - 60)} if waits else None,
               recommendation=advised(signs), gates=STOPS[stopped])
    if stopped == "its ways are known":
        told["hosts"][0]["attention"] = {**(told["hosts"][0]["attention"] or {}), **refused()}
    elif stopped == "nobody knows them":
        told["hosts"][0]["attention"] = {**(told["hosts"][0]["attention"] or {}),
                                         **refused("ours.own_step")}
    # The line follows one that is open, or knows why it lost it. One it lost without a word
    # of why reopens by itself (test_oracle_four_answers).
    follows = [start(lost=gone_for)] if alive or gone_for else []
    reads = billing([entry("Q1", session="s1", state="started")], follows,
                    [told]).read(signoffs=lambda: {"s1": "a1"} if asked == "a sign-off" else {})
    features = [slots.Contribution("oracle-signing", screens=("signoff",)),
                slots.Contribution("oracle-questions", screens=("question",), steps=lambda *_: (
                    (QUESTION,) if asked == "a filed question" else ()))] if featured else []
    lent = taskscreen.Lent(
        heard=lambda _key: ((), writable, writable), step=stepwords.of, ran=lambda *_: (),
        declared=lambda _gate: None, ways=WayWords(typeset))
    return reads, KEY, features, lent


#: How a first line says that somebody waits, or that nothing goes on before it is open again.
WAITS = ("The agent waits for", "The agent has asked", "The agent does not get on",
         "It can go on:", "A checkpoint stopped the agent", "still waits for your answer",
         "Its question to you is still open")
CLOSED = "Its conversation is closed, so nothing is under way."


def works(task) -> bool:
    """Whether one of the ways past what stops it can be taken from what is on the screen."""
    return any(stop.ways is not None and stop.ways.open and (task.can_tell or stop.copies)
               for stop in task.stopped)


@pytest.mark.parametrize("asked", ASKED)
def test_where_somebody_waits_the_way_is_right_below_and_nowhere_else(asked):
    for state in (one for one in STATES if one[0] == asked):
        task = screen(*state)
        says, on_the_mac = task.says, " the Mac" in task.says
        where = f"{state}: {says}"
        assert plain(says), where
        if says.startswith(NOTHING):
            assert task.answer is task.signoff is None and not works(task), where
            assert task.tone == "plain", where
        elif any(one in says for one in WAITS):
            assert task.answer or task.signoff or works(task) or on_the_mac, where
        elif says.startswith(CLOSED):
            assert (task.answer is not None) != on_the_mac, where
            assert not task.answer or "eopen" in task.answer.title, where
        elif works(task) and "choose below" in says:
            assert task.answer is None, where
        else:
            assert task.answer is None and (task.step or on_the_mac), where
        # One way, and only one, is the first line's.
        assert task.answer is None or task.signoff is None, where
        assert task.answer is None or task.answer not in (task.step, *task.more), where
        assert task.step is None or task.step not in task.more, where
        if "choose" in says:
            assert works(task) and task.answer is None, where
        # A line that sends its reader to the Mac offers no other way for the same.
        if on_the_mac:
            assert task.answer is None and task.signoff is None, where
        # One that reopens by itself is not offered to be reopened: two would be open.
        if state[2] == "reopening":
            assert not [one for one in (task.answer, task.step) if one and "eopen" in one.title]


@pytest.mark.parametrize("asked", ASKED)
def test_no_card_calls_for_a_task_whose_screen_calls_for_nobody(asked):
    for state in (one for one in STATES if one[0] == asked):
        reads, key, features, lent = made(*state)
        task = taskscreen.task(reads, key, features, lent, None)
        cards = list(taskcards.cards(reads, lent, features))
        assert not (task.says.startswith(NOTHING) and cards), f"{state}: {cards[0].says}"
        # The other way round: what stops a task has its card for as long as its screen calls
        # for it. An agent at work goes on by itself, and the ways are there all the same.
        if task.stopped and task.tone != "plain" and task.signoff is None and asked not in ("a filed question", "landed"):
            assert cards or state[2] in ("given up", "another there", "not known"), (
                f"{state}: {task.says}")


@pytest.mark.parametrize("asked", [
    "a permission", "a question", "a message", "it reported", "free documents", "to land",
    "to inspect", "failing tests", "a failed check", "a standstill"])
def test_who_calls_for_the_user_has_its_one_card(asked):
    # What an agent asks, and what fails or stands still in its conversation, is so only
    # while that is there; of one that is closed the line speaks.
    gone = () if asked in ("a permission", "a question", "a message", "a failed check",
                           "a standstill") else ("gone", "given up")
    known = () if asked in ("a failed check", "a standstill") else ("not known",)
    for state in itertools.product([asked], STOPS, ("open", *gone, *known),
                                   (False,), (False, True), (False, True)):
        reads, _key, features, lent = made(*state)
        assert len(list(taskcards.cards(reads, lent, features))) == 1, state


@pytest.mark.parametrize("asked", ASKED)
def test_nobody_is_said_to_wait_who_is_not_there(asked):
    for state in (one for one in STATES if one[0] == asked and one[2] != "open"):
        task = screen(*state)
        for one in ("The agent", "its agent", "waits for you to"):
            assert one not in task.says, f"{state}: {task.says}"
        assert task.answer is None or task.answer.action.opens != TALK


def test_a_way_into_the_conversation_is_there_only_where_it_does_what_is_asked():
    for state in STATES:
        task = screen(*state)
        if task.answer is not None and task.answer.action.opens == TALK:
            assert state[2] == "open" and task.can_tell, state


# -- each of what the judge found --------------------------------------------------------------


def said(asked="nothing", stopped="nothing stops it", window="open", busy=False, featured=True,
         writable=True):
    task = screen(asked, stopped, window, busy, featured, writable)
    return task.says, task.answer.title if task.answer else None, (
        task.step.title if task.step else None), len(task.stopped)


def test_a_question_comes_before_what_stops_the_task():
    assert said("a filed question", "its ways are known") == (
        "The agent has asked you a question. It goes on once you have answered it.",
        "Answer its question", None, 1)
    assert said("a permission", "its ways are known")[1:] == ("Answer the agent", None, 1)


@pytest.mark.parametrize("asked, step_", [
    ("to land", "Land it"), ("to inspect", "Inspect it"),
    ("a failed check", "Check the setup"), ("a standstill", "Show what it was told"),
    ("failing tests", "Look at its conversation"),
    ("a lost folder", "See what a clean-up would leave behind")])
def test_where_nobody_waits_it_is_the_suggested_step(asked, step_):
    """Board 21 has it after what is going on."""
    assert said(asked)[1:3] == (None, step_)


def test_a_report_and_free_documents_lead_into_the_conversation():
    assert said("it reported") == (
        "The agent does not get on without you. Nothing more happens here until you write to it.",
        "Write to the agent", "Show what it was told", 0)
    assert said("free documents")[1] == "Write to the agent"
    assert said("it reported", writable=False) == (
        ("The agent does not get on without you. Nothing more happens here until you write to it "
         "on the Mac."), None, "Show what it was told", 0)


@pytest.mark.parametrize("asked, stopped", [
    ("nothing", "its ways are known"), ("it reported", "nothing stops it"),
    ("free documents", "nothing stops it"), ("a permission", "nothing stops it")])
def test_a_closed_conversation_is_said_first_and_can_be_reopened(asked, stopped):
    says, answer, step, _ = said(asked, stopped, "gone")
    assert says == ("Its conversation is closed, so nothing is under way. If you do nothing, it "
                    "stays as it is.") or "on the Mac" in says
    if asked != "a permission":                # what waits on a prompt recommends no step
        assert (answer, step) == ("Reopen the conversation", None)


def test_where_nothing_reopens_it_the_line_says_what_to_do():
    assert said(window="another there")[:2] == (
        ("Its conversation is closed, so nothing is under way. On the Mac, go on in that one or "
         "close it."), None)


def test_the_lines_own_way_to_reopen_it_comes_before_any_other(tmp_path):
    mac = TaskMac(tmp_path, host={"alive": False}, signals=[signal("host_gone")],
                  current=[start(lost=lost(why="spent"))], chain={"offered": [offer("renew")]},
                  recommendation=advised([("host_gone", "")]))
    task = mac.look()
    assert (task.answer.title, task.answer.action.id, task.step) == (
        "Try to reopen it", "renew", None)
    assert task.says.startswith("Its conversation is closed,") and "Mac" not in task.says


def test_what_is_wrong_is_said_with_how_its_conversation_is(tmp_path):
    task = TaskMac(tmp_path, host={"alive": False}, current=[], recommendation={
        **advised([("error", "degraded")]), "argv": ["invariant", "pipeline", "test"]},
        signals=[signal("error", "tests"), signal("host_gone")]).look()
    assert task.says.startswith("It needs you to look.")
    assert task.answer is None and task.step.title == "Run the tests again"
    assert "Its conversation is closed." in task.going


@pytest.mark.parametrize("asked, stopped, window, answer, step_", [
    # Two of them would open.
    ("nothing", "nothing stops it", "reopening", None, None),
    ("a sign-off", "nothing stops it", "reopening", None, None),
    # What a checkpoint stops cannot land.
    ("to land", "its ways are known", "gone", "Reopen the conversation", None),
    ("a failed check", "nothing stops it", "gone", "Reopen the conversation", None),
    # Its work is done, so nobody has to go on with it.
    ("to land", "nothing stops it", "given up", None, "Land it"),
    ("to inspect", "nothing stops it", "another there", None, "Inspect it"),
    ("a sign-off", "its ways are known", "open", None, None),
])
def test_no_step_is_offered_that_would_not_help(asked, stopped, window, answer, step_):
    assert said(asked, stopped, window)[1:3] == (answer, step_)


def test_a_conversation_nobody_can_tell_of_has_one_sentence():
    task = screen("nothing", "nothing stops it", "not known", False, True, True)
    assert task.says == task.closed == task.why_not == (
        "It cannot be told whether its conversation is still open. Look on the Mac.")


def test_a_sign_off_outlives_its_conversation():
    assert said("a sign-off", window="gone")[0] == (
        "Its conversation is closed. Its sign-off still waits for your answer.")
    assert said("a sign-off", window="reopening")[0] == (
        "Its conversation closed, and it reopens by itself. Its sign-off still waits for your "
        "answer.")
    assert said("a sign-off", featured=False)[0] == (
        "The agent waits for your sign-off. Answer it on the Mac: what it asks for is not done "
        "before you do.")
    # In an app without its screen it is not kept quiet, and what else can be done is there.
    assert said("a sign-off", featured=False, window="gone")[:3] == (
        ("Its conversation is closed. Its sign-off still waits for your answer: give it on the "
         "Mac."), None, "Reopen the conversation")


def test_what_stops_a_task_at_work_can_be_answered_and_need_not():
    says, answer, _, stops = said(stopped="its ways are known", busy=True)
    assert says == ("The agent is at work on it. You need do nothing; if you like, choose below "
                    "how it goes on.") and answer is None and stops == 1


def test_what_stops_it_with_no_way_known_is_written_about():
    assert said(stopped="nobody knows them")[:2] == (
        ("A checkpoint stopped the agent, and the ways through cannot be read here. Nothing more "
         "happens here until you write to it."), "Write to the agent")


def test_the_same_holds_over_the_web_agents_own_route(tmp_path):
    mac = TaskMac(tmp_path, **{**STOPPED, "signals": [signal("waiting", "permission")]},
                  waiting="permission")
    task = mac.look()
    assert task.answer.action.opens == Opens("screen", "conversation", {"of": OF})
    assert len(task.stopped) == 1 and task.step is None


# -- the step the engine recommends where nobody works on it -------------------------------------


@pytest.mark.parametrize("signs, runs", [
    ((("gate_blocked", ""), ("host_gone", "")), ["resume", "--id", "s1", "--force"]),
    ((("gate_blocked", ""), ("parked", "")), ["resume", "--id", "s1"]),
    ((("stuck", "reported"), ("host_gone", "")), ["resume", "--id", "s1", "--force"]),
    ((("stalled", ""), ("parked", "")), ["resume", "--id", "s1"]),
    # The line knows why it is gone and says what brings it back; a folder that is gone holds none.
    ((("stuck", "window"), ("host_gone", "")), ["--id", "s1"]),
    ((("gate_blocked", ""), ("host_gone", ""), ("stranded", "")), ["gates", "--id", "s1"]),
    ((("gate_blocked", ""),), ["gates", "--id", "s1"]),
])
def test_a_closed_conversation_is_reopened_before_anything_is_listed(signs, runs):
    assert advised(signs)["argv"][2:] == runs


# -- what an inspector wrote -----------------------------------------------------------------------


@pytest.mark.parametrize("note, shown", [
    ("Three places change for one new kind.",
     "The inspection says: “Three places change for one new kind.”"),
    ("solid.open-closed: taskscreen.py 125 adds a branch in state reviewing; see DEC_ADR_045_I14B",
     "The inspection found that the rule does not hold.")])
def test_an_inspectors_words_are_a_quotation_where_they_are_plain(tmp_path, note, shown):
    given = found("failed", stopped=Stopped((Against.FAILED,), rule="billing.no-leak", note=note))
    (one,) = TaskMac(tmp_path, **{**STOPPED, "gates": gates(given)}).look().stopped
    assert one.found == shown and plain(one.found)
    kept = {detail.name: detail.value for detail in one.technical}.get("What the inspection said")
    assert kept == (None if note in shown else note)


# -- a word covers all it is about -------------------------------------------------------------------


def test_a_way_over_several_files_says_that_there_are_several():
    several = {way["id"]: way for way in found("several places")["offers"]}
    assert several["file"]["title"] == "Give each of these files a standing pass"
    assert several["line"]["title"] == "Give each of these lines a standing pass"
    for way in (several["file"], several["line"]):
        words = " ".join(str(way[key]) for key in ("title", "does", "reach", "good", "when"))
        assert "this file" not in words and "this line" not in words and plain(words)
        assert len(way["command"].splitlines()) > 1
    one = {way["id"]: way for way in found()["offers"]}
    assert one["file"]["title"] == "Give this file a standing pass"


@pytest.mark.parametrize("record, text", [
    (refused("session.deliverables_complete"), "Fix what stopped your last step."),
    (refused(), "Fix what stops the landing.")])
def test_the_landing_is_named_only_where_one_was_refused(tmp_path, record, text):
    mac = TaskMac(tmp_path, **{**STOPPED, "record": record,
                               "gates": gates(found(), asked=(GATE,)) if text.endswith("landing.")
                               else None}, host={"tty": None})
    assert mac.look().stopped[0].copies[0].text == text



def test_a_request_for_one_of_several_files_keeps_the_words_for_one():
    case = routes.choices(SHAPES["several places"])
    asked = blocked.asked_about([case], RULE, "file", path=PATH)
    titles = {way["id"]: way["title"] for way in asked["offers"]}
    assert (asked["way"], titles["file"], titles["line"]) == (
        "file", "Give this file a standing pass", "Give each of these lines a standing pass")
