"""ADR-045 increment 8: the steps a question goes through, and who may take each.

``domains/questions.Questions`` over a shelf in memory, with a clock, a scan,
an audit and channels of the test's own (DEC_ADR_045_D20 to D22, I8); the last
tests answer one question from real processes over the real store.
"""

from __future__ import annotations

import json
import textwrap
from dataclasses import replace

import pytest
from test_questiondraft import BILLING, CHOICE, FILES, parts, png
from test_questionstore import race

from invariant.core import questiondraft as drafts
from invariant.core import questions as q
from invariant.core.errors import StateError
from invariant.core.pictures import PictureRefused
from invariant.core.questions import NotNow, NotTaken, QuestionSettings
from invariant.core.questionstore import NoSuchQuestion, QuestionStore, Shelf
from invariant.domains.questions import (
    Duty,
    Incomplete,
    NobodyAnswered,
    NotYours,
    PairedDevice,
    Questions,
    TypedInWindow,
    Vouched,
)

DAY = 86_400.0


class MemoryShelf:
    """The store's port, in memory; ``broken`` makes every write fail."""

    def __init__(self) -> None:
        self.held: dict[str, q.Question] = {}
        self.files: dict[str, dict] = {}
        self.broken = False
        self.swept = 0
        self.looks: dict[str, float] = {}

    def get(self, question_id):
        if question_id not in self.held:
            raise NoSuchQuestion(question_id)
        return self.held[question_id]

    def shelf(self):
        return Shelf(tuple(sorted(self.held.values(), key=lambda one: (one.filed, one.place))), ())

    def create(self, question, files):
        self._write()
        self.held[question.id], self.files[question.id] = question, dict(files)

    def change(self, question_id, step, *, files=None):
        changed = step(self.get(question_id))
        if changed is not None:
            self._write()
            self.held[question_id] = changed
            self.files[question_id].update(files or {})
        return changed

    def remove(self, question_id):
        self.held.pop(question_id, None)

    def sweep(self):
        self.swept += 1

    def look(self, question_id, now):
        self.looks[question_id] = now

    def looked(self, question_id):
        return self.looks.get(question_id)

    def _write(self):
        if self.broken:
            raise StateError("no space left")


class Window:
    """What was typed in each window, as the prompt hook would tell it."""

    def __init__(self) -> None:
        self.typed: dict[tuple[str, str], float] = {}

    def heard(self, question, words):
        return self.typed.get((question.host, words))


class Channel:
    def __init__(self, name) -> None:
        self.name, self.told, self.broken = name, [], False

    def offer(self, question):
        self._tell("offer", question.id)

    def close(self, question, why):
        self._tell("close", question.id, why)

    def _tell(self, *what):
        if self.broken:
            raise RuntimeError("it is gone")
        self.told.append(what)


class Sources:
    def file(self, name, most):
        return self._read(name)

    def page(self, name, section):
        return self._read(name)

    @staticmethod
    def _read(name):
        if name not in FILES:
            raise FileNotFoundError(2, "No such file", name)
        return FILES[name]


class World:
    def __init__(self) -> None:
        self.shelf, self.window = MemoryShelf(), Window()
        self.now, self.audited, self.slept = 1000.0, [], []
        self.audit_broken = False
        self.settings = QuestionSettings()
        self.oracle, self.mac = Channel("oracle"), Channel("window")
        self.alive = {4711}
        self.on_sleep = lambda: None
        self.ids = iter(f"{number:012x}" for number in range(1, 99))
        self.steps = Questions(
            self.shelf, scan=self._scan, clock=lambda: self.now,
            settings=lambda _project: self.settings, audit=self._audit,
            witnesses={"window": TypedInWindow(self.window),
                       "oracle": PairedDevice(lambda device: device == "A phone")},
            channels=(self.oracle, self.mac), sleep=self._sleep,
            alive=self.alive.__contains__, process=4711, new_id=lambda: next(self.ids))

    def _scan(self, text):
        return ["a key or a token"] if "SECRET" in text else []

    def _audit(self, entry):
        if self.audit_broken:
            raise StateError("the log cannot be written")
        self.audited.append(dict(entry))

    def _sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds
        self.on_sleep()

    def file(self, *raws, asker=BILLING):
        return self.steps.file(raws or (parts(),), asker, Sources()).questions

    def answer(self, question_id, *choices, channel="oracle", evidence="A phone", **more):
        return self.steps.answer(question_id, choices=choices, channel=channel,
                                 evidence=evidence, **more)

    def events(self):
        return [one["event"] for one in self.audited]


@pytest.fixture
def world():
    return World()


@pytest.fixture
def asked(world):
    (made,) = world.file()
    world.now += 10
    return made


# -- filing -----------------------------------------------------------------------------


def test_a_whole_question_is_kept_offered_and_audited(world):
    (made,) = world.file()
    assert world.shelf.get(made.id) == made and made.filed == 1000.0
    assert set(world.shelf.files[made.id]) == {one.file for one in made.attached}
    assert world.oracle.told == world.mac.told == [("offer", made.id)]
    assert world.audited == [{"event": "question-filed", "question": made.id,
                              "project": "/work/billing", "session": "s-1", "lacks": 0}]


