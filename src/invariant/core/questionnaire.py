"""The configuration questionnaire: its catalogue and what each question resolves to.

ADR-017 D1 and D2. The catalogue is data, ``data/questionnaire/catalogue.yaml``:
sections of questions, each over one manifest key, and four steps the engine
asks by code (``home``, ``commands``, ``docs``, ``store``). This module loads and checks
it, and resolves every question against a project's configuration: its
default (the value the configuration resolves to now), that value's
provenance label as ``config show`` prints it, its current value at the
target level, the levels allowed to hold its key, and its choices.

The levels change the catalogue (D11): a ``questionnaire`` block at the user
level, the store or an in-repo manifest reorders, moves, drops and adds
sections and plain questions, and `catalogue` applies it over the shipped
file through `overridden`, the one judgement `Manifest.validate` also calls
at load, so a refused block is refused when the manifest loads.

It also judges an answer (D6): parsed by its kind (`parse_answer`), checked
against its choices, its path rule and, for a command, its shape
(`command_problem`, the one check `doctor`'s `command shape` row reads too),
then as the configuration it produces, through `Manifest.validate` on a
`Draft` of the levels with every answer so far placed at its level. It routes
an answer its level may not hold to the nearest level that may (`route`, D4),
and turns the answers into the writes by level, changed answers only
(`plan`, D5, ruling 12).

It prompts for nothing and writes nothing. It reads ``core/manifest``,
``core/machines``, ``core/home``, ``core/privacy`` and the adapters, and
imports nothing above ``core``, so the oracle boundary holds by construction.
``cli/main`` renders its report after a non-interactive ``init`` (D9);
the ``configure`` plug-in (``cli/commands/configure``) asks the questions
and applies the plan.
"""

from __future__ import annotations

import copy
import difflib
import functools
import string
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .. import adapters
from . import machines
from .errors import ManifestError
from .home import PROJECT_SPECIFIC, load_user_config
from .manifest import (
    COMMAND_NAMES,
    DATA_DIR,
    DATA_STORE_RECORDS,
    DEFAULTS,
    ONBOARDING_MODES,
    RECORD_LOCATIONS,
    Manifest,
    profile_names,
    project_relative,
)
from .privacy import PATTERNS
from .stores import POINTER_KEYS, without

#: The shipped catalogue (D1).
CATALOGUE = DATA_DIR / "questionnaire" / "catalogue.yaml"

#: A question's kinds (D1). ``step`` is asked by code.
KINDS = ("choice", "text", "path", "count", "percent", "bool", "list", "command", "step")

#: The kinds that take choices, fixed or from a source.
_CHOICE_KINDS = ("choice", "list")

#: The steps the engine ships, each a handler in code (D1). ``home`` is
#: ADR-020 D4's: where the configuration lives, asked first.
STEPS = ("home", "commands", "docs", "store")

#: The homes ``home:location`` offers, the default first (ADR-020 D1, D4).
HOMES = ("store", "repo")

#: What each home is, as the question offers it (ADR-020 D4).
HOME_DESCRIPTIONS = {
    "store": (
        "outside the repository, in a store on this machine; nothing of "
        "invariant's is committed"
    ),
    "repo": (
        "committed in the repository: shared with teammates, CI and "
        "pull-request review"
    ),
}

#: The named sources a question's choices may come from (D1).
CHOICE_SOURCES = (
    "profiles",
    "pipeline_machines",
    "ecosystems",
    "library_agents",
    "privacy_patterns",
    "record_locations",
)

#: The config levels an answer can be written at, lowest first (D4).
LEVELS = ("user", "store", "store-repo", "repo")

#: Keys the user level refuses beyond the project-specific blocks:
#: `docs.adopt.source` (ADR-016 ruling 11, `Manifest._validate_docs_adopt`).
#: The suite loads each at the user level to prove the manifest refuses it.
USER_REFUSED_KEYS = ("docs.adopt.source",)

#: The placeholders a command must carry, by command name (D1, D6).
COMMAND_PLACEHOLDERS: dict[str, tuple[str, ...]] = {
    "test_one": ("selector",),
    "coverage_one": ("selector",),
}

#: The placeholders the engine substitutes for every command it runs.
ENGINE_PLACEHOLDERS = ("result_bundle",)

#: The commands the non-interactive report lists for each ecosystem (D9);
#: the rest are in `configure --questions`.
REPORTED_COMMANDS = ("test", "test_one")

_TOP_KEYS = ("version", "core", "advanced", "sections")
_SECTION_KEYS = ("title", "questions")
_QUESTION_KEYS = ("id", "key", "kind", "prompt", "choices", "choices_from", "placeholders")

#: The keys of a level's ``questionnaire`` block (D11).
OVERRIDE_KEYS = ("core", "advanced", "sections", "questions")
#: What a level may write for a question: a new plain one, or a shipped
#: one's prompt and choices (ruling 11).
_LEVEL_QUESTION_KEYS = ("key", "kind", "prompt", "choices", "choices_from")

#: Keys no question is asked over, shipped or at a level, each with why.
UNASKED_KEYS = {
    "docs.format": (
        "docs.format is not asked: the docs are Sphinx (ADR-018 ruling 1), and "
        "no question, shipped or at a level, is asked over it (ADR-018 D11)"
    ),
}


@dataclass(frozen=True)
class Entry:
    """A question as the catalogue writes it."""

    id: str
    kind: str
    prompt: str
    #: The manifest key written; ``None`` for a step.
    key: str | None = None
    choices: tuple[Any, ...] | None = None
    choices_from: str | None = None
    placeholders: tuple[str, ...] = ()


@dataclass(frozen=True)
class Section:
    id: str
    title: str
    questions: tuple[Entry, ...]


@dataclass(frozen=True)
class Catalogue:
    """The sections, and which are core and which advanced, in order."""

    core: tuple[str, ...]
    advanced: tuple[str, ...]
    sections: Mapping[str, Section]

    def ordered(self) -> list[tuple[str, Section]]:
        """``(tier, section)`` for every section asked: core, then advanced."""
        return [
            *(("core", self.sections[sid]) for sid in self.core),
            *(("advanced", self.sections[sid]) for sid in self.advanced),
        ]


@dataclass(frozen=True)
class Question:
    """A question resolved against a project's configuration (D2)."""

    id: str
    section: str
    key: str | None
    kind: str
    prompt: str
    choices: tuple[Any, ...] | None
    placeholders: tuple[str, ...]
    #: The value the configuration resolves to now.
    default: Any
    #: Where that value came from, as `config show --provenance` labels it.
    provenance: str
    #: The target level's own value, when it sets one.
    current: Any
    set_at_target: bool
    #: The levels that may hold the key, lowest first.
    allowed: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "section": self.section,
            "key": self.key,
            "kind": self.kind,
            "prompt": self.prompt,
            "choices": None if self.choices is None else list(self.choices),
            "placeholders": list(self.placeholders),
            "default": self.default,
            "provenance": self.provenance,
            "current": self.current,
            "set_at_target": self.set_at_target,
            "allowed": list(self.allowed),
        }

    def report_dict(self) -> dict[str, Any]:
        """The row `init --json` carries under `configuration` (D9)."""
        return {
            "id": self.id,
            "key": self.key,
            "value": self.default,
            "provenance": self.provenance,
        }


