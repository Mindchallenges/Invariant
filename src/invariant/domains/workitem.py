"""The work-item domain.

Lifecycle semantics live here, above the storage backend, so switching a
project's backlog format changes where items are written and nothing about
what a status means.

ADR-036 (D2, D4): each write (``new``, ``transition``, ``set_fields``,
``add_residue``, ``clear_residue``) saves and then hands the backend's
``store_paths`` to the injected :class:`RecordCommitter` with ``Backlog:
<verb> <id>``, both under the injected guard, the items lock. A committer's
reason, or its error, is kept on :attr:`WorkItemDomain.notes` and never
fails the write. With nothing injected, the default of every builder but
the CLI's item commands, nothing is committed and no lock is taken. The
guard is one for the whole store, whatever it consists of: a write into a
folder of pages (ADR-047 D7) reads all of them and may change several.
"""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from ..core import blocked, mdconvert, needs, routes
from ..core.errors import GateFailure, TransitionError, UsageError
from ..core.git import resolve_commit
from ..core.items import (
    BODY_MARKDOWN,
    BODY_RST,
    INDEX_PAGE,
    STORES,
    Item,
    NullBackend,
    Written,
    backend_for,
    counted,
    differences,
    names_folder,
    store_at,
)
from ..core.machines import load_item_machine
from ..core.numbers import take
from ..core.routes import Choices
from ..core.rules import Evaluated, RuleContext, evaluate
from . import docs as docs_domain
from . import leftpage
from .recordcommit import NoCommit, RecordCommitter

ITEM_TYPES = ("idea", "bug")

#: The rule an item write is checked by (ADR-018 D8).
LINKED_RULE = "items.decisions_linked"

#: The item's own keys that ``item new --field`` must not set, and where each
#: one is set instead. ``id`` is absent: an explicit id is honoured.
_SET_ELSEWHERE = {
    "status": (
        "a new item starts in its initial state ({initial}), and every later "
        "state is reached with `invariant item transition`, through the gates "
        "that state carries (filed -> reproduced needs its evidence)"
    ),
    "type": "the type is the positional argument",
    "title": "the title is --title",
    "residue": "residue is recorded with `invariant item residue <id> --add`",
    "history": "history is written by `invariant item transition`, never by hand",
}

#: An explicit id: one token a file name and a :need: target can both carry.
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")

#: The item's own keys that ``item set`` must not change, and why
#: (DEC_ADR_023_D1). Every other key is a field it may change.
_NOT_A_FIELD = {
    "id": (
        "an item's id is how other needs and links name it, so it never "
        "changes; file a new item instead"
    ),
    "status": (
        "a status is reached with `invariant item transition`, through the "
        "gates the target state carries"
    ),
    "type": "an item's type fixes its machine and never changes",
    "title": "the title is set by item new and is not a field",
    "residue": "residue is recorded with `invariant item residue <id> --add | --clear`",
    "history": "history is written by the commands that change an item, never by hand",
}

#: A field name every backend can hold: a YAML and JSON key and an rST option.
_FIELD_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")

#: The operations ``item set`` applies, as the CLI spells each one.
_OPERATIONS = {"set": "--field", "add": "--add", "remove": "--remove", "unset": "--unset"}


def _listed(value) -> list[str]:
    """A field's value as the list ``--add`` and ``--remove`` edit: a YAML list
    as it is, any other value split on commas, the form ``affects`` takes."""
    if value is None:
        return []
    parts = value if isinstance(value, list) else str(value).split(",")
    return [str(part).strip() for part in parts if str(part).strip()]


def _relisted(was, values: list[str]):
    """``values`` in the shape the field had: a list stays a list, anything
    else is joined the way ``affects`` is written; empty is no field."""
    if not values:
        return None
    return values if isinstance(was, list) else ", ".join(values)


def _shown(store: Path, root: Path) -> str:
    try:
        return str(store.relative_to(Path(root).resolve()))
    except ValueError:
        return str(store)


def _one_step_between(machine, source: str, target: str) -> str | None:
    """The single state both ``source -> X`` and ``X -> target`` reach, if one.

    Read from the machine rather than named here, so a project's own item
    machine answers for itself. Two candidates are no answer: a ruling records
    one step it vouches for, and choosing between two would be a guess.
    """
    between = [s for s in machine.next_states(source) if machine.can(s, target)]
    return between[0] if len(between) == 1 else None


def _refuse_edge(machine, source: str, target: str, via: str | None) -> None:
    try:
        machine.require_edge(source, target)
    except TransitionError as exc:
        if via is None:
            raise
        raise TransitionError(
            f"{exc}. A ruled route through {via!r} exists: add --ruling "
            f"\"<who, date>\" and --evidence <commit> to record {source} -> "
            f"{via} -> {target} on that ruling"
        ) from None


#: How many read-back differences a refused migration names before the count.
_NAMED = 20

#: How a page of the docs project ends.
_PAGE = Path(INDEX_PAGE).suffix

