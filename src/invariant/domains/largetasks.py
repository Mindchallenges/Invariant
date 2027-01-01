"""A conversation whose temporary folder is large is told to tidy up (ADR-051 D8, D10, I1).

A look measures the folders of every open conversation and keeps those over the
limit; the conversation is owed one sentence, which its next step brings it, and
another each time the folder has grown by the limit again. Nothing here deletes,
moves or opens a file of theirs.

What is kept is one small file in invariant's own folder, a Repository
(``patterns.rst#enterprise.repository``)::

    storage/open-folders.json
    {"version": 1, "limit": 10,
     "conversations": {"<id>": {"bytes": 12000000000, "whole": true, "told": 1}}}

It holds ids and numbers, no path and no name. It is derived: without it a
conversation is told again after the next look.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Protocol

from ..core import space
from ..core.errors import InvariantError, LockTimeout
from ..core.space import Size
from ..core.store import JsonStore

FILE = "storage/open-folders.json"
VERSION = 1
#: What a look holds while it goes, so that there is one at a time.
_LOOKING = "storage/looking"
#: The longest a look takes: at one conversation's folders, finding them included, and in all, in
#: seconds.
ONE_SECONDS = 5.0
ALL_SECONDS = 300.0


@dataclass(frozen=True)
class Own:
    """The temporary folders of a conversation that were found, and whether these are all of them
    (``patterns.rst#domain.value-object``)."""

    folders: tuple[Path, ...]
    whole: bool = True


class OpenFolders(Protocol):
    """Which conversations are open, and the temporary folders of one, as far as ``seconds`` last."""

    def open_conversations(self) -> Iterable[str]: ...

    def folders_of(self, conversation: str, seconds: float) -> Own: ...


class Scales(Protocol):
    """What the files in some folders take up, as far as ``seconds`` last."""

    def measured(self, folders: Iterable[Path], seconds: float) -> Size: ...


class LargeTasks:
    """The look, what was found, and what each conversation is still to be told."""

    def __init__(self, home: Path) -> None:
        self._home = Path(home)
        self._store = JsonStore(self._home, mode=0o600)

    def look(self, folders: OpenFolders, scales: Scales, limit: int,
             clock: Callable[[], float] = time.monotonic) -> None:
        """Measure the folders of every open conversation, and keep those over ``limit``, in GB. One
        look at a time, whoever began the other: beside one that goes this does nothing."""
        with suppress(LockTimeout), self._store.lock(_LOOKING, timeout=0):
            self._look(folders, scales, limit, clock)

    def _look(self, folders: OpenFolders, scales: Scales, limit: int,
              clock: Callable[[], float]) -> None:
        until, found, unseen = clock() + ALL_SECONDS, {}, set()
        for conversation in folders.open_conversations():
            began = clock()
            most = min(ONE_SECONDS, until - began)
            if most <= 0:
                unseen.add(conversation)
                continue
            own = folders.folders_of(conversation, most)
            size = scales.measured(own.folders, max(0.0, most - (clock() - began)))
            size = replace(size, whole=size.whole and own.whole)
            if size.whole or size.bytes:
                found[conversation] = size
            else:
                unseen.add(conversation)
        (self._home / FILE).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self._store.lock(FILE):
            before = self._kept()["conversations"]
            kept = {name: before[name] for name in unseen if name in before}
            for name, size in found.items():
                over = space.steps_over(size.bytes, limit)
                if over:
                    told = min(int(before.get(name, {}).get("told") or 0), over)
                    kept[name] = {"bytes": size.bytes, "whole": size.whole, "told": told}
            self._store.write(FILE, {"version": VERSION, "limit": limit, "conversations": kept})

    def news(self, conversation: str | None) -> list[str]:
        """What ``conversation`` is to be told now, once: nothing for nearly every step it takes."""
        if not conversation or self._owed(self._kept(), conversation) is None:
            return []
        with self._store.lock(FILE):
            document = self._kept()
            owed = self._owed(document, conversation)
            if owed is None:
                return []
            size, over = owed
            document["conversations"][conversation]["told"] = over
            self._store.write(FILE, document)
        return [space.to_tidy_up(size)]

    @staticmethod
    def _owed(document: Mapping[str, Any], conversation: str) -> tuple[Size, int] | None:
        one = document["conversations"].get(conversation)
        if one is None:
            return None
        size = Size(int(one["bytes"]), bool(one.get("whole")))
        over = space.steps_over(size.bytes, document["limit"])
        return (size, over) if over > int(one.get("told") or 0) else None

    def _kept(self) -> dict[str, Any]:
        """What the last look found; nothing where there is none, or none that can be used."""
        nothing: dict[str, Any] = {"version": VERSION, "limit": 1, "conversations": {}}
        try:
            document = self._store.read(FILE)
        except InvariantError:
            return nothing
        if (not isinstance(document, dict) or document.get("version") != VERSION
                or not isinstance(document.get("limit"), int) or document["limit"] < 1
                or not isinstance(document.get("conversations"), dict)):
            return nothing
        document["conversations"] = {
            name: one for name, one in document["conversations"].items()
            if isinstance(one, dict) and isinstance(one.get("bytes"), int)}
        return document
