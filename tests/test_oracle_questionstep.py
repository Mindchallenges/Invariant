"""ADR-045 increment 8: what each tick owes the questions agents asked, over the
real steps of a question and a machine recorded small."""

from __future__ import annotations

from dataclasses import replace

import pytest
from test_questiondraft import BILLING, parts
from test_questions_steps import DAY, World

from invariant.core.errors import StateError
from invariant.oracle import questionstep
from invariant.oracle.appaddress import Addresses, screen
from invariant.oracle.notify import NobodyToNotify, NotifyError, RecordingNotifier
from invariant.oracle.questionstep import AGAIN_SECONDS, OVER, QuestionStep


def row(turn="idle", alive=True, signals=(), session="s-1", tty="ttys004") -> dict:
    return {"kind": "session", "project": BILLING.project, "session_id": session,
            "turn_state": turn, "signals": list(signals),
            "hosts": [{"current": True, "alive": alive, "tty": tty}]}


def machine(*rows, unread=None) -> dict:
    return {"projects": [{"project": {"key": BILLING.project, "name": "Billing"},
                          "unread": unread, "rows": list(rows)}]}


class Tick:
    def __init__(self) -> None:
        self.world, self.notifier = World(), RecordingNotifier()
        self.typed, self.logged, self.shown = [], [], True
        self.code, self.at, self.speaks = ("typed", ""), 0.0, True
        self.paired, self.reaches = False, True
        self.step = QuestionStep(self.world.steps, self.notifier, self._type,
                                 lambda: self.shown, self.logged.append, lambda: self.at,
                                 speaks=lambda: self.speaks, paired=lambda: self.paired,
                                 reaches=lambda: self.reaches)

    def _type(self, tty, line):
        self.typed.append((tty, line))
        return self.code

    def __call__(self, *rows, **more):
        return self.step.step(machine(*(rows or (row(),)), **more), self.world.now)

    def details(self, *rows, **more):
        return [one["detail"].split(": ", 1)[1] for one in self(*rows, **more)]


@pytest.fixture
def tick():
    return Tick()


@pytest.fixture
def asked(tick):
    (made,) = tick.world.file()
    tick.world.now += 1
    return made


# -- the user is told -------------------------------------------------------------------


def test_a_new_question_is_told_once_and_opens_itself(tick, asked):
    assert tick() == [{"project": "Billing", "action": "question",
                       "detail": f"{asked.id}: its notice"}]
    (sent,) = tick.notifier.sent
    assert sent.title == "Billing asks you something."
    assert sent.message == questionstep.ON_THE_PAGE and sent.sound
    assert sent.opens == f"/app/question/?id={asked.id}"
    assert asked.question not in f"{sent}"
    assert tick() == [] and len(tick.notifier.sent) == 1 and tick.world.shelf.swept == 2


def test_its_addresses_are_the_ones_a_kept_notice_holds(tick, asked):
    assert questionstep.address("7f3a") == "/app/question/?id=7f3a"
    assert questionstep.spoken_address("7f3a") == "/app/question/?id=7f3a&speak=1"
    there = Addresses(lambda: {"question"})
    assert there.of("question", id="7f3a") == questionstep.address("7f3a")
    assert screen("question") == "/app/question/"


def test_with_no_page_to_open_it_says_where_to_answer(tick, asked):
    tick.shown = False
    tick()
    assert (tick.notifier.sent[0].message, tick.notifier.sent[0].opens) == (
        questionstep.ON_THE_MAC, "/")


def test_a_notice_that_failed_is_owed_and_keeps_nothing_else_waiting(tick, asked):
    tick.notifier.fail = True
    (other,) = tick.world.file(parts(question="In which colour?"))
    tick.world.answer(other.id, 1)
    assert tick.details() == ["its agent was told to look"]
    assert "still owed its notice" in tick.logged[0]
    tick.notifier.fail = False
    assert tick.details() == ["its notice"]