#: A body format as a sentence names it.
_FORMAT_NAMES = {BODY_MARKDOWN: "Markdown", BODY_RST: "rST"}


@dataclass(frozen=True)
class Unconverted:
    """A construct a converted body left as ``.. invariant-unconverted::``:
    the item, the target store and the line it is written on, and why."""

    id: str
    path: Path
    line: int
    reason: str


@dataclass(frozen=True)
class Migration:
    """What ``item migrate`` moved, or would (ADR-018 D14): the target
    backend and its stores, the ids written to each, and how many items the
    target held already and keeps; with ruling 20, the ids whose bodies were
    converted and each construct left unconverted. ``signposts`` are the source
    pages that lead to the new ones now, ``widened`` the guidelines that watch
    the new place too (ADR-047 D7), and ``notes`` what the converter says and
    what is left for the session to do."""

    backend: str
    path: Path
    closed_path: Path | None
    open: tuple[str, ...]
    closed: tuple[str, ...]
    kept: int
    dry_run: bool
    converted: tuple[str, ...] = ()
    unconverted: tuple[Unconverted, ...] = ()
    notes: tuple[str, ...] = ()
    signposts: tuple[Path, ...] = ()
    widened: tuple[str, ...] = ()


@dataclass(frozen=True)
class _Stage:
    """A target store as it will be: ``real`` is where it goes, ``path`` the
    copy the move is made and read back on (``domain.value-object``)."""

    real: Path
    path: Path

    @classmethod
    def of(cls, real: Path, folder: Path) -> _Stage:
        """A copy of what is at ``real``, a file or a folder, under ``folder``."""
        path = folder / real.name
        folder.mkdir(parents=True, exist_ok=True)
        if real.is_dir():
            shutil.copytree(real, path)
        elif real.is_file():
            shutil.copyfile(real, path)
        return cls(real, path)

    def files(self) -> list[tuple[Path, Path]]:
        """Each file of the store, as staged and where it goes."""
        if self.path.is_dir():
            found = sorted(path for path in self.path.rglob("*") if path.is_file())
            return [(path, self.real / path.relative_to(self.path)) for path in found]
        return [(self.path, self.real)] if self.path.is_file() else []

    def pages(self) -> dict[Path, str]:
        """The text of each page of a store in rST, by where it goes."""
        return {
            real: staged.read_text(encoding="utf-8")
            for staged, real in self.files() if staged.suffix == _PAGE
        }

    def goes_to(self, path: Path) -> Path:
        """Where a staged file goes: the store itself, or a page in it."""
        return self.real / path.relative_to(self.path)

    def publish(self) -> None:
        """Write the store where it goes, each file through a temporary beside
        it and only where it differs. New files come first, so that a move that
        is stopped leaves an item on two pages and never on none."""
        changed = [
            (staged, real) for staged, real in self.files()
            if not real.is_file() or real.read_bytes() != staged.read_bytes()
        ]
        for staged, real in sorted(changed, key=lambda pair: pair[1].exists()):
            _replace(staged, real)


#: What a new closed store's index says besides the list of its pages: its
#: title, since the items there are the ones a project retired.
_CLOSED_ITEMS = "Closed items\n============\n"


def _replace(source: Path, real: Path) -> None:
    real.parent.mkdir(parents=True, exist_ok=True)
    temporary = real.with_name(f".{real.name}.migrating")
    shutil.copyfile(source, temporary)
    os.replace(temporary, real)


def _write_whole(real: Path, text: str) -> None:
    """``real`` with ``text`` and its line ends as they are, through a
    temporary beside it."""
    temporary = real.with_name(f".{real.name}.migrating")
    temporary.write_bytes(text.encode("utf-8"))
    os.replace(temporary, real)


