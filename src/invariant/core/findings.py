"""Mechanical findings: the ``pattern``, ``boundary`` and ``cochange`` evaluators.

ADR-012 D4, D5 and D6, and the A3 rulings (DN-2 to DN-4, DN-13). A finding is
one place in a changed file where a mechanical guideline is broken, one
changed file whose companion change is missing, or one file a guideline
covers that nothing could answer for. ``core/rules`` asks this module through
``guidelines.mechanical_clean``, and prints what it answers in D5's record
shape. Nothing here is persisted (DN-16).

Pure. The file bytes, the lexical mask, the references and what git knows
about the change arrive as callables, so this module does no file read and no
``git`` call: ``core/rules`` does every one of them, from the tree in hand,
and decides which files changed (D4, ``_changed_set``). It imports the
ruleset model it evaluates and the manifest's one spelling of a declared
path, and nothing else of the engine's.

- **pattern** (DN-2). Each line of the masked text is matched, one finding per
  matching line. The mask is the region the rule's ``in`` names, through the
  adapter's lexical mask; ``any`` is the raw text and asks no mask. The
  fingerprint is taken from the RAW line, so a match inside a line is the
  same finding however the rest of the line is masked.
- **boundary** (DN-A1 to DN-A3, DN-3). Each reference a changed file under
  ``applies_to`` makes is checked against the rule's ``forbid`` deny-list or
  its allow-only ``only`` list of project path globs, less the list's
  ``except``. A rule derived from the layer map (ADR-032 D2) is read through
  the map: a reference crosses when its target lies in an outer layer, that
  layer's ``exclude`` counted, and a file the map places in two layers is
  unanswerable, naming both. A rule derived from the plugins map
  (DEC_ADR_033_I2) is read through that map, one function per derived rule,
  and a plug-in's file another plug-in holds too is unanswerable. An
  external reference (a package, ADR-033 D20) is judged only by a check
  that names the package.
- **exists** and **listed** (ADR-033 D5, D6; DEC_ADR_033_I3), the tree kinds.
  Each judges the tree the change leaves, so it is asked once per rule, when
  the change touches (present or gone) a file the rule covers. ``exists``
  reads the tree's file list through the ``Files`` callable: no file under
  its ``root`` matching one of its globs is one finding at the root.
  ``listed`` reads its file: each id it must name and does not is a finding
  at the file, each id it names and must not is a finding at that id's line,
  and a missing file is one finding. Every one is fingerprinted from the
  rule, what kind of finding it is and the id or root, so a baseline holds
  it; :func:`touches` says when the change touched the folder an ``exists``
  finding sits at.
- **fitness** (ADR-032 D3, increment 5). A ``boundary`` on the ``fitness``
  engine names a project's own test. It is asked once per rule, when a
  changed file it covers is not excepted, through the ``Fitness`` callable
  ``core/rules`` hands in, which answers from the latest recorded run of the
  test over the tree in hand (:func:`fitness_answer`). Passed is clean for
  every file; failed is one finding on the first such file, naming the test
  as its target; no such run is one unanswerable finding. Neither has a
  fingerprint, so no baseline holds it: the test keeps its own ratchet.
  Without the callable a fitness rule is not evaluated.
- **markers** (ADR-041 D7, :need:`DEC_ADR_041_I6`), a ``pattern`` on the
  ``markers`` engine: a predicate over a change compared with its base
  (``patterns.rst#domain.specification``). Each changed file present in the
  tree has its markers read now and at the merge base, through the
  ``Markers`` callable and ``History``; a file new to the change is compared
  with nothing, and a deleted one is never asked. Each ``(kind, name)`` whose
  count rises by *n* is *n* findings, on the lines of the markers new by
  fingerprint (rule, kind, name and the line collapsed), so a move within a
  file adds nothing and an exception's fingerprint names a real line. A file
  the ``SetAside`` callable names is set aside and named in the evaluation;
  either side unreadable is one unanswerable finding. No baseline holds one.
- **cochange** (DN-A4 to DN-A9). A ``pair`` triggers on a changed file under
  ``applies_to`` (``any``, ``added`` or ``executable``, narrowed by an added
  line matching ``when.match``), and is one finding when what ``then`` names
  did not change with it. A ``registry`` is one finding per open entry, as
  the registry stands after the change, listing a changed file. A cochange
  finding describes the change, not the tree: it has no line and no
  fingerprint, so no baseline can hold it (DN-4).

Unanswerable is a failing finding, never a pass: a mask or references answer
of ``None``, a file that could not be read, a mask that did not keep the
file's lines, and any fact about the change git or an adapter could not give.
A file that does not decode as UTF-8 is not text: the pattern kind does not
apply to it, nor does a cochange ``when.match``, and the evaluation names it,
so the verdict can.

The ratchet (D6, A3 increment 5) is :func:`ratchet`: a finding a baseline
entry records is ``baselined``, never counted, and an entry of a touched file
that no finding holds is stale. ``core/rules`` reads the baseline and hands
the entries in; this module only does the arithmetic. So it is for "only
shrinks" (A3 increment 6): :func:`growth` compares the base branch's entries
with the change's, through the change's renames (DN-7), and which growth is
admitted (DN-6) is ``core/rules``' question.

A judgement rule's mechanical N/A conditions (D5 item 5, DN-A12, A4
increment 2) are answered here too, by :func:`na_answer`: ``no_added_match``
and ``no_executable_change``, over the rule's files (``core/guidelines``'
:func:`meets`, A4's DN-3, which ``select`` reads too), through the same reading of the change the ``pair`` trigger uses. It
answers true, false or unanswerable, and ``core/verdicts``' P5 accepts an
``na`` naming one only when it is true.

Override by guideline id (A3.7, ruling 4) is :func:`overridden`: a live grant
naming a guideline passes that guideline's new blocker findings for one
evaluation, as ``overridden``, named and never counted. ``core/rules`` reads
the grants and hands them in; spending one is the CLI's.
"""

from __future__ import annotations

import hashlib
import posixpath
import re
from collections import Counter
from collections.abc import Callable, Collection, Container, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any, Protocol

from . import routes
from .guidelines import (
    DECLARED_IMPORTS_RULE,
    DERIVED_KINDS,
    DIGEST_LENGTH,
    ENGINE_KINDS,
    FITNESS,
    HOST_IMPORTS_RULE,
    IMPORTS,
    MARKERS,
    PRESENCE_RULE,
    REGEX,
    ROOT_IMPORTS_RULE,
    SEMVER_KIND,
    TIER_RULE,
    TREE_KINDS,
    BaselineEntry,
    Guideline,
    GuidelineException,
    NaCondition,
    PluginRule,
    Registry,
    Requirement,
    SemVer,
    Trigger,
    covers,
    engine_of,
    exists_glob,
    matches,
    meets,
    package_key,
    path_exception,
    semver,
    semver_range,
)
from .manifest import project_relative

#: The kinds this module evaluates: every mechanical kind (D4). ``engine`` is
#: its registered rule's, and ``judgement`` is a verdict's (A4).
EVALUATED_KINDS = ("pattern", "boundary", "cochange", *TREE_KINDS, *DERIVED_KINDS)

#: What a finding can be. ``new`` and ``unanswerable`` count against the
#: rule's severity; ``excepted`` is a reasoned exception that applied, named
#: and never counted (D4); ``baselined`` is a finding the baseline records as
#: pre-existing, named and never counted (D6); ``overridden`` is a new blocker
#: finding a live grant naming its guideline passes for one evaluation, named
#: and never counted (D12, ruling 4).
STATUSES = ("new", "unanswerable", "excepted", "baselined", "overridden")
_COUNTED = frozenset({"new", "unanswerable"})

#: The separator between the parts a fingerprint hashes. No rule id, line or
#: path holds it, so no two different (rule, key) pairs hash the same text.
_SEPARATOR = "\x00"


class ReferenceLike(Protocol):
    """What an adapter's ``references`` answer carries for one import:
    ``package`` names an import from outside the project, whose ``target``
    is then empty (ADR-033 D20)."""

    target: str
    line: int
    text: str
    package: str | None


class MarkerLike(Protocol):
    """What an adapter's ``markers`` answer carries for one marker (ADR-041
    D7): its kind, its name and the 1-based line it sits on."""

    kind: str
    name: str
    line: int


