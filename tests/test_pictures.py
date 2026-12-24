"""ADR-045 increment 8: what a picture is by its bytes, and what is taken out of it.

Every picture here is made by the test, byte by byte, with the standard
library: PNG, JPEG and WebP, each with the blocks a phone or a program puts
beside the picture (DEC_ADR_045_D22, DEC_ADR_045_I10).
"""

from __future__ import annotations

import struct
import zlib

import pytest

from invariant.core import pictures
from invariant.core.pictures import PictureRefused, look, type_of

SECRET = b"Anna's phone at 52.5N 13.4E"


# -- the pictures ---------------------------------------------------------------------


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data)))


def _png(width=3, height=2, *, depth=8, colour=2, interlace=0, rows=None, before=(), after=(),
         tail=b"") -> bytes:
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    if rows is None:
        rows = b"".join(b"\0" + bytes((width * channels * depth + 7) // 8) for _ in range(height))
    head = struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, interlace)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", head)
            + b"".join(_chunk(k, d) for k, d in before)
            + _chunk(b"IDAT", zlib.compress(rows))
            + b"".join(_chunk(k, d) for k, d in after) + _chunk(b"IEND", b"") + tail)


def _profile() -> bytes:
    """A colour profile whose texts name a person's screen."""
    def text(words: bytes) -> bytes:
        return b"desc" + bytes(4) + struct.pack(">I", len(words) + 1) + words + b"\0"

    def xyz() -> bytes:
        return b"XYZ " + bytes(4) + struct.pack(">iii", 60000, 50000, 40000)

    tags = [(b"desc", text(SECRET)), (b"cprt", b"text" + bytes(4) + SECRET + b"\0"),
            (b"dmnd", text(SECRET)), (b"wtpt", xyz()), (b"rXYZ", xyz()), (b"gXYZ", xyz()),
            (b"bXYZ", xyz()), (b"rTRC", b"curv" + bytes(8))]
    at = 128 + 4 + 12 * len(tags)
    table, body = struct.pack(">I", len(tags)), b""
    for name, data in tags:
        data += bytes(-len(data) % 4)
        table += name + struct.pack(">II", at + len(body), len(data))
        body += data
    size = at + len(body)
    head = bytearray(128)
    head[0:4] = struct.pack(">I", size)
    head[8:12] = b"\x04\x20\x00\x00"
    head[12:24] = b"mntrRGB XYZ "
    head[24:36] = struct.pack(">6H", 2026, 12, 23, 9, 41, 7)
    head[36:40] = b"acsp"
    head[48:56] = b"ANNA" + b"SCRN"
    return bytes(head) + table + body


def _segment(marker: int, data: bytes) -> bytes:
    return bytes((0xFF, marker)) + struct.pack(">H", len(data) + 2) + data


def _jpeg(width=4, height=3, *, segments=b"", scan=b"\x12\xff\x00\x34\xff\xd0\x56", tail=b"",
          frame=0xC0) -> bytes:
    sof = _segment(frame, struct.pack(">BHHB", 8, height, width, 1) + b"\x01\x11\x00")
    return (b"\xff\xd8" + segments + _segment(0xDB, bytes(65)) + sof
            + _segment(0xDA, b"\x01\x01\x00\x00\x3f\x00") + scan + b"\xff\xd9" + tail)


def _block(kind: bytes, data: bytes) -> bytes:
    return kind + struct.pack("<I", len(data)) + data + bytes(len(data) & 1)


def _vp8(width=5, height=4) -> bytes:
    return b"\x10\x02\x00\x9d\x01\x2a" + struct.pack("<HH", width, height) + b"\x00\x01\x02"


def _vp8l(width=5, height=4) -> bytes:
    return b"\x2f" + struct.pack("<I", (width - 1) | (height - 1) << 14) + b"\x07\x08"


def _vp8x(flags: int, width=5, height=4) -> bytes:
    return (bytes((flags, 0, 0, 0)) + struct.pack("<I", width - 1)[:3]
            + struct.pack("<I", height - 1)[:3])


