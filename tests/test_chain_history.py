"""The chain step tells when each start ended (ADR-045 D3, I5).

Every way a start ends is told once it is recorded, with the ledger's own word
for it. What listens here is the history itself, over the ledger the step
writes; the hands are the recorders of ``test_adr_046_ledger``.
"""

from __future__ import annotations

import pytest
from test_adr_046_ledger import KEY, NOON, _state, _Three

from invariant.core.queue import STARTED, Queue
from invariant.oracle.chain import Candidate, ChainSettings
from invariant.oracle.history import History


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "home"
    (path / "oracle").mkdir(parents=True)
    return path


@pytest.fixture
def history(home):
    return History(home)


def _told(history) -> list[tuple]:
    return [(e.start, e.entry, e.session, e.how, e.started) for e in history.read(KEY)]


def _three(home, history, **more) -> _Three:
    three = _Three(home, **more)
    three.step.ended, three.step.clock = history.note, lambda: NOON + 500
    return three


class TestEachEnd:
    def test_one_that_landed_one_that_failed_and_one_put_back(self, home, history):
        three = _three(home, history)
        three.ends.update(s1="done", s2="abandoned", s3="missing")
        three.step.work_free = lambda root, session: session == "s2"
        three.tick()
        assert _told(history) == [("C1", "Q1", "s1", "done", NOON),
                                  ("C2", "Q2", "s2", "yielded", NOON),
                                  ("C3", "Q3", "s3", "failed", NOON)]
        assert {e.ended for e in history.read(KEY)} == {NOON + 5}
        assert [s["outcome"] for s in _state(home)["starts"]] == ["done", "yielded", "failed"]

    def test_one_the_user_puts_back_or_says_is_done(self, home, history):
        three = _three(home, history)
        three.step.work_free = lambda root, session: True
        three.step.yield_start(KEY, "demo", "/work/demo", None, None, "Q1")
        three.step.drop_done(KEY, "Q2", "ruled")
        assert [(e.entry, e.how, e.ended) for e in history.read(KEY)] == [
            ("Q1", "yielded", NOON + 500), ("Q2", "done", NOON + 500)]

    def test_one_that_never_came_up_goes_back(self, home, history):
        three = _three(home, history, session=None, seen_alive_epoch=None)
        three.step.pid_alive = lambda pid: False
        three.tick(after=700)
        assert {(e.how, e.session) for e in history.read(KEY)} == {("let_go", None)}
        assert len(history.read(KEY)) == 3

    def test_one_nobody_follows_is_dated_by_its_own_row(self, home, history):
        """A continuation: its start is on the ledger, and the chain follows another."""
        queue = Queue()
        for ref in ("a", "b"):
            queue.add(ref, added_by="user")
            queue.mark(f"Q{len(queue.entries)}", STARTED, session=f"s{len(queue.entries) + 6}")
        three = _three(home, history, queue=queue)
        ledger = three.step.store.read("oracle/chain.json")
        ledger["projects"][KEY].update(current=[], starts=[
            {"id": "C7", "entry": "Q1", "session": "s7", "at": "2026-12-03T09:00:00+00:00"}])
        three.step.store.write("oracle/chain.json", ledger)
        three.ends.update(s7="done", s8="done")
        three.tick()
        first, second = history.read(KEY)
        assert (first.start, first.entry, first.how) == ("C7", "Q1", "done")
        assert first.started == 1796288400.0
        assert (second.start, second.entry, second.started) == ("s8", "Q2", None)


class TestToldTwice:
    def test_an_end_whose_ledger_could_not_be_written_counts_once(self, home, history):
        three = _three(home, history)
        three.ends.update(s1="done")
        write, three.step.store.write = three.step.store.write, _broken
        with pytest.raises(OSError):
            three.tick()
        three.step.store.write = write
        assert [e.entry for e in history.read(KEY)] == ["Q1"]
        three.tick(after=50)
        assert len(history.path(KEY).read_text().splitlines()) == 2
        ((entry, ended),) = history.of(KEY).items()
        assert (entry, ended.ended) == ("Q1", NOON + 55)


def _broken(*args, **kwargs):
    raise OSError("the disk is full")


class TestNobodyIsInItsWay:
    def test_a_step_with_none_works_as_before(self, home):
        three = _Three(home)
        assert three.step.ended is None
        three.ends.update(s1="done")
        assert ("done", "Q1 IDEA_1 landed (session s1 torn down)") in three.tick()

    def test_what_listens_can_fail_and_the_step_goes_on(self, home):
        three, said = _Three(home), []
        three.step.ended, three.step.log = _broken, said.append
        three.ends.update(s1="done")
        assert [a for a, _ in three.tick()] == ["done"]
        assert _state(home)["starts"][0]["outcome"] == "done"
        assert "when Q1 ended could not be kept: the disk is full" in "\n".join(said)

    def test_the_look_ahead_tells_nothing(self, home, history):
        queue = Queue()
        for n in (1, 2, 3):
            queue.add(f"IDEA_{n}", added_by="user", state=STARTED)
        three = _three(home, history, queue=queue)
        three.ends.update(s1="done")
        inputs = three.step.settled_inputs(KEY, "demo", "/work/demo", "s1", NOON)
        assert inputs.queue.find("Q1").state == "done"
        assert history.read(KEY) == ()


def test_a_continuation_that_never_came_up_is_told_by_its_own_start(home, history):
    three = _three(home, history)
    claim = three.step.session_start(
        KEY, "demo", "/work/demo", Candidate("queue", "demo-1", entry="Q9", resumes="s1"),
        ChainSettings(), "s1", NOON)
    assert claim["reserved"] is False
    three.step.session_failed(KEY, claim, "it never bound", NOON + 90)
    (told,) = history.read(KEY)
    assert (told.start, told.entry, told.how, told.started) == (claim["id"], "Q9", "failed", NOON)
