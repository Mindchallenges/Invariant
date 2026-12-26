"""ADR-046 D23: entries that share most of their parts are offered as one session, and stay apart
until the user says yes."""

from __future__ import annotations

import pytest

from invariant.core import joining
from invariant.core.errors import UsageError
from invariant.core.parts import Common
from invariant.core.queue import DONE, FAILED, Queue, parse, waiting
from invariant.oracle.chain import ChainSettings, entry_candidate, render_prompt

NONE = Common()


def _queue(*entries) -> Queue:
    queue = Queue()
    for ref, parts, more in entries:
        queue.add(ref, added_by="user", parts=parts, **more)
    return queue


def _parts(*names) -> list[str]:
    return [f"{n}.py" for n in names]


def test_entries_that_share_most_are_named_with_what_they_share():
    queue = _queue(("one", _parts("a", "b", "c"), {}), ("apart", _parts("z"), {}),
                   ("two", _parts("a", "b", "x"), {}), ("three", _parts("c"), {}),
                   ("half", _parts("a", "y"), {}))
    [offer] = joining.offers(queue, NONE)
    assert offer.entries == ("Q1", "Q3", "Q4") and offer.refs == ("one", "two", "three")
    assert offer.shared == ("a.py", "b.py", "c.py")
    assert [e.state for e in queue.entries] == ["queued"] * 5


def test_a_common_file_is_nothing_they_share():
    queue = _queue(("one", _parts("a"), {}), ("two", _parts("a"), {}))
    assert joining.offers(queue, Common(("a.py",))) == []


@pytest.mark.parametrize(("more", "why"), [
    ({"mode": "propose"}, "a proposal"), ({"resumes": "s1"}, "continues a session"),
    ({"model": "big"}, "a model of its own"), ({"methodology": "chore"}, "a route of its own"),
    ({"state": "started"}, "only queued entries")])
def test_what_cannot_be_joined_is_neither_offered_nor_joined(more, why):
    queue = _queue(("one", _parts("a"), {}), ("two", _parts("a"), more))
    assert joining.offers(queue, NONE) == []
    before = queue.to_dict()
    with pytest.raises(UsageError, match=why):
        joining.join(queue, ["Q1", "Q2"])
    assert queue.to_dict() == before


def test_a_bug_that_is_not_proven_stays_apart():
    queue = _queue(("BUG_1", _parts("a"), {}), ("two", _parts("a"), {}))
    assert joining.offers(queue, NONE, {"BUG_1"}) == []
    with pytest.raises(UsageError, match="proven first"):
        joining.join(queue, ["Q1", "Q2"], {"BUG_1"})


def test_joined_they_are_one_entry_with_the_parts_and_the_waits_of_all():
    queue = _queue(("base", _parts("z"), {}), ("one", _parts("a", "b"), {"brief": "do one"}),
                   ("two", _parts("a", "c"), {"brief": "do two", "waits_on": ["Q1", "Q2"]}),
                   ("after", _parts("y"), {"waits_on": ["Q3"]}))
    first = joining.join(queue, ["Q3", "Q2"])
    assert first.id == "Q2" and first.parts == _parts("a", "b", "c")
    assert first.waits_on == ["Q1"]
    assert first.joined == [{"entry": "Q3", "ref": "two", "brief": "do two"}]
    assert queue.find("Q3").state == DONE
    # What waits for the joined one waits for the one session, and follows it to its end.
    assert [w.on for w in waiting(queue, {})["Q4"]] == ["Q3"]
    queue.mark("Q1", DONE), queue.mark("Q2", DONE)
    assert waiting(queue, {}) == {}
    assert parse(queue.to_dict()).find("Q2").joined == first.joined


def test_if_the_one_session_fails_what_waits_for_a_joined_one_can_never_start():
    queue = _queue(("one", _parts("a"), {}), ("two", _parts("a"), {}),
                   ("after", _parts("y"), {"waits_on": ["Q2"]}))
    joining.join(queue, ["Q1", "Q2"])
    queue.mark("Q1", FAILED, reason="x")
    assert waiting(queue, {})["Q3"][0].state == "never"


def test_an_entry_that_said_nothing_makes_the_whole_look_first():
    queue = _queue(("one", _parts("a"), {}), ("two", None, {}),
                   ("three", None, {"looked": "everything"}))
    assert joining.join(queue, ["Q1", "Q2"]).parts is None
    assert joining.join(queue, ["Q1", "Q3"]).looked == "everything"
    assert [j["entry"] for j in queue.find("Q1").joined] == ["Q2", "Q3"]


def test_waits_that_would_close_a_loop_are_refused_and_not_offered():
    queue = _queue(("one", _parts("a"), {}), ("between", _parts("b"), {"waits_on": ["Q1"]}),
                   ("two", _parts("a"), {"waits_on": ["Q2"]}))
    assert joining.offers(queue, NONE) == []
    with pytest.raises(UsageError, match="closes a cycle"):
        joining.join(queue, ["Q1", "Q3"])
    assert all(e.state == "queued" for e in queue.entries)


@pytest.mark.parametrize("ids", [[], ["Q1"], ["Q1", "Q1"], ["Q1", "Q9"]])
def test_fewer_than_two_entries_are_refused(ids):
    with pytest.raises(UsageError):
        joining.join(_queue(("one", _parts("a"), {})), ids)


def test_the_first_prompt_names_each_of_them_and_its_own_acceptance():
    queue = _queue(("one", _parts("a"), {"brief": "Do {one}."}),
                   ("two", _parts("a"), {"brief": "Do {two}."}), ("three", _parts("a"), {}))
    joining.join(queue, ["Q1", "Q2", "Q3"])
    prompt = render_prompt(ChainSettings(), entry_candidate(queue.find("Q1")))
    assert prompt == (
        "Do {one}. This session does 2 more of the queue's tasks, one after the other, in the "
        "same worktree, as if each were the only one: Q2 two: Do {two}; Q3 three. Each keeps "
        "its own acceptance, and the work is done when every one's is met.")


@pytest.mark.parametrize("joined", ["Q2", [{"entry": "Q2"}], ["Q2"]])
def test_a_record_of_joined_entries_that_is_not_whole_is_refused(joined):
    from invariant.core.errors import StateError

    with pytest.raises(StateError, match="joined"):
        parse({"version": 1, "next": 2, "entries": [
            {"id": "Q1", "ref": "one", "added_by": "user", "joined": joined}]})
