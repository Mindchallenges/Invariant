"""What a declared type and a declared route are, and how both are written down.

A type of the contract is a frozen dataclass whose fields are ``str``,
``int``, ``float``, ``bool``, ``None``, a ``Literal`` of choices,
``tuple[X, ...]``, ``Mapping[str, X]``, another declared type, or any of these
or ``None``. Nothing else: each of them means the same in JSON, in JSON Schema
and in TypeScript, so the three cannot disagree. A field is always present and
says ``None`` where there is nothing, so a reader never asks whether it is
there. The docstring of a type is required, since it is all the app's author
reads of it.

:func:`schema_of` writes a type as a JSON Schema, :func:`to_json` a value as
JSON, and :func:`read` turns a sent value back into the declared type once
``check`` has found it to be one. :func:`document` is one feature's whole
schema file. These name no pattern: each is a pure function over a declaration.
"""

from __future__ import annotations

import inspect
import json
import types
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from typing import Any, Literal, Union, get_args, get_origin, get_type_hints

from ...core.errors import InvariantError
from .check import check

#: The major every answer carries, and the root every route is below.
API = 1
BASE = f"/api/v{API}"

DIALECT = "https://json-schema.org/draft/2020-12/schema"
_DEFS = "#/$defs/"

#: What a route's ``request`` or ``answer`` says in the schema where it is a
#: file. It is no schema of a value: there is no JSON to hold to one.
FILE = {"bytes": True}

_SCALARS: dict[Any, dict[str, Any]] = {
    str: {"type": "string"},
    int: {"type": "integer"},
    float: {"type": "number"},
    bool: {"type": "boolean"},
    type(None): {"type": "null"},
}

_UNIONS = (Union, types.UnionType)


class ContractError(InvariantError):
    """A declaration the contract cannot hold: a mistake in the source."""


@dataclass(frozen=True)
class Route:
    """One address of the interface: what is sent to it and what it answers.

    ``path`` is below :data:`BASE` and may name parts, ``/lines/<project>``.
    ``request`` is the declared type of a ``POST``'s body, and ``answer`` the
    one of what comes back. ``None`` is no body, or no data, and the schema's
    ``null``. ``bytes`` is a file and no JSON, and the schema's :data:`FILE`.
    """

    method: Literal["GET", "POST"]
    path: str
    answer: type | None = None
    request: type | None = None

    def __post_init__(self) -> None:
        if self.method not in ("GET", "POST"):
            raise ContractError(f"a route is a GET or a POST, not {self.method!r}")
        if self.method == "GET" and self.request is not None:
            raise ContractError(f"GET {self.path} takes no body; what it needs is in its query")
        names = [part[1:-1] for part in self.segments if named(part)]
        plain = [part for part in self.segments if not named(part)]
        if (not self.path.startswith("/") or "" in self.segments or "" in names
                or any(mark in part for part in plain for mark in "<>%?#")):
            raise ContractError(f"{self.path!r} is no path of a route")
        if len(set(names)) != len(names):
            raise ContractError(f"{self.path!r} names one part twice")

    @property
    def segments(self) -> tuple[str, ...]:
        return tuple(self.path[1:].split("/"))


def named(segment: str) -> bool:
    """Whether a path's segment names a part, ``<project>``, or is itself."""
    return segment.startswith("<") and segment.endswith(">")


@dataclass(frozen=True)
class Feature:
    """What one module of the contract declares: its routes, under its name.

    ``owner`` is the plug-in the feature belongs to, ``None`` for the host's
    own, which decides where the app's generated types go. ``speaks`` are types
    its file holds although none of its routes names them.
    """

    id: str
    owner: str | None
    routes: tuple[Route, ...]
    speaks: tuple[type, ...] = ()


# -- types as a schema ---------------------------------------------------------


def _described(kind: type) -> str:
    """A type's docstring as one line a paragraph; the text ``dataclass`` makes
    up for a type without one is no description."""
    text = inspect.cleandoc(kind.__doc__ or "")
    if not text or text.startswith(f"{kind.__name__}("):
        raise ContractError(f"{kind.__name__} has no docstring to describe it")
    return "\n\n".join(" ".join(part.split()) for part in text.split("\n\n"))


def _choices(kind: Any) -> dict[str, Any]:
    values = list(get_args(kind))
    if not all(isinstance(value, str) for value in values):
        raise ContractError(f"{kind} has a choice that is no text")
    return {"type": "string", "enum": values}


