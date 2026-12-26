"""A task's sheet, from what the chain's read offers to the command that ran
(ADR-045 I7).

The queue is a real one in a scratch project, the ledger a real file, and the
commands are run for real: the queue's through its use case and the ``queue``
plug-in, the yield through the chain step, a window's close over
``test_oracle_closehost``'s fake process. So what is offered, what is confirmed
and what a command refuses are held against each other here, and against nothing
recorded by hand.
"""

from __future__ import annotations

import argparse
import json

import pytest
from built import begun, scratch
from test_adr_027_inc3 import (  # noqa: F401 - a fixture used by name
    KEY,
    NOW,
    _current,
    _doc,
    _domain,
    _file,
    _ledger,
    _usage,
    project,
)
from test_oracle_close_session import host
from test_oracle_closehost import Facts, FakeHost, Rec
from test_oracle_reads import idle, row
from test_oracle_web import Clock
from test_oracle_web_actions import PHONE, TABLET

from invariant.cli.commands import queue as verbs
from invariant.core.errors import InvariantError, UsageError
from invariant.core.plainwords import plain
from invariant.core.queue import queue_digest
from invariant.oracle import actionroutes, chainstep, chainview, deeds, deedwords, panel
from invariant.oracle.actions import Actions
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.closehost import close_session
from invariant.oracle.contract.actions import Act
from invariant.oracle.routes import Call, Data, Refused
from invariant.oracle.webactions import AuditLog, RemoteActions

HOST = "h-s9"
WINDOW = host(host_session_id=HOST, pid=4100, process_start="x")


class Mac:
    """One project on one Mac: its queue, its ledger, its sessions, and the page."""

    def __init__(self, root, home):
        home.mkdir(exist_ok=True)
        self.root, self.home, self.domain = root, home, _domain(root)
        # The scratch project is its own main checkout; asking git each time proves nothing.
        self.domain._main_root = lambda root: root
        self.rows, self.ran, self.free, self.meanwhile = [], [], True, lambda: None
        self.host = FakeHost(records=[Rec(HOST, 4100, "x")], facts=Facts(start="x"))
        clock = Clock(NOW)
        self.reader = chainview.ChainReader(
            home, usage=lambda: _usage(), clock=clock, queues=lambda root: self.domain.list(),
            standings=lambda root: self.domain.standings(),
            work_free=lambda root, session: self.free)
        self.remote = RemoteActions(
            Actions(runner=self.run, environ=dict, strip=lambda env: env), self.document,
            AuditLog(home, clock=clock), clock=clock, timer=clock, spawn=self.spawn,
            chains=self.reader)

    # -- the state ----------------------------------------------------------------------

    def document(self) -> dict:
        return json.loads(json.dumps(_doc(self.rows, name="Billing", root=str(self.root))))

    def ledger(self, **state) -> None:
        _ledger(self.home, {KEY: state})

    def read(self) -> dict:
        self.reader._standings.clear()
        return self.reader.read(self.document())["projects"][KEY]

    def key(self, action: str, arg: str) -> str:
        return chainview.action_key(KEY, action, arg)

    def keep(self) -> tuple:
        return self.domain.path.read_bytes(), (self.home / chainstep.LEDGER_FILE).read_bytes()

    def bring_back(self, kept: tuple) -> None:
        self.domain.path.write_bytes(kept[0])
        (self.home / chainstep.LEDGER_FILE).write_bytes(kept[1])
        self.host.signalled.clear()
        self.host.exits_after = 2

    # -- the commands, as ``invariant`` runs them ------------------------------------------

    def spawn(self, work) -> None:
        self.meanwhile()
        work()

    def run(self, argv, cwd, env) -> tuple[int, str]:
        self.ran.append(argv)
        assert argv[0] == "invariant" and cwd == str(self.root)
        try:
            return 0, f"{self.command(argv[1:]) or 'done'}\n"
        except InvariantError as exc:
            return exc.exit_code, f"invariant: {exc}\n"

    def command(self, words) -> str | None:
        parser = argparse.ArgumentParser(exit_on_error=False)
        groups = parser.add_subparsers(dest="group", required=True)
        queue = groups.add_parser("queue").add_subparsers(dest="sub", required=True)
        verbs.add_arguments(queue, lambda args: verbs.queue_command(args, self.ports))
        for name, run in (("move", self._move), ("done", self._done), ("accept", self._accept),
                          ("add", self._add)):
            one = queue.add_parser(name)
            one.add_argument("entry")
            one.add_argument("--to", type=int)
            one.add_argument("--reason")
            one.add_argument("--if-queued-at", type=int)
            one.add_argument("--if-unchanged")
            one.set_defaults(func=run)
        oracle = groups.add_parser("oracle").add_subparsers(dest="sub", required=True)
        close = oracle.add_parser("close-host")
        close.add_argument("--session", required=True)
        close.set_defaults(func=self._close)
        back = oracle.add_parser("chain").add_subparsers(dest="action").add_parser("yield")
        back.add_argument("project")
        back.add_argument("--entry")
        back.set_defaults(func=self._yield)
        args = parser.parse_args(words)
        return args.func(args) or None

    def ports(self, args) -> verbs.Ports:
        return verbs.Ports(self.domain, adder=lambda: "user", emit=lambda *said: 0,
                           after=dict, lines=list, unsigned=lambda exc: 1, usage=UsageError)

    def _move(self, args):
        self.domain.move(args.entry, args.to, expect_at=args.if_queued_at)

    def _done(self, args):
        self.domain.done(args.entry, args.reason, unchanged=args.if_unchanged)

    def _accept(self, args):
        self.domain.accept(args.entry, expect_at=args.if_queued_at)

    def _add(self, args):
        self.domain.add(args.entry)

    def _yield(self, args):
        def never(*args):
            raise AssertionError("a yield starts and fails nothing")

        ChainStep(self.home, ChainHands(
            start=never, begin=never, mark=never, fail=never,
            requeue=lambda key, entry, to: self.domain.requeue(entry, to)), None,
            work_free=lambda root, session: self.free,
        ).yield_start(args.project, "Billing", str(self.root), None, None, args.entry)

    def _close(self, args):
        followed = {s["session"] for s in chainstep.status(self.home, NOW)[
            "projects"][KEY]["current"]}
        return "\n".join(close_session(self.document(), args.session, self.host.seams(),
                                       followed=followed))


