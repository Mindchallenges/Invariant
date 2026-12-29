"""What a YAML text says, by PyYAML's fast parser where that is certain (DEC_ADR_050_D8).

:func:`safe_load` gives for a text what ``yaml.safe_load`` gives: the same value, or the same error with
the same words and place. PyYAML has two parsers of one grammar, a slow one in Python and a fast one in
C (libyaml), and they do not agree on every text: the fast one reads thousands that the slow one
refuses, and a few to other values. So it is not "the fast one first, and the slow one on an error".
A text that has one of the forms they are known to disagree on (:data:`_ODD`, :data:`_DOUBTFUL`,
:class:`_Fast`) goes to the slow one unseen, and so does whatever the fast one refuses, which is how
every error comes to be the slow one's. Which forms these are, and how they were looked for, is on
``docs/architecture/components/core/yamlread.rst``.

A value follows from its text alone, so a text that was read is not read again (:mod:`.kept`). That is
why this may serve a gate and a landing as well: what they get is what the file says now.
"""

from __future__ import annotations

import re
from typing import Any

import yaml

from .kept import Kept

#: Whether this PyYAML has libyaml. Without it the slow parser reads everything.
FAST = hasattr(yaml, "CSafeLoader")

#: Any character but the line feed and those both parsers take for nothing but themselves: a tab, a
#: carriage return, the three breaks of Unicode, the byte order mark, and what no YAML may hold.
_ODD = re.compile(
    "[^\n\x20-\x7e\xa0-\u2027\u202a-\ud7ff\ue000-\ufefe\uff00-\ufffd\U00010000-\U0010ffff]")
#: A line that begins a document or a directive; a ``?`` or a ``!`` where a value or a key can begin,
#: whatever follows it; and a ``#`` that touches the head of a block of text.
_DOUBTFUL = re.compile(
    r"""^(?:%|---|\.\.\.) | (?:^|[\s\[\]{},:"'-])[?!] | [|>]\S*\#""", re.MULTILINE | re.VERBOSE)
#: How deep the fast one may go. The slow one has a limit too, which depends on where it is called.
_LEVELS = 50


class _InDoubt(Exception):
    """The slow parser shall say it."""


class _Fast(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):  # type: ignore[misc]
    """The fast parser, which stops where it meets what the slow one may read otherwise. PyYAML tells
    its resolver of each value's surroundings, which is where that can be seen."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self._flow = [False]

    def descend_resolver(self, current_node: Any, current_index: Any) -> None:
        if len(self._flow) > _LEVELS:
            raise _InDoubt
        self._flow.append(bool(current_node is not None and current_node.flow_style))

    def ascend_resolver(self) -> None:
        self._flow.pop()

    def resolve(self, kind: Any, value: Any, implicit: Any) -> Any:
        if value is not None and implicit[0] and self._flow[-1] and "?" in value:
            raise _InDoubt
        return super().resolve(kind, value, implicit)


def _fast(text: str) -> Any:
    if not FAST or _ODD.search(text) or _DOUBTFUL.search(text):
        raise _InDoubt
    loader = _Fast(text)
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()


def _said(text: str) -> Any:
    try:
        return _fast(text)
    except Exception:  # noqa: BLE001 - whatever it was, the slow parser says it in its own words
        return yaml.safe_load(text)


def _keeper() -> Kept[Any]:
    return Kept(_said)


_KEPT = _keeper()


def safe_load(text: Any) -> Any:
    """What ``yaml.safe_load`` gives for ``text``, a value of the caller's own each time. What is no
    text, a file or bytes, the slow parser reads."""
    return _KEPT.of(text) if type(text) is str else yaml.safe_load(text)
