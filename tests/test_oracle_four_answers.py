"""One task, asked four times: its stop, its card, its screen and its conversation say the same
(DEC_ADR_045_I15B).

A Mac is put into one state and all four answers are read from it over the app's own routes.
**They call together or not at all, and none names a way that another denies.** The state is a
row of the scan, and what the scan says of it is the scan's own (``recommend.assess``): no
signal is made up here. Every value of an axis is crossed with every other, and what can be so
at once on one axis is crossed with itself.
"""

from __future__ import annotations

import itertools
import random
import re
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
import test_host_claude_code_permission as permission
from app_words import old_words
from tasks_page import BY_SESSION, HOST, KEY, OF, TaskMac, found, gates
from test_oracle_conversations import Broken, Wanting, said
from test_oracle_reads import BILLING, NOW, billing, entry, lost, offer, start
from test_oracle_talk import HUE, Asked

from invariant.core.plainwords import plain
from invariant.hosts.claude_code_talk import ClaudeCodeTalk
from invariant.oracle import slots, talk
from invariant.oracle.contract.core import read
from invariant.oracle.contract.sessions import Conversation
from invariant.oracle.contract.shared import Action, Card, Opens
from invariant.oracle.contract.tasks import Step
from invariant.oracle.recommend import assess
from invariant.oracle.scan import (
    ROW_SESSION,
    STAGE_LANDED,
    STAGE_REVIEWED,
    STAGE_WORKING,
    HostView,
    PipelineView,
    Row,
)

HOUR = 3600.0
TALK = Opens("screen", "conversation", {"of": OF})
QUESTION = Action("question", "Open the question", None,
                  Opens("screen", "question", {"id": "q1"}), None)
SIGN = Action("sign", "Look at it", None, Opens("screen", "signoff", {"id": "a1"}), None)


def ago(seconds: float) -> str:
    return datetime.fromtimestamp(NOW - seconds, timezone.utc).isoformat(timespec="seconds")


# -- the axes ------------------------------------------------------------------------------------

WINDOWS = {"open": True, "closed": False, "not known": None}
#: How the agent is, by the program's own word where it has one, else by its record: the
#: record's turn, the status, what it left going, and for how long nothing was heard.
TURNS = {
    "idle": ("ended", None, {}, 60), "idle, says the program": ("ended", "idle", {}, 60),
    "busy": ("running", None, {}, 60), "busy, says the program": ("running", "busy", {}, 60),
    "helpers left going": ("ended", None, {"a": {"kind": "agent", "since": ago(60)}}, 60),
    "a command left going": ("ended", "shell", {}, 60),
    "busy and silent": ("running", None, {}, 1800),
    "helpers left going, silent": ("ended", "shell", {}, 1800),
    "a turn that never ended": ("running", None, {}, 1.6 * HOUR),
    "a turn that never ended, for long": ("running", None, {}, 5 * HOUR),
    "idle for long": ("ended", None, {}, 5 * HOUR),
    "idle for long, at a usage limit": ("ended", None, {}, 5 * HOUR),
    "idle for long, on an error": ("ended", None, {}, 5 * HOUR),
}
#: How the last turn ended, where its transcript says that it did not end by itself.
ENDS = {"idle for long, at a usage limit": {"limit": "five_hour", "resets_at": None},
        "idle for long, on an error": {"error": "overloaded"}}