def test_several_are_filed_together_and_say_their_place(world):
    three = world.file(parts(), parts(question="And in which colour?"), parts(question="When?"))
    assert [one.place for one in three] == ["1 of 3", "2 of 3", "3 of 3"]
    assert len({one.batch for one in three}) == 1 and three[0].batch
    (alone,) = world.file()
    assert alone.place == "" and alone.batch == ""


def test_an_incomplete_question_names_everything_and_nothing_is_filed(world):
    with pytest.raises(Incomplete) as refused:
        world.file(parts(), parts(about=None, recommends=None, attached=[
            {"name": "small", "file": "gone.png", "caption": "Smaller"}]))
    text = str(refused.value)
    for words in ("Question 2", "about is empty. Say what this is about",
                  "recommends is missing", "attachment 1: cannot be read: No such file",
                  "your user has not seen it"):
        assert words in text
    assert "Question 1" not in text
    assert world.shelf.held == {} and world.oracle.told == []
    assert world.audited == [{"event": "question-refused", "project": "/work/billing",
                              "session": "s-1", "parts": ["about", "attached", "recommends"]}]


def test_one_question_alone_is_refused_without_a_number(world):
    with pytest.raises(Incomplete) as refused:
        world.file(parts(about=None))
    assert "Question 1" not in str(refused.value)
    assert [number for number, _lack in refused.value.lacks] == [1]


def test_a_secret_is_refused_wherever_it_stands_and_is_never_repeated(world, monkeypatch):
    monkeypatch.setitem(FILES, "notes.md", b"SECRET stands here")
    raw = parts(about="It is SECRET.", choices=[CHOICE, {
        "title": "Smaller", "leads_to": "SECRET fits."}])
    world.settings = QuestionSettings(incomplete="mark")
    with pytest.raises(Incomplete) as refused:
        world.file(raw)
    assert {lack.part for _n, lack in refused.value.lacks} == {"about", "choices", "attached"}
    assert "a key or a token" in str(refused.value) and "SECRET" not in str(refused.value)


def test_where_a_project_says_so_it_is_shown_with_a_mark(world):
    world.settings = QuestionSettings(incomplete="mark")
    (made,) = world.file(parts(about=None))
    assert [one["part"] for one in made.lacks] == ["about"]
    assert world.audited[0]["lacks"] == 1
    with pytest.raises(Incomplete):
        world.file(parts(question=None))


def test_several_are_filed_whole_or_not_at_all(world):
    create, seen = world.shelf.create, []

    def second_breaks(question, files):
        seen.append(question.id)
        if len(seen) == 2:
            raise StateError("no space left")
        create(question, files)

    world.shelf.create = second_breaks
    with pytest.raises(StateError):
        world.file(parts(), parts(question="And in which colour?"))
    assert world.shelf.held == {}
    assert world.audited[-1]["kept"] is False and world.oracle.told == []


def test_a_channel_that_is_gone_keeps_no_question_back(world):
    world.oracle.broken = True
    filed = world.steps.file((parts(),), BILLING, Sources())
    assert world.shelf.held and world.mac.told
    assert len(filed.notes) == 1 and "oracle" in filed.notes[0]


# -- only a person answers -----------------------------------------------------------------


@pytest.mark.parametrize(("channel", "evidence"), [
    ("oracle", None), ("oracle", ""), ("oracle", "A stranger's phone"), ("window", None),
    ("voice", "A phone"), ("agent", "A phone")])
def test_an_answer_without_evidence_is_refused(world, asked, channel, evidence):
    with pytest.raises(NobodyAnswered):
        world.answer(asked.id, 1, channel=channel, evidence=evidence, words="Smaller")
    assert world.shelf.get(asked.id) == asked and world.events() == ["question-filed"]


def test_every_other_word_of_the_users_needs_the_same_evidence(world, asked):
    for step in (
            lambda: world.steps.ask_back(asked.id, "Why?", channel="oracle"),
            lambda: world.steps.put_off(asked.id, world.now + 60, channel="oracle"),
            lambda: world.steps.attach(asked.id, png(), channel="oracle", evidence="A stranger")):
        with pytest.raises(NobodyAnswered):
            step()
    assert world.shelf.get(asked.id) == asked


def test_what_was_typed_in_the_window_after_the_question_answers_it(world, asked):
    world.window.typed["window-1", "the small ones"] = asked.filed + 5
    done = world.answer(asked.id, 1, channel="window", evidence=None, words="the small ones")
    assert done.counted
    kept = world.shelf.get(asked.id).answer
    assert (kept.channel, kept.words, kept.choices) == ("window", "the small ones", (1,))


@pytest.mark.parametrize("at", [900.0, 1000.0])
def test_what_was_typed_before_the_question_answers_nothing(world, asked, at):
    world.window.typed["window-1", "yes"] = at
    with pytest.raises(NobodyAnswered, match="after the question"):
        world.answer(asked.id, 1, channel="window", evidence=None, words="yes")


