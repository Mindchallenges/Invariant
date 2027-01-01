"""The fifteen of the comparison that are a task's: each card with its action run, a task whole
and the way to it, its conversation, a new one, and what is left over (ADR-045 I27).

Everything goes over the app's own routes. The line's own actions are offered and derived by the
engine's functions over a recorded line, and what runs is a recorder, so nothing of this Mac is
asked, opened or typed.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

import pytest
import test_oracle_conversations as talks
from oracle_parity import is_a_test
from settings_page import Page as SettingsPage
from settings_page import a_signer
from settings_projects import make as a_project
from signoffs_page import Desk
from tasks_page import BY_SESSION, HOST, KEY, OF, STOPPED, TaskMac, step
from test_oracle_leftovers import TestTheRoute as Closing
from test_oracle_leftovers import (
    mac as left_over,  # noqa: F401 - a fixture, by its name
)
from test_oracle_questions import Phone
from test_oracle_reads import (
    BILLING,
    NOW,
    entry,
    idle,
    lost,
    signal,
    start,
)
from test_oracle_talk import HUE, Asked, _iso
from test_talk_wiring import (  # noqa: F401 - fixtures
    NAME,
    SAID,
    WINDOW,
    WORDS,
    _launch_files_here,
    macos_with_claude,
    successor,
)
from test_talk_wiring import mac as opening  # noqa: F401 - a fixture, by its name

from invariant.core.plainwords import plain
from invariant.oracle import chainview, deeds, panel, slots, talk, talkwords
from invariant.oracle.contract.shared import Card
from invariant.oracle.hostcards import Dropped, Unheard
from invariant.oracle.questions import contribution as questions
from invariant.oracle.talk import RecordedReceipt

#: The screens of others a card here opens, so that none is left out for want of it.
SCREENS = slots.Contribution("others", screens=("settings", "question"))
#: What is said of one whose conversation is closed, or that has landed and is closed.
CLOSED = {"parked/", "host_gone/", "teardown_pending/"}


class Front(TaskMac):
    """The Mac of a task's tests, with the actions of its line. ``line`` is the rest of what the
    chain says, and what it offers is worked out by the engine from it."""

    def __init__(self, tmp_path, *, usage=None, loosened=(), line=None, **fields) -> None:
        super().__init__(tmp_path, chain={"root": str(tmp_path), "digest": "d", **(line or {})},
                         **fields)
        self.machine["projects"][0]["project"]["root"] = str(tmp_path)
        state = self.chains["projects"][BILLING]
        queued = [one for one in state["entries"] if one["state"] == "queued"]
        state["offered"] = [
            *chainview._offers(BILLING, queued, state["paused"], state["current"],
                               state["proposals"], state.get("beside")), *deeds.offered(state)]
        if usage is not None:
            self.chains["usage"].update(usage)
            self.chains["offered"] = [chainview._offer(chainview.MACHINE, chainview.GREENLIGHT)]
        self.reader.reader._loosened = lambda: loosened
        self.features.append(SCREENS)
        self.remote.chains = SimpleNamespace(  # type: ignore[assignment]
            read=lambda document, only=None: self.chains, home=tmp_path,
            title_of=lambda root, ref: None)

    def opened(self, opens: Any) -> dict:
        """What stands behind a tap: a screen of the lines or of the tasks, or a stop."""
        route, name = {"stop": ("/stop", "key"), "task": ("/task", "key"),
                       "conversation": ("/conversation", "of"),
                       "project": ("/line", "project")}["stop" if opens["kind"] == "stop" else opens["to"]]
        status, found = self.ask_app(route, **(
            {name: opens["to"]} if opens["kind"] == "stop" else opens["query"]))
        assert status == 200, found
        return found

    def runs(self, key: str) -> tuple[str, ...]:
        """What runs once ``key`` was asked about and confirmed."""
        status, asked = self.ask_app("/confirm", key=key)
        assert (status, asked["refused"]) == (200, None), asked
        status, job = self.ask_app("/act", {"key": asked["key"], "nonce": asked["nonce"]})
        assert status == 200 and job["ok"], job
        return self.ran[-1][1:]

    def front(self) -> dict:
        status, found = self.ask_app("/lines")
        assert status == 200, found
        return found


# -- item 4: every card, with its action run ------------------------------------------------------


@dataclass(frozen=True)
class Shown:
    """One card: the Mac it is on, and what its action comes to: the screen it opens, and the
    command that runs in the end, at the card itself or at the first thing to do behind it."""

    made: dict
    opens: str | None = None
    runs: tuple[str, ...] = ()


def _begun(*more, **fields) -> dict:
    return {"entries": [entry("Q1", session="s1", state="started"), *more], **fields}


def _waiting(*entries, line=None, **fields) -> dict:
    """A line on which nothing is under way."""
    return {"entries": list(entries), "current": [], "host": {"alive": False}, "line": line,
            **fields}


NEVER = [entry("Q5", state="failed"), entry("Q6", unmet=[("Q5", "never")])]
CIRCLE = [entry("Q2", unmet=[("Q3", "pending")]), entry("Q3", unmet=[("Q2", "pending")])]
CIRCLES = [{"entries": ["Q2", "Q3"]}]
_MERGE = ("session", "merge", "--id", "s1")
_TESTS = ("pipeline", "test", "--id", "s1", "--selector", "a")

#: Each kind of card that is the lines' or the tasks', once for each thing behind it.
CARDS: dict[str, Shown] = {
    "permission": Shown({"signals": [signal("waiting", "permission")], "waiting": "permission"},
                        "conversation"),
    "permission, a question": Shown({"signals": [signal("waiting", "question")],
                                     "waiting": "question"}, "conversation"),
    "input": Shown({"signals": [signal("waiting", "input")]}, "conversation"),
    "stuck": Shown({"signals": [signal("stuck", "reported")]}, "task"),
    "finished": Shown({"signals": [signal("finished", "reviewed")],
                       "recommendation": step(*_MERGE)}, "task", _MERGE),
    "finished, to inspect": Shown(
        {"signals": [signal("finished", "ready")],
         "recommendation": step("session", "review", "--id", "s1")}, "task",
        ("session", "review", "--id", "s1")),
    "docs": Shown({"signals": [signal("docs_granted")]}, "task"),
    "lost": Shown(_begun(current=[start(lost=lost("spent"))], host={"alive": False},
                         signals=[signal("host_gone")]), None,
                  ("oracle", "chain", "resume", BILLING)),
    "circle": Shown(_waiting(*CIRCLE, line={"loops": CIRCLES, "hold": {
        "entry": "Q2", "entries": ["Q2", "Q3"]}}), "stop", ("queue", "unwait", "Q2")),
    "not_started": Shown(_waiting(entry("Q1"), line={"idle": idle(failed=2)}), None,
                         ("oracle", "chain", "start", BILLING, "--entry", "Q1")),
    "go_ahead": Shown(_waiting(entry("Q1"), usage={"hold": "unknown"}), None,
                      ("oracle", "chain", "greenlight")),
    "loosened": Shown(_waiting(entry("Q1"), loosened=("chain.weekly_usage_max",),
                               line={"idle": idle(limit="unallowed")}), "settings"),
    "loop": Shown(_waiting(*CIRCLE, line={"loops": CIRCLES}), "stop", ("queue", "unwait", "Q2")),
    "never": Shown(_waiting(*NEVER), "stop", ("queue", "unwait", "Q6")),
    "problem": Shown({"signals": [signal("error", "tests")], "recommendation": step(*_TESTS)},
                     "task", _TESTS),
    "problem, a checkpoint": Shown(STOPPED, "task"),
    "problem, a failed check": Shown({"signals": [signal("error", "degraded")],
                                      "recommendation": step("doctor")}, "task", ("doctor",)),
    "problem, a usage limit": Shown(
        {"signals": [signal("stalled", "limit")], "recommendation": step("context", "--id", "s1")},
        "task", ("context", "--id", "s1")),
}


def the_card(mac: Front, kind: str) -> dict:
    (card,) = [one for one in mac.front()["waits"] if one["kind"] == kind]
    return card


def first_to_do(found: dict) -> str | None:
    """The key of the first thing that can be run on a screen or a sheet."""
    ways = found.get("actions") or [one["action"] for one in (
        found.get("answer"), found.get("step")) if one]
    return next((one["confirm"] for one in ways if one["confirm"] is not None
                 and one.get("note") is None), None)


@pytest.mark.parametrize("name", CARDS)
def test_item_04(tmp_path, name):
    shown = CARDS[name]
    mac = Front(tmp_path, **shown.made)
    action = the_card(mac, name.partition(",")[0])["action"]
    assert (action["opens"] or {}).get(
        "to" if (action["opens"] or {}).get("kind") == "screen" else "kind") == shown.opens
    if shown.opens is None:
        assert mac.runs(action["confirm"])[:len(shown.runs)] == shown.runs
    elif shown.opens != "settings":         # that one is asked for beside its own page, below
        found = mac.opened(action["opens"])
        key = first_to_do(found)
        assert (key is not None) == bool(shown.runs), found
        assert key is None or mac.runs(key)[:len(shown.runs)] == shown.runs


#: The kinds that are other features', each asked for beside its own page.
ELSEWHERE = {"signature", "question", "later"}
#: What the old page has no card for: that the disk runs short (``test_space_app.py``, ADR-051 D9).
NEW = {"space"}


def test_item_04_has_every_kind_of_card():
    assert {name.partition(",")[0] for name in CARDS} | ELSEWHERE | NEW == set(slots.PLACES)


def test_item_04_a_sign_off(tmp_path, monkeypatch):
    desk = Desk(tmp_path, monkeypatch)
    asked = desk.files()
    (card,) = desk.cards()
    assert (card.kind, card.action.opens.to) == ("signature", "signoff")
    assert desk.look(card.action.opens.query["id"]).ask is not None
    desk.sign(asked)
    assert desk.cards() == ()


def test_item_04_a_question_and_one_put_off(tmp_path):
    phone = Phone(tmp_path)
    (asked,) = phone.mac.file()

    def card() -> Card | None:
        return next(iter(questions(phone.page).cards(phone.now_reads)), None)

    assert (card().kind, card().action.opens.to) == ("question", "question")
    phone.post(f"/{asked.id}/later", {"when": "hour", "turn": phone.turn(asked)})
    assert card().kind == "later" and card().action.opens.query == {"id": asked.id}
    phone.answer(asked, choices=[1])
    assert card() is None


def test_item_04_a_loosened_setting_opens_at_its_place(tmp_path, monkeypatch):
    mac = Front(tmp_path / "mac", **CARDS["loosened"].made)
    asked = the_card(mac, "loosened")["action"]["opens"]["query"]
    page = SettingsPage({"Billing": a_project(tmp_path / "billing", "Billing")}, a_signer(),
                        monkeypatch, key_of=lambda name: BILLING)
    assert asked == {"project": BILLING, "key": "chain.weekly_usage_max"}
    assert page.one(asked["key"], project=asked["project"]) is not None


def test_item_04_the_macs_own_and_what_cannot_be_read(tmp_path):
    mac = Front(tmp_path)
    mac.watched, mac.unheard = lambda: False, lambda: Unheard(lost=(Dropped("Ada’s iPhone", None),))
    mac.rows.append({"kind": "error", "project": BILLING, "session_id": "s9", "hosts": [],
                     "signals": [signal("error", "record")]})
    unheard, unwatched, unread = None, None, None
    waits = [card for one in mac.front()["waits"] for card in (one, *one["holds"])]
    for card in waits:
        unwatched = card if card["key"].endswith("host:watch") else unwatched
        unheard = card if card["key"].endswith("host:alerts") else unheard
        unread = card if card["session"] == "s9" else unread
    assert unwatched["where"].startswith("Start its watch on the Mac")
    assert unheard["action"]["opens"]["to"] == "settings"
    assert unheard["where"] == "They can be turned on again only in Oracle on that device."
    assert unread["says"] == "A task of Billing cannot be read on the Mac."
    assert unread["where"] == "Look at it on the Mac."
    mac.machine["projects"][0]["unread"] = "torn"
    (line,) = mac.front()["lines"]
    assert line["unread"] == "It cannot be read on the Mac now."


# -- item 5: a task whole, and the way to it --------------------------------------------------------


def ways(front: dict, mac: Front) -> Iterable[tuple[str, str]]:
    """Everything one tap on the first screen leads to: a card's screen, a stop on a line, and what
    the screen of a count opens."""
    for card in (one for outer in front["waits"] for one in (outer, *outer["holds"])):
        opens = (card["action"] or {}).get("opens")
        if opens is not None:
            yield from ((opens["to"], value) for value in opens["query"].values())
    for line in front["lines"]:
        for stop in (*line["now"], *line["next"]):
            yield stop["opens"], stop["key"]
    for count in front["counts"]:
        if count["opens"]["to"] == "leftovers":
            left = mac.ask_app("/leftovers")[1]
            yield from (("task", one["opens"]["query"]["key"])
                        for one in (*left["closed"], *left["landed"]))
            yield from (("conversation", one["key"]) for one in left["conversations"])
            yield from (("folder", one["key"]) for one in left["folders"])


def reached(mac: Front) -> set[str]:
    return {to for to, key in ways(mac.front(), mac) if key in (KEY, BY_SESSION, OF)}


def with_fact(tmp_path, fact: str, on_line: bool) -> Front:
    """A Mac whose one task is what ``fact`` says of it, on its line or opened by hand."""
    kind, _, cause = fact.partition("/")
    closed = fact in CLOSED or fact == "stuck/window"
    waits = cause if kind == "waiting" and cause in ("permission", "question") else None
    lines = {} if on_line else {"entries": [entry("Q9")], "current": []}
    if fact == "stuck/window":              # the chain says so of what it follows
        lines = {"current": [start(lost=lost("spent"))]} if on_line else {"current": []}
    return Front(tmp_path, signals=[signal(kind, cause)], waiting=waits,
                 host={"alive": not closed}, **lines)


FACTS = [f"{kind}/{cause}" for kind, cause in panel._FACTS if (kind, cause) not in {
    ("error", "scan"), ("error", "record")}]        # those are of no task: item 4 has them


@pytest.mark.parametrize("fact", FACTS)
def test_item_05_a_task_of_each_kind_is_reached_from_the_first_screen(tmp_path, fact):
    line, hand = (reached(with_fact(tmp_path / str(on), fact, on)) for on in (True, False))
    assert line, f"{fact}, on its line"
    assert hand, f"{fact}, opened by hand"


@pytest.mark.parametrize("fact", FACTS)
@pytest.mark.parametrize("alive", [False, None], ids=["closed", "not known"])
def test_item_05_so_is_each_whose_conversation_is_not_open(tmp_path, fact, alive):
    """What calls for nobody then, and stands on no line or has landed, is among the leftovers
    (ruling 47); and what is there is nowhere else, and is counted."""
    for on_line in (True, False):
        mac = with_fact(tmp_path / str(on_line), fact, on_line)
        mac.row["hosts"][0]["alive"] = alive
        front = mac.front()
        assert reached(mac), f"{fact}, {on_line}: {front['waits']}"
        left = mac.ask_app("/leftovers")[1]
        behind = [*left["closed"], *left["landed"]]
        # That a conversation is lost the chain says only of what it follows.
        off = not on_line and fact != "stuck/window" or fact == "teardown_pending/"
        assert len(behind) == (off and not mac.reader.read().calls), f"{fact}, {on_line}"
        assert bool(behind) == any(one["id"] == "leftovers" for one in front["counts"])
        for one in behind:
            assert plain(one["says"]) and mac.opened(one["opens"])["says"].startswith("No calls for you here.")


@pytest.mark.parametrize("alive", [False, None], ids=["closed", "not known"])
@pytest.mark.parametrize("fact, step_of, runs", [
    ("parked/", ("session", "resume", "--id", "s1"), ("session", "resume")),
    ("host_gone/", ("session", "resume", "--id", "s1", "--force"), ("session", "resume")),
    ("teardown_pending/", ("session", "teardown", "--id", "s1"), ("session", "teardown"))])
def test_item_05_what_can_be_done_with_it_is_its_own_screens_step(tmp_path, fact, step_of, runs, alive):
    mac = with_fact(tmp_path, fact, False)
    mac.row["hosts"][0]["alive"] = alive
    mac.row["worktree"] = str(tmp_path)
    mac.row["recommendation"] = {**step(*step_of), "cwd": str(tmp_path)}
    left = mac.ask_app("/leftovers")[1]
    (one,) = (*left["closed"], *left["landed"])
    screen = mac.opened(one["opens"])
    ways = [found["action"] for found in (screen["answer"], screen["step"]) if found]
    assert one["action"] in ways
    assert mac.runs(one["action"]["confirm"])[:2] == runs


def test_item_05_a_task_whole(tmp_path):
    """Its last message, its suggested step, what more can be done, what happened, and what is
    technical; a line to copy, and its conversation in a terminal."""
    mac = Front(tmp_path, signals=[signal("error", "tests")], branch="session/s1",
                worktree="/work/billing-s1", plan_done=5, plan_total=7, plan_touched=NOW - 7200,
                pipeline={"methodology": "tdd", "state": "reviewing", "last_test": {"failed": 3}},
                recommendation=step(*_TESTS))
    mac.talked()
    mac.row["hosts"][0]["attach"] = "invariant-round-the-sums"
    task = mac.look()
    assert [one.by for one in task.last] == ["you", "agent"] and task.conversation == OF
    assert task.route == "a new feature" and task.far.says == "5 of 7 parts of its plan are done."
    more = {one.action.id: one for one in task.more}
    assert {"terminal", "line"} <= set(more)
    assert {one.says for one in task.recent} >= {"Its plan was changed", "The agent finished its turn"}
    assert {one.name for one in task.technical} >= {
        "Task", "Route", "State", "Folder", "Branch", "Conversation", "Program"}
    key = task.step.action.confirm
    asked = mac.ask_app("/confirm", key=key)[1]
    line = {one["name"]: one["value"] for one in asked["technical"]}["Command"]
    assert line.endswith("invariant pipeline test --id s1 --selector a")
    assert mac.runs(key) == _TESTS
    ran = next(one for one in mac.look().recent if one.job is not None)
    assert mac.ask_app("/job", id=ran.job)[1]["over"] == "Billing, Round the sums"
    asked = mac.ask_app("/confirm", key=more["terminal"].action.confirm)[1]
    assert asked["title"] == "Open it in Terminal?" and asked["refused"] is None


# -- item 7: its conversation ------------------------------------------------------------------------

_CONVERSATIONS = "tests/test_oracle_conversations.py"
#: Each clause of the item, and what holds it over the app's routes alone. What is held there only
#: by asking today's page as well stands below, by itself.
CLAUSES: dict[str, tuple[str, ...]] = {
    "read": ("test_it_is_what_was_said_with_whose_it_is",
             "test_steps_next_to_each_other_are_one_turn_with_a_line_each",
             "test_it_is_read_from_the_first_turn_there_is"),
    "sent with Undo": ("test_a_message_is_held_and_can_be_undone_until_then",
                       "test_nothing_reaches_the_agent_before_the_undo_is_over"),
    "queued": ("test_one_that_waits_for_the_agent_can_be_taken_back",
               "test_a_message_lands_once_and_what_waits_goes_when_the_turn_is_over"),
    "stopped": ("test_a_stop_that_arrived_says_what_the_agent_does",),
    "a question answered": ("test_a_question", "test_an_answer_nobody_waits_for_any_more_is_not_given"),
    "a permission and always": ("test_a_permission", "test_always_names_its_rule_and_where_it_is_kept",
                                "test_the_yes_is_for_that_choice_alone_and_cannot_be_undone"),
    "every reason it does not go": (
        "test_each_way_writing_is_off_is_said_and_the_same_at_both_doors",
        "test_each_reason_writing_can_be_off_for_has_its_sentence",
        "test_every_reason_there_is_has_one", "test_each_state_of_a_sending_is_said"),
}


@pytest.fixture
def make(tmp_path):
    def one(**host) -> talks.Mac:
        return talks.Mac(tmp_path, **host)
    return one


def test_item_07():
    named = [f"{_CONVERSATIONS}::{test}" for tests in CLAUSES.values() for test in tests]
    assert [name for name in named if not is_a_test(name)] == []


@pytest.mark.parametrize("name", talks.CASES)
def test_item_07_each_sending_ends_as_it_did_on_todays_page(make, name):
    """The cases both pages were held to each other by, over the app's route alone."""
    case = talks.CASES[name]
    end, reply, did = talks._through(make(**case[0]), "app", case)
    typed, keys, answered, chose, lines, _book, _alerts = did
    assert end[0] == case[4][0]
    if isinstance(end[0], int):
        assert reply == talkwords.refused(case[4][1]) and plain(reply)
        assert not (typed or keys or answered or chose)
    else:
        assert end[1] == case[4][1] and reply["of"] == OF
        assert next(one["event"] for one in lines) == talk.EVENTS[talk.HELD]
        reached_it = bool(typed or keys or answered or chose)
        assert reached_it if end[0] in ("delivered", "not_confirmed") else (
            not reached_it or name == "not let")        # there the Mac refused what was tried


