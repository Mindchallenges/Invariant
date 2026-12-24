"""What somebody said, matched to a question's choices, and what is a yes
(ADR-045 rulings 21 to 23, D23, I11).

A speech model writes down what was said to a question. :func:`match` reads in
that text which choice it names, by its number, its place or its title, and
:func:`is_yes` whether a second one confirms what was understood. Both only
read: no model and no agent takes part, so nothing is added that was not said.

**Only a clear beginning picks.** A choice counts where the text begins with
it and then ends, pauses or goes on with a word such as "but" or "aber". "The
second one, but smaller" picks one; "the second line should be grey" picks
none, and neither does what names two or takes one back. All of it is then the
person's own words, which are a whole answer (DEC_ADR_045_D20). Picking too
little costs a tap; picking wrongly could be confirmed by mistake.

**Only a short yes confirms.** The whole text must be one of :data:`YES`. A
question, a yes with something after it and a thank-you are none.

German and English are read together, whatever language the model thinks it
heard: it guesses the language of a single word badly, and no word here means
one thing in the one and another in the other.

What the adapter of a speech model answers is named here too
(:class:`Written`, :class:`NotHeard`), because the oracle that asks and the
host that answers may import neither the other. Values and pure functions, so
no pattern is named.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from .errors import InvariantError


class NotHeard(InvariantError):
    """Nothing was written down, and why, in words for whoever spoke."""


@dataclass(frozen=True)
class Written:
    """A recording as text (``patterns.rst#domain.value-object``)."""

    text: str
    #: The language it was heard in, in short ("de").
    language: str


@dataclass(frozen=True)
class Picked:
    """The choices a text names, by number, and what it says beside them."""

    choices: tuple[int, ...]
    words: str


# -- the words it knows ----------------------------------------------------------------


def _these(words: str) -> frozenset[str]:
    return frozenset(words.split())


_CARDINALS = {word: number for number, words in enumerate((
    "one eins", "two zwei zwo", "three drei", "four vier", "five fünf", "six sechs",
    "seven sieben", "eight acht", "nine neun", "ten zehn"), start=1) for word in words.split()}
_ORDINALS = {word: number for number, words in enumerate((
    "first erst", "second zweit", "third dritt", "fourth viert", "fifth fünft", "sixth sechst",
    "seventh siebt", "eighth acht", "ninth neunt", "tenth zehnt"), start=1)
    for word in words.split()}
_LAST = {"last", "letzt"}
_ENDING = re.compile(r"(\w+?)e[nmrs]?")
_DIGITS = re.compile(r"(\d{1,3})(st|nd|rd|th|s?te[nmrs]?)?")

#: What may stand before a choice and says nothing of it.
_BEFORE = _these(
    "the die der das den dem i i'll i'd we let's would will like want take choose pick go for my "
    "answer is it's number choice option variant ich wir nehme nehmen möchte hätte gern gerne "
    "meine antwort ist es dann also nummer wahl möglichkeit variante well um uh er hm äh ähm okay "
    "ok")
#: What a place or a title may be followed by and still be the same thing.
_NAMED = _these(
    "one ones choice option answer variant möglichkeit variante antwort wahl vorschlag")
#: With these it goes on about the choice it has just named.
_ON = _these("and und but aber with mit without ohne only nur please bitte thanks danke")
_AND = frozenset({"and", "und"})
#: With these it takes the choice back, or names another beside it.
_UNSURE = _these("or oder no nein nee nope not nicht doch rather sorry")
_POLITE = _these("please bitte thanks danke")

_PAUSE = re.compile(r"[,.;:!?](?:\s|$)|\s[-–—]\s")
#: A title of this many words is not begun by chance.
_LONG_TITLE = 3

#: Everything that counts as a yes, by its language.
YES = {
    "en": ("yes", "yes please", "yeah", "yep", "correct", "yes correct", "exactly", "yes exactly",
           "that's right", "that is right", "yes that's right", "yes that is right",
           "yes that is my answer", "yes that's my answer"),
    "de": ("ja", "ja bitte", "genau", "ja genau", "richtig", "ja richtig", "korrekt",
           "ja korrekt", "stimmt", "ja stimmt", "das stimmt", "ja das stimmt", "das ist richtig",
           "ja das ist richtig", "ja das ist meine antwort", "jawohl"),
}


# -- reading a text --------------------------------------------------------------------


@dataclass(frozen=True)
class _Word:
    said: str
    start: int
    end: int


def _said(word: str) -> str:
    return unicodedata.normalize("NFC", word).replace("’", "'").casefold()


def _words(text: str) -> list[_Word]:
    return [_Word(_said(one.group()), *one.span())
            for one in re.finditer(r"\w+(?:['’]\w+)*", text)]


class _Said:
    """A text and the titles it is held against, read from any of its words."""

    def __init__(self, text: str, titles: Sequence[str]) -> None:
        self.text = text
        self.words = _words(text)
        self.titles = [[one.said for one in _words(title)] for title in titles]

    def at(self, place: int) -> str:
        return self.words[place].said if place < len(self.words) else ""

    def pauses(self, place: int) -> bool:
        """Whether the text ends before the word at ``place``, or rests there."""
        if place >= len(self.words):
            return True
        between = self.text[self.words[place - 1].end:self.words[place].start]
        return _PAUSE.search(between) is not None

    def pick(self, place: int) -> tuple[int, int] | None:
        """The choice named from ``place`` on, and the place after it."""
        while place < len(self.words):
            found = self._titled(place) + self._numbered(place)
            if found:
                longest = max(end for _number, end in found)
                meant = {number for number, end in found if end == longest}
                # A title may itself be a number, and mean another choice.
                return (meant.pop(), longest) if len(meant) == 1 else None
            if self.at(place) not in _BEFORE:
                return None
            place += 1
        return None

    def _titled(self, place: int) -> list[tuple[int, int]]:
        found = []
        for number, title in enumerate(self.titles, start=1):
            end = place + len(title)
            if title and [one.said for one in self.words[place:end]] == title:
                named = self._named(end)
                if named is not None:
                    found.append((number, named))
                elif len(title) >= _LONG_TITLE:
                    found.append((number, end))
        return found

    def _numbered(self, place: int) -> list[tuple[int, int]]:
        number, is_place = _number(self.at(place), len(self.titles))
        # "The one" is no number, though "die Eins" is one.
        if not 1 <= number <= len(self.titles) or (
                not is_place and place and self.at(place - 1) == "the"):
            return []
        end = self._named(place + 1)
        return [] if end is None else [(number, end)]

    def _named(self, end: int) -> int | None:
        """Where a choice named up to ``end`` is over, or ``None`` where the
        sentence goes on about something else."""
        if self.at(end) in _NAMED and not self.pauses(end):
            end += 1
        return end if self.pauses(end) or self.at(end) in _ON | _UNSURE else None


def _number(word: str, last: int) -> tuple[int, bool]:
    """The number a word means, or 0, and whether it is a place in a row."""
    digits = _DIGITS.fullmatch(word)
    if digits is not None:
        return int(digits.group(1)), digits.group(2) is not None
    if word in _CARDINALS:
        return _CARDINALS[word], False
    ending = _ENDING.fullmatch(word)
    for stem in (word, ending.group(1) if ending else ""):
        if stem in _LAST:
            return last, True
        if stem in _ORDINALS:
            return _ORDINALS[stem], True
    return 0, False


def match(text: str, titles: Sequence[str], *, many: bool = False) -> Picked:
    """Which of ``titles`` the text begins with, and what it says beside that.

    Without a clear choice, and for a question without any, all of it is the
    person's own words. Several are read only where ``many`` may be taken.
    """
    text = text.strip()
    own = Picked((), text)
    said, chosen, place = _Said(text, titles), [], 0
    while True:
        found = said.pick(place)
        if found is None:
            break
        if chosen and not many:
            return own
        number, after = found
        chosen.append(number)
        if said.at(after) in _UNSURE:
            return own
        place = after
        if said.at(after) in _AND and said.pick(after + 1) is not None:
            place = after + 1
        elif not said.pauses(after):
            break
    if not chosen:
        return own
    left = said.words[place:]
    words = "" if all(one.said in _POLITE for one in left) else text[left[0].start:]
    return Picked(tuple(sorted(set(chosen))), words)


def is_yes(text: str) -> bool:
    """Whether the whole of ``text`` is a short, clear yes."""
    return "?" not in text and " ".join(one.said for one in _words(text)) in {
        one for said in YES.values() for one in said}


def written_out(picked: Picked, titles: Sequence[str]) -> str:
    """What was understood, in full, as it is read back before it counts."""
    parts = [*(titles[number - 1] for number in picked.choices), picked.words]
    return " ".join(
        one[0].upper() + one[1:] + ("" if one[-1] in ".!?…" else ".") for one in parts if one)
