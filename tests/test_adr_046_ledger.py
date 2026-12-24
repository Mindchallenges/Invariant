"""ADR-046 increment 4: the chain ledger follows several starts (D8, D21, I4).

Version 2 holds lists, a version 1 ledger is read as lists of one or none, and
every start is followed, bound, reopened, settled, let go, yielded, failed and
landed on its own. Nothing starts side by side yet: the three starts here are
put on the ledger by the test. The hands are recorders: no window opens.
"""

from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path

import pytest
from chain_shape import now_card
from test_adr_027_chain import (  # noqa: F401 - fixtures are used by name
    _fresh_usage,
    _json,
    _scan_without_a_probe,
    project,
)
from test_adr_027_inc3 import NOW, _derive, _entries, _page_state, _view, needs_js
from test_adr_038_inc2 import KEY, NOON, Hands, Inputs, _doc, _host, _queue, _row, _step

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.errors import InvariantError
from invariant.core.queue import DONE, STARTED, Queue
from invariant.oracle import chain, chainstep, chainview, panel
from invariant.oracle.chain import Candidate, ChainSettings
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.startpolicy import BY_ORACLE, BY_SESSION, BY_USER

PAGE_KEY = "K"


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    (path / "oracle").mkdir(parents=True)
    return path


def _path(home) -> Path:
    return home / "oracle" / "chain.json"


def _write(home, document: dict) -> None:
    _path(home).write_text(json.dumps(document))


def _raw(home) -> dict:
    return json.loads(_path(home).read_text())


def _state(home, key=KEY) -> dict:
    return _raw(home)["projects"][key]


def _start(n: int, session: str | None = "bound", **more) -> dict:
    """Start number ``n``: entry Q<n>, IDEA_<n>, its own window and session."""
    return {"id": f"C{n}", "state": "running", "source": "queue", "ref": f"IDEA_{n}",
            "entry": f"Q{n}", "mode": "accepted", "name": f"demo-IDEA_{n}", "pid": 4200 + n,
            "by_pid": 1, "by": BY_USER, "at_epoch": NOON, "appeared_epoch": NOON,
            "session": f"s{n}" if session == "bound" else session, "gone_since_epoch": None,
            "seen_alive_epoch": NOON, "reproduce": False, **more}


def _three(home, session="bound", **more) -> None:
    starts = [_start(n, session, **more) for n in (1, 2, 3)]
    _write(home, {"version": 2, "next": 4, "notices": [], "projects": {KEY: {
        "current": starts, "landed": [],
        "starts": [{"id": s["id"], "entry": s["entry"], "ref": s["ref"], "day": "2026-12-03",
                    "session": s["session"], "outcome": None} for s in starts]}}})


def _job(n: int, alive=True) -> dict:
    """The row of start ``n``'s session, in its own worktree."""
    return _row(f"s{n}", hosts=[_host(name=f"demo-IDEA_{n}", pid=4200 + n, hid=f"h{n}",
                                      alive=alive, tty=f"ttys00{n}")],
                name=f"job-{n}", worktree=f"/work/demo/.wt/s{n}")


def _followed(home) -> list[str]:
    return [s["entry"] for s in _state(home)["current"]]


class _Three:
    """Three followed starts, ticked with the windows and the endings given."""

    def __init__(self, home, session="bound", queue=None, **more):
        _three(home, session, **more)
        self.home, self.hands, self.notifier = home, Hands(), RecordingNotifier()
        self.ends: dict[str, str] = {}
        self.step, _ = _step(home, self.hands, Inputs(queue), notifier=self.notifier,
                             ends=self.ends)
        self.now = NOON

    def tick(self, *rows, after=5.0) -> list[tuple[str, str]]:
        self.now += after
        return [(a["action"], a["detail"]) for a in self.step.step(_doc(rows), self.now)]

    def start(self, entry: str) -> dict:
        return next(s for s in _state(self.home)["current"] if s["entry"] == entry)


# -- the document: version 1, version 2 and any other -----------------------------------


#: A version 1 ledger as an older build left it: one project running with its last
#: window still ending, one paused, one whose job lost its window, one idle.
LOST = {"since_epoch": NOON, "next_epoch": None, "said": ["spent"], "why": "spent",
        "project": "c", "label": "job"}
VERSION_1 = {
    "version": 1, "next": 9, "later": {"kept": "by an older build"},
    "projects": {
        "/a": {"current": _start(1), "landed": {
            "id": "C0", "entry": "Q0", "ref": "IDEA_0", "session": "s0", "name": "demo-IDEA_0",
            "pid": 4200, "state": "ending", "exit": None, "landed_epoch": NOON},
            "starts": [{"id": "C1", "day": chainstep.local_day(NOON)}], "released": ["s8"]},
        "/b": {"paused": {"reason": "lunch", "by": "user", "since": "t"}, "current": None,
               "landed": None},
        "/c": {"current": _start(3, lost=LOST, reopens=[{}, {}, {}]), "landed": None},
        "/d": {"tried": {"entry": "Q7", "tries": 1, "failed": 2}},
    },
    "notices": [{"title": "t", "subtitle": "s", "message": "m", "sound": None}],
}


