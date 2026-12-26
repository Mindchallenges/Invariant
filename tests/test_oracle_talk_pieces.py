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
    _asked,
    _asking,
    _events,
    _host,
    _post,
)
from test_oracle_talk_permission import _waiting

from invariant.oracle import talkreads
from invariant.oracle.talk import (
    RecordingTalk,
    TalkHost,
    capped,
    fingerprint,
    read_prompt,
)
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


class TestAConversationThatGetsATask:
    """ADR-045 I26D: it goes by its host's key until its agent begins a task, and whoever has
    it open asks and sends under that key afterwards."""

    KEY = f"K|host:{HOST}"

    @staticmethod
    def document(world):
        return {"projects": [{"project": {"key": "K", "name": "Billing"}, "rows": [world.row]}]}

    @staticmethod
    def alone(world):
        """The world's row as it is before there is a task."""
        return {**world.row, "kind": "host", "session_id": None, "name": None}

    def test_it_is_read_by_the_key_that_was_asked(self):
        world = World()
        task, world.row = world.row, self.alone(world)
        before = talkreads.find(self.document(world), self.KEY)
        world.row = task
        after = talkreads.find(self.document(world), self.KEY)
        assert (before.key, before.session, after.key, after.session) == (
            self.KEY, None, self.KEY, "s1")
        assert after.fp == before.fp and after.name == "Billing" and after.project == "K"

    @pytest.mark.parametrize("change", [{"alive": False}, {"host": "another"}])
    def test_not_once_it_is_closed_or_the_task_is_in_another(self, change):
        world = World(**change)
        assert talkreads.find(self.document(world), self.KEY) is None

    def test_a_row_without_a_projects_name(self):
        world = World()
        world.row["project_name"] = "Billing"
        found = talkreads.find({"projects": [{"project": {}, "rows": [world.row]}]}, "K|s1")
        assert found.name == "Billing"

    def sending(self, kind):
        """A world whose conversation takes a sending of this kind, its talker, and the
        sending, made while there was no task."""
        world = {"message": World, "interrupt": lambda: World(turn="running"),
                 "question": _asking, "permission": _waiting}[kind]()
        talker, task = world.talker(), world.row
        world.row = self.alone(world)
        fp, more, text = fingerprint(world.row), {}, None
        if kind == "permission":
            asked = read_prompt(world.talk, TalkHost(HOST, "ttys004"), "permission")
            nonce = talker.confirm(PHONE, self.KEY, fp, True, False, asked, 0, "K", "Billing",
                                   "Look").body["nonce"]
            more = {"choice": 0}
        else:
            nonce = talker.issue(PHONE.id, self.KEY, fp, "K", "Billing", "Look",
                                 pending=_asked() if kind == "question" else None)
            more = {"answers": [{"choices": [1], "other": None}]} if kind == "question" else {}
            text = "Go on" if kind == "message" else None
        assert talker.post(PHONE, self.KEY, nonce, kind, text, **more).status == 202
        world.row = task
        return world, talker

    @pytest.mark.parametrize("kind", ["message", "interrupt", "question", "permission"])
    def test_what_was_sent_before_arrives_after_and_keeps_its_name(self, kind):
        world, talker = self.sending(kind)
        world.sleep(5)
        talker.tick()
        (sent,) = talker.sends(PHONE.id, self.KEY)
        assert "talk-typed" in _events(world), (sent, _events(world))
        assert talker.sends(PHONE.id, "K|s1") == []

    @pytest.mark.parametrize("kind", ["message", "interrupt", "question", "permission"])
    def test_and_never_in_the_conversation_the_task_moved_to(self, kind):
        world, talker = self.sending(kind)
        world.row["hosts"] = [_host(host="another"), {**world.row["hosts"][0], "current": False}]
        world.sleep(5)
        talker.tick()
        (sent,) = talker.sends(PHONE.id, self.KEY)
        assert (sent["state"], sent["reason"]) == ("refused", "gone")
        assert "talk-typed" not in _events(world)
