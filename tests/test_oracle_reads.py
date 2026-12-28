"""From what the machine's own reads say to the values a line is made of
(ADR-045 I5).

The documents here are recorded small: the shape of ``oracle/chainview``'s read
over a ledger that follows several starts, and of the scan's rows as
``assess`` hands them on. ``tests/test_oracle_lines.py`` builds its machine
states from the same ones.
"""

from __future__ import annotations

import datetime

import pytest

from invariant.cli.setting_facts import route_words
from invariant.core.errors import StateError
from invariant.core.plainwords import plain
from invariant.core.queue import Entry
from invariant.oracle import chain, chainview
from invariant.oracle.history import Ended
from invariant.oracle.reads import (
    GONE,
    LOST_WORDS,
    OPEN,
    UNALLOWED,
    UNTOLD,
    Pause,
    Reader,
    Wait,
)
from invariant.oracle.startsession import open_windows

#: A Wednesday at noon where the test runs, so a day has the same name everywhere.
NOW = datetime.datetime(2026, 12, 16, 12, 0).astimezone().timestamp()
HOUR, DAY = 3600.0, 86400.0
BILLING = "/work/billing/.git"
TITLES = {"BUG_1": "Import the invoices", "IDEA_2": "Send the reminders",
          "IDEA_3": "Print the letters", "BUG_9": "Round the sums"}


def iso(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).isoformat()


def signal(kind, cause="", since=None) -> dict:
    return {"kind": kind, "cause": cause, "severity": "high", "alert": True, "detail": "",
            "key": f"k|{kind}|{since}"}


def row(session="s1", alive=True, turn="busy", signals=(), waiting=None, **more) -> dict:
    """A session's row of the scan; ``waiting`` is its attention record's wait."""
    host = {"host_session_id": f"h-{session}", "current": True, "alive": alive,
            "pid": 4100, "pid_source": "both", "process_start": "x", "tty": "ttys004",
            "launched_name": None, "attention": {"waiting": waiting} if waiting else None}
    return {"kind": "session", "project": BILLING, "session_id": session,
            "name": f"round-the-sums-{session}", "state": "implementing", "stage": "working",
            "plan_done": 0, "plan_total": 0, "last_activity": NOW - 60, "turn_state": turn,
            "hosts": [host], "pipeline": None, "signals": list(signals), "lost": None, **more}


def window(host="h-x", alive=True) -> dict:
    """A Claude window no session has."""
    return {"kind": "host", "project": BILLING, "session_id": None, "name": None,
            "hosts": [{"host_session_id": host, "current": True, "alive": alive}], "signals": []}


def entry(entry_id, ref="BUG_1", state="queued", unmet=(), **more) -> dict:
    waits = [{"on": on, "state": state_, "why": f"{on} ({state_})"} for on, state_ in unmet]
    return {"id": entry_id, "ref": ref, "state": state, "mode": None, "brief": None,
            "added_by": "user", "reason": None, "triage_of": None, "retry_of": None,
            "serves": None, "blind": None, "waits_on": [w["on"] for w in waits], "unmet": waits,
            "waited_on": False, "session": None, "position": 0, "loop": None, "held": False,
            "needs": None, "model": None, "effort": None, "signed": None, "closed": False, **more}


def start(entry_id="Q1", session="s1", **more) -> dict:
    return {"id": "C1", "entry": entry_id, "ref": "BUG_1", "state": "running", "name": "x",
            "session": session, "reproduce": False, "lost": None, "tries": 0,
            "standing": "running", "starting": False, "row": None, "at_epoch": NOW - 8 * DAY,
            "work_free": False, **more}


def lost(why="spent", due=None) -> dict:
    return {"why": why, "since_epoch": NOW - HOUR, "next_epoch": due, "project": "Billing",
            "label": "x"}


def offer(action, arg=None, project=BILLING) -> dict:
    return {"action": action, "arg": arg,
            "key": f"{project}|chain:{action}" + (f":{arg}" if arg else "")}


def state(entries=(), current=(), **more) -> dict:
    entries = [{**e, "position": n} for n, e in enumerate(entries, start=1)]
    return {"key": BILLING, "name": "Billing", "root": "/work/billing", "status": "idle",
            "error": None, "error_from": None, "entries": entries,
            "queued": [e["id"] for e in entries if e["state"] == "queued"], "paused": None,
            "current": list(current), "proposals": [], "offered": [], "landed": [], "kept": 0,
            "chained_today": 0, "sessions_today": 0, "stuck": [], "waiting_window": None,
            "loops": [], "hold": None, "idle": None, "digest": None, "windows": 0,
            "closable": [], **more}