class TestAVersion1Ledger:
    def test_it_reads_as_it_did(self, home):
        _write(home, VERSION_1)
        shown = chainstep.status(home, NOON)
        projects = shown["projects"]
        assert projects["/a"]["current"] == [VERSION_1["projects"]["/a"]["current"]]
        assert projects["/a"]["landed"] == [VERSION_1["projects"]["/a"]["landed"]]
        assert projects["/a"]["started_today"] == 1
        assert projects["/b"]["paused"]["reason"] == "lunch"
        assert projects["/b"]["current"] == [] and projects["/b"]["landed"] == []
        assert [chainstep.standing(projects[k]) for k in ("/a", "/b", "/c", "/d")] == [
            "running", "paused", "stuck", "idle"]
        assert shown["machine_live"] == 2 and shown["notices_owed"] == 1
        lost = chainstep.lost_jobs(home)
        assert list(lost) == [("/c", "s3")] and lost["/c", "s3"]["why"] == "spent"
        assert chainstep.limits(home, "/b", NOON)["paused"] == "lunch"
        assert chainstep.limits(home, "/a", NOON)["released"] == ["s8"]

    def test_a_read_writes_nothing(self, home):
        _write(home, VERSION_1)
        before = _path(home).read_bytes()
        chainstep.status(home, NOON)
        chainstep.read_ledger(home)
        chainstep.lost_jobs(home)
        chainstep.limits(home, "/a", NOON)
        assert _path(home).read_bytes() == before

    def test_the_next_write_makes_it_version_2_and_loses_nothing(self, home):
        _write(home, VERSION_1)
        chainstep.pause(home, "/d", "by hand", NOON)
        raw = _raw(home)
        assert raw["version"] == 2 and raw["next"] == 9
        assert raw["later"] == VERSION_1["later"] and raw["notices"] == VERSION_1["notices"]
        assert raw["projects"]["/a"]["current"] == [VERSION_1["projects"]["/a"]["current"]]
        assert raw["projects"]["/a"]["landed"] == [VERSION_1["projects"]["/a"]["landed"]]
        assert raw["projects"]["/b"]["paused"]["reason"] == "lunch"
        assert raw["projects"]["/c"]["current"][0]["lost"] == LOST
        assert raw["projects"]["/d"]["tried"] == {"entries": {"Q7": 1}, "failed": 2}
        again = chainstep.read_ledger(home)
        assert again["projects"]["/a"]["current"] == raw["projects"]["/a"]["current"]

    def test_the_step_goes_on_with_the_start_it_followed(self, home):
        body = copy.deepcopy(VERSION_1)
        body["projects"] = {KEY: body["projects"]["/a"]}
        _write(home, body)
        hands = Hands()
        step, _ = _step(home, hands, ends={"s1": "done"})
        actions = [a["action"] for a in step.step(_doc(), NOON + 5)]
        assert "done" in actions
        assert ("mark", KEY, "Q1", "done", None, None) in hands.calls
        state = _state(home)
        assert state["current"] == [] and [w["id"] for w in state["landed"]] == ["C0", "C1"]


class TestTheVersion:
    def test_a_ledger_that_names_none_is_version_1(self, home):
        body = copy.deepcopy(VERSION_1)
        del body["version"]
        _write(home, body)
        assert chainstep.read_ledger(home)["projects"]["/a"]["current"][0]["entry"] == "Q1"

    def test_a_list_already_there_is_kept_whatever_the_version_says(self, home):
        """A version 2 ledger mended by hand, its version left out, loses no start."""
        _three(home)
        body = _raw(home)
        del body["version"]
        _write(home, body)
        found = chainstep.read_ledger(home)["projects"][KEY]["current"]
        assert [s["entry"] for s in found] == ["Q1", "Q2", "Q3"]

    @pytest.mark.parametrize("version", [3, 0, None, True, "2", 2.5])
    def test_any_other_is_refused_and_left_as_it_is(self, home, version):
        _write(home, {"version": version, "projects": {KEY: {}}})
        before = _path(home).read_bytes()
        with pytest.raises(chainstep.LedgerError, match="this build reads version"):
            chainstep.read_ledger(home)
        with pytest.raises(chainstep.LedgerError):
            chainstep.pause(home, KEY, "x", NOON)
        assert _path(home).read_bytes() == before

    def test_an_empty_home_is_a_version_2_ledger(self, home):
        chainstep.pause(home, KEY, "x", NOON)
        assert _raw(home)["version"] == 2


def _version_1_reads(document: dict) -> dict:
    """The rule by which a version 1 build judged a ledger it read, word for word
    (``chainstep._read`` before this increment, ``LEDGER_VERSION = 1``)."""
    if document.get("version", 1) != 1:
        raise chainstep.LedgerError(
            f"the chain ledger is version {document.get('version')!r}; this build reads "
            f"version 1 and does not rewrite a newer one")
    return document


class TestABuildOfVersion1:
    def test_it_refuses_what_this_build_writes_and_says_so(self, home):
        _write(home, VERSION_1)
        assert _version_1_reads(_raw(home))
        chainstep.pause(home, "/d", "x", NOON)
        with pytest.raises(chainstep.LedgerError, match="is version 2; this build reads"):
            _version_1_reads(_raw(home))

    def test_a_build_that_refuses_a_ledger_starts_nothing_and_says_so_once(self, home):
        """What follows the refusal is unchanged since version 1, so the next
        version shows it: no hand is called, one notice, and a hand-over is held."""
        _write(home, {"version": chainstep.LEDGER_VERSION + 1, "projects": {}})
        before = _path(home).read_bytes()
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _step(home, hands, Inputs(_queue("a")), notifier=notifier)
        for minute in range(30):
            assert step.step(_doc(), NOON + 60 * minute) == []
        with pytest.raises(InvariantError, match="this build reads"):
            step.start_now(KEY, "demo", "/work/demo", Candidate("queue", "a", entry="Q1"),
                           ChainSettings(), NOON)
        assert hands.calls == [] and len(notifier.sent) == 1
        assert chainstep.limits(home, KEY, NOON)["paused"].startswith(
            "the chain ledger cannot be read: ")
        assert _path(home).read_bytes() == before


# -- three starts, each on its own --------------------------------------------------------