# -- the catalogue -------------------------------------------------------


def load_catalogue(path: Path | None = None) -> Catalogue:
    """Read and check a catalogue, the shipped one unless ``path`` is given.

    Every malformed entry is refused naming the file and the entry: an
    unknown kind, a question over a key the manifest does not have (or one
    of ``UNASKED_KEYS``), choices on a kind that takes none, a step the
    engine does not ship, a section listed in both tiers or not at all among
    the sections, and an id used twice. Read once per file as it stands,
    since every manifest with a ``questionnaire`` block is judged against
    it at load.
    """
    path = CATALOGUE if path is None else Path(path)
    return _read_catalogue(path, path.stat().st_mtime_ns)


@functools.lru_cache(maxsize=8)
def _read_catalogue(path: Path, _mtime: int) -> Catalogue:
    where = f"the questionnaire catalogue {path}"
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ManifestError(f"{where} is not valid YAML: {exc}") from exc
    if not isinstance(raw, Mapping):
        raise ManifestError(f"{where} must contain a mapping")
    _refuse_unknown(where, raw, _TOP_KEYS)
    if raw.get("version", 1) != 1:
        raise ManifestError(
            f"{where} is version {raw['version']}; this release understands version 1"
        )
    raw_sections = raw.get("sections")
    if not isinstance(raw_sections, Mapping):
        raise ManifestError(f"{where}: sections must be a mapping of section id to section")
    seen: set[str] = set()
    sections = {
        str(sid): _section(where, str(sid), body, seen) for sid, body in raw_sections.items()
    }
    core = _tier(where, raw, "core", sections)
    advanced = _tier(where, raw, "advanced", sections)
    both = sorted(set(core) & set(advanced))
    if both:
        raise ManifestError(
            f"{where}: section {both[0]!r} is listed in both core and advanced"
        )
    return Catalogue(core=core, advanced=advanced, sections=sections)


def _tier(
    where: str, raw: Mapping[str, Any], tier: str, sections: Mapping[str, Section]
) -> tuple[str, ...]:
    ids = raw.get(tier, [])
    if not isinstance(ids, list):
        raise ManifestError(f"{where}: {tier} must be a list of section ids")
    for index, sid in enumerate(ids):
        if sid not in sections:
            raise ManifestError(
                f"{where}: {tier} names {sid!r}, which is not a section; the "
                f"sections are {', '.join(sections)}"
            )
        if sid in ids[:index]:
            raise ManifestError(f"{where}: {tier} lists {sid!r} twice")
    return tuple(ids)


def _section(where: str, sid: str, body: Any, seen: set[str]) -> Section:
    if not isinstance(body, Mapping):
        raise ManifestError(f"{where}: section {sid!r} must be a mapping")
    _refuse_unknown(f"{where}: section {sid!r}", body, _SECTION_KEYS)
    title = body.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ManifestError(f"{where}: section {sid!r} needs a title")
    questions = body.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ManifestError(f"{where}: section {sid!r} needs a list of questions")
    entries = tuple(_entry(f"{where}: section {sid!r}", q) for q in questions)
    for entry in entries:
        if entry.id in seen:
            raise ManifestError(f"{where}: the question {entry.id!r} is listed twice")
        seen.add(entry.id)
    return Section(id=sid, title=title, questions=entries)


def _entry(where: str, raw: Any) -> Entry:
    if not isinstance(raw, Mapping):
        raise ManifestError(f"{where}: every question must be a mapping, got {raw!r}")
    _refuse_unknown(f"{where}: a question", raw, _QUESTION_KEYS)
    qid, kind, prompt = raw.get("id"), raw.get("kind"), raw.get("prompt")
    if not isinstance(qid, str) or not qid:
        raise ManifestError(f"{where}: a question needs an id")
    where = f"{where}, question {qid!r}"
    if kind not in KINDS:
        raise ManifestError(f"{where}: kind {kind!r} is not one of {', '.join(KINDS)}")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ManifestError(f"{where}: a question needs a prompt")
    choices, source = raw.get("choices"), raw.get("choices_from")
    placeholders = raw.get("placeholders") or []
    if kind == "step":
        if qid not in STEPS:
            raise ManifestError(
                f"{where}: there is no step named {qid!r}; the engine ships "
                f"{', '.join(STEPS)}"
            )
        if "key" in raw:
            raise ManifestError(f"{where}: a step writes no key of its own")
        if choices is not None or source is not None:
            raise ManifestError(f"{where}: a step takes no choices")
        return Entry(id=qid, kind=kind, prompt=prompt)
    key = raw.get("key", qid)
    if key != qid:
        raise ManifestError(f"{where}: a plain question writes one key, and its id is its key")
    if not _is_manifest_key(qid):
        raise ManifestError(f"{where}: {qid!r} is not a manifest key")
    if qid in UNASKED_KEYS:
        raise ManifestError(f"{where}: {UNASKED_KEYS[qid]}")
    if (choices is not None or source is not None) and kind not in _CHOICE_KINDS:
        raise ManifestError(f"{where}: a {kind} question takes no choices")
    if choices is not None and source is not None:
        raise ManifestError(f"{where}: a question has both choices and choices_from")
    if choices is not None and not isinstance(choices, list):
        raise ManifestError(f"{where}: choices must be a list")
    if source is not None and source not in CHOICE_SOURCES:
        raise ManifestError(
            f"{where}: choices_from {source!r} is not one of {', '.join(CHOICE_SOURCES)}"
        )
    if placeholders and kind != "command":
        raise ManifestError(f"{where}: only a command question takes placeholders")
    return Entry(
        id=qid,
        kind=kind,
        prompt=prompt,
        key=qid,
        choices=None if choices is None else tuple(choices),
        choices_from=source,
        placeholders=tuple(placeholders),
    )


def _is_manifest_key(dotted: str) -> bool:
    """Is ``dotted`` a leaf, or a whole mapping value, the manifest holds?

    A key whose value is a mapping of further keys (``methodology.gates``) is
    a block, not a question; one whose mapping is the value itself
    (``agents.tiers``, empty by default) is a key.
    """
    node: Any = DEFAULTS
    for part in dotted.split("."):
        if not isinstance(node, Mapping) or part not in node:
            return False
        node = node[part]
    return not (isinstance(node, Mapping) and node)


