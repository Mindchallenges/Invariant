"""What a feature may put on the first screen, its order and its folds (ADR-045 I5)."""

from __future__ import annotations

from dataclasses import replace
from typing import get_args

import pytest

from invariant.oracle import slots
from invariant.oracle.contract.shared import Action, Card, CardKind, Count, Opens
from invariant.oracle.slots import Contribution, arranged


def card(kind, n=0, project="a", since=None, session=None, action=True, where=None) -> Card:
    does = Action("do", "Do it", f"{project}|chain:do:{n}", None, None) if action else None
    return Card(f"{project}|{kind}:{n}", kind, project, "Billing", 0, f"{kind} {n}", None, since,
                does, where, session, ())


def keys(cards) -> list[str]:
    return [c.key.partition("|")[2] for c in cards]


def test_every_kind_of_card_has_its_place():
    assert set(slots.PLACES) == set(get_args(CardKind))
    order = sorted(slots.PLACES, key=lambda kind: slots.PLACES[kind].rank)
    assert order[0] == "signature" and order[-1] == "offer"
    ranks = {}
    for kind, place in slots.PLACES.items():
        ranks.setdefault(place.rank, set()).add(kind)
    assert [ranks[n] for n in range(1, 11)] == [
        {"signature"}, {"question"}, {"permission"}, {"input", "stuck", "finished", "docs"},
        {"lost", "circle", "not_started"}, {"go_ahead", "loosened"}, {"later"}, {"loop", "never"}, {"problem"}, {"offer"}]


def test_they_stand_in_that_order_the_longest_wait_first():
    given = [card("offer"), card("never"), card("input", 1, since=20.0), card("input", 2),
             card("stuck", 3, since=10.0), card("question"), card("signature")]
    assert keys(arranged(given)) == ["signature:0", "question:0", "stuck:3", "input:1", "input:2",
                                     "never:0", "offer:0"]


def test_a_card_nobody_can_act_on_is_left_out():
    given = [card("lost", 1, action=False), card("lost", 2, action=False, where="On the Mac.")]
    assert keys(arranged(given)) == ["lost:2"]


def test_a_session_has_one_card_the_first_handed_in():
    given = [card("question", session="s1"), card("permission", session="s1"),
             card("input", 1), card("input", 2),
             card("permission", 3, project="b", session="s1")]
    assert keys(arranged(given)) == ["question:0", "permission:3", "input:1", "input:2"]


@pytest.mark.parametrize("other", ["permission", "input"])
def test_a_question_put_off_hides_no_other_card_of_its_task(other):
    off, asks = card("later", session="s1"), card(other, session="s1")
    for given in ([off, asks], [asks, off]):
        assert keys(arranged(given)) == [f"{other}:0", "later:0"]
    assert keys(arranged([off, asks, card("stuck", session="s1")])) == [f"{other}:0", "later:0"]


@pytest.mark.parametrize("kind", ["signature", "question", "permission", "input", "stuck",
                                  "finished", "docs", "lost", "circle", "not_started",
                                  "go_ahead", "loosened", "later"])
def test_what_somebody_waits_on_never_folds(kind):
    assert len(arranged([card(kind, n) for n in range(9)])) == 9


def test_alike_ones_fold_past_three_each_kind_by_itself():
    given = [card(kind, n, project=f"p{n}") for kind in ("loop", "never", "problem")
             for n in range(5)] + [card("never", 9)]
    found = arranged(given)
    folds = [c for c in found if c.holds]
    assert [(c.key, c.says, len(c.holds)) for c in folds] == [
        ("oracle|fold:loop", "2 more", 2), ("oracle|fold:never", "3 more", 3),
        ("oracle|fold:problem", "2 more", 2)]
    assert all((c.project, c.name, c.tint, c.action, c.where) == (None,) * 5 for c in folds)
    assert [c.kind for c in found] == (["loop"] * 4 + ["never"] * 4 + ["problem"] * 4)


def test_three_are_drawn_whole():
    assert not any(c.holds for c in arranged([card("never", n) for n in range(3)]))


