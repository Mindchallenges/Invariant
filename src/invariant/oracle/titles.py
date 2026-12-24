"""What a task goes by, for a line, a sheet and an action alike (ADR-045 I5, I7).

A task is named by words and never by an id. ``oracle/reads`` names a line's
tasks with it and ``oracle/chainview`` what an action is about, and neither may
import the other for it. Pure functions, so no pattern is named.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from ..core.plainwords import plain

TITLE_LETTERS = 80


def titled(entry: Mapping[str, Any], titles: Mapping[str, str]) -> str | None:
    """What a task goes by, never an id: its item's title, the item's it serves,
    its label or its first prompt's first sentence where those are plain words,
    else ``None``. A sheet names it as its line does (``chainview``)."""
    found = titles.get(entry["ref"]) or titles.get(entry.get("serves") or "")
    if found:
        return short(found)
    for said in (entry["ref"], sentence(entry.get("brief"))):
        if said and plain(said):
            return short(said)
    return None


def sentence(text: str | None) -> str:
    """A text's first sentence, without its full stop."""
    line = (text or "").strip().partition("\n")[0]
    found = re.match(r".*?[.!?](?=\s|$)", line)
    return (found.group(0) if found else line).removesuffix(".").strip()


def short(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= TITLE_LETTERS:
        return text
    cut = text[:TITLE_LETTERS - 1]
    if text[TITLE_LETTERS - 1] != " " and " " in cut:
        cut = cut[:cut.rindex(" ")]
    return cut.rstrip() + "…"
