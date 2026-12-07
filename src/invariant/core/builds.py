"""The per-change build: what arms it, its record, and the record's reading.

ADR-041 D1 (:need:`DEC_ADR_041_I1`). A declared ecosystem's build is armed
only where the project's configuration sets its command: an adapter's default
names a tool, not a choice the project made, so it arms nothing. The domain
runs each armed build and appends :func:`build_record`'s entry to the
pipeline's ``build_runs``; ``build.passes`` reads them back through
:func:`build_answer`. One module owns the shape, so the writer and the reader
cannot disagree about it.

What arms a command is asked by its name, so the lint (ADR-041 D5,
``core/lints``) is armed by the same reading and its runs are read over the
tree in hand by the same test (:func:`over_tree`).

Nothing here runs a command, reads git or touches the pipeline record.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

#: The evidence key the build runs are appended to.
BUILD_RUNS = "build_runs"

#: The command that records a build; every missing answer names it.
BUILD_FIX = "invariant pipeline build"


@dataclass(frozen=True)
class Arming:
    """One declared ecosystem's command, and whether it arms its gate.

    A value object (``patterns.rst#domain.value-object``): ``key`` is where
    the command lives (the flat key for the primary, ``commands.<eco>.<name>``
    for a further ecosystem), ``command`` its unresolved template or ``None``,
    ``source`` its provenance label, and ``armed`` whether a configuration
    level set a non-empty one.
    """

    ecosystem: str
    key: str
    command: str | None
    source: str
    armed: bool


@dataclass(frozen=True)
class BuildAnswer:
    """What the build runs say about one ecosystem over the tree in hand:
    ``pass``, ``fail`` or ``missing``, with the note that says why. A value
    object (``patterns.rst#domain.value-object``)."""

    outcome: str
    note: str


def arming(manifest: Any, name: str) -> list[Arming]:
    """Each declared ecosystem's ``name`` command and whether it is armed,
    the primary first (``Manifest.declared_ecosystems``).

    Asked by command name, so a further command gated the same way (the lint
    gate, ADR-041 D5) arms by the same reading.
    """
    rows = []
    for ecosystem in manifest.declared_ecosystems:
        key = manifest.command_key(name, ecosystem)
        command = manifest.command_template(name, ecosystem)
        rows.append(Arming(
            ecosystem=ecosystem,
            key=key,
            command=command,
            source=manifest.source_of(key),
            armed=command is not None and manifest.set_by_configuration(key),
        ))
    return rows


def armed(manifest: Any, name: str) -> list[str]:
    """The declared ecosystems whose ``name`` command is armed, in order."""
    return [row.ecosystem for row in arming(manifest, name) if row.armed]


def unarmed_reason(rows: Sequence[Arming], name: str = "build") -> str:
    """Why no ``name`` command is armed, naming each ecosystem's command and
    its source."""
    parts = []
    for row in rows:
        if row.command is None:
            parts.append(f"{row.ecosystem}: {row.key} unset")
        else:
            parts.append(f"{row.ecosystem}: {row.key} is {row.command} from {row.source}")
    return (
        f"no {name} is armed (" + "; ".join(parts) + "): only a command set at the "
        "repository, store or user level arms one, never an adapter default"
    )


def build_record(
    ecosystem: str,
    command: str,
    *,
    exit_code: int | None,
    timed_out: bool,
    hazards: Iterable[str],
    note: str,
    tree: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """One ``build_runs`` entry (ADR-041 D1). ``passed`` is the exit status,
    0, within the bound; a run with no exit status (stopped at the bound, or
    never started) did not pass."""
    return {
        "ecosystem": ecosystem,
        "command": command,
        "passed": exit_code == 0 and not timed_out,
        "exit_code": exit_code,
        "timed_out": bool(timed_out),
        "hazards": list(hazards),
        "note": note,
        "tree": dict(tree) if tree else None,
    }


def build_answer(
    runs: Iterable[Any], ecosystem: str, signature: tuple[str, str] | None
) -> BuildAnswer:
    """The latest build of ``ecosystem`` over the tree in hand decides.

    ``signature`` is the tree's ``(commit, digest)`` (``git.tree_signature``),
    ``None`` when git could not say. A run is over this tree when the tree
    held still during it and its signature is this one, as a fitness run is
    read (ADR-032 D3). Passed with no hazard is ``pass``; red, timed out or
    carrying a hazard is ``fail``; no such run is ``missing``.
    """
    mine = [
        run for run in runs
        if isinstance(run, Mapping) and run.get("ecosystem") == ecosystem
    ]
    if signature is None:
        return BuildAnswer(
            "missing",
            f"git cannot say which tree is in hand, so no build of {ecosystem} can be "
            f"matched to it",
        )
    over = [run for run in mine if over_tree(run, signature)]
    if not over:
        if mine:
            return BuildAnswer(
                "missing",
                f"{len(mine)} build(s) of {ecosystem} are recorded, none over the tree in "
                f"hand: an edit or a commit came after them",
            )
        return BuildAnswer("missing", f"no build of {ecosystem} is recorded")
    run = over[-1]
    note = str(run.get("note") or "")
    if run.get("timed_out"):
        return BuildAnswer("fail", _joined(f"{ecosystem}'s build timed out", note))
    if not run.get("passed"):
        return BuildAnswer(
            "fail", _joined(f"{ecosystem}'s build failed (exit {run.get('exit_code')})", note)
        )
    hazards = [str(h) for h in run.get("hazards") or ()]
    if hazards:
        return BuildAnswer(
            "fail",
            f"{ecosystem}'s build passed with hazard(s) {', '.join(hazards)}, so the pass "
            f"is not trusted",
        )
    return BuildAnswer("pass", f"{ecosystem}'s build passed: {run.get('command')}")


def over_tree(run: Mapping[str, Any], signature: tuple[str, str]) -> bool:
    """Whether a recorded run is over the tree in hand: its tree held still
    during it and its signature is ``signature``, ``(commit, digest)``. Read
    for a build here and for a lint by ``core/lints`` (ADR-041 D5)."""
    tree = run.get("tree")
    if not isinstance(tree, Mapping):
        return False
    before = (tree.get("commit"), tree.get("before"))
    after = (tree.get("commit_after"), tree.get("after"))
    return before == after == tuple(signature)


def _joined(head: str, note: str) -> str:
    return f"{head}: {note}" if note else head