def _webp(*blocks: bytes, tail=b"") -> bytes:
    body = b"WEBP" + b"".join(blocks)
    return b"RIFF" + struct.pack("<I", len(body)) + body + tail


# -- the type is what the bytes say ----------------------------------------------------


@pytest.mark.parametrize(("data", "kind", "size"), [
    (_png(), "png", (3, 2)),
    (_jpeg(), "jpeg", (4, 3)),
    (_jpeg(frame=0xC2), "jpeg", (4, 3)),
    (_webp(_block(b"VP8 ", _vp8())), "webp", (5, 4)),
    (_webp(_block(b"VP8L", _vp8l())), "webp", (5, 4)),
    (_webp(_block(b"VP8X", _vp8x(0x10)), _block(b"ALPH", b"\0\1"), _block(b"VP8 ", _vp8())),
     "webp", (5, 4)),
])
def test_a_picture_is_told_by_its_first_bytes_and_keeps_its_size(data, kind, size):
    assert type_of(data) == kind
    picture = look(data)
    assert (picture.kind, (picture.width, picture.height)) == (kind, size)
    assert look(picture.data) == picture


@pytest.mark.parametrize("data", [
    b"", b"\x89PNG", b"GIF89a" + bytes(20), b"%PDF-1.7", b"<svg xmlns='x'/>", b"<!doctype html>",
    b"RIFF" + bytes(4) + b"WAVE", b"plain words"])
def test_anything_else_is_no_picture(data):
    assert type_of(data) is None
    with pytest.raises(PictureRefused, match="not a picture this page can take") as refused:
        look(data)
    assert refused.value.why == "kind"


def test_a_user_sends_png_or_jpeg_and_the_refusal_says_so():
    webp = _webp(_block(b"VP8 ", _vp8()))
    with pytest.raises(PictureRefused) as refused:
        look(webp, kinds=pictures.FROM_USER)
    assert str(refused.value) == (
        "This is not a picture this page can take: send a JPEG or PNG.")
    with pytest.raises(PictureRefused, match="send a JPEG, PNG or WebP"):
        look(b"x")


# -- what is taken out ----------------------------------------------------------------