#: What the agent waits for in the conversation: the record's wait, the program's word, and
#: what is found there.
PROMPTS = {
    "nothing": (None, None, None), "a permission": ("permission", None, Wanting(asks="npm test")),
    "a permission, says the program": ("permission", "waiting", Wanting(asks="npm test")),
    "a permission nobody can read": ("permission", None, Broken()),
    # What the host itself answers there.
    "a permission, no transcript": ("permission", None, "no transcript"),
    "a helper's permission": ("permission", None, "a helper asks"),
    "a permission, and the box is back": ("permission", None, "the box is back"),
    "a permission that was given": ("permission", None, None),
    "a permission given, says the program": ("permission", "busy", None),
    "a permission given, and it is idle": ("permission", "idle", None),
    "a question": ("question", None, Asked("q1", (HUE,))),
    # The record is behind: a helper's tool ended under the question, and its own dialog was told
    # of as a permission; or the other way round.
    "another prompt, a question": ("permission", None, Asked("q1", (HUE,))),
    "another prompt, a permission": ("question", None, Wanting(asks="npm test")),
    "a question that was answered": ("question", None, None),
    "something only the program knows": (None, "waiting", None),
}
#: What the scan finds about the task. Several can be so at once.
NEWS = ("it reported", "free documents", "waits for documents", "refused", "refused, no ways",
        "reviewed", "ready", "tests fail", "a failed check", "a lost folder", "landed")
OFF = ("on", "no way to it", "no agent there", "no agent there, long ago", "a shape nobody knows")
BESIDE = ("nothing", "a sign-off", "a sign-off, no screen", "a question", "a question, no screen")
#: How the line has it: what the chain follows and why it has no conversation, a task with
#: nobody following, and a conversation opened by hand.
LINES = {
    "followed": {}, "nobody follows": {"current": []},
    "opened by hand": {"entries": [entry("Q9")], "current": []},
    "reopens": {"lost": lost("again", NOW + 60)}, "given up": {"lost": lost("spent")},
    # The chain says so itself only a minute after its last try closed again.
    "given up just now": {"spent": True},
    "given up, can try": {"lost": lost("spent"), "offered": [offer("renew")]},
    "another there": {"lost": lost("beside")},
    "paused": {"paused": {"by": "user"}, "offered": [offer("resume")]},
    "paused and lost": {"paused": {"by": "user"}, "lost": lost("paused"),
                        "offered": [offer("resume")]},
}


def looked(case, folder):
    """What the host says of a window whose record names a permission: its transcript and
    its tab are made up, the reading is its own."""
    home = folder / case.replace(" ", "-")
    if case != "no transcript":
        asks = permission.call(isSidechain=case == "a helper asks")
        permission.write(home / "projects/-p" / f"{permission.HOST}.jsonl",
                         [permission.you("go"), asks])
    tab = permission.BOX if case == "the box is back" else permission.bash_screen()
    return ClaudeCodeTalk(home=home, reader=permission.Tab(tab)).pending(
        SimpleNamespace(host_id=permission.HOST, tty="ttys004"))