def _refuse_unknown(where: str, mapping: Mapping[str, Any], known: Sequence[str]) -> None:
    for key in mapping:
        if key not in known:
            raise ManifestError(f"{where} has {key!r}, which is not one of {', '.join(known)}")


# -- the catalogue at the levels (D11) ------------------------------------------


def catalogue(manifest: Manifest) -> Catalogue:
    """The catalogue ``manifest``'s levels make (D2, D11): the shipped one
    with the resolved ``questionnaire`` block applied."""
    return overridden(load_catalogue(), manifest.get("questionnaire"), manifest.source_of)


def overridden(
    shipped: Catalogue,
    block: Any,
    source: Callable[[str], str] | None = None,
) -> Catalogue:
    """``shipped`` with a level's ``questionnaire`` block applied (D11,
    ruling 11), or refused naming the entry and, through ``source``, the
    level that set it.

    ``core`` and ``advanced`` replace the shipped lists. ``questions`` adds a
    plain question (its id is its key) or replaces a shipped one's prompt
    and choices; a step may not be defined or redefined there. ``sections``
    adds a section or replaces a shipped one's title or question list, its
    ids naming a shipped question, a step included, or one under
    ``questions``. A section in neither list is not asked by a whole run.
    """
    if block is None or block == DEFAULTS["questionnaire"]:
        return shipped

    def at(key: str) -> str:
        return f" ({source(key)})" if source is not None else ""

    def refused(key: str, message: str) -> ManifestError:
        return ManifestError(f"{message}{at(key)}")

    if not isinstance(block, Mapping):
        raise refused(
            "questionnaire", f"questionnaire must be a mapping of {', '.join(OVERRIDE_KEYS)}"
        )
    try:
        _refuse_unknown("questionnaire", block, OVERRIDE_KEYS)
    except ManifestError as exc:
        unknown = next(str(k) for k in block if k not in OVERRIDE_KEYS)
        raise refused(f"questionnaire.{unknown}", str(exc)) from exc
    shipped_entries = {e.id: e for s in shipped.sections.values() for e in s.questions}
    defined = _level_questions(block.get("questions"), shipped_entries, refused)
    entries = {**shipped_entries, **defined}
    sections = {
        sid: Section(sid, section.title, tuple(defined.get(e.id, e) for e in section.questions))
        for sid, section in shipped.sections.items()
    }
    sections.update(_level_sections(block.get("sections"), sections, entries, refused))
    core = _level_tier(block, "core", shipped.core, sections, refused)
    advanced = _level_tier(block, "advanced", shipped.advanced, sections, refused)
    both = [sid for sid in core if sid in advanced]
    if both:
        raise refused(
            "questionnaire.core",
            f"questionnaire: section {both[0]!r} is listed in both core and advanced",
        )
    return Catalogue(core=core, advanced=advanced, sections=sections)


def _level_questions(
    raw: Any, shipped: Mapping[str, Entry], refused: Callable[[str, str], ManifestError]
) -> dict[str, Entry]:
    """``questionnaire.questions``: each a new plain question, or a shipped
    one's prompt and choices. A step's id, or ``kind: step``, is refused: a
    level may move a step, never define or redefine one (ruling 11)."""
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise refused(
            "questionnaire.questions",
            "questionnaire.questions must be a mapping of question id to question",
        )
    defined: dict[str, Entry] = {}
    for qid, body in raw.items():
        qid = str(qid)
        key = f"questionnaire.questions.{qid}"
        if not isinstance(body, Mapping):
            raise refused(
                key, f"{key} must be a mapping of {', '.join(_LEVEL_QUESTION_KEYS)}"
            )
        old = shipped.get(qid)
        if qid in STEPS or (old is not None and old.kind == "step"):
            raise refused(
                key,
                f"{key}: {qid} is a step: a level may move a step, never redefine it "
                f"(ADR-017 ruling 11)",
            )
        if body.get("kind") == "step":
            raise refused(
                key,
                f"{key}: a step is code the engine ships: a level may move a step, "
                f"never define one (ADR-017 ruling 11)",
            )
        try:
            _refuse_unknown(key, body, _LEVEL_QUESTION_KEYS)
            defined[qid] = _entry(key, _level_question(key, qid, body, old))
        except ManifestError as exc:
            raise refused(key, str(exc)) from exc
    return defined


def _level_question(key: str, qid: str, body: Mapping[str, Any], old: Entry | None) -> dict:
    """The catalogue entry a level's question writes: ``body`` as given for
    a new question, or a shipped one with its prompt and choices replaced."""
    if old is None:
        return {"id": qid, **body}
    if "kind" in body and body["kind"] != old.kind:
        raise ManifestError(
            f"{key}: a shipped question keeps its kind, {old.kind}; a level "
            f"replaces its prompt and choices"
        )
    raw: dict[str, Any] = {"id": qid, "kind": old.kind, "prompt": body.get("prompt", old.prompt)}
    if "key" in body:
        raw["key"] = body["key"]
    if "choices" in body or "choices_from" in body:
        raw.update({k: body[k] for k in ("choices", "choices_from") if k in body})
    elif old.choices is not None:
        raw["choices"] = list(old.choices)
    elif old.choices_from is not None:
        raw["choices_from"] = old.choices_from
    if old.placeholders:
        raw["placeholders"] = list(old.placeholders)
    return raw


def _level_sections(
    raw: Any,
    sections: Mapping[str, Section],
    entries: Mapping[str, Entry],
    refused: Callable[[str, str], ManifestError],
) -> dict[str, Section]:
    """``questionnaire.sections``: a new section, or a shipped one's title or
    question list replaced whole, each id naming a question ``entries``
    holds."""
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise refused(
            "questionnaire.sections",
            "questionnaire.sections must be a mapping of section id to section",
        )
    found: dict[str, Section] = {}
    for sid, body in raw.items():
        sid = str(sid)
        key = f"questionnaire.sections.{sid}"
        if not isinstance(body, Mapping):
            raise refused(key, f"{key} must be a mapping of {', '.join(_SECTION_KEYS)}")
        try:
            _refuse_unknown(key, body, _SECTION_KEYS)
        except ManifestError as exc:
            raise refused(key, str(exc)) from exc
        old = sections.get(sid)
        title = body.get("title", None if old is None else old.title)
        if not isinstance(title, str) or not title.strip():
            raise refused(key, f"{key}: section {sid!r} needs a title")
        ids = body.get("questions", None if old is None else [e.id for e in old.questions])
        if not isinstance(ids, list) or not ids:
            raise refused(key, f"{key}: section {sid!r} needs a list of questions")
        listed: list[Entry] = []
        for qid in ids:
            entry = entries.get(str(qid))
            if entry is None:
                raise refused(
                    key,
                    f"{key} names the question {qid!r}, which neither the catalogue "
                    f"nor questionnaire.questions holds",
                )
            if entry in listed:
                raise refused(key, f"{key} lists the question {qid!r} twice")
            listed.append(entry)
        found[sid] = Section(sid, title, tuple(listed))
    return found