#: ``read(rel)``: the file's bytes, or ``None`` when it could not be read.
Read = Callable[[str], "bytes | None"]
#: ``mask(rel, text, keep)``: the text with every region outside ``keep``
#: blanked in place, or ``None`` when no adapter can mask the file.
Mask = Callable[[str, str, str], "str | None"]
#: ``references(rel)``: every project file the file imports, or ``None``
#: when no adapter can answer for it.
References = Callable[[str], "Iterable[ReferenceLike] | None"]
#: ``markers(rel, text)``: every marker the text holds, or ``None`` when no
#: adapter can read the file's markers (ADR-041 D7).
Markers = Callable[[str, str], "Iterable[MarkerLike] | None"]
#: ``set_aside(rel, text)``: why a markers rule sets the file aside (ruling 11:
#: excluded from the floor, not source, generated), or ``None``.
SetAside = Callable[[str, str], "str | None"]
#: ``tree_files()``: every file of the tree in hand, project-relative, or ``None``
#: when it cannot be listed; what an ``exists`` check reads (DEC_ADR_033_I3).
Files = Callable[[], "Iterable[str] | None"]


@dataclass(frozen=True)
class FitnessAnswer:
    """What the recorded runs say about one fitness test (ADR-032 D3):
    ``pass``, ``fail`` or ``unanswerable``, and why."""

    outcome: str
    note: str = ""


#: ``fitness(selector)``: the answer of the latest recorded run of that test
#: over the tree in hand.
Fitness = Callable[[str], FitnessAnswer]


@dataclass(frozen=True)
class BaseVersion:
    """The host SDK's version on the base branch (ADR-033 D22,
    DEC_ADR_033_I5): ``None`` where the base had no plugins block or set no
    version, and ``problem`` where the base's ruleset could not be read, so
    nothing can be said. A value object."""

    version: SemVer | None
    problem: str | None = None


#: ``sdk_base()``: the base branch's SDK version, asked only when a
#: ``semver`` rule's compat run is red.
SdkBase = Callable[[], BaseVersion]


def collapse(text: str) -> str:
    """A line with its whitespace collapsed: runs to one space, ends trimmed."""
    return " ".join(text.split())


def fingerprint(rule_id: str, *key: str) -> str:
    """The first twelve hex digits of SHA-256 over the rule id and a key.

    The key is kind-specific and never a line number (D6): a pattern's is
    the matched raw line, collapsed; a boundary's is the referencing line,
    collapsed, and the target path (DN-3). A2's exception fingerprints are
    this function's answers, so an exception names a finding exactly.
    """
    text = _SEPARATOR.join((rule_id, *key))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:DIGEST_LENGTH]


@dataclass(frozen=True)
class Finding:
    """One finding of a mechanical guideline in one changed file."""

    rule: str
    kind: str
    severity: str
    path: str
    status: str
    line: int | None = None
    fingerprint: str | None = None
    #: The referenced file, for a boundary finding.
    target: str | None = None
    #: Why a file is unanswerable, what a cochange owes, or the reason an
    #: exception gives.
    note: str = ""
    #: What to do about it, when the guideline says more than the gate's fix.
    fix: str = ""

    @property
    def counts(self) -> bool:
        """New or unanswerable: it is reported against the rule's severity."""
        return self.status in _COUNTED

    @property
    def blocks(self) -> bool:
        """A counted finding of a blocker rule, which fails the family gate."""
        return self.counts and self.severity == "blocker"

    def describe(self) -> str:
        if self.status == "unanswerable":
            return f"{self.rule} {self.path}: unanswerable ({self.note})"
        where = self.path if self.line is None else f"{self.path}:{self.line}"
        target = f" -> {self.target}" if self.target else ""
        return f"{self.rule} {where}{target}"

    def record(self, ruleset: str) -> dict[str, Any]:
        """The finding in D5's record shape: rule, status, cited lines, hash.

        The citation is computed by the engine, so it carries no blob: a
        finding is computed afresh at every evaluation and kept nowhere, so
        nothing can go stale against it.
        """
        lines = None if self.line is None else [self.line, self.line]
        return {
            "rule": self.rule,
            "kind": self.kind,
            "severity": self.severity,
            "status": "fail" if self.counts else "pass",
            "finding": self.status,
            "citations": [{"path": self.path, "lines": lines}],
            "fingerprint": self.fingerprint,
            "target": self.target,
            "note": self.note,
            "fix": self.fix,
            "ruleset": ruleset,
        }


def overridden(found: Iterable[Finding], grants: Mapping[str, str]) -> tuple[Finding, ...]:
    """The findings with each granted guideline's new blocker findings passed.

    ``grants`` maps a guideline id to the reason its live grant gives (ADR-012
    D12, ruling 4). A ``new`` finding at ``blocker`` of a granted guideline
    becomes ``overridden``, which is named and never counted, and its note
    carries the reason. Nothing else moves: a warn finding never blocked, a
    baselined or excepted one is not counted already, and an unanswerable
    file is no finding about the code, so a grant never passes one. Applied
    after :func:`ratchet`, so a finding the baseline holds stays baselined.
    """
    passed = []
    for finding in found:
        reason = grants.get(finding.rule)
        if reason is None or finding.status != "new" or finding.severity != "blocker":
            passed.append(finding)
            continue
        why = f"passed by override: {reason}"
        note = f"{finding.note}; {why}" if finding.note else why
        passed.append(replace(finding, status="overridden", note=note))
    return tuple(passed)


@dataclass(frozen=True)
class Evaluation:
    """What the mechanical guidelines found in the changed files."""

    findings: tuple[Finding, ...] = ()
    #: Changed files a pattern rule covers that do not decode as UTF-8.
    not_text: tuple[str, ...] = ()
    #: Changed files at least one evaluated rule covers.
    scanned: int = 0
    #: Rules of an evaluated kind.
    rules: int = 0
    #: Changed files a markers rule set aside, each once, with why (ruling 11).
    set_aside: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class History:
    """What git knows about the change, for the ``cochange`` kind.

    Every answer arrives as a callable, so this module makes no ``git`` call:
    ``core/rules`` makes them from the tree in hand. ``None`` from any of them
    is "git could not say", and a finding resting on it is unanswerable.

    - ``existed(rel)``: was the path a file where the branch left its base?
    - ``before(rel)``: its bytes there, asked only of a path that existed.
    - ``lines()``: every file git shows the change touched, each with the
      lines it added (``git.changed_lines``, spelled project-relative). Asked
      at most once, and only when a rule needs it.
    - ``executable(rel, text)``: the adapters' ``executable_text``.
    """

    existed: Callable[[str], bool | None]
    before: Callable[[str], bytes | None]
    lines: Callable[[], Mapping[str, Container[int]] | None]
    executable: Callable[[str, str], str | None]


def derive(template: str, rel: str) -> str | None:
    """The path an ``each`` template derives from a trigger file (DN-A5).

    ``{path}`` is the file, ``{dir}`` its directory (``.`` at the top),
    ``{name}`` its base name, ``{stem}`` the name without its last suffix and
    ``{suffix}`` that suffix with its dot. The result is spelled canonically,
    and one that names nothing inside the project is ``None``.
    """
    name = posixpath.basename(rel)
    stem, suffix = posixpath.splitext(name)
    derived = template.format(
        path=rel, dir=posixpath.dirname(rel) or ".", name=name, stem=stem, suffix=suffix
    )
    canonical = project_relative(derived)
    return None if canonical in (None, ".") else canonical


