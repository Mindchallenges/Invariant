"""ADR-027 ruling 23 (BUG_162): a work-free session yields, and the user closes an entry.

D73: an abandoned chained session that did no work yields its entry back to
its place, with no failed mark, triage or retry. D74: ``oracle chain yield``
does it on purpose. D75: ``requeue`` takes a position, and Retry names 1.
D76: ``queue done`` closes an entry by the user's ruling. D77: the triage
brief names only the failed entry; ``queue remove --retry-of`` and ``queue add
--retry-of`` find and link a retry from it, and ``{retry}`` is retired.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import pytest
from chain_shape import as_one, only

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import queue as record
from invariant.core.errors import InvariantError, ManifestError, UsageError
from invariant.core.manifest import Manifest
from invariant.core.queue import Queue
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain
from invariant.oracle import chain, chainstep
from invariant.oracle.chain import ChainSettings
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.notify import RecordingNotifier

NOON = time.mktime((2026, 11, 28, 12, 0, 0, 0, 0, -1))
KEY = "/state/demo"


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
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


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def _domain(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


def _json(capsys) -> dict:
    return json.loads(capsys.readouterr().out)


def _ledger(home: Path) -> dict:
    return json.loads((home / "oracle" / "chain.json").read_text())


# -- the record: what work-free means (D73) ----------------------------------------


class TestWorkFree:
    def _session(self, project):
        assert main(["session", "start", "work"]) == 0
        return cli_main.Context().sessions.list()[0].id

    def test_a_registered_session_is_work_free(self, project):
        sid = self._session(project)
        assert chain.work_free(str(project), sid) is True

    def test_abandoned_from_registered_is_work_free(self, project):
        sid = self._session(project)
        assert main(["session", "transition", "--id", sid, "abandoned"]) == 0
        assert chain.work_free(str(project), sid) is True
        # session_end still answers abandoned; the step asks work_free of it
        assert chain.session_end(str(project), sid) == chain.END_ABANDONED

    def test_abandoned_after_isolating_is_not(self, project):
        sid = self._session(project)
        assert main(["session", "isolate", "--id", sid, "--execute"]) == 0
        assert chain.work_free(str(project), sid) is False
        assert main(["session", "transition", "--id", sid, "abandoned"]) == 0
        assert chain.work_free(str(project), sid) is False

    def test_a_plan_or_a_file_is_work(self, project):
        sid = self._session(project)
        sessions = cli_main.Context().sessions
        session = sessions.get(sid)
        session.plan = [{"n": 1, "text": "x", "state": "open"}]
        sessions._save(session)
        assert chain.work_free(str(project), sid) is False
        session.plan = []
        session.files = ["src/x.py"]
        sessions._save(session)
        assert chain.work_free(str(project), sid) is False

    def test_a_missing_record_is_not(self, project):
        assert chain.work_free(str(project), "nosuch") is False

    def test_the_rows_into_the_abandon_state_decide(self):
        class Machine:
            initial = "registered"

            @staticmethod
            def states_with_role(role):
                return ("abandoned",)

        class S:
            worktree = branch = None

            def __init__(self, state, history):
                self.state, self.history = state, history
                self.plan, self.files = [], []

        machine = Machine()
        assert chain._work_free(S("working", []), machine) is False
        assert chain._work_free(S("abandoned", []), machine) is False
        # a standstill row into the same state is passed over
        assert chain._work_free(S("abandoned", [
            {"from": "registered", "to": "abandoned"},
            {"from": "abandoned", "to": "abandoned"}]), machine) is True
        assert chain._work_free(S("abandoned", [
            {"from": "isolated", "to": "abandoned"}]), machine) is False


# -- the step: following a work-free abandon (D73) ---------------------------------


class Hands:
    def __init__(self, requeue=True):
        self.calls: list[tuple] = []
        self.with_requeue = requeue
        self.requeue_error: Exception | None = None
        self.close_error: Exception | None = None

    def start(self, key, label, prompt, entry=None):
        self.calls.append(("start", key, label))
        return {"name": f"demo-{label}", "pid": 4242}

    def begin(self, key, entry, ref):
        self.calls.append(("begin", key, entry, ref))
        return entry

    def mark(self, key, entry, state, session=None, reason=None):
        self.calls.append(("mark", key, entry, state, session, reason))

    def fail(self, key, entry, reason):
        self.calls.append(("fail", key, entry, reason))

    def close(self, host):
        self.calls.append(("close", host.get("pid")))
        if self.close_error is not None:
            raise self.close_error
        return ["closed it"]

    def requeue(self, key, entry, to=None):
        self.calls.append(("requeue", key, entry, to))
        if self.requeue_error is not None:
            raise self.requeue_error
        return entry

    def kinds(self):
        return [c[0] for c in self.calls]

    def as_hands(self):
        return ChainHands(start=self.start, begin=self.begin, mark=self.mark, fail=self.fail,
                          close=self.close,
                          requeue=self.requeue if self.with_requeue else None)


class Inputs:
    def __init__(self, queue=None):
        self.queue = queue if queue is not None else Queue()
        self.ready = []
        self.settings = ChainSettings()


def _doc(rows=()):
    return {"projects": [{"project": {"key": KEY, "name": "demo", "root": "/work/demo"},
                          "rows": list(rows)}]}


def _row(session="s9"):
    return {"kind": "session", "session_id": session, "name": "work", "state": "registered",
            "hosts": [{"host_session_id": "h1", "launched_name": "demo-work", "pid": 4242,
                       "alive": True, "tty": "ttys004", "process_start": "x"}]}


def _start(step, queue):
    """The user's start of the queue's head: the only start the step follows that a
    session did not hand over (ADR-038 ruling 1)."""
    from invariant.oracle import chain

    step.start_now(KEY, "demo", "/work/demo", chain.entry_candidate(queue.entries[0]),
                   chain.ChainSettings(), NOON)


def _bound(home, hands, end="abandoned", work_free=True, triage=False, notifier=None,
           work_free_error=None):
    queue = Queue()
    queue.add("work", added_by="user", triage_of="Q7" if triage else None)
    holder = {"inputs": Inputs(queue), "end": "live"}

    def free(root, sid):
        if work_free_error is not None:
            raise work_free_error
        return work_free

    step = ChainStep(home, hands.as_hands(), notifier or RecordingNotifier(),
                     reader=lambda root: holder["inputs"],
                     session_end=lambda root, sid: holder["end"],
                     pid_alive=lambda pid: True, log=lambda message: None,
                     work_free=free)
    _start(step, queue)
    holder["inputs"] = Inputs()
    step.step(_doc([_row()]), NOON + 10)
    holder["end"] = end
    return step


class TestTheYield:
    def test_a_work_free_abandon_puts_the_entry_back_at_its_place(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step = _bound(home, hands, notifier=notifier)
        actions = step.step(_doc(), NOON + 60)
        assert [a["action"] for a in actions] == ["yielded"]
        assert "back on the queue at its place" in actions[0]["detail"]
        assert ("requeue", KEY, "Q1", None) in hands.calls
        assert "fail" not in hands.kinds()
        state = as_one(_ledger(home)["projects"][KEY])
        assert state["current"] is None and state["paused"] is None
        assert state["released"] == ["s9"]
        assert (state["starts"][-1]["outcome"], state["starts"][-1]["detail"]) == (
            "yielded", chainstep.YIELDED)
        sent = [n for n in notifier.sent if n.subtitle == "chain yielded"]
        assert len(sent) == 1 and sent[0].sound is None

    def test_a_triage_that_yields_pauses_nothing(self, home):
        hands = Hands()
        step = _bound(home, hands, triage=True)
        assert [a["action"] for a in step.step(_doc(), NOON + 60)] == ["yielded"]
        assert _ledger(home)["projects"][KEY]["paused"] is None

    def test_an_abandon_after_work_is_still_a_failure(self, home):
        hands = Hands()
        step = _bound(home, hands, work_free=False)
        actions = step.step(_doc(), NOON + 60)
        assert [a["action"] for a in actions] == ["failed"]
        assert ("fail", KEY, "Q1", "the session was abandoned") in hands.calls
        assert "requeue" not in hands.kinds()

    def test_a_record_that_cannot_be_read_is_a_failure(self, home):
        hands = Hands()
        step = _bound(home, hands, work_free_error=OSError("gone"))
        assert [a["action"] for a in step.step(_doc(), NOON + 60)] == ["failed"]

    def test_hands_without_requeue_mark_it_queued(self, home):
        hands = Hands(requeue=False)
        step = _bound(home, hands)
        assert [a["action"] for a in step.step(_doc(), NOON + 60)] == ["yielded"]
        assert ("mark", KEY, "Q1", "queued", None, None) in hands.calls

    def test_a_requeue_that_fails_is_logged_and_the_start_still_yields(self, home):
        hands = Hands()
        hands.requeue_error = InvariantError("locked")
        logged = []
        step = _bound(home, hands)
        step.log = logged.append
        assert [a["action"] for a in step.step(_doc(), NOON + 60)] == ["yielded"]
        assert any("could not requeue Q1" in line for line in logged)

    def test_the_real_step_reads_the_real_record(self, home, project):
        """The default seam is chain.work_free: no root never reads as work-free."""
        step = ChainStep(home, Hands().as_hands(), None)
        assert step.work_free is chain.work_free
        assert step._set_aside("", "s9") is False


# -- the user's yield (D74) and Retry's position (D75) -----------------------------


class TestYieldStart:
    def test_yield_closes_the_window_and_requeues_at_the_position(self, home):
        hands = Hands()
        step = _bound(home, hands, end="live")
        actions = step.yield_start(KEY, "demo", "/work/demo", _row()["hosts"][0], 3)
        assert [a["action"] for a in actions] == ["yielded"]
        assert "closed it" in actions[0]["detail"]
        assert "at position 3" in actions[0]["detail"]
        assert ("close", 4242) in hands.calls
        assert ("requeue", KEY, "Q1", 3) in hands.calls
        state = as_one(_ledger(home)["projects"][KEY])
        assert state["current"] is None and state["released"] == ["s9"]
        assert state["starts"][-1]["detail"] == chainstep.YIELDED_BY_USER

    def test_a_gone_window_is_said(self, home):
        hands = Hands()
        step = _bound(home, hands, end="live")
        actions = step.yield_start(KEY, "demo", "/work/demo", None, None)
        assert "its window had already closed" in actions[0]["detail"]
        assert "close" not in hands.kinds()

    def test_refused_without_a_start_a_session_or_with_work(self, home):
        hands = Hands()
        step = _bound(home, hands, end="live", work_free=False)
        with pytest.raises(InvariantError, match="did work"):
            step.yield_start(KEY, "demo", "/work/demo", None, None)
        with pytest.raises(InvariantError, match="no chained start"):
            step.yield_start("/state/other", "other", "/x", None, None)
        assert "close" not in hands.kinds() and "requeue" not in hands.kinds()

    def test_refused_while_no_session_is_bound(self, home):
        queue = Queue()
        queue.add("work", added_by="user")
        hands = Hands()
        holder = {"inputs": Inputs(queue)}
        step = ChainStep(home, hands.as_hands(), RecordingNotifier(),
                         reader=lambda root: holder["inputs"],
                         session_end=lambda root, sid: "live", pid_alive=lambda pid: True,
                         log=lambda message: None, work_free=lambda root, sid: True)
        _start(step, queue)
        with pytest.raises(InvariantError, match="no session bound yet"):
            step.yield_start(KEY, "demo", "/work/demo", None, None)

    def test_a_start_that_moved_on_while_closing_is_refused(self, home):
        hands = Hands()
        step = _bound(home, hands, end="live")

        def close(host):
            ledger = _ledger(home)
            ledger["projects"][KEY]["current"][0]["id"] = "C99"
            (home / "oracle" / "chain.json").write_text(json.dumps(ledger))
            return ["closed it"]

        hands.close = close
        step.hands = hands.as_hands()
        with pytest.raises(InvariantError, match="moved on"):
            step.yield_start(KEY, "demo", "/work/demo", _row()["hosts"][0], None)

    def test_the_stall_retry_is_withdrawn(self, home):
        """ADR-038 D7: Retry left with the stall's verbs; the yield and the
        user's done stay."""
        assert not hasattr(ChainStep, "stall_action")