# -- the states ----------------------------------------------------------------------------


def _trials(mac) -> None:
    """Q1 runs and has done nothing, Q2 failed, Q3 to Q6 wait, Q7 and Q8 are ready, one
    is proposed, and a window nobody needs is open."""
    domain = mac.domain
    for ref in "abcdefg":
        domain.add(ref)
    domain.add("Print the letters", brief="Print them.")
    domain.add("i", mode="propose")
    domain.wait_on("Q3", ["Q2"])
    domain.wait_on("Q4", ["Q2", "Q7"])
    domain.wait_on("Q5", ["Q3"])
    domain.wait_on("Q6", ["Q7"])
    domain.begin("Q1", "a")
    domain.begin("Q2", "b")
    domain.fail("Q2", "it broke")
    mac.ledger(current=[_current(session="s1")])
    quiet = [{"kind": "stalled", "cause": "unknown"}]
    mac.rows = [row("s1", stage="early", state="registered"),
                row("s9", turn="idle", hosts=[WINDOW], signals=quiet)]


def _held(mac) -> None:
    """Nothing runs: an open window holds the queue."""
    for ref in "ab":
        mac.domain.add(ref)
    mac.ledger(idle=idle(window={"name": "x", "session": "s9"}))
    mac.rows = [row("s9", turn="idle", hosts=[WINDOW])]


def _circle(mac) -> None:
    """Q1 and Q2 wait for each other, Q3 for both, and Q4 for one of them."""
    for ref in "abcd":
        mac.domain.add(ref)
    mac.ledger()
    with mac.domain._editing("test") as queue:
        for entry, on in (("Q1", ["Q2"]), ("Q2", ["Q1"]), ("Q3", ["Q1", "Q2"]), ("Q4", ["Q1"])):
            queue.find(entry).waits_on = on