def evaluate(
    rules: Iterable[Guideline],
    changed: Iterable[str],
    *,
    read: Read,
    mask: Mask,
    references: References,
    gone: Iterable[str] = (),
    history: History | None = None,
    registries: Iterable[Registry] | None = None,
    fitness: Fitness | None = None,
    tree_files: Files | None = None,
    sdk_base: SdkBase | None = None,
    markers: Markers | None = None,
    set_aside: SetAside | None = None,
) -> Evaluation:
    """Every finding of the mechanical rules in the change.

    ``changed`` is the changed files that exist in the tree, project-relative,
    and ``gone`` the changed paths that do not. ``pattern`` and ``boundary``
    read only the first: a file that is gone has no line to match and imports
    nothing. ``cochange`` reads both, because removing a file is a change.
    ``history`` is what git knows about the change, and ``registries`` the
    registry files as the change leaves them; a cochange rule without them is
    unanswerable. ``fitness`` answers a fitness boundary from its test's
    recorded runs; without it a fitness rule is not evaluated, since nothing
    here runs a test. ``tree_files`` lists the tree for an ``exists`` rule, asked
    at most once; without it, such a rule is unanswerable. ``sdk_base`` is the
    base branch's SDK version, which a ``semver`` rule asks on a red compat
    run (DEC_ADR_033_I5); without it, or without ``fitness``, such a rule is
    not evaluated, as a fitness rule is not. ``markers`` reads a file's
    markers for a ``markers`` pattern, through ``history`` at the base too,
    and ``set_aside`` names a file such a rule sets aside (ADR-041 D7);
    without ``markers`` or ``history`` the rule is unanswerable for each
    file, never passed.

    Each rule is asked through the table its strategy is in (its engine's
    name for a pattern or boundary, its kind otherwise; DEC_ADR_041_I6):
    ``_TEST_EVALUATORS`` once over the files it covers, ``_TREE_EVALUATORS``
    once over the tree when the change touches a file it covers, and
    ``_FILE_EVALUATORS`` per covered file after a path exception. Nothing
    here names an engine.

    Rules are taken in declared order and files in sorted order, so the same
    change gives the same findings in the same order. Each file is read once.
    """
    files = sorted(set(changed))
    present = set(files)
    everything = sorted(present | set(gone))
    texts = _Texts(read)
    inputs = _Inputs(
        texts=texts, mask=mask, references=references, present=present,
        pairs=_Pairs(history, texts, mask, everything),
        counts=_MarkerCounts(history, texts, markers, set_aside),
        by_path={registry.path: registry for registry in registries or ()},
        fitness=fitness, sdk_base=sdk_base,
    )
    listing = _Listing(tree_files)
    evaluated = [
        rule for rule in rules
        if rule.check.kind in EVALUATED_KINDS and inputs.answers(_strategy(rule))
    ]
    found: list[Finding] = []
    covered: set[str] = set()
    for rule in evaluated:
        strategy = _strategy(rule)
        if strategy in _TEST_EVALUATORS:
            held = [rel for rel in files if covers(rule, rel)]
            covered.update(held)
            found.extend(_TEST_EVALUATORS[strategy].run(rule, held, inputs))
            continue
        if strategy in _TREE_EVALUATORS:
            held = [rel for rel in everything if covers(rule, rel)]
            covered.update(held)
            if held:
                found.extend(_TREE_EVALUATORS[strategy](rule, texts, listing))
            continue
        asked = _FILE_EVALUATORS[strategy]
        for rel in everything if asked.gone else files:
            if not covers(rule, rel):
                continue
            covered.add(rel)
            exempt = path_exception(rule, rel)
            if exempt is not None:
                found.append(_finding(rule, rel, "excepted", note=exempt.reason))
            else:
                found.extend(asked.run(rule, rel, inputs))
    return Evaluation(
        findings=tuple(found),
        not_text=tuple(sorted(texts.not_text)),
        scanned=len(covered),
        rules=len(evaluated),
        set_aside=tuple(sorted(inputs.counts.set_aside.items())),
    )


def _strategy(rule: Guideline) -> str:
    """The key a rule is evaluated by (DEC_ADR_041_I6): its engine's name for
    a ``pattern`` or ``boundary`` (an unknown one read as its kind's first,
    as the ruleset reads it), its kind otherwise."""
    if rule.check.kind in ENGINE_KINDS:
        return engine_of(rule.check.kind, rule.check.engine).name
    return rule.check.kind


def clearing_files(
    rule: Guideline, changed: Iterable[str], found: Iterable[Finding]
) -> tuple[str, ...]:
    """The files a path exception has to name so that none of ``found``, the
    rule's findings that stop the work, is left; none where no such exception
    clears them (ADR-044 I1).

    A test-answered rule asks its test for as long as one changed file is
    under it, so every one of those counts. What a tree kind could not read is
    asked before any exception is.
    """
    found = tuple(found)
    strategy = _strategy(rule)
    if strategy in _TEST_EVALUATORS:
        return tuple(rel for rel in changed if meets(rule, rel))
    if strategy in _TREE_EVALUATORS and any(f.status == "unanswerable" for f in found):
        return ()
    return tuple(dict.fromkeys(f.path for f in found))


class _Texts:
    """Each file read once, and what could not be read or is not text."""

    _UNREAD = object()

    def __init__(self, read: Read) -> None:
        self._read = read
        self._cache: dict[str, Any] = {}
        self.not_text: set[str] = set()

    def get(self, rel: str, *, name: bool = True) -> str | None | object:
        """The text, ``None`` when it is not text, or ``_UNREAD``.

        A file that is not text is named in the evaluation, unless the
        caller reads it for a question that makes it unanswerable instead.
        """
        if rel not in self._cache:
            data = self._read(rel)
            if data is None:
                self._cache[rel] = self._UNREAD
            else:
                try:
                    self._cache[rel] = data.decode("utf-8")
                except UnicodeDecodeError:
                    self._cache[rel] = None
        value = self._cache[rel]
        if value is None and name:
            self.not_text.add(rel)
        return value


def _pattern(rule: Guideline, rel: str, texts: _Texts, mask: Mask) -> list[Finding]:
    text = texts.get(rel)
    if text is _Texts._UNREAD:
        return [_finding(rule, rel, "unanswerable", note="the file could not be read")]
    if text is None:
        return []
    scope = rule.check.scope or "any"
    masked = text if scope == "any" else mask(rel, text, scope)
    if masked is None:
        return [_finding(
            rule, rel, "unanswerable",
            note=f"no configured adapter can mask {scope} in this file",
        )]
    raw_lines = text.split("\n")
    masked_lines = masked.split("\n")
    if len(raw_lines) != len(masked_lines):
        return [_finding(
            rule, rel, "unanswerable",
            note="the lexical mask did not keep the file's lines",
        )]
    regex = re.compile(rule.check.match or "")
    prefix = rule.check.key_prefix
    found: list[Finding] = []
    for number, (raw, region) in enumerate(zip(raw_lines, masked_lines, strict=True), 1):
        hit = (
            regex.search(region) if prefix is None
            else any(_unprefixed(m, prefix) for m in regex.finditer(region))
        )
        if hit:
            found.append(_matched(rule, rel, number, fingerprint(rule.id, collapse(raw))))
    return found


class _MarkerCounts:
    """The ``markers`` engine (ADR-041 D7, ruling 10): a changed file's
    markers counted per kind and name against the merge base.

    Each file's markers are read once on each side, whatever the number of
    rules that count them; the files set aside are kept, each once.
    """

    _NOTHING: tuple[MarkerLike, ...] = ()

    def __init__(
        self,
        history: History | None,
        texts: _Texts,
        markers: Markers | None,
        set_aside: SetAside | None,
    ) -> None:
        self._history = history
        self._texts = texts
        self._markers = markers
        self._set_aside = set_aside
        self._read: dict[tuple[str, str], Any] = {}
        self.set_aside: dict[str, str] = {}

    def evaluate(self, rule: Guideline, rel: str) -> list[Finding]:
        text = self._texts.get(rel)
        if text is _Texts._UNREAD:
            return [_finding(rule, rel, "unanswerable", note="the file could not be read")]
        if text is None:
            return []
        why = self._set_aside(rel, text) if self._set_aside is not None else None
        if why is not None:
            self.set_aside[rel] = why
            return []
        try:
            now = self._side(rel, "now", text)
            base = self._base(rel)
        except _Unanswerable as exc:
            return [_finding(rule, rel, "unanswerable", note=str(exc))]
        kinds = set(rule.check.markers)
        return _added(
            rule, rel,
            [m for m in now[0] if m.kind in kinds], now[1],
            [m for m in base[0] if m.kind in kinds], base[1],
        )

    def _base(self, rel: str) -> tuple[tuple[MarkerLike, ...], list[str]]:
        if self._history is None:
            raise _Unanswerable("what git knows about this change was not read")
        existed = self._history.existed(rel)
        if existed is None:
            raise _Unanswerable(
                "whether the file existed where the branch left its base could not be read"
            )
        if not existed:
            return self._NOTHING, []
        data = self._history.before(rel)
        if data is None:
            raise _Unanswerable("the file could not be read at the merge base")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise _Unanswerable("the file is not UTF-8 text at the merge base") from None
        return self._side(rel, "base", text)

    def _side(self, rel: str, side: str, text: str) -> tuple[tuple[MarkerLike, ...], list[str]]:
        key = (rel, side)
        if key not in self._read:
            found = self._markers(rel, text) if self._markers is not None else None
            self._read[key] = None if found is None else tuple(found)
        found = self._read[key]
        if found is None:
            where = "" if side == "now" else " at the merge base"
            raise _Unanswerable(f"no configured adapter can read this file's markers{where}")
        return found, text.split("\n")