def test_a_choice_nobody_typed_a_word_for_is_no_answer_from_the_window(world, asked):
    world.window.typed["window-1", ""] = asked.filed + 5
    with pytest.raises(NobodyAnswered):
        world.answer(asked.id, 1, channel="window", evidence=None, words=" ")


def test_nothing_answers_by_itself_however_long_it_waits(world, asked):
    world.now += 400 * DAY
    world.steps.due()
    assert world.steps.wait([asked.id], seconds=0) == ()
    assert world.shelf.get(asked.id).state == q.OPEN and world.shelf.get(asked.id).answers == ()


# -- the first answer counts -----------------------------------------------------------------


def test_the_first_answer_counts_and_closes_the_other_places(world, asked):
    assert world.answer(asked.id, 1).counted
    world.window.typed["window-1", "the large ones"] = world.now + 1
    world.now += 2
    second = world.answer(asked.id, 2, channel="window", evidence=None, words="the large ones")
    assert not second.counted
    assert second.question.answer.channel == "oracle" and second.question.answer.choices == (1,)
    assert world.shelf.get(asked.id).answers == second.question.answers
    assert world.mac.told == [("offer", asked.id), ("close", asked.id, "answered")]
    assert world.oracle.told == [("offer", asked.id)]
    assert world.events() == ["question-filed", "question-answered"]


def test_the_page_may_change_it_for_a_minute_having_seen_the_first(world, asked):
    world.answer(asked.id, 1, after=0)
    world.now += 30
    assert not world.answer(asked.id, 2, after=0).counted
    assert world.answer(asked.id, 2, after=1).counted
    world.now += 31
    with pytest.raises(NotNow, match="minute"):
        world.answer(asked.id, 1, after=2)
    assert world.shelf.get(asked.id).answer.choices == (2,)


def test_words_typed_later_in_the_same_window_change_it_and_the_same_words_do_not(world, asked):
    world.window.typed["window-1", "small"] = world.now - 1
    world.answer(asked.id, 1, channel="window", evidence=None, words="small")
    assert not world.answer(asked.id, 1, channel="window", evidence=None, words="small").counted
    world.window.typed["window-1", "no, large"] = world.now + 5
    world.now += 6
    assert world.answer(asked.id, 2, channel="window", evidence=None, words="no, large").counted
    assert len(world.shelf.get(asked.id).answers) == 2


def test_an_answer_whose_line_cannot_be_written_is_not_taken(world, asked):
    world.audit_broken = True
    with pytest.raises(StateError):
        world.answer(asked.id, 1)
    assert world.shelf.get(asked.id) == asked and ("close", asked.id, "answered") not in (
        world.mac.told)


def test_an_answer_that_cannot_be_kept_is_said_to_be_so_in_the_audit(world, asked):
    world.shelf.broken = True
    with pytest.raises(StateError):
        world.answer(asked.id, 1)
    assert world.shelf.get(asked.id) == asked
    assert [one.get("kept", True) for one in world.audited] == [True, True, False]


def test_an_answer_that_does_not_fit_leaves_no_line(world, asked):
    with pytest.raises(NotTaken):
        world.answer(asked.id, 7)
    assert world.events() == ["question-filed"]


# -- the talk ------------------------------------------------------------------------------


def _reply(world, asked, **more):
    return world.steps.reply(asked.id, {"words": "More of them fit.", **more}, Sources(),
                             session="s-1")


def test_asking_back_keeps_it_open_and_a_reply_is_never_an_answer(world, asked):
    world.steps.ask_back(asked.id, " Why smaller? ", channel="oracle", evidence="A phone")
    (news,) = world.steps.wait([asked.id], seconds=5)
    assert [one.words for one in news.asked] == ["Why smaller?"] and not news.answered
    world.steps.read((news,))
    replied = _reply(world, asked, choices=[{"title": "None", "leads_to": "The line is empty."}],
                     attached=[{"name": "more", "file": "notes.md", "caption": "More of it"}])
    assert replied.state == q.OPEN and replied.answers == ()
    assert [(one.by, one.words) for one in replied.talk] == [
        ("you", "Why smaller?"), ("agent", "More of them fit.")]
    assert [one.title for one in replied.choices] == ["Smaller", "As large as the others", "None"]
    assert len(replied.attached) == 4 and replied.choices[0] == asked.choices[0]
    assert world.steps.wait([asked.id], seconds=0) == ()
    assert world.events()[1:] == ["question-asked-back", "question-replied"]


def test_a_reply_waits_for_a_question_and_for_its_reading(world, asked):
    with pytest.raises(NotNow, match="Nothing was asked back"):
        _reply(world, asked)
    world.steps.ask_back(asked.id, "Why?", channel="oracle", evidence="A phone")
    with pytest.raises(NotNow, match="read"):
        _reply(world, asked)


