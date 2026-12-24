"""What a picture is by its bytes, and the same picture without what it tells
of a place, a person or a camera (ADR-045 D22, I8, I10).

A question carries pictures from an agent and photos from a user's phone, and
neither its name nor the type it was sent as is believed. :func:`look` reads
the first bytes, walks the file to its end, and answers a :class:`Picture`
whose ``data`` is written anew from the parts that draw: every other block
(EXIF, XMP, comments, text, previews, what a program keeps for itself) and
whatever follows the picture's end stay behind. So a file that is two things
at once is only a picture, and a photo no longer says where it was taken.

**Whole or refused.** A file that breaks off, whose parts do not add up or
that has no size is refused, as is one too large to draw. A PNG's rows are
unpacked and counted; what a JPEG or a WebP draws is compressed in ways the
standard library cannot unpack, so of these the frame is checked and not each
pixel.

**A colour profile** changes how a picture looks, so it stays, but it also
names the screen it was made for, which people name after themselves. It is
written anew too (:func:`_colours`), with the tags that turn numbers into
colours and neutral words in place of its own. One that cannot be read goes.

**A photo's turn is lost with its EXIF.** The browser turns a photo upright
before it is sent (DEC_ADR_045_I10); a photo an agent attaches is shown as it
is stored.

Each form is an entry of :data:`_FORMS`. Pure functions with the standard
library alone, so no pattern is named.
"""

from __future__ import annotations

import struct
import zlib
from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass

from .errors import InvariantError

PNG = "png"
JPEG = "jpeg"
WEBP = "webp"

#: What an agent may attach, and what a user's phone may send (D22).
FROM_AGENT = (JPEG, PNG, WEBP)
FROM_USER = (JPEG, PNG)

#: The largest file, in bytes, and the largest picture, in pixels.
MAX_BYTES = 10_000_000
MAX_SIDE = 12_000
MAX_PIXELS = 50_000_000
#: The largest colour profile unpacked: one for print has some 3 MB.
MAX_PROFILE = 4_000_000

_NAMES = {PNG: "PNG", JPEG: "JPEG", WEBP: "WebP"}
_PNG_SIGN = b"\x89PNG\r\n\x1a\n"
_STEP = 1 << 20


class PictureRefused(InvariantError):
    """A file that is not taken as a picture; ``why`` is ``kind``, ``broken``
    or ``size``, and the message a sentence for whoever sent it."""

    def __init__(self, why: str, message: str) -> None:
        super().__init__(message)
        self.why = why


@dataclass(frozen=True)
class Picture:
    """A picture, whole, with nothing beside it (``patterns.rst#domain.value-object``)."""

    kind: str
    width: int
    height: int
    data: bytes


class _Broken(Exception):
    """The walk met something a whole picture does not have."""


def type_of(data: bytes) -> str | None:
    """The kind of picture ``data`` begins as, or ``None`` for anything else."""
    return next((kind for kind, (begins, _walk) in _FORMS.items() if begins(data)), None)


def look(data: bytes, *, kinds: Collection[str] = FROM_AGENT) -> Picture:
    """The picture in ``data``, written anew from the parts that draw it.

    :class:`PictureRefused` for a file that is none of ``kinds``, is too
    large, or cannot be read to its end.
    """
    if len(data) > MAX_BYTES:
        raise _too_large()
    kind = type_of(data)
    if kind is None or kind not in kinds:
        names = [_NAMES[one] for one in FROM_AGENT if one in kinds]
        raise PictureRefused("kind", "This is not a picture this page can take: send a "
                                     f"{', '.join(names[:-1])} or {names[-1]}.")
    try:
        width, height, kept = _FORMS[kind][1](data)
    except (_Broken, struct.error, zlib.error, IndexError):
        raise PictureRefused(
            "broken", "This picture is not whole: it cannot be read to its end.") from None
    return Picture(kind, width, height, kept)


def _too_large() -> PictureRefused:
    return PictureRefused("size", "This picture is too large.")