class TestEachStartOnItsOwn:
    def test_each_binds_to_its_own_session(self, home):
        three = _Three(home, session=None)
        assert [a for a, _ in three.tick(_job(2))] == ["bound"]
        assert [s["session"] for s in _state(home)["current"]] == [None, "s2", None]
        three.tick(_job(1), _job(2), _job(3))
        assert [s["session"] for s in _state(home)["current"]] == ["s1", "s2", "s3"]
        assert [c[2:5] for c in three.hands.calls if c[0] == "mark"] == [
            ("Q2", "started", "s2"), ("Q1", "started", "s1"), ("Q3", "started", "s3")]

    def test_one_loses_its_window_and_is_reopened(self, home):
        three = _Three(home)
        rows = (_job(1), _job(2, alive=False), _job(3))
        three.tick(*rows)
        actions = three.tick(*rows, after=chainstep.GONE_SECONDS)
        assert [a for a, _ in actions] == ["reopened"] and "Q2 IDEA_2" in actions[0][1]
        assert [c[3] for c in three.hands.calls if c[0] == "resume"] == ["h2"]
        assert three.start("Q2")["pid"] == 5151 and len(three.start("Q2")["reopens"]) == 1
        for other in ("Q1", "Q3"):
            assert three.start(other)["window"] == "open" and three.start(other)["reopens"] == []

    def test_all_three_lose_theirs_and_each_is_reopened_on_its_conversation(self, home):
        three = _Three(home)
        rows = tuple(_job(n, alive=False) for n in (1, 2, 3))
        three.tick(*rows)
        assert [a for a, _ in three.tick(*rows, after=chainstep.GONE_SECONDS)] == ["reopened"] * 3
        assert [c[3] for c in three.hands.calls if c[0] == "resume"] == ["h1", "h2", "h3"]

    def test_one_lands_and_the_others_go_on(self, home):
        three = _Three(home)
        three.tick(_job(1), _job(2), _job(3))
        three.ends["s2"] = "done"
        assert "done" in [a for a, _ in three.tick(_job(1), _job(3))]
        assert _followed(home) == ["Q1", "Q3"]
        assert [w["entry"] for w in _state(home)["landed"]] == ["Q2"]
        assert ("mark", KEY, "Q2", "done", None, None) in three.hands.calls
        assert [c[2] for c in three.hands.calls if c[0] == "mark"] == ["Q2"]

    def test_two_landed_windows_are_each_followed_to_their_end(self, home):
        three = _Three(home)
        three.ends.update(s1="done", s2="done")
        three.tick(_job(3))
        assert [w["entry"] for w in _state(home)["landed"]] == ["Q1", "Q2"]
        first = {"kind": "host", "session_id": None, "hosts": [
            _host(name="demo-IDEA_1", pid=4201, hid="h1", alive=True)]}
        three.tick(_job(3), first)
        three.tick(_job(3), first, after=chainstep.GONE_SECONDS)
        state = _state(home)
        assert state["landed"] == [] and [k["name"] for k in state["kept"]] == ["demo-IDEA_1"]
        assert {w["entry"]: w["outcome"] for w in state["landings"]} == {
            "Q1": "open", "Q2": "gone"}
        assert sorted(state["released"]) == ["s1", "s2"]
        assert _followed(home) == ["Q3"]

    def test_one_fails_and_the_others_go_on(self, home):
        three = _Three(home)
        three.ends["s1"] = "open"
        assert [a for a, _ in three.tick(_job(2), _job(3))] == ["failed"]
        assert _followed(home) == ["Q2", "Q3"]
        assert [c[2] for c in three.hands.calls if c[0] == "fail"] == ["Q1"]
        assert _state(home)["released"] == ["s1"]
        assert [s["outcome"] for s in _state(home)["starts"]] == ["failed", None, None]

    def test_one_that_never_bound_is_let_go(self, home):
        three = _Three(home)
        body = _raw(home)
        body["projects"][KEY]["current"][2].update(session=None, seen_alive_epoch=None)
        _write(home, body)
        rows = (_job(1), _job(2))
        actions = three.tick(*rows, after=chainstep.UNBOUND_SECONDS + 1)
        assert [a for a, _ in actions] == ["let go"]
        assert _followed(home) == ["Q1", "Q2"]
        assert ("requeue", KEY, "Q3", None) in three.hands.calls

    def test_the_users_done_drops_only_that_entrys_start(self, home):
        three = _Three(home)
        assert three.step.drop_done(KEY, "Q2", "ruled")["session"] == "s2"
        assert _followed(home) == ["Q1", "Q3"]
        assert three.step.drop_done(KEY, "Q9", "ruled") is None

    def test_a_lost_window_makes_one_start_stuck_not_the_others(self, home):
        three = _Three(home)
        body = _raw(home)
        body["projects"][KEY]["current"][1].update(lost={**LOST}, reopens=[{}, {}, {}])
        _write(home, body)
        state = chainstep.read_ledger(home)["projects"][KEY]
        assert [chainstep.start_standing(s) for s in state["current"]] == [
            "running", "stuck", "running"]
        assert chainstep.standing(state) == "stuck"
        assert chainstep.tally(state) == "1 stuck, 2 running"
        assert list(chainstep.lost_jobs(home)) == [(KEY, "s2")]
        assert three.step.current(KEY)[1]["entry"] == "Q2"

    def test_resume_renews_the_tries_of_each(self, home):
        _three(home, lost=LOST, reopens=[{}, {}, {}])
        assert chainstep.resume(home, KEY, NOON)["renewed"] is True
        assert all(s["reopens"] == [] and "lost" not in s for s in _state(home)["current"])

    def test_every_start_is_counted(self, home):
        _three(home)
        assert chainstep.limits(home, KEY, NOON)["machine_live"] == 3
        assert chainstep.status(home, NOON)["machine_live"] == 3

    def test_a_followed_entry_is_never_settled_as_one_nobody_follows(self, home):
        queue = Queue()
        for n in (1, 2, 3, 4):
            queue.add(f"IDEA_{n}", added_by="user", state=STARTED)
            queue.mark(f"Q{n}", STARTED, session=f"s{n}")
        three = _Three(home, queue=queue)
        three.ends["s4"] = "done"
        three.tick(_job(1), _job(2), _job(3))
        assert [c[2] for c in three.hands.calls if c[0] == "mark"] == ["Q4"]
        assert _followed(home) == ["Q1", "Q2", "Q3"] and _state(home)["landed"] == []

    def test_a_start_keeps_a_key_it_carries(self, home):
        """What a later increment puts on a start, its entry's parts among it, stays."""
        three = _Three(home, parts=["src/app/store.py"])
        three.tick(_job(1), _job(2), _job(3))
        assert all(s["parts"] == ["src/app/store.py"] for s in _state(home)["current"])