def test_what_is_asked_while_the_agent_writes_is_not_lost(world, asked):
    world.steps.ask_back(asked.id, "Why?", channel="oracle", evidence="A phone")
    world.steps.read(world.steps.wait([asked.id], seconds=0))
    world.steps.ask_back(asked.id, "And how?", channel="oracle", evidence="A phone")
    _reply(world, asked)
    (news,) = world.steps.wait([asked.id], seconds=0)
    assert [one.words for one in news.asked] == ["And how?"]


def test_a_reply_that_is_not_plain_or_holds_a_secret_is_refused(world, asked):
    world.steps.ask_back(asked.id, "Why?", channel="oracle", evidence="A phone")
    world.steps.read(world.steps.wait([asked.id], seconds=0))
    for more, says in (({"words": ""}, "words is empty"), ({"words": "SECRET"}, "a key or a token"),
                       ({"choices": [{"title": "None"}]}, "leads_to is empty"),
                       ({"attached": [{"name": "x", "file": "gone", "caption": "Gone"}]},
                        "cannot be read")):
        with pytest.raises(Incomplete) as refused:
            _reply(world, asked, **more)
        assert says in str(refused.value)
    assert len(world.shelf.get(asked.id).talk) == 1


def test_an_empty_question_back_is_refused(world, asked):
    with pytest.raises(NotTaken):
        world.steps.ask_back(asked.id, "  ", channel="oracle", evidence="A phone")


# -- later, and taking back -------------------------------------------------------------------


def test_put_off_it_stays_open_and_the_reminder_brings_it_back(world, asked):
    later = world.steps.put_off(asked.id, world.now + 3600, channel="oracle", evidence="A phone")
    assert (later.state, later.until) == (q.PUT_OFF, world.now + 3600)
    assert ("close", asked.id, "put_off") in world.mac.told
    world.steps.settle(Duty("notice", later))
    assert world.steps.due() == ()
    world.now += 3600
    (duty,) = world.steps.due()
    assert duty.kind == "remind"
    world.steps.settle(duty)
    back = world.shelf.get(asked.id)
    assert (back.state, back.until) == (q.OPEN, None)
    assert world.oracle.told[-1] == ("offer", asked.id)


def test_a_question_put_off_can_be_answered_and_opened_at_once(world, asked):
    world.steps.put_off(asked.id, world.now + 3600, channel="oracle", evidence="A phone")
    opened = world.steps.put_off(asked.id, None, channel="oracle", evidence="A phone")
    assert opened.state == q.OPEN
    assert world.steps.put_off(asked.id, None, channel="oracle", evidence="A phone") == opened
    world.steps.put_off(asked.id, world.now + 3600, channel="oracle", evidence="A phone")
    assert world.answer(asked.id, 1).question.until is None


def test_the_agent_takes_it_back_with_a_reason_and_only_its_own(world, asked):
    for reason in ("", "See web.py", "SECRET"):
        with pytest.raises((Incomplete, NotTaken)):
            world.steps.withdraw(asked.id, reason, session="s-1")
    with pytest.raises(NotYours):
        world.steps.withdraw(asked.id, "It is settled.", session="s-2")
    gone = world.steps.withdraw(asked.id, "The answer was in the design.", session="s-1")
    assert (gone.state, gone.reason, gone.closed) == (
        q.TAKEN_BACK, "The answer was in the design.", world.now)
    assert ("close", asked.id, "taken_back") in world.oracle.told
    with pytest.raises(NotNow, match="taken back"):
        world.answer(asked.id, 1)
    assert world.events()[-1] == "question-taken-back"


def test_a_session_given_up_closes_its_questions(world, asked):
    (answered,), (other,) = world.file(), world.file(asker=replace(BILLING, session="s-2"))
    world.answer(answered.id, 1)
    assert world.steps.close_for("/work/billing", "s-1", "The work was given up.") == (
        asked.id, answered.id)
    assert world.shelf.get(asked.id).state == q.TAKEN_BACK
    kept = world.shelf.get(answered.id)
    assert kept.state == q.ANSWERED and kept.closed == world.now
    assert world.shelf.get(other.id).state == q.OPEN
    assert world.steps.close_for("/work/billing", "s-1", "Again.") == ()


# -- what the user sends ---------------------------------------------------------------------


def test_a_photo_is_kept_with_nothing_beside_it_and_belongs_to_the_answer(world, asked):
    small = asked.attached[0].file
    sent = world.steps.attach(asked.id, png(3, 3) + b"behind it", channel="oracle",
                              evidence="A phone", over=small)
    assert (sent.type, sent.width, sent.over) == ("png", 3, small)
    kind, data = world.shelf.files[asked.id][sent.file]
    assert kind == "png" and b"behind it" not in data
    assert world.steps.attach(asked.id, png(3, 3), channel="oracle", evidence="A phone") == sent
    done = world.answer(asked.id, files=(sent.file,))
    assert done.question.answer.files == (sent.file,)
    assert done.question.answer.choices == ()