def _items(mac) -> None:
    """Work from the backlog: one failed and open, one failed and given up, one
    failed that was queued again by hand, and tasks behind what was given up."""
    items = [_file(mac.root, title) for title in ("One", "Two", "Three")]
    for item in items:
        mac.domain.add(item)
    for name in ("Q1", "Q2", "Q3"):
        mac.domain.fail(name, "it broke")
    mac.domain.add(items[2])
    mac.domain.add("after")
    mac.domain.add("later")
    mac.domain.wait_on("Q5", [items[1]])
    mac.domain.wait_on("Q6", [items[1], items[0]])
    mac.domain.items.transition(items[1], "dropped", reason="no longer wanted")
    mac.ledger(proposed={"entry:Q5": {"since": "t"}})


def _retried(mac) -> None:
    """A failed task whose retry failed too, one whose retry waits, one whose landed."""
    for ref in "abc":
        mac.domain.add(ref)
        mac.domain.fail(f"Q{len(mac.domain.list().entries)}", "it broke")
    mac.domain.fail(mac.domain.retry("Q1").id, "again")
    mac.domain.retry("Q2")
    mac.domain.mark(mac.domain.retry("Q3").id, "done")
    mac.domain.add("d", waits_on=None)
    mac.ledger()


def _paused(mac) -> None:
    """Paused, its one job's window gone; its session began to work."""
    mac.domain.add("a")
    mac.domain.add("b")
    mac.domain.begin("Q1", "a")
    mac.free = False
    mac.ledger(current=[_current(session="s1")], paused={"reason": "x", "by": "user",
                                                         "since": "t"})
    mac.rows = [row("s1", alive=False, stage="early", worktree="/w")]


STATES = {"trials": _trials, "held": _held, "circle": _circle, "items": _items,
          "retried": _retried, "paused": _paused}
#: Today's page's own that only edit the queue; the others start or pause the chain.
QUEUE_EDITS = {"move_up", "move_down", "remove", "dismiss", "accept", "add_item"}
OFFERED = {
    "trials": {"first": "Q7 Q8", "unwait": "Q3 Q4 Q5 Q6", "unwait_behind": "Q2",
               "remove_behind": "Q2", "retry": "Q2", "yield": "Q1",
               "done": "Q1 Q3 Q4 Q5 Q6 Q7 Q8", "close": "s9"},
    "held": {"first": "Q2", "done": "Q1 Q2", "close": "s9"},
    "circle": {"unwait": "Q1 Q2 Q3 Q4", "remove_behind": "Q1", "done": "Q1 Q2 Q3 Q4"},
    "items": {"unwait": "Q5 Q6", "unwait_behind": "IDEA_002", "remove_behind": "IDEA_002",
              "retry": "Q1", "done": "Q4 Q5 Q6"},
    "retried": {"first": "Q7", "retry": "Q1 Q4", "done": "Q5 Q7"},
    "paused": {"done": "Q1 Q2"},
}


@pytest.fixture
def begin(tmp_path, tmp_path_factory, monkeypatch, request):
    """One of :data:`STATES` as a Mac of this test's own."""
    def build(name):
        def built(folder) -> None:
            root = scratch(folder / "proj", tmp_path_factory, request)
            monkeypatch.chdir(root)
            mac = Mac(root, folder / "home")
            STATES[name](mac)
            (folder / "sessions.json").write_text(json.dumps([mac.rows, mac.free]))
        return built

    def begin(name) -> Mac:
        folder = begun(f"sheet {name}", tmp_path / "mac", tmp_path_factory, build(name))
        monkeypatch.chdir(folder / "proj")
        mac = Mac(folder / "proj", folder / "home")
        mac.rows, mac.free = json.loads((folder / "sessions.json").read_text())
        return mac
    return begin


@pytest.fixture
def mac(begin):
    return begin("trials")


@pytest.mark.parametrize("name", STATES)
class TestWhatIsOffered:
    def test_no_command_refuses_what_is_offered(self, begin, name):
        """Every offer of every recorded state, asked, confirmed and run, each from
        the same state."""
        mac = begin(name)
        kept, state = mac.keep(), mac.read()
        tried = [o for o in state["offered"] if o["action"] in {*deeds.DEEDS, *QUEUE_EDITS}]
        found: dict = {}
        for offer in tried:
            mac.ran.clear()
            shown = mac.remote.confirm(PHONE, offer["key"], "It is in.").body
            assert shown["refused"] is None, offer
            job = mac.remote.act(PHONE, offer["key"], shown["nonce"]).body["job"]
            assert job["ok"] is True, (offer, job["output"])
            assert len(mac.ran) == 1
            assert mac.keep() != kept or offer["action"] == "close"
            if offer["action"] in deeds.DEEDS:
                found.setdefault(offer["action"], []).append(offer["arg"])
            mac.bring_back(kept)
        assert {a: " ".join(sorted(args)) for a, args in found.items()} == OFFERED[name]


