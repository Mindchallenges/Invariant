"""The guidelines domain: the effects the ruleset has on the tree (ADR-012 D12).

Not an FSM, like ``stats`` and ``sweep``: there is no lifecycle to advance.
It owns two effects. Rendering: the human checklist (A2 increment 3), the
managed ``guidelines/index`` block in each instruction file (increment 4), and
in a sphinx-needs docs project the rules as needs, ``<srcdir>/rules.rst``
(ADR-018 D12), where the checklist itself moves beside it under the mandate,
and the pattern catalogue (ADR-032 D5). A page over ``docs.pages.max_lines``
is written as an index and a page per section in a folder of its name
(ADR-047 D8), and a part no section is on any more is removed, unless
somebody edited it: then it is kept and named.
And the ratchet baseline (A3 increment 5, D6): ``baseline`` records or
prunes the file ``guidelines.baseline`` names, writing what
``core.rules.plan_baseline`` decided, the same shape as render.
``core/guidelines`` decides what the text is. Where it goes, whether it may be
written there and what state it is in now is the render plan,
``core.rules.plan_render``: ``guidelines.generated_current`` asks the same
plan, so the drift gate and ``render --dry-run`` cannot disagree about
"current" (A2 increment 5). This module writes what the plan decided. It also
shows the checklist text without writing it, which is where a capped block
points.

It writes one class of file only: a generated file the manifest declares, the
CLI's third write class (ruling 13). That class is never exempt from session
isolation, so a render goes through a session's review like any edit. So a
render is refused, with nothing written, when:

- the ruleset does not load (every gate that needs it fails; so does render);
- the target names nothing inside the project, is the ruleset itself, or is a
  path the project declared exempt from isolation;
- its suffix disagrees with ``docs.format``, or that format has no renderer;
- the file there carries no managed marker, because render did not write it
  and the text is the project's;
- the privacy scan of the rendered text is not clean.

A file render did write is rewritten whatever its state, and its state is
named: current, stale (rendered from an older ruleset), or edited (its body
no longer matches its marker). Hand edits are replaced, because the ruleset is
the source and the fix for drift is "move the change into the ruleset, then
render" (D3). The file is never exempt from isolation, so the replaced text
is still in the branch's diff.

An instruction file is different: only the text between a block's markers is
render's, and the rest is the project's. So a block is never inserted unasked
(``insert`` names it), and a block edited by hand is skipped and named unless
``overwrite_local`` asks for the rendered text back, the three-way rule of
``classify_installed``. The files default to the host adapter's, which the
rule context carries, because no domain imports a host. Refused as well, with
nothing written anywhere:

- an instruction file outside the project, not markdown, exempt from
  isolation, or the same file as the ruleset or the checklist;
- a malformed begin/end pair, named by file and line;
- a block name to insert that render does not know;
- a privacy finding in a rendered block.

Every output is decided, scanned and checked before the first write, so a
refusal leaves the tree as it was. Every refusal is the plan's
``RenderRefused``.

The third effect is the verdict submission (A4 increment 1, ADR-012 D5): a
cited verdict on a judgement guideline, checked by ``core.rules.plan_verdicts``
against D5's predicates and recorded into the running pipeline's evidence
through ``PipelineDomain.record_verdicts``. It writes nothing into the tree.
A submission is recorded whole or refused whole (DN-11), and a refusal is
``VerdictRefused``, naming each entry's failed predicate and its fix. An
accepted submission puts one random token on every record it writes and
returns it, so a host that can name the acting agent can find those records
again from the command's output and stamp the agent on them (A4 increment 8,
the user's rulings a to c). The token is the engine's alone: a submitter
naming it is refused as an unknown key.

It also shows how the verdicts stand without writing anything (A4 increment
4): ``verdict_standings`` returns ``core.rules.read_standings``, the read
``guidelines.verdicts_complete`` judges, so the command and the gate cannot
disagree.

And it shows the rules one phase selects (A5 increment 1, ADR-012 D7):
``select`` resolves the file scope (named files, the session's declared plus
changed files, or both) and asks ``core/guidelines.select`` and
``render_selected``, which decide everything else. It writes nothing. An
unknown phase, ``touched`` with no session and a named file outside the
project are each ``SelectionRefused``.

And it writes the user's rulings and the adopted defaults (ADR-032 D7, D8,
increment 2; DEC_ADR_032_I2): ``plan_except``, ``plan_loosen`` and
``plan_tighten`` plan a ruled exception, lowering or raising through
``core/guidelines``' line edits, as ``plan_amend`` plans new words and other
places for several rules at once (DEC_ADR_045_I1, DEC_ADR_045_I19B) and
``plan_essential`` and ``plan_approve`` the user's two rulings on a plugins
map entry (ADR-033 D21, D23; DEC_ADR_033_I5), and ``write_edit`` writes one once the CLI has the user's confirmation at a
terminal; ``plan_adopt`` and ``write_adoption`` are ``guidelines adopt``'s, and
``fresh_defaults`` is the default set's files as a project with no ruleset
gets them, which the docs starter writes too, so ``init`` and ``adopt`` share
one writer.
"""

from __future__ import annotations

import hashlib
import json
import posixpath
import re
import secrets
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from ..core import guidelines
from ..core import needs as needs_reader
from ..core.errors import InvariantError
from ..core.manifest import project_relative
from ..core.routes import Refusal, one_file
from ..core.rules import (
    BaselineChange,
    BlockRendered,
    PagesPlan,
    RuleContext,
    StandingsRead,
    StandingsRefused,
    VerdictRefused,
    all_rules,
    change_tree,
    guidelines_relpath,
    guidelines_tree,
    plan_baseline,
    plan_render,
    plan_verdicts,
    policy_relpath,
    read_standings,
    ruleset_or_refuse,
    touched_paths,
)

if TYPE_CHECKING:
    from .pipeline import PipelineDomain


@dataclass(frozen=True)
class PartRendered:
    """What one render did, or would do, with one part of a generated page
    that is too long for one file (ADR-047 D8)."""

    #: The page whose part it is, and its own path.
    of: str
    relpath: str
    #: ``new``, ``current``, ``stale`` or ``edited``, as for a whole page. Of
    #: a part an earlier render left, ``removed``, or ``kept`` where it was
    #: edited by hand.
    status: str


@dataclass(frozen=True)
class Rendered:
    """What one render did, or with ``--dry-run`` would have done."""

    #: ``new``, ``current``, ``stale``, ``edited``, or ``no-ruleset``.
    status: str
    written: bool
    path: Path | None = None
    relpath: str | None = None
    #: The ruleset digest the text was rendered from.
    ruleset: str | None = None
    #: One entry per instruction file and block.
    blocks: tuple[BlockRendered, ...] = ()
    #: The rules as needs, ``<srcdir>/rules.rst`` (ADR-018 D12): its path and
    #: state, both ``None`` where the docs are no docs project.
    rules_relpath: str | None = None
    rules_status: str | None = None
    #: The pattern catalogue's page (ADR-032 D5), where the ruleset names one.
    patterns_relpath: str | None = None
    patterns_status: str | None = None
    #: The parts of the pages above, page by page; none where each is one file.
    parts: tuple[PartRendered, ...] = ()


