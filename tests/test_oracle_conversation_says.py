"""A conversation's first line and the way to do what it says, in every state (DEC_ADR_045_I15B).

Two rules the screens are held to, asked of the product of all a conversation can be:

1. Where somebody waits for the user the way to answer is there, no line says that somebody
   waits who is not, and none names a way that is not there. A card, and a task's own screen,
   lead here only where this screen calls as well.
2. No word about something that is acted upon covers less than what it is about.

What is asked is what the screen shows, never the table it is made from.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, replace

import pytest
from app_words import old_words
from tasks_page import BY_SESSION, HOST, KEY, OF, SIGNING, TaskMac, refused
from test_oracle_conversations import Broken, Wanting, said
from test_oracle_reads import BILLING, signal, window
from test_oracle_talk import HUE, Asked
from test_oracle_talk_permission import Choice

from invariant.core.plainwords import plain
from invariant.oracle import panel, slots, talk, talkwords, watcher
from invariant.oracle.appaddress import Addresses
from invariant.oracle.contract.core import read
from invariant.oracle.contract.sessions import Conversation
from invariant.oracle.contract.shared import Action, Opens
from invariant.oracle.contract.tasks import Step

NOTHING = "No calls for you here."
TALK = Opens("screen", "conversation", {"of": OF})
QUESTION = Step("Answer its question", "Which date?", Action(
    "question", "Open the question", None, Opens("screen", "question", {"id": "q1"}), None))


@dataclass(frozen=True)
class Asks:
    """What the agent waits for in the conversation: the record's wait, the program's own
    word for how it stands, what can be read of it, and the signal the scan makes of it."""

    record: str | None = None
    status: str | None = None
    prompt: object = None
    signal: tuple[str, str] | None = None
    #: Whether anything is asked, and whether it can be answered from here.
    waits: bool = True
    here: bool = False


PERMISSION = Wanting(asks="npm install date-tools")
ASKS = {
    "nothing": Asks(waits=False),
    "a permission": Asks("permission", None, PERMISSION, ("waiting", "permission"), here=True),
    "a permission nobody can read": Asks("permission", None, Broken(), ("waiting", "permission")),
    # The scan goes by the record, and says so all the same.
    "a permission that was given": Asks("permission", None, None, ("waiting", "permission"),
                                        waits=False),
    "a permission given, and it works": Asks("permission", "busy", PERMISSION, None, waits=False),
    "a question": Asks("question", None, Asked("q1", (HUE,)), ("waiting", "question"), here=True),
    "a question nobody can read": Asks("question", None, Broken(), ("waiting", "question")),
    "something only the program knows": Asks(None, "waiting", None, ("waiting", "input")),
}
#: How the window is, and whether the agent has its turn.
WINDOWS = {"open": True, "closed": False, "not known": None}
TURNS = ("idle", "it reported", "free documents", "refused", "work left going", "busy",
         "busy, and it had reported")
#: Why nothing can be written.
OFF = ("on", "no way to it", "no agent there", "a shape nobody knows", "its place cannot be read")
#: What waits outside of the conversation, and whether this app has the screen for it.
BESIDE = ("nothing", "a sign-off", "a sign-off, no screen", "a question", "a question, no screen")
SIGNALS = {"it reported": ("stuck", "reported"), "busy, and it had reported": ("stuck", "reported"),
           "free documents": ("docs_granted", ""), "refused": ("gate_blocked", "")}


@pytest.fixture(scope="module")
def mac(tmp_path_factory):
    """One Mac, put into each state in turn."""
    made = TaskMac(tmp_path_factory.mktemp("home"))
    made.talked()
    return made


def put(mac, asks="nothing", window_="open", turn="idle", off="on", beside="nothing"):
    """The Mac in one state, and its conversation as the app reads it."""
    of = ASKS[asks]
    busy = turn.startswith("busy") or of.record is not None or of.status is not None
    signs = [one for one in (of.signal if WINDOWS[window_] is not False else None,
                             ("waiting", "filed") if beside.startswith("a question") else None,
                             SIGNALS.get(turn)) if one]
    status = of.status or {"work left going": "shell"}.get(turn)
    mac.row.update(signals=[signal(*one) for one in signs],
                   turn_state="waiting" if of.waits or of.signal else "busy" if busy
                   else "background" if turn == "work left going" else "idle")
    host = mac.row["hosts"][0]
    host.pop("dialog", None)
    host.update(alive=WINDOWS[window_], status=status, tty=None if off == "no way to it" else "ttys004")
    host["attention"] = {"turn": "running" if busy else "ended", "turn_since": "2026-11-20T10:00:00+00:00",
                         **({"waiting": {"kind": of.record, "since": "2026-11-20T10:01:00+00:00"}}
                            if of.record else {}), **(refused() if turn == "refused" else {})}
    mac.talk.questions.clear()
    mac.talk.permissions.clear()
    if of.prompt is not None:
        mac.talk.permissions[HOST] = of.prompt
    mac.talk.conversations[HOST] = said(
        ("user", "Go"), ("assistant", "Done"),
        unreadable=Broken() if off == "a shape nobody knows" else None)
    mac.sender._marks.clear()
    fp = talk.fingerprint(mac.row)
    if fp is not None and off in ("no agent there", "its place cannot be read"):
        mac.sender._mark(fp, talk.WHY_NO_CLAUDE if off == "no agent there" else talk.WHY_UNREADABLE)
    mac.asked = [{"id": "a1", "session": "s1"}] if beside.startswith("a sign-off") else []
    del mac.features[5:]
    mac.features[4:] = [] if beside == "a sign-off, no screen" else [SIGNING]
    if beside == "a question":
        mac.features.append(slots.Contribution(
            "oracle-questions", screens=("question",), steps=lambda *_: (QUESTION,)))
    mac.reader.drop()
    return read(Conversation, mac.read())


STATES = list(itertools.product(ASKS, WINDOWS, TURNS, OFF, BESIDE))


def states(asks):
    """Those that can be: what waits on a prompt has no turn of its own."""
    for one in STATES:
        if one[0] == asks and (asks == "nothing" or one[2] in ("idle", "it reported")):
            yield one


@pytest.mark.parametrize("asks", ASKS)
def test_the_first_line_is_true_and_its_way_is_there(mac, asks):
    for state in states(asks):
        found, of = put(mac, *state), ASKS[state[0]]
        _, window_, turn, off, beside = state
        says, where = found.says, f"{state}: {found.says} / {found.may}"
        assert plain(says) and not old_words([says, found.short, found.may.why_not or ""]), where
        # What is asked is never replaced by a typing that found nobody, and the program's
        # own word that it is at work or asks is newer than that.
        found_nobody = off == "no agent there" and of.status is None
        there = window_ == "open" and (not found_nobody or of.waits)
        # Who is not there is not said to wait, nor to do anything.
        assert there or not says.startswith("The agent waits") and "No calls" not in says, where
        if window_ == "closed":
            assert says.startswith("This conversation is closed."), where
        elif window_ == "not known":
            assert says.startswith(("It cannot be told whether", "It cannot be told yet")), where
        elif not there:
            assert says.startswith("The agent is not in this conversation any more."), where
        # What is asked in it is shown, and answered here exactly where the line does not
        # send its reader to the Mac.
        assert found.may.answer == (there and of.here and off in (
            "on", "no agent there" if of.status is not None else "on")), where
        assert (found.asks is not None) == (there and of.waits and not isinstance(
            of.prompt, Broken) and of.prompt is not None), where
        if there and of.waits:
            first = says.partition(" It ")[0]
            assert says.startswith("The agent waits for"), where
            assert found.may.answer == ("on the Mac" not in first), where
        # The same of a message.
        if "until you write" in says or "what you write" in says or "you write to it" in says:
            assert found.may.write, where
        if "Write to it on the Mac" in says:
            assert not found.may.write, where
        # What waits outside of it is said, with the way there or with where to go.
        kind = beside.partition(",")[0]
        assert (found.answer is not None) == (beside in ("a sign-off", "a question")), where
        assert ("sign-off" in says) == (kind == "a sign-off"), where
        assert ("question" in says) == (kind == "a question"), where
        if beside.endswith("no screen"):
            assert "on the Mac" in says, where
        # Nothing calls exactly where the line says so.
        if says.startswith(NOTHING):
            assert (found.tone, found.asks, found.answer) == ("plain", None, None), where
            assert found.short in ("Idle", "Under way"), where
        # What its task waits with calls only while the agent does not go on.
        calls = there and (of.waits or state[0] == "nothing" and turn in (
            "it reported", "free documents", "refused")) or beside != "nothing"
        assert (found.short == "Your call") == calls, where
        assert found.tone == (
            "warn" if calls or "Look on the Mac." in says else "plain"), where
        assert there or window_ == "closed" or "reopens by itself" in says or (
            "Look on the Mac." in says), where
        # Why not is said where something cannot be done, and nowhere else.
        assert (found.may.why_not is None) == (
            found.may.write and (found.may.answer or not of.waits)), where


def test_what_is_asked_in_it_is_said_first_and_what_waits_beside_it_too(mac):
    assert put(mac, "a permission", beside="a sign-off").says == (
        "The agent waits for your yes or no. Nothing more happens here until you answer. It waits "
        "for your sign-off, too.")
    assert put(mac, "a question nobody can read", beside="a question, no screen").says == (
        "The agent waits for your answer. Give it on the Mac: nothing more happens here until you "
        "do. It has filed a question for you, too: answer that on the Mac.")
    assert put(mac, window_="closed", beside="a question").says == (
        "This conversation is closed. It reopens by itself. Its question to you is still open.")
    assert put(mac, window_="closed", beside="a sign-off, no screen").says == (
        "This conversation is closed. It reopens by itself. Its sign-off still waits for your "
        "answer: give it on the Mac.")


def test_the_way_to_what_waits_beside_it_is_the_other_features_own(mac):
    assert put(mac, beside="a question").answer == QUESTION
    way = put(mac, beside="a sign-off").answer
    assert way.action.opens == Opens("screen", "signoff", {"id": "a1"})
    assert plain(way.title) and plain(way.says) and way.action.words == "Look at it"
    mac.asked.append({"id": "b2", "session": "s1"})
    mac.features.append(slots.Contribution(
        "oracle-questions", screens=("question",), steps=lambda *_: (QUESTION,)))
    mac.reader.drop()
    assert read(Conversation, mac.read()).answer.action.id == "signoff", "a sign-off comes first"


# -- who leads here ----------------------------------------------------------------------------


@pytest.mark.parametrize("asks", ASKS)
def test_a_card_and_a_task_lead_here_only_where_this_screen_calls(mac, asks):
    for state in states(asks):
        found = put(mac, *state)
        task = mac.look(BY_SESSION)
        # What was found by typing the scan does not know, so both send to the Mac then.
        ways = [one for one in (task.answer, task.step) if one and one.action.opens == TALK]
        cards = [one for one in mac.cards() if one.action and one.action.opens == TALK]
        where = f"{state}: {task.says} / {found.says}"
        for one in cards:
            assert found.tone == "warn", f"{where} / {one.says}"
            assert (one.action.words == "Answer") == found.may.answer, f"{where} / {one.says}"
        # A task says "answer it there" only where that can be done there.
        if ways and task.answer in ways:
            assert found.short == "Your call", where
            assert found.may.answer if ASKS[asks].waits else found.may.write, where
        # And never that something is under way of an agent this screen says is gone.
        if found.short == "Closed":
            assert "is at work" not in task.says, where


def test_everything_that_opens_a_conversation_opens_its_own_screen(mac):
    put(mac, "a permission")
    assert mac.look().answer.action.opens == TALK
    (card,) = mac.cards()
    assert (card.kind, card.action.words, card.action.opens) == ("permission", "Answer", TALK)
    _, sheet = mac.ask_app("/stop", key=KEY)
    assert {"kind": "screen", "to": "conversation", "query": {"of": OF}} in [
        one["opens"] for one in sheet["actions"]]


def test_an_app_without_that_screen_opens_todays_page(mac):
    put(mac, "a permission")
    mine = next(n for n, one in enumerate(mac.features) if one is mac.made)
    mac.features[mine] = replace(mac.made, screens=("task",))
    try:
        today = Opens("today", "conversation", {"key": OF})
        assert mac.look().answer.action.opens == today
        assert mac.cards()[0].action.opens == today
        _, sheet = mac.ask_app("/stop", key=KEY)
        assert "today" in [one["opens"]["kind"] for one in sheet["actions"] if one["opens"]]
    finally:
        mac.features[mine] = mac.made


def test_a_wait_only_the_program_knows_of_is_no_wait_for_a_message(mac):
    """Something is asked there that nobody here can read, so writing to it is no way."""
    put(mac, "something only the program knows")
    task = mac.look()
    assert (task.says, task.answer) == (
        ("The agent waits for an answer that can only be given on the Mac. Nothing more happens "
         "here until you give it."), None)
    (card,) = mac.cards()
    assert (card.kind, card.says, card.action.words, card.action.opens) == (
        "input", "“Round the sums” waits for an answer that can only be given on the Mac.",
        "Look at it", TALK)


@pytest.mark.parametrize("asks", ["a permission nobody can read", "a question nobody can read"])
def test_a_task_sends_to_the_mac_where_its_conversation_would(mac, asks):
    put(mac, asks)
    task = mac.look()
    assert task.answer is None and "in its conversation on the Mac" in task.says


@pytest.mark.parametrize("turn", ["it reported", "free documents"])
def test_what_called_before_the_agent_went_on_calls_no_more(mac, turn):
    put(mac, turn=turn)
    assert mac.look().tone == "warn" and len(mac.cards()) == 1
    mac.row["turn_state"] = "busy"
    mac.row["hosts"][0]["attention"]["turn"] = "running"
    mac.reader.drop()
    assert mac.look().says == f"{NOTHING} The agent is at work." and mac.cards() == ()
    assert mac.read()["says"].startswith(f"{NOTHING} The agent is under way")
    _, front = mac.ask_app("/lines")
    assert [stop["kind"] for stop in front["lines"][0]["now"]] == ["running"]


# -- the notices ---------------------------------------------------------------------------------


THERE = Addresses(lambda: {"task", "conversation"})
AT = "/app/conversation/?of=%2Fwork%2Fbilling%2F.git%7C"


@pytest.mark.parametrize("cause", ["permission", "question", "input"])
def test_a_notice_of_what_is_answered_in_a_conversation_opens_it(mac, cause):
    told = signal("waiting", cause)
    assert watcher._notification("Billing", mac.row, told, THERE).opens == f"{AT}s1"
    alone = {**window(), "signals": [told]}
    assert watcher._notification("Billing", alone, told, THERE).opens == f"{AT}host%3Ah-x"
    assert watcher._notification("Billing", mac.row, told, Addresses(frozenset)).opens == "/"


def test_a_message_that_was_not_confirmed_names_the_conversation_it_went_to(mac):
    put(mac)
    mac.alerts.clear()
    mac.send()
    mac.goes()
    assert mac.last()["state"] == "not_confirmed"
    assert mac.alerts == [("Billing", "Round the sums", OF)]


# -- what a yes covers ------------------------------------------------------------------------------


#: Where today's page lists what was allowed from here, as it is called there.
PLACE = f"today’s page under “{panel.WORDS['phone_rules']}”"


@pytest.mark.parametrize("why", [talk.WHY_RULES, talk.WHY_OTHER_RULE])
def test_every_sentence_that_sends_to_the_permissions_names_the_place_as_it_is_called(why):
    """The app has none yet, so it is the page's own name for it."""
    sent = talkwords.sent({"id": "s", "row": OF, "kind": "permission", "at": 1.0, "reason": why,
                           "state": talk.NOT_CONFIRMED}, undo=False)
    assert PLACE in sent.says and "Standing permissions" not in sent.says


