"""What the app says of a conversation: who waits for whom, what may be sent, and
what became of it (ADR-045 I15, ruling 37).

The states and reasons are ``oracle/talk``'s; today's page words them in
``oracle/panel``. Here an agent works in a conversation, and no sentence names
a program. A text of the conversation itself, a rule and a choice as the
prompt words it are not this module's: they pass through as they are.

Tables and pure functions over them, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from . import talk
from .contract import sessions as contract
from .talkreads import Piece, Window

Tone = Literal["plain", "warn", "bad"]

#: Who writes what, in the app's names.
BY = {talk.ROLE_USER: "you", talk.ROLE_ASSISTANT: "agent", talk.ROLE_TOOL: "steps"}

GONE = "This conversation is not here any more."
CLOSED = "This conversation is closed."
MAC_UNREAD = "The Mac cannot be read now. Try again in a moment."
MOVED = "This conversation has changed since you looked. Look again first."
UNREAD = "What is further back cannot be read here. Use the Mac."

#: Why nothing can be written, as a sentence of its own.
WHY_NOT = {
    talk.WHY_GONE: CLOSED,
    talk.WHY_NO_TAB: "You can read here, but not write: Oracle does not reach the place where this "
                     "conversation is open. Write to the agent there.",
    talk.WHY_NO_CLAUDE: "You can read here, but not write: the agent is not in this conversation "
                        "any more.",
    talk.WHY_UNREADABLE: "This conversation cannot be read here. Use the Mac.",
    talk.WHY_READING_ONLY: "You can read here, but not write.",
}
NO_QUESTION = "What it asks cannot be read here. Answer it on the Mac."

#: Why something was not sent, after "Not sent: ".
_NOT_SENT = {
    talk.WHY_TYPING: "someone is typing on the Mac.",
    talk.WHY_CHANGED: "the conversation has changed since you looked.",
    talk.WHY_GONE: "the conversation is closed.",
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
    talk.WHY_ENDED: "the agent had already stopped.",
    talk.WHY_ASKING: "the agent waits for an answer. Give that first.",
    talk.WHY_ANSWERED: "the agent does not wait for this answer any more.",
    talk.WHY_ANSWER: "this answer does not fit what is asked.",
    talk.WHY_PROMPT: "the agent does not ask for this any more.",
    talk.WHY_SETTINGS: "the permissions kept on the Mac could not be read.",
}
#: Reasons for which sending the same again would only be refused again.
_NOT_AGAIN = frozenset({talk.WHY_MENU, talk.WHY_MODE, talk.WHY_NO_TAB, talk.WHY_NO_CLAUDE,
                        talk.WHY_GONE, talk.WHY_REVOKED})

_UNSURE = "Not confirmed. Look at the conversation on the Mac."
#: What an "always" left behind where it was not the one permission it should be.
_UNSURE_WHY = {
    talk.WHY_NO_RULE: "Not confirmed: no standing permission was added. Look at the conversation "
                      "on the Mac.",
    talk.WHY_RULES: "Not confirmed: more than one standing permission was added. You find each "
                    "under Standing permissions.",
    talk.WHY_OTHER_RULE: "Not confirmed: another standing permission was added than this one. You "
                         "find it under Standing permissions.",
}
_STATES = {
    talk.HELD: "Sending", talk.DUE: "Sending",
    talk.QUEUED: "It is sent when the agent is done",
    talk.TYPED: "Sent, checking that it arrived",
    talk.DELIVERED: "Delivered",
    talk.CANCELLED: "Taken back. Nothing was sent.",
}
_STOPPED = "Delivered. The agent has stopped and waits for your reply."

#: Why a sending was refused before it was even held.
_REFUSED = {
    # A second tap ends here as well, so it never says to send it again.
    "nonce": "What you saw was not up to date, or this was sent already. Nothing was sent now. "
             "Look again first.",
    "choice": "This was for another choice. Nothing was sent.",
    "empty": "There is nothing written yet. Nothing was sent.",
    "long": f"A message holds at most {talk.MESSAGE_CAP} letters. Nothing was sent.",
    "control": "A message holds letters and new lines only. Nothing was sent.",
    "audit": "The Mac could not record it. Nothing was sent. Try again.",
    "unknown": "This is not here any more.",
    "late": "It is on its way already and cannot be taken back.",
    talk.WHY_ANSWER: "This answer does not fit what is asked. Nothing was sent.",
    talk.WHY_RING: "Too many messages are waiting already. Nothing was sent.",
}
_NOTHING_SENT = "This could not be sent. Nothing was sent."


# -- how the conversation stands ---------------------------------------------------------


def stands(window: Window, may: Mapping[str, Any], filed: bool) -> str:
    """The first line: whether anything is asked, and what comes if nothing is done
    (guideline 6). ``filed`` says that a question of its task waits in Oracle."""
    fp = window.fp
    if fp is None:
        return CLOSED
    if fp.waiting == talk.KIND_QUESTION:
        return "The agent waits for your answer. Nothing more happens here until you give it."
    if fp.waiting == talk.KIND_PERMISSION:
        return "The agent waits for your yes or no. Nothing more happens here until you answer."
    if fp.asking:
        return "The agent waits for an answer. Nothing more happens here until it has one."
    if filed:
        return "The agent has asked you a question. It goes on once you have answered it."
    if fp.ready:
        return "The agent waits for your reply. Nothing more happens here until " + (
            "you write." if may["send"] else "it has one.")
    return ("No calls for you here. The agent is busy; what you write is sent when it is done."
            if may["send"] else "No calls for you here. The agent is busy.")


def allowed(window: Window, may: Mapping[str, Any]) -> contract.May:
    """What can be done from here, and why not."""
    why = WHY_NOT.get(may["why"], NO_QUESTION) if may["why"] is not None else None
    if why is None and window.fp is not None and window.fp.asking and not may["answer"]:
        why = NO_QUESTION
    waits = window.fp is None or window.fp.ready
    return contract.May(bool(may["send"]), bool(may["interrupt"]), bool(may["answer"]), why,
                        "Message the agent" if waits else "Message the agent, for when it is done")


def turn(piece: Piece, going: bool) -> contract.Turn:
    """A piece as the app draws it; ``going`` where its last step is under way."""
    steps = piece.role == talk.ROLE_TOOL
    return contract.Turn(piece.key, BY[piece.role],  # type: ignore[arg-type]
                         _steps(len(piece.lines), piece.cut, going) if steps else piece.text,
                         piece.at, piece.cut, piece.lines, going)


def _steps(n: int, cut: bool, going: bool) -> str:
    said = f"{'At least ' if cut else ''}{n} {'step' if n == 1 else 'steps'} on the Mac"
    return f"{said}, one is under way now" if going else said


# -- what it asks ------------------------------------------------------------------------

_CHOICES = {talk.CHOICE_ONCE: "Yes, this once",
            talk.CHOICE_ALWAYS: "Yes, and do not ask again for this",
            talk.CHOICE_SESSION: "Yes, until this conversation closes",
            talk.CHOICE_DENY: "No"}


def prompt(view: Mapping[str, Any] | None, wants: str) -> contract.Prompt | None:
    """What the agent waits for, from ``talk.pending_view``; ``None`` where nothing
    is asked or it cannot be read, which :func:`allowed` says."""
    if view is None or view["unreadable"]:
        return None
    if view["kind"] == talk.KIND_PERMISSION:
        return contract.Prompt(
            "permission", _wants(wants), view["asks"],
            tuple(contract.Choice(n, _CHOICES[c["kind"]], _more(c))
                  for n, c in enumerate(view["choices"], 1)), ())
    questions = tuple(contract.Asks(
        q["text"], q["header"], q["multi"], q["other"],
        tuple(contract.Choice(n, c["label"], c["description"] or None)
              for n, c in enumerate(q["choices"], 1))) for q in view["questions"])
    says = ("The agent asks you a question" if len(questions) == 1
            else f"The agent asks you {len(questions)} questions")
    return contract.Prompt("question", says, None, (), questions)


def _wants(wants: str) -> str:
    return f"The agent wants to {wants}" if wants else "The agent asks for your permission"


def _more(choice: Mapping[str, Any]) -> str | None:
    """What a choice reaches beyond this once: its rule, or for one that lasts
    the prompt's own words, since those alone say what it allows."""
    if choice["kind"] == talk.CHOICE_ALWAYS:
        return choice["rule"]
    return choice["label"] if choice["kind"] == talk.CHOICE_SESSION else None