class TestReplaced:
    """D8: a job is replaced when its own entry was started again, not when any was."""

    @pytest.mark.parametrize("entry, session, replaced", [
        ("Q1", "s9", True), ("Q2", "s9", False), ("Q1", "s1", False), ("Q1", None, False)])
    def test_only_the_same_entry_in_another_session(self, entry, session, replaced):
        state = {"starts": [{"id": "C1", "entry": "Q1", "session": "s1"},
                            {"id": "C2", "entry": entry, "session": session}]}
        assert chainstep.ChainStep._succeeded(state, _start(1)) is replaced


class TestTheClaims:
    def _claim(self, three, session, entry="Q9"):
        return three.step.session_start(
            KEY, "demo", "/work/demo", Candidate("queue", "IDEA_9", entry=entry),
            ChainSettings(), session, NOON)

    def test_nothing_starts_beside_a_followed_start(self, home):
        three = _Three(home)
        three.ends["s2"] = "done"
        with pytest.raises(InvariantError) as refused:
            self._claim(three, "s2")
        assert "2 chained starts, Q1 IDEA_1 (running), Q3 IDEA_3 (running)" in str(refused.value)
        assert "nothing was handed over" in str(refused.value)
        with pytest.raises(InvariantError, match="already has 3 chained starts"):
            three.step.start_now(KEY, "demo", "/work/demo", Candidate("queue", "x", entry="Q9"),
                                 ChainSettings(), NOON)
        assert not [c for c in three.hands.calls if c[0] in ("begin", "start")]

    def test_a_claim_is_followed_by_its_id_beside_the_others(self, home):
        """The claim the hand-over holds names its own start, whatever else is there."""
        three = _Three(home)
        body = _raw(home)
        body["projects"][KEY]["current"].insert(
            1, _start(9, session=None, state="launching", by=BY_SESSION))
        body["projects"][KEY]["starts"].append({"id": "C9", "entry": "Q9", "session": None})
        _write(home, body)
        claim = {"id": "C9", "entry": "Q9", "reserved": True}
        three.step.session_launched(KEY, claim, {"name": "demo-x", "pid": 77}, NOON)
        assert three.start("Q9")["pid"] == 77 and three.start("Q9")["state"] == "running"
        three.step.session_bound(KEY, claim, "s9")
        assert three.start("Q9")["session"] == "s9"
        three.step.session_failed(KEY, claim, "it did not come up", NOON)
        assert _followed(home) == ["Q1", "Q2", "Q3"]
        assert [s["pid"] for s in _state(home)["current"]] == [4201, 4202, 4203]

    def test_the_hand_over_settles_its_own_start_for_its_choice(self, home):
        queue = Queue()
        for n in (1, 2, 3):
            queue.add(f"IDEA_{n}", added_by="user", state=STARTED)
        three = _Three(home, queue=queue)
        three.ends["s2"] = "done"
        before = _path(home).read_bytes()
        inputs = three.step.settled_inputs(KEY, "demo", "/work/demo", "s2", NOON)
        assert [e.state for e in inputs.queue.entries] == [STARTED, DONE, STARTED]
        assert _path(home).read_bytes() == before


class TestTheTries:
    """``tried`` counts each entry's starts apart, the failed ones for the project."""

    def _oracle(self, home, n):
        return _start(n, session=None, by=BY_ORACLE, seen_alive_epoch=NOON)

    def _not_up(self, home, n, now=NOON):
        hands = Hands()
        step, _ = _step(home, hands)
        body = {"version": 2, "projects": {KEY: {}}, "notices": []} \
            if not _path(home).exists() else _raw(home)
        body["projects"][KEY]["current"] = [self._oracle(home, n)]
        _write(home, body)
        ledger = chainstep.read_ledger(home)
        state = ledger["projects"][KEY]
        step._not_up("demo", KEY, ledger, state, state["current"][0], chainstep.NEVER_BOUND,
                     now, [])
        step.store.write(chainstep.LEDGER_FILE, ledger)
        return hands

    def test_each_entry_has_its_own_count(self, home):
        self._not_up(home, 1)
        self._not_up(home, 2)
        assert _state(home)["tried"] == {"entries": {"Q1": 1, "Q2": 1}, "failed": 0}
        assert "fail" in self._not_up(home, 1).kinds()
        assert _state(home)["tried"] == {"entries": {"Q2": 1}, "failed": 1}

    def test_a_bound_start_drops_its_own_count_and_the_row_of_failures(self, home):
        three = _Three(home, session=None)
        body = _raw(home)
        body["projects"][KEY]["tried"] = {"entries": {"Q1": 1, "Q2": 1}, "failed": 1}
        _write(home, body)
        three.tick(_job(1))
        assert _state(home)["tried"] == {"entries": {"Q2": 1}, "failed": 0}
        three.tick(_job(1), _job(2))
        assert "tried" not in _state(home)


