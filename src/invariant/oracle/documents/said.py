"""What the library says in its own words (ADR-045 I21, I22, ruling 37).

The sentences of its screens, and how it says a number and a day. A reader
sees each as it stands, so none names a file, a command or an id (guideline
``oracle.plain-words``), and each uses the app's own words: a task goes on, a
conversation is what closes and opens.

What became of a note that was sent to an agent is said word for word as in the
conversation it went to (``oracle/talkwords``, another feature's), so that the two
screens never tell it differently; a test holds them alike.

Constants and pure functions; no pattern is named.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any, Literal

from .. import talk
from ..contract import documents as contract
from ..contract.sessions import Sent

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

NOTES_UNREAD = "Your notes cannot be read now. None of them is lost."
NOTE_NOT_KEPT = "The Mac cannot keep notes now. Nothing was kept, and what you typed is still here."
NOTE_NOT_DONE = "The Mac cannot write notes now. Nothing was changed."
NOTE_PRIVATE = ("There is private text in it, so nothing was kept. Change the marked words, then add "
                "it again.")
NOTE_EMPTY = "There is nothing written yet. Nothing was kept."
NOTE_LONG = f"A note holds at most {contract.WORDS_MOST} letters. Nothing was kept."
MESSAGE_LONG = f"A note holds at most {contract.WORDS_MOST} letters. Nothing was sent."
NOTE_GONE = "This note is not here any more."
NOTE_NOT_CHANGED = "An agent is sorting it now, so it cannot be changed. Leave another note."
NOTE_NOT_TAKEN = "An agent is sorting it now, so it cannot be taken back."
NOTE_HAS_ITEM = "It became an item in the backlog, so it stays as it is. Leave another note."
LEFT_OUT = "Private text in that section was left out of it."
NO_AGENT = "The agent cannot be written to now. Look at its conversation."
AGENT_INSTEAD = "While a task is under way there, you can send one to its agent."
AGENT_GONE = "This task is not under way any more. Nothing was sent."
MAC_UNREAD = "The Mac cannot be read now. Try again in a moment."
PAGE_GONE = "Its page is not there any more. Leave the note again on another one."

#: Every sentence here, for the test that reads them all.
SENTENCES = (NOTES_UNREAD, NOTE_NOT_KEPT, NOTE_NOT_DONE, NOTE_PRIVATE, NOTE_EMPTY, NOTE_LONG,
             MESSAGE_LONG, NOTE_GONE, NOTE_NOT_CHANGED, NOTE_NOT_TAKEN, NOTE_HAS_ITEM, LEFT_OUT,
             NO_AGENT, AGENT_INSTEAD, AGENT_GONE, MAC_UNREAD, PAGE_GONE,
             LIBRARY_ASKED, PAGE_ASKED, DRAFT_ASKED, NOT_REGISTERED, NO_PAGE, NO_NEED, NO_PART,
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


# -- what becomes of a note --------------------------------------------------------------


def becomes(name: str) -> str:
    return (f"It becomes an item in {name}’s backlog, with a link back to this section. "
            "An agent sorts it first")


def no_backlog(name: str) -> str:
    return f"{name} has no backlog, so a note cannot be kept for it."


def covers(title: str | None) -> str:
    """What the sentence of a note begins with where an item was there before."""
    named = f": “{title}”" if title else ""
    return f"An item that was there covers it{named}. "


def before(tasks: int, one: str) -> str:
    """How many tasks stand before ``one``."""
    return f"{many(tasks, 'task')} {'is' if tasks == 1 else 'are'} before {one}."


def not_sorted(notes: int, name: str, left_out: bool) -> tuple[str, str]:
    """The card of notes whose sorting did not finish: what it says, and what stands still.
    ``left_out``: two tasks ended without them, and none failed."""
    head, them, stay = ((f"A note for {name} is not sorted yet.", "it", "it stays as it is")
                        if notes == 1 else
                        (f"{notes} notes for {name} are not sorted yet.", "them",
                         "they stay as they are"))
    why = f"Two tasks ended without {them}." if left_out else f"The task for {them} did not finish."
    return head, f"{why} Until you try again, {stay}."


def not_yet(notes: int) -> str:
    """The first line of a page with notes nobody sorts any more."""
    head, stay = (("A note here is", "it stays as it is") if notes == 1 else
                  (f"{notes} notes here are", "they stay as they are"))
    return f"{head} not sorted yet. Until you try again, {stay}."


def needs_you(notes: int) -> str:
    """The same where the task that sorts them cannot go on without the user."""
    what, wait = (("a note", "the note waits") if notes == 1 else (f"{notes} notes", "they wait"))
    return f"The task that sorts {what} here needs you. Until you look at it, {wait}."


def to_agent(page: str, heading: str, source: str, quote: str, words: str) -> str:
    """A note as the one message an agent gets: where it stands, the sentence, the words."""
    where = f"A note on “{heading}” in the document “{page}” ({source})"
    return f"{where}, about “{quote}”:\n\n{words}" if quote else f"{where}:\n\n{words}"


# -- what was sent to an agent -------------------------------------------------------------

_NOT_SENT = {
    talk.WHY_TYPING: "someone is typing on the Mac.",
    talk.WHY_CHANGED: "the conversation has changed since you looked.",
    talk.WHY_GONE: "the Mac does not find the conversation open any more.",
    talk.WHY_NO_TAB: "Oracle does not reach the place where the conversation is open.",
    talk.WHY_NO_CLAUDE: "the agent is not in this conversation any more.",
    talk.WHY_UNREADABLE: "the conversation cannot be read here.",
    talk.WHY_NOT_ALLOWED: "the Mac did not let Oracle type.",
    talk.WHY_FAILED: "the Mac could not type it.",
    talk.WHY_MENU: "this command opens a menu. Use it on the Mac.",
    talk.WHY_MODE: "a message that begins with !, # or & is a command and no message. Send it "
                   "on the Mac.",
    talk.WHY_RING: "too many messages were waiting.",
    talk.WHY_REVOKED: "this device is not trusted any more.",
}
#: Reasons for which sending the same again would only be refused again.
_NOT_AGAIN = frozenset({talk.WHY_MENU, talk.WHY_MODE, talk.WHY_NO_TAB, talk.WHY_NO_CLAUDE,
                        talk.WHY_GONE, talk.WHY_REVOKED})
_UNSURE = "Not confirmed. Look at it on the Mac."
_SENDING = {
    talk.HELD: "Sending", talk.DUE: "Sending",
    talk.QUEUED: "It is sent when the agent is done",
    talk.TYPED: "Sent, checking that it arrived",
    talk.DELIVERED: "Delivered",
    talk.CANCELLED: "Taken back. Nothing was sent.",
}
#: Why a message was refused before it was even held.
_REFUSED = {
    "nonce": "What you saw was not up to date, or this was sent already. Nothing was sent now. "
             "Look again first.",
    "empty": "There is nothing written yet. Nothing was sent.",
    "long": f"A message holds at most {talk.MESSAGE_CAP} letters. Nothing was sent.",
    "control": "A message holds letters and new lines only. Nothing was sent.",
    "audit": "The Mac could not record it. Nothing was sent. Try again.",
    "unknown": "This is not here any more.",
    "late": "It is on its way already and cannot be taken back.",
    talk.WHY_RING: "Too many messages are waiting already. Nothing was sent.",
}


def sent(send: Mapping[str, Any], text: str | None = None) -> Sent:
    """What became of one message (``Send.to_dict``); ``text`` is what is typed, for the
    answer to the sending itself."""
    state, reason = send["state"], send["reason"]
    held, off = state == talk.HELD, state in (talk.REFUSED, talk.DROPPED)
    bad: Literal["plain", "bad"] = "bad" if off or state == talk.NOT_CONFIRMED else "plain"
    says = (f"Not sent: {_NOT_SENT.get(reason or '', _NOT_SENT[talk.WHY_FAILED])}" if off
            else _UNSURE if state == talk.NOT_CONFIRMED else _SENDING[state])
    return Sent(send["id"], send["row"], send["kind"], state, says, bad, text,
                send["at"] + talk.HOLD_SECONDS if held else None,
                "Undo" if held else "Take it back" if state == talk.QUEUED else None,
                off and reason not in _NOT_AGAIN)


def not_sent(reason: str) -> str:
    """Why nothing was sent, as one sentence."""
    if reason in _REFUSED:
        return _REFUSED[reason]
    return f"Not sent: {_NOT_SENT.get(reason, _NOT_SENT[talk.WHY_FAILED])}"
