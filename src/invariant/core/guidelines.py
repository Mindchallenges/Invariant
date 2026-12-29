"""The guidelines ruleset: its model, its schema and its validation.

A project declares its coding guidelines in one YAML ruleset (ADR-012 D3,
rulings 1 and 2), named by ``guidelines.ruleset``. Its documented place is
:func:`ruleset_location`, ``<docs project>/guidelines/ruleset.yaml``:
``invariant-docs/guidelines/ruleset.yaml`` for a new project (ADR-020 D10),
``docs/guidelines/ruleset.yaml`` for invariant and every project whose docs
project is ``docs/`` (ADR-012 ruling 1). This module
reads one and refuses it whole, naming every problem, when it does not
validate. ``core/rules`` asks it through ``guidelines.ruleset_valid``; later
increments add what is rendered from it, what is checked against it and the
verdicts recorded about it.

Refused whole, never read in part. A rule dropped because one of its keys was
misspelled stops being enforced with nothing to say so, which is the
grandfathered record the coverage baseline already refuses to read. So every
problem is collected and the ruleset either loads with all of them absent or
does not load at all.

Schema versions 1, 2 and 3 are read (ADR-032 D2, increment 1a; ADR-033 D1,
increment 1); a version this build does not read is refused by its version
alone. Every one of the five
check kinds is validated (D4, and the check-kind amendment's rulings DN-A1 to
DN-A14):

- ``engine``, a pointer at a registered rule, so a guideline that restates a
  gate the engine already runs has no second implementation;
- ``pattern`` with the ``regex`` engine;
- ``boundary`` with the ``imports`` engine, as a ``forbid`` deny-list or an
  allow-only ``only`` list, exactly one of the two; or, in version 2, with the
  ``fitness`` engine, naming a project's own ``test`` (ADR-032 D3);
- ``cochange``, in an explicit ``pair`` or ``registry`` form. A registry is a
  file of invariant's own format, and it is read whole or refused as part of
  the ruleset (DN-A9), so it is resolved against the project tree the caller
  hands in;
- ``judgement``, with its evidence, its citation scope and its declared N/A
  conditions.

Version 2 adds the layer map, from which one direction rule per layer is
derived at load (``layers.<id>-depends-inward``), on the layer's evidence:
``imports``, ``fitness`` with the block's ``test``, or judgement; the ``owner``, ``ruled`` and
``origin`` rule keys, with ADR-032 D7's two load-time refusals on an
``owner: user`` rule; and the pattern catalogue a ruleset names, a file of
invariant's own format read whole or refused with the ruleset, as a registry
is, and rendered beside the rules page (``render_patterns``).

Version 3 adds the ``plugins`` block (ADR-033 D2, DEC_ADR_033_I1): the
plug-in map, the host's side, the kit, tiers, build profiles and the rest,
read into ``PluginMap`` and validated across its parts (requirements and their
cycles, slots, entitlements, profiles, semantic-version ranges), refused whole
with the ruleset. An empty map is a load note. A filled one derives the import
rules (DEC_ADR_033_I2): the host's, the composition root's and one
``imports-declared`` per in-repo plug-in, on the block's evidence, the host's
applying to the project's source globs the caller hands in; a globbed
composition root is compared with the plug-ins over the tree's files when the
caller hands a way to list them. Version 3 also reads a boundary list's
``except``, the globs taken back out of it.

``syntax`` and ``symbols`` are deferred engines (ruling 3): a rule needing one
is written as ``judgement`` until it ships. Nothing here evaluates a check:
A3 evaluates the mechanical kinds and A4 the verdicts.

It also renders the human checklist (A2 increment 3): text in the project's
``docs.format`` whose first line is a managed marker holding the digest of
everything after it, so a hand edit is detectable without re-rendering
(ruling DN-B). Rendering is pure; writing the file is ``domains/guidelines``'.
In a sphinx-needs docs project it renders the rules as needs too (ADR-018
D12, ``render_rule_needs``): one need of the ``rule`` role's type per rule,
its id the rule id as a need id (``rule_need_id``), and the need ids in its
``links`` and ``amended[].adr`` as ``decided_by``. Two rule ids that would
give one need id are refused at load.

And it renders the managed block an instruction file carries (A2 increment
4): one block, ``guidelines/index``, holding the rule index and the
``always`` rules, capped (ruling DN-C). The block sits between a begin and an
end marker, the begin marker holds the digest of the body, and everything
outside the pair is the project's. Reading the pairs back, and refusing a
malformed one by line, is here too; deciding whether to write is not.

This module is pure apart from reading the ruleset and the registries and
catalogue it names. It takes the registered rule ids as a parameter rather than importing
``core/rules``, which imports it.
"""

from __future__ import annotations

import copy
import hashlib
import json
import operator
import posixpath
import re
import string
import textwrap
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, fields, is_dataclass, replace
from datetime import date
from difflib import get_close_matches
from itertools import chain
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from . import needs as needs_reader
from . import pages as page_reader
from . import routes, yamlread
from .errors import InvariantError
from .manifest import glob_matches, project_relative
from .routes import Refusal, Returns

#: The schema versions this build reads, and the newest of them (ADR-032 D2;
#: version 3 is ADR-033 D1's, the plugins block).
RULESET_VERSIONS = (1, 2, 3)
RULESET_VERSION = RULESET_VERSIONS[-1]

#: Every check kind (D4), and the ones this build can validate. A kind outside
#: the second set is refused, never waved through. Version 3 adds the two tree
#: kinds (ADR-033 D5, D6; DEC_ADR_033_I3): ``exists`` (a file under a root
#: matches one of some globs) and ``listed`` (the ids a file names equal a
#: set), which judge the tree a change leaves rather than a changed file's
#: lines.
TREE_KINDS = ("exists", "listed")
KINDS = ("engine", "pattern", "boundary", "cochange", "judgement", *TREE_KINDS)
VALIDATED_KINDS = frozenset(KINDS)
#: The kinds only a derivation writes, never a ruleset. Each judges the map
#: alone, so, like the tree kinds, it is asked once per rule and baselined:
#: ``declared`` (ADR-033 D3, DEC_ADR_033_I4), one finding at its ``root``
#: where the map declares no removal-test selector; ``ranged`` (D22,
#: DEC_ADR_033_I5), a plug-in's sdk range missing or excluding the SDK's
#: version; ``approved`` (D23), an external plug-in's declared capabilities
#: the user has not approved. ``semver`` (D22) is derived only too, but it is
#: answered from the SDK's compat test run, as a fitness boundary is, so it
#: is asked per changed file and never baselined. A written check naming any
#: of them is an unknown kind.
DERIVED_TREE_KINDS = ("declared", "ranged", "approved")
SEMVER_KIND = "semver"
DERIVED_KINDS = (*DERIVED_TREE_KINDS, SEMVER_KIND)

#: The state roles a rule can belong to (D7).
PHASES = ("design", "review", "landing", "always")
SEVERITIES = ("blocker", "warn")
#: A version-2 rule or map may also be ``off``: paused, kept in the ruleset,
#: never evaluated (ADR-032 ruling 13). Ranked for what lowers what.
OFF = "off"
RULE_SEVERITIES = (*SEVERITIES, OFF)
SEVERITY_RANK = {"blocker": 2, "warn": 1, OFF: 0}

#: What a pattern's regex runs over, once the adapter's lexical mask applies (D4).
PATTERN_SCOPES = ("code", "comments", "strings", "any")
#: The scopes only an adapter's mask can answer; ``any`` reads the text whole.
MASKED_SCOPES = ("code", "comments", "strings")
#: A pattern's engines: ``regex`` over a file's (masked) lines, and ``markers``
#: (ADR-041 D7), the markers an adapter reads, counted against the merge base.
#: Each is one :class:`Engine` in :data:`ENGINES` (DEC_ADR_041_I6).
REGEX = "regex"
MARKERS = "markers"
#: The kinds of marker a ``markers`` check may name: a closed vocabulary, so a
#: misspelt kind is refused rather than loading as a rule that never fires.
MARKER_KINDS = ("suppression", "coverage_ignore", "update_goldens")
#: The adapters that offer ``markers``, named where a refusal says who would.
MARKERS_ADAPTERS = "dart or flutter"
#: Engines v1 refuses everywhere (ruling 3).
DEFERRED_ENGINES = ("syntax", "symbols")
#: A boundary is the import graph in v1 (ruling 3, DN-A14), stated as a
#: deny-list or an allow-only list, exactly one of the two (DN-A3). Version 2
#: adds ``fitness`` (ADR-032 D3): a project's own test, named by its ``test``
#: selector in place of either list, answered from the pipeline's recorded
#: runs and so by no adapter.
IMPORTS = "imports"
FITNESS = "fitness"
BOUNDARY_LISTS = ("forbid", "only")
#: The adapters that offer ``imports``, named where a refusal says who would.
IMPORTS_ADAPTERS = "python, dart, flutter or node"

#: A cochange names its form (DN-A4), what about a file triggers it (DN-A6)
#: and exactly one shape of what must change with it (DN-A5).
COCHANGE_FORMS = ("pair", "registry")
CHANGES = ("any", "added", "executable")
THEN_SHAPES = ("all_of", "any_of", "each")
TEMPLATE_TOKENS = ("path", "dir", "name", "stem", "suffix")

#: The registry file's own schema (DN-A7). Only an open entry produces a
#: finding (DN-A8).
REGISTRY_VERSION = 1
REGISTRY_STATUSES = ("open", "resolved")

#: What a judgement verdict must rest on (DN-A10), where its citations may lie
#: (DN-A11), and the N/A conditions the engine answers itself (DN-A12).
EVIDENCE = ("citation", "test", "either", "both")
VERDICT_SCOPES = ("diff", "file")
MECHANICAL_CONDITIONS = ("no_added_match", "no_executable_change")

#: Who may except, loosen or reword a rule (ADR-032 D7): the project's agents
#: and people, or the user alone.
OWNERS = ("project", "user")

#: The kind of fix a rule's fail needs (ADR-040 D7, ruling 4): ``design`` goes
#: back to the design role, documents first; ``local`` is fixed by the lander.
FIX_KINDS = ("design", "local")
#: The families whose fails are design fixes where a rule declares no ``fix``;
#: every other family's are local. A rule's family is its id up to the first dot.
DESIGN_FAMILIES = frozenset({"layers", "solid", "patterns", "docs", "plugins"})

#: The layer map's evidence (ADR-032 D3): the import graph, a project's own
#: fitness test (with the block's ``test``), or a cited judgement where no
#: adapter reads the graph.
LAYER_EVIDENCE = (IMPORTS, FITNESS, "judgement")
#: The section every rule derived from the layer map sits in, declared for
#: them when the ruleset does not declare it.
LAYERS_SECTION = "layers"
LAYERS_SECTION_TITLE = "Layers"
#: The layer map's defaults (ADR-032 D2).
LAYER_SEVERITY = "blocker"
LAYER_PHASES = ("design", "review", "landing")

#: The plugins block's defaults and vocabularies (ADR-033 D2, D18, D19, D3;
#: DEC_ADR_033_I1). A plug-in, tier, profile, slot and kit-part id is lowercase
#: letters and digits in hyphen-joined runs; a plug-in's own slot and
#: entitlement is its id, the separator, and such a run.
PLUGINS_SEVERITY = "blocker"
PLUGIN_EVIDENCE = LAYER_EVIDENCE
DATA_POLICIES = ("dormant", "none")
IMPLIED_PROFILES = ("all", "none")
REMOVAL_FIELDS = ("plugin", "mode", "profile")
REMOVAL_REQUIRED = ("plugin", "mode")
#: The block's tier keys, each named once: a project's product tiers
#: (entitlement bundles, D17) and a build profile's tier (D19), which share
#: only a word with the agent-tier vocabulary core never reads (ADR-012 D11).
PLUGIN_TIERS_KEY = "tiers"
PROFILE_TIER_KEY = "tier"
PRESENCE_KEY = "presence"
REGISTRY_KINDS = (PRESENCE_KEY, PLUGIN_TIERS_KEY)
_PLUGIN_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
#: The rules derived from a filled map (ADR-033 D7, D9; DEC_ADR_033_I2): their
#: section, phases and names. A per-plug-in rule's id is ``plugins.<id>.<name>``,
#: a host-wide one's ``plugins.<name>``.
PLUGINS_SECTION = "plugins"
PLUGINS_SECTION_TITLE = "Plug-ins"
PLUGIN_PHASES = LAYER_PHASES
#: ``plugins.flags-only-narrow``'s phases (ADR-033 D24).
FLAGS_PHASES = ("design", "review")
HOST_IMPORTS_RULE = "host-imports-entry-only"
ROOT_IMPORTS_RULE = "composition-root-entry-only"
DECLARED_IMPORTS_RULE = "imports-declared"
#: The structure rules' names (ADR-033 D5, D6, D9, D14; DEC_ADR_033_I3): a
#: kit part's and a namespace's rule is the prefix and the part or kind.
ENTRY_RULE = "entry"
KIT_RULE = "kit-"
NAMESPACE_RULE = "namespace-"
PRESENCE_RULE = "presence-registry"
TIER_RULE = "tier-registry"
#: The removal proof (ADR-033 D3, D16, D19; DEC_ADR_033_I4): the derived
#: rule's name and the modes a selector's ``{mode}`` takes.
REMOVAL_TEST_RULE = "removal-test"
#: The user's rulings and the SDK's semver (ADR-033 D22, D23, D24;
#: DEC_ADR_033_I5).
SDK_RANGE_RULE = "sdk-range"
APPROVED_RULE = "approved"
SDK_SEMVER_RULE = "sdk-semver"
FLAGS_RULE = "flags-only-narrow"
ABSENT, LOCKED, EMPTY, PROFILE = "absent", "locked", "empty", "profile"
#: The run proving a required plug-in's code builds with its surfaces off
#: (ADR-033 D28, ruling 28).
RESOLVED = "resolved"
#: Each registry's derived rule and what the rule and the pages call it.
REGISTRY_RULES = {
    PRESENCE_KEY: (PRESENCE_RULE, "presence registry"),
    PLUGIN_TIERS_KEY: (TIER_RULE, "tier registry"),
}

#: The pattern catalogue's own schema (ADR-032 D5).
CATALOGUE_VERSION = 1
PATTERN_FAMILIES = ("creational", "structural", "behavioural", "enterprise", "domain")

#: The digest a template's ``origin`` holds until :func:`stamp_origins` fills it.
ORIGIN_PLACEHOLDER = "000000000000"

#: The length every persisted hash is written in (BUG_090), and the shape of an
#: exception's optional line fingerprint (D6).
DIGEST_LENGTH = 12
_FINGERPRINT = re.compile(r"[0-9a-f]{12}")
_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

#: The folder the guidelines files sit in, inside the docs project
#: (ADR-020 D10), and the ruleset's own name there.
GUIDELINES_DIR = "guidelines"
RULESET_NAME = "ruleset.yaml"


def ruleset_location(docs_folder: str, name: str = RULESET_NAME) -> str:
    """Where a guidelines file belongs: ``<docs_folder>/guidelines/<name>``.

    ``docs_folder`` is the docs project's folder, project-relative
    (``core/needs.docs_folder``). The ruleset by default; ``name`` places a
    baseline or a registry beside it. A documented place, never a load-time
    default: ``guidelines.ruleset`` null still means no guidelines (D13).
    """
    return posixpath.join(docs_folder, GUIDELINES_DIR, name)


#: The generated checklist's suffix for each ``docs.format`` it can be written
#: in (ruling DN-B). A null ``guidelines.checklist`` is ``checklist`` plus this
#: suffix, beside the ruleset.
CHECKLIST_SUFFIXES = {"markdown": ".md", "sphinx": ".rst"}

#: The managed marker on a generated file's first line, per format (DN-B). It
#: holds the digest of every byte after that line.
_MARKERS = {
    "markdown": re.compile(r"<!-- invariant-managed: ([0-9a-f]{12}) -->"),
    "sphinx": re.compile(r"\.\. invariant-managed: ([0-9a-f]{12})"),
}
_NO_WHITESPACE = re.compile(r"\S+")

_TOP_KEYS = frozenset({"version", "sections", "rules"})
_TOP_KEYS_V2 = _TOP_KEYS | {"layers", "catalogue", "retired"}
_TOP_KEYS_V3 = _TOP_KEYS_V2 | {"plugins"}
_SECTION_KEYS = frozenset({"id", "title"})
_RULE_REQUIRED = (
    "id", "section", "title", "statement", "severity", "phases", "applies_to", "check",
)
_RULE_OPTIONAL = frozenset({"exceptions", "rationale", "links", "amended"})
_RULE_OPTIONAL_V2 = _RULE_OPTIONAL | {"owner", "ruled", "origin", "fix"}
_EXCEPTION_REQUIRED = ("path", "reason")
_EXCEPTION_OPTIONAL = frozenset({"fingerprint"})
_EXCEPTION_OPTIONAL_V2 = _EXCEPTION_OPTIONAL | {"ruled"}
_RULED_KEYS = ("by", "date", "reason")
#: A ruled entry's optional fourth key: the signed record's id (ADR-037 D4).
RULED_SIGNED = "signed"
_ORIGIN_KEYS = ("set", "version", "digest")
_LAYERS_KEYS = frozenset(
    {"map", "severity", "phases", "evidence", "test", "owner", "ruled", "origin"}
)
_LAYER_REQUIRED = ("id", "title", "paths")
_LAYER_OPTIONAL = frozenset({"exclude", "exceptions"})
_PLUGINS_KEYS = frozenset({
    "map", "owner", "origin", "ruled", "severity", "evidence", "test", "host", "kit",
    "namespaces",
    "separator", "registries", "capabilities", "capability_surfaces", PLUGIN_TIERS_KEY,
    "build_profiles", "removal_test",
})
_HOST_KEYS = frozenset({"composition_root", "sdk", "ports", "slots"})
_SDK_KEYS = frozenset({"surface", "version", "compat_test"})
_PORTS_KEYS = frozenset({"entitlements", "flags"})
_PLUGIN_KEYS = frozenset({
    "id", "title", "root", "paths", "exclude", "entry", "surface", "requires", "extends",
    "sdk", "entitlements", "runtime_only", "capabilities", "contributes", "offers", "data",
    "removal_test", "kit_skip", "ruled", "essential", "source", "approved",
})
_PROFILE_KEYS = frozenset({"id", "plugins", "resolves", PROFILE_TIER_KEY})
#: What an external plug-in has none of: its paths' and its kit's keys (D20).
_IN_REPO_ONLY = ("root", "paths", "exclude", "kit_skip")
_DATA_KEYS = frozenset({"on_remove", "on_lock", "migrations"})
_CATALOGUE_TOP_KEYS = frozenset({"version", "patterns"})
_PATTERN_KEYS = ("id", "name", "family", "intent", "use_when", "avoid_when")
_AMENDED_REQUIRED = ("on", "note")
_AMENDED_OPTIONAL = frozenset({"adr"})
#: Per kind, its required keys and its optional ones. A cochange adds the
#: keys of its form once the form is known (DN-A4).
_CHECK_KEYS: dict[str, tuple[tuple[str, ...], frozenset[str]]] = {
    "engine": (("kind", "rule"), frozenset()),
    "pattern": (("kind", "engine"), frozenset()),
    "boundary": (("kind", "engine"), frozenset(BOUNDARY_LISTS)),
    "cochange": (("kind", "form"), frozenset()),
    "judgement": (("kind", "evidence", "scope"), frozenset({"not_applicable_when"})),
    "exists": (("kind", "root", "globs"), frozenset()),
    "listed": (("kind", "file", "entry", "ids"), frozenset()),
}
_FORM_KEYS: dict[str, tuple[tuple[str, ...], frozenset[str]]] = {
    "pair": (("when", "then"), frozenset()),
    "registry": (("registry", "outcomes"), frozenset({"fixes"})),
}
_WHEN_KEYS = frozenset({"change", "match", "in"})
_CONDITION_KEYS = frozenset({"id", "claim", "mechanical"})
_NO_ADDED_MATCH_KEYS = ("in", "match")
_REGISTRY_TOP_KEYS = frozenset({"version", "entries"})
_ENTRY_REQUIRED = ("id", "paths", "status", "class")
_ENTRY_OPTIONAL = frozenset({"note"})
_GLOB_CHARS = frozenset("*?[")


class RulesetError(InvariantError):
    """A ruleset that cannot be read, or does not validate. Every problem is named."""

    def __init__(self, problems: Iterable[str]) -> None:
        self.problems = tuple(problems)
        super().__init__(
            f"the ruleset has {len(self.problems)} problem(s): " + "; ".join(self.problems)
        )


@dataclass(frozen=True)
class Section:
    id: str
    title: str


@dataclass(frozen=True)
class Trigger:
    """A pair cochange's ``when`` (DN-A6). ``match`` and ``scope`` (the
    ruleset's ``in``) narrow it to a file where an added line matches."""

    change: str
    scope: str | None = None
    match: str | None = None


@dataclass(frozen=True)
class Requirement:
    """A pair cochange's ``then``: exactly one shape (DN-A5). ``all_of`` and
    ``any_of`` carry globs, and ``each`` carries a path template."""

    shape: str
    globs: tuple[str, ...] = ()
    template: str | None = None


@dataclass(frozen=True)
class NaCondition:
    """A judgement rule's declared N/A condition (D5, DN-A12). Either a
    ``claim`` the agent picks by id, or a ``mechanical`` test the engine
    answers itself: ``no_added_match`` (with ``scope`` and ``match``) or
    ``no_executable_change``."""

    id: str
    claim: str | None = None
    mechanical: str | None = None
    scope: str | None = None
    match: str | None = None


@dataclass(frozen=True)
class Check:
    """How a guideline is checked. Only the fields of its kind are set."""

    kind: str
    rule: str | None = None
    engine: str | None = None
    #: The ruleset's ``in``: code, comments, strings or any.
    scope: str | None = None
    match: str | None = None
    #: A boundary's deny-list or allow-only list; exactly one is non-empty
    #: on ``imports``, and neither on ``fitness``, which names its ``test``.
    forbid: tuple[str, ...] = ()
    only: tuple[str, ...] = ()
    #: Globs taken back out of ``forbid`` or ``only`` (version 3, ADR-033 D9).
    except_: tuple[str, ...] = ()
    #: The external packages (:func:`package_key` spellings) a boundary
    #: forbids; only a rule derived from the plugins map names any (D20).
    packages: tuple[str, ...] = ()
    test: str | None = None
    #: A cochange's form, and the keys of that form.
    form: str | None = None
    when: Trigger | None = None
    then: Requirement | None = None
    registry: str | None = None
    #: (class, blocker | warn) and (class, fix) pairs, in declared order.
    outcomes: tuple[tuple[str, str], ...] = ()
    fixes: tuple[tuple[str, str], ...] = ()
    #: A judgement's evidence and the ruleset's ``scope`` (diff or file).
    evidence: str | None = None
    verdict_scope: str | None = None
    not_applicable_when: tuple[NaCondition, ...] = ()
    #: An ``exists`` check's folder and its globs, relative to it; a
    #: ``listed`` check's files, each with its entry expression (group
    #: ``id``), and the ids they must name together (version 3,
    #: DEC_ADR_033_I3). A written rule has one file; the presence registry
    #: may be several (DEC_ADR_045_I1).
    root: str | None = None
    globs: tuple[str, ...] = ()
    files: tuple[PluginRegistry, ...] = ()
    ids: tuple[str, ...] = ()
    #: A ``declared`` check (derived only, DEC_ADR_033_I4) reads ``root``,
    #: where its finding sits, and ``test``, the selector the map declares,
    #: ``None`` where it declares none. A ``ranged`` check (derived only,
    #: DEC_ADR_033_I5) reads ``root`` and ``version``, the SDK's version its
    #: plug-in's range must admit; an ``approved`` one ``root`` and ``ids``,
    #: the capabilities its plug-in declares; a ``semver`` one ``test``, the
    #: SDK's compat test.
    version: str | None = None
    #: What a pattern's group ``key`` must start with: a match whose key does
    #: not is the finding. Only a namespace rule derived from the plugins map
    #: sets it (ADR-033 D14, DEC_ADR_033_I3).
    key_prefix: str | None = None
    #: The marker kinds a ``markers`` pattern counts (ADR-041 D7).
    markers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Engine:
    """One engine of a ``pattern`` or ``boundary`` check: everything the
    engine-blind sites ask of it, in one place (the user's ruling of
    2026-12-15, DEC_ADR_041_I6; ``patterns.rst#gof.strategy``).

    The reader adds ``required`` and ``optional`` to its kind's keys and
    builds the check through ``read``; where ``needs`` names an adapter
    question no configured adapter offers, ``unoffered`` is the refusal.
    ``summary`` is the check's line on the checklist, ``unbaselined`` why no
    baseline holds the engine's findings (``None`` where one can),
    ``advised_at_edit`` whether one edit alone can be judged by it, and
    ``returns`` whether a finding let through comes back (ADR-044 D3), which
    has no default, so an engine that does not say it cannot be made. A new
    engine is one entry in :data:`ENGINES` and one evaluator in
    ``core/findings``; no site names it.
    """

    name: str
    kind: str
    read: Callable[[_Reader, str, Mapping, tuple[str, ...]], Check]
    summary: Callable[[Check, Callable[[str], str]], str]
    returns: Returns
    required: tuple[str, ...] = ()
    optional: frozenset[str] = frozenset()
    needs: str | None = None
    unoffered: str = ""
    unbaselined: str | None = None
    advised_at_edit: bool = True


def engines_of(kind: str) -> tuple[str, ...]:
    """The engines of ``kind`` this build reads, in :data:`ENGINES`' order."""
    return tuple(name for name, engine in ENGINES.items() if engine.kind == kind)


def engine_of(kind: str, name: str | None) -> Engine:
    """The :class:`Engine` a ``kind`` check on ``name`` reads as: its own, or,
    for a name :data:`ENGINES` lacks or holds for another kind, the kind's
    first engine, as an unknown engine has always been read once its refusal
    is recorded."""
    engine = ENGINES.get(name or "")
    if engine is not None and engine.kind == kind:
        return engine
    return ENGINES[engines_of(kind)[0]]


@dataclass(frozen=True)
class Ruling:
    """The user's ruling on a rule or an exception (ADR-032 D7, ADR-021 D6's
    shape): who ruled, on which day (ISO), and why."""

    by: str
    date: str
    reason: str
    #: The signed record's id when the ruling was signed on the oracle page
    #: rather than confirmed at a terminal (ADR-037 D4); counts the same.
    signed: str | None = None


@dataclass(frozen=True)
class Origin:
    """Where a default rule was copied from (ADR-032 D8): the defaults' set
    and version, and :func:`origin_digest` of the rule as copied."""

    set: str
    version: int
    digest: str


@dataclass(frozen=True)
class GuidelineException:
    """A reasoned, path-scoped exception (D4). Never silent: a later
    increment names every one that applied."""

    path: str
    reason: str
    fingerprint: str | None = None
    #: The user's ruling, which an exception on an ``owner: user`` rule needs.
    ruled: Ruling | None = None


@dataclass(frozen=True)
class Layer:
    """One layer of the map (ADR-032 D2): the files ``paths`` names, less
    those ``exclude`` names."""

    id: str
    title: str
    paths: tuple[str, ...]
    exclude: tuple[str, ...] = ()
    exceptions: tuple[GuidelineException, ...] = ()

    def holds(self, rel: str) -> bool:
        """Is ``rel`` in this layer: under ``paths`` and outside ``exclude``?"""
        return _within(rel, self.paths, self.exclude)


@dataclass(frozen=True)
class LayerMap:
    """The ruleset's ``layers`` block, innermost layer first (ADR-032 D2)."""

    layers: tuple[Layer, ...]
    severity: str = LAYER_SEVERITY
    phases: tuple[str, ...] = LAYER_PHASES
    evidence: str = IMPORTS
    #: The fitness test's selector, set exactly when ``evidence`` is fitness.
    test: str | None = None
    owner: str = "project"
    ruled: Ruling | None = None
    origin: Origin | None = None

    def layers_of(self, rel: str) -> tuple[Layer, ...]:
        """Every layer holding ``rel``: one, none, or more (a map to fix)."""
        return tuple(layer for layer in self.layers if layer.holds(rel))

    def outer_than(self, layer_id: str) -> tuple[Layer, ...]:
        """The layers outside the one named, innermost first."""
        ids = [layer.id for layer in self.layers]
        return self.layers[ids.index(layer_id) + 1 :] if layer_id in ids else ()

    def title_of(self, layer_id: str) -> str:
        return next((layer.title for layer in self.layers if layer.id == layer_id), layer_id)


@dataclass(frozen=True)
class Amendment:
    on: str
    note: str
    adr: str | None = None


@dataclass(frozen=True)
class Guideline:
    """One rule of the project's ruleset. Not a registry rule: the registry
    stays fixed, and a guideline is answered by its family gate (D12)."""

    id: str
    section: str
    title: str
    statement: str
    severity: str
    phases: tuple[str, ...]
    applies_to: tuple[str, ...]
    check: Check
    exceptions: tuple[GuidelineException, ...] = ()
    rationale: str = ""
    links: tuple[str, ...] = ()
    amended: tuple[Amendment, ...] = ()
    #: Globs taken out of ``applies_to``; only a rule derived from a layer
    #: with ``exclude`` has any (ADR-032 D2).
    exclude: tuple[str, ...] = ()
    #: Version 2's keys (ADR-032 D7, D8).
    owner: str = "project"
    ruled: Ruling | None = None
    origin: Origin | None = None
    #: The layer a derived rule was derived for, and the map it came from;
    #: ``None`` on every rule the ruleset declares.
    layer: str | None = None
    layer_map: LayerMap | None = field(default=None, compare=False, repr=False)
    #: What a rule derived from the plugins map was derived for (ADR-033,
    #: DEC_ADR_033_I2); ``None`` on every other rule.
    plugin_rule: PluginRule | None = None
    #: The kind of fix the ruleset declared for a fail (ADR-040 D7); ``None``
    #: where it declared none, and :attr:`fix_kind` answers from the family.
    fix: str | None = None

    @property
    def fix_kind(self) -> str:
        """``design`` or ``local``: the declared ``fix``, else the family's."""
        if self.fix is not None:
            return self.fix
        return "design" if self.id.split(".", 1)[0] in DESIGN_FAMILIES else "local"

    @property
    def judged(self) -> bool:
        """Answered by a verdict, never by the engine."""
        return self.check.kind == "judgement"


@dataclass(frozen=True)
class RegistryEntry:
    """One entry of a registry file (DN-A7). ``cls`` is the file's ``class``,
    which a rule's ``outcomes`` maps; ``note`` is inert."""

    id: str
    paths: tuple[str, ...]
    status: str
    cls: str
    note: str = ""


@dataclass(frozen=True)
class Registry:
    """A registry file a ``cochange`` rule names, read whole (DN-A9)."""

    path: str
    entries: tuple[RegistryEntry, ...]
    digest: str


@dataclass(frozen=True)
class Pattern:
    """One entry of the pattern catalogue (ADR-032 D5)."""

    id: str
    name: str
    family: str
    intent: str
    use_when: tuple[str, ...]
    avoid_when: tuple[str, ...]


@dataclass(frozen=True)
class Catalogue:
    """The pattern catalogue a ruleset names, read whole (ADR-032 D5)."""

    path: str
    version: int
    patterns: tuple[Pattern, ...]
    digest: str


@dataclass(frozen=True)
class Retired:
    """A rule the user retired (ADR-032 ruling 13): its id and the ruling."""

    id: str
    ruled: Ruling


# -- the plugins block's model (ADR-033 D1, increment 1, DEC_ADR_033_I1) ----------------


@dataclass(frozen=True)
class SemVer:
    """A semantic version, ``MAJOR.MINOR.PATCH`` with an optional pre-release
    (ADR-033 D22). Ordered as semantic versioning orders it."""

    major: int
    minor: int
    patch: int
    pre: tuple[str, ...] = ()

    def key(self) -> tuple:
        identifiers = tuple(
            (0, int(part), "") if part.isdigit() else (1, 0, part) for part in self.pre
        )
        return (self.major, self.minor, self.patch, 0 if self.pre else 1, identifiers)

    def __str__(self) -> str:
        core = f"{self.major}.{self.minor}.{self.patch}"
        return f"{core}-{'.'.join(self.pre)}" if self.pre else core


@dataclass(frozen=True)
class SemverRange:
    """A semantic-version range (ADR-033 D22): ``||``-joined alternatives of
    space-joined comparators, each ``(operator, version)``. An alternative
    with no comparator is ``*``, which admits every version."""

    text: str
    alternatives: tuple[tuple[tuple[str, SemVer], ...], ...]

    def admits(self, version: SemVer) -> bool:
        return any(
            all(_holds(op, version, bound) for op, bound in alternative)
            for alternative in self.alternatives
        )


@dataclass(frozen=True)
class Slot:
    """An extension point (ADR-033 D11): the host's, or one a plug-in offers."""

    id: str
    title: str


@dataclass(frozen=True)
class Tier:
    """A build-time bundle of entitlements (ADR-033 D17)."""

    id: str
    grants: tuple[str, ...]


@dataclass(frozen=True)
class BuildProfile:
    """A set of present plug-ins plus a tier (ADR-033 D19). ``plugins``, the
    enabled ones, is ``None`` for ``all``; ``tier_id``, the profile's
    ``tier``, is ``None`` where none is named; ``resolves`` names the
    plug-ins whose code it builds with their surfaces off (D27)."""

    id: str
    plugins: tuple[str, ...] | None
    tier_id: str | None = None
    resolves: tuple[str, ...] = ()


@dataclass(frozen=True)
class Namespace:
    """Where one kind of key is declared, relative to a plug-in's root, and
    the expression whose group ``key`` finds each key (ADR-033 D14)."""

    kind: str
    scope: tuple[str, ...]
    key: str


@dataclass(frozen=True)
class PluginRegistry:
    """One file of the project's presence or tier registry (ADR-033 D5): its
    path and the expression whose group ``id`` finds each entry."""

    path: str
    entry: str


@dataclass(frozen=True)
class Essential:
    """A plug-in the user marked essential, and why (ADR-033 D21)."""

    reason: str
    ruled: Ruling | None


@dataclass(frozen=True)
class Approval:
    """The user's approval of an external plug-in's capabilities (ADR-033 D23)."""

    capabilities: tuple[str, ...]
    ruled: Ruling | None


@dataclass(frozen=True)
class DataPolicy:
    """What happens to a plug-in's data when it is removed or locked, and its
    own migrations (ADR-033 D18)."""

    on_remove: str = "dormant"
    on_lock: str = "dormant"
    migrations: tuple[str, ...] = ()


@dataclass(frozen=True)
class PluginSource:
    """An external plug-in's package and version range (ADR-033 D20), and
    the names it is imported by (ruling 26), the package's own where none
    is given."""

    package: str
    version: str
    imports: tuple[str, ...] = ()

    def import_names(self) -> tuple[str, ...]:
        """Each name the package is imported by, as :func:`package_key` spells it."""
        return tuple(dict.fromkeys(package_key(n) for n in self.imports or (self.package,)))


@dataclass(frozen=True)
class Plugin:
    """One entry of the plugins map (ADR-033 D12). An in-repo plug-in has a
    ``root`` and ``paths``; an external one a ``source`` and neither."""

    id: str
    title: str
    root: str | None = None
    paths: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    entry: tuple[str, ...] = ()
    surface: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    #: The plug-ins whose offered slots it draws in, each enabled wherever
    #: it is (ADR-033 D26).
    extends: tuple[str, ...] = ()
    sdk: str | None = None
    entitlements: tuple[str, ...] = ()
    runtime_only: bool = False
    capabilities: tuple[str, ...] = ()
    contributes: tuple[str, ...] = ()
    offers: tuple[Slot, ...] = ()
    data: DataPolicy = field(default_factory=DataPolicy)
    removal_test: str | None = None
    kit_skip: tuple[str, ...] = ()
    ruled: Ruling | None = None
    essential: Essential | None = None
    source: PluginSource | None = None
    approved: Approval | None = None

    def holds(self, rel: str) -> bool:
        """Is ``rel`` in this plug-in: under ``paths`` and outside ``exclude``?"""
        return _within(rel, self.paths, self.exclude)

    def public(self) -> tuple[str, ...]:
        """What a dependant may import (ADR-033 D7): its ``surface``, else its
        ``entry``."""
        return self.surface or self.entry


@dataclass(frozen=True)
class PluginHost:
    """The host's side of the plugins block (ADR-033 D9 to D11, D17, D22, D24)."""

    composition_root: tuple[str, ...] = ()
    sdk_surface: tuple[str, ...] = ()
    sdk_version: SemVer | None = None
    compat_test: str | None = None
    entitlement_port: tuple[str, ...] = ()
    flag_port: tuple[str, ...] = ()
    slots: tuple[Slot, ...] = ()


@dataclass(frozen=True)
class PluginMap:
    """The ruleset's ``plugins`` block (ADR-033 D2), read in version 3."""

    plugins: tuple[Plugin, ...]
    host: PluginHost = field(default_factory=PluginHost)
    #: ``(part, globs)`` in declared order (D6).
    kit: tuple[tuple[str, tuple[str, ...]], ...] = ()
    namespaces: tuple[Namespace, ...] = ()
    separator: str = "."
    #: ``(kind, files)`` for ``presence`` and ``tiers`` (D5), in declared
    #: order; the presence registry may be several files (DEC_ADR_045_I1).
    registries: tuple[tuple[str, tuple[PluginRegistry, ...]], ...] = ()
    capabilities: tuple[str, ...] = ()
    capability_surfaces: tuple[tuple[str, tuple[str, ...]], ...] = ()
    #: The block's ``tiers`` (D17).
    tier_bundles: tuple[Tier, ...] = ()
    build_profiles: tuple[BuildProfile, ...] = ()
    removal_selector: str | None = None
    severity: str = PLUGINS_SEVERITY
    evidence: str = IMPORTS
    #: The fitness test's selector, set exactly when ``evidence`` is fitness
    #: (DEC_ADR_033_I2, as ``layers.test``).
    test: str | None = None
    owner: str = "project"
    ruled: Ruling | None = None
    origin: Origin | None = None

    def by_id(self, plugin_id: str) -> Plugin | None:
        return next((p for p in self.plugins if p.id == plugin_id), None)

    def registry(self, kind: str) -> tuple[PluginRegistry, ...]:
        """The files of the ``presence`` or ``tiers`` registry; none where none is named."""
        return dict(self.registries).get(kind, ())

    def holders(self, rel: str) -> tuple[Plugin, ...]:
        """Every plug-in holding ``rel``: one, none (host code), or more (a map to fix)."""
        return tuple(p for p in self.plugins if p.holds(rel))

    def capability_globs(self, names: Iterable[str]) -> tuple[str, ...]:
        """The SDK globs that hand out the named capabilities (D23)."""
        surfaces = dict(self.capability_surfaces)
        return tuple(glob for name in names for glob in surfaces.get(name, ()))

    def removal_selector_for(self, plugin: Plugin) -> str | None:
        """The selector template a plug-in's own removal runs are filled from
        (ADR-033 D3): its own ``removal_test``, else the block's, else none."""
        return plugin.removal_test or self.removal_selector

    def dependants_of(self, ids: Iterable[str]) -> tuple[str, ...]:
        """Every plug-in that requires or extends one of ``ids``, directly or
        through another, in map order, ``ids`` themselves left out (ADR-033
        D7's cascade, through both keys since D26)."""
        wanted = set(ids)
        found: set[str] = set()
        grew = True
        while grew:
            grew = False
            for plugin in self.plugins:
                if plugin.id in found or plugin.id in wanted:
                    continue
                if any(r in wanted or r in found for r in (*plugin.requires, *plugin.extends)):
                    found.add(plugin.id)
                    grew = True
        return tuple(p.id for p in self.plugins if p.id in found)

    def extenders_of(self, plugin_id: str) -> tuple[str, ...]:
        """What a ``resolved`` build of ``plugin_id`` leaves out (ADR-033 D28):
        each plug-in extending it, and their dependants through both keys,
        in map order."""
        children = [p.id for p in self.plugins if plugin_id in p.extends]
        found = {*children, *self.dependants_of(children)} - {plugin_id}
        return tuple(p.id for p in self.plugins if p.id in found)

    def is_required(self, plugin_id: str) -> bool:
        """Does another plug-in name ``plugin_id`` in its ``requires``?"""
        return any(plugin_id in p.requires for p in self.plugins if p.id != plugin_id)