CHOICES = (Choice("Yes", "once"), Choice("Yes, and don’t ask again for: npm *", "always", "npm *"),
           Choice("Yes, allow all edits during this session", "session"), Choice("No", "deny"))


@pytest.mark.parametrize("wants, line", [
    ("use the terminal", "npm install date-tools"), ("change a file", "/work/billing/sums.py"),
    ("open a page of the web", "https://example.org"), ("", "x" * talk.PERMISSION_ASKS)])
def test_no_word_about_a_yes_covers_less_than_the_yes(mac, wants, line):
    put(mac, "a permission")
    mac.talk.permissions[HOST] = Wanting(asks=line, wants=wants, choices=CHOICES)
    shown = read(Conversation, mac.read()).asks
    assert shown.line == line
    for choice, meant in zip(shown.choices, CHOICES):
        sheet = mac.get("/choice", choice=choice.number)[1]
        words = f"{sheet['title']} {sheet['says']} {sheet['kept'] or ''}"
        assert sheet["line"] == line
        assert not old_words([words.replace(meant.label, "").replace(PLACE, "")]), words
        if meant.kind == "deny":
            continue
        # That what is seen may not be all of it.
        assert "may be cut" in words and "only its name" in words
        if meant.kind == "once":
            assert "one time" in words and "nothing else" in words
        elif meant.kind == "always":
            # The rule reaches further than the line, and is kept for the folder.
            assert "everything this rule covers" in words and "same folder" in words
            assert sheet["adds"] == meant.rule and PLACE in words
            assert meant.rule in choice.more
        else:
            assert meant.label in words and "until this conversation closes" in words
            assert "more than what is asked now" in words and meant.label in choice.more


