"""What the library says in its own words (ADR-045 I21, I22, ruling 37).

The sentences of its screens, and how it says a number and a day. A reader
sees each as it stands, so none names a file, a command or an id (guideline
``oracle.plain-words``), and each uses the app's own words: a task goes on, a
conversation is what closes and opens.

Constants and pure functions; no pattern is named.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone

LIBRARY_ASKED = "No calls for you here. Read what you like; nothing changes if you do not."
PAGE_ASKED = "No calls for you here. Read it; nothing changes if you do not."
DRAFT_ASKED = ("This is a draft. No calls for you here: it becomes the document when the "
               "task’s work lands, and goes if it does not.")

NOT_REGISTERED = "This project is not registered on this Mac."
NO_PAGE = "There is no such page in these documents."
NO_NEED = "What you look for is not in these documents."
NO_PART = "There is no such part of this page."
NO_PICTURE = "There is no such picture in these documents."
NO_VIEW = "There is nothing to draw here."
NEWER = "These documents are newer now. Open the page again."
MOVED = "These documents are just being replaced by newer ones. Open the page again."

NO_SEARCH = "Searching is not possible on this Mac."
NO_INDEX = "The library cannot be searched yet. It can once its documents are ready."
SLOW_SEARCH = "That took too long to find. Try other words."
FOUND_NOTHING = "Nothing was found."

TASK_OVER = "This task is not under way any more."
LANDED_SHOWN = "This is the page that has landed."
WHOLE_NEW = "This whole page is new."
WHOLE_GONE = "The draft takes this page away."
UNCHANGED = "The draft changes nothing on this page."
CHANGES_MARKED = "This is the draft, with its changes marked."

#: Every sentence here, for the test that reads them all.
SENTENCES = (LIBRARY_ASKED, PAGE_ASKED, DRAFT_ASKED, NOT_REGISTERED, NO_PAGE, NO_NEED, NO_PART,
             NO_PICTURE, NO_VIEW, NEWER, MOVED, NO_SEARCH, NO_INDEX, SLOW_SEARCH, FOUND_NOTHING,
             TASK_OVER, LANDED_SHOWN, WHOLE_NEW, WHOLE_GONE, UNCHANGED, CHANGES_MARKED)

_NUMBERS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
            "eleven", "twelve")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def many(count: int, one: str) -> str:
    return f"{count} {one}{'' if count == 1 else 's'}"


def listed(names: Sequence[str]) -> str:
    """"Decisions, Design and 3 more": at most three are named."""
    shown = list(names[:3]) + ([f"{len(names) - 3} more"] if len(names) > 3 else [])
    return " and ".join(part for part in (", ".join(shown[:-1]), *shown[-1:]) if part)


def lately(at: float, now: float) -> str:
    """The day something was, as the Mac counts days."""
    then, today = (datetime.fromtimestamp(t, timezone.utc).astimezone() for t in (at, now))
    days = (today.date() - then.date()).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 14:
        return f"{days} days ago"
    year = "" if then.year == today.year else f" {then.year}"
    return f"{then.day} {_MONTHS[then.month - 1]}{year}"


def searching(names: Sequence[str]) -> str:
    """What stands in the search field over these projects."""
    if len(names) < 2:
        return f"Search {names[0]}" if names else "Search"
    if len(names) == 2:
        return "Search both projects"
    number = _NUMBERS[len(names)] if len(names) < len(_NUMBERS) else str(len(names))
    return f"Search all {number} projects"


def changing(task: str) -> str:
    return f"A task under way is changing this page: “{task}”."


def found(places: int, pages: int) -> str:
    return f"{many(places, 'place')} on {many(pages, 'page')}"
