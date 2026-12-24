"""A value typed or picked, read into its setting's shape (ADR-045 I17).

The command line and the page's field take the same text and must read it the
same way: a choice by its own word or by the words the user reads, hours as
``8-20``, a list with commas, a mapping as YAML, anything else as it is.
:func:`typed` is the way back, what stands in the field before anybody types.

Only the shape is judged here. Whether the project can hold the value is the
load's answer, which resolves the whole configuration with it.

Each shape's reading is one function of a table (Strategy,
``patterns.rst#gof.strategy``).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

import yaml

from .errors import ManifestError
from .manifest import _is_hours
from .settings_catalogue import SECONDS, Entry, Found
from .settings_orders import NO_FACTS, Facts
from .settings_words import digits, named

_ON, _OFF = ("on", "true", "yes"), ("off", "false", "no")
_NUMBER = re.compile(r"[+-]?\d+(\.\d+)?")
#: A length of time with its unit, for one that is not what the field stands for.
_TIME = re.compile(rf"({_NUMBER.pattern})\s*({'|'.join(SECONDS)})s?", re.IGNORECASE)
_HOURS = re.compile(r"\[?\s*(\d{1,2})\s*(?:[-–,]|to)\s*(\d{1,2})\s*(?:\]|o['’]clock)?")
#: How a list begins that is written as YAML, for entries that hold a comma or
#: are mappings.
_AS_YAML = re.compile(r"\[|-(\s|$)")


class NotAValue(ManifestError):
    """The text does not fit the setting; the sentence says what would do."""


def read(found: Found, text: str, facts: Facts = NO_FACTS) -> Any:
    """``text`` as a value of the setting, ``None`` for the words that mean
    nothing set ("No limit")."""
    entry, unset = found.entry, found.entry.unset
    if (unset is not None and entry.shape != "text"
            and text.strip().casefold() == unset.says.casefold()):
        return [] if unset.means == "empty" else None
    if _whole_mapping(found):
        return _mapping(text)
    if entry.shape == "mapping":
        return _yaml(text)  # one part of it, whose shape only the load knows
    return _READ[entry.shape](text, entry, facts)


def _whole_mapping(found: Found) -> bool:
    """Does the key hold names with their values: a mapping, or a family whole?"""
    return found.part is None and (found.entry.family or found.entry.shape == "mapping")


def _yaml(text: str) -> Any:
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise NotAValue("This cannot be read. A bracket or a quotation mark may be missing.") from exc


def _mapping(text: str) -> dict:
    value = _yaml(text)
    if not isinstance(value, dict):
        raise NotAValue("Give names with their values, for example {name: value}.")
    return value


def _spelled(entry: Entry, text: str, facts: Facts) -> Any:
    """The value ``text`` names, by its word or its words: a choice's, or one
    of the host's own names."""
    said = text.strip().casefold()
    for choice in entry.choices:
        words = {True: _ON, False: _OFF}[choice.value] if isinstance(choice.value, bool) else (
            str(choice.value).casefold(),)
        if said in words or said == choice.says.casefold():
            return choice.value
    if entry.named:
        for value in (*facts.models, *facts.efforts):
            if said in (value.casefold(), named(value, entry.proper, facts).casefold()):
                return value
    return None


def _choice(text: str, entry: Entry, facts: Facts) -> Any:
    value = _spelled(entry, text, facts)
    if value is not None:
        return value
    if entry.order == "lane" and text.strip():
        return text.strip()  # a kind of work of the project's own
    raise NotAValue(f"Give one of these: {', '.join(choice.says for choice in entry.choices)}.")


def _number(text: str, entry: Entry, facts: Facts) -> int | float:
    """A number, in the unit the field stands for. A length of time may name
    another one, "90 minutes"."""
    text = text.strip()
    time = _TIME.fullmatch(text) if entry.unit == "second" else None
    if time is not None:
        text, size = time.group(1), SECONDS[time.group(3).lower()]
    elif _NUMBER.fullmatch(text):
        size = SECONDS[entry.typed_in] if entry.typed_in is not None else 1
    else:
        raise NotAValue("Give a number, for example 12.")
    number = float(text) * size if "." in text else int(text) * size
    return int(number) if size > 1 and number == int(number) else number


def _hours(text: str, entry: Entry, facts: Facts) -> list[int]:
    match = _HOURS.fullmatch(text.strip())
    hours = [int(hour) for hour in match.groups()] if match else None
    if not _is_hours(hours):
        raise NotAValue("Give two whole hours from 0 to 24 that differ, for example 8-20.")
    return hours


def _list(text: str, entry: Entry, facts: Facts) -> list:
    if _AS_YAML.match(text.lstrip()):
        return _yaml(text)
    items = [item.strip() for item in text.split(",") if item.strip()]
    return [_spelled(entry, item, facts) or item for item in items]


_READ: Mapping[str, Callable[[str, Entry, Facts], Any]] = {
    "choice": _choice,
    "switch": _choice,
    "number": _number,
    "hours": _hours,
    "list": _list,
    "text": lambda text, entry, facts: (
        (_spelled(entry, text, facts) or text) if entry.named else text),
}


# -- the way back ------------------------------------------------------------------------


def typed(found: Found, value: Any) -> str:
    """``value`` as the field and the command take it, so that reading it
    gives it back."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, dict):
        return _on_one_line(value)
    if found.entry.typed_in is not None and isinstance(value, (int, float)):
        number = value / SECONDS[found.entry.typed_in]
        exact = round(number, 2) == number
        return digits(number) if exact else f"{digits(value)} seconds"
    if isinstance(value, (list, tuple)):
        if found.entry.shape == "hours":
            return "-".join(str(hour) for hour in value)
        plain = all(isinstance(item, str) and item and item == item.strip() and "," not in item
                    for item in value)
        words = ", ".join(value) if plain else ""
        whole = found.entry.shape == "list" and plain and not _AS_YAML.match(words)
        return words if whole else _on_one_line(list(value))
    return digits(value) if isinstance(value, float) else str(value)


def as_typed(found: Found, value: Any, *, unset: bool = False) -> list[str]:
    """What stands behind the key on the command's line for this change: ``--unset``,
    the words that mean nothing set, or the value as :func:`typed` has it."""
    if unset:
        return ["--unset"]
    if value is None and found.entry.unset is not None:
        return [found.entry.unset.says]
    return [typed(found, value)]


def _on_one_line(value: Any) -> str:
    return yaml.safe_dump(value, default_flow_style=True, sort_keys=False, allow_unicode=True,
                          width=10**9).strip()
