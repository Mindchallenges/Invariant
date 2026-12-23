"""What the page commands say of the files they wrote (ADR-047 D4, D6, D7).

One wording for the three commands that change pages: how many files of each
kind, each file by name while they are few or ``--verbose`` asks, the longest
page, what could not be done, and what is owed next. It reads the change as
the mapping ``--json`` prints, so it imports no host code.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

#: How each kind of file is counted: one of it, and several.
KINDS = {
    "record": ("record", "records"),
    "page": ("page", "pages"),
    "index": ("index", "indexes"),
    "signpost": ("signpost", "signposts"),
    "ruleset": ("ruleset", "rulesets"),
}
#: Above this many files they are counted, not named.
FEW = 12


def written_lines(changes: Mapping[str, Any], *, verbose: bool = False) -> list[str]:
    """The lines a command prints of ``changes`` (``Changes.to_dict``)."""
    files = changes["written"]
    if not files:
        return [*changes["notes"]] or ["nothing to write"]
    counted = [
        f"{count} {KINDS[kind][count != 1]}"
        for kind in KINDS if (count := sum(file["kind"] == kind for file in files))
    ]
    said = " and ".join([", ".join(counted[:-1]), counted[-1]] if counted[1:] else counted)
    lines = [f"{'would write' if changes['dry_run'] else 'wrote'} {said}"]
    if verbose or len(files) <= FEW:
        lines += [f"  {file['path']} ({file['lines']} lines)" for file in files]
    longest = changes["longest"]
    if longest is not None and sum(file["kind"] in ("page", "record") for file in files) > 1:
        lines.append(f"longest page: {longest['path']}, {longest['lines']} lines")
    lines += [f"note: {note}" for note in changes["notes"]]
    lines.append("next: " + ", then ".join(f"'{command}'" for command in changes["owed"]))
    return lines
