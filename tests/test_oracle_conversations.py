"""A conversation in the app (ADR-045 I15): its eight routes, over the web agent.

Two doors lead to one conversation, today's page and the app. So what
ADR-029 rules is asked of both here: each case is tapped through the one and
the other, and what was typed, what was written down and what became of it
must be the same. Beside that: the pieces a reader gets, each state a sending
can have, each way writing can be off, and every sentence the app shows.

Nothing real is read or typed into: the host is a recorder, the transcripts
are made up.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from urllib.parse import urlencode

import pytest
from app_words import in_the_source_of, old_words
from fresh_reader import FreshReader
from test_oracle_reads import BILLING, NOW, billing, entry, row, start, window
from test_oracle_talk import HUE, TOPPINGS, Asked, RecordedLook, World, _host, _iso
from test_oracle_talk_permission import LOCAL, Prompt
from test_oracle_talk_permission import Choice as PromptChoice

from invariant.oracle import conversations, talk, talkwords
from invariant.oracle.contract import sessions as contract
from invariant.oracle.conversations import ConversationPage
from invariant.oracle.dashboard import SOURCE_SCAN, Loaded
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.talk import RecordedReceipt, RecordedRules
from invariant.oracle.web import Request, WebApp

ADDRESS = "100.101.102.103"
ORIGIN = f"http://{ADDRESS}:7341"
HOST = "h-s1"
OF = f"{BILLING}|s1"
#: Of one the line follows.
CLOSED = "This conversation is closed. It reopens by itself."
UNTOLD = "It cannot be told whether this conversation is still open. Look on the Mac."
#: What each yes says of what it is about, since the line need not be all of it.
SHOWN = ("What is asked stands here as far as the Mac shows it: a long line may be cut, and of a file "
         "only its name stands here, not what is written into it.")
#: Why nothing can be written, for each reason ADR-029 has.
WHY_NOT = {
    talk.WHY_GONE: "Nothing can be sent to it any more.",
    talk.WHY_NO_TAB: "You can read here, but not write: Oracle does not reach the place where this "
                     "conversation is open. Write to the agent there.",
    talk.WHY_NO_CLAUDE: "You can read here, but not write: no agent would read it.",
    talk.WHY_UNREADABLE: "Oracle cannot read all of this conversation, so nothing is sent to it "
                         "from here. Write to the agent on the Mac.",
}


@dataclass(frozen=True)
class Said:
    """An entry as a host gives it since increment 15."""

    role: str
    text: str
    key: str
    at: float = NOW
    cut: bool = False
    open: bool = False


@dataclass(frozen=True)
class Talked:
    entries: tuple = ()
    unreadable: object = None
    before: str | None = None
    whole: bool = True


@dataclass(frozen=True)
class Broken:
    reason: str = "a shape"
    version: str | None = "9.9"


def said(*pairs, start=0, **more) -> Talked:
    return Talked(tuple(Said(role, text, f"k{n}") for n, (role, text)
                        in enumerate(pairs, start)), **more)


class Mac(World):
    """One Mac with one conversation, and both doors to it."""

    def __init__(self, tmp_path, waiting=None, turn="ended", **host):
        super().__init__(turn=turn, waiting=waiting, **host)
        self.record = {"turn": turn, "turn_since": "2026-11-20T10:00:00+00:00"}
        if waiting:
            self.record["waiting"] = {"kind": waiting, "since": "2026-11-20T10:01:00+00:00"}
        self.row = row(hosts=[_host(turn=turn, waiting=waiting, host=HOST, **host)])
        self.rows = [self.row]
        self.fails = False
        self.book: list = []
        self.about = {}
        self.sender = self.talker(rules_book=self.book.append)
        self.store = DeviceStore(tmp_path / "home", clock=lambda: self.wall)
        self.token = self.pair("phone")
        machine = billing([entry("Q1", session="s1", state="started")], [start()], self.rows)
        self.machine = machine.document
        reader = replace_document(machine, self.document, lambda: self.wall)
        self.reads = reader.read
        page = ConversationPage(self.document, reader.read, self.talk, self.sender,
                                about=lambda window, about: self.about.get((about.rule, about.way)))
        self.app = WebApp(self.store, lambda: Loaded(self.document(), SOURCE_SCAN, 60.0),
                          [ADDRESS], clock=lambda: self.wall, talk=self.talk, sender=self.sender,
                          groups=(page.routes(),))

    def talker(self, **more):
        made = super().talker(**more)
        made.fresh = self.document
        made.attention = lambda project, host: dict(self.record)
        return made

    def document(self):
        if self.fails:
            raise OSError("down")
        return {**self.machine, "projects": [{**self.machine["projects"][0], "rows": self.rows}]}

    def pair(self, name):
        return self.store.redeem(self.store.issue(name, ttl=300).code)[1]

    # -- the app's door ------------------------------------------------------------

    def ask(self, method, path, body=None, origin=ORIGIN, token=None):
        headers = {"host": f"{ADDRESS}:7341", "cookie": f"{COOKIE_NAME}={token or self.token}",
                   "content-type": "application/json"}
        if method == "POST" and origin:
            headers["origin"] = origin
        return self.app.handle(Request(method, path, headers,
                                       json.dumps(body, ensure_ascii=False).encode() if body is not None else b""))

    def get(self, route="", **query):
        response = self.ask("GET", f"/api/v1/conversation{route}?{urlencode({'of': OF, **query})}")
        found = json.loads(response.body)
        return response.status, found.get("data", found.get("error"))

    def read(self, **query):
        status, data = self.get(**query)
        assert status == 200, data
        return data

    def post(self, route, **body):
        response = self.ask("POST", f"/api/v1/conversation/{route}", body)
        found = json.loads(response.body)
        return response.status, found.get("data", found.get("error"))

    def send(self, text="Go on", **more):
        return self.post("send", of=OF, turn=self.read()["turn"], text=text,
                         **{"about": None, **more})

    def last(self):
        return self.read()["sends"][-1]

    def goes(self, seconds=5.0):
        self.sleep(seconds)
        self.sender.tick()

    # -- today's page ---------------------------------------------------------------

    def old(self):
        return json.loads(self.ask("GET", f"/api/session?{urlencode({'row': OF})}").body)


def replace_document(machine, document, clock) -> FreshReader:
    """The machine's reader over rows that a test may still change."""
    return FreshReader(document, lambda _: machine.chains, ended=lambda _: {}, clock=clock,
                  titles=lambda _: {"BUG_1": "Import the invoices"})


