"""The Recent reviews feed's read (ADR-040 increment 3, D8).

Every verdict an agent records is shown to the user after the landing
(ADR-040 ruling 7): one card per landing on the oracle page, read from the
landed pipelines' evidence. This module is that read and nothing else:

* **The port** (:class:`Reviews`): what the page reads through, the landings
  for every state read and one landing's verdicts when its card is opened.
  ``oracle/web`` depends on it alone; the CLI composes the implementation and
  hands it the page, as it hands the chain's reader.
* **The implementation** (:class:`ReviewReader`): each registered project's
  state root, read through an ``InertStore``. A landing is a session whose
  history reached ``merged``; its verdicts are every pipeline's of the
  session, the completed ones first; its commit is what ``session merge``
  stamped (``evidence["landed"]``), else a store project's ``landing.repo``.
  Only a session file written inside the project's ``oracle.reviews.days`` is
  opened, each parsed once per change, and a project's state root and window
  are found again once a minute.
* **One verdict** (:func:`verdict_view`): as an inset shows it, the one
  wording ``oracle/signing``'s verdict card shares.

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
from pathlib import Path
from typing import Any, Protocol

from ..core.errors import InvariantError

#: Seconds in a day, the window's unit.
DAY = 86_400.0
#: The window when a project's manifest cannot say (``oracle.reviews.days``).
DEFAULT_DAYS = 14
#: A project's state root and window are found again after this many seconds:
#: finding them reads the manifest and asks git, too much for every read.
PROJECT_SECONDS = 60.0
#: The session transition a landing is: its history reaching it.
LANDED = "merged"
#: The evidence key ``session merge`` stamps the landed commit under.
LANDED_KEY = "landed"
#: The verdict statuses a card counts, in the order its line names them.
STATUSES = ("pass", "fail", "na")


class Reviews(Protocol):
    """The read-only port the page reads landings through (an
    ``enterprise.repository`` over the landed pipelines' evidence)."""

    def read(self, document: Mapping[str, Any]) -> dict[str, Any]:
        """Every landing of ``document``'s projects inside its window, newest
        first, without its verdicts: ``{now, days, landings, errors}``."""

    def verdicts(self, document: Mapping[str, Any], landing: str) -> list[dict[str, Any]] | None:
        """One landing's verdicts, each a :func:`verdict_view`; ``None`` when
        it is not a landing inside its project's window."""


@dataclass(frozen=True)
class ProjectSettings:
    """Where a project's state lives, and how far back its feed reaches."""

    state_root: Path
    days: int


def project_settings(root: str) -> ProjectSettings:
    """The project at ``root``: its state root and its ``oracle.reviews.days``."""
    from ..core.manifest import Manifest

    manifest = Manifest.locate(Path(root))
    return ProjectSettings(manifest.state_root,
                           int(manifest.get("oracle.reviews.days") or DEFAULT_DAYS))


def landing_id(project: str, session: str) -> str:
    """The id a landing's card and its verdict read go by."""
    return f"{project}|{session}"


def _listed(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _cited(citation: Any) -> str | None:
    """A citation as one evidence line: ``path first-last``."""
    if not isinstance(citation, Mapping):
        return None
    lines = _listed(citation.get("lines")) or ["", ""]
    return f"{citation.get('path')} {lines[0]}-{lines[-1]}"


def verdict_view(verdict: Mapping[str, Any]) -> dict[str, Any]:
    """One verdict as its inset shows it: the rule, its status, the evidence
    lines (citations, tests, the N/A condition), the note, what was read, and
    the host's stamp of the agent and model that judged it."""
    evidence = [line for line in map(_cited, _listed(verdict.get("citations"))) if line]
    evidence += [f"test {t}" for t in _listed(verdict.get("tests"))]
    if verdict.get("na_condition"):
        evidence.append(f"n/a {verdict['na_condition']}")
    return {
        "rule": verdict.get("rule"),
        "status": verdict.get("status"),
        "evidence": evidence,
        "note": verdict.get("note"),
        "read": [str(item) for item in _listed(verdict.get("read"))],
        "agent": _text(verdict.get("agent")),
        "model": _text(verdict.get("model")),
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


def landing_of(project: str, session: Mapping[str, Any],
               record: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The landing ``session`` made, with its pipeline ``record``; ``None``
    when it never merged.

    The commit is the one ``session merge`` stamped on a pipeline, else a
    store project's ``landing.repo``, else ``None`` (a landing made before the
    stamp). Its time is the stamp's, else the last pipeline's ``finished``,
    else the session's heartbeat.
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
    return {
        "id": landing_id(project, sid),
        "session": sid,
        "name": _text(session.get("name")) or sid,
        "commit": _text(stamp.get("commit")) or _text(store_landing.get("repo")),
        "at": at,
        "verdicts": verdicts,
    }


def header(landing: Mapping[str, Any]) -> dict[str, Any]:
    """A landing without its verdicts, with their count by status."""
    counts = {status: 0 for status in STATUSES}
    for verdict in landing["verdicts"]:
        if verdict.get("status") in counts:
            counts[verdict["status"]] += 1
    counts["total"] = len(landing["verdicts"])
    return {**{k: v for k, v in landing.items() if k != "verdicts"}, "counts": counts}


def _read_json(path: Path) -> Any:
    """One record, read whole through an ``InertStore`` over its directory:
    the seam a test counts reads through. A record that is not JSON raises
    ``StateError``."""
    from ..core.store import InertStore

    return InertStore(path.parent).read(path.name)


def _mtime(path: Path) -> float | None:
    try:
        return path.stat().st_mtime
    except OSError:
        return None


@dataclass
class ReviewReader:
    """The :class:`Reviews` port over each registered project's state root.

    ``settings`` finds a project's state root and window from its root (the
    manifest's, by default); a test replaces it. Reads only: the state root
    is opened through an ``InertStore`` and nothing is written anywhere.
    """

    clock: Callable[[], float] = time.time
    settings: Callable[[str], ProjectSettings] = project_settings
    _found: dict[str, tuple[ProjectSettings, float]] = field(default_factory=dict, repr=False)
    _parsed: dict[str, tuple[tuple[float, float | None], dict[str, Any] | None]] = field(
        default_factory=dict, repr=False)

    def read(self, document: Mapping[str, Any]) -> dict[str, Any]:
        now = self.clock()
        landings: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []
        windows: list[int] = []
        for key, name, root in _projects(document):
            try:
                settings = self._settings(root, now)
                found = list(self._landings(key, settings, now))
            except (InvariantError, OSError, ValueError) as exc:
                errors.append({"project": name, "error": str(exc)})
                continue
            windows.append(settings.days)
            landings += [{**header(landing), "project": name, "project_key": key}
                         for landing in found]
        landings.sort(key=lambda landing: -landing["at"])
        return {"now": now, "days": max(windows, default=DEFAULT_DAYS),
                "landings": landings, "errors": errors}

    def verdicts(self, document: Mapping[str, Any], landing: str) -> list[dict[str, Any]] | None:
        key, sep, sid = landing.rpartition("|")
        if not sep or not sid or "/" in sid or sid.startswith("."):
            return None
        now = self.clock()
        for project, _name, root in _projects(document):
            if project != key:
                continue
            settings = self._settings(root, now)
            found = self._landing(key, settings.state_root / "sessions" / f"{sid}.json",
                                  _since(settings, now))
            return list(found["verdicts"]) if found is not None else None
        return None

    def _settings(self, root: str, now: float) -> ProjectSettings:
        found = self._found.get(root)
        if found is None or now - found[1] > PROJECT_SECONDS:
            found = (self.settings(root), now)
            self._found[root] = found
        return found[0]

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
        written = _mtime(path)
        if written is None or written < since:
            return None
        record = path.parent.parent / "pipelines" / path.name
        stamp = (written, _mtime(record))
        cached = self._parsed.get(str(path))
        if cached is not None and cached[0] == stamp:
            found = cached[1]
        else:
            session = _read_json(path)
            pipelines = _read_json(record) if stamp[1] is not None else None
            found = landing_of(key, session, pipelines) if isinstance(session, Mapping) else None
            self._parsed[str(path)] = (stamp, found)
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