def test_a_conversation_no_task_belongs_to_says_the_same(mac):
    put(mac)
    alone = window("h-9")
    alone["hosts"][0] |= {"tty": "ttys009", "pid": 9, "pid_source": "both", "attention": {
        "turn": "running", "waiting": {"kind": "permission", "since": "x"}}}
    alone["signals"] = [signal("waiting", "permission")]
    mac.rows.append(alone)
    mac.talk.permissions["h-9"] = PERMISSION
    try:
        mac.reader.drop()
        of = f"{BILLING}|host:h-9"
        found = read(Conversation, mac.read(of=of))
        assert found.task is found.answer is None and found.may.answer
        assert found.says.startswith("The agent waits for your yes or no.")
        (card,) = [one for one in mac.cards() if one.session is None]
        assert card.action.opens == Opens("screen", "conversation", {"of": of})
        # What is wrong with it is said on both as well, and it has no other screen.
        mac.talk.permissions.clear()
        alone["hosts"][0]["attention"] = {"turn": "running"}
        for sign, says in ((signal("stuck"), "Nothing has happened here for a while"),
                           (signal("error", "degraded"), "Something went wrong here.")):
            alone.update(signals=[sign], turn_state="busy")
            mac.reader.drop()
            (card,) = [one for one in mac.cards() if one.session is None]
            assert card.action.opens == Opens("screen", "conversation", {"of": of})
            found = read(Conversation, mac.read(of=of))
            assert found.says.startswith(says) and found.short == "Your call"
        alone["hosts"][0]["alive"] = None
        alone["signals"] = [signal("waiting", "permission")]
        mac.reader.drop()
        (card,) = [one for one in mac.cards() if one.session is None]
        assert card.action.opens == Opens("today", "detail", {"key": of}), "it cannot be read"
    finally:
        mac.rows.remove(alone)