@dataclass(frozen=True)
class Shown:
    """The checklist text ``guidelines show`` prints; ``None`` with no ruleset."""

    text: str | None
    ruleset: str | None = None


@dataclass(frozen=True)
class Selected:
    """What ``guidelines show --phase`` prints; ``text`` is ``None`` with no ruleset."""

    phase: str
    #: The rule phases the phase sees (``core/guidelines.phases_for``).
    phases: tuple[str, ...]
    #: The project-relative file scope; empty is no file filter.
    files: tuple[str, ...]
    text: str | None = None
    ruleset: str | None = None
    #: The selected rule ids, in declared order.
    rules: tuple[str, ...] = ()


class SelectionRefused(InvariantError):
    """``guidelines show --phase`` cannot select (exit 1). Names the fix."""

    exit_code = 1

    def __init__(self, message: str, fix: str) -> None:
        super().__init__(f"{message}\n  {fix}")
        self.reason = message
        self.fix = fix


@dataclass(frozen=True)
class VerdictsRecorded:
    """What one verdict submission recorded."""

    records: tuple[dict, ...] = ()
    ruleset: str | None = None
    state: str | None = None
    #: The submission's token, on every record above (A4.8). The command
    #: prints it, and a host that can name the acting agent reads it back
    #: out of that output to stamp these records.
    token: str | None = None


def new_submission_token() -> str:
    """One submission's token: 32 lowercase hex digits, unguessable (A4.8).

    Random rather than derived, so a call that did not make the submission
    cannot compute it, and a host stamping the agent finds exactly the
    records one command wrote.
    """
    return secrets.token_hex(16)


class DefaultsRefused(InvariantError):
    """The defaults could not be merged into the project's ruleset (exit 1),
    with nothing written. Names the fix."""

    exit_code = 1

    def __init__(self, message: str, fix: str) -> None:
        super().__init__(f"{message}\n  {fix}")
        self.reason = message
        self.fix = fix


@dataclass(frozen=True)
class DefaultsCopied:
    """What one defaults merge wrote, or with ``dry_run`` would have written."""

    written: bool
    #: The ruleset's path in the policy tree.
    relpath: str
    merge: guidelines.DefaultsMerged
    #: The catalogue the merged ruleset names, and whether it was copied
    #: there (only where no file was there already).
    catalogue_relpath: str | None = None
    catalogue_written: bool = False


# -- the user's edits and the adopt writer (ADR-032 increment 2) --------------------------


class EditRefused(InvariantError):
    """A ruled exception or lowering cannot be planned or written (exit 2),
    with nothing written. Names the fix."""

    exit_code = 2

    def __init__(self, message: str, fix: str) -> None:
        super().__init__(f"{message}\n  {fix}")
        self.reason = message
        self.fix = fix


@dataclass(frozen=True)
class RulingEdit:
    """One planned edit of the ruleset that records the user's ruling (each
    ruling command of ``invariant guidelines``; ADR-032 D7)."""

    #: What the command does, for its first line.
    what: str
    relpath: str
    path: Path
    #: The ruleset as the plan read it; the write refuses a file changed since.
    before: str
    #: The edited ruleset, or ``None`` where the line editor cannot make the
    #: edit in place and ``entry`` is added by hand.
    after: str | None
    #: The lines written, as they would be added by hand.
    entry: str
    #: Why ``after`` is ``None``.
    why: str = ""
    #: What ``entry`` is, over it where a person reads it.
    shows: str = "the entry written"
    #: Whether it is the user's to rule on; adding places a rule looks at is
    #: not (DEC_ADR_032_D7), so such an edit is written at once.
    asks: bool = True
    #: What the ruling is on, as data the signature covers (ADR-044 I4): the rule
    #: with its title, the layer map, the plug-in, the path, the level.
    about: Mapping[str, Any] = field(default_factory=dict)
    #: What can go wrong, in a sentence shown before anybody says yes; ``None``
    #: where nothing can (ADR-045 ruling 34).
    warning: str | None = None

    def digest(self) -> str:
        """What a plan is known again by (``--if-plan``, DEC_ADR_045_I19B): the
        ruleset as it was, what is done, and the entry with its ruling. So
        another day, another name or another rule is another plan."""
        told = json.dumps([self.before, self.what, self.entry], ensure_ascii=False)
        return hashlib.sha256(told.encode("utf-8")).hexdigest()


def _adding(additions: str) -> dict[str, Any]:
    """What a plan of new rules is about: each with its title, and the new sections'.
    ``additions`` is their file, read once already."""
    entry = yaml.safe_load(additions)
    return {"rules": [{"rule": rule["id"], "title": str(rule.get("title") or "")}
                      for rule in entry["rules"]],
            "sections": [str(one.get("title") or "") for one in entry.get("sections") or []]}


#: The baseline file ``adopt`` names where the project configures none.
BASELINE_NAME = "baseline.txt"


@dataclass(frozen=True)
class FreshDefaults:
    """The default set's files as a project with no ruleset gets them
    (ADR-032 D8): one text for ``init``'s starter and ``guidelines adopt``."""

    text: str
    catalogue_rel: str | None
    catalogue_text: str | None
    parsed: guidelines.Ruleset


def fresh_defaults(
    defaults: str,
    catalogue: str,
    *,
    location: str,
    layers: Mapping[str, Sequence[str]] | None = None,
) -> FreshDefaults:
    """The adopt writer's text for a project with no ruleset: ``defaults``
    (``domains/docs.default_ruleset``) with the map ``layers`` fills and its
    origins stamped (``core/guidelines.fill_defaults``), the catalogue named
    beside ``location``, and the ruleset parsed against the registry with that
    catalogue. The docs starter writes exactly this (``DOCSD --> GDOM``).
    Refused (:class:`DefaultsRefused`) where the fill or the parse fails.
    """
    try:
        text = guidelines.fill_defaults(defaults, layers)
    except guidelines.RulesetError as exc:
        raise DefaultsRefused("; ".join(exc.problems), "check the --layer ids") from exc
    named = (yaml.safe_load(text) or {}).get("catalogue")
    catalogue_rel = posixpath.join(posixpath.dirname(location), named) if named else None
    try:
        parsed = guidelines.parse(
            text, registered=[spec.id for spec in all_rules()], location=location,
            read=lambda rel: catalogue.encode("utf-8") if rel == catalogue_rel else None,
        )
    except guidelines.RulesetError as exc:
        raise DefaultsRefused(
            f"the default set does not validate: {'; '.join(exc.problems)}",
            "report it: the shipped defaults should always validate",
        ) from exc
    return FreshDefaults(
        text=text, catalogue_rel=catalogue_rel,
        catalogue_text=catalogue if catalogue_rel else None, parsed=parsed,
    )