def idle(entry_id="Q1", **more) -> dict:
    return {"since_epoch": None, "said": False, "project": "Billing", "window": None,
            "withheld": None, "limit": None, "failed": 0, "work": f"{entry_id} BUG_1",
            "session": None, "due_epoch": None, **more}


class Machine:
    """One machine's recorded state, read as the app's routes will read it."""

    def __init__(self, *states, rows=None, usage=None, offered=(), error=None, ends=None,
                 landings=(), unread=None, loosened=()) -> None:
        self.reads = 0
        self.titled = 0
        self.at = NOW
        self.ends = ends or {}
        self.landings = landings
        self.loosened = loosened
        rows = rows or {}
        self.document = {"now": NOW, "oracle": {}, "projects": [
            {"project": {"key": s["key"], "name": s["name"], "root": s["root"]},
             "rows": list(rows.get(s["key"], ())),
             "unread": (unread or {}).get(s["key"])} for s in states]}
        self.chains = {
            "now": NOW, "error": error, "offered": list(offered),
            "usage": {"hold": None, "weekly": None, "why": None, "age": None, **(usage or {})},
            "projects": {s["key"]: s for s in states if s["key"] not in (unread or {})}}

    def reader(self, **more) -> Reader:
        def document():
            self.reads += 1
            return self.document

        def titles(root):
            self.titled += 1
            return TITLES

        more.setdefault("titles", titles)
        return Reader(document, lambda document: self.chains, ended=lambda key: self.ends,
                      landings=lambda document: self.landings,
                      loosened=lambda: self.loosened, clock=lambda: self.at, **more)

    def read(self, **more):
        return self.reader(**more).read()

    def project(self):
        (found,) = self.read().projects
        return found


def billing(entries=(), current=(), rows=(), **more) -> Machine:
    """A machine with one project, its rows, and the rest of its chain's state."""
    outside = {k: more.pop(k) for k in ("usage", "offered_machine", "ends", "landings", "loosened")
               if k in more}
    if "offered_machine" in outside:
        outside["offered"] = outside.pop("offered_machine")
    more.setdefault("windows", open_windows({"rows": rows}) - more.get("kept", 0))
    return Machine(state(entries, current, **more), rows={BILLING: rows}, **outside)


class TestATasksTitle:
    @pytest.mark.parametrize("fields, title", [
        ({"ref": "BUG_1"}, "Import the invoices"),
        ({"ref": "ADR-029 inc 1", "serves": "IDEA_2"}, "Send the reminders"),
        ({"ref": "Tidy the shelf", "brief": "Do it."}, "Tidy the shelf"),
        ({"ref": "ADR-029 inc 1", "brief": "Sort the letters by day. Then stop."},
         "Sort the letters by day"),
        ({"ref": "BUG_404", "brief": "Sort them!\nRun invariant item show."}, "Sort them!"),
        ({"ref": "BUG_404", "brief": "Run invariant item show BUG_404."},
         "A task with no title"),
        ({"ref": "BUG_404"}, "A task with no title"),
        ({"ref": "x" * 200}, "x" * 79 + "…"),
        ({"ref": "word " * 40}, ("word " * 16).strip() + "…"),
    ])
    def test_the_first_that_is_plain(self, fields, title):
        (task,) = billing([entry("Q1", **fields)]).project().tasks
        assert task.title == title


class TestAPause:
    def test_who_it_was_since_when_and_why(self):
        project = billing(paused={"by": "user", "since": iso(NOW - HOUR), "reason": "lunch"}).project()
        assert project.paused and project.pause == Pause("user", NOW - HOUR, "lunch")
        assert billing().project().pause is None

    def test_an_older_record_says_less(self):
        assert billing(paused={"reason": "x"}).project().pause == Pause(None, None, "x")


