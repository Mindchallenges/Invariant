"""Where a link leads and which picture an address means (ADR-045 D10, I20).

The whole build is known here: every page by the address it was built at, every
picture, every need. So an address of the build's own is *looked up*, never
followed: one that is not in the table leads nowhere, whatever it says. Of the
rest only ``https``, ``http`` and ``mailto`` are taken, read as a browser reads
them, white space and controls inside them gone first: what a browser would
run is thus never mistaken for a page's name.

What a link leads to is said as data; the app makes the address of its own. A
picture is known by the fingerprint of its bytes and kept once, and it is one
only by its first bytes: neither its name nor its type is believed.
"""

from __future__ import annotations

import hashlib
import posixpath
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .tree import MAX_PLACE

#: The longest address outside that is kept, and the largest picture.
MAX_ADDRESS = 2000
MAX_PICTURE = 10_000_000

_NOWHERE: Mapping[str, str] = {"leads": "nowhere"}
#: What would end an address early where it is written into something.
_QUOTED = str.maketrans({'"': "%22", "<": "%3C", ">": "%3E", "`": "%60", " ": "%20",
                         "\\": "%5C", "{": "%7B", "}": "%7D", "|": "%7C", "^": "%5E"})


def picture_type(data: bytes) -> str | None:
    """The ending a picture is kept under, by its first bytes; ``None`` for
    anything else, an SVG drawing among it: that one may hold a program."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def cleaned(address: str) -> str:
    """``address`` as a browser reads it: no controls or white space around it,
    no tab or line end anywhere."""
    kept = "".join(c for c in address if c.isprintable() or c == " ")
    return kept.strip()


def outside(address: str) -> str | None:
    """``address`` when it may be opened outside, else ``None``."""
    try:
        parts = urlsplit(address)
        scheme, host = parts.scheme.lower(), parts.hostname
    except ValueError:
        return None
    if len(address) > MAX_ADDRESS or not address.isprintable():
        return None
    if scheme == "mailto":
        # docutils writes the sign itself as %40, to hide it from collectors.
        return address.translate(_QUOTED) if "@" in unquote(parts.path) else None
    # A name before the host only makes one address look like another.
    if scheme in ("http", "https") and host and "@" not in parts.netloc \
            and "\\" not in parts.netloc:
        return address.translate(_QUOTED)
    return None


@dataclass
class Site:
    """The whole build: its pages, needs and pictures.

    ``keep`` is told a picture's name and bytes the first time a page shows it.
    """

    #: The address each page was built at, and the page's name.
    pages: Mapping[str, str]
    #: Each need, and the page it is described on.
    needs: Mapping[str, str]
    #: The folder of pictures, and what the bodies call it.
    folder: Path
    called: str
    keep: Callable[[str, bytes], None]
    _pictures: dict[str, str | None] = field(default_factory=dict)

    def picture(self, address: str) -> str | None:
        """The name the picture at ``address`` is kept under."""
        name = address.removeprefix(f"{self.called}/")
        if name == address or name != posixpath.basename(name) or name in ("", ".", ".."):
            return None
        if name not in self._pictures:
            self._pictures[name] = self._kept(self.folder / name)
        return self._pictures[name]

    def _kept(self, path: Path) -> str | None:
        try:
            if not path.is_file() or path.stat().st_size > MAX_PICTURE:
                return None
            data = path.read_bytes()
        except OSError:
            return None
        kind = picture_type(data)
        if kind is None:
            return None
        name = f"{hashlib.sha256(data).hexdigest()[:32]}.{kind}"
        self.keep(name, data)
        return name


@dataclass(frozen=True)
class PageLinks:
    """:class:`~.tree.Links` for one page: its addresses are read from where
    that page stands."""

    site: Site
    #: The address the page was built at.
    address: str

    def leads(self, address: str) -> Mapping[str, str]:
        address = cleaned(address)
        try:
            parts = urlsplit(address)
        except ValueError:
            return _NOWHERE
        if parts.scheme or parts.netloc:
            taken = outside(address)
            return {"leads": "outside", "address": taken} if taken else _NOWHERE
        page = self.site.pages.get(self._at(parts.path))
        if page is None:
            return _NOWHERE
        place = unquote(parts.fragment)
        if not place or len(place) > MAX_PLACE or " " in place or not place.isprintable():
            return {"leads": "page", "page": page}
        if self.site.needs.get(place) == page:
            return {"leads": "need", "need": place, "page": page, "place": place}
        return {"leads": "page", "page": page, "place": place}

    def picture(self, address: str) -> str | None:
        try:
            parts = urlsplit(cleaned(address))
        except ValueError:
            return None
        if parts.scheme or parts.netloc or not parts.path:
            return None
        return self.site.picture(self._at(parts.path))

    def is_need(self, place: str) -> bool:
        return place in self.site.needs

    def _at(self, path: str) -> str:
        """``path`` from the build's own root."""
        if not path:
            return self.address
        return posixpath.normpath(posixpath.join(posixpath.dirname(self.address), unquote(path)))
