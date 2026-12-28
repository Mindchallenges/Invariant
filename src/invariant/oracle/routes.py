"""How a feature hands its routes under ``/api/v1`` to the web agent.

A :class:`RouteGroup` is an id and its :class:`Endpoint`\\ s: a declared
``Route`` of the contract, the function that answers it and the most its body
may be. The CLI hands the groups over and ``oracle/web`` calls them, knowing
none by name (ADR-045 I4). It has checked the ``Host``, the device's token
and, for a ``POST``, the page's own origin, the body's size and the declared
request before it calls one, so no group can forget to. What a handler gets is
a :class:`Call`; a nonce, one at a time and the audit line are its own to ask,
where something runs. What it gives back is an answer; neither knows about HTTP
headers, so a group is tested without a server and imports none.

A path part comes decoded and safe to compare: :func:`decoded` refuses one
that is or holds a separator, ``.``, ``..`` or a control character, however it
was encoded. A key that has a ``/`` in it belongs in the query.

A group names no pattern: it is a declared list the composition root hands
over, as the commands' parser is.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote

from ..core.errors import InvariantError
from .contract.core import Route, named

if TYPE_CHECKING:
    from .devices import Device


class RouteError(InvariantError):
    """Two groups claim one route: a mistake where they are composed."""


@dataclass(frozen=True)
class Call:
    """One request as a handler sees it, every check on it made."""

    device: Device
    #: The path's named parts, ``{"project": "billing"}``.
    parts: Mapping[str, str]
    #: The query, the first value of each name.
    query: Mapping[str, str]
    #: The body as the route's declared request type, else ``None``.
    request: Any
    #: The body as it came, for a route whose request is ``bytes``.
    body: bytes
    clock: Callable[[], float]
    #: The page's name for passkeys, ``None`` without a secure connection.
    rp_id: str | None = None


@dataclass(frozen=True)
class Data:
    """An answer: a value of the route's declared type, and when the oldest read of the
    machine began that it rests on (``ahead.over``), ``None`` where it rests on none."""

    value: Any
    at: float | None = None


@dataclass(frozen=True)
class Refused:
    """No answer, and why: one sentence in plain words, shown as it is."""

    status: int
    sentence: str


@dataclass(frozen=True)
class Sent:
    """A file, for a route whose answer is ``bytes``: it has no envelope."""

    body: bytes
    type: str


Answer = Data | Refused | Sent


@dataclass(frozen=True)
class Endpoint:
    """A route with what answers it. ``cap`` is the most bytes its body may
    be; without one, what the listener takes of any request.

    ``packs`` lets a long answer be compressed. Only for one that holds no
    secret, no nonce and no turn: the length of a compressed answer tells what
    in it is alike, so beside text somebody else chose it would give one away.
    """

    route: Route
    answer: Callable[[Call], Answer]
    cap: int | None = None
    packs: bool = False


@dataclass(frozen=True)
class RouteGroup:
    id: str
    endpoints: tuple[Endpoint, ...]


def decoded(path: str) -> tuple[str, ...] | None:
    """``path``'s parts, each percent-decoded once, or ``None`` when one of
    them could mean another place than it says.

    Split first, decoded after, so an encoded separator never makes a part.
    """
    parts = []
    for raw in path.split("/"):
        try:
            part = unquote(raw, errors="strict")
        except UnicodeDecodeError:
            return None
        if part in ("", ".", "..") or any(c in "/\\\x7f" or c < " " for c in part):
            return None
        parts.append(part)
    return tuple(parts)


def _overlap(one: Route, other: Route) -> bool:
    """Whether some address is both routes'."""
    pairs = list(zip(one.segments, other.segments, strict=False))
    return (one.method == other.method and len(one.segments) == len(other.segments)
            and all(a == b or named(a) or named(b) for a, b in pairs))


def _shape(route: Route) -> tuple[str, tuple[str, ...]]:
    return route.method, tuple("<>" if named(s) else s for s in route.segments)


class Router:
    """Which endpoint a path is, over every group.

    Two groups that claim one address are refused here, at start, rather than
    one silently winning. Inside a group a part spelled out wins over a named
    one, ``/questions/open`` over ``/questions/<id>``, whatever their order.
    """

    def __init__(self, groups: Iterable[RouteGroup]) -> None:
        self._endpoints: list[Endpoint] = []
        claimed: list[tuple[str, Route]] = []
        for group in groups:
            if any(group.id == other for other, _ in claimed):
                raise RouteError(f"two route groups are called {group.id}")
            for endpoint in group.endpoints:
                route = endpoint.route
                for other, taken in claimed:
                    if (_shape(route) == _shape(taken) if other == group.id
                            else _overlap(route, taken)):
                        raise RouteError(f"{route.method} {route.path} is claimed by {other} "
                                         f"and by {group.id}")
                claimed.append((group.id, route))
                self._endpoints.append(endpoint)
        self._endpoints.sort(key=lambda e: [named(s) for s in e.route.segments])

    def find(self, method: str, path: str) -> tuple[Endpoint, dict[str, str]] | None:
        """The endpoint of ``method`` and ``path`` and the path's named parts."""
        return next((found for found in self._matches(path)
                     if found[0].route.method == method), None)

    def methods(self, path: str) -> list[str]:
        """What may be sent to ``path``, for a refusal's ``Allow``; empty when
        there is nothing there."""
        found = {endpoint.route.method for endpoint, _ in self._matches(path)}
        return [m for m in ("GET", "HEAD", "POST") if m in found or (m == "HEAD" and "GET" in found)]

    def _matches(self, path: str) -> list[tuple[Endpoint, dict[str, str]]]:
        parts = decoded(path.removeprefix("/"))
        if parts is None:
            return []
        found = []
        for endpoint in self._endpoints:
            segments = endpoint.route.segments
            if len(segments) == len(parts) and all(
                    named(s) or s == p for s, p in zip(segments, parts, strict=True)):
                found.append((endpoint, {s[1:-1]: p for s, p in zip(segments, parts, strict=True)
                                         if named(s)}))
        return found
