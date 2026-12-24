"""What a word is, the same for what is searched and for what is typed (ADR-045
I22).

SQLite's ``unicode61`` splits a text at everything that is no letter and no
digit, and takes case and the marks off letters. :func:`tokens` does the same
here, and says where each word stands, so that what was found can be marked in
the page's own words. Before either sees a text, ß is made ss
(:func:`plain`).

German is written with "ü", with "ue" and, in haste, with "u". Two spellings of
one word have the same :func:`key`, so the index keeps the key of every word
it holds and a query asks for the spellings that are there.

Pure functions; no pattern is named.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass

#: Letters and digits, and a mark that stands by itself after one.
_WORD = re.compile(r"[^\W_](?:[^\W_]|[\u0300-\u036f])*")
_SHARP = str.maketrans({"ß": "ss", "ẞ": "SS"})


@dataclass(frozen=True)
class Token:
    """A word of a text: where it stands, and as it is compared."""

    start: int
    end: int
    folded: str


def plain(text: str) -> str:
    """``text`` as it is given to the index."""
    return unicodedata.normalize("NFC", text).translate(_SHARP)


def fold(word: str) -> str:
    """``word`` without case and marks, as the index holds it."""
    if word.isascii():
        return word.lower()
    apart = unicodedata.normalize("NFD", word.translate(_SHARP).lower())
    return unicodedata.normalize("NFC", "".join(c for c in apart if not unicodedata.combining(c)))


def tokens(text: str) -> Iterator[Token]:
    """The words of ``text``, in order."""
    for word in _WORD.finditer(text):
        yield Token(word.start(), word.end(), fold(word.group()))


def key(folded: str) -> str:
    """The same for every spelling of a word: "prufung" and "pruefung"."""
    for two, one in (("ae", "a"), ("oe", "o"), ("ue", "u")):
        folded = folded.replace(two, one)
    return folded