# -- the yield (D8) and the commands -------------------------------------------------------


class TestTheYield:
    def _step(self, home):
        three = _Three(home)
        three.step.work_free = lambda root, session: True
        return three

    def test_it_needs_the_entry_named_and_lists_them(self, home):
        three = self._step(home)
        with pytest.raises(InvariantError) as refused:
            three.step.yield_start(KEY, "demo", "/work/demo", None, None)
        said = str(refused.value)
        assert "3 chained starts" in said and "--entry" in said
        assert all(f"Q{n} IDEA_{n}" in said for n in (1, 2, 3))
        assert _followed(home) == ["Q1", "Q2", "Q3"] and three.hands.calls == []

    def test_the_named_one_goes_back_alone(self, home):
        three = self._step(home)
        actions = three.step.yield_start(KEY, "demo", "/work/demo", None, 1, entry="Q2")
        assert [a["action"] for a in actions] == ["yielded"]
        assert three.hands.calls == [("requeue", KEY, "Q2", 1)]
        assert _followed(home) == ["Q1", "Q3"] and _state(home)["released"] == ["s2"]

    def test_an_entry_the_chain_does_not_follow_is_refused(self, home):
        three = self._step(home)
        with pytest.raises(InvariantError, match="Q9 is not a start the chain follows"):
            three.step.to_yield(KEY, "demo", "Q9")

    def test_one_start_needs_no_name(self, home):
        _write(home, {"version": 2, "projects": {KEY: {"current": [_start(1)]}}})
        step, _ = _step(home, Hands())
        assert step.to_yield(KEY, "demo")["entry"] == "Q1"
        assert step.to_yield(KEY, "demo", "Q1")["entry"] == "Q1"


def _cli_ledger(state: dict) -> str:
    key = cli_main._project_index().match("demo").key
    home = Path(os.environ["INVARIANT_HOME"])
    (home / "oracle").mkdir(exist_ok=True)
    _write(home, {"version": 2, "notices": [], "projects": {key: state}})
    return key


@pytest.mark.usefixtures("project")
class TestTheCommands:
    def _status(self, capsys):
        capsys.readouterr()
        assert main(["oracle", "chain", "status", "demo"]) == 0
        text = capsys.readouterr().out
        assert main(["oracle", "chain", "status", "demo", "--json"]) == 0
        return text.splitlines(), _json(capsys)["projects"][0]

    def test_status_counts_them_and_has_a_line_for_each(self, capsys):
        lost = _start(2, lost=LOST, reopens=[{}, {}, {}])
        _cli_ledger({"current": [_start(1), lost, _start(3)]})
        lines, row = self._status(capsys)
        assert lines[0].startswith("demo: 1 stuck, 2 running: the window of Q2 IDEA_2 has been "
                                   "gone since ")
        assert "; following 3 starts; " in lines[0]
        assert lines[1:4] == ["  following Q1 IDEA_1 as demo-IDEA_1 (running)",
                              "  following Q2 IDEA_2 as demo-IDEA_2 (stuck)",
                              "  following Q3 IDEA_3 as demo-IDEA_3 (running)"]
        assert row["status"] == "stuck" and [s["entry"] for s in row["current"]] == [
            "Q1", "Q2", "Q3"]

    def test_three_that_run_are_counted(self, capsys):
        _cli_ledger({"current": [_start(1), _start(2), _start(3)]})
        assert self._status(capsys)[0][0].startswith("demo: 3 running; following 3 starts; ")

    def test_one_start_reads_as_before(self, capsys):
        _cli_ledger({"current": [_start(1)], "landed": [
            {"entry": "Q0", "ref": "IDEA_0", "state": "ending"}]})
        lines, _ = self._status(capsys)
        assert lines[0].startswith("demo: running; following Q1 IDEA_1 as demo-IDEA_1 "
                                   "(running); ")
        assert lines[1] == "  window of Q0 IDEA_0 landed: ending"

    def test_start_is_refused_naming_them(self, capsys):
        _cli_ledger({"current": [_start(1), _start(2)]})
        assert main(["queue", "add", "work"]) == 0
        capsys.readouterr()
        assert main(["oracle", "chain", "start", "demo"]) == 2
        err = capsys.readouterr().err
        assert "demo already has 2 chained starts, demo-IDEA_1 (running), demo-IDEA_2" in err

    def test_yield_lists_them_without_an_entry(self, capsys):
        _cli_ledger({"current": [_start(1), _start(2)]})
        capsys.readouterr()
        assert main(["oracle", "chain", "yield", "demo"]) == 2
        err = capsys.readouterr().err
        assert "Q1 IDEA_1" in err and "Q2 IDEA_2" in err and "--entry" in err
        assert main(["oracle", "chain", "yield", "demo", "--entry", "Q7"]) == 2
        assert "Q7 is not a start the chain follows" in capsys.readouterr().err

    def test_a_hand_over_does_not_count_its_own_start(self):
        from invariant.core.manifest import Manifest

        _cli_ledger({"current": [_start(1), _start(2), _start(3)]})
        manifest = Manifest.locate(Path.cwd())
        assert cli_main._hand_over_limits(manifest, "s2")["machine_live"] == 2
        assert cli_main._hand_over_limits(manifest, "elsewhere")["machine_live"] == 3


# -- the page (D21) ---------------------------------------------------------------------------


def _row_of(n, *signals, turn="busy"):
    """The row of start ``n``'s session as ``assess`` gives it: mid-turn unless said."""
    return {"kind": "session", "session_id": f"s{n}", "name": f"job-{n}", "hosts": [],
            "turn_state": turn, "signals": [{"kind": k, "cause": c} for k, c in signals]}