class Four:
    """One Mac, put into each state in turn, and what its four answers are."""

    def __init__(self, folder) -> None:
        self.mac = TaskMac(folder)
        self.plain = list(self.mac.features)
        self.looked = {case: looked(case, folder) for _, _, case in PROMPTS.values()
                       if isinstance(case, str)}

    def put(self, window="open", turn="idle", prompt="nothing", news=(), off="on",
            beside="nothing", line="followed"):
        mac, waits, now = self.mac, PROMPTS[prompt], NOW
        record_turn, status, ledger, quiet = TURNS[turn]
        if waits[0] or waits[1]:
            record_turn, status, ledger = "running", waits[1], {}
        attention = {"turn": record_turn, "turn_since": ago(quiet), "background": ledger}
        if waits[0]:
            attention["waiting"] = {"kind": waits[0], "since": ago(60)}
        if "refused" in news or "refused, no ways" in news:
            attention["blocked"] = {"since": ago(60), "surface": "cli", "rules": [
                "guidelines.blocking_verdicts" if "refused" in news else "ours.own_step"]}
        if "a failed check" in news:
            attention["degraded"] = {"event": "stop", "error": "x", "since": ago(60)}
        fields = {
            "stage": STAGE_LANDED if "landed" in news else STAGE_REVIEWED if "reviewed" in news
            else STAGE_WORKING,
            "stranded": "a lost folder" in news, "asks": int(beside.startswith("a question")),
            "pipeline": PipelineView("tdd", "reviewing", landed="ready" in news,
                                     test_runs=1, last_test={"passed": False, "failed": 2}
                                     if "tests fail" in news else None),
            "plan_complete": "ready" in news,
            "report": {"outcome": "stuck", "note": "No key.", "at": ago(60)}
            if "it reported" in news else None,
            "docs_lock": {
                "held": [{"unit": "u", "since": "x", "new": True}] if "free documents" in news else [],
                "waiting": {"unit": "v", "position": 1, "holder": "s9"}
                if "waits for documents" in news else None}
            if {"free documents", "waits for documents"} & set(news) else None}
        host = HostView(HOST, pid=4242, alive=WINDOWS[window], attention=attention,
                        pid_source="record", process_start="x", status=status, turn_end=ENDS.get(turn),
                        tty=None if off == "no way to it" else "ttys004")
        made = Row(ROW_SESSION, BILLING, "Billing", session_id="s1", name="round-the-sums-s1",
                   state="working", hosts=[host], last_activity=now - quiet, **fields)
        document = assess([SimpleNamespace(
            project=SimpleNamespace(to_dict=lambda: {"key": BILLING, "name": "Billing"}),
            rows=[made], scanned_at=now, elapsed=0.0, host_processes={}, unread=None,
            skew=None)], now, gates=None)
        (told,) = document["projects"][0]["rows"]
        if "refused" in news:
            told["gates"] = gates(found())
        mac.row.clear()
        mac.row.update(told)
        mac.record = attention
        self._line(LINES[line])
        self._talk(self.looked[waits[2]] if isinstance(waits[2], str) else waits[2], off)
        self._others(beside)
        mac.reader.drop()
        return self

    def _line(self, how):
        how = dict(how)
        entries = how.pop("entries", [entry("Q1", session="s1", state="started")])
        gone, spent = how.pop("lost", None), how.pop("spent", False)
        self.mac.chains = billing(entries, how.pop("current", [start(lost=gone, spent=spent)]), self.mac.rows,
                                  **how).chains

    def _talk(self, prompt, off):
        mac = self.mac
        mac.talk.permissions.clear()
        if prompt is not None:
            mac.talk.permissions[HOST] = prompt
        mac.talk.conversations[HOST] = said(
            ("user", "Go"), ("assistant", "Done"),
            unreadable=Broken() if off == "a shape nobody knows" else None)
        mac.sender._marks.clear()
        fp = talk.fingerprint(mac.row)
        if fp is not None and off.startswith("no agent there"):
            mac.sender._mark(fp, talk.WHY_NO_CLAUDE)
            (at, mark), = mac.sender._marks.items()
            found = NOW - (30 if off == "no agent there" else 30 * 24 * HOUR)
            mac.sender._marks[at] = replace(mark, at=found)

    def _others(self, beside):
        """The two features that draw a card of their own for what waits outside."""
        mac = self.mac
        mac.asked = [{"id": "a1", "session": "s1"}] if beside.startswith("a sign-off") else []

        def card(kind, action):
            return lambda _reads: [Card(f"k|{kind}", kind, BILLING, "Billing", 0, "x", None, None,
                                        action, None, None, ())]
        mac.features[:] = self.plain[:-1]
        if beside != "a sign-off, no screen":
            mac.features.append(slots.Contribution(
                "oracle-signing", screens=("signoff",),
                cards=card("signature", SIGN) if mac.asked else None))
        if beside == "a question":
            step = Step("Answer its question", "Which date?", QUESTION)
            mac.features.append(slots.Contribution(
                "oracle-questions", screens=("question",), steps=lambda *_: (step,),
                cards=card("question", QUESTION)))

    def answers(self):
        mac = self.mac
        talk_ = read(Conversation, mac.read())
        task = mac.look(BY_SESSION)
        _, front = mac.ask_app("/lines")
        stops = [one for one in front["lines"][0]["now"] if one["key"] in (KEY, BY_SESSION)]
        cards = [one for one in front["waits"]
                 if one["session"] == "s1" or one["key"] in ("k|signature", "k|question")]
        sheet = mac.ask_app("/stop", key=stops[0]["key"])[1] if stops else None
        return SimpleNamespace(talk=talk_, task=task, stop=stops[0] if stops else None,
                               sheet=sheet, cards=cards)


