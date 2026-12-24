"""What the driver wrote, made into what is kept (ADR-045 I20).

A program of its own, ``python -m invariant.oracle.documents.making <raw>
<new folder> [<git log's list>]``, and not a call: reading sixteen megabytes of markup is work,
and markup made to be slow is possible, so it runs where the build itself runs,
at low priority and inside the same time limit, and never in the web agent.

The folder it makes is an :class:`~.kept.Edition`:

- ``book.json``: the project's title and its pages in reading order;
- ``pages/<n>.json``: a page without its blocks, ``pages/<n>.<part>.json``, and
  ``pages/<n>.marks.json``: the marks of every block and what is in it;
- ``needs.json``: sphinx-needs' own, made small;
- ``images/<fingerprint>.<type>``: the pictures some page shows;
- ``said.json``: the warnings, and what was left out over all pages.

It names no pattern: it is the one place the package's functions are called in
their order.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ...core.errors import InvariantError
from .addresses import PageLinks, Site
from .needs import heads, pages_of, small
from .pages import cut, whole_of, written
from .tree import read

#: The shape of what the driver writes, and of what is kept. An edition of
#: another shape is no edition: the documents are built again.
RAW = 1
KEPT = 2


class NotMade(InvariantError):
    """The driver's folder holds no whole build; the message says why, in the
    build's own words."""


def _load(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise NotMade(f"the build left no {path.name}: {type(exc).__name__}") from exc


def _write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(written(value), encoding="utf-8")


def _raw_pages(raw: Path, book: Mapping[str, Any]) -> dict[int, Mapping[str, Any]]:
    """Every page's name and address: a link may lead to any of them, so all
    are known before one is read. The bodies stay on disk."""
    found = {}
    for entry in book["pages"]:
        number = entry["file"]
        if isinstance(number, int):
            page = _load(raw / "pages" / f"{number}.json")
            found[number] = {"name": page["name"], "address": page["address"],
                             "source": page.get("source")}
    return found


def touched(history: Path) -> dict[str, float]:
    """When each file was last changed, from ``git log``'s own list, newest
    first: a time after a zero byte, then the files of that commit."""
    found: dict[str, float] = {}
    for commit in history.read_text(encoding="utf-8", errors="replace").split("\0")[1:]:
        when, *files = commit.splitlines()
        for name in filter(None, files):
            found.setdefault(name, float(when))
    return found


def make(raw: Path, out: Path, changed: Mapping[str, float] | None = None) -> dict[str, Any]:
    """Fill ``out`` from ``raw``; what ``said.json`` says of it. ``changed`` says
    when each file under the documents was last changed, where that is known."""
    said = _load(raw / "said.json")
    if said.get("format") != RAW:
        raise NotMade("the build was written by another version")
    if said.get("error"):
        raise NotMade(str(said["error"]))
    book = _load(raw / "book.json")
    needs = small(_load(raw / "needs.json")) if (raw / "needs.json").is_file() else None
    needs = needs or {"current_version": "", "versions": {"": {"needs": {}}}}
    known = heads(needs)
    images = out / "images"
    images.mkdir(parents=True)
    pages = _raw_pages(raw, book)
    site = Site(
        pages={page["address"]: page["name"] for page in pages.values()},
        needs=pages_of(needs), folder=raw / "images", called=str(book["images"]),
        keep=lambda name, data: (images / name).write_bytes(data) and None,
    )
    dropped: Counter[str] = Counter()
    unknown: Counter[str] = Counter()
    leaves: dict[int, dict[str, Any]] = {}
    for number, about in pages.items():
        page = _load(raw / "pages" / f"{number}.json")
        links = PageLinks(site, about["address"])
        body = read(page["body"], links)
        head, parts, marks = cut(page["name"], read(page["title"], links).tree.words(),
                          page["before"], page["after"], body, read(page["contents"], links),
                          known)
        _write(out / "pages" / f"{number}.json", head.to_plain())
        _write(out / "pages" / f"{number}.marks.json", [mark.to_plain() for mark in marks])
        for at, part in enumerate(parts):
            _write(out / "pages" / f"{number}.{at}.json", part.to_plain())
        leaves[number] = {"mark": whole_of(head.title, marks),
                          "changed": (changed or {}).get(about["source"] or ""),
                          "source": about["source"]}
        dropped.update(body.dropped)
        unknown.update(body.unknown)
    _write(out / "needs.json", needs)
    _write(out / "book.json", {
        "format": KEPT, "title": read(book["title"], PageLinks(site, "")).tree.words(),
        "front": book["front"],
        "pages": [{**entry, **leaves[entry["file"]]} for entry in book["pages"]
                  if entry["file"] in pages],
    })
    told = {"warnings": said["count"], "first": said["warnings"],
            "dropped": dict(dropped), "unknown": dict(unknown)}
    _write(out / "said.json", told)
    return told


def main(argv: list[str]) -> int:
    try:
        make(Path(argv[0]), Path(argv[1]), touched(Path(argv[2])) if argv[2:] else None)
    except NotMade as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