class TestWhatStaysBehind:
    """A task that no card and no stop around now leads to (ruling 47)."""

    def stayed(self, given, entries=(), current=(), **more):
        return [one.id for one in billing(entries, current, [given], **more).project().stayed]

    def test_one_on_no_line_whose_conversation_is_not_known_to_be_open(self):
        assert self.stayed(row(alive=False)) == self.stayed(row(alive=None)) == ["s1"]
        assert self.stayed(row()) == []

    def test_one_its_line_has_is_there_already(self):
        on = [entry("Q1", session="s1", state="started")]
        assert self.stayed(row(alive=False), on) == []
        assert self.stayed(row(alive=False), [entry("Q1", state="started")], [start()]) == []
        assert self.stayed(row(alive=False), [entry("Q1", session="s1", state="done")]) == ["s1"]

    def test_one_that_has_landed_is_listed_on_its_line_too(self):
        on = [entry("Q1", session="s1", state="started")]
        landed = {"signals": [{**signal("teardown_pending"), "alert": False}]}
        assert self.stayed(row(alive=False, **landed), on) == ["s1"]
        assert self.stayed(row(**landed), on) == []

    def test_one_that_calls_has_its_card(self):
        assert self.stayed(row(alive=False, signals=[signal("error", "tests")])) == []

    def test_when_it_landed_where_that_is_known(self):
        machine = billing(rows=[row(alive=False)])
        read = machine.reader(landed=lambda document: {f"{BILLING}|s1": NOW - DAY}).read()
        assert read.projects[0].sessions[0].landed_at == NOW - DAY
        assert machine.read().projects[0].sessions[0].landed_at is None


def test_why_a_record_cannot_be_read_is_kept_for_who_looks():
    machine = billing(rows=[{"kind": "error", "project": BILLING, "session_id": "s9", "hosts": [],
                             "signals": [signal("error", "record")], "error": "its plan is torn"}])
    (call,) = machine.read().calls
    assert (call.kind, call.error) == ("unread", "its plan is torn")


class TestTheMacsOwnSettings:
    def test_which_nobody_allowed_and_what_the_chain_says_of_it(self):
        reads = billing(idle=idle(limit="unallowed", withheld="It went up."),
                        loosened=["chain.weekly_usage_max"]).read()
        assert reads.loosened == ("chain.weekly_usage_max",)
        assert reads.projects[0].idle.withheld == "It went up."
        assert reads.projects[0].idle.limit == UNALLOWED == chain.UNALLOWED

    def test_a_list_that_cannot_be_read_names_none(self):
        def torn():
            raise StateError("torn")

        machine = billing()
        reader = machine.reader()
        reader._loosened = torn
        assert reader.read().loosened == ()


