"""Why a project's documents are not there, or are not the newest (ADR-045 I20).

A word for the program and one sentence for the reader. The sentence names no
file, command or id (guideline ``oracle.plain-words``); what a build printed is
kept beside it for the terminal (:attr:`~.kept.Failure.detail`).
"""

from __future__ import annotations

from typing import Literal

Why = Literal["unreadable", "no-documents", "no-tools", "unchanged", "failed", "too-long",
              "making"]

SENTENCES: dict[Why, str] = {
    "unreadable": "This project cannot be read on this Mac, so its documents cannot be found.",
    "no-documents": "This project has no documents to read here.",
    "no-tools": "The tools that make this project’s documents readable are not set up on "
                "this Mac.",
    "unchanged": "This task has not changed any document.",
    "failed": "The newest documents could not be made readable: there is a mistake in them.",
    "too-long": "The newest documents took too long to make readable, so it was stopped.",
    "making": "The newest documents are being made readable now.",
}

#: The same of a task's draft. The page that has landed is shown meanwhile.
DRAFT_SENTENCES: dict[Why, str] = {
    "unreadable": "The draft cannot be read on this Mac.",
    "no-documents": "The draft has no documents to read.",
    "no-tools": SENTENCES["no-tools"],
    "unchanged": SENTENCES["unchanged"],
    "failed": "The draft could not be made readable: there is a mistake in it.",
    "too-long": "The draft took too long to make readable, so it was stopped.",
    "making": "The draft is being made readable.",
}