@dataclass(frozen=True)
class PluginRule:
    """What a rule derived from the plugins map was derived for
    (DEC_ADR_033_I2): the derived rule's ``name``, the plug-in a per-plug-in
    rule belongs to, and the map, through which a file's plug-in is read.
    ``sets_aside_plugins`` takes every file a plug-in holds out of the rule
    (the host's rule); ``scope`` is what the rendered note says it covers."""

    name: str
    block: PluginMap = field(compare=False, repr=False)
    plugin: str | None = None
    scope: str = ""
    sets_aside_plugins: bool = False

    def sets_aside(self, rel: str) -> bool:
        return self.sets_aside_plugins and bool(self.block.holders(rel))


@dataclass(frozen=True)
class Ruleset:
    version: int
    sections: tuple[Section, ...]
    rules: tuple[Guideline, ...]
    #: The content hash: what a pipeline pins and a verdict records (D3).
    digest: str
    #: Every registry a rule names, each read once, in first-named order.
    registries: tuple[Registry, ...] = ()
    #: Version 2: the layer map the derived rules came from, the catalogue,
    #: and what the load notes without refusing (a layer mapping no files).
    layers: LayerMap | None = None
    catalogue: Catalogue | None = None
    notes: tuple[str, ...] = ()
    #: Ruling 13: the rules at ``severity: off`` (a derived rule of a map at
    #: ``off`` included), kept apart from ``rules`` so no gate evaluates
    #: them, and the rules the user retired.
    paused: tuple[Guideline, ...] = ()
    retired: tuple[Retired, ...] = ()
    #: Version 3: the plugins block (ADR-033 D2), ``None`` where there is none.
    plugins: PluginMap | None = None

    def by_id(self, rule_id: str) -> Guideline | None:
        """An active rule: what the gates evaluate. A paused one is not found."""
        return next((r for r in self.rules if r.id == rule_id), None)

    def any_rule(self, rule_id: str) -> Guideline | None:
        """A rule the ruleset holds, active or paused (ruling 13)."""
        return self.by_id(rule_id) or next((r for r in self.paused if r.id == rule_id), None)


def package_key(name: str) -> str:
    """A package or import name as names are compared (ADR-033 ruling 26):
    lowercase, ``-`` and ``_`` alike."""
    return name.strip().lower().replace("_", "-")


def digest_of(data: bytes) -> str:
    """The first twelve hex digits of the SHA-256 of ``data``."""
    return hashlib.sha256(data).hexdigest()[:DIGEST_LENGTH]


_SEMVER_IDENTIFIER = r"(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)"
_SEMVER = re.compile(
    r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    rf"(?:-({_SEMVER_IDENTIFIER}(?:\.{_SEMVER_IDENTIFIER})*))?"
)
_COMPARATOR = re.compile(r"(\^|~|>=|<=|>|<|=)?(\S+)")


def semver(text: Any) -> SemVer | None:
    """``text`` as a semantic version (ADR-033 D22), or ``None`` where it is not one."""
    m = _SEMVER.fullmatch(text) if isinstance(text, str) else None
    if m is None:
        return None
    pre = tuple(m.group(4).split(".")) if m.group(4) else ()
    return SemVer(int(m.group(1)), int(m.group(2)), int(m.group(3)), pre)


def semver_range(text: Any) -> SemverRange | None:
    """``text`` as a semantic-version range (ADR-033 D22, DEC_ADR_033_I1), or
    ``None`` where it does not parse: ``||``-joined alternatives, each of
    space-joined comparators (``>=``, ``>``, ``<=``, ``<``, ``=`` or bare, ``^``
    or ``~`` before a full version) or ``*``."""
    if not isinstance(text, str) or not text.strip():
        return None
    alternatives = []
    for part in text.split("||"):
        tokens = part.split()
        if not tokens:
            return None
        comparators: list[tuple[str, SemVer]] = []
        for token in tokens:
            if token == "*":
                continue
            m = _COMPARATOR.fullmatch(token)
            version = semver(m.group(2)) if m else None
            if version is None:
                return None
            comparators += _expanded(m.group(1) or "=", version)
        alternatives.append(tuple(comparators))
    return SemverRange(text.strip(), tuple(alternatives))


def _expanded(op: str, version: SemVer) -> list[tuple[str, SemVer]]:
    """A caret or tilde comparator as the two plain ones it stands for."""
    if op == "~":
        return [(">=", version), ("<", SemVer(version.major, version.minor + 1, 0))]
    if op == "^":
        if version.major:
            upper = SemVer(version.major + 1, 0, 0)
        elif version.minor:
            upper = SemVer(0, version.minor + 1, 0)
        else:
            upper = SemVer(0, 0, version.patch + 1)
        return [(">=", version), ("<", upper)]
    return [(op, version)]


def _plugin_cycles(plugins: Iterable[Plugin]) -> list[str]:
    """Each cycle in the graph of ``requires`` and ``extends`` together,
    once, in the order the map leads into it, each edge named by its key
    (ADR-033 D13, D26): ``a extends b requires a``. A self-requirement or a
    self-extension is a cycle of one."""
    edges = {
        plugin.id: [*((r, "requires") for r in plugin.requires),
                    *((e, "extends") for e in plugin.extends)]
        for plugin in plugins
    }
    cycles: list[str] = []
    seen: set[frozenset[str]] = set()
    done: set[str] = set()

    def visit(node: str, path: list[tuple[str, str]]) -> None:
        nodes = [step for step, _key in path]
        if node in nodes:
            cycle = path[nodes.index(node):]
            if frozenset(step for step, _key in cycle) not in seen:
                seen.add(frozenset(step for step, _key in cycle))
                cycles.append(_cycle_named(cycle))
            return
        if node in done or node not in edges:
            return
        for wanted, key in edges[node]:
            visit(wanted, [*path, (node, key)])
        done.add(node)

    for plugin_id in edges:
        visit(plugin_id, [])
    return cycles


def _drawn_in(child: Plugin, parent: Plugin) -> tuple[str, ...]:
    """The slots of ``parent`` that ``child`` contributes to (ADR-033 D26)."""
    offered = {slot.id for slot in parent.offers}
    return tuple(slot for slot in child.contributes if slot in offered)


def _cycle_named(cycle: list[tuple[str, str]]) -> str:
    """``a requires cycle: a requires b requires a``, the cycle's kind its keys'."""
    keys = list(dict.fromkeys(key for _step, key in cycle))
    kind = " and ".join(sorted(keys, key=("requires", "extends").index))
    walk = " ".join(f"{step} {key}" for step, key in cycle)
    return f"{'an' if kind == 'extends' else 'a'} {kind} cycle: {walk} {cycle[0][0]}"


#: Each plain comparator a range holds, as the comparison of two version keys.
_COMPARISONS: dict[str, Callable[[Any, Any], bool]] = {
    ">=": operator.ge, ">": operator.gt, "<=": operator.le, "<": operator.lt, "=": operator.eq,
}


def _holds(op: str, version: SemVer, bound: SemVer) -> bool:
    return _COMPARISONS[op](version.key(), bound.key())


def _either(names: list[str]) -> str:
    """``A``, ``A or B``, ``A, B or C``."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} or {names[-1]}"


def _and(names: list[str]) -> str:
    """``A``, ``A and B``, ``A, B and C``."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _derived_rule(layer_map: LayerMap, layer: Layer, outer: list[Layer]) -> Guideline:
    """The direction rule ``layer`` gets from the map (ADR-032 D2).

    Its ``forbid`` lists every outer layer's ``paths``; whether a reference
    lands in an outer layer is read through the map itself, so an outer
    layer's ``exclude`` counts (``core/findings``). The statement and the fix
    are written from the titles.
    """
    names = _either([o.title for o in outer])
    statement = (
        f"Nothing in {layer.title} imports {names}.\n\n"
        f"Fix: define the shape {layer.title} needs as an interface in "
        f"{layer.title}, implement it outward, and inject it."
    )
    if layer_map.evidence == IMPORTS:
        check = Check(
            kind="boundary", engine=IMPORTS,
            forbid=tuple(glob for o in outer for glob in o.paths),
        )
    elif layer_map.evidence == FITNESS:
        check = Check(kind="boundary", engine=FITNESS, test=layer_map.test)
    else:
        check = Check(kind="judgement", evidence="citation", verdict_scope="diff")
    return Guideline(
        id=f"layers.{layer.id}-depends-inward",
        section=LAYERS_SECTION,
        title=f"{layer.title} depends inward",
        statement=statement,
        severity=layer_map.severity,
        phases=layer_map.phases,
        applies_to=layer.paths,
        check=check,
        exceptions=layer.exceptions,
        rationale=(
            "An inner layer never depends on an outer one, so the policy it holds "
            "is built and tested without the details around it. Derived from the "
            "layer map, innermost layer first: change the map, not this rule."
        ),
        exclude=layer.exclude,
        owner=layer_map.owner,
        layer=layer.id,
        layer_map=layer_map,
    )


#: Why every rule the plugins map derives exists, said on each.
_PLUGIN_RATIONALE = (
    "A plug-in is added and removed as a unit only when nothing reaches past its "
    "entry point or around what it declares. Derived from the plugins map: change "
    "the map, not this rule."
)


def _plugin_rules(block: PluginMap, sources: tuple[str, ...]) -> list[Guideline]:
    """The import rules a filled plugins map derives (ADR-033 D7, D9, D10, D20,
    D23; DEC_ADR_033_I2): the map read as a sentence per rule (Interpreter).

    The host's rule, the composition root's where the host names one, and one
    ``imports-declared`` per in-repo plug-in. Their ``forbid``, ``only`` and
    ``except`` say each rule in globs; which plug-in holds a target is read
    through the map itself, so an ``exclude`` counts (``core/findings``).
    ``sources`` is the project's source globs, ``**`` where none is known.
    """
    in_repo = [p for p in block.plugins if p.source is None]
    external = [p for p in block.plugins if p.source is not None]
    plugin_paths = tuple(dict.fromkeys(g for p in in_repo for g in p.paths))
    every_package = _packages(external)
    host = block.host
    found = [_plugin_guideline(
        block, PluginRule(
            HOST_IMPORTS_RULE, block, scope="the host: every source file no plug-in holds",
            sets_aside_plugins=True,
        ),
        title="Host code imports no plug-in",
        statement=(
            "Host code imports no plug-in: no project source file outside every "
            "plug-in's paths, the composition root aside, imports a file a plug-in "
            "holds or an external plug-in's package.\n\n"
            "Fix: reach the plug-in through a slot the host declares, or move the "
            "code into a plug-in; only the composition root loads a plug-in, "
            "through its entry point."
        ),
        applies_to=sources or ("**",), exclude=host.composition_root,
        check=_import_check(block, {"forbid": plugin_paths, "packages": every_package}),
    )]
    if host.composition_root:
        found.append(_plugin_guideline(
            block, PluginRule(ROOT_IMPORTS_RULE, block, scope="the composition root"),
            title="The composition root imports plug-ins only through their entry points",
            statement=(
                "The composition root imports a plug-in only through its entry "
                "point: no file a plug-in holds but its entry.\n\n"
                "Fix: import the plug-in's entry point, and let it register what the "
                "host needs through the host's slots."
            ),
            applies_to=host.composition_root, exclude=(),
            check=_import_check(block, {
                "forbid": plugin_paths,
                "except_": tuple(dict.fromkeys(g for p in in_repo for g in p.entry)),
            }),
        ))
    for plugin in in_repo:
        if plugin.paths:
            found.append(_declared_rule(block, plugin, in_repo, external))
    return found


def _declared_rule(
    block: PluginMap, plugin: Plugin, in_repo: list[Plugin], external: list[Plugin]
) -> Guideline:
    """``plugins.<id>.imports-declared`` (D7, D10, D20, D23)."""
    required = [p for p in in_repo if p.id in plugin.requires]
    undeclared = [name for name, _globs in block.capability_surfaces
                  if name not in plugin.capabilities]
    no_sdk = (
        " The host's SDK surface names no file, so it imports no host code."
        if not block.host.sdk_surface else ""
    )
    return _plugin_guideline(
        block, PluginRule(
            DECLARED_IMPORTS_RULE, block, plugin=plugin.id, scope=f"plug-in {plugin.title}"
        ),
        title=f"{plugin.title} imports only what it declares",
        statement=(
            f"{plugin.title} imports only its own files, the host's SDK surface less "
            f"the surfaces of capabilities it does not declare, the surfaces of the "
            f"plug-ins it requires and of the capabilities it declares, and an "
            f"external plug-in's package only when it requires that plug-in.{no_sdk}"
            f"\n\n"
            f"Fix: declare the requirement or the capability in its map entry, have "
            f"what it needs added to the SDK surface, or contribute through a slot "
            f"instead of importing."
        ),
        applies_to=plugin.paths, exclude=plugin.exclude,
        check=_import_check(block, {
            "only": tuple(dict.fromkeys([
                *plugin.paths, *block.host.sdk_surface,
                *(glob for p in required for glob in p.public()),
                *block.capability_globs(plugin.capabilities),
            ])),
            "except_": tuple(dict.fromkeys(block.capability_globs(undeclared))),
            "packages": _packages([p for p in external if p.id not in plugin.requires]),
        }),
    )


def _packages(plugins: Iterable[Plugin]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(
        name for p in plugins if p.source is not None for name in p.source.import_names()
    ))


def _import_check(block: PluginMap, lists: Mapping[str, tuple[str, ...]]) -> Check:
    """An import rule's check on the block's evidence: an ``imports`` boundary
    with its lists, a ``fitness`` boundary naming the block's test, or a
    judgement (ADR-032 D3's fallbacks, DEC_ADR_033_I2)."""
    if block.evidence == IMPORTS:
        return Check(kind="boundary", engine=IMPORTS, **lists)
    if block.evidence == FITNESS:
        return Check(kind="boundary", engine=FITNESS, test=block.test)
    return Check(kind="judgement", evidence="citation", verdict_scope="diff")


#: Why every structure rule the plugins map derives exists (DEC_ADR_033_I3).
_STRUCTURE_RATIONALE = (
    "A plug-in is added and removed as a unit only when it brings what its kit "
    "names, is loaded through its entry point, is listed where the map says, and "
    "keeps its keys in its own namespace. Derived from the plugins map: change "
    "the map, not this rule."
)


def _structure_rules(block: PluginMap, location: str | None) -> list[Guideline]:
    """The structure rules a filled plugins map derives (ADR-033 D5, D6, D9,
    D14; DEC_ADR_033_I3), whatever its evidence: per in-repo plug-in its
    entry, each kit part it does not skip and each namespace, then the two
    registries. A kit part with no glob and a registry with no path derive
    nothing (:meth:`_Reader.plugin_derived` notes them). ``location`` is the
    ruleset's own file, which brings the tree rules into play too."""
    own = (location,) if location else ()
    in_repo = [p for p in block.plugins if p.source is None and p.root]
    found: list[Guideline] = []
    for plugin in in_repo:
        assert plugin.root is not None  # an in-repo plug-in has one (increment 1)
        scope = f"plug-in {plugin.title}"
        trigger = (*plugin.paths, *own)
        none = "" if plugin.entry else (
            " It names no entry point yet, so no file can be found for it."
        )
        found.append(_plugin_guideline(
            block, PluginRule(ENTRY_RULE, block, plugin=plugin.id, scope=scope),
            title=f"{plugin.title} names its entry point",
            statement=(
                f"{plugin.title} names its entry point in its map entry, and a file "
                f"matches it: the composition root loads the plug-in through it "
                f"alone.{none}\n\n"
                f"Fix: set the entry's entry globs to the file the host loads it "
                f"through, and keep that file in the plug-in."
            ),
            applies_to=trigger, exclude=plugin.exclude,
            check=Check(kind="exists", root=plugin.root, globs=tuple(
                _under(glob, plugin.root) for glob in plugin.entry
            )),
            rationale=_STRUCTURE_RATIONALE,
        ))
        for part, globs in block.kit:
            if not globs or part in plugin.kit_skip:
                continue
            found.append(_plugin_guideline(
                block, PluginRule(KIT_RULE + part, block, plugin=plugin.id, scope=scope),
                title=f"{plugin.title} brings its {part}",
                statement=(
                    f"{plugin.title} brings its {part}: a file under its root "
                    f"{plugin.root} matches the kit part's globs.\n\n"
                    f"Fix: add the plug-in's {part} under its root, or have the user "
                    f"rule that it skips the part (kit_skip with ruled)."
                ),
                applies_to=trigger, exclude=plugin.exclude,
                check=Check(kind="exists", root=plugin.root, globs=globs),
                rationale=_STRUCTURE_RATIONALE,
            ))
        prefix = f"{plugin.id}{block.separator}"
        for namespace in block.namespaces:
            found.append(_plugin_guideline(
                block, PluginRule(
                    NAMESPACE_RULE + namespace.kind, block, plugin=plugin.id, scope=scope
                ),
                title=f"{plugin.title} namespaces its {namespace.kind}",
                statement=(
                    f"Every {namespace.kind} key {plugin.title} declares starts with "
                    f"{prefix}, its id and the map's separator.\n\n"
                    f"Fix: rename the key to start with {prefix}."
                ),
                applies_to=tuple(posixpath.join(plugin.root, g) for g in namespace.scope),
                exclude=plugin.exclude,
                check=Check(kind="pattern", engine="regex", scope="any",
                            match=namespace.key, key_prefix=prefix),
                rationale=_STRUCTURE_RATIONALE,
            ))
    paid = [p for p in block.plugins if p.entitlements]
    for kind, listed, what in (
        (PRESENCE_KEY, list(block.plugins), "every plug-in in the map"),
        (PLUGIN_TIERS_KEY, paid, "every plug-in that needs an entitlement"),
    ):
        files = block.registry(kind)
        if not files:
            continue
        name, noun = REGISTRY_RULES[kind]
        paths = [registry.path for registry in files]
        found.append(_plugin_guideline(
            block, PluginRule(name, block, scope=f"the {noun}"),
            title=f"The {noun} lists {what}",
            statement=(
                f"The {noun}, {_and(paths)}, names {what} and nothing "
                f"else.\n\n"
                f"Fix: add an entry for each plug-in it misses and remove each entry "
                f"naming no such plug-in, in the change that adds or removes the "
                f"plug-in."
            ),
            applies_to=tuple(dict.fromkeys(
                [*paths, *(g for p in listed for g in p.paths), *own]
            )),
            exclude=(),
            check=Check(kind="listed", files=files, ids=tuple(p.id for p in listed)),
            rationale=_STRUCTURE_RATIONALE,
        ))
    return found


#: Why every removal-test rule the plugins map derives exists (DEC_ADR_033_I4).
_REMOVAL_RATIONALE = (
    "A plug-in is proven removable only by a run of the project's removal test "
    "for it, and a run needs a selector to be filled from. Derived from the "
    "plugins map: change the map, not this rule."
)


def _removal_rules(block: PluginMap, location: str | None) -> list[Guideline]:
    """``plugins.<id>.removal-test`` (ADR-033 D3, DEC_ADR_033_I4), one per
    plug-in, in-repo and external: the derived-only ``declared`` kind, its
    finding at the plug-in's root (an external one's at the ruleset's own
    file), its ``test`` the selector the plug-in's runs are filled from."""
    own = (location,) if location else ()
    found: list[Guideline] = []
    for plugin in block.plugins:
        selector = block.removal_selector_for(plugin)
        named = "" if selector is not None else (
            " Neither its map entry nor the block names one yet."
        )
        found.append(_plugin_guideline(
            block, PluginRule(REMOVAL_TEST_RULE, block, plugin=plugin.id,
                              scope=f"plug-in {plugin.title}"),
            title=f"{plugin.title} names its removal test",
            statement=(
                f"{plugin.title} has a removal test: its map entry's removal_test "
                f"selector, or the block's plugins.removal_test, names the run "
                f"that proves it absent, locked and gone from the empty host.{named}"
                f"\n\n"
                f"Fix: set plugins.removal_test.selector to the project's removal "
                f"test, a template naming {{plugin}} and {{mode}}, or give the "
                f"entry its own removal_test."
            ),
            applies_to=(*plugin.paths, *own), exclude=plugin.exclude,
            check=Check(kind="declared", root=plugin.root or location or "",
                        test=selector),
            rationale=_REMOVAL_RATIONALE,
        ))
    return found


#: Why every rule the map derives from the user's rulings and the SDK's
#: version exists (DEC_ADR_033_I5).
_RULINGS_RATIONALE = (
    "A plug-in stays loadable only while the SDK it was built against is the one "
    "the host offers, and an external one may use only what the user approved. "
    "Derived from the plugins map: change the map, not this rule."
)


def _ruling_rules(
    block: PluginMap, location: str | None, sources: tuple[str, ...]
) -> list[Guideline]:
    """The rules the SDK's version, the user's approvals and the flag port
    derive (ADR-033 D22, D23, D24; DEC_ADR_033_I5): ``plugins.<id>.sdk-range``
    per plug-in where the SDK has a version, ``plugins.<id>.approved`` per
    external plug-in, ``plugins.sdk-semver`` where the SDK has a surface and
    ``plugins.flags-only-narrow`` where the flag port is named."""
    own = (location,) if location else ()
    host = block.host
    found: list[Guideline] = []
    if host.sdk_version is not None:
        version = str(host.sdk_version)
        for plugin in block.plugins:
            found.append(_plugin_guideline(
                block, PluginRule(SDK_RANGE_RULE, block, plugin=plugin.id,
                                  scope=f"plug-in {plugin.title}"),
                title=f"{plugin.title} accepts the SDK's version",
                statement=(
                    f"{plugin.title} declares the SDK range it accepts, and the range "
                    f"admits the host's SDK version, {version}.\n\n"
                    f"Fix: set the entry's sdk to a semantic-version range admitting "
                    f"{version}, once the plug-in works against it, or keep the SDK "
                    f"at a version the range admits."
                ),
                applies_to=(*plugin.paths, *own), exclude=plugin.exclude,
                check=Check(kind="ranged", root=plugin.root or location or "",
                            version=version),
                rationale=_RULINGS_RATIONALE,
            ))
    for plugin in block.plugins:
        if plugin.source is None:
            continue
        found.append(_plugin_guideline(
            block, PluginRule(APPROVED_RULE, block, plugin=plugin.id,
                              scope=f"plug-in {plugin.title}"),
            title=f"The user approved what {plugin.title} may use",
            statement=(
                f"Every capability the external plug-in {plugin.title} declares is "
                f"one the user approved; widening its capabilities voids the "
                f"approval until the user approves again.\n\n"
                f"Fix: ask the user to run {routes.APPROVE} "
                f"{plugin.id} {routes.RULED_BY} at a terminal, or declare "
                f"only the capabilities already approved."
            ),
            applies_to=own, exclude=(),
            check=Check(kind="approved", root=location or "", ids=plugin.capabilities),
            rationale=_RULINGS_RATIONALE,
        ))
    if host.sdk_surface:
        check = (
            Check(kind=SEMVER_KIND, test=host.compat_test) if host.compat_test is not None
            else Check(kind="judgement", evidence="citation", verdict_scope="diff")
        )
        found.append(_plugin_guideline(
            block, PluginRule(SDK_SEMVER_RULE, block, scope="the host SDK surface"),
            title="The SDK surface breaks only with a major version",
            statement=(
                "A change to the host SDK surface keeps it compatible with the last "
                "released version, or raises host.sdk.version's major number in the "
                "same change. "
                + (
                    f"The compat test {host.compat_test} judges it: a red run fails "
                    f"unless the major number rose."
                    if host.compat_test is not None else
                    "No compat test is named, so the reviewer cites the surface diff "
                    "and the version change."
                )
                + "\n\nFix: restore what the surface removed or changed, or raise the "
                "major version and widen the sdk range of each plug-in that works "
                "with the new one."
            ),
            applies_to=host.sdk_surface, exclude=(),
            check=check,
            rationale=_RULINGS_RATIONALE,
        ))
    if host.flag_port:
        found.append(_plugin_guideline(
            block, PluginRule(FLAGS_RULE, block, scope="the runtime-flag port"),
            title="Runtime flags only narrow",
            statement=(
                "A runtime flag read through the host's flag port may hide a present "
                "plug-in or withhold a granted entitlement, and never shows an absent "
                "plug-in or grants an entitlement. Flags never stand in for removal "
                "or for a tier.\n\n"
                "Fix: remove the plug-in from the build or grant the entitlement "
                "through a tier or the licence port; let the flag only narrow."
            ),
            applies_to=sources or ("**",), exclude=(),
            check=Check(
                kind="judgement", evidence="citation", verdict_scope="diff",
                not_applicable_when=(NaCondition(
                    id="no_executable_change", mechanical="no_executable_change"),),
            ),
            rationale=_RULINGS_RATIONALE,
            phases=FLAGS_PHASES,
        ))
    return found


def _under(glob: str, root: str) -> str:
    """A project glob spelled relative to ``root``, as an ``exists`` check's
    globs are; ``..`` where it lies outside."""
    return posixpath.relpath(glob, root)


def _plugin_guideline(
    block: PluginMap,
    derived: PluginRule,
    *,
    title: str,
    statement: str,
    applies_to: tuple[str, ...],
    exclude: tuple[str, ...],
    check: Check,
    rationale: str = _PLUGIN_RATIONALE,
    phases: tuple[str, ...] = PLUGIN_PHASES,
) -> Guideline:
    """One rule derived from the plugins map, with the block's severity and
    owner, in the plug-ins section (DEC_ADR_033_I2, I3)."""
    prefix = PLUGINS_SECTION if derived.plugin is None else f"{PLUGINS_SECTION}.{derived.plugin}"
    return Guideline(
        id=f"{prefix}.{derived.name}",
        section=PLUGINS_SECTION,
        title=title,
        statement=statement,
        severity=block.severity,
        phases=phases,
        applies_to=applies_to,
        check=check,
        rationale=rationale,
        exclude=exclude,
        owner=block.owner,
        plugin_rule=derived,
    )


def _unnamed_registry(kind: str) -> str:
    """What a registry with no file leaves underived (DEC_ADR_033_I3)."""
    name, noun = REGISTRY_RULES[kind]
    return f"no {noun} is named, so {PLUGINS_SECTION}.{name} is not derived"


# -- the removal proof (ADR-033 D3, D15, D16, D19; DEC_ADR_033_I4) ---------------------


@dataclass(frozen=True)
class RemovalRun:
    """One run of the removal test: its mode, the plug-in it is for (empty
    for ``empty`` and ``profile``), the build profile (empty but for
    ``profile``) and the selector filled for it, ``None`` where nothing names
    one. A value object: equal by what it holds."""

    mode: str
    plugin: str = ""
    profile: str = ""
    selector: str | None = None

    @property
    def key(self) -> str:
        """``absent:<id>``, ``locked:<id>``, ``resolved:<id>``, ``empty`` or
        ``profile:<id>``."""
        if self.mode == EMPTY:
            return EMPTY
        return f"{self.mode}:{self.profile if self.mode == PROFILE else self.plugin}"


def fill_removal(template: str, *, mode: str, plugin: str = "", profile: str = "") -> str:
    """A removal selector template filled for one run (D3): ``{plugin}``,
    ``{mode}`` and ``{profile}``, each a run does not use the empty string."""
    return template.format(plugin=plugin, mode=mode, profile=profile)


def _plugin_runs(block: PluginMap, plugin: Plugin) -> list[RemovalRun]:
    """A plug-in's ``absent`` and, unless it is essential, its ``locked`` and,
    where another plug-in requires it, its ``resolved``: an essential
    plug-in is never tier-locked (D21) and never resolved (D28, ruling 28)."""
    template = block.removal_selector_for(plugin)
    if plugin.essential is not None:
        modes: tuple[str, ...] = (ABSENT,)
    elif block.is_required(plugin.id):
        modes = (ABSENT, LOCKED, RESOLVED)
    else:
        modes = (ABSENT, LOCKED)
    return [
        RemovalRun(mode, plugin.id, selector=None if template is None else fill_removal(
            template, mode=mode, plugin=plugin.id,
        ))
        for mode in modes
    ]


def _empty_run(block: PluginMap) -> RemovalRun:
    template = block.removal_selector
    return RemovalRun(EMPTY, selector=None if template is None else fill_removal(
        template, mode=EMPTY,
    ))


def _profile_run(block: PluginMap, profile_id: str) -> RemovalRun:
    """A build profile's run, filled only by a block selector naming
    ``{profile}``: without it no profile can be told from another."""
    template = block.removal_selector
    if template is None or "profile" not in _template_fields(template):
        return RemovalRun(PROFILE, profile=profile_id)
    return RemovalRun(PROFILE, profile=profile_id, selector=fill_removal(
        template, mode=PROFILE, profile=profile_id,
    ))


def _template_fields(template: str) -> set[str]:
    return {name for _text, name, _spec, _conv in string.Formatter().parse(template)
            if name is not None}


def removal_matrix(block: PluginMap) -> tuple[RemovalRun, ...]:
    """Every run the map names (D16, D19, D28): each plug-in's ``absent``,
    ``locked`` and ``resolved`` in map order, ``empty``, then each declared
    build profile and the implied ``all`` and ``none``. What the daily sweep
    runs; an empty map names none."""
    if not block.plugins:
        return ()
    runs = [run for plugin in block.plugins for run in _plugin_runs(block, plugin)]
    runs.append(_empty_run(block))
    profiles = [profile.id for profile in block.build_profiles]
    runs += [_profile_run(block, profile_id) for profile_id in (*profiles, *IMPLIED_PROFILES)]
    return tuple(runs)


@dataclass(frozen=True)
class RemovalOwed:
    """The runs a change owes (D16), and what owes them: the plug-ins it
    touched, their transitive dependants, the host paths it touched and the
    build profiles it edited."""

    runs: tuple[RemovalRun, ...]
    touched: tuple[str, ...] = ()
    dependants: tuple[str, ...] = ()
    host: tuple[str, ...] = ()
    profiles: tuple[str, ...] = ()


def removal_owed(
    block: PluginMap,
    touched: Iterable[str],
    *,
    sources: Iterable[str] = (),
    edited_profiles: Iterable[str] = (),
) -> RemovalOwed:
    """The runs a change touching ``touched`` (project-relative, present or
    gone) owes (D16): each plug-in holding one of them, and each transitive
    dependant of those through ``requires`` and ``extends``, owes ``absent``,
    ``locked`` and, where another requires it, ``resolved`` (D28); a touched
    file no plug-in holds that is a project source file (``sources``, every
    file where none is given) or names the SDK surface or the composition
    root owes ``empty``; each edited build profile owes its run. Never the matrix:
    no untouched plug-in and no implied profile is owed."""
    paths = sorted(set(touched))
    host_globs = (*(tuple(sources) or ("**",)), *block.host.sdk_surface,
                  *block.host.composition_root)
    held = {p.id for rel in paths for p in block.holders(rel)}
    host = tuple(rel for rel in paths if not block.holders(rel)
                 and any(matches(rel, glob) for glob in host_globs))
    ids = tuple(p.id for p in block.plugins if p.id in held)
    dependants = block.dependants_of(ids)
    owing = set(ids) | set(dependants)
    runs = [run for plugin in block.plugins if plugin.id in owing
            for run in _plugin_runs(block, plugin)]
    if host:
        runs.append(_empty_run(block))
    declared = {profile.id for profile in block.build_profiles}
    profiles = tuple(dict.fromkeys(p for p in edited_profiles if p in declared))
    runs += [_profile_run(block, profile_id) for profile_id in profiles]
    return RemovalOwed(tuple(runs), ids, dependants, host, profiles)


def edited_profiles(before: PluginMap | None, now: PluginMap) -> tuple[str, ...]:
    """The declared build profiles of ``now`` that are new or whose plug-ins,
    resolved plug-ins or tier differ from ``before`` (D19, D27), in declared
    order; every one where there was no map before."""
    then = {p.id: p for p in before.build_profiles} if before is not None else {}
    return tuple(
        profile.id for profile in now.build_profiles
        if profile.id not in then or _profile_shape(then[profile.id]) != _profile_shape(profile)
    )


def _profile_shape(profile: BuildProfile) -> tuple:
    members = None if profile.plugins is None else tuple(sorted(profile.plugins))
    return members, tuple(sorted(profile.resolves)), profile.tier_id


