"""What the user's notes on the documents are lent of a project (ADR-045 I24B): its line, the
scan for private text, what becomes of a note there, and what the two commands of the agent that
sorts them are handed.

Beside ``cli/main.py``, which hands the Library's entry over: only the composition root may import
it. So this gives facts, and the Library has the words.

:class:`LineSorter` fills the notebook's port ``Sorter``, an Adapter (``patterns.rst#gof.adapter``)
over the queue's use case. The rest is functions over a project's folder and names no pattern.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from functools import cache
from pathlib import Path
from typing import Any

from ..core.errors import InvariantError
from ..core.manifest import SORT_NOTES_PROMPT, Manifest
from ..core.privacy import EXEMPTION_MARKER, PrivacyScanner
from ..core.queue import QUEUED

#: The last line of an item that came of a note, with the note's id after it.
MARK = "Oracle note"
#: The most letters of why no item came of a note: the user reads it as one sentence.
WHY_MOST = 300


class LineSorter:
    """Who has a project's notes sorted: the task "Sort your notes" on its line. ``root_of``
    answers a project's folder by its key and ``queue_of`` the queue's use case for a folder."""

    def __init__(self, root_of: Callable[[str], Path], queue_of: Callable[[Path], Any]) -> None:
        self._root_of = root_of
        self._queue_of = queue_of

    def hand(self, project: str) -> str:
        return self._queue(project).sort_notes(SORT_NOTES_PROMPT).id

    def stands(self, project: str, entry: str) -> str | None:
        return next((one.state for one in self._queue(project).list().entries
                     if one.id == entry), None)

    def _queue(self, project: str) -> Any:
        return self._queue_of(self._root_of(project))


def private(root: Path, text: str) -> tuple[str, ...]:
    """The words of ``text`` that must not be kept, as they were typed: what the project's own
    patterns find, and the mark that would let a line pass their scan."""
    found = PrivacyScanner.from_manifest(Manifest.locate(root)).scan_text(
        text.replace(EXEMPTION_MARKER, ""))
    marked = (EXEMPTION_MARKER,) if EXEMPTION_MARKER in text else ()
    return tuple(dict.fromkeys((*marked, *(one.raw for one in found))))


def course(root: Path) -> dict[str, bool] | None:
    """What becomes of a note in the project at ``root``, by its settings: whether it has a
    backlog, whether that goes on its line, whether what is there starts by itself, and whether
    what came from the backlog does. ``None`` where they cannot be read."""
    try:
        manifest = Manifest.locate(root)
    except (InvariantError, OSError):
        return None
    return {"backlog": manifest.get("items.backend") != "none",
            "on_the_line": manifest.get("oracle.chain.mirror") is not False,
            "starts": manifest.get("oracle.chain.queue") == "auto",
            "items_start": manifest.get("oracle.chain.backlog") == "auto"}


def command_ports(book: Any, entry: Any, queue_of: Callable[[Path], Any]) -> dict[str, Any]:
    """What ``invariant oracle notes`` is handed for one registered project, but for what prints
    and what refuses: ``book`` is the user's notes and ``entry`` the project as the index has it.
    They are for one command: the backlog is read once, however many notes are asked about."""
    from ..domains.session import vet_line
    from ..domains.workitem import WorkItemDomain

    root = Path(entry.root)
    manifest = Manifest.locate(root)

    @cache
    def items() -> Sequence[Any]:
        return WorkItemDomain(manifest).list()

    def marked(note: str) -> str | None:
        line = re.compile(rf"^\s*{MARK} {re.escape(note)}\s*$", re.MULTILINE)
        return next((item.id for item in items() if line.search(item.body or "")), None)

    def mine(note: str) -> Any:
        found = book.get(note)
        return found if found is not None and found.project == entry.key else None

    def vetted(why: str) -> str:
        return vet_line(manifest, why, noun="reason", one_line="a reason is one line.",
                        refused="nothing was written", again="say it again", bound=WHY_MOST)

    return {
        "project": {"key": entry.key, "name": entry.name, "root": str(root)},
        "unsorted": lambda: book.unsorted(entry.key), "note": mine, "marked": marked,
        "has_item": lambda item: any(one.id == item for one in items()), "vetted": vetted,
        "became": book.became, "nothing": book.nothing,
        "placed": lambda item: _placed(lambda: queue_of(root), item)}


def _placed(queue: Callable[[], Any], item: str) -> Mapping[str, Any]:
    """Where ``item`` stands on the line once the backlog was mirrored onto it: its entry and how
    many queued ones are before it, or ``why`` it has none. The note is sorted by then, so a line
    that cannot be written is said and raises nothing."""
    try:
        line = queue()
        off = bool(line.mirror().get("off"))
        found = line.list()
    except (InvariantError, OSError, ValueError) as exc:
        return {"entry": None, "before": None,
                "why": f"the line could not be written now: {exc}. The oracle puts it there"}
    held = found.serving(item)
    if held is None:
        return {"entry": None, "before": None,
                "why": "this project's backlog is not put on its line" if off else
                "it was taken off the line, or stands in no state that goes there"}
    before = sum(one.state == QUEUED for one in found.entries[:found.entries.index(held)])
    return {"entry": held.id, "before": before, "why": None}
