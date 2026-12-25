"""A line of the oracle's own goes only into an empty input line it has seen (BUG_198).

The oracle types lines by itself: its health check, what the queue has, that a question is
answered. Typed into an open dialog such a line is taken for the user's answer
(DEC_ADR_038_B198). Claude Code draws its dialogs anew from version to version (BUG_245), so
that none was recognised says nothing. This module asks what has to be seen instead:
:func:`input_line` answers only where Claude Code's input line stands between Claude's own
line of being at rest or at work and the line with the mode. A dialog takes the place of the
one or the other. :class:`LineTyper` types nothing anywhere else.

**Two looks.** The text goes out without its Return, and only while the empty line that was
seen is still there. The Return follows once the line itself stands in it. For about ten
milliseconds after a dialog opened the text can still go in, and there it may tick or fill a
row of a question. It is never sent with a Return, and the user is told.

The shapes are those Claude Code :data:`SEEN_ON` drew, kept as
``tests/fixtures/claude_screens``. What a person sends from the page does not come this way:
``oracle/talk`` has its own wait for a quiet window.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from .claude_code_talk import input_box

#: The version these screens were seen on.
SEEN_ON = "2.1.358"

#: What a reader answers with a screen; what a typer answers once a text is down without its
#: Return, once keys are out, and where the window had moved.
CONTENTS = "contents"
DRAFTED = "drafted"
TYPED = "typed"
MOVED = "changed"

#: Why nothing was typed, or why the line was not sent: a word, and what the user is told.
NO_INPUT_LINE = (
    "no_input_line",
    "its window may show a question or a prompt for you, so nothing was typed into it")
NOT_EMPTY = ("not_empty", "its input line is not empty, so nothing was typed into it")
CHANGED = (MOVED, "its window changed before the line was typed, so nothing was typed into it")
UNSENT = (
    "unsent", ("its window changed while the line was typed, so it was not sent. It may stand "
               "there, in a question too: take it out before you answer"))
UNREADABLE = "its window could not be read{why}, so nothing was typed into it"
MAY_STAND = "typing into its window failed{why}. No Return followed, but the line may stand there"
MAY_BE_SENT = ("the line stands in its window, and it is not known whether its Return went "
               "out{why}")

#: How often the window is read again until the line stands in it, and the seconds between.
LOOKS = 12
LOOK_STEP = 0.25

#: The upper rule of the input line in a window with a name, which stands at its end.
_NAMED_RULE = re.compile(r"^─{8,} \S.*? ─+[ \t]*$", re.MULTILINE)
#: A line across the whole window. None of a conversation's begins at its left edge.
_ACROSS = re.compile(r"[─━═╌▔]+")

#: Claude's own line right above the input line: its turn is over, or it is at work.
_AT_REST = re.compile(r"✻ (?:\S+ for \d[^?]*|Waiting for \d+ background agents? to finish[^?]*)")
_AT_WORK = re.compile(r"[·✢✳✶✻✽*] [^?]+…(?: \([^?]*\))?")
#: The one line that may follow it at work, with no blank line between.
_TIP = re.compile(r"  ⎿  Tip: [^?]+")
#: What Claude Code writes at the right edge between that line and the input line.
_HINTS = re.compile(r" {8,}(?:(?:○ low|◐ medium|● high|◉ xhigh|◈ max) · /effort"
                    r"|ctrl\+y to paste deleted text)")

#: The status line invariant installs (``claude_code_usage.statusline_text``).
_USAGE = re.compile(r"  (?:usage \?|week (?:\d+%|\?) · 5h (?:\d+%|\?))")
#: The line with the mode, right under the input line, and what was seen to stand beside it.
_MODE = re.compile(
    r"  (?:⏸|⏵⏵) (?:manual mode|plan mode|auto mode|accept edits) on(?: \(shift\+tab to cycle\))?"
    r"(?: · (?:\? for shortcuts|esc to interrupt|← for agents|\d+ shells?|\d+ background tasks?"
    r"|(?P<agents>↓ to manage)))*")
#: The list of background agents under a mode that says it can be managed: Claude itself, then
#: a row for each, its name, what it does, its time and its tokens.
_MAIN = "  ⏺ main"
_AGENT = re.compile(r"  ◯ [\w:-]+ {2,}\S[^?]* {2,}(?:\d+[hm] )*\d+s · [↑↓] [\d.]+k? tokens")


@dataclass(frozen=True)
class InputLine:
    """Claude Code's input line where a line may be typed (``patterns.rst#domain.value-object``):
    what it ``holds``, blanks left out, and the ``row`` of the screen it begins in, from 0."""

    holds: str
    row: int


class Screens(Protocol):
    """Reads a window by its tty: ``contents`` and the text, or a word and why not."""

    def read(self, tty: str) -> tuple[str, str]: ...


class Hands(Protocol):
    """Types into a window by its tty, each answer a word and why.

    ``draft`` puts a text down without a Return, only while the empty input line still stands
    in ``row``: :data:`DRAFTED`; ``failed`` where it is not known whether the text went out;
    with any other answer nothing was typed. ``keys`` with no names is a lone Return:
    :data:`TYPED`, and with any other answer it is not known whether it went out.
    """

    def draft(self, tty: str, line: str, row: int) -> tuple[str, str]: ...

    def keys(self, tty: str, names: Sequence[str]) -> tuple[str, str]: ...


def input_line(contents: str) -> InputLine | None:
    """The input line of the window that shows ``contents``; ``None`` wherever the screen does
    not say that a line may be typed."""
    known = _as_known(contents)
    found = input_box(known)
    if found is None:
        return None
    above, _, under = known.rpartition(found[0])
    over, below = above.splitlines(), under.splitlines()
    rule, first, *more = found[0].splitlines()[:-1]
    if (any(_edge(line, len(rule.rstrip())) for line in over)
            or not _at_rest_or_at_work(over) or not _only_the_mode(below)):
        return None
    return InputLine(_packed(first.strip()[1:] + "".join(more)), len(over) + 1)


def _at_rest_or_at_work(above: list[str]) -> bool:
    """Whether the last words above the input line are Claude's own line, with what follows it."""
    lines = [line.rstrip() for line in above if not _HINTS.fullmatch(line.rstrip())]
    while lines and not lines[-1]:
        lines.pop()
    start = next((n for n in range(len(lines), 0, -1) if not lines[n - 1]), 0)
    own, *tip = lines[start:] or [""]
    if _AT_WORK.fullmatch(own) is None:
        return _AT_REST.fullmatch(own) is not None and not tip
    return not tip or len(tip) == 1 and _TIP.fullmatch(tip[0]) is not None