@pytest.fixture
def mac(tmp_path):
    return Mac(tmp_path)


@pytest.fixture
def make(tmp_path):
    """Several Macs in one test, each with a home of its own."""
    made = []

    def one(**host):
        made.append(Mac(tmp_path / str(len(made)), **host))
        return made[-1]

    return one


def asking(mac, asked=None):
    mac.talk.questions[HOST] = asked or Asked("q1", (HUE,))
    return mac


def prompting(mac, prompt=None):
    mac.talk.permissions[HOST] = prompt or replace(_NEUTRAL)
    return mac


@dataclass(frozen=True)
class Wanting(Prompt):
    """A permission prompt as a host gives it since increment 15."""

    wants: str = "use the terminal"


_NEUTRAL = Wanting(asks="npm install date-tools")


# -- reading ---------------------------------------------------------------------------


class TestAConversation:
    def test_it_is_what_was_said_with_whose_it_is(self, mac):
        mac.talk.conversations[HOST] = said(("user", "Yes, the dates first."),
                                            ("assistant", "The dates are **right** now."))
        found = mac.read()
        assert (found["of"], found["task"], found["project"], found["name"], found["title"]) == (
            OF, f"{BILLING}|stop:session:s1", BILLING, "Billing", "Round the sums")
        assert [(t["by"], t["text"]) for t in found["turns"]] == [
            ("you", "Yes, the dates first."), ("agent", "The dates are **right** now.")]
        assert found["joins"] is found["earlier"] is found["unread"] is found["asks"] is None
        assert found["turn"] and found["boot"] == mac.sender.boot and found["sends"] == []

    def test_steps_next_to_each_other_are_one_turn_with_a_line_each(self, mac):
        mac.talk.conversations[HOST] = said(("tool", "Ran ls"), ("tool", "Read a.py"),
                                            ("assistant", "Done"), ("tool", "Ran npm test"))
        turns = mac.read()["turns"]
        assert [(t["by"], t["text"], t["steps"]) for t in turns] == [
            ("steps", "2 steps on the Mac", ["Ran ls", "Read a.py"]), ("agent", "Done", []),
            ("steps", "1 step on the Mac", ["Ran npm test"])]

    @pytest.mark.parametrize("host, open_, going", [
        ({"turn": "running"}, True, True), ({"turn": "running"}, False, False),
        ({"turn": "ended"}, True, False), ({"turn": "running", "waiting": "permission"}, True, False)])
    def test_a_step_is_under_way_only_while_it_is(self, make, host, open_, going):
        mac = make(**host)
        if "waiting" in host:       # one nobody finds any more was answered, and it goes on
            prompting(mac)
        mac.talk.conversations[HOST] = Talked((Said("tool", "Ran ls", "k0"),
                                               Said("tool", "Ran npm test", "k1", open=open_)))
        (turn,) = mac.read()["turns"]
        assert turn["going"] is going
        assert turn["text"] == "2 steps on the Mac" + (", one is under way now" if going else "")

    def test_one_no_task_belongs_to_is_read_too(self, mac):
        other = window("h-9")
        other["hosts"][0] |= {"launched_name": "look-at-the-slow-report", "tty": "ttys009"}
        mac.rows.append(other)
        mac.talk.conversations["h-9"] = said(("user", "Look"))
        found = mac.read(of=f"{BILLING}|host:h-9")
        assert found["task"] is None and found["title"] == "Look at the slow report"
        assert found["turns"][0]["text"] == "Look"

    def test_it_says_so_where_a_shape_stops_the_reading(self, mac):
        mac.talk.conversations[HOST] = said(("assistant", "newest"), unreadable=Broken())
        found = mac.read()
        assert found["turns"][0]["text"] == "newest"
        assert found["unread"] == "What is further back cannot be read here. Use the Mac."
        assert found["may"]["write"] is False
        assert found["may"]["why_not"] == (
            "Oracle cannot read all of this conversation, so nothing is sent to it from here. Write "
            "to the agent on the Mac.")

    def test_a_read_that_raises_shows_nothing_and_no_error(self, mac):
        mac.talk.conversations = None
        found = mac.read()
        assert found["turns"] == [] and found["unread"] and not found["may"]["write"]

    def test_a_look_takes_the_scan_that_was_made_and_what_is_sent_one_of_its_own(self, mac):
        """DEC_ADR_050_D4: a permission is asked about in the machine as it is now, too."""
        scans, looks = [], []
        page = ConversationPage(lambda: scans.append(1) or mac.document(), mac.reads, mac.talk, mac.sender,
                                last=lambda: looks.append(1) or mac.document())
        mac.app = WebApp(mac.store, lambda: None, [ADDRESS], clock=lambda: mac.wall, talk=mac.talk,
                         sender=mac.sender, groups=(page.routes(),))
        assert mac.get()[0] == 200 and mac.get("/earlier", before="k0")[0] in (200, 409)
        assert (scans, len(looks)) == ([], 2)
        mac.get("/choice", choice="1")
        assert len(scans) == 1

    def test_a_key_nobody_has(self, mac):
        assert mac.get(of="nobody") == (404, "This conversation is not here any more.")
        assert mac.get("/earlier", of="", before="k")[0] == 404

    def test_a_mac_that_cannot_be_read(self, mac):
        mac.fails = True
        assert mac.get() == (503, "The Mac cannot be read now. Try again in a moment.")

    def test_who_is_not_paired_reads_nothing(self, mac):
        response = mac.ask("GET", f"/api/v1/conversation?{urlencode({'of': OF})}", token="x")
        assert response.status == 401 and mac.talk.asked == []

    def test_neither_a_browser_nor_the_mac_keeps_it_and_it_is_not_packed(self, mac):
        mac.talk.conversations[HOST] = said(*[("assistant", "word " * 900)] * 3)
        response = mac.app.handle(Request("GET", f"/api/v1/conversation?{urlencode({'of': OF})}", {
            "host": f"{ADDRESS}:7341", "cookie": f"{COOKIE_NAME}={mac.token}",
            "accept-encoding": "gzip"}))
        assert response.header("cache-control") == "no-store"
        assert response.header("content-encoding") is None
        kept = "".join(p.read_text("utf-8", "replace") for p in mac.store.home.rglob("*")
                       if p.is_file())
        assert "word word" not in kept