def _member(kind: Any) -> Any:
    """The ``X`` of ``X | None``, the only union there is."""
    members = [arg for arg in get_args(kind) if arg is not type(None)]
    if len(members) != 1 or len(get_args(kind)) != 2:
        raise ContractError(f"{kind}: a union is one type or None")
    return members[0]


def _schema(kind: Any, defs: dict[str, Any], seen: dict[str, type]) -> dict[str, Any]:
    if kind in _SCALARS:
        return dict(_SCALARS[kind])
    origin, args = get_origin(kind), get_args(kind)
    if origin is Literal:
        return _choices(kind)
    if origin in _UNIONS:
        return {"anyOf": [_schema(_member(kind), defs, seen), {"type": "null"}]}
    if origin is tuple and len(args) == 2 and args[1] is Ellipsis:
        return {"type": "array", "items": _schema(args[0], defs, seen)}
    if origin is Mapping and args[0] is str:
        return {"type": "object", "additionalProperties": _schema(args[1], defs, seen)}
    if isinstance(kind, type) and is_dataclass(kind):
        return _object(kind, defs, seen)
    raise ContractError(f"{kind!r} is no type of the contract")


def _object(kind: type, defs: dict[str, Any], seen: dict[str, type]) -> dict[str, Any]:
    """A declared type's ``$ref``, its definition added to ``defs`` once: a type
    that holds itself, a tree's node, refers back to it."""
    name = kind.__name__
    if seen.setdefault(name, kind) is not kind:
        raise ContractError(f"two types are called {name}")
    if name not in defs:
        if not kind.__dataclass_params__.frozen:  # type: ignore[attr-defined]
            raise ContractError(f"{name} is not frozen")
        defs[name] = {}
        hints = get_type_hints(kind)
        names = [field.name for field in fields(kind)]
        defs[name] = {
            "type": "object",
            "description": _described(kind),
            "properties": {n: _schema(hints[n], defs, seen) for n in names},
            "required": names,
            "additionalProperties": False,
        }
    return {"$ref": _DEFS + name}


def schema_of(kind: Any) -> dict[str, Any]:
    """One declared type's schema, whole: every type it names is in ``$defs``."""
    defs: dict[str, Any] = {}
    return {**_schema(kind, defs, {}), "$defs": defs}


def document(feature: Feature) -> dict[str, Any]:
    """A feature's schema file: its types, whose they are, and its routes."""
    defs: dict[str, Any] = {}
    seen: dict[str, type] = {}

    def end(kind: type | None) -> dict[str, Any] | None:
        if kind is bytes:
            return dict(FILE)
        return _schema(kind, defs, seen) if kind is not None else None

    routes = [{"method": route.method, "path": BASE + route.path,
               "request": end(route.request), "answer": end(route.answer)}
              for route in feature.routes]
    for kind in feature.speaks:
        _schema(kind, defs, seen)
    return {"$schema": DIALECT, "$defs": defs, "x-owner": feature.owner, "x-routes": routes}


def written(feature: Feature) -> str:
    """The file's text. Sorted, so the same declaration gives the same bytes."""
    return json.dumps(document(feature), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


# -- values --------------------------------------------------------------------


def to_json(value: Any) -> Any:
    """A declared value as what ``json`` writes. Anything the contract has no
    type for is refused here, never written as its ``str``."""
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: to_json(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, tuple):
        return [to_json(item) for item in value]
    if isinstance(value, Mapping):
        return {_key(key): to_json(item) for key, item in value.items()}
    raise ContractError(f"a {type(value).__name__} is no value of the contract")


def _key(key: Any) -> str:
    if not isinstance(key, str):
        raise ContractError(f"a mapping's key is text, not a {type(key).__name__}")
    return key


def read(kind: Any, value: Any) -> Any:
    """``value``, as JSON gave it, as the declared type ``kind``; raises
    ``check``'s :class:`~.check.Mismatch` when it is not one."""
    check(value, schema_of(kind))
    return _built(kind, value)


def _built(kind: Any, value: Any) -> Any:
    origin, args = get_origin(kind), get_args(kind)
    if value is None or origin is Literal:
        return value
    if origin in _UNIONS:
        return _built(_member(kind), value)
    if origin is tuple:
        return tuple(_built(args[0], item) for item in value)
    if origin is Mapping:
        return {key: _built(args[1], item) for key, item in value.items()}
    if kind in _SCALARS:
        return float(value) if kind is float else value
    hints = get_type_hints(kind)
    return kind(**{name: _built(hints[name], item) for name, item in value.items()})