@dataclass(frozen=True)
class Adoption:
    """What ``guidelines adopt`` would do (ADR-032 D8, DEC_ADR_032_I2)."""

    #: ``new`` (no ruleset: the defaults written), ``merge`` (added to or
    #: updated in the project's), or ``nothing``.
    status: str
    relpath: str
    #: The ruleset as the plan read it (``None`` where there was none) and
    #: as it will be written (``None`` for ``nothing``).
    before: str | None
    text: str | None
    #: The catalogue copied beside the ruleset, only where none is there.
    catalogue_rel: str | None = None
    catalogue_text: str | None = None
    sections: tuple[str, ...] = ()
    rules: tuple[str, ...] = ()
    layers: bool = False
    #: The map written maps no files: ``--layer`` fills it.
    unmapped: bool = False
    #: The plugins block was written; its map names no plug-in until the
    #: project fills it (ADR-033 increment 1).
    plugins: bool = False
    standings: tuple[guidelines.DefaultStanding, ...] = ()
    updated: tuple[str, ...] = ()
    #: The manifest keys the CLI writes at the project's own level.
    settings: Mapping[str, Any] = field(default_factory=dict)
    #: The rules ``baseline --record`` records after the write: ``None`` for
    #: the whole file, empty for no record.
    baseline_rules: tuple[str, ...] | None = ()


def _need_words(by: str, reason: str) -> None:
    """A ruling names who gave it and why (ADR-021 D6's shape)."""
    if not by.strip() or not reason.strip():
        raise EditRefused(
            "a ruling needs --by and --reason, each with some text",
            "name who rules and why",
        )


def _refused(refusal: Refusal | None) -> None:
    """Refuse the edit where ``core/guidelines`` says why the rule takes none,
    in the text the command prints (ADR-044 I1)."""
    if refusal is not None:
        raise EditRefused(refusal.text, refusal.fix)


def _moved(
    ruleset: guidelines.Ruleset, rule_id: str, places: Sequence[str]
) -> dict[str, list[str]]:
    """Where a rule holds no more (``gone``) and where it does from now on
    (``come``), with ``places`` for its whole list."""
    held = ruleset.any_rule(rule_id).applies_to
    return {"gone": [one for one in held if one not in places],
            "come": [one for one in places if one not in held]}


def _parts_of(kind: PagesPlan) -> list[PartRendered]:
    """One kind's parts as a render reports them: those it writes, then those
    an earlier one left."""
    of = kind.main.relpath
    return [
        *(PartRendered(of, page.relpath, page.status) for page in kind.pages[1:]),
        *(
            PartRendered(of, page.relpath, "kept" if page.edited else "removed")
            for page in kind.left
        ),
    ]


def _beside(rel: str, name: str) -> str:
    """``name`` in the folder ``rel`` lies in."""
    return posixpath.join(posixpath.dirname(rel), name)


_FINGERPRINT = re.compile(r"[0-9a-f]{12}")


