"""The queue verbs a stop's sheet runs (ADR-045 I7): ``queue unwait``, ``queue
retry``, ``queue remove`` with several entries, and ``--if-unchanged``; and
``queue model``, an entry's model and effort (ADR-045 I18B).

The record's own edits (``core/queue``), the operations under the lock
(``domains/queue``) and the commands (the plug-in ``cli/commands/queue``). A
refusal writes nothing: every one here compares the file before and after.
"""

from __future__ import annotations

import argparse
import json

import pytest
from built import begun, scratch
from test_adr_027_inc3 import (  # noqa: F401 - a fixture used by name
    _domain,
    _file,
    project,
)
from test_idea_087_signed_model_entries import EFFORTS, LADDER

from invariant.cli.commands import queue as verbs
from invariant.core import queue as record
from invariant.core.errors import InvariantError, UsageError
from invariant.core.modelline import ModelLine
from invariant.core.queue import QUEUED, Queue, queue_digest, retry_place
from invariant.core.signing import SigningRefused


def _labels(*refs: str) -> Queue:
    queue = Queue()
    for ref in refs:
        queue.add(ref, added_by="user")
    return queue


def _refused(domain, act, needle: str) -> str:
    """``act`` refused with ``needle``, and not one byte of the queue written."""
    before = domain.path.read_bytes()
    with pytest.raises(InvariantError, match=needle) as raised:
        act()
    assert domain.path.read_bytes() == before
    return str(raised.value)


# -- the record --------------------------------------------------------------------------


class TestTheRecordsEdits:
    def test_a_queue_is_the_one_that_was_asked_about_or_it_is_refused(self):
        queue = _labels("a", "b")
        digest = queue_digest(queue)
        queue.expect_unchanged(digest)
        queue.expect_unchanged(None)
        queue.move("Q2", 1)
        with pytest.raises(UsageError, match="changed since this was confirmed"):
            queue.expect_unchanged(digest)

    def test_one_wait_is_dropped_or_all_of_them(self):
        queue = _labels("a", "b", "c")
        queue.find("Q3").waits_on = ["Q1", "Q2"]
        assert queue.unwait("Q3", "Q1").waits_on == ["Q2"]
        assert queue.unwait("Q3").waits_on is None

    def test_a_retry_stands_where_the_first_that_waits_on_the_work_stands(self):
        queue = _labels("a", "b", "c", "d")
        queue.mark("Q1", "failed", reason="x")
        assert retry_place(queue, queue.find("Q1")) == 2
        queue.find("Q3").waits_on = ["Q1"]
        assert retry_place(queue, queue.find("Q1")) == 3

    def test_what_waits_on_the_first_try_counts_for_the_second_too(self):
        queue = _labels("a", "b", "c")
        queue.mark("Q1", "failed", reason="x")
        queue.find("Q3").waits_on = ["Q1"]
        again = queue.add("a", added_by="user", retry_of="Q1", state="failed", at=2)
        assert [e.id for e in queue.entries] == ["Q1", "Q4", "Q2", "Q3"]
        assert retry_place(queue, again) == 4

    def test_with_nothing_queued_it_goes_to_the_end(self):
        queue = _labels("a")
        queue.mark("Q1", "failed", reason="x")
        assert retry_place(queue, queue.find("Q1")) is None


# -- the operations -----------------------------------------------------------------------


@pytest.fixture
def domain(tmp_path, tmp_path_factory, monkeypatch, request):
    """Q1 failed; Q2 waits on it, Q3 on it and on Q4; Q4 is free."""
    root = begun("queue verbs", tmp_path / "mine", tmp_path_factory, lambda made: _failed(
        scratch(made / "proj", tmp_path_factory, request))) / "proj"
    monkeypatch.chdir(root)
    return _domain(root)


def _failed(root) -> None:
    domain = _domain(root)
    domain.add("Import the invoices", brief="Import them all.", mode="propose")
    domain.add("b")
    domain.add("c")
    domain.add("d")
    domain.wait_on("Q2", ["Q1"])
    domain.wait_on("Q3", ["Q1", "Q4"])
    domain.begin("Q1", "a")
    domain.fail("Q1", "it broke")


