"""The needs of a build: what is kept of ``needs.json``, and what a page says of
one (ADR-045 D11, I20).

What is kept is still sphinx-needs' own file, so ``core/needs`` reads it as it
reads any (:func:`~invariant.core.needs.load_needs_json`), and a view asked of
the needs is asked of that. It is made small: a need's text is on its page, and
what is empty, what points back and when it was built say nothing new. Of this
repository's 6 MB one in six stays.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...core.needs import parse_needs_json

#: What is kept of every need beside its links and the project's own fields.
_OWN = ("id", "type", "type_name", "title", "status", "docname", "doctype", "section_name")
#: Code as an author marks it in a title, which sphinx-needs hands on as it was
#: typed. Whoever reads the title, in a page, a view or what was found, sees the word.
_STROKES = re.compile(r"``?([^`]+)``?")
#: The longest text of one field.
MAX_FIELD = 5000


@dataclass(frozen=True)
class NeedHead:
    """What a page says of a need above its text."""

    id: str
    #: The word the project calls such a need by, "Decision", and its type.
    word: str
    type: str
    title: str
    status: str | None
    #: The project's own fields that say something, by name.
    fields: Mapping[str, str]
    #: The needs it leads to, by the link's name.
    links: Mapping[str, tuple[str, ...]]

    def words(self) -> str:
        """All a reader sees of it, for what is searched and compared."""
        said = [self.word, self.title, self.id, self.status or ""]
        said += [f"{name} {value}" for name, value in self.fields.items()]
        said += [f"{name} {' '.join(ids)}" for name, ids in self.links.items()]
        return " ".join(" ".join(said).split())

    def to_plain(self) -> dict[str, Any]:
        return {"id": self.id, "word": self.word, "type": self.type, "title": self.title,
                "status": self.status, "fields": dict(self.fields),
                "links": {name: list(ids) for name, ids in self.links.items()}}

    @classmethod
    def from_plain(cls, raw: Mapping[str, Any]) -> NeedHead:
        return cls(raw["id"], raw["word"], raw["type"], raw["title"], raw["status"],
                   raw["fields"], {name: tuple(ids) for name, ids in raw["links"].items()})


def _version(raw: Mapping[str, Any]) -> Mapping[str, Any]:
    """The one version a build writes. ``parse_needs_json`` has read it."""
    versions = raw["versions"]
    return versions.get(raw.get("current_version")) or list(versions.values())[-1]


def _own_fields(version: Mapping[str, Any]) -> tuple[str, ...]:
    """The fields the project declared, as sphinx-needs says since it writes a
    schema; before that none is told from its own, and none is kept."""
    properties = (version.get("needs_schema") or {}).get("properties") or {}
    return tuple(name for name, about in properties.items()
                 if isinstance(about, Mapping) and about.get("field_type") == "extra")


def small(raw: Mapping[str, Any]) -> dict[str, Any]:
    """``needs.json`` with what is said once and nothing else."""
    read = parse_needs_json(raw)
    version = _version(raw)
    own = _own_fields(version)
    needs = {}
    for need in read.needs:
        body = version["needs"].get(need.id)
        if not isinstance(body, Mapping) or need.external:
            continue
        kept = {name: body[name] for name in _OWN if isinstance(body.get(name), str)}
        if "title" in kept:
            kept["title"] = _STROKES.sub(r"\1", kept["title"])
        if need.lineno is not None:
            kept["lineno"] = need.lineno
        kept |= {name: str(body[name])[:MAX_FIELD] for name in own
                 if isinstance(body.get(name), (str, int, float)) and str(body[name]).strip()}
        needs[need.id] = {**kept, "id": need.id,
                          **{name: list(ids) for name, ids in need.links.items()}}
    properties = {**{name: {"field_type": "links"} for name in read.link_options},
                  **{name: {"field_type": "extra"} for name in own}}
    return {"current_version": "", "versions": {"": {
        "needs_schema": {"properties": properties}, "needs": needs}}}


def heads(kept: Mapping[str, Any]) -> dict[str, NeedHead]:
    """What a page says of each need, from what :func:`small` left."""
    version = _version(kept)
    own = _own_fields(version)
    found = {}
    for need in parse_needs_json(kept).needs:
        body = version["needs"][need.id]
        found[need.id] = NeedHead(
            need.id, body.get("type_name") or need.type, need.type, body.get("title") or need.id,
            need.status, {name: body[name] for name in own if name in body}, need.links)
    return found


@dataclass(frozen=True)
class DescribedNeed:
    """A need as ``core/needviews`` asks for one: ``core/needs.Need`` with its
    title and the section it is described in."""

    id: str
    type: str
    docname: str
    lineno: int | None
    links: Mapping[str, tuple[str, ...]]
    title: str
    section: str
    #: What another project describes is not kept, so none is.
    external: bool = False


def described(kept: Mapping[str, Any]) -> tuple[DescribedNeed, ...]:
    """Every need, in the order of the file, from what :func:`small` left."""
    bodies = _version(kept)["needs"]
    return tuple(DescribedNeed(need.id, need.type, need.docname, need.lineno, need.links,
                               bodies[need.id].get("title") or need.id,
                               bodies[need.id].get("section_name") or "")
                 for need in parse_needs_json(kept).needs)


def pages_of(kept: Mapping[str, Any]) -> dict[str, str]:
    """Each need, and the page it is described on."""
    return {need.id: need.docname for need in parse_needs_json(kept).needs}
