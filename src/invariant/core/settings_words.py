"""How a setting's value reads in words (ADR-045 D5, I16).

The page and ``config show`` say the same thing because both ask here. A
choice reads as its words in the catalogue, a number with what it counts, and
"nothing set" as what it means. A long list and a mapping are counted, not
listed (``oracle.information-is-counted``): the whole of it stands in the text
field. A value the setting should not have is shown as it is, never hidden.

Each shape's words are one function of a table (Strategy,
``patterns.rst#gof.strategy``).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .settings_catalogue import SECONDS, Entry, Found
from .settings_orders import NO_FACTS, Facts, known_unset

#: The most entries of a list named one by one.
NAMED = 3

#: What follows from a file of the user's own settings nobody can read, on every screen that speaks of it.
UNCHECKED = ("Your call: your own settings on this Mac cannot be checked, so nothing starts by "
             "itself. Look at it on the Mac.")

_NOT_SET = "Not set"
_NONE = "None"
_NOTHING = "Nothing"


def in_words(found: Found, value: Any, facts: Facts = NO_FACTS) -> str:
    """``value`` as the user reads it.

    Nothing set says which value holds then, where that is known and short:
    "Opus, the usual one". "The usual model" alone tells nobody what works.
    """
    entry = found.entry
    if value is None:
        return _unset(found, facts)
    if entry.family and found.part is None or isinstance(value, Mapping):
        return _counted(value)
    return _SHAPES[entry.shape](value, entry, facts)


def _unset(found: Found, facts: Facts) -> str:
    unset = found.entry.unset
    if unset is None:
        return _NOT_SET
    held = known_unset(found, facts) if unset.which is not None else None
    if held is None:
        return unset.says
    return f"{in_words(found, held, facts)}, {unset.which}"


def _plain(value: Any) -> str:
    """A value with no words of its own; YAML's ``off`` is the word again."""
    if isinstance(value, bool):
        return "On" if value else "Off"
    return str(value) or _NOTHING


def _word(value: Any, entry: Entry, facts: Facts) -> str:
    """One value by its words: the choice's, the host's, or its own name."""
    # YAML reads a bare `off` as false, and `Level.parse` takes it so.
    choice = entry.choice(value) or (entry.choice("off") if value is False else None)
    if choice is not None:
        return choice.says
    if entry.named and isinstance(value, str) and value:
        return named(value, entry.proper, facts)
    return _plain(value)


def named(value: str, proper: bool, facts: Facts = NO_FACTS) -> str:
    """A name a program uses as a person reads it: "Claude Opus 5.5" for
    ``claude-opus-5-5``, "Our tester" for ``our-tester``."""
    if value in facts.words:
        return facts.words[value]
    text = re.sub(r"(?<=\d)-(?=\d)", ".", value)
    parts = [part for part in re.split(r"[-_ ]+", text) if part]
    return " ".join(part[:1].upper() + part[1:] if proper or not at else part
                    for at, part in enumerate(parts))


def _counted(value: Any) -> str:
    if not isinstance(value, (Mapping, list, tuple)):
        return _plain(value)
    if not value:
        return _NONE
    return "1 entry" if len(value) == 1 else f"{len(value)} entries"


def _list(value: Any, entry: Entry, facts: Facts) -> str:
    if not isinstance(value, (list, tuple)):
        return _word(value, entry, facts)
    if not value:
        return entry.unset.says if entry.unset and entry.unset.means == "empty" else _NONE
    if len(value) > NAMED or any(isinstance(item, (Mapping, list)) for item in value):
        return _counted(value)
    words = [_word(item, entry, facts) for item in value]
    if not entry.proper and (entry.choices or entry.named):
        words[1:] = [word[:1].lower() + word[1:] for word in words[1:]]
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


# -- numbers and hours -----------------------------------------------------------------


def digits(value: float) -> str:
    """A number as a person writes it, whole where it is whole."""
    return str(int(value)) if value == int(value) else str(value)


def _amount(value: float, unit: str) -> str:
    return f"{digits(value)} {unit}" if value == 1 else f"{digits(value)} {unit}s"


def _seconds(value: float) -> str:
    """Seconds in the largest unit that holds them whole."""
    for unit, size in reversed(SECONDS.items()):
        if value >= size and value % size == 0:
            return _amount(value / size, unit)
    return _amount(value, "second")


def _more(value: float) -> str:
    return {0: _NONE, 1: "One more"}.get(value, f"{digits(value)} more")


#: What each unit of the catalogue makes of a number.
_UNITS: Mapping[str, Callable[[float], str]] = {
    "count": lambda n: f"{digits(n)}",
    "more": _more,
    "percent": lambda n: f"{digits(n)} %",
    "second": _seconds,
    "minute": lambda n: _amount(n, "minute"),
    "hour": lambda n: _amount(n, "hour"),
    "day": lambda n: _amount(n, "day"),
    "every_day": lambda n: "Every day" if n == 1 else f"Every {digits(n)} days",
    "line": lambda n: _amount(n, "line"),
    "character": lambda n: _amount(n, "character"),
    "gigabyte": lambda n: f"{digits(n)} GB",
}

#: What stands behind the field a number is typed in, ``None`` for nothing.
_BEHIND: Mapping[str, str | None] = {"count": None, "more": None, "percent": "%",
                                     "every_day": "days", "gigabyte": "GB"}


def unit_words(entry: Entry) -> str | None:
    """What stands behind the field of a number, "hours", or ``None``."""
    if entry.unit is None:
        return None
    return _BEHIND.get(entry.unit, f"{entry.typed_in or entry.unit}s")


def _number(value: Any, entry: Entry, facts: Facts) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return _plain(value)
    return _UNITS[str(entry.unit)](value)


def _hours(value: Any, entry: Entry, facts: Facts) -> str:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return _plain(value)
    start, end = value
    if (start, end) == (0, 24) and entry.unset is not None:
        return entry.unset.says
    if end in (0, 24):
        return f"{start} o’clock to midnight"
    return f"{'Midnight' if start in (0, 24) else start} to {end} o’clock"


#: Each shape of the catalogue and its words.
_SHAPES: Mapping[str, Callable[[Any, Entry, Facts], str]] = {
    "choice": _word,
    "switch": _word,
    "number": _number,
    "hours": _hours,
    "list": _list,
    "mapping": lambda value, entry, facts: _plain(value),
    "text": _word,
}