def _waits(domain) -> dict:
    return {e.id: e.waits_on for e in domain.list().entries}


class TestStopWaiting:
    def test_the_named_wait_goes_and_the_others_stay(self, domain):
        gone = domain.unwait(["Q2", "Q3"], on="Q1")
        assert [e.id for e in gone] == ["Q2", "Q3"]
        assert _waits(domain) == {"Q1": None, "Q2": None, "Q3": ["Q4"], "Q4": None}

    def test_without_a_name_all_go(self, domain):
        domain.unwait(["Q3", "Q3"])
        assert _waits(domain)["Q3"] is None

    @pytest.mark.parametrize("ids, on, needle", [
        (["Q2", "Q4"], None, "Q4 waits on nothing"),
        (["Q3", "Q2"], "Q4", "Q2 does not wait on Q4"),
        (["Q1"], None, "Q1 is failed"),
        (["Q9"], None, "no entry"),
    ])
    def test_one_that_cannot_refuses_them_all(self, domain, ids, on, needle):
        _refused(domain, lambda: domain.unwait(ids, on=on), needle)


class TestTryItAgain:
    def test_the_same_work_goes_before_what_waits_for_it(self, domain):
        domain.name_increment("Q1", "DEC_ADR_1#2")
        again = domain.retry("Q1")
        assert (again.ref, again.brief, again.mode, again.increment) == (
            "Import the invoices", "Import them all.", None, "DEC_ADR_1#2")
        assert (again.id, again.state, again.retry_of, again.added_by, again.session) == (
            "Q5", QUEUED, "Q1", "user", None)
        assert [e.id for e in domain.list().entries] == ["Q1", "Q5", "Q2", "Q3", "Q4"]
        waits = record.waits(domain.list(), domain.list().find("Q2"), {})
        assert [w.state for w in waits] == ["pending"], "what waited on Q1 waits on the retry"

    def test_what_the_failed_one_waited_for_is_not_waited_for_again(self, domain):
        domain.strand("Q2", "what it waits for can never finish")
        assert domain.retry("Q2").waits_on is None

    def test_the_item_it_serves_and_the_session_it_continues_go_with_it(self, domain):
        item = _file(domain.manifest.root, "Send the reminders")
        domain.link("Q1", item)
        with domain._editing("test") as queue:
            queue.find("Q1").resumes = "a1b2"
        again = domain.retry("Q1", added_by="s9")
        assert (again.serves, again.resumes, again.added_by) == (item, "a1b2", "s9")

    @pytest.mark.parametrize("said, kept", [
        ({"parts": ["src/app/", "thing:simulator"]}, (("src/app/", "thing:simulator"), None)),
        ({"unknown": "it changes everything"}, ((), "it changes everything")),
    ])
    def test_what_the_work_changes_goes_with_it(self, domain, said, kept):
        domain.declare("Q4", **said)
        domain.begin("Q4", "d")
        domain.fail("Q4", "it broke")
        again = domain.retry("Q4")
        assert (tuple(again.parts or ()), again.looked) == kept

    def test_the_entries_joined_into_it_go_with_it(self, domain):
        """They are done on the queue, so nothing else would bring their work back (ADR-046 D23)."""
        joined = [{"entry": "Q9", "ref": "The other half"}]
        with domain._editing("test") as queue:
            queue.find("Q1").joined = joined
        assert domain.retry("Q1").joined == joined

    def test_a_retry_that_failed_is_a_retry_of_the_first(self, domain):
        first = domain.retry("Q1")
        domain.fail(first.id, "again")
        assert domain.retry(first.id).retry_of == "Q1"

    def test_not_while_one_waits_or_runs(self, domain):
        first = domain.retry("Q1")
        _refused(domain, lambda: domain.retry("Q1"), f"{first.id} already retries Q1")
        domain.begin(first.id, first.ref)
        _refused(domain, lambda: domain.retry("Q1"), "started")

    def test_only_what_failed_and_only_open_work(self, domain):
        _refused(domain, lambda: domain.retry("Q2"), "not failed")
        domain.add("Import the invoices")
        _refused(domain, lambda: domain.retry("Q1"), "already on the queue")
        item = _file(domain.manifest.root, "Send the reminders")
        entry = domain.add(item)
        domain.fail(entry.id, "it broke")
        domain.items.transition(item, "dropped", reason="no longer wanted")
        _refused(domain, lambda: domain.retry(entry.id), "closed state")