# -- one action of each kind ------------------------------------------------------------------

ONE_OF_EACH = [("first", "Q8"), ("unwait", "Q4"), ("unwait_behind", "Q2"),
               ("remove_behind", "Q2"), ("retry", "Q2"), ("yield", "Q1"), ("done", "Q7"),
               ("close", "s9")]
NOTE = "It landed with the last one."


def test_there_is_one_of_each():
    assert {action for action, _ in ONE_OF_EACH} == set(deeds.DEEDS)


def _work_begins(mac) -> None:
    mac.free = False


def _it_works(mac) -> None:
    mac.rows[1]["turn_state"] = "busy"


#: What happens between the user's look and their tap, by the action.
MOVED = {
    "first": lambda mac: mac.domain.move("Q8", 1), "yield": _work_begins, "close": _it_works,
    **dict.fromkeys(("unwait", "unwait_behind", "remove_behind", "retry", "done"),
                    lambda mac: mac.domain.move("Q9", 1)),
}


class TestConfirmedAndRun:
    @pytest.mark.parametrize("action, arg", ONE_OF_EACH)
    def test_the_sheet_says_the_plans_own_words(self, mac, action, arg):
        body = mac.remote.confirm(PHONE, mac.key(action, arg), NOTE).body
        deed, words = deeds.DEEDS[action], body["words"]
        assert body["nonce"] and body["subject"] == "Billing"
        assert (words["button"], words["deletes"]) == (deed.run, list(deed.ends))
        assert words["destructive"] is bool(deed.ends)
        shown = actionroutes.confirm(mac.key(action, arg), body, NOW)
        assert shown.run == deed.run and shown.ends == deed.ends
        assert shown.place == "In Billing, in its main copy"
        assert plain(shown.title) and plain(shown.sentence)

    def test_it_names_the_task_as_its_line_does(self, mac):
        words = mac.remote.confirm(PHONE, mac.key("first", "Q8")).body["words"]
        assert words["title"] == "Make “Print the letters” next to depart?"

    def test_todays_own_actions_are_asked_in_the_apps_words_there(self, mac):
        """One confirm, two pages: today's keeps its words, the app has its own."""
        key = mac.key("move_up", "Q8")
        body = mac.remote.confirm(PHONE, key).body
        assert body["words"]["title"] == "Move Q8 up?"
        shown = actionroutes.confirm(key, body, NOW)
        assert (shown.title, shown.run) == ("Move “Print the letters” up?", "Move it up")
        assert shown.nonce == body["nonce"]

    def test_a_title_is_read_for_the_sheet_alone_and_once_a_minute(self, begin):
        """It is read out of the whole backlog: 0.3 s in a large one, felt on a phone."""
        mac, asked = begin("items"), []
        mac.reader.titles = lambda root, ref: asked.append(ref) or "One"
        for _ in range(2):
            body = mac.remote.confirm(PHONE, mac.key("retry", "Q1")).body
            assert "“One”" in body["words"]["title"]
        mac.remote.confirm(PHONE, mac.key("done", "Q5"), NOTE)
        assert mac.remote.act(PHONE, mac.key("retry", "Q1"), body["nonce"]).status == 202
        assert asked == ["IDEA_001"], "and nothing for a label, which is no item"

    @pytest.mark.parametrize("action, arg", ONE_OF_EACH)
    def test_what_ran_is_named_in_its_result(self, mac, action, arg):
        nonce = mac.remote.confirm(PHONE, mac.key(action, arg), NOTE).body["nonce"]
        job = mac.remote.act(PHONE, mac.key(action, arg), nonce).body["job"]
        said = {"first": "Move up", "close": "Close window"}.get(action, deeds.DEEDS[action].run)
        assert job["words"]["line"] == said and job["ok"] is True
        assert actionroutes.job(job).line == deedwords.DONE[action]

    @pytest.mark.parametrize("action, arg", ONE_OF_EACH)
    def test_once_the_state_moved_it_is_refused_in_a_plain_sentence(self, mac, action, arg):
        nonce = mac.remote.confirm(PHONE, mac.key(action, arg), NOTE).body["nonce"]
        MOVED[action](mac)
        kept = mac.keep()
        answer = mac.remote.act(PHONE, mac.key(action, arg), nonce)
        assert answer.status == 409 and mac.ran == [] and mac.keep() == kept
        said = actionroutes.refusal(answer.body)
        assert said.endswith(".") and plain(said)

    @pytest.mark.parametrize("action, arg", ONE_OF_EACH)
    def test_the_command_refuses_what_moved_in_the_last_moment(self, mac, action, arg):
        nonce = mac.remote.confirm(PHONE, mac.key(action, arg), NOTE).body["nonce"]
        kept = []
        mac.meanwhile = lambda: (MOVED[action](mac), kept.append(mac.keep()))
        job = mac.remote.act(PHONE, mac.key(action, arg), nonce).body["job"]
        assert job["ok"] is False and job["words"]["why"]
        assert mac.keep() == kept[0] and mac.host.signalled == []
        assert actionroutes.job(job).why != deedwords.NOT_DONE, "each is said by its own reason"

    def test_the_queues_own_refusal_is_plain_too(self, mac):
        nonce = mac.remote.confirm(PHONE, mac.key("done", "Q7"), NOTE).body["nonce"]
        mac.meanwhile = lambda: MOVED["done"](mac)
        job = mac.remote.act(PHONE, mac.key("done", "Q7"), nonce).body["job"]
        assert actionroutes.job(job).why == "The line changed since you looked. Nothing was done."


