"""What the app asks of the Mac: its files, and its interface ``/api/v1``
(ADR-045 D2, I4). It stands at the front (I27C), so ``oracle/web`` asks here for a
file only once an address is nobody else's.

``oracle/web`` has checked the ``Host`` and the device's token before anything
here is called, so nothing here answers whoever is not paired. From then on
the app's addresses are this module's: :class:`AppFront` serves the build's
files, holds every ``POST`` to the page's own origin, its route's body cap and
its declared request, hands the call to the route's group, and puts what comes
back in the one envelope. It knows no group by name but ``meta``, the host's
own, and imports nothing of the web agent: what it needs of it is given to it.

:class:`AppFront` is a Facade (``patterns.rst#gof.facade``) over the router,
the contract and the build's files, for the web agent, which would otherwise
have to know all three.
"""

from __future__ import annotations

import json
import secrets
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any
from urllib.parse import SplitResult, parse_qs

from .. import __version__
from . import appfiles
from .appfiles import AppFile, AppFiles
from .contract import API, BASE, meta
from .contract.check import Mismatch
from .contract.core import read, to_json
from .devices import Device
from .exchange import BASE_HEADERS, PACKED_FROM, Request, Response, gzipped, log_failure
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup, Router, Sent

#: This start of the web agent, on every answer under ``/api/v1``. One for the
#: process, since the agent makes an app again whenever the tailnet moves.
BOOT = secrets.token_hex(8)

#: How long a browser may keep a file whose name changes with its content.
KEPT_FILE = "private, max-age=31536000, immutable"


@dataclass(frozen=True)
class Offered:
    """What the web agent offers this page now, for ``meta``."""

    signing: bool
    push: bool
    #: Why the page is plain HTTP, else ``None``.
    warning: str | None


class _Unreadable(Exception):
    """A body that is not what its route declares."""

    def __init__(self, status: int) -> None:
        super().__init__(status)
        self.status = status


def _no_constant(name: str) -> Any:
    raise ValueError(f"{name} is no JSON")