def _level_tier(
    block: Mapping[str, Any],
    tier: str,
    shipped: tuple[str, ...],
    sections: Mapping[str, Section],
    refused: Callable[[str, str], ManifestError],
) -> tuple[str, ...]:
    """``questionnaire.core`` or ``.advanced``: the shipped list unless a
    level replaces it whole, every id a section."""
    ids = block.get(tier)
    if ids is None:
        return shipped
    key = f"questionnaire.{tier}"
    if not isinstance(ids, list):
        raise refused(key, f"{key} must be a list of section ids")
    for index, sid in enumerate(ids):
        if sid not in sections:
            raise refused(
                key,
                f"{key} names {sid!r}, which is not a section; the sections are "
                f"{', '.join(sections)}",
            )
        if sid in ids[:index]:
            raise refused(key, f"{key} lists {sid!r} twice")
    return tuple(ids)


# -- levels ----------------------------------------------------------------


def targets(manifest: Manifest) -> tuple[str, ...]:
    """The levels this project has, as `config show` names them (D4)."""
    if manifest.store is not None:
        return LEVELS
    return ("user", "repo")


def default_target(manifest: Manifest) -> str:
    """`repo`, or `store-repo` in a store project (D4, ruling 10)."""
    return "store-repo" if manifest.store is not None else "repo"


def allowed_levels(key: str | None, *, store_project: bool) -> tuple[str, ...]:
    """The levels that may hold ``key``, lowest first (D4).

    Read off the rules the manifest enforces at load: the user level refuses
    the project-specific blocks and ``USER_REFUSED_KEYS``; a store project's
    repo level is its pointer, which holds only ``POINTER_KEYS``.
    """
    if key is None:
        return ()
    top = key.split(".")[0]
    allowed = []
    if top not in PROJECT_SPECIFIC and key not in USER_REFUSED_KEYS:
        allowed.append("user")
    if store_project:
        allowed += ["store", "store-repo"]
        if top in POINTER_KEYS:
            allowed.append("repo")
    else:
        allowed.append("repo")
    return tuple(allowed)


def _level_of(manifest: Manifest, label: str) -> str | None:
    if label.startswith("user:"):
        return "user"
    if label.startswith("repo:"):
        return "repo"
    if manifest.store is not None:
        if label == manifest.store.repo_label:
            return "store-repo"
        if label == manifest.store.label:
            return "store"
    return None


def _target_level(manifest: Manifest, target: str) -> Mapping[str, Any]:
    for label, level in manifest.levels:
        if _level_of(manifest, label) == target:
            return level
    return {}


_UNSET = object()


def _dig(mapping: Mapping[str, Any], dotted: str) -> Any:
    node: Any = mapping
    for part in dotted.split("."):
        if not isinstance(node, Mapping) or part not in node:
            return _UNSET
        node = node[part]
    return node


# -- resolve -----------------------------------------------------------------


def resolve(
    catalogue: Catalogue,
    manifest: Manifest,
    target: str | None = None,
    sections: Iterable[str] | None = None,
) -> list[Question]:
    """Every question of ``sections`` (all asked ones, core then advanced, when
    ``None``), resolved against ``manifest`` for the level ``target``
    (``default_target`` when ``None``). Steps are expanded into the questions
    they ask."""
    target = default_target(manifest) if target is None else target
    offered = targets(manifest)
    if target not in offered:
        raise ManifestError(
            f"the level {target!r} is not offered in this project; it has "
            f"{', '.join(offered)}"
        )
    if sections is None:
        chosen = [section for _tier, section in catalogue.ordered()]
    else:
        chosen = []
        for sid in sections:
            if sid not in catalogue.sections:
                raise ManifestError(
                    f"the questionnaire has no section {sid!r}; it holds "
                    f"{', '.join(catalogue.sections)}"
                )
            chosen.append(catalogue.sections[sid])
    level = _target_level(manifest, target)
    resolver = _Resolver(manifest, level)
    return [
        question
        for section in chosen
        for entry in section.questions
        for question in resolver.questions(section.id, entry)
    ]


def resolve_entry(
    manifest: Manifest, target: str, section: str, entry: Entry
) -> list[Question]:
    """The questions one catalogue entry asks, resolved against ``manifest``
    for the level ``target``: a run re-resolves each entry after the answers
    before it, so the commands follow the ecosystems answered (D3)."""
    return _Resolver(manifest, _target_level(manifest, target)).questions(section, entry)


class _Resolver:
    def __init__(self, manifest: Manifest, level: Mapping[str, Any]) -> None:
        self.manifest = manifest
        self.level = level

    def questions(self, section: str, entry: Entry) -> list[Question]:
        if entry.id == "home":
            return [home_question(self.manifest, section)]
        if entry.id == "commands":
            return self._commands(section)
        if entry.id == "docs":
            return [
                self._question(
                    section,
                    "docs:location",
                    "paths.docs",
                    "path",
                    "Where do the architecture docs live?",
                ),
                self._question(
                    section,
                    "docs:onboarding",
                    "docs.onboarding",
                    "choice",
                    "How are the docs' gaps to be closed?",
                    choices=ONBOARDING_MODES,
                ),
            ]
        if entry.id == "store":
            return [self._store(section)]
        return [
            self._question(
                section,
                entry.id,
                entry.key,
                entry.kind,
                entry.prompt,
                choices=self._choices(entry),
                placeholders=entry.placeholders,
            )
        ]

    def _commands(self, section: str) -> list[Question]:
        found = []
        for eco in self.manifest.declared_ecosystems:
            for name in COMMAND_NAMES:
                key = self.manifest.command_key(name, eco)
                found.append(
                    self._question(
                        section,
                        f"commands:{key.removeprefix('commands.')}",
                        key,
                        "command",
                        f"The {eco} {name} command",
                        placeholders=COMMAND_PLACEHOLDERS.get(name, ()),
                    )
                )
        return found

    def _store(self, section: str) -> Question:
        store = self.manifest.store
        return Question(
            id="store:location",
            section=section,
            key=None,
            kind="path",
            prompt="Where is the store?",
            choices=None,
            placeholders=(),
            default=None if store is None else str(store.root),
            provenance="default" if store is None else store.label,
            current=None,
            set_at_target=False,
            allowed=(),
        )

    def _question(
        self,
        section: str,
        qid: str,
        key: str,
        kind: str,
        prompt: str,
        *,
        choices: Sequence[Any] | None = None,
        placeholders: Sequence[str] = (),
    ) -> Question:
        current = _dig(self.level, key)
        return Question(
            id=qid,
            section=section,
            key=key,
            kind=kind,
            prompt=prompt,
            choices=None if choices is None else tuple(choices),
            placeholders=tuple(placeholders),
            default=self.manifest.get(key),
            provenance=self.manifest.source_of(key),
            current=None if current is _UNSET else current,
            set_at_target=current is not _UNSET,
            allowed=allowed_levels(key, store_project=self.manifest.store is not None),
        )

    def _choices(self, entry: Entry) -> Sequence[Any] | None:
        source = entry.choices_from
        if source is None:
            return entry.choices
        if source == "profiles":
            return profile_names()
        if source == "pipeline_machines":
            return machines.pipeline_ids(self.manifest)
        if source == "ecosystems":
            return adapters.available()
        if source == "library_agents":
            return sorted(p.stem for p in (DATA_DIR / "agents").glob("*.md"))
        if source == "privacy_patterns":
            return tuple(PATTERNS)
        return offered_locations(self.manifest, str(entry.key).split(".", 1)[1])