class TestInPieces:
    @staticmethod
    def _next(mac, found):
        return mac.read(after=found["turns"][-1]["key"], mark=found["mark"])

    def test_nothing_new_is_no_turn(self, mac):
        mac.talk.conversations[HOST] = said(("user", "a"), ("assistant", "b"))
        first = mac.read()
        again = self._next(mac, first)
        assert again["turns"] == [] and again["joins"] == "k1" and again["mark"] == first["mark"]
        assert again["turn"] != first["turn"]

    def test_what_is_new_comes_with_the_last_one_again(self, mac):
        pairs = [("user", "a"), ("tool", "Ran ls")]
        mac.talk.conversations[HOST] = said(*pairs)
        first = mac.read()
        mac.talk.conversations[HOST] = said(*pairs, ("tool", "Ran npm test"), ("assistant", "b"))
        later = self._next(mac, first)
        assert later["joins"] == "k1"
        assert [(t["key"], t["text"]) for t in later["turns"]] == [("k1", "2 steps on the Mac"),
                                                                   ("k3", "b")]

    def test_a_place_that_is_out_of_reach_starts_over(self, mac):
        mac.talk.conversations[HOST] = said(*[("assistant", f"n{n}") for n in range(40)])
        first = mac.read()
        mac.talk.conversations[HOST] = said(*[("assistant", f"n{n}") for n in range(100)])
        later = self._next(mac, first)
        assert later["joins"] is None and len(later["turns"]) == 40

    @pytest.mark.parametrize("query", [
        {"after": "k1"}, {"after": "k0", "mark": "x~k1"}, {"after": "k1", "mark": "x"},
        {"mark": "x~k1"}, {"after": "nobody", "mark": "x~nobody"}])
    def test_a_place_that_was_not_this_readers_starts_over(self, mac, query):
        mac.talk.conversations[HOST] = said(("user", "a"), ("assistant", "b"))
        found = mac.read(**query)
        assert found["joins"] is None and len(found["turns"]) == 2

    def test_a_long_run_of_steps_goes_on_though_its_beginning_is_out_of_reach(self, mac):
        def steps(first, last):
            return Talked(tuple(Said("tool", f"Ran {n}", f"k{n}") for n in range(first, last)),
                          before=f"k{first}", whole=False)

        mac.talk.conversations[HOST] = steps(0, 60)
        first = mac.read()
        assert first["turns"][0]["text"] == "At least 60 steps on the Mac"
        mac.talk.conversations[HOST] = steps(5, 70)
        later = self._next(mac, first)
        assert later["joins"] == "k0" and len(later["turns"][0]["steps"]) == 65

    def test_a_host_without_keys_is_read_as_one_piece(self, mac):
        mac.talk.conversations[HOST] = Talked((Said("user", "a", ""),))
        found = mac.read(after="", mark="x~")
        assert found["joins"] is None and found["earlier"] is None and len(found["turns"]) == 1

    def test_an_answer_has_a_size_and_what_is_left_out_is_further_back(self, mac):
        mac.talk.conversations[HOST] = said(*[("assistant", "ä" * 9000)] * 20)
        found = mac.read()
        assert 1 < len(found["turns"]) < 20 and found["earlier"] == found["turns"][0]["key"]
        assert len(json.dumps(found)) < 512 << 10


class TestFurtherBack:
    def test_it_is_read_from_the_first_turn_there_is(self, mac):
        mac.talk.conversations[HOST] = said(*[("assistant", "n")] * 41)
        found = mac.read()
        assert found["earlier"] == "k1"
        mac.talk.older[(HOST, "k1")] = said(("user", "older"), before="deeper", whole=False)
        assert mac.get("/earlier", before="k1") == (200, {
            "turns": [{"key": "k0", "by": "you", "text": "older", "at": NOW, "cut": False,
                       "steps": [], "going": False}], "earlier": "deeper", "unread": None})

    def test_where_the_host_ended_goes_on_from_its_own_place(self, mac):
        mac.talk.conversations[HOST] = said(("user", "a"), before="place", whole=False)
        assert mac.read()["earlier"] == "place"

    @pytest.mark.parametrize("found", [said(("user", "x"), unreadable=Broken()),
                                       said(whole=False)])
    def test_it_says_where_it_ends_too_soon(self, mac, found):
        mac.talk.older[(HOST, "k")] = found
        status, data = mac.get("/earlier", before="k")
        assert status == 200 and data["earlier"] is None and data["unread"] == talkwords.UNREAD

    def test_the_beginning_is_no_such_end(self, mac):
        mac.talk.older[(HOST, "k")] = said(("user", "x"))
        assert mac.get("/earlier", before="k")[1]["unread"] is None

    def test_a_read_that_raises_ends_it(self, mac):
        mac.talk.older = None
        assert mac.get("/earlier", before="k")[1] == {"turns": [], "earlier": None,
                                                      "unread": talkwords.UNREAD}

    def test_a_place_that_is_gone_and_a_conversation_that_closed(self, mac):
        assert mac.get("/earlier", before="k") == (409, talkwords.MOVED)
        mac.row["hosts"][0]["alive"] = False
        assert mac.get("/earlier", before="k") == (409, "This conversation is closed.")
        mac.row["hosts"][0]["alive"] = None
        assert mac.get("/earlier", before="k") == (409, UNTOLD)

    def test_a_role_nobody_knows_ends_it(self, mac):
        mac.talk.conversations[HOST] = said(("user", "a"), ("oracle", "b"), ("assistant", "c"))
        found = mac.read()
        assert [t["text"] for t in found["turns"]] == ["c"] and found["unread"]


# -- what may be done ------------------------------------------------------------------------


