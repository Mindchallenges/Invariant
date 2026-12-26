"""Starting a new Claude window in a registered project (IDEA_030, ADR-009 D16).

What ``invariant oracle start-session`` decides before it launches, kept apart
from the launch itself so the panel's confirm sheet (increment 2) can show the
same facts and the same name from the same functions:

* **the name**: the project and a label, slugged, with ``-2``, ``-3`` added
  until no live Claude window holds it (:func:`session_name`);
* **the facts the confirm shows**: how many Claude windows are open in the
  project and whether its main checkout has uncommitted changes
  (:func:`start_facts`). They inform; neither blocks a start;
* **the window, once it is there**: the row of a later scan whose live host
  was launched by the start's name (:func:`find_started`), which ends the
  panel's "Starting…" card;
* **what a project's windows are**: how many are open (:func:`open_windows`),
  and whether one chained job still has its own (:func:`job_window`,
  ADR-038 D18).

The page and the dashboard reach the command's own path through a
:class:`Starter` the CLI builds, so a start from the phone, from the TUI and
from a terminal are one code path. :meth:`Starter.again` is the one rule for
the button: prepare again from a fresh read, and start nothing if the name
moved since the confirm.

Everything here is pure but :func:`checkout_changes`, which asks git one
read-only question with optional locks off, so it never takes ``index.lock``
under a session working in that checkout (ADR-007 D16). The oracle imports
nothing from ``hosts/``: which names are in use and how a window is opened are
Claude Code's, and the CLI joins them.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core import git
from ..core.errors import InvariantError
from ..domains.session import handoff_name
from .scan import ROW_HOST, ROW_SESSION

#: The default label: the month, day, hour and minute the start was asked
#: for, in local time, so ``heap-1026-0930`` reads as "this morning's".
LABEL_FORMAT = "%m%d-%H%M"

#: The longest first message a start takes, in characters, for today's page, the app and
#: ``--prompt-file`` alike. The page's travels in a query string, so it is bounded well under a
#: request line's cap.
MAX_PROMPT = 4000

#: A job that starts a new Claude window: the kind beside ``run`` and
#: ``terminal`` that the page's actions and the panel's words key on.
START = "start"

#: A chained job's window, as :func:`job_window` answers (ADR-038 D18): it is
#: there; another window may still take the job up; its process is gone; and
#: what cannot be told, which nothing acts on.
WINDOW_OPEN = "open"
WINDOW_BESIDE = "beside"
WINDOW_GONE = "gone"
WINDOW_UNKNOWN = "unknown"


@dataclass(frozen=True)
class Starter:
    """How the page's start reaches ``invariant oracle start-session``'s own path.

    The CLI builds it (the oracle imports nothing from ``hosts/`` or the CLI):

    * ``prepare(project, label, prompt, scanned, model, effort)`` answers
      what the command would print with ``--dry-run --json`` for that
      selector, label, prompt, ``--model`` and ``--effort``, the facts read
      from ``scanned``, one project of the ``assess`` document (``{}`` when
      the read has none). ``model`` ``None`` takes the configured window
      model, and the answer's ``model`` says which one runs
      (DEC_ADR_030_D6); ``effort`` ``None`` takes the configured level, and
      the answer's ``effort`` says which (DEC_ADR_039_D4). It refuses, with
      an ``InvariantError``, whatever the command refuses: a project the
      index does not name, a label with no letter or digit, a prompt that
      reads as a flag, a model the forbidden list holds, a level the host
      does not know. Nothing is launched. The oracle never names a model or
      a level; it carries the person's text.
    * ``launch(prepared)`` opens the window ``prepare`` described, through
      the one launcher, and returns the lines the command prints; it raises
      ``InvariantError`` when the window did not open.
    """

    prepare: Callable[[str, str | None, str | None, dict[str, Any], str | None, str | None],
                      dict[str, Any]]
    launch: Callable[[dict[str, Any]], str]

    def prepare_in(self, document: dict[str, Any], key: str, label: str | None,
                   prompt: str | None, model: str | None = None,
                   effort: str | None = None) -> dict[str, Any]:
        """``prepare`` with the facts read from project ``key`` of ``document``."""
        return self.prepare(key, label, prompt, project_of(document, key), model, effort)

    def again(self, document: dict[str, Any], key: str, label: str, name: str,
              prompt: str | None, model: str | None = None, effort: str | None = None,
              ) -> tuple[dict[str, Any] | None, str | None]:
        """At the button: ``(prepared, None)`` if the confirm still holds, else ``(None, why)``.

        ``label``, ``name``, ``prompt``, ``model`` and ``effort`` are what the
        confirm showed, the label, the model and the level already resolved,
        so a default time label is not taken again, and the window runs on the
        model and at the level the confirm showed even if the configured ones
        moved since.
        The start is prepared once more from ``document``, a fresh read. A
        refusal the command makes, and a name another window took since the
        confirm, start nothing: a window is never started under a name the
        person did not see. ``why`` ends in "nothing ran".
        """
        try:
            prepared = self.prepare_in(document, key, label, prompt, model, effort)
        except InvariantError as exc:
            return None, f"{exc}; nothing ran"
        if (prepared["name"], prepared["prompt"]) != (name, prompt):
            return None, (f"the window would now be named {prepared['name']}, not {name}: "
                          f"another window took the name since the confirm; nothing ran. "
                          f"Open it again")
        return prepared, None


def project_of(document: dict[str, Any], key: str) -> dict[str, Any]:
    """Project ``key`` of an ``assess`` document; ``{}`` when the read has none."""
    return next((p for p in document.get("projects") or []
                 if (p.get("project") or {}).get("key") == key), {})


def choices(document: dict[str, Any]) -> list[tuple[str, str]]:
    """``(name, key)`` of each project of the read, in its order: what a picker offers.

    The read lists every registered project, so the picker offers exactly
    those; whatever is chosen is still resolved by the index in ``prepare``.
    """
    out = []
    for project in document.get("projects") or []:
        entry = project.get("project") or {}
        key = entry.get("key")
        if key:
            out.append((entry.get("name") or key, key))
    return out


def default_label(now: float) -> str:
    """The label a start gets when none is given: ``MMDD-HHMM``, local time."""
    return time.strftime(LABEL_FORMAT, time.localtime(now))


def session_name(project_name: str, label: str, taken: set[str]) -> str:
    """``<project>-<label>`` as a slug, suffixed until nothing in ``taken`` holds it.

    The slug is a session name's (``handoff_name`` with a given name only
    normalises it): lower case, runs of anything but letters and digits
    folded to one ``-``, so the name cannot start with ``-`` and cannot be
    read as a flag. A label with no letter or digit, and a project name with
    none, is refused rather than replaced. A clash adds ``-2``, then ``-3``,
    the user's settled choice over refusing a name in use.
    """
    base = f"{handoff_name('', name=project_name)}-{handoff_name('', name=label)}"
    name, suffix = base, 2
    while name in taken:
        name, suffix = f"{base}-{suffix}", suffix + 1
    return name


def open_windows(project: dict[str, Any], pass_over: Collection[str] = ()) -> int:
    """How many Claude windows the scan knows to be alive in one project.

    ``project`` is one entry of the ``assess`` document's ``projects``. A
    host counts once, whether it is a session's current host, an earlier one
    still running, or an orphan; a host whose liveness is unknown (``None``)
    does not count, because nothing says it is open. A host whose session id
    is in ``pass_over`` does not count either: the chain ledger's ``kept``
    windows, which one at a time passes over (ADR-031 D7).
    """
    alive = set()
    for row in project.get("rows") or []:
        if row.get("kind") not in (ROW_SESSION, ROW_HOST):
            continue
        for host in row.get("hosts") or []:
            if host.get("alive") is True and host.get("host_session_id") not in pass_over:
                alive.add(host.get("host_session_id"))
    return len(alive)


def is_started(host: Mapping[str, Any], start: Mapping[str, Any]) -> bool:
    """Whether ``host`` is the window ``start`` launched, by its name or its pid."""
    name, pid = start.get("name"), start.get("pid")
    if name and host.get("launched_name") == name:
        return True
    return pid is not None and host.get("pid") == pid


def job_window(project: Mapping[str, Any], session: str | None,
               start: Mapping[str, Any]) -> str:
    """Whether the job ``start`` began still has its window (ADR-038 D18).

    ``project`` is one entry of the ``assess`` document's ``projects``.
    ``session`` is the invariant session the job runs in, ``None`` for a start
    that never bound, which is judged over the window it launched alone. A
    session with no live row has ended, or was not read: unknown. No
    window but one that serves the job, or may take it up, counts.
    """
    rows = project.get("rows") or []
    if session is None:
        return _standing_of([h for _, h in _hosts(rows) if is_started(h, start)])
    row = next((r for r in rows if r.get("kind") == ROW_SESSION
                and r.get("session_id") == session), None)
    if row is None:
        return WINDOW_UNKNOWN
    hosts = row.get("hosts") or []
    serving = {h.get("host_session_id") for r, h in _hosts(rows)
               if r.get("kind") == ROW_SESSION and r is not row and h.get("current", True)}
    if any(_runs(h) and (h.get("current", True) or h.get("host_session_id") not in serving)
           for h in hosts):
        return WINDOW_OPEN
    if any(r.get("kind") == ROW_HOST and _runs(h)
           and (is_started(h, start) or _within(h.get("cwd"), row.get("worktree")))
           for r, h in _hosts(rows)):
        return WINDOW_BESIDE
    current = [h for h in hosts if h.get("current", True)]
    return _standing_of(current) if current else WINDOW_GONE


def _standing_of(hosts: list[Mapping[str, Any]]) -> str:
    """Open while one of ``hosts`` runs, gone once each is known not to."""
    if any(_runs(h) for h in hosts):
        return WINDOW_OPEN
    return WINDOW_GONE if hosts and all(h.get("alive") is False for h in hosts) \
        else WINDOW_UNKNOWN


def _hosts(rows) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    return [(row, host) for row in rows if row.get("kind") in (ROW_SESSION, ROW_HOST)
            for host in row.get("hosts") or []]


def _runs(host: Mapping[str, Any]) -> bool:
    """Whether a window runs ``host``: alive, or one of the pids that disagree is."""
    return host.get("alive") is True or any(
        c.get("alive") is True for c in host.get("pid_conflict") or [])


def _within(path: Any, folder: Any) -> bool:
    if not isinstance(path, str) or not isinstance(folder, str) or not path or not folder:
        return False
    return Path(os.path.realpath(path)).is_relative_to(os.path.realpath(folder))


def holding_window(project: Mapping[str, Any],
                   pass_over: Collection[str] = ()) -> dict[str, Any] | None:
    """The first open window :func:`open_windows` counts, by name: ``{"name",
    "session"}``, the session's it serves, else the name it was launched with,
    else ``None``. ``None`` with no such window (ADR-038 D21)."""
    for row, host in _hosts(project.get("rows") or []):
        if host.get("alive") is True and host.get("host_session_id") not in pass_over:
            session = row.get("session_id") if row.get("kind") == ROW_SESSION else None
            return {"name": (row.get("name") if session else None)
                    or host.get("launched_name"), "session": session}
    return None


def find_started(document: dict[str, Any], key: str, name: str | None) -> dict[str, Any] | None:
    """The row of project ``key`` whose live host was launched as ``name``; else ``None``.

    ``document`` is an ``assess`` document. The host is matched by the name
    Claude Code's per-process record carries (``launched_name``), and only a
    host known to be alive counts. The row is the orphan host a new window is
    at first, or the session that took it once Claude started one.
    """
    if not name:
        return None
    for project in document.get("projects") or []:
        if (project.get("project") or {}).get("key") != key:
            continue
        for row in project.get("rows") or []:
            if row.get("kind") not in (ROW_SESSION, ROW_HOST):
                continue
            if any(h.get("alive") is True and h.get("launched_name") == name
                   for h in row.get("hosts") or []):
                return row
    return None


def checkout_changes(root: Path | str) -> int | None:
    """How many paths are changed or untracked in ``root``; ``None`` if git cannot say.

    Read with ``GIT_OPTIONAL_LOCKS=0``: the main checkout may be where a
    person or a session is working, and a plain ``git status`` would refresh
    the index under them.
    """
    with git.without_optional_locks():
        return git.uncommitted_count(Path(root))


def start_facts(project: dict[str, Any], changes: int | None) -> dict[str, Any]:
    """What the confirm shows before a start: ``{open_windows, uncommitted, dirty}``.

    ``changes`` is :func:`checkout_changes`'s answer; ``dirty`` is ``None``
    when it is. Neither fact blocks a start: the new session isolates before
    it edits, and a second window in one project is the person's choice.
    """
    return {
        "open_windows": open_windows(project),
        "uncommitted": changes,
        "dirty": None if changes is None else changes > 0,
    }


def fact_lines(facts: dict[str, Any]) -> list[str]:
    """The two facts as the CLI prints them, one line each."""
    count = facts.get("open_windows") or 0
    if count == 0:
        windows = "no Claude window is open in this project"
    else:
        windows = f"{count} Claude window{'s' if count != 1 else ''} already open in this project"
    changes = facts.get("uncommitted")
    if changes is None:
        checkout = "invariant could not tell whether the main checkout has uncommitted changes"
    elif changes == 0:
        checkout = "the main checkout has no uncommitted changes"
    else:
        checkout = (
            f"the main checkout has {changes} uncommitted "
            f"change{'s' if changes != 1 else ''}"
        )
    return [windows, checkout]