def test_with_nobody_to_tell_it_is_done_and_without_a_notifier_it_is_owed(tick, asked):
    tick.step.notifier = None
    assert tick() == [] and tick.world.shelf.get(asked.id).told == {}

    class Nobody:
        def notify(self, notification):
            raise NobodyToNotify("no phone")

    tick.step.notifier = Nobody()
    assert tick.details() == ["its notice"] and tick() == []


def test_one_put_off_is_opened_and_told_at_its_hour(tick, asked):
    tick()
    tick.world.steps.put_off(asked.id, tick.world.now + 60, channel="oracle", evidence="A phone")
    assert tick() == []
    tick.world.now += 61
    assert tick.details() == ["its reminder"]
    assert "You wanted to be reminded" in tick.notifier.sent[-1].title
    assert tick.world.shelf.get(asked.id).state == "open" and tick() == []


def test_a_reminder_opens_the_question_without_a_notifier_too(tick, asked):
    tick()
    tick.world.steps.put_off(asked.id, tick.world.now + 60, channel="oracle", evidence="A phone")
    tick.world.now += 61
    tick.step.notifier = None
    assert tick.details() == ["its reminder"]
    assert tick.world.shelf.get(asked.id).state == "open"


# -- told once a device received it (BUG_237) ------------------------------------------------


class Channels:
    """The fan-out's answers, one channel at a time: ``mac`` and ``push`` say what
    becomes of what is sent there."""

    def __init__(self) -> None:
        self.sent, self.mac, self.push = [], None, NobodyToNotify("no device has alerts on")

    def notify(self, notification):
        assert notification.only in ("mac", "push"), "where a device is paired, one at a time"
        self.sent.append(notification.only)
        said = getattr(self, notification.only)
        if said is not None:
            raise said


@pytest.fixture
def phone(tick):
    """A paired device with its alerts on nowhere, and what was sent."""
    tick.paired, tick.step.notifier = True, Channels()
    return tick.step.notifier


def test_a_notice_this_mac_alone_showed_is_owed_to_a_device_and_shown_here_once(
        tick, phone, asked):
    assert tick.details() == ["its notice, on this Mac alone"]
    assert phone.sent == ["mac", "push"]
    held = tick.world.shelf.get(asked.id)
    assert "notice" not in held.told and "mac" in held.told
    assert tick() == [] == tick() and tick.logged == []
    assert phone.sent == ["mac", "push", "push", "push"]
    assert tick.world.shelf.get(asked.id) == held           # nothing is written meanwhile
    phone.push = None
    assert tick.details() == ["its notice"] and phone.sent[-1] == "push"
    held = tick.world.shelf.get(asked.id)
    assert "notice" in held.told and "mac" not in held.told
    assert tick() == [] and phone.sent.count("mac") == 1


def test_a_push_that_failed_rests_a_minute(tick, phone, asked):
    phone.push = NotifyError("push reached no device: iPhone: the push service answered 403")
    tick()
    tick()
    assert phone.sent == ["mac", "push"]
    tick.at = AGAIN_SECONDS
    phone.push = None
    assert tick.details() == ["its notice"] and phone.sent == ["mac", "push", "push"]


def test_a_mac_that_showed_nothing_is_no_matter_once_a_device_has_it(tick, phone, asked):
    phone.mac = NotifyError("osascript refused")
    assert tick() == [] and "still owed its notice" in tick.logged[0]
    assert tick.world.shelf.get(asked.id).told == {}
    phone.push = None
    assert tick.details() == ["its notice"] and "notice" in tick.world.shelf.get(asked.id).told


def test_an_answered_question_is_owed_no_notice_any_more(tick, phone, asked):
    tick()
    tick.world.answer(asked.id, 1)
    phone.push, sent = None, len(phone.sent)
    tick()
    assert len(phone.sent) == sent


def test_once_the_last_device_is_removed_what_the_mac_showed_is_told(tick, phone, asked):
    tick()
    tick.paired = False
    assert tick.details() == ["its notice"] and phone.sent == ["mac", "push"]