def _declared(endpoint: Endpoint, headers: Mapping[str, str], body: bytes) -> Any:
    """``body`` as its route's declared request; ``None`` where the route
    declares none or takes the bytes as they are. Raises :class:`_Unreadable`."""
    kind = endpoint.route.request
    if kind is None or kind is bytes:
        return None
    if headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise _Unreadable(HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
    try:
        return read(kind, json.loads(body.decode("utf-8"), parse_constant=_no_constant))
    except (ValueError, RecursionError, Mismatch) as exc:
        raise _Unreadable(HTTPStatus.BAD_REQUEST) from exc


def _below(path: str, root: str) -> bool:
    """Whether ``path`` is ``root`` or below it, not merely spelled like it."""
    return path == root or path.startswith(root + "/")


def _built(status: int, file: AppFile) -> Response:
    """One file as it lies, a page under its own policy. ``X-Frame-Options`` knows no
    exception for a sandboxed frame, so there ``frame-ancestors`` alone says it. What a
    route sends as a file is built here too, so nothing is compressed here."""
    base = [(k, KEPT_FILE if file.keep and k == "Cache-Control" else v)
            for k, v in BASE_HEADERS if not (file.framed and k == "X-Frame-Options")]
    return Response(status, file.body, [("Content-Type", file.type),
                                        ("Content-Security-Policy", file.policy), *base])


def _takes_gzip(headers: Mapping[str, str]) -> bool:
    """Whether ``Accept-Encoding`` names gzip and does not refuse it."""
    for part in headers.get("accept-encoding", "").lower().split(","):
        name, *given = (word.strip() for word in part.split(";"))
        if name == "gzip":
            return not any(word.replace(" ", "") in ("q=0", "q=0.0", "q=0.00", "q=0.000")
                           for word in given)
    return False


def _packed(response: Response, headers: Mapping[str, str], kept: bytes | None = None) -> Response:
    """``response`` compressed for who takes that; ``kept`` is its body compressed before.
    The same answer gives the same bytes, so ``HEAD`` says the length ``GET`` has."""
    response.headers.append(("Vary", "Accept-Encoding"))
    if len(response.body) >= PACKED_FROM and _takes_gzip(headers):
        response.body = kept if kept is not None else gzipped(response.body)
        response.headers.append(("Content-Encoding", "gzip"))
    return response


def _of_the_build(status: int, file: AppFile, headers: Mapping[str, str]) -> Response:
    """A file of the build, compressed for who takes that where it is worth it. Only for such
    a file: it is the same for everybody, so its length tells nobody anything (DEC_ADR_050_I6)."""
    plain = _built(status, file)
    return plain if file.packed is None else _packed(plain, headers, file.packed)


class AppFront:
    """The app's side of the web agent.

    ``files`` is the build, ``None`` where there is none: no file is then there
    and ``/api/v1`` still answers. ``offered`` says what the agent offers
    when it is asked, ``own_page`` whether a request's headers name the page's
    own origin, and ``body_cap`` is the most a body may be where its route
    names no cap of its own. ``opened`` is told that the app
    is open somewhere: one of its files was asked for, or ``meta``, which it asks while it is.
    """

    def __init__(self, files: AppFiles | None, groups: Iterable[RouteGroup], *,
                 offered: Callable[[], Offered], own_page: Callable[[Mapping[str, str]], bool],
                 body_cap: int, clock: Callable[[], float],
                 rp_id: Callable[[], str | None] = lambda: None,
                 opened: Callable[[], None] = lambda: None) -> None:
        self.files = files
        self._opened = opened
        self._rp_id = rp_id
        self.boot = BOOT
        self._offered = offered
        self._own_page = own_page
        self._body_cap = body_cap
        self._clock = clock
        self._routes = Router((RouteGroup("meta", (Endpoint(meta.GET_META, self._meta),)),
                               *groups))

    # -- what the web agent asks ---------------------------------------------

    def has_route(self, path: str) -> bool:
        """Whether ``path`` is under ``/api/v1``, a route there or not."""
        return _below(path, BASE)

    def cap(self, method: str, path: str) -> int:
        """The most the body of a paired device's request may be."""
        found = self._routes.find(method, path[len(BASE):])
        return self._cap(found[0]) if found is not None else self._body_cap

    def too_large(self) -> Response:
        return self._refuse(HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                            "That is too large to send. Nothing was done.")

    def file(self, path: str, headers: Mapping[str, str]) -> Response | None:
        """What the build has at ``path``, a page or a file, else its own "not
        found" page; ``None`` where it has none, or where there is no build.
        ``headers`` are the request's, which say whether it may come compressed."""
        if self.files is None:
            return None
        # An address without a stroke is none, and must not be taken for the front.
        found = self.files.at(path[1:]) if path.startswith("/") else None
        if found is not None:
            self._opened()
            return _of_the_build(HTTPStatus.OK, found, headers)
        missing = self.files.missing
        return (_of_the_build(HTTPStatus.NOT_FOUND, missing, headers)
                if missing is not None else None)

    def answer(self, request: Request, headers: Mapping[str, str], target: SplitResult,
               device: Device) -> Response:
        """A route under ``/api/v1``. What every ``POST`` owes is asked here,
        before a group's handler is called."""
        path = target.path[len(BASE):]
        found = self._routes.find("GET" if request.method == "HEAD" else request.method, path)
        if found is None:
            return self._no_route(path)
        endpoint, parts = found
        sent = None
        if endpoint.route.method == "POST":
            if not self._own_page(headers):
                return self._refuse(HTTPStatus.FORBIDDEN, "This did not come from the oracle’s "
                                                          "own page. Nothing was done.")
            if len(request.body) > self._cap(endpoint):
                return self.too_large()
            try:
                sent = _declared(endpoint, headers, request.body)
            except _Unreadable as exc:
                return self._refuse(exc.status, "What was sent could not be read. "
                                                "Nothing was done.")
        query = {name: values[0]
                 for name, values in parse_qs(target.query, keep_blank_values=True).items()}
        try:
            response = self._answered(endpoint, endpoint.answer(
                Call(device, parts, query, sent, request.body, self._clock,
                     self._rp_id())))
            return _packed(response, headers) if endpoint.packs else response
        except Exception as exc:  # noqa: BLE001 - every request gets an answer, in the envelope
            log_failure(exc)
            return self._refuse(HTTPStatus.INTERNAL_SERVER_ERROR,
                                "The Mac could not answer this. Its log says why.")

    # -- internals -------------------------------------------------------------

    def _meta(self, call: Call) -> Data:
        """``GET /api/v1/meta``, the host's own route."""
        self._opened()
        now = self._offered()
        return Data(meta.Meta(
            signing=now.signing, push=now.push, warning=now.warning,
            plugins=self.files.plugins if self.files is not None else (),
            engine=__version__))

    def _cap(self, endpoint: Endpoint) -> int:
        return endpoint.cap if endpoint.cap is not None else self._body_cap

    def _no_route(self, path: str) -> Response:
        """404, or 405 where another method would be taken."""
        allowed = self._routes.methods(path)
        if not allowed:
            return self._refuse(HTTPStatus.NOT_FOUND, "There is nothing at this address.")
        refusal = self._refuse(HTTPStatus.METHOD_NOT_ALLOWED,
                               "This address does not take that. Nothing was done.")
        refusal.headers.append(("Allow", ", ".join(allowed)))
        return refusal

    def _answered(self, endpoint: Endpoint, answer: Answer) -> Response:
        """A handler's answer as a response. One that is not of its route's
        declared type is a mistake in the handler, and raises."""
        if isinstance(answer, Refused):
            return self._refuse(answer.status, answer.sentence)
        declared = endpoint.route.answer
        if isinstance(answer, Sent) and declared is bytes:
            return _built(HTTPStatus.OK, AppFile(answer.body, answer.type, appfiles.NOTHING,
                                                 keep=False))
        if (not isinstance(answer, Data) or declared is bytes
                or not isinstance(answer.value, declared or type(None))):
            raise TypeError(f"{endpoint.route.path} did not answer what it declares")
        age = None if answer.at is None else round(max(0.0, self._clock() - answer.at), 1)
        return self._envelope(HTTPStatus.OK, "data", to_json(answer.value), age=age)

    def _refuse(self, status: int, sentence: str) -> Response:
        return self._envelope(status, "error", sentence)

    def _envelope(self, status: int, key: str, value: Any, **more: Any) -> Response:
        """``{"api", "build", "boot"}`` with ``error``, or with ``data`` and its ``age``: how long
        ago the read began that it rests on, in seconds (DEC_ADR_050_D3). The app
        tells from the first three that it is older than this server."""
        body = {"api": API, "build": self.files.digest if self.files is not None else "",
                "boot": self.boot, key: value, **more}
        return Response(status, json.dumps(body, sort_keys=True, allow_nan=False).encode("utf-8"),
                        [("Content-Type", "application/json"), *BASE_HEADERS])
