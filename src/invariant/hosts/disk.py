"""What the file system says: how much is free, and what some folders measure (ADR-051 D8, D10).

An Adapter (``patterns.rst#gof.adapter``) over the system's own calls. It judges
nothing, and it deletes, writes and marks nothing.
"""

from __future__ import annotations

import os
import shutil
import stat
import time
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

from ..core.space import Size

#: What a file's ``st_blocks`` counts in, whatever the file system's own blocks are.
_BLOCK = 512


class HomeDisk:
    """The volume the user's home folder lies on, and folders anywhere."""

    def __init__(self, home: Path | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._home = home
        self._clock = clock

    def free(self) -> int | None:
        """What a program of the user can still write there, in bytes: one question to the system.
        ``None`` where it does not answer."""
        try:
            return shutil.disk_usage(self._home or Path.home()).free
        except (OSError, RuntimeError):
            return None

    def measured(self, folders: Iterable[Path], seconds: float) -> Size:
        """What the files in ``folders`` take up, as far as ``seconds`` last: a file with two names
        once, a link as a link, and nothing that lies on another volume than its folder."""
        until, total, whole = self._clock() + seconds, 0, True
        seen: set[tuple[int, int]] = set()
        for entry in _entries(folders, lambda: self._clock() >= until):
            if entry is None:
                whole = False
                continue
            if entry.st_nlink > 1 and not stat.S_ISDIR(entry.st_mode):
                if (entry.st_dev, entry.st_ino) in seen:
                    continue
                seen.add((entry.st_dev, entry.st_ino))
            total += entry.st_blocks * _BLOCK
        return Size(total, whole)


def _entries(folders: Iterable[Path], over: Callable[[], bool]) -> Iterator[os.stat_result | None]:
    """What lies in ``folders``, all the way down; ``None`` for each that cannot be read, and once, at
    the end, where the time is ``over`` first. That is asked before every folder and every entry,
    since what is not counted takes its time too."""
    waiting: list[tuple[str, int | None]] = [(str(folder), None) for folder in folders]
    while waiting:
        if over():
            yield None
            return
        folder, volume = waiting.pop()
        try:
            if volume is None:
                volume = os.lstat(folder).st_dev
            with os.scandir(folder) as inside:
                for entry in inside:
                    if over():
                        yield None
                        return
                    try:
                        found = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    except OSError:
                        yield None
                        continue
                    if found.st_dev != volume:
                        continue
                    yield found
                    if stat.S_ISDIR(found.st_mode):
                        waiting.append((entry.path, volume))
        except FileNotFoundError:
            continue
        except OSError:
            yield None