def _sized(width: int, height: int) -> tuple[int, int]:
    """``width`` and ``height`` as a picture may have them."""
    if width <= 0 or height <= 0:
        raise _Broken("no size")
    if width > MAX_SIDE or height > MAX_SIDE or width * height > MAX_PIXELS:
        raise _too_large()
    return width, height


# -- PNG -------------------------------------------------------------------------------

#: The chunks that draw, beside the colour profile, which is written anew.
_PNG_DRAWS = frozenset({b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB",
                        b"sBIT", b"bKGD", b"cICP"})
#: How many numbers a pixel has, by the header's colour type, and the depths each may have.
_PNG_COLOURS = {0: (1, (1, 2, 4, 8, 16)), 2: (3, (8, 16)), 3: (1, (1, 2, 4, 8)), 4: (2, (8, 16)),
                6: (4, (8, 16))}
#: The seven passes of an interlaced picture: where each begins, and its steps.
_PNG_PASSES = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2),
               (0, 1, 1, 2))


def _png_chunks(data: bytes) -> Iterator[tuple[bytes, bytes]]:
    """Each chunk's name and content up to ``IEND``, its checksum proved."""
    at = len(_PNG_SIGN)
    while True:
        size, name = struct.unpack_from(">I4s", data, at)
        content = data[at + 8:at + 8 + size]
        (told,) = struct.unpack_from(">I", data, at + 8 + size)
        if zlib.crc32(name + content) != told:
            raise _Broken("a checksum")
        yield name, content
        if name == b"IEND":
            return
        at += size + 12


def _png_chunk(name: bytes, content: bytes) -> bytes:
    return (struct.pack(">I", len(content)) + name + content
            + struct.pack(">I", zlib.crc32(name + content)))