class TestWhatMayBeDone:
    def test_an_agent_that_waits_for_a_reply(self, mac):
        mac.talk.listed = (("/clear", "Start the conversation anew"),)
        found = mac.read()
        assert (found["says"], found["short"], found["tone"]) == (
            "No calls for you here. The agent has ended its turn and goes on when you write to it.",
            "Idle", "plain")
        assert found["may"] == {"write": True, "stop": False, "answer": False, "why_not": None,
                                "hint": "Message the agent"}
        assert found["commands"] == [{"command": "/clear", "does": "Start the conversation anew"}]

    def test_one_that_is_busy(self, make):
        found = make(turn="running").read()
        assert (found["says"], found["short"], found["tone"]) == (
            ("No calls for you here. The agent is under way; what you write is sent when it is "
             "done with this turn."), "Under way", "plain")
        assert found["may"]["stop"] and found["may"]["write"]
        assert found["may"]["hint"] == "Message the agent, for when it is done"

    @pytest.mark.parametrize("why, change", [
        (talk.WHY_GONE, lambda mac: mac.row["hosts"][0].update(alive=False)),
        (talk.WHY_NO_TAB, lambda mac: mac.row["hosts"][0].update(tty=None)),
        (talk.WHY_NO_CLAUDE, lambda mac: mac.sender._mark(
            talk.fingerprint(mac.row), talk.WHY_NO_CLAUDE)),
        (talk.WHY_UNREADABLE, lambda mac: mac.sender._mark(
            talk.fingerprint(mac.row), talk.WHY_UNREADABLE)),
    ])
    def test_each_way_writing_is_off_is_said_and_the_same_at_both_doors(self, mac, why, change):
        change(mac)
        mac.talk.listed = (("/clear", "x"),)
        found = mac.read()
        assert found["may"]["write"] is mac.old()["offered"]["send"] is False
        assert mac.old()["offered"]["why"] == why
        assert found["may"]["why_not"] == WHY_NOT[why] and found["commands"] == []
        assert found["turn"] is None

    def test_a_closed_one_shows_nothing_of_what_was_said(self, mac):
        mac.talk.conversations[HOST] = said(("user", "secret"))
        mac.row["hosts"][0]["alive"] = False
        found = mac.read()
        assert found["turns"] == [] and found["says"] == CLOSED
        assert mac.talk.asked == []

    def test_a_question(self, make):
        found = asking(make(turn="running", waiting="question"),
                       Asked("q1", (HUE, TOPPINGS))).read()
        assert found["says"].startswith("The agent waits for your answer.")
        assert found["may"]["answer"] and found["may"]["why_not"] is None
        asks = found["asks"]
        assert (asks["kind"], asks["says"], asks["line"], asks["choices"]) == (
            "question", "The agent asks you 2 questions", None, [])
        assert asks["questions"][0] == {
            "text": "Pick one hue", "header": "Hue", "many": False, "other": True,
            "choices": [{"number": 1, "says": "Crimson", "more": "red"},
                        {"number": 2, "says": "Teal", "more": None},
                        {"number": 3, "says": "Amber", "more": None}]}
        assert asks["questions"][1]["many"] is True

    def test_a_permission(self, make):
        found = prompting(make(turn="running", waiting="permission")).read()
        assert found["says"].startswith("The agent waits for your yes or no.")
        asks = found["asks"]
        assert (asks["kind"], asks["says"], asks["line"]) == (
            "permission", "The agent asks to use the terminal", "npm install date-tools")
        assert asks["short"] == "Your call: it asks to use the terminal"
        assert [(c["number"], c["says"], c["more"]) for c in asks["choices"]] == [
            (1, "Yes, this once", None),
            (2, "Yes, and do not ask again for this", "It adds the rule “python3 *”."),
            (3, "Yes, until this conversation closes",
             "In its own words: “Yes, and switch to auto mode”."),
            (4, "No", None)]

    def test_a_prompt_of_a_host_that_names_no_want(self, make):
        found = prompting(make(turn="running", waiting="permission"), Prompt()).read()
        assert (found["asks"]["says"], found["asks"]["short"]) == (
            "The agent asks for your permission", "Your call: it asks for your permission")

    @pytest.mark.parametrize("waiting", ["question", "permission"])
    def test_what_it_asks_and_nobody_can_read(self, make, waiting):
        mac = make(turn="running", waiting=waiting)
        mac.talk.questions[HOST] = Broken()
        found = mac.read()
        assert found["asks"] is None and not found["may"]["answer"]
        assert found["may"]["why_not"] == "What it asks cannot be read here. Answer it on the Mac."

    def test_a_prompt_only_the_programs_own_status_knows_of(self, make):
        found = make(turn="running", status="waiting").read()
        assert found["says"] == ("The agent waits for an answer. Give it on the Mac: nothing more "
                                 "happens here until you do.")
        assert found["may"]["why_not"] == talkwords.NO_QUESTION


# -- one use case, two doors --------------------------------------------------------------


def _hooked(mac, kind="message", text=None):
    """The program's own hook answers whatever is typed next."""
    real = mac.talk.deliver

    def deliver(host, typed):
        code = real(host, typed)
        mac.record["received"] = {"kind": kind, "hash": talk.text_hash((text or typed).strip()),
                                  "at": _iso(mac.wall)}
        return code

    mac.talk.deliver = deliver


def _message(text="Go on"):
    return ("send", {"text": text, "about": None}, {"kind": "message", "text": text})


STOP = ("stop", {}, {"kind": "interrupt"})


def _answers(*new):
    return ("answer", {"answers": [{"choices": [n + 1 for n in c], "other": o} for c, o in new]},
            {"kind": "question", "answers": [{"choices": list(c), "other": o} for c, o in new]})


def _yes(number):
    return ("choice", {"choice": number + 1}, {"kind": "permission", "choice": number})