class Desk:
    """The user's signature on a model: given, refused, or late."""

    def __init__(self, during=lambda: None, refuse=None):
        self.asked, self.during, self.refuse = [], during, refuse

    def line(self):
        return ModelLine(LADDER, "fable")

    def forbidden(self):
        return ("haiku",)

    def efforts(self):
        return EFFORTS

    def project(self):
        return "demo"

    def sign(self, confirmation, by, ready=None):
        self.asked.append((confirmation, by))
        self.during()
        if self.refuse is not None:
            raise self.refuse
        return type("Record", (), {"who": "Ada", "id": "sign:1",
                                   "to_dict": lambda self: {"id": "sign:1"}})()

    def verify(self, record):
        return None


def _on(domain, model: str) -> None:
    with domain._editing("test") as queue:
        queue.find("Q1").model = model


class TestAModelThatNeedsTheUser:
    def test_is_signed_again_and_named_whole(self, domain):
        _on(domain, "fable")
        domain.models = Desk()
        again = domain.retry("Q1", by="Ada")
        ((asked, by),) = domain.models.asked
        assert (asked.command, by) == ("queue add", "Ada")
        assert (asked.payload["ref"], asked.payload["brief"], asked.payload["model"],
                asked.payload["retry_of"]) == ("Import the invoices", "Import them all.",
                                               "fable", "Q1")
        assert again.model == "fable" and again.signed["by"] == "Ada"

    def test_one_below_the_line_asks_nothing(self, domain):
        _on(domain, "opus")
        domain.models = Desk()
        assert domain.retry("Q1").model == "opus" and domain.models.asked == []

    def test_a_refusal_writes_nothing(self, domain):
        _on(domain, "fable")
        domain.models = Desk(refuse=SigningRefused("not signed"))
        _refused(domain, lambda: domain.retry("Q1"), "not signed")

    def test_the_queue_may_go_on_while_the_user_signs_but_not_this_task(self, domain):
        _on(domain, "fable")
        digest = queue_digest(domain.list())
        domain.models = Desk(during=lambda: domain.move("Q4", 1))
        assert domain.retry("Q1", unchanged=digest).model == "fable"
        domain.fail("Q5", "again")
        domain.models = Desk(during=lambda: domain.name_increment("Q5", "DEC_ADR_1#2"))
        before = len(domain.list().entries)
        with pytest.raises(UsageError, match="changed while"):
            domain.retry("Q5")
        assert len(domain.list().entries) == before

    def test_a_queue_that_moved_asks_no_signature(self, domain):
        _on(domain, "fable")
        digest = queue_digest(domain.list())
        domain.move("Q4", 1)
        domain.models = Desk()
        _refused(domain, lambda: domain.retry("Q1", unchanged=digest), "changed since")
        assert domain.models.asked == []


class TestSeveralTakenOff:
    def test_they_go_together_with_what_waits_on_them(self, domain):
        gone = domain.remove_all(["Q4", "Q3"])
        assert [e.id for e in gone] == ["Q4", "Q3"]
        assert [e.id for e in domain.list().entries] == ["Q1", "Q2"]

    def test_not_while_one_that_stays_waits_on_them(self, domain):
        said = _refused(domain, lambda: domain.remove_all(["Q2", "Q4"]), "Q3 waits on it")
        assert "Q4 is not removed" in said


class TestAskedAboutAnotherQueue:
    @pytest.mark.parametrize("act", [
        lambda d, digest: d.unwait(["Q2"], unchanged=digest),
        lambda d, digest: d.retry("Q1", unchanged=digest),
        lambda d, digest: d.remove_all(["Q3"], unchanged=digest),
        lambda d, digest: d.done("Q4", "It is in.", unchanged=digest)])
    def test_every_verb_refuses_once_anything_moved(self, domain, act):
        stale = queue_digest(domain.list())
        domain.move("Q4", 1)
        _refused(domain, lambda: act(domain, stale), "changed since this was confirmed")
        act(domain, queue_digest(domain.list()))