def test_what_a_user_may_send_has_an_end(world, asked, monkeypatch):
    def send(data=None, **more):
        return world.steps.attach(asked.id, data or png(), channel="oracle", evidence="A phone",
                                  **more)

    with pytest.raises(PictureRefused, match="JPEG or PNG"):
        send(b"RIFF\0\0\0\0WEBP")
    with pytest.raises(NotTaken, match="not there"):
        send(over="e" * 64)
    monkeypatch.setattr(drafts, "MOST_FILES", 2)
    send(png(1, 1)), send(png(2, 2))
    with pytest.raises(NotTaken, match="takes no more"):
        send(png(3, 3))
    monkeypatch.setattr(drafts, "MOST_FILES", 10)
    monkeypatch.setattr(drafts, "MOST_BYTES", 150)
    with pytest.raises(NotTaken, match="too much"):
        send(png(3, 3))
    world.answer(asked.id, 1)
    world.now += 61
    with pytest.raises(NotNow):
        send(png(4, 4))


# -- waiting and reading ----------------------------------------------------------------------


def test_waiting_looks_once_a_second_and_gives_up_in_time(world, asked):
    seen = []
    world.on_sleep = lambda: seen.append(world.shelf.get(asked.id).waiting)
    assert world.steps.wait([asked.id], seconds=5) == ()
    assert world.slept == [1.0] * 5
    assert seen[0] == {"process": 4711, "since": 1010.0, "first": 1010.0, "until": 1015.0}
    assert world.shelf.get(asked.id).waiting is None


def test_waiting_ends_with_the_answer_and_an_answer_is_read_when_it_was_shown(world, asked):
    world.on_sleep = lambda: len(world.slept) == 3 and world.answer(asked.id, 2)
    (news,) = world.steps.wait([asked.id], seconds=600)
    assert len(world.slept) == 3 and news.answered and news.question.answer.choices == (2,)
    assert world.shelf.get(asked.id).state == q.ANSWERED
    world.steps.read((news,))
    kept = world.shelf.get(asked.id)
    assert (kept.state, kept.read, kept.closed) == (q.READ, 1, world.now)
    assert world.events()[-1] == "question-read"
    (again,) = world.steps.wait([asked.id], seconds=600)
    assert again.answered and len(world.slept) == 3
    world.steps.read((again,))
    assert world.events().count("question-read") == 1


def test_an_answer_changed_while_it_was_shown_stays_unread(world, asked):
    world.answer(asked.id, 1)
    news = world.steps.wait([asked.id], seconds=0)
    world.answer(asked.id, 2, after=1)
    world.steps.read(news)
    kept = world.shelf.get(asked.id)
    assert (kept.state, kept.read, kept.closed) == (q.ANSWERED, 1, None)


def test_waiting_for_several_ends_with_the_first_that_moves(world):
    one, two = world.file(parts(), parts(question="In which colour?"))
    world.answer(one.id, 1)
    news = world.steps.wait([one.id, two.id], seconds=5)
    assert [item.question.id for item in news] == [one.id]
    world.steps.read(news)
    assert world.steps.wait([one.id, two.id], seconds=5) == ()
    world.steps.withdraw(two.id, "It is settled.", session="s-1")
    assert [item.question.id for item in world.steps.wait([one.id, two.id], seconds=5)] == [
        one.id, two.id]


def test_waiting_for_a_question_that_is_not_there_says_so(world):
    with pytest.raises(NoSuchQuestion):
        world.steps.wait(["ffffffffffff"], seconds=5)


# -- what is owed each tick --------------------------------------------------------------------


def _owed(world):
    return [(duty.kind, duty.question.id) for duty in world.steps.due()]


def test_a_new_question_is_noticed_once_and_several_together_once(world):
    one, two = world.file(parts(), parts(question="In which colour?"))
    assert _owed(world) == [("notice", one.id)]
    world.steps.settle(world.steps.due()[0])
    assert _owed(world) == []
    world.answer(one.id, 1)
    assert _owed(world) == [("point", one.id)]
    assert two.state == q.OPEN


def test_an_answer_to_one_keeps_no_notice_of_the_others_back(world):
    one, two = world.file(parts(), parts(question="In which colour?"))
    world.answer(one.id, 1)
    assert _owed(world) == [("point", one.id), ("notice", two.id)]


def test_what_this_mac_alone_showed_is_owed_to_a_device_for_all_filed_together(world):
    """DEC_ADR_045_B237: one interruption still, and the Mac is not asked to show it again."""
    one, two = world.file(parts(), parts(question="In which colour?"))
    (duty,) = world.steps.due()
    assert not duty.on_the_mac
    world.steps.settle(duty, received=False)
    assert world.steps.due() == (Duty("notice", world.shelf.get(one.id), on_the_mac=True),)
    world.answer(one.id, 1)
    (_point, duty) = world.steps.due()
    assert duty == Duty("notice", world.shelf.get(two.id), on_the_mac=True)
    world.steps.settle(duty)
    assert _owed(world) == [("point", one.id)]