#: Each case: how the Mac stands, what is done to it before the tap, what is
#: tapped, what happens between the tap and its going out, and how it ends.
CASES = {
    "delivered": ({}, _hooked, _message(), None, ("delivered", None)),
    "a command": ({}, lambda m: m.talk.receipts.append(RecordedReceipt(
        talk.text_hash("/clear"), NOW * 9)), _message("/clear"), None, ("delivered", None)),
    "no receipt": ({}, None, _message(), None, ("not_confirmed", "no_receipt")),
    "another receipt": ({}, lambda m: _hooked(m, text="else"), _message(), None,
                        ("not_confirmed", "other_hash")),
    "queued": ({"turn": "running"}, None, _message(), None, ("queued", None)),
    "someone types": ({}, lambda m: setattr(m.talk, "looks", [
        RecordedLook(f"d{n}", empty=False) for n in range(400)]), _message(), None,
        ("refused", "typing")),
    "no agent there": ({}, lambda m: setattr(m.talk, "looks", [RecordedLook(
        None, None, "no_claude")]), _message(), None, ("refused", "no_claude")),
    "not let": ({}, lambda m: setattr(m.talk, "code", "not_allowed"), _message(), None,
                ("refused", "not_allowed")),
    "closed meanwhile": ({}, None, _message(), lambda m: m.row["hosts"][0].update(alive=False),
                         ("refused", "gone")),
    "another program": ({}, None, _message(), lambda m: m.row["hosts"][0].update(pid=9),
                        ("refused", "changed")),
    "another turn": ({}, None, _message(), lambda m: m.row["hosts"][0]["attention"].update(
        turn_since="2026-11-20T10:30:00+00:00"), ("refused", "changed")),
    "a menu": ({}, lambda m: setattr(m.talk, "refusal", "menu_command"), _message("/config"), None,
               (409, "menu_command")),
    "a mode": ({}, lambda m: setattr(m.talk, "refusal", "input_mode"), _message("!ls"), None,
               (409, "input_mode")),
    "empty": ({}, None, _message("  "), None, (400, "empty")),
    "too long": ({}, None, _message("x" * 8001), None, (400, "long")),
    "a key in it": ({}, None, _message("a\x1bb"), None, (400, "control")),
    "no record": ({}, lambda m: setattr(m, "audit_fails", True), _message(), None, (503, "audit")),
    "stop": ({"turn": "running"}, lambda m: m.talk.receipts.append(RecordedReceipt(
        talk.text_hash("interrupt"), NOW * 9)), STOP, None, ("delivered", None)),
    "stop too late": ({"turn": "running"}, None, STOP, lambda m: m.row["hosts"][0][
        "attention"].update(turn="ended"), ("refused", "ended")),
    "answer": ({"turn": "running", "waiting": "question"}, asking, _answers(((1,), None)), None,
               ("not_confirmed", "no_receipt")),
    "own words": ({"turn": "running", "waiting": "question"}, asking, _answers(((), "Plum")), None,
                  ("not_confirmed", "no_receipt")),
    "two for one": ({"turn": "running", "waiting": "question"}, asking, _answers(((0, 1), None)),
                    None, (400, "answer")),
    "answered at the Mac": ({"turn": "running", "waiting": "question"}, asking,
                            _answers(((1,), None)), lambda m: m.talk.questions.clear(),
                            ("refused", "answered")),
    "yes": ({"turn": "running", "waiting": "permission"}, prompting, _yes(0), None,
            ("not_confirmed", "no_receipt")),
    "always": ({"turn": "running", "waiting": "permission"}, lambda m: (
        prompting(m), m.talk.receipts.append(RecordedReceipt(
            talk.text_hash(json.dumps(["toolu_b1", "allow"])), NOW * 9)),
        m.talk.rule_sets.extend([RecordedRules(), RecordedRules(((LOCAL, "Bash(npm *)"),))])),
        _yes(1), None, ("delivered", None)),
    "always unread": ({"turn": "running", "waiting": "permission"}, lambda m: (
        prompting(m), m.talk.rule_sets.append(Broken())), _yes(1), None, ("refused", "settings")),
    "another prompt": ({"turn": "running", "waiting": "permission"}, prompting, _yes(3),
                       lambda m: prompting(m, Wanting(id="other")), ("refused", "prompt")),
}


def _through(mac, door, case):
    """One case through one door: what was answered, typed, written and booked."""
    _, before, (route, new, old), between, _ = case
    if before is not None:
        before(mac)
    if door == "app":
        turn = (mac.read(of=OF)["turn"] if route != "choice"
                else mac.get("/choice", choice=new["choice"])[1]["turn"])
        status, reply = mac.post(route, of=OF, turn=turn, **new)
        taken = status == 200
    else:
        nonce = (mac.old()["nonce"] if route != "choice" else json.loads(mac.ask(
            "GET", f"/api/talk/confirm?{urlencode({'row': OF, 'choice': old['choice']})}"
        ).body)["nonce"])
        response = mac.ask("POST", "/api/talk", {"row": OF, "nonce": nonce, **old})
        status, reply = response.status, json.loads(response.body)
        taken = status == 202
    if taken and between is not None:
        between(mac)
    if taken:
        mac.goes()
    held = [s for s in mac.sender.sends(mac.store.devices()[0].id, OF)]
    lines = [{k: v for k, v in line.items() if k not in ("send", "device")} for line in mac.lines]
    end = (held[0]["state"], held[0]["reason"]) if taken else (status, None)
    return end, reply, (mac.talk.typed, mac.talk.keys, mac.talk.answered, mac.talk.chose, lines,
                        [{**b, "device": ""} for b in mac.book], mac.alerts and len(mac.alerts))


class TestTwoDoors:
    @pytest.mark.parametrize("name", CASES)
    def test_the_app_and_todays_page_do_the_same(self, make, name):
        case = CASES[name]
        ends = case[4]
        new, reply, did = _through(make(**case[0]), "app", case)
        old, before, was = _through(make(**case[0]), "today", case)
        assert did == was
        assert new[0] == old[0] == ends[0]
        if isinstance(ends[0], int):
            assert before["reason"] == ends[1]
            assert reply == talkwords.refused(ends[1])
        else:
            assert new[1] == old[1] == ends[1]

    @pytest.mark.parametrize("host, prepare", [
        ({}, None), ({"turn": "running"}, None), ({"tty": None}, None), ({"alive": False}, None),
        ({"turn": "running", "waiting": "question"}, asking),
        ({"turn": "running", "waiting": "permission"}, prompting),
        ({"turn": "running", "waiting": "question"}, None),
        ({}, lambda m: m.talk.conversations.update({HOST: said(("user", "x"),
                                                               unreadable=Broken())})),
        ({}, lambda m: m.talk.conversations.update({HOST: said(
            *[("user", "a"), ("tool", "Ran ls"), ("assistant", "b" * 30_000)] * 20)})),
    ])
    def test_they_show_and_allow_the_same(self, make, host, prepare):
        mac = make(**host)
        if prepare is not None:
            prepare(mac)
        new, old = mac.read(), mac.old()
        may = old["offered"]
        assert (new["may"]["write"], new["may"]["stop"], new["may"]["answer"]) == (
            may["send"], may["interrupt"], may["answer"])
        said_new = [text for t in new["turns"]
                    for text in (t["steps"] if t["by"] == "steps" else [t["text"]])]
        # The app's answer is a little smaller, and may take a run of steps whole.
        assert [t["text"] for t in old["turns"]][-len(said_new):] == said_new[-len(old["turns"]):]
        assert (new["turn"] is None) == (old["nonce"] is None)
        assert (new["asks"] is None) == (not old["pending"] or old["pending"]["unreadable"])


# -- sending ----------------------------------------------------------------------------------


