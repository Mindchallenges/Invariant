"""ADR-045 increment 11: what somebody said, matched to a choice, and what is a yes.

``core/spoken`` on texts as a speech model writes them, German and English
(DEC_ADR_045_D23, DEC_ADR_045_I11). Nothing is guessed: what does not clearly
begin with a choice is the person's own words, all of it.
"""

from __future__ import annotations

import pytest

from invariant.core.spoken import Picked, is_yes, match, written_out

TITLES = ("Smaller", "As large as the others", "Not at all")
GERMAN = ("Kleiner", "So groß wie die anderen", "Gar nicht")


@pytest.mark.parametrize(("said", "choice", "words"), [
    ("Two.", 2, ""), ("2", 2, ""), ("2.", 2, ""), ("Number two", 2, ""),
    ("Choice 2, but in grey.", 2, "but in grey."),
    ("Option two but in grey", 2, "but in grey"),
    ("The second one.", 2, ""), ("The second.", 2, ""), ("The 2nd one, please.", 2, ""),
    ("The second one, but smaller.", 2, "but smaller."),
    ("Second", 2, ""), ("I'll take the third one.", 3, ""), ("I would like number one.", 1, ""),
    ("Um, the first one.", 1, ""), ("Smaller.", 1, ""), ("smaller, and in grey", 1, "and in grey"),
    ("The smaller one.", 1, ""), ("As large as the others.", 2, ""),
    ("As large as the others with a border", 2, "with a border"),
    ("Not at all.", 3, ""), ("The last one.", 3, ""),
])
def test_a_number_a_place_or_a_title_at_the_start_picks_a_choice(said, choice, words):
    assert match(said, TITLES) == Picked((choice,), words)


@pytest.mark.parametrize(("said", "choice", "words"), [
    ("Zwei.", 2, ""), ("Zwo", 2, ""), ("Die Zwei.", 2, ""), ("Nummer zwei", 2, ""),
    ("Die zweite, aber kleiner.", 2, "aber kleiner."),
    ("Die zweite aber kleiner", 2, "aber kleiner"),
    ("Das zweite bitte.", 2, ""), ("Den ersten.", 1, ""), ("Die 2. bitte", 2, ""),
    ("Ich nehme die dritte Möglichkeit.", 3, ""), ("Dann nehmen wir die erste.", 1, ""),
    ("Variante eins mit Rand", 1, "mit Rand"), ("Kleiner, und in Grau.", 1, "und in Grau."),
    ("So groß wie die anderen.", 2, ""), ("so gross wie die anderen", 2, ""),
    ("Gar nicht.", 3, ""), ("Die letzte.", 3, ""), ("Äh, die erste.", 1, ""),
])
def test_it_does_so_in_german(said, choice, words):
    assert match(said, GERMAN) == Picked((choice,), words)


@pytest.mark.parametrize("said", [
    "Two tasks should be grey.", "The second line should be grey.", "One of them, I think.",
    "Zwei Aufgaben sollen grau sein.", "Die zweite Zeile soll grau sein.",
    "Smaller tasks belong at the end.", "Not the second one.", "Nicht die zweite.",
    "No, two.", "Nein, die zweite.", "The first or the second.", "Die erste oder die zweite.", "One and two.",
    "The second one, no, the first one.", "Die zweite, nein, die erste.", "Die zweite nicht.",
    "Number seven.", "Zero.", "0", "I like the second one better than the first",
    "Draw them the way you did before.", "The one, that is grey."])
def test_what_does_not_clearly_begin_with_one_choice_is_all_their_own_words(said):
    for titles in (TITLES, GERMAN):
        assert match(said, titles) == Picked((), said)


def test_several_where_several_may_be_taken():
    assert match("One and three.", TITLES, many=True) == Picked((1, 3), "")
    assert match("Die erste und die dritte, aber grau.", GERMAN, many=True) == Picked(
        (1, 3), "aber grau.")
    assert match("Eins, zwei und drei", GERMAN, many=True) == Picked((1, 2, 3), "")
    assert match("Two and two", TITLES, many=True) == Picked((2,), "")
    assert match("One or three.", TITLES, many=True) == Picked((), "One or three.")


def test_a_title_that_is_a_number_picks_only_where_both_mean_the_same():
    assert match("Two.", ("One", "Two")) == Picked((2,), "")
    assert match("Two.", ("Two", "Four")) == Picked((), "Two.")
    assert match("Three days.", ("One day", "Three days", "A week")) == Picked((2,), "")


def test_the_longer_of_two_titles_is_meant():
    titles = ("As large", "As large as the others")
    assert match("As large as the others.", titles) == Picked((2,), "")
    assert match("As large.", titles) == Picked((1,), "")


def test_an_open_question_takes_all_that_was_said():
    assert match("Two weeks.", ()) == Picked((), "Two weeks.")
    assert match("  ", TITLES) == Picked((), "")


def test_it_is_written_out_in_full_before_it_counts():
    assert written_out(Picked((2,), "aber kleiner."), GERMAN) == (
        "So groß wie die anderen. Aber kleiner.")
    assert written_out(Picked((1, 3), ""), TITLES) == "Smaller. Not at all."
    assert written_out(Picked((), "Draw them grey."), TITLES) == "Draw them grey."
    assert written_out(Picked((1,), ""), ("Really?",)) == "Really?"


@pytest.mark.parametrize("said", [
    "Yes.", "yes", " Yes! ", "Yes, please.", "Yes, that's right.", "Yes, that is right.",
    "That’s right.", "Yes, that is my answer.", "Correct.", "Exactly.", "Yeah.",
    "Ja.", "Ja, bitte.", "Ja, genau.", "Genau.", "Das stimmt.", "Ja, das ist richtig.",
    "Richtig.", "Ja, das ist meine Antwort."])
def test_a_short_clear_yes_counts(said):
    assert is_yes(said)


@pytest.mark.parametrize("said", [
    "", " ", "...", "No.", "Nein.", "Yes and no.", "Yes, but smaller.", "Ja, aber kleiner.",
    "Yes?", "Ja?", "Yes, the second one.", "Not yes.", "Stimmt nicht.", "Das stimmt nicht.",
    "Ja, ja.", "Okay.", "Hm.", "Maybe.", "Vielleicht.", "Ja, nein.", "Yesterday.", "Jahr.",
    "Thank you.", "Vielen Dank.", "I said yes to the other one."])
def test_anything_else_is_no_yes(said):
    assert not is_yes(said)
