"""BUG_236, landing 2: what a filed question is in a host's own dialog, whatever host
draws it (``core/dialogs``, DEC_ADR_045_B236B)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from test_questiondraft import question

from invariant.core.dialogs import (
    ASKED_BACK,
    UNCLOSED,
    Asked,
    barred,
    elsewhere,
    filed,
    said,
    same,
    shown,
    standing,
    still_asked,
)
from invariant.core.questions import (
    AGENT,
    ANSWERED,
    OPEN,
    ORACLE,
    PUT_OFF,
    READ,
    TAKEN_BACK,
    YOU,
    Answer,
    Talk,
)


def asked(one, **changed) -> Asked:
    return Asked(**{"text": one.question, "choices": tuple(c.title for c in one.choices),
                    "many": one.many, **changed})


def test_a_dialog_asks_a_question_in_its_words_its_choices_in_order_and_its_kind():
    one = question()
    titles = tuple(c.title for c in one.choices)
    assert same(asked(one), one)
    assert same(asked(one, text=f"  {one.question}\n"), one)
    for changed in ({"text": "How should it be?"}, {"text": one.question + "x"},
                    {"text": f"{one.question} And land it?"},
                    {"choices": titles[::-1]}, {"choices": titles[:1]}, {"many": True}):
        assert not same(asked(one, **changed), one), changed


def test_it_asks_all_of_them_or_none():
    first, second = question(id="1" * 12), question(id="2" * 12, question="In which colour?")
    held = (first, second)
    assert filed((asked(second), asked(first)), held) == (second, first)
    assert filed((asked(first), Asked("Something else?", ("A", "B"))), held) == ()
    assert filed((), held) == ()


@pytest.mark.parametrize(("state", "found"), [
    (OPEN, True), (PUT_OFF, True), (ANSWERED, True), (READ, False), (TAKEN_BACK, False)])
def test_a_question_that_is_over_is_asked_by_no_dialog(state, found):
    one = question(state=state)
    assert (filed((asked(one),), (one,)) == (one,)) is found


def test_one_that_begins_like_another_is_never_taken_for_it():
    short = question(id="1" * 12, question="Delete the old branch?")
    long = question(id="2" * 12, question="Delete the old branch? It has unmerged work.")
    for held in ((short, long), (long, short)):
        assert filed((asked(short), asked(long)), held) == (short, long)
        assert filed((asked(long),), held) == (long,)
    assert filed((asked(short, text="Delete the old branch? And push main?"),), (short, long)) == ()


def test_each_part_asks_a_question_of_its_own():
    one, two = question(id="1" * 12, place="1 of 2"), question(id="2" * 12, place="2 of 2")
    assert filed((asked(one), asked(one)), (one, two)) == (one, two)
    assert filed((asked(one), asked(one)), (one,)) == ()
    assert filed((asked(one),), (replace(one, state=ANSWERED), two)) == (two,)


def test_of_two_alike_the_one_filed_last_is_meant():
    old, new = question(id="1" * 12, filed=1.0), question(id="2" * 12, filed=2.0)
    assert filed((asked(new),), (old, new)) == (new,)
    done = replace(new, state=ANSWERED)                 # and it is to be read, not asked anew
    assert filed((asked(new),), (old, done)) == (done,)


def test_a_dialog_open_in_another_conversation_is_known_while_somebody_waits_beside_it():
    one = question(dialog={"call": "a", "window": "w1"}, waiting={"process": 7})
    assert elsewhere(one, "w2", {7}.__contains__)
    assert not elsewhere(one, "w1", {7}.__contains__)
    assert not elsewhere(one, "w2", set().__contains__)
    assert not elsewhere(question(waiting={"process": 7}), "w2", {7}.__contains__)


@pytest.mark.parametrize(("where", "reaches", "closes", "why"), [
    ("both", True, True, None), ("window_first", True, True, None),
    ("oracle", True, True, ORACLE), ("both", True, False, UNCLOSED),
    ("oracle", False, False, None), ("both", False, False, None)])
def test_why_no_dialog_may_ask_here(where, reaches, closes, why):
    assert barred(where, reaches=lambda: reaches, closes=lambda: closes) == why


def test_how_what_a_windows_dialog_asks_stands_as_far_as_it_is_known():
    def one(n, state, call="a", window="w1", since=1.0, of=1, part=0):
        given = (Answer("oracle", 1.0, (1,)),) if state in (ANSWERED, READ) else ()
        return question(id=f"{n:012x}", state=state, answers=given, dialog={
            "call": call, "window": window, "since": since, "of": of, "part": part})

    def of(*held):
        return {window: stands for (_project, window), stands in shown(held).items()}

    assert of(one(1, OPEN)) == {"w1": OPEN} == of(one(1, PUT_OFF))
    assert of(one(1, ANSWERED)) == {"w1": ANSWERED} == of(one(1, READ))
    assert of(one(1, TAKEN_BACK)) == {} == of(question())
    assert of(one(1, ANSWERED, of=2), one(2, OPEN, of=2, part=1)) == {"w1": OPEN}
    assert of(one(1, ANSWERED, of=2)) == {}, "the other one is not known"
    assert of(one(1, ANSWERED), one(2, OPEN, call="b", since=2.0)) == {"w1": OPEN}, "the newest"
    assert of(one(1, ANSWERED), one(2, OPEN, window="w2")) == {"w1": ANSWERED, "w2": OPEN}


def test_what_is_asked_again_after_a_reply_and_what_waits_for_one_first():
    back = (Talk(YOU, "Why?", 1.0),)
    one, two, three, four = (question(id=str(n) * 12, batch="b") for n in range(1, 5))
    two, three = replace(two, talk=back), replace(three, state=PUT_OFF)
    other = question(id="5" * 12)
    assert still_asked(one, (one, two, three, four, other)) == ((one, four), (two,))
    assert still_asked(other, (one, other)) == ((other,), ())


def test_what_was_answered_or_put_off_may_not_open():
    still, off, done = question(), question(state=PUT_OFF), question(state=ANSWERED)
    assert standing((still,)) is None
    assert standing((still, off)) == PUT_OFF
    assert standing((off, done, still)) == ANSWERED
    back = question(talk=(Talk(YOU, "What does it cost?", 1.0),))
    assert standing((back,)) == ASKED_BACK             # it is to be replied to first
    assert standing((replace(back, talk=(*back.talk, Talk(AGENT, "Nothing.", 2.0, to=1))),)) is None


@pytest.mark.parametrize(("answer", "line"), [
    ({"choices": (2,)}, "As large as the others"),
    ({"choices": (1, 2)}, "Smaller, As large as the others"),
    ({"words": "neither of them"}, "neither of them"),
    ({"choices": (1,), "words": "but the last one large"},
     "Smaller. In their words: but the last one large"),
    ({"choices": (1,), "files": ("a", "b")}, "Smaller. With 2 pictures"),
    ({"files": ("a",)}, "With 1 picture")])
def test_an_answer_is_one_line(answer, line):
    assert said(question(many=True), Answer("oracle", 1.0, **answer)) == line