class TestSending:
    def test_a_message_is_held_and_can_be_undone_until_then(self, mac):
        status, sent = mac.send("Yes, the dates first.")
        assert status == 200
        assert (sent["kind"], sent["state"], sent["says"], sent["tone"], sent["back"]) == (
            "message", "held", "Sending", "plain", "Undo")
        assert (sent["of"], sent["text"]) == (OF, "Yes, the dates first.")
        assert sent["until"] == mac.wall + 5.0 and sent["again"] is False
        assert "dates" not in json.dumps(mac.last()) and "dates" not in repr(mac.lines)
        assert mac.post("undo", id=sent["id"]) == (200, {
            **sent, "state": "cancelled", "says": "Taken back. Nothing was sent.", "until": None,
            "back": None, "text": None})
        mac.goes()
        assert mac.talk.typed == [] and mac.read()["sends"] == []

    def test_one_that_waits_for_the_agent_can_be_taken_back(self, make):
        mac = make(turn="running")
        _, sent = mac.send()
        mac.goes()
        waits = mac.last()
        assert (waits["state"], waits["says"], waits["back"], waits["until"]) == (
            "queued", "It is sent when the agent is done", "Take it back", None)
        assert mac.post("undo", id=sent["id"])[0] == 200
        mac.record["turn"] = "ended"
        mac.goes()
        assert mac.talk.typed == []

    def test_what_is_on_its_way_or_another_devices_is_not_taken_back(self, mac):
        _, sent = mac.send()
        other = mac.pair("tablet")
        response = mac.ask("POST", "/api/v1/conversation/undo", {"id": sent["id"]}, token=other)
        assert (response.status, json.loads(response.body)["error"]) == (
            404, "This is not here any more.")
        mac.goes()
        assert mac.post("undo", id=sent["id"]) == (
            409, "It is on its way already and cannot be taken back.")

    def test_a_turn_is_good_for_one_sending_of_this_device_and_conversation(self, mac):
        turn = mac.read()["turn"]
        body = {"of": OF, "turn": turn, "text": "x", "about": None}
        assert mac.post("send", **body)[0] == 200
        for wrong in (body, {**body, "of": f"{BILLING}|s2"}, {**body, "turn": ""}):
            assert mac.post("send", **wrong) == (403, talkwords.refused("nonce"))
        assert len(mac.lines) == 1
        assert "already" in talkwords.refused("nonce") and "once more" not in talkwords.refused(
            "nonce")

    def test_a_turn_is_two_minutes_long_and_a_later_read_ends_it(self, mac):
        old, new = mac.read()["turn"], mac.read()["turn"]
        send = {"of": OF, "text": "x", "about": None}
        assert mac.post("send", turn=old, **send)[0] == 403
        mac.sleep(121)
        assert mac.post("send", turn=new, **send)[0] == 403

    @pytest.mark.parametrize("body", [
        {}, {"of": OF, "turn": "t"}, {"of": OF, "turn": "t", "text": 1, "about": None},
        {"of": OF, "turn": "t", "text": "x", "about": {"rule": "r", "way": None, "note": None}},
        {"of": OF, "turn": "t", "text": "x", "about": {"rule": None, "way": None, "note": None}}])
    def test_what_is_no_message_is_not_read(self, mac, body):
        assert mac.post("send", **body)[0] == 400

    def test_only_the_apps_own_page_sends_and_no_more_than_fits(self, mac):
        body = {"of": OF, "turn": mac.read()["turn"], "text": "x", "about": None}
        assert mac.ask("POST", "/api/v1/conversation/send", body,
                       origin="http://elsewhere").status == 403
        assert mac.ask("POST", "/api/v1/conversation/send",
                       {**body, "text": "x" * (33 << 10)}).status == 413
        assert mac.post("send", **{**body, "text": "ü" * 8000})[0] == 200

    def test_what_closed_while_it_was_held_says_so(self, mac):
        mac.send()
        mac.row["hosts"][0]["alive"] = False
        mac.goes()
        found = mac.read()
        assert found["says"] == CLOSED
        (sent,) = found["sends"]
        assert (sent["says"], sent["tone"], sent["again"]) == (
            "Not sent: the Mac does not find the conversation open any more.", "bad", False)
        mac.rows.clear()
        assert mac.get() == (404, 
            f"{talkwords.GONE} What was still on its way from here did not reach it.")

    def test_what_was_refused_for_now_may_be_sent_again(self, mac):
        mac.talk.code = "not_allowed"
        mac.send()
        mac.goes()
        assert mac.last()["again"] is True

    def test_what_may_have_arrived_is_never_offered_again(self, mac):
        mac.send()
        mac.goes()
        sent = mac.last()
        assert (sent["says"], sent["tone"], sent["again"]) == (
            "Not confirmed. Look at it on the Mac.", "bad", False)
        assert len(mac.alerts) == 1

    def test_a_stop_that_arrived_says_what_the_agent_does(self, make):
        mac = make(turn="running")
        mac.talk.receipts.append(RecordedReceipt(talk.text_hash("interrupt"), mac.wall * 9))
        assert mac.post("stop", of=OF, turn=mac.read()["turn"])[1]["back"] == "Undo"
        mac.goes()
        # What waits behind it may start the agent again, so it never says that it waits.
        assert mac.last()["says"] == "Delivered. The agent has stopped what it was doing."


def _seen_while(mac, method):
    """What the app reads of the sending while the host is at ``method``."""
    seen, real = [], getattr(mac.talk, method)

    def reading(*given):
        seen.append(mac.last())
        return real(*given)

    setattr(mac.talk, method, reading)
    return seen


def _held(mac):
    return mac.send()[1]


def _due(mac):
    seen = _seen_while(mac, "deliver")
    mac.send()
    mac.goes()
    return seen[0]


def _typed(mac):
    seen = []
    real = mac.sender.attention

    def attention(project, host):
        if mac.talk.typed and not seen:
            seen.append(mac.last())
        return real(project, host)

    mac.sender.attention = attention
    mac.send()
    mac.goes()
    return seen[0]


def _delivered(mac):
    _hooked(mac)
    mac.send()
    mac.goes()
    return mac.last()


def _unsure(mac):
    mac.send()
    mac.goes()
    return mac.last()


def _refused(mac):
    mac.talk.code = "not_allowed"
    return _unsure(mac)


def _cancelled(mac):
    return mac.post("undo", id=mac.send()[1]["id"])[1]


def _queued(mac):
    mac.row["hosts"][0]["attention"]["turn"] = mac.record["turn"] = "running"
    return _unsure(mac)


def _dropped(mac):
    _queued(mac)
    for _ in range(talk.RING_PER_HOST):
        mac.send()
        mac.goes()
    return mac.read()["sends"][0]


