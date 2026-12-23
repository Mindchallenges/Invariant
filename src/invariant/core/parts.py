"""What a task says it changes: a part, and whether two lists of parts could meet
(ADR-046 D1, D3).

A part is written in one of four ways, relative to the project::

    src/app/store.py        that file, there already or not
    src/app/reports/        that folder and all in it
    src/app/report_*.py     every file the pattern could name
    thing:simulator         no file: something only one task can use at a time

:func:`check` keeps a part in one spelling or refuses it. :func:`overlap` is judged on
the safe side: two parts that share a file are never called free, two that share none
may be called overlapping. So a pattern counts as everything that begins with its text
before the first wildcard, a path as a file and as a folder, and names are compared
without case and in one Unicode form, as a Mac's disk compares them.

Pure: nothing here reads a disk, git or a setting.
"""

from __future__ import annotations

import posixpath
import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from .errors import UsageError

#: What a part that is no file begins with.
THING = "thing:"
_WILD = re.compile(r"[*?\[]")
_WORD = re.compile(r"[\w.-]+")
#: The endings that say "all in this folder", which its name and a slash say too.
_ALL_IN = ("/**/*", "/**")


@dataclass(frozen=True)
class Part:
    """What one spelling counts as, for comparing: a value.

    ``begins`` is the text everything it could name begins with, folded. ``whole`` says that
    it is a whole name, which names itself and what lies under it, and not the beginning
    of one. A thing names no file: ``begins`` is its word.
    """

    text: str
    begins: str
    whole: bool = True
    thing: bool = False

    def holds(self, other: Part) -> bool:
        """Whether everything ``other`` could name is something this could name."""
        if self.thing or other.thing:
            return self.thing and other.thing and self.begins == other.begins
        if not self.whole:
            return other.begins.startswith(self.begins)
        return ((other.whole and other.begins == self.begins)
                or other.begins.startswith(self.begins + "/"))


@dataclass(frozen=True)
class Common:
    """The files two tasks may both change, and those that never are common even where
    one of the ``files`` is a folder that holds them: a value (D3)."""

    files: tuple[str, ...] = ()
    strict: tuple[str, ...] = ()


def check(written: str) -> str:
    """``written`` in the one spelling a part is kept in, or a refusal saying why.

    Refused is a part over the whole project, one outside it, and one that would be kept as
    the name of a file nobody changes, and so be called free of everything.
    """
    text = written.strip()
    if not text:
        raise UsageError("a part cannot be empty")
    if not text.isprintable():
        raise UsageError(f"the part {text!r} holds a character that cannot be seen")
    head, colon, word = text.partition(":")
    if colon:
        if head.casefold() + ":" != THING:
            raise UsageError(f"the part {text!r} has a colon, which only {THING}<name> has")
        if _WORD.fullmatch(word.strip()) is None:
            raise UsageError(f"the part {text!r}: a thing is one word, as in {THING}simulator")
        return THING + word.strip()
    for sign, said in (("\\", "a backslash"), (",", "a comma")):
        if sign in text:
            raise UsageError(f"the part {text!r} has {said}; write each path out, with /")
    if text.count("{") != text.count("}"):
        raise UsageError(f"the part {text!r} has half a pair of braces; write each path out")
    if text.startswith(("/", "~")):
        raise UsageError(f"the part {text!r} is outside the project; write it relative to it")
    wild = _WILD.search(text)
    if wild is not None and ".." in text[wild.start():].split("/"):
        raise UsageError(f"the part {text!r} goes up again after a wildcard")
    return _one_spelling(text)


def _one_spelling(text: str) -> str:
    path = posixpath.normpath(text)
    if path == ".." or path.startswith("../"):
        raise UsageError(f"the part {text!r} is outside the project")
    folder = text.endswith("/")
    while (ending := next((e for e in _ALL_IN if path.endswith(e)), None)) is not None:
        path, folder = path.removesuffix(ending), True
    if path == "." or _WILD.match(path) is not None:
        raise UsageError(f"the part {text!r} could be any file of the project")
    return f"{path}/" if folder else path


def names_a_place(part: str) -> bool:
    """Whether a checked ``part`` is one file or folder: no pattern and no thing."""
    return not part.startswith(THING) and _WILD.search(part) is None


def covers(outer: str, inner: str) -> bool:
    """Whether everything ``inner`` could name lies in ``outer``."""
    return _read(outer).holds(_read(inner))


def covers_file(part: str, path: str) -> bool:
    """Whether the real file ``path`` lies in ``part``. Its name is taken as it is: a
    bracket in it is a letter of the name and no pattern."""
    return _read(part).holds(_real(path))


def common_file(path: str, common: Common) -> bool:
    """Whether the real file ``path`` is one two tasks may both change."""
    real = _real(path)
    return (any(place.holds(real) for place in _places(common.files))
            and not any(strict.holds(real) for strict in _read_all(common.strict)))


def _real(path: str) -> Part:
    return Part(path, _folded(posixpath.normpath(path)))


def same_name(one: str, other: str) -> bool:
    """Whether two names are one file on a Mac's disk: compared as two parts are."""
    return _folded(posixpath.normpath(one)) == _folded(posixpath.normpath(other))


def overlap(mine: Iterable[str], theirs: Iterable[str],
            common: Common | None = None) -> tuple[str, ...]:
    """What both lists could change, each as the narrower of the two parts that meet there;
    empty when they are free of each other.

    A pair is passed over only when all it could share lies in one common file or folder
    and could be none of the strict ones. An empty list shares nothing, so whether an entry
    has said its parts at all is asked before. Nothing is refused here: what cannot be
    placed, such as a real file's odd name or a newer build's spelling, overlaps every file.
    """
    files, strict = _places(common.files if common else ()), _read_all(
        common.strict if common else ())
    others = _read_all(theirs)
    shared: list[str] = []
    for one in _read_all(mine):
        for other in others:
            narrow = other if one.holds(other) else one if other.holds(one) else None
            if narrow is None or narrow.text in shared:
                continue
            if any(place.holds(narrow) for place in files) and not any(
                    narrow.holds(file) or file.holds(narrow) for file in strict):
                continue
            shared.append(narrow.text)
    return tuple(shared)


def _places(files: Sequence[str]) -> list[Part]:
    """The common ``files`` that name one place. A pattern counts as more than it names,
    which would let more pass than was meant, and only one task can use a thing."""
    return [part for part in _read_all(files) if part.whole and not part.thing]


def _read_all(texts: Iterable[str]) -> list[Part]:
    return [_read(text) for text in texts]


def _read(text: str) -> Part:
    """``text`` as what it counts as. It never refuses: what lies outside the project, goes up
    after a wildcard or says nothing counts as every file."""
    head, colon, word = text.partition(":")
    if colon and head.strip().casefold() + ":" == THING:
        return Part(text, _folded(word.strip()), thing=True)
    path = posixpath.normpath(text.strip() or ".")
    wild = _WILD.search(text)
    lost = wild is not None and ".." in text[wild.start():].split("/")
    if lost or path == "." or path.startswith(("/", "~", "../")) or path == "..":
        return Part(text, "", whole=False)
    found = _WILD.search(path)
    if found is None:
        return Part(text, _folded(path))
    begins = _folded(path[:found.start()])
    # Accents behind one letter have an order of their own: what follows the wildcard could
    # put another before these.
    while begins and unicodedata.combining(begins[-1]):
        begins = begins[:-1]
    return Part(text, begins, whole=False)


def _folded(name: str) -> str:
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", name).casefold())
