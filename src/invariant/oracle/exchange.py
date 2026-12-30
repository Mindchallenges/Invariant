"""One request and its answer, as values with no socket behind them.

``oracle/web`` and ``oracle/appapi`` both take the one and give the other, and
neither may import the other for it. What every answer carries, how a body is
made shorter, and how one whose handling raised is logged, is said here once for both.
"""

from __future__ import annotations

import gzip
import sys
import traceback
from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Request:
    method: str
    #: The request target: path and query.
    path: str
    #: Header names in lower case.
    headers: Mapping[str, str]
    body: bytes = b""


@dataclass
class Response:
    status: int
    body: bytes = b""
    headers: list[tuple[str, str]] = field(default_factory=list)

    def header(self, name: str) -> str | None:
        name = name.lower()
        return next((v for k, v in self.headers if k.lower() == name), None)


BASE_HEADERS = [
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
    # Not no-referrer: under it a browser sends Origin: null on the page's own
    # form POST, which the origin checks refuse (BUG_079). same-origin still
    # keeps a referrer, and a /pair?code= in it, from ever leaving the origin.
    ("Referrer-Policy", "same-origin"),
    ("X-Frame-Options", "DENY"),
]


#: The shortest body worth compressing: a smaller one is one packet anyway.
PACKED_FROM = 1400


def gzipped(body: bytes) -> bytes:
    """``body`` made shorter, for who takes gzip. The same body gives the same bytes. Which
    answers may be compressed at all is for whoever makes them to say."""
    return gzip.compress(body, 6, mtime=0)


def log_failure(exc: BaseException) -> None:
    """A raising request's traceback, to the web log. No request line, path or
    query: a ``/pair?code=`` is never logged."""
    print("-" * 40, "A request raised; it was answered 500", sep="\n", file=sys.stderr)
    traceback.print_exception(exc, file=sys.stderr)
    sys.stderr.flush()