def _added(
    rule: Guideline,
    rel: str,
    now: list[MarkerLike],
    now_lines: list[str],
    base: list[MarkerLike],
    base_lines: list[str],
) -> list[Finding]:
    """Each rise in a ``(kind, name)`` count, one finding per added marker, on
    the lines of the markers new by fingerprint, in line order (ruling 10)."""

    def stamp(marker: MarkerLike, lines: list[str]) -> str:
        raw = lines[marker.line - 1] if 0 < marker.line <= len(lines) else ""
        return fingerprint(rule.id, marker.kind, marker.name, collapse(raw))

    rises = Counter((m.kind, m.name) for m in now)
    rises.subtract((m.kind, m.name) for m in base)
    held = Counter(stamp(m, base_lines) for m in base)
    found: list[Finding] = []
    for marker in sorted(now, key=lambda m: m.line):
        mark = stamp(marker, now_lines)
        if held[mark] > 0:
            held[mark] -= 1
            continue
        key = (marker.kind, marker.name)
        if rises[key] > 0:
            rises[key] -= 1
            found.append(_matched(rule, rel, marker.line, mark))
    return found


def _unprefixed(match: re.Match, prefix: str) -> bool:
    """A namespace key the match's group ``key`` holds that does not start
    with its plug-in's prefix (ADR-033 D14, DEC_ADR_033_I3)."""
    key = match.group("key")
    return key is not None and not key.startswith(prefix)


# -- the tree kinds (ADR-033 D5, D6; DEC_ADR_033_I3) -----------------------------------


class _Listing:
    """The tree's files, listed at most once, for every ``exists`` rule."""

    _UNASKED = object()

    def __init__(self, files: Files | None) -> None:
        self._files = files
        self._listed: Any = self._UNASKED

    def get(self) -> list[str] | None:
        if self._listed is self._UNASKED:
            answer = self._files() if self._files is not None else None
            self._listed = None if answer is None else sorted(answer)
        return self._listed


def _exists(rule: Guideline, texts: _Texts, listing: _Listing) -> list[Finding]:
    """No file under the root matching one of the globs is one finding at
    the root; a tree that cannot be listed is unanswerable."""
    del texts  # the file list is all it reads
    root = rule.check.root or ""
    globs = [exists_glob(root, glob) for glob in rule.check.globs]
    listed = listing.get()
    if listed is None:
        return [_finding(rule, root, "unanswerable",
                         note="the tree's files could not be listed")]
    if any(matches(rel, glob) for rel in listed for glob in globs):
        return []
    note = (
        f"no file under {root} matches {', '.join(globs)}" if globs
        else f"names no entry point, so no file under {root} can be looked for"
    )
    return [_anchored(rule, root, None, fingerprint(rule.id, "absent", root), note)]


#: How a listed rule derived from the plugins map names its files and whose
#: ids it holds; a written one names the file and "the rule".
_LISTED_NAMES = {
    PRESENCE_RULE: ("the presence registry", "the map"),
    TIER_RULE: ("the tier registry", "the map"),
}


def _listed_file(rule: Guideline, texts: _Texts, listing: _Listing) -> list[Finding]:
    """Each id the files must name together and do not, at the first file; each
    id one names and must not, at its line; an id a second file names again, at
    that line; a file that is missing, once, and then no id is called missing,
    since that file may name it (DEC_ADR_045_I1)."""
    del listing  # the files are all it reads
    first = rule.check.files[0].path
    what, whose = _LISTED_NAMES.get(
        rule.plugin_rule.name if rule.plugin_rule is not None else "", (first, "the rule")
    )
    unread: list[Finding] = []
    named: dict[str, str] = {}
    astray: list[Finding] = []
    for registry in rule.check.files:
        rel = registry.path
        text = texts.get(rel, name=False)
        if text is _Texts._UNREAD:
            unread.append(_anchored(rule, rel, None, fingerprint(rule.id, "no-file", rel),
                                    f"{what} does not exist or could not be read"))
            continue
        if text is None:
            unread.append(_finding(rule, rel, "unanswerable", note=f"{rel} is not UTF-8 text"))
            continue
        assert isinstance(text, str)
        lines: dict[str, int] = {}
        for match in re.finditer(registry.entry, text, re.MULTILINE):
            lines.setdefault(match.group("id"), text.count("\n", 0, match.start()) + 1)
        for held, line in lines.items():
            if held in named:
                astray.append(_anchored(
                    rule, rel, line, fingerprint(rule.id, "twice", held),
                    f"{held} is in {what} twice: {named[held]} names it too"))
            elif held not in rule.check.ids:
                astray.append(_anchored(
                    rule, rel, line, fingerprint(rule.id, "extra", held),
                    f"{what} names {held}, which {whose} does not"))
            named.setdefault(held, rel)
    missing = [] if unread else [
        _anchored(rule, first, None, fingerprint(rule.id, "missing", wanted),
                  f"{wanted} is not in {what}")
        for wanted in rule.check.ids if wanted not in named
    ]
    return [*unread, *missing, *astray]


def _declared(rule: Guideline, texts: _Texts, listing: _Listing) -> list[Finding]:
    """A map that declares no removal-test selector for its plug-in is one
    finding at the rule's root (ADR-033 D3, DEC_ADR_033_I4); one that
    declares a selector is clean. It reads the map alone, never the tree."""
    del texts, listing
    if rule.check.test is not None:
        return []
    root = rule.check.root or ""
    return [_anchored(
        rule, root, None, fingerprint(rule.id, "undeclared", root),
        "names no removal test: neither its map entry nor plugins.removal_test gives "
        "a selector",
    )]


def _ranged(rule: Guideline, texts: _Texts, listing: _Listing) -> list[Finding]:
    """A plug-in whose map entry declares no sdk range, or one excluding the
    SDK's version, is one finding at the rule's root (ADR-033 D22,
    DEC_ADR_033_I5); the excluded one is fingerprinted with the version too,
    so a baseline taken at one version does not hold it at the next."""
    del texts, listing
    derived = rule.plugin_rule
    plugin = None if derived is None else derived.block.by_id(derived.plugin or "")
    root = rule.check.root or ""
    version = rule.check.version or ""
    if plugin is None or plugin.sdk is None:
        return [_anchored(
            rule, root, None, fingerprint(rule.id, "unranged", root),
            f"declares no sdk range, so nothing says it works with the SDK at {version}",
        )]
    accepted, current = semver_range(plugin.sdk), semver(version)
    if accepted is not None and current is not None and accepted.admits(current):
        return []
    return [_anchored(
        rule, root, None, fingerprint(rule.id, "excluded", root, version),
        f"its sdk range {plugin.sdk} excludes the SDK version {version}",
    )]


def _approved(rule: Guideline, texts: _Texts, listing: _Listing) -> list[Finding]:
    """An external plug-in's declared capabilities its approval does not
    list are one finding at the rule's root (ADR-033 D23, DEC_ADR_033_I5).
    The unapproved names are in the fingerprint, so a widening is a new
    finding: the approval is void until the user approves again."""
    del texts, listing
    derived = rule.plugin_rule
    plugin = None if derived is None else derived.block.by_id(derived.plugin or "")
    approval = None if plugin is None else plugin.approved
    granted = () if approval is None else approval.capabilities
    missing = [name for name in rule.check.ids if name not in granted]
    if not missing:
        return []
    root = rule.check.root or ""
    why = (
        "no approval is recorded" if approval is None
        else f"the approval covers only {', '.join(granted) or 'none'}"
    )
    return [_anchored(
        rule, root, None, fingerprint(rule.id, "unapproved", root, *sorted(missing)),
        f"capabilities {', '.join(missing)} are not approved by the user ({why}); "
        f"the user approves them with {routes.APPROVE}",
    )]