class TestATask:
    def test_what_it_waits_on(self):
        project = billing([
            entry("Q5", state="failed"), entry("Q6", unmet=[("Q5", "never"), ("IDEA_3", "pending"),
                                                            ("BUG_404", "pending")])]).project()
        assert project.task("Q6").waits == (
            Wait("Q5", True, "Import the invoices"), Wait("IDEA_3", False, "Print the letters"),
            Wait("BUG_404", False, None))
        assert project.task("Q9") is None

    def test_a_read_without_each_waits_state_takes_it_for_open(self):
        given = entry("Q6", unmet=[("Q5", "never")])
        del given["unmet"]
        assert billing([given]).project().task("Q6").waits == (Wait("Q5", False, None),)

    @pytest.mark.parametrize("adder", ["user", "oracle", "backlog", "s7", None])
    def test_what_it_was_put_on_the_line_with_and_by_whom(self, adder):
        given = billing([entry("Q1", brief="Sort them. By day.", added_by=adder, blind=1),
                         entry("Q2")]).project().task("Q1")
        assert (given.brief, given.by, given.blind) == ("Sort them. By day.", adder, 1)

    def test_without_words_of_its_own_and_a_look_at_a_bug_there_is_neither(self):
        plain_one = billing([entry("Q1")]).project().task("Q1")
        assert (plain_one.brief, plain_one.blind) == (None, 0)
        found = billing(proposals=[{"source": "backlog", "entry": None, "ref": "IDEA_3",
                                    "title": None, "since": None}]).project().tasks[-1]
        assert (found.brief, found.by, found.blind) == (None, "backlog", 0)

    def test_what_it_tries_again_looks_into_and_who_suggested_it(self):
        project = billing([entry("Q5", state="failed"), entry("Q6", retry_of="Q5"),
                           entry("Q7", triage_of="Q5"), entry("Q8", mode="propose", added_by="s7")],
                          proposals=[{"source": "backlog", "entry": None, "ref": "IDEA_3",
                                      "title": None, "since": None}]).project()
        assert (project.task("Q6").retry_of, project.task("Q7").triage_of) == ("Q5", "Q5")
        assert project.task("Q5").retry_of is project.task("Q5").triage_of is None
        assert project.tasks[-1].by == "backlog"

    def test_its_model_and_who_signed_it(self):
        (one, other) = billing([
            entry("Q1", model="large", signed={"by": "Ada", "request": "r"}),
            entry("Q2")]).project().tasks
        assert (one.model, one.signed) == ("large", "Ada")
        assert (other.model, other.signed) == (None, None)

    def test_its_effort_in_the_words_the_reader_is_handed(self):
        machine = billing([entry("Q1", effort="xhigh"), entry("Q2")])
        (one, other) = machine.project().tasks
        assert (one.effort, other.effort) == ("xhigh", None)
        said = machine.reader(effort_words={"xhigh": "Extra high"}.__getitem__).read()
        assert [task.effort for task in said.projects[0].tasks] == ["Extra high", None]

    @pytest.mark.parametrize("lane, says", [
        ("tdd", "A new feature"), ("chore", "A small chore"), ("none", "No steps at all"),
        ("a-projects-own", "a-projects-own")])
    def test_its_own_route_in_the_settings_words(self, lane, says):
        """Said as "Usual route" says it, so one route has one name in the app."""
        machine = billing([entry("Q1", methodology=lane), entry("Q2")])
        said = machine.reader(route_words=route_words).read()
        assert [task.route for task in said.projects[0].tasks] == [says, None]
        assert machine.project().task("Q1").route == lane

    @pytest.mark.parametrize("given", [None, ""])
    def test_no_route_of_its_own_asks_for_no_words(self, given):
        """Neither an older read, which has no word of it, nor an empty one."""
        machine = billing([entry("Q1", methodology=given), entry("Q2")])
        said = machine.reader(route_words=lambda lane: f"asked for {lane!r}").read()
        assert [task.route for task in said.projects[0].tasks] == [None, None]

    @pytest.mark.parametrize("lane", ["chore", None])
    def test_the_chain_hands_the_route_of_an_entry_on(self, lane):
        found = chainview._entry(Entry(id="Q1", ref="BUG_1", methodology=lane), 1)
        assert found["methodology"] == lane

    def test_the_one_a_stops_key_names_however_it_stands(self):
        read = billing([entry("Q1", state="done"), entry("Q2")], proposals=[
            {"source": "backlog", "entry": None, "ref": "IDEA_3", "title": "Print them",
             "brief": None, "mode": None, "since": "never"}]).read()
        for name, state in (("Q1", "done"), ("Q2", "queued")):
            project, task = read.entry_of(f"{BILLING}|stop:{name}")
            assert (project.name, task.id, task.state) == ("Billing", name, state)
        for key in ("Q9", "session:s1", "item:IDEA_3"):
            assert read.entry_of(f"{BILLING}|stop:{key}") is None
        assert read.entry_of("/work/other/.git|stop:Q1") is None and read.entry_of("Q1") is None

    def test_what_is_only_offered(self):
        proposals = [
            {"source": "queue", "entry": "Q2", "ref": "IDEA_2", "title": None, "brief": None,
             "mode": None, "since": iso(NOW - DAY)},
            {"source": "backlog", "entry": None, "ref": "IDEA_3", "title": "Print them",
             "brief": None, "mode": None, "since": "never"}]
        project = billing([entry("Q1", mode="propose"), entry("Q2"), entry("Q3")],
                          proposals=proposals).project()
        assert [(t.id, t.item, t.offered) for t in project.tasks] == [
            ("Q1", None, True), ("Q2", None, True), ("Q3", None, False), (None, "IDEA_3", True)]
        assert project.task("Q2").since == NOW - DAY
        assert (project.tasks[-1].title, project.tasks[-1].since) == ("Print the letters", None)

    def test_its_end_where_the_history_says_the_same(self):
        ends = {q: Ended(BILLING, "C1", q, "BUG_1", "s1", NOW - DAY, NOW, "done")
                for q in ("Q1", "Q2", "Q3")}
        project = billing([entry("Q1", state="done"), entry("Q2", state="failed"),
                           entry("Q3")], ends=ends).project()
        assert [bool(t.ended) for t in project.tasks] == [True, False, False]

    def test_whether_it_was_tried_again_and_its_landing_is_shown(self):
        project = billing([entry("Q1", state="failed", session="s1"),
                           entry("Q2", retry_of="Q1", session="s2")],
                          landings=[f"{BILLING}|s1"]).project()
        assert [(t.retried, t.landing) for t in project.tasks] == [
            (True, f"{BILLING}|s1"), (False, None)]

    def test_the_loop_it_is_in(self):
        loops = [{"entries": ["Q2", "Q3"], "loop": "Q2 → Q3 → Q2", "drop": "Q2's wait on Q3",
                  "command": "invariant queue wait-on Q2 --none"}]
        project = billing([entry("Q1"), entry("Q2", unmet=[("Q3", "pending")]),
                           entry("Q3", unmet=[("Q2", "pending")])], loops=loops,
                          hold={"entry": "Q4", "ref": "BUG_1", **loops[0]}).project()
        assert [t.loop for t in project.tasks] == [(), ("Q2", "Q3"), ("Q2", "Q3")]
        assert project.loops == (("Q2", "Q3"),) == (project.holding,)
        assert billing(loops=loops).project().holding == ()


