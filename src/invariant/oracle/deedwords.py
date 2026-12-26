"""What the new app says of an action (ADR-045 I7, ruling 37).

Today's page and the terminal keep their words, which name an entry by its id
and speak of a queue, a session and Claude. The app has its user's own: a task
stands on a line, and what an agent works in is a conversation. So each
sentence both would show is here once more, by the action it is about:

* :data:`SHEETS`, the sheet of each of the chain's own actions. Those of
  ``oracle/deeds`` are the app's alone and have their words there;
* :data:`PLACES`, where on the Mac an action runs;
* :data:`OUTCOMES`, what closing a conversation did, by ``closehost``'s code;
* :data:`WHYS`, why something was not done, by what the command said. What none
  of them knows is not shown as it came: the output has it, whole.

``oracle/actionroutes`` puts them where the page's own words stood. A new
action is an entry; pure tables and lookups, so no pattern is named.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from . import chainview as cv
from . import deeds
from .closehost import outcome_word

#: Where an action runs: how today's page ends its line, and how the app does.
#: A line that ends otherwise says no word the app has another for.
PLACES = (
    (" › main checkout", ", in its main copy"),
    (" › this session's folder", ", in the task’s own folder"),
)


def place(line: str) -> str:
    """Today's ``line`` on where an action runs, in the app's words."""
    for ending, own in PLACES:
        if line.endswith(ending):
            return line.removesuffix(ending) + own
    return line


@dataclass(frozen=True)
class Sheet:
    """What is asked before an action. ``title`` may name ``{task}`` and
    ``{project}``, ``sentence`` the project alone."""

    title: str
    sentence: str
    run: str


_START = Sheet(
    "Start {task} now?",
    "A new conversation opens for it on the Mac, and the agent begins. When it is done, the next "
    "task on the line follows.",
    "Start it now")
SHEETS: dict[str, Sheet] = {
    cv.MOVE_UP: Sheet(
        "Move {task} up?",
        "It changes places with the task before it on {project}’s line. Nothing starts now.",
        "Move it up"),
    cv.MOVE_DOWN: Sheet(
        "Move {task} down?",
        "It changes places with the task after it on {project}’s line. Nothing starts now.",
        "Move it down"),
    cv.REMOVE: Sheet(
        "Take {task} off the line?",
        "It is never started. The work itself stays where it is written down, and can be put on "
        "the line again.",
        "Take it off"),
    cv.DISMISS: Sheet(
        "Dismiss {task}?",
        "The suggestion goes, and it is never started. What came from the backlog stays there.",
        "Dismiss"),
    cv.ACCEPT: Sheet(
        "Put {task} on the line?",
        "It keeps its place on {project}’s line and starts when its turn comes. Nothing starts "
        "now.",
        "Put it on the line"),
    cv.ADD_ITEM: Sheet(
        "Put {task} on the line?",
        "It goes to the end of {project}’s line and starts when its turn comes. Nothing starts "
        "now.",
        "Put it on the line"),
    cv.START: _START,
    cv.START_ITEM: _START,
    cv.PAUSE: Sheet(
        "Pause {project}?",
        "What is under way goes on. Nothing else starts until you resume it.",
        "Pause"),
    cv.RESUME: Sheet(
        "Resume {project}?",
        "Its tasks start again when their turn comes. What failed is not tried again.",
        "Resume"),
    cv.RENEW: Sheet(
        "Try to reopen it?",
        "The conversation is opened again on the Mac, where it stopped, with three more tries.",
        "Try to reopen it"),
    cv.GREENLIGHT: Sheet(
        "Go ahead without the week’s budget?",
        "It cannot be read, so nothing starts by itself. With your yes, it holds no line until it "
        "can be read.",
        "Go ahead"),
}

#: What closing a conversation did, where nothing of it is left.
CLOSED = "The conversation is closed."

#: What has happened once one of them is done, and of ``oracle/deeds`` too: what is
#: so now, which the button's words do not say.
DONE: dict[str, str] = {
    cv.MOVE_UP: "It stands one place further up now.",
    cv.MOVE_DOWN: "It stands one place further down now.",
    cv.REMOVE: "It is off the line.",
    cv.DISMISS: "The suggestion is gone.",
    cv.ACCEPT: "It is on the line now and starts when its turn comes.",
    cv.ADD_ITEM: "It is on the line now and starts when its turn comes.",
    cv.START: "It has started. Its conversation opens on the Mac.",
    cv.START_ITEM: "It has started. Its conversation opens on the Mac.",
    cv.PAUSE: "It is paused. Nothing else starts until you resume it.",
    cv.RESUME: "It goes on. Its tasks start again when their turn comes.",
    cv.RENEW: "The Mac tries to reopen the conversation, three times more.",
    cv.GREENLIGHT: "The week’s budget no longer holds the lines.",
    "first": "It is next to depart now.",
    "unwait": "It waits for that no longer, and starts when its turn comes.",
    "unwait_behind": "They wait for that no longer, and each starts when its turn comes.",
    "remove_behind": "They are off the line.",
    "retry": "The same work is on the line once more.",
    "yield": "It is back on the line, and its conversation closes.",
    "done": "It counts as finished.",
    "close": CLOSED,
}

#: And where the terminal it ran in is.
LEFT_OPEN = ("The conversation is closed. Its empty terminal tab is still open on the Mac; close "
             "it there.")
OUTCOMES: dict[str, str] = dict.fromkeys(
    ("closed_tab", "closed_window", "no_tab", "not_running", "self_closing"), CLOSED)

_OTHER = "Another conversation is in its place now, so it was left alone. Nothing was done."
_BACK = "It was sent back already, and its follow-up is not done yet. Nothing was done."
_PRIVATE = "Something private is in your note. Write it without. Nothing was done."
#: Words a command says when it does nothing, and the app's sentence for them; the
#: first that is found holds.
WHYS: tuple[tuple[str, str], ...] = (
    ("changed since this was confirmed",
     "The line changed since you looked. Nothing was done."),
    ("no longer queued at position", "The line changed since you looked. Nothing was done."),
    ("declined on the oracle page", "You declined its sign-off. Nothing was done."),
    ("not signed", "Its sign-off did not come in time. Nothing was done."),
    ("it works now", "The agent is at work in it now. Nothing was done."),
    ("it asks something now", "The agent asks something in it now. Nothing was done."),
    ("would be opened again", "A task is under way in it. Nothing was done."),
    ("did work, so it is not yielded", "Work on it has begun. Nothing was done."),
    ("did not exit within", "The agent did not end in time, so the conversation is still open."),
    ("uses this Claude window now", "A task uses it now, so it was left open. Nothing was done."),
    ("now belongs to another", _OTHER),
    ("is a newer process than", _OTHER),
    ("has already exited", "It had ended by itself before that. Nothing was done."),
    ("is overturned already", _BACK),
    ("the note carries", _PRIVATE),
)
#: And words an action is refused with before anything runs, for what the user can do
#: something about, or is to know. Any other is said by one sentence that holds for all.
_CHANGED = "It is not as it was when you looked, so it was left alone. Nothing was done."
REFUSALS: tuple[tuple[str, str], ...] = (
    ("an info step has no action", _CHANGED),
    ("the recommended step changed", _CHANGED),
    ("nothing is recommended for this row any more", _CHANGED),
    ("that row is not there any more", "It is not there any more. Nothing was done."),
    ("something private is in the note", _PRIVATE),
    ("is overturned already", _BACK),
)
#: What is said of any other failure. The output beside it says more.
NOT_DONE = "It could not be done. The output says why."

UNDER_WAY = "Under way…"
FAILED = "It did not work"


def sheet(action: str, project: str, task: str | None) -> Sheet | None:
    """The sheet of the chain's ``action`` on ``task``, by its title; ``None`` for an
    action that has its words elsewhere."""
    found = SHEETS.get(action)
    if found is None:
        return None
    # The task last: its title may hold any letters.
    named = f"“{task}”" if task else deeds.NO_TITLE
    title = found.title.replace("{project}", project).replace("{task}", named)
    return replace(found, title=title, sentence=found.sentence.replace("{project}", project))


def deed(action: str | None) -> str | None:
    """What an action is called while it is under way or where it failed: its button's
    words."""
    found = SHEETS.get(action or "") or deeds.DEEDS.get(action or "")
    return found.run if found is not None else None


def typeset(said: str, title: str | None = None) -> str:
    """A sentence of today's page with the app's marks: ’ for an apostrophe, “ ” for
    a quotation. A task's ``title`` in it stays as it was written."""
    if title:
        return title.join(map(typeset, said.split(title)))
    said = re.sub(r"\"([^\"]*)\"|(?<!\w)'([^']*)'(?!\w)",
                  lambda found: f"“{found[1] or found[2] or ''}”", said)
    return said.replace("'", "’")


def outcome(line: str | None) -> str | None:
    """What a finished close did, from the line the command wrote last."""
    code = outcome_word(line)
    return OUTCOMES.get(code, LEFT_OPEN) if code is not None else None


def refused(said: str) -> str | None:
    """What is said of an action that was refused with the words ``said``; ``None`` for one
    that has no sentence of its own."""
    return next((sentence for words, sentence in REFUSALS if words in said), None)


def why(said: str) -> str:
    """Why something was not done, from what the command said."""
    return next((sentence for words, sentence in WHYS if words in said), NOT_DONE)