@dataclass(frozen=True)
class _Sheet:
    """What the sheet of one kind of choice says, and its button."""

    title: str
    says: str
    run: str


_SHEETS = {
    talk.CHOICE_ONCE: _Sheet(
        "Allow this once?",
        "The agent does this one time, in “{title}”, {name}. The next time it asks again.",
        "Allow once"),
    talk.CHOICE_ALWAYS: _Sheet(
        "Always allow this?",
        "The agent may then do this in {name} without asking you, in every conversation.",
        "Always allow"),
    talk.CHOICE_SESSION: _Sheet(
        "Allow this until the conversation closes?",
        "You choose “{choice}” for “{title}”, {name}. It holds until this conversation closes, "
        "and nothing of it is kept.",
        "Allow until it closes"),
    talk.CHOICE_DENY: _Sheet(
        "Say no to this?",
        "The agent does not do this in “{title}”, {name}, and reads that you said no.",
        "Say no"),
}
_KEPT = ("It is kept on the Mac, with {name}. You find it in the settings under Standing "
         "permissions, and can remove it there.")


def asked(window: Window, title: str, body: Mapping[str, Any], expires: float) -> contract.Asked:
    """A permission's choice before it is given, from ``Talker.confirm``: the exact
    choice, where it holds, and for an "always" the rule it adds."""
    chosen = body["chosen"]
    sheet = _SHEETS[chosen["kind"]]
    adds = chosen["rule"] if chosen["kind"] == talk.CHOICE_ALWAYS else None
    said = {"title": title, "name": window.name, "choice": chosen["label"]}
    return contract.Asked(sheet.title, sheet.says.format(**said), body["pending"]["asks"], adds,
                          _KEPT.format(**said) if adds else None, sheet.run, body["nonce"], expires)