class TestDropDone:
    def test_the_followed_start_is_let_go(self, home):
        step = _bound(home, Hands(), end="live")
        dropped = step.drop_done(KEY, "Q1", "done by the user's ruling: no repro")
        assert dropped == {"entry": "Q1", "ref": "work", "session": "s9"}
        state = as_one(_ledger(home)["projects"][KEY])
        assert state["current"] is None and state["released"] == ["s9"]
        assert (state["starts"][-1]["outcome"], state["starts"][-1]["detail"]) == (
            "done", "done by the user's ruling: no repro")

    def test_another_entry_is_left_alone(self, home):
        step = _bound(home, Hands(), end="live")
        assert step.drop_done(KEY, "Q2", "x") is None
        assert only(_ledger(home)["projects"][KEY]["current"])["entry"] == "Q1"


# -- the queue: done, the retry's link (D76, D77) -----------------------------------


class TestQueueDone:
    def test_a_queued_entry_is_closed_by_the_ruling(self, project):
        domain = _domain(project)
        domain.add("work")
        entry = domain.done("Q1", "no repro on the device")
        assert (entry.state, entry.reason) == (
            "done", "done by the user's ruling: no repro on the device")
        assert [e.id for e in domain.list().entries] == ["Q1"]

    def test_a_started_entry_too(self, project):
        domain = _domain(project)
        domain.add("work")
        domain.begin("Q1", "work")
        assert domain.done("Q1", "ruled").state == "done"

    def test_done_or_failed_is_refused(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.add("b")
        domain.done("Q1", "ruled")
        domain.fail("Q2", "gone")
        for entry in ("Q1", "Q2"):
            with pytest.raises(UsageError, match="already"):
                domain.done(entry, "again")

    def test_the_reason_is_one_line(self, project):
        domain = _domain(project)
        domain.add("work")
        with pytest.raises(InvariantError):
            domain.done("Q1", "two\nlines")
        assert domain.list().find("Q1").state == "queued"


def _legacy_fail(domain, entry_id: str, reason: str) -> None:
    """A failure as ADR-027 ruling 9 left it on the queue, before ADR-038 ruling 5:
    the entry failed, one retry of its work at the head and the triage in front
    of it. The retry verbs still read and edit such a queue."""
    with domain._editing("fail", entry_id) as queue:
        failed = queue.mark(entry_id, "failed", reason=reason)
        queue.add(failed.ref, added_by="oracle", brief=failed.brief, at=1, mode=failed.mode,
                  retry_of=failed.retry_of or failed.id, waits_on=failed.waits_on)
        queue.add(f"triage {failed.id}", added_by="oracle", brief=f"triage {failed.id}",
                  at=1, triage_of=failed.id)


class TestTheRetryLink:
    def _failed(self, project):
        domain = _domain(project)
        domain.add("work", brief="do the work")
        domain.begin("Q1", "work")
        _legacy_fail(domain, "Q1", "gone")
        return domain  # Q2 the retry, Q3 the triage

    def test_the_triage_brief_names_only_the_failed_entry(self, project):
        domain = self._failed(project)
        triage = domain.list().find("Q3")
        assert triage.brief == "triage Q1"

    def test_live_retry_follows_queue_edits(self, project):
        domain = self._failed(project)
        queue = domain.list()
        assert record.live_retry(queue, "Q1").id == "Q2"
        domain.move("Q2", 3)
        assert record.live_retry(domain.list(), "Q1").id == "Q2"
        domain.mark("Q2", "done")
        assert record.live_retry(domain.list(), "Q1") is None

    def test_remove_by_retry_of(self, project):
        domain = self._failed(project)
        assert domain.remove_retry("Q1").id == "Q2"
        with pytest.raises(UsageError, match="no queued or started entry retries Q1"):
            domain.remove_retry("Q1")

    def test_remove_by_retry_of_refuses_one_waited_on(self, project):
        domain = self._failed(project)
        domain.add("later", waits_on=["Q2"])
        with pytest.raises(UsageError, match="waits on it"):
            domain.remove_retry("Q1")

    def test_a_retry_added_again_keeps_its_link_and_the_work(self, project):
        domain = self._failed(project)
        domain.remove_retry("Q1")
        entry = domain.add("work", retry_of="Q1", at=2)
        assert (entry.retry_of, entry.brief) == ("Q1", "do the work")
        assert record.live_retry(domain.list(), "Q1").id == entry.id

    def test_a_retry_of_a_retry_names_the_first_entry(self, project):
        domain = self._failed(project)
        domain.begin("Q2", "work")
        domain.fail("Q2", "gone again")
        entry = domain.add("work", retry_of="Q2", brief="other brief")
        assert (entry.retry_of, entry.brief) == ("Q1", "other brief")

    def test_add_retry_of_refusals(self, project):
        domain = self._failed(project)
        with pytest.raises(UsageError, match="already retries Q1"):
            domain.add("work", retry_of="Q1")
        domain.add("other")
        with pytest.raises(UsageError, match="not failed"):
            domain.add("another", retry_of="Q4")
        domain.remove_retry("Q1")
        with pytest.raises(UsageError, match="a retry is the same work"):
            domain.add("different", retry_of="Q1")
        with pytest.raises(UsageError, match="no entry"):
            domain.add("work", retry_of="Q99")

    def test_waits_and_mode_are_carried(self, project):
        domain = _domain(project)
        domain.add("dep")
        domain.add("work", mode="propose", waits_on=["Q1"])
        domain.begin("Q2", "work")
        domain.fail("Q2", "gone")
        entry = domain.add("work", retry_of="Q2")
        assert (entry.mode, entry.waits_on) == ("propose", ["Q1"])


class TestTheTemplate:
    def test_the_triage_template_is_withdrawn(self, tmp_path):
        """ADR-038 ruling 5: the triage prompt is refused, naming the ruling."""
        with pytest.raises(ManifestError, match="ADR-038 ruling 5"):
            Manifest.from_raw({"oracle": {"chain": {"triage_prompt": "drop {retry}"}}},
                              root=tmp_path, path=tmp_path / "m.yaml", env={})

    def test_a_template_naming_retry_is_refused_in_the_chain_prompt(self, tmp_path):
        with pytest.raises(ManifestError, match=r"names \{retry\}, which is retired"):
            Manifest.from_raw({"oracle": {"chain": {"prompt": "drop {retry}"}}},
                              root=tmp_path, path=tmp_path / "m.yaml", env={})


# -- the CLI ------------------------------------------------------------------------


def _current(project, entry="Q1", session="s9"):
    home = Path(os.environ["INVARIANT_HOME"])
    key = cli_main._project_index().match("demo").key
    (home / "oracle").mkdir(exist_ok=True)
    (home / "oracle" / "chain.json").write_text(json.dumps({"version": 1, "projects": {
        key: {"current": {"id": "C1", "state": "running", "entry": entry, "ref": "work",
                          "name": "demo-work", "pid": 4242, "session": session},
              "starts": [{"id": "C1", "entry": entry}]}}}))
    return home, key


class TestTheCli:
    def test_queue_done_on_a_started_entry_lets_the_chain_go(self, project, capsys):
        _domain(project).add("work")
        _domain(project).begin("Q1", "work")
        home, key = _current(project)
        capsys.readouterr()
        assert main(["queue", "done", "Q1", "--reason", "no repro", "--json"]) == 0
        out = _json(capsys)
        assert out["done"]["state"] == "done"
        assert out["dropped"]["session"] == "s9"
        state = as_one(_ledger(home)["projects"][key])
        assert state["current"] is None and state["released"] == ["s9"]
        assert main(["queue", "done", "Q1", "--reason", "again"]) == 2
        assert "already" in capsys.readouterr().err

    def test_queue_done_on_a_queued_entry_drops_nothing(self, project, capsys):
        _domain(project).add("work")
        capsys.readouterr()
        assert main(["queue", "done", "Q1", "--reason", "ruled"]) == 0
        assert "done Q1: work (done by the user's ruling: ruled)" in capsys.readouterr().out

    def test_queue_done_of_an_unindexed_project_marks_alone(self, project, monkeypatch):
        _domain(project).add("work")
        _domain(project).begin("Q1", "work")

        class Index:
            home = Path(os.environ["INVARIANT_HOME"])

            @staticmethod
            def match(selector):
                raise UsageError("not registered")

        monkeypatch.setattr(cli_main, "_project_index", lambda: Index())
        assert cli_main._chain_drop_done(Manifest.locate(project),
                                         _domain(project).list().find("Q1")) is None

    def test_queue_remove_and_add_by_retry_of(self, project, capsys):
        domain = _domain(project)
        domain.add("work")
        domain.begin("Q1", "work")
        _legacy_fail(domain, "Q1", "gone")
        capsys.readouterr()
        assert main(["queue", "list"]) == 0
        listed = capsys.readouterr().out
        assert "(retry of Q1)" in listed and "(triage of Q1)" in listed
        assert main(["queue", "remove", "--retry-of", "Q1", "--if-queued-at", "2"]) == 2
        capsys.readouterr()
        assert main(["queue", "remove", "--retry-of", "Q1"]) == 0
        assert "removed Q2: work" in capsys.readouterr().out
        assert main(["queue", "add", "work", "--retry-of", "Q1", "--json"]) == 0
        assert _json(capsys)["entry"]["retry_of"] == "Q1"
        assert main(["queue", "remove", "Q4"]) == 0

    def test_chain_yield_abandons_a_work_free_session(self, project, capsys, monkeypatch):
        domain = _domain(project)
        domain.add("first")
        domain.add("work")
        domain.begin("Q2", "work")
        assert main(["session", "start", "work"]) == 0
        sid = cli_main.Context().sessions.list()[0].id
        home, key = _current(project, entry="Q2", session=sid)
        host = {"host_session_id": "h1", "pid": 4242, "alive": True, "tty": "t",
                "process_start": "x"}
        closed = []
        monkeypatch.setattr(cli_main, "_chain_session_host", lambda index, entry, current: host)
        monkeypatch.setattr(cli_main, "_chain_closer",
                            lambda index: lambda h: closed.append(h["pid"]) or ["closed it"])
        capsys.readouterr()
        assert main(["oracle", "chain", "yield", "demo", "--to", "1", "--json"]) == 0
        out = _json(capsys)
        assert out["abandoned"] == sid and out["actions"][0]["action"] == "yielded"
        assert closed == [4242]
        entries = _domain(project).list().entries
        assert [e.id for e in entries] == ["Q2", "Q1"]
        assert entries[0].state == "queued"
        assert cli_main.Context().sessions.get(sid).state == "abandoned"
        assert only(_ledger(home)["projects"][key]["current"]) is None

    def test_a_yield_whose_session_cannot_be_written_names_what_is_left(
            self, project, capsys, monkeypatch):
        """The start is yielded for good, so running it again would not help (BUG_108)."""
        from invariant.core.errors import LockTimeout
        from invariant.domains.session import SessionDomain

        domain = _domain(project)
        domain.add("work")
        domain.begin("Q1", "work")
        assert main(["session", "start", "work"]) == 0
        sid = cli_main.Context().sessions.list()[0].id
        _current(project, session=sid)
        monkeypatch.setattr(cli_main, "_chain_session_host", lambda index, entry, current: {
            "host_session_id": "h1", "pid": 4242, "alive": True, "tty": "t", "process_start": "x"})
        monkeypatch.setattr(cli_main, "_chain_closer", lambda index: lambda h: ["closed it"])

        def busy(*_args, **_kwargs):
            raise LockTimeout("could not lock the record")

        monkeypatch.setattr(SessionDomain, "transition", busy)
        capsys.readouterr()
        assert main(["oracle", "chain", "yield", "demo"]) == 3
        assert f"invariant session transition abandoned --id {sid}" in capsys.readouterr().err

    def test_chain_yield_refusals(self, project, capsys, monkeypatch):
        assert main(["oracle", "chain", "yield", "demo"]) == 2
        assert "no chained start to yield" in capsys.readouterr().err
        domain = _domain(project)
        domain.add("work")
        domain.begin("Q1", "work")
        assert main(["session", "start", "work"]) == 0
        sid = cli_main.Context().sessions.list()[0].id
        _current(project, session=sid)
        monkeypatch.setattr(cli_main, "_chain_session_host", lambda index, entry, current: None)
        capsys.readouterr()
        assert main(["oracle", "chain", "yield", "demo", "--to", "5"]) == 2
        assert "outside the queue" in capsys.readouterr().err
        assert main(["session", "isolate", "--id", sid, "--execute"]) == 0
        capsys.readouterr()
        assert main(["oracle", "chain", "yield", "demo"]) == 2
        err = capsys.readouterr().err
        assert "did work" in err and "session transition --id" in err
        assert _domain(project).list().find("Q1").state == "started"

    def test_the_real_hands_requeue_at_a_position(self, project):
        hands = cli_main._real_chain_hands(cli_main._project_index())
        key = cli_main._project_index().match("demo").key
        for ref in ("a", "b"):
            _domain(project).add(ref)
        _domain(project).begin("Q1", "a")
        assert hands.requeue(key, "Q1", 2).state == "queued"
        assert [e.id for e in _domain(project).list().entries] == ["Q2", "Q1"]
