"""Parts as somebody declares them: vetted, checked and looked up (ADR-046 D2).

``core/parts`` says what a part is and compares two. Here it is taken from whoever says
it, a person or a session: split at commas, vetted as a queue brief is, kept in its one
spelling, and looked up on the disk, which ``core/parts`` never reads. A path that is not
there is said and kept, since the work may make it. Nothing here writes the queue.
"""

from __future__ import annotations

import glob
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import UsageError
from ..core.parts import THING, Common, check, covers, names_a_place, overlap
from .session import HANDOFF_NOTE_MAX, vet_line

_NOT_WRITTEN = ("Nothing was written. Work of which nobody can say what it changes, or that "
                "changes everything, takes --unknown --why instead")


@dataclass(frozen=True)
class Declared:
    """The parts to keep, and what is said of them: a value."""

    parts: list[str]
    told: list[str]


def declared(manifest, written: Sequence[str], common: Common) -> Declared:
    """``written`` as the parts an entry keeps, each once, or a refusal.

    A path that goes through a link in this checkout is kept together with the place it
    leads to: the file has two names, and another task may use the other one.
    """
    root = Path(manifest.root)
    kept: list[str] = []
    for text in (token for spec in written for token in str(spec).split(",")):
        text = _vetted(manifest, text, "part")
        try:
            part = check(text)
            leads_to = _through_a_link(root, part)
        except UsageError as exc:
            raise UsageError(f"{exc}. {_NOT_WRITTEN}") from exc
        kept += [name for name in (part, leads_to) if name is not None and name not in kept]
    return Declared(kept, [line for part in kept for line in _said(root, part, common)])


def vet_reason(manifest, why: str) -> str:
    """The reason nobody can say an entry's parts, vetted as a brief is."""
    return _vetted(manifest, why, "reason")


def _vetted(manifest, text: str, what: str) -> str:
    return vet_line(
        manifest, text, noun=f"queue {what}",
        one_line=f"a queue {what} is one line. Nothing was written.",
        refused="nothing was written", again="say it again", bound=HANDOFF_NOTE_MAX,
    )


def _through_a_link(root: Path, part: str) -> str | None:
    """The place in the project ``part`` really names, where a link on its way there
    gives it another; ``None`` where there is none, or it leads out of the project."""
    if part.startswith(THING):
        return None
    folder, rest = part, ""
    if not names_a_place(part):
        plain = part[:min(part.find(sign) for sign in "*?[" if sign in part)]
        folder = plain[:plain.rfind("/") + 1]
        rest = part[len(folder):]
    try:
        real = (root / folder).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None
    found = check(f"{real}/{rest}" if folder.endswith("/") or rest else real)
    return None if covers(part, found) else found


def _said(root: Path, part: str, common: Common) -> list[str]:
    if part.startswith(THING):
        return []
    lines = []
    if not os.path.lexists(root / part) and next(glob.iglob(
            part, root_dir=root, recursive=True, include_hidden=True), None) is None:
        lines.append(f"{part} is not there yet")
    if not overlap([part], [part], common):
        lines.append(f"{part} lies in a common file or folder, so it keeps nobody waiting")
    return lines
