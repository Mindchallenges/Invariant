"""What the app says of a conversation: who waits for whom, what may be sent, and
what became of it (ADR-045 I15, ruling 37).

The states and reasons are ``oracle/talk``'s; today's page words them in
``oracle/panel``. Here an agent works in a conversation, and no sentence names
a program. A text of the conversation itself, a rule and a choice as the
prompt words it are not this module's: they pass through as they are.

:data:`FIRST` is the first line, asked in its order, with the few words a folded head
has for it. **It names no way that is not there**, and nobody as waiting who is not. What
is said of a permission covers at least what the yes does: how long it holds, and that
a rule reaches further than the line that was asked about.

Tables and pure functions over them, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Literal

from . import talk
from .contract import sessions as contract
from .reads import ITSELF, RESUMED
from .slots import ANSWERED_THERE, while_going
from .talkreads import ASKS, BUSY, CLOSED, LEFT, READY, STILL, UNKNOWN, Piece, Window

Tone = Literal["plain", "warn", "bad"]

#: Who writes what, in the app's names.
BY = {talk.ROLE_USER: "you", talk.ROLE_ASSISTANT: "agent", talk.ROLE_TOOL: "steps"}

GONE = "This conversation is not here any more."
IS_CLOSED = "This conversation is closed."
UNTOLD = "It cannot be told whether this conversation is still open. Look on the Mac."
MAC_UNREAD = "The Mac cannot be read now. Try again in a moment."
MOVED = "This conversation has changed since you looked. Look again first."
#: What a message was about does not hold any more: a rule, a way past it, a note.
CHANGED = "This has changed. Look again."
UNREAD = "What is further back cannot be read here. Use the Mac."

#: Why nothing can be written, below a first line that says how the conversation stands.
WHY_NOT = {
    talk.WHY_GONE: "Nothing can be sent to it any more.",
    talk.WHY_NO_TAB: "You can read here, but not write: Oracle does not reach the place where this "
                     "conversation is open. Write to the agent there.",
    talk.WHY_NO_CLAUDE: "You can read here, but not write: no agent would read it.",
    talk.WHY_UNREADABLE: "Oracle cannot read all of this conversation, so nothing is sent to it "
                         "from here. Write to the agent on the Mac.",
    talk.WHY_READING_ONLY: "You can read here, but not write.",
}
#: The same while nobody can tell whether it is open.
_NOT_WHILE_UNTOLD = "Nothing can be sent while that is not known."
#: What is asked stands there, though a typing found no agent before that.
NOT_FROM_HERE = "Nothing can be typed into this conversation from here. Answer it on the Mac."
NO_QUESTION = "What it asks cannot be read here. Answer it on the Mac."

#: Why something was not sent, after "Not sent: ".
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
    talk.WHY_ENDED: "the agent had already stopped.",
    talk.WHY_ASKING: "the agent waits for an answer. Give that first.",
    talk.WHY_ANSWERED: "the agent does not wait for this answer any more.",
    talk.WHY_ANSWER: "this answer does not fit what is asked.",
    talk.WHY_PROMPT: "the agent does not ask for this any more.",
    talk.WHY_SETTINGS: "the permissions kept on the Mac could not be read.",
}
#: What about it changed, after that reason.
WHAT_CHANGED = {
    talk.CHANGED_WINDOW: "Another conversation is in its place now.",
    talk.CHANGED_PROCESS: "The agent was started anew in it.",
    talk.CHANGED_TERMINAL: "It moved to another place on the Mac.",
    talk.CHANGED_TURN: "The agent has begun a new turn.",
}
#: Reasons for which sending the same again would only be refused again.
_NOT_AGAIN = frozenset({talk.WHY_MENU, talk.WHY_MODE, talk.WHY_NO_TAB, talk.WHY_NO_CLAUDE,
                        talk.WHY_GONE, talk.WHY_REVOKED})

#: Where the permissions given from here are listed and taken back, as that place is called.
STANDING = "in Settings, under “Trusted devices”"

_UNSURE = "Not confirmed. Look at it on the Mac."
#: What an "always" left behind where it was not the one permission it should be.
_UNSURE_WHY = {
    talk.WHY_NO_RULE: "Not confirmed: no standing permission was added. Look at it on the "
                      "Mac.",
    talk.WHY_RULES: "Not confirmed: more than one standing permission was added. You find each "
                    f"{STANDING}.",
    talk.WHY_OTHER_RULE: "Not confirmed: another standing permission was added than this one. You "
                         f"find it {STANDING}.",
}
_STATES = {
    talk.HELD: "Sending", talk.DUE: "Sending",
    talk.QUEUED: "It is sent when the agent is done",
    talk.TYPED: "Sent, checking that it arrived",
    talk.DELIVERED: "Delivered",
    talk.CANCELLED: "Taken back. Nothing was sent.",
}
#: The same of a stop. What waits behind it may start the agent again at once, so it does
#: not say that the agent waits.
_STOP = {
    talk.HELD: "Stopping", talk.DUE: "Stopping",
    talk.DELIVERED: "Delivered. The agent has stopped what it was doing.",
    talk.CANCELLED: "Taken back. Nothing was stopped.",
}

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

#: What may wait for the user outside of the conversation.
SIGNOFF, QUESTION = "signoff", "question"
#: The same of its task: it calls with what its own screen has a way for, or with something
#: that is to be looked at here.
TASK, LOOK = "task", "look"
#: What is asked in it, and "answer", where nobody here can say what.
PERMISSION, ASKED, ANSWER = talk.KIND_PERMISSION, talk.KIND_QUESTION, "answer"


@dataclass(frozen=True)
class Standing:
    """What the first line is chosen by (a value): how the conversation stands, what is
    asked in it and whether that can be answered here, whether a message can be sent,
    whether its agent waits for one, whether it left work going, whether nothing happened
    for longer than it should, whether what stands in it is the dialog of a filed question and
    whether that one is answered, how it comes back where it is not open and whether it asked
    for something while that could still be told, whether an agent that is not there
    is missed, and what waits
    outside of it with whether there is a way to that here."""

    stands: str
    asks: str = ANSWER
    answered_here: bool = False
    writable: bool = False
    called: bool = False
    behind: bool = False
    silent: bool = False
    dialog: bool = False
    answered: bool = False
    back: str | None = None
    asked_before: bool = False
    missed: bool = True
    outside: str | None = None
    way: bool = False


@dataclass(frozen=True)
class First:
    """One first line: when it holds, what it says, the words of a folded head for it, and
    its tone. ``also`` is what is added where something waits outside of the conversation
    too: by what that is, and whether there is a way to it here."""

    holds: Callable[[Standing], bool]
    says: str
    short: str
    tone: Tone = "warn"
    also: Mapping[tuple[str | None, bool], str] | None = None


_CALL, _UNDER_WAY, _NOTHING = "Your call", "Under way", "No calls for you here."
_BESIDE = {
    (SIGNOFF, True): "It waits for your sign-off, too.",
    (SIGNOFF, False): "It waits for your sign-off, too: give that on the Mac.",
    (QUESTION, True): "It has filed a question for you, too.",
    (QUESTION, False): "It has filed a question for you, too: answer that on the Mac.",
}
_OUTLIVES = {
    (SIGNOFF, True): "Its sign-off still waits for your answer.",
    (SIGNOFF, False): "Its sign-off still waits for your answer: give it on the Mac.",
    (QUESTION, True): "Its question to you is still open.",
    (QUESTION, False): "Its question to you is still open: answer it on the Mac.",
    (TASK, True): "Its task calls for you.",
}


def _asked(asks: str, waits: str, here: str, on_the_mac: str) -> tuple[First, First]:
    """What is asked in the conversation, where it can be answered here and where not."""
    return (
        First(lambda s: s.stands == ASKS and s.asks == asks and s.answered_here,
              f"{waits} Nothing more happens here until you {here}.", _CALL, also=_BESIDE),
        First(lambda s: s.stands == ASKS and s.asks == asks,
              f"{waits} {on_the_mac} on the Mac: nothing more happens here until you do.", _CALL,
              also=_BESIDE))


#: Who is not there is said to be so. Then what is asked in the conversation, what waits
#: outside of it, what its task waits for, and how the agent is.
FIRST: tuple[First, ...] = (
    First(lambda s: s.stands == CLOSED and s.back == ITSELF,
          f"{IS_CLOSED} It reopens by itself.", "Closed", "plain", _OUTLIVES),
    First(lambda s: s.stands == CLOSED and s.back == RESUMED,
          f"{IS_CLOSED} It reopens once you resume its project.", "Closed", "plain", _OUTLIVES),
    First(lambda s: s.stands == CLOSED, IS_CLOSED, "Closed", "plain", _OUTLIVES),
    First(lambda s: s.stands == UNKNOWN and s.back == ITSELF and not s.asked_before,
          "It cannot be told yet whether this conversation is still open. If it is closed, it "
          "reopens by itself.", "Not known", "plain", _OUTLIVES),
    First(lambda s: s.stands == UNKNOWN and s.back == RESUMED and not s.asked_before,
          "It cannot be told whether this conversation is still open. If it is closed, it reopens "
          "once you resume its project.", "Not known", "plain", _OUTLIVES),
    First(lambda s: s.stands == UNKNOWN and not s.missed,
          "It cannot be told whether this conversation is still open.", "Not known", "plain",
          _OUTLIVES),
    First(lambda s: s.stands == UNKNOWN, UNTOLD, "Not known", also=_OUTLIVES),
    First(lambda s: s.stands == LEFT and not s.missed,
          "The agent is not in this conversation any more.", "No agent", "plain", _OUTLIVES),
    First(lambda s: s.stands == LEFT,
          "The agent is not in this conversation any more. Look on the Mac.", "No agent",
          also=_OUTLIVES),
    *_asked(PERMISSION, "The agent waits for your yes or no.", "answer", "Answer it"),
    *_asked(ASKED, "The agent waits for your answer.", "give it", "Give it"),
    # The dialog of a filed question is answered where the question is (DEC_ADR_045_B236B).
    First(lambda s: s.answered, ANSWERED_THERE, _CALL, also=_BESIDE),
    First(lambda s: s.stands == ASKS and not s.dialog,
          "The agent waits for an answer. Give it on the Mac: nothing more happens here until you "
          "do.", _CALL, also=_BESIDE),
    First(lambda s: s.outside == SIGNOFF and s.way,
          "The agent waits for your sign-off. What it asks for is not done before you answer.",
          _CALL),
    First(lambda s: s.outside == SIGNOFF,
          "The agent waits for your sign-off. Answer it on the Mac: what it asks for is not done "
          "before you do.", _CALL),
    # It was filed, so that the agent can do meanwhile what does not hang on it.
    First(lambda s: s.outside == QUESTION and s.way and (s.stands == BUSY or s.behind),
          "The agent has asked you a question. What hangs on it waits for your answer.", _CALL),
    First(lambda s: s.outside == QUESTION and s.way,
          "The agent has asked you a question. It goes on once you have answered it.", _CALL),
    First(lambda s: s.outside == QUESTION,
          "The agent has asked you a question. Answer it on the Mac.", _CALL),
    First(lambda s: s.called and s.writable,
          "The agent waits for your reply. Nothing more happens here until you write.", _CALL),
    First(lambda s: s.called,
          "The agent waits for your reply. Write to it on the Mac: nothing more happens here until "
          "you do.", _CALL),
    First(lambda s: s.outside == TASK,
          "Nothing is asked in this conversation, but its task calls for you.", _CALL),
    First(lambda s: s.silent,
          "Nothing has happened here for a while, and the agent does not wait for an answer. Look "
          "at what it did last.", _CALL),
    First(lambda s: s.outside == LOOK,
          "Something went wrong here. Look at what the agent did last.", _CALL),
    First(lambda s: s.stands == STILL,
          f"{_NOTHING} The agent is not at work, as far as the Mac can tell.", "Idle", "plain"),
    First(lambda s: s.stands == READY and s.behind,
          f"{_NOTHING} The agent waits for work it left going, and then goes on.", _UNDER_WAY,
          "plain"),
    First(lambda s: s.stands == READY and s.writable,
          f"{_NOTHING} The agent has ended its turn and goes on when you write to it.", "Idle",
          "plain"),
    First(lambda s: s.stands == READY, f"{_NOTHING} The agent is not at work.", "Idle",
          "plain"),
    First(lambda s: s.writable,
          f"{_NOTHING} The agent is under way; what you write is sent when it is done with this "
          "turn.", _UNDER_WAY, "plain"),
    First(lambda s: True, f"{_NOTHING} The agent is under way.", _UNDER_WAY, "plain"),
)


def first(standing: Standing) -> First:
    """The line that holds: whether anything is asked, and what comes if nothing is done
    (guideline 6), with what else waits said in it."""
    found = next(one for one in FIRST if one.holds(standing))
    if standing.behind:
        found = replace(found, says=while_going(found.says))
    more = (found.also or {}).get((standing.outside, standing.way))
    return found if more is None else replace(
        found, says=f"{found.says} {more}", short=_CALL, tone="warn")


def not_open(untold: bool) -> str:
    """Why nothing of a conversation without an open window can be read."""
    return UNTOLD if untold else IS_CLOSED


def allowed(stands: str, may: Mapping[str, Any], dialog: bool = False) -> contract.May:
    """What can be done from here, and why not. A prompt that is over is not answered."""
    answer = stands == ASKS and bool(may["answer"])
    why = (_NOT_WHILE_UNTOLD if stands == UNKNOWN else WHY_NOT[talk.WHY_NO_CLAUDE] if stands == LEFT
           else NOT_FROM_HERE if stands == ASKS and may["why"] == talk.WHY_NO_CLAUDE
           else WHY_NOT[may["why"]] if may["why"] is not None
           else NO_QUESTION if stands == ASKS and not answer and not dialog else None)
    return contract.May(bool(may["send"]), bool(may["interrupt"]), answer, why,
                        "Message the agent, for when it is done" if stands in (ASKS, BUSY, STILL)
                        else "Message the agent")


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
    is asked or it cannot be read, which :func:`allowed` says. ``wants`` is what a
    permission is for, in the host's words, or an empty text."""
    if view is None or view["unreadable"]:
        return None
    if view["kind"] == talk.KIND_PERMISSION:
        return contract.Prompt(
            "permission", f"The agent {_wants(wants)}", f"{_CALL}: it {_wants(wants)}", view["asks"],
            tuple(contract.Choice(n, _CHOICES[c["kind"]], _more(c))
                  for n, c in enumerate(view["choices"], 1)), ())
    questions = tuple(contract.Asks(
        q["text"], q["header"], q["multi"], q["other"],
        tuple(contract.Choice(n, c["label"], c["description"] or None)
              for n, c in enumerate(q["choices"], 1))) for q in view["questions"])
    many = "a question" if len(questions) == 1 else f"{len(questions)} questions"
    return contract.Prompt("question", f"The agent asks you {many}",
                           f"{_CALL}: it asks you {many}", None, (), questions)


def _wants(wants: str) -> str:
    return f"asks to {wants}" if wants else "asks for your permission"


def _more(choice: Mapping[str, Any]) -> str | None:
    """What a choice allows beyond this once: the rule it adds, or for one that lasts the
    prompt's own words, since those alone say what it allows."""
    if choice["kind"] == talk.CHOICE_ALWAYS and choice["rule"]:
        return f"It adds the rule “{choice['rule']}”."
    if choice["kind"] in (talk.CHOICE_ALWAYS, talk.CHOICE_SESSION):
        return f"In its own words: “{choice['label']}”."
    return None


@dataclass(frozen=True)
class _Sheet:
    """What the sheet of one kind of choice says, and its button."""

    title: str
    says: str
    run: str


#: What is said with each yes: what is shown need not be all it is about.
_SHOWN = ("What is asked stands here as far as the Mac shows it: a long line may be cut, and of a file "
          "only its name stands here, not what is written into it.")
_SHEETS = {
    talk.CHOICE_ONCE: _Sheet(
        "Allow this once?",
        f"The agent may do this one time, in “{{title}}”, {{name}}, and nothing else. {_SHOWN}",
        "Allow once"),
    # The rule reaches further than the line, and is kept for the folder and not the project.
    talk.CHOICE_ALWAYS: _Sheet(
        "Always allow this?",
        "The agent does this now, and may then do everything this rule covers without asking you, "
        f"in every conversation that works in the same folder of {{name}}. {_SHOWN}",
        "Always allow"),
    talk.CHOICE_SESSION: _Sheet(
        "Say yes until the conversation closes?",
        "You choose “{choice}” for “{title}”, {name}. That can allow more than what is asked now. "
        f"It holds until this conversation closes, and nothing of it is kept. {_SHOWN}",
        "Allow until it closes"),
    talk.CHOICE_DENY: _Sheet(
        "Say no to this?",
        "The agent does not do this in “{title}”, {name}. It may stop there and wait until you "
        "write to it.",
        "Say no"),
}
_KEPT = (f"It is kept on the Mac, in the settings of that folder. You find it {STANDING}, and can "
         "remove it there.")


def asked(window: Window, title: str, body: Mapping[str, Any], expires: float) -> contract.Asked:
    """A permission's choice before it is given, from ``Talker.confirm``: the exact
    choice, where it holds, and for an "always" the rule it adds."""
    chosen = body["chosen"]
    sheet = _SHEETS[chosen["kind"]]
    adds = (chosen["rule"] or chosen["label"]) if chosen["kind"] == talk.CHOICE_ALWAYS else None
    said = {"title": title, "name": window.name, "choice": chosen["label"]}
    return contract.Asked(sheet.title, sheet.says.format(**said), body["pending"]["asks"], adds,
                          _KEPT if adds else None, sheet.run, body["nonce"], expires)


# -- what was sent -----------------------------------------------------------------------


def sent(send: Mapping[str, Any], undo: bool, text: str | None = None) -> contract.Sent:
    """One sending of this device (``Send.to_dict``); ``undo`` says whether its
    kind can be taken back at all, and ``text`` is what is typed, for the answer to the
    sending itself."""
    state, kind, reason = send["state"], send["kind"], send["reason"]
    says, tone = _became(state, kind, reason)
    what = WHAT_CHANGED.get(send.get("what") or "") if reason == talk.WHY_CHANGED else None
    says = says if what is None else f"{says} {what}"
    held = state == talk.HELD and undo
    back = "Undo" if held else "Take it back" if state == talk.QUEUED else None
    again = (kind == talk.KIND_MESSAGE and state in (talk.REFUSED, talk.DROPPED)
             and reason not in _NOT_AGAIN)
    return contract.Sent(send["id"], send["row"], kind, state, says, tone, text,
                         send["at"] + talk.HOLD_SECONDS if held else None, back, again)


def _became(state: str, kind: str, reason: str | None) -> tuple[str, Tone]:
    if state in (talk.REFUSED, talk.DROPPED):
        return f"Not sent: {_NOT_SENT.get(reason or '', _NOT_SENT[talk.WHY_FAILED])}", "bad"
    if state == talk.NOT_CONFIRMED:
        return _UNSURE_WHY.get(reason or "", _UNSURE), "bad"
    said = _STATES | (_STOP if kind == talk.KIND_INTERRUPT else {})
    return said[state], "plain"


def refused(reason: str) -> str:
    """Why nothing was sent or asked about, as one sentence."""
    if reason in _REFUSED:
        return _REFUSED[reason]
    return f"Not sent: {_NOT_SENT[reason]}" if reason in _NOT_SENT else _NOTHING_SENT


def not_offered(reason: str, untold: bool = False) -> str:
    """Why a permission cannot be answered from here."""
    if reason == talk.WHY_GONE:
        return not_open(untold)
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
        return f"{GONE} What was still on its way from here did not reach it."
    return GONE