def offered_locations(manifest: Manifest, record: str) -> tuple[str, ...]:
    """The locations ``record`` is offered in ``manifest``'s project: they
    follow the home (ADR-020 D4). ``store`` only where the project has a
    store, or an in-repo project's data store for a record it may hold
    (ADR-035 D4); an in-repo manifest names no other store."""
    locations = RECORD_LOCATIONS[record]
    if manifest.store is not None:
        return locations
    if manifest.data_store is not None and record in DATA_STORE_RECORDS:
        return locations
    return tuple(location for location in locations if location != "store")


def home_of(manifest: Manifest) -> str:
    """Where ``manifest``'s configuration lives, as the report shows it:
    ``store:<name> (<path>)`` or ``repo (<file>)`` (ADR-020 D4)."""
    store = manifest.store
    if store is not None:
        return f"{store.label} ({store.root})"
    try:
        spelled = manifest.path.relative_to(manifest.root).as_posix()
    except ValueError:
        spelled = str(manifest.path)
    return f"repo ({spelled})"


def home_question(manifest: Manifest, section: str = "home") -> Question:
    """``home:location`` resolved against ``manifest`` (ADR-020 D4): where its
    configuration lives now. A step, not a key: the config levels answer it
    (ADR-014 D1), so it writes none."""
    store = manifest.store
    return Question(
        id="home:location",
        section=section,
        key=None,
        kind="choice",
        prompt="Where does this project's invariant configuration live?",
        choices=HOMES,
        placeholders=(),
        default="store" if store is not None else "repo",
        provenance=store.label if store is not None else "default",
        current=None,
        set_at_target=False,
        allowed=(),
    )


# -- routing (D4) ----------------------------------------------------------------


def _refusal_reason(key: str, level: str) -> str:
    """Why ``level`` may not hold ``key``, as the questionnaire says it."""
    if level == "user":
        top = key.split(".")[0]
        held = top if top in PROJECT_SPECIFIC else key
        return f"the user level may not hold {held}"
    # The store's two levels hold every key, so the only other level that
    # refuses one is a store project's repo level, its pointer.
    return "the pointer holds only " + ", ".join(POINTER_KEYS[:-1]) + f" and {POINTER_KEYS[-1]}"


def route(key: str, target: str, *, store_project: bool) -> tuple[str, str | None]:
    """The level an answer over ``key`` aimed at ``target`` is written at, and
    the note saying so when that is not ``target`` (D4, ruling 3).

    The nearest level that may hold the key, searching towards the project's
    own level first (up the order `user`, `store`, `store-repo`, `repo`) and
    then away from it, so a project-specific answer from the user level lands
    with the project and a policy answer from the pointer lands in the
    store's block for this repository.
    """
    allowed = allowed_levels(key, store_project=store_project)
    if target in allowed:
        return target, None
    at = LEVELS.index(target)
    for level in [*LEVELS[at + 1 :], *reversed(LEVELS[:at])]:
        if level in allowed:
            return level, f"{key} goes to {level}: {_refusal_reason(key, target)}"
    # The repo level holds every key in an in-repo project, and the store's
    # two levels every key in a store project, so the search always ends.
    raise ManifestError(f"no level of this project may hold {key}")  # pragma: no cover


# -- the shape of a command (D6, ruling 13) -----------------------------------------


def _template_fields(template: str) -> list[str]:
    seen: list[str] = []
    for _literal, name, _spec, _conv in string.Formatter().parse(template):
        if name is not None and name not in seen:
            seen.append(name)
    return seen


def command_problem(manifest: Manifest, name: str, value: Any) -> str | None:
    """What is wrong with ``value`` as the command ``name``, or ``None``.

    Shape only, never run (ruling 8): one non-empty line, every placeholder
    the engine substitutes for this command that it needs present, and no
    placeholder that nothing substitutes (the engine, ``vars`` or
    ``discover``). Unset is not malformed. The questionnaire refuses at entry
    on it, and `doctor`'s `command shape` row warns on it, so a typed and a
    hand-written command are judged by one rule (ruling 13).
    """
    if value is None:
        return None
    if not isinstance(value, str):
        return "is not text"
    if not value.strip():
        return "is empty"
    if "\n" in value or "\r" in value:
        return "is more than one line"
    try:
        fields = _template_fields(value)
    except ValueError:
        return "has an unbalanced brace: write a literal one as {{ or }}"
    required = COMMAND_PLACEHOLDERS.get(name, ())
    for placeholder in required:
        if placeholder not in fields:
            return f"lacks {{{placeholder}}}, which the engine substitutes for {name}"
    supplied = {
        *ENGINE_PLACEHOLDERS,
        *required,
        *(manifest.get("vars") or {}),
        *(manifest.get("discover") or {}),
    }
    for placeholder in fields:
        if placeholder not in supplied:
            return (
                f"names {{{placeholder}}}, which nothing substitutes for {name}: "
                f"not the engine, vars or discover"
            )
    return None


def command_problems(manifest: Manifest) -> list[tuple[str, str]]:
    """Every configured command of every declared ecosystem that is misshapen,
    as ``(key, problem)``: what `doctor`'s `command shape` row names."""
    found = []
    for eco in manifest.declared_ecosystems:
        for name in COMMAND_NAMES:
            key = manifest.command_key(name, eco)
            problem = command_problem(manifest, name, manifest.get(key))
            if problem is not None:
                found.append((key, problem))
    return found


# -- an answer, read and judged (D6) -------------------------------------------------


class Refused(ManifestError):
    """An answer refused at entry; its message is the reason."""


_YES = ("yes", "y", "true")
_NO = ("no", "n", "false")