def test_a_reminder_no_device_received_opens_its_question_and_is_owed(tick, phone, asked):
    phone.push = None
    tick()
    tick.world.steps.put_off(asked.id, tick.world.now + 60, channel="oracle", evidence="A phone")
    tick.world.now += 61
    phone.push = NobodyToNotify("no device has alerts on")
    assert tick.details() == ["its reminder, on this Mac alone"]
    assert tick.world.shelf.get(asked.id).state == "open"
    assert tick() == []
    tick.step.notifier, tick.notifier.sent = tick.notifier, []
    assert tick.details() == ["its notice"]
    (sent,) = tick.notifier.sent
    assert sent.only == "push" and "You wanted to be reminded" in sent.title
    assert tick() == []


def test_the_offer_waits_for_a_device_that_can_receive_it(tick, still):
    tick.paired, tick.reaches = True, False
    assert tick(idle()) == [] and "offer" not in tick.world.shelf.get(still.id).told
    tick.reaches = True
    assert tick.details(idle()) == ["its offer to be answered aloud"]


def test_a_notice_nobody_received_is_followed_by_no_offer(tick, phone, asked):
    tick.world.settings = replace(tick.world.settings, voice_hours=None)
    tick()
    tick.world.now += 16 * 60
    assert tick(idle()) == [] and phone.sent.count("mac") == 1


# -- it is offered aloud -------------------------------------------------------------------


@pytest.fixture
def still(tick):
    """A question whose notice went out, and whose agent's turn ended long ago."""
    tick.world.settings = replace(tick.world.settings, voice_hours=None)
    (made,) = tick.world.file()
    tick()
    tick.world.now += 16 * 60
    return made


def idle(session="s-1", turn="idle", alive=True, since=1000.0) -> dict:
    return {**row(turn, alive, session=session), "last_activity": since}


def test_a_standstill_is_offered_aloud_once_and_opens_the_spoken_screen(tick, still):
    assert tick.details(idle()) == ["its offer to be answered aloud"]
    sent = tick.notifier.sent[-1]
    assert sent.title == "Billing asks you something."
    assert sent.message == "Everything there stands still. Tap to hear it."
    assert sent.opens == f"/app/question/?id={still.id}&speak=1" and sent.sound
    assert still.question not in f"{sent}"
    assert tick(idle()) == [] and len(tick.notifier.sent) == 2


def test_where_other_tasks_go_on_only_its_own_is_said_to_stand_still(tick, still):
    tick(idle(), idle("s-2", "busy"))
    assert tick.notifier.sent[-1].message == "Its task stands still. Tap to hear it."


def test_offered_while_the_agent_goes_on_it_says_nothing_of_a_standstill(tick, still):
    tick.world.settings = replace(tick.world.settings, voice_when="waiting")
    tick(idle(turn="busy"))
    assert tick.notifier.sent[-1].message == "Tap to hear it."


@pytest.mark.parametrize("found", [
    idle(turn="busy"), idle(turn="background"), idle(turn="waiting"), idle(alive=False),
    idle(alive=None), idle(since=None), idle(since=1000.0 + 10 * 60)])
def test_without_a_standstill_nothing_is_offered(tick, still, found):
    assert tick(found) == [] and len(tick.notifier.sent) == 1


def test_where_nobody_can_speak_there_is_the_notice_alone(tick, still):
    tick.speaks = False
    assert tick(idle()) == [] and len(tick.notifier.sent) == 1
    tick.speaks, tick.shown = True, False
    assert tick(idle()) == [] and len(tick.notifier.sent) == 1
    tick.shown, tick.step.notifier = True, None
    assert tick(idle()) == []
    assert "offer" not in tick.world.shelf.get(still.id).told
    tick.step.notifier = tick.notifier
    assert len(tick(idle())) == 1


