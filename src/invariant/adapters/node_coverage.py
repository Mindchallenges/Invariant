"""Line coverage per file, read from Istanbul's JSON summary (ADR-045 D15, BUG_018).

``NodeAdapter.parse_coverage`` asks :func:`summary_coverage`. Vitest and Jest
both write their ``json-summary`` report with Istanbul's reporter, so one shape
serves both: an object whose ``total`` entry sums the run up and whose every
other key is a file, each entry holding ``lines``, ``functions``,
``statements`` and ``branches`` as ``{total, covered, skipped, pct}``. The text
table beside it is a layout for people and is not read (:need:`DEC_ADR_045_I2`).
A pure function from a tool's text to values, so no pattern is named.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from typing import Any

#: The entry that sums the run up; every other key is a file.
_TOTAL = "total"


def summary_coverage(text: str) -> dict[str, float]:
    """Each file's percentage of lines in every summary ``text`` holds.

    The report may stand among other lines, npm's banner or a tool's own
    output, so it is found by its shape. A path stays as the tool wrote it. A
    file named by two reports keeps its lower figure: the higher one is the
    one that can pass code nobody measured. Text holding no summary, or one
    cut short, measures nothing.
    """
    out: dict[str, float] = {}
    for summary in _summaries(text):
        for path, entry in summary.items():
            figure = None if path == _TOTAL else _line_figure(entry)
            if figure is not None:
                out[path] = min(figure, out.get(path, figure))
    return out


def _summaries(text: str) -> Iterator[Mapping[str, Any]]:
    """The JSON objects in ``text`` that are summaries, in order.

    An object that was read is stepped over whole, so nothing inside it is
    taken for a report of its own.
    """
    decoder = json.JSONDecoder()
    at = text.find("{")
    while at != -1:
        try:
            found, end = decoder.raw_decode(text, at)
        except (ValueError, RecursionError):
            end = at + 1
        else:
            if _is_summary(found):
                yield found
        at = text.find("{", end)


def _is_summary(found: Any) -> bool:
    """Whether a JSON object is a summary: its ``total`` counts lines."""
    total = found.get(_TOTAL) if isinstance(found, Mapping) else None
    return isinstance(total, Mapping) and isinstance(total.get("lines"), Mapping)


def _line_figure(entry: Any) -> float | None:
    """One file's percentage of lines, ``None`` where it has none to cover.

    Counted from ``covered`` and ``total`` and rounded down to two places, as
    Istanbul rounds. Its own ``pct`` is not read: it says 100 for a file with
    no lines, which is a figure for something nobody measured.
    """
    lines = entry.get("lines") if isinstance(entry, Mapping) else None
    if not isinstance(lines, Mapping):
        return None
    total, covered = lines.get("total"), lines.get("covered")
    if type(total) is not int or type(covered) is not int or not 0 <= covered <= total:
        return None
    return (10_000 * covered // total) / 100 if total else None