_TREE_EVALUATORS: dict[str, Callable[[Guideline, _Texts, _Listing], list[Finding]]] = {
    "exists": _exists,
    "listed": _listed_file,
    "declared": _declared,
    "ranged": _ranged,
    "approved": _approved,
}


def _anchored(
    rule: Guideline, rel: str, line: int | None, stamp: str, note: str
) -> Finding:
    """A tree kind's finding at its anchor, excepted by a path exception
    naming the anchor or a fingerprint exception naming the finding."""
    exempt = path_exception(rule, rel) or _fingerprint_exception(rule, rel, stamp)
    if exempt is not None:
        return _finding(rule, rel, "excepted", line=line, fingerprint=stamp,
                        note=exempt.reason)
    return _finding(rule, rel, "new", line=line, fingerprint=stamp, note=note)


def touches(path: str, touched: Collection[str]) -> bool:
    """Did the change touch ``path``: the file itself, or a file under the
    folder an ``exists`` finding sits at (DEC_ADR_033_I3)?"""
    if path in touched:
        return True
    folder = path.rstrip("/") + "/"
    return any(rel.startswith(folder) for rel in touched)


def _doubled(rule: Guideline, rel: str) -> Finding | None:
    """A derived rule's file its map places in more than one layer, or a
    plug-in's file another plug-in holds too.

    Which rule binds the file is the map's to say, not ours (ADR-032 D2,
    ADR-033 D12): unanswered, and so failing, until it says, whatever the
    evidence.
    """
    if rule.layer_map is not None:
        held = [layer.title for layer in rule.layer_map.layers_of(rel)]
        what = "layer map", "layers"
    elif rule.plugin_rule is not None and rule.plugin_rule.plugin is not None:
        held = [plugin.id for plugin in rule.plugin_rule.block.holders(rel)]
        what = "plugins map", "plug-ins"
    else:
        return None
    if len(held) < 2:
        return None
    listed = f"{', '.join(held[:-1])} and {held[-1]}"
    return _finding(
        rule, rel, "unanswerable",
        note=f"the {what[0]} places it in {len(held)} {what[1]}, {listed}; "
             f"give all but one of them an exclude for it",
    )


def _boundary(rule: Guideline, rel: str, references: References) -> list[Finding]:
    doubled = _doubled(rule, rel)
    if doubled is not None:
        return [doubled]
    answer = references(rel)
    if answer is None:
        return [_finding(
            rule, rel, "unanswerable",
            note="no configured adapter can answer this file's references",
        )]
    found: list[Finding] = []
    for ref in answer:
        if ref.package is not None:
            # Outside the project: only a check naming the package judges it
            # (ADR-033 D20), so every other boundary rule passes it over.
            key = package_key(ref.package)
            if key in rule.check.packages:
                stamp = fingerprint(rule.id, collapse(ref.text), f"package:{key}")
                found.append(_matched(
                    rule, rel, ref.line, stamp, target=f"package {ref.package}"
                ))
            continue
        if not _crosses(rule, ref.target):
            continue
        stamp = fingerprint(rule.id, collapse(ref.text), ref.target)
        found.append(_matched(rule, rel, ref.line, stamp, target=ref.target))
    return found


def _set_aside(rule: Guideline, files: list[str]) -> tuple[list[Finding], list[str]]:
    """A test-answered rule's files: the findings of those it sets aside (an
    excepted file, a file the map places twice) and those it asks about."""
    found: list[Finding] = []
    asked: list[str] = []
    for rel in files:
        exempt = path_exception(rule, rel)
        doubled = _doubled(rule, rel)
        if exempt is not None:
            found.append(_finding(rule, rel, "excepted", note=exempt.reason))
        elif doubled is not None:
            found.append(doubled)
        else:
            asked.append(rel)
    return found, asked


def _answered(rule: Guideline, rel: str, answer: FitnessAnswer) -> list[Finding]:
    """The finding a test's answer makes at ``rel``: none for a pass."""
    selector = rule.check.test or ""
    record = f"invariant pipeline test --selector {selector}"
    if answer.outcome == "pass":
        return []
    if answer.outcome == "fail":
        return [_finding(
            rule, rel, "new", target=selector, note=answer.note,
            fix=f"make the test pass, then record it: {record}",
        )]
    return [_finding(rule, rel, "unanswerable", note=answer.note, fix=record)]


def _fitness(rule: Guideline, files: list[str], fitness: Fitness) -> list[Finding]:
    """The test asked once for every changed file the rule covers.

    An excepted file is named and not asked for, and so is a file the map
    places in two layers; the rest share the one answer, reported on the
    first of them.
    """
    found, asked = _set_aside(rule, files)
    if not asked:
        return found
    return found + _answered(rule, asked[0], fitness(rule.check.test or ""))


def _semver(
    rule: Guideline, files: list[str], fitness: Fitness, sdk_base: SdkBase
) -> list[Finding]:
    """``plugins.sdk-semver`` with a compat test (ADR-033 D22,
    DEC_ADR_033_I5): the test asked once, as a fitness test is. A red run is
    clean only when host.sdk.version's major number rose over the base
    branch's, which is asked then and only then; a base with no version is
    no rise, and a base that cannot be read is unanswerable."""
    found, asked = _set_aside(rule, files)
    if not asked:
        return found
    selector = rule.check.test or ""
    answer = fitness(selector)
    if answer.outcome != "fail":
        return found + _answered(rule, asked[0], answer)
    base = sdk_base()
    if base.problem is not None:
        return [*found, _finding(
            rule, asked[0], "unanswerable", target=selector,
            note=f"the compat test {selector} is red, and whether host.sdk.version's "
                 f"major number rose cannot be told: {base.problem}",
        )]
    derived = rule.plugin_rule
    now = None if derived is None else derived.block.host.sdk_version
    if base.version is not None and now is not None and now.major > base.version.major:
        return found
    was = "has no version" if base.version is None else f"is at {base.version}"
    return [*found, _finding(
        rule, asked[0], "new", target=selector,
        note=f"the compat test {selector} is red and host.sdk.version did not rise a "
             f"major version (the base branch {was}, the change at {now}): {answer.note}",
        fix=(
            "restore what the surface removed or changed, or raise host.sdk.version's "
            "major number in the change and widen the sdk range of each plug-in that "
            f"works with it; then record the run: invariant pipeline test --selector "
            f"{selector}"
        ),
    )]


# -- the evaluators' tables (the user's ruling of 2026-12-15, DEC_ADR_041_I6) -----------------


@dataclass(frozen=True)
class _Inputs:
    """What ``evaluate`` was handed and what it reads once, shared by every
    evaluator: the one context each strategy below is asked with."""

    texts: _Texts
    mask: Mask
    references: References
    present: set[str]
    pairs: _Pairs
    counts: _MarkerCounts
    by_path: dict[str, Registry]
    fitness: Fitness | None
    sdk_base: SdkBase | None

    def answers(self, strategy: str) -> bool:
        """Can rules of ``strategy`` be evaluated here: every one but a
        test-answered strategy whose inputs were not handed in."""
        tested = _TEST_EVALUATORS.get(strategy)
        return tested is None or tested.ready(self)


@dataclass(frozen=True)
class _PerFile:
    """How a strategy is asked of each changed file a rule covers, once a
    path exception has had its say (``patterns.rst#gof.strategy``); ``gone``
    asks the change's deleted paths too."""

    run: Callable[[Guideline, str, _Inputs], list[Finding]]
    gone: bool = False


@dataclass(frozen=True)
class _Tested:
    """How a test-answered strategy is asked once over the changed files a
    rule covers (``patterns.rst#gof.strategy``), and whether the inputs it
    reads were handed in; without them its rules are not evaluated, since
    nothing here runs a test."""

    run: Callable[[Guideline, list[str], _Inputs], list[Finding]]
    ready: Callable[[_Inputs], bool]


def _regex(rule: Guideline, rel: str, inputs: _Inputs) -> list[Finding]:
    doubled = _doubled(rule, rel)
    return [doubled] if doubled else _pattern(rule, rel, inputs.texts, inputs.mask)