#: Each state a sending can have (``contract.State``), as a Mac comes to it, and what is said.
BECAME = {
    "held": (_held, "Sending", "plain", "Undo", False),
    "due": (_due, "Sending", "plain", None, False),
    "queued": (_queued, "It is sent when the agent is done", "plain", "Take it back", False),
    "typed": (_typed, "Sent, checking that it arrived", "plain", None, False),
    "delivered": (_delivered, "Delivered", "plain", None, False),
    "not_confirmed": (_unsure, "Not confirmed. Look at it on the Mac.", "bad", None, False),
    "refused": (_refused, "Not sent: the Mac did not let Oracle type.", "bad", None, True),
    "cancelled": (_cancelled, "Taken back. Nothing was sent.", "plain", None, False),
    "dropped": (_dropped, "Not sent: too many messages were waiting.", "bad", None, True),
}


class TestAdr029sAcceptance:
    """The seven points IDEA_060 was accepted by, over the app's routes. What each names
    that only a phone or a real program can show is in DEC_ADR_045_I15B."""

    def test_every_state_a_sending_can_have_is_here(self):
        assert set(BECAME) == set(contract.State.__args__)

    @pytest.mark.parametrize("state", BECAME)
    def test_each_state_of_a_sending_is_said(self, mac, state):
        comes, says, tone, back, again = BECAME[state]
        sent = comes(mac)
        assert (sent["state"], sent["says"], sent["tone"], sent["back"], sent["again"]) == (
            state, says, tone, back, again)
        assert (sent["until"] is None) == (back != "Undo")

    def test_each_reason_writing_can_be_off_for_has_its_sentence(self):
        """Reached one by one in :class:`TestWhatMayBeDone`; the last is of a page that only
        reads, which this one is not."""
        off = {value for name, value in vars(talk).items() if name in (
            "WHY_GONE", "WHY_NO_TAB", "WHY_NO_CLAUDE", "WHY_UNREADABLE")}
        assert off == set(WHY_NOT) and off | {talk.WHY_READING_ONLY} == set(talkwords.WHY_NOT)

    def test_text_that_holds_markup_is_handed_over_as_it_was_written(self, mac):
        text = "<script>alert(1)</script> **bold** &amp;"
        mac.talk.conversations[HOST] = said(("user", text), ("assistant", text))
        assert [turn["text"] for turn in mac.read()["turns"]] == [text, text]

    def test_a_message_lands_once_and_what_waits_goes_when_the_turn_is_over(self, mac):
        assert _queued(mac)["state"] == "queued" and mac.talk.typed == []
        mac.row["hosts"][0]["attention"].update(turn="ended",
                                                turn_since="2026-11-20T10:30:00+00:00")
        mac.record.update(turn="ended", turn_since="2026-11-20T10:30:00+00:00")
        _hooked(mac)
        for _ in range(4):
            mac.goes()
        assert mac.talk.typed == [(HOST, "ttys004", "Go on")]
        assert mac.last()["state"] == "delivered"

    @pytest.mark.parametrize("change, says", [
        (lambda m: setattr(m.talk, "looks", [RecordedLook(None, None, "no_claude")]),
         "Not sent: the agent is not in this conversation any more."),
        (lambda m: m.row["hosts"][0].update(alive=False),
         "Not sent: the Mac does not find the conversation open any more.")])
    def test_nothing_is_typed_where_no_agent_would_read_it(self, mac, change, says):
        mac.send()
        change(mac)
        mac.goes()
        assert mac.last()["says"] == says and mac.talk.typed == []

    def test_an_answer_nobody_waits_for_any_more_is_not_given(self, make):
        mac = asking(make(turn="running", waiting="question"))
        turn = mac.read()["turn"]
        assert mac.post("answer", of=OF, turn=turn, answers=[
            {"choices": [], "other": "Plum"}])[0] == 200
        mac.talk.questions.clear()
        mac.goes()
        assert mac.last()["says"] == (
            "Not sent: the agent does not wait for this answer any more.")
        assert mac.talk.answered == []

    def test_nothing_reaches_the_agent_before_the_undo_is_over(self, make):
        mac = make(turn="running")
        assert mac.post("stop", of=OF, turn=mac.read()["turn"])[1]["says"] == "Stopping"
        mac.goes(4.9)
        assert mac.talk.keys == []
        mac.goes(0.2)
        assert mac.talk.keys == [(HOST, "ttys004")]

    def test_the_record_has_who_where_when_how_long_and_the_digest_and_no_text(self, mac):
        _hooked(mac)
        mac.send("A secret of eleven words")
        mac.goes()
        held = mac.lines[0]
        assert (held["event"], held["row"], held["device_name"], held["length"], held["hash"]) == (
            "talk-held", OF, "phone", 24, talk.text_hash("A secret of eleven words"))
        assert "secret" not in repr(mac.lines)

    @pytest.mark.parametrize("route, body", [
        ("send", {"text": "x", "about": None}), ("stop", {}), ("answer", {"answers": []}),
        ("choice", {"choice": 1})])
    def test_who_is_not_paired_sends_nothing(self, mac, route, body):
        turn = mac.read()["turn"]
        response = mac.ask("POST", f"/api/v1/conversation/{route}",
                           {"of": OF, "turn": turn, **body}, token="x")
        assert response.status == 401 and mac.lines == []


class TestWhatAMessageIsAbout:
    @pytest.fixture
    def about(self):
        return {"rule": "solid.open-closed", "way": "fix", "note": None}

    def test_the_mac_words_it_and_the_users_words_follow(self, mac, about):
        mac.about[("solid.open-closed", "fix")] = "About “Open/closed”: I choose “Fix it”."
        assert mac.send("Only this file.", about=about)[0] == 200
        mac.goes()
        assert mac.send("", about=about)[0] == 200
        assert mac.talk.typed == [
            (HOST, "ttys004", "About “Open/closed”: I choose “Fix it”.\n\nOnly this file.")]

    def test_its_answer_has_all_the_conversation_needs_to_open_with_it(self, mac, about):
        """The app that sent it from a task's screen goes there, and only the Mac knows what
        it wrote. No later read has it: the Mac keeps none."""
        mac.about[("solid.open-closed", "fix")] = "About “Open/closed”: I choose “Fix it”."
        _, sent = mac.send("Only this file.", about=about)
        assert (sent["of"], sent["back"], sent["until"]) == (OF, "Undo", mac.wall + 5.0)
        assert sent["text"] == "About “Open/closed”: I choose “Fix it”.\n\nOnly this file."
        assert mac.last() == {**sent, "text": None}

    def test_one_that_does_not_hold_any_more_sends_nothing(self, mac, about):
        turn = mac.read()["turn"]
        body = {"of": OF, "turn": turn, "text": "x", "about": about}
        assert mac.post("send", **body) == (409, talkwords.CHANGED)
        assert mac.post("send", **{**body, "of": "nobody"})[0] == 404
        assert mac.lines == []
        assert mac.post("send", **{**body, "about": None})[0] == 200

    def test_without_a_feature_that_words_it_nothing_holds(self):
        assert conversations._none(None, contract.About(None, None, "n")) is None


