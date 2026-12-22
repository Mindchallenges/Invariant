"""ADR-038 increment 1: a finished session hands over to its successor itself.

``invariant session next`` (D1) picks the queue's first runnable entry, or the
session's own continuation (D5), checks the limits (D4), launches it, waits
until its invariant session is bound (D2), launches once more on a failure and
marks the entry failed after a second (D3), and only then ends the finished
window, asking first when the person typed in it (D6). A final teardown
starts it detached. The queue no longer writes a triage or a retry (ruling 5),
``queue prune --triage`` cleans them off, and the caps are off unless set
(ruling 13). No test opens, types into or ends a window: every hand is a
recorder, and the CLI's run behind the suite's inert seams.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
from chain_shape import as_one

from invariant.cli import host_close, session_next
from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.cli.session_next import (
    ASKED,
    ENDED,
    FAILED,
    UNBOUND,
    WITHHELD,
    HandOver,
    HandOverOrder,
)
from invariant.core import queue as queue_record
from invariant.core.errors import InvariantError, ManifestError, UsageError
from invariant.core.manifest import (
    DEFAULT_CHAIN_PROMPT,
    DEFAULT_CONTINUE_PROMPT,
    Manifest,
)
from invariant.core.queue import Queue
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain
from invariant.domains.session import (
    LANDING_OUTCOMES,
    SessionDomain,
    record_landing_outcome,
)
from invariant.oracle import chain, chainstep
from invariant.oracle.chain import Candidate, ChainSettings, Ready
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.closehost import HostSeams
from invariant.oracle.notify import RecordingNotifier

NOON = time.mktime((2026, 12, 3, 12, 0, 0, 0, 0, -1))
LOCAL_NOON = datetime.fromtimestamp(NOON, timezone.utc).astimezone()
KEY = "/state/demo"


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


def _domain(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


def _sessions(root: Path) -> SessionDomain:
    manifest = Manifest.locate(root)
    return SessionDomain(manifest, JsonStore(manifest.state_root))


# -- the record: resumes, and no triage (core/queue, domains/queue) -------------------------


class TestTheQueue:
    def test_resumes_round_trips_and_is_left_out_unset(self):
        q = Queue()
        q.add("a", added_by="user")
        q.add("work-1234", added_by="s1", resumes="s1")
        again = queue_record.parse(json.loads(json.dumps(q.to_dict())))
        assert [e.resumes for e in again.entries] == [None, "s1"]
        assert "resumes" not in q.entries[0].to_dict()

    def test_fail_only_marks(self, project):
        domain = _domain(project)
        domain.add("first", brief="do it")
        domain.add("second")
        domain.begin("Q1", "first")
        failed = domain.fail("Q1", "the launch failed")
        entries = domain.list().entries
        assert [e.id for e in entries] == ["Q1", "Q2"]
        assert (failed.id, entries[0].state, entries[0].reason) == (
            "Q1", "failed", "the launch failed")

    def test_prune_triage_removes_the_triage_entries(self, project):
        domain = _domain(project)
        q = domain.list()
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as queue:
            queue.add("work", added_by="user")
            queue.add("triage Q1", added_by="oracle", triage_of="Q1", state="failed")
            queue.add("triage Q9", added_by="oracle", triage_of="Q9")
            queue.add("later", added_by="user", waits_on=["Q3"])
        del q
        out = domain.prune_triage()
        assert [e.id for e in out["removed"]] == ["Q2"]
        assert [(e.id, w) for e, w in out["kept"]] == [("Q3", ["Q4"])]
        assert [e.id for e in domain.list().entries] == ["Q1", "Q3", "Q4"]

    def test_prune_with_nothing_to_prune_writes_nothing(self, project):
        domain = _domain(project)
        domain.add("work")
        before = domain.list().to_dict()
        assert domain.prune_triage() == {"removed": [], "kept": []}
        assert domain.list().to_dict() == before

    def test_a_continuation_goes_to_the_head(self, project):
        domain = _domain(project)
        domain.add("work")
        entry = domain.add_continuation("s1", "the-task-s1", "resume it")
        entries = domain.list().entries
        assert entries[0].id == entry.id
        assert (entry.ref, entry.resumes, entry.added_by, entry.brief, entry.state) == (
            "the-task-s1", "s1", "s1", "resume it", "queued")

    def test_a_queued_continuation_is_reused_at_the_head(self, project):
        domain = _domain(project)
        first = domain.add_continuation("s1", "the-task-s1", "resume it")
        domain.add("work", at=1)
        again = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert again.id == first.id
        assert domain.list().entries[0].id == first.id
        assert len(domain.list().entries) == 2

    def test_a_started_continuation_is_refused(self, project):
        domain = _domain(project)
        entry = domain.add_continuation("s1", "the-task-s1", "resume it")
        domain.begin(entry.id, entry.ref)
        with pytest.raises(UsageError, match="already"):
            domain.add_continuation("s1", "the-task-s1", "resume it")

    def test_a_continuation_brief_is_vetted(self, project):
        domain = _domain(project)
        with pytest.raises(InvariantError):
            domain.add_continuation("s1", "the-task-s1", "mail someone@example.com")
        assert domain.list().entries == []


# -- the settings (core/manifest, oracle/chain) -----------------------------------------------


class TestTheSettings:
    def test_the_caps_are_off_and_the_bind_wait_is_ten_minutes(self, tmp_path):
        m = Manifest.from_raw({}, root=tmp_path, path=tmp_path / "m.yaml", env={})
        settings = ChainSettings.from_manifest(m)
        assert settings.daily_cap is None and settings.hours is None
        assert settings.bind_wait == 600
        assert not hasattr(settings, "triage_prompt")
        assert not hasattr(chain, "on_failure")
        assert chainstep.machine_cap(type("C", (), {"chain": {}})()) is None
        assert chainstep.machine_cap(type("C", (), {"chain": {"machine_cap": 3}})()) == 3

    def test_a_set_cap_and_bind_wait_are_read(self, tmp_path):
        m = Manifest.from_raw({"oracle": {"chain": {"daily_cap": 4, "bind_wait": 30}}},
                              root=tmp_path, path=tmp_path / "m.yaml", env={})
        settings = ChainSettings.from_manifest(m)
        assert (settings.daily_cap, settings.bind_wait) == (4, 30)

    @pytest.mark.parametrize("value", [0, -1, True, "ten"])
    def test_a_bad_daily_cap_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError, match="daily_cap"):
            Manifest.from_raw({"oracle": {"chain": {"daily_cap": value}}},
                              root=tmp_path, path=tmp_path / "m.yaml", env={})

    @pytest.mark.parametrize("value", [0, -5, True, 1.5, "ten", None])
    def test_a_bad_bind_wait_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError, match="bind_wait"):
            Manifest.from_raw({"oracle": {"chain": {"bind_wait": value}}},
                              root=tmp_path, path=tmp_path / "m.yaml", env={})

    def test_a_triage_prompt_is_refused_naming_the_ruling(self, tmp_path):
        with pytest.raises(ManifestError, match="ADR-038 ruling 5"):
            Manifest.from_raw({"oracle": {"chain": {"triage_prompt": "look"}}},
                              root=tmp_path, path=tmp_path / "m.yaml", env={})

    def test_the_prompts_name_the_hand_over(self):
        assert "invariant session next" in DEFAULT_CHAIN_PROMPT
        assert "close-host" not in DEFAULT_CHAIN_PROMPT
        assert DEFAULT_CONTINUE_PROMPT.startswith("First run invariant session resume {session}")
        assert "\n" not in DEFAULT_CONTINUE_PROMPT


# -- the choice (oracle/chain.successor) ---------------------------------------------------------


def _queue(*refs, **kinds) -> Queue:
    q = Queue()
    for ref in refs:
        q.add(ref, added_by="user", **kinds)
    return q


def _successor(queue=None, ready=(), settings=None, **rest):
    return chain.successor(queue=queue if queue is not None else Queue(), ready=list(ready),
                           settings=settings or ChainSettings(), now=LOCAL_NOON, **rest)


class TestTheChoice:
    def test_the_queue_head_starts(self):
        verdict = _successor(_queue("IDEA_1", "IDEA_2"))
        assert (verdict.verdict, verdict.mode) == ("start", "auto")
        assert (verdict.candidate.entry, verdict.candidate.ref) == ("Q1", "IDEA_1")

    def test_a_ready_backlog_item_starts_when_the_queue_is_empty(self):
        verdict = _successor(ready=[Ready("IDEA_5", "Five", "proposed")])
        assert verdict.verdict == "start" and verdict.candidate.ref == "IDEA_5"

    def test_nothing_runnable_is_idle(self):
        verdict = _successor()
        assert verdict.verdict == "idle"
        assert "nothing is queued" in verdict.reasons[-1]

    def test_a_proposal_is_not_runnable(self):
        verdict = _successor(_queue("IDEA_1", mode="propose"))
        assert verdict.verdict == "idle"

    def test_a_queue_set_to_propose_is_not_runnable(self):
        verdict = _successor(_queue("IDEA_1"), settings=ChainSettings(queue="propose"))
        assert verdict.verdict == "idle"
        assert "oracle.chain.queue is propose" in " ".join(verdict.reasons)

    def test_the_users_pause_withholds(self):
        verdict = _successor(_queue("IDEA_1"), paused="paused by hand")
        assert verdict.verdict == "paused"
        assert "paused by hand" in verdict.reasons[-1]

    def test_the_weekly_usage_withholds(self):
        verdict = _successor(_queue("IDEA_1"), usage_hold="the week is at 97%")
        assert (verdict.verdict, verdict.limit) == ("wait", "weekly_usage")

    def test_no_cap_is_set_by_default(self):
        verdict = _successor(_queue("IDEA_1"), started_today=500, machine_live=50)
        assert verdict.verdict == "start"

    def test_a_set_daily_cap_withholds(self):
        verdict = _successor(_queue("IDEA_1"), settings=ChainSettings(daily_cap=2),
                             started_today=2)
        assert (verdict.verdict, verdict.limit) == ("wait", "daily_cap")

    def test_a_set_machine_cap_withholds(self):
        verdict = _successor(_queue("IDEA_1"), machine_live=3, machine_cap=3)
        assert (verdict.verdict, verdict.limit) == ("wait", "machine_cap")

    def test_a_closed_hours_window_withholds_rather_than_proposes(self):
        hours = ((LOCAL_NOON.hour + 2) % 24, (LOCAL_NOON.hour + 4) % 24)
        verdict = _successor(_queue("IDEA_1"), settings=ChainSettings(hours=hours))
        assert (verdict.verdict, verdict.limit) == ("wait", "hours")
        assert "oracle.chain.hours" in verdict.reasons[-1]

    def test_a_continuation_comes_first(self):
        own = Candidate("queue", "task-s1", brief="resume", resumes="s1")
        verdict = _successor(_queue("IDEA_1"), continuation=own)
        assert verdict.verdict == "start" and verdict.candidate.resumes == "s1"

    def test_a_continuation_is_withheld_by_the_pause_too(self):
        own = Candidate("queue", "task-s1", brief="resume", resumes="s1")
        assert _successor(continuation=own, paused="x").verdict == "paused"

    def test_a_filed_bug_starts_reproduce_first(self):
        verdict = _successor(_queue("BUG_3"), unreproduced={"BUG_3": 0})
        assert verdict.candidate.reproduce is True

    def test_decide_skips_a_null_cap(self):
        verdict = chain.decide(queue=_queue("IDEA_1"), ready=[], settings=ChainSettings(),
                               live=[], windows=0, now=LOCAL_NOON, started_today=999,
                               machine_live=99, machine_cap=None)
        assert verdict.verdict == "start"


# Repro for BUG_195 — see the work-item entry.
def test_BUG_195_a_deadlocked_head_is_not_passed_over_for_a_lower_entry():
    """The queue's ranked head is held for good by a cycle through a
    carried-by link (Q1 waits on Q2; Q2 is done, the rest carried by Q3; Q3
    waits on Q1), and a lower entry, Q4, is runnable. The hand-over's choice
    must not silently start Q4: it stops for the user, naming the held head."""
    q = _queue("IDEA_1", "IDEA_2", "IDEA_3", "IDEA_4")
    q.find("Q1").waits_on = ["Q2"]
    q.mark("Q2", "done", reason=queue_record.carried_reason(["Q3"]))
    q.find("Q3").waits_on = ["Q1"]
    verdict = _successor(q)
    held = {w["entry"] for w in verdict.waiting}
    assert held == {"Q1", "Q3"}, "the setup must hold the head by the cycle"
    started = verdict.candidate.entry if verdict.verdict == "start" else None
    assert started != "Q4", (
        f"the hand-over starts the lower entry Q4 over the deadlocked head: "
        f"{verdict.verdict} {started}; reasons {verdict.reasons}")
    assert "Q1" in " ".join(verdict.reasons), (
        f"the choice does not report the held head Q1: reasons {verdict.reasons}")


# -- the ledger's side (oracle/chainstep) ----------------------------------------------------------


class Hands:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.next_entry = 50

    def start(self, key, label, prompt, entry=None):  # pragma: no cover - the step's own launch
        raise AssertionError("the hand-over launches; the step does not")

    def begin(self, key, entry, ref):
        self.calls.append(("begin", key, entry, ref))
        if entry is None:
            self.next_entry += 1
            return f"Q{self.next_entry}"
        return entry

    def mark(self, key, entry, state, session=None, reason=None):
        self.calls.append(("mark", key, entry, state, session, reason))

    def fail(self, key, entry, reason):
        self.calls.append(("fail", key, entry, reason))

    def as_hands(self) -> ChainHands:
        return ChainHands(start=self.start, begin=self.begin, mark=self.mark, fail=self.fail)


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def _step(home, hands, ends=None, notifier=None, landing=None):
    return ChainStep(home, hands.as_hands(),
                     notifier if notifier is not None else RecordingNotifier(),
                     reader=lambda root: type("I", (), {"queue": Queue(), "ready": [],
                                                       "settings": ChainSettings()})(),
                     session_end=lambda root, sid: (ends or {}).get(sid, "live"),
                     pid_alive=lambda pid: True, log=lambda message: None,
                     landing=landing or (lambda root, sid: None),
                     brief=lambda root, sid: {"state": "met"})


def _ledger(home) -> dict:
    return json.loads((home / "oracle" / "chain.json").read_text())


def _state(home, key=KEY) -> dict:
    return as_one(_ledger(home)["projects"][key])


def _write_ledger(home, state: dict) -> None:
    path = home / "oracle" / "chain.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "next": 2, "notices": [],
                                "projects": {KEY: state}}))


class TestTheLedger:
    def test_a_successor_is_reserved_by_the_session(self, home):
        hands = Hands()
        step = _step(home, hands)
        claim = step.session_start(KEY, "demo", "/work/demo", Candidate("queue", "IDEA_1",
                                   entry="Q1"), ChainSettings(), "s0", NOON)
        assert claim["reserved"] is True and claim["entry"] == "Q1"
        current = _state(home)["current"]
        assert (current["state"], current["by"], current["entry"]) == (
            "launching", "session", "Q1")
        start = _state(home)["starts"][-1]
        assert (start["by"], start["mode"], start["entry"]) == ("session", "session", "Q1")
        assert hands.calls == [("begin", KEY, "Q1", "IDEA_1")]

    def test_launched_bound_and_the_notice(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step = _step(home, hands, notifier=notifier)
        claim = step.session_start(KEY, "demo", "/w", Candidate("queue", "IDEA_1", entry="Q1"),
                                   ChainSettings(), "s0", NOON)
        step.session_launched(KEY, claim, None, NOON, error="no window")
        assert _state(home)["current"]["state"] == "launching"
        assert _state(home)["current"]["launch_error"] == "no window"
        step.session_launched(KEY, claim, {"name": "demo-IDEA_1", "pid": 77}, NOON + 5)
        current = _state(home)["current"]
        assert (current["state"], current["name"], current["pid"]) == (
            "running", "demo-IDEA_1", 77)
        assert current["appeared_epoch"] == NOON + 5
        step.session_bound(KEY, claim, "s2")
        assert _state(home)["current"]["session"] == "s2"
        assert any("started demo-IDEA_1" in n.message for n in notifier.sent)

    def test_the_finished_sessions_own_start_is_followed_to_its_end_first(self, home):
        _write_ledger(home, {"current": {"id": "C1", "state": "running", "entry": "Q1",
                                         "ref": "IDEA_1", "session": "s0"},
                             "starts": [{"id": "C1", "entry": "Q1", "outcome": None}]})
        hands = Hands()
        step = _step(home, hands, ends={"s0": "done"})
        claim = step.session_start(KEY, "demo", "/w", Candidate("queue", "IDEA_2", entry="Q2"),
                                   ChainSettings(), "s0", NOON)
        assert ("mark", KEY, "Q1", "done", None, None) in hands.calls
        state = _state(home)
        assert state["starts"][0]["outcome"] == "done"
        assert state["current"]["entry"] == "Q2" and claim["id"] != "C1"

    def test_another_start_withholds(self, home):
        _write_ledger(home, {"current": {"id": "C1", "state": "running", "entry": "Q1",
                                         "ref": "IDEA_1", "session": "other"}})
        step = _step(home, Hands())
        with pytest.raises(InvariantError, match="already"):
            step.session_start(KEY, "demo", "/w", Candidate("queue", "IDEA_2", entry="Q2"),
                               ChainSettings(), "s0", NOON)

    def test_a_continuation_of_the_followed_start_keeps_it(self, home):
        _write_ledger(home, {"current": {"id": "C1", "state": "running", "entry": "Q1",
                                         "ref": "IDEA_1", "session": "s0"}})
        hands = Hands()
        step = _step(home, hands)
        claim = step.session_start(KEY, "demo", "/w", Candidate("queue", "task-s0", entry="Q5",
                                   resumes="s0"), ChainSettings(), "s0", NOON)
        assert claim["reserved"] is False
        state = _state(home)
        assert state["current"]["id"] == "C1"
        assert state["starts"][-1]["entry"] == "Q5" and state["starts"][-1]["by"] == "session"
        step.session_launched(KEY, claim, {"name": "demo-task", "pid": 9}, NOON)
        assert _state(home)["current"]["id"] == "C1"

    def test_a_second_failure_marks_the_entry_failed_and_never_pauses(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step = _step(home, hands, notifier=notifier)
        claim = step.session_start(KEY, "demo", "/w", Candidate("queue", "IDEA_1", entry="Q1"),
                                   ChainSettings(), "s0", NOON)
        step.session_failed(KEY, claim, "no invariant session was bound", NOON, "twice")
        state = _state(home)
        assert state["current"] is None and state["paused"] is None
        assert state["starts"][-1]["outcome"] == "failed"
        assert ("fail", KEY, "Q1", "no invariant session was bound") in hands.calls

    def test_a_failed_continuation_leaves_the_followed_start(self, home):
        _write_ledger(home, {"current": {"id": "C1", "state": "running", "entry": "Q1",
                                         "ref": "IDEA_1", "session": "s0"}})
        hands = Hands()
        step = _step(home, hands)
        claim = step.session_start(KEY, "demo", "/w", Candidate("queue", "task-s0", entry="Q5",
                                   resumes="s0"), ChainSettings(), "s0", NOON)
        step.session_failed(KEY, claim, "unbound", NOON)
        state = _state(home)
        assert state["current"]["id"] == "C1"
        assert state["starts"][-1]["outcome"] == "failed"
        assert ("fail", KEY, "Q5", "unbound") in hands.calls

    def test_an_interrupted_start_is_let_go_and_pauses_nothing(self, home):
        """ADR-038 D7 (increment 2): a start no launcher owns is let go, not failed."""
        _write_ledger(home, {"current": {"id": "C1", "state": "launching", "entry": "Q1",
                                         "ref": "triage Q0", "triage_of": "Q0",
                                         "at_epoch": NOON - 999, "by_pid": 1},
                             "starts": [{"id": "C1", "entry": "Q1", "outcome": None}]})
        hands = Hands()
        step = _step(home, hands)
        step.step({"projects": [{"project": {"key": KEY, "name": "demo", "root": "/w"},
                                 "rows": [{"kind": "host", "hosts": [
                                     {"alive": True, "host_session_id": "h"}]}]}]}, NOON)
        state = _state(home)
        assert state["paused"] is None and state["current"] is None
        assert state["starts"][-1]["outcome"] == chainstep.OUTCOME_LET_GO
        assert not [c for c in hands.calls if c[0] == "fail"]

    @pytest.mark.parametrize("outcome", ["withheld", "unbound", "asked"])
    def test_a_window_the_hand_over_kept_holds_nothing(self, home, outcome):
        landing = {"exit": "scheduled", "wait": 600, "at": NOON, "prompts": 0,
                   "outcome": outcome, "outcome_at": NOON}
        _write_ledger(home, {"landed": {"id": "C1", "entry": "Q1", "ref": "IDEA_1",
                                        "session": "s0", "name": "demo-IDEA_1", "pid": 4,
                                        "landed_epoch": NOON, "state": "ending",
                                        "exit": landing}})
        step = _step(home, Hands(), landing=lambda root, sid: landing)
        doc = {"projects": [{"project": {"key": KEY, "name": "demo", "root": "/w"},
                             "rows": [{"kind": "host", "hosts": [
                                 {"alive": True, "host_session_id": "h", "pid": 4,
                                  "launched_name": "demo-IDEA_1"}]}]}]}
        step.step(doc, NOON + 1)
        state = _state(home)
        assert state["landed"] is None
        assert state["kept"][-1]["why"] == outcome


class TestTheLandingOutcomes:
    def test_the_hand_overs_outcomes(self):
        assert {"withheld", "unbound", "asked"} <= set(LANDING_OUTCOMES)

    def test_they_are_recorded(self, project, monkeypatch):
        sessions = _sessions(project)
        session = sessions.start("land")
        session.landing = {"exit": "scheduled", "outcome": None, "outcome_at": None}
        sessions._save(session)
        store = JsonStore(Manifest.locate(project).state_root)
        assert record_landing_outcome(store, session.id, "withheld") is True
        assert _sessions(project).get(session.id).final_landing["outcome"] == "withheld"


# -- the order (cli/session_next.HandOverOrder) ---------------------------------------------------


def _order(**overrides) -> HandOverOrder:
    values = {"root": "/work/demo", "session_id": "s0abc", "pid": 4242, "host": "h-1",
              "prompts": 3, "end": True, "final": True}
    values.update(overrides)
    return HandOverOrder(**values)


class TestTheOrder:
    def test_it_round_trips_as_argv(self):
        for order in (_order(), _order(pid=None, host=None, prompts=None, end=False,
                                       final=False)):
            assert HandOverOrder.from_argv(order.argv()) == order

    @pytest.mark.parametrize("argv", [
        [], ["/r", "s", "1", "h", "2", "1"],
        ["", "s0", "1", "h", "2", "1", "1"],
        ["/r", "bad id!", "1", "h", "2", "1", "1"],
        ["/r", "s0", "-4", "h", "2", "1", "1"],
        ["/r", "s0", "1", "h", "two", "1", "1"],
        ["/r", "s0", "1", "h", "2", "yes", "1"],
    ])
    def test_a_malformed_order_is_refused(self, argv):
        with pytest.raises(ValueError):
            HandOverOrder.from_argv(argv)


# -- the command (cli/session_next.HandOver) --------------------------------------------------------


class FakeHands:
    """A recorder for every step of the hand-over; scripted answers."""

    def __init__(self, verdict=None, launches=None, binds=None, end=(ENDED, ["ended"]),
                 claim_error=None, alive=True):
        self.verdict = verdict or chain.Verdict(
            "start", mode="auto", candidate=Candidate("queue", "IDEA_1", entry="Q1"),
            reasons=["the queue's head is Q1, IDEA_1"])
        self.launches = list(launches if launches is not None else [{"name": "demo-IDEA_1",
                                                                      "pid": 77}])
        self.binds = list(binds if binds is not None else ["s2"])
        self.end = end
        self.claim_error = claim_error
        self.is_alive = alive
        self.calls: list[tuple] = []

    def choose(self, order):
        self.calls.append(("choose",))
        return self.verdict

    def claim(self, order, candidate):
        self.calls.append(("claim", candidate.ref))
        if self.claim_error is not None:
            raise self.claim_error
        return {"id": "C9", "entry": candidate.entry or "Q51", "reserved": True}

    def launch(self, candidate):
        self.calls.append(("launch", candidate.ref))
        answer = self.launches.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def launched(self, claim, opened, error):
        self.calls.append(("launched", opened and opened["name"], error))

    def bound(self, order, candidate, opened):
        answer = self.binds.pop(0) if self.binds else None
        self.calls.append(("bound", opened["pid"], answer))
        return answer

    def alive(self, pid):
        return self.is_alive

    def busy(self, opened):
        return None  # an idle window: closed and launched again (ADR-042 D9)

    def nudge(self, order, candidate, opened):
        self.calls.append(("nudge", opened["pid"]))

    def close(self, opened):
        self.calls.append(("close", opened["pid"]))

    def settle(self, order, claim, candidate, session, opened):
        self.calls.append(("settle", candidate.ref, session))

    def fail(self, order, claim, candidate, reason, detail):
        self.calls.append(("fail", candidate.ref, reason))

    def end_window(self, order):
        self.calls.append(("end",))
        return self.end

    def ask(self, order, candidate, opened):
        self.calls.append(("ask", opened["name"]))

    def tell(self, order, line):
        self.calls.append(("tell", line))

    def record(self, order, outcome):
        self.calls.append(("record", outcome))

    def kinds(self):
        return [c[0] for c in self.calls]


def _run(hands, order=None, bind_wait=30, poll=5):
    clock = {"now": 0.0}

    def sleep(seconds):
        clock["now"] += seconds

    command = HandOver(order or _order(), hands, bind_wait=bind_wait, poll=poll,
                       clock=lambda: clock["now"], sleep=sleep)
    return command.run(), clock


class TestTheHandOver:
    def test_launch_bind_then_end(self):
        hands = FakeHands(binds=[None, "s2"])
        result, clock = _run(hands)
        assert hands.kinds() == ["choose", "claim", "launch", "launched", "bound", "bound",
                                 "settle", "end", "record"]
        assert result.outcome == ENDED and result.session == "s2"
        assert result.successor == {"name": "demo-IDEA_1", "pid": 77}
        assert ("record", ENDED) in hands.calls and clock["now"] == 5

    def test_withheld_keeps_the_window_and_says_why(self):
        hands = FakeHands(verdict=chain.Verdict("paused", reasons=["the chain is paused: x"]))
        result, _ = _run(hands)
        assert result.outcome == WITHHELD
        assert hands.kinds() == ["choose", "tell", "record"]
        assert "the chain is paused: x" in hands.calls[1][1]
        assert ("record", WITHHELD) in hands.calls

    def test_nothing_runnable_keeps_the_window(self):
        hands = FakeHands(verdict=chain.Verdict("idle", reasons=["nothing is queued"]))
        result, _ = _run(hands)
        assert result.outcome == WITHHELD and "nothing is queued" in hands.calls[1][1]

    def test_a_claim_refused_keeps_the_window(self):
        hands = FakeHands(claim_error=InvariantError("demo already has a chained start"))
        result, _ = _run(hands)
        assert result.outcome == WITHHELD
        assert hands.kinds() == ["choose", "claim", "tell", "record"]

    def test_a_launch_that_raises_is_tried_once_more(self):
        hands = FakeHands(launches=[InvariantError("no window"), {"name": "demo-x", "pid": 78}])
        result, _ = _run(hands)
        assert result.outcome == ENDED
        assert hands.calls[3] == ("launched", None, "no window")
        assert hands.kinds().count("launch") == 2

    def test_an_unbound_successor_is_closed_and_launched_once_more(self):
        hands = FakeHands(launches=[{"name": "a", "pid": 1}, {"name": "b", "pid": 2}],
                          binds=[None] * 7 + ["s2"])
        result, _ = _run(hands, bind_wait=30, poll=5)
        assert ("close", 1) in hands.calls
        assert result.outcome == ENDED and result.successor["pid"] == 2

    def test_a_second_failure_marks_failed_and_keeps_the_window(self):
        hands = FakeHands(launches=[InvariantError("x"), {"name": "b", "pid": 2}],
                          binds=[])
        result, _ = _run(hands, bind_wait=10, poll=5)
        assert result.outcome == UNBOUND
        assert ("close", 2) in hands.calls
        assert ("fail", "IDEA_1", session_next.UNBOUND_REASON) in hands.calls
        assert hands.kinds()[-2:] == ["tell", "record"]
        assert "end" not in hands.kinds()

    def test_two_launches_that_raise_fail_as_launches(self):
        hands = FakeHands(launches=[InvariantError("x"), InvariantError("y")])
        result, _ = _run(hands)
        assert result.outcome == UNBOUND
        assert ("fail", "IDEA_1", session_next.LAUNCH_REASON) in hands.calls

    def test_a_successor_that_dies_ends_the_wait_early(self):
        hands = FakeHands(launches=[{"name": "a", "pid": 1}, {"name": "b", "pid": 2}],
                          binds=[], alive=False)
        _result, clock = _run(hands, bind_wait=600, poll=5)
        assert clock["now"] == 0

    def test_a_window_the_person_typed_in_is_asked(self):
        hands = FakeHands(end=("users", ["typed"]))
        result, _ = _run(hands)
        assert result.outcome == ASKED
        assert ("ask", "demo-IDEA_1") in hands.calls and ("record", ASKED) in hands.calls

    def test_a_failed_end_is_recorded(self):
        hands = FakeHands(end=(FAILED, ["gone"]))
        assert _run(hands)[0].outcome == FAILED

    def test_a_kept_window_is_not_ended(self):
        hands = FakeHands()
        result, _ = _run(hands, _order(end=False))
        assert "end" not in hands.kinds() and result.outcome is None
        assert "record" not in hands.kinds()

    def test_no_window_to_end(self):
        hands = FakeHands()
        result, _ = _run(hands, _order(pid=None))
        assert "end" not in hands.kinds() and result.outcome is None

    def test_the_lines_say_what_happened(self):
        result, _ = _run(FakeHands())
        text = "\n".join(result.lines)
        assert "demo-IDEA_1" in text and "Q1" in text and "s2" in text


class TestTheKind:
    def _session(self, state="working", plan=None):
        return type("S", (), {"state": state, "plan_open": plan or [], "id": "s0"})()

    def _machine(self):
        return type("M", (), {"terminal": ("torn_down", "abandoned")})()

    def test_open_deliverables_continue(self):
        assert session_next.kind_of(self._session(plan=[{"n": 1}]), self._machine()) == \
            session_next.CONTINUE

    def test_a_landed_session_takes_the_queue(self):
        assert session_next.kind_of(self._session("torn_down"), self._machine()) == \
            session_next.QUEUE

    def test_a_live_session_with_nothing_open_is_refused(self):
        with pytest.raises(UsageError, match="land it first"):
            session_next.kind_of(self._session(), self._machine())


# -- the window's end (cli/host_close) -----------------------------------------------------------


class Facts:
    def __init__(self, is_host=True, start="S", tty="ttys001"):
        self.is_host, self.start, self.tty = is_host, start, tty


def _window_seams(attention=None, alive=True, facts=None, ended=None):
    ended = ended if ended is not None else []
    seq = list(facts or [Facts(), Facts()])

    def read(pid):
        return seq.pop(0) if len(seq) > 1 else seq[0]

    host = HostSeams(records=list, facts=read,
                     alive=lambda pid: alive and pid not in ended,
                     terminate=ended.append, in_terminal=lambda pid: None,
                     close_tab=lambda tty: ("closed", ""), self_closing=lambda pid: True,
                     sleep=lambda s: None)
    return host_close.WindowSeams(
        host=host,
        attention=(lambda hid: attention) if not isinstance(attention, Exception)
        else (lambda hid: (_ for _ in ()).throw(attention)))


class TestTheWindowsEnd:
    def test_it_ends_the_same_claude(self):
        ended = []
        outcome, _ = host_close.end_landed_window(
            4242, "h", 2, _window_seams({"prompts": 2}, ended=ended))
        assert outcome == "ended" and ended == [4242]

    def test_a_prompt_above_the_stamp_is_the_users(self):
        outcome, _ = host_close.end_landed_window(4242, "h", 2,
                                                  _window_seams({"prompts": 3}))
        assert outcome == "users"

    def test_no_stamp_or_record_is_unread(self):
        assert host_close.end_landed_window(4242, "h", None,
                                            _window_seams({"prompts": 0}))[0] == "unread"
        assert host_close.end_landed_window(4242, "h", 0, _window_seams(None))[0] == "unread"
        assert host_close.end_landed_window(4242, None, 0,
                                            _window_seams({"prompts": 0}))[0] == "unread"
        assert host_close.end_landed_window(
            4242, "h", 0, _window_seams(OSError("x")))[0] == "unread"

    def test_another_process_is_left_alone(self):
        outcome, _ = host_close.end_landed_window(
            4242, "h", 0, _window_seams({"prompts": 0}, facts=[Facts(), Facts(start="T")]))
        assert outcome == "failed"
        outcome, _ = host_close.end_landed_window(
            4242, "h", 0, _window_seams({"prompts": 0}, facts=[Facts(is_host=False)]))
        assert outcome == "failed"
        outcome, _ = host_close.end_landed_window(
            4242, "h", 0, _window_seams({"prompts": 0}, alive=False))
        assert outcome == "failed"

    def test_the_closer_schedules_the_hand_over(self):
        class Starter:
            def __init__(self):
                self.orders = []

            def process_name(self, pid):
                return "claude"

            def hand_over(self, order):
                self.orders.append(order)

        starter = Starter()
        closer = host_close.ClaudeCodeLandingCloser(starter, environ={}, records=list)
        closer.schedule(_order())
        assert starter.orders == [_order()]

    def test_the_detached_start_runs_the_module(self, monkeypatch):
        started = []
        monkeypatch.setattr(host_close.subprocess, "Popen",
                            lambda argv, **kw: started.append((argv, kw)))
        host_close.DetachedCloser().hand_over(_order())
        argv, kw = started[0]
        assert argv[:3] == [sys.executable, "-m", "invariant.cli.session_next"]
        assert argv[3:] == _order().argv()
        assert kw["start_new_session"] is True and kw["stdout"] == subprocess.DEVNULL

    def test_the_landing_mode_is_gone(self):
        assert not hasattr(host_close, "LandingOrder")
        assert not hasattr(host_close, "watch_landing")


# -- the detached run (cli/session_next.main) ----------------------------------------------------


class TestTheDetachedRun:
    def test_a_malformed_order_runs_nothing(self, capsys):
        assert session_next.main(["nope"]) == 2
        assert "usage" in capsys.readouterr().err

    def test_it_runs_the_order(self, monkeypatch, capsys):
        seen = []
        monkeypatch.setattr(cli_main, "run_hand_over",
                            lambda order: seen.append(order) or session_next.Result(
                                outcome=ENDED, lines=["handed over"]))
        assert session_next.main(_order().argv()) == 0
        assert seen == [_order()] and "handed over" in capsys.readouterr().out


# -- the CLI: session next, the teardown, queue prune --------------------------------------------


class Recorder:
    """The starter ``_handoff_closer`` gives: records the hand-overs started."""

    def __init__(self) -> None:
        self.orders: list = []

    def process_name(self, pid):
        return "claude"

    def close(self, pid, delay):  # pragma: no cover - the handoff's
        raise AssertionError("no handoff here")

    def hand_over(self, order):
        self.orders.append(order)


@pytest.fixture
def starter(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(cli_main, "_handoff_closer", lambda: recorder)
    return recorder


def _landed_session(project, monkeypatch, plan_done=True, host="host-1"):
    monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", host)
    sessions = _sessions(project)
    session = sessions.start("land-it")
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    sessions.plan_add(session.id, "the work")
    if plan_done:
        sessions.plan_done(session.id, 1)
    for state in ("isolated", "working", "reviewed", "merged"):
        sessions.transition(session.id, state, force=True, reason="test fixture")
    return session.id


class FixedCloser:
    def __init__(self, pid=4242, why=""):
        self.pid, self.why = pid, why
        self.scheduled: list = []

    def host_to_end(self, host_id, recorded_pid):
        return (self.pid, self.why)

    def schedule(self, order):
        self.scheduled.append(order)


@pytest.fixture
def closer(monkeypatch):
    holder = {"closer": FixedCloser()}
    monkeypatch.setattr(cli_main, "_landing_closer", lambda kind: holder["closer"])
    return holder


def _json(capsys) -> dict:
    out = capsys.readouterr().out.splitlines()
    start = max(i for i, line in enumerate(out) if line.startswith("{"))
    return json.loads("\n".join(out[start:]))


class TestTheTeardown:
    def test_a_final_teardown_starts_the_hand_over(self, project, monkeypatch, capsys,
                                                    closer):
        sid = _landed_session(project, monkeypatch)
        assert main(["session", "teardown", "--id", sid]) == 0
        out = capsys.readouterr().out
        order = closer["closer"].scheduled[0]
        assert (order.session_id, order.pid, order.final) == (sid, 4242, True)
        assert order.end is False
        assert "the next session starts from the queue" in out
        assert "this window stays open" in out

    def test_a_chained_session_ends_its_window(self, project, monkeypatch, capsys, closer):
        sid = _landed_session(project, monkeypatch)
        domain = _domain(project)
        domain.add("work")
        domain.mark("Q1", "started", session=sid)
        assert main(["session", "teardown", "--id", sid, "--json"]) == 0
        doc = _json(capsys)
        assert doc["landing"]["exit"] == "scheduled"
        assert closer["closer"].scheduled[0].end is True
        assert doc["landing"]["wait"] >= 2 * 600

    def test_no_window_starts_nothing(self, project, monkeypatch, capsys, closer):
        closer["closer"] = FixedCloser(pid=None, why="CLAUDE_PID is not set")
        sid = _landed_session(project, monkeypatch)
        assert main(["session", "teardown", "--id", sid]) == 0
        out = capsys.readouterr().out
        assert closer["closer"].scheduled == []
        assert "no next session is started from here" in out
        assert "invariant session next" in out

    def test_a_hand_over_that_cannot_start_records_failed(self, project, monkeypatch,
                                                          capsys, closer):
        class Broken(FixedCloser):
            def schedule(self, order):
                raise OSError("no python")

        closer["closer"] = Broken()
        sid = _landed_session(project, monkeypatch)
        assert main(["session", "teardown", "--id", sid]) == 0
        assert "could not start" in capsys.readouterr().out
        assert _sessions(project).get(sid).final_landing["outcome"] == "failed"

    def test_an_open_deliverable_starts_nothing(self, project, monkeypatch, capsys, closer):
        sid = _landed_session(project, monkeypatch, plan_done=False)
        assert main(["session", "teardown", "--id", sid]) == 0
        assert closer["closer"].scheduled == []

    def test_chained_is_read_from_the_queue(self, project, monkeypatch):
        sid = _landed_session(project, monkeypatch)
        manifest = Manifest.locate(project)
        assert cli_main._session_chained(manifest, sid) is False
        domain = _domain(project)
        domain.add("work")
        domain.mark("Q1", "done", session=sid)
        assert cli_main._session_chained(manifest, sid) is True


class TestSessionNext:
    def test_dry_run_prints_the_choice(self, project, monkeypatch, capsys, starter):
        sid = _landed_session(project, monkeypatch)
        _sessions(project).transition(sid, "torn_down", force=True, reason="test fixture")
        _domain(project).add("the first thing")
        monkeypatch.setattr(cli_main, "_hand_over_limits",
                            lambda manifest, sid: {"paused": None, "usage": None,
                                                   "started_today": 0, "machine_live": 0,
                                                   "machine_cap": None})
        assert main(["session", "next", "--id", sid, "--dry-run", "--json"]) == 0
        doc = _json(capsys)
        assert doc["verdict"] == "start" and doc["candidate"]["ref"] == "the first thing"
        assert doc["started"] is False and starter.orders == []

    def test_a_live_session_with_nothing_open_is_refused(self, project, monkeypatch, capsys,
                                                         starter):
        sessions = _sessions(project)
        session = sessions.start("busy")
        assert main(["session", "next", "--id", session.id]) == 2
        assert "land it first" in capsys.readouterr().err
        assert starter.orders == []

    def test_it_starts_detached_by_default(self, project, monkeypatch, capsys, starter,
                                           closer):
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", "host-9")
        sessions = _sessions(project)
        session = sessions.start("more")
        monkeypatch.delenv("INVARIANT_HOST_SESSION_ID")
        sessions.plan_add(session.id, "part two")
        assert main(["session", "next", "--id", session.id, "--json"]) == 0
        doc = _json(capsys)
        order = starter.orders[0]
        assert (order.session_id, order.final, order.pid) == (session.id, False, 4242)
        assert doc["started"] is True and doc["order"]["session_id"] == session.id

    def test_keep_open_keeps_the_window(self, project, monkeypatch, capsys, starter, closer):
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", "host-9")
        sessions = _sessions(project)
        session = sessions.start("more")
        monkeypatch.delenv("INVARIANT_HOST_SESSION_ID")
        sessions.plan_add(session.id, "part two")
        assert main(["session", "next", "--id", session.id, "--keep-open"]) == 0
        assert starter.orders[0].end is False

    def test_wait_runs_it_here(self, project, monkeypatch, capsys, starter, closer):
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", "host-9")
        sessions = _sessions(project)
        session = sessions.start("more")
        monkeypatch.delenv("INVARIANT_HOST_SESSION_ID")
        sessions.plan_add(session.id, "part two")
        ran = []
        monkeypatch.setattr(cli_main, "run_hand_over",
                            lambda order: ran.append(order) or session_next.Result(
                                outcome=None, lines=["launched demo-more"],
                                successor={"name": "demo-more", "pid": 5}, session="s"))
        assert main(["session", "next", "--id", session.id, "--wait"]) == 0
        assert ran and starter.orders == []
        assert "launched demo-more" in capsys.readouterr().out


class TestQueuePrune:
    def test_it_needs_triage(self, project, capsys):
        assert main(["queue", "prune"]) == 2

    def test_it_removes_the_triage_entries(self, project, capsys):
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as queue:
            queue.add("work", added_by="user")
            queue.add("triage Q1", added_by="oracle", triage_of="Q1")
        assert main(["queue", "prune", "--triage", "--json"]) == 0
        doc = _json(capsys)
        assert doc["removed"] == [{"entry": "Q2", "ref": "triage Q1"}]
        assert [e["id"] for e in doc["entries"]] == ["Q1"]

    def test_nothing_to_prune(self, project, capsys):
        assert main(["queue", "prune", "--triage"]) == 0
        assert "nothing to prune" in capsys.readouterr().out


# -- the shipped words ----------------------------------------------------------------------------


class TestTheAgents:
    def test_the_reviewer_names_the_hand_over(self):
        root = Path(cli_main.__file__).resolve().parent.parent / "data" / "agents"
        text = (root / "compliance-reviewer.md").read_text(encoding="utf-8")
        assert "invariant session next" in text
        assert "the oracle starts it" not in text
        for path in root.glob("*.md"):
            assert "close-host" not in path.read_text(encoding="utf-8"), path.name


# -- the real hands' joins (cli/session_next.CliHandOverHands) ---------------------------------


class FakeStep:
    def __init__(self):
        self.calls: list[tuple] = []

    def session_start(self, key, name, root, candidate, settings, session, now):
        self.calls.append(("start", candidate.entry, candidate.resumes, session))
        return {"id": "C3", "entry": candidate.entry or "Q51", "reserved": True}

    def session_launched(self, key, claim, opened, now, error=None):
        self.calls.append(("launched", opened, error))

    def session_bound(self, key, claim, session):
        self.calls.append(("bound", session))

    def session_failed(self, key, claim, reason, now, detail=None):
        self.calls.append(("failed", reason, detail))


class FakeQueue:
    def __init__(self):
        self.calls: list[tuple] = []
        #: What the domain tells the user (ADR-037 D32); nothing by default.
        self.told: list[str] = []

    def add_continuation(self, session_id, name, brief):
        self.calls.append(("continue", session_id, name, brief))
        return type("E", (), {"id": "Q9"})()

    def mark(self, entry, state, session=None, reason=None):
        self.calls.append(("mark", entry, state, session, reason))


class FakeSessions:
    def __init__(self, by_host):
        self.by_host = by_host

    def by_host_session(self, host):
        sid = self.by_host.get(host)
        return type("S", (), {"id": sid})() if sid else None


def _parts(session=None, limits=None, queue_=None, start=None, host_of=None, typed=None,
           notices=None, recorded=None, facts=(None, "ttys002"), by_host=None,
           settings=None, notify_error=None, type_error=None, end_process=None):
    from invariant.cli.session_next import HandOverParts

    session = session or type("S", (), {"state": "torn_down", "plan_open": [], "id": "s0",
                                         "name": "work-s0"})()
    inputs = type("I", (), {"queue": _queue("IDEA_1"), "ready": [],
                            "settings": settings or ChainSettings(),
                            "unreproduced": {}, "items": None})()
    step, queue = FakeStep(), queue_ or FakeQueue()
    typed = typed if typed is not None else []
    notices = notices if notices is not None else []
    recorded = recorded if recorded is not None else []

    def notify(line):
        if notify_error:
            raise notify_error
        notices.append(line)

    def type_line(tty, line):
        if type_error:
            raise type_error
        typed.append((tty, line))
        return ("typed", "")

    parts = HandOverParts(
        key=KEY, name="demo", root="/work/demo", session=lambda: session,
        machine=type("M", (), {"terminal": ("torn_down", "abandoned")})(),
        sessions=lambda: FakeSessions(by_host or {}), queue=lambda: queue, step=step,
        limits=lambda: limits or {}, inputs=lambda: inputs,
        start=start or (lambda key, label, prompt, entry=None: {"name": f"demo-{label}", "pid": 7,
                                                    "prompt": prompt}),
        host_of=host_of or (lambda pid: "h-new"), alive=lambda pid: True,
        end_process=end_process or (lambda pid: [f"ended {pid}"]),
        end_window=lambda order: ("ended", ["ended it"]),
        facts=lambda pid: facts, type=type_line, notify=notify,
        record=recorded.append, continue_prompt="resume {session}", clock=lambda: NOON)
    return parts, step, queue


class TestTheRealHands:
    def test_choose_takes_the_queue_for_a_landed_session(self):
        parts, _, _ = _parts()
        verdict = session_next.CliHandOverHands(parts).choose(_order())
        assert verdict.verdict == "start" and verdict.candidate.ref == "IDEA_1"

    def test_choose_continues_a_session_with_deliverables_open(self):
        live = type("S", (), {"state": "working", "plan_open": [{"n": 2}], "id": "s0",
                              "name": "work-s0"})()
        parts, _, _ = _parts(session=live)
        verdict = session_next.CliHandOverHands(parts).choose(_order(final=False))
        assert verdict.candidate.resumes == "s0" and verdict.candidate.brief == "resume work-s0"

    def test_choose_reads_the_limits(self):
        parts, _, _ = _parts(limits={"paused": "lunch"})
        assert session_next.CliHandOverHands(parts).choose(_order()).verdict == "paused"

    def test_claim_and_launch_a_queue_entry(self):
        parts, step, _ = _parts()
        hands = session_next.CliHandOverHands(parts)
        candidate = Candidate("queue", "IDEA_1", entry="Q1")
        assert hands.claim(_order(), candidate)["entry"] == "Q1"
        opened = hands.launch(candidate)
        assert opened["name"] == "demo-IDEA_1" and "IDEA_1" in opened["prompt"]
        hands.launched({"id": "C3"}, opened, None)
        assert step.calls[0] == ("start", "Q1", None, "s0abc")
        assert step.calls[1][0] == "launched"

    def test_claim_and_launch_a_continuation(self):
        parts, step, queue = _parts()
        hands = session_next.CliHandOverHands(parts)
        candidate = Candidate("queue", "work-s0", brief="resume work-s0", resumes="s0")
        claim = hands.claim(_order(), candidate)
        assert queue.calls == [("continue", "s0", "work-s0", "resume work-s0")]
        assert step.calls[0] == ("start", "Q9", "s0", "s0abc") and claim["entry"] == "Q9"
        assert hands.launch(candidate)["prompt"] == "resume work-s0"

    def test_bound_names_the_new_session_not_the_finished_one(self):
        parts, _, _ = _parts(by_host={"h-new": "s2"})
        hands = session_next.CliHandOverHands(parts)
        queue_start = Candidate("queue", "IDEA_1", entry="Q1")
        assert hands.bound(_order(), queue_start, {"pid": 7}) == "s2"
        assert hands.bound(_order(), queue_start, {"pid": None}) is None
        parts.host_of = lambda pid: None
        assert hands.bound(_order(), queue_start, {"pid": 7}) is None
        parts.host_of = lambda pid: "h-new"
        parts.sessions = lambda: FakeSessions({"h-new": "s0abc"})
        assert hands.bound(_order(), queue_start, {"pid": 7}) is None
        parts.sessions = lambda: FakeSessions({})
        assert hands.bound(_order(), queue_start, {"pid": 7}) is None

    def test_bound_for_a_continuation_is_the_resumed_session(self):
        parts, _, _ = _parts(by_host={"h-new": "s0"})
        hands = session_next.CliHandOverHands(parts)
        own = Candidate("queue", "work-s0", resumes="s0")
        assert hands.bound(_order(), own, {"pid": 7}) == "s0"
        parts.sessions = lambda: FakeSessions({"h-new": "other"})
        assert hands.bound(_order(), own, {"pid": 7}) is None

    def test_settle_marks_the_entry(self):
        parts, step, queue = _parts()
        hands = session_next.CliHandOverHands(parts)
        hands.settle(_order(), {"entry": "Q1"}, Candidate("queue", "IDEA_1", entry="Q1"), "s2",
                     {"name": "demo-IDEA_1"})
        hands.settle(_order(), {"entry": "Q9"}, Candidate("queue", "w", resumes="s0"), "s0",
                     {"name": "demo-w"})
        assert queue.calls == [("mark", "Q1", "started", "s2", None),
                               ("mark", "Q9", "done", None, "resumed in demo-w")]
        assert step.calls == [("bound", "s2"), ("bound", "s0")]

    def test_close_fail_and_end(self):
        def refuse(pid):
            raise InvariantError("still running")

        parts, step, _ = _parts(end_process=refuse)
        hands = session_next.CliHandOverHands(parts)
        hands.close({"pid": 7})
        hands.close({"pid": None})
        assert "was not ended: still running" in parts.said[-1]
        hands.fail(_order(), {"id": "C3"}, Candidate("queue", "x"), "unbound", "twice")
        assert step.calls[-1] == ("failed", "unbound", "twice")
        assert hands.end_window(_order()) == ("ended", ["ended it"])
        assert hands.alive(7) is True

    def test_tell_notifies_and_types_into_the_window(self):
        typed, notices = [], []
        parts, _, _ = _parts(typed=typed, notices=notices)
        hands = session_next.CliHandOverHands(parts)
        hands.tell(_order(), "hello")
        assert notices == ["hello"] and typed == [("ttys002", "hello")]
        hands.tell(_order(pid=None), "no window")
        assert notices[-1] == "no window" and len(typed) == 1

    def test_a_told_line_is_typed_as_one_line(self):
        typed = []
        parts, _, _ = _parts(typed=typed)
        session_next.CliHandOverHands(parts).tell(_order(), "did not start:\n    claude x")
        assert typed == [("ttys002", "did not start: claude x")]

    def test_tell_says_what_it_could_not_do(self):
        parts, _, _ = _parts(notify_error=OSError("no banner"), facts=(None, None))
        hands = session_next.CliHandOverHands(parts)
        hands.tell(_order(), "hello")
        assert any("notice was not sent" in line for line in parts.said)
        assert any("tab cannot be found" in line for line in parts.said)
        parts2, _, _ = _parts(type_error=RuntimeError("locked"))
        session_next.CliHandOverHands(parts2).tell(_order(), "hello")
        assert any("not typed (failed: locked)" in line for line in parts2.said)

    def test_ask_names_close_host_with_the_windows_facts(self):
        typed = []
        parts, _, _ = _parts(typed=typed, facts=("START", "ttys002"))
        hands = session_next.CliHandOverHands(parts)
        hands.ask(_order(), Candidate("queue", "IDEA_1", entry="Q1"), {"name": "demo-IDEA_1"})
        line = typed[0][1]
        assert "demo-IDEA_1 is running" in line
        assert "invariant oracle close-host h-1 --pid 4242 --start START --tty ttys002" in line

    def test_record_writes_and_never_raises(self):
        recorded = []
        parts, _, _ = _parts(recorded=recorded)
        hands = session_next.CliHandOverHands(parts)
        hands.record(_order(), "ended")
        assert recorded == ["ended"]

        def boom(outcome):
            raise OSError("disk full")

        parts.record = boom
        hands.record(_order(), "ended")
        assert "could not be recorded" in parts.said[-1]

    def test_the_settings_are_read_once_when_choose_did_not(self):
        parts, _, _ = _parts(settings=ChainSettings(prompt="go {ref}"))
        hands = session_next.CliHandOverHands(parts)
        assert hands.launch(Candidate("queue", "IDEA_1", entry="Q1"))["prompt"] == "go IDEA_1"


class TestTheCompositionRoot:
    def test_an_unregistered_project_is_refused(self, project, monkeypatch):
        class Index:
            home = Path("/nowhere")

            def get(self, key):
                return None

        monkeypatch.setattr(cli_main, "_project_index", lambda: Index())
        with pytest.raises(UsageError, match="not registered with the oracle"):
            cli_main._hand_over_hands(_order(root=str(project)))

    def test_the_real_hands_are_joined(self, project, monkeypatch):
        sid = _sessions(project).start("work").id
        hands, bind_wait = cli_main._hand_over_hands(_order(root=str(project), session_id=sid))
        parts = hands.parts
        assert bind_wait == 600 and parts.name == "demo"
        assert parts.session().id == sid
        assert parts.limits()["paused"] is None
        assert parts.inputs().settings.bind_wait == 600
        assert parts.facts(4242) == (None, None)
        assert parts.end_process(4242) == ["process 4242 is not Claude; nothing was ended"]
        parts.notify("hello")
        missing = SessionDomain  # the record's absence is refused too
        assert missing is not None
        parts_missing, _ = cli_main._hand_over_hands(_order(root=str(project),
                                                            session_id="nosuch"))
        with pytest.raises(UsageError, match="not on record"):
            parts_missing.parts.session()

    def test_run_hand_over_runs_the_command_with_the_real_hands(self, monkeypatch):
        calls = []

        class Hands:
            parts = type("P", (), {"said": ["told"], "failover": 2})()

        monkeypatch.setattr(cli_main, "_hand_over_hands", lambda order: (Hands(), 30))

        class Command:
            def __init__(self, order, hands, bind_wait, failover=0):
                calls.append((bind_wait, failover))

            def run(self):
                return session_next.Result(outcome=ENDED, lines=["ran"])

        monkeypatch.setattr(session_next, "HandOver", Command)
        result = cli_main.run_hand_over(_order())
        assert calls == [(30, 2)] and result.lines == ["ran", "told"]

    def test_the_probe_reads_the_hosts_records(self, monkeypatch):
        from invariant.hosts import claude_code_launch as launch

        monkeypatch.setattr(launch.ClaudeCodeProbe, "host_processes", lambda self: [
            launch.HostProcessRecord(session_id="h-9", pid=9)])
        host_of = cli_main._hand_over_probe()
        assert host_of(9) == "h-9" and host_of(10) is None