def test_item_07_a_command_with_a_stroke_goes_as_it_was_written(make):
    mac = make()
    mac.talk.listed = (("/compact", "Make the conversation shorter"),)
    assert [one["command"] for one in mac.read()["commands"]] == ["/compact"]
    mac.talk.receipts.append(RecordedReceipt(talk.text_hash("/compact"), NOW * 9))
    mac.send("/compact")
    mac.goes()
    assert mac.talk.typed == [(HOST, "ttys004", "/compact")]
    assert mac.last()["says"] == "Delivered"


def test_item_07_an_answer_arrives(make):
    mac = talks.asking(make(turn="running", waiting="question"), Asked("q1", (HUE,)))
    given = mac.talk.answer

    def answer(host, pending, picks):
        """The program's own hook says which answer it took."""
        mac.record["received"] = {"kind": "question", "at": _iso(mac.wall),
                                  "hash": mac.talk.answer_digest(pending, picks)}
        return given(host, pending, picks)

    mac.talk.answer = answer
    status, sent = mac.post("answer", of=OF, turn=mac.read()["turn"],
                            answers=[{"choices": [1], "other": None}])
    assert (status, sent["back"]) == (200, "Undo")
    mac.goes()
    assert mac.talk.answered == [(HOST, "ttys004", (talk.Pick((0,), None),))]
    assert mac.last()["state"] == "delivered"