def _png_rows(width: int, height: int, bits: int, interlaced: bool) -> int:
    """How many bytes the rows have, unpacked: one more each for its filter."""
    total = 0
    for x, y, across, down in _PNG_PASSES if interlaced else ((0, 0, 1, 1),):
        columns, rows = -(-(width - x) // across), -(-(height - y) // down)
        if columns > 0 and rows > 0:
            total += rows * (1 + (columns * bits + 7) // 8)
    return total


def _png_pixels(packed: Sequence[bytes], expected: int) -> None:
    """Unpack the rows and count them, a piece at a time, keeping none: a small
    file may unpack to more than this Mac has memory for."""
    unpack, count = zlib.decompressobj(), 0
    for piece in packed:
        while piece and not unpack.eof:
            count += len(unpack.decompress(piece, _STEP))
            piece = unpack.unconsumed_tail
            if count > expected:
                raise _Broken("more rows than it says")
    while not unpack.eof:
        more = len(unpack.decompress(unpack.unconsumed_tail, _STEP))
        if not more:
            break
        count += more
    if not unpack.eof or count != expected:
        raise _Broken("fewer rows than it says")


def _png(data: bytes) -> tuple[int, int, bytes]:
    kept, packed, shape = [_PNG_SIGN], [], None
    for name, content in _png_chunks(data):
        if (shape is None) != (name == b"IHDR"):
            raise _Broken("the header is not first, or not alone")
        if name == b"IHDR":
            width, height, depth, colour, method, filters, lace = struct.unpack(">IIBBBBB", content)
            numbers, depths = _PNG_COLOURS.get(colour, (0, ()))
            if depth not in depths or method or filters or lace > 1:
                raise _Broken("a header no picture has")
            shape = (*_sized(width, height), numbers * depth, bool(lace))
        if name == b"IDAT":
            packed.append(content)
        if name in _PNG_DRAWS:
            kept.append(_png_chunk(name, content))
        elif name == b"iCCP":
            profile = _colours(_png_profile(content))
            if profile is not None:
                kept.append(_png_chunk(name, b"Colours\0\0" + zlib.compress(profile)))
        elif not name[0] & 0x20:
            # A capital first letter: nobody can draw it without knowing this one.
            raise _Broken("a chunk that must be known")
    if shape is None:
        raise _Broken("no header")
    _png_pixels(packed, _png_rows(*shape))
    return shape[0], shape[1], b"".join(kept)


def _png_profile(content: bytes) -> bytes:
    """The colour profile in an ``iCCP`` chunk, or nothing where it is none."""
    _name, _, packed = content.partition(b"\0")
    try:
        unpack = zlib.decompressobj()
        profile = unpack.decompress(packed[1:], MAX_PROFILE)
    except zlib.error:
        return b""
    return profile if unpack.eof else b""


# -- JPEG ------------------------------------------------------------------------------

_JPEG_END = 0xD9
_JPEG_SCAN = 0xDA
#: Markers with nothing after them: a restart, and an old spare.
_JPEG_BARE = frozenset({0x01, *range(0xD0, 0xD8)})
#: A frame's header; the three left out are tables.
_JPEG_FRAMES = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
#: The tables a frame is unpacked with, and how often it restarts.
_JPEG_TABLES = frozenset({0xC4, 0xCC, 0xDB, 0xDD})
_JPEG_COMMENT = 0xFE
_JPEG_DRAWS = _JPEG_FRAMES | _JPEG_TABLES | {_JPEG_SCAN}
_ICC_SIGN = b"ICC_PROFILE\0"
#: The most of a profile one segment holds.
_ICC_PART = 65_519


def _jpeg_segments(data: bytes) -> Iterator[tuple[int, bytes, bytes]]:
    """Each segment up to the picture's end: its marker, its content, and for
    a scan the pixels that follow it."""
    at = 2
    while True:
        if data[at] != 0xFF:
            raise _Broken("something between two segments")
        while data[at] == 0xFF:
            at += 1
        marker = data[at]
        at += 1
        if marker == _JPEG_END:
            return
        if marker in _JPEG_BARE:
            continue
        (size,) = struct.unpack_from(">H", data, at)
        if size < 2 or at + size > len(data):
            raise _Broken("a segment that breaks off")
        content = data[at + 2:at + size]
        at += size
        begins = at
        if marker == _JPEG_SCAN:
            at = _jpeg_scan_end(data, at)
        yield marker, content, data[begins:at]


def _jpeg_scan_end(data: bytes, at: int) -> int:
    """Where the pixels end that begin at ``at``: at the first marker that is
    neither a restart nor the byte 0xFF itself, written with a zero after it."""
    while True:
        at = data.find(b"\xff", at)
        if at < 0:
            raise _Broken("pixels without an end")
        if data[at + 1] != 0 and not 0xD0 <= data[at + 1] < 0xD8:
            return at
        at += 2


def _jpeg_segment(marker: int, content: bytes) -> bytes:
    return struct.pack(">BBH", 0xFF, marker, len(content) + 2) + content


def _jpeg(data: bytes) -> tuple[int, int, bytes]:
    kept, size, scans = [b"\xff\xd8"], None, 0
    profile: list[tuple[int, bytes]] = []
    profile_at = 0
    for marker, content, pixels in _jpeg_segments(data):
        if marker in _JPEG_FRAMES:
            _depth, height, width = struct.unpack_from(">BHH", content)
            if size is not None:
                raise _Broken("two frames")
            size = _sized(width, height)
        if marker == _JPEG_SCAN:
            if size is None:
                raise _Broken("pixels before their frame")
            scans += 1
        if marker == 0xE2 and content.startswith(_ICC_SIGN):
            profile_at = profile_at or len(kept)
            profile.append((content[len(_ICC_SIGN)], content[len(_ICC_SIGN) + 2:]))
            continue
        if marker == 0xE0 and content.startswith(b"JFIF\0"):
            # Its own fields; the small preview it may carry stays behind.
            content = content[:12].ljust(12, b"\0") + b"\0\0"
        elif marker == 0xEE and content.startswith(b"Adobe"):
            content = content[:12]
        elif 0xE0 <= marker < 0xF0 or marker == _JPEG_COMMENT:
            continue
        elif marker not in _JPEG_DRAWS:
            raise _Broken("a marker no picture has")
        kept.append(_jpeg_segment(marker, content) + pixels)
    if size is None or not scans:
        raise _Broken("no picture in it")
    colours = _colours(b"".join(part for _number, part in sorted(profile)))
    if colours is not None:
        parts = [colours[i:i + _ICC_PART] for i in range(0, len(colours), _ICC_PART)]
        kept[profile_at:profile_at] = [
            _jpeg_segment(0xE2, _ICC_SIGN + bytes((number, len(parts))) + part)
            for number, part in enumerate(parts, start=1)]
    return *size, b"".join(kept) + b"\xff\xd9"


# -- WebP ------------------------------------------------------------------------------

#: What the first block of the long form promises, by its bits.
_WEBP_PROFILE = 0x20
_WEBP_ABOUT = 0x08 | 0x04          # EXIF and XMP
_WEBP_FRAME_HEAD = 16


def _webp_blocks(data: bytes) -> Iterator[tuple[bytes, bytes]]:
    at = 0
    while at < len(data):
        name, size = struct.unpack_from("<4sI", data, at)
        if at + 8 + size > len(data):
            raise _Broken("a block that breaks off")
        yield name, data[at + 8:at + 8 + size]
        at += 8 + size + (size & 1)


def _webp_block(name: bytes, content: bytes) -> bytes:
    return name + struct.pack("<I", len(content)) + content + bytes(len(content) & 1)


def _webp_canvas(content: bytes) -> tuple[int, int]:
    if len(content) != 10:
        raise _Broken("a header no picture has")
    return (int.from_bytes(content[4:7], "little") + 1,
            int.from_bytes(content[7:10], "little") + 1)


def _webp_lossy(content: bytes) -> tuple[int, int]:
    if content[3:6] != b"\x9d\x01\x2a":
        raise _Broken("a frame without its sign")
    width, height = struct.unpack_from("<HH", content, 6)
    return width & 0x3FFF, height & 0x3FFF


def _webp_lossless(content: bytes) -> tuple[int, int]:
    if content[0] != 0x2F:
        raise _Broken("a frame without its sign")
    (bits,) = struct.unpack_from("<I", content, 1)
    return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1


_WEBP_IMAGES = {b"VP8 ": _webp_lossy, b"VP8L": _webp_lossless}


def _webp_frame(content: bytes) -> bytes:
    """One frame of a moving picture, with the blocks that draw it alone."""
    head, kept, drawn = content[:_WEBP_FRAME_HEAD], [], False
    for name, inner in _webp_blocks(content[_WEBP_FRAME_HEAD:]):
        if name in _WEBP_IMAGES:
            _sized(*_WEBP_IMAGES[name](inner))
            drawn = True
        elif name != b"ALPH":
            continue
        kept.append(_webp_block(name, inner))
    if not drawn:
        raise _Broken("an empty frame")
    return head + b"".join(kept)


def _webp(data: bytes) -> tuple[int, int, bytes]:
    (told,) = struct.unpack_from("<I", data, 4)
    if told < 4 or 8 + told > len(data):
        raise _Broken("it breaks off")
    kept: list[tuple[bytes, bytes]] = []
    size, drawn = None, False
    for name, content in _webp_blocks(data[12:8 + told]):
        if name == b"VP8X":
            size = _sized(*_webp_canvas(content))
        elif name in _WEBP_IMAGES:
            inner = _sized(*_WEBP_IMAGES[name](content))
            size, drawn = size or inner, True
        elif name == b"ANMF":
            content, drawn = _webp_frame(content), True
        elif name == b"ICCP":
            content = _colours(content) or b""
            if not content:
                continue
        elif name not in (b"ALPH", b"ANIM"):
            continue
        kept.append((name, content))
    if size is None or not drawn:
        raise _Broken("no picture in it")
    if kept[0][0] == b"VP8X":
        lost = _WEBP_ABOUT | (0 if any(n == b"ICCP" for n, _c in kept) else _WEBP_PROFILE)
        head = kept[0][1]
        kept[0] = (b"VP8X", bytes((head[0] & ~lost,)) + head[1:])
    body = b"WEBP" + b"".join(_webp_block(name, content) for name, content in kept)
    return *size, b"RIFF" + struct.pack("<I", len(body)) + body


# -- a colour profile ------------------------------------------------------------------

#: The tags that turn numbers into colours. Every other one is words about the
#: screen, its maker or its owner, or a program's own.
_ICC_COLOURS = frozenset({
    b"wtpt", b"bkpt", b"chad", b"lumi", b"cicp", b"gamt",
    b"rXYZ", b"gXYZ", b"bXYZ", b"rTRC", b"gTRC", b"bTRC", b"kTRC",
    b"A2B0", b"A2B1", b"A2B2", b"B2A0", b"B2A1", b"B2A2", b"D2B0", b"D2B1", b"D2B2", b"D2B3",
    b"B2D0", b"B2D1", b"B2D2", b"B2D3"})
_ICC_HEAD = 128
#: A profile must have a name and a copyright line, and be made on some day.
_ICC_NAME = "Colours"
_ICC_DAY = struct.pack(">6H", 2000, 1, 1, 0, 0, 0)


def _colours(profile: bytes) -> bytes | None:
    """``profile`` with its colours and neutral words, or ``None`` where it
    cannot be read as a colour profile (an empty one cannot)."""
    try:
        (size, count) = (struct.unpack_from(">I", profile)[0],
                         struct.unpack_from(">I", profile, _ICC_HEAD)[0])
        if profile[36:40] != b"acsp" or size > len(profile) or count > 200:
            return None
        words = _icc_words(profile[8])
        tags = [(b"desc", words[0]), (b"cprt", words[1])]
        for index in range(count):
            name, at, length = struct.unpack_from(">4sII", profile, _ICC_HEAD + 4 + 12 * index)
            if at < _ICC_HEAD or at + length > size:
                return None
            if name in _ICC_COLOURS:
                tags.append((name, profile[at:at + length]))
    except (struct.error, IndexError):
        return None
    return _icc_written(profile, tags)


def _icc_words(version: int) -> tuple[bytes, bytes]:
    """The name and the copyright line, as the profile's version writes text."""
    plain = _ICC_NAME.encode("ascii") + b"\0"
    if version < 4:
        return (b"desc" + bytes(4) + struct.pack(">I", len(plain)) + plain + bytes(78),
                b"text" + bytes(4) + plain)
    wide = _ICC_NAME.encode("utf-16-be")
    text = (b"mluc" + bytes(4) + struct.pack(">II", 1, 12) + b"enUS"
            + struct.pack(">II", len(wide), 28) + wide)
    return text, text


def _icc_written(profile: bytes, tags: Sequence[tuple[bytes, bytes]]) -> bytes:
    begin = _ICC_HEAD + 4 + 12 * len(tags)
    table, body, places = struct.pack(">I", len(tags)), b"", {}
    for name, data in tags:
        # The three curves are often one, so a content is written once.
        if data not in places:
            places[data] = begin + len(body)
            body += data + bytes(-len(data) % 4)
        table += name + struct.pack(">II", places[data], len(data))
    head = bytearray(profile[:_ICC_HEAD])
    head[0:4] = struct.pack(">I", begin + len(body))
    head[24:36] = _ICC_DAY
    head[48:56] = bytes(8)         # its maker and its model
    head[80:128] = bytes(48)       # who wrote it, its fingerprint, and what is spare
    return bytes(head) + table + body


#: Each kind: whether a file begins as one, and its walk, which answers the
#: width, the height and the file written anew.
_FORMS: dict[str, tuple[Callable[[bytes], bool], Callable[[bytes], tuple[int, int, bytes]]]] = {
    PNG: (lambda data: data.startswith(_PNG_SIGN), _png),
    JPEG: (lambda data: data.startswith(b"\xff\xd8\xff"), _jpeg),
    WEBP: (lambda data: data[:4] == b"RIFF" and data[8:12] == b"WEBP", _webp),
}
