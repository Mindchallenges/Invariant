"""Whether a JSON value is what a schema of the contract says.

It knows exactly what ``core.schema_of`` writes and nothing more: a schema
with another keyword is refused rather than half read, so a rule nobody checks
cannot look checked. Writing it here keeps the package without a dependency
for what is some forty lines. It holds the bodies the app sends, and in the
tests every answer the server gives, to the declaration.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from typing import Any

from ...core.errors import InvariantError


class Mismatch(InvariantError):
    """The value is not what the schema says; the message says where."""


#: The keywords of each kind of schema ``core`` writes, by what tells it apart.
#: ``$defs`` and ``description`` say nothing about a value.
_SILENT = {"$defs", "description"}


def _number(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


#: ``True`` is an ``int`` to Python and no number to JSON.
_IS: dict[str, Callable[[Any], bool]] = {
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": _number,
    "boolean": lambda value: isinstance(value, bool),
    "null": lambda value: value is None,
    "array": lambda value: isinstance(value, list),
    "object": lambda value: isinstance(value, dict),
}


def check(value: Any, schema: Mapping[str, Any]) -> None:
    """Return when ``value`` is what ``schema`` says, else raise :class:`Mismatch`.

    ``$ref`` is looked up in the ``$defs`` of ``schema`` itself.
    """
    _check(value, schema, schema.get("$defs", {}), "the value")


def _check(value: Any, schema: Mapping[str, Any], defs: Mapping[str, Any], where: str) -> None:
    keywords = set(schema) - _SILENT
    if keywords == {"$ref"}:
        _check(value, defs[schema["$ref"].removeprefix("#/$defs/")], defs, where)
        return
    if keywords == {"anyOf"}:
        _either(value, schema["anyOf"], defs, where)
        return
    kind = schema.get("type")
    if kind not in _IS or keywords - {"type", "enum", "items", "properties", "required",
                                      "additionalProperties"}:
        raise ValueError(f"no schema of the contract: {sorted(keywords)}")
    if not _IS[kind](value):
        raise Mismatch(f"{where} is no {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise Mismatch(f"{where} is none of its choices")
    if kind == "array":
        for index, item in enumerate(value):
            _check(item, schema["items"], defs, f"{where}[{index}]")
    if kind == "object":
        _object(value, schema, defs, where)


def _either(value: Any, choices: list[Mapping[str, Any]], defs: Mapping[str, Any],
            where: str) -> None:
    """``X | None``: the reason given is ``X``'s, which is what was meant."""
    if value is None and {"type": "null"} in choices:
        return
    for choice in choices:
        if choice != {"type": "null"}:
            _check(value, choice, defs, where)


def _object(value: dict[str, Any], schema: Mapping[str, Any], defs: Mapping[str, Any],
            where: str) -> None:
    """A declared type has all its fields and no other; a mapping has any."""
    properties = schema.get("properties", {})
    missing = [name for name in schema.get("required", []) if name not in value]
    if missing:
        raise Mismatch(f"{where} has no {missing[0]}")
    rest = schema["additionalProperties"]
    for name, item in value.items():
        if name in properties:
            _check(item, properties[name], defs, f"{where}.{name}")
        elif rest is False:
            raise Mismatch(f"{where} has a field that is not declared")
        else:
            _check(item, rest, defs, f"{where}[{name!r}]")