def parse_answer(question: Question, text: str) -> Any:
    """``text``, as typed, read as the value ``question``'s kind takes.

    A list is comma-separated; a percent is a number, a count a whole one; a
    bool is yes or no; empty or ``none`` is no value for a text, path or
    command. Refused, naming
    the text, when it cannot be read as the kind.
    """
    text = text.strip()
    kind = question.kind
    if kind == "list":
        return [part.strip() for part in text.split(",") if part.strip()]
    if kind in ("percent", "count"):
        try:
            value = yaml.safe_load(text)
        except yaml.YAMLError:
            value = None
        if kind == "count" and not (isinstance(value, int) and not isinstance(value, bool)):
            raise Refused(f"{text!r} is not a whole number")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise Refused(f"{text!r} is not a number")
        return value
    if kind == "bool":
        if text.lower() in _YES:
            return True
        if text.lower() in _NO:
            return False
        raise Refused(f"{text!r} is not yes or no")
    if kind in ("text", "path", "command") and (not text or text.lower() == "none"):
        return None
    return text


def check(question: Question, value: Any, draft: Draft, level: str) -> str | None:
    """Why ``value`` is refused as the answer to ``question`` at ``level``, or
    ``None`` (D6, ruling 8).

    A choice is checked against its choices and a path against the rule a
    path key has, so the refusal names the options; a command against its
    shape. Then the answer is placed in ``draft`` and the configuration it
    produces is resolved through `Manifest.validate`, the same code a
    hand-written value meets at load; its refusal is the reason.
    """
    if question.kind == "bool" and not isinstance(value, bool):
        # Nothing at load reads a bool key's shape, so it is judged here.
        return f"{value!r} is not yes or no"
    choices = question.choices
    if choices is not None:
        for entry in value if isinstance(value, list) else [value]:
            if entry not in choices:
                return f"{entry!r} is not one of " + ", ".join(str(c) for c in choices)
    if question.kind == "path" and value is not None:
        spelled = project_relative(value) if isinstance(value, str) and value else None
        if not spelled or Path(value).is_absolute():
            return f"{value!r} is not a path inside the project: no '..', not absolute"
    if question.kind == "command":
        problem = command_problem(draft.manifest(), question.key.rsplit(".", 1)[1], value)
        if problem is not None:
            return problem
    try:
        draft.placed(str(question.key), value, level).manifest()
    except ManifestError as exc:
        return str(exc)
    return None


# -- a draft of the levels, every answer placed --------------------------------------


def _set(mapping: dict[str, Any], dotted: str, value: Any) -> None:
    *parents, leaf = dotted.split(".")
    node = mapping
    for part in parents:
        child = node.get(part)
        if not isinstance(child, dict):
            child = {}
            node[part] = child
        node = child
    node[leaf] = value


class Draft:
    """The config levels of a project with answers placed at their levels.

    Built from a resolved `Manifest`'s levels as read (`Manifest.levels`),
    lowest first; the user level is present even when it sets nothing, so an
    answer can be placed there. `manifest` resolves the draft through
    `Manifest.from_raw`, validation included.
    """

    def __init__(self, base: Manifest, user_label: str | None = None) -> None:
        self.base = base
        levels = [
            [_level_of(base, label) or label, label, copy.deepcopy(raw)]
            for label, raw in base.levels
        ]
        if not any(target == "user" for target, _label, _raw in levels):
            label = user_label or load_user_config().label
            levels.insert(0, ["user", label, {}])
        store = base.store
        if store is not None and not any(t == "store-repo" for t, _l, _r in levels):
            # A store lists a repository whose block sets nothing; the block
            # is still a level an answer can be placed at.
            at = next(i for i, (t, _l, _r) in enumerate(levels) if t == "store") + 1
            levels.insert(at, ["store-repo", store.repo_label, {}])
        self._levels = levels
        #: The levels as read, before any answer: what `restored` puts back.
        self._original = copy.deepcopy(levels)

    def _copy(self) -> Draft:
        other = object.__new__(Draft)
        other.base = self.base
        other._levels = [[t, label, copy.deepcopy(raw)] for t, label, raw in self._levels]
        other._original = self._original
        return other

    def _index(self, level: str) -> int:
        for index, (target, _label, _raw) in enumerate(self._levels):
            if target == level:
                return index
        raise ManifestError(
            f"the level {level!r} is not one this project has; it has "
            + ", ".join(t for t, _l, _r in self._levels)
        )

    def raw(self, level: str) -> dict[str, Any]:
        """What ``level`` itself sets, as the draft holds it."""
        return self._levels[self._index(level)][2]

    def placed(self, key: str, value: Any, level: str) -> Draft:
        """A draft with ``key`` set to ``value`` at ``level``."""
        other = self._copy()
        _set(other._levels[other._index(level)][2], key, value)
        return other

    def restored(self, key: str, level: str) -> Draft:
        """A draft where ``level`` holds ``key`` as it was read, before any
        answer was placed there: the half of moving an answer (D3.3) that
        takes it off its old level."""
        other = self._copy()
        index = other._index(level)
        raw = without(other._levels[index][2], key)
        original = _dig(self._original[index][2], key)
        if original is not _UNSET:
            _set(raw, key, copy.deepcopy(original))
        other._levels[index][2] = raw
        return other

    def moved(self, key: str, value: Any, old: str, new: str) -> Draft:
        """A draft with the answer ``key: value`` moved from the level
        ``old`` to ``new`` (D3.3), resolved and validated as a load would;
        refused as :class:`Refused`, naming the manifest's reason."""
        draft = self.restored(key, old).placed(key, value, new)
        try:
            draft.manifest()
        except ManifestError as exc:
            raise Refused(str(exc)) from exc
        return draft

    def below(self, key: str, level: str) -> Draft:
        """A draft where ``key`` resolves from the levels below ``level``:
        removed at ``level`` and every level above it."""
        other = self._copy()
        for index in range(other._index(level), len(other._levels)):
            other._levels[index][2] = without(other._levels[index][2], key)
        return other

    def manifest(self) -> Manifest:
        """The draft resolved and validated, as a load would."""
        *lower, (_target, label, top) = self._levels
        return Manifest.from_raw(
            top,
            root=self.base.root,
            path=self.base.path,
            below=[(lbl, raw) for _t, lbl, raw in lower if raw or _t != "user"],
            store=self.base.store,
            label=label,
            located=self.base.located,
        )


# -- the write plan (D5) -------------------------------------------------------------


@dataclass(frozen=True)
class Answer:
    """An answer as given: its key, its value, the level it goes to (after
    routing), and the default it was shown with."""

    key: str
    value: Any
    level: str
    default: Any = None


@dataclass(frozen=True)
class LevelWrite:
    """What one level gains and loses."""

    level: str
    sets: dict[str, Any]
    removes: tuple[str, ...] = ()


@dataclass(frozen=True)
class WritePlan:
    """The writes by level, lowest first, and what the questionnaire says
    about them."""

    writes: tuple[LevelWrite, ...]
    notes: tuple[str, ...] = ()

    def at(self, level: str) -> LevelWrite:
        for write in self.writes:
            if write.level == level:
                return write
        return LevelWrite(level=level, sets={})