def test_offers_fold_past_three_of_one_project():
    given = [card("offer", n, project=p) for p in ("a", "b") for n in range(4)]
    found = arranged(given)
    assert [c.key for c in found if c.holds] == ["a|fold:offer", "b|fold:offer"]
    (one, _) = [c for c in found if c.holds]
    assert (one.says, one.project, one.name, one.tint) == ("1 more suggestion", "a", "Billing", 0)
    assert "2 more suggestions" in {c.says for c in arranged(
        [card("offer", n) for n in range(5)])}


class TestTheContributions:
    def features(self):
        return (
            Contribution("one", cards=lambda reads: [card("input", 1, session=reads)],
                         actions=lambda task, reads: [Action("ask", f"Ask {task}", "k", None,
                                                             None)]),
            Contribution("none"),
            Contribution("two", cards=lambda reads: [card("signature"),
                                                     card("stuck", 2, session=reads)],
                         counts=lambda reads: [Count("n", reads, None)]))

    def test_each_is_asked_and_one_without_is_passed_over(self):
        assert keys(slots.waiting(self.features(), "s")) == ["signature:0", "input:1"]
        assert slots.counts(self.features(), "s") == (Count("n", "s", None),)
        assert [a.words for a in slots.actions(self.features(), "Q1", "s")] == ["Ask Q1"]

    def test_no_feature_has_nothing(self):
        assert slots.waiting((), "s") == () == slots.counts((), "s") == slots.actions((), 1, "s")

    def test_one_projects_cards_are_put_together_by_themselves(self):
        two = Contribution("one", cards=lambda reads: [card("input", 1), card("input", 2, "b")])
        assert keys(slots.waiting([two], "s", "b")) == ["input:2"]


class TestAScreenThatIsNotThere:
    """A feature can be left out, and what another one opens of it goes with it
    (ADR-045 I13)."""

    @staticmethod
    def opening(kind, to):
        return Action("open", f"Open {to}", None, Opens(kind, to, {}), None)

    def feature(self, kind="screen", to="task"):
        opens = self.opening(kind, to)
        return Contribution(
            "one", cards=lambda reads: [replace(card("input", since=5.0), action=opens)],
            counts=lambda reads: [Count("n", "3 of them", opens.opens), Count("m", "plain", None)],
            actions=lambda subject, reads: [opens, Action("do", "Do it", "k", None, None)])

    def shown(self, *features):
        return ([a.id for a in slots.actions(features, "Q1", "s")],
                [c.id for c in slots.counts(features, "s")])

    def test_an_action_or_a_count_that_opens_it_is_left_out(self):
        assert self.shown(self.feature()) == (["do"], ["m"])

    def test_with_the_feature_that_has_it_both_are_there(self):
        there = Contribution("two", screens=("task", "conversation"))
        assert self.shown(self.feature(), there) == (["open", "do"], ["n", "m"])
        (found,) = slots.waiting((self.feature(), there), "s")
        assert (found.action.id, found.where) == ("open", None)

    def test_a_card_stays_and_says_where_to_act(self):
        """Left out, the page would say that nothing waits."""
        (found,) = slots.waiting((self.feature(),), "s")
        assert (found.key, found.action, found.where) == (
            "a|input:0", None, "Look at it on the Mac.")

    def test_a_card_that_says_where_already_keeps_its_words(self):
        said = replace(card("input"), action=self.opening("screen", "gone"), where="In the hall.")
        (found,) = slots.waiting((Contribution("one", cards=lambda reads: [said]),), "s")
        assert (found.action, found.where) == (None, "In the hall.")

    @pytest.mark.parametrize("kind, to", [("today", "detail"), ("stop", "a|stop:Q1")])
    def test_todays_page_and_a_stop_are_no_features_screens(self, kind, to):
        assert self.shown(self.feature(kind, to)) == (["open", "do"], ["n", "m"])

    def test_a_conversation_has_one_way_to_it_whichever_features_there_are(self):
        opens = slots.conversation("a|s1")
        assert opens == Opens("screen", "conversation", {"of": "a|s1"})
        there = Contribution("two", screens=("conversation",))
        assert (slots.leads((there,), opens), slots.leads((), opens)) == (True, False)
        assert slots.leads((), None)