# -- item 9: a new one ---------------------------------------------------------------------------------


def test_item_09(opening):  # noqa: F811 - the fixture
    """Opened with a model and a first message, by the real command; it appears."""
    offered = opening.ask("GET", "/conversation/new", project=opening.key)
    assert "sonnet" in [one.value for one in offered.models] and opening.launcher.plans == []
    plan, done = opening.put(NAME, WORDS, "sonnet")
    (made,) = opening.launcher.plans
    assert (made.name, made.argv[-1]) == (WINDOW, WORDS)
    assert made.argv[made.argv.index("--model") + 1] == "sonnet"
    assert (done.change.says, done.waits) == (f"“{SAID}” is open on the Mac.", False)
    assert done.conversation == f"{opening.key}|host:h-{WINDOW}"
    assert opening.reader.read().left[-1].key == done.conversation and plan.name == SAID


def test_item_09_it_never_appears(opening):  # noqa: F811
    opening.shows = False
    plan, now = opening.put(NAME, WORDS, None)
    assert (now.waits, now.conversation) == (True, None)
    opening.clock.now += 61
    late = opening.opened(plan)
    assert (late.waits, late.conversation, late.change.says) == (
        False, None, (f"“{SAID}” was opened, and cannot be seen from here. Look at it on the Mac: it may wait "
                      "there for a login, or for your word that it may work in that folder."))


# -- item 12: what is left over --------------------------------------------------------------------------


def test_item_12(left_over):  # noqa: F811
    """Counted on the first screen, listed, and one closed once it was asked about."""
    (count,) = left_over.made.counts(left_over.reader.read())
    assert (count.says, count.opens.to) == ("2 leftovers, nothing is asked", "leftovers")
    asked = Closing().asks(left_over)
    assert asked["title"] == "Close this conversation?" and left_over.ran == []
    status, job = Closing().yes(left_over, asked)
    assert status == 200 and job["ok"]
    assert left_over.ran[0][1:4] == ("oracle", "close-host", HOST)


def test_item_12_one_in_use_again_is_left_alone(left_over):  # noqa: F811
    asked = Closing().asks(left_over)
    left_over.rows[0]["recommendation"].update(kind="info", argv=[])
    status, says = Closing().yes(left_over, asked)
    assert (status, left_over.ran) == (409, [])
    assert says == "It is not as it was when you looked, so it was left alone. Nothing was done."