def _shown(home, starts, rows=(), queue=None, missing=(), **state):
    """The project's line and its Chain screen; a start's session is mid-turn unless
    ``rows`` has it, and has no row where it is ``missing``."""
    from invariant.oracle.index import HomeStore

    told = {row["session_id"] for row in rows} | {f"s{n}" for n in missing}
    rows = [*rows, *(_row_of(s["id"][1:]) for s in starts
                     if s["session"] and s["session"] not in told)]

    HomeStore(home).write(chainstep.LEDGER_FILE, {"version": 2, "notices": [], "projects": {
        PAGE_KEY: {"current": starts, **state}}})
    view = _view(home, queue, rows=list(rows))
    return view["projects"][0]["chain"], view["chain"]["projects"][PAGE_KEY]


def _asking(n):
    return _row_of(n, ("waiting", "question"), turn="waiting")


#: A followed job nothing reopens, and one whose next try is due.
SPENT = {"lost": LOST, "reopens": [{}, {}, {}]}
DUE = {"lost": {**LOST, "why": "again", "next_epoch": NOW + 300}}


WAIT_1 = "1 task waits for you. It may not go on until you see to it."
WAIT_2 = "2 tasks wait for you. They may not go on until you see to them."
LOOK_1 = "1 task may need a look: it may have stopped."
ONE_GOES = " The other one goes on."
#: Every signal the page files or words a row by, from its own tables; ``()`` is a
#: row with none, ``None`` no row at all.
SIGNALS = [None, (), ("invented", "tomorrow"), *sorted(
    {(kind, "") for group in panel.GROUPS for kind in group.kinds}
    | {pair for group in panel.GROUPS for pair in group.causes}
    | {(kind, cause or "") for kind, cause, _, _ in panel._LEADS})]


def _said_of(counts) -> str:
    """The line for two tasks counted by kind."""
    words = {"waits": ("waits for you", "wait for you"), "look": ("may need a look",) * 2,
             "running": ("running",) * 2}
    said = [(n, words[kind][n > 1]) for kind, n in counts.items() if n]
    n, first = said[0]
    return ", ".join([f"{n} task{'s' if n > 1 else ''} {first}",
                      *(f"{n} {word}" for n, word in said[1:])])


def _titles(screen) -> list[str]:
    return [card["title"] for card in screen["now_cards"]["cards"]]


