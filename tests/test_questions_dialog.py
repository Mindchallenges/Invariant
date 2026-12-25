"""BUG_236, landing 2: a filed question beside its host's open dialog, as the use case
steps it (``domains/questions``, DEC_ADR_045_B236B)."""

from __future__ import annotations

import pytest
from test_questiondraft import parts
from test_questions_steps import World, asked, world  # noqa: F401 - the fixtures

from invariant.core.errors import StateError
from invariant.core.questions import ANSWERED, DIALOG, OPEN, PUT_OFF, READ, TAKEN_BACK
from invariant.domains.questions import GONE, OVER_TIME, NobodyAnswered, TappedInDialog

CALL, WINDOW = "toolu_1", "window-1"


@pytest.fixture
def shown(world, asked):  # noqa: F811
    """The question while a dialog shows it."""
    world.steps.witnesses[DIALOG] = TappedInDialog()
    world.steps.opened([asked.id], call=CALL, window=WINDOW)
    return world.shelf.get(asked.id)


def stand(world, *ids, **more):  # noqa: F811
    return world.steps.stand(ids, call=CALL, **{"seconds": 60, **more})


# -- which dialog shows it -------------------------------------------------------------


def test_the_call_that_shows_it_is_noted_and_cleared(world, shown):  # noqa: F811
    assert shown.dialog == {"call": CALL, "window": WINDOW, "since": world.now, "part": 0,
                            "of": 1}
    assert [one.id for one in world.steps.shown_by(WINDOW)] == [shown.id]
    assert world.steps.shown_by(WINDOW, "toolu_2") == () == world.steps.shown_by("window-2")
    world.steps.shut(WINDOW, "toolu_2")
    assert world.shelf.get(shown.id).dialog is not None
    world.steps.shut(WINDOW)
    assert world.shelf.get(shown.id).dialog is None


def test_each_is_noted_with_its_place_and_found_by_it(world):  # noqa: F811
    one, two = world.file(parts(), parts(question="In which colour?"))
    world.steps.opened([two.id, one.id], call=CALL, window=WINDOW)
    assert [q.id for q in world.steps.shown_by(WINDOW, CALL)] == [two.id, one.id]


def test_a_dialog_somebody_waits_beside_is_not_taken_over(world, shown):  # noqa: F811
    def noted():
        return world.shelf.get(shown.id).dialog["window"]

    seen = []

    def on_sleep():
        world.steps.opened([shown.id], call="toolu_2", window="window-2")
        seen.append(noted())

    world.on_sleep = on_sleep
    stand(world, shown.id, seconds=1)
    assert seen == [WINDOW]
    world.steps.opened([shown.id], call="toolu_2", window="window-2")
    assert noted() == "window-2"                        # nobody was beside it any more


def test_a_dialog_is_nobodys_decision_and_leaves_no_line(world, shown):  # noqa: F811
    world.steps.shut(WINDOW)
    assert world.events() == ["question-filed"]


# -- a tap in it -----------------------------------------------------------------------


def test_a_tap_counts_only_with_the_call_that_shows_this_question(world, shown):  # noqa: F811
    for evidence in (None, "", "toolu_2", 1):
        with pytest.raises(NobodyAnswered):
            world.answer(shown.id, 1, channel=DIALOG, evidence=evidence)
    taken = world.answer(shown.id, 1, channel=DIALOG, evidence=CALL)
    assert taken.counted and taken.question.state == ANSWERED
    assert taken.question.answer.channel == DIALOG


def test_without_an_open_dialog_no_call_vouches(world, asked):  # noqa: F811
    world.steps.witnesses[DIALOG] = TappedInDialog()
    with pytest.raises(NobodyAnswered):
        world.answer(asked.id, 1, channel=DIALOG, evidence=None)


@pytest.mark.parametrize("first", ["oracle", DIALOG])
def test_of_two_in_one_second_the_first_counts(world, shown, first):  # noqa: F811
    evidence = {"oracle": "A phone", DIALOG: CALL}
    second = DIALOG if first == "oracle" else "oracle"
    assert world.answer(shown.id, 1, channel=first, evidence=evidence[first], after=0).counted
    late = world.answer(shown.id, 2, channel=second, evidence=evidence[second], after=0)
    assert not late.counted and late.question.answer.channel == first
    assert late.question.answer.choices == (1,)


# -- waiting beside it -----------------------------------------------------------------


