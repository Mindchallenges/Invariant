"""The reviews' read (ADR-040 increment 3, D8; ADR-043 increment 3, D5 to D7).

Every verdict an agent records is shown to the user after the landing
(ADR-040 ruling 7): the oracle page's Reviews screen names the landings worth
a look and counts the rest, read from the landed pipelines' evidence. This
module is that read and nothing else:

* **The port** (:class:`Reviews`): what the page reads through, the landings
  for every state read and one landing's verdicts when its screen is opened.
  ``oracle/web`` depends on it alone; the CLI composes the implementation and
  hands it the page, as it hands the chain's reader.
* **The implementation** (:class:`ReviewReader`): each registered project's
  state root, read through an ``InertStore``. A landing is a session whose
  history reached ``merged``; its verdicts are every pipeline's of the
  session, the completed ones first; its commit is what ``session merge``
  stamped (``evidence["landed"]``), else a store project's ``landing.repo``.
  Only a session file written inside the project's ``oracle.reviews.days`` is
  opened, each parsed once per change, and a project's state root and window
  are found with each read (DEC_ADR_050_D3).
* **One verdict** (:func:`verdict_view`): as the landing's screen shows it.
* **Why a landing is worth a look** (ADR-043 D6, increment 3): its standing
  verdicts, the last on each rule (an earlier one is ``superseded``); a
  standing fail; the user's ruling it landed under, read from the session's
  and its pipelines' own records (:func:`passes_of`); and an overturn whose
  follow-up, found in the project's queue by the title
  ``core/verdicts.followup_title`` gave it, has not landed. Each landing
  carries them as ``why``, and whether its commit was kept as ``no_commit``
  (ADR-043 D7, against :data:`COMMIT_KEPT_SINCE`).
* **Each rule's title** (ADR-043 D8's last point, brought forward to
  increment 3 by the user's ruling of 2026-12-11): read from the project's
  ruleset with its state root (:func:`rule_titles`), and carried with each
  verdict ``verdicts`` reads as ``title``, the rule's id where the ruleset no
  longer holds the rule. A named ruleset that does not load is the project's
  failed read, as its queue's is: the read's ``errors`` say it (``part``
  ``ruleset``), so the id never shows with nothing to say why. The panel
  opens no ruleset.
* **What the app says beside it** (ADR-045 I26B): whether a verdict was sent back
  and its follow-up has not landed (``followed``, ``None`` where the project's line
  cannot be read), which house rules did not pass and which were passed by a ruling,
  by title (:func:`header`), whether the project keeps a backlog, where a follow-up
  is filed (``backlog``), and the shortest window beside the longest (``fewest``).

A pipeline record outlives ``session teardown`` in every records mode: it is
runtime state under the state root, which no ``records.*`` location moves, and
teardown removes the worktree, the branch and the registry entry only
(DEC_ADR_040_I3). Nothing here writes, imports ``hosts/`` or words what the
panel says.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from ..core import kept, onelook
from ..core.errors import InvariantError
from ..core.queue import DONE, Queue, read_queue
from ..core.verdicts import OVERTURNED_KEY, evidence_lines, followup_title
from ..domains.pipeline import LANDINGS_KEY
from . import projectreads

if TYPE_CHECKING:
    from ..core.manifest import Manifest

#: Seconds in a day, the window's unit.
DAY = 86_400.0
#: The window when a project's manifest cannot say (``oracle.reviews.days``).
DEFAULT_DAYS = 14
#: The session transition a landing is: its history reaching it.
LANDED = "merged"
#: The evidence key ``session merge`` stamps the landed commit under.
LANDED_KEY = "landed"
#: The verdict statuses a card counts, in the order its line names them.
STATUSES = ("pass", "fail", "na")

#: The day ``session merge`` began stamping the landed commit
#: (DEC_ADR_040_I3): a landing before it kept none (ADR-043 D7). The panel
#: words it from the read's ``kept_since``.
COMMIT_KEPT_SINCE = "2026-12-08"
#: A landing with no kept commit: landed before that day, or on or after it.
NO_COMMIT_BEFORE = "before"
NO_COMMIT_AFTER = "after"

#: Why a landing is worth a look (ADR-043 D6), in the order its card names them.
OVERTURNED = "overturned"
FAIL = "fail"
RULING = "ruling"
#: The user's rulings a landing may land under, in the order its note names them.
EXCEPTION = "exception"
GRANT = "grant"
OVERRIDE = "override"
RULINGS = (EXCEPTION, GRANT, OVERRIDE)
#: The part of a project's read an error names, where it is not the whole
#: read: its ruleset, whose rules' titles could not be read.
RULESET = "ruleset"
#: Its queue, where a follow-up is found: its landings are read all the same.
QUEUE = "queue"
#: A finding the user's path exception set aside (``core/findings``), and a
#: grant a landing relied on (``core/rules.GrantOutcome.record``), as the
#: landing record keeps them.
EXCEPTED = "excepted"
SPENT = "spent"


class Reviews(Protocol):
    """The read-only port the page reads landings through (an
    ``enterprise.repository`` over the landed pipelines' evidence)."""

    def read(self, document: Mapping[str, Any]) -> dict[str, Any]:
        """Every landing of ``document``'s projects inside its window, newest
        first, without its verdicts: ``{now, days, fewest, landings, errors}``.
        ``fewest`` is ``None`` where no project could be read."""

    def verdicts(self, document: Mapping[str, Any], landing: str) -> list[dict[str, Any]] | None:
        """One landing's verdicts, each a :func:`verdict_view` with its rule's
        ``title`` and ``followed``; ``None`` when it is not a landing inside its
        project's window."""


class OnceALook:
    """``Reviews`` that reads the landings once for each document it is given, the same one
    (DEC_ADR_050_I1): a read of the machine asks for them, and so does the screen made with
    it. A Proxy (``patterns.rst#gof.proxy``). It keeps the last alone, and no read that failed."""

    def __init__(self, reviews: Reviews) -> None:
        self._reviews = reviews
        self._last: tuple[Mapping[str, Any], dict[str, Any]] | None = None

    def read(self, document: Mapping[str, Any]) -> dict[str, Any]:
        last = self._last
        if last is None or last[0] is not document:
            last = self._last = (document, self._reviews.read(document))
        return last[1]

    def verdicts(self, document: Mapping[str, Any], landing: str) -> list[dict[str, Any]] | None:
        return self._reviews.verdicts(document, landing)


@dataclass(frozen=True)
class ProjectSettings:
    """Where a project's state lives, how far back its reviews reach, its
    queue, where an overturn's follow-up is found (``None``: none here), each
    rule's title by its id, from the project's ruleset, why that ruleset
    did not load (``None``: it loaded, or the project names none), and whether
    the project keeps a backlog."""

    state_root: Path
    days: int
    queue: Path | None = None
    titles: Mapping[str, str] = field(default_factory=dict)
    ruleset_error: str | None = None
    backlog: bool = True

    def title_of(self, rule: str) -> str | None:
        """What a rule the user passed goes by: the project's title for its house
        rule, else the engine's for a checkpoint; ``None`` for one neither has."""
        return self.titles.get(rule) or _checkpoints().get(rule)


@cache
def _checkpoints() -> Mapping[str, str]:
    """What each of the engine's own checks is called."""
    from ..core.rules import all_rules

    return {spec.id: spec.title for spec in all_rules()}


def project_settings(root: str, load: Callable[..., Any] | None = None) -> ProjectSettings:
    """The project at ``root``: its state root, its ``oracle.reviews.days``,
    its queue's path, ``None`` where the queue cannot be found here, and its
    rules' titles (:func:`rule_titles`, by ``load``), none with why where its ruleset does
    not load."""
    from ..core import guidelines

    manifest = projectreads.settings_of(root)
    try:
        queue: Path | None = projectreads.queue_of(root)
    except InvariantError:
        queue = None
    try:
        titles, error = rule_titles(manifest, load), None
    except guidelines.RulesetError as exc:
        titles, error = {}, str(exc)
    return ProjectSettings(manifest.state_root,
                           int(manifest.get("oracle.reviews.days") or DEFAULT_DAYS), queue,
                           titles, error, manifest.get("items.backend") != "none")


def _ruleset_place(manifest: Manifest) -> tuple[Path, Path] | None:
    """The project's ruleset and the tree it is read in: its store's where
    ``records.guidelines`` is ``store``, else the project's own; ``None``
    where ``guidelines.ruleset`` names none."""
    from ..core.rules import guidelines_in_store

    configured = manifest.get("guidelines.ruleset")
    if not configured:
        return None
    tree = Path(manifest.store.root) if guidelines_in_store(manifest) else Path(manifest.root)
    return tree / configured, tree


def rule_titles(manifest: Manifest, load: Callable[..., Any] | None = None) -> dict[str, str]:
    """Each rule's title by its id, active or paused, from the project's
    ruleset as ``core/guidelines.load`` validates it against the engine's rule
    ids. Empty where the project names no ruleset: it then has no judgement
    rule, and a verdict recorded before goes by its id, as a retired rule's
    does. A named ruleset that cannot be read or does not validate raises
    ``RulesetError``. ``load`` stands in for that one, as ``keptrules`` does."""
    from ..core import guidelines
    from ..core.rules import all_rules

    place = _ruleset_place(manifest)
    if place is None:
        return {}
    path, tree = place
    ruleset = (load or guidelines.load)(
        path, registered=[spec.id for spec in all_rules()], root=tree)
    return {rule.id: rule.title for rule in (*ruleset.rules, *ruleset.paused)}


def landing_id(project: str, session: str) -> str:
    """The id a landing's card, its screen and its verdict read go by."""
    return f"{project}|{session}"


def _listed(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def verdict_view(verdict: Mapping[str, Any]) -> dict[str, Any]:
    """One verdict as the landing's screen shows it: the rule, its status, the
    evidence lines (``core/verdicts.evidence_lines``: citations and tests),
    ``na``, the condition one that does not apply met, apart from them so the
    panel can word it (ADR-043 increment 4), the note, what was read, the
    host's stamp of the agent and model that judged it, and ``by``: ``user``
    for the user's overturn (ADR-040 increment 4), else ``None``."""
    return {
        "rule": verdict.get("rule"),
        "status": verdict.get("status"),
        "evidence": evidence_lines({**verdict, "na_condition": None}),
        "na": _text(verdict.get("na_condition")),
        "note": verdict.get("note"),
        "read": [str(item) for item in _listed(verdict.get("read"))],
        "agent": _text(verdict.get("agent")),
        "model": _text(verdict.get("model")),
        "by": "user" if verdict.get(OVERTURNED_KEY) is not None else None,
    }


def landed(session: Mapping[str, Any]) -> bool:
    """Whether the session's history reached ``merged``."""
    return any(isinstance(row, Mapping) and row.get("to") == LANDED
               for row in _listed(session.get("history")))


def _runs(record: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    """A pipeline record's pipelines, the completed first, the current last."""
    if not isinstance(record, Mapping):
        return []
    runs = [run for run in _listed(record.get("completed")) if isinstance(run, Mapping)]
    if isinstance(record.get("current"), Mapping):
        runs.append(record["current"])
    return runs


def _evidence(run: Mapping[str, Any]) -> Mapping[str, Any]:
    evidence = run.get("evidence")
    return evidence if isinstance(evidence, Mapping) else {}


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _mappings(value: Any) -> list[Mapping[str, Any]]:
    return [item for item in _listed(value) if isinstance(item, Mapping)]


def _forced(entry: Mapping[str, Any]) -> bool:
    """A forced advance's record: it passed a gate that blocked, or a
    structural one (``domains/pipeline``, ``domains/session``)."""
    return bool(_listed(entry.get("gates"))) or bool(entry.get("structural"))


def passes_of(session: Mapping[str, Any], runs: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The user's rulings the landing went through, each kind once in :data:`RULINGS`
    order, read from the session's and its pipelines' own records (ADR-043 D6), with
    the ids of the ``rules`` it was given for and how many it let through (``n``):

    * an *exception*: the findings a landing record (``guidelines_landings``)
      kept as ``excepted``, counted by their places;
    * a *grant* (``invariant override <rule>``): those a landing record kept
      as ``spent``, and those the session spent (``one_shot``);
    * an *override*: a forced advance, which only the user makes, in a
      pipeline's or the session's ``overrides``, or a landing record
      ``forced``, counted by the gates it passed. It is given for no rule.
    """
    found: dict[str, tuple[dict[str, None], set[Any]]] = {}

    def add(kind: str, rule: Any, place: Any) -> None:
        rules, places = found.setdefault(kind, ({}, set()))
        if isinstance(rule, str):
            rules[rule] = None
        places.add(place)

    for run in runs:
        for landing in _mappings(_evidence(run).get(LANDINGS_KEY)):
            for grant in _mappings(landing.get("grants")):
                if grant.get("outcome") == SPENT:
                    add(GRANT, grant.get("guideline"), grant.get("guideline"))
            for gate in _mappings(landing.get("gates")):
                for finding in _mappings(gate.get("findings")):
                    if finding.get("status") == EXCEPTED:
                        add(EXCEPTION, finding.get("rule"), _place(finding))
        for entry in _mappings(run.get("overrides")):
            for gate in _gates(entry):
                add(OVERRIDE, None, gate)
    for entry in _mappings(session.get("overrides")):
        if entry.get("one_shot"):
            add(GRANT, entry.get("rule"), entry.get("rule"))
            continue
        for gate in _gates(entry):
            add(OVERRIDE, None, gate)
    # A landing record that says no more than that it was forced.
    if OVERRIDE not in found and any(
            landing.get("forced") for run in runs
            for landing in _mappings(_evidence(run).get(LANDINGS_KEY))):
        add(OVERRIDE, None, LANDED)
    return [{"ruling": kind, "rules": list(found[kind][0]), "n": len(found[kind][1])}
            for kind in RULINGS if kind in found]


def _gates(entry: Mapping[str, Any]) -> list[str]:
    """What a forced advance went past: its gates, else the step itself."""
    if not _forced(entry):
        return []
    return ([str(gate) for gate in _listed(entry.get("gates"))]
            or [f"{entry.get('from')} {entry.get('to')}"])


def _place(finding: Mapping[str, Any]) -> str:
    """The file a finding is in."""
    return next((str(cited.get("path")) for cited in _mappings(finding.get("citations"))), "")


def _kept_since() -> float:
    """The local midnight :data:`COMMIT_KEPT_SINCE` begins at."""
    return datetime.fromisoformat(COMMIT_KEPT_SINCE).timestamp()


def _standing(verdicts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each verdict marked ``superseded`` where a later one on its rule was
    recorded: the standing verdict is the last on each rule (ADR-043 D6)."""
    latest = {v.get("rule"): n for n, v in enumerate(verdicts)}
    return [{**v, "superseded": latest[v.get("rule")] != n} for n, v in enumerate(verdicts)]


def landing_of(project: str, session: Mapping[str, Any],
               record: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The landing ``session`` made, with its pipeline ``record``; ``None``
    when it never merged.

    The commit is the one ``session merge`` stamped on a pipeline, else a
    store project's ``landing.repo``, else ``None`` (a landing made before the
    stamp). Its time is the stamp's, else the last pipeline's ``finished``,
    else the session's heartbeat. Each verdict says whether a later one on its
    rule superseded it, ``passes`` are :func:`passes_of`, and ``no_commit``
    says, for a landing with none, whether it landed before
    :data:`COMMIT_KEPT_SINCE` or not. ``name`` is the session's, ``None`` for
    one with none, and ``task`` the last pipeline's that names one: what the
    panel titles a landing by, never its id.
    """
    sid = _text(session.get("id"))
    if sid is None or not landed(session):
        return None
    runs = _runs(record)
    stamps = [_evidence(run).get(LANDED_KEY) for run in runs]
    stamp = next((s for s in reversed(stamps) if isinstance(s, Mapping)), {})
    store_landing = session.get("landing") if isinstance(session.get("landing"), Mapping) else {}
    finished = [f for f in (_number(run.get("finished")) for run in runs) if f is not None]
    at = (_number(stamp.get("at")) or (finished[-1] if finished else None)
          or _number(session.get("heartbeat")) or 0.0)
    verdicts = [verdict_view(v) for run in runs
                for v in _listed(_evidence(run).get("verdicts")) if isinstance(v, Mapping)]
    commit = _text(stamp.get("commit")) or _text(store_landing.get("repo"))
    tasks = [task for task in (_text(run.get("task")) for run in runs) if task]
    return {
        "id": landing_id(project, sid),
        "session": sid,
        "name": _text(session.get("name")),
        "task": tasks[-1] if tasks else None,
        "commit": commit,
        "at": at,
        "no_commit": None if commit else (NO_COMMIT_BEFORE if at < _kept_since()
                                          else NO_COMMIT_AFTER),
        "passes": passes_of(session, runs),
        "verdicts": _standing(verdicts),
    }


def header(landing: Mapping[str, Any], overturned: int = 0,
           title_of: Callable[[str], str | None] = lambda rule: None) -> dict[str, Any]:
    """A landing without its verdicts: its standing verdicts' count by status
    over the rules judged (``total``), and ``why`` it is worth a look, in the
    order its card names them (ADR-043 D6): ``overturned`` follow-ups not yet
    landed, standing ``fail`` s, the user's ``ruling``. Empty: all clear. A fail
    has the titles of its ``rules``, and a ruling its ``passes`` (:func:`passes_of`)
    with theirs, ``None`` for a rule ``title_of`` does not know."""
    counts = {status: 0 for status in STATUSES}
    standing = [v for v in landing["verdicts"] if not v.get("superseded")]
    for verdict in standing:
        if verdict.get("status") in counts:
            counts[verdict["status"]] += 1
    counts["total"] = len(standing)
    why: list[dict[str, Any]] = []
    if overturned:
        why.append({"kind": OVERTURNED, "n": overturned})
    if counts[FAIL]:
        why.append({"kind": FAIL, "n": counts[FAIL], "rules": [
            title_of(str(v.get("rule"))) for v in standing if v.get("status") == FAIL]})
    if landing.get("passes"):
        why.append({"kind": RULING, "rulings": [one["ruling"] for one in landing["passes"]],
                    "passes": [{**one, "rules": [title_of(rule) for rule in one["rules"]]}
                               for one in landing["passes"]]})
    return {**{k: v for k, v in landing.items() if k not in ("verdicts", "passes")},
            "counts": counts, "why": why}


def follow_ups(queue: Queue) -> list[str]:
    """The briefs of the queue's entries not yet done: where an overturn's
    follow-up that has not landed is found (ADR-043 D6)."""
    return [entry.brief for entry in queue.entries if entry.state != DONE and entry.brief]


def followed_up(landing: Mapping[str, Any], briefs: list[str]) -> set[str]:
    """Those of ``landing``'s rules with a follow-up among ``briefs``: an entry whose
    brief begins with the title the overturn gave it
    (``core/verdicts.followup_title``, the function that wrote it)."""
    rules = {v.get("rule") for v in landing["verdicts"] if isinstance(v.get("rule"), str)}
    return {rule for rule in rules if any(brief.startswith(
        followup_title(rule, landing.get("commit"), landing["session"]) + ":")
        for brief in briefs)}


def _read_json(path: Path) -> Any:
    """One record, read whole through an ``InertStore`` over its directory:
    the seam a test counts reads through. A record that is not JSON raises
    ``StateError``."""
    from ..core.store import InertStore

    return InertStore(path.parent).read(path.name)


def _written(of: kept.Stamp | None) -> float | None:
    """When a file was last written, by its stamp."""
    return None if of is None else of[3] / 1e9


@dataclass
class ReviewReader:
    """The :class:`Reviews` port over each registered project's state root.

    ``settings`` finds a project's state root and window from its root (the
    manifest's, by default); a test replaces it. Reads only: the state root
    is opened through an ``InertStore`` and nothing is written anywhere.
    """

    clock: Callable[[], float] = time.time
    settings: Callable[[str], ProjectSettings] = project_settings
    #: Each landing by its session's record, and the stamps of the two records it was read from.
    _parsed: dict[str, tuple[tuple[kept.Stamp | None, ...], dict[str, Any] | None]] = field(
        default_factory=dict, repr=False)

    def read(self, document: Mapping[str, Any]) -> dict[str, Any]:
        """A part of the look it is made in: no older than that (DEC_ADR_050_D3)."""
        with onelook.same_look():
            return self._read(document)

    def _read(self, document: Mapping[str, Any]) -> dict[str, Any]:
        now = self.clock()
        landings: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []
        windows: list[int] = []
        for key, name, root in _projects(document):
            try:
                settings = self.settings(root)
                found = list(self._landings(key, settings, now))
            except (InvariantError, OSError, ValueError) as exc:
                errors.append({"project": name, "project_key": key, "error": str(exc)})
                continue
            windows.append(settings.days)
            if found and settings.ruleset_error:
                errors.append({"project": name, "project_key": key, "part": RULESET,
                               "error": settings.ruleset_error})
            try:
                briefs = self._follow_ups(settings.queue) if found else []
            except (InvariantError, OSError, ValueError) as exc:
                errors.append({"project": name, "project_key": key, "part": QUEUE,
                               "error": str(exc)})
                briefs = []
            landings += [{**header(landing, len(followed_up(landing, briefs)), settings.title_of),
                          "project": name, "project_key": key, "backlog": settings.backlog}
                         for landing in found]
        landings.sort(key=lambda landing: -landing["at"])
        for path in [path for path in self._parsed if not Path(path).exists()]:
            self._parsed.pop(path, None)
        return {"now": now, "days": max(windows, default=DEFAULT_DAYS),
                "fewest": min(windows, default=None),
                "kept_since": COMMIT_KEPT_SINCE, "landings": landings, "errors": errors}

    def _follow_ups(self, path: Path | None) -> list[str]:
        """The open entries' briefs of the queue at ``path``; none without a queue."""
        return follow_ups(read_queue(path)) if path is not None and path.exists() else []

    def verdicts(self, document: Mapping[str, Any], landing: str) -> list[dict[str, Any]] | None:
        key, sep, sid = landing.rpartition("|")
        if not sep or not sid or "/" in sid or sid.startswith("."):
            return None
        now = self.clock()
        for project, _name, root in _projects(document):
            if project != key:
                continue
            settings = self.settings(root)
            found = self._landing(key, settings.state_root / "sessions" / f"{sid}.json",
                                  _since(settings, now))
            if found is None:
                return None
            try:
                back = followed_up(found, self._follow_ups(settings.queue))
            except (InvariantError, OSError, ValueError):
                back = None
            return [{**v, "title": settings.titles.get(v.get("rule")) or v.get("rule"),
                     "followed": v.get("rule") in back if back is not None else None}
                    for v in found["verdicts"]]
        return None

    def _landings(self, key: str, settings: ProjectSettings,
                  now: float) -> Iterator[dict[str, Any]]:
        sessions = settings.state_root / "sessions"
        if not sessions.is_dir():
            return
        since = _since(settings, now)
        for path in sorted(sessions.glob("*.json")):
            found = self._landing(key, path, since)
            if found is not None:
                yield found

    def _landing(self, key: str, path: Path, since: float) -> dict[str, Any] | None:
        """The landing the session file at ``path`` records, inside the window."""
        # Stamped before it is read: what is written meanwhile is read the next time.
        session_stamp = kept.stamp(path)
        written = _written(session_stamp)
        if session_stamp is None or written is None or written < since:
            return None
        record = path.parent.parent / "pipelines" / path.name
        stamp = (session_stamp, kept.stamp(record))
        cached = self._parsed.get(str(path))
        if cached is not None and cached[0] == stamp:
            found = cached[1]
        else:
            session = _read_json(path)
            pipelines = _read_json(record) if stamp[1] is not None else None
            found = landing_of(key, session, pipelines) if isinstance(session, Mapping) else None
            if all(one is None or kept.settled(one, time.time()) for one in stamp):
                self._parsed[str(path)] = (stamp, found)
            else:
                self._parsed.pop(str(path), None)
        return found if found is not None and found["at"] >= since else None


def _since(settings: ProjectSettings, now: float) -> float:
    return now - settings.days * DAY


def _projects(document: Mapping[str, Any]) -> Iterator[tuple[str, str, str]]:
    """``(key, name, root)`` of every project ``document`` read."""
    for project in document.get("projects") or []:
        entry = project.get("project") if isinstance(project, Mapping) else None
        if not isinstance(entry, Mapping):
            continue
        key, root = entry.get("key"), entry.get("root")
        if key and root:
            yield str(key), str(entry.get("name") or key), str(root)