def _counted_markers(rule: Guideline, rel: str, inputs: _Inputs) -> list[Finding]:
    return inputs.counts.evaluate(rule, rel)


def _imports(rule: Guideline, rel: str, inputs: _Inputs) -> list[Finding]:
    return _boundary(rule, rel, inputs.references)


def _cochange(rule: Guideline, rel: str, inputs: _Inputs) -> list[Finding]:
    if rule.check.form == "registry":
        return _registry(rule, rel, inputs.by_path.get(rule.check.registry or ""))
    return inputs.pairs.evaluate(rule, rel, present=rel in inputs.present)


def _tested_fitness(rule: Guideline, held: list[str], inputs: _Inputs) -> list[Finding]:
    assert inputs.fitness is not None  # ready
    return _fitness(rule, held, inputs.fitness)


def _tested_semver(rule: Guideline, held: list[str], inputs: _Inputs) -> list[Finding]:
    assert inputs.fitness is not None and inputs.sdk_base is not None  # ready
    return _semver(rule, held, inputs.fitness, inputs.sdk_base)


#: The strategies asked per changed file, keyed as ``_strategy`` keys a rule:
#: each pattern and boundary engine by its name, and ``cochange`` by its kind.
#: A new engine adds its entry here and its ``Engine`` in ``core/guidelines``.
_FILE_EVALUATORS: dict[str, _PerFile] = {
    REGEX: _PerFile(_regex),
    MARKERS: _PerFile(_counted_markers),
    IMPORTS: _PerFile(_imports),
    "cochange": _PerFile(_cochange, gone=True),
}
#: The strategies answered from a recorded test run, asked once per rule: a
#: ``fitness`` boundary (ADR-032 D3) and the derived ``semver`` kind, which
#: needs the base's SDK version too (DEC_ADR_033_I5).
_TEST_EVALUATORS: dict[str, _Tested] = {
    FITNESS: _Tested(_tested_fitness, ready=lambda inputs: inputs.fitness is not None),
    SEMVER_KIND: _Tested(
        _tested_semver,
        ready=lambda inputs: inputs.fitness is not None and inputs.sdk_base is not None,
    ),
}


def fitness_answer(
    runs: Iterable[Any], selector: str, signature: tuple[str, str] | None
) -> FitnessAnswer:
    """The latest recorded run that included ``selector`` over this tree.

    ``runs`` are the pipeline's ``test_runs`` records, oldest first, and
    ``signature`` the tree in hand's ``(commit, digest)``
    (``git.tree_signature``), ``None`` when git could not say. A run includes
    the selector when its ``selectors`` name it exactly or it ran the whole
    suite; it is over this tree when the tree held still during it and its
    signature is this one (ADR-032 D3, DEC_ADR_032_I5). That run decides:
    passed, with tests executed and no hazard, passes; failed fails, naming
    the test; a pass that executed nothing or carries a hazard proves nothing
    and is unanswerable, and so is no such run.
    """
    if signature is None:
        return FitnessAnswer(
            "unanswerable",
            f"git cannot say which tree is in hand, so no run of {selector} can be "
            f"matched to it",
        )
    including = [run for run in runs if isinstance(run, Mapping) and _includes(run, selector)]
    over = [run for run in including if _over(run, signature)]
    if not over:
        if including:
            return FitnessAnswer(
                "unanswerable",
                f"{len(including)} run(s) of {selector} are recorded, none over this "
                f"tree: an edit or a commit came after them",
            )
        return FitnessAnswer("unanswerable", f"no run of {selector} is recorded")
    run = over[-1]
    phase = run.get("phase") or "an unnamed"
    if not run.get("passed"):
        failed = run.get("failed")
        count = "an unknown number of" if failed is None else failed
        return FitnessAnswer(
            "fail",
            f"the test {selector} failed in the run recorded in the {phase} phase "
            f"({count} failing)",
        )
    if run.get("executed") == 0:
        return FitnessAnswer(
            "unanswerable", f"the run of {selector} recorded in the {phase} phase "
            f"executed no test, so it proves nothing",
        )
    hazards = [str(h) for h in run.get("hazards") or ()]
    if hazards:
        return FitnessAnswer(
            "unanswerable", f"the run of {selector} recorded in the {phase} phase "
            f"passed with hazard(s) {', '.join(hazards)}, so the pass is not trusted",
        )
    return FitnessAnswer("pass", f"the test {selector} passed in the {phase} phase")


def _includes(run: Mapping[str, Any], selector: str) -> bool:
    selectors = run.get("selectors")
    if not selectors:
        return run.get("scope") == "full"
    return selector in selectors


def _over(run: Mapping[str, Any], signature: tuple[str, str]) -> bool:
    tree = run.get("tree")
    if not isinstance(tree, Mapping):
        return False
    before = (tree.get("commit"), tree.get("before"))
    after = (tree.get("commit_after"), tree.get("after"))
    return before == after == tuple(signature)


class _Unanswerable(Exception):
    """A fact a cochange finding rests on that git or an adapter cannot give."""


class _ChangeFacts:
    """What the change did to one file, from ``History`` and the reads.

    The one reading of "its executable code changed" and "a line the change
    added matches", shared by the cochange ``pair`` trigger and the
    mechanical N/A conditions, so the two cannot disagree. A fact git or an
    adapter cannot give raises :class:`_Unanswerable`, never a pass.
    """

    _UNASKED = object()

    def __init__(self, history: History | None, texts: _Texts, mask: Mask) -> None:
        self._history = history
        self._texts = texts
        self._mask = mask
        self._lines: Any = self._UNASKED

    def _facts(self) -> History:
        if self._history is None:
            raise _Unanswerable("what git knows about this change was not read")
        return self._history

    def _existed(self, rel: str) -> bool:
        existed = self._facts().existed(rel)
        if existed is None:
            raise _Unanswerable(
                "whether the file existed where the branch left its base could not be read"
            )
        return existed

    def executable_changed(self, rel: str, present: bool) -> bool:
        existed = self._existed(rel)
        if not present and not existed:
            return False
        before = self._decoded(self._facts().before(rel), "its base") if existed else ""
        after = self._current(rel) if present else ""
        reduce = self._facts().executable
        reduced = reduce(rel, before), reduce(rel, after)
        if None in reduced:
            raise _Unanswerable(
                "no configured adapter can reduce this file to its executable text"
            )
        return reduced[0] != reduced[1]

    def added_matches(self, rel: str, scope: str | None, match: str | None) -> list[int]:
        """The lines the change added to a present file that match, through
        the mask ``scope`` names. A file that is not text has none, and is
        named in the evaluation; one git shows unchanged has none."""
        text = self._texts.get(rel)
        if text is _Texts._UNREAD:
            raise _Unanswerable("the file could not be read")
        if text is None:
            return []
        added = self._changed().get(rel)
        if added is None:
            return []
        scope = scope or "any"
        masked = text if scope == "any" else self._mask(rel, text, scope)
        if masked is None:
            raise _Unanswerable(f"no configured adapter can mask {scope} in this file")
        lines = masked.split("\n")
        if len(lines) != len(text.split("\n")):
            raise _Unanswerable("the lexical mask did not keep the file's lines")
        regex = re.compile(match or "")
        return [
            number for number, line in enumerate(lines, 1)
            if number in added and regex.search(line)
        ]

    def _current(self, rel: str) -> str:
        text = self._texts.get(rel, name=False)
        if text is _Texts._UNREAD:
            raise _Unanswerable("the file could not be read")
        if text is None:
            raise _Unanswerable("the file is not UTF-8 text, so it has no executable text")
        return text  # type: ignore[return-value]

    @staticmethod
    def _decoded(data: bytes | None, where: str) -> str:
        if data is None:
            raise _Unanswerable(f"the file could not be read at {where}")
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            raise _Unanswerable(
                f"the file is not UTF-8 text at {where}, so it has no executable text"
            ) from None

    def _changed(self) -> Mapping[str, Container[int]]:
        if self._lines is self._UNASKED:
            self._lines = self._facts().lines()
        if self._lines is None:
            raise _Unanswerable("the files and lines this change touched could not be read from git")
        return self._lines


