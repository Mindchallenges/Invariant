"""``invariant oracle notes``' handlers (ADR-045 I24B): which of the user's notes are not sorted,
and what came of one.

The composition root injects everything they work on (:class:`Ports`,
``patterns.rst#enterprise.dependency-injection``), so this module imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Ports:
    """What the composition root hands the two commands (``patterns.rst#domain.value-object``).

    ``project`` is its key, name and root. ``unsorted`` gives its notes that are not sorted, oldest
    first, and ``note`` one of its notes by its id, or ``None``. ``marked`` is the item that has a
    note's mark, ``has_item`` whether the backlog has an item, and ``vetted`` a reason as it may be
    kept, or a refusal. ``became(note, item, covered)`` and ``nothing(note, why)`` write what came
    of one. ``placed`` puts an item on the line and says where: ``{"entry", "before", "why"}``.
    ``emit`` prints the answer; ``refuse`` is what a wrong call is refused with.
    """

    project: Mapping[str, Any]
    unsorted: Callable[[], Sequence[Any]]
    note: Callable[[str], Any | None]
    marked: Callable[[str], str | None]
    has_item: Callable[[str], bool]
    vetted: Callable[[str], str]
    became: Callable[[str, str, bool], None]
    nothing: Callable[[str, str], None]
    placed: Callable[[str], Mapping[str, Any]]
    emit: Callable[[Any, dict[str, Any], str], int]
    refuse: Callable[[str], Exception]


def notes_command(args: Any, ports: Ports) -> int:
    """Run the one verb the options name."""
    return _list(args, ports) if args.notes_action == "list" else _sorted(args, ports)


# -- which are not sorted -----------------------------------------------------------------------


def _list(args: Any, ports: Ports) -> int:
    notes = [{"id": note.id, "words": note.words, "quote": note.quote, "heading": note.heading,
              "page": note.page, "need": note.need, "place": note.place,
              "found": ports.marked(note.id)} for note in ports.unsorted()]
    name = ports.project["name"]
    head = (f"No note of {name} is left to sort." if not notes else
            f"{len(notes)} {'note' if len(notes) == 1 else 'notes'} of {name} to sort, "
            f"the oldest first:")
    return ports.emit(args, {"project": dict(ports.project), "notes": notes},
                      "\n".join([head, *(line for note in notes for line in _lines(note))]))


def _lines(note: Mapping[str, Any]) -> list[str]:
    where = [note["page"], *(f"{name} {note[name]}" for name in ("need", "place") if note[name])]
    return ["", f"{note['id']}  {note['heading']} ({', '.join(where)})",
            *([f"  about: {note['quote']}"] if note["quote"] else []),
            *(f"  | {line}" for line in note["words"].splitlines()),
            *([f"  filed already as {note['found']}: say so with --item {note['found']}"]
              if note["found"] else [])]


# -- what came of one ---------------------------------------------------------------------------


def _sorted(args: Any, ports: Ports) -> int:
    """Everything that is refused is refused before anything is written."""
    note, name = ports.note(args.note), ports.project["name"]
    if note is None:
        raise ports.refuse(
            f"{name} has no note {args.note}; nothing was written. One that was taken back needs no "
            f"answer: 'invariant oracle notes list' says what is left")
    covered = args.covered_by is not None
    item = args.covered_by if covered else args.item
    why = ports.vetted(args.nothing) if item is None else None
    if note.sorted:
        if (note.item, note.covered, note.nothing) != (item, covered, why):
            raise ports.refuse(f"note {note.id} has its answer already: {_answer(note)}; nothing "
                               f"was written")
    elif item is None:
        ports.nothing(note.id, why)
    elif not ports.has_item(item):
        raise ports.refuse(f"{name} has no item {item!r} in its backlog; nothing was written. File "
                           f"it first, or name the one that is there")
    else:
        ports.became(note.id, item, covered)
    placed = None if item is None else dict(ports.placed(item))
    return ports.emit(args, {"note": note.id, "item": item, "covered": covered, "nothing": why,
                             "placed": placed}, _said(note.id, item, covered, why, placed))


def _answer(note: Any) -> str:
    if note.item is None:
        return f"no item came of it, {note.nothing!r}"
    return f"{note.item} covers it" if note.covered else f"{note.item} came of it"


def _said(note: str, item: str | None, covered: bool, why: str | None,
          placed: Mapping[str, Any] | None) -> str:
    if placed is None:
        return f"{note}: no item came of it. {why}"
    came = f"{note}: {item} {'covers it' if covered else 'came of it'}."
    if placed["entry"] is None:
        return f"{came} It is not on the line: {placed['why']}"
    return f"{came} {placed['entry']}, {placed['before']} before it"
