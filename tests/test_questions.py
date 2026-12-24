"""ADR-045 increment 8: what a question is once it is filed, and how it moves.

``core/questions``: the states it goes through (DEC_ADR_045_D18), what an
answer may hold and which one counts (D20), the forms its window shows, and
the record as it is kept.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from test_questiondraft import BILLING, OPEN, draft, question

from invariant.core import questions as q
from invariant.core.errors import StateError
from invariant.core.questiondraft import build
from invariant.core.questions import Answer, NotNow, NotTaken, Question

# -- how it moves -----------------------------------------------------------------------


@pytest.mark.parametrize(("state", "step", "becomes"), [
    (q.OPEN, "ask_back", q.OPEN), (q.OPEN, "reply", q.OPEN), (q.OPEN, "put_off", q.PUT_OFF),
    (q.OPEN, "answer", q.ANSWERED), (q.OPEN, "withdraw", q.TAKEN_BACK),
    (q.PUT_OFF, "remind", q.OPEN), (q.PUT_OFF, "answer", q.ANSWERED),
    (q.PUT_OFF, "ask_back", q.PUT_OFF), (q.PUT_OFF, "reply", q.PUT_OFF),
    (q.PUT_OFF, "put_off", q.PUT_OFF), (q.PUT_OFF, "withdraw", q.TAKEN_BACK),
    (q.ANSWERED, "read", q.READ), (q.ANSWERED, "answer", q.ANSWERED),
    (q.READ, "answer", q.ANSWERED), (q.READ, "read", q.READ),
])
def test_a_question_moves_as_the_diagram_draws_it(state, step, becomes):
    assert q.moved(question(state=state), step) == becomes


@pytest.mark.parametrize(("state", "step", "says"), [
    (q.ANSWERED, "put_off", "answered already"), (q.READ, "withdraw", "answered already"),
    (q.ANSWERED, "ask_back", "answered already"), (q.READ, "reply", "answered already"),
    (q.TAKEN_BACK, "answer", "taken back"), (q.TAKEN_BACK, "withdraw", "taken back"),
    (q.OPEN, "read", "not answered yet"), (q.OPEN, "remind", "not put off"),
])
def test_every_other_step_is_refused_in_words(state, step, says):
    with pytest.raises(NotNow, match=says):
        q.moved(question(state=state), step)


# -- an answer --------------------------------------------------------------------------


def _answer(**fields) -> Answer:
    return Answer(**{"channel": "oracle", "at": 200.0, "choices": (1,), **fields})


def test_an_answer_is_a_choice_or_words_or_what_was_sent_or_all_of_it():
    upload = q.Upload(file="f" * 64, type="png", size=9, at=1.0)
    open_one = question(uploads=(upload,))
    for fields in ({}, {"choices": (), "words": "Both, small ones first."},
                   {"choices": (), "files": ("f" * 64,)}, {"words": "And in grey."}):
        taken = q.taken(open_one, _answer(**fields), after=0)
        assert taken.state == q.ANSWERED and taken.answers == (_answer(**fields),)


@pytest.mark.parametrize(("fields", "says"), [
    ({"choices": ()}, "Nothing was answered"),
    ({"choices": (), "words": "  "}, "Nothing was answered"),
    ({"choices": (3,)}, "no choice 3"), ({"choices": (0,)}, "no choice 0"),
    ({"choices": (1, 2)}, "One choice"), ({"files": ("e" * 64,)}, "was not kept"),
])
def test_an_answer_that_does_not_fit_the_question_is_refused(fields, says):
    with pytest.raises(NotTaken, match=says):
        q.taken(question(), _answer(**fields), after=0)


def test_several_choices_where_the_agent_allows_it_each_once_in_their_order():
    taken = q.taken(question(many=True), _answer(choices=(2, 1, 2)), after=0)
    assert taken.answers[0].choices == (1, 2)


def test_a_second_answer_changes_nothing():
    answered = q.taken(question(), _answer(), after=0)
    assert q.taken(answered, _answer(choices=(2,), at=201.0), after=0) is None
    assert q.taken(answered, _answer(choices=(2,), at=900.0), after=0) is None
    # It is told what stands, not that it would not have fitted.
    assert q.taken(answered, _answer(choices=(9,), at=201.0), after=0) is None


def test_it_may_be_changed_for_one_minute_from_the_first():
    answered = q.taken(question(), _answer(), after=0)
    changed = q.taken(answered, _answer(choices=(2,), at=230.0), after=1)
    assert [a.choices for a in changed.answers] == [(1,), (2,)]
    assert q.taken(changed, _answer(at=260.0), after=2).state == q.ANSWERED
    with pytest.raises(NotNow, match="minute"):
        q.taken(changed, _answer(at=260.1), after=2)


def test_a_change_after_it_was_read_is_unread_again():
    answered = q.taken(question(), _answer(), after=0)
    read = replace(answered, state=q.READ, read=1, closed=210.0)
    changed = q.taken(read, _answer(choices=(2,), at=215.0), after=1)
    assert (changed.state, changed.closed) == (q.ANSWERED, None)


def test_a_question_taken_back_takes_no_answer():
    with pytest.raises(NotNow, match="taken back"):
        q.taken(question(state=q.TAKEN_BACK), _answer(), after=0)


# -- asking back ------------------------------------------------------------------------


def _said(by, words, to=0):
    return q.Talk(by=by, words=words, at=1.0, to=to)


def test_what_was_asked_back_is_owed_until_a_reply_that_had_seen_it():
    asked = question(talk=(_said("you", "Why?"),))
    assert [t.words for t in q.asked_back(asked)] == ["Why?"]
    # A second one came while the agent wrote: the reply did not see it.
    crossed = replace(asked, talk=(*asked.talk, _said("you", "And how?"),
                                   _said("agent", "Because.", to=1)))
    assert [t.words for t in q.asked_back(crossed)] == ["And how?"]
    done = replace(crossed, talk=(*crossed.talk, _said("agent", "So.", to=3)))
    assert q.asked_back(done) == ()


# -- what the window and the agent read ----------------------------------------------------


def test_the_short_form_is_the_question_its_choices_and_where_the_whole_is():
    assert q.short(question(place="1 of 3")) == (
        "A question for you (1 of 3):\n"
        "How should the finished tasks be drawn?\n"
        "  1. Smaller (recommended)\n"
        "  2. As large as the others (will ask for your sign-off)\n"
        "What it is about, what each choice leads to and what is attached: whole in Oracle.")
    assert q.short(question(), where="oracle") == "A question waits for you in Oracle."


def test_the_short_form_of_an_open_question_shows_the_proposed_answer():
    made = build(draft(choices=None, open=OPEN, attached=None,
                       recommends={"answer": "Line map", "why": "It says what it shows."}),
                 id="0123456789ab", asker=BILLING, filed=1.0)
    assert "Proposed: Line map" in q.short(made)
    assert "Proposed answer: Line map" in q.whole(made, lambda _file: "")


def test_the_whole_form_holds_every_part_for_a_window_without_a_page():
    text = q.whole(question(lacks=({"part": "about", "says": "is thin", "would_do": "x"},)),
                   lambda file: f"/kept/{file[:4]}")
    for words in ("How should the finished tasks", "What this is about:", "Why now:", "Smaller",
                  "More of them fit", "The agent recommends 1:", "You look for what comes",
                  "Finished tasks drawn smaller: /kept/", "The colours", "Not complete"):
        assert words in text


def test_what_stands_is_said_to_the_agent_with_what_to_run():
    lines = q.standing([question(), question(state=q.ANSWERED), question(state=q.READ),
                        question(state=q.PUT_OFF), question(state=q.TAKEN_BACK)])
    assert len(lines) == 3
    assert "is not answered yet" in lines[0] and "is answered and you have not read it" in lines[1]
    assert all("invariant ask wait 0123456789ab" in line for line in lines)


@pytest.mark.parametrize(("state", "settled"), [
    (q.OPEN, False), (q.PUT_OFF, False), (q.ANSWERED, False), (q.READ, True),
    (q.TAKEN_BACK, True)])
def test_a_question_is_settled_once_its_answer_is_read_or_it_is_taken_back(state, settled):
    assert q.settled(question(state=state)) is settled


def test_words_are_compared_by_a_hash_that_no_line_ending_moves():
    assert q.words_hash(" Smaller,\r\nplease \n") == q.words_hash("Smaller,\nplease")
    assert q.words_hash("Smaller") != q.words_hash("smaller")


# -- as it is kept ---------------------------------------------------------------------


def test_a_record_comes_back_as_it_was_and_keeps_what_another_build_wrote():
    made = q.taken(question(talk=(_said("you", "Why?"),),
                            uploads=(q.Upload(file="f" * 64, type="png", size=9, at=1.0),)),
                   _answer(files=("f" * 64,), device="A phone"), after=0)
    raw = made.to_dict()
    raw["later_field"] = 1
    raw["choices"][0]["weight"] = 2
    again = Question.from_dict(raw)
    assert again.to_dict() == raw
    assert replace(again, _extra={}).choices[1] == made.choices[1]
    assert again.answers == made.answers and again.talk == made.talk
    assert again.recommends == made.recommends


@pytest.mark.parametrize("raw", [[], {"id": "x"}, {"id": "0123456789ab", "choices": [3]}])
def test_a_record_that_is_none_is_said_to_be_so(raw):
    with pytest.raises(StateError):
        Question.from_dict(raw)