@pytest.fixture(scope="module")
def four(tmp_path_factory):
    return Four(tmp_path_factory.mktemp("home"))


# -- what is so in a state, told from the axes alone -------------------------------------------------

BUSY = ("busy", "busy, says the program", "busy and silent")
BEHIND = ("helpers left going", "a command left going", "helpers left going, silent")
SILENT = ("busy and silent", "helpers left going, silent", "a turn that never ended, for long",
          "idle for long", *ENDS)
GIVEN = ("a permission that was given", "a permission given, says the program",
         "a permission given, and it is idle", "a question that was answered",
         "a permission, and the box is back")
HERE = ("a permission", "a permission, says the program", "a question")


def so(state) -> SimpleNamespace:
    """What is true in ``state``, for the sentences to be held to."""
    window, turn, prompt, news = (state[one] for one in ("window", "turn", "prompt", "news"))
    open_, asks = window == "open", prompt != "nothing" and prompt not in GIVEN
    left = open_ and not asks and state["off"] == "no agent there" and not (
        turn == "busy, says the program" or prompt == "a permission given, says the program")
    there = open_ and not left
    busy = there and (turn in BUSY or prompt in GIVEN and prompt != "a permission given, and it is idle")
    paused = state["line"].startswith("paused")
    back = window != "open" and state["line"] in ("followed", "reopens")
    if window == "not known" and state["line"].startswith("given up"):
        back = True             # what the chain knew of it is not so any more: it looks again
    back = back and "landed" not in news        # nobody has to go on with that
    return SimpleNamespace(
        open=open_, closed=window == "closed", untold=window == "not known", left=left, there=there,
        asks=there and asks, busy=busy, behind=there and turn in BEHIND and prompt == "nothing",
        # One that filed a question is silent because it was asked to be.
        silent=there and turn in SILENT and prompt == "nothing" and not state[
            "beside"].startswith("a question"), back=back, paused=paused, ended=ENDS.get(turn, {}),
        kind="question" if prompt.startswith("a question") else "another" if prompt.startswith(
            ("another", "something")) else "permission",
        idle=there and not busy and not asks and turn not in BEHIND, news=news,
        never=turn.startswith("a turn that never ended"),
        writable=there and state["off"] in ("on", "no agent there, long ago", "no agent there"))