class _Pairs(_ChangeFacts):
    """The ``pair`` form of ``cochange`` (DN-A4 to DN-A6).

    "If a file under ``applies_to`` changed in this way, did the files
    ``then`` names change too?" A file satisfies ``then`` only when it is in
    the changed set AND git shows it changed: the changed set alone holds
    declared files, and declaring a file is not changing it.
    """

    def __init__(
        self, history: History | None, texts: _Texts, mask: Mask, candidates: list[str]
    ) -> None:
        super().__init__(history, texts, mask)
        self._candidates = candidates

    def evaluate(self, rule: Guideline, rel: str, *, present: bool) -> list[Finding]:
        when, then = rule.check.when, rule.check.then
        if when is None or then is None:
            return []
        try:
            if not self._triggered(when, rel, present):
                return []
            missing = self._missing(then, rel)
        except _Unanswerable as why:
            return [_finding(rule, rel, "unanswerable", note=str(why))]
        if not missing:
            return []
        owed = " and ".join(missing) if then.shape != "any_of" else (
            "one of " + ", ".join(missing)
        )
        trigger = _TRIGGERS[when.change] + (
            f", with an added line in {when.scope} matching {when.match!r}" if when.match else ""
        )
        return [_finding(
            rule, rel, "new",
            note=f"{trigger}, and this change touches no {owed}",
            fix=(
                f"change {owed} in this change, as {rule.id} asks; a new file counts once "
                "it is declared (invariant session files add), staged or committed"
            ),
        )]

    # -- the trigger (DN-A6) ---------------------------------------------------------

    def _triggered(self, when: Trigger, rel: str, present: bool) -> bool:
        if when.change == "added" and not self._added(rel, present):
            return False
        if when.change == "executable" and not self.executable_changed(rel, present):
            return False
        return self._matched(when, rel, present) if when.match else True

    def _added(self, rel: str, present: bool) -> bool:
        return present and not self._existed(rel)

    def _matched(self, when: Trigger, rel: str, present: bool) -> bool:
        return present and bool(self.added_matches(rel, when.scope, when.match))

    # -- what must change with it (DN-A5) ----------------------------------------------

    def _missing(self, then: Requirement, rel: str) -> list[str]:
        changed = self._changed()
        touched = [path for path in self._candidates if path in changed]
        if then.shape == "each":
            derived = derive(then.template or "", rel)
            if derived is None:
                raise _Unanswerable(
                    f"then.each {then.template!r} derives no path inside the project from it"
                )
            return [] if derived in touched else [derived]
        unmet = [g for g in then.globs if not any(matches(p, g) for p in touched)]
        if then.shape == "any_of":
            return list(then.globs) if len(unmet) == len(then.globs) else []
        return unmet


#: How a finding states what triggered it.
_TRIGGERS = {
    "any": "this change touches it",
    "added": "it is new on this branch",
    "executable": "this change alters its executable code",
}


def _registry(rule: Guideline, rel: str, registry: Registry | None) -> list[Finding]:
    """The ``registry`` form (DN-A7, DN-A8): an open entry listing the file.

    The registry is read as the change leaves it, so the change that resolves
    a file strikes it from its entry, or resolves the entry, and the finding
    clears. Each open entry listing the file is one finding, at the outcome
    its class maps to, with the class's fix.
    """
    if registry is None:
        return [_finding(
            rule, rel, "unanswerable",
            note=f"the registry {rule.check.registry} was not read",
        )]
    outcomes, fixes = dict(rule.check.outcomes), dict(rule.check.fixes)
    found: list[Finding] = []
    for entry in registry.entries:
        if entry.status != "open" or rel not in entry.paths:
            continue
        found.append(Finding(
            rule=rule.id, kind=rule.check.kind,
            severity=outcomes.get(entry.cls, rule.severity), path=rel, status="new",
            note=f"listed in open entry {entry.id} ({entry.cls}) of {registry.path}",
            fix=fixes.get(entry.cls) or (
                f"resolve entry {entry.id} in this change, and strike {rel} from it in "
                f"{registry.path} or mark the entry resolved"
            ),
        ))
    return found


def _crosses(rule: Guideline, target: str) -> bool:
    """Does a reference to ``target`` break the rule's one polarity (DN-A3)?

    For a rule derived from the layer map, the target crosses when an outer
    layer holds it, so an outer layer's ``exclude`` counts (ADR-032 D2). For
    one derived from the plugins map, its own reading of the map decides
    (:data:`_PLUGIN_CROSSES`). Otherwise the list less its ``except`` does
    (ADR-033 D9).
    """
    if rule.layer is not None and rule.layer_map is not None:
        return any(layer.holds(target) for layer in rule.layer_map.outer_than(rule.layer))
    if rule.plugin_rule is not None:
        return _PLUGIN_CROSSES[rule.plugin_rule.name](rule.plugin_rule, target)
    if rule.check.forbid:
        return _listed(target, rule.check.forbid, rule.check.except_)
    return not _listed(target, rule.check.only, rule.check.except_)


def _listed(target: str, globs: Iterable[str], taken_back: Iterable[str]) -> bool:
    """Is ``target`` under one of ``globs`` and under none taken back?"""
    return any(matches(target, g) for g in globs) and not any(
        matches(target, g) for g in taken_back
    )


# -- the plugins map's import rules (ADR-033 D7, D9, D23; DEC_ADR_033_I2) --------------
#
# One function per derived rule (Strategy): whether a reference to a project
# file crosses the rule, a file's plug-in read through the map, so a plug-in's
# ``exclude`` counts on the target's side as it does on the source's.


def _host_crosses(derived: PluginRule, target: str) -> bool:
    """Host code imports no file a plug-in holds (D9)."""
    return bool(derived.block.holders(target))


def _root_crosses(derived: PluginRule, target: str) -> bool:
    """The composition root imports a plug-in's file only if it is its entry (D9)."""
    return any(
        not any(matches(target, glob) for glob in plugin.entry)
        for plugin in derived.block.holders(target)
    )


def _declared_crosses(derived: PluginRule, target: str) -> bool:
    """A plug-in imports its own files, the SDK surface less the capability
    surfaces it does not declare, those it declares, and what the plug-ins
    it requires make public (D7, D10, D23)."""
    block = derived.block
    own = block.by_id(derived.plugin or "")
    if own is None:
        return False
    holders = block.holders(target)
    if own in holders:
        return False
    if holders:
        return not any(
            held.id in own.requires and any(matches(target, g) for g in held.public())
            for held in holders
        )
    undeclared = [name for name in block.capabilities if name not in own.capabilities]
    if _listed(target, block.capability_globs(own.capabilities), ()):
        return False
    return not _listed(target, block.host.sdk_surface, block.capability_globs(undeclared))


_PLUGIN_CROSSES: dict[str, Callable[[PluginRule, str], bool]] = {
    HOST_IMPORTS_RULE: _host_crosses,
    ROOT_IMPORTS_RULE: _root_crosses,
    DECLARED_IMPORTS_RULE: _declared_crosses,
}


def _matched(
    rule: Guideline, rel: str, line: int, stamp: str, *, target: str | None = None
) -> Finding:
    exception = _fingerprint_exception(rule, rel, stamp)
    if exception is not None:
        return _finding(
            rule, rel, "excepted", line=line, fingerprint=stamp, target=target,
            note=exception.reason,
        )
    return _finding(rule, rel, "new", line=line, fingerprint=stamp, target=target)


def _finding(rule: Guideline, rel: str, status: str, **fields: Any) -> Finding:
    return Finding(
        rule=rule.id, kind=rule.check.kind, severity=rule.severity, path=rel,
        status=status, **fields,
    )


def _fingerprint_exception(
    rule: Guideline, rel: str, stamp: str
) -> GuidelineException | None:
    return next(
        (exc for exc in rule.exceptions if exc.fingerprint == stamp and matches(rel, exc.path)),
        None,
    )


# -- the mechanical N/A conditions (D5 item 5, DN-A12, A4 increment 2) --------------