# -- the dialog of a filed question (DEC_ADR_045_B236B) -----------------------------------------


ANSWERED_THERE = ("You answered its question. If its dialog is still open on the Mac, close it "
                  "there: then it goes on.")


def dialog_stands(mac, beside="nothing", answered=False, status="waiting"):
    """The conversation while its window shows the dialog of a question that was filed."""
    put(mac, beside=beside)
    if answered:
        mac.row["signals"] = [signal("waiting", "answered")]
    mac.row["turn_state"] = "waiting"
    host = mac.row["hosts"][0]
    host["status"] = status
    host["attention"]["waiting"] = {"kind": "question", "filed": True,
                                    "since": "2026-11-20T10:01:00+00:00"}
    host["dialog"] = "answered" if answered else "open"
    mac.reader.drop()
    return read(Conversation, mac.read())


@pytest.mark.parametrize("status", ["waiting", None])
def test_an_answered_question_whose_dialog_stands_is_not_asked_again(mac, status):
    found = dialog_stands(mac, answered=True, status=status)
    assert (found.says, found.short, found.asks, found.answer) == (
        ANSWERED_THERE, "Your call", None, None)
    assert not found.may.answer and found.may.why_not is None
    task = mac.look()
    assert (task.says, task.answer) == (ANSWERED_THERE, None)
    (card,) = mac.cards()
    assert card.says == ("You answered the question of “Round the sums”. If its dialog is still "
                         "open on the Mac, close it there.")
    assert card.since is None, "the question's age is not the age of the answer"
    _, front = mac.ask_app("/lines")
    (stop,) = front["lines"][0]["now"]
    assert stop["says"] == "answered"


def test_an_open_filed_question_in_its_dialog_is_one_question_answered_in_the_app(mac):
    found = dialog_stands(mac, beside="a question")
    assert (found.says, found.answer) == (
        "The agent has asked you a question. It goes on once you have answered it.", QUESTION)
    assert found.may.why_not is None


def test_a_dialog_nobody_knows_the_question_of_is_said_as_any_dialog(mac):
    """Unreadable, taken back or not on record: never "answered", and never nothing."""
    put(mac, asks="a question")
    host = mac.row["hosts"][0]
    usual = read(Conversation, mac.read())
    host["attention"]["waiting"]["filed"] = True
    mac.reader.drop()
    found = read(Conversation, mac.read())
    assert (found.says, found.asks) == (usual.says, usual.asks) and found.asks is not None
    assert found.says.startswith("The agent waits for your answer.")
    assert "answered" not in mac.look().says and "You answered" not in mac.cards()[0].says
