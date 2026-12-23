"""Whether a shell call starts a project's own test, coverage or build command.

Such a run uses every core, so it waits for the turn all heavy runs share
(ADR-046 D18). One that is typed cannot: ``session.heavy_run_in_turn`` in
``core/rules`` refuses it and names the ways that do. :func:`started` says
which call that is, from its text and the project's commands and nothing else.

The configured command is read exactly as the call is, by ``core/shell``: what
stands in front of it, the shells it is handed to, and the directory it changes
to say nothing about what runs. A command of several is started by all of them
in a row, since its first alone may be a harmless ``mkdir``.

A text is all there is to read. A script, a make target, the same tests
started with other words: none of them is seen (DEC_ADR_046_I5).
"""

from __future__ import annotations

import functools
import re
import string
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from . import shell

#: Stand for the placeholders of a template: any text inside one word, and the
#: selectors of a run, which may be several words.
_ANY = "\x01"
_SELECTORS = "\x02"

#: What only asks the program about itself.
_ASKING = frozenset({"--help", "--version"})

#: What moves the shell and runs nothing.
_MOVES = frozenset({"cd", "pushd", "popd"})


@dataclass(frozen=True)
class OwnCommand:
    """One of a project's own commands (``patterns.rst#domain.value-object``).

    ``kind`` is ``test``, ``coverage`` or ``build``; ``whole`` its template and
    ``one`` the template of its form for one test, each ``None`` where unset.
    """

    kind: str
    ecosystem: str
    whole: str | None
    one: str | None = None


@dataclass(frozen=True)
class Started:
    """The own command a call starts, as the call has it
    (``patterns.rst#domain.value-object``)."""

    kind: str
    ecosystem: str
    command: str


@dataclass(frozen=True)
class _Form:
    """A template as the words of its commands, for one :class:`OwnCommand`
    (``patterns.rst#domain.value-object``)."""

    own: OwnCommand
    commands: tuple[tuple[str, ...], ...]

    @property
    def size(self) -> int:
        """How much it says: the words it asks for by name."""
        return sum(word != _SELECTORS for words in self.commands for word in words)

    def may_be_in(self, text: str) -> bool:
        name = self.commands[-1][0]
        return _ANY in name or name in text

    def led_by(self, line: Sequence[tuple[str, ...]]) -> bool:
        """Whether ``line``'s first commands are this form's."""
        if len(line) < len(self.commands):
            return False
        *before, last = zip(self.commands, line)
        return all(_leads(want, got, to_the_end=True) for want, got in before) and _leads(*last)


def started(text: str, own: Sequence[OwnCommand]) -> Started | None:
    """The first of ``own`` that ``text`` starts, or ``None``. Where several
    begin alike, the one that says most: coverage is often tests and a word."""
    forms = sorted((form for command in own for form in _forms(command)),
                   key=lambda form: -form.size)
    if not any(form.may_be_in(text) for form in forms):
        return None
    for programs in shell.program_lines(text):
        line = _commands_of(programs)
        for at in range(len(line)):
            form = next((form for form in forms if form.led_by(line[at:])), None)
            if form is not None:
                run = line[at + len(form.commands) - 1]
                if run[-1] not in _ASKING:
                    return Started(form.own.kind, form.own.ecosystem, shell.written(run))
    return None


def _commands_of(programs: Sequence[shell.Program]) -> list[tuple[str, ...]]:
    return [(p.name, *p.args) for p in programs if p.name not in _MOVES]


@functools.lru_cache(maxsize=128)
def _forms(own: OwnCommand) -> tuple[_Form, ...]:
    whole, one = _read(own.whole), _read(own.one)
    if one and whole and _asks_for_less(one, whole):
        one = ()
    return tuple(_Form(own, commands) for commands in (whole, one) if commands)


def _asks_for_less(one: Sequence[tuple[str, ...]], whole: Sequence[tuple[str, ...]]) -> bool:
    """Whether the form for one test only leaves words of the whole form out,
    as one without the parallel options does: such a run is free."""
    few = Counter(word for words in one for word in words if word != _SELECTORS)
    all_of_it = Counter(word for words in whole for word in words)
    return few < all_of_it


def _read(template: str | None) -> tuple[tuple[str, ...], ...]:
    """The commands of ``template``, or none where it is unset or unreadable."""
    try:
        text = "".join(
            literal + ("" if name is None else _SELECTORS if name == "selector" else _ANY)
            for literal, name, _, _ in string.Formatter().parse(template or ""))
    except ValueError:
        return ()
    return tuple(_commands_of(next(iter(shell.program_lines(text)), ())))


def _leads(want: Sequence[str], got: Sequence[str], to_the_end: bool = False) -> bool:
    """Whether ``got`` begins with the words of ``want``, or is just them."""
    if not want:
        return not (to_the_end and got)
    if want[0] == _SELECTORS:
        return any(_leads(want[1:], got[taken:], to_the_end) for taken in range(1, len(got) + 1))
    return bool(got) and _fits(want[0], got[0]) and _leads(want[1:], got[1:], to_the_end)


def _fits(want: str, got: str) -> bool:
    if _ANY not in want and _SELECTORS not in want:
        return want == got
    pattern = "".join(".+" if part in (_ANY, _SELECTORS) else re.escape(part)
                      for part in re.split(f"([{_ANY}{_SELECTORS}])", want))
    return re.fullmatch(pattern, got, re.DOTALL) is not None
