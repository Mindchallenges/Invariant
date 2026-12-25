"""BUG_236, landing 2: Claude Code's question dialog, both ways (``hosts/claude_code_dialog``,
DEC_ADR_045_B236C).

The payloads are those Claude Code 2.1.358 handed its hooks on 2026-12-25 with a stand-in
for the model's API; the shapes of ``answers`` are also those of recorded results since
2.1.291.
"""

from __future__ import annotations

import json

import pytest
from test_questiondraft import question

from invariant.core.dialogs import Asked, Tapped, same
from invariant.core.questions import Choice, OpenAnswer
from invariant.hosts.claude_code_dialog import QUESTION_DIALOG as DIALOG
from invariant.hosts.claude_code_dialog import REMARK

ASKS = {"questions": [{"question": "Which ones?", "header": "Many", "multiSelect": True,
                       "options": [{"label": "A, first", "description": "a"},
                                   {"label": "B", "description": "b"},
                                   {"label": "C", "description": "c"}]}]}


def came_back(answers, asks=ASKS, **more) -> dict:
    """A ``PostToolUse`` payload: the answers stand in the input and in the response."""
    return {"tool_name": "AskUserQuestion", "tool_use_id": "toolu_1",
            "tool_input": {**asks, "answers": answers, "annotations": {}},
            "tool_response": {**asks, "answers": answers, "annotations": {}}, **more}


def one(many=True) -> dict:
    return {"questions": [{**ASKS["questions"][0], "multiSelect": many}]}


# -- what a call asks ------------------------------------------------------------------


def test_the_questions_of_a_call_are_read():
    assert DIALOG.asks(ASKS) == (Asked("Which ones?", ("A, first", "B", "C"), True),)


@pytest.mark.parametrize("given", [
    None, [], {}, {"questions": None}, {"questions": [1]}, {"questions": [{}]},
    {"questions": [{"question": 3, "options": []}]},
    {"questions": [{"question": "A?", "options": [{"label": 1}]}]},
    {"questions": [{"question": "A?", "options": "B"}]}])
def test_a_call_of_another_shape_asks_nothing(given):
    assert DIALOG.asks(given) == ()


# -- the call that asks a filed question -----------------------------------------------


def test_a_filed_question_becomes_the_call_that_asks_it():
    filed = question()
    (call,) = DIALOG.dialogs((filed,), in_short=True)
    (item,) = call["questions"]
    assert item["question"].startswith(filed.question) and "Oracle" in item["question"]
    assert [o["label"] for o in item["options"]] == ["Smaller", "As large as the others"]
    assert item["options"][0]["description"] == "Recommended. More of them fit on a phone."
    assert "sign-off" in item["options"][1]["description"]
    assert item["multiSelect"] is False and 0 < len(item["header"]) <= 12
    assert DIALOG.asks(call)[0].text == filed.question and same(DIALOG.asks(call)[0], filed)
    (bare,) = DIALOG.dialogs((filed,), in_short=False)
    assert bare["questions"][0]["question"] == filed.question


def choices(*titles) -> tuple[Choice, ...]:
    return tuple(Choice(title, f"{title} it is.") for title in titles)


@pytest.mark.parametrize("cannot", [
    {"choices": (), "open": OpenAnswer("A name.", "Line map")},
    {"choices": choices("A", "B", "C", "D", "E")}, {"choices": choices("A", " a", "A")},
    {"choices": choices("A")}])
def test_a_question_it_cannot_hold_gets_no_dialog_and_keeps_none_from_the_others(cannot):
    fits, other = question(id="1" * 12, question="Which?"), question(id="2" * 12, **cannot)
    assert DIALOG.dialogs((other,), in_short=True) == ()
    (call,) = DIALOG.dialogs((other, fits), in_short=True)
    assert DIALOG.asks(call)[0].text.startswith("Which?") and len(call["questions"]) == 1


def test_more_than_four_are_asked_in_dialogs_of_four():
    many = [question(id=f"{n:012x}", question=f"Question number {n}?", place=f"{n} of 5")
            for n in range(1, 6)]
    calls = DIALOG.dialogs(many, in_short=True)
    assert [len(call["questions"]) for call in calls] == [4, 1]
    assert calls[0]["questions"][0]["header"] == "1 of 5"