def _canonical(value: Any) -> Any:
    """A parsed YAML value with every key a string, for a stable digest."""
    if isinstance(value, Mapping):
        return {("on" if k is True else str(k)): _canonical(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_canonical(v) for v in value]
    if isinstance(value, date):
        return value.isoformat()
    return value


def origin_digest(raw: Mapping) -> str:
    """What a default rule's ``origin.digest`` holds (ADR-032 D8).

    The digest of the rule's mapping as written into the project, ``origin``
    left out, as canonical JSON: keys sorted, so a reordering is the same
    rule, and a reworded or re-scoped rule is not.
    """
    kept = {key: value for key, value in raw.items() if key != "origin"}
    text = json.dumps(
        _canonical(kept), sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return digest_of(text.encode("utf-8"))


def stamp_origins(text: str) -> str:
    """``text`` with every placeholder ``origin.digest`` filled in.

    A default rule, and the layer map, carry ``origin: {..., digest:
    "000000000000"}`` in the shipped template; this writes
    :func:`origin_digest` of each in its place, quoted, leaving every other
    byte of the text as it was.
    """
    data = yaml.safe_load(text)
    root = yaml.compose(text)
    if not isinstance(data, Mapping) or not isinstance(root, yaml.MappingNode):
        return text
    spans: list[tuple[int, int, str]] = []

    def stamp(node: Any, value: Any) -> None:
        origin = _node_value(node, "origin")
        digest = _node_value(origin, "digest")
        if isinstance(digest, yaml.ScalarNode) and digest.value == ORIGIN_PLACEHOLDER:
            spans.append(
                (digest.start_mark.index, digest.end_mark.index, origin_digest(value))
            )

    for block in BLOCK_KEYS:
        stamp(_node_value(root, block), data.get(block))
    rules = _node_value(root, "rules")
    if isinstance(rules, yaml.SequenceNode) and isinstance(data.get("rules"), list):
        for node, value in zip(rules.value, data["rules"], strict=True):
            stamp(node, value)
    for start, end, digest in sorted(spans, reverse=True):
        text = f'{text[:start]}"{digest}"{text[end:]}'
    return text


@dataclass(frozen=True)
class DefaultsMerged:
    """What :func:`merge_defaults` made of a project's ruleset (ADR-032
    increment 1b, DEC_ADR_032_I1B)."""

    text: str
    #: The version the ruleset was raised to; ``None`` where it was not.
    version: int | None = None
    #: The ``catalogue`` key added; ``None`` where none was.
    catalogue: str | None = None
    #: The section ids added, in the defaults' order.
    sections: tuple[str, ...] = ()
    #: Whether the layer block was added.
    layers: bool = False
    #: Whether the plugins block was added (ADR-033 increment 1).
    plugins: bool = False
    #: The rule ids added, in the defaults' order.
    rules: tuple[str, ...] = ()
    #: The default rule ids the project holds already, left as it wrote them.
    kept: tuple[str, ...] = ()
    #: The plugins block's keys the merge filled, dotted, as given
    #: (DEC_ADR_033_I7).
    filled: tuple[str, ...] = ()


_TOP_KEY = re.compile(r"([A-Za-z_][\w-]*):(?:\s|$)")
_SEQUENCE_ITEM = re.compile(r"( *)- ")
_LAYER_ID = re.compile(r"\s*- id:\s*(\S+)")
_EMPTY_PATHS = re.compile(r"(\s*)paths:\s*\[\]\s*$")


def merge_defaults(
    project: str,
    defaults: str,
    *,
    layers: Mapping[str, Iterable[str]] | None = None,
    plugins: Mapping[str, Any] | None = None,
) -> DefaultsMerged:
    """``project``'s ruleset text with what it lacks of the default set added.

    ``defaults`` is the default set's text as filled for the project and not
    yet stamped (``domains/docs.default_ruleset``). Added, as text: the
    version raised to the defaults', their ``catalogue`` key after the
    ``version`` line, each absent section at the end of ``sections``, the
    layer block before ``rules`` with each layer ``layers`` names given those
    ``paths``, the plugins block with each key ``plugins`` names filled
    (:func:`_filled_plugins`, DEC_ADR_033_I7), and each absent rule at the
    end of ``rules``. Nothing the
    project wrote is rewritten or dropped, comments included, and a rule or
    section whose id the project holds is never replaced. The added
    ``origin`` digests are then stamped (:func:`stamp_origins`), so each is
    the digest of the project's copy.

    Refused whole (:class:`RulesetError`) where either text cannot be read
    as a ruleset mapping, the project's version is not one this build reads,
    ``layers`` is given where the project maps its layers already or names a
    layer the defaults do not, a block to add to is missing or written
    inline, ``plugins`` is given where the project has a plugins block or
    the defaults have none, or names a key :func:`_filled_plugins` refuses,
    or the result does not read back as exactly the project's ruleset plus
    those additions. Pure: no file is read or written.
    """
    ours = _mapping(project, "the project's ruleset")
    theirs = _mapping(defaults, "the defaults")
    version = ours.get("version")
    if version not in RULESET_VERSIONS:
        raise RulesetError(
            [f"the project's ruleset is version {version!r}, which this build does not read"]
        )
    newest = theirs.get("version")
    if newest not in RULESET_VERSIONS:
        raise RulesetError([f"the defaults are version {newest!r}, which this build does not read"])
    if layers and "layers" in ours:
        raise RulesetError([(
            "the project's ruleset already maps its layers; change the map there "
            "rather than merging another over it"
        )])
    if plugins and PLUGINS_KEY in ours:
        raise RulesetError([(
            "the project's ruleset already has a plugins block; fill its map there "
            "rather than merging another over it"
        )])
    if plugins and not isinstance(theirs.get(PLUGINS_KEY), Mapping):
        raise RulesetError(["the defaults carry no plugins block to fill"])
    lines = project.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    source = defaults.splitlines(keepends=True)
    blocks, sources = _top_blocks(lines), _top_blocks(source)
    inserts: list[tuple[int, int, list[str]]] = []
    expected = dict(ours)

    raised = newest if version < newest else None
    start = blocks["version"][0]
    if raised is not None:
        lines[start] = re.sub(r"^version:\s*[^\s#]+", f"version: {raised}", lines[start])
        expected["version"] = raised
    catalogue = theirs.get("catalogue") if "catalogue" not in ours else None
    if catalogue is not None:
        inserts.append((start + 1, 0, [f"catalogue: {catalogue}\n"]))
        expected["catalogue"] = catalogue

    held = {s.get("id") for s in _entries(ours, "sections")}
    sections = [s for s in _entries(theirs, "sections") if s.get("id") not in held]
    if sections:
        chunks = _chunks(source, sources, "sections", theirs, "the defaults")
        inserts.append(_appended(lines, blocks, "sections", [chunks[s["id"]] for s in sections]))
        expected["sections"] = [*_entries(ours, "sections"), *sections]

    added_layers = "layers" in theirs and "layers" not in ours
    if added_layers:
        filled = _filled_layers(source, sources, theirs["layers"], layers or {})
        expected["layers"] = filled[1]
        inserts.append((_head(lines, blocks, "rules"), 1, filled[0]))
    # ADR-033 increment 1: the plugins block, copied whole, after the layer
    # block and before the rules; a block the project holds is never touched.
    added_plugins = "plugins" in theirs and "plugins" not in ours
    if added_plugins:
        start, end = _block(source, sources, "plugins", "the defaults")
        chunk, block = source[start:end], copy.deepcopy(theirs["plugins"])
        if plugins:
            chunk, block = _filled_plugins(chunk, block, plugins)
        expected["plugins"] = block
        inserts.append((_head(lines, blocks, "rules"), 2, chunk))

    held = {r.get("id") for r in _entries(ours, "rules")}
    # Ruling 13: a rule the user retired is never added back.
    retired = {r.get("id") for r in _entries(ours, "retired")}
    defaults_rules = [r for r in _entries(theirs, "rules") if r.get("id") not in retired]
    kept = tuple(r["id"] for r in defaults_rules if r.get("id") in held)
    wanted = [r for r in defaults_rules if r.get("id") not in held]
    if wanted:
        chunks = _chunks(source, sources, "rules", theirs, "the defaults")
        inserts.append(_appended(lines, blocks, "rules", [chunks[r["id"]] for r in wanted]))
        expected["rules"] = [*_entries(ours, "rules"), *wanted]

    # Back to front, so each index still names the line it was planned on.
    # At one index the lower order lands first: a list's appended items
    # before the layer block that follows the list, and that before the
    # plugins block.
    for index, _order, added in sorted(inserts, key=lambda i: (i[0], i[1]), reverse=True):
        lines[index:index] = added
    try:
        text = stamp_origins("".join(lines))
    except yaml.YAMLError as exc:
        raise _unread() from exc
    _read_back(text, expected)
    return DefaultsMerged(
        text=text, version=raised, catalogue=catalogue,
        sections=tuple(s["id"] for s in sections),
        layers=added_layers, plugins=added_plugins, rules=tuple(r["id"] for r in wanted),
        kept=kept, filled=tuple(plugins or ()) if added_plugins else (),
    )


def _mapping(text: str, name: str) -> Mapping:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise RulesetError([f"{name} is not valid YAML: {exc}"]) from exc
    if not isinstance(data, Mapping):
        raise RulesetError([f"{name} must be a mapping with version, sections and rules"])
    return data


def _entries(data: Mapping, key: str) -> list:
    value = data.get(key) or []
    if not isinstance(value, list) or not all(isinstance(v, Mapping) for v in value):
        raise RulesetError([f"{key} must be a list of mappings to merge into"])
    return value


def _loose(line: str) -> bool:
    """A blank line, or a comment at the left margin, between two blocks."""
    return not line.strip() or line.startswith("#")


def _top_blocks(lines: list[str]) -> dict[str, tuple[int, int]]:
    """Each top-level key's lines, from its key line to the last line before
    the next key that is not loose: a comment above a key is that key's."""
    keys = [(i, m.group(1)) for i, line in enumerate(lines) if (m := _TOP_KEY.match(line))]
    blocks = {}
    for n, (start, key) in enumerate(keys):
        end = keys[n + 1][0] if n + 1 < len(keys) else len(lines)
        while end > start + 1 and _loose(lines[end - 1]):
            end -= 1
        blocks[key] = (start, end)
    return blocks


def _block(lines: list[str], blocks: Mapping, key: str, whose: str) -> tuple[int, int]:
    if key not in blocks:
        raise RulesetError([f"{whose} has no {key} block to merge into"])
    start, end = blocks[key]
    if lines[start].split(":", 1)[1].split("#", 1)[0].strip():
        raise RulesetError([
            f"{whose} writes {key} inline; write it as a block list to merge into it"
        ])
    return start, end


def _item_starts(lines: list[str], start: int, end: int) -> tuple[int | None, list[int]]:
    """The indent of a block list's items and the line each item starts on."""
    indent = None
    starts = []
    for i in range(start + 1, end):
        m = _SEQUENCE_ITEM.match(lines[i])
        if m is None:
            continue
        if indent is None:
            indent = len(m.group(1))
        if len(m.group(1)) == indent:
            starts.append(i)
    return indent, starts


def _chunks(
    lines: list[str], blocks: Mapping, key: str, data: Mapping, whose: str
) -> dict[str, tuple[int, list[str]]]:
    """Each item of a block list by its id: its indent and its lines."""
    start, end = _block(lines, blocks, key, whose)
    indent, starts = _item_starts(lines, start, end)
    items = _entries(data, key)
    if len(starts) != len(items):
        raise RulesetError([f"{whose}' {key} could not be read item by item"])
    bounds = [*starts, end]
    return {
        item["id"]: (indent, lines[bounds[n]:bounds[n + 1]]) for n, item in enumerate(items)
    }


def _reindent(chunk: list[str], by: int) -> list[str]:
    if by >= 0:
        return [(" " * by + line) if line.strip() else line for line in chunk]
    return [line[min(-by, len(line) - len(line.lstrip(" "))):] for line in chunk]


def _appended(
    lines: list[str], blocks: Mapping, key: str, chunks: list[tuple[int, list[str]]]
) -> tuple[int, int, list[str]]:
    """The insertion that appends ``chunks`` to the project's ``key`` list,
    each re-indented to the list's own indent."""
    start, end = _block(lines, blocks, key, "the project's ruleset")
    indent, _starts = _item_starts(lines, start, end)
    added = []
    for source_indent, chunk in chunks:
        target = source_indent if indent is None else indent
        added.extend(_reindent(chunk, target - source_indent))
    return end, 0, added


def _head(lines: list[str], blocks: Mapping, key: str) -> int:
    """Where a block's leading comments begin, or the end with no such block."""
    if key not in blocks:
        return len(lines)
    index = blocks[key][0]
    while index > 0 and _loose(lines[index - 1]):
        index -= 1
    return index


def _filled_layers(
    lines: list[str], blocks: Mapping, data: Any, paths: Mapping[str, Iterable[str]]
) -> tuple[list[str], dict]:
    """The defaults' layer block with ``paths`` filled, as text and as data."""
    start, end = _block(lines, blocks, "layers", "the defaults")
    named = [layer.get("id") for layer in (data or {}).get("map") or []]
    unknown = [layer_id for layer_id in paths if layer_id not in named]
    if unknown:
        raise RulesetError([
            f"layer {layer_id!r} is not one the defaults name ({', '.join(named)})"
            for layer_id in unknown
        ])
    chunk = list(lines[start:end])
    current = None
    filled = set()
    for i, line in enumerate(chunk):
        m = _LAYER_ID.match(line)
        if m is not None:
            current = m.group(1)
        empty = _EMPTY_PATHS.match(line)
        if empty is not None and current in paths:
            values = json.dumps([str(glob) for glob in paths[current]], ensure_ascii=False)
            chunk[i] = f"{empty.group(1)}paths: {values}\n"
            filled.add(current)
    missing = [layer_id for layer_id in paths if layer_id not in filled]
    if missing:
        raise RulesetError([
            f"layer {layer_id!r} has no empty paths in the defaults to fill"
            for layer_id in missing
        ])
    value = copy.deepcopy(dict(data))
    for layer in value.get("map") or []:
        if layer.get("id") in paths:
            layer["paths"] = [str(glob) for glob in paths[layer["id"]]]
    return chunk, value


_KEY_LINE = re.compile(r"( *)([A-Za-z_][\w-]*):(.*)$")


def _key_lines(chunk: list[str]) -> dict[str, int]:
    """Each mapping key of a block's text by its dotted path, from the
    block's own key down, and the line it is written on. A list item's lines
    are not keys of the block."""
    stack: list[tuple[int, str]] = []
    found: dict[str, int] = {}
    for index, line in enumerate(chunk):
        m = _KEY_LINE.match(line.rstrip("\n"))
        if m is None:
            continue
        indent = len(m.group(1))
        while stack and stack[-1][0] >= indent:
            stack.pop()
        stack.append((indent, m.group(2)))
        found.setdefault(".".join(key for _indent, key in stack), index)
    return found


def _empty_value(value: Any) -> bool:
    """``null``, ``[]``, ``{}``, or a mapping of nothing but those."""
    if isinstance(value, Mapping):
        return all(_empty_value(v) for v in value.values())
    return value is None or value == []


def _plain(value: Any) -> bool:
    """Plain YAML data: text, numbers, booleans, null, and lists and
    mappings of those, keyed by text."""
    if value is None or isinstance(value, str | bool | int | float):
        return True
    if isinstance(value, list):
        return all(_plain(v) for v in value)
    if isinstance(value, Mapping):
        return all(isinstance(k, str) and _plain(v) for k, v in value.items())
    return False


def _flow(value: Any) -> str:
    """``value`` in YAML's flow style: JSON, which YAML reads as written."""
    return json.dumps(value, ensure_ascii=False)


def _filled_plugins(
    chunk: list[str], data: Mapping, fill: Mapping[str, Any]
) -> tuple[list[str], dict]:
    """The defaults' plugins block with each key ``fill`` names given its
    value, as text and as data (DEC_ADR_033_I7).

    A key is dotted below the block (``map``, ``host.composition_root``,
    ``registries.presence``) and must be one the block writes on a line of
    its own with an empty value (:func:`_empty_value`). A list of mappings
    is written as a block list of block mappings, each value in flow style,
    so a later line edit reaches each entry (:func:`set_plugin_ruling`); any
    other value goes in flow style on the key's line, its comment kept. The
    block's ``origin.digest`` becomes the digest of the block as shipped, so
    the filled copy reads as the project's (diverged), never as updatable.
    Refused whole (:class:`RulesetError`), naming every key it cannot fill.
    """
    chunk, value = list(chunk), copy.deepcopy(dict(data))
    problems: list[str] = []
    for key, given in fill.items():
        problem = _fill_one(chunk, value, key, given)
        if problem is not None:
            problems.append(problem)
    if problems:
        raise RulesetError(problems)
    origin = _key_lines(chunk).get(f"{PLUGINS_KEY}.origin")
    shipped = origin_digest(data)
    if origin is not None and ORIGIN_PLACEHOLDER in chunk[origin]:
        chunk[origin] = chunk[origin].replace(ORIGIN_PLACEHOLDER, shipped)
        value["origin"]["digest"] = shipped
    return chunk, value


def _fill_one(chunk: list[str], value: dict, key: str, given: Any) -> str | None:
    """Write one fill into ``chunk`` and ``value`` in place, or say why not."""
    at = _key_lines(chunk).get(f"{PLUGINS_KEY}.{key}")
    parts = key.split(".")
    node: Any = value
    for part in parts[:-1]:
        node = node.get(part) if isinstance(node, Mapping) else None
    if at is None or not isinstance(node, Mapping) or parts[-1] not in node:
        return f"plugins.{key} is not a key the defaults' plugins block writes on a line of its own"
    written = chunk[at].rstrip("\n").split(":", 1)[1]
    text, hashed, comment = written.partition(" #")
    if not text.strip():
        return f"plugins.{key} is written as a block below its line; fill its keys instead"
    if not _empty_value(node[parts[-1]]):
        return f"plugins.{key} is not empty in the defaults, so it is not filled"
    if not _plain(given):
        return f"plugins.{key}: the value must be plain YAML data"
    indent = " " * (len(chunk[at]) - len(chunk[at].lstrip(" ")))
    tail = f"{text[len(text.rstrip()):]} #{comment}" if hashed else ""
    if isinstance(given, list) and given and all(isinstance(v, Mapping) for v in given):
        lines = [f"{indent}{parts[-1]}:{tail}\n"]
        for entry in given:
            for n, (name, item) in enumerate(entry.items()):
                lead = f"{indent}  - " if n == 0 else f"{indent}    "
                lines.append(f"{lead}{name}: {_flow(item)}\n")
        chunk[at:at + 1] = lines
    else:
        chunk[at] = f"{indent}{parts[-1]}: {_flow(given)}{tail}\n"
    node[parts[-1]] = copy.deepcopy(given)
    return None


def _read_back(text: str, expected: Mapping) -> None:
    """Refuse a merge that does not read back as ``expected``, with each added
    placeholder ``origin`` read as the digest it was stamped with."""
    want = copy.deepcopy(dict(expected))
    stamped = [*(want.get("rules") or []), *(want.get(block) for block in BLOCK_KEYS)]
    for entry in stamped:
        origin = entry.get("origin") if isinstance(entry, dict) else None
        if isinstance(origin, dict) and origin.get("digest") == ORIGIN_PLACEHOLDER:
            origin["digest"] = origin_digest(entry)
    if yaml.safe_load(text) != want:
        raise _unread()


def _unread() -> RulesetError:
    return RulesetError([(
        "the merged ruleset does not read back as the project's ruleset plus "
        "the defaults' additions, so nothing was merged; write the project's "
        "sections and rules as block lists, one item per id"
    )])


def _node_value(node: Any, key: str) -> Any:
    if not isinstance(node, yaml.MappingNode):
        return None
    return next((v for k, v in node.value if getattr(k, "value", None) == key), None)


# -- the user's edits, and the adopt writer's reads (ADR-032 increment 2) --------------------
#
# Each edit is made on the text, line by line, so every byte the project
# wrote is kept, comments and folded statements included, as
# :func:`merge_defaults` keeps them; and each is refused unless the result
# reads back as exactly the ruleset meant (DEC_ADR_032_I2).


class EditUnwritable(RulesetError):
    """A ruleset edit the line editor cannot make in place. ``entry`` is the
    text the command prints to add by hand instead."""

    def __init__(self, problems: Iterable[str], entry: str) -> None:
        super().__init__(problems)
        self.entry = entry


@dataclass(frozen=True)
class RulesetEdit:
    """One edit of a ruleset's text: the result, and the lines it wrote."""

    text: str
    #: The written lines as they would be added by hand.
    entry: str


#: How each default the project holds stands against the shipped one
#: (ADR-032 D8): its copy as copied and the shipped one the same; its copy
#: as copied and the shipped one moved since; its copy changed by the user.
CURRENT_DEFAULT = "current"
UPDATABLE_DEFAULT = "updatable"
DIVERGED_DEFAULT = "diverged"
#: The id a standing gives the layer map, and the plugins block's
#: (ADR-033 increment 1), and the top-level blocks a default ``origin`` is
#: stamped on beside the rules'.
LAYERS_KEY = "layers"
PLUGINS_KEY = "plugins"
BLOCK_KEYS = (LAYERS_KEY, PLUGINS_KEY)


@dataclass(frozen=True)
class DefaultStanding:
    """One default the project holds with an ``origin``, and how it stands."""

    id: str
    standing: str


def _text_lines(text: str) -> list[str]:
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    return lines


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _has_content(line: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and not stripped.startswith("#")


def _key_at(lines: list[str], lo: int, hi: int, indent: int, key: str) -> int | None:
    """The line in ``[lo, hi)`` holding ``key`` at exactly ``indent``."""
    pattern = re.compile(rf" {{{indent}}}{re.escape(key)}:(?:\s|$)")
    return next((i for i in range(lo, hi) if pattern.match(lines[i])), None)


def _value_end(lines: list[str], key_line: int, hi: int, indent: int) -> int:
    """One past the last content line of the value under ``key_line``."""
    last = key_line + 1
    for i in range(key_line + 1, hi):
        line = lines[i]
        if not _has_content(line):
            continue
        deeper = _indent_of(line) > indent
        listed = _indent_of(line) == indent and line.lstrip(" ").startswith("- ")
        if not (deeper or listed):
            break
        last = i + 1
    return last


def _last_content(lines: list[str], lo: int, hi: int) -> int:
    """One past the last content line in ``[lo, hi)``."""
    return next((i + 1 for i in range(hi - 1, lo - 1, -1) if _has_content(lines[i])), lo + 1)


def _block_indent(lines: list[str], start: int, end: int) -> int:
    """The indent of a top-level block's own keys."""
    return next((_indent_of(lines[i]) for i in range(start + 1, end) if _has_content(lines[i])), 2)


def _inline_value(line: str) -> str:
    return line.split(":", 1)[1].split("#", 1)[0].strip()


def _in_list(
    lines: list[str], key_line: int, end: int, items: list, wanted: str
) -> tuple[int, int, int]:
    """The span of the item whose ``id`` is ``wanted`` in the block list under
    ``key_line``: its first line, one past its last, and its keys' indent."""
    indent, starts = _item_starts(lines, key_line, end)
    if indent is None or len(starts) != len(items):
        raise RulesetError([f"the list holding {wanted!r} could not be read item by item"])
    for n, item in enumerate(items):
        if isinstance(item, Mapping) and item.get("id") == wanted:
            hi = starts[n + 1] if n + 1 < len(starts) else end
            return starts[n], hi, indent + 2
    raise RulesetError([f"no item {wanted!r} in the list"])


def _rule_span(lines: list[str], data: Mapping, rule_id: str) -> tuple[int, int, int]:
    blocks = _top_blocks(lines)
    start, end = _block(lines, blocks, "rules", "the ruleset")
    return _in_list(lines, start, end, _entries(data, "rules"), rule_id)


def _layer_span(lines: list[str], data: Mapping, layer_id: str) -> tuple[int, int, int]:
    blocks = _top_blocks(lines)
    start, end = _block(lines, blocks, "layers", "the ruleset")
    indent = _block_indent(lines, start, end)
    map_line = _key_at(lines, start + 1, end, indent, "map")
    if map_line is None or _inline_value(lines[map_line]):
        raise RulesetError(["the layer map is not written as a block list to edit"])
    stop = _value_end(lines, map_line, end, indent)
    return _in_list(lines, map_line, stop, list((data.get("layers") or {}).get("map") or []), layer_id)


def _layers_span(lines: list[str]) -> tuple[int, int, int]:
    blocks = _top_blocks(lines)
    start, end = _block(lines, blocks, "layers", "the ruleset")
    return start, end, _block_indent(lines, start, end)


def _quoted(value: Any) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def _ruled_keys(ruled: Mapping) -> tuple[str, ...]:
    """The keys a ruled entry is written with: ``signed`` only when given."""
    return (*_RULED_KEYS, RULED_SIGNED) if ruled.get(RULED_SIGNED) else _RULED_KEYS


def _ruled_value(ruled: Mapping) -> dict[str, str]:
    """``ruled`` as its written lines read back."""
    return {key: str(ruled[key]) for key in _ruled_keys(ruled)}


def _ruled_lines(ruled: Mapping, indent: int) -> list[str]:
    pad = " " * indent
    return [f"{pad}ruled:\n",
            *(f"{pad}  {key}: {_quoted(ruled[key])}\n" for key in _ruled_keys(ruled))]


def _exception_lines(exception: Mapping, indent: int) -> list[str]:
    pad = " " * indent
    lines = [f"{pad}- path: {_quoted(exception['path'])}\n",
             f"{pad}  reason: {_quoted(exception['reason'])}\n"]
    if exception.get("fingerprint"):
        lines.append(f"{pad}  fingerprint: {_quoted(exception['fingerprint'])}\n")
    return lines + _ruled_lines(exception["ruled"], indent + 2)


def _exact(text: str, expected: Any, entry: str) -> None:
    try:
        reread = yaml.safe_load(text)
    except yaml.YAMLError:
        reread = None
    if reread != expected:
        raise EditUnwritable([(
            "the edited ruleset does not read back as the ruleset plus the edit, so "
            "nothing was written; add the entry by hand"
        )], entry)


def add_exception(
    text: str, exception: Mapping, *, rule: str | None = None, layer: str | None = None
) -> RulesetEdit:
    """``text`` with ``exception`` appended to a rule's ``exceptions``, or with
    ``layer``, to that layer's in the map (ADR-032 D7).

    ``exception`` is ``{path, reason, fingerprint?, ruled: {by, date,
    reason}}``. Every other byte is kept. :class:`EditUnwritable` where the
    list is written inline, or the result does not read back as the ruleset
    with the entry added.
    """
    lines = _text_lines(text)
    data = _mapping(text, "the ruleset")
    entry = "".join(_exception_lines(exception, 0))
    expected = copy.deepcopy(data)
    if layer is not None:
        start, end, indent = _layer_span(lines, data, layer)
        node = next(m for m in expected["layers"]["map"] if m.get("id") == layer)
    else:
        start, end, indent = _rule_span(lines, data, str(rule))
        node = next(r for r in expected["rules"] if r.get("id") == rule)
    held = node.get("exceptions")
    if held is not None and not isinstance(held, list):
        raise EditUnwritable(["exceptions is not a list to append to"], entry)
    node["exceptions"] = [*(held or []), {k: v for k, v in exception.items() if v is not None}]
    _list_item(lines, (start, end, indent), "exceptions",
               lambda pad: _exception_lines(exception, pad), entry)
    edited = "".join(lines)
    _exact(edited, expected, entry)
    return RulesetEdit(edited, entry)


def set_severity(
    text: str, ruled: Mapping, *, to: str, rule: str | None = None
) -> RulesetEdit:
    """``text`` with a rule's severity, or with no ``rule`` the layer map's,
    set to ``to``, lower or higher, and its ``ruled`` set (ADR-032 D7,
    DEC_ADR_045_I19B), replacing an older ruling. Every other byte, a trailing
    comment on the severity line included, is kept; refused as :func:`add_exception` is."""
    lines = _text_lines(text)
    data = _mapping(text, "the ruleset")
    entry = f"severity: {_quoted(to) if to == OFF else to}\n" + "".join(_ruled_lines(ruled, 0))
    expected = copy.deepcopy(data)
    node = (
        expected["layers"] if rule is None
        else next(r for r in expected["rules"] if r.get("id") == rule)
    )
    node["severity"] = to
    node["ruled"] = _ruled_value(ruled)

    def span() -> tuple[int, int, int]:
        return _layers_span(lines) if rule is None else _rule_span(lines, data, rule)

    # Quoted where YAML 1.1 would read the bare word as a boolean (``off``).
    spelled = _quoted(to) if to == OFF else to
    start, end, indent = span()
    severity = _key_at(lines, start + 1, end, indent, "severity")
    if severity is not None:
        lines[severity] = re.sub(
            r"(severity:\s*)[^\s#]+", lambda m: m.group(1) + spelled, lines[severity], count=1
        )
    _set_ruled(lines, span(), ruled)
    if severity is None:
        start, end, indent = span()
        at = _last_content(lines, start, end)
        lines[at:at] = [f"{' ' * indent}severity: {spelled}\n"]
    edited = "".join(lines)
    _exact(edited, expected, entry)
    return RulesetEdit(edited, entry)


def retire_rule(text: str, rule_id: str, ruled: Mapping) -> RulesetEdit:
    """``text`` with the rule ``rule_id`` removed and ``{id, ruled}`` appended
    to the top-level ``retired`` list (ADR-032 ruling 13). Every other byte
    is kept; refused as :func:`add_exception` is."""
    lines = _text_lines(text)
    data = _mapping(text, "the ruleset")

    def item(indent: int) -> list[str]:
        return [f"{' ' * indent}- id: {_quoted(rule_id)}\n", *_ruled_lines(ruled, indent + 2)]

    entry = "retired:\n" + "".join(item(2))
    expected = copy.deepcopy(data)
    expected["rules"] = [r for r in expected.get("rules") or [] if r.get("id") != rule_id]
    expected["retired"] = [
        *(expected.get("retired") or []),
        {"id": rule_id, "ruled": _ruled_value(ruled)},
    ]
    start, end, _indent = _rule_span(lines, data, rule_id)
    del lines[start:_last_content(lines, start, end)]
    if not expected["rules"]:
        # The last one: a key with nothing under it would read as no list.
        head = next(n for n, line in enumerate(lines) if line.startswith("rules:"))
        lines[head] = lines[head].replace("rules:", "rules: []", 1)
    blocks = _top_blocks(lines)
    if "retired" in blocks:
        first, last = _block(lines, blocks, "retired", "the ruleset")
        listed, _starts = _item_starts(lines, first, last)
        lines[last:last] = item(2 if listed is None else listed)
    else:
        lines.append("retired:\n")
        lines.extend(item(2))
    edited = "".join(lines)
    _exact(edited, expected, entry)
    return RulesetEdit(edited, entry)


#: What ``add_rules`` reads from its file, and what an added rule may not
#: carry: the ruling writes ``ruled``, a default's copy carries ``origin``,
#: and an exception is a later ruling's (DEC_ADR_043_I1).
_ADDITION_KEYS = frozenset({"sections", "rules"})
_NOT_ADDED = ("ruled", "origin", "exceptions")


def add_rules(
    text: str, additions: str, ruled: Mapping, *, held: Iterable[str] = ()
) -> RulesetEdit:
    """``text`` with the sections and rules of ``additions`` appended, each
    rule given ``ruled`` as its last key (ADR-043 D3, DEC_ADR_043_I1).

    ``additions`` is YAML in the ruleset's shape holding ``rules`` and
    optionally ``sections``; its items' lines are copied as written and
    re-indented to the ruleset's lists, as :func:`merge_defaults` copies a
    default. ``held`` names rule ids the ruleset holds beyond its text (a
    rule derived from a map). Refused (:class:`RulesetError`) where either
    text does not read, the file holds another key or no rule, an item has
    no id, an id is named twice, held, retired or (for a section) already
    there, a rule carries a key the ruling writes, or a list is inline;
    :class:`EditUnwritable` where the result does not read back. Pure."""
    ours = _mapping(text, "the ruleset")
    theirs = _mapping(additions, "the rules to add")
    sections, rules = _additions(ours, theirs, held)
    lines = _text_lines(text)
    source = _text_lines(additions)
    blocks, sources = _top_blocks(lines), _top_blocks(source)
    inserts: list[tuple[int, int, list[str]]] = []
    entry: list[str] = []
    if sections:
        chunks = _chunks(source, sources, "sections", theirs, "the rules to add")
        insert = _appended(lines, blocks, "sections", [chunks[s["id"]] for s in sections])
        inserts.append(insert)
        entry += ["sections:\n", *insert[2]]
    chunks = _chunks(source, sources, "rules", theirs, "the rules to add")
    ruled_chunks = []
    for rule in rules:
        indent, chunk = chunks[rule["id"]]
        at = _last_content(chunk, 0, len(chunk))
        ruled_chunks.append((indent, [*chunk[:at], *_ruled_lines(ruled, indent + 2), *chunk[at:]]))
    insert = _appended(lines, blocks, "rules", ruled_chunks)
    inserts.append(insert)
    entry += ["rules:\n", *insert[2]]
    for index, _order, added in sorted(inserts, key=lambda i: i[0], reverse=True):
        lines[index:index] = added
    expected = copy.deepcopy(dict(ours))
    if sections:
        expected["sections"] = [*_entries(ours, "sections"), *sections]
    expected["rules"] = [
        *_entries(ours, "rules"), *({**r, "ruled": _ruled_value(ruled)} for r in rules)
    ]
    edited = "".join(lines)
    _exact(edited, expected, "".join(entry))
    return RulesetEdit(edited, "".join(entry))


def _additions(
    ours: Mapping, theirs: Mapping, held: Iterable[str]
) -> tuple[list[Mapping], list[Mapping]]:
    """The sections and rules ``add_rules`` appends, each checked first."""
    stray = sorted(str(key) for key in theirs if key not in _ADDITION_KEYS)
    if stray:
        raise RulesetError([
            f"the rules to add hold {', '.join(stray)}; the file holds only sections and rules"
        ])
    sections, rules = _entries(theirs, "sections"), _entries(theirs, "rules")
    if not rules:
        raise RulesetError(["the rules to add name no rule"])
    problems: list[str] = []
    seen: set[str] = set()
    for item in (*sections, *rules):
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            problems.append("an item of the rules to add has no id")
        elif item_id in seen:
            problems.append(f"{item_id} is named twice in the rules to add")
        seen.add(item_id)
    if problems:
        raise RulesetError(problems)
    held_rules = {*held, *(r.get("id") for r in _entries(ours, "rules"))}
    retired = {r.get("id") for r in _entries(ours, "retired")}
    held_sections = {s.get("id") for s in _entries(ours, "sections")}
    for section in sections:
        if section["id"] in held_sections:
            problems.append(f"the ruleset holds the section {section['id']} already")
    for rule in rules:
        if rule["id"] in held_rules:
            problems.append(f"the ruleset holds {rule['id']} already; a rule id is never reused")
        elif rule["id"] in retired:
            problems.append(f"{rule['id']} is retired; a rule id is never reused")
        carried = [key for key in _NOT_ADDED if key in rule]
        if carried:
            problems.append(
                f"{rule['id']} carries {', '.join(carried)}: the ruling writes ruled, a "
                f"default's copy carries origin, a later ruling adds exceptions"
            )
    if problems:
        raise RulesetError(problems)
    return sections, rules


def _plugin_span(lines: list[str], data: Mapping, plugin_id: str, entry: str) -> tuple[int, int, int]:
    """The span of the plugins map's entry ``plugin_id``, as :func:`_in_list`
    gives it; :class:`EditUnwritable` where the map is written inline."""
    blocks = _top_blocks(lines)
    start, end = _block(lines, blocks, PLUGINS_KEY, "the ruleset")
    indent = _block_indent(lines, start, end)
    map_line = _key_at(lines, start + 1, end, indent, "map")
    if map_line is None or _inline_value(lines[map_line]):
        raise EditUnwritable(["the plugins map is not written as a block list to edit"], entry)
    stop = _value_end(lines, map_line, end, indent)
    items = list((data.get(PLUGINS_KEY) or {}).get("map") or [])
    return _in_list(lines, map_line, stop, items, plugin_id)


def _value_lines(key: str, value: Mapping, indent: int) -> list[str]:
    """``key`` and the mapping under it, a list written in flow style and a
    ``ruled`` as :func:`_ruled_lines` writes it."""
    pad = " " * indent
    lines = [f"{pad}{key}:\n"]
    for name, item in value.items():
        if name == "ruled":
            lines += _ruled_lines(item, indent + 2)
        elif isinstance(item, list | tuple):
            lines.append(f"{pad}  {name}: [{', '.join(_quoted(v) for v in item)}]\n")
        else:
            lines.append(f"{pad}  {name}: {_quoted(item)}\n")
    return lines


def _spelled_value(value: Mapping) -> dict:
    """``value`` as the written lines read back: every scalar a string."""
    return {
        name: _ruled_value(item) if name == "ruled"
        else [str(v) for v in item] if isinstance(item, list | tuple)
        else str(item)
        for name, item in value.items()
    }


def set_plugin_ruling(text: str, plugin_id: str, key: str, value: Mapping) -> RulesetEdit:
    """``text`` with the plugins map entry ``plugin_id``'s ``key`` set to
    ``value`` (ADR-033 D21, D23; DEC_ADR_033_I5): ``essential: {reason,
    ruled}`` or ``approved: {capabilities, ruled}``, replacing what the entry
    held there, or appended at the entry's end. Every other byte is kept;
    refused as :func:`add_exception` is, a map or entry written inline
    included."""
    lines = _text_lines(text)
    data = _mapping(text, "the ruleset")
    entry = "".join(_value_lines(key, value, 0))
    expected = copy.deepcopy(data)
    node = next(
        (m for m in ((expected.get(PLUGINS_KEY) or {}).get("map") or [])
         if isinstance(m, Mapping) and m.get("id") == plugin_id),
        None,
    )
    if node is None:
        raise RulesetError([f"the plugins map has no entry {plugin_id!r}"])
    node[key] = _spelled_value(value)
    start, end, indent = _plugin_span(lines, data, plugin_id, entry)
    held = _key_at(lines, start + 1, end, indent, key)
    written = _value_lines(key, value, indent)
    if held is not None:
        lines[held:_value_end(lines, held, end, indent)] = written
    else:
        at = _last_content(lines, start, end)
        lines[at:at] = written
    edited = "".join(lines)
    _exact(edited, expected, entry)
    return RulesetEdit(edited, entry)


def widen_rule(
    text: str, rule_id: str, applies_to: Sequence[str] = (), links: Sequence[str] = ()
) -> str:
    """``text`` with each path the rule ``rule_id`` does not hold yet added at
    the end of its ``applies_to`` and its ``links`` (ADR-047 D6).

    Where a page's text moves, a rule that names the page names its new places
    too, and keeps the old name beside them. Adding widens, so it needs no
    ruling (DEC_ADR_032_D7), and nothing here takes a path out. A path is
    written in the list's own style and spelled as its last entry is; a list
    the rule lacks is written at the rule's end, in the style of its
    ``applies_to``. Every other byte is kept, and ``text`` itself comes back
    where there is nothing to add.

    Refused (:class:`RulesetError`) for a rule the text does not write, one
    derived from a map included, and for a key that is not a list;
    :class:`EditUnwritable` where the result does not read back as the ruleset
    with those paths added, as for a list two rules share. Pure.
    """
    data = _mapping(text, "the ruleset")
    expected = copy.deepcopy(dict(data))
    rule = next((r for r in _entries(expected, "rules") if r.get("id") == rule_id), None)
    if rule is None:
        raise RulesetError([(
            f"the ruleset writes no rule {rule_id!r}, so nothing it watches is widened; a "
            f"rule derived from a map is widened in the map"
        )])
    added: dict[str, list[str]] = {}
    for key, paths in (("applies_to", applies_to), ("links", links)):
        held = rule.get(key, [])
        if not isinstance(held, list):
            raise RulesetError([f"rule {rule_id!r}: {key} is not a list to add to"])
        new = [path for path in dict.fromkeys(paths) if path not in held]
        if new:
            added[key] = new
            rule[key] = [*held, *new]
    if not added:
        return text
    entry = "".join(
        f"{key}:\n" + "".join(f"  - {_quoted(path)}\n" for path in new)
        for key, new in added.items()
    )

    def widened(written: str) -> str:
        for key, new in added.items():
            written = _with_paths(written, key, new)
        return written

    edited = _rule_rewritten(text, data, rule_id, widened, entry)
    _exact(edited, expected, entry)
    return edited


def _rule_rewritten(
    text: str, data: Mapping, rule_id: str, rewrite: Callable[[str], str], entry: str
) -> str:
    """``text`` with the lines that write the rule ``rule_id`` as ``rewrite``
    gives them back; :class:`EditUnwritable`, holding ``entry``, where they do
    not read on their own."""
    lines = _text_lines(text)
    start, end, _indent = _rule_span(lines, data, rule_id)
    begins = sum(len(line) for line in lines[:start])
    ends = begins + sum(len(line) for line in lines[start:_last_content(lines, start, end)])
    try:
        written = rewrite(text[begins:ends])
    except yaml.YAMLError as exc:  # an alias of something outside the rule
        raise EditUnwritable(
            [f"rule {rule_id!r} is not written whole in one place"], entry
        ) from exc
    return text[:begins] + written + text[ends:]


#: What ``amend_rules`` reads from its file, and from each of its rules
#: (DEC_ADR_045_I1, DEC_ADR_045_I19B). Only ``places``, a rule's whole list, can
#: take a path out, so it is always ruled on.
_AMENDMENT_KEYS = frozenset({"decision", "own_words", "rules"})
_WIDENED = ("applies_to", "links")
_PLACES = "places"
_AMENDED_RULE_KEYS = frozenset({"id", "statement", _PLACES, *_WIDENED})
#: How wide the request a person reads is written.
_REQUEST_WIDTH = 78


def amend_rules(
    text: str, amendments: str, ruled: Mapping, *, derived: Iterable[str] = ()
) -> RulesetEdit:
    """``text`` with the rules ``amendments`` names reworded, widened, or given
    another list of places (DEC_ADR_045_D4, DEC_ADR_045_I1, DEC_ADR_045_I19B).

    ``amendments`` is YAML: ``decision``, the need that decided it, or
    ``own_words: true`` where the words are the user's own, and ``rules``, each
    an ``id`` with a new ``statement`` (whole), the ``applies_to`` and ``links``
    it gains, and ``places``, its whole list of places in place of
    ``applies_to``: what is not in it goes, and what stays keeps its line.
    Paths go in through :func:`widen_rule`; a statement takes the old one's
    place, its lines copied as written. Where a rule's words or its whole list
    change, its ``ruled`` becomes ``ruled``, and its ``amended`` gains the day,
    the reason and the decision, if there is one; a rule that only gains paths
    keeps both, since widening needs no ruling (DEC_ADR_032_D7).

    The entry is what the user reads before they sign: per rule the words it
    had, as a comment, then what is written, what the rule held already, and of
    a whole list what goes and what comes. ``derived`` names the rules derived from a map. Refused
    (:class:`RulesetError`) where either text does not read, a key is not one
    of these, a rule is not in the ruleset, derived or named twice, new words
    or places are neither decided nor the user's own, or both, ``places``
    stands beside ``applies_to``, is empty or as it is, or nothing would change;
    :class:`EditUnwritable`, holding the whole entry, where a rule cannot be
    edited in place. Pure."""
    ours = _mapping(text, "the ruleset")
    theirs = _mapping(amendments, "the changes")
    rules = _amendments(ours, theirs, derived)
    source = _text_lines(amendments)
    chunks = _chunks(source, _top_blocks(source), "rules", theirs, "the changes")
    expected = copy.deepcopy(dict(ours))
    held = {rule["id"]: rule for rule in _entries(expected, "rules") if "id" in rule}
    amended = {"on": str(ruled["date"]), "note": str(ruled["reason"])}
    if theirs.get("decision") is not None:
        amended["adr"] = theirs["decision"]
    reworded: dict[str, list[str]] = {}
    placed: dict[str, list[str]] = {}
    items: list[list[str]] = []
    shown: dict[tuple[str, ...], str] = {}
    for asked in rules:
        rule = held[asked["id"]]
        item = [f"  - id: {asked['id']}\n"]
        if "statement" in asked and _same_words(asked["statement"], rule.get("statement")):
            item.append("    # It has these words already.\n")
        elif "statement" in asked:
            words = _statement_lines(chunks[asked["id"]], asked["id"])
            reworded[asked["id"]] = words
            item += [*_old_words(rule.get("statement")), *_reindent(words, 4)]
            rule["statement"] = asked["statement"]
        if _PLACES in asked:
            placed[asked["id"]] = asked[_PLACES]
            item += _placed(rule, asked[_PLACES])
        for key in _WIDENED:
            item += _gained(rule, key, asked.get(key, []), shown)
        if asked["id"] in reworded or asked["id"] in placed:
            item += ["    amended:\n", *_amendment_lines(amended, 6), *_ruled_lines(ruled, 4)]
            rule["amended"] = [*(rule.get("amended") or []),
                               *yaml.safe_load("".join(_amendment_lines(amended, 0)))]
            rule["ruled"] = _ruled_value(ruled)
        items.append(item)
    if expected == ours:
        raise RulesetError(["the file changes nothing: the ruleset holds all of it already"])
    entry = "".join(["rules:\n", *(line for item in items for line in item)])
    edited = text
    try:
        for asked in rules:
            gains = [asked.get(key, []) for key in _WIDENED]
            if any(gains):
                edited = widen_rule(edited, asked["id"], *gains)
            if asked["id"] in placed:
                edited = _put_places(edited, asked["id"], placed[asked["id"]])
        lines = _text_lines(edited)
        for rule_id, words in reworded.items():
            _reword(lines, ours, rule_id, words)
        for rule_id in dict.fromkeys((*reworded, *placed)):
            _list_item(lines, _rule_span(lines, ours, rule_id), "amended",
                       lambda pad: _amendment_lines(amended, pad), "")
            _set_ruled(lines, _rule_span(lines, ours, rule_id), ruled)
    except EditUnwritable as exc:
        raise EditUnwritable(exc.problems, entry) from exc
    edited = "".join(lines)
    _exact(edited, expected, entry)
    return RulesetEdit(edited, entry)


def _amendments(ours: Mapping, theirs: Mapping, derived: Iterable[str]) -> list[Mapping]:
    """The rules ``amend_rules`` changes, each checked first."""
    stray = sorted(str(key) for key in theirs if key not in _AMENDMENT_KEYS)
    if stray:
        raise RulesetError([(
            f"the changes hold {', '.join(stray)}; the file holds only decision, own_words "
            f"and rules"
        )])
    rules = _entries(theirs, "rules")
    if not rules:
        raise RulesetError(["the file of changes names no rule"])
    decision, own = theirs.get("decision"), theirs.get("own_words")
    decided = own is True or (isinstance(decision, str) and bool(decision.strip()))
    held = {rule.get("id"): rule for rule in _entries(ours, "rules")}
    from_a_map = set(derived)
    seen: set[str] = set()
    problems: list[str] = []
    if own not in (None, True):
        problems.append("own_words is true, or it is left out")
    elif own and decision is not None:
        problems.append(
            "the file names a decision and says own_words: it is the one or the other")
    for rule in rules:
        rule_id = rule.get("id")
        if not isinstance(rule_id, str) or not rule_id.strip():
            problems.append("an item of the changes has no id")
            continue
        if rule_id in seen:
            problems.append(f"{rule_id} is named twice in the changes")
        elif rule_id in from_a_map:
            problems.append(f"{rule_id} is derived from a map in the ruleset; change the map")
        elif rule_id not in held:
            problems.append(f"the ruleset has no rule {rule_id}")
        seen.add(rule_id)
        other = sorted(str(key) for key in rule if key not in _AMENDED_RULE_KEYS)
        if other:
            problems.append(
                f"{rule_id} names {', '.join(other)}; only its statement and its places are "
                f"changed, and only applies_to and links are added to"
            )
        elif len(rule) == 1:
            problems.append(f"{rule_id} says nothing to change")
        for key in _WIDENED:
            paths = rule.get(key, [])
            if not isinstance(paths, list) or not all(isinstance(p, str) and p for p in paths):
                problems.append(f"{rule_id}: {key} must be a list of what is added to it")
        if _PLACES in rule:
            problems += _places_problems(rule_id, rule, held.get(rule_id) or {})
        if "statement" in rule:
            statement = rule["statement"]
            if not isinstance(statement, str) or not statement.strip():
                problems.append(f"{rule_id}: statement must be the whole new text")
        if not decided and ("statement" in rule or _PLACES in rule):
            problems.append(
                f"{rule_id} gets new {'words' if 'statement' in rule else 'places'}, so the "
                f"file names the decision behind them: decision: <the need's id>, or says "
                f"that they are the user's own: own_words: true"
            )
    if problems:
        raise RulesetError(problems)
    return rules


def _places_problems(rule_id: str, asked: Mapping, held: Mapping) -> list[str]:
    """Why the whole list of places ``asked`` gives a rule cannot take the
    place of the one it holds."""
    places = asked[_PLACES]
    if "applies_to" in asked:
        return [(f"{rule_id} names places and applies_to: places is the whole list, and "
                 f"applies_to is what is added to it")]
    if not isinstance(places, list) or not places or not all(
        isinstance(place, str) and place.strip() for place in places
    ):
        return [f"{rule_id}: places must be the whole list of where it holds, one or more"]
    if set(places) == set(held.get("applies_to") or ()):
        return [f"{rule_id}: places is the list the rule has already, so it changes nothing"]
    return []


def _same_words(new: str, old: Any) -> bool:
    """Do two statements say the same, however their lines are broken?"""
    return isinstance(old, str) and new.split() == old.split()


def _statement_lines(chunk: tuple[int, list[str]], rule_id: str) -> list[str]:
    """The lines an item of the file writes its ``statement`` with, from the
    line's start: copied, so the ruleset keeps the breaks its author chose."""
    indent, written = chunk
    lines = [written[0].replace("- ", "  ", 1), *written[1:]]
    at = _key_at(lines, 0, len(lines), indent + 2, "statement")
    if at is None:
        raise RulesetError([f"{rule_id}: write its statement on a line of its own"])
    return _reindent(lines[at:_value_end(lines, at, len(lines), indent + 2)], -(indent + 2))


def _old_words(statement: Any) -> list[str]:
    """The statement a rule had, as the comment above its new one."""
    pad = "    #   "
    lines = ["    # The words until now:\n"]
    for line in str(statement).strip().splitlines():
        wrapped = textwrap.wrap(line, _REQUEST_WIDTH - len(pad), break_long_words=False)
        lines += [f"{pad}{part}\n" for part in wrapped] or ["    #\n"]
    return lines


def _gained(
    rule: dict, key: str, asked: Sequence[str], shown: dict[tuple[str, ...], str]
) -> list[str]:
    """What ``rule`` gains in ``key``, added to it and as the request's lines.

    A list too long for one line is written out once: the next rule that gains
    the same one refers to it, in words and as YAML's alias, so that fifteen
    rules gaining twenty paths are still read in one sitting. ``shown`` holds
    each list written out so far and the rule it stands at."""
    holds = rule.get(key) or []
    asked = list(dict.fromkeys(asked))
    new = tuple(path for path in asked if path not in holds)
    had = [path for path in asked if path in holds]
    lines = [f"    # It has these already: {', '.join(had)}\n"] if had else []
    if not new:
        return lines
    rule[key] = [*holds, *new]
    inline = f"    {key}: [{', '.join(_quoted(path) for path in new)}]\n"
    if len(inline) <= _REQUEST_WIDTH:
        return [*lines, inline]
    if new in shown:
        name = f"list-{list(shown).index(new) + 1}"
        return [*lines, f"    # the same {len(new)} paths as {shown[new]}\n",
                f"    {key}: *{name}\n"]
    shown[new] = rule["id"]
    return [*lines, f"    {key}: &list-{len(shown)}\n",
            *(f"      - {_quoted(path)}\n" for path in new)]


def _placed(rule: dict, places: Sequence[str]) -> list[str]:
    """``rule`` with ``places`` for its whole list, in the order they are
    written: those that stay, then the new ones; and the request's lines, what
    goes and what comes above the list."""
    holds = rule.get("applies_to") or []
    gone = [path for path in holds if path not in places]
    come = [path for path in dict.fromkeys(places) if path not in holds]
    rule["applies_to"] = [*(path for path in holds if path in places), *come]
    lines = []
    for said, paths in (("It does not hold there any more", gone),
                        ("It holds there from now on", come)):
        if paths:
            lines += [f"    # {said}:\n", *(f"    #   {_quoted(path)}\n" for path in paths)]
    return [*lines, f"    {_PLACES}:\n",
            *(f"      - {_quoted(path)}\n" for path in rule["applies_to"])]


def _put_places(text: str, rule_id: str, places: Sequence[str]) -> str:
    """``text`` with ``places`` for the rule's whole ``applies_to``: the new ones
    added as :func:`widen_rule` adds them, then every other taken out. The
    caller reads the result back."""
    edited = widen_rule(text, rule_id, places)
    return _rule_rewritten(edited, _mapping(edited, "the ruleset"), rule_id,
                           lambda rule: _with_only(rule, "applies_to", places), "")


def _amendment_lines(amended: Mapping, indent: int) -> list[str]:
    """``amended`` as an item of a list: the day, the note, and the decision where
    there is one."""
    pad = " " * indent
    return [f"{pad}{'- ' if at == 0 else '  '}{key}: {_quoted(value)}\n"
            for at, (key, value) in enumerate(amended.items())]


def _reword(lines: list[str], data: Mapping, rule_id: str, words: list[str]) -> None:
    """Write a rule's new statement into ``lines`` where it holds the old one."""
    start, end, indent = _rule_span(lines, data, rule_id)
    at = _key_at(lines, start + 1, end, indent, "statement")
    if at is None:
        raise EditUnwritable([f"{rule_id}: its statement is not on a line of its own"], "")
    lines[at:_value_end(lines, at, end, indent)] = _reindent(words, indent)


def _set_ruled(lines: list[str], span: tuple[int, int, int], ruled: Mapping) -> None:
    """Put ``ruled`` where the entry holds an older ruling, else at its end."""
    start, end, indent = span
    held = _key_at(lines, start + 1, end, indent, "ruled")
    if held is not None:
        lines[held:_value_end(lines, held, end, indent)] = _ruled_lines(ruled, indent)
    else:
        at = _last_content(lines, start, end)
        lines[at:at] = _ruled_lines(ruled, indent)


def _list_item(
    lines: list[str], span: tuple[int, int, int], key: str,
    item: Callable[[int], list[str]], entry: str,
) -> None:
    """Append ``item``, written at the indent it is given, to the block list
    ``key`` of the entry at ``span``, a list it lacks or holds empty begun."""
    start, end, indent = span
    key_line = _key_at(lines, start + 1, end, indent, key)
    begun = [f"{' ' * indent}{key}:\n", *item(indent + 2)]
    if key_line is None:
        at = _last_content(lines, start, end)
        lines[at:at] = begun
    elif _inline_value(lines[key_line]) == "[]":
        lines[key_line:key_line + 1] = begun
    elif _inline_value(lines[key_line]):
        raise EditUnwritable([f"{key} is written inline, so it is not edited in place"], entry)
    else:
        stop = _value_end(lines, key_line, end, indent)
        listed, _starts = _item_starts(lines, key_line, stop)
        lines[stop:stop] = item(indent + 2 if listed is None else listed)


def _with_paths(rule: str, key: str, new: Sequence[str]) -> str:
    """``rule``, the lines that write one rule, with ``new`` at the end of its
    list ``key``, or with that list at the rule's end where it has none."""
    node = yaml.compose(rule).value[0]
    held = _node_value(node, key)
    like = held or _node_value(node, "applies_to")
    entries = like.value if isinstance(like, yaml.SequenceNode) else []
    style = entries[-1].style if entries and isinstance(entries[-1], yaml.ScalarNode) else '"'
    spelled = [_spelled_like(path, style) for path in new]
    inline = ", ".join(spelled)
    if held is not None and held.flow_style:
        at, lead = (entries[-1].end_mark.index, ", ") if entries else (held.end_mark.index - 1, "")
        return f"{rule[:at]}{lead}{inline}{rule[at:]}"
    if held is None and node.flow_style:
        at = node.value[-1][1].end_mark.index
        return f"{rule[:at]}, {key}: [{inline}]{rule[at:]}"
    after = len(rule.rstrip()) if held is None else entries[-1].end_mark.index
    at, line_break = _line_end(rule, after)
    pad = line_break + " " * (held or node).start_mark.column
    if held is not None:
        added = "".join(f"{pad}- {path}" for path in spelled)
    elif like is not None and like.flow_style:
        added = f"{pad}{key}: [{inline}]"
    else:
        added = f"{pad}{key}:" + "".join(f"{pad}  - {path}" for path in spelled)
    return f"{rule[:at]}{added}{rule[at:]}"


def _with_only(rule: str, key: str, kept: Sequence[str]) -> str:
    """``rule``, the lines that write one rule, without the entries of its list
    ``key`` that are not among ``kept``; at least one of them stays."""
    while True:
        held = _node_value(yaml.compose(rule).value[0], key)
        entries = held.value
        at = next((n for n, one in enumerate(entries) if one.value not in kept), None)
        if at is None:
            return rule
        begins, ends = entries[at].start_mark.index, entries[at].end_mark.index
        if not held.flow_style:
            begins = rule.rfind("\n", 0, begins) + 1
            end, line_break = _line_end(rule, ends)
            ends = end + len(line_break)
        elif at + 1 < len(entries):
            ends = entries[at + 1].start_mark.index
        else:
            begins = entries[at - 1].end_mark.index
        rule = rule[:begins] + rule[ends:]


def _line_end(text: str, at: int) -> tuple[int, str]:
    """Where the line ``at`` lies on ends, and the line break it ends with, a
    plain one for the last line of a text that ends without."""
    end = text.find("\n", at)
    if end == -1:
        return len(text), "\n"
    return (end - 1, "\r\n") if text[end - 1 : end] == "\r" else (end, "\n")


#: A path YAML reads bare as the text it is, in either style of list.
_BARE_PATH = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_./*-]*")


def _spelled_like(path: str, style: str | None) -> str:
    """``path`` as a list whose entries are written in ``style`` spells it:
    bare (``None``) where YAML reads it so as the same text, else quoted."""
    if style is None and _BARE_PATH.fullmatch(path) and yaml.safe_load(path) == path:
        return path
    if style == "'" and path.isprintable():
        return "'" + path.replace("'", "''") + "'"
    return _quoted(path)


def fill_defaults(defaults: str, layers: Mapping[str, Iterable[str]] | None = None) -> str:
    """The default set as a project with no ruleset gets it (ADR-032 D8):
    ``defaults`` (``domains/docs.default_ruleset``) with the layers ``layers``
    names given those ``paths`` and every ``origin`` stamped, so each digest is
    of the project's copy. Refused as :func:`merge_defaults` refuses a map."""
    lines = _text_lines(defaults)
    data = _mapping(defaults, "the defaults")
    expected = dict(data)
    if layers:
        blocks = _top_blocks(lines)
        chunk, value = _filled_layers(lines, blocks, data.get("layers"), layers)
        start, end = blocks["layers"]
        lines[start:end] = chunk
        expected["layers"] = value
    text = stamp_origins("".join(lines))
    _read_back(text, expected)
    return text


def default_standings(project: str, defaults: str) -> tuple[DefaultStanding, ...]:
    """How each default ``project`` holds with an ``origin`` stands against
    ``defaults`` as filled for it (ADR-032 D8, DEC_ADR_032_I2).

    Diverged where the copy's digest is not its ``origin.digest``; else
    updatable where the shipped rule's digest is not that either, and
    current where it is. The map's shipped digest is taken with the
    project's own paths, which it filled. A default the project lacks is the
    merge's to add, and not listed.
    """
    ours = _mapping(project, "the project's ruleset")
    theirs = _mapping(defaults, "the defaults")
    shipped = {r.get("id"): r for r in _entries(theirs, "rules")}
    found: list[DefaultStanding] = []
    for rule in _entries(ours, "rules"):
        other = shipped.get(rule.get("id"))
        if isinstance(rule.get("origin"), Mapping) and other is not None:
            found.append(DefaultStanding(
                str(rule["id"]), _standing(rule, origin_digest(other))
            ))
    mine, map_shipped = ours.get("layers"), theirs.get("layers")
    if (
        isinstance(mine, Mapping) and isinstance(mine.get("origin"), Mapping)
        and isinstance(map_shipped, Mapping)
    ):
        paths = {
            layer.get("id"): layer.get("paths")
            for layer in mine.get("map") or [] if isinstance(layer, Mapping)
        }
        filled = copy.deepcopy(dict(map_shipped))
        for layer in filled.get("map") or []:
            if isinstance(layer, dict) and layer.get("id") in paths:
                layer["paths"] = paths[layer["id"]]
        found.append(DefaultStanding(LAYERS_KEY, _standing(mine, origin_digest(filled))))
    mine, block_shipped = ours.get(PLUGINS_KEY), theirs.get(PLUGINS_KEY)
    if (
        isinstance(mine, Mapping) and isinstance(mine.get("origin"), Mapping)
        and isinstance(block_shipped, Mapping)
    ):
        # The block's map is the project's to fill, so a filled block reads as
        # diverged and is never offered to --update (DEC_ADR_033_I1).
        found.append(DefaultStanding(PLUGINS_KEY, _standing(mine, origin_digest(block_shipped))))
    return tuple(found)


def _standing(copied: Mapping, shipped: str) -> str:
    recorded = copied["origin"].get("digest")
    if origin_digest(copied) != recorded:
        return DIVERGED_DEFAULT
    return CURRENT_DEFAULT if shipped == recorded else UPDATABLE_DEFAULT


def replace_default(project: str, defaults: str, rule_id: str) -> str:
    """``project`` with the rule ``rule_id`` replaced by the shipped one, its
    ``origin`` stamped (``--update``, ADR-032 D8). Every other byte is kept;
    refused unless the result reads back as the project's ruleset with that
    one rule replaced."""
    lines = _text_lines(project)
    ours = _mapping(project, "the project's ruleset")
    theirs = _mapping(defaults, "the defaults")
    start, end, indent = _rule_span(lines, ours, rule_id)
    source = _text_lines(defaults)
    chunks = _chunks(source, _top_blocks(source), "rules", theirs, "the defaults")
    if rule_id not in chunks:
        raise RulesetError([f"the defaults hold no rule {rule_id!r}"])
    source_indent, chunk = chunks[rule_id]
    chunk = chunk[: _last_content(chunk, 0, len(chunk))]
    lines[start:_last_content(lines, start, end)] = _reindent(chunk, indent - 2 - source_indent)
    expected = copy.deepcopy(dict(ours))
    expected["rules"] = [
        copy.deepcopy(dict(next(r for r in _entries(theirs, "rules") if r.get("id") == rule_id)))
        if r.get("id") == rule_id else r
        for r in expected["rules"]
    ]
    try:
        text = stamp_origins("".join(lines))
    except yaml.YAMLError as exc:
        raise _unread() from exc
    _read_back(text, expected)
    return text


def unruled_changes(before: Ruleset | None, after: Ruleset) -> tuple[str, ...]:
    """Each change from ``before`` (the base's ruleset) to ``after`` of an
    ``owner: user`` rule or map that carries no new ruling (ADR-032 D7,
    DEC_ADR_032_I2), one line each; empty where there is none.

    A rule or the map removed, lowered, made the project's, narrowed or
    reworded needs its ``ruled`` set and different from the base's; an
    exception added needs its own ``ruled``, equal to none the rule held at
    the base. Adding or widening needs nothing. Pure.
    """
    if before is None:
        return ()
    found: list[str] = []
    for old in (*before.rules, *before.paused):
        if _derived(old) or old.owner != "user":
            continue
        new = after.any_rule(old.id)
        if new is None or _derived(new):
            if not _retired_anew(old.id, before, after):
                found.append(
                    f"{old.id}: removed with no new retired entry ruling it "
                    f"({routes.RETIRE})"
                )
            continue
        changes = _rule_loosened(old, new)
        if changes and (new.ruled is None or new.ruled == old.ruled):
            found.append(f"{old.id}: {', '.join(changes)}, with no new ruled")
        found += _unruled_exceptions(old.id, old.ruled, old.exceptions, new.exceptions)
    if before.layers is not None and before.layers.owner == "user":
        found += _map_unruled(before.layers, after.layers)
    found += _plugins_unruled(before.plugins, after.plugins)
    return tuple(found)


def rulings_in(ruleset: Ruleset) -> tuple[tuple[str, Ruling], ...]:
    """Every :class:`Ruling` ``ruleset`` holds, each with where it sits, in
    the order read (DEC_ADR_037_I2): a rule's, an exception's, the layer
    map's, a retired entry's, the plugins block's and any other, so a ruling
    in a place added later is found too. A list item is named by its ``id``,
    else its ``path``, else its position. Pure."""
    found: list[tuple[str, Ruling]] = []

    def walk(node: Any, where: str) -> None:
        if isinstance(node, Ruling):
            found.append((where, node))
        elif is_dataclass(node) and not isinstance(node, type):
            for spec in fields(node):
                walk(getattr(node, spec.name), f"{where}.{spec.name}" if where else spec.name)
        elif isinstance(node, Mapping):
            for key, value in node.items():
                walk(value, f"{where}[{key}]")
        elif isinstance(node, (list, tuple)):
            for position, item in enumerate(node):
                label = getattr(item, "id", None) or getattr(item, "path", None) or position
                walk(item, f"{where}[{label}]")

    walk(ruleset, "")
    return tuple(found)


def plan_holds_ruling(plan: Mapping[str, Any], ruling: Ruling) -> bool:
    """Does a signed plan's ``entry`` (the lines its command showed and wrote)
    hold a ``ruled`` with exactly ``ruling``'s ``by``, ``date`` and ``reason``
    (DEC_ADR_037_I2)? An entry that does not read as YAML holds none. Pure."""
    payload = plan.get("payload") if isinstance(plan, Mapping) else None
    entry = payload.get("entry") if isinstance(payload, Mapping) else None
    if not isinstance(entry, str):
        return False
    try:
        data = yaml.safe_load(entry)
    except yaml.YAMLError:
        return False
    wanted = (ruling.by, ruling.date, ruling.reason)

    def holds(node: Any) -> bool:
        if isinstance(node, Mapping):
            ruled = node.get("ruled")
            if isinstance(ruled, Mapping):
                when = ruled.get("date")
                when = when.isoformat() if isinstance(when, date) else when
                if (ruled.get("by"), when, ruled.get("reason")) == wanted:
                    return True
            return any(holds(value) for value in node.values())
        if isinstance(node, list):
            return any(holds(item) for item in node)
        return False

    return holds(data)


def _derived(rule: Guideline) -> bool:
    """Derived from a map, so a change to it is the map's to rule on."""
    return rule.layer is not None or rule.plugin_rule is not None


def _retired_anew(rule_id: str, before: Ruleset, after: Ruleset) -> bool:
    """Is ``rule_id`` retired in ``after`` with a ruling the base did not hold
    for it (ruling 13)?"""
    held = {r.ruled for r in before.retired if r.id == rule_id}
    return any(r.id == rule_id and r.ruled not in held for r in after.retired)


def _lowered(old: str, new: str) -> bool:
    return SEVERITY_RANK.get(new, 0) < SEVERITY_RANK.get(old, 0)


def _lost(old: Iterable[str], new: Iterable[str]) -> list[str]:
    kept = set(new)
    return [item for item in old if item not in kept]


def _rule_loosened(old: Guideline, new: Guideline) -> list[str]:
    changes: list[str] = []
    if _lowered(old.severity, new.severity):
        changes.append(f"lowered from {old.severity} to {new.severity}")
    if new.owner != "user":
        changes.append("made the project's")
    narrowed = [
        f"{key} {verb} {', '.join(items)}"
        for key, verb, items in (
            ("phases", "loses", _lost(old.phases, new.phases)),
            ("applies_to", "loses", _lost(old.applies_to, new.applies_to)),
            ("exclude", "gains", _lost(new.exclude, old.exclude)),
        )
        if items
    ]
    widened = replace(
        old.check,
        not_applicable_when=tuple(
            c for c in old.check.not_applicable_when if c in new.check.not_applicable_when
        ),
    )
    if new.check != widened:
        narrowed.append("its check changed")
    if narrowed:
        changes.append("narrowed (" + "; ".join(narrowed) + ")")
    if (old.title, old.statement, old.rationale) != (new.title, new.statement, new.rationale):
        changes.append("reworded")
    if old.fix_kind == "design" and new.fix_kind == "local":
        # Its fails would be fixed by the lander, past the design role and
        # docs-first (ADR-040 ruling 4), so only the user makes it so.
        changes.append("its fix made local")
    return changes


def _unruled_exceptions(
    owner: str,
    ruled: Ruling | None,
    old: Iterable[GuidelineException],
    new: Iterable[GuidelineException],
) -> list[str]:
    old = tuple(old)
    held = {ruled, *(exc.ruled for exc in old)} - {None}
    return [
        f"{owner}: an exception for {exc.path} was added with no new ruled"
        for exc in new
        if exc not in old and (exc.ruled is None or exc.ruled in held)
    ]


def _map_unruled(old: LayerMap, new: LayerMap | None) -> list[str]:
    if new is None:
        return ["the layer map: removed, with no new ruled"]
    changes: list[str] = []
    if _lowered(old.severity, new.severity):
        changes.append(f"lowered from {old.severity} to {new.severity}")
    if new.owner != "user":
        changes.append("made the project's")
    if _lost(old.phases, new.phases) or (new.evidence, new.test) != (old.evidence, old.test):
        changes.append("its phases, evidence or test changed")
    ids = [layer.id for layer in new.layers]
    known = {layer.id: layer for layer in new.layers}
    for layer in old.layers:
        now = known.get(layer.id)
        if now is None:
            changes.append(f"layer {layer.id} dropped")
            continue
        if now.title != layer.title:
            changes.append(f"layer {layer.id} retitled")
        if _lost(layer.paths, now.paths) or _lost(now.exclude, layer.exclude):
            changes.append(f"layer {layer.id} narrowed")
    if [i for i in ids if i in {layer.id for layer in old.layers}] != [
        layer.id for layer in old.layers if layer.id in known
    ]:
        changes.append("its layers moved")
    found = []
    if changes and (new.ruled is None or new.ruled == old.ruled):
        found.append(f"the layer map: {', '.join(changes)}, with no new ruled")
    for layer in old.layers:
        now = known.get(layer.id)
        if now is not None:
            found += _unruled_exceptions(
                f"the layer map's {layer.id}", old.ruled, layer.exceptions, now.exceptions
            )
    return found


def _plugins_unruled(old: PluginMap | None, new: PluginMap | None) -> list[str]:
    """The plugins block's changes no new ruling covers (ADR-033 D6, D21,
    D23; DEC_ADR_033_I5). Whatever the block's owner, an essential or an
    approval added or changed, and a kit_skip gaining a part, each need their
    own ruling, one the base's block held nowhere. Where the base's block is
    the user's, the block narrowed needs the block's ruling, new."""
    found: list[str] = []
    if new is not None:
        found += _entries_unruled(old, new)
    if old is None or old.owner != "user":
        return found
    if new is None:
        return ["the plugins block: removed, with no new ruled", *found]
    changes = _block_narrowed(old, new)
    if changes and (new.ruled is None or new.ruled == old.ruled):
        found.insert(0, f"the plugins block: {', '.join(changes)}, with no new ruled")
    return found


def _held_rulings(block: PluginMap | None) -> set[Ruling]:
    """Every ruling the block holds: its own, and each entry's, essential's
    and approval's."""
    if block is None:
        return set()
    held = {block.ruled}
    for plugin in block.plugins:
        held.add(plugin.ruled)
        held.add(None if plugin.essential is None else plugin.essential.ruled)
        held.add(None if plugin.approved is None else plugin.approved.ruled)
    return held - {None}


def _entries_unruled(old: PluginMap | None, new: PluginMap) -> list[str]:
    held = _held_rulings(old)
    found: list[str] = []
    for plugin in new.plugins:
        was = None if old is None else old.by_id(plugin.id)
        for what, now, then, ruled in (
            ("essential", plugin.essential, None if was is None else was.essential,
             None if plugin.essential is None else plugin.essential.ruled),
            ("approval", plugin.approved, None if was is None else was.approved,
             None if plugin.approved is None else plugin.approved.ruled),
        ):
            if now is not None and now != then and (ruled is None or ruled in held):
                found.append(
                    f"plug-in {plugin.id}: its {what} was added or changed with no new ruled "
                    f"(invariant guidelines plugins "
                    f"{'essential' if what == 'essential' else 'approve'})"
                )
        skipped = _lost(plugin.kit_skip, () if was is None else was.kit_skip)
        if skipped and (plugin.ruled is None or plugin.ruled in held):
            found.append(
                f"plug-in {plugin.id}: kit_skip gains {', '.join(skipped)}, with no new ruled"
            )
    return found


def _block_narrowed(old: PluginMap, new: PluginMap) -> list[str]:
    """What narrows the block: what its derived rules would no longer check."""
    changes: list[str] = []
    if _lowered(old.severity, new.severity):
        changes.append(f"lowered from {old.severity} to {new.severity}")
    if new.owner != "user":
        changes.append("made the project's")
    if (new.evidence, new.test) != (old.evidence, old.test):
        changes.append("its evidence or test changed")
    if old.host.compat_test is not None and new.host.compat_test is None:
        changes.append("host.sdk.compat_test dropped")
    parts = dict(new.kit)
    changes += [f"kit part {part} dropped" for part, _globs in old.kit if part not in parts]
    kinds = {ns.kind for ns in new.namespaces}
    changes += [f"namespace {ns.kind} dropped" for ns in old.namespaces if ns.kind not in kinds]
    surfaces = dict(new.capability_surfaces)
    for name, globs in old.capability_surfaces:
        if name not in surfaces:
            changes.append(f"capability surface {name} dropped")
        elif _lost(globs, surfaces[name]):
            changes.append(f"capability surface {name} loses a glob")
    for kind, (_rule, noun) in REGISTRY_RULES.items():
        was = [registry.path for registry in old.registry(kind)]
        now = [registry.path for registry in new.registry(kind)]
        if was and not now:
            changes.append(f"the {noun} unnamed")
        elif len(was) > 1 and _lost(was, now):
            # The only file replaced by another is the registry moved.
            changes.append(f"the {noun} loses {', '.join(_lost(was, now))}")
    return changes


def load(
    path: Path,
    *,
    registered: Collection[str],
    root: Path | None = None,
    engines: Collection[str] | None = None,
    sources: Collection[str] | None = None,
    files: Callable[[], Iterable[str] | None] | None = None,
) -> Ruleset:
    """Read and validate the ruleset at ``path``, or refuse it whole.

    ``root`` is the project tree the ruleset was read from, which a registry
    path is resolved against, and the ruleset's path in it is the folder a
    catalogue is named from. ``engines``, ``sources`` and ``files`` are as
    :func:`parse` takes them.
    """
    try:
        data = Path(path).read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise RulesetError([f"the ruleset could not be read: {exc}"]) from exc
    location = None
    if root is not None:
        try:
            location = Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            location = None
    return parse(
        text, registered=registered, root=root, engines=engines, location=location,
        sources=sources, files=files,
    )


def parse(
    text: str,
    *,
    registered: Collection[str],
    root: Path | None = None,
    engines: Collection[str] | None = None,
    read: Callable[[str], bytes | None] | None = None,
    location: str | None = None,
    sources: Collection[str] | None = None,
    files: Callable[[], Iterable[str] | None] | None = None,
) -> Ruleset:
    """Validate ruleset ``text`` against the schema version it names.

    ``registered`` is every rule id the registry carries, which is what an
    ``engine`` check must name, and what no guideline id may be (DN-15). ``root`` is the project tree a registry path
    is read from. With none, a ruleset naming a registry is refused, because
    a registry nobody read cannot be said to validate (DN-A9).

    ``engines`` is every guideline engine the project's configured adapters
    offer (``Adapter.guideline_engines``). A pattern rule reading ``code``,
    ``comments`` or ``strings`` needs ``mask``, and is refused without it
    (ADR-012 D4): evaluated over raw text instead, it would read more than it
    says. So do a cochange ``when.in`` and a judgement's ``no_added_match.in``
    (A3.4, A4.2). A ``boundary`` rule needs ``imports`` (DN-A14), and is refused
    without it: no adapter could answer for any file it names. ``None`` asks
    the schema question alone; ``guidelines.ruleset_valid`` always passes
    what the configured adapters offer.

    ``read`` answers a registry's bytes by its project-relative path, or
    ``None`` when it cannot, and is asked instead of ``root``. It is how a
    ruleset is read as a revision held it rather than as the tree holds it
    (``guidelines.baseline_only_shrinks`` reads the base branch's).

    ``location`` is the ruleset's own project-relative path: a version-2
    ``catalogue`` is named from its folder, and read through ``read`` or
    from ``root`` as a registry is.

    ``sources`` is the project's source globs (the configured adapters'
    ``source_globs``), which the plugins map's host rule applies to, ``**``
    where none is given. ``files`` lists the tree's files, project-relative,
    or answers ``None`` when it cannot; it is asked only when the plugins
    block names a globbed composition root and an in-repo plug-in, so that a
    root naming a plug-in's file is refused (ADR-033 D9, DEC_ADR_033_I2).
    Without it no such comparison is made.
    """
    try:
        raw = yamlread.safe_load(text)
    except yaml.YAMLError as exc:
        raise RulesetError([f"the ruleset is not valid YAML: {exc}"]) from exc
    if not isinstance(raw, Mapping):
        raise RulesetError(["the ruleset must be a mapping with version, sections and rules"])
    reader = _Reader(registered, root, engines, read, location, sources, files)
    ruleset = reader.ruleset(raw, digest_of(text.encode("utf-8")))
    if reader.problems:
        raise RulesetError(reader.problems)
    return ruleset


class _Reader:
    """One validation pass, collecting every problem it meets."""

    def __init__(
        self,
        registered: Collection[str],
        root: Path | None,
        engines: Collection[str] | None = None,
        read: Callable[[str], bytes | None] | None = None,
        location: str | None = None,
        sources: Collection[str] | None = None,
        files: Callable[[], Iterable[str] | None] | None = None,
    ) -> None:
        self.registered = frozenset(registered)
        self.sources = tuple(sorted(set(sources or ())))
        self.files = files
        #: What the load notes without refusing, beside the layer notes.
        self.notes: list[str] = []
        self.root = root
        self.read = read
        self.location = location
        #: The schema version being read; a later version's keys are refused,
        #: and ``newer`` maps each such key the next :meth:`unknown` meets to
        #: the version that brought it.
        self.version = 1
        self.newer: dict[str, int] = {}
        self.engines = None if engines is None else frozenset(engines)
        self.problems: list[str] = []
        #: Each registry path read so far, and what it read as. ``None`` is a
        #: registry already refused, so its problems are named once.
        self.registries: dict[str, Registry | None] = {}

    def problem(self, text: str) -> None:
        self.problems.append(text)

    # -- the envelope ---------------------------------------------------------

    def ruleset(self, raw: Mapping, digest: str) -> Ruleset:
        version = raw.get("version")
        readable = type(version) is int and version in RULESET_VERSIONS
        if "version" in raw and not readable:
            # Refused by the version alone (ADR-032 D2): a later schema's keys
            # are not this build's to judge, so naming them would mislead.
            self.problem(
                f"the ruleset is version {version!r}; this build reads versions "
                f"{_and([str(v) for v in RULESET_VERSIONS])}, so a newer "
                f"invariant is needed to read it"
            )
            return Ruleset(RULESET_VERSION, (), (), digest)
        self.version = version if readable else 1
        self.unknown("the ruleset", raw, self.allowed(_TOP_KEYS, _TOP_KEYS_V2, _TOP_KEYS_V3))
        missing = sorted(_TOP_KEYS - set(raw))
        if missing:
            self.problem(f"the ruleset is missing {', '.join(missing)}")
        sections = self.sections(raw.get("sections", []))
        declared = {s.id for s in sections}
        rules = self.rules(raw.get("rules", []), declared)
        layer_map = self.layer_map(raw["layers"]) if self.version >= 2 and "layers" in raw else None
        notes: list[str] = []
        if layer_map is not None:
            derived = self.derived(layer_map, rules)
            if derived and LAYERS_SECTION not in declared:
                sections += (Section(LAYERS_SECTION, LAYERS_SECTION_TITLE),)
            rules += derived
            notes = [f"layer {layer.title} maps no files" for layer in layer_map.layers
                     if not layer.paths]
        plugin_map = (
            self.plugin_map(raw["plugins"]) if self.version >= 3 and "plugins" in raw else None
        )
        if plugin_map is not None and not plugin_map.plugins:
            notes.append("the plugins map names no plug-in")
        elif plugin_map is not None:
            derived = self.plugin_derived(plugin_map, rules)
            if derived and PLUGINS_SECTION not in {s.id for s in sections}:
                sections += (Section(PLUGINS_SECTION, PLUGINS_SECTION_TITLE),)
            rules += derived
        catalogue = (
            self.catalogue(raw["catalogue"]) if self.version >= 2 and "catalogue" in raw else None
        )
        registries = tuple(r for r in self.registries.values() if r is not None)
        retired = (
            self.retired(raw["retired"], {r.id for r in rules})
            if self.version >= 2 and "retired" in raw else ()
        )
        return Ruleset(
            self.version, sections,
            tuple(r for r in rules if r.severity != OFF), digest, registries,
            layers=layer_map, catalogue=catalogue, notes=(*notes, *self.notes),
            paused=tuple(r for r in rules if r.severity == OFF), retired=retired,
            plugins=plugin_map,
        )

    def allowed(self, *by_version: frozenset[str]) -> frozenset[str]:
        """The keys the version being read allows, given the set each version
        allows from version 1 on (the last set given standing for every later
        version). A later version's key is named as one (see :meth:`unknown`)."""
        current = by_version[min(self.version, len(by_version)) - 1]
        self.newer = {}
        for version, keys in enumerate(by_version, start=1):
            for key in keys - current:
                self.newer.setdefault(key, version)
        return current

    def sections(self, raw: Any) -> tuple[Section, ...]:
        if not isinstance(raw, list):
            self.problem("sections must be a list")
            return ()
        found: list[Section] = []
        for position, item in enumerate(raw, start=1):
            where = f"sections[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{where} must be a mapping")
                continue
            section_id = item.get("id")
            if not isinstance(section_id, str) or not section_id.strip():
                self.problem(f"{where}: id must be a non-empty string")
                continue
            where = f"section {section_id!r}"
            self.unknown(where, item, _SECTION_KEYS)
            if any(s.id == section_id for s in found):
                self.problem(f"{where} is declared twice")
                continue
            title = self.text(where, item, "title")
            found.append(Section(section_id, title))
        return tuple(found)

    def rules(self, raw: Any, sections: set[str]) -> tuple[Guideline, ...]:
        if not isinstance(raw, list):
            self.problem("rules must be a list")
            return ()
        found: list[Guideline] = []
        #: Each need id stem met so far and the rule id that gave it (D12).
        stems: dict[str, str] = {}
        for position, item in enumerate(raw, start=1):
            where = f"rules[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{where} must be a mapping")
                continue
            rule_id = item.get("id")
            if not isinstance(rule_id, str) or not _NO_WHITESPACE.fullmatch(rule_id):
                # Whitespace-free because a baseline line and a CLI argument
                # are both split on whitespace (D6).
                self.problem(f"{where}: id must be a non-empty string with no whitespace")
                continue
            where = f"rule {rule_id!r}"
            if any(r.id == rule_id for r in found):
                self.problem(f"{where} is declared twice; a rule id is never reused")
                continue
            stem = needs_reader.id_stem(rule_id)
            twin = stems.setdefault(stem, rule_id)
            if twin != rule_id:
                # ADR-018 D12: each rule is rendered as the need RULE_<stem>, and
                # two needs with one id fail the docs project's build.
                self.problem(
                    f"{where} and rule {twin!r} collide as one need id, "
                    f"{rule_need_id(rule_id)}: a rule id upper-cased, with every "
                    f"character that is not a letter or a digit as _, names one "
                    f"rule need (ADR-018 D12). Rename one of them"
                )
                continue
            if rule_id in self.registered:
                # DN-15: `invariant override <id>` names a registered rule or a
                # guideline, and must never be able to mean both.
                self.problem(
                    f"{where} is the id of a registered rule; a guideline id is never "
                    f"one, so `{routes.ONCE} <id>` names one thing. Rename the "
                    f"guideline, or point at the rule with check kind engine"
                )
                continue
            rule = self.rule(where, item, sections)
            if rule is not None:
                found.append(rule)
        return tuple(found)

    # -- one rule ---------------------------------------------------------------

    def rule(self, where: str, raw: Mapping, sections: set[str]) -> Guideline | None:
        self.unknown(
            where, raw, frozenset(_RULE_REQUIRED) | self.allowed(_RULE_OPTIONAL, _RULE_OPTIONAL_V2)
        )
        absent = [key for key in _RULE_REQUIRED if key not in raw]
        if absent:
            self.problem(f"{where}: missing {', '.join(absent)}")
            return None
        section = raw["section"]
        if section not in sections:
            self.problem(f"{where} names section {section!r}, which no section declares")
        severity = self.severity(where, raw["severity"], str(raw["severity"]))
        applies_to = self.globs(where, raw["applies_to"])
        check = self.check(where, raw["check"], applies_to, str(severity))
        exceptions = self.exceptions(where, raw.get("exceptions", []))
        if check.kind == "cochange" and any(e.fingerprint for e in exceptions):
            # DN-4: a cochange finding describes the change, not the tree, so
            # it has no fingerprint, and such an exception could never apply.
            self.problem(
                f"{where}: an exception names a fingerprint, and a cochange finding "
                f"has no fingerprint; set the trigger file aside by path alone"
            )
        owner = self.owner(where, raw.get("owner", "project"))
        if owner == "user":
            self.user_owned(where, exceptions, check)
        return Guideline(
            id=str(raw["id"]),
            section=str(section),
            title=self.text(where, raw, "title"),
            statement=self.text(where, raw, "statement"),
            severity=str(severity),
            phases=self.phases(where, raw["phases"]),
            applies_to=applies_to,
            check=check,
            exceptions=exceptions,
            rationale=self.optional_text(where, raw, "rationale"),
            links=self.strings(where, "links", raw.get("links", [])),
            amended=self.amendments(where, raw.get("amended", [])),
            owner=owner,
            ruled=self.ruling(where, raw["ruled"]) if "ruled" in raw else None,
            origin=self.origin(where, raw["origin"]) if "origin" in raw else None,
            fix=self.fix(where, raw["fix"]) if "fix" in raw else None,
        )

    def fix(self, where: str, raw: Any) -> str | None:
        """A rule's declared kind of fix (ADR-040 D7), one of :data:`FIX_KINDS`."""
        if raw not in FIX_KINDS:
            self.problem(f"{where}: fix {raw!r} is not one of {', '.join(FIX_KINDS)}")
            return None
        return str(raw)

    def severity(self, where: str, raw: Any, otherwise: str) -> str:
        """A rule's or the map's severity: ``off`` is version 2's (ruling 13).
        YAML 1.1 reads a bare ``off`` as false, so false is read as ``off``."""
        if raw is False:
            raw = OFF
        allowed = RULE_SEVERITIES if self.version >= 2 else SEVERITIES
        if raw not in allowed:
            told = (
                "; off is a version-2 severity" if raw == OFF else ""
            )
            self.problem(
                f"{where}: severity {raw!r} is not one of {', '.join(allowed)}{told}"
            )
            return otherwise
        return str(raw)

    def retired(self, raw: Any, held: set[str]) -> tuple[Retired, ...]:
        """The rules the user retired (ADR-032 ruling 13): ``{id, ruled}``
        each, an id the ruleset still declares refused."""
        if not isinstance(raw, list):
            self.problem("retired must be a list of {id, ruled}")
            return ()
        found: list[Retired] = []
        for position, item in enumerate(raw, start=1):
            at = f"retired[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping with id and ruled")
                continue
            self.unknown(at, item, frozenset({"id", "ruled"}))
            absent = [key for key in ("id", "ruled") if key not in item]
            if absent:
                self.problem(f"{at}: missing {', '.join(absent)}; a retired rule carries "
                             f"the user's ruled: {{by, date, reason}}")
                continue
            rule_id = str(item["id"])
            if rule_id in held:
                self.problem(
                    f"{at}: {rule_id} is retired and declared both; a retired rule is "
                    f"removed from rules"
                )
            if any(r.id == rule_id for r in found):
                self.problem(f"{at}: {rule_id} is retired twice")
            ruled = self.ruling(f"{at} ({rule_id})", item["ruled"])
            if ruled is not None:
                found.append(Retired(rule_id, ruled))
        return tuple(found)

    # -- version 2's keys (ADR-032 D7, D8) ------------------------------------------

    def owner(self, where: str, raw: Any) -> str:
        if raw not in OWNERS:
            self.problem(f"{where}: owner {raw!r} is not one of {', '.join(OWNERS)}")
            return "project"
        return str(raw)

    def user_owned(
        self, where: str, exceptions: Iterable[GuidelineException], check: Check | None
    ) -> None:
        """ADR-032 D7's two load-time refusals on an ``owner: user`` rule."""
        for exc in exceptions:
            if exc.ruled is None:
                self.problem(
                    f"{where} is owner: user, and its exception for {exc.path} carries "
                    f"no ruled: only the user excepts such a rule, recorded as "
                    f"ruled: {{by, date, reason}} (ADR-032 D7)"
                )
        for condition in () if check is None else check.not_applicable_when:
            if condition.claim is not None:
                self.problem(
                    f"{where} is owner: user, and its N/A condition {condition.id!r} is a "
                    f"claim: an agent never answers such a rule N/A, so only a mechanical "
                    f"condition may stand (ADR-032 D7)"
                )

    def ruling(self, where: str, raw: Any) -> Ruling | None:
        at = f"{where} ruled"
        if not isinstance(raw, Mapping):
            self.problem(f"{at} must be a mapping with by, date and reason")
            return None
        self.unknown(at, raw, frozenset((*_RULED_KEYS, RULED_SIGNED)))
        absent = [key for key in _RULED_KEYS if key not in raw]
        if absent:
            self.problem(f"{at}: missing {', '.join(absent)}")
            return None
        when = raw["date"]
        if isinstance(when, date):
            when = when.isoformat()
        elif not (isinstance(when, str) and _ISO_DATE.fullmatch(when)):
            self.problem(f"{at}: date {when!r} must be a date, YYYY-MM-DD")
            when = ""
        signed = raw.get(RULED_SIGNED)
        if RULED_SIGNED in raw and not (isinstance(signed, str) and signed.strip()):
            self.problem(f"{at}: signed must name the signed record's id, a non-empty string")
            signed = None
        return Ruling(by=self.text(at, raw, "by"), date=str(when),
                      reason=self.text(at, raw, "reason"), signed=signed)

    def origin(self, where: str, raw: Any) -> Origin | None:
        at = f"{where} origin"
        if not isinstance(raw, Mapping):
            self.problem(f"{at} must be a mapping with set, version and digest")
            return None
        self.unknown(at, raw, frozenset(_ORIGIN_KEYS))
        absent = [key for key in _ORIGIN_KEYS if key not in raw]
        if absent:
            self.problem(f"{at}: missing {', '.join(absent)}")
            return None
        version = raw["version"]
        if type(version) is not int or version < 1:
            self.problem(f"{at}: version must be a positive whole number")
        digest = raw["digest"]
        if not (isinstance(digest, str) and _FINGERPRINT.fullmatch(digest)):
            self.problem(f"{at}: digest must be twelve lowercase hex digits")
        return Origin(set=self.text(at, raw, "set"), version=version if type(version) is int
                      else 0, digest=str(digest))

    def phases(self, where: str, raw: Any) -> tuple[str, ...]:
        if not isinstance(raw, list):
            self.problem(f"{where}: phases must be a list")
            return ()
        if not raw:
            self.problem(f"{where}: phases names no phase")
        for phase in raw:
            if phase not in PHASES:
                self.problem(
                    f"{where}: phase {phase!r} is not one of {', '.join(PHASES)}"
                )
        return tuple(str(p) for p in raw)

    def globs(self, where: str, raw: Any) -> tuple[str, ...]:
        # A bare string would be iterated character by character, and its `*`
        # matches every path: the AUD-08 and coverage-glob precedent.
        if isinstance(raw, str):
            self.problem(
                f"{where}: applies_to must be a list of glob strings, not a bare string"
            )
            return ()
        if not isinstance(raw, list) or not all(isinstance(g, str) and g for g in raw):
            self.problem(f"{where}: applies_to must be a list of glob strings")
            return ()
        if not raw:
            self.problem(f"{where}: applies_to names nothing, so the rule applies nowhere")
        return tuple(raw)

    def check(
        self, where: str, raw: Any, applies_to: tuple[str, ...], severity: str
    ) -> Check:
        where = f"{where} check"
        if not isinstance(raw, Mapping):
            self.problem(f"{where} must be a mapping")
            return Check(kind="")
        kind = raw.get("kind")
        if kind is None:
            self.problem(f"{where}: missing kind")
            return Check(kind="")
        if kind not in KINDS:
            self.problem(
                f"{where}: unknown check kind {kind!r}; the kinds are {', '.join(KINDS)}"
            )
            return Check(kind=str(kind))
        if kind in TREE_KINDS and self.version < 3:
            self.problem(f"{where}: check kind {kind!r} is a version-3 kind; set version: 3")
            return Check(kind=str(kind))
        required, optional = _CHECK_KEYS[kind]
        if kind == "boundary":
            optional = self.allowed(optional, optional | {"test"}, optional | {"test", "except"})
        if kind in ENGINE_KINDS:
            engine = engine_of(kind, raw.get("engine"))
            required, optional = required + engine.required, optional | engine.optional
        form = raw.get("form")
        if kind == "cochange" and form in _FORM_KEYS:
            form_required, form_optional = _FORM_KEYS[form]
            required, optional = required + form_required, optional | form_optional
        self.unknown(where, raw, frozenset(required) | optional)
        absent = [key for key in required if key not in raw]
        if absent:
            self.problem(f"{where}: missing {', '.join(absent)}")
            return Check(kind=str(kind))
        if kind == "engine":
            return Check(kind="engine", rule=self.registered_rule(where, raw["rule"]))
        if kind in ENGINE_KINDS:
            return self.engine_check(kind, where, raw, applies_to)
        if kind == "cochange":
            return self.cochange(where, raw, severity)
        if kind == "exists":
            return self.exists(where, raw)
        if kind == "listed":
            return self.listed(where, raw)
        return self.judgement(where, raw)

    def registered_rule(self, where: str, raw: Any) -> str:
        if not isinstance(raw, str) or not raw:
            self.problem(f"{where}: rule must be a non-empty string naming a registered rule")
            return ""
        if raw not in self.registered:
            near = get_close_matches(raw, sorted(self.registered), n=1, cutoff=0.6)
            hint = f"; did you mean {near[0]!r}?" if near else ""
            self.problem(f"{where}: rule {raw!r} names no registered rule{hint}")
        return raw

    def engine_check(
        self, kind: str, where: str, raw: Mapping, applies_to: tuple[str, ...]
    ) -> Check:
        """A ``pattern`` or ``boundary`` check, read by its :class:`Engine`
        (DEC_ADR_041_I6). The adapter question is asked only of an engine the
        table names, so an unknown or deferred one is refused as that and
        never as unoffered."""
        name = self.engine(where, raw["engine"], engines_of(kind), kind)
        engine = engine_of(kind, name)
        check = engine.read(self, where, raw, applies_to)
        if (
            engine.name == name and engine.needs is not None
            and self.engines is not None and engine.needs not in self.engines
        ):
            self.problem(f"{where}: {engine.unoffered}")
        return check

    def regex_pattern(self, where: str, raw: Mapping, applies_to: tuple[str, ...]) -> Check:
        """A ``regex`` pattern: ``in``, the lexical scope, and ``match``."""
        scope = self.lexical_scope(where, "in", raw["in"])
        if scope in MASKED_SCOPES and self.engines is not None and "mask" not in self.engines:
            self.problem(
                f"{where}: in {scope!r} needs a lexical mask, and no configured "
                f"ecosystem's adapter offers one; read in: any, or declare an "
                f"ecosystem whose adapter masks these files"
            )
        match = self.regex(where, "match", raw["match"])
        return Check(kind="pattern", engine=REGEX, scope=scope, match=match)

    def markers(self, where: str, raw: Mapping, applies_to: tuple[str, ...]) -> Check:
        """A ``markers`` pattern (ADR-041 D7): ``markers``, a non-empty list of
        :data:`MARKER_KINDS`."""
        kinds = raw["markers"]
        if (
            isinstance(kinds, str) or not isinstance(kinds, list) or not kinds
            or not all(isinstance(k, str) and k for k in kinds)
        ):
            self.problem(
                f"{where}: markers must be a non-empty list of marker kinds, of "
                f"{', '.join(MARKER_KINDS)}"
            )
            kinds = []
        unknown = [k for k in kinds if k not in MARKER_KINDS]
        if unknown:
            self.problem(
                f"{where}: marker kind(s) {', '.join(map(repr, unknown))} are not among "
                f"{', '.join(MARKER_KINDS)}"
            )
        return Check(kind="pattern", engine=MARKERS, markers=tuple(kinds))

    # -- the tree kinds (ADR-033 D5, D6; DEC_ADR_033_I3) ---------------------------

    def exists(self, where: str, raw: Mapping) -> Check:
        """``root``, one project folder, and ``globs`` relative to it."""
        root = self.one_path(where, "root", raw["root"], "folder")
        globs = raw["globs"]
        if isinstance(globs, str):
            self.problem(f"{where}: globs must be a list of glob strings, not a bare string")
            globs = []
        elif not isinstance(globs, list) or not all(isinstance(g, str) and g for g in globs):
            self.problem(f"{where}: globs must be a list of glob strings")
            globs = []
        elif not globs:
            self.problem(f"{where}: globs names nothing")
        for glob in globs:
            if glob.startswith("/") or ".." in glob.split("/"):
                self.problem(
                    f"{where}: globs entry {glob!r} must be relative to root, with no "
                    f"leading / and no .."
                )
        return Check(kind="exists", root=root, globs=tuple(globs))

    def listed(self, where: str, raw: Mapping) -> Check:
        """``file``, its ``entry`` expression with a group ``id``, and ``ids``."""
        rel = self.one_path(where, "file", raw["file"], "file")
        entry = self.expression(where, "entry", raw["entry"], "id")
        ids = raw["ids"]
        if not isinstance(ids, list) or not all(isinstance(i, str) and i for i in ids):
            self.problem(f"{where}: ids must be a list of non-empty strings")
            ids = []
        files = (PluginRegistry(rel, entry),) if rel and entry else ()
        return Check(kind="listed", files=files, ids=tuple(ids))

    def one_path(self, where: str, key: str, raw: Any, what: str) -> str | None:
        """One project-relative path with no glob character."""
        rel = project_relative(raw) if isinstance(raw, str) else None
        if rel in (None, ".") or _GLOB_CHARS & set(rel):
            self.problem(f"{where}: {key} {raw!r} must name one {what} inside the project")
            return None
        return rel

    # -- boundary (DN-A1 to DN-A3, DN-A14) ---------------------------------------

    def imports(self, where: str, raw: Mapping, applies_to: tuple[str, ...]) -> Check:
        """An ``imports`` boundary: exactly one of ``forbid`` and ``only``."""
        if "test" in raw:
            self.problem(
                f"{where}: test belongs to engine fitness; an imports boundary "
                f"names forbid or only"
            )
        given = [key for key in BOUNDARY_LISTS if key in raw]
        if len(given) != 1:
            self.problem(
                f"{where}: give exactly one of forbid and only "
                f"(a deny-list or an allow-only list; except takes globs back out of it)"
            )
            return Check(kind="boundary", engine=IMPORTS)
        (key,) = given
        targets = self.project_globs(where, key, raw[key])
        taken_back = self.taken_back(where, key, targets, raw)
        if key == "forbid":
            # The source side is applies_to (DN-A1). Forbidding one of its own
            # globs would make every file it names a finding against itself.
            own = {project_relative(g) or g for g in applies_to}
            for glob in targets:
                if glob in own:
                    self.problem(
                        f"{where}: forbid repeats applies_to glob {glob!r}, "
                        f"so every file would forbid itself"
                    )
            return Check(kind="boundary", engine=IMPORTS, forbid=targets, except_=taken_back)
        return Check(kind="boundary", engine=IMPORTS, only=targets, except_=taken_back)

    def taken_back(
        self, where: str, key: str, targets: tuple[str, ...], raw: Mapping
    ) -> tuple[str, ...]:
        """A boundary list's ``except``: globs taken back out of it (version 3,
        ADR-033 D9). A glob the list itself names would take all of it back."""
        if "except" not in raw:
            return ()
        globs = self.project_globs(where, "except", raw["except"])
        for glob in globs:
            if glob in targets:
                self.problem(
                    f"{where}: except repeats {key} glob {glob!r}, so it takes back "
                    f"everything that glob names"
                )
        return globs

    def fitness(self, where: str, raw: Mapping, applies_to: tuple[str, ...]) -> Check:
        """A project's own test as the boundary's evidence (ADR-032 D3)."""
        if self.version == 1:
            self.problem(
                f"{where}: engine 'fitness' is a version 2 engine: set version: 2"
            )
        if any(key in raw for key in BOUNDARY_LISTS):
            self.problem(
                f"{where}: a fitness boundary names its test in place of forbid and only"
            )
        if "except" in raw:
            self.problem(
                f"{where}: a fitness boundary names its test in place of forbid and only, "
                f"so it takes no except"
            )
        if "test" not in raw:
            self.problem(f"{where}: missing test, the selector of the project's own test")
            return Check(kind="boundary", engine=FITNESS)
        return Check(kind="boundary", engine=FITNESS, test=self.selector(where, raw["test"]))

    def selector(self, where: str, raw: Any) -> str | None:
        if not isinstance(raw, str) or not raw.strip():
            self.problem(f"{where}: test must be a non-empty string, a test selector")
            return None
        return raw.strip()

    # -- the layer map (ADR-032 D2, D3) -------------------------------------------------

    def layer_map(self, raw: Any) -> LayerMap | None:
        where = "layers"
        if not isinstance(raw, Mapping):
            self.problem("layers must be a mapping with map, the layers innermost first")
            return None
        self.unknown(where, raw, _LAYERS_KEYS)
        if "map" not in raw:
            self.problem("layers: missing map, the layers innermost first")
            return None
        severity = self.severity("layers", raw.get("severity", LAYER_SEVERITY), LAYER_SEVERITY)
        evidence = raw.get("evidence", IMPORTS)
        if evidence not in LAYER_EVIDENCE:
            self.problem(
                f"layers: evidence {evidence!r} is not one of {', '.join(LAYER_EVIDENCE)}"
            )
            evidence = IMPORTS
        test = self.evidence_test(where, raw, evidence, "the project's own layering test")
        owner = self.owner(where, raw.get("owner", "project"))
        layers = self.layers(raw["map"])
        if owner == "user":
            for layer in layers:
                self.user_owned(f"layers map {layer.id!r}", layer.exceptions, None)
        return LayerMap(
            layers=layers,
            severity=str(severity),
            phases=self.phases(where, raw.get("phases", list(LAYER_PHASES))),
            evidence=str(evidence),
            test=test,
            owner=owner,
            ruled=self.ruling(where, raw["ruled"]) if "ruled" in raw else None,
            origin=self.origin(where, raw["origin"]) if "origin" in raw else None,
        )

    def evidence_test(self, where: str, raw: Mapping, evidence: Any, what: str) -> str | None:
        """A map's ``test``: required with ``evidence: fitness``, refused with
        any other evidence; a null ``test`` is no test (ADR-032 D3,
        DEC_ADR_033_I2)."""
        given = raw.get("test") is not None
        if evidence == FITNESS:
            if given:
                return self.selector(where, raw["test"])
            self.problem(f"{where}: evidence fitness needs test, the selector of {what}")
        elif given:
            self.problem(f"{where}: test belongs to evidence fitness")
        return None

    def layers(self, raw: Any) -> tuple[Layer, ...]:
        if not isinstance(raw, list):
            self.problem("layers: map must be a list of layers, innermost first")
            return ()
        if not raw:
            self.problem("layers: map names no layer")
        found: list[Layer] = []
        for position, item in enumerate(raw, start=1):
            at = f"layers map[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping with id, title and paths")
                continue
            layer_id = item.get("id")
            if not isinstance(layer_id, str) or not _NO_WHITESPACE.fullmatch(layer_id):
                # It is a rule id's middle part, so no whitespace (D6).
                self.problem(f"{at}: id must be a non-empty string with no whitespace")
                continue
            at = f"layers map {layer_id!r}"
            if any(layer.id == layer_id for layer in found):
                self.problem(f"{at} is declared twice")
                continue
            self.unknown(at, item, frozenset(_LAYER_REQUIRED) | _LAYER_OPTIONAL)
            title = self.text(at, item, "title")
            if title and any(layer.title == title for layer in found):
                # A finding names layers by title, so two would read as one.
                self.problem(f"{at}: title {title!r} is another layer's title too")
            if "paths" not in item:
                self.problem(f"{at}: missing paths (an empty list is a layer not mapped yet)")
                continue
            found.append(Layer(
                id=layer_id,
                title=title,
                paths=self.project_globs(at, "paths", item["paths"], empty_ok=True),
                exclude=self.project_globs(at, "exclude", item.get("exclude", []), empty_ok=True),
                exceptions=self.exceptions(at, item.get("exceptions", [])),
            ))
        return tuple(found)

    def derived(self, layer_map: LayerMap, declared: tuple[Guideline, ...]) -> tuple[Guideline, ...]:
        """One rule per layer that maps files and has an outer layer that does."""
        found: list[Guideline] = []
        for index, layer in enumerate(layer_map.layers):
            outer = [o for o in layer_map.layers[index + 1 :] if o.paths]
            if layer.paths and outer:
                found.append(_derived_rule(layer_map, layer, outer))
        if (
            found
            and layer_map.evidence == IMPORTS
            and self.engines is not None
            and IMPORTS not in self.engines
        ):
            self.problem(
                "layers: evidence imports needs an adapter that reads the import graph, "
                "and no configured ecosystem's adapter offers one; set layers.evidence: "
                "judgement, or evidence: fitness with layers.test naming the project's "
                f"own layering test, or declare an ecosystem whose adapter does "
                f"({IMPORTS_ADAPTERS})"
            )
        return self.untwinned(found, declared, "the layer map", "the layer")

    def untwinned(
        self, found: list[Guideline], declared: tuple[Guideline, ...], source: str, part: str
    ) -> tuple[Guideline, ...]:
        """The derived rules whose id and need id no declared rule holds; each
        one that does is refused, naming both."""
        taken = {needs_reader.id_stem(rule.id): rule.id for rule in declared}
        kept: list[Guideline] = []
        for rule in found:
            twin = taken.get(needs_reader.id_stem(rule.id))
            if twin is not None:
                self.problem(
                    f"rule {rule.id!r} is derived from {source}, and the declared "
                    f"rule {twin!r} has the same id or need id; rename the declared rule "
                    f"or {part}"
                )
                continue
            kept.append(rule)
        return tuple(kept)

    def plugin_derived(
        self, block: PluginMap, declared: tuple[Guideline, ...]
    ) -> tuple[Guideline, ...]:
        """The import rules a filled map derives (DEC_ADR_033_I2), refused where
        the block's evidence asks for an engine no adapter offers, and the
        notes the map earns: an empty SDK surface (D10), a plug-in with no
        entry point (D9)."""
        found = [
            *_plugin_rules(block, self.sources), *_removal_rules(block, self.location),
            *_ruling_rules(block, self.location, self.sources),
            *_structure_rules(block, self.location),
        ]
        self.structure_notes(block)
        self.removal_notes(block)
        if block.host.sdk_version is None:
            self.notes.append(
                "host.sdk.version is not set, so no plugins.<id>.sdk-range rule is derived"
            )
        if (
            block.evidence == IMPORTS
            and self.engines is not None
            and IMPORTS not in self.engines
        ):
            self.problem(
                "plugins: evidence imports needs an adapter that reads the import graph, "
                "and no configured ecosystem's adapter offers one; set plugins.evidence: "
                "judgement, or evidence: fitness with plugins.test naming the project's "
                f"own test, or declare an ecosystem whose adapter does ({IMPORTS_ADAPTERS})"
            )
        in_repo = [p for p in block.plugins if p.source is None]
        if in_repo and not block.host.sdk_surface:
            self.notes.append(
                "the host SDK surface names no file, so a plug-in may import no host code"
            )
        for plugin in in_repo:
            if not plugin.entry:
                self.notes.append(
                    f"plug-in {plugin.id} names no entry point, so the composition root "
                    f"may import none of its files"
                )
        return self.untwinned(found, declared, "the plugins map", "the plug-in")

    def removal_notes(self, block: PluginMap) -> None:
        """What the removal matrix cannot fill, said (DEC_ADR_033_I4): no block
        selector leaves the empty host and the build profiles without a run;
        one naming no ``{profile}`` leaves every profile without one."""
        selector = block.removal_selector
        if selector is None:
            self.notes.append(
                "plugins.removal_test.selector is null, so the empty host and the build "
                "profiles have no removal run, and a plug-in without its own selector "
                "is a finding of its removal-test rule"
            )
        elif "profile" not in _template_fields(selector):
            self.notes.append(
                "plugins.removal_test.selector names no {profile}, so no build profile "
                "has a removal run of its own"
            )

    def structure_notes(self, block: PluginMap) -> None:
        """What the structure rules leave underived, said (DEC_ADR_033_I3): a
        kit part with no glob, a registry with no path."""
        for part, globs in block.kit:
            if not globs:
                self.notes.append(
                    f"kit part {part} names no glob, so no plugins.<id>.kit-{part} rule "
                    f"is derived"
                )
        for kind in REGISTRY_RULES:
            if not block.registry(kind):
                self.notes.append(_unnamed_registry(kind))

    # -- the plugins block (ADR-033 D1, increment 1, DEC_ADR_033_I1) -------------------

    def plugin_map(self, raw: Any) -> PluginMap | None:
        """The ``plugins`` block, read whole: its shape first, then what holds
        across its parts (:meth:`plugin_semantics`)."""
        where = "plugins"
        if not isinstance(raw, Mapping):
            self.problem("plugins must be a mapping with map, the plug-ins")
            return None
        self.unknown(where, raw, _PLUGINS_KEYS)
        if "map" not in raw:
            self.problem("plugins: missing map, the plug-ins (an empty list is a map not "
                         "filled yet)")
            return None
        severity = self.severity(where, raw.get("severity", PLUGINS_SEVERITY), PLUGINS_SEVERITY)
        evidence = raw.get("evidence", IMPORTS)
        if evidence not in PLUGIN_EVIDENCE:
            self.problem(
                f"plugins: evidence {evidence!r} is not one of {', '.join(PLUGIN_EVIDENCE)}"
            )
            evidence = IMPORTS
        test = self.evidence_test(where, raw, evidence, "the project's own test")
        separator = raw.get("separator", ".")
        if not isinstance(separator, str) or not _NO_WHITESPACE.fullmatch(separator):
            self.problem("plugins: separator must be a non-empty string with no whitespace")
            separator = "."
        kit = self.plugin_kit(raw.get("kit", {}))
        capabilities = self.plugin_vocabulary(raw.get("capabilities", []))
        block = PluginMap(
            plugins=self.plugin_entries(
                raw["map"], separator, {part for part, _globs in kit}, set(capabilities)
            ),
            host=self.plugin_host(raw.get("host", {})),
            kit=kit,
            namespaces=self.plugin_namespaces(raw.get("namespaces", [])),
            separator=separator,
            registries=self.plugin_registries(raw.get("registries", {})),
            capabilities=capabilities,
            capability_surfaces=self.capability_surfaces(
                raw.get("capability_surfaces", {}), set(capabilities)
            ),
            tier_bundles=self.plugin_tiers(raw.get(PLUGIN_TIERS_KEY, [])),
            build_profiles=self.build_profiles(raw.get("build_profiles", [])),
            removal_selector=self.removal_test(
                where, raw.get("removal_test", {"selector": None}), required=False
            ),
            severity=str(severity),
            evidence=str(evidence),
            test=test,
            owner=self.owner(where, raw.get("owner", "project")),
            ruled=self.ruling(where, raw["ruled"]) if "ruled" in raw else None,
            origin=self.origin(where, raw["origin"]) if "origin" in raw else None,
        )
        self.plugin_semantics(block)
        return block

    def plugin_id(self, at: str, raw: Any) -> str | None:
        if not isinstance(raw, str) or not _PLUGIN_ID.fullmatch(raw):
            self.problem(
                f"{at}: id must be lowercase letters and digits in hyphen-joined runs, "
                f"such as example-feature; {raw!r} is not"
            )
            return None
        return raw

    def namespaced(self, plugin_id: str, separator: str, name: str) -> bool:
        """Is ``name`` the plug-in's id, the separator and an id-shaped run?"""
        prefix = f"{plugin_id}{separator}"
        return name.startswith(prefix) and bool(_PLUGIN_ID.fullmatch(name[len(prefix):]))

    def names(self, at: str, key: str, raw: Any, what: str) -> tuple[str, ...]:
        """A list of names (plug-in ids, slots, capabilities, entitlements)."""
        if isinstance(raw, str):
            self.problem(f"{at}: {key} must be a list of {what}, not a bare string")
            return ()
        if not isinstance(raw, list) or not all(isinstance(v, str) and v for v in raw):
            self.problem(f"{at}: {key} must be a list of {what}")
            return ()
        return tuple(raw)

    def submapping(self, at: str, raw: Any, keys: frozenset[str], shape: str) -> Mapping:
        """A nested mapping of the block, its unknown keys named; empty where
        it is not a mapping, which is named."""
        if not isinstance(raw, Mapping):
            self.problem(f"{at} must be a mapping{shape}")
            return {}
        self.unknown(at, raw, keys)
        return raw

    def plugin_host(self, raw: Any) -> PluginHost:
        at = "plugins: host"
        raw = self.submapping(at, raw, _HOST_KEYS, " with composition_root, sdk, ports and slots")
        sdk = self.submapping(
            "plugins: host sdk", raw.get("sdk", {}), _SDK_KEYS,
            " with surface, version and compat_test",
        )
        ports = self.submapping(
            "plugins: host ports", raw.get("ports", {}), _PORTS_KEYS, " with entitlements and flags"
        )
        version = sdk.get("version")
        parsed = None if version is None else semver(version)
        if version is not None and parsed is None:
            self.problem(
                f"plugins: host sdk version {version!r} is not a semantic version, "
                f"MAJOR.MINOR.PATCH"
            )
        compat = sdk.get("compat_test")
        if compat is not None and version is None:
            self.problem(
                "plugins: host sdk compat_test needs version: a red compat run is "
                "judged against the SDK's semantic version (ADR-033 D22)"
            )
        return PluginHost(
            composition_root=self.project_globs(
                at, "composition_root", raw.get("composition_root", []), empty_ok=True
            ),
            sdk_surface=self.project_globs(
                "plugins: host sdk", "surface", sdk.get("surface", []), empty_ok=True
            ),
            sdk_version=parsed,
            compat_test=None if compat is None else self.selector("plugins: host sdk", compat),
            entitlement_port=self.project_globs(
                "plugins: host ports", "entitlements", ports.get("entitlements", []),
                empty_ok=True,
            ),
            flag_port=self.project_globs(
                "plugins: host ports", "flags", ports.get("flags", []), empty_ok=True
            ),
            slots=self.slots(at, "slots", raw.get("slots", []), None, "."),
        )

    def slots(
        self, at: str, key: str, raw: Any, owner: str | None, separator: str
    ) -> tuple[Slot, ...]:
        """``[{id, title}]``: the host's slots (``owner`` ``None``), or those a
        plug-in offers, each namespaced by its id (ADR-033 D11)."""
        if not isinstance(raw, list):
            self.problem(f"{at}: {key} must be a list of {{id, title}}")
            return ()
        found: list[Slot] = []
        for position, item in enumerate(raw, start=1):
            where = f"{at} {key}[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{where} must be a mapping with id and title")
                continue
            self.unknown(where, item, frozenset({"id", "title"}))
            slot_id = item.get("id")
            if owner is None:
                slot_id = self.plugin_id(where, slot_id)
            elif not (isinstance(slot_id, str) and self.namespaced(owner, separator, slot_id)):
                self.problem(
                    f"plug-in {owner} offers slot {slot_id!r}, which is not namespaced by "
                    f"its id ({owner}{separator}<name>, ADR-033 D11)"
                )
                slot_id = None
            title = self.text(where, item, "title")
            if slot_id is None:
                continue
            if any(slot.id == slot_id for slot in found):
                self.problem(f"{at}: slot {slot_id!r} is declared twice")
                continue
            found.append(Slot(slot_id, title))
        return tuple(found)

    def plugin_kit(self, raw: Any) -> tuple[tuple[str, tuple[str, ...]], ...]:
        if not isinstance(raw, Mapping):
            self.problem("plugins: kit must be a mapping of part names to globs")
            return ()
        found = []
        for name, globs in raw.items():
            if not isinstance(name, str) or not _PLUGIN_ID.fullmatch(name):
                self.problem(
                    f"plugins: kit part {name!r} must be named in lowercase letters and "
                    f"digits in hyphen-joined runs"
                )
                continue
            found.append((name, self.project_globs(
                f"plugins: kit part {name!r}", "globs", globs, empty_ok=True
            )))
        return tuple(found)

    def plugin_namespaces(self, raw: Any) -> tuple[Namespace, ...]:
        if not isinstance(raw, list):
            self.problem("plugins: namespaces must be a list of {kind, in, key}")
            return ()
        found: list[Namespace] = []
        for position, item in enumerate(raw, start=1):
            at = f"plugins: namespaces[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping with kind, in and key")
                continue
            self.unknown(at, item, frozenset({"kind", "in", "key"}))
            kind = self.text(at, item, "kind")
            if kind and not _PLUGIN_ID.fullmatch(kind):
                # It names a derived rule, plugins.<id>.namespace-<kind> (I3).
                self.problem(
                    f"{at}: kind {kind!r} must be named in lowercase letters and digits "
                    f"in hyphen-joined runs, since it names the derived rule"
                )
            if kind and any(n.kind == kind for n in found):
                self.problem(f"{at}: kind {kind!r} is declared twice")
            key = self.expression(at, "key", item.get("key"), "key")
            found.append(Namespace(
                kind=kind,
                scope=self.project_globs(at, "in", item.get("in", []), empty_ok=False),
                key=key or "",
            ))
        return tuple(found)

    def expression(self, at: str, key: str, raw: Any, group: str) -> str | None:
        """A regular expression with the named group ``group``."""
        if not isinstance(raw, str) or not raw:
            self.problem(f"{at}: {key} must be a regular expression with a named group {group}")
            return None
        try:
            compiled = re.compile(raw)
        except re.error as exc:
            self.problem(f"{at}: {key} {raw!r} is not a regular expression: {exc}")
            return None
        if group not in compiled.groupindex:
            self.problem(f"{at}: {key} {raw!r} has no named group {group}")
            return None
        return raw

    def plugin_registries(
        self, raw: Any
    ) -> tuple[tuple[str, tuple[PluginRegistry, ...]], ...]:
        """The two registries, each as its files. ``presence`` may be a list of
        ``{path, entry}`` (DEC_ADR_045_D15), and one mapping is a list of one;
        ``tiers`` is one mapping, whose two nulls name none."""
        raw = self.submapping(
            "plugins: registries", raw, frozenset(REGISTRY_KINDS), " with presence and tiers"
        )
        found = []
        for kind in REGISTRY_KINDS:
            given = raw.get(kind, {})
            if kind != PRESENCE_KEY or not isinstance(given, list):
                one = self.registry_file(f"{kind} registry", given)
                found.append((kind, () if one is None else (one,)))
                continue
            files: list[PluginRegistry] = []
            for position, item in enumerate(given, start=1):
                name = f"{kind} registry[{position}]"
                if item == {} or item == {"path": None, "entry": None}:
                    self.problem(f"plugins: the {name} names no file")
                    continue
                one = self.registry_file(name, item)
                if one is not None and any(held.path == one.path for held in files):
                    self.problem(f"plugins: the {kind} registry names {one.path} twice")
                elif one is not None:
                    files.append(one)
            found.append((kind, tuple(files)))
        return tuple(found)

    def registry_file(self, name: str, raw: Any) -> PluginRegistry | None:
        """One registry file, ``{path, entry}``; ``None`` where it names none
        or is refused."""
        at = f"plugins: the {name}"
        item = self.submapping(
            f"plugins: {name}", raw, frozenset({"path", "entry"}), " with path and entry"
        )
        path, entry = item.get("path"), item.get("entry")
        if (path is None) != (entry is None):
            self.problem(
                f"{at} names a path and no entry" if entry is None
                else f"{at} names an entry and no path"
            )
        rel = None
        if path is not None:
            rel = project_relative(path) if isinstance(path, str) else None
            if rel in (None, ".") or _GLOB_CHARS & set(rel):
                self.problem(f"{at}: path {path!r} must name one file inside the project")
                rel = None
        if entry is not None:
            entry = self.expression(at, "entry", entry, "id")
        return PluginRegistry(rel, entry) if rel and entry else None

    def plugin_vocabulary(self, raw: Any) -> tuple[str, ...]:
        names = self.names("plugins", "capabilities", raw, "capability names")
        seen: list[str] = []
        for name in names:
            if name in seen:
                self.problem(f"plugins: capability {name!r} is named twice")
                continue
            seen.append(name)
        return tuple(seen)

    def capability_surfaces(
        self, raw: Any, vocabulary: set[str]
    ) -> tuple[tuple[str, tuple[str, ...]], ...]:
        if not isinstance(raw, Mapping):
            self.problem("plugins: capability_surfaces must be a mapping of capability to globs")
            return ()
        found = []
        for name, globs in raw.items():
            if name not in vocabulary:
                self.problem(
                    f"plugins: capability_surfaces names {name!r}, which the block's "
                    f"capabilities do not name"
                )
                continue
            found.append((str(name), self.project_globs(
                f"plugins: capability_surfaces {name!r}", "globs", globs, empty_ok=True
            )))
        return tuple(found)

    def plugin_tiers(self, raw: Any) -> tuple[Tier, ...]:
        if not isinstance(raw, list):
            self.problem("plugins: tiers must be a list of {id, grants}")
            return ()
        found: list[Tier] = []
        for position, item in enumerate(raw, start=1):
            at = f"plugins: tiers[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping with id and grants")
                continue
            self.unknown(at, item, frozenset({"id", "grants"}))
            tier_id = self.plugin_id(at, item.get("id"))
            grants = self.names(at, "grants", item.get("grants", []), "entitlements")
            if tier_id is None:
                continue
            if any(t.id == tier_id for t in found):
                self.problem(f"plugins: tier {tier_id!r} is declared twice")
                continue
            found.append(Tier(tier_id, grants))
        return tuple(found)

    def build_profiles(self, raw: Any) -> tuple[BuildProfile, ...]:
        if not isinstance(raw, list):
            self.problem(
                "plugins: build_profiles must be a list of {id, plugins, resolves, tier}"
            )
            return ()
        found: list[BuildProfile] = []
        for position, item in enumerate(raw, start=1):
            at = f"plugins: build_profiles[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping with id, plugins, resolves and tier")
                continue
            self.unknown(at, item, _PROFILE_KEYS)
            profile_id = item.get("id")
            if profile_id in IMPLIED_PROFILES:
                self.problem(
                    f"plugins: profile {profile_id!r} is implied and may not be declared "
                    f"(ADR-033 D19)"
                )
                continue
            profile_id = self.plugin_id(at, profile_id)
            plugins = item.get("plugins", [])
            members: tuple[str, ...] | None
            if plugins == "all":
                members = None
            elif isinstance(plugins, list) and all(isinstance(p, str) for p in plugins):
                members = tuple(plugins)
            else:
                self.problem(f"{at}: plugins must be a list of plug-in ids or all")
                continue
            tier = item.get(PROFILE_TIER_KEY)
            if tier is not None and not isinstance(tier, str):
                self.problem(f"{at}: tier must be a tier id")
                tier = None
            resolves = self.names(at, "resolves", item.get("resolves", []), "plug-in ids")
            if profile_id is None:
                continue
            if any(p.id == profile_id for p in found):
                self.problem(f"plugins: profile {profile_id!r} is declared twice")
                continue
            found.append(BuildProfile(profile_id, members, tier, resolves))
        return tuple(found)

    def removal_test(self, at: str, raw: Any, *, required: bool) -> str | None:
        """A ``removal_test: {selector}``: a template naming ``{plugin}`` and
        ``{mode}`` and perhaps ``{profile}`` (ADR-033 D3). The block's may be
        null; a plug-in's override names one."""
        raw = self.submapping(f"{at} removal_test", raw, frozenset({"selector"}),
                              " with selector")
        selector = raw.get("selector")
        if selector is None and not required:
            return None
        if not isinstance(selector, str) or not selector.strip():
            self.problem(f"{at} removal_test: selector must be a test selector template")
            return None
        try:
            fields = [name for _text, name, _spec, _conv in string.Formatter().parse(selector)
                      if name is not None]
        except ValueError:
            self.problem(f"{at} removal_test: selector {selector!r} is not a selector template")
            return None
        for name in fields:
            if name not in REMOVAL_FIELDS:
                self.problem(
                    f"{at} removal_test: selector {selector!r} names {{{name}}}, which is "
                    f"not one of {{plugin}}, {{mode}} or {{profile}}"
                )
        for name in REMOVAL_REQUIRED:
            if name not in fields:
                self.problem(f"{at} removal_test: selector {selector!r} names no {{{name}}}")
        return selector.strip()

    def plugin_entries(
        self, raw: Any, separator: str, parts: set[str], vocabulary: set[str]
    ) -> tuple[Plugin, ...]:
        if not isinstance(raw, list):
            self.problem("plugins: map must be a list of plug-ins")
            return ()
        found: list[Plugin] = []
        for position, item in enumerate(raw, start=1):
            at = f"plugins map[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping with id and title")
                continue
            plugin_id = self.plugin_id(at, item.get("id"))
            if plugin_id is None:
                continue
            if any(p.id == plugin_id for p in found):
                self.problem(f"plugins: plug-in {plugin_id!r} is declared twice")
                continue
            self.unknown(f"plugins map {plugin_id!r}", item, _PLUGIN_KEYS)
            found.append(self.plugin_entry(plugin_id, item, separator, parts, vocabulary))
        return tuple(found)

    def plugin_entry(
        self, plugin_id: str, raw: Mapping, separator: str, parts: set[str], vocabulary: set[str]
    ) -> Plugin:
        at = f"plug-in {plugin_id}"
        source = self.plugin_source(at, raw["source"]) if "source" in raw else None
        external = "source" in raw
        if external:
            for key in _IN_REPO_ONLY:
                if key in raw:
                    self.problem(f"{at}: {plugin_id} is external, so it has no {key} (ADR-033 D20)")
        elif "approved" in raw:
            self.problem(f"{at}: approved belongs to an external plug-in (ADR-033 D23)")
        root = None if external else self.plugin_root(at, raw)
        paths = () if external else self.project_globs(at, "paths", raw.get("paths", []))
        entitlements = self.names(at, "entitlements", raw.get("entitlements", []), "entitlements")
        for name in entitlements:
            if not self.namespaced(plugin_id, separator, name):
                self.problem(
                    f"{at}: entitlement {name!r} is not namespaced by its id "
                    f"({plugin_id}{separator}<name>, ADR-033 D17)"
                )
        runtime_only = raw.get("runtime_only", False)
        if not isinstance(runtime_only, bool):
            self.problem(f"{at}: runtime_only must be true or false")
            runtime_only = False
        ruled = self.ruling(at, raw["ruled"]) if "ruled" in raw else None
        kit_skip = self.names(at, "kit_skip", raw.get("kit_skip", []), "kit parts")
        if kit_skip and "ruled" not in raw:
            self.problem(
                f"{at}: kit_skip needs the entry's ruled: only the user narrows the kit "
                f"(ADR-033 D6)"
            )
        for part in kit_skip:
            if part not in parts:
                self.problem(f"{at}: kit_skip names {part!r}, which is no kit part")
        sdk = raw.get("sdk")
        if sdk is not None and semver_range(sdk) is None:
            self.problem(f"{at}: sdk {sdk!r} is not a semantic version range")
        return Plugin(
            id=plugin_id,
            title=self.text(at, raw, "title"),
            root=root,
            paths=paths,
            exclude=self.project_globs(at, "exclude", raw.get("exclude", []), empty_ok=True),
            entry=self.project_globs(at, "entry", raw.get("entry", []), empty_ok=True),
            surface=self.project_globs(at, "surface", raw.get("surface", []), empty_ok=True),
            requires=self.names(at, "requires", raw.get("requires", []), "plug-in ids"),
            extends=self.names(at, "extends", raw.get("extends", []), "plug-in ids"),
            sdk=sdk if isinstance(sdk, str) else None,
            entitlements=entitlements,
            runtime_only=runtime_only,
            capabilities=self.declared_capabilities(
                at, raw.get("capabilities", []), vocabulary
            ),
            contributes=self.names(at, "contributes", raw.get("contributes", []), "slot ids"),
            offers=self.slots(at, "offers", raw.get("offers", []), plugin_id, separator),
            data=self.data_policy(at, raw.get("data", {})),
            removal_test=(
                self.removal_test(at, raw["removal_test"], required=True)
                if "removal_test" in raw else None
            ),
            kit_skip=kit_skip,
            ruled=ruled,
            essential=self.essential(at, raw["essential"]) if "essential" in raw else None,
            source=source,
            approved=(
                self.approval(at, raw["approved"], vocabulary)
                if external and "approved" in raw else None
            ),
        )

    def plugin_root(self, at: str, raw: Mapping) -> str | None:
        if "root" not in raw:
            self.problem(f"{at}: missing root, the plug-in's folder (ADR-033 D12)")
            return None
        root = raw["root"]
        rel = project_relative(root) if isinstance(root, str) else None
        if rel in (None, ".") or _GLOB_CHARS & set(rel):
            self.problem(f"{at}: root {root!r} must name one folder inside the project")
            return None
        return rel

    def plugin_source(self, at: str, raw: Any) -> PluginSource | None:
        if not isinstance(raw, Mapping):
            self.problem(f"{at}: source must be a mapping with package and version")
            return None
        self.unknown(f"{at} source", raw, frozenset({"package", "version", "import"}))
        package = self.text(f"{at} source", raw, "package")
        imports: tuple[str, ...] = ()
        if "import" in raw:
            names = raw["import"]
            if (
                isinstance(names, list) and names
                and all(isinstance(n, str) and n.strip() for n in names)
            ):
                imports = tuple(n.strip() for n in names)
            else:
                self.problem(
                    f"{at}: source import must be a non-empty list of import names, the "
                    f"names the package is imported by (ADR-033 ruling 26)"
                )
        version = raw.get("version")
        if semver_range(version) is None:
            self.problem(f"{at}: source version {version!r} is not a semantic version range")
            return None
        return PluginSource(package, str(version).strip(), imports)

    def declared_capabilities(
        self, at: str, raw: Any, vocabulary: set[str], key: str = "capabilities"
    ) -> tuple[str, ...]:
        names = self.names(at, key, raw, "capability names")
        for name in names:
            if name not in vocabulary:
                self.problem(
                    f"{at}: declares capability {name!r}, which the block's capabilities "
                    f"do not name (ADR-033 D23)"
                )
        return names

    def data_policy(self, at: str, raw: Any) -> DataPolicy:
        raw = self.submapping(f"{at}: data", raw, _DATA_KEYS,
                              " with on_remove, on_lock and migrations")
        policies = {}
        for key in ("on_remove", "on_lock"):
            value = raw.get(key, "dormant")
            if value not in DATA_POLICIES:
                self.problem(
                    f"{at}: data {key} {value!r} is not one of {', '.join(DATA_POLICIES)}; "
                    f"deletion is a user action, never a policy (ADR-033 D18)"
                )
                value = "dormant"
            policies[key] = str(value)
        return DataPolicy(
            **policies,
            migrations=self.project_globs(
                f"{at}: data", "migrations", raw.get("migrations", []), empty_ok=True
            ),
        )

    def essential(self, at: str, raw: Any) -> Essential | None:
        where = f"{at} essential"
        if not isinstance(raw, Mapping):
            self.problem(f"{at}: essential must be a mapping with reason and ruled")
            return None
        self.unknown(where, raw, frozenset({"reason", "ruled"}))
        if "ruled" not in raw:
            self.problem(
                f"{where}: missing ruled; only the user marks a plug-in essential "
                f"(ADR-033 D21)"
            )
            return None
        return Essential(self.text(where, raw, "reason"), self.ruling(where, raw["ruled"]))

    def approval(self, at: str, raw: Any, vocabulary: set[str]) -> Approval | None:
        where = f"{at} approved"
        if not isinstance(raw, Mapping):
            self.problem(f"{at}: approved must be a mapping with capabilities and ruled")
            return None
        self.unknown(where, raw, frozenset({"capabilities", "ruled"}))
        if "ruled" not in raw:
            self.problem(f"{where}: missing ruled; only the user approves (ADR-033 D23)")
            return None
        return Approval(
            self.declared_capabilities(where, raw.get("capabilities", []), vocabulary),
            self.ruling(where, raw["ruled"]),
        )

    def plugin_semantics(self, block: PluginMap) -> None:
        """What holds across the block's parts (ADR-033 D7, D9, D11, D13, D17,
        D19, D21, D22): each problem named with its cause."""
        known = {p.id: p for p in block.plugins}
        for plugin in block.plugins:
            for wanted in plugin.requires:
                if wanted not in known:
                    self.problem(
                        f"plug-in {plugin.id}: requires {wanted!r}, which no plug-in in the "
                        f"map is (ADR-033 D7)"
                    )
            self.plugin_extends(plugin, known)
        for cycle in _plugin_cycles(block.plugins):
            self.problem(f"plugins: {cycle} (ADR-033 D13, D26)")
        self.plugin_slot_semantics(block)
        self.plugin_tier_semantics(block)
        for profile in block.build_profiles:
            self.profile_semantics(block, profile, known)
        globbed = []
        for glob in block.host.composition_root:
            if _GLOB_CHARS & set(glob):
                globbed.append(glob)
                continue
            for plugin in block.plugins:
                if plugin.holds(glob):
                    self.problem(
                        f"plugins: composition root {glob} is inside plug-in {plugin.id}; "
                        f"the composition root is host code (ADR-033 D9)"
                    )
        self.globbed_root(block, globbed)

    def plugin_extends(self, plugin: Plugin, known: Mapping[str, Plugin]) -> None:
        """Each parent ``extends`` names is a plug-in offering a slot the child
        contributes to (ADR-033 D26); a self-extension is the cycle check's."""
        for parent_id in plugin.extends:
            parent = known.get(parent_id)
            if parent is None:
                self.problem(
                    f"plug-in {plugin.id}: extends {parent_id!r}, which no plug-in in the "
                    f"map is (ADR-033 D26)"
                )
            elif parent_id != plugin.id and not _drawn_in(plugin, parent):
                offered = ", ".join(slot.id for slot in parent.offers) or "none"
                self.problem(
                    f"plug-in {plugin.id}: extends {parent_id} but contributes to none of "
                    f"the slots it offers ({offered}); a child draws in its parent's slot "
                    f"(ADR-033 D26)"
                )

    def globbed_root(self, block: PluginMap, globbed: list[str]) -> None:
        """A globbed composition root compared with the plug-ins over the
        tree's files (ADR-033 D9, DEC_ADR_033_I2): a file both name is
        refused. Asked only when there is something to compare, and not at
        all without a ``files`` callable."""
        if not globbed or self.files is None or not any(p.paths for p in block.plugins):
            return
        listed = self.files()
        if listed is None:
            self.notes.append(
                "the composition root's globs could not be compared with the plug-ins' "
                "files: the tree's files could not be listed"
            )
            return
        for rel in sorted(set(listed)):
            held = block.holders(rel)
            glob = next((g for g in globbed if matches(rel, g)), None)
            if glob is not None and held:
                self.problem(
                    f"plugins: composition root {glob} names {rel}, inside plug-in "
                    f"{held[0].id}; the composition root is host code (ADR-033 D9)"
                )

    def plugin_slot_semantics(self, block: PluginMap) -> None:
        declared = {slot.id for slot in block.host.slots}
        for plugin in block.plugins:
            for slot in plugin.offers:
                if slot.id in declared:
                    self.problem(f"plugins: slot {slot.id!r} is declared twice")
                declared.add(slot.id)
        for plugin in block.plugins:
            for slot_id in plugin.contributes:
                if slot_id not in declared:
                    self.problem(
                        f"plug-in {plugin.id}: contributes to slot {slot_id!r}, which neither "
                        f"the host nor any plug-in declares (ADR-033 D11)"
                    )

    def plugin_tier_semantics(self, block: PluginMap) -> None:
        granted = {name for tier in block.tier_bundles for name in tier.grants}
        needed = {name for plugin in block.plugins for name in plugin.entitlements}
        for tier in block.tier_bundles:
            for name in tier.grants:
                if name not in needed:
                    self.problem(
                        f"plugins: tier {tier.id!r} grants {name!r}, which no plug-in declares"
                    )
        for plugin in block.plugins:
            if plugin.essential is not None and plugin.entitlements:
                self.problem(
                    f"plug-in {plugin.id}: {plugin.id} is essential and names entitlements; "
                    f"an essential plug-in is never tier-locked (ADR-033 D21)"
                )
            if plugin.runtime_only:
                continue
            for name in plugin.entitlements:
                if name not in granted:
                    self.problem(
                        f"plug-in {plugin.id}: entitlement {name!r}, which no tier grants; "
                        f"grant it in a tier, or mark the plug-in runtime_only: true where "
                        f"only a licence or a purchase grants it (ADR-033 D17)"
                    )

    def profile_semantics(
        self, block: PluginMap, profile: BuildProfile, known: Mapping[str, Plugin]
    ) -> None:
        """A profile enables or resolves each plug-in it keeps (ADR-033 D19 as
        D26 and D27 amend it): every requirement of a kept plug-in is kept,
        every parent of an enabled one enabled, every resolved one there for
        what an enabled one requires, every essential one enabled (D21), and
        every kept one within the SDK range (D22)."""
        at = f"plugins: profile {profile.id!r}"
        members = tuple(known) if profile.plugins is None else profile.plugins
        for name in members:
            if name not in known:
                self.problem(f"{at} names plug-in {name!r}, which the map does not")
        for name in profile.resolves:
            if name not in known:
                self.problem(f"{at} resolves plug-in {name!r}, which the map does not")
        if profile.tier_id is not None and profile.tier_id not in {
            t.id for t in block.tier_bundles
        }:
            self.problem(f"{at} names tier {profile.tier_id!r}, which no tier is")
        if profile.plugins is None and profile.resolves:
            self.problem(
                f"{at} enables every plug-in, so it has nothing to resolve (ADR-033 D27)"
            )
        enabled = [known[name] for name in members if name in known]
        on = {plugin.id for plugin in enabled}
        for name in profile.resolves:
            if name in on:
                self.problem(
                    f"{at} both enables and resolves {name}; a plug-in is one or the other "
                    f"(ADR-033 D27)"
                )
        resolved = [known[name] for name in profile.resolves if name in known and name not in on]
        resolved_ids = {plugin.id for plugin in resolved}
        kept = [*enabled, *resolved]
        self.profile_requirements(at, kept, known)
        self.profile_parents(at, enabled, resolved_ids, known)
        self.profile_resolved_reached(at, enabled, resolved)
        for plugin in block.plugins:
            if plugin.essential is None or plugin.id in on:
                continue
            if plugin.id in resolved_ids:
                self.problem(
                    f"{at} only resolves {plugin.id}, which is essential; an essential "
                    f"plug-in is enabled in every profile (ADR-033 D21, D27)"
                )
            else:
                self.problem(f"{at} leaves out {plugin.id}, which is essential (ADR-033 D21)")
        version = block.host.sdk_version
        if version is None:
            return
        for plugin in kept:
            if plugin.sdk is None:
                self.problem(
                    f"{at}: {plugin.id} names no sdk range, and host.sdk.version is "
                    f"{version} (ADR-033 D22)"
                )
                continue
            accepted = semver_range(plugin.sdk)
            if accepted is not None and not accepted.admits(version):
                self.problem(
                    f"{at}: {plugin.id}'s sdk range {plugin.sdk!r} excludes the SDK version "
                    f"{version} (ADR-033 D22)"
                )

    def profile_requirements(
        self, at: str, kept: list[Plugin], known: Mapping[str, Plugin]
    ) -> None:
        """Each requirement of a kept plug-in, enabled or resolved, is kept too
        (ADR-033 D19 as D27 amends it): its code imports what it requires."""
        kept_ids = {plugin.id for plugin in kept}
        for plugin in kept:
            for wanted in plugin.requires:
                if wanted in known and wanted not in kept_ids:
                    self.problem(
                        f"{at} keeps {plugin.id} but neither enables nor resolves {wanted}, "
                        f"which it requires (ADR-033 D19, D27)"
                    )

    def profile_parents(
        self, at: str, enabled: list[Plugin], resolved: set[str], known: Mapping[str, Plugin]
    ) -> None:
        """Each parent of an enabled plug-in is enabled (ADR-033 D26); a parent
        the profile only resolves is named as such (D27)."""
        on = {plugin.id for plugin in enabled}
        for plugin in enabled:
            for parent_id in plugin.extends:
                parent = known.get(parent_id)
                if parent is None or parent_id in on:
                    continue
                drawn = ", ".join(_drawn_in(plugin, parent)) or "none of its slots"
                if parent_id in resolved:
                    self.problem(
                        f"{at} enables {plugin.id} but only resolves {parent_id}, which it "
                        f"extends (it draws in {drawn}); a parent is enabled, never "
                        f"resolved (ADR-033 D26, D27)"
                    )
                else:
                    self.problem(
                        f"{at} enables {plugin.id} but not {parent_id}, which it extends "
                        f"(it draws in {drawn}) (ADR-033 D26)"
                    )

    def profile_resolved_reached(
        self, at: str, enabled: list[Plugin], resolved: list[Plugin]
    ) -> None:
        """Each resolved plug-in is reached through ``requires`` from an enabled
        one, directly or through other resolved ones (ADR-033 D27): it is
        there only for what an enabled plug-in requires."""
        waiting = {plugin.id: plugin for plugin in resolved}
        reached: set[str] = set()
        frontier = list(enabled)
        while frontier:
            for wanted in frontier.pop().requires:
                if wanted in waiting and wanted not in reached:
                    reached.add(wanted)
                    frontier.append(waiting[wanted])
        for plugin in resolved:
            if plugin.id not in reached:
                self.problem(
                    f"{at} resolves {plugin.id}, which nothing it enables requires; a "
                    f"resolved plug-in is there only for what an enabled one requires "
                    f"(ADR-033 D27)"
                )

    # -- the pattern catalogue (ADR-032 D5) ---------------------------------------------

    def catalogue(self, raw: Any) -> Catalogue | None:
        if (
            not isinstance(raw, str)
            or not raw.strip()
            or _GLOB_CHARS & set(raw)
            or posixpath.isabs(raw)
        ):
            self.problem(
                f"catalogue {raw!r} must name a file beside the ruleset, such as patterns.yaml"
            )
            return None
        if self.location is None:
            self.problem(
                f"catalogue {raw} cannot be read: the ruleset's own path was not given, "
                f"and the catalogue is named from its folder"
            )
            return None
        rel = project_relative(posixpath.join(posixpath.dirname(self.location), raw))
        if rel in (None, "."):
            self.problem(f"catalogue {raw!r} names nothing inside the project")
            return None
        data = self.file_bytes("the ruleset", "catalogue", rel)
        if data is None:
            return None
        try:
            document = yamlread.safe_load(data.decode("utf-8"))
        except UnicodeDecodeError as exc:
            self.problem(f"catalogue {rel} could not be read: {exc}")
            return None
        except yaml.YAMLError as exc:
            self.problem(f"catalogue {rel} is not valid YAML: {exc}")
            return None
        before = len(self.problems)
        patterns = self.catalogue_document(rel, document)
        if len(self.problems) > before:
            return None
        return Catalogue(path=rel, version=CATALOGUE_VERSION, patterns=patterns,
                         digest=digest_of(data))

    def catalogue_document(self, rel: str, raw: Any) -> tuple[Pattern, ...]:
        where = f"catalogue {rel}"
        if not isinstance(raw, Mapping):
            self.problem(f"{where} must be a mapping with version and patterns")
            return ()
        self.unknown(where, raw, _CATALOGUE_TOP_KEYS)
        missing = sorted(_CATALOGUE_TOP_KEYS - set(raw))
        if missing:
            self.problem(f"{where} is missing {', '.join(missing)}")
        if "version" in raw and raw["version"] != CATALOGUE_VERSION:
            self.problem(
                f"{where} is version {raw['version']!r}; this build reads version "
                f"{CATALOGUE_VERSION}"
            )
        entries = raw.get("patterns", [])
        if not isinstance(entries, list):
            self.problem(f"{where}: patterns must be a list")
            return ()
        found: list[Pattern] = []
        for position, item in enumerate(entries, start=1):
            entry = self.catalogue_entry(where, position, item, found)
            if entry is not None:
                found.append(entry)
        return tuple(found)

    def catalogue_entry(
        self, where: str, position: int, item: Any, found: list[Pattern]
    ) -> Pattern | None:
        if not isinstance(item, Mapping):
            self.problem(f"{where} patterns[{position}] must be a mapping")
            return None
        pattern_id = item.get("id")
        if not isinstance(pattern_id, str) or not _NO_WHITESPACE.fullmatch(pattern_id):
            self.problem(
                f"{where} patterns[{position}]: id must be a non-empty string with no whitespace"
            )
            return None
        at = f"{where} pattern {pattern_id!r}"
        if any(p.id == pattern_id for p in found):
            self.problem(f"{at} is declared twice; a pattern id names one entry")
            return None
        self.unknown(at, item, frozenset(_PATTERN_KEYS))
        absent = [key for key in _PATTERN_KEYS if key not in item]
        if absent:
            self.problem(f"{at}: missing {', '.join(absent)}")
            return None
        family = item["family"]
        if family not in PATTERN_FAMILIES:
            self.problem(
                f"{at}: family {family!r} is not one of {', '.join(PATTERN_FAMILIES)}"
            )
        return Pattern(
            id=pattern_id,
            name=self.text(at, item, "name"),
            family=str(family),
            intent=self.text(at, item, "intent"),
            use_when=self.lines(at, "use_when", item["use_when"]),
            avoid_when=self.lines(at, "avoid_when", item["avoid_when"]),
        )

    def lines(self, where: str, key: str, raw: Any) -> tuple[str, ...]:
        if (
            not isinstance(raw, list)
            or not raw
            or not all(isinstance(v, str) and v.strip() for v in raw)
        ):
            self.problem(f"{where}: {key} must be a non-empty list of lines")
            return ()
        return tuple(" ".join(v.split()) for v in raw)

    # -- cochange (DN-A4 to DN-A9) -------------------------------------------------

    def cochange(self, where: str, raw: Mapping, severity: str) -> Check:
        form = raw["form"]
        if form not in COCHANGE_FORMS:
            self.problem(
                f"{where}: form {form!r} is not one of {', '.join(COCHANGE_FORMS)}"
            )
            return Check(kind="cochange")
        if form == "pair":
            return Check(
                kind="cochange",
                form="pair",
                when=self.trigger(where, raw["when"]),
                then=self.requirement(where, raw["then"]),
            )
        return self.registry_check(where, raw, severity)

    def trigger(self, where: str, raw: Any) -> Trigger | None:
        if not isinstance(raw, Mapping):
            self.problem(f"{where}: when must be a mapping")
            return None
        self.unknown(f"{where} when", raw, _WHEN_KEYS)
        if "change" not in raw:
            self.problem(f"{where}: when: missing change")
            return None
        change = raw["change"]
        if change not in CHANGES:
            self.problem(
                f"{where}: when.change {change!r} is not one of {', '.join(CHANGES)}"
            )
        if ("match" in raw) != ("in" in raw):
            self.problem(f"{where}: when.match and when.in are given together or not at all")
            return Trigger(change=str(change))
        if "match" not in raw:
            return Trigger(change=str(change))
        scope = self.lexical_scope(where, "when.in", raw["in"])
        if scope in MASKED_SCOPES and self.engines is not None and "mask" not in self.engines:
            # A3.1 deferred this to the increment that evaluates the trigger:
            # an added line is matched through the mask its in names.
            self.problem(
                f"{where}: when.in {scope!r} needs a lexical mask, and no configured "
                f"ecosystem's adapter offers one; read in: any, or declare an "
                f"ecosystem whose adapter masks these files"
            )
        return Trigger(
            change=str(change),
            scope=scope,
            match=self.regex(where, "when.match", raw["match"]),
        )

    def requirement(self, where: str, raw: Any) -> Requirement | None:
        if not isinstance(raw, Mapping):
            self.problem(f"{where}: then must be a mapping")
            return None
        self.unknown(f"{where} then", raw, frozenset(THEN_SHAPES))
        given = [shape for shape in THEN_SHAPES if shape in raw]
        if len(given) != 1:
            # D3's "a cochange whose then names nothing", and its twin.
            stated = f"gives {', '.join(given)}" if given else "names nothing"
            self.problem(
                f"{where}: then {stated}: give exactly one of {', '.join(THEN_SHAPES)}"
            )
            return None
        (shape,) = given
        if shape == "each":
            return Requirement(shape="each", template=self.template(where, raw["each"]))
        return Requirement(
            shape=shape, globs=self.project_globs(where, f"then.{shape}", raw[shape])
        )

    def template(self, where: str, raw: Any) -> str:
        if not isinstance(raw, str) or not raw.strip():
            self.problem(f"{where}: then.each must be a non-empty path template")
            return ""
        try:
            fields = [f for f in string.Formatter().parse(raw) if f[1] is not None]
        except ValueError as exc:
            self.problem(f"{where}: then.each is not a well-formed template: {exc}")
            return raw
        if not fields:
            self.problem(
                f"{where}: then.each names no token, so every trigger would owe "
                f"the same file; use all_of or any_of for a fixed path"
            )
            return raw
        known = ", ".join("{" + t + "}" for t in TEMPLATE_TOKENS)
        sound = True
        for _, name, spec, conversion in fields:
            if name not in TEMPLATE_TOKENS or spec or conversion:
                written = name + (f"!{conversion}" if conversion else "") + (
                    f":{spec}" if spec else ""
                )
                self.problem(f"{where}: then.each token {{{written}}} is not one of {known}")
                sound = False
        if sound:
            derived = raw.format(**{token: "x" for token in TEMPLATE_TOKENS})
            if posixpath.isabs(derived) or project_relative(derived) in (None, "."):
                self.problem(
                    f"{where}: then.each {raw!r} does not derive a project-relative path"
                )
        return raw

    def registry_check(self, where: str, raw: Mapping, severity: str) -> Check:
        rel = self.registry_path(where, raw["registry"])
        outcomes = self.outcomes(where, raw["outcomes"], severity)
        fixes = self.fixes(where, raw.get("fixes", {}), {cls for cls, _ in outcomes})
        registry = self.registry(where, rel) if rel else None
        if registry is not None and outcomes:
            mapped = {cls for cls, _ in outcomes}
            for entry in registry.entries:
                if entry.status == "open" and entry.cls not in mapped:
                    # An open entry no outcome maps would read as passing.
                    self.problem(
                        f"{where}: registry {rel} open entry {entry.id} has class "
                        f"{entry.cls!r}, which outcomes does not map"
                    )
        return Check(
            kind="cochange",
            form="registry",
            registry=rel,
            outcomes=outcomes,
            fixes=fixes,
        )

    def registry_path(self, where: str, raw: Any) -> str | None:
        rel = project_relative(raw) if isinstance(raw, str) else None
        if rel in (None, "."):
            self.problem(
                f"{where}: registry must be a project-relative path inside the "
                f"project, such as <docs project>/guidelines/duplication.yaml, "
                f"beside the ruleset"
            )
            return None
        return rel

    def outcomes(self, where: str, raw: Any, severity: str) -> tuple[tuple[str, str], ...]:
        if not isinstance(raw, Mapping):
            self.problem(f"{where}: outcomes must be a mapping of class to blocker or warn")
            return ()
        if not raw:
            self.problem(f"{where}: outcomes names no class")
        found: list[tuple[str, str]] = []
        for cls, outcome in raw.items():
            if outcome not in SEVERITIES:
                self.problem(
                    f"{where}: outcome {outcome!r} for class {cls!r} is not one of "
                    f"{', '.join(SEVERITIES)}"
                )
                continue
            if outcome == "blocker" and severity == "warn":
                # The rule's severity is the ceiling, so one value still gives
                # a rule's weight.
                self.problem(
                    f"{where}: outcome 'blocker' for class {cls!r} exceeds the "
                    f"rule's severity warn"
                )
            found.append((str(cls), str(outcome)))
        return tuple(found)

    def fixes(self, where: str, raw: Any, mapped: set[str]) -> tuple[tuple[str, str], ...]:
        if not isinstance(raw, Mapping):
            self.problem(f"{where}: fixes must be a mapping of class to a fix")
            return ()
        found: list[tuple[str, str]] = []
        for cls, fix in raw.items():
            if str(cls) not in mapped:
                self.problem(
                    f"{where}: fixes names class {cls!r}, which outcomes does not map"
                )
            if not isinstance(fix, str) or not fix.strip():
                self.problem(f"{where}: fix for class {cls!r} must be a non-empty string")
                continue
            found.append((str(cls), " ".join(fix.split())))
        return tuple(found)

    # -- a registry file (DN-A7, DN-A9) --------------------------------------------

    def registry(self, where: str, rel: str) -> Registry | None:
        if rel not in self.registries:
            self.registries[rel] = self.read_registry(where, rel)
        return self.registries[rel]

    def read_registry(self, where: str, rel: str) -> Registry | None:
        data = self.file_bytes(where, "registry", rel)
        if data is None:
            return None
        try:
            raw = yamlread.safe_load(data.decode("utf-8"))
        except UnicodeDecodeError as exc:
            self.problem(f"registry {rel} could not be read: {exc}")
            return None
        except yaml.YAMLError as exc:
            self.problem(f"registry {rel} is not valid YAML: {exc}")
            return None
        before = len(self.problems)
        entries = self.registry_document(rel, raw)
        if len(self.problems) > before:
            return None
        return Registry(path=rel, entries=entries, digest=digest_of(data))

    def file_bytes(self, where: str, what: str, rel: str) -> bytes | None:
        """A file the ruleset names (a registry, the catalogue), by ``read``
        or from ``root``, or ``None`` with the problem named."""
        if self.read is not None:
            data = self.read(rel)
            if data is None:
                self.problem(f"{where}: {what} {rel} could not be read")
            return data
        if self.root is None:
            self.problem(f"{where}: {what} {rel} cannot be read: no project tree was given")
            return None
        path = Path(self.root) / rel
        if not path.is_file():
            # A missing registry is not an empty one (DN-A9), as a missing
            # ruleset is not; nor is a missing catalogue.
            self.problem(f"{where}: {what} {rel} does not exist")
            return None
        try:
            return path.read_bytes()
        except OSError as exc:
            self.problem(f"{what} {rel} could not be read: {exc}")
            return None

    def registry_document(self, rel: str, raw: Any) -> tuple[RegistryEntry, ...]:
        where = f"registry {rel}"
        if not isinstance(raw, Mapping):
            self.problem(f"{where} must be a mapping with version and entries")
            return ()
        self.unknown(where, raw, _REGISTRY_TOP_KEYS)
        missing = sorted(_REGISTRY_TOP_KEYS - set(raw))
        if missing:
            self.problem(f"{where} is missing {', '.join(missing)}")
        if "version" in raw and raw["version"] != REGISTRY_VERSION:
            self.problem(
                f"{where} is version {raw['version']!r}; "
                f"this build reads version {REGISTRY_VERSION}"
            )
        entries = raw.get("entries", [])
        if not isinstance(entries, list):
            self.problem(f"{where}: entries must be a list")
            return ()
        found: list[RegistryEntry] = []
        for position, item in enumerate(entries, start=1):
            entry = self.registry_entry(where, position, item, found)
            if entry is not None:
                found.append(entry)
        return tuple(found)

    def registry_entry(
        self, where: str, position: int, item: Any, found: list[RegistryEntry]
    ) -> RegistryEntry | None:
        if not isinstance(item, Mapping):
            self.problem(f"{where} entries[{position}] must be a mapping")
            return None
        entry_id = item.get("id")
        if not isinstance(entry_id, str) or not _NO_WHITESPACE.fullmatch(entry_id):
            self.problem(
                f"{where} entries[{position}]: id must be a non-empty string with no whitespace"
            )
            return None
        at = f"{where} entry {entry_id}"
        if any(e.id == entry_id for e in found):
            self.problem(f"{at} is declared twice")
            return None
        self.unknown(at, item, frozenset(_ENTRY_REQUIRED) | _ENTRY_OPTIONAL)
        absent = [key for key in _ENTRY_REQUIRED if key not in item]
        if absent:
            self.problem(f"{at}: missing {', '.join(absent)}")
            return None
        status = item["status"]
        if status not in REGISTRY_STATUSES:
            self.problem(
                f"{at}: status {status!r} is not one of {', '.join(REGISTRY_STATUSES)}"
            )
        return RegistryEntry(
            id=entry_id,
            paths=self.entry_paths(at, item["paths"]),
            status=str(status),
            cls=self.text(at, item, "class"),
            note=self.optional_text(at, item, "note"),
        )

    def entry_paths(self, at: str, raw: Any) -> tuple[str, ...]:
        if not isinstance(raw, list) or not all(isinstance(p, str) and p for p in raw):
            self.problem(f"{at}: paths must be a list of project-relative paths")
            return ()
        if not raw:
            self.problem(f"{at}: paths names nothing")
        found: list[str] = []
        for path in raw:
            if _GLOB_CHARS & set(path):
                self.problem(f"{at}: path {path!r} is a glob; a registry names files")
                continue
            rel = project_relative(path)
            if rel in (None, "."):
                self.problem(f"{at}: path {path!r} is not a project-relative path")
                continue
            found.append(rel)
        return tuple(found)

    # -- judgement (DN-A10 to DN-A13) ------------------------------------------------

    def judgement(self, where: str, raw: Mapping) -> Check:
        evidence = raw["evidence"]
        if evidence not in EVIDENCE:
            self.problem(
                f"{where}: evidence {evidence!r} is not one of {', '.join(EVIDENCE)}"
            )
        scope = raw["scope"]
        if scope not in VERDICT_SCOPES:
            self.problem(
                f"{where}: scope {scope!r} is not one of {', '.join(VERDICT_SCOPES)}"
            )
        return Check(
            kind="judgement",
            evidence=str(evidence),
            verdict_scope=str(scope),
            not_applicable_when=self.conditions(where, raw.get("not_applicable_when", [])),
        )

    def conditions(self, where: str, raw: Any) -> tuple[NaCondition, ...]:
        if not isinstance(raw, list):
            self.problem(f"{where}: not_applicable_when must be a list")
            return ()
        found: list[NaCondition] = []
        for position, item in enumerate(raw, start=1):
            if not isinstance(item, Mapping):
                self.problem(f"{where}: not_applicable_when[{position}] must be a mapping")
                continue
            condition_id = item.get("id")
            if not isinstance(condition_id, str) or not _NO_WHITESPACE.fullmatch(condition_id):
                # One argument to --na-condition (D5), so no whitespace.
                self.problem(
                    f"{where}: not_applicable_when[{position}]: id must be a non-empty "
                    f"string with no whitespace"
                )
                continue
            if any(c.id == condition_id for c in found):
                self.problem(f"{where}: condition {condition_id!r} is declared twice")
                continue
            condition = self.condition(f"{where} condition {condition_id!r}", item)
            if condition is not None:
                found.append(condition)
        return tuple(found)

    def condition(self, at: str, item: Mapping) -> NaCondition | None:
        self.unknown(at, item, _CONDITION_KEYS)
        condition_id = str(item["id"])
        has_claim, has_mechanical = "claim" in item, "mechanical" in item
        if has_claim == has_mechanical:
            which = "both claim and mechanical" if has_claim else "neither claim nor mechanical"
            self.problem(f"{at} gives {which}; a condition is exactly one of them")
            return None
        if has_claim:
            return NaCondition(id=condition_id, claim=self.text(at, item, "claim"))
        mechanical = item["mechanical"]
        if not isinstance(mechanical, Mapping):
            self.problem(f"{at}: mechanical must be a mapping")
            return None
        self.unknown(f"{at} mechanical", mechanical, frozenset(MECHANICAL_CONDITIONS))
        given = [name for name in MECHANICAL_CONDITIONS if name in mechanical]
        if len(given) != 1:
            stated = f"gives {', '.join(given)}" if given else "names no condition"
            self.problem(
                f"{at}: mechanical {stated}: give exactly one of "
                f"{', '.join(MECHANICAL_CONDITIONS)}"
            )
            return None
        if given == ["no_executable_change"]:
            if mechanical["no_executable_change"] is not True:
                self.problem(f"{at}: no_executable_change must be true")
            return NaCondition(id=condition_id, mechanical="no_executable_change")
        test = mechanical["no_added_match"]
        if not isinstance(test, Mapping):
            self.problem(f"{at}: no_added_match must be a mapping with in and match")
            return None
        self.unknown(f"{at} no_added_match", test, frozenset(_NO_ADDED_MATCH_KEYS))
        absent = [key for key in _NO_ADDED_MATCH_KEYS if key not in test]
        if absent:
            self.problem(f"{at}: no_added_match: missing {', '.join(absent)}")
            return None
        scope = self.lexical_scope(at, "no_added_match.in", test["in"])
        if scope in MASKED_SCOPES and self.engines is not None and "mask" not in self.engines:
            # A3.1 deferred this to A4.2, which evaluates the condition: an
            # added line is matched through the mask its in names.
            self.problem(
                f"{at}: no_added_match.in {scope!r} needs a lexical mask, and no "
                f"configured ecosystem's adapter offers one; read in: any, or declare "
                f"an ecosystem whose adapter masks these files"
            )
        return NaCondition(
            id=condition_id,
            mechanical="no_added_match",
            scope=scope,
            match=self.regex(at, "no_added_match.match", test["match"]),
        )

    # -- values shared by the kinds ----------------------------------------------------

    def engine(self, where: str, raw: Any, allowed: tuple[str, ...], family: str) -> str:
        if raw in DEFERRED_ENGINES:
            self.problem(
                f"{where}: engine {raw!r} is deferred in v1 (ADR-012 ruling 3); "
                f"write the rule as judgement until it ships"
            )
        elif raw not in allowed:
            self.problem(
                f"{where}: engine {raw!r} is not a {family} engine; "
                f"the {family} engines are {', '.join(allowed)}"
            )
        return str(raw)

    def lexical_scope(self, where: str, key: str, raw: Any) -> str:
        if raw not in PATTERN_SCOPES:
            self.problem(f"{where}: {key} {raw!r} is not one of {', '.join(PATTERN_SCOPES)}")
        return str(raw)

    def regex(self, where: str, key: str, raw: Any) -> str:
        if not isinstance(raw, str) or not raw:
            self.problem(f"{where}: {key} must be a non-empty string")
        else:
            try:
                re.compile(raw)
            except re.error as exc:
                self.problem(f"{where}: {key} does not compile: {exc}")
        return str(raw)

    def project_globs(
        self, where: str, key: str, raw: Any, *, empty_ok: bool = False
    ) -> tuple[str, ...]:
        """Project-relative path globs (DN-A2), each normalised as every other
        declared glob is. A bare string is refused, the AUD-08 precedent."""
        if isinstance(raw, str):
            self.problem(f"{where}: {key} must be a list of glob strings, not a bare string")
            return ()
        if not isinstance(raw, list) or not all(isinstance(g, str) and g for g in raw):
            self.problem(f"{where}: {key} must be a list of glob strings")
            return ()
        if not raw and not empty_ok:
            self.problem(f"{where}: {key} names nothing")
        found: list[str] = []
        for glob in raw:
            rel = project_relative(glob)
            if rel in (None, "."):
                self.problem(
                    f"{where}: {key} glob {glob!r} is not a project-relative path glob"
                )
                continue
            found.append(rel)
        return tuple(found)

    def exceptions(self, where: str, raw: Any) -> tuple[GuidelineException, ...]:
        if not isinstance(raw, list):
            self.problem(f"{where}: exceptions must be a list")
            return ()
        found: list[GuidelineException] = []
        for position, item in enumerate(raw, start=1):
            at = f"{where} exceptions[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping")
                continue
            self.unknown(
                at, item,
                frozenset(_EXCEPTION_REQUIRED)
                | self.allowed(_EXCEPTION_OPTIONAL, _EXCEPTION_OPTIONAL_V2),
            )
            absent = [key for key in _EXCEPTION_REQUIRED if key not in item]
            if absent:
                self.problem(f"{at}: missing {', '.join(absent)}")
                continue
            fingerprint = item.get("fingerprint")
            if fingerprint is not None and not (
                isinstance(fingerprint, str) and _FINGERPRINT.fullmatch(fingerprint)
            ):
                self.problem(f"{at}: fingerprint must be twelve lowercase hex digits")
            found.append(
                GuidelineException(
                    path=self.text(at, item, "path"),
                    reason=self.text(at, item, "reason"),
                    fingerprint=None if fingerprint is None else str(fingerprint),
                    ruled=self.ruling(at, item["ruled"]) if "ruled" in item else None,
                )
            )
        return tuple(found)

    def amendments(self, where: str, raw: Any) -> tuple[Amendment, ...]:
        if not isinstance(raw, list):
            self.problem(f"{where}: amended must be a list")
            return ()
        found: list[Amendment] = []
        for position, item in enumerate(raw, start=1):
            at = f"{where} amended[{position}]"
            if not isinstance(item, Mapping):
                self.problem(f"{at} must be a mapping")
                continue
            # PyYAML reads YAML 1.1, where a bare `on` key is the boolean
            # true. The schema's key is `on` as D3 writes it, so the boolean
            # is read back as the word it was written as.
            item = {("on" if key is True else key): value for key, value in item.items()}
            self.unknown(at, item, frozenset(_AMENDED_REQUIRED) | _AMENDED_OPTIONAL)
            absent = [key for key in _AMENDED_REQUIRED if key not in item]
            if absent:
                self.problem(f"{at}: missing {', '.join(absent)}")
                continue
            on = item["on"]
            if isinstance(on, date):
                on = on.isoformat()
            elif not isinstance(on, str) or not on.strip():
                self.problem(f"{at}: on must be a date")
                on = ""
            adr = item.get("adr")
            if adr is not None and not (isinstance(adr, str) and adr.strip()):
                self.problem(
                    f"{at}: adr must be a non-empty string naming an ADR file or a "
                    f"decision need id"
                )
                adr = None
            found.append(Amendment(on=on, note=self.text(at, item, "note"), adr=adr))
        return tuple(found)

    # -- primitives -------------------------------------------------------------

    def unknown(self, where: str, raw: Mapping, allowed: frozenset[str]) -> None:
        extra = sorted(str(k) for k in set(raw) - allowed)
        newer, self.newer = self.newer, {}
        if not extra:
            return
        hints = []
        for version in sorted({newer[key] for key in extra if key in newer}):
            keys = [key for key in extra if newer.get(key) == version]
            hints.append(
                f"{', '.join(keys)} {'is a' if len(keys) == 1 else 'are'} version {version} "
                f"key{'' if len(keys) == 1 else 's'}: set version: {version}"
            )
        hint = f" ({'; '.join(hints)})" if hints else ""
        self.problem(f"unknown key(s) in {where}: {', '.join(extra)}{hint}")

    def text(self, where: str, raw: Mapping, key: str) -> str:
        if key not in raw:
            self.problem(f"{where}: missing {key}")
            return ""
        value = raw[key]
        if not isinstance(value, str) or not value.strip():
            self.problem(f"{where}: {key} must be a non-empty string")
            return ""
        return value.strip()

    def optional_text(self, where: str, raw: Mapping, key: str) -> str:
        value = raw.get(key, "")
        if not isinstance(value, str):
            self.problem(f"{where}: {key} must be a string")
            return ""
        return value.strip()

    def strings(self, where: str, key: str, raw: Any) -> tuple[str, ...]:
        if not isinstance(raw, list) or not all(isinstance(v, str) and v for v in raw):
            self.problem(f"{where}: {key} must be a list of strings")
            return ()
        return tuple(raw)


# -- the generated checklist (ADR-012 D3, ruling DN-B) ---------------------------


@dataclass(frozen=True)
class GeneratedPage:
    """One file render writes (ADR-047 D8): its ``path``, from the folder the
    page at its kind's own address lies in, and its ``text``, managed marker
    first. A value object (``patterns.rst#domain.value-object``)."""

    path: str
    text: str


def render_checklist(ruleset: Ruleset | None, fmt: str, *, source: str | None) -> str:
    """The human checklist for ``ruleset`` in ``fmt`` on one page, marker line
    first (:func:`checklist_pages` cuts it where it is too long for one).

    ``source`` is the ruleset's project-relative path, named in the header so
    a reader knows where to make a change. The marker's digest is the digest
    of everything after the marker line, which is what makes a hand edit
    detectable by :func:`split_managed` alone. With no ruleset, the page
    says how to get one: the docs starter writes it so that its toctree
    names a page that exists before any ruleset does (ADR-018 D12).
    """
    return checklist_pages(ruleset, fmt, source=source, limit=None)[0].text


def checklist_pages(
    ruleset: Ruleset | None, fmt: str, *, source: str | None, limit: int | None,
    page: str | None = None,
) -> tuple[GeneratedPage, ...]:
    """The checklist as the files render writes (ADR-047 D8): the page
    :func:`render_checklist` gives, where it is within ``limit`` lines or
    ``limit`` is ``None``; else, in ``sphinx``, an index at ``page`` and a
    page per section in a folder of its name. The index is always first.
    ``page`` is the checklist's own file name, ``checklist`` with ``fmt``'s
    suffix where none is given."""
    name = page or f"checklist{CHECKLIST_SUFFIXES[_format(fmt)]}"
    writer = _writer(fmt)
    return writer.pages(name, writer.document(ruleset, source), limit)


#: The rules page's file name, in the docs project's source directory (ADR-018 D12).
RULES_PAGE = "rules.rst"
#: The ``rule`` role's default type, as ``core/needs`` declares it.
DEFAULT_RULE_DIRECTIVE = "rule"
DEFAULT_RULE_PREFIX = "RULE_"


def rule_need_id(rule_id: str, prefix: str = DEFAULT_RULE_PREFIX) -> str:
    """The need id a rule is rendered as: ``prefix`` and the rule id upper-cased,
    every character that is not a letter or a digit as ``_`` (ADR-018 D12)."""
    return prefix + needs_reader.id_stem(rule_id)


def render_rule_needs(
    ruleset: Ruleset | None,
    *,
    source: str | None,
    directive: str = DEFAULT_RULE_DIRECTIVE,
    prefix: str = DEFAULT_RULE_PREFIX,
) -> str:
    """The rules as needs (ADR-018 D12), rST, managed marker first.

    One ``directive`` need per rule, under its section's title, with id
    :func:`rule_need_id`. The need ids among the rule's ``links`` and its
    amendments' ``adr`` are its ``decided_by`` links, so a ``rule → decision``
    link rule can be met; a path link stays text. The need's content is the
    checklist's text of the rule. With no ruleset, a page with no rules. All
    on one page: :func:`rule_pages` cuts it where it is too long for one.
    """
    return rule_pages(
        ruleset, source=source, limit=None, directive=directive, prefix=prefix
    )[0].text


def rule_pages(
    ruleset: Ruleset | None,
    *,
    source: str | None,
    limit: int | None,
    directive: str = DEFAULT_RULE_DIRECTIVE,
    prefix: str = DEFAULT_RULE_PREFIX,
) -> tuple[GeneratedPage, ...]:
    """The rules as needs on the files render writes, :data:`RULES_PAGE` first
    (ADR-047 D8): that page alone within ``limit`` lines, else an index there
    and ``rules/<section>.rst``. A need's id and text are the same on either."""
    writer = _RuleNeedsWriter(directive, prefix)
    return writer.pages(RULES_PAGE, writer.document(ruleset, source), limit)


def managed_text(text: str, fmt: str) -> str:
    """``text`` under ``fmt``'s managed marker, as every generated page here is.

    The marker and its digest are the ones the checklist and the rules page
    carry, so :func:`split_managed` and :func:`managed_state` read a page
    another module renders (the plan page, ADR-032 increment 6) exactly as
    they read these.
    """
    return _marked(_writer(fmt), text)


def managed_state(existing: str | None, text: str, fmt: str) -> str:
    """How a generated file on disk stands against ``text``, its fresh rendering.

    ``new`` with no file, ``unmanaged`` for a file whose first line is not the
    marker (render did not write it, so it is never overwritten), ``edited``
    when the marker's digest is not its body's, else ``current`` or ``stale``.
    """
    if existing is None:
        return "new"
    digest, body = split_managed(existing, fmt)
    if digest is None:
        return "unmanaged"
    if digest != digest_of(body.encode("utf-8")):
        return "edited"
    return "current" if existing == text else "stale"


def _marked(writer: _Writer, text: str) -> str:
    body = "\n" + text
    return writer.marker(digest_of(body.encode("utf-8"))) + "\n" + body


#: The pattern catalogue's page, beside the rules page (ADR-032 D5).
PATTERNS_PAGE = "patterns.rst"
_FAMILY_TITLES = {
    "creational": "Creational patterns",
    "structural": "Structural patterns",
    "behavioural": "Behavioural patterns",
    "enterprise": "Enterprise patterns",
    "domain": "Domain patterns",
}


def render_patterns(catalogue: Catalogue | None, *, source: str | None) -> str:
    """The pattern catalogue as an rST page, managed marker first (ADR-032 D5).

    One section per family, and per pattern a label holding its id, so a
    design names a pattern by id and a verdict cites ``patterns.rst#<id>``.
    With no catalogue, a page saying how to get one: the docs starter's
    toctree names the page before any catalogue need exist. All on one page:
    :func:`pattern_pages` cuts it where it is too long for one.
    """
    return pattern_pages(catalogue, source=source, limit=None)[0].text


def pattern_pages(
    catalogue: Catalogue | None, *, source: str | None, limit: int | None
) -> tuple[GeneratedPage, ...]:
    """The catalogue on the files render writes, :data:`PATTERNS_PAGE` first
    (ADR-047 D8): that page alone within ``limit`` lines, else an index there
    and ``patterns/<family>.rst``. A pattern's label is its id on either, and
    the index names each id, so ``patterns.rst#<id>`` still leads to it."""
    writer = _RstWriter()
    if catalogue is None or source is None:
        document = _Document("Design patterns", (
            "No pattern catalogue is configured, so there are no patterns yet. Name "
            "one with the ruleset's ``catalogue`` key, then run ``invariant "
            "guidelines render``: it writes this page from the catalogue."
        ))
        return writer.pages(PATTERNS_PAGE, document, limit)
    families = [
        (family, [entry for entry in catalogue.patterns if entry.family == family])
        for family in PATTERN_FAMILIES
    ]
    rule = (
        "Do not edit this file: change the catalogue, then render. A design names the "
        "pattern a new abstraction applies by its id, or says why none fits."
    )
    made = f"by ``invariant guidelines render`` from ``{source}``"
    document = _Document(
        title="Design patterns",
        intro=f"Generated {made} (catalogue {catalogue.digest}). {rule}",
        part_intro=f"generated {made}. {rule}",
        lead=f"{_counted(len(catalogue.patterns), 'pattern')}, a page per family:",
        parts=tuple(
            _Part(
                name=family, title=_FAMILY_TITLES[family],
                held=_counted(len(entries), "pattern"),
                entries=tuple(tuple(_pattern_lines(writer, entry)) for entry in entries),
                listed=tuple(f"``{entry.id}``: :ref:`{entry.id}`" for entry in entries),
            )
            for family, entries in families if entries
        ),
    )
    return writer.pages(PATTERNS_PAGE, document, limit)


def _pattern_lines(writer: _RstWriter, entry: Pattern) -> list[str]:
    lines = [f".. _{entry.id}:", "", *writer.heading(entry.name, 3)]
    for paragraph in _paragraphs(entry.intent):
        lines += [paragraph, ""]
    lines += [f"- Id: ``{entry.id}``", "", "Use when:", ""]
    lines += [f"- {line}" for line in entry.use_when]
    lines += ["", "Avoid when:", ""]
    lines += [f"- {line}" for line in entry.avoid_when]
    return [*lines, ""]


def split_managed(text: str, fmt: str) -> tuple[str | None, str]:
    """The digest a managed file's marker holds, and the body after it.

    ``(None, text)`` when the first line is not this format's marker: the file
    is not one render wrote, so its digest is unknown and the whole text is
    the project's.
    """
    first, newline, body = text.partition("\n")
    found = _MARKERS[_format(fmt)].fullmatch(first)
    if found is None or not newline:
        return None, text
    return found.group(1), body


def _writer(fmt: str) -> _Writer:
    return _MarkdownWriter() if _format(fmt) == "markdown" else _RstWriter()


def _format(fmt: str) -> str:
    if fmt not in CHECKLIST_SUFFIXES:
        raise ValueError(
            f"no checklist renderer for docs.format {fmt!r}; "
            f"the formats are {', '.join(CHECKLIST_SUFFIXES)}"
        )
    return fmt


def _paragraphs(text: str) -> list[str]:
    """Paragraphs kept, each one's internal line breaks folded to spaces."""
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]


def _codes(code: Callable[[str], str], values: Iterable[str]) -> str:
    return ", ".join(code(v) for v in values)


def _regex_summary(check: Check, code: Callable[[str], str]) -> str:
    if check.key_prefix is not None:
        return (
            f"pattern ({check.engine}, in {check.scope}): every key the expression's "
            f"group {code('key')} finds starts with {code(check.key_prefix)}: "
            f"{code(check.match or '')}"
        )
    return f"pattern ({check.engine}, in {check.scope}): {code(check.match or '')}"


def _markers_summary(check: Check, code: Callable[[str], str]) -> str:
    return (
        f"pattern (markers): each {_codes(code, check.markers)} marker a change adds to "
        f"a file, counted per kind and name against the merge base"
    )


def _imports_summary(check: Check, code: Callable[[str], str]) -> str:
    parts = []
    if check.forbid:
        parts.append(f"may not reference {_codes(code, check.forbid)}")
    elif check.only:
        parts.append(f"may reference only {_codes(code, check.only)}")
    if parts and check.except_:
        parts[0] += f", except {_codes(code, check.except_)}"
    if check.packages:
        parts.append(f"may not import the packages {_codes(code, check.packages)}")
    return f"boundary ({check.engine}): {'; '.join(parts)}"


def _fitness_summary(check: Check, code: Callable[[str], str]) -> str:
    return (
        f"boundary (fitness): the test {code(check.test or '')} passes on a run "
        f"recorded over the change"
    )


#: Every engine this build reads, one :class:`Engine` each, in the order a
#: refusal names them (DEC_ADR_041_I6): ``regex`` and ``markers`` (ADR-041
#: D7) for a pattern, ``imports`` (DN-A14) and ``fitness`` (ADR-032 D3) for a
#: boundary. A kind's first engine is what an unknown name reads as.
ENGINES: dict[str, Engine] = {
    engine.name: engine
    for engine in (
        Engine(
            name=REGEX, kind="pattern", required=("in", "match"),
            read=_Reader.regex_pattern, summary=_regex_summary, returns=Returns.FILE,
        ),
        Engine(
            name=MARKERS, kind="pattern", required=("markers",),
            read=_Reader.markers, summary=_markers_summary, returns=Returns.MAIN,
            needs=MARKERS,
            unoffered=(
                f"engine {MARKERS!r} needs an adapter that reads a file's markers, and "
                f"no configured ecosystem's adapter offers it; declare an ecosystem "
                f"whose adapter does ({MARKERS_ADAPTERS}), or write the rule as judgement"
            ),
            unbaselined=(
                "markers pattern rule, which no baseline holds: its finding describes "
                "the change against its base (ADR-041 D7)"
            ),
            advised_at_edit=False,
        ),
        Engine(
            name=IMPORTS, kind="boundary", read=_Reader.imports, summary=_imports_summary,
            returns=Returns.FILE,
            needs=IMPORTS,
            unoffered=(
                f"engine {IMPORTS!r} needs an adapter that reads the import graph, and no "
                f"configured ecosystem's adapter offers one; declare an ecosystem whose "
                f"adapter does ({IMPORTS_ADAPTERS}), write the rule as judgement, or name "
                f"the project's own test with engine fitness and test: <selector>"
            ),
        ),
        Engine(
            name=FITNESS, kind="boundary", read=_Reader.fitness, summary=_fitness_summary,
            returns=Returns.CHANGE,
            unbaselined=(
                "fitness boundary rule, which invariant does not baseline: its finding "
                "has no fingerprint, and the test keeps its own ratchet (ADR-032 D3)"
            ),
        ),
    )
}
#: The check kinds read, summarised, baselined and evaluated by their engine.
ENGINE_KINDS = ("pattern", "boundary")


def _the_project(check: Check) -> Returns:
    """The tree or the map as it stands is read whenever the change needs it."""
    del check
    return Returns.CHANGE


_COCHANGE_RETURNS = {"pair": Returns.MAIN, "registry": Returns.FILE}
_JUDGEMENT_RETURNS = {"diff": Returns.ONCE, "file": Returns.FILE}

#: Whether what a kind without an engine finds comes back once it is let
#: through (ADR-044 D3), by its form or its scope where that decides. An
#: ``engine`` rule has no entry: the check it names answers for it.
KIND_RETURNS: dict[str, Callable[[Check], Returns]] = {
    "cochange": lambda check: _COCHANGE_RETURNS[check.form or COCHANGE_FORMS[0]],
    "judgement": lambda check: _JUDGEMENT_RETURNS[check.verdict_scope or VERDICT_SCOPES[0]],
    "exists": _the_project,
    "listed": _the_project,
    "declared": _the_project,
    "ranged": _the_project,
    "approved": _the_project,
    SEMVER_KIND: _the_project,
}
if _silent := {*KINDS, *DERIVED_KINDS} - {*KIND_RETURNS, *ENGINE_KINDS, "engine"}:
    raise TypeError(f"no answer to what follows a pass (KIND_RETURNS) for {sorted(_silent)}")


def returns_of(rule: Guideline) -> Returns:
    """Whether what ``rule`` finds comes back once it is let through, as its
    engine or its kind declares; never asked of an ``engine`` rule."""
    check = rule.check
    if check.kind in ENGINE_KINDS:
        return engine_of(check.kind, check.engine).returns
    return KIND_RETURNS[check.kind](check)


# -- why a ruling on a rule is refused (ADR-044 D4) -----------------------------------------


#: What can go wrong when a rule is removed (ADR-045 ruling 34), for the
#: terminal, the request and the app alike.
REMOVING = "No work is held to this rule any more."
#: The section a rule goes into that a person wrote in the app, added with the first of
#: them (DEC_ADR_045_I19B).
YOUR_OWN = {"id": "your-own", "title": "Your own rules"}


def _of_the_plugins(
    rule: Guideline, verb: str, plain: str, *, past_a_finding: bool = True
) -> Refusal | None:
    """A rule derived from the plugins map is the block's: the block carries
    no exception of its rules yet, and their severity is its own
    (DEC_ADR_033_I2). ``past_a_finding`` names the known list too, for a ruling
    somebody asks for because of what the rule found."""
    if rule.plugin_rule is None:
        return None
    return Refusal(
        f"This rule comes from the project's list of plug-ins and {plain}",
        f"{rule.id} is derived from the plugins map, so it is not {verb} on its own",
        "change the plugins block in the ruleset" + (
            f", or record today's findings: {routes.record_line(rule.id)}"
            if past_a_finding else ""),
    )


def _older_form(ruleset: Ruleset) -> Refusal | None:
    """A ruling is a version-2 entry, which a version-1 ruleset refuses."""
    if ruleset.version >= 2:
        return None
    return Refusal(
        "The house rules are written in an older form, which keeps no ruling of yours.",
        f"the ruleset is version {ruleset.version}, and a ruling needs version 2",
        "set version: 2 in the ruleset first, then run it again",
    )


def exception_refusal(ruleset: Ruleset, rule: Guideline) -> Refusal | None:
    """Why ``rule`` takes no exception, or ``None``: what ``guidelines except``
    refuses, whatever path it is given."""
    if rule.check.kind == "engine":
        return Refusal(
            "A checkpoint answers this rule, and no standing pass reaches that.",
            f"{rule.id} is enforced by the rule {rule.check.rule}, which no exception reaches",
            routes.override_line(str(rule.check.rule)),
        )
    return (_of_the_plugins(rule, "excepted", "takes no standing pass of its own.")
            or _older_form(ruleset))


def lowered_as(rule: Guideline) -> str:
    """What ``guidelines loosen`` is given to lower ``rule``: the layer map for
    a rule derived from it, whose severity every such rule takes."""
    return LAYERS_KEY if rule.layer is not None else rule.id


def severity_of(ruleset: Ruleset, target: str) -> str | None:
    """The severity ``guidelines loosen`` lowers, of a rule or the layer map;
    ``None`` where the ruleset has no such thing."""
    held = ruleset.layers if target == LAYERS_KEY else ruleset.any_rule(target)
    return None if held is None else held.severity


def _not_there(target: str, act: str) -> Refusal:
    """The ruleset has no rule ``target``, or no layer map to ``act`` on."""
    if target == LAYERS_KEY:
        return Refusal("This project has no layer map.", "the ruleset has no layer map",
                       f"nothing to {act}")
    return Refusal("The house rules have no such rule.",
                   f"no guideline {target!r} in the ruleset",
                   "'invariant guidelines show' lists the guidelines")


def _stopping_outcomes(rule: Guideline | None, level: str) -> list[str]:
    """What a registry rule says stops the work, where it is asked to only
    warn: its severity is the ceiling of its outcomes. Paused, it is not read
    for one."""
    return [] if rule is None or level != "warn" else [
        cls for cls, outcome in rule.check.outcomes if outcome == "blocker"]


def lowering_refusal(ruleset: Ruleset, target: str, level: str) -> Refusal | None:
    """Why ``target``, a rule's id or the layer map's key, is not lowered to
    ``level``, or ``None``: what ``guidelines loosen`` refuses."""
    severity = severity_of(ruleset, target)
    if severity is None:
        return _not_there(target, "loosen")
    rule = ruleset.any_rule(target)
    if rule is not None:
        plugins = _of_the_plugins(rule, "loosened", "is not lowered on its own.")
        if plugins is not None:
            return plugins
        if rule.layer is not None:
            return Refusal(
                "This rule comes from the layer map, and only the whole map is lowered.",
                f"{target} is derived from the layer map, whose severity every derived rule "
                f"takes",
                f"lower the map: {routes.lowered_line(LAYERS_KEY)}",
            )
    if SEVERITY_RANK.get(severity, 0) <= SEVERITY_RANK[level]:
        return Refusal(
            "The rule only warns already." if severity == "warn" else "The rule is off already.",
            f"{target} is already at {severity}, not above {level}; raising a severity needs "
            f"nothing",
            "nothing to record",
        )
    stops = _stopping_outcomes(rule, level)
    if stops:
        return Refusal(
            "This rule says itself which entries stop the work, so it cannot only warn. It can "
            "be switched off and kept; say so when you ask.",
            f"{target} maps {_and(stops)} to blocker, which a rule at warn may not",
            f"lower those outcomes in the ruleset first, or pause the rule: "
            f"{routes.lowered_line(target, OFF)}",
        )
    return _older_form(ruleset)


def raising_refusal(ruleset: Ruleset, target: str, level: str) -> Refusal | None:
    """Why ``target``, a rule's id or the layer map's key, is not made to hold at
    ``level``, higher than it does, or ``None``: what ``guidelines tighten``
    refuses (DEC_ADR_045_I19B)."""
    severity = severity_of(ruleset, target)
    if severity is None:
        return _not_there(target, "tighten")
    rule = ruleset.any_rule(target)
    if rule is not None:
        plugins = _of_the_plugins(rule, "tightened", "is not made stricter on its own.",
                                  past_a_finding=False)
        if plugins is not None:
            return plugins
        if rule.layer is not None:
            return Refusal(
                "This rule comes from the layer map, and only the whole map is made stricter.",
                f"{target} is derived from the layer map, whose severity every derived rule "
                f"takes",
                f"tighten the map: {routes.raised_line(LAYERS_KEY, level)}",
            )
    if SEVERITY_RANK.get(severity, 0) >= SEVERITY_RANK[level]:
        return Refusal(
            "The rule only warns already." if severity == "warn"
            else "The rule stops the work already.",
            f"{target} is already at {severity}, not below {level}",
            "nothing to record" if severity == level
            else f"to lower it: {routes.lowered_line(target, level)}",
        )
    stops = _stopping_outcomes(rule, level)
    if stops:
        return Refusal(
            "This rule says itself which entries stop the work, so it cannot only warn.",
            f"{target} maps {_and(stops)} to blocker, which a rule at warn may not",
            f"lower those outcomes in the ruleset first, or let it stop the work: "
            f"{routes.raised_line(target)}",
        )
    return _older_form(ruleset)


def amending_refusal(ruleset: Ruleset, rule: Guideline) -> Refusal | None:
    """Why ``rule`` gets no other words and no other list of places, or ``None``:
    what ``guidelines amend`` refuses of a change that is ruled on
    (DEC_ADR_045_I19B)."""
    plugins = _of_the_plugins(rule, "reworded", "gets no words or places of its own.",
                              past_a_finding=False)
    if plugins is not None or rule.layer is None:
        return plugins or _older_form(ruleset)
    return Refusal(
        "This rule comes from the layer map, which has its words and its places.",
        f"{rule.id} is derived from the layer map, so it is not reworded on its own",
        "change the layer map in the ruleset",
    )


def removal_refusal(ruleset: Ruleset, rule: Guideline) -> Refusal | None:
    """Why ``rule`` is not taken out for good, or ``None``: what ``guidelines
    retire`` refuses."""
    plugins = _of_the_plugins(rule, "retired", "is not removed on its own.")
    if plugins is not None or rule.layer is None:
        return plugins or _older_form(ruleset)
    return Refusal(
        "This rule comes from the layer map. Lower the map, or switch it off.",
        f"{rule.id} is derived from the layer map, so it is not retired on its own",
        f"pause the map: {routes.lowered_line(LAYERS_KEY, OFF)}",
    )


def approval_of(rule: Guideline) -> str | None:
    """The plug-in whose approval ``rule`` asks for, or ``None``."""
    if rule.check.kind != "approved" or rule.plugin_rule is None:
        return None
    return rule.plugin_rule.plugin


def _check_summary(check: Check, code) -> str:
    def codes(values: Iterable[str]) -> str:
        return _codes(code, values)

    if check.kind == "engine":
        return f"engine: the gate {code(check.rule or '')}"
    if check.kind in ENGINE_KINDS:
        return engine_of(check.kind, check.engine).summary(check, code)
    if check.kind == "cochange" and check.form == "registry":
        outcomes = ", ".join(f"{cls}: {outcome}" for cls, outcome in check.outcomes)
        fixes = "".join(f"; fix for {cls}: {fix}" for cls, fix in check.fixes)
        return (
            f"cochange: a file in an open entry of {code(check.registry or '')} "
            f"({outcomes}){fixes}"
        )
    if check.kind == "cochange":
        return _pair_summary(check, code, codes)
    if check.kind == "exists":
        joined = [exists_glob(check.root or "", g) for g in check.globs]
        return (
            f"exists: a file under {code(check.root or '')} matches {codes(joined)}"
            if joined else f"exists: a file under {code(check.root or '')}, and no glob "
            f"names one"
        )
    if check.kind == "declared":
        return (
            f"declared: a removal test selector, here {code(check.test)}"
            if check.test is not None
            else "declared: a removal test selector, and the map names none"
        )
    if check.kind == "ranged":
        return (
            f"ranged: the plug-in's sdk range admits the SDK version "
            f"{code(check.version or '')}"
        )
    if check.kind == "approved":
        return (
            f"approved: the user approved each capability it declares, here "
            f"{codes(check.ids) or 'none'}"
        )
    if check.kind == SEMVER_KIND:
        return (
            f"semver: the compat test {code(check.test or '')} passes on a run "
            f"recorded over the change, or host.sdk.version's major number rose"
        )
    if check.kind == "listed":
        named = _and([f"{code(f.path)} names through {code(f.entry)}" for f in check.files])
        together = "together " if len(check.files) > 1 else ""
        return f"listed: the ids {named} are {together}exactly {codes(check.ids) or 'none'}"
    conditions = ", ".join(c.id for c in check.not_applicable_when)
    na = f"; N/A when: {conditions}" if conditions else ""
    return (
        f"judgement: a cited verdict, evidence {check.evidence}, "
        f"scope {check.verdict_scope}{na}"
    )


def _pair_summary(check: Check, code, codes) -> str:
    when, then = check.when, check.then
    assert when is not None and then is not None  # a parsed pair carries both
    trigger = f"when a file changes ({when.change})"
    if when.match:
        trigger += f" and an added line in {when.scope} matches {code(when.match)}"
    if then.shape == "each":
        owed = f"each of {code(then.template or '')}, derived per file,"
    else:
        owed = f"{then.shape.replace('_', ' ')} {codes(then.globs)}"
    return f"cochange: {trigger}, {owed} must change too"


@dataclass(frozen=True)
class _Part:
    """One section of a generated document, whatever pages it is laid out on.

    ``name`` is its page's where it gets one of its own, and ``held`` what the
    index says is on it. Its ``entries`` are the lines of each rule or
    pattern: a section too long for one page is cut between two of them,
    never inside one. ``listed`` are the lines the index gives it beside
    that, one per entry a reader looks up there by its id."""

    name: str
    title: str
    held: str
    entries: tuple[tuple[str, ...], ...]
    listed: tuple[str, ...] = ()


@dataclass(frozen=True)
class _Document:
    """A generated document before it is laid out: its ``title``, what it says
    of itself first (``intro``), and its ``parts``. ``lead`` introduces the
    list of them on an index. ``part_intro`` says of itself what a part's own
    page does, and names no digest, so that a change to one rule changes its
    page and the index and no other."""

    title: str
    intro: str
    part_intro: str = ""
    lead: str = ""
    parts: tuple[_Part, ...] = ()


def _counted(count: int, noun: str) -> str:
    return f"{count or 'no'} {noun}{'' if count == 1 else 's'}"


class _Writer:
    """What the two formats share: the order and the fields of a rule."""

    title = "Coding guidelines"
    #: Each format supplies ``marker``, ``heading`` and ``code``.
    marker: Callable[[str], str]
    heading: Callable[[str, int], list[str]]
    code: Callable[[str], str]

    def document(self, ruleset: Ruleset | None, source: str | None) -> _Document:
        """The rules by section, then the plug-in map, where there is one."""
        if ruleset is None or source is None:
            return _Document(self.title, (
                f"No guidelines ruleset is configured, so there are no rules yet. "
                f"Set {self.code('guidelines.ruleset')} to the project's ruleset, "
                f"then run {self.code('invariant guidelines render')}: it writes "
                f"this page from the ruleset."
            ))
        made = f"by {self.code('invariant guidelines render')} from {self.code(source)}"
        kept = "Do not edit this file: change the ruleset, then render."
        parts = [self.section(section, ruleset) for section in ruleset.sections]
        if ruleset.plugins is not None:
            parts.append(_Part(
                name="plugin-map", title="Plug-in map",
                held=_counted(len(ruleset.plugins.plugins), "plug-in"),
                entries=(
                    tuple(self.plugin_map(ruleset.plugins)),
                    tuple(self.removal_contract(ruleset.plugins)),
                ),
            ))
        return _Document(
            title=self.title,
            intro=f"Generated {made} (ruleset {ruleset.digest}). {kept}",
            part_intro=f"generated {made}. {kept}",
            lead=f"{_counted(len(ruleset.rules), 'rule')}, a page per section:",
            parts=tuple(parts),
        )

    def section(self, section: Section, ruleset: Ruleset) -> _Part:
        rules = [r for r in ruleset.rules if r.section == section.id]
        return _Part(
            name=section.id, title=section.title, held=_counted(len(rules), "rule"),
            entries=tuple(tuple(self.rule(rule)) for rule in rules),
        )

    def pages(
        self, page: str, document: _Document, limit: int | None
    ) -> tuple[GeneratedPage, ...]:
        """``document`` as files, ``page`` first: one file, in a format with no
        list of pages that leads a reader from one to the others."""
        lines = [*self.heading(document.title, 1), document.intro, ""]
        for part in document.parts:
            lines += self.heading(part.title, 2)
            lines += chain.from_iterable(part.entries) if part.entries else (
                f"{part.held.capitalize()} in this section.", ""
            )
        return (GeneratedPage(page, self.marked(lines)),)

    def marked(self, lines: Iterable[str]) -> str:
        return _marked(self, "\n".join(lines).rstrip("\n") + "\n")

    def plugin_map(self, block: PluginMap) -> list[str]:
        """The plugins block as the pages show it (ADR-033 increment 1)."""

        def listed(globs: Iterable[str]) -> str:
            return ", ".join(self.code(g) for g in globs) or "none named"

        host = block.host
        version = "not set" if host.sdk_version is None else str(host.sdk_version)
        lines = [
            (
                f"From the ruleset's {self.code('plugins')} block (ADR-033): change the "
                f"block, not this page."
            ),
            "",
            f"- Severity: {block.severity}; evidence: {block.evidence}; owner: {block.owner}",
            f"- Composition root: {listed(host.composition_root)}",
            f"- SDK surface: {listed(host.sdk_surface)}; version {version}; compat test "
            + (self.code(host.compat_test) if host.compat_test is not None else "none named"),
            f"- Flag port: {listed(host.flag_port)}",
            f"- Slots: {', '.join(f'{self.code(s.id)} ({s.title})' for s in host.slots) or 'none'}",
            f"- Capabilities: {listed(block.capabilities)}",
            *(f"- Kit part {self.code(part)}: {listed(globs)}" for part, globs in block.kit),
            *(
                f"- Tier {self.code(tier.id)} grants {listed(tier.grants)}"
                for tier in block.tier_bundles
            ),
            *(
                f"- Build profile {self.code(profile.id)}: "
                + ("every plug-in" if profile.plugins is None else listed(profile.plugins))
                + (f"; resolves {listed(profile.resolves)}" if profile.resolves else "")
                + ("" if profile.tier_id is None else f"; tier {self.code(profile.tier_id)}")
                for profile in block.build_profiles
            ),
            "",
        ]
        if not block.plugins:
            return [*lines, (
                "The plugins map names no plug-in yet: fill its map in the ruleset, and "
                "the mechanical rules are derived from it."
            ), ""]
        for plugin in block.plugins:
            where = (
                f"package {self.code(plugin.source.package)} ({self.code(plugin.source.version)})"
                if plugin.source is not None else f"paths {listed(plugin.paths)}"
            )
            parts = [f"{self.code(plugin.id)}: {plugin.title}", where]
            if plugin.requires:
                parts.append(f"requires {listed(plugin.requires)}")
            if plugin.extends:
                parts.append(f"extends {listed(plugin.extends)}")
            if plugin.entitlements:
                parts.append(f"entitlements {listed(plugin.entitlements)}")
            if plugin.sdk is not None:
                parts.append(f"sdk {self.code(plugin.sdk)}")
            if plugin.capabilities:
                parts.append(f"capabilities {listed(plugin.capabilities)}")
            if plugin.approved is not None:
                parts.append(f"approved {listed(plugin.approved.capabilities)}")
            if plugin.essential is not None:
                parts.append(f"essential: {' '.join(plugin.essential.reason.split())}")
            if plugin.removal_test is not None:
                parts.append(f"removal test {self.code(plugin.removal_test)}")
            lines.append(f"- {'; '.join(parts)}")
        lines.append("")
        for kind, (name, noun) in REGISTRY_RULES.items():
            files = "; ".join(
                f"{self.code(registry.path)}, entries found by {self.code(registry.entry)}"
                for registry in block.registry(kind)
            )
            lines.append(
                f"- {noun.capitalize()}: {files}" if files else
                f"- {noun.capitalize()}: none named, so "
                f"{self.code(f'{PLUGINS_SECTION}.{name}')} is not derived"
            )
        lines += [
            f"- Namespace {self.code(ns.kind)}: in {listed(ns.scope)} of each plug-in's "
            f"root, keys found by {self.code(ns.key)}, joined by "
            f"{self.code(block.separator)}"
            for ns in block.namespaces
        ]
        return [*lines, ""]

    def removal_contract(self, block: PluginMap) -> list[str]:
        """The removal proof's contract, which the project's harness meets
        (ADR-033 D15, D16, D18, D19; DEC_ADR_033_I4)."""
        selector = block.removal_selector
        named = (
            f"The project's removal test is {self.code(selector)}"
            if selector is not None else
            "The block names no project-wide removal test yet"
        )
        return [
            *self.heading("Removal proof", 3),
            (
                f"{named}: a selector template the test runner understands, "
                f"filled with {self.code('{plugin}')}, {self.code('{mode}')} and "
                f"{self.code('{profile}')}, each a run does not use left empty; a "
                f"plug-in's own removal_test overrides it for its runs. The harness "
                f"behind it is the project's, and meets this contract:"
            ),
            "",
            (
                f"- {self.code(ABSENT)}: the project is built with the paths of the "
                f"plug-in and of its dependants through requires and extends excluded "
                f"from the build's inputs, and without "
                f"their composition-root registration and registry entries; a runtime "
                f"flag is not removal. It builds and its tests pass, the plug-in's slots "
                f"and contributions are gone, and a plug-in whose data is dormant has "
                f"it seeded, is built without it, is built with it again, and has its "
                f"data read back."
            ),
            (
                f"- {self.code(LOCKED)}: built in with none of its entitlements granted; "
                f"it builds, its tests pass, its features are refused through the "
                f"entitlement port, and no data is touched. An essential plug-in owes "
                f"none."
            ),
            (
                f"- {self.code(RESOLVED)}: owed by a plug-in another one requires, "
                f"unless it is essential. Every other plug-in is built in; this one's "
                f"code is in the build's inputs, with its composition-root "
                f"registration, slot contributions, offered slots and own screens and "
                f"commands off, and the plug-ins that extend it, with their dependants, "
                f"are left out as absent leaves them out. It builds and its tests pass."
            ),
            (
                f"- {self.code(EMPTY)}: no plug-in at all; the host builds and its "
                f"tests pass."
            ),
            (
                f"- {self.code(PROFILE)}: the build profile named by "
                f"{self.code('{profile}')} (the implied all and none included) builds "
                f"and its tests pass; its enabled plug-ins are built in, and its "
                f"resolved plug-ins' code is built with their surfaces off."
            ),
            "",
            (
                "Per change, each plug-in the change touches and each of its dependants "
                "owe absent and locked, and resolved where another plug-in requires it; "
                "a change to host code, the SDK surface or the "
                "composition root owes empty, and an edited build profile owes its run; "
                "each is recorded with invariant pipeline test --selector and the "
                "filled selector, and plugins.removal_proven reads the runs. The daily "
                "sweep runs every run of the matrix."
            ),
            "",
        ]

    def rule(self, rule: Guideline) -> list[str]:
        lines = self.heading(f"{rule.id}: {rule.title}", 3)
        for paragraph in _paragraphs(rule.statement):
            lines += [paragraph, ""]
        applies = ", ".join(self.code(g) for g in rule.applies_to)
        if rule.exclude:
            applies += f"; except {', '.join(self.code(g) for g in rule.exclude)}"
        lines += [
            f"- Severity: {rule.severity}",
            f"- Phases: {', '.join(rule.phases)}",
            f"- Applies to: {applies}",
            f"- Check: {_check_summary(rule.check, self.code)}",
            f"- Fix: {rule.fix_kind}",
        ]
        if rule.layer is not None and rule.layer_map is not None:
            lines.append(
                f"- Derived from the layer map (layer "
                f"{rule.layer_map.title_of(rule.layer)}): change the map, not this rule"
            )
        if rule.plugin_rule is not None:
            lines.append(
                f"- Derived from the plugins map ({rule.plugin_rule.scope}): change the "
                f"map, not this rule"
            )
        if rule.owner == "user":
            lines.append(
                "- Owner: user (only the user excepts, loosens or rewords it; an "
                "agent proposes)"
            )
        if rule.ruled is not None:
            lines.append(
                f"- Ruled: by {rule.ruled.by} on {rule.ruled.date}: "
                f"{' '.join(rule.ruled.reason.split())}"
            )
        if rule.exceptions:
            lines.append("- Exceptions:")
            lines.append("")
            for exc in rule.exceptions:
                line = f" (fingerprint {exc.fingerprint})" if exc.fingerprint else ""
                lines.append(f"  - {self.code(exc.path)}{line}: {' '.join(exc.reason.split())}")
            lines.append("")
        if rule.rationale:
            lines.append(f"- Rationale: {' '.join(rule.rationale.split())}")
        if rule.links:
            lines.append(f"- Links: {', '.join(self.code(link) for link in rule.links)}")
        if rule.amended:
            lines.append("- Amended:")
            lines.append("")
            for amendment in rule.amended:
                adr = f" ({self.code(amendment.adr)})" if amendment.adr else ""
                lines.append(f"  - {amendment.on}: {' '.join(amendment.note.split())}{adr}")
        while lines[-1] == "":
            lines.pop()  # a nested list that ended the rule left its blank line
        return [*lines, ""]


class _MarkdownWriter(_Writer):
    def marker(self, digest: str) -> str:
        return f"<!-- invariant-managed: {digest} -->"

    def heading(self, text: str, level: int) -> list[str]:
        return [f"{'#' * level} {text}", ""]

    def code(self, text: str) -> str:
        # A span holding a backtick is opened with two, padded so a backtick
        # at either end still reads as content (CommonMark's own rule).
        return f"`` {text} ``" if "`" in text else f"`{text}`"


#: The rst underline character per heading level.
_RST_UNDERLINES = ("=", "-", "~")


class _RstWriter(_Writer):
    def marker(self, digest: str) -> str:
        return f".. invariant-managed: {digest}"

    def heading(self, text: str, level: int) -> list[str]:
        return [text, _RST_UNDERLINES[level - 1] * len(text), ""]

    def code(self, text: str) -> str:
        return f"``{text}``"

    def pages(
        self, page: str, document: _Document, limit: int | None
    ) -> tuple[GeneratedPage, ...]:
        """The one page where it is within ``limit``; else an index at ``page``
        that counts and links what a page per part holds, in a folder of
        ``page``'s name (ADR-047 D8)."""
        whole = super().pages(page, document, limit)
        if limit is None or page_reader.length(whole[0].text) <= limit or not document.parts:
            return whole
        stem = PurePosixPath(page).stem
        taken = {_INDEX}
        found: list[GeneratedPage] = []
        listed: list[str] = []
        for part in document.parts:
            texts = self.part_texts(stem, document, part, limit)
            names = [f"{stem}/{_free_name(_file_stem(part.name), taken)}" for _text in texts]
            found += [
                GeneratedPage(f"{name}.rst", text) for name, text in zip(names, texts, strict=True)
            ]
            listed += self.listing(part, names)
        if not listed[-1]:
            listed.pop()  # a nested list that ended the last part left its blank line
        index = [
            *self.heading(document.title, 1), document.intro, "", document.lead, "", *listed, "",
            ".. toctree::", "   :hidden:", "",
            *(f"   {part.path.removesuffix('.rst')}" for part in found),
        ]
        return (GeneratedPage(page, self.marked(index)), *found)

    def part_texts(
        self, stem: str, document: _Document, part: _Part, limit: int
    ) -> list[str]:
        """The pages of one part, none for a part with nothing on it: its
        entries packed in order, as many as fit (``core/pages.pack``)."""

        def text(title: str, entries: Iterable[Iterable[str]]) -> str:
            says = f"{part_of(stem)}, {document.part_intro}"
            return self.marked([*self.heading(title, 1), says, "", *chain.from_iterable(entries)])

        overhead = page_reader.length(text(part.title, ())) + 1
        packed = page_reader.pack([len(entry) for entry in part.entries], limit, overhead)
        return [
            text(part.title if number == 1 else f"{part.title}, page {number}",
                 part.entries[first:end])
            for number, (first, end) in enumerate(packed, start=1)
        ]

    def listing(self, part: _Part, names: Sequence[str]) -> list[str]:
        """What the index says of one part: how much is on it, and where."""
        where = f":doc:`{names[0]}`" if names else part.title
        rest = [f":doc:`page {n} <{name}>`" for n, name in enumerate(names[1:], start=2)]
        more = f", continued on {', '.join(rest)}" if rest else ""
        under = ["", *(f"  - {line}" for line in part.listed), ""] if part.listed else []
        return [f"- {where}: {part.held}{more}", *under]


#: A file name no part takes: one Sphinx builder writes the page ``rules`` as
#: ``rules/index.html``.
_INDEX = "index"


def part_of(stem: str) -> str:
    """How the page of a part begins: it names the page ``stem`` whose part it
    is, by which a page left over from an earlier render is told from a file
    of somebody else's in the same folder."""
    return f"One part of :doc:`../{stem}`"


def _file_stem(name: str) -> str:
    """A section's id as a file name: lower case, since a file system may not
    tell the case, with a hyphen for everything but letters and digits."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "section"


def _free_name(wanted: str, taken: set[str]) -> str:
    """``wanted``, or the first of ``wanted-2``, ``wanted-3`` and so on that is
    not ``taken`` yet; it is taken now."""
    name, number = wanted, 1
    while name in taken:
        number += 1
        name = f"{wanted}-{number}"
    taken.add(name)
    return name


class _RuleNeedsWriter(_RstWriter):
    """The checklist's rST, each rule a need rather than a subsection."""

    title = "Guideline rules"

    def __init__(self, directive: str, prefix: str) -> None:
        self.directive = directive
        self.prefix = prefix

    def rule(self, rule: Guideline) -> list[str]:
        decided = list(
            dict.fromkeys(
                [link for link in rule.links if needs_reader.is_need_id(link)]
                + [
                    a.adr for a in rule.amended
                    if a.adr is not None and needs_reader.is_need_id(a.adr)
                ]
            )
        )
        shown = replace(
            rule, links=tuple(link for link in rule.links if not needs_reader.is_need_id(link))
        )
        # The checklist's text of the rule, without its subsection title.
        content = super().rule(shown)[3:]
        first = next(i for i, line in enumerate(content) if line.startswith("- "))
        content.insert(first, f"- Rule: {self.code(rule.id)}")
        lines = [
            f".. {self.directive}:: {' '.join(rule.title.split())}",
            f"   :id: {rule_need_id(rule.id, self.prefix)}",
        ]
        if decided:
            lines.append(f"   :decided_by: {', '.join(decided)}")
        lines.append("")
        lines += [f"   {line}" if line else "" for line in content]
        return lines




# -- the managed instruction-file block (ADR-012 D3, rulings 8 and DN-C) ---------------

#: The one managed block (DN-C): the rule index plus the ``always`` rules.
INDEX_BLOCK = "guidelines/index"
#: Every block render knows how to write. A block of another name is left
#: alone: it is not render's to rewrite.
BLOCKS = (INDEX_BLOCK,)

_BEGIN_PREFIX = "<!-- invariant:begin"
_END_PREFIX = "<!-- invariant:end"
_BEGIN = re.compile(r"<!-- invariant:begin (\S+) digest=([0-9a-f]{12}) -->")
_END = re.compile(r"<!-- invariant:end (\S+) -->")
_SHOW = "invariant guidelines show"

#: The oversight paragraph (ADR-040 D2): how agents are overseen in a
#: managed project, said where the host reads its standing instructions. The
#: one place its words live; the block, the command output and the agents'
#: briefs read it, none copies it. One line per part: what it is, the
#: verdicts, the rulings. It says only what the engine does today, and grows
#: with each increment that makes another sentence true; the wording is the
#: user's, confirmed as drafted (ADR-040 ruling 12). :func:`oversight` builds
#: it from the parts below, and :data:`OVERSIGHT` is it in full.
_OVERSIGHT_HEADER = (
    "How agents are overseen here (the user's standing ruling; invariant enforces it)."
)
_OVERSIGHT_VERDICTS = (
    "Guideline verdicts are judgements an agent records itself with invariant guidelines "
    "verdicts submit. The user ruled that they need no signature. The engine checks every "
    "one before recording it: each cited line exists in a touched file, each cited test "
    "ran in this pipeline, and N/A is allowed only on a condition the rule declares."
)
_OVERSIGHT_RULINGS = (
    "A ruling only the user can give (an exception, a loosened or retired rule, an "
    "approval) is never given by an agent. The agent asks the user to sign it (--to "
    "<signer>), and nothing is written until the user's passkey signature verifies."
)
#: The verdicts part's sentence from ADR-040 increment 2 (D2, D6). True only
#: where a judge role records the verdicts, so only there is it said.
OVERSIGHT_JUDGED = "The agent that records verdicts does not land the change."
#: The verdicts part's closing sentence from ADR-040 increment 4 (D2, D9),
#: true in every project: the Recent reviews feed shows every landing's
#: verdicts, and ``guidelines verdicts overturn`` reopens the work.
OVERSIGHT_OVERTURN = (
    "The user sees every recorded verdict on the oracle page afterwards and may overturn "
    "any; an overturn reopens the work."
)


def oversight(*, judged: bool) -> tuple[str, ...]:
    """The paragraph, one line per part, as true for a project: with the
    verdicts line's judged sentence where a judge role is configured, and
    without it where the agent that records verdicts still lands (ruling 8:
    the paragraph is always true); the overturn sentence closes the verdicts
    line in every project (D2)."""
    verdicts = f"{_OVERSIGHT_VERDICTS} {OVERSIGHT_JUDGED}" if judged else _OVERSIGHT_VERDICTS
    return (_OVERSIGHT_HEADER, f"{verdicts} {OVERSIGHT_OVERTURN}", _OVERSIGHT_RULINGS)


OVERSIGHT: tuple[str, ...] = oversight(judged=True)
#: What a verdict submission prints after its records (ADR-040 D2): the
#: paragraph's verdicts line, the part that speaks for what it just did.
OVERSIGHT_ON_SUBMIT = OVERSIGHT[1]


class BlockError(InvariantError):
    """A malformed begin/end pair. It names the line, and render writes
    nothing to a file that holds one (D3)."""

    def __init__(self, line: int, message: str) -> None:
        self.line = line
        super().__init__(f"line {line}: {message}")


@dataclass(frozen=True)
class Block:
    """One managed block found in a file. ``begin`` and ``end`` are the
    zero-based indices of its marker lines; ``body`` is the text between."""

    name: str
    digest: str
    begin: int
    end: int
    body: str


def render_index_block(
    ruleset: Ruleset, *, source: str, max_lines: int, oversight: Sequence[str] = ()
) -> str:
    """The body of the ``guidelines/index`` block.

    A header line naming the ruleset, then one line per rule: the ``always``
    rules first, each with its statement, then every other rule as its id and
    title (ruling 8). Past the cap the last line says how many rules were left
    out and where to read them (DN-C), so the cap never hides that it cut.
    The header and the rule lines are at most ``max_lines``. ``oversight``,
    the paragraph's lines (ADR-040 D2), sits between them, set off by an
    empty line on each side, and the cap never counts or cuts it.
    """
    if max_lines < 2:
        raise ValueError(
            "the block needs at least 2 lines: its header and the line that "
            "counts what the cap left out"
        )
    code = _MarkdownWriter().code
    header = (
        f"Coding guidelines from {code(source)} (ruleset {ruleset.digest}), "
        f"generated by {code('invariant guidelines render')}: change the "
        f"ruleset, then render."
    )
    always = [r for r in ruleset.rules if "always" in r.phases]
    rest = [r for r in ruleset.rules if "always" not in r.phases]
    lines = [
        f"- {code(r.id)} (always): {r.title.rstrip('.')}. "
        + " ".join(_paragraphs(r.statement))
        for r in always
    ]
    lines += [f"- {code(r.id)}: {r.title}" for r in rest]
    if 1 + len(lines) > max_lines:
        kept = max_lines - 2
        lines = [*lines[:kept], f"- {len(lines) - kept} more: {code(_SHOW)}"]
    paragraph = ["", *oversight, ""] if oversight else []
    return "\n".join([header, *paragraph, *lines]) + "\n"


def block_text(name: str, body: str) -> str:
    """A block with its markers: the begin marker holds the body's digest."""
    return (
        f"{_BEGIN_PREFIX} {name} digest={digest_of(body.encode('utf-8'))} -->\n"
        f"{body}"
        f"{_END_PREFIX} {name} -->\n"
    )


def find_blocks(text: str) -> dict[str, Block]:
    """Every well-formed block in ``text``, by name.

    A marker is a whole line, give or take surrounding spaces, so a marker
    quoted inside a sentence is prose. Raises :class:`BlockError` naming the
    line of the first malformed pair: a begin with no end, an end with no
    begin, a nested or crossed pair, a second block of one name, or a line
    that opens like a marker and is not one.
    """
    lines = text.splitlines(keepends=True)
    found: dict[str, Block] = {}
    open_name: str | None = None
    open_at = 0
    digest = ""
    for index, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith(_BEGIN_PREFIX):
            match = _BEGIN.fullmatch(line)
            if match is None:
                raise BlockError(index + 1, "a malformed begin marker")
            name = match.group(1)
            if open_name is not None:
                raise BlockError(
                    index + 1,
                    f"the begin marker of {name} is nested inside {open_name}, "
                    f"opened on line {open_at + 1}",
                )
            if name in found:
                raise BlockError(
                    index + 1,
                    f"a second {name} block; the first begins on line "
                    f"{found[name].begin + 1}",
                )
            open_name, open_at, digest = name, index, match.group(2)
        elif line.startswith(_END_PREFIX):
            match = _END.fullmatch(line)
            if match is None:
                raise BlockError(index + 1, "a malformed end marker")
            name = match.group(1)
            if open_name is None:
                raise BlockError(index + 1, f"an end marker of {name} with no begin")
            if name != open_name:
                raise BlockError(
                    index + 1,
                    f"the end marker of {name} does not close {open_name}, "
                    f"opened on line {open_at + 1}",
                )
            body = "".join(lines[open_at + 1 : index])
            found[name] = Block(name, digest, open_at, index, body)
            open_name = None
    if open_name is not None:
        raise BlockError(open_at + 1, f"the begin marker of {open_name} has no end")
    return found


def block_state(block: Block, body: str) -> str:
    """``current``, ``stale`` or ``edited``: the three-way rule of
    ``classify_installed``, with the begin marker's digest as the witness.

    A body that no longer matches its own digest was changed after render
    wrote it, which is the operator's work. One that matches its digest but
    not what would be rendered now came from an older ruleset.
    """
    if block.digest != digest_of(block.body.encode("utf-8")):
        return "edited"
    return "current" if block.body == body else "stale"


def replace_block(text: str, block: Block, body: str) -> str:
    """``text`` with ``block`` rewritten to ``body``; every other line kept."""
    lines = text.splitlines(keepends=True)
    return (
        "".join(lines[: block.begin])
        + block_text(block.name, body)
        + "".join(lines[block.end + 1 :])
    )


def append_block(text: str, name: str, body: str) -> str:
    """``text`` with a new block at the end, after one blank line (``--insert``)."""
    if not text:
        return block_text(name, body)
    return text.rstrip("\n") + "\n\n" + block_text(name, body)


# -- selection by phase and file (ADR-012 D7, the A5 rulings D1 to D3) --------------

#: The rule phases a state role selects. A design state sees the build-time
#: subset (design and always); a review state sees review, landing and
#: always (ruling D2); a landing or abandon state sees nothing, since no
#: agent works in it.
ROLE_PHASES: dict[str, tuple[str, ...]] = {
    "design": ("design", "always"),
    "review": ("review", "landing", "always"),
    # A state a judge records verdicts in owes what a review state owes
    # (ADR-040 D6, DN-2 widened).
    "judge": ("review", "landing", "always"),
    "landing": (),
    "abandon": (),
}

#: What a build state sees (ruling D1): a state carrying none of the roles
#: above, such as tdd's red, green and refactor or chore's doing.
BUILD_PHASES: tuple[str, ...] = ("design", "always")


def phases_for(roles: Iterable[str]) -> tuple[str, ...]:
    """The rule phases a state with ``roles`` sees, in :data:`PHASES` order.

    Decided from the machine's roles alone, with no history (ruling D1). A
    state with several roles sees the union. A role this mapping does not
    know carries no phases of its own, so a state with only such roles is a
    build state: the direction that shows more rules, never fewer.
    """
    known = [role for role in roles if role in ROLE_PHASES]
    if not known:
        return BUILD_PHASES
    seen = {phase for role in known for phase in ROLE_PHASES[role]}
    return tuple(phase for phase in PHASES if phase in seen)


def matches(rel: str, glob: str) -> bool:
    """Does ``rel`` fall under a glob as the ruleset wrote it?

    The glob is put in its canonical spelling first, and one that names
    nothing inside the project matches nothing.
    """
    canonical = project_relative(glob)
    if canonical in (None, "."):
        return False
    return glob_matches(rel, canonical)


def path_exception(rule: Guideline, rel: str) -> GuidelineException | None:
    """The path exception that sets the whole of ``rel`` aside, if any.

    Only an exception with no fingerprint does: one naming a fingerprint
    excuses one finding, never a file.
    """
    return next(
        (exc for exc in rule.exceptions if exc.fingerprint is None and matches(rel, exc.path)),
        None,
    )


def _within(rel: str, globs: Iterable[str], exclude: Iterable[str]) -> bool:
    return any(matches(rel, glob) for glob in globs) and not any(
        matches(rel, glob) for glob in exclude
    )


def covers(rule: Guideline, rel: str) -> bool:
    """Is ``rel`` under the rule's ``applies_to`` and outside its ``exclude``?

    The one reading of a rule's file scope (ADR-032 D2): the evaluators, the
    baseline scans and :func:`meets` ask it. Only a derived rule has any
    exclusion: a layer's ``exclude``, the composition root of the plugins
    map's host rule, and every file a plug-in holds, which that rule sets
    aside through the map (DEC_ADR_033_I2).
    """
    if rule.plugin_rule is not None and rule.plugin_rule.sets_aside(rel):
        return False
    return _within(rel, rule.applies_to, rule.exclude)


def anchors(rule: Guideline) -> tuple[str, ...]:
    """Where a tree kind's findings sit (DEC_ADR_033_I3): an ``exists``
    check's ``root``, or a derived map-judging one's (``declared``,
    DEC_ADR_033_I4; ``ranged``, ``approved``, DEC_ADR_033_I5), each of a
    ``listed`` check's files; none for any other."""
    if rule.check.kind in ("exists", *DERIVED_TREE_KINDS):
        return (rule.check.root,) if rule.check.root is not None else ()
    if rule.check.kind == "listed":
        return tuple(registry.path for registry in rule.check.files)
    return ()


def anchored(rule: Guideline, rel: str) -> bool:
    """Can ``rule`` hold a finding at ``rel``: a file it covers, or one of its
    own anchors whatever its ``applies_to`` (DEC_ADR_033_I3)?"""
    return covers(rule, rel) or rel in anchors(rule)


def exists_glob(root: str, glob: str) -> str:
    """An ``exists`` check's glob spelled from the project root: ``root``
    joined with it, a derived entry's ``..`` resolved (DEC_ADR_033_I3)."""
    return posixpath.normpath(posixpath.join(root, glob))


def meets(rule: Guideline, rel: str) -> bool:
    """Does ``rel`` bring the rule into play (A4's DN-3)?

    ``rel`` is covered by the rule (:func:`covers`) and not set aside by a
    path exception. The one reading: the findings, the verdicts owed and the
    selection all ask it.
    """
    if not covers(rule, rel):
        return False
    return path_exception(rule, rel) is None


def select(
    ruleset: Ruleset, roles: Iterable[str], paths: Collection[str]
) -> tuple[Guideline, ...]:
    """The rules a state with ``roles`` sees over ``paths``, in declared order.

    Pure. A rule is selected when one of its phases is among
    :func:`phases_for`'s and, when ``paths`` is not empty, at least one of
    the project-relative ``paths`` meets it. Empty ``paths`` is no file
    filter: every rule of the phases.
    """
    phases = set(phases_for(roles))
    return tuple(
        rule
        for rule in ruleset.rules
        if phases.intersection(rule.phases)
        and (not paths or any(meets(rule, rel) for rel in paths))
    )


def render_selected(
    ruleset: Ruleset,
    rules: Iterable[Guideline],
    *,
    source: str,
    phases: Iterable[str],
    files: Collection[str],
) -> str:
    """The full text of the selected ``rules``, in markdown.

    A header line naming the ruleset, the phases and the file scope, then
    each rule as the checklist writes it, so the two texts cannot drift.
    """
    writer = _MarkdownWriter()
    rules = tuple(rules)
    phases = tuple(phases)
    scope = (
        f"over {len(files)} {'file' if len(files) == 1 else 'files'}"
        if files else "with no file filter"
    )
    header = (
        f"Guidelines for {', '.join(phases) or 'no phases'} from "
        f"{writer.code(source)} (ruleset {ruleset.digest}): {len(rules)} of "
        f"{len(ruleset.rules)} rules, {scope}."
    )
    lines = [header, ""]
    for rule in rules:
        lines += writer.rule(rule)
    if not rules:
        lines.append("No rule is selected.")
    return "\n".join(lines).rstrip("\n") + "\n"


# -- the turn index (ADR-012 ruling 8, D7, the A5 rulings D3, D10 and D12) ----------


@dataclass(frozen=True)
class TurnIndex:
    """What the turn projection says about the guidelines, as plain data.

    ``core/rules.turn_guidelines`` decides it and :func:`render_turn_index`
    writes it. ``rules`` holds the always rules first, then the state's
    other rules over the file scope, each in declared order. ``show`` is the
    command that prints their full text. ``pin`` is the pipeline's pinned
    digest when it differs from ``digest``, the tree's (DN-6). ``problem``
    stands in for everything else: one line saying why there is no index.
    """

    source: str = ""
    digest: str = ""
    total: int = 0
    phases: tuple[str, ...] = ()
    rules: tuple[Guideline, ...] = ()
    files: tuple[str, ...] = ()
    #: The changed set could not be established and nothing was declared, so
    #: the empty scope is the whole role index rather than an answer.
    scope_unknown: bool = False
    show: str = _SHOW
    pin: str | None = None
    #: With ``pin`` set: the rules a verdict is refused on by the pin, in
    #: order (``core/verdicts.refused_on_pin``, ADR-037 ruling 11); ``None``
    #: when the pinned rules could not be read, so every verdict is refused.
    pin_refused: tuple[str, ...] | None = None
    #: Why the pinned rules could not be read, when they could not.
    pin_problem: str | None = None
    problem: str | None = None


def render_turn_index(index: TurnIndex, max_lines: int) -> list[str]:
    """The turn index as plain lines, at most ``max_lines`` of them.

    A header naming the phases, the ruleset and the file scope, then the
    pin line when the tree's ruleset is not the pinned one, then one line
    per rule: its id and title, an always rule marked as the managed block
    marks it. Never a statement and never a verdict standing (D10). Past the
    cap the last line counts the rules left out and names ``index.show``.
    A problem is that one line alone. Nothing selected and nothing to say
    is silence.
    """
    if index.problem is not None:
        return [f"guidelines: {index.problem}"]
    items = []
    if index.pin is not None:
        items.append(_pin_line(index))
    pinned = len(items)
    items += [
        f"- {rule.id} (always): {rule.title}" if "always" in rule.phases
        else f"- {rule.id}: {rule.title}"
        for rule in index.rules
    ]
    if not items:
        return []
    count = len(index.files)
    if count:
        scope = f"over {count} {'file' if count == 1 else 'files'}"
    elif index.scope_unknown:
        scope = "with no file filter, since the changed files could not be established"
    else:
        scope = "with no file filter"
    header = (
        f"guidelines for {', '.join(index.phases)} from {index.source} "
        f"(ruleset {index.digest}): {len(index.rules)} of {index.total} rules, {scope}"
    )
    if 1 + len(items) <= max_lines:
        return [header, *items]
    kept = items[: max(max_lines - 2, 0)]
    left = len(index.rules) - max(len(kept) - pinned, 0)
    return [header, *kept, f"- {left} more: {index.show}"]


def _pin_line(index: TurnIndex) -> str:
    """The pin line: the rules a verdict is refused on, and only they
    (ADR-037 ruling 11, DEC_ADR_037_D16)."""
    moved = (
        f"- the ruleset in the tree ({index.digest}) is not the one this "
        f"pipeline pinned ({index.pin})"
    )
    if index.pin_refused is None:
        why = f", and the pinned rules cannot be read ({index.pin_problem})" if (
            index.pin_problem) else ""
        return f"{moved}{why}: a verdict is refused until they agree"
    if index.pin_refused:
        return (
            f"{moved}: a verdict is refused on {', '.join(index.pin_refused)} (their "
            f"statement, applies_to or check changed since the pin); every other rule "
            f"is judged against the pin"
        )
    return (
        f"{moved}, and no rule's statement, applies_to or check changed: every "
        f"verdict is judged against the pin"
    )


# -- what an edit carries (ADR-012 ruling 9, D7, A3 increment 8, the A5 rulings D4 to D8) --


@dataclass(frozen=True)
class AdvisedFinding:
    """One finding the landing gate would count as new, stated as plain facts."""

    rule: str
    severity: str
    path: str
    line: int | None
    #: The matched line, its whitespace collapsed and its length capped.
    text: str
    target: str | None
    fix: str


@dataclass(frozen=True)
class EditAdvisory:
    """What one landed edit adds that ``guidelines.mechanical_clean`` would hold.

    ``core/rules.edit_advisory`` decides it and :func:`render_advisory`
    writes it.
    """

    path: str
    findings: tuple[AdvisedFinding, ...] = ()
    #: One short line: the file, the ruleset or the baseline could not be read.
    problem: str | None = None


@dataclass(frozen=True)
class EditGuidelines:
    """The judgement rules an edit carries the statements of, as plain data.

    ``core/rules.edit_guidelines`` decides it (the A5 ruling D4) and
    :func:`render_edit` writes it after the findings. ``show`` is the command
    that prints the rules in full for this file. ``problem`` stands in for
    the rules: one line saying why there are none to show.
    """

    path: str
    phases: tuple[str, ...] = ()
    rules: tuple[Guideline, ...] = ()
    show: str = _SHOW
    problem: str | None = None


#: The label every line an edit carries starts from.
ADVISORY_LABEL = "guidelines advisory: "

#: Where the findings past the cap are read in full.
ADVISORY_MORE = "invariant check guidelines.mechanical_clean"


def render_advisory(advisory: EditAdvisory, max_lines: int) -> list[str]:
    """The findings an edit adds, alone, at most ``max_lines`` lines.

    A header naming the file and the gate, then the problem line if there is
    one, then one line per finding: rule id, severity, path:line, the matched
    line and the fix. A problem alone is that one line. Past the cap the last
    line counts what was left out and names where to read it, as the managed
    block does (DN-C), so N counts lines and items alike. It is
    :func:`render_edit` with no statements.
    """
    return render_edit(advisory, None, max_lines)


def render_edit(
    advisory: EditAdvisory | None, guidance: EditGuidelines | None, max_lines: int
) -> list[str]:
    """Everything one edit carries, at most ``max_lines`` lines (the A5 ruling D6).

    The findings first, as :func:`render_advisory` writes them, then the
    statements: a header naming the file and the phases, and one line per
    judgement rule, its id, severity and statement on one line. One shared
    cap. Past it the last line counts the items left out and names the
    command that reads each half in full; a header left with nothing under
    it is dropped, unless it is the first line. A statements problem that
    says what the findings' problem already says is not said twice.
    Nothing to say is silence.
    """
    parts = _advisory_parts(advisory) if advisory is not None else []
    if guidance is not None:
        repeated = (
            guidance.problem is not None
            and advisory is not None
            and guidance.problem == advisory.problem
        )
        parts += [] if repeated else _guidance_parts(guidance)
    if not any(source for _, source in parts):
        return []
    if len(parts) <= max_lines:
        return [line for line, _ in parts]
    kept = parts[: max(max_lines - 1, 1)]
    while len(kept) > 1 and kept[-1][1] is None:
        kept.pop()
    cut = [source for _, source in parts[len(kept):] if source]
    commands = [
        ADVISORY_MORE if source == "findings" else guidance.show
        for source in dict.fromkeys(cut)
    ]
    return [*(line for line, _ in kept), f"- {len(cut)} more: {'; '.join(commands)}"]


def _advisory_parts(advisory: EditAdvisory) -> list[tuple[str, str | None]]:
    """The findings half as (line, source) pairs; a header's source is ``None``."""
    if not advisory.findings:
        return [(ADVISORY_LABEL + advisory.problem, "findings")] if advisory.problem else []
    header = (
        f"{ADVISORY_LABEL}{len(advisory.findings)} new finding(s) in {advisory.path}, "
        f"which guidelines.mechanical_clean evaluates at landing"
    )
    parts: list[tuple[str, str | None]] = [(header, None)]
    if advisory.problem:
        parts.append((f"- {advisory.problem}", "findings"))
    for found in advisory.findings:
        where = found.path if found.line is None else f"{found.path}:{found.line}"
        target = f" (references {found.target})" if found.target else ""
        line = (
            f"- {found.rule} ({found.severity}) {where}: {found.text}{target}; "
            f"fix: {found.fix}"
        )
        parts.append((line, "findings"))
    return parts


def _guidance_parts(guidance: EditGuidelines) -> list[tuple[str, str | None]]:
    """The statements half as (line, source) pairs; a header's source is ``None``."""
    if guidance.problem is not None:
        return [(ADVISORY_LABEL + guidance.problem, "statements")]
    if not guidance.rules:
        return []
    header = (
        f"{ADVISORY_LABEL}{len(guidance.rules)} judgement rule(s) for {guidance.path} "
        f"(phases {', '.join(guidance.phases)})"
    )
    return [(header, None)] + [
        (f"- {rule.id} ({rule.severity}): {' '.join(rule.statement.split())}", "statements")
        for rule in guidance.rules
    ]


# -- the baseline (D6) ------------------------------------------------------------
#
# The ratchet's record of pre-existing findings, one entry per line:
#
#     rule-id  path  fingerprint  count
#
# The first field is the rule id, which holds no whitespace (increment 1). The
# last two are a fingerprint (twelve lowercase hex digits, ``findings.
# fingerprint``) and a count of at least 1. Everything between them is the
# path, so a path with spaces still parses. A line is a comment only when its
# first non-blank character is ``#``, so a path holding ``#`` is a path.
#
# Read in full or not at all, for the reason the coverage baseline gives: a
# record read in part stops enforcing and stops honouring with nothing to say
# so. Every problem is collected and named by line, and none yields a smaller
# record. Which rules an entry may name needs the ruleset, so that check is
# its own function; parsing the lines needs nothing but the text.

#: The kinds a baseline entry may name. A cochange finding describes the
#: change, not the tree, and has no fingerprint (DN-4); an engine rule is its
#: registered rule's and a judgement rule is answered by a verdict, so neither
#: has a finding of its own to record.
BASELINE_KINDS = ("pattern", "boundary", *TREE_KINDS, *DERIVED_TREE_KINDS)
def baselined(rule: Guideline) -> bool:
    """Can a baseline hold this rule's findings: a tree kind (``exists``,
    ``listed``, DEC_ADR_033_I3), a derived one judging the map (``declared``,
    DEC_ADR_033_I4; ``ranged`` and ``approved``, DEC_ADR_033_I5), or a pattern
    or boundary whose :class:`Engine` says one can (``regex``, ``imports``;
    never ``fitness`` or ``markers``), never the derived ``semver``, a
    cochange or a judgement?"""
    return rule.check.kind in BASELINE_KINDS and unbaselined(rule) is None


def unbaselined(rule: Guideline) -> str | None:
    """Why no baseline holds a pattern or boundary rule's findings, as its
    :class:`Engine` says, or ``None``; ``None`` for every other kind, whose
    reason is its kind's (:data:`BASELINE_KINDS`)."""
    if rule.check.kind not in ENGINE_KINDS:
        return None
    return engine_of(rule.check.kind, rule.check.engine).unbaselined


#: The one comment the writer puts first. It carries no managed marker: the
#: baseline is the ratchet's record, not a rendering of the ruleset.
BASELINE_HEADER = (
    "# rule-id  path  fingerprint  count  "
    "(written by invariant guidelines baseline; ADR-012 D6)"
)

#: A count is a positive integer in its plain spelling: no sign, no leading
#: zero, no decimal point.
_COUNT = re.compile(r"[1-9][0-9]*")
#: The rule id, then the path, then the last two fields.
_ENTRY = re.compile(r"(\S+)\s+(.*\S)\s+(\S+)\s+(\S+)")


class BaselineError(InvariantError):
    """A baseline that does not parse, or cannot be written. Every problem is
    named, by line."""

    def __init__(self, problems: Iterable[str]) -> None:
        self.problems = tuple(problems)
        super().__init__(
            f"the baseline has {len(self.problems)} problem(s): " + "; ".join(self.problems)
        )


@dataclass(frozen=True)
class BaselineEntry:
    """One recorded (rule, path, fingerprint) and how many findings it holds."""

    rule: str
    path: str
    fingerprint: str
    count: int
    #: The line it was read from, for naming a problem; 0 for one not read.
    line: int = field(default=0, compare=False)

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.rule, self.path, self.fingerprint)


def parse_baseline(text: str) -> tuple[BaselineEntry, ...]:
    """Every entry of a baseline, or :class:`BaselineError` naming every problem.

    A path is kept in its canonical project-relative spelling, so ``./x`` and
    ``x`` are one path, and recording both is a duplicate (the BUG_071 rule
    the coverage baseline follows). A path that names nothing inside the
    project is refused rather than dropped.
    """
    entries: list[BaselineEntry] = []
    problems: list[str] = []
    seen: dict[tuple[str, str, str], int] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        where = f"line {number} {stripped!r}"
        matched = _ENTRY.fullmatch(stripped)
        if matched is None:
            problems.append(
                f"{where}: fewer than four fields; an entry is "
                f"'rule-id  path  fingerprint  count'"
            )
            continue
        rule, written, stamp, count = matched.groups()
        if not _FINGERPRINT.fullmatch(stamp):
            problems.append(
                f"{where}: {stamp!r} is not a fingerprint (twelve lowercase hex digits)"
            )
            continue
        if not _COUNT.fullmatch(count):
            problems.append(f"{where}: {count!r} is not a positive integer count")
            continue
        path = project_relative(written)
        if path in (None, "."):
            problems.append(f"{where}: the path {written!r} is outside the project")
            continue
        key = (rule, path, stamp)
        if key in seen:
            problems.append(f"{where}: already recorded on line {seen[key]}")
            continue
        seen[key] = number
        entries.append(BaselineEntry(rule, path, stamp, int(count), line=number))
    if problems:
        raise BaselineError(problems)
    return tuple(entries)


def baseline_rule_problems(
    entries: Iterable[BaselineEntry], ruleset: Ruleset
) -> list[str]:
    """What is wrong with the rules the entries name, against the ruleset.

    A rule the ruleset lacks, and a rule whose kind has no fingerprinted
    finding, can protect nothing, and an entry naming one would read as a
    record that holds when it does not.
    """
    problems: list[str] = []
    for entry in entries:
        where = f"line {entry.line} ({entry.rule} {entry.path})"
        rule = ruleset.any_rule(entry.rule)
        if rule is None:
            problems.append(f"{where}: the ruleset has no rule {entry.rule!r}")
        elif (reason := unbaselined(rule)) is not None:
            problems.append(f"{where}: {entry.rule} is a {reason}")
        elif rule.check.kind not in BASELINE_KINDS:
            reason = (
                "a cochange finding has no fingerprint, so no baseline can hold it (DN-4)"
                if rule.check.kind == "cochange"
                else f"a {rule.check.kind} rule has no finding of its own to record"
            )
            problems.append(
                f"{where}: {entry.rule} is a {rule.check.kind} rule, and only "
                f"{_and(list(BASELINE_KINDS))} rules are baselined; {reason}"
            )
    return problems


def definition_of(rule: Guideline) -> tuple[Any, ...]:
    """What a rule's findings depend on, for comparing two copies of it (DN-6).

    Its ``applies_to`` (with a derived rule's ``exclude``), its ``check`` and
    its ``exceptions``, read from the
    validated model rather than from the text, so a respelling of the YAML
    (flow or block style, quoting, key order, ``./`` before a glob) compares
    equal, and so does a reordered list whose order means nothing: globs,
    exceptions, a boundary's targets, a pair's ``then`` globs and a registry
    rule's outcomes and fixes. The wording, severity and phases are not part
    of it: they change what a finding is called, not which findings exist.
    Nor is an exception's ``reason``: an exception is its path and its
    fingerprint, and rewording why it applies sets nothing else aside.
    """
    check = replace(
        rule.check,
        forbid=tuple(sorted(rule.check.forbid)),
        only=tuple(sorted(rule.check.only)),
        except_=tuple(sorted(rule.check.except_)),
        globs=tuple(sorted(rule.check.globs)),
        ids=tuple(sorted(rule.check.ids)),
        packages=tuple(sorted(rule.check.packages)),
        markers=tuple(sorted(rule.check.markers)),
        outcomes=tuple(sorted(rule.check.outcomes)),
        fixes=tuple(sorted(rule.check.fixes)),
        then=(
            replace(rule.check.then, globs=tuple(sorted(rule.check.then.globs)))
            if rule.check.then is not None
            else None
        ),
    )
    exceptions = sorted({(_spelled(e.path), e.fingerprint or "") for e in rule.exceptions})
    return (
        tuple(sorted({_spelled(g) for g in rule.applies_to})),
        tuple(sorted({_spelled(g) for g in rule.exclude})),
        check,
        tuple(exceptions),
    )


def _spelled(declared: str) -> str:
    """A declared path or glob in the one spelling it is matched in."""
    return project_relative(declared) or declared


def render_baseline(entries: Iterable[BaselineEntry]) -> str:
    """The baseline's text: one header comment, then the entries sorted by
    path, rule and fingerprint, so a diff of two recordings shows what moved.

    A path the format cannot hold, one with a line break or with whitespace at
    either end, is :class:`BaselineError`: written, it would read back as
    another path or not at all.
    """
    ordered = sorted(entries, key=lambda e: (e.path, e.rule, e.fingerprint))
    problems = [
        f"the path {e.path!r} cannot be written to a baseline line"
        for e in ordered
        if e.path != e.path.strip() or "\n" in e.path or "\r" in e.path
    ]
    if problems:
        raise BaselineError(problems)
    lines = [BASELINE_HEADER]
    lines.extend(f"{e.rule}  {e.path}  {e.fingerprint}  {e.count}" for e in ordered)
    return "\n".join(lines) + "\n"