class TestWhatAnEditCosts:
    def test_it_asks_once_where_the_main_checkout_is(self, domain, monkeypatch):
        """Two processes an answer, and one edit names the queue's place some seven
        times. The next edit asks again: a queue may have moved home meanwhile."""
        asked, real = [], record.main_root
        monkeypatch.setattr(record, "main_root", lambda root: asked.append(root) or real(root))
        domain.move("Q4", 1)
        assert len(asked) == 1
        domain.move("Q4", 4)
        assert len(asked) == 2


# -- the commands ------------------------------------------------------------------------


class Shell:
    """``invariant queue`` as the composition root joins it: the plug-in's verbs
    over one domain, what they print kept."""

    def __init__(self, domain):
        self.domain, self.out = domain, []

    def __call__(self, *words: str) -> int:
        parser = argparse.ArgumentParser()
        verbs.add_arguments(parser.add_subparsers(dest="sub", required=True),
                            lambda args: verbs.queue_command(args, self.ports), session=[],
                            retry=lambda args: verbs.retry_command(
                                args, self.ports, adder=lambda: "user"))
        args = parser.parse_args(words)
        return args.func(args)

    def ports(self, args) -> verbs.Ports:
        return verbs.Ports(self.domain, emit=self.emit,
                           after=lambda: {"entries": [e.id for e in self.domain.list().entries]},
                           lines=lambda: ["the queue"],
                           unsigned=lambda exc: self.emit(args, {"refused": str(exc)}, str(exc)) or 1,
                           refused=(SigningRefused,), usage=UsageError)

    def emit(self, args, payload, text) -> int:
        self.out.append((json.loads(json.dumps(payload)), text))
        return 0


@pytest.fixture
def shell(domain):
    return Shell(domain)


class TestTheCommands:
    def test_unwait(self, shell):
        assert shell("unwait", "Q2", "Q3", "--on", "Q1") == 0
        payload, text = shell.out[-1]
        assert [e["id"] for e in payload["unwaited"]] == ["Q2", "Q3"]
        assert text.splitlines()[:2] == ["Q2 waits on nothing", "Q3 waits on Q4"]

    def test_retry(self, shell):
        assert shell("retry", "Q1") == 0
        payload, text = shell.out[-1]
        assert payload["entry"]["retry_of"] == "Q1" and payload["entries"][1] == "Q5"
        assert text.splitlines()[0] == "queued Q5: Import the invoices, a retry of Q1"

    def test_a_retry_nobody_signed_says_so_and_is_no_success(self, shell):
        _on(shell.domain, "fable")
        shell.domain.models = Desk(refuse=SigningRefused("not signed"))
        assert shell("retry", "Q1", "--by", "Ada") == 1
        assert shell.out[-1][1] == "not signed"

    def test_remove_with_several(self, shell):
        assert shell("remove", "Q3", "Q4") == 0
        payload, text = shell.out[-1]
        assert [e["id"] for e in payload["removed"]] == ["Q3", "Q4"]
        assert text.splitlines()[:2] == ["removed Q3: c", "removed Q4: d"]

    def test_remove_with_one_says_what_it_always_said(self, shell):
        assert shell("remove", "Q3", "--if-queued-at", "3") == 0
        payload, _ = shell.out[-1]
        assert payload["removed"]["id"] == "Q3"

    def test_remove_by_what_it_retries(self, shell):
        shell("retry", "Q1")
        shell("unwait", "Q2", "Q3", "--on", "Q1")
        assert shell("remove", "--retry-of", "Q1") == 0
        assert shell.out[-1][0]["removed"]["id"] == "Q5"

    @pytest.mark.parametrize("words, needle", [
        (("remove", "Q3", "Q4", "--if-queued-at", "3"), "one entry"),
        (("remove", "--retry-of", "Q1", "--if-queued-at", "3"), "one entry"),
        (("remove", "--retry-of", "Q1", "--if-unchanged", "x"), "not --retry-of"),
        (("remove",), "name the entry"),
        (("remove", "Q3", "--retry-of", "Q1"), "not both")])
    def test_guards_that_say_nothing_together_are_refused(self, shell, words, needle):
        _refused(shell.domain, lambda: shell(*words), needle)

    @pytest.mark.parametrize("words", [
        ("unwait", "Q2"), ("retry", "Q1"), ("remove", "Q3"), ("remove", "Q3", "Q4")])
    def test_each_takes_the_queue_it_was_asked_about(self, shell, words):
        stale = queue_digest(shell.domain.list())
        shell.domain.move("Q4", 1)
        _refused(shell.domain, lambda: shell(*words, "--if-unchanged", stale), "changed since")
        assert shell(*words, "--if-unchanged", queue_digest(shell.domain.list())) == 0