def test_a_reminder_this_mac_alone_showed_is_owed_beside_a_batch_that_was_told(world):
    one, two = world.file(parts(), parts(question="In which colour?"))
    world.steps.settle(world.steps.due()[0])
    world.steps.put_off(two.id, world.now + 60, channel="oracle", evidence="A phone")
    world.now += 61
    (duty,) = world.steps.due()
    assert world.steps.settle(duty, received=False)
    assert _owed(world) == [("notice", two.id)]
    world.steps.settle(world.steps.due()[0])
    told = world.shelf.get(two.id).told
    assert set(told) == {"notice", "remind"} and _owed(world) == []
    assert one.told == {}


def test_a_reminder_that_was_received_is_its_notice_too(world):
    world.settings = QuestionSettings(where="window_first", window_minutes=60)
    (made,) = world.file()
    world.steps.put_off(made.id, world.now + 60, channel="oracle", evidence="A phone")
    world.now += 61 * 60
    world.steps.settle(world.steps.due()[0])
    assert _owed(world) == []


def test_window_first_waits_its_minutes(world):
    world.settings = QuestionSettings(where="window_first", window_minutes=10)
    (made,) = world.file()
    world.now += 599
    assert _owed(world) == []
    world.now += 1
    assert _owed(world) == [("notice", made.id)]


def test_the_window_is_told_once_an_answer_unless_somebody_waits(world, asked):
    world.steps.settle(world.steps.due()[0])
    world.answer(asked.id, 1)
    world.shelf.held[asked.id] = replace(world.shelf.get(asked.id),
                                         waiting={"process": 4711, "since": 1.0})
    assert _owed(world) == []
    world.alive.clear()
    assert _owed(world) == [("point", asked.id)]
    world.steps.settle(world.steps.due()[0])
    assert _owed(world) == []
    world.answer(asked.id, 2, after=1)
    assert _owed(world) == [("point", asked.id)]


def test_the_window_is_told_of_a_question_back_too(world, asked):
    world.steps.settle(world.steps.due()[0])
    world.steps.ask_back(asked.id, "Why?", channel="oracle", evidence="A phone")
    assert _owed(world) == [("asked", asked.id)]
    world.steps.settle(world.steps.due()[0])
    assert _owed(world) == []


def test_what_is_over_goes_after_its_days_and_what_waits_never_does(world, asked):
    (waits,) = world.file()
    for made in (asked, waits):
        world.steps.settle(Duty("notice", made))
    world.answer(asked.id, 1)
    world.steps.read(world.steps.wait([asked.id], seconds=0))
    world.now += 30 * DAY
    assert _owed(world) == []
    world.now += 1
    assert _owed(world) == [("delete", asked.id)]
    world.steps.settle(world.steps.due()[0])
    assert set(world.shelf.held) == {waits.id}
    world.steps.sweep()
    assert world.shelf.swept == 1


def test_a_duty_that_is_past_changes_nothing(world, asked):
    world.answer(asked.id, 1)
    before = world.shelf.get(asked.id)
    world.steps.settle(Duty("remind", asked))
    assert world.shelf.get(asked.id) == before


# -- the offer to ask aloud ---------------------------------------------------------------------

MINUTE = 60.0


@pytest.fixture
def aloud(world):
    """A question whose notice went out, in a project asked aloud at any hour."""
    world.settings = QuestionSettings(voice_hours=None)
    (made,) = world.file()
    world.steps.settle(world.steps.due()[0])
    return made


def _offers(world, ended=None):
    return [duty.question.id for duty in world.steps.due(lambda _question: ended)
            if duty.kind == "offer"]


def test_it_is_offered_aloud_once_when_its_turn_has_ended_for_the_minutes(world, aloud):
    world.now += 15 * MINUTE
    assert _offers(world) == []                          # the agent goes on with the rest
    ended = world.now
    world.now += 15 * MINUTE - 1
    assert _offers(world, ended) == []
    world.now += 1
    assert _offers(world, ended) == [aloud.id]
    (duty,) = world.steps.due(lambda _question: ended)
    assert duty.still and world.steps.settle(duty)
    assert _offers(world, ended) == []
    assert not world.steps.settle(duty)
    assert world.audited[-1] == {"event": "question-offered", "question": aloud.id,
                                 "project": "/work/billing", "session": "s-1",
                                 "channel": "voice"}
    assert world.events().count("question-offered") == 1


def _wait(world, one, seconds, between=5.0):
    """One turn of waiting in vain, and the moment until the agent's next step."""
    world.steps.wait([one.id], seconds=seconds)
    world.now += between


def test_an_agent_that_waits_in_turns_stands_still_all_the_while(world, aloud):
    _wait(world, aloud, 10 * MINUTE)
    seen = []
    world.on_sleep = lambda: seen.extend(
        (world.now, one) for one in _offers(world) if len(seen) == 0)
    _wait(world, aloud, 10 * MINUTE)
    assert seen == [(1000.0 + 15 * MINUTE, aloud.id)]