class TestAPermission:
    @pytest.fixture
    def asks(self, make):
        return prompting(make(turn="running", waiting="permission"))

    def test_each_yes_says_how_long_it_holds_and_that_more_may_be_meant_than_is_seen(self, asks):
        """The judge's rule: no word about a permission covers less than the yes does."""
        lasts = {1: "this one time", 2: "every conversation that works in the same folder",
                 3: "until this conversation closes"}
        for number, how_long in lasts.items():
            sheet = asks.get("/choice", choice=number)[1]
            assert how_long in sheet["says"] and sheet["says"].endswith(SHOWN), sheet
        assert "can allow more than what is asked now" in asks.get("/choice", choice=3)[1]["says"]
        assert "nothing else" in asks.get("/choice", choice=1)[1]["says"]
        assert SHOWN not in asks.get("/choice", choice=4)[1]["says"]

    def test_an_always_whose_rule_the_host_does_not_name_says_its_own_words(self, make):
        words = "Yes, and never ask about this again"
        mac = prompting(make(turn="running", waiting="permission"), Wanting(choices=(
            PromptChoice(words, "always"), PromptChoice("No", "deny"))))
        assert mac.get("/choice", choice=1)[1]["adds"] == words
        assert mac.read()["asks"]["choices"][0]["more"] == f"In its own words: “{words}”."

    def test_always_names_its_rule_and_where_it_is_kept(self, asks):
        status, sheet = asks.get("/choice", choice=2)
        assert status == 200 and sheet.pop("turn")
        assert sheet == {
            "title": "Always allow this?",
            "says": "The agent does this now, and may then do everything this rule covers without "
                    "asking you, in every conversation that works in the same folder of Billing. "
                    + SHOWN,
            "line": "npm install date-tools", "adds": "python3 *",
            "kept": "It is kept on the Mac, in the settings of that folder. You find it in Settings, "
                    "under “Trusted devices”, and can remove it there.",
            "run": "Always allow", "expires": asks.wall + 120.0}

    @pytest.mark.parametrize("number, title, says, run", [
        (1, "Allow this once?", "“Round the sums”, Billing", "Allow once"),
        (3, "Say yes until the conversation closes?", "“Yes, and switch to auto mode”",
         "Allow until it closes"),
        (4, "Say no to this?", "may stop there", "Say no")])
    def test_every_other_choice_says_what_it_does(self, asks, number, title, says, run):
        sheet = asks.get("/choice", choice=number)[1]
        assert (sheet["title"], sheet["run"], sheet["adds"], sheet["kept"]) == (
            title, run, None, None)
        assert says in sheet["says"]

    def test_the_yes_is_for_that_choice_alone_and_cannot_be_undone(self, asks):
        turn = asks.get("/choice", choice=2)[1]["turn"]
        assert asks.post("choice", of=OF, choice=1, turn=turn) == (403, talkwords.refused("choice"))
        turn = asks.get("/choice", choice=1)[1]["turn"]
        status, sent = asks.post("choice", of=OF, choice=1, turn=turn)
        assert (status, sent["back"], sent["until"]) == (200, None, None)
        assert asks.post("undo", id=sent["id"])[0] == 409

    def test_the_turn_of_the_conversation_is_not_enough(self, asks):
        assert asks.post("choice", of=OF, choice=1, turn=asks.read()["turn"])[0] == 403

    @pytest.mark.parametrize("choice", ["", "0", "9", "x", "1" * 5000])
    def test_a_choice_it_does_not_offer(self, asks, choice):
        assert asks.get("/choice", choice=choice) == (
            400, "This choice is not among those it asks about any more.")

    def test_no_sheet_where_it_cannot_be_answered(self, make, asks):
        asks.talk.permissions.clear()
        assert asks.get("/choice", choice=1) == (
            409, "The agent does not ask for this any more.")
        asks.talk.questions[HOST] = Broken()
        assert asks.get("/choice", choice=1) == (409, talkwords.NO_QUESTION)
        asks.row["hosts"][0]["alive"] = False
        assert asks.get("/choice", choice=1) == (409, "This conversation is closed.")
        asks.row["hosts"][0]["alive"] = None
        assert asks.get("/choice", choice=1) == (409, UNTOLD)
        assert asks.get("/choice", of="nobody", choice=1)[0] == 404


# -- the words -------------------------------------------------------------------------------


class TestTheWords:
    def test_every_reason_there_is_has_one(self):
        reasons = {v for k, v in vars(talk).items() if k.startswith("WHY_")}
        ends = {talk.WHY_NO_RECEIPT, talk.WHY_OTHER_HASH, talk.WHY_NO_RULE, talk.WHY_RULES,
                talk.WHY_OTHER_RULE, talk.WHY_READING_ONLY}
        assert reasons - ends == set(talkwords._NOT_SENT)

    def test_every_state_there_is_has_one(self):
        for state in talk.EVENTS:
            for kind in talk.KINDS:
                sent = talkwords.sent({"id": "s", "kind": kind, "state": state, "reason": None,
                                       "at": 1.0, "row": OF}, undo=kind != talk.KIND_PERMISSION)
                assert sent.says and (sent.until is None) == (sent.back != "Undo")
        assert set(contract.State.__args__) == set(talk.EVENTS) | {talk.DUE}

    def test_a_reason_nobody_foresaw_still_says_that_nothing_was_sent(self):
        assert talkwords.refused("new") == "This could not be sent. Nothing was sent."

    def test_what_an_always_left_behind_is_said(self):
        says = {why: talkwords._became("not_confirmed", "permission", why)[0]
                for why in (talk.WHY_NO_RULE, talk.WHY_RULES, talk.WHY_OTHER_RULE)}
        assert len(set(says.values())) == 3 and all("standing permission" in s
                                                    for s in says.values())

    def test_none_has_a_word_the_app_left_behind_or_a_programs_name(self):
        shown = [text for module in (talkwords, conversations) for text in in_the_source_of(module)]
        assert len(shown) > 50
        # Today's page has its own names, and one of its places is called by it.
        assert old_words(text for text in shown if text != talkwords.STANDING) == []
        assert not [text for text in shown if re.search(r"terminal|anthropic", text, re.IGNORECASE)]