class TestTheModelAndTheEffort:
    @pytest.fixture(autouse=True)
    def _desk(self, domain):
        domain.models = Desk()

    def _entry(self, shell, entry: str = "Q4"):
        return shell.domain.list().find(entry)

    def test_both_at_once(self, shell):
        assert shell("model", "Q4", "opus", "--effort", "high") == 0
        payload, text = shell.out[-1]
        assert payload == {"entry": self._entry(shell).to_dict(), "written": True}
        assert (payload["entry"]["model"], payload["entry"]["effort"]) == ("opus", "high")
        assert text == "Q4 (model opus, effort high)"

    def test_what_is_not_named_stays(self, shell):
        shell("model", "Q4", "opus", "--effort", "high")
        shell("model", "Q4", "--effort", "low")
        assert (self._entry(shell).model, self._entry(shell).effort) == ("opus", "low")
        shell("model", "Q4", "--clear")
        assert (self._entry(shell).model, self._entry(shell).effort) == (None, "low")
        assert shell.out[-1][1] == "Q4 (effort low)"
        shell("model", "Q4", "--clear-effort")
        assert self._entry(shell).effort is None
        assert shell.out[-1][1] == "Q4 runs on the default window model and effort"

    def test_sign_and_who_signs_it(self, shell):
        assert shell("model", "Q4", "--effort", "max", "--sign", "--by", "Ada") == 0
        ((asked, by),) = shell.domain.models.asked
        assert (asked.command, by, asked.payload["effort"]) == ("queue model", "Ada", "max")
        assert shell.out[-1][1] == "Q4 (effort max, signed by Ada)"

    def test_nobody_signed_is_no_success(self, shell):
        shell.domain.models = Desk(refuse=SigningRefused("not signed"))
        assert shell("model", "Q4", "fable") == 1
        assert shell.out[-1][1] == "not signed" and self._entry(shell).model is None

    @pytest.mark.parametrize("words, needle", [
        (("Q4",), "name the model or the effort"),
        (("Q4", "--sign"), "name the model or the effort"),
        (("Q4", "opus", "--clear"), "not both"),
        (("Q4", "--effort", "high", "--clear-effort"), "not both"),
        (("Q4", "haiku"), "forbidden-model list"),
        (("Q4", "--effort", "extreme"), "low, medium, high, xhigh, max"),
        (("Q1", "opus"), "Q1 is failed"),
        (("Q9", "opus"), "no entry"),
        (("Q4", "--clear", "--clear-effort"), "nothing to change"),
        (("Q4", "opus", "--if-unchanged", "x"), "changed since this was confirmed")])
    def test_what_is_refused_writes_nothing(self, shell, words, needle):
        _refused(shell.domain, lambda: shell("model", *words), needle)
        assert shell.domain.models.asked == []

    def test_sign_with_nothing_left_to_sign_is_refused(self, shell):
        shell("model", "Q4", "opus")
        _refused(shell.domain, lambda: shell("model", "Q4", "--clear", "--sign"), "neither")

    def test_it_takes_the_queue_it_was_asked_about(self, shell):
        digest = queue_digest(shell.domain.list())
        assert shell("model", "Q4", "opus", "--if-unchanged", digest) == 0

    def test_the_composition_root_learns_which_project_is_meant(self, shell):
        """The page's own run begins outside of every project."""
        named, own = [], shell.ports
        shell.ports = lambda args: named.append(args.project) or own(args)
        shell("model", "Q4", "opus", "--project", "billing")
        shell("model", "Q4", "sonnet")
        assert named == ["billing", None]