def _only_the_mode(under: list[str]) -> bool:
    """Whether nothing stands under the input line but the mode and what belongs to it."""
    lines = [line.rstrip() for line in under if line.strip()]
    if lines and _USAGE.fullmatch(lines[0]):
        lines.pop(0)
    first, *agents = lines or [""]
    mode = _MODE.fullmatch(first)
    if mode is None or not agents:
        return mode is not None
    return (mode["agents"] is not None and agents[0] == _MAIN
            and all(_AGENT.fullmatch(line) for line in agents[1:]))


def _as_known(contents: str) -> str:
    """The screen as ``input_box`` knows it: the blank after the prompt sign a plain one, and
    the rule of a window with a name whole."""
    return _NAMED_RULE.sub(lambda m: "─" * len(m.group()), contents.replace("\xa0", " "))


def _edge(line: str, width: int) -> bool:
    line = line.rstrip()
    return len(line) >= width and _ACROSS.fullmatch(line) is not None


def _packed(text: str) -> str:
    return "".join(text.split())


def _because(why: str) -> str:
    return f" ({why})" if why else ""


class LineTyper:
    """Types a line only into an empty input line it has seen (``patterns.rst#gof.proxy``).

    It stands in front of a typer and has its ``type``: ``typed``, or a word and a sentence
    that says why the line was not sent. Whoever holds it types into a window in no other way.
    """

    def __init__(self, typer: Hands, reader: Screens,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.typer = typer
        self.reader = reader
        self.sleep = sleep

    def type(self, tty: str, line: str) -> tuple[str, str]:
        code, shown = self.reader.read(tty)
        if code != CONTENTS:
            return code, UNREADABLE.format(why=_because(shown))
        seen = input_line(shown)
        if seen is None:
            return NO_INPUT_LINE
        if seen.holds:
            return NOT_EMPTY
        code, why = self.typer.draft(tty, line, seen.row)
        if code == DRAFTED:
            return self._send(tty, line)
        if code == MOVED:
            return CHANGED
        return code, MAY_STAND.format(why=_because(why)) if code == "failed" else why

    def _send(self, tty: str, line: str) -> tuple[str, str]:
        """The Return for a text that is out, once the line stands in the input line."""
        for _ in range(LOOKS):
            code, shown = self.reader.read(tty)
            seen = input_line(shown) if code == CONTENTS else None
            if seen is not None and seen.holds == _packed(line):
                code, why = self.typer.keys(tty, [])
                return code, "" if code == TYPED else MAY_BE_SENT.format(why=_because(why))
            self.sleep(LOOK_STEP)
        return UNSENT