class WorkItemDomain:
    def __init__(
        self,
        manifest,
        committer: RecordCommitter | None = None,
        guard: Callable[[], AbstractContextManager] | None = None,
    ) -> None:
        self.manifest = manifest
        self.backend = backend_for(manifest)
        #: What commits each write's store paths (ADR-036 D2); none by default.
        self.committer = committer or NoCommit()
        #: Held over each save and its commit: the items lock (ADR-036 D4).
        self.guard = guard or nullcontext
        #: Why a write's commit was not made, one line each; the CLI prints them.
        self.notes: list[str] = []
        #: What ``items.decisions_linked`` said of the last write without
        #: refusing it (ADR-018 D8): a warning while the project migrates. The
        #: CLI prints them.
        self.warnings: list[Evaluated] = []

    def _persist(self, write: Callable[[], None], verb: str, item_id: str,
                 tail: str | None = None) -> None:
        """Save through ``write``, then commit the store, both under the guard.

        The message is ``Backlog: <verb> <id>[ <tail>]``. The write is made
        before the commit runs, so a commit that is refused or raises is kept
        on :attr:`notes` and never undoes or fails it (ADR-036 D4).

        The guard is the items lock, one for the store. It has to cover all of
        a folder of pages and not the one page an item is on: a write into it
        reads every page and may begin another (ADR-047 D7), and the commit
        takes whatever changed in the folder.
        """
        message = " ".join(part for part in (f"Backlog: {verb}", item_id, tail) if part)
        with self.guard():
            write()
            try:
                said = self.committer.commit(self.backend.store_paths(), message)
            except Exception as exc:  # noqa: BLE001 - a commit never fails the write
                said = str(exc) or type(exc).__name__
        if said:
            self.notes.append(f"backlog not committed: {said}")

    def _check_links(
        self, item_id: str, *texts: str | None, cwd: Path | None = None, force: bool = False
    ) -> None:
        """Refuse a write naming a design id no recorded build holds (D8).

        ``items.decisions_linked``, asked with the text the write adds; a
        blocking verdict refuses the write before anything is saved, and a
        warning is kept on :attr:`warnings`.
        """
        text = "\n".join(t for t in texts if t)
        self.warnings = []
        if not text:
            return
        ctx = RuleContext(
            manifest=self.manifest,
            cwd=Path(cwd or Path.cwd()),
            extra={"item_text": text, "item_id": item_id},
        )
        verdicts = evaluate([LINKED_RULE], ctx)
        blocking = [v for v in verdicts if v.blocks]
        if blocking and force:
            # `item transition --force --reason`: the reasoned route, recorded
            # on the history row the transition writes.
            self.warnings = blocking
            return
        if blocking:
            raise GateFailure(
                f"{item_id or 'the item'} names a design id no recorded docs build "
                f"holds; nothing was written",
                verdicts=blocking,
            )
        self.warnings = [v for v in verdicts if v.warns]

    def machine(self, item_type: str):
        if item_type not in ITEM_TYPES:
            raise UsageError(
                f"unknown item type {item_type!r}; known types: "
                + ", ".join(ITEM_TYPES)
            )
        return load_item_machine(item_type, self.manifest)

    # -- reads ---------------------------------------------------------

    def list(
        self,
        item_type: str | None = None,
        status: str | None = None,
        open_only: bool = False,
    ) -> list[Item]:
        items = self.backend.load_all()
        if item_type:
            items = [i for i in items if i.type == item_type]
        if status:
            items = [i for i in items if i.status == status]
        if open_only:
            items = self.still_open(items)
        return items

    def still_open(self, items: Sequence[Item]) -> list[Item]:
        """Those of ``items`` that are not over, for who has read all of them already."""
        over = {kind: self.machine(kind).terminal for kind in {i.type for i in items}}
        return [i for i in items if i.status not in over[i.type]]

    def get(self, item_id: str) -> Item:
        item = self.backend.get(item_id)
        if item is None:
            raise UsageError(f"no item {item_id!r}")
        return item

    # -- writes --------------------------------------------------------

    def new(
        self,
        item_type: str,
        title: str,
        fields: dict | None = None,
        body: str = "",
        section: str | None = None,
        after: str | None = None,
    ) -> Item:
        """File a new item in its machine's initial state.

        A field naming one of the item's own keys is honoured or refused,
        never dropped: ``id`` replaces the minted id once it is shown to be
        unspent in every store the backend reads, and the rest are refused,
        each pointing at the surface that does set it (BUG_074 (a)).
        ``section`` and ``after`` are placements; the backend honours or
        refuses them (BUG_074 (b)).
        """
        machine = self.machine(item_type)
        fields = dict(fields or {})
        for key in fields:
            if key in _SET_ELSEWHERE:
                raise UsageError(
                    f"--field {key}=... cannot be set by item new: "
                    + _SET_ELSEWHERE[key].format(initial=machine.initial)
                    + ". Nothing was filed."
                )
        if not title.strip():
            raise UsageError("an item needs a title")
        explicit = fields.pop("id", None)
        self._check_links(
            str(explicit or ""), title, body, *(str(v) for v in fields.values())
        )
        item = Item(
            id=(
                self._unspent(str(explicit))
                if explicit is not None
                else self._minted(item_type, title)
            ),
            type=item_type,
            title=title.strip(),
            status=machine.initial,
            fields=fields,
            body=body,
        )
        self._persist(lambda: self.backend.add(item, section=section, after=after),
                      "new", item.id)
        return item

    def _minted(self, item_type: str, title: str) -> str:
        """An id nobody has: made from the title, or a number from the counter
        every worktree shares (ADR-046 D11), whoever built this domain. The
        number is spent from here on: a filing that fails leaves a gap."""
        own = self.backend.next_id(item_type, title)
        kind = counted(self.manifest, item_type, own)
        return own if kind is None else kind.id(take(self.manifest, kind))

    def _unspent(self, item_id: str) -> str:
        """An explicit id, refused if malformed or already spent anywhere.

        Compared without regard to case: the markdown backend names a file
        after the id, and on a case-insensitive filesystem two ids differing
        only in case are one file — the second save would overwrite the first.
        """
        item_id = item_id.strip()
        if not _ID_RE.match(item_id):
            raise UsageError(
                f"--field id={item_id!r} is not an id: use letters, digits, '_', "
                "'-' and '.', starting with a letter or digit. Nothing was filed."
            )
        for spent, store in self.backend.taken_ids().items():
            if spent.casefold() == item_id.casefold():
                raise UsageError(
                    f"--field id={item_id} clashes with {spent}, already in "
                    f"{_shown(store, self.manifest.root)}; choose another id or "
                    "omit it to have one minted. Nothing was filed."
                )
        return item_id

    def transition(
        self,
        item_id: str,
        target: str,
        reason: str | None = None,
        force: bool = False,
        cwd: Path | None = None,
        ruling: str | None = None,
        evidence: str | None = None,
    ) -> tuple[Item, list[Evaluated]]:
        """Move an item to ``target``, through its machine's gates.

        ``evidence`` is the commit the transition rests on, and ``ruling`` a
        maintainer's ruling resting on it (DEC_ADR_022_D1). The commit may
        come alone; a ruling may not. Whatever is given is recorded on every
        history row this call writes. A ruling buys exactly one thing beyond
        the record, and a commit alone buys nothing: where the machine has
        no direct edge, but one state lies between that both edges reach,
        the call records that state too, on the ruling's authority. That is
        how bug-reproducer's ALREADY-FIXED verdict closes
        a ``filed`` bug: its test is red with the fix reverted, which is a
        reproduction on the pre-fix tree, so ``filed -> reproduced -> fixed``
        is written as one command and `fixed` is still reached only through
        ``reproduced``. Each step is gated as if walked; nothing is written
        unless every step passes, and then in one save.
        """
        item = self.get(item_id)
        machine = self.machine(item.type)
        provenance = self._provenance(ruling, evidence)
        self._check_links(item.id, reason, ruling, cwd=cwd, force=bool(force and reason))

        path = [target]
        structural_override = False
        if item.status != target and not machine.can(item.status, target):
            via = _one_step_between(machine, item.status, target)
            if via and provenance and "ruling" in provenance:
                path = [via, target]
            elif force:
                structural_override = True
            else:
                _refuse_edge(machine, item.status, target, via)

        work = Item.from_dict(item.to_dict())
        verdicts: list[Evaluated] = []
        rows: list[dict] = []
        for step in path:
            step_verdicts = self._gate(machine, work, step, cwd)
            verdicts += step_verdicts
            blocking = [v for v in step_verdicts if v.blocks]
            if blocking and not force:
                raise GateFailure(
                    f"{len(blocking)} gate(s) block {work.status!r} -> {step!r} "
                    f"for {item.id}",
                    verdicts=verdicts,
                )
            overridden = bool(blocking or (structural_override and step == target))
            if force and overridden and not reason:
                raise UsageError(
                    "--force requires --reason: an override that records no "
                    "rationale is indistinguishable from the gate never having run"
                )
            row = {
                "from": work.status,
                "to": step,
                "reason": reason,
                "forced": bool(force and overridden),
            }
            if provenance:
                row.update(provenance)
                if step != target:
                    row["intermediate"] = True
            rows.append(row)
            work.history.append(row)
            work.status = step

        item.history.extend(rows)
        item.status = target
        self._persist(lambda: self.backend.save(item), "transition", item.id, target)
        return item, verdicts

    def _gate(self, machine, item: Item, target: str, cwd: Path | None) -> list[Evaluated]:
        gate_ids = list(machine.state(item.status).exit_gates)
        gate_ids += [g for g in machine.state(target).entry_gates if g not in gate_ids]
        ctx = RuleContext(
            manifest=self.manifest,
            cwd=Path(cwd or Path.cwd()),
            extra={"item": item.to_dict(), "target_status": target},
        )
        return evaluate(gate_ids, ctx)

    def ways_past(
        self, verdicts: Sequence[Evaluated], cwd: Path | None = None,
        moving: tuple[str, str] | None = None,
    ) -> tuple[Choices, ...]:
        """The ways past what refused a write to the backlog (ADR-044 I2). Only a
        move, ``moving`` an item to a status, has a line that pushes it through."""
        step = routes.item_moves_to(*moving) if moving is not None else routes.HELD
        ctx = RuleContext(manifest=self.manifest, cwd=Path(cwd or Path.cwd()))
        return blocked.choices(ctx, verdicts, lambda gate: step)

    def _provenance(self, ruling: str | None, evidence: str | None) -> dict | None:
        """The commit, and the ruling resting on it if any; the commit must resolve.

        A commit stands alone (DEC_ADR_022_D1); a ruling with no commit is an
        assertion nothing can check, so it is refused.
        """
        ruling = (ruling or "").strip()
        evidence = (evidence or "").strip()
        if not ruling and not evidence:
            return None
        if not evidence:
            raise UsageError(
                "--ruling needs --evidence: name the commit the ruling rests on; "
                "a ruling with no commit is an assertion nothing can check"
            )
        sha = resolve_commit(self.manifest.root, evidence)
        if sha is None:
            raise UsageError(
                f"--evidence {evidence!r} names no commit in this repository; "
                "nothing was recorded"
            )
        return {"ruling": ruling, "evidence": sha} if ruling else {"evidence": sha}

    def set_fields(
        self,
        item_id: str,
        changes: list[tuple[str, str, str | None]],
        reason: str | None,
        evidence: str | None = None,
        cwd: Path | None = None,
        today: date | None = None,
    ) -> tuple[Item, list[dict]]:
        """Change an item's fields and record each change in its history.

        ``changes`` are ``(operation, key, value)``: ``set`` replaces the
        value, ``add`` and ``remove`` edit it as a comma-separated list, and
        ``unset`` drops the field (DEC_ADR_023_D1). Every change is checked
        before anything is written, the gates ``item new`` applies included,
        and the store is saved once. Each field that changed gets one row with
        no ``from`` and ``to`` — what it was, what it is now, why and when —
        so nothing that walks the status history reads it as a move
        (DEC_ADR_023_D2). Any state will do, a terminal one included
        (DEC_ADR_023_D3). A command that changes nothing writes nothing.
        """
        reason = (reason or "").strip()
        if not reason:
            raise UsageError(
                "--reason is required: a field change is recorded in the item's "
                "history, and the row exists to say why. Nothing was written."
            )
        if not changes:
            raise UsageError(
                "nothing to change: give --field k=v, --add k=v, --remove k=v or "
                "--unset k"
            )
        item = self.get(item_id)
        planned = self._planned(changes)
        provenance = self._provenance(None, evidence)
        stamp = (today or datetime.now().astimezone().date()).isoformat()

        fields = dict(item.fields)
        rows: list[dict] = []
        for key, (operation, values) in planned.items():
            was = fields.get(key)
            now = self._changed(item.id, key, operation, values, was)
            if now == was:
                continue
            if now is None:
                fields.pop(key, None)
            else:
                fields[key] = now
            row = {
                "field": key,
                "was": was,
                "now": now,
                "reason": reason,
                "date": stamp,
            }
            row.update(provenance or {})
            rows.append(row)
        if not rows:
            return item, rows

        added = [
            v for operation, values in planned.values() if operation in ("set", "add")
            for v in values
        ]
        self._check_links(item.id, reason, *added, cwd=cwd)
        item.fields = fields
        item.history.extend(rows)
        self._persist(lambda: self.backend.save(item), "set", item.id)
        return item, rows

    def _planned(self, changes) -> dict[str, tuple[str, list[str]]]:
        """Each key's one operation and its values, refused before any write.

        A key may take several values from one operation (``--add a=x --add
        a=y``) but not two operations, and ``set`` and ``unset`` once: the
        order between flags is not something a reader of the command line
        can see, so it decides nothing.
        """
        planned: dict[str, tuple[str, list[str]]] = {}
        for operation, key, value in changes:
            if operation not in _OPERATIONS:
                raise UsageError(f"unknown field operation {operation!r}")
            flag = _OPERATIONS[operation]
            key = (key or "").strip()
            if key in _NOT_A_FIELD:
                raise UsageError(
                    f"{flag} {key}: {_NOT_A_FIELD[key]}. Nothing was written."
                )
            if not _FIELD_RE.match(key):
                raise UsageError(
                    f"{flag} {key!r} is not a field name: use letters, digits, '_' "
                    "and '-', starting with a letter or '_'. Nothing was written."
                )
            why = self.backend.field_refusal(key)
            if why:
                raise UsageError(f"{flag} {key}: {why}. Nothing was written.")
            values = self._operands(flag, key, operation, value)
            if key in planned:
                earlier = planned[key][0]
                if earlier != operation or operation in ("set", "unset"):
                    raise UsageError(
                        f"{key} is named by {_OPERATIONS[earlier]} and {flag}; give "
                        "each field one change per command. Nothing was written."
                    )
                planned[key][1].extend(values)
            else:
                planned[key] = (operation, values)
        return planned

    @staticmethod
    def _operands(flag: str, key: str, operation: str, value: str | None) -> list[str]:
        if operation == "unset":
            return []
        value = value or ""
        if re.search(r"[\r\n]", value):
            raise UsageError(
                f"{flag} {key}: a value holding a line break cannot be stored as one "
                "field. Nothing was written."
            )
        if operation == "set":
            if not value.strip():
                raise UsageError(
                    f"{flag} {key}= is empty; --unset {key} drops a field. "
                    "Nothing was written."
                )
            return [value.strip()]
        values = _listed(value)
        if not values:
            raise UsageError(f"{flag} {key}= names no value. Nothing was written.")
        return values

    @staticmethod
    def _changed(item_id: str, key: str, operation: str, values: list[str], was):
        """What ``key`` holds after ``operation``; refused where it names
        something the field does not hold, as ``residue --clear`` is."""
        if operation == "set":
            return values[0]
        if operation == "unset":
            if was is None:
                raise UsageError(
                    f"{item_id} has no field {key!r} to unset. Nothing was written."
                )
            return None
        held = _listed(was)
        if operation == "add":
            return _relisted(was, held + [v for v in dict.fromkeys(values) if v not in held])
        missing = [v for v in values if v not in held]
        if missing:
            raise UsageError(
                f"{item_id}'s {key} does not hold {', '.join(missing)}; it holds "
                f"{', '.join(held) or '(nothing)'}. Nothing was written."
            )
        return _relisted(was, [v for v in held if v not in values])

    def add_residue(self, item_id: str, text: str) -> Item:
        item = self.get(item_id)
        self._check_links(item.id, text)
        if text not in item.residue:
            item.residue.append(text)
        self._persist(lambda: self.backend.save(item), "residue", item.id)
        return item

    def clear_residue(self, item_id: str, text: str) -> Item:
        item = self.get(item_id)
        before = len(item.residue)
        item.residue = [r for r in item.residue if r != text]
        if len(item.residue) == before:
            raise UsageError(
                f"{item_id} has no residue matching {text!r}; current residue: "
                + ("; ".join(item.residue) or "(none)")
            )
        self._persist(lambda: self.backend.save(item), "residue", item.id)
        return item

    # -- migration (ADR-018 D14) ------------------------------------------

    def migrate(
        self,
        to: str,
        path: Path | None,
        closed_path: Path | None = None,
        dry_run: bool = False,
        pandoc: mdconvert.Pandoc | None = None,
        reader: str = mdconvert.READER,
        admit: Callable[[Sequence[Path]], None] | None = None,
    ) -> Migration:
        """Move every item, open and closed, into the ``to`` backend.

        The items are read from the configured store and from its closed
        store (``items.closed_path``) when one is declared. With
        ``closed_path``, an item in a terminal state of its machine goes
        there; otherwise every item goes to ``path``. ``path`` defaults, for
        ``sphinx_needs``, to the docs project's folder of item pages.

        Nothing is written until the whole move has been made on a staged
        copy of the target and read back: every item's type, title, status,
        fields, residue, history and body must read back exactly as they were
        read, or the move is refused, naming each difference, and nothing is
        written. Items the target holds already are kept; one whose id the
        move would bring again is refused. The source store is never written
        but for one case, below, and the manifest is not changed: the switch
        is the migration session's last step.

        A body moves as written when both backends hold the same markup.
        From Markdown to rST it is converted by ``docs migrate``'s converter,
        through the docs environment's pandoc (``pandoc`` stands in for it,
        ``reader`` is pandoc's Markdown reader), and the read-back compares
        the converted body (ADR-018 ruling 20). rST to Markdown has no
        converter: a move that would need one is refused.

        **From a page into a folder of the same docs project** (ADR-047 D7) an
        id would stand twice in one build, so the old page becomes a signpost
        in the same step. Each entry moves with its own lines, and what the
        page says besides goes on the folder's index; where a line of it would
        be on no page any more, the move is refused and the line named. A
        guideline that watches the old page watches the folder too, through
        ``core/guidelines.widen_rule``. ``admit`` is asked with the ruleset's
        path before anything is written (the docs lock, in a store); without
        one, a ruleset kept in a store is not written and what to add is said.
        """
        if to not in STORES:
            raise UsageError(
                f"item migrate moves items to a store; {to!r} is not a backend that "
                f"stores them (one of {', '.join(STORES)})"
            )
        if isinstance(self.backend, NullBackend):
            raise UsageError(
                "the work-item domain is disabled (items.backend is 'none'): there "
                "are no items to migrate"
            )
        path = self._target_path(to, path)
        closed_path = Path(closed_path).resolve() if closed_path is not None else None
        if closed_path is not None and closed_path == path:
            raise UsageError(
                f"--closed-path names the open store ({_shown(path, self.manifest.root)}); "
                "the closed store is another file or folder"
            )
        source = self._source_stores()
        for target in filter(None, (path, closed_path)):
            self._refuse_overlap(target, to, source)
        moved, origin = self._source_items(source)
        with tempfile.TemporaryDirectory(prefix="invariant-migrate-") as tmp:
            stages = [_Stage.of(path, Path(tmp) / "open")]
            if closed_path is not None:
                stages.append(_Stage.of(closed_path, Path(tmp) / "closed"))
            stores = [store_at(self.manifest, to, stage.path) for stage in stages]
            held = {i.id for store in stores for i in store.load_all()}
            clash = sorted(i.id for i in moved if i.id in held)
            if clash:
                raise UsageError(
                    f"{', '.join(clash)}: already in the target; an id is never "
                    "spent twice. Nothing was written."
                )
            moved, converted, notes = self._bodies(moved, origin, STORES[to], pandoc, reader)
            opened, closed = [], []
            for item in moved:
                into = closed if closed_path is not None and self._closed(item) else opened
                into.append(item)
            if not closed:  # a closed store no item goes to is not begun
                stages, stores = stages[:1], stores[:1]
            groups = zip(stores, (opened, closed), self._written(source, to, len(stores)),
                         strict=False)
            for store, group, written in groups:
                self._fill(store, group, written, to)
            self._read_back(to, stores, moved)
            unconverted = self._unconverted(converted, stages)
            left = self._left(to, source, stages, stores)
            widened = leftpage.widen(self.manifest, left, admitted=admit is not None)
            if not dry_run:
                if admit is not None and widened.path is not None:
                    admit([widened.path])
                for stage in stages:
                    stage.publish()
                for signpost in left:
                    _write_whole(signpost.page, signpost.text)
                if widened.path is not None:
                    _write_whole(widened.path, widened.text)
        return Migration(
            backend=to,
            path=path,
            closed_path=closed_path,
            open=tuple(item.id for item in opened),
            closed=tuple(item.id for item in closed),
            kept=len(held),
            dry_run=dry_run,
            converted=converted,
            unconverted=unconverted,
            notes=(*notes, *widened.notes, *leftpage.owed(self.manifest, left)),
            signposts=tuple(signpost.page for signpost in left),
            widened=widened.rules,
        )

    def _refuse_overlap(self, target: Path, to: str, source: Sequence) -> None:
        """Refuse a target the source store would read as its own, or one that
        would read the source's page as its own. Files of another markup in the
        same folder are in nobody's way."""
        root = self.manifest.root
        for store in source:
            held = Path(store.path).resolve()
            alike = type(store).body_format == STORES[to].body_format
            if target == held and (alike or not held.is_dir()):
                raise UsageError(
                    f"{_shown(target, root)} is a source store of "
                    "this migration; migrate into another path"
                )
            page, folder = (target, held) if held.is_dir() else (held, target)
            if alike and page.parent == folder and not names_folder(page):
                raise UsageError(
                    f"{_shown(page, root)} lies in {_shown(folder, root)}, whose every page "
                    "is read as items; migrate into another path"
                )

    def _written(self, source: Sequence, to: str, targets: int) -> list[Written]:
        """What each target takes along where both hold the same markup: every
        item's own lines, and what the source pages say besides. That of the
        closed page goes with the closed items."""
        if type(self.backend).body_format != STORES[to].body_format:
            pages = [Written() for _store in source]
        else:
            pages = [store.written() for store in source]
        lines = {item_id: text for page in pages for item_id, text in page.items.items()}
        beside = [page.beside for page in pages]
        if targets == 1:
            return [Written(lines, "".join(beside))]
        return [Written(lines, beside[0]), Written(lines, "".join(beside[1:]) or _CLOSED_ITEMS)]

    @staticmethod
    def _fill(store, items: Sequence[Item], written: Written, to: str) -> None:
        if not items:
            return
        try:
            store.add_all([Item.from_dict(item.to_dict()) for item in items], written)
        except UsageError as exc:
            end = "" if str(exc).endswith("Nothing was written.") else " Nothing was written."
            raise UsageError(f"{to} cannot store an item: {exc}{end}") from exc

    def _left(
        self, to: str, source: Sequence, stages: Sequence[_Stage], stores: Sequence
    ) -> tuple[leftpage.Left, ...]:
        """What the source pages become that the items leave for a folder of
        the same docs project, where no id may stand twice (ADR-047 D7): the
        open page leads to the open store, the closed one to the closed."""
        srcdir = needs.srcdir_of(self.manifest)
        if (
            srcdir is None
            or STORES[to].body_format != BODY_RST
            or not names_folder(stages[0].path)
            or not stages[0].real.is_relative_to(srcdir)
        ):
            return ()
        homes = [stage.real for stage in stages if stage.real.is_relative_to(srcdir)]
        pages = [Path(store.path).resolve() for store in source]
        now = leftpage.Now(
            homes=tuple(stage.real for stage in stages),
            where={
                item_id: stage.goes_to(page)
                for stage, store in zip(stages, stores, strict=True)
                for item_id, page in store.taken_ids().items()
            },
            pages={real: text for stage in stages for real, text in stage.pages().items()},
        )
        return leftpage.leave(
            {
                page: homes[min(number, len(homes) - 1)] for number, page in enumerate(pages)
                if page.is_file() and page.is_relative_to(srcdir)
            },
            now,
            srcdir,
        )

    def _bodies(
        self, moved: list[Item], origin: dict[str, Path], cls, pandoc, reader
    ) -> tuple[list[Item], tuple[str, ...], tuple[str, ...]]:
        """The items as the target holds them: each body as written when the
        two backends' markup agrees, converted Markdown to rST when it does
        not (ruling 20), and the move refused when it would need rST to
        Markdown. An empty body is never converted."""
        source_format = type(self.backend).body_format
        bodied = [item for item in moved if item.body.strip()]
        if source_format == cls.body_format or not bodied:
            return moved, (), ()
        if (source_format, cls.body_format) != (BODY_MARKDOWN, BODY_RST):
            named = ", ".join(item.id for item in bodied[:_NAMED])
            more = len(bodied) - min(len(bodied), _NAMED)
            raise UsageError(
                f"the source holds bodies as {_FORMAT_NAMES[source_format]} and the "
                f"target as {_FORMAT_NAMES[cls.body_format]}; item migrate converts "
                f"Markdown to rST only (ADR-018 ruling 20), and {len(bodied)} item(s) "
                f"carry a body: {named}"
                + (f" and {more} more" if more else "")
                + ". Nothing was written."
            )
        files = {
            (store / f"{item.id}.md").resolve(): item.id
            for item in moved
            if (store := origin[item.id]).is_dir()
        }
        convert = docs_domain.item_body_converter(
            self.manifest, items=files, pandoc=pandoc, reader=reader
        )
        out: list[Item] = []
        converted: list[str] = []
        notes: list[str] = []
        for item in moved:
            if not item.body.strip():
                out.append(item)
                continue
            store = origin[item.id]
            done = convert(item.body, store if store.is_dir() else store.parent)
            moved_item = Item.from_dict(item.to_dict())
            moved_item.body = done.text.strip("\n")
            out.append(moved_item)
            converted.append(item.id)
            notes += [f"{item.id}: {note}" for note in done.notes]
        return out, tuple(converted), tuple(notes)

    @staticmethod
    def _unconverted(converted, stages: Sequence[_Stage]) -> tuple[Unconverted, ...]:
        """Each construct the converted bodies left unconverted, by the page
        and line it is written on in the target store."""
        if not converted:
            return ()
        ids = set(converted)
        return tuple(
            Unconverted(item_id, real, line, reason)
            for stage in stages
            for staged, real in stage.files()
            if staged.suffix == _PAGE
            for item_id, line, reason in docs_domain.unconverted_in(
                staged.read_text(encoding="utf-8")
            )
            if item_id in ids
        )

    def _target_path(self, to: str, path: Path | None) -> Path:
        if path is not None:
            return Path(path).resolve()
        srcdir = needs.srcdir_of(self.manifest) if to == "sphinx_needs" else None
        if srcdir is None:
            raise UsageError(
                f"name the {to} store to migrate into with --path"
                + (
                    " (with no docs project there is no folder of item pages to default to)"
                    if to == "sphinx_needs"
                    else ""
                )
            )
        return (srcdir / needs.ITEMS_FOLDER).resolve()

    def _source_stores(self) -> list:
        stores = [self.backend]
        closed = self.manifest.get("items.closed_path")
        if closed:
            name = self.manifest.get("items.backend", "markdown")
            path = (self.manifest.root / closed).resolve()
            stores.append(store_at(self.manifest, name, path))
        return stores

    def _source_items(self, stores: list) -> tuple[list[Item], dict[str, Path]]:
        """Every item of the source stores, and the store each is read from."""
        items: list[Item] = []
        seen: dict[str, Path] = {}
        for store in stores:
            if store is not stores[0] and not Path(store.path).exists():
                raise UsageError(
                    f"items.closed_path names {_shown(store.path, self.manifest.root)}, "
                    "which does not exist; its items cannot be read, so none is migrated"
                )
            for item in store.load_all():
                if item.id in seen:
                    raise UsageError(
                        f"{item.id} is in both {_shown(seen[item.id], self.manifest.root)} "
                        f"and {_shown(store.path, self.manifest.root)}; settle which one "
                        "holds it before migrating"
                    )
                seen[item.id] = Path(store.path).resolve()
                items.append(item)
        return items, seen

    def _closed(self, item: Item) -> bool:
        return item.status in self.machine(item.type).terminal

    def _read_back(self, to: str, stores: Sequence, moved: Sequence[Item]) -> None:
        back: dict[str, Item] = {}
        for store in stores:
            for item in store_at(self.manifest, to, store.path).load_all():
                back[item.id] = item
        problems = []
        for item in moved:
            named = differences(item, back.get(item.id))
            if named:
                problems.append(f"{item.id}: {', '.join(named)}")
        if problems:
            shown = problems[:_NAMED]
            more = len(problems) - len(shown)
            raise UsageError(
                f"{len(problems)} item(s) would read back differently from {to}, so "
                "nothing was written:\n"
                + "\n".join(f"  {line}" for line in shown)
                + (f"\n  ... and {more} more" if more else "")
            )

    def open_table(self) -> str:
        """A compact table of everything still open, for a report footer."""
        items = self.list(open_only=True)
        if not items:
            return "No open items."
        width = max(len(i.id) for i in items)
        lines = []
        for item in sorted(items, key=lambda i: (i.type, i.id)):
            owed = f"  (+{len(item.residue)} owed)" if item.residue else ""
            lines.append(f"  {item.id:<{width}}  {item.status:<16}  {item.title}{owed}")
        return "\n".join(lines)
