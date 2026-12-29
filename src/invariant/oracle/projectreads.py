"""What the readers of a look ask of a project's own files (DEC_ADR_050_D9).

The chain, the first screen and the landings all need the settings of a project, its backlog and where
its queue lies. Each asks here, and in one look (``core/onelook``) each is read once; the next look reads
them anew, so nothing is older than the look it is for. Nothing is written. What cannot be read raises,
and each reader says so in its own way.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ..core import git, onelook
from ..core.items import Item
from ..core.manifest import Manifest
from ..core.queue import item_standings, queue_path
from ..domains.workitem import WorkItemDomain


@dataclass(frozen=True)
class Backlog:
    """A project's work items, closed ones too, and each one's ``(standing, status)`` for a wait
    (ADR-027 ruling 22), by its id. A value (``patterns.rst#domain.value-object``)."""

    items: tuple[Item, ...]
    standings: Mapping[str, tuple[str, str]]


def settings_of(root: str) -> Manifest:
    """The project at ``root``, resolved over every config level."""
    return onelook.once(("settings", root), lambda: Manifest.locate(Path(root)))


def backlog_of(root: str) -> Backlog:
    return onelook.once(("backlog", root), lambda: _backlog(settings_of(root)))


def queue_of(root: str) -> Path:
    """Where the project's queue lies: a repository's in its main checkout, a store's in the store."""
    return onelook.once(("queue", root), lambda: queue_path(settings_of(root)))


def places_of(root: str) -> None:
    """Ask what only a program can say, where the project's records and its queue lie, ahead of who
    needs it (``onelook.ahead``). What cannot be told is asked again there, and said there."""
    git.common_dir(Path(root))
    queue_of(root)


def _backlog(manifest: Manifest) -> Backlog:
    domain = WorkItemDomain(manifest)
    items = tuple(domain.list())
    return Backlog(items, item_standings(items, domain.machine,
                                         manifest.get("oracle.chain.delivered_states")))
