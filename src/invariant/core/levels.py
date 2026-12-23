"""The levels of the documentation template (ADR-047 D1).

A level is a question its pages answer, the folder under ``paths.docs`` they
lie in, the need type their subject is written as and the kind of drawing
that fits (an Archviz view). The eight defaults are the template every
project shares (ruling 1); ``docs.levels`` replaces them whole, and what an
entry leaves out comes from the default level of its id.

Pure: nothing here reads a file. A level is a value object
(``domain.value-object``): two with the same fields are the same level.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

#: The setting that replaces the defaults.
SETTING = "docs.levels"
#: The page that leads from a folder to what is under it.
INDEX = "index"


@dataclass(frozen=True)
class Level:
    """One level: its ``id``, the ``folder`` its pages lie in, how it is
    ``title``-d, the ``question`` its pages answer, the need directive their
    subject is written as (``type``, ``None`` for the project's first element
    type), the ``drawing`` that fits, and whether a project must have it."""

    id: str
    folder: str
    title: str
    question: str = ""
    type: str | None = None
    drawing: str = ""
    required: bool = False


#: Ruling 1's eight, in the order an index lists them. Only the system level
#: is required (ruling 2).
DEFAULT_LEVELS: tuple[Level, ...] = (
    Level("system", "system", "System",
          "What is it, who uses it and what is around it?", "sys", "context", True),
    Level("subsystem", "subsystems", "Subsystems",
          "Which big parts is it made of, and who may call whom?", "sub", "container"),
    Level("component", "components", "Components",
          "What does this one part own, and what does it never do?", "comp", "component"),
    Level("domain", "domains", "Domains",
          "What does it keep track of, in which states, by which rules?", "dom", "state"),
    Level("function", "functions", "Functions",
          "What does it do, from start to end, across the parts?", "func", "flow"),
    Level("interface", "interfaces", "Interfaces",
          "Where does something outside meet it?", "iface", "interface"),
    Level("hardware", "hardware", "Hardware",
          "What does it run on, or talk to?", "hw", "hardware"),
    Level("deployment", "deployment", "Deployment",
          "Where does each part run, and how does it get there?", "node", "deployment"),
)

LEVEL_KEYS = ("id", "folder", "title", "question", "type", "drawing", "required")
_TEXT_KEYS = ("title", "question", "type", "drawing")
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def level_problems(raw: Any) -> list[str]:
    """Every reason ``raw`` (a ``docs.levels`` value) is refused, by name."""
    if not isinstance(raw, list):
        return [f"must be a list of levels, each with an id and a folder, got {raw!r}"]
    if not raw:
        return ["names no level; leave it out for the default levels"]
    problems: list[str] = []
    seen: dict[str, set[str]] = {"id": set(), "folder": set()}
    for entry in raw:
        if not isinstance(entry, Mapping):
            problems.append(f"entry {entry!r} must be a mapping of {', '.join(LEVEL_KEYS)}")
            continue
        problems.extend(_entry_problems(entry))
        for key, said in (("id", "{!r} is given twice"), ("folder", "folder {!r} is used twice")):
            value = entry.get(key)
            if not isinstance(value, str):
                continue
            if value in seen[key]:
                problems.append(said.format(value))
            seen[key].add(value)
    return problems


def _entry_problems(entry: Mapping[str, Any]) -> list[str]:
    where = f"entry {entry.get('id')!r}"
    problems = [
        f"{where}: {key} is not a key of a level; the keys are {', '.join(LEVEL_KEYS)}"
        for key in entry if key not in LEVEL_KEYS
    ]
    if not isinstance(entry.get("id"), str) or not _NAME.match(entry["id"]):
        problems.append(f"{where}: id must be one plain word")
    folder = entry.get("folder")
    if not isinstance(folder, str) or not _NAME.match(folder) or folder == INDEX:
        problems.append(f"{where}: folder must be one plain folder name, got {folder!r}")
    for key in _TEXT_KEYS:
        value = entry.get(key)
        if key in entry and not (isinstance(value, str) and value.strip() and "\n" not in value):
            problems.append(f"{where}: {key} must be one line of text, got {value!r}")
    if not isinstance(entry.get("required", False), bool):
        problems.append(f"{where}: required must be true or false, got {entry['required']!r}")
    return problems


def parse_levels(raw: Sequence[Mapping[str, Any]]) -> tuple[Level, ...]:
    """``raw`` as levels; :func:`level_problems` has already refused a bad one."""
    return tuple(_parsed(entry) for entry in raw)


def _parsed(entry: Mapping[str, Any]) -> Level:
    known = by_id(DEFAULT_LEVELS, str(entry["id"]))
    base = known or Level(str(entry["id"]), "", str(entry["id"]).replace("-", " ").capitalize())
    return Level(
        id=base.id,
        folder=str(entry["folder"]),
        title=str(entry.get("title", base.title)),
        question=str(entry.get("question", base.question)),
        type=entry.get("type", base.type),
        drawing=str(entry.get("drawing", base.drawing)),
        required=bool(entry.get("required", base.required)),
    )


def levels_of(manifest: Any) -> tuple[Level, ...]:
    """The project's levels: ``docs.levels`` when set, else the eight."""
    raw = manifest.get(SETTING)
    return DEFAULT_LEVELS if raw is None else parse_levels(raw)


def by_id(levels: Sequence[Level], level_id: str) -> Level | None:
    return next((level for level in levels if level.id == level_id), None)


def level_of(levels: Sequence[Level], rel: str) -> Level | None:
    """The level a page lies on, by the first folder of ``rel``, its path
    under ``paths.docs``; ``None`` for a page beside the level folders."""
    parts = PurePosixPath(rel).parts
    if len(parts) < 2:
        return None
    return next((level for level in levels if level.folder == parts[0]), None)