class TestTheNote:
    def test_it_is_bound_with_the_confirm_and_reaches_the_command(self, mac):
        nonce = mac.remote.confirm(PHONE, mac.key("done", "Q7"), f" {NOTE}\n").body["nonce"]
        assert mac.remote.act(PHONE, mac.key("done", "Q7"), nonce).status == 202
        assert mac.ran[-1][:5] == ("invariant", "queue", "done", "Q7", f"--reason={NOTE}")
        assert mac.domain.list().find("Q7").reason == f"done by the user's ruling: {NOTE}"

    def test_a_reason_may_begin_with_a_dash(self, mac):
        nonce = mac.remote.confirm(PHONE, mac.key("done", "Q7"), "--project").body["nonce"]
        assert mac.remote.act(PHONE, mac.key("done", "Q7"), nonce).body["job"]["ok"] is True
        assert mac.domain.list().find("Q7").reason.endswith(": --project")

    @pytest.mark.parametrize("note, said", [
        ("", "Say first why it is done."), ("x" * 281, "Say it in fewer words.")])
    def test_one_it_cannot_take_offers_no_deed(self, mac, note, said):
        body = mac.remote.confirm(PHONE, mac.key("done", "Q7"), note).body
        assert (body["nonce"], body["refused"]) == (None, said)

    def test_an_action_that_asks_for_none_leaves_it_out(self, mac):
        nonce = mac.remote.confirm(PHONE, mac.key("retry", "Q2"), NOTE).body["nonce"]
        assert mac.remote.act(PHONE, mac.key("retry", "Q2"), nonce).status == 202
        assert NOTE not in " ".join(mac.ran[-1])

    def test_the_confirm_is_the_devices_and_good_once(self, mac):
        key = mac.key("done", "Q7")
        nonce = mac.remote.confirm(PHONE, key, NOTE).body["nonce"]
        assert mac.remote.act(TABLET, key, nonce).status == 403
        nonce = mac.remote.confirm(PHONE, key, NOTE).body["nonce"]
        assert mac.remote.act(PHONE, key, nonce).status == 202
        assert mac.remote.act(PHONE, key, nonce).status == 403


# -- the read ----------------------------------------------------------------------------------


