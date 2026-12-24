"""The talk path's own half of a conversation in pieces (ADR-045 I15).

The seam's two new questions, what the drift ledger makes of them, the caps in
one place, and a queued send whose window has ended: it is refused, where
before it waited as long as the record of the dead window said "running".
"""

from __future__ import annotations

import pytest
from test_oracle_talk import (
    HOST,
    PHONE,
    Conversation,
    Entry,
    Unreadable,
    World,
    _events,
    _post,
)

from invariant.oracle import talkreads
from invariant.oracle.talk import RecordingTalk, TalkHost, capped
from invariant.oracle.talkdrift import NotingTalk


@pytest.mark.parametrize("entry, text, cut", [
    (Entry("assistant", "x" * 20_001), "x" * 20_000, True),
    (Entry("assistant", "short", cut=True), "short", True),
    (Entry("tool", "y" * 200), "y" * 159 + "…", False),
    (Entry("tool", "Ran ls", cut=True), "Ran ls", False),
])
def test_the_caps_of_an_entry_stand_in_one_place(entry, text, cut):
    assert capped(entry) == (text, cut)


class TestTheSeam:
    def test_the_recorder_reads_what_it_is_given(self):
        talk = RecordingTalk()
        assert talk.earlier(TalkHost(HOST), "k") is None and talk.commands(TalkHost(HOST)) == ()
        talk.older[(HOST, "k")] = older = Conversation((Entry("user", "x"),))
        assert talk.earlier(TalkHost(HOST), "k") is older and talk.asked == [HOST, HOST]

    def test_a_shape_met_further_back_is_noted_and_a_place_that_is_gone_is_not(self):
        talk, notes = RecordingTalk(), []
        talk.older[(HOST, "k")] = Conversation((), Unreadable("a new block", "3.0"))
        talk.listed = (("/clear", "Start anew"),)
        noting = NotingTalk(talk, lambda reason, version: notes.append((reason, version)))
        assert noting.earlier(TalkHost(HOST), "k") is talk.older[(HOST, "k")]
        assert noting.earlier(TalkHost(HOST), "gone") is None
        assert notes == [("a new block", "3.0")]
        assert noting.commands(TalkHost(HOST)) == talk.listed


class TestAQueuedSendWhoseWindowEnded:
    @staticmethod
    def _queued(alive):
        world = World(turn="running")
        world.record["turn"] = "running"
        talker = world.talker(alive=alive)
        _post(talker, world)
        world.sleep(5)
        talker.tick()
        return world, talker

    def test_it_is_refused_and_said_to_be_gone(self):
        pids = []
        world, talker = self._queued(lambda pid: pids.append(pid) or len(pids) < 2)
        assert talker.sends(PHONE.id, "K|s1")[0]["state"] == "queued"
        world.sleep(1)
        talker.tick()
        send = talker.sends(PHONE.id, "K|s1")[0]
        assert (send["state"], send["reason"]) == ("refused", "gone")
        assert _events(world)[-1] == "talk-refused" and world.talk.typed == [] and set(pids) == {4242}

    @pytest.mark.parametrize("alive", [None, lambda pid: True, lambda pid: 1 / 0])
    def test_it_waits_where_the_window_lives_or_nobody_can_say(self, alive):
        world, talker = self._queued(alive)
        world.sleep(1)
        talker.tick()
        assert talker.sends(PHONE.id, "K|s1")[0]["state"] == "queued"


def test_without_a_talker_nothing_may_be_sent_and_nothing_is_asked():
    world = World(turn="running", waiting="question")
    window = talkreads.find({"projects": [{"project": {"name": "Billing"}, "rows": [world.row]}]},
                            "K|s1")
    found = talkreads.read(window, world.talk)
    assert found.offered["why"] == "reading_only" and found.asked is None
    assert window.name == "Billing" and window.session == "s1"