def test_it_ends_with_the_answer_and_was_the_questions_wait_meanwhile(world, shown):  # noqa: F811
    seen = []

    def on_sleep():
        seen.append(world.shelf.get(shown.id).waiting["process"])
        if len(seen) == 3:
            world.answer(shown.id, 2)

    world.on_sleep = on_sleep
    stood = stand(world, shown.id)
    assert (stood.why, [one.id for one in stood.questions]) == (ANSWERED, [shown.id])
    assert seen == [4711] * 3
    now = world.shelf.get(shown.id)
    assert now.waiting is None and now.state == ANSWERED    # its agent has not read it


@pytest.mark.parametrize(("step", "why"), [
    (lambda w, one: w.steps.ask_back(one, "Why?", channel="oracle", evidence="A phone"), "asked"),
    (lambda w, one: w.steps.put_off(one, 9e9, channel="oracle", evidence="A phone"), PUT_OFF),
    (lambda w, one: w.steps.withdraw(one, "It is not needed any more.", session="s-1"),
     TAKEN_BACK),
    (lambda w, one: w.steps.shut(WINDOW), GONE)])
def test_everything_else_that_ends_it(world, shown, step, why):  # noqa: F811
    world.on_sleep = lambda: step(world, shown.id)
    assert stand(world, shown.id).why == why
    assert len(world.slept) == 1


def test_it_ends_when_its_program_is_gone_or_its_time_is_over(world, shown):  # noqa: F811
    assert stand(world, shown.id, gone=lambda: True).why == GONE
    assert world.slept == []
    assert stand(world, shown.id, seconds=5).why == OVER_TIME
    assert world.shelf.get(shown.id).state == OPEN


@pytest.mark.parametrize("error", [StateError("half of it"), OSError("busy")])
def test_a_look_that_fails_is_made_again_and_said_once_it_keeps_failing(
        world, shown, monkeypatch, error):  # noqa: F811
    real, failing, said = world.shelf.get, [True], []

    def get(one):
        if failing[0]:
            raise error
        return real(one)

    monkeypatch.setattr(world.shelf, "get", get)

    def on_sleep():
        if len(world.slept) == 3:
            assert said == []                           # a moment is nothing to speak of
        if len(world.slept) == 200:
            failing[0] = False
            world.answer(shown.id, 1)

    world.on_sleep = on_sleep
    assert stand(world, shown.id, seconds=600, failing=said.append).why == ANSWERED
    assert said == [error]


def test_failing_looks_do_not_outlast_the_program_or_the_time(
        world, shown, monkeypatch):  # noqa: F811
    monkeypatch.setattr(world.shelf, "get", lambda _one: (_ for _ in ()).throw(OSError("busy")))
    assert stand(world, shown.id, gone=lambda: len(world.slept) > 2).why == GONE
    assert stand(world, shown.id, seconds=5).why == OVER_TIME


def test_a_question_that_is_not_there_any_more_is_waited_for_no_longer(world, shown):  # noqa: F811
    world.shelf.remove(shown.id)
    assert stand(world, shown.id).why == GONE


def test_of_several_it_waits_for_all(world):  # noqa: F811
    world.steps.witnesses[DIALOG] = TappedInDialog()
    one, two = world.file(parts(), parts(question="In which colour?"))
    world.steps.opened([one.id, two.id], call=CALL, window=WINDOW)
    answers = iter([one.id, two.id])
    world.on_sleep = lambda: world.answer(next(answers), 1)
    assert stand(world, one.id, two.id).why == ANSWERED
    assert len(world.slept) == 2


def test_an_open_dialog_stands_still_and_nothing_is_typed_into_it(world, shown):  # noqa: F811
    """The offer aloud counts it as standing still; no line is owed while it waits."""
    seen = []

    def on_sleep():
        world.steps.ask_back(shown.id, "Why?", channel="oracle", evidence="A phone")
        seen.extend(duty.kind for duty in world.steps.due())

    world.on_sleep = on_sleep
    stand(world, shown.id)
    assert "asked" not in seen


def test_a_dialog_nobody_can_close_stays(world, shown):  # noqa: F811
    assert world.steps.dialog_stays(world.shelf.get(shown.id))
    world.on_sleep = lambda: seen.append(world.steps.dialog_stays(world.shelf.get(shown.id)))
    seen = []
    stand(world, shown.id, seconds=1)
    assert seen == [False]
    world.answer(shown.id, 1, channel=DIALOG, evidence=CALL)
    world.steps.shut(WINDOW)
    assert not world.steps.dialog_stays(world.shelf.get(shown.id))


def test_read_again_after_a_change_within_the_minute(world, shown):  # noqa: F811
    world.answer(shown.id, 1)
    world.steps.read(world.steps.wait([shown.id], seconds=0))
    assert world.shelf.get(shown.id).state == READ
    world.answer(shown.id, 2, after=1)
    assert world.shelf.get(shown.id).state == ANSWERED