class TestASession:
    def one(self, **more):
        (found,) = billing(rows=[row(**more)]).project().sessions
        return found

    @pytest.mark.parametrize("alive, window_", [(True, OPEN), (False, GONE), (None, UNTOLD)])
    def test_its_window(self, alive, window_):
        assert self.one(alive=alive).window == window_

    def test_without_a_window_it_never_had_one(self):
        assert self.one(hosts=[]).window == GONE

    @pytest.mark.parametrize("signals, asks", [
        ([signal("waiting", "permission")], "permission"),
        ([signal("waiting", "question")], "question"),
        ([signal("waiting", "input")], "input"),
        ([signal("stuck", "reported"), signal("waiting", "filed")], "filed"),
        ([signal("stuck", "background")], None), ([signal("your_turn")], None), ([], None)])
    def test_what_it_asks_of_the_user(self, signals, asks):
        assert self.one(signals=signals).asks == asks

    @pytest.mark.parametrize("turn, asks", [
        ("idle", "report"), ("background", "report"), ("busy", None)])
    def test_that_it_does_not_get_on_is_asked_until_its_agent_is_at_work_again(self, turn, asks):
        assert self.one(turn=turn, signals=[signal("stuck", "reported")]).asks == asks

    def test_since_when_and_what_it_reported(self):
        waits = self.one(signals=[signal("waiting", "permission")],
                         waiting={"kind": "permission", "since": iso(NOW - HOUR)})
        assert waits.asks_since == NOW - HOUR
        said = self.one(turn="idle", signals=[signal("stuck", "reported")],
                        report={"outcome": "blocked", "note": "No key.", "at": iso(NOW - DAY)})
        assert (said.note, said.asks_since) == ("No key.", NOW - DAY)
        assert self.one().note is None is self.one().asks_since

    def test_its_quiet_and_its_parts(self):
        found = self.one(turn="idle", signals=[signal("stalled", "unknown")], plan_done=5,
                         plan_total=7, last_activity=NOW - 10 * DAY)
        assert (found.quiet, found.idle_since, found.done, found.parts) == (
            True, NOW - 10 * DAY, 5, 7)

    @pytest.mark.parametrize("more, title", [
        ({}, "Round the sums"), ({"name": None}, "A conversation with no name"),
        ({"name": None, "pipeline": {"task": "Mend the roof. Now."}}, "Mend the roof"),
        ({"name": "x", "session_id": "s1"}, "X")])
    def test_its_title(self, more, title):
        assert self.one(**more).title == title