def test_a_wait_that_was_killed_is_gone_on_with_by_the_next(world, aloud):
    world.shelf.held[aloud.id] = replace(world.shelf.get(aloud.id), waiting={
        "process": 1, "since": 1000.0, "first": 1000.0, "until": 1000.0 + 10 * MINUTE})
    world.now += 9 * MINUTE
    assert _offers(world) == []
    seen = []
    world.on_sleep = lambda: seen.append(world.now) if _offers(world) else None
    _wait(world, aloud, 10 * MINUTE)
    assert seen[0] == 1000.0 + 15 * MINUTE


def test_an_agent_that_worked_in_between_begins_anew(world, aloud):
    _wait(world, aloud, 10 * MINUTE, between=20 * MINUTE)
    seen = []
    world.on_sleep = lambda: seen.extend(_offers(world))
    _wait(world, aloud, 10 * MINUTE)
    assert seen == []


def test_a_turn_that_ended_after_waiting_counts_from_the_waiting(world, aloud):
    _wait(world, aloud, 10 * MINUTE)
    ended = world.now
    world.now = 1000.0 + 15 * MINUTE
    assert _offers(world, ended) == [aloud.id]


def test_as_soon_as_it_is_asked_where_the_project_says_so(world, aloud):
    world.settings = QuestionSettings(voice_when="waiting", voice_after=5, voice_hours=None)
    world.now += 5 * MINUTE - 1
    assert _offers(world) == []
    world.now += 1
    assert _offers(world) == [aloud.id]
    assert world.steps.due()[0].still is False


def test_each_project_is_asked_for_its_settings_once_in_a_step_and_again_in_the_next(world, aloud):
    """A year's questions are kept, and what a project says of them is read from its files."""
    asked = []
    world.steps.settings = lambda project: asked.append(project) or world.settings
    world.file(parts(), parts(), parts())
    asked.clear()
    world.now += DAY
    world.steps.due(lambda _question: 1000.0)
    assert asked == [BILLING.project]
    world.settings = QuestionSettings(voice_after=None)
    assert not any(duty.kind == "offer" for duty in world.steps.due(lambda _question: 1000.0))
    assert asked == [BILLING.project] * 2


def test_never_is_never(world, aloud):
    world.settings = QuestionSettings(voice_after=None, voice_hours=None)
    world.now += DAY
    assert _offers(world, 1000.0) == []


@pytest.mark.parametrize(("hours", "inside", "outside"), [
    ((8, 21), (8, 14, 20), (7, 21, 23, 0)), ((22, 6), (22, 23, 0, 5), (6, 12, 21)),
    ((0, 24), (0, 12, 23), ()), (None, (0, 3, 12, 23), ())])
def test_only_inside_the_hours_which_may_go_over_midnight(world, aloud, hours, inside, outside):
    world.settings = QuestionSettings(voice_hours=hours)
    world.now += DAY
    for hour in (*inside, *outside):
        world.steps.hour = lambda _at, hour=hour: hour
        assert _offers(world, 1000.0) == ([aloud.id] if hour in inside else []), hour


def test_the_notice_comes_first_and_the_minutes_run_from_it(world):
    world.settings = QuestionSettings(where="window_first", window_minutes=30, voice_hours=None)
    (made,) = world.file()
    world.now += 30 * MINUTE
    (first,) = world.steps.due(lambda _question: 1000.0)
    assert first.kind == "notice"
    world.steps.settle(first)
    assert _offers(world, 1000.0) == []
    world.now += 15 * MINUTE
    assert _offers(world, 1000.0) == [made.id]


def test_nothing_is_offered_where_the_user_is_busy_with_it_or_it_is_no_longer_asked(world, aloud):
    world.now += DAY
    assert _offers(world, 1000.0) == [aloud.id]
    world.steps.seen(aloud.id)
    world.now += 59
    assert _offers(world, 1000.0) == []                  # it is on somebody's screen
    world.now += 2
    assert _offers(world, 1000.0) == [aloud.id]
    world.steps.ask_back(aloud.id, "Why?", channel="oracle", evidence="A phone")
    assert _offers(world, 1000.0) == []                  # it is the agent's turn
    world.steps.read(world.steps.wait([aloud.id], seconds=0))
    _reply(world, aloud)
    assert _offers(world, 1000.0) == []                  # the minutes begin with the reply
    world.now += 15 * MINUTE
    assert _offers(world, 1000.0) == [aloud.id]
    world.steps.put_off(aloud.id, world.now + 60, channel="oracle", evidence="A phone")
    assert _offers(world, 1000.0) == []
    world.now += 61
    world.steps.settle(world.steps.due()[0])
    assert _offers(world, 1000.0) == []                  # they begin with the reminder
    world.now += 15 * MINUTE
    (duty,) = world.steps.due(lambda _question: 1000.0)
    world.answer(aloud.id, 1)
    assert _offers(world, 1000.0) == [] and not world.steps.settle(duty)


def test_one_that_is_not_complete_is_not_offered(world):
    world.settings = QuestionSettings(incomplete="mark", voice_hours=None)
    world.file(parts(about=None))
    world.steps.settle(world.steps.due()[0])
    world.now += DAY
    assert _offers(world, 1000.0) == []


