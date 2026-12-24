"""Does a TypeScript file hold types alone? (ADR-045 D15, DEC_ADR_045_I2)

``NodeAdapter.carries_executable_code`` asks :func:`holds_types_alone`. The
compiler takes a file's types out before anything runs, so a file of nothing
else gets no coverage row, and no test can earn it one.

The file is read through ``adapters/node_imports``' lexer, statement by
statement. Each must open as a type, an ambient declaration or a type-only
import or export, and end where that form ends. The two mistakes are not
alike: a file of types called live costs a block somebody sees, and live code
called inert passes unmeasured. So wherever a statement might have ended, it is
taken to have, and what follows has to be inert by itself. A pure function from
text to an answer, so no pattern is named.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from .node_imports import Token, significant_tokens

_CLOSER = {"{": "}", "(": ")", "[": "]"}
#: A type goes on over a line end only after or before one of these. TypeScript
#: allows more (``extends`` on a line of its own); those answer "cannot tell".
_GOES_ON_AFTER = frozenset({"=", "|", "&", "?", ":", ",", "<"})
_GOES_ON_BEFORE = frozenset({"=", "|", "&", "?", ":", ",", ">"})
#: What may stand between a declaration's name and its body.
_HEADER_MARKS = frozenset({".", ",", "<", ">", "=", "|", "&", "[", "]", "?"})
_VALUES = frozenset({"const", "let", "var", "function"})
_BODIES = frozenset({"class", "abstract", "enum", "interface", "namespace", "module", "global"})
#: Line ends of JavaScript the lexer does not count.
_OTHER_LINE_ENDS = re.compile("[\u2028\u2029]")


class _NotInert(Exception):
    """A statement that runs, or one whose end cannot be told."""


def holds_types_alone(text: str, suffix: str) -> bool:
    """Whether every statement of a file is one the compiler takes out whole.

    ``False`` is "not shown to be", for live code and for a file that cannot
    be read to its end alike. A file of comments, or an empty one, holds
    nothing that runs. ``suffix`` says whether the file may hold markup.
    """
    tokens = significant_tokens(text, suffix)
    if tokens is None or _OTHER_LINE_ENDS.search(text):
        return False
    reader = _Reader(tokens)
    try:
        while not reader.done:
            reader.statement()
    except _NotInert:
        return False
    return True


class _Reader:
    """Walks a file's tokens, one inert statement at a time."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        self.tokens = tokens
        self.at = 0

    @property
    def done(self) -> bool:
        return self.at >= len(self.tokens)

    # -- one token -------------------------------------------------------------------

    def is_mark(self, value: str, ahead: int = 0) -> bool:
        return self._is("punct", value, ahead)

    def is_word(self, value: str, ahead: int = 0) -> bool:
        return self._is("name", value, ahead)

    def _is(self, kind: str, value: str, ahead: int) -> bool:
        at = self.at + ahead
        return at < len(self.tokens) and (
            self.tokens[at].kind == kind and self.tokens[at].value == value
        )

    def take(self, kind: str, *, same_line: bool = False) -> str:
        """The next token's value, which must be of ``kind``."""
        if self.done or self.tokens[self.at].kind != kind or (same_line and self._new_line()):
            raise _NotInert
        self.at += 1
        return self.tokens[self.at - 1].value

    def _new_line(self) -> bool:
        return self.tokens[self.at].line > self.tokens[self.at - 1].line

    def _skip_mark(self, value: str) -> bool:
        found = self.is_mark(value)
        self.at += found
        return found

    # -- the statements --------------------------------------------------------------

    def statement(self) -> None:
        """One statement and its semicolon, or :class:`_NotInert`."""
        word = self.take("name")
        if word == "export":
            word = self.take("name", same_line=True)
            if word == "type" and (self.is_mark("{") or self.is_mark("*")):
                self._type_only_names(exported=True)
                return
        elif word == "import":
            if self.take("name", same_line=True) != "type":
                raise _NotInert
            self._type_only_names(exported=False)
            return
        if word == "declare":
            self._declared(self.take("name", same_line=True))
        elif word == "type":
            self._alias()
        elif word == "interface":
            self.take("name", same_line=True)
            self._body()
        else:
            raise _NotInert

    def _alias(self) -> None:
        """``type A<T> = ...``, past the word ``type``."""
        self.take("name", same_line=True)
        if not (self.is_mark("=") or self.is_mark("<")):
            raise _NotInert
        self._type()

    def _declared(self, word: str) -> None:
        """An ambient declaration, past ``declare`` and its first word."""
        if word == "type":
            self._alias()
        elif word in _VALUES and not self.is_word("enum"):
            self.take("name", same_line=True)
            self._type()
        elif word == "module" and not self.done and self.tokens[self.at].kind == "string":
            self.take("string", same_line=True)
            if self.is_mark("{"):
                self._group()
            self._skip_mark(";")
        elif word in _BODIES or word == "const":
            self._body()
        else:
            raise _NotInert

    def _type_only_names(self, *, exported: bool) -> None:
        """The names of an ``import type`` or ``export type``, and the module
        they come from. ``import type from 'a'`` imports a value named
        ``type``, so a name needs a ``from`` of its own after it."""
        if self.is_mark("{"):
            self._group()
            if exported and not self.is_word("from"):
                self._skip_mark(";")
                return
        elif self._skip_mark("*"):
            if self.is_word("as"):
                self.at += 1
                self.take("name")
        else:
            self.take("name", same_line=True)
        if self.take("name") != "from":
            raise _NotInert
        self.take("string")
        self._skip_mark(";")

    # -- where a form ends ------------------------------------------------------------

    def _type(self) -> None:
        """A type to its end: a semicolon, or a line end it cannot go on over."""
        start = self.at
        while not self.done and not self._skip_mark(";"):
            if self.at > start and self._new_line() and not self._goes_on():
                break
            self._step()
        last = self.tokens[self.at - 1]
        if self.at == start or (last.kind == "punct" and last.value in _GOES_ON_AFTER):
            raise _NotInert

    def _goes_on(self) -> bool:
        """Does a type go on from the last token over a line end to the next?"""
        before, after = self.tokens[self.at - 1], self.tokens[self.at]
        arrow = before.value == ">" and self.is_mark("=", -2)
        return (
            before.kind == "punct" and (before.value in _GOES_ON_AFTER or arrow)
        ) or (after.kind == "punct" and after.value in _GOES_ON_BEFORE)

    def _body(self) -> None:
        """A declaration's header, then its body, with an end of its own."""
        while not self.is_mark("{"):
            if self.done:
                raise _NotInert
            token = self.tokens[self.at]
            if token.kind == "punct" and token.value not in _HEADER_MARKS:
                raise _NotInert
            self.at += 1
        self._group()

    def _step(self) -> None:
        """One token, or a bracket with all it holds. Outside its brackets a
        type holds no regular expression and closes nothing it did not open."""
        token = self.tokens[self.at]
        if token.kind == "punct" and token.value in _CLOSER:
            self._group()
        elif token.kind == "regex" or (
            token.kind == "punct" and token.value in _CLOSER.values()
        ):
            raise _NotInert
        else:
            self.at += 1

    def _group(self) -> None:
        """Past the bracket that closes the one here."""
        open_marks: list[str] = []
        while not self.done:
            token = self.tokens[self.at]
            self.at += 1
            if token.kind != "punct":
                continue
            if token.value in _CLOSER:
                open_marks.append(_CLOSER[token.value])
            elif token.value in _CLOSER.values() and open_marks.pop() != token.value:
                raise _NotInert
            if not open_marks:
                return
        raise _NotInert