class TestAProject:
    def test_a_start_and_why_its_window_is_gone(self):
        project = billing(current=[
            start(), start("Q2", "s2", lost=lost("again", NOW + 60)), start("Q3", None,
                                                                          lost=lost())]).project()
        one, two, three = project.starts
        assert (one.entry, one.session, one.lost, one.since) == ("Q1", "s1", None, NOW - 8 * DAY)
        assert (two.lost.why, two.lost.due) == ("again", True)
        assert (three.lost.words, three.lost.where) == LOST_WORDS["spent"]
        assert three.lost.due is False
        assert project.start_of("Q2") is two and project.start_of("Q9") is None

    def test_every_reason_the_chain_has_is_said_in_the_apps_own_words(self):
        assert set(LOST_WORDS) == set(chain.LOST_WORDS)
        for what, where in LOST_WORDS.values():
            for said in (what, where):
                assert plain(said) and said.endswith(".") and "chain" not in said.lower()

    def test_a_reason_nobody_knows_says_that_it_cannot_be_told(self):
        (start_,) = billing(current=[start(lost=lost("new"))]).project().starts
        assert (start_.lost.why, start_.lost.words) == ("new", LOST_WORDS["unknown"][0])

    def test_a_chain_that_waits(self):
        project = billing([entry("Q7")], idle=idle("Q7", window={"name": "x", "session": "s9"}),
                          rows=[row("s9"), window(), window("h-y", alive=False)]).project()
        assert (project.idle.next, project.idle.window, project.idle.session) == ("Q7", True, "s9")
        assert project.windows == 2
        assert billing(idle=idle("BUG_1")).project().idle.next is None

    def test_the_windows_are_those_the_chain_counts(self):
        """It passes over the ones it keeps beside it, and only it knows which."""
        assert billing(rows=[row()], windows=0).project().windows == 0

    def test_what_is_offered(self):
        project = billing([entry("Q1")], offered=[offer("remove", "Q1"),
                                                  offer("pause")]).project()
        assert project.offer("pause") == f"{BILLING}|chain:pause"
        assert project.offer("remove", "Q1") == f"{BILLING}|chain:remove:Q1"
        assert project.offer("remove", "Q2") is None

    def test_their_colours_go_round_after_five(self):
        states = [state(name=f"P{n}", key=f"/{n}") for n in range(7)]
        assert [p.tint for p in Machine(*states).read().projects] == [0, 1, 2, 3, 4, 0, 1]

    @pytest.mark.parametrize("machine, where", [
        (Machine(state(), unread={BILLING: "older build"}), "scan"),
        (billing(error="no ledger", error_from="ledger"), "ledger"),
        (Machine(state(error="torn", error_from="queue")), "queue")])
    def test_one_that_cannot_be_read_says_where(self, machine, where):
        project = machine.project()
        assert project.unread == where and project.error
        assert (project.tasks, project.starts, project.sessions) == ((), (), ())


class TestTheReader:
    def test_one_read_is_shared_for_two_seconds(self):
        machine = billing([entry("Q1")])
        reader = machine.reader()
        first = reader.read()
        machine.at += 1.9
        assert reader.read() is first and machine.reads == 1
        machine.at += 0.2
        assert reader.read() is not first and machine.reads == 2

    def test_what_was_changed_is_read_again_at_once(self):
        machine = billing([entry("Q1")])
        reader = machine.reader()
        first = reader.read()
        reader.drop()
        assert reader.read() is not first and (machine.reads, machine.titled) == (2, 1)
        assert reader.read() is reader.read() and machine.reads == 2

    def test_a_read_that_began_before_a_change_is_not_kept(self):
        machine = billing([entry("Q1")])
        reader = machine.reader()
        read, reader._document = reader._document, lambda: (reader.drop(), read())[1]
        reader.read()
        reader._document = read
        reader.read()
        assert machine.reads == 2

    def test_the_titles_are_read_once_a_minute(self):
        machine = billing([entry("Q1")])
        reader = machine.reader()
        for _ in range(5):
            reader.read()
            machine.at += 14
        assert (machine.reads, machine.titled) == (5, 1)
        machine.at += 5
        reader.read()
        assert machine.titled == 2

    def test_a_clock_set_back_reads_again(self):
        machine = billing()
        reader = machine.reader()
        reader.read()
        machine.at -= DAY
        reader.read()
        assert machine.reads == 2

    def test_the_machines_own(self):
        reads = billing(usage={"hold": "unknown", "weekly": 15.0},
                        offered_machine=[offer("greenlight", project="oracle")]).read()
        assert (reads.at, reads.usage.hold, reads.usage.weekly) == (NOW, "unknown", 15.0)
        assert reads.offer("greenlight") == "oracle|chain:greenlight"
        assert reads.offer("pause") is None
        assert reads.project(BILLING).name == "Billing" and reads.project("/x") is None

    def test_titles_of_a_backlog_that_cannot_be_read(self, tmp_path):
        from invariant.oracle.reads import item_titles

        assert item_titles(str(tmp_path / "nowhere")) == {}