def plan(base: Manifest, answers: Sequence[Answer]) -> WritePlan:
    """The writes ``answers`` make over ``base`` (D5, ruling 4, 12). Pure.

    An answer equal to the default it was shown with writes nothing. One
    equal to what the levels below its level resolve removes the key from
    its level when that level sets it, and says so; otherwise it writes
    nothing either. Any other answer is written at its level.
    """
    draft = Draft(base)
    for answer in answers:
        draft = draft.placed(answer.key, answer.value, answer.level)
    original = Draft(base)
    sets: dict[str, dict[str, Any]] = {}
    removes: dict[str, list[str]] = {}
    notes: list[str] = []
    for answer in answers:
        if answer.value == answer.default:
            continue
        try:
            beneath = draft.below(answer.key, answer.level).manifest()
            inherited = beneath.get(answer.key, _UNSET)
            source = beneath.source_of(answer.key)
        except ManifestError:
            inherited, source = _UNSET, ""
        if answer.value == inherited:
            if _dig(original.raw(answer.level), answer.key) is not _UNSET:
                removes.setdefault(answer.level, []).append(answer.key)
                notes.append(
                    f"{answer.key}: {shown(answer.value)} is what the levels below "
                    f"{answer.level} resolve, so it is removed from {answer.level} "
                    f"and flows from {source} again"
                )
            continue
        _set(sets.setdefault(answer.level, {}), answer.key, answer.value)
    writes = tuple(
        LevelWrite(level=level, sets=sets.get(level, {}), removes=tuple(removes.get(level, ())))
        for level in LEVELS
        if level in sets or level in removes
    )
    return WritePlan(writes=writes, notes=tuple(notes))


# -- the review of where each answer goes (D3.3) ------------------------------------


@dataclass(frozen=True)
class Placed:
    """One row of the review: an answer the plan writes, and its level.
    ``removed`` is ruling 12's: the key is taken out of that level."""

    key: str
    value: Any
    level: str
    removed: bool = False


def placed(base: Manifest, answers: Sequence[Answer]) -> tuple[list[Placed], WritePlan]:
    """The review's rows, in the order answered, and the plan they come
    from (D3.3): every answer `plan` writes or removes, with its level. An
    accepted default writes nothing at any level, so it is not a row. Pure."""
    written = plan(base, answers)
    latest: dict[str, Answer] = {}
    for answer in answers:
        latest[answer.key] = answer
    rows = []
    for answer in latest.values():
        write = written.at(answer.level)
        if answer.key in write.removes:
            rows.append(Placed(answer.key, answer.value, answer.level, removed=True))
        elif _dig(write.sets, answer.key) is not _UNSET:
            rows.append(Placed(answer.key, answer.value, answer.level))
    return rows, written


# -- the store step: one placement (D3) ------------------------------------------------

#: The store step's question, answered by a path (D1, D8).
STORE_LOCATION = "store:location"


def store_location_problem(value: Any, root: Path | None) -> str | None:
    """Why ``value`` is refused as ``store:location`` in a project whose
    store is at ``root`` (``None``: it has none), or ``None``. One store per
    project (D3): the answer may only name the store the project has."""
    if root is None:
        return (
            "this project has no store: its configuration and records are in its "
            "repository; 'invariant store migrate --to store' moves them into one"
        )
    if not isinstance(value, str) or not value.strip():
        return f"{value!r} is not a path"
    if Path(value).expanduser().resolve() != Path(root).resolve():
        return (
            f"this project's store is {root}, and a project has one store; "
            f"'invariant store migrate' moves a project to another"
        )
    return None


# -- scripted input and the questions as data (D8) -----------------------------------


#: What the docs location offer calls the current location (ADR-016 D4.1):
#: ``docs:location: reuse`` answers it as written (D8).
REUSE = "reuse"

#: The kinds whose scripted value is the text given, never read as YAML: a
#: command's ``{selector}`` would read as a flow mapping.
_TEXT_KINDS = ("command", "path")

#: Why a question over no key is not scripted, by id.
_UNSCRIPTED = {
    "home:location": (
        "is answered by 'invariant init --home', and an existing project's home "
        "moves with 'invariant store migrate'"
    ),
}

#: The step questions a flag may answer, by id; each is read by the step
#: that asks it (`step_answer`), never written as a key.
SCRIPTED_STEPS = (STORE_LOCATION,)

_ANSWERS_KEYS = ("level", "answers")


@dataclass(frozen=True)
class Scripted:
    """An answer a flag gave: its value, the flag that gave it as the
    refusal names it, and the level it was given for, when it has its own."""

    value: Any
    flag: str
    level: str | None = None


def parse_set(text: str) -> tuple[str, str]:
    """``--set <id>=<value>`` split at its first ``=``; refused without one."""
    qid, sep, value = text.partition("=")
    if not sep or not qid.strip():
        raise Refused(f"--set {text}: give it as <id>=<value>")
    return qid.strip(), value


def read_answers(path: Path) -> tuple[str | None, dict[str, Any]]:
    """The ``--answers`` file: its ``level``, if any, and its ``answers``,
    each an id to a value or to ``{value, level}`` (D8)."""
    path = Path(path)
    where = f"the answers file {path}"
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise Refused(f"{where} cannot be read: {exc}") from exc
    except yaml.YAMLError as exc:
        raise Refused(f"{where} is not valid YAML: {exc}") from exc
    if raw is None:
        raw = {}
    if not isinstance(raw, Mapping):
        raise Refused(f"{where} must contain a mapping of level and answers")
    for key in raw:
        if key not in _ANSWERS_KEYS:
            raise Refused(f"{where} has {key!r}, which is not one of level, answers")
    level = raw.get("level")
    if level is not None and level not in LEVELS:
        raise Refused(f"{where}: level {level!r} is not one of {', '.join(LEVELS)}")
    answers = raw.get("answers") or {}
    if not isinstance(answers, Mapping):
        raise Refused(f"{where}: answers must be a mapping of question id to answer")
    return level, {str(k): v for k, v in answers.items()}


def _per_answer(raw: Any) -> tuple[Any, str | None]:
    """``(value, level)``: ``{value, level}`` unpacked, else ``raw``."""
    if isinstance(raw, Mapping) and "value" in raw and set(raw) <= {"value", "level"}:
        return raw["value"], raw.get("level")
    return raw, None


def _set_value(question: Question, text: str) -> Any:
    if question.kind in _TEXT_KINDS:
        stripped = text.strip()
        return None if not stripped or stripped.lower() == "none" else stripped
    try:
        return yaml.safe_load(text) if text.strip() else None
    except yaml.YAMLError:
        return text