@dataclass(frozen=True)
class NaAnswer:
    """The engine's answer to one mechanical N/A condition over a change.

    ``holds`` is ``True`` (the condition is true, so ``na`` stands), ``False``
    (it is false, and ``reason`` names each file and line that makes it so)
    or ``None`` (unanswerable, and ``reason`` names why). False is definite:
    a file nothing could answer for cannot make it true again.
    """

    rule: str
    condition: str
    holds: bool | None
    reason: str = ""
    #: The rule's files it was asked over (DN-3), sorted.
    files: tuple[str, ...] = ()
    #: Those that are not UTF-8 text, which no added line can match.
    not_text: tuple[str, ...] = ()

    def describe(self) -> str:
        if self.holds is True:
            return f"{self.condition} holds"
        verdict = "false" if self.holds is False else "unanswerable"
        return f"{self.condition} is {verdict}: {self.reason}"


def na_answer(
    rule: Guideline,
    condition: NaCondition,
    files: Iterable[str],
    *,
    read: Read,
    mask: Mask,
    history: History | None,
) -> NaAnswer:
    """Is a mechanical N/A condition true over the change (D5 item 5)?

    ``files`` is the changed files present in the tree, project-relative; the
    rule's files are those of them the change meets the rule through
    (:func:`meets`, DN-3). Two conditions exist (DN-A12):

    - ``no_added_match``: no line the change added to a rule file matches the
      regex, through the mask its ``in`` names, line by line as a pattern is
      (DN-2). A file git shows unchanged added nothing, and a file that is not
      text has no line to match and is named.
    - ``no_executable_change``: no rule file's executable text differs
      between the merge base and the tree, through the adapters'
      ``executable_text``; a new file is compared with an empty one.

    Every fact comes from the same reading the cochange ``pair`` trigger
    uses, so "its executable code changed" means one thing in both. Each
    file is read once. A claim is not the engine's to answer.
    """
    rel_files = tuple(sorted({rel for rel in files if meets(rule, rel)}))

    def answer(holds: bool | None, reason: str = "", not_text: Iterable[str] = ()) -> NaAnswer:
        return NaAnswer(rule.id, condition.id, holds, reason, rel_files, tuple(not_text))

    if condition.mechanical is None:
        return answer(None, f"{condition.id} is a claim, which the engine does not answer")
    texts = _Texts(read)
    change = _ChangeFacts(history, texts, mask)
    against: list[str] = []
    unanswerable: list[str] = []
    for rel in rel_files:
        try:
            if condition.mechanical == "no_executable_change":
                if change.executable_changed(rel, present=True):
                    against.append(f"{rel} changes executable code")
            else:
                against.extend(
                    f"{rel}:{number}"
                    for number in change.added_matches(rel, condition.scope, condition.match)
                )
        except _Unanswerable as why:
            unanswerable.append(f"{rel}: {why}")
    not_text = sorted(texts.not_text)
    if against:
        found = (
            "this change adds a line matching "
            f"{condition.match!r} in {condition.scope or 'any'} at " + ", ".join(against)
            if condition.mechanical == "no_added_match" else "; ".join(against)
        )
        rest = f"; and unanswerable: {'; '.join(unanswerable)}" if unanswerable else ""
        return answer(False, found + rest, not_text)
    if unanswerable:
        return answer(None, "; ".join(unanswerable), not_text)
    return answer(True, not_text=not_text)


# -- the ratchet (D6, ruling 5) ------------------------------------------------------

#: A finding's key in a baseline: (rule, path, fingerprint).
Key = tuple[str, str, str]


@dataclass(frozen=True)
class Stale:
    """Recorded entries of a touched file that no finding holds any more."""

    rule: str
    path: str
    fingerprint: str
    recorded: int
    found: int

    def describe(self) -> str:
        return (
            f"{self.rule} {self.path} {self.fingerprint} "
            f"(recorded {self.recorded}, found {self.found})"
        )


@dataclass(frozen=True)
class Ratcheted:
    """The findings with the baseline applied, and what it holds that is stale."""

    findings: tuple[Finding, ...]
    stale: tuple[Stale, ...] = ()


def ratchet(
    found: Iterable[Finding], entries: Iterable[BaselineEntry], touched: Collection[str]
) -> Ratcheted:
    """Apply a baseline to the findings of the changed files (D6).

    For each touched file and rule, F findings of one (rule, path,
    fingerprint) against an entry recording N give min(F, N) baselined, the
    first in file order, and F - N new when F > N. The findings carry the same
    fingerprint, so which of them is the pre-existing one cannot be told;
    file order is the one answer that does not depend on anything else. An
    entry protects its finding whether or not the change touches the file
    (ruling 5): only changed files are scanned, so every finding here is in a
    touched file, and it is baselined all the same.

    N - F is stale when N > F, for an entry whose path the change touched
    (:func:`touches`: the file, or a file under the folder it names).
    An entry for a file nobody touched is never stale here, because nobody
    looked. A (rule, path) with an unanswerable finding has no stale entries:
    nothing could say what the file holds. Only a new, fingerprinted finding
    is ever baselined, so an excepted finding consumes no entry, and a
    cochange finding, which has no fingerprint, is never baselined (DN-4).
    """
    budget = {entry.key: entry.count for entry in entries}
    recorded = dict(budget)
    result: list[Finding] = []
    seen: dict[Key, int] = {}
    unknown: set[tuple[str, str]] = set()
    for finding in found:
        if finding.status == "unanswerable":
            unknown.add((finding.rule, finding.path))
        key = _key(finding)
        if key is None:
            result.append(finding)
            continue
        seen[key] = seen.get(key, 0) + 1
        if budget.get(key, 0) > 0:
            budget[key] -= 1
            finding = replace(finding, status="baselined")
        result.append(finding)
    stale = tuple(
        Stale(rule, path, stamp, count, seen.get((rule, path, stamp), 0))
        for (rule, path, stamp), count in recorded.items()
        if touches(path, touched)
        and (rule, path) not in unknown
        and count > seen.get((rule, path, stamp), 0)
    )
    return Ratcheted(findings=tuple(result), stale=stale)


@dataclass(frozen=True)
class Growth:
    """A (rule, path, fingerprint) the change's baseline holds more of than
    the base branch's copy: an added entry (``before`` 0) or a raised count."""

    rule: str
    path: str
    fingerprint: str
    before: int
    after: int

    def describe(self) -> str:
        if self.before == 0:
            return f"added {self.rule} {self.path} {self.fingerprint} (count {self.after})"
        return (
            f"raised {self.rule} {self.path} {self.fingerprint} "
            f"from {self.before} to {self.after}"
        )


def growth(
    base: Iterable[BaselineEntry],
    tip: Iterable[BaselineEntry],
    renames: Mapping[str, str] | None = None,
) -> tuple[Growth, ...]:
    """Every (rule, path, fingerprint) the tip's baseline holds more of than
    the base's (D6, "Only shrinks"), in the tip's order.

    An entry follows a rename (DN-7): both sides are keyed by where the path
    ends up, so an entry the change moved with its file compares with the
    one the base held at the old path, and an entry left behind at the old
    path shares that one budget rather than doubling it. A move is accepted
    while rule, fingerprint and count do not grow. Deleting an entry, or
    lowering a count, is shrinking and is never growth.

    Which growth is admitted (DN-6) needs the rulesets, and is the caller's.
    """
    moved = dict(renames or {})

    def landed(entry: BaselineEntry) -> Key:
        return (entry.rule, moved.get(entry.path, entry.path), entry.fingerprint)

    budget: dict[Key, int] = {}
    for entry in base:
        budget[landed(entry)] = budget.get(landed(entry), 0) + entry.count
    held: dict[Key, int] = {}
    for entry in tip:
        held[landed(entry)] = held.get(landed(entry), 0) + entry.count
    return tuple(
        Growth(*key, before=budget.get(key, 0), after=count)
        for key, count in held.items()
        if count > budget.get(key, 0)
    )


def counted(found: Iterable[Finding]) -> dict[Key, int]:
    """How many new, fingerprinted findings each (rule, path, fingerprint) has.

    What ``guidelines baseline --record`` writes and ``--prune`` compares a
    recorded count with.
    """
    counts: dict[Key, int] = {}
    for finding in found:
        key = _key(finding)
        if key is not None:
            counts[key] = counts.get(key, 0) + 1
    return counts


def _key(finding: Finding) -> Key | None:
    """The baseline key of a finding a baseline can hold, else ``None``."""
    if finding.status != "new" or finding.fingerprint is None:
        return None
    return (finding.rule, finding.path, finding.fingerprint)