#: What a sentence says, and when that is so. Each is looked for in all four answers.
TRUE = (
    (r"(onversation|It) (is|on the Mac) closed\b|onversation closed", lambda s: s.closed),
    (r"annot be told", lambda s: s.untold),
    (r"reopens by itself|reopening by itself", lambda s: s.back and not s.paused),
    (r"once you resume", lambda s: s.paused and not s.open and "landed" not in s.news),
    (r"it stays as it is", lambda s: not (s.untold or s.busy or s.behind or s.silent or s.back
                                          or s.paused and not s.open)),
    (r"othing more happens here", lambda s: s.there and not s.busy and not s.behind),
    (r"agent goes on meanwhile", lambda s: (s.busy or s.behind) and not s.silent),
    (r"ended its turn", lambda s: s.idle and not s.never),
    (r"goes on when you write", lambda s: s.idle and s.writable and not s.never),
    (r"It goes on once you have answered", lambda s: s.there and not s.busy and not s.behind),
    (r"what you write is sent when", lambda s: s.busy and s.writable),
    (r"agent is (at work|under way)", lambda s: s.busy or s.behind),
    (r"not at work", lambda s: s.idle),
    (r"left going|left \d+ (helper|command)", lambda s: s.behind),
    (r"has stopped and waits", lambda s: s.there and not s.busy and not s.behind and not s.silent),
    (r"yes or no|for your permission|needs your permission", lambda s: s.asks and s.kind != "question"),
    (r"asks you something|Its agent has a question", lambda s: s.asks and s.kind == "question"),
    (r"an answer that can only|waits for an answer\.", lambda s: s.asks and s.kind == "another"),
    (r"asked for something", lambda s: s.untold),
    (r"waits for your reply|does not get on|get on without you", lambda s: (
        (s.there or "it reported" in s.news) and not s.busy)),
    (r"agent (is not in|of “.*” is not in)", lambda s: s.left),
    (r"[Nn]othing has happened (here|in it)|shows no progress|Nothing happens in|^still for",
     lambda s: s.silent),
    (r"at a usage limit", lambda s: s.silent and "limit" in s.ended),
    (r"in an error, and nothing has happened since", lambda s: s.silent and "error" in s.ended),
    (r"waits for documents", lambda s: s.idle and not s.silent and "waits for documents" in s.news),
    (r"can land", lambda s: "reviewed" in s.news and not s.busy and not s.behind),
    (r"can be inspected", lambda s: "ready" in s.news and not s.busy and not s.behind),
    (r"[Tt]ests fail", lambda s: "tests fail" in s.news and not s.busy and not s.behind),
    (r"check on the Mac failed", lambda s: "a failed check" in s.news),
    (r"older (on the Mac|of “.*”) is gone", lambda s: "a lost folder" in s.news),
    (r"documents it needed are free", lambda s: "free documents" in s.news and not s.busy),
    (r"checkpoint|Stopped by|cannot go on|for you to choose", lambda s: any(
        one.startswith("refused") for one in s.news)),
    (r"has landed|It landed", lambda s: "landed" in s.news),
)


def agree(state, a) -> None:
    where = (f"{state}\n CONV {a.talk.says} [{a.talk.short}, {a.talk.tone}] {a.talk.may}"
             f"\n TASK {a.task.says} [{a.task.tone}] {a.task.answer and a.task.answer.title}"
             f" / {a.task.step and a.task.step.title} {a.task.going}\n CARD "
             f"{[(c['kind'], c['says'], c['action'] and c['action']['words']) for c in a.cards]}"
             f"\n STOP {a.stop and (a.stop['kind'], a.stop['says'])} {a.sheet and a.sheet['means']}")
    beside, is_so = state["beside"], so(state)
    says = {"conversation": (a.talk.says, a.talk.may.why_not or ""),
            "task": (a.task.says, *a.task.going),
            "card": tuple(c["says"] for c in a.cards if c["says"] != "x"),
            "stop": (a.stop["says"], *a.sheet["means"]) if a.stop else ()}
    for name, texts in says.items():
        for text in texts:
            # "Waits for you to choose" is a task's own sentence, and no name of a list.
            assert not text or plain(text) and not old_words(
                [text.replace("waits for you to", "")]), f"{name}: {where}"
            for said_, holds in TRUE:
                assert not re.search(said_, text) or holds(is_so), f"{name}, {said_!r}: {where}"
    # Whether the user is called: the four say it alike.
    task, talk_ = a.task.tone != "plain", a.talk.tone != "plain"
    assert task == talk_, where
    # One opened by hand that nobody can tell of, and that wants nothing, calls nobody: it is
    # among the leftovers, where nothing is asked (ruling 47).
    if not beside.endswith("no screen"):    # its own feature has the card
        assert bool(a.cards) == task, where
    assert a.cards == [] or task, where
    if a.stop is not None:
        still = a.stop["says"].startswith(("still for", "idle for"))
        calls = a.stop["kind"] == "asks" or still or a.stop["kind"] == "stuck" and not is_so.paused
        assert calls == task, where
    # What one says can be done here no other sends elsewhere.
    if not (state["prompt"] != "nothing" and beside.startswith("a sign-off")):  # two things
        asks = [a.talk.says.partition(" It ")[0], a.task.says]
        waits = [text for text in asks if "until you" in text]
        assert len({"the Mac" in text for text in waits}) <= 1, where
    # What is asked is asked by all, and answered here only where that can be read.
    if is_so.asks:
        assert task and a.talk.short == "Your call", where
        # That no agent was found is no news once the program itself says that it asks.
        reached = state["off"] in ("on", "no agent there, long ago") or (
            state["off"] == "no agent there" and state["prompt"].endswith("says the program"))
        assert a.talk.may.answer == (state["prompt"] in HERE and reached), where
    if a.task.answer is not None and a.task.answer.action.opens == TALK:
        assert a.talk.may.answer if a.talk.asks else a.talk.may.write, where
        assert "on the Mac" not in a.talk.says.partition(" It ")[0], where
    # They never send the reader to each other in a circle.
    if a.talk.answer is not None and a.talk.answer.action.opens.to == "task":
        ways = [one for one in (a.task.answer, a.task.step) if one is not None]
        assert not (ways and ways[0].action.opens == TALK), where
    if a.talk.says.startswith("No calls") or a.task.says.startswith("No calls"):
        assert not task, where