# -- what was sent -----------------------------------------------------------------------


def sent(send: Mapping[str, Any], undo: bool) -> contract.Sent:
    """One sending of this device (``Send.to_dict``); ``undo`` says whether its
    kind can be taken back at all."""
    state, kind, reason = send["state"], send["kind"], send["reason"]
    says, tone = _became(state, kind, reason)
    held = state == talk.HELD and undo
    back = "Undo" if held else "Take it back" if state == talk.QUEUED else None
    again = (kind == talk.KIND_MESSAGE and state in (talk.REFUSED, talk.DROPPED)
             and reason not in _NOT_AGAIN)
    return contract.Sent(send["id"], kind, state, says, tone,
                         send["at"] + talk.HOLD_SECONDS if held else None, back, again)


def _became(state: str, kind: str, reason: str | None) -> tuple[str, Tone]:
    if state in (talk.REFUSED, talk.DROPPED):
        return f"Not sent: {_NOT_SENT.get(reason or '', _NOT_SENT[talk.WHY_FAILED])}", "bad"
    if state == talk.NOT_CONFIRMED:
        return _UNSURE_WHY.get(reason or "", _UNSURE), "warn"
    if state == talk.DELIVERED and kind == talk.KIND_INTERRUPT:
        return _STOPPED, "plain"
    return _STATES[state], "plain"


def refused(reason: str) -> str:
    """Why nothing was sent or asked about, as one sentence."""
    if reason in _REFUSED:
        return _REFUSED[reason]
    return f"Not sent: {_NOT_SENT[reason]}" if reason in _NOT_SENT else _NOTHING_SENT


def not_offered(reason: str) -> str:
    """Why a permission cannot be answered from here."""
    if reason == talk.WHY_PROMPT:
        return "The agent does not ask for this any more."
    if reason == talk.WHY_ANSWER:
        return "This choice is not among those it asks about any more."
    return WHY_NOT.get(reason, NO_QUESTION) if reason != talk.WHY_UNREADABLE else NO_QUESTION


def closed_with(sends: Sequence[Mapping[str, Any]]) -> str:
    """That a conversation is not there, and what that means for what was still on
    its way to it from this device."""
    if any(send["state"] in (talk.HELD, talk.QUEUED, talk.DUE)
           or (send["state"], send["reason"]) == (talk.REFUSED, talk.WHY_GONE) for send in sends):
        return f"{GONE} What you wrote was not sent."
    return GONE