def test_an_offer_that_could_not_be_sent_is_not_sent_again_and_again(tick, still):
    tick.notifier.fail = True
    assert tick(idle()) == [] and "not offered aloud" in tick.logged[-1]
    tick.notifier.fail = False
    assert tick(idle()) == [] and len(tick.notifier.sent) == 1


def test_an_offer_that_cannot_be_noted_is_not_sent(tick, still):
    tick.world.audit_broken = True
    assert tick(idle()) == [] and len(tick.notifier.sent) == 1
    tick.world.audit_broken = False
    assert len(tick(idle())) == 1


# -- the agent is told ---------------------------------------------------------------------


@pytest.fixture
def answered(tick, asked):
    tick()
    tick.world.answer(asked.id, 1)
    return asked


def test_an_answer_is_pointed_to_once_where_the_turn_has_ended(tick, answered):
    for busy in (row("busy"), row("waiting"), row(alive=False), row(alive=None), row(tty=None),
                 row(signals=[{"kind": "waiting", "cause": "permission"}]), row(session="s-2")):
        live = [busy] if busy["session_id"] == "s-1" else [busy, row("busy")]
        assert tick(*live) == [] and tick.typed == []
    assert tick.details(row(signals=[{"kind": "waiting", "cause": "filed"}])) == [
        "its agent was told to look"]
    assert tick.typed == [
        ("ttys004", f"Your question is answered. Run invariant ask wait {answered.id}.")]
    assert tick() == [] and len(tick.typed) == 1
    tick.world.answer(answered.id, 2, after=1)
    tick(row("background"))
    assert len(tick.typed) == 2


def test_an_agent_that_waits_needs_no_line(tick, answered):
    one = tick.world.shelf.get(answered.id)
    tick.world.shelf.held[one.id] = replace(one, waiting={"process": 4711, "since": 1.0})
    assert tick() == [] and tick.typed == []


def test_what_the_user_asks_back_is_pointed_to_like_an_answer(tick, asked):
    tick()
    tick.world.steps.ask_back(asked.id, "Why?", channel="oracle", evidence="A phone")
    tick()
    said = f"Your user asks back about your question. Run invariant ask wait {asked.id}."
    assert tick.typed == [("ttys004", said)]
    assert tick() == []


def test_a_line_that_could_not_be_typed_is_tried_again_after_a_while(tick, answered):
    tick.code = ("busy", "somebody types there")
    assert tick() == [] and "busy: somebody types there" in tick.logged[0]
    tick.at = AGAIN_SECONDS - 1
    assert tick() == [] and len(tick.typed) == 1
    tick.at, tick.code = AGAIN_SECONDS, ("typed", "")
    assert tick.details() == ["its agent was told to look"]


# -- what is over ------------------------------------------------------------------------------


def test_a_question_that_is_over_is_deleted_after_its_days(tick, answered):
    tick.world.steps.read(tick.world.steps.wait([answered.id], seconds=0))
    tick.world.now += 31 * DAY
    assert tick.details() == ["deleted, its days are over"] and tick.world.shelf.held == {}


def test_a_task_that_is_over_asks_nothing_any_more(tick, asked):
    for untold in (machine(row(session="s-2"), unread="older"), {"projects": []},
                   machine({"kind": "error", "session_id": "s-1"})):
        tick.step.step(untold, tick.world.now)
        assert tick.world.shelf.get(asked.id).state == "open"
    # One filed after the read began is not over because the read has no session for it.
    tick.step.step(machine(row(session="s-2")), asked.filed)
    assert tick.world.shelf.get(asked.id).state == "open"
    assert "its task is over" in tick.details(row(session="s-2"))
    over = tick.world.shelf.get(asked.id)
    assert (over.state, over.reason) == ("taken_back", OVER)


def test_questions_that_cannot_be_looked_at_stop_no_tick(tick, asked):
    tick.world.shelf.shelf = lambda: (_ for _ in ()).throw(StateError("no such disk"))
    assert tick() == [] and "no such disk" in tick.logged[0]