class GuidelinesDomain:
    def __init__(
        self,
        ctx: RuleContext,
        pipelines: PipelineDomain | None = None,
        admit: Callable[[Sequence[Path]], None] | None = None,
    ) -> None:
        #: The rule context carries the host adapter's instruction files,
        #: the default of ``guidelines.instruction_files``; the CLI supplies
        #: them, because no domain imports a host.
        self.ctx = ctx
        self.manifest = ctx.manifest
        #: Where an accepted verdict is recorded (``GDOM --> PIPELINE``, on
        #: the ``stats --> session`` precedent). Only the submission needs it.
        self.pipelines = pipelines
        #: Asked with every path a write is about to make, before the first
        #: one; raises to refuse them all. The CLI hands in the session
        #: domain's docs-lock check (ADR-014 D5, increment 4c-2), so a write
        #: into a store's policy takes its unit on access or is refused
        #: naming ``docs lock``; ``None`` admits every path.
        self.admit = admit

    def render(
        self,
        *,
        dry_run: bool = False,
        insert: tuple[str, ...] = (),
        overwrite_local: bool = False,
    ) -> Rendered:
        plan = plan_render(self.ctx, insert=insert, overwrite_local=overwrite_local)
        if plan is None:
            return Rendered(status="no-ruleset", written=False)
        if not dry_run:
            pages = [page for kind in plan.kinds for page in kind.pages]
            gone = [page.path for kind in plan.kinds for page in kind.left if not page.edited]
            self._admit(
                *(page.path for page in pages), *gone,
                *(block.path for block in plan.blocks if block.text is not None),
            )
            for page in pages:
                page.path.parent.mkdir(parents=True, exist_ok=True)
                page.path.write_text(page.text, encoding="utf-8")
            for path in gone:
                path.unlink()
                if not any(path.parent.iterdir()):
                    path.parent.rmdir()
            for block in plan.blocks:
                if block.text is not None:
                    block.path.parent.mkdir(parents=True, exist_ok=True)
                    block.path.write_text(block.text, encoding="utf-8")
        checklist, rules, patterns = plan.checklist.main, plan.rules, plan.patterns
        return Rendered(
            status=checklist.status, written=not dry_run, path=checklist.path,
            relpath=checklist.relpath, ruleset=plan.ruleset,
            blocks=tuple(
                BlockRendered(
                    block.result.relpath, block.result.name, block.result.status,
                    block.result.written and not dry_run,
                )
                for block in plan.blocks
            ),
            rules_relpath=None if rules is None else rules.main.relpath,
            rules_status=None if rules is None else rules.main.status,
            patterns_relpath=None if patterns is None else patterns.main.relpath,
            patterns_status=None if patterns is None else patterns.main.status,
            parts=tuple(part for kind in plan.kinds for part in _parts_of(kind)),
        )

    def insert_index(self) -> tuple[BlockRendered, ...] | None:
        """The ``guidelines/index`` block inserted into each instruction file,
        for ``init`` (ADR-040 D3); ``None`` with no ruleset configured.

        The render is planned as ``render --insert guidelines/index`` plans it,
        every refusal raised before a write, and only the blocks are written:
        the checklist and the generated pages are ``render``'s. The instruction
        files are the repository's, so nothing is written into a store's
        policy and nothing is admitted.
        """
        plan = plan_render(self.ctx, insert=(guidelines.INDEX_BLOCK,))
        if plan is None:
            return None
        for block in plan.blocks:
            if block.text is not None:
                block.path.parent.mkdir(parents=True, exist_ok=True)
                block.path.write_text(block.text, encoding="utf-8")
        return tuple(block.result for block in plan.blocks)

    def show(self) -> Shown:
        """The checklist text, in markdown, without its marker. Writes nothing.

        Markdown whatever ``docs.format`` says: it is read by an agent or a
        terminal, not built into the project's docs.
        """
        ruleset = ruleset_or_refuse(self.ctx)
        if ruleset is None:
            return Shown(text=None)
        source = policy_relpath(self.ctx, self.manifest.get("guidelines.ruleset"))
        text = guidelines.render_checklist(ruleset, "markdown", source=source)
        _digest, body = guidelines.split_managed(text, "markdown")
        return Shown(text=body.lstrip("\n"), ruleset=ruleset.digest)

    def select(
        self, phase: str, *, files: tuple[str, ...] = (), touched: bool = False
    ) -> Selected:
        """The full text of the rules ``phase`` selects over a file scope.

        ``phase`` is a state role (ADR-012 D7). The scope is ``files``, read
        against the working directory and spelled project-relative, together
        with, when ``touched``, the declared plus changed files of the session
        resolved from the working directory. An empty scope is no file filter.
        Markdown whatever ``docs.format`` says, as :meth:`show` is. Writes
        nothing.
        """
        if phase not in guidelines.ROLE_PHASES:
            raise SelectionRefused(
                f"unknown phase {phase!r}",
                f"name one of {', '.join(guidelines.ROLE_PHASES)}",
            )
        session = self.ctx.session
        if touched and (not session or not session.get("id")):
            raise SelectionRefused(
                "--touched: no session is active here, so there are no declared "
                "or changed files to read",
                "invariant session start <task-name>, or name the files with --files",
            )
        scope = {self._project_file(path) for path in files}
        if touched:
            scope.update(touched_paths(self.ctx))
        paths = tuple(sorted(scope))
        phases = guidelines.phases_for((phase,))
        ruleset = ruleset_or_refuse(self.ctx)
        if ruleset is None:
            return Selected(phase=phase, phases=phases, files=paths)
        chosen = guidelines.select(ruleset, (phase,), paths)
        source = policy_relpath(self.ctx, self.manifest.get("guidelines.ruleset"))
        return Selected(
            phase=phase, phases=phases, files=paths,
            text=guidelines.render_selected(
                ruleset, chosen, source=source, phases=phases, files=paths
            ),
            ruleset=ruleset.digest,
            rules=tuple(rule.id for rule in chosen),
        )

    def _project_file(self, path: str) -> str:
        """A named file, read against the working directory, project-relative."""
        rel = guidelines_relpath(self.ctx, str(Path(self.ctx.cwd) / path))
        if rel is None:
            raise SelectionRefused(
                f"--files {path}: names nothing inside the project",
                "name a file in this project, relative to the working directory",
            )
        return rel

    def baseline(
        self,
        *,
        mode: str,
        rules: tuple[str, ...] = (),
        dry_run: bool = False,
    ) -> Baselined:
        """Record or prune the ratchet baseline (ADR-012 D6), or with
        ``dry_run`` say what would be written.

        ``core.rules.plan_baseline`` decides the entries, checks the target
        and privacy-scans the text; this writes what it decided, into the
        tree in hand, and nothing else. The file carries no managed marker.
        """
        plan = plan_baseline(self.ctx, mode=mode, rules=rules)
        if plan is None:
            return Baselined(status="no-ruleset", written=False, mode=mode)
        if not dry_run:
            self._admit(plan.path)
            plan.path.parent.mkdir(parents=True, exist_ok=True)
            plan.path.write_text(plan.text, encoding="utf-8")
        return Baselined(
            status=plan.status, written=not dry_run, mode=mode, relpath=plan.relpath,
            ruleset=plan.ruleset, entries=len(plan.entries), changes=plan.changes,
        )

    def merge_defaults(
        self,
        defaults: str,
        *,
        catalogue: str | None,
        layers: Mapping[str, Sequence[str]] | None = None,
        plugins: Mapping[str, Any] | None = None,
        dry_run: bool = False,
    ) -> DefaultsCopied:
        """Merge the default set into the configured ruleset (ADR-032
        increment 1b, DEC_ADR_032_I1B), the seed of increment 2's adopt
        writer.

        ``defaults`` is the default set's text and ``catalogue`` the shipped
        catalogue's, both handed in by the caller (``domains/docs``'
        ``default_ruleset``), so this domain imports no other. The merge is
        ``core/guidelines``' ``merge_defaults``, with ``layers`` filling the
        map's ``paths`` and ``plugins`` the plugins block's empty keys
        (DEC_ADR_033_I7; no command passes one). The result is validated against the rule registry,
        with the catalogue it names read from the tree or, where none is
        there, from ``catalogue``; then every path is admitted, the ruleset
        written, and the catalogue copied beside it only where none was.
        Every refusal is :class:`DefaultsRefused`, before anything is written.
        """
        configured = self.manifest.get("guidelines.ruleset")
        if not configured:
            raise DefaultsRefused(
                "guidelines.ruleset is not set, so there is no ruleset to merge the "
                "defaults into",
                "set guidelines.ruleset to the project's ruleset",
            )
        rel = policy_relpath(self.ctx, configured)
        if rel is None:
            raise DefaultsRefused(
                f"guidelines.ruleset {configured!r} names nothing inside the project",
                "set guidelines.ruleset to a project-relative path",
            )
        tree = guidelines_tree(self.ctx)
        path = tree / rel
        if not path.is_file():
            raise DefaultsRefused(
                f"the configured guidelines ruleset {rel} does not exist",
                f"create {rel}, or clear guidelines.ruleset",
            )
        try:
            merge = guidelines.merge_defaults(
                path.read_text(encoding="utf-8"), defaults, layers=layers, plugins=plugins
            )
        except guidelines.RulesetError as exc:
            raise DefaultsRefused("; ".join(exc.problems), f"fix {rel}, then merge again") from exc
        named = yaml.safe_load(merge.text).get("catalogue")
        catalogue_rel = None if not named else posixpath.join(posixpath.dirname(rel), named)
        copied = (
            catalogue_rel is not None and catalogue is not None
            and not (tree / catalogue_rel).exists()
        )

        def read(wanted: str) -> bytes | None:
            if copied and wanted == catalogue_rel:
                return catalogue.encode("utf-8")
            target = tree / wanted
            return target.read_bytes() if target.is_file() else None

        try:
            guidelines.parse(
                merge.text, registered=[spec.id for spec in all_rules()],
                read=read, location=rel,
            )
        except guidelines.RulesetError as exc:
            raise DefaultsRefused(
                f"the merged ruleset does not validate: {'; '.join(exc.problems)}",
                "supply the catalogue the defaults name, or fix the project's ruleset",
            ) from exc
        if not dry_run:
            catalogue_path = None if not copied else tree / catalogue_rel
            self._admit(path, *([] if catalogue_path is None else [catalogue_path]))
            path.write_text(merge.text, encoding="utf-8")
            if catalogue_path is not None:
                catalogue_path.parent.mkdir(parents=True, exist_ok=True)
                catalogue_path.write_text(catalogue, encoding="utf-8")
        return DefaultsCopied(
            written=not dry_run, relpath=rel, merge=merge,
            catalogue_relpath=catalogue_rel, catalogue_written=copied and not dry_run,
        )

    # -- the user's rulings (ADR-032 D7, increment 2) -----------------------------------

    def plan_except(
        self,
        rule_id: str,
        path: str,
        *,
        fingerprint: str | None = None,
        by: str,
        reason: str,
        today: date,
        signed: str | None = None,
    ) -> RulingEdit:
        """The ruled exception ``guidelines except`` writes (ADR-032 D7): on
        a declared rule its ``exceptions``, on a derived rule its layer's.
        Nothing is written; :meth:`write_edit` writes it once the CLI has
        the user's confirmation. Every refusal is :class:`EditRefused`."""
        ruleset, text, rel, target = self._ruled_source()
        rule = ruleset.any_rule(rule_id)
        if rule is None:
            raise EditRefused(
                f"no guideline {rule_id!r} in the ruleset",
                "'invariant guidelines show' lists the guidelines",
            )
        _refused(guidelines.exception_refusal(ruleset, rule))
        spelled = project_relative(path)
        if spelled in (None, "."):
            raise EditRefused(
                f"{path!r} is not a project-relative path or glob",
                "name the file or glob relative to the project root",
            )
        if fingerprint is not None and not _FINGERPRINT.fullmatch(fingerprint):
            raise EditRefused(
                f"--fingerprint {fingerprint!r} is not twelve lowercase hex digits",
                "copy it from: invariant check guidelines.mechanical_clean --json",
            )
        _need_words(by, reason)
        if any(e.path == spelled and e.fingerprint == fingerprint for e in rule.exceptions):
            raise EditRefused(
                f"{rule_id} already carries an exception for {spelled}"
                + (f" ({fingerprint})" if fingerprint else ""),
                "nothing to record",
            )
        exception = {
            "path": spelled, "reason": reason, "fingerprint": fingerprint,
            "ruled": self._ruled(by, reason, today, signed),
        }
        where = f"the layer {rule.layer}'s exceptions" if rule.layer else f"{rule_id}'s exceptions"
        about = {"rule": rule_id, "title": rule.title, "path": spelled,
                 "covers": self._covers(spelled),
                 **({"fingerprint": fingerprint} if fingerprint else {})}
        try:
            edit = guidelines.add_exception(
                text, exception,
                rule=None if rule.layer else rule_id, layer=rule.layer,
            )
        except guidelines.EditUnwritable as exc:
            return RulingEdit(
                what=f"except {rule_id} {spelled}, under {where}", relpath=rel, path=target,
                before=text, after=None, entry=exc.entry, why="; ".join(exc.problems),
                about=about,
            )
        except guidelines.RulesetError as exc:
            raise EditRefused("; ".join(exc.problems), f"edit {rel} by hand") from exc
        self._validate(edit.text, rel)
        return RulingEdit(
            what=f"except {rule_id} {spelled}, under {where}", relpath=rel, path=target,
            before=text, after=edit.text, entry=edit.entry,
            about=about,
        )

    def plan_loosen(
        self, target: str, *, level: str, by: str, reason: str, today: date,
        signed: str | None = None,
    ) -> RulingEdit:
        """The ruled lowering ``guidelines loosen`` writes (ADR-032 D7): a
        declared rule, or ``layers`` for the map, to ``level``, ``warn`` or
        ``off`` (paused, ruling 13), with its ``ruled``. A derived rule's
        severity is the map's, so its id is refused naming ``layers``. Every
        refusal is :class:`EditRefused`."""
        if level not in ("warn", guidelines.OFF):
            raise EditRefused(f"--level {level} is not a level a guideline is lowered to",
                              "--level warn, or --level off to pause it")
        return self._plan_level(
            "loosen", guidelines.lowering_refusal, target, level=level, by=by,
            reason=reason, today=today, signed=signed)

    def plan_tighten(
        self, target: str, *, level: str, by: str, reason: str, today: date,
        signed: str | None = None,
    ) -> RulingEdit:
        """The ruling ``guidelines tighten`` writes (DEC_ADR_045_I19B): a
        declared rule, or ``layers`` for the map, that holds again or harder, at
        ``level``, ``warn`` or ``blocker``, with its ``ruled``. The baseline is
        left as it is, so what was found before stays found. Every refusal is
        :class:`EditRefused`."""
        if level not in ("warn", "blocker"):
            raise EditRefused(f"--level {level} is not a level a guideline is raised to",
                              "--level warn, or --level blocker to let it stop the work")
        return self._plan_level(
            "tighten", guidelines.raising_refusal, target, level=level, by=by,
            reason=reason, today=today, signed=signed)

    def _plan_level(
        self, act: str, refusal: Callable[[guidelines.Ruleset, str, str], Refusal | None],
        target: str, *, level: str, by: str, reason: str, today: date, signed: str | None,
    ) -> RulingEdit:
        """``target`` at ``level`` with its ruling, for whichever ``act`` asks,
        where its ``refusal`` has none."""
        ruleset, text, rel, path = self._ruled_source()
        _need_words(by, reason)
        _refused(refusal(ruleset, target, level))
        severity = guidelines.severity_of(ruleset, target)
        rule = None if target == guidelines.LAYERS_KEY else target
        ruled = self._ruled(by, reason, today, signed)
        about = {**({"map": target} if rule is None else self._named(ruleset, target)),
                 "was": severity, "level": level}
        what = f"{act} {target} from {severity} to {level}"
        try:
            edit = guidelines.set_severity(text, ruled, rule=rule, to=level)
        except guidelines.EditUnwritable as exc:
            return RulingEdit(
                what=what, relpath=rel, path=path, before=text, after=None,
                entry=exc.entry, why="; ".join(exc.problems), about=about,
            )
        except guidelines.RulesetError as exc:
            raise EditRefused("; ".join(exc.problems), f"edit {rel} by hand") from exc
        self._validate(edit.text, rel)
        return RulingEdit(
            what=what, relpath=rel, path=path, before=text, after=edit.text, entry=edit.entry,
            about=about,
        )

    def plan_retire(
        self, rule_id: str, *, by: str, reason: str, today: date, signed: str | None = None
    ) -> RulingEdit:
        """The rule ``guidelines retire`` takes out for good (ADR-032 ruling
        13): its lines removed and ``{id, ruled}`` appended to ``retired``, with
        the ``warning`` a removal has. A derived rule's id is refused naming the
        map's route. Every refusal is
        :class:`EditRefused`."""
        ruleset, text, rel, path = self._ruled_source()
        _need_words(by, reason)
        rule = ruleset.any_rule(rule_id)
        if rule is None:
            raise EditRefused(
                f"no guideline {rule_id!r} in the ruleset",
                "'invariant guidelines show' lists the guidelines",
            )
        _refused(guidelines.removal_refusal(ruleset, rule))
        about = self._named(ruleset, rule_id)
        ruled = self._ruled(by, reason, today, signed)
        what = f"retire {rule_id}, into retired"
        try:
            edit = guidelines.retire_rule(text, rule_id, ruled)
        except guidelines.EditUnwritable as exc:
            return RulingEdit(
                what=what, relpath=rel, path=path, before=text, after=None,
                entry=exc.entry, why="; ".join(exc.problems), about=about,
                warning=guidelines.REMOVING,
            )
        except guidelines.RulesetError as exc:
            raise EditRefused("; ".join(exc.problems), f"edit {rel} by hand") from exc
        self._validate(edit.text, rel)
        return RulingEdit(
            what=what, relpath=rel, path=path, before=text, after=edit.text, entry=edit.entry,
            about=about, warning=guidelines.REMOVING,
        )

    def plan_add(
        self, additions: str, *, by: str, reason: str, today: date, signed: str | None = None
    ) -> RulingEdit:
        """The rules of the project's own ``guidelines add`` writes (ADR-043
        D3, DEC_ADR_043_I1): ``additions``, the text of the file the CLI
        read, appended through :func:`core.guidelines.add_rules`, each rule
        with its ``ruled``. An id the parsed ruleset holds, a derived or
        paused rule's included, is refused. Every refusal is
        :class:`EditRefused`."""
        ruleset, text, rel, path = self._ruled_source()
        _need_words(by, reason)
        held = [r.id for r in (*ruleset.rules, *ruleset.paused)]
        ruled = self._ruled(by, reason, today, signed)
        try:
            edit = guidelines.add_rules(text, additions, ruled, held=held)
        except guidelines.EditUnwritable as exc:
            return RulingEdit(
                what="add rules", relpath=rel, path=path, before=text, after=None,
                entry=exc.entry, why="; ".join(exc.problems),
                about=_adding(additions),
            )
        except guidelines.RulesetError as exc:
            raise EditRefused(
                "; ".join(exc.problems), "fix the file of rules to add, then run it again"
            ) from exc
        self._validate(edit.text, rel)
        added = yaml.safe_load(edit.entry)
        rules = [r["id"] for r in added["rules"]]
        sections = [s["id"] for s in added.get("sections") or []]
        what = f"add {len(rules)} rule{'' if len(rules) == 1 else 's'} ({', '.join(rules)})"
        if sections:
            noun = "section" if len(sections) == 1 else "sections"
            what += f" and the {noun} {', '.join(sections)}"
        return RulingEdit(
            what=what, relpath=rel, path=path, before=text, after=edit.text, entry=edit.entry,
            about=_adding(additions),
        )

    def plan_amend(
        self, amendments: str, *, by: str, reason: str, today: date, signed: str | None = None
    ) -> RulingEdit:
        """The new words and other places ``guidelines amend`` writes
        (DEC_ADR_045_D4, DEC_ADR_045_I1, DEC_ADR_045_I19B): ``amendments``, the
        text of the file the CLI read, through
        :func:`core.guidelines.amend_rules`, one plan for every rule it names.
        Only new words and a whole new list of places are ruled on, so only
        they need ``by`` and ``reason``, and :attr:`RulingEdit.asks` says
        whether there are any. Every refusal is :class:`EditRefused`."""
        ruleset, text, rel, path = self._ruled_source()
        derived = [r.id for r in (*ruleset.rules, *ruleset.paused)
                   if r.layer is not None or r.plugin_rule is not None]
        ruled = self._ruled(by, reason, today, signed)
        after, why = None, ""
        try:
            edit = guidelines.amend_rules(text, amendments, ruled, derived=derived)
            after, entry = edit.text, edit.entry
        except guidelines.EditUnwritable as exc:
            entry, why = exc.entry, "; ".join(exc.problems)
        except guidelines.RulesetError as exc:
            raise EditRefused(
                "; ".join(exc.problems), "fix the file of changes, then run it again"
            ) from exc
        changed = yaml.safe_load(entry)["rules"]
        reworded = [r["id"] for r in changed if "statement" in r]
        placed = {r["id"]: r["places"] for r in changed if "places" in r}
        widened = [r["id"] for r in changed if "applies_to" in r or "links" in r]
        if reworded or placed:
            _need_words(by, reason)
        for rule_id in dict.fromkeys((*reworded, *placed)):
            _refused(guidelines.amending_refusal(ruleset, ruleset.any_rule(rule_id)))
        if after is not None:
            self._validate(after, rel)

        def rules(ids: list[str]) -> str:
            return f"{len(ids)} rule{'' if len(ids) == 1 else 's'}"

        parts = [f"new words for {rules(reworded)} ({', '.join(reworded)})"] if reworded else []
        parts += [f"other places for {rules(list(placed))} ({', '.join(placed)})"] if placed else []
        parts += [f"more places for {rules(widened)}"] if widened else []
        about = {"new_words": [self._named(ruleset, one) for one in reworded],
                 "more_places": [self._named(ruleset, one) for one in widened]}
        if placed:
            about["other_places"] = [{**self._named(ruleset, one), **_moved(ruleset, one, places)}
                                     for one, places in placed.items()]
        if (reworded or placed) and yaml.safe_load(amendments).get("own_words"):
            about["own_words"] = True
        return RulingEdit(
            what=f"amend: {', '.join(parts)}", relpath=rel, path=path, before=text,
            after=after, entry=entry, why=why, asks=bool(reworded or placed),
            shows=("what changes; the places of a rule are its whole list" if placed
                   else "what changes; places are added, and none is taken out"),
            about=about,
        )

    # -- the user's rulings on the plugins map (ADR-033 D21, D23, increment 5) ----------

    def plan_essential(
        self, plugin_id: str, *, by: str, reason: str, today: date, signed: str | None = None
    ) -> RulingEdit:
        """The ``essential`` ``guidelines plugins essential`` writes on a map
        entry (ADR-033 D21, DEC_ADR_033_I5): ``{reason, ruled}``, the one
        reason serving both, replacing an older one. Every refusal is
        :class:`EditRefused`."""
        ruleset, text, rel, path = self._ruled_source()
        plugin = self._plugin(ruleset, plugin_id)
        _need_words(by, reason)
        if plugin.entitlements:
            raise EditRefused(
                f"plug-in {plugin_id} names the entitlements "
                f"{', '.join(plugin.entitlements)}, and an essential plug-in is never "
                f"tier-locked (ADR-033 D21)",
                "drop its entitlements from the map first, then mark it essential",
            )
        if plugin.essential is not None and plugin.essential.reason == reason:
            raise EditRefused(
                f"plug-in {plugin_id} is already essential for that reason",
                "nothing to record",
            )
        value = {"reason": reason, "ruled": self._ruled(by, reason, today, signed)}
        return self._plugin_edit(
            text, rel, path, plugin, "essential", value,
            f"mark plug-in {plugin_id} essential",
        )

    def plan_approve(
        self, plugin_id: str, *, by: str, reason: str, today: date, signed: str | None = None
    ) -> RulingEdit:
        """The ``approved`` ``guidelines plugins approve`` writes on an
        external map entry (ADR-033 D23, DEC_ADR_033_I5): the capabilities it
        declares as they stand, with the user's ruling, replacing an older
        approval. Every refusal is :class:`EditRefused`."""
        ruleset, text, rel, path = self._ruled_source()
        plugin = self._plugin(ruleset, plugin_id)
        _need_words(by, reason)
        if plugin.source is None:
            raise EditRefused(
                f"plug-in {plugin_id} is in the repository, and an approval belongs to an "
                f"external plug-in (ADR-033 D23)",
                "nothing to record: an in-repo plug-in's capabilities are reviewed with its code",
            )
        if plugin.approved is not None and set(plugin.approved.capabilities) == set(
            plugin.capabilities
        ):
            raise EditRefused(
                f"plug-in {plugin_id}'s approval already covers exactly the capabilities it "
                f"declares ({', '.join(plugin.capabilities) or 'none'})",
                "nothing to record",
            )
        value = {
            "capabilities": list(plugin.capabilities),
            "ruled": self._ruled(by, reason, today, signed),
        }
        named = ", ".join(plugin.capabilities) or "no capability"
        return self._plugin_edit(
            text, rel, path, plugin, "approved", value,
            f"approve {plugin_id}'s capabilities: {named}",
        )

    @staticmethod
    def _plugin(ruleset: guidelines.Ruleset, plugin_id: str) -> guidelines.Plugin:
        block = ruleset.plugins
        if block is None:
            raise EditRefused(
                "the ruleset has no plugins block, so there is no plug-in to rule on",
                "invariant guidelines adopt adds it",
            )
        plugin = block.by_id(plugin_id)
        if plugin is None:
            known = ", ".join(p.id for p in block.plugins) or "none"
            raise EditRefused(
                f"no plug-in {plugin_id!r} in the plugins map (it names: {known})",
                "add the plug-in to the map first",
            )
        return plugin

    @staticmethod
    def _ruled(by: str, reason: str, today: date, signed: str | None = None) -> dict[str, str]:
        """A ruled entry; with ``signed``, the signed record it rests on (ADR-037 D4)."""
        ruled = {"by": by, "date": today.isoformat(), "reason": reason}
        if signed:
            ruled["signed"] = signed
        return ruled

    def _plugin_edit(
        self, text: str, rel: str, path: Path, plugin: guidelines.Plugin, key: str,
        value: Mapping[str, Any], what: str,
    ) -> RulingEdit:
        about = {"plugin": plugin.id, "title": plugin.title,
                 **({"uses": list(plugin.capabilities)} if key == "approved" else {})}
        try:
            edit = guidelines.set_plugin_ruling(text, plugin.id, key, value)
        except guidelines.EditUnwritable as exc:
            return RulingEdit(
                what=what, relpath=rel, path=path, before=text, after=None,
                entry=exc.entry, why="; ".join(exc.problems), about=about,
            )
        except guidelines.RulesetError as exc:
            raise EditRefused("; ".join(exc.problems), f"edit {rel} by hand") from exc
        self._validate(edit.text, rel)
        return RulingEdit(
            what=what, relpath=rel, path=path, before=text, after=edit.text, entry=edit.entry,
            about=about,
        )

    def _covers(self, path: str) -> str:
        """What a path names, as far as it can be seen: one ``file`` that is there, a
        ``pattern``, or the path with whatever is ``beneath`` it (DEC_ADR_045_I13B)."""
        named = one_file(path)
        if named is None:
            return "pattern"
        return "file" if (change_tree(self.ctx) / named).is_file() else "beneath"

    @staticmethod
    def _named(ruleset: guidelines.Ruleset, rule_id: str) -> dict[str, str]:
        """A rule as a plan says it is about it: a person knows its title."""
        rule = ruleset.any_rule(rule_id)
        return {"rule": rule_id, "title": rule.title if rule is not None else ""}

    def write_edit(self, edit: RulingEdit) -> None:
        """Write a planned ruling, only while the ruleset is still the one the
        plan read, admitted first (the docs lock in a store)."""
        if edit.after is None:
            raise EditRefused(
                f"{edit.relpath} cannot be edited in place: {edit.why}",
                "add the entry by hand",
            )
        self._unchanged(edit.path, edit.before, edit.relpath)
        self._admit(edit.path)
        edit.path.write_text(edit.after, encoding="utf-8")

    def _ruled_source(self) -> tuple[guidelines.Ruleset, str, str, Path]:
        """The ruleset, its text, its policy-tree path and its file."""
        try:
            ruleset = ruleset_or_refuse(self.ctx)
        except InvariantError as exc:
            raise EditRefused(str(exc).splitlines()[0], "fix the ruleset, then try again") from exc
        if ruleset is None:
            raise EditRefused(
                "no guidelines ruleset is configured, so there is no rule to rule on",
                "invariant guidelines adopt",
            )
        rel = policy_relpath(self.ctx, self.manifest.get("guidelines.ruleset"))
        path = guidelines_tree(self.ctx) / str(rel)
        return ruleset, path.read_text(encoding="utf-8"), str(rel), path

    def _validate(self, text: str, rel: str) -> None:
        tree = guidelines_tree(self.ctx)

        def read(wanted: str) -> bytes | None:
            target = tree / wanted
            return target.read_bytes() if target.is_file() else None

        try:
            guidelines.parse(
                text, registered=[spec.id for spec in all_rules()], read=read, location=rel
            )
        except guidelines.RulesetError as exc:
            raise EditRefused(
                f"the edited ruleset does not validate: {'; '.join(exc.problems)}",
                f"edit {rel} by hand",
            ) from exc

    @staticmethod
    def _unchanged(path: Path, before: str | None, rel: str) -> None:
        now = path.read_text(encoding="utf-8") if path.is_file() else None
        if now != before:
            raise EditRefused(
                f"{rel} changed since the plan was made, so it was not written over",
                "run the command again",
            )

    # -- guidelines adopt (ADR-032 D8, increment 2) -------------------------------------

    def plan_adopt(
        self,
        defaults: str,
        catalogue: str,
        *,
        layers: Mapping[str, Sequence[str]] | None = None,
        update: Sequence[str] = (),
    ) -> Adoption:
        """What ``guidelines adopt`` would write (ADR-032 D8): with no ruleset,
        :func:`fresh_defaults` at ADR-020 D10's place; with one,
        :meth:`merge_defaults`' merge, each default's standing, and each
        ``update`` (an updatable rule) replaced by the shipped one. Writes
        nothing. Every refusal is :class:`DefaultsRefused`."""
        if not self.manifest.get("guidelines.ruleset"):
            return self._plan_fresh(defaults, catalogue, layers, update)
        copied = self.merge_defaults(defaults, catalogue=catalogue, layers=layers, dry_run=True)
        merge = copied.merge
        tree = guidelines_tree(self.ctx)
        before = (tree / copied.relpath).read_text(encoding="utf-8")
        standings = guidelines.default_standings(before, defaults)
        states = {s.id: s.standing for s in standings}
        text = merge.text
        for rule_id in update:
            state = states.get(rule_id, "not a default this ruleset holds with an origin")
            if state != guidelines.UPDATABLE_DEFAULT:
                raise DefaultsRefused(
                    f"--update {rule_id}: it is {state}, and only an updatable default "
                    f"is replaced",
                    "drop --update for it; a diverged rule is the project's to change",
                )
            text = guidelines.replace_default(text, defaults, rule_id)
        if update:
            self._validate_adopted(text, copied.relpath, catalogue, copied.catalogue_relpath)
        catalogue_new = (
            copied.catalogue_relpath is not None
            and not (tree / copied.catalogue_relpath).exists()
        )
        changed = text != before or catalogue_new
        parsed = guidelines.parse(
            text, registered=[spec.id for spec in all_rules()], location=copied.relpath,
            read=lambda rel: (
                catalogue.encode("utf-8") if rel == copied.catalogue_relpath and catalogue_new
                else (tree / rel).read_bytes() if (tree / rel).is_file() else None
            ),
        )
        added = set(merge.rules)
        recorded = tuple(
            rule.id for rule in parsed.rules
            if guidelines.baselined(rule)
            and (rule.id in added or (merge.layers and rule.layer is not None))
        )
        settings: dict[str, Any] = {}
        if recorded and not self.manifest.get("guidelines.baseline"):
            settings = {"guidelines": {"baseline": _beside(copied.relpath, BASELINE_NAME)}}
        return Adoption(
            status="merge" if changed else "nothing",
            relpath=copied.relpath, before=before, text=text if changed else None,
            catalogue_rel=copied.catalogue_relpath if catalogue_new else None,
            catalogue_text=catalogue if catalogue_new else None,
            sections=merge.sections, rules=merge.rules, layers=merge.layers,
            unmapped=merge.layers and not layers, plugins=merge.plugins,
            standings=standings, updated=tuple(update), settings=settings,
            baseline_rules=recorded,
        )

    def _plan_fresh(
        self,
        defaults: str,
        catalogue: str,
        layers: Mapping[str, Sequence[str]] | None,
        update: Sequence[str],
    ) -> Adoption:
        if update:
            raise DefaultsRefused(
                "--update replaces a default a ruleset holds, and no ruleset is configured",
                "drop --update",
            )
        location = guidelines.ruleset_location(needs_reader.docs_folder(self.manifest))
        tree = guidelines_tree(self.ctx)
        if (tree / location).exists():
            raise DefaultsRefused(
                f"{location} exists and guidelines.ruleset is not set, so it is not "
                f"written over",
                f"set guidelines.ruleset to {location}, then adopt again",
            )
        fresh = fresh_defaults(defaults, catalogue, location=location, layers=layers)
        settings: dict[str, Any] = {"ruleset": location}
        if not self.manifest.get("guidelines.baseline"):
            settings["baseline"] = _beside(location, BASELINE_NAME)
        catalogue_new = fresh.catalogue_rel is not None and not (tree / fresh.catalogue_rel).exists()
        mapped = fresh.parsed.layers is not None and any(
            layer.paths for layer in fresh.parsed.layers.layers
        )
        return Adoption(
            status="new", relpath=location, before=None, text=fresh.text,
            catalogue_rel=fresh.catalogue_rel if catalogue_new else None,
            catalogue_text=fresh.catalogue_text if catalogue_new else None,
            sections=tuple(s.id for s in fresh.parsed.sections),
            rules=tuple(r.id for r in fresh.parsed.rules if r.layer is None),
            layers=fresh.parsed.layers is not None,
            unmapped=fresh.parsed.layers is not None and not mapped,
            plugins=fresh.parsed.plugins is not None,
            settings={"guidelines": settings}, baseline_rules=None,
        )

    def _validate_adopted(
        self, text: str, rel: str, catalogue: str, catalogue_rel: str | None
    ) -> None:
        tree = guidelines_tree(self.ctx)

        def read(wanted: str) -> bytes | None:
            target = tree / wanted
            if target.is_file():
                return target.read_bytes()
            return catalogue.encode("utf-8") if wanted == catalogue_rel else None

        try:
            guidelines.parse(
                text, registered=[spec.id for spec in all_rules()], read=read, location=rel
            )
        except guidelines.RulesetError as exc:
            raise DefaultsRefused(
                f"the updated ruleset does not validate: {'; '.join(exc.problems)}",
                f"fix {rel}, then adopt again",
            ) from exc

    def write_adoption(self, adoption: Adoption) -> list[Path]:
        """Write the ruleset and the catalogue an adoption planned, only while
        the ruleset is still the one the plan read; the paths written. The
        settings, the baseline and the render are the CLI's to sequence."""
        if adoption.text is None:
            return []
        tree = guidelines_tree(self.ctx)
        path = tree / adoption.relpath
        self._unchanged(path, adoption.before, adoption.relpath)
        catalogue = (
            None if adoption.catalogue_rel is None or adoption.catalogue_text is None
            else tree / adoption.catalogue_rel
        )
        self._admit(path, *([] if catalogue is None else [catalogue]))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(adoption.text, encoding="utf-8")
        written = [path]
        if catalogue is not None and not catalogue.exists():
            catalogue.parent.mkdir(parents=True, exist_ok=True)
            catalogue.write_text(str(adoption.catalogue_text), encoding="utf-8")
            written.append(catalogue)
        return written

    def default_standings(self, defaults: str) -> tuple[guidelines.DefaultStanding, ...]:
        """Each default the configured ruleset holds, and how it stands, for
        ``doctor``; empty where no ruleset is configured or it cannot be read."""
        rel = policy_relpath(self.ctx, self.manifest.get("guidelines.ruleset"))
        if rel is None:
            return ()
        path = guidelines_tree(self.ctx) / rel
        try:
            return guidelines.default_standings(path.read_text(encoding="utf-8"), defaults)
        except (OSError, UnicodeDecodeError, guidelines.RulesetError):
            return ()

    def _admit(self, *paths: Path) -> None:
        """Every path a write is about to make, admitted before the first."""
        if self.admit is not None:
            self.admit(paths)

    def submit_verdicts(self, submission: Any) -> VerdictsRecorded:
        """Check a verdict submission and record it whole, or refuse it whole.

        ADR-012 D5 and the A4 rulings. ``submission`` is a decoded list of D5
        objects; ``guidelines verdict`` builds a list of one. The checks are
        ``core.rules.plan_verdicts``', the one plan the gate will ask too.
        Any problem in any entry raises :class:`VerdictRefused` naming every
        problem per entry, and nothing is recorded (DN-11, ruling 6). The
        session is the rule context's, resolved by working directory.
        """
        session = self._verdict_session()
        plan = plan_verdicts(self.ctx, submission)
        if not plan.ok:
            raise plan.refusal()
        token = new_submission_token()
        records = tuple(replace(record, token=token).record() for record in plan.records)
        self.pipelines.record_verdicts(  # type: ignore[union-attr]
            session, records, pin_judgements=plan.pin_judgements)
        return VerdictsRecorded(
            records=records, ruleset=plan.ruleset, state=plan.state, token=token
        )

    def _verdict_session(self) -> str:
        """The session a verdict is recorded in; refused with none, or with no
        pipeline domain to record through."""
        session = self.ctx.session
        if not session or not session.get("id"):
            raise VerdictRefused.precondition(
                "pipeline: no session is active here, so a verdict has no pipeline "
                "to enter; fix: invariant session start <task-name>"
            )
        if self.pipelines is None:
            raise VerdictRefused.precondition(
                "pipeline: this guidelines domain was built without the pipeline "
                "domain a verdict is recorded in; fix: submit through the CLI"
            )
        return str(session["id"])

    def verdict_standings(self) -> StandingsRead:
        """How each judgement guideline the change owes a verdict stands, as
        ``guidelines.verdicts_complete`` sees it (A4 increment 4). Writes nothing.

        The read is ``core.rules.read_standings``, the gate's own, so the two
        cannot disagree. The session is the rule context's, resolved by
        working directory as for a submission. Where the gate fails with no
        standings to show, this raises :class:`StandingsRefused` carrying the
        gate's message and fixes.
        """
        session = self.ctx.session
        if not session or not session.get("id"):
            raise StandingsRefused(
                "no session is active here, so there is no pipeline to read",
                fixes=("invariant session start <task-name>",),
            )
        read = read_standings(self.ctx)
        if read.failure is not None:
            raise StandingsRefused(
                read.failure.message, read.failure.detail, read.failure.fixes
            )
        return read


@dataclass(frozen=True)
class Baselined:
    """What one ``guidelines baseline`` did, or with ``--dry-run`` would do."""

    #: ``new``, ``current``, ``changed``, or ``no-ruleset``.
    status: str
    written: bool
    #: ``record`` or ``prune``.
    mode: str
    relpath: str | None = None
    #: The ruleset digest the findings were evaluated under.
    ruleset: str | None = None
    #: How many entries the file holds after the write.
    entries: int = 0
    #: Each entry lowered or dropped, and why.
    changes: tuple[BaselineChange, ...] = ()