class TestTheRead:
    def test_what_an_entry_waits_for_and_runs_on(self, mac):
        with mac.domain._editing("test") as queue:
            queue.find("Q7").model = "fable"
            queue.find("Q7").effort = "max"
            queue.find("Q7").signed = {"by": "Ada", "request": "r", "record": {"id": "sign:r"}}
        entries = {e["id"]: e for e in mac.read()["entries"]}
        assert [(w["on"], w["state"]) for w in entries["Q4"]["unmet"]] == [
            ("Q2", "never"), ("Q7", "pending")]
        assert (entries["Q7"]["model"], entries["Q7"]["effort"], entries["Q7"]["signed"]) == (
            "fable", "max", {"by": "Ada"})
        assert (entries["Q8"]["model"], entries["Q8"]["effort"], entries["Q8"]["signed"],
                entries["Q8"]["unmet"]) == (None, None, None, [])

    def test_when_a_start_began_and_whether_it_did_anything(self, mac):
        (start,) = mac.read()["current"]
        assert (start["at_epoch"], start["work_free"]) == (NOW - 4 * 3600, True)

    @pytest.mark.parametrize("more", [
        {"stage": "working"}, {"worktree": "/w"}, {"plan_total": 2}])
    def test_the_record_is_not_asked_of_a_session_that_works(self, mac, more):
        mac.reader.work_free = lambda root, session: pytest.fail("asked")
        mac.rows[0].update(more)
        assert mac.read()["current"][0]["work_free"] is False

    def test_a_record_that_cannot_be_read_is_not_said_to_be_empty(self, mac):
        def gone(root, session):
            raise OSError("gone")

        mac.reader.work_free = gone
        assert mac.read()["current"][0]["work_free"] is False

    def test_the_queue_it_is_a_read_of(self, mac):
        assert mac.read()["digest"] == queue_digest(mac.domain.list())

    def test_the_windows_that_hold_it_are_not_those_it_keeps(self, begin):
        mac = begin("held")
        assert mac.read()["windows"] == 1
        mac.ledger(kept=[{"host": HOST, "name": "x", "session": "s9"}])
        assert mac.read()["windows"] == 0

    def test_a_ledger_nobody_can_read_offers_nothing(self, mac):
        (mac.home / chainstep.LEDGER_FILE).write_text("[]")
        state = mac.read()
        assert (state["offered"], state["closable"], state["digest"]) == ([], [], None)

    def test_a_sheets_action_needs_what_it_is_done_to(self):
        assert chainview.parse_key("K|chain:retry:Q5") == ("K", "retry", "Q5")
        assert chainview.parse_key("K|chain:retry") is None


# -- the app's own routes ------------------------------------------------------------------------


class TestTheRoutes:
    """``/confirm``, ``/act`` and ``/job`` over the page's own actions."""

    @pytest.fixture
    def ask(self, mac):
        endpoints = {e.route.path: e for e in actionroutes.group(mac.remote).endpoints}

        def ask(path, device=PHONE, request=None, **query):
            endpoint = endpoints[path]
            answer = endpoint.answer(Call(device, {}, query, request, b"", lambda: NOW))
            if isinstance(answer, Data):
                assert isinstance(answer.value, endpoint.route.answer)
                return answer.value
            return answer
        return ask

    def test_asked_confirmed_and_done(self, mac, ask):
        key = mac.key("done", "Q7")
        shown = ask("/confirm", key=key, note=NOTE)
        assert (shown.run, shown.refused) == ("It is done", None)
        job = ask("/act", request=Act(key, shown.nonce))
        assert ask("/job", id=job.id) == job and (job.state, job.ok) == ("done", True)
        assert job.line == "It counts as finished."

    def test_what_may_not_run_says_why(self, mac, ask):
        assert ask("/confirm", key=mac.key("done", "Q7")).refused == "Say first why it is done."
        assert ask("/confirm").nonce is None
        refused = ask("/act", request=Act(mac.key("done", "Q7"), "x"))
        assert refused.status == 403 and refused.sentence == actionroutes.REFUSED

    def test_a_job_is_its_own_devices(self, mac, ask):
        key = mac.key("retry", "Q2")
        job = ask("/act", request=Act(key, ask("/confirm", key=key).nonce))
        assert ask("/job", TABLET, id=job.id) == Refused(404, actionroutes.NO_JOB)


# -- the words --------------------------------------------------------------------------------


def test_the_place_is_said_as_every_sheet_says_it():
    assert deeds.PLACE == panel._PLACE["main"]


def test_the_app_says_every_place_in_its_own_words():
    said = {name: deedwords.place(line.format(project="Billing"))
            for name, line in panel._PLACE.items()}
    assert said == {"main": "In Billing, in its main copy",
                    "worktree": "In Billing, in the task’s own folder",
                    "other": "In Billing", "machine": "On the Mac, for every project"}