def test_only_the_remark_it_adds_itself_is_taken_off():
    call = {"questions": [{**ASKS["questions"][0], "question": f"Which ones? And now?{REMARK}"}]}
    assert DIALOG.asks(call)[0].text == "Which ones? And now?"
    call["questions"][0]["question"] = f"Which ones?{REMARK} And now?"
    assert DIALOG.asks(call)[0].text == f"Which ones?{REMARK} And now?"


def test_two_with_the_same_words_are_asked_in_two_dialogs():
    """Its answers are told apart by the words alone."""
    one, two = question(id="1" * 12), question(id="2" * 12, choices=choices("Red", "Grey"))
    other = question(id="3" * 12, question="Which?")
    calls = DIALOG.dialogs((one, two, other), in_short=True)
    assert [[a.text for a in DIALOG.asks(call)] for call in calls] == [
        [one.question], [two.question, "Which?"]]
    twice = {"questions": [*calls[0]["questions"], calls[1]["questions"][0]]}
    assert DIALOG.asks(twice) == ()


def test_a_call_with_some_of_its_questions_alone():
    call = {"questions": [{**ASKS["questions"][0], "question": f"{n}?"} for n in range(3)]}
    assert [one["question"] for one in DIALOG.again(call, (0, 2))["questions"]] == ["0?", "2?"]


# -- what came back --------------------------------------------------------------------


@pytest.mark.parametrize(("many", "text", "picked"), [
    (False, "B", Tapped((2,))), (False, "A, first", Tapped((1,))),
    (False, "neither, draw dots", Tapped((), "neither, draw dots")),
    (True, "B", Tapped((2,))),
    (True, '"A, first", C, plus mine', Tapped((1, 3), "plus mine")),    # as 2.1.358 writes it
    (True, "A, first, C", Tapped((1, 3))),                              # as before
    (True, 'C, "plus, mine"', Tapped((3,), "plus, mine")),
    (True, "Cats", Tapped((), "Cats")), (True, "B, B", Tapped((2,), "B"))])
def test_what_the_user_picked_and_wrote_is_told_apart(many, text, picked):
    assert DIALOG.tapped(came_back({"Which ones?": text}, one(many))) == (picked,)


@pytest.mark.parametrize("payload", [
    came_back({}), came_back({"Which ones?": "  "}), came_back({"Which ones?": 3}),
    came_back({}, tool_response="Error: declined"), came_back({}, tool_response=None)])
def test_a_skipped_question_and_a_declined_dialog_answer_nothing(payload):
    payload["tool_input"].pop("answers")
    assert DIALOG.tapped(payload) == (None,)


# -- closing it, and saying what counts ------------------------------------------------


def test_with_the_remark_the_answers_still_find_their_question():
    asks = {"questions": [{**one(False)["questions"][0], "question": f"Which ones?{REMARK}"}]}
    assert DIALOG.tapped(came_back({f"Which ones?{REMARK}": "B"}, asks)) == (Tapped((2,)),)
    answers = DIALOG.answered(asks, ("B",))["hookSpecificOutput"]["decision"]["updatedInput"]
    assert answers["answers"] == {f"Which ones?{REMARK}": "B"}


def test_the_hooks_two_ways_to_close_it():
    decision = DIALOG.answered(ASKS, ("B. In their words: soon",))["hookSpecificOutput"]
    assert decision == {"hookEventName": "PermissionRequest", "decision": {
        "behavior": "allow",
        "updatedInput": {**ASKS, "answers": {"Which ones?": "B. In their words: soon"}}}}
    decision = DIALOG.closed("Your user asks back.")["hookSpecificOutput"]["decision"]
    assert decision == {"behavior": "deny", "message": "Your user asks back."}


def test_the_user_reads_one_line_and_the_agent_another():
    kept = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "News."}}
    said = DIALOG.told(kept, agent="It counts.", user="Oracle was first.")
    assert said["systemMessage"] == "Oracle was first."
    assert said["hookSpecificOutput"]["additionalContext"] == "News.\nIt counts."
    said = DIALOG.told({}, agent="It counts.", user="")
    assert "systemMessage" not in said and json.dumps(said).count("It counts.") == 1