DEFAULT = {"window": "open", "turn": "idle", "prompt": "nothing", "news": (), "off": "on",
           "beside": "nothing", "line": "followed"}
AXES = {"window": tuple(WINDOWS), "turn": tuple(TURNS), "prompt": tuple(PROMPTS),
        "news": ((), *((one,) for one in NEWS), *itertools.combinations(NEWS, 2)),
        "off": OFF, "beside": BESIDE, "line": tuple(LINES)}


def can_be(state) -> bool:
    news = set(state["news"])
    return not (
        {"refused", "refused, no ways"} <= news or len(news & {"reviewed", "ready", "landed"}) > 1
        # What waits on a prompt has no other turn, and a window that is gone has none.
        or state["prompt"] != "nothing" and state["turn"] != "idle"
        or state["window"] == "closed" and (state["turn"] != "idle" or state["prompt"] != "nothing")
        # A window that is open is not one the line lost.
        or state["window"] == "open" and state["line"] in (
            "reopens", "given up", "given up, can try", "paused and lost"))


def crossed(one, other):
    """Every value of two axes together, with each window, all else as it is by itself."""
    for window in WINDOWS:
        for left, right in itertools.product(AXES[one], AXES[other]):
            state = {**DEFAULT, "window": window, one: left, other: right}
            if can_be(state):
                yield state


def at_once(count: int):
    """States in which every axis moves at once: the same ones each time."""
    chance = random.Random(29)
    drawn = ({axis: chance.choice(values) for axis, values in AXES.items()} for _ in itertools.count())
    return itertools.islice(filter(can_be, drawn), count)


PAIRS = list(itertools.combinations([axis for axis in AXES if axis != "window"], 2))


#: How many there are, so that an axis that falls away is seen (DEC_ADR_045_I15B).
STATES = 8620


def test_no_state_is_left_out_unseen():
    assert sum(1 for one, other in PAIRS for _ in crossed(one, other)) == STATES


@pytest.mark.parametrize("one, other", PAIRS)
def test_the_four_call_together_and_none_denies_what_another_says(four, one, other):
    for state in crossed(one, other):
        agree(state, four.put(**state).answers())


def test_they_agree_where_everything_is_so_at_once(four):
    for state in at_once(1000):
        agree(state, four.put(**state).answers())


def test_the_prompt_is_looked_for_only_where_nothing_else_says_how_it_is(four, monkeypatch):
    """The reads are made for every screen, so they read a prompt where its record alone names
    it, and never where the program says itself how it stands."""
    looked, real = [], four.mac.talk.pending
    monkeypatch.setattr(four.mac.talk, "pending", lambda host: looked.append(host) or real(host))
    for prompt, times in (("nothing", 0), ("a permission given, says the program", 0),
                          ("something only the program knows", 0),
                          ("a permission that was given", 1), ("a permission", 1)):
        four.put(**{**DEFAULT, "prompt": prompt})
        looked.clear()
        four.mac.reader.read()
        assert len(looked) == times, prompt