def scripted(
    questions: Sequence[Question],
    sets: Sequence[str] = (),
    answers: Mapping[str, Any] | None = None,
    source: str = "--answers",
) -> dict[str, Scripted]:
    """Scripted answers by the key each writes (D8): ``answers`` from the
    file named ``source``, then each ``--set`` over them for the same id.

    An id is a question id among ``questions``; one they do not hold is
    refused naming the nearest, and one over no key (a step's own) saying
    why it is not scripted. A per-answer level must be one of ``LEVELS``;
    whether the project has it is judged where the answer is applied.
    """
    by_id = {q.id: q for q in questions}
    found: dict[str, Scripted] = {}

    def question_for(qid: str, flag: str) -> Question:
        if qid in _UNSCRIPTED:
            raise Refused(f"{flag}: {qid} {_UNSCRIPTED[qid]}")
        question = by_id.get(qid)
        if question is None or question.key is None:
            near = difflib.get_close_matches(
                qid, [i for i, q in by_id.items() if q.key is not None], n=1
            )
            hint = f"; the nearest is {near[0]}" if near else ""
            raise Refused(f"{flag}: the questionnaire has no question {qid!r}{hint}")
        return question

    for qid, raw in (answers or {}).items():
        if qid in SCRIPTED_STEPS:
            continue
        flag = f"{source} {qid}"
        question = question_for(qid, flag)
        value, level = _per_answer(raw)
        if level is not None and level not in LEVELS:
            raise Refused(f"{flag}: level {level!r} is not one of {', '.join(LEVELS)}")
        found[str(question.key)] = Scripted(value, flag, level)
    for text in sets:
        qid, value_text = parse_set(text)
        if qid in SCRIPTED_STEPS:
            continue
        question = question_for(qid, f"--set {text}")
        value = _set_value(question, value_text)
        found[str(question.key)] = Scripted(value, f"--set {qid}")
    for qid in SCRIPTED_STEPS:
        step = step_answer(qid, sets, answers, source)
        if step is not None:
            found[qid] = step
    return found


def step_answer(
    qid: str,
    sets: Sequence[str] = (),
    answers: Mapping[str, Any] | None = None,
    source: str = "--answers",
) -> Scripted | None:
    """The scripted answer to the step question ``qid`` (one of
    ``SCRIPTED_STEPS``), ``--set`` over the answers file, or ``None``: a path,
    the text given."""
    found = None
    if qid in (answers or {}):
        value, _level = _per_answer((answers or {})[qid])
        found = Scripted(value, f"{source} {qid}")
    for text in sets:
        given, value_text = parse_set(text)
        if given == qid:
            found = Scripted(value_text.strip(), f"--set {qid}")
    return found


def reused(question: Question, value: Any) -> Any:
    """``reuse`` answered to ``docs:location`` is its current value (D8)."""
    if question.id == "docs:location" and value == REUSE:
        return question.default
    return value


def questions_document(
    catalogue: Catalogue,
    manifest: Manifest,
    target: str,
    sections: Sequence[str] | None = None,
    prefill: Mapping[str, tuple[Any, str]] | None = None,
) -> dict[str, Any]:
    """What ``--questions`` prints (D8): the level question, then per
    section its questions with their id, key, kind, prompt, choices,
    default, provenance, current value, allowed levels and placeholders.
    ``sections`` default to every asked one, core then advanced; ``prefill``
    gives a key a default the configuration does not resolve (D10)."""
    prefill = prefill or {}
    if sections is None:
        chosen = [(tier, s.id) for tier, s in catalogue.ordered()]
    else:
        chosen = [
            ("core" if sid in catalogue.core else
             "advanced" if sid in catalogue.advanced else "unlisted", sid)
            for sid in sections
        ]
    listed = []
    for tier, sid in chosen:
        rows = []
        for question in resolve(catalogue, manifest, target, [sid]):
            row = question.to_dict()
            if question.key in prefill:
                row["default"], row["provenance"] = prefill[question.key]
            rows.append(row)
        listed.append(
            {"id": sid, "title": catalogue.sections[sid].title, "tier": tier, "questions": rows}
        )
    return {
        "level": {
            "choices": list(targets(manifest)),
            "default": default_target(manifest),
            "value": target,
        },
        "sections": listed,
    }


def render_questions(document: Mapping[str, Any]) -> str:
    """The ``--questions`` document as text."""
    level = document["level"]
    lines = [
        (
            f"level: {level['value']} (default {level['default']}; "
            f"one of {', '.join(level['choices'])})"
        )
    ]
    for section in document["sections"]:
        lines.append("")
        lines.append(f"{section['id']} ({section['tier']}): {section['title']}")
        for q in section["questions"]:
            lines.append(f"  {q['id']}  [{q['kind']}]  {q['prompt']}")
            lines.append(f"      default {shown(q['default'])}, from {q['provenance']}")
            if q["key"] is not None and q["key"] != q["id"]:
                lines.append(f"      key {q['key']}")
            if q["choices"] is not None:
                lines.append("      choices: " + ", ".join(str(c) for c in q["choices"]))
            if q["set_at_target"]:
                lines.append(f"      set at {level['value']}: {shown(q['current'])}")
            if q["allowed"]:
                lines.append("      levels: " + ", ".join(q["allowed"]))
            if q["placeholders"]:
                lines.append(
                    "      needs: " + ", ".join(f"{{{p}}}" for p in q["placeholders"])
                )
    return "\n".join(lines)


# -- the non-interactive report (D9) -------------------------------------------


def core_report(catalogue: Catalogue, manifest: Manifest) -> list[Question]:
    """Each core question's resolved value and provenance, as a non-interactive
    `init` lists them: every keyed question of the core sections, with each
    ecosystem's commands narrowed to ``REPORTED_COMMANDS``."""
    rows = []
    for question in resolve(catalogue, manifest, sections=catalogue.core):
        if question.key is None:
            continue
        name = question.key.rsplit(".", 1)[1]
        if question.kind == "command" and name not in REPORTED_COMMANDS:
            continue
        rows.append(question)
    return rows


def render_report(rows: Sequence[Question], after: Sequence[str] = ()) -> str:
    """The text `init` prints after its report (D9). A row over no key, the
    ``home`` step's (ADR-020 D4), is named by its section; ``after`` are the
    lines between the rows and the closing one."""
    names = [q.key or q.section for q in rows]
    width = max((len(name) for name in names), default=0)
    values = [shown(q.default) for q in rows]
    value_width = max((len(v) for v in values), default=0)
    lines = ["configuration (core questions):"]
    lines += [
        f"  {name:<{width}}  {value:<{value_width}}  {q.provenance}"
        for name, q, value in zip(names, rows, values, strict=True)
    ]
    lines.extend(after)
    lines.append("run 'invariant configure' to change them")
    return "\n".join(lines)


def shown(value: Any) -> str:
    """``value`` as the report prints it: YAML's spelling, without quotes."""
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "[" + ", ".join(shown(v) for v in value) + "]"
    return str(value)