def test_several_filed_together_are_offered_once(world):
    world.settings = QuestionSettings(voice_hours=None)
    one, two = world.file(parts(), parts(question="In which colour?"))
    world.steps.settle(world.steps.due()[0])
    world.now += DAY
    assert _offers(world, 1000.0) == [one.id]
    world.steps.settle(world.steps.due(lambda _question: 1000.0)[0])
    assert _offers(world, 1000.0) == []
    assert two.batch == one.batch


# -- the audit -------------------------------------------------------------------------------


def test_no_word_caption_or_picture_reaches_the_audit(world, asked):
    with pytest.raises(Incomplete):
        world.file(parts(about=None, urgent_salary_talk="x"))
    world.steps.ask_back(asked.id, "Why smaller?", channel="oracle", evidence="A phone")
    world.steps.read(world.steps.wait([asked.id], seconds=0))
    _reply(world, asked)
    world.steps.put_off(asked.id, world.now + 9, channel="oracle", evidence="A phone")
    sent = world.steps.attach(asked.id, png(3, 3), channel="oracle", evidence="A phone")
    world.answer(asked.id, 1, words="In grey, please", files=(sent.file,))
    world.steps.read(world.steps.wait([asked.id], seconds=0))
    (other,) = world.file()
    world.steps.withdraw(other.id, "It is settled.", session="s-1")
    assert set(world.events()) == {
        "question-filed", "question-refused", "question-answered", "question-asked-back",
        "question-replied", "question-put-off", "question-taken-back", "question-read"}
    text = json.dumps(world.audited)
    raw = parts()
    for words in ("Why smaller", "In grey", "More of them fit", "It is settled", "urgent_salary",
                  raw["question"], raw["about"], raw["why_now"], "Smaller", "As large",
                  "Finished tasks drawn", "What was tried", "The colours", "small.png",
                  "Draw the lines", sent.file):
        assert words not in text, words
    answered = next(one for one in world.audited if one["event"] == "question-answered")
    assert answered == {
        "event": "question-answered", "question": asked.id, "project": "/work/billing",
        "session": "s-1", "channel": "oracle", "device": "A phone", "answer": 1, "choices": [1],
        "words": {"length": 15, "sha256": q.words_hash("In grey, please")}, "files": 1}


def test_a_witness_says_who_and_when():
    window = Window()
    asked = q.Question(id="0123456789ab", project="p", project_name="P", session="s",
                       question="Q?", filed=5.0, host="w")
    window.typed["w", "yes"] = 6.0
    assert TypedInWindow(window).vouch(asked, "yes", None) == Vouched("", 6.0)
    assert TypedInWindow(window).vouch(asked, "no", None) is None
    assert PairedDevice(lambda _d: True).vouch(asked, "", "A phone") == Vouched("A phone", None)
    assert PairedDevice(lambda _d: True).vouch(asked, "", 3) is None


# -- several processes at one moment -----------------------------------------------------------

_ANSWERER = textwrap.dedent("""
    import json, os, sys, time
    from pathlib import Path
    from invariant.core.questions import QuestionSettings
    from invariant.core.questionstore import QuestionStore
    from invariant.domains.questions import PairedDevice, Questions

    root, gate, log, number, ids = (sys.argv[1], Path(sys.argv[2]), sys.argv[3],
                                    int(sys.argv[4]), sys.argv[5:])
    def audit(entry):
        fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        os.write(fd, (json.dumps(entry) + "\\n").encode())
        os.close(fd)
    channel = "oracle" if number % 2 else "window"
    steps = Questions(QuestionStore(Path(root)), scan=lambda _t: [], clock=time.time,
                      settings=lambda _p: QuestionSettings(), audit=audit,
                      witnesses={channel: PairedDevice(lambda _d: True)})
    Path(f"{gate}.ready.{number}").touch()
    while not gate.exists():
        time.sleep(0.002)
    told = []
    for one in ids:
        done = steps.answer(one, choices=(1 + number % 2,), words=f"from {number}",
                            channel=channel, evidence=f"Phone {number}")
        told.append([done.counted, done.question.answer.device])
    print(json.dumps(told))
""")


def test_phone_and_window_answering_at_one_moment_leave_exactly_one_answer(tmp_path):
    store, log = QuestionStore(tmp_path / "home" / "questions"), tmp_path / "actions.log"
    ids = [f"{number:012x}" for number in range(1, 7)]
    for id_ in ids:
        store.create(q.Question(
            id=id_, project="p", project_name="Billing", session="s", question="Which?", filed=1.0,
            choices=(q.Choice("Smaller", "More fit."), q.Choice("Larger", "Two fit."))), {})
    told = [json.loads(out) for out in race(_ANSWERER, tmp_path, [
        [str(store.root), "GATE", str(log), str(number), *ids] for number in range(4)])]
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    for place, id_ in enumerate(ids):
        (answer,) = store.get(id_).answers
        assert [said[place][0] for said in told].count(True) == 1
        assert {said[place][1] for said in told} == {answer.device}
        assert [one["device"] for one in lines if one["question"] == id_] == [answer.device]