def test_a_png_keeps_only_what_draws():
    beside = [(b"tEXt", b"Author\0" + SECRET), (b"zTXt", b"a\0\0" + zlib.compress(SECRET)),
              (b"iTXt", b"XML:com.adobe.xmp\0\0\0\0\0" + SECRET), (b"eXIf", SECRET),
              (b"tIME", bytes(7)), (b"prVt", SECRET)]
    picture = look(_png(before=[(b"gAMA", bytes(4)), *beside], after=beside,
                        tail=b"PK\x03\x04" + SECRET))
    assert SECRET not in picture.data and b"PK" not in picture.data
    for name in (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME", b"prVt"):
        assert name not in picture.data
    assert picture.data == _png(before=[(b"gAMA", bytes(4))])


def test_a_jpeg_keeps_its_plain_header_its_colours_and_its_scan():
    jfif = b"JFIF\0\x01\x02\x01\x00\x48\x00\x48"
    segments = (_segment(0xE0, jfif + b"\x01\x01" + b"abc") + _segment(0xE0, b"JFXX\0" + SECRET)
                + _segment(0xE1, b"Exif\0\0" + SECRET)
                + _segment(0xE1, b"http://ns.adobe.com/xap/1.0/\0" + SECRET)
                + _segment(0xE2, b"MPF\0" + SECRET) + _segment(0xED, b"Photoshop 3.0\0" + SECRET)
                + _segment(0xEE, b"Adobe\0\x64\0\0\0\0\x01") + _segment(0xEE, SECRET)
                + _segment(0xFE, SECRET))
    picture = look(_jpeg(segments=segments, tail=b"\xff\xd8" + SECRET))
    assert SECRET not in picture.data
    assert picture.data == _jpeg(segments=_segment(0xE0, jfif + b"\0\0")
                                 + _segment(0xEE, b"Adobe\0\x64\0\0\0\0\x01"))


def test_a_webp_loses_its_blocks_about_the_photo_and_the_marks_that_promise_them():
    data = _webp(_block(b"VP8X", _vp8x(0x0C)), _block(b"VP8 ", _vp8()),
                 _block(b"EXIF", SECRET), _block(b"XMP ", SECRET), _block(b"ANNA", SECRET),
                 tail=SECRET)
    picture = look(data)
    assert picture.data == _webp(_block(b"VP8X", _vp8x(0)), _block(b"VP8 ", _vp8()))


def test_a_moving_webp_keeps_its_frames_and_nothing_beside_them():
    frame = bytes(16)
    data = _webp(_block(b"VP8X", _vp8x(0x02)), _block(b"ANIM", bytes(6)),
                 _block(b"ANMF", frame + _block(b"VP8 ", _vp8()) + _block(b"ANNA", SECRET)))
    picture = look(data)
    assert picture.data == _webp(_block(b"VP8X", _vp8x(0x02)), _block(b"ANIM", bytes(6)),
                                 _block(b"ANMF", frame + _block(b"VP8 ", _vp8())))


def _icc_of(kind: str, data: bytes) -> bytes:
    if kind == "png":
        at = data.index(b"iCCP")
        size = struct.unpack(">I", data[at - 4:at])[0]
        name, packed = data[at + 4:at + 4 + size].split(b"\0", 1)
        assert name == b"Colours"
        return zlib.decompress(packed[1:])
    if kind == "jpeg":
        at = data.index(b"ICC_PROFILE\0")
        size = struct.unpack(">H", data[at - 2:at])[0]
        return data[at + 14:at - 2 + size]
    at = data.index(b"ICCP")
    size = struct.unpack("<I", data[at + 4:at + 8])[0]
    return data[at + 8:at + 8 + size]


def _with_profile(kind: str, profile: bytes) -> bytes:
    if kind == "png":
        return _png(before=[(b"iCCP", b"Anna's screen\0\0" + zlib.compress(profile))])
    if kind == "jpeg":
        half = len(profile) // 2
        return _jpeg(segments=_segment(0xE2, b"ICC_PROFILE\0\x02\x02" + profile[half:])
                     + _segment(0xE2, b"ICC_PROFILE\0\x01\x02" + profile[:half]))
    return _webp(_block(b"VP8X", _vp8x(0x20)), _block(b"ICCP", profile), _block(b"VP8 ", _vp8()))


@pytest.mark.parametrize("kind", ["png", "jpeg", "webp"])
def test_a_colour_profile_keeps_its_colours_and_loses_its_words(kind):
    picture = look(_with_profile(kind, _profile()))
    profile = _icc_of(kind, picture.data)
    assert SECRET not in profile and b"ANNA" not in profile and b"SCRN" not in profile
    assert struct.unpack(">I", profile[:4])[0] == len(profile)
    count = struct.unpack(">I", profile[128:132])[0]
    tags = {}
    for index in range(count):
        name, at, size = struct.unpack(">4sII", profile[132 + 12 * index:144 + 12 * index])
        tags[name] = profile[at:at + size]
    assert set(tags) == {b"desc", b"cprt", b"wtpt", b"rXYZ", b"gXYZ", b"bXYZ", b"rTRC"}
    assert tags[b"rXYZ"] == b"XYZ " + bytes(4) + struct.pack(">iii", 60000, 50000, 40000)
    assert look(picture.data) == picture


@pytest.mark.parametrize("kind", ["png", "jpeg", "webp"])
@pytest.mark.parametrize("profile", [
    SECRET, _profile()[:-40], _profile()[:128] + b"\xff\xff\xff\xff" + _profile()[132:]])
def test_a_colour_profile_that_cannot_be_read_goes(kind, profile):
    picture = look(_with_profile(kind, profile))
    assert SECRET not in picture.data
    for name in (b"iCCP", b"ICC_PROFILE", b"ICCP"):
        assert name not in picture.data


def test_a_profile_that_unpacks_without_end_goes_too(monkeypatch):
    monkeypatch.setattr(pictures, "MAX_PROFILE", 100)
    assert b"iCCP" not in look(_with_profile("png", _profile())).data


# -- a picture is whole or refused -----------------------------------------------------


@pytest.mark.parametrize("data", [_png(), _jpeg(), _webp(_block(b"VP8 ", _vp8()))])
def test_a_picture_that_breaks_off_anywhere_is_refused(data):
    for end in range(12, len(data)):
        with pytest.raises(PictureRefused) as refused:
            look(data[:end])
        assert refused.value.why == "broken"
        assert str(refused.value) == "This picture is not whole: it cannot be read to its end."


def _bent(data: bytes, at: int) -> bytes:
    return data[:at] + bytes((data[at] ^ 0xFF,)) + data[at + 1:]


@pytest.mark.parametrize("data", [
    _bent(_png(), 20),                                            # a checksum
    _bent(_png(), len(_png()) - 14),
    _png(rows=b"\0" * 4),                                         # fewer rows than it says
    _png(rows=b"\0" * 400),                                       # more
    _png(before=[(b"ANNA", b"x")]),                               # must be known, and is not
    _png(before=[(b"IHDR", bytes(13))]),
    _png(width=0, rows=b"\0\0"),
    _png(depth=3, colour=2),
    _png(depth=8, colour=2, interlace=2),
    b"\x89PNG\r\n\x1a\n" + _chunk(b"IEND", b""),
    b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    + _chunk(b"IEND", b""),
    b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    + _chunk(b"IDAT", b"no pixels") + _chunk(b"IEND", b""),
    _jpeg(height=0),
    _jpeg(segments=_segment(0xFE, b"") + b"\x00\x01"),
    _jpeg(segments=_segment(0xF3, SECRET)),
    _jpeg(segments=b"\xff\x05"),
    _jpeg(segments=b"\xff\xe1\x00\x01"),
    b"\xff\xd8\xff\xd9" + bytes(12),
    b"\xff\xd8" + _segment(0xDA, b"\x00") + b"\x01\xff\xd9" + bytes(8),
    b"\xff\xd8" + _segment(0xC0, struct.pack(">BHHB", 8, 1, 1, 1) + bytes(3)) + b"\xff\xd9",
    b"\xff\xd8" + _segment(0xC0, b"\x08") + b"\xff\xd9" + bytes(8),
    _webp(_block(b"VP8 ", b"\x10\x02\x00\x00\x00\x00" + bytes(8))),
    _webp(_block(b"VP8L", bytes(9))),
    _webp(_block(b"VP8 ", b"\x01")),
    _webp(_block(b"EXIF", SECRET)),
    _webp(_block(b"VP8X", _vp8x(0)), _block(b"EXIF", SECRET)),
    _webp(_block(b"VP8X", b"\0")),
    _webp(_block(b"VP8X", _vp8x(0x02)), _block(b"ANMF", b"\0")),
])
def test_a_picture_whose_parts_do_not_add_up_is_refused(data):
    with pytest.raises(PictureRefused) as refused:
        look(data)
    assert refused.value.why == "broken"


def _interlaced(width: int, height: int) -> bytes:
    rows = b""
    for x, y, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4),
                         (1, 0, 2, 2), (0, 1, 1, 2)):
        across, down = -(-(width - x) // dx), -(-(height - y) // dy)
        if across > 0 and down > 0:
            rows += (b"\0" + bytes(across * 3)) * down
    return rows


def test_an_interlaced_png_is_counted_by_its_seven_passes():
    assert look(_png(5, 3, interlace=1, rows=_interlaced(5, 3))).width == 5
    with pytest.raises(PictureRefused):
        look(_png(5, 3, interlace=1))


# -- how large it may be ----------------------------------------------------------------


@pytest.mark.parametrize("data", [
    _jpeg(width=12_001), _jpeg(height=12_001), _jpeg(width=8_000, height=8_000),
    _webp(_block(b"VP8L", _vp8l(12_001, 1)))])
def test_a_picture_too_large_to_draw_is_refused(data):
    with pytest.raises(PictureRefused, match="too large") as refused:
        look(data)
    assert refused.value.why == "size"


def test_the_bytes_are_counted_before_anything_is_read(monkeypatch):
    monkeypatch.setattr(pictures, "MAX_BYTES", 40)
    with pytest.raises(PictureRefused, match="This picture is too large."):
        look(_jpeg())
