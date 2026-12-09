"""Open in Terminal on the oracle's side (ADR-042 D4, increment 5).

A window invariant launched runs in a detached tmux session (increment 4).
``invariant oracle attach`` and the page's "Open in Terminal…" open a Terminal
window attached to it; closing that window only detaches it. Which windows can
be attached is the scan's: a live host whose tty the ``WindowProbe`` names
carries ``attach``, the name it is attached by (ruling 4 keeps that to the
tmux sessions invariant named). This module decides, from the ``assess``
document alone:

* **The key** (:func:`action_key`, :func:`parse_key`, :func:`job_row`): the
  row's own key with ``|attach`` after it, which no scan row, chain action or
  overturn can have. Its job is keyed by the row, so it is one action on the
  row at a time and shows in the row's Recent.
* **The offer** (:func:`offer`): a row whose current window is alive and
  attachable.
* **The step** (:func:`derive`): from a fresh read, ``invariant oracle attach
  <host id>`` in the project's root, as a ``chainview.Derived``; else why not.
* **The command's lookup** (:func:`find`): the live window a session id or
  name, or a host id, names across every registered project: a
  :class:`Window`, the refusal that names a window it cannot attach, or
  ``None`` when nothing answers.

Pure: nothing here runs, writes or opens anything, asks tmux, imports
``hosts/`` or words what the panel says.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .chainview import CLI, Derived
from .scan import ROW_SESSION, row_key

#: What an attach's key carries after the row's key.
SUBJECT = "attach"

#: The step's action, as ``Derived`` names it.
ATTACH = "attach"


@dataclass(frozen=True)
class Window:
    """What ``oracle attach`` found: the name it attaches by, the host id, the
    project's name and how the window is named to a person
    (``patterns.rst#domain.value-object``). ``host`` and ``project`` are
    ``None`` for a session found by its name alone."""

    name: str
    host: str | None
    project: str | None
    label: str


def action_key(row: str) -> str:
    """The key Open in Terminal on the row keyed ``row`` goes by."""
    return f"{row}|{SUBJECT}"


def parse_key(key: str) -> str | None:
    """The row key an Open in Terminal key names; ``None`` for any other key."""
    row, sep, subject = key.rpartition("|")
    if not sep or subject != SUBJECT:
        return None
    project, bar, rest = row.partition("|")
    return row if bar and project and rest else None


def job_row(key: str) -> str:
    """What an attach's job is keyed by: its row."""
    return parse_key(key)  # type: ignore[return-value]


def _alive(host: Any) -> bool:
    return isinstance(host, Mapping) and host.get("alive") is True


def _current(row: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The row's current window, while the scan knows it alive."""
    host = next((h for h in row.get("hosts") or [] if isinstance(h, Mapping)
                 and h.get("current")), None)
    return host if _alive(host) else None


def _name(host: Mapping[str, Any]) -> str | None:
    name = host.get("attach")
    return name if isinstance(name, str) and name else None


def offer(row: Mapping[str, Any]) -> str | None:
    """The row's Open in Terminal key, where its current window is alive and attachable."""
    host = _current(row)
    return action_key(row_key(dict(row))) if host is not None and _name(host) else None


def _place(document: Mapping[str, Any], key: str) -> tuple[Mapping[str, Any],
                                                          Mapping[str, Any]] | None:
    """``(project entry, row)`` of the one row keyed ``key`` in ``document``."""
    found = [(project.get("project") or {}, row)
             for project in document.get("projects") or []
             for row in project.get("rows") or []
             if row_key(row) == key]
    return found[0] if len(found) == 1 else None


def derive(document: Mapping[str, Any], key: str) -> Derived | str:
    """The step ``key`` runs now, from a fresh ``document``; a refusal's reason otherwise."""
    row_of = parse_key(key)
    if row_of is None:
        return f"{key} is not an Open in Terminal"
    place = _place(document, row_of)
    if place is None:
        return "that row is not there any more; the page will catch up"
    entry, row = place
    host = _current(row)
    if host is None:
        return "its Claude window is not running any more; nothing is offered"
    name = _name(host)
    if name is None:
        return ("its Claude window is not in a tmux session invariant launched; only "
                "those open in Terminal")
    host_id = str(host.get("host_session_id") or "")
    project = str(entry.get("key") or row.get("project") or "")
    return Derived(ATTACH, host_id, project, str(entry.get("name") or project),
                   (CLI, "oracle", ATTACH, host_id), str(entry.get("root") or ""),
                   {"window": name, "host": host_id})


def _label(project: str, row: Mapping[str, Any], host_id: str | None) -> str:
    if row.get("kind") == ROW_SESSION:
        return f"session {row.get('name') or row.get('session_id')} in {project}"
    return f"window {host_id} in {project}"


def _host_for(row: Mapping[str, Any], target: str) -> Mapping[str, Any] | None:
    """The window ``target`` names in ``row``: the host with that id, else the
    current one; ``None`` unless the scan knows it alive."""
    hosts = [h for h in row.get("hosts") or [] if isinstance(h, Mapping)]
    named = next((h for h in hosts if h.get("host_session_id") == target), None)
    host = named or next((h for h in hosts if h.get("current")), None)
    return host if _alive(host) else None


def _answers(row: Mapping[str, Any], target: str) -> bool:
    if row.get("kind") == ROW_SESSION and target in (row.get("session_id"), row.get("name")):
        return True
    return any(isinstance(h, Mapping) and h.get("host_session_id") == target
               for h in row.get("hosts") or [])


def find(document: Mapping[str, Any], target: str) -> Window | str | None:
    """The window ``oracle attach <target>`` attaches, why it cannot, or ``None``.

    ``target`` is a session's id or name, or a window's host session id, in
    any project of ``document``. Two rows that answer are refused, naming
    each; a window that is not alive, or alive where no terminal can attach
    it, is refused, naming it and where it runs (ADR-042 ruling 4).
    """
    matches = [(str((project.get("project") or {}).get("name") or row.get("project") or ""),
                row)
               for project in document.get("projects") or []
               for row in project.get("rows") or []
               if target and _answers(row, target)]
    if not matches:
        return None
    if len(matches) > 1:
        named = ", ".join(_label(p, r, target) for p, r in matches)
        return (f"{target} names {len(matches)} windows: {named}; name one by its host "
                f"session id. Nothing was opened")
    project, row = matches[0]
    host = _host_for(row, target)
    if host is None:
        return f"{_label(project, row, target)} has no live Claude window. Nothing was opened"
    host_id = str(host.get("host_session_id") or "")
    label = _label(project, row, host_id)
    name = _name(host)
    if name is None:
        tty = host.get("tty")
        where = f"terminal {tty}" if isinstance(tty, str) and tty else (
            "no terminal invariant can see")
        return (f"{label} runs on {where}, not in a tmux session invariant launched; only "
                f"those can be attached (ADR-042 ruling 4). Nothing was opened")
    return Window(name=name, host=host_id, project=project, label=label)