class TestThePage:
    def test_a_card_for_each_running_task(self, home):
        line, screen = _shown(home, [_start(1), _start(2), _start(3)])
        assert line == "Chain: 3 tasks running"
        assert screen["chips"] == [{"text": "3 tasks running", "tone": "working"}]
        assert _titles(screen) == ["Q1 · IDEA_1", "Q2 · IDEA_2", "Q3 · IDEA_3"]
        assert all(card["line"] == "Running in a window on the Mac" and card["actions"] == []
                   for card in screen["now_cards"]["cards"])
        assert screen["now_cards"]["more"] is None
        assert screen["lead"] == panel._CHAIN["lead_running"]
        assert screen["going_on"][0] == ("The chain follows 3 tasks, each until its session "
                                         "ends.")
        assert len([t for t in screen["technical"]["lines"] if t.startswith("Chain start")]) == 3

    def test_those_that_ask_or_are_stuck_come_first(self, home):
        starts = [_start(1), _start(2), _start(3), _start(4, lost=LOST, reopens=[{}, {}, {}])]
        line, screen = _shown(home, starts, rows=[_asking(3)])
        assert _titles(screen) == ["Q3 · IDEA_3", "Q4 · IDEA_4", "Q1 · IDEA_1", "Q2 · IDEA_2"]
        assert line == "Chain: 2 tasks wait for you, 2 running"
        assert screen["chips"][0] == {"text": "2 tasks wait for you, 2 running",
                                      "tone": "problem"}
        assert screen["lead"] == (WAIT_2 + " The others go on.")
        assert screen["going_on"][1] == "Q4 · IDEA_4: " + panel._LOST["spent"]

    @pytest.mark.parametrize("starts, asking, line, tone, lead", [
        ([_start(1, **SPENT), _start(2)], (), "1 task waits for you, 1 running", "problem",
         WAIT_1 + ONE_GOES),
        ([_start(1, **SPENT), _start(2)], (2,), "2 tasks wait for you", "problem", WAIT_2),
        ([_start(1), _start(2)], (2,), "1 task waits for you, 1 running", "needs",
         WAIT_1 + ONE_GOES),
        ([_start(1, **DUE), _start(2)], (2,), "1 task waits for you, 1 reopening", "needs",
         WAIT_1 + ONE_GOES),
        ([_start(1), _start(2), _start(3)], (1, 2, 3), "3 tasks wait for you", "needs",
         "3 tasks wait for you. They may not go on until you see to them."),
        ([_start(1, **DUE), _start(2), _start(3)], (), "1 task reopening, 2 running", "problem",
         "Nothing is asked of you. The chain reopens the window by itself."),
        ([_start(1, **DUE), _start(2, **DUE)], (), "2 tasks reopening", "problem",
         "Nothing is asked of you. The chain reopens the windows by itself."),
        ([_start(1, session=None, state="launching"), _start(2)], (),
         "1 task starting, 1 running", "working",
         "No task asks you anything. 1 task is still starting. The other one goes on."),
    ], ids=["stuck-running", "stuck-asking", "asking-running", "asking-reopening", "all-asking",
            "reopening-running", "two-reopening", "starting-running"])
    def test_the_first_line_counts_everyone_who_waits(self, home, starts, asking, line, tone,
                                                      lead):
        said, screen = _shown(home, starts, rows=[_asking(n) for n in asking])
        assert said == f"Chain: {line}"
        assert screen["chips"] == [{"text": line, "tone": tone}]
        assert screen["lead"] == lead

    @pytest.mark.parametrize(("rows", "missing", "lead"), [
        ([_asking(1)], (), ("It waits for you. Until you see to it, this work may not go on and no "
                            "other starts.")),
        ([_row_of(1, ("stalled", "limit"), turn="idle")], (),
         "It may need a look: Claude may have stopped. Until it goes on, no other work starts."),
        ([_row_of(1, ("error", "tests"))], (),
         "It may need a look, though Claude works on it. If you do nothing, it goes on."),
        ([_row_of(1)], (), "Nothing is asked of you. Leave it and the chain goes on by itself."),
        # its session has just landed, or its window opens: the status says it
        ([], (1,), "Nothing is asked of you. Leave it and the chain goes on by itself."),
    ], ids=["asks", "stopped", "works-on-failed-tests", "runs", "no-row"])
    def test_one_task_is_named_and_the_first_line_says_what_it_asks(self, home, rows, missing,
                                                                    lead):
        line, screen = _shown(home, [_start(1)], rows=rows, missing=missing)
        assert line == "Chain: running Q1"
        assert screen["chips"] == [{"text": "Running Q1", "tone": "working"}]
        assert screen["lead"] == lead

    def test_a_task_that_reported_itself_stuck_is_counted_once(self, home):
        rows = [_row_of(2, ("stuck", "reported")), _row_of(9, ("stuck", "reported"))]
        line, _ = _shown(home, [_start(1), _start(2)], rows=rows)
        assert line == "Chain: 1 task waits for you, 1 running · 1 stuck"

    def test_a_usage_limit_that_stops_two_beside_one_that_asks(self, home):
        limit = [_row_of(n, ("stalled", "limit"), turn="idle") for n in (1, 2)]
        line, screen = _shown(home, [_start(1), _start(2), _start(3)], rows=[*limit, _asking(3)])
        assert line == "Chain: 1 task waits for you, 2 may need a look"
        assert screen["lead"] == WAIT_1 + " 2 more may need a look."
        assert _titles(screen) == ["Q3 · IDEA_3", "Q1 · IDEA_1", "Q2 · IDEA_2"]
        line, screen = _shown(home, [_start(1), _start(2), _start(3)], rows=limit)
        assert line == "Chain: 2 tasks may need a look, 1 running"
        assert screen["lead"] == ("No task asks you anything. 2 tasks may need a look: they may "
                                  "have stopped. The other one goes on.")

    def test_a_paused_chain_says_its_pause_and_who_waits(self, home):
        paused = {"reason": "x", "by": "user", "since": "t"}
        pause = panel._CHAIN["lead_paused"]
        for rows, more in (([_asking(2)], " " + WAIT_1 + ONE_GOES),
                           ([_row_of(2, turn="idle")], " " + LOOK_1 + ONE_GOES),
                           ([], "")):
            line, screen = _shown(home, [_start(1), _start(2)], rows=rows, paused=paused)
            assert line == "Chain: paused" and screen["chips"][0]["text"] == "Paused"
            assert screen["lead"] == pause + more
        # a paused chain reopens nothing, so a window it would have reopened does not go on
        _, screen = _shown(home, [_start(1, **DUE), _start(2)], rows=[_asking(2)], paused=paused)
        assert screen["lead"] == f"{pause} {WAIT_1}"

    def test_a_continuation_whose_window_opens_is_starting(self, home):
        """It carries its session before its window is there."""
        line, _ = _shown(home, [_start(1, state="launching"), _start(2)],
                         rows=[_row_of(1, ("parked", ""), turn="idle")])
        assert line == "Chain: 1 task starting, 1 running"

    def test_a_window_open_ten_minutes_without_a_session_may_need_a_look(self, home):
        """Until then it is starting: its session is not there yet."""
        for age, said in ((599, "1 task starting, 1 running"),
                          (600, "1 task may need a look, 1 running")):
            line, _ = _shown(home, [_start(1, session=None, appeared_epoch=NOW - age),
                                    _start(2)])
            assert line == f"Chain: {said}"

    @pytest.mark.parametrize("beside", ["running", "asking"])
    @pytest.mark.parametrize("turn", ["busy", "background", "waiting", "idle", None])
    @pytest.mark.parametrize("signal", SIGNALS, ids=lambda s: "-".join(s) if s else str(s))
    def test_no_task_is_said_to_go_on_that_the_page_does_not_file_under_working(
            self, home, signal, turn, beside):
        """Every signal the page groups or leads with, none, one it does not know and
        no row at all, in the page's own filing: a signal added there is here too."""
        rows = [] if signal is None else [_row_of(1, *([signal] if signal else ()), turn=turn)]
        group = panel.group_of(rows[0]) if rows else None
        kind = {panel.NEEDS: "waits", panel.WORKING: "running"}.get(group, "look")
        other = "waits" if beside == "asking" else "running"
        rows += [_asking(2)] if beside == "asking" else []
        line, screen = _shown(home, [_start(2), _start(1)], rows=rows,
                              missing=() if signal is not None else (1,))
        counts = {k: [kind, other].count(k) for k in ("waits", "look", "running")}
        assert line == "Chain: " + _said_of(counts)
        assert screen["chips"][0]["text"] == _said_of(counts)
        lead = screen["lead"]
        assert ("wait for you" in lead or "waits for you" in lead) is (counts["waits"] > 0)
        assert ("need a look" in lead) is (counts["look"] > 0)
        goes = bool(re.search("goes on|others go on|chain goes on by itself", lead))
        assert goes is (counts["running"] > 0)
        if counts["look"] and counts["waits"]:
            assert not goes
        rank = {"waits": 0, "look": 1, "running": 2}
        assert _titles(screen) == [title for _, title in sorted(
            [(rank[other], "Q2 · IDEA_2"), (rank[kind], "Q1 · IDEA_1")], key=lambda x: x[0])]

    def test_one_reason_is_said_once_for_every_task_it_holds_for(self, home):
        starts = [_start(1, **SPENT), _start(2, **DUE), _start(3, **SPENT), _start(4)]
        _, screen = _shown(home, starts)
        assert screen["going_on"][1:3] == [
            "Q1 · IDEA_1, Q3 · IDEA_3, each: " + panel._LOST["spent"],
            "Q2 · IDEA_2: " + panel._LOST["again"]]

    def test_more_than_three_alike_fold_and_the_exceptions_stay(self, home):
        starts = [_start(n) for n in range(1, 6)] + [_start(6, lost=LOST)]
        _, screen = _shown(home, starts)
        cards = screen["now_cards"]
        assert _titles(screen)[0] == "Q6 · IDEA_6" and len(cards["cards"]) == 6
        assert cards["shown"] == 4 and cards["more"] == "Show 2 more"

    def test_stuck_ones_past_three_fold_too(self, home):
        _, screen = _shown(home, [_start(n, lost=LOST) for n in range(1, 6)])
        assert screen["now_cards"]["shown"] == 3 and screen["now_cards"]["more"] == "Show 2 more"
        assert screen["lead"] == ("5 tasks wait for you. They may not go on until you see to "
                                  "them.")

    def test_windows_that_come_back_by_themselves_ask_nothing(self, home):
        due = {**LOST, "why": "again", "next_epoch": NOW + 300}
        line, screen = _shown(home, [_start(1, lost=due), _start(2)])
        assert line == "Chain: 1 task reopening, 1 running"
        assert screen["lead"] == panel._CHAIN["lead_reopening"]

    def test_one_task_reads_as_before(self, home):
        line, screen = _shown(home, [_start(1)])
        assert line == "Chain: running Q1"
        assert now_card(screen) == {"title": "Q1 · IDEA_1", "actions": [],
                                    "line": "Running in a window on the Mac"}

    def test_two_landed_windows_are_each_shown(self, home):
        landed = [{"entry": f"Q{n}", "ref": f"IDEA_{n}", "state": "ending", "exit": {}}
                  for n in (1, 2)]
        _, screen = _shown(home, [], landed=landed)
        assert _titles(screen) == ["Q1 · IDEA_1", "Q2 · IDEA_2"]

    def test_resume_names_each_job_whose_tries_are_spent(self, home):
        _shown(home, [_start(1, lost=LOST), _start(2), _start(3, lost=LOST)])
        ledger = chainstep.read_ledger(home)["projects"]
        derived = _derive(home, f"{PAGE_KEY}|chain:renew", ledger=ledger)
        assert derived.facts["entry"] == "Q1, Q3"
        words = panel.chain_confirm_words("renew", "Heap", derived.facts, derived.argv,
                                          derived.cwd)
        assert words["title"] == "Reopen the windows of Q1, Q3?"
        assert words["sentence"] == (
            "The chain tries three times more to reopen each of them, on its own conversation. "
            "Nothing that failed is retried.")
        _shown(home, [_start(1, lost=LOST), _start(2)])
        one = _derive(home, f"{PAGE_KEY}|chain:renew",
                      ledger=chainstep.read_ledger(home)["projects"])
        words = panel.chain_confirm_words("renew", "Heap", one.facts, one.argv, one.cwd)
        assert words["title"] == "Reopen the window of Q1?"
        assert words["sentence"].startswith("The chain tries three times more to reopen it, on")
        assert "already follows Q1, Q2, Q3" in chainview._why_not_start(
            {"current": ledger[PAGE_KEY]["current"]}, "start", "Q9")

    def test_no_start_and_no_batch_is_offered_beside_them(self, home):
        queue = _entries(("a", {}))
        _, screen = _shown(home, [_start(1), _start(2)], queue=queue)
        assert not [o for card in screen["now_cards"]["cards"] for o in card["actions"]]
        assert [c["row"].endswith("chain:pause") for c in screen["controls"]] == [True]

    @needs_js
    def test_the_script_draws_every_card_and_the_fold(self, home):
        from test_oracle_webpage import _run

        state = _page_state(home, None)
        chain_view = state["view"]["chain"]["projects"][PAGE_KEY]
        chain_view["now_cards"] = _shown(home, [_start(n) for n in range(1, 6)])[1]["now_cards"]
        result = _run({"/api/state": [200, state]}, r"""
  withClass(screen(), "chain-open")[0].fire("click");
  const before = texts(screen(), "now-title");
  const more = withClass(screen(), "now-more")[0];
  const label = more.textContent;
  more.fire("click");
  say({before: before, label: label, after: texts(screen(), "now-title"),
       left: withClass(screen(), "now-more").length});""")
        assert result["before"] == ["Q1 · IDEA_1", "Q2 · IDEA_2", "Q3 · IDEA_3"]
        assert result["label"] == "Show 2 more" and result["left"] == 0
        assert result["after"][3:] == ["Q4 · IDEA_4", "Q5 · IDEA_5"]


def test_the_page_reads_the_starts_from_the_read_alone():
    """``chainview`` hands each start its row; what a row means is the panel's."""
    row = _row_of(1)
    read = chainview._current(_start(1), row)
    assert read["row"] is row and read["standing"] == "running" and not read["starting"]
    assert chain.lost_line(_start(1, lost={**LOST, "why": "succeeded"})).startswith(
        "the window of Q1 IDEA_1")
