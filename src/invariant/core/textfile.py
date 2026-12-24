"""A file read and written as it is, line ends and all (ADR-045 I17, BUG_148).

``Path.read_text`` turns every CRLF into LF before anybody sees it, so a file
edited in place through it comes back changed on every line. A configuration is
read and written here instead, by whoever changes one key of it.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

_PRIVATE = 0o600


def read_exact(path: Path) -> str | None:
    """The file's text, its line ends as they are; ``None`` where there is none."""
    try:
        return Path(path).read_bytes().decode("utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return None


def write_exact(path: Path, text: str, *, private: bool = False) -> None:
    """Put ``text`` in the place of the file, whole or not at all.

    Who may read it stays as it was; a new one is the owner's alone where it is
    ``private``. A link is followed: the file it leads to is written.
    """
    path = Path(path)
    path = path.resolve() if path.is_symlink() else path
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        mode = stat.S_IMODE(path.stat().st_mode)
    except FileNotFoundError:
        mode = _PRIVATE if private else 0o666 & ~_umask()
    beside = path.with_name(f".{path.name}.tmp")
    try:
        beside.write_bytes(b"")
        beside.chmod(mode)
        beside.write_bytes(text.encode("utf-8"))
        os.replace(beside, path)
    except BaseException:
        beside.unlink(missing_ok=True)
        raise


def _umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask
