"""The actions the new app's sheet adds to the chain's (ADR-045 I7).

One table, :data:`DEEDS`, says of each: on what it is offered in which state,
the command it runs, and what is asked before. ``oracle/chainview`` keeps the
actions today's page has; it takes these in beside its own, offered under keys
of the same form, so that one read says all that may be done. A new action is
an entry here.

It works on the chain's read of one project (``chainview``'s document), with
the queue's own ``digest`` in it: a command that writes the queue names the
queue it was asked about, so an entry that moved, started or was edited since
is refused by the command itself. Where the digest is not there, such an
action is not offered. **Offered is what the command would take:** every
refusal of a command that the read can show is asked here too, and the command
judges again.

The words are the app's (ruling 37): a task stands on a line, and what an agent
works in is a conversation. Today's page offers none of these.

A deed, planned, confirmed and run, is a Command (``patterns.rst#gof.command``).
Nothing here runs one, reads a file, or imports ``hosts/``.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any

from ..core import suggestions
from ..core.queue import (
    DONE,
    FAILED,
    NEVER,
    NO_DAY,
    OPEN_STATES,
    PROPOSE,
    QUEUED,
    STARTED,
)
from .chain import AUTO, OFF
from .closehost import CloseRequest, window_of
from .moments import back_on
from .signals import STALLED
from .waits import Waiting, never_behind

CLI = "invariant"

#: The most letters a note may have, and what is said of a longer one.
NOTE_LETTERS = 280
NOTE_TOO_LONG = "Say it in fewer words."
#: Where every one of them runs, as the sheet says it.
PLACE = "In {project} › main checkout"
#: What a task without a title is called in a sheet.
NO_TITLE = "this task"

State = Mapping[str, Any]


@dataclass(frozen=True)
class Plan:
    """A deed on one thing, as it is asked about: the command, the sheet's title and
    sentence, the button's words, and what it closes."""

    action: str
    arg: str
    argv: tuple[str, ...]
    title: str
    sentence: str
    run: str
    ends: tuple[str, ...] = ()


@dataclass(frozen=True)
class Deed:
    """One action: what it may be done to now, its command there, and its words.

    ``title`` may name ``{task}``. ``refused`` is said when it
    is not offered any more. ``note`` is what is asked for before it can run,
    in words, and ``writes`` that its command names the queue's digest.
    """

    id: str
    on: Callable[[State], Iterable[str]]
    argv: Callable[[State, str, str], tuple[str, ...]]
    title: str
    sentence: str
    run: str
    refused: str
    writes: bool = True
    note: str | None = None
    ends: tuple[str, ...] = ()
    #: A sentence more, where the state asks for one.
    also: Callable[[State, str], str] = lambda state, arg: ""


# -- the read ------------------------------------------------------------------------


def _entry(state: State, entry: str) -> Mapping[str, Any]:
    return next(e for e in state["entries"] if e["id"] == entry)


def _queued(state: State) -> list[Mapping[str, Any]]:
    return [e for e in state["entries"] if e["state"] == QUEUED]


def _unmet(entry: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return list(entry.get("unmet") or ())


def _waiting(state: State) -> dict[str, Waiting]:
    circles = {e: tuple(loop["entries"]) for loop in state["loops"] for e in loop["entries"]}
    return {e["id"]: Waiting(tuple((w["on"], w["state"] == NEVER) for w in _unmet(e)),
                             circles.get(e["id"], ()))
            for e in _queued(state)}


def _folds(state: State) -> dict[str, list[str]]:
    """The queued tasks behind one thing, by its id, where there are several:
    what never comes, else the first they wait for. A suggestion is none of them: it
    is answered by itself (BUG_287)."""
    waiting = _waiting(state)
    found: dict[str, list[str]] = {}
    for entry, waits in waiting.items():
        if _entry(state, entry).get("mode") == PROPOSE:
            continue
        behind = never_behind(waiting, entry) or (waits.on[0][0] if waits.on else None)
        if behind is not None:
            found.setdefault(behind, []).append(entry)
    return {behind: entries for behind, entries in found.items() if len(entries) > 1}


# -- each action's state and command ----------------------------------------------------


def _first_on(state: State) -> list[str]:
    ready = [e["id"] for e in _queued(state) if not _unmet(e) and e.get("mode") != PROPOSE]
    first = state["queued"][:1]
    return [entry for entry in ready if [entry] != first]


def _first_argv(state: State, arg: str, note: str) -> tuple[str, ...]:
    first = _entry(state, state["queued"][0])
    return ("queue", "move", arg, "--to", str(first["position"]),
            "--if-queued-at", str(_entry(state, arg)["position"]))


def _remove_behind_on(state: State) -> list[str]:
    """Folds nothing outside them waits on."""
    waits = {e["id"]: {w["on"] for w in _unmet(e)} for e in _queued(state)}
    return [behind for behind, entries in _folds(state).items()
            if not any(on & set(entries) for entry, on in waits.items() if entry not in entries)]


def _naming(state: State, behind: str) -> list[str]:
    """The fold's entries that wait on it themselves; the others wait on these."""
    return [entry for entry in _folds(state)[behind]
            if behind in {w["on"] for w in _unmet(_entry(state, entry))}]


def _unwait_behind_on(state: State) -> list[str]:
    circles = {entry for loop in state["loops"] for entry in loop["entries"]}
    return [behind for behind in _folds(state) if behind not in circles and _naming(state, behind)]


def _dropped(state: State, entry: str) -> tuple[str, ...] | None:
    """The waits a task lets go to start: those that close its circle or never come,
    else all. ``()`` is all of them, and ``None`` more than one command can say."""
    waiting = _waiting(state)
    own = waiting[entry]
    if own.circle:
        drop = [on for on, _ in own.on if on in own.circle]
    else:
        drop = [on for on, never in own.on if never or never_behind(waiting, on) is not None]
    if not drop or len(drop) == len(own.on):
        return ()
    return tuple(drop) if len(drop) == 1 else None


def _unwait_on(state: State) -> list[str]:
    return [e["id"] for e in _queued(state) if _unmet(e) and e.get("mode") != PROPOSE
            and _dropped(state, e["id"]) is not None]


def _unwait_argv(state: State, arg: str, note: str) -> tuple[str, ...]:
    dropped = _dropped(state, arg) or ()
    return ("queue", "unwait", arg, *(word for on in dropped for word in ("--on", on)))


def _retry_on(state: State) -> list[str]:
    """Failed work that is still to do and that no other entry has: neither a retry
    that waits, runs or landed, nor the same work queued again by itself."""
    taken = {e["retry_of"] for e in state["entries"]
             if e.get("retry_of") and e["state"] in (QUEUED, STARTED, DONE)}
    held = {e["ref"] for e in state["entries"] if e["state"] in (QUEUED, STARTED)}
    return [e["id"] for e in state["entries"] if e["state"] == FAILED and not e.get("closed")
            and e["ref"] not in held and not {e["id"], e.get("retry_of")} & taken]


def _retry_also(state: State, arg: str) -> str:
    return (" Its model needs your sign-off, which is asked for again."
            if _entry(state, arg).get("signed") else "")


def _yield_on(state: State) -> list[str]:
    """Those whose session has done no work, by the command's own judge
    (``chain.work_free``), which the read has asked."""
    return [s["entry"] for s in state["current"]
            if s.get("entry") and s.get("session") and s.get("work_free")]


def _done_on(state: State) -> list[str]:
    return [e["id"] for e in state["entries"]
            if e["state"] == STARTED or (e["state"] == QUEUED and e.get("mode") != PROPOSE)]


# -- a suggestion (BUG_287) ------------------------------------------------------------


def _suggested(state: State, off: bool) -> list[str]:
    """The suggestions that have an entry and are put off, or are not."""
    proposed = {p["entry"] for p in state["proposals"]}
    return [e["id"] for e in _queued(state)
            if (e.get("mode") == PROPOSE or e["id"] in proposed)
            and (e.get("put_off") is not None) == off]


def _times(state: State) -> Mapping[str, str | None]:
    return suggestions.times(date.fromisoformat(state["today"]))


def _put_off(name: str) -> Deed:
    """Putting a suggestion off for one of ``core/suggestions``' times. The command names the
    day, so what is confirmed is what was shown."""
    def argv(state: State, arg: str, note: str) -> tuple[str, ...]:
        until = _times(state)[name]
        return ("queue", "put-off", arg, *(("--until", until) if until else ("--no-day",)))

    def also(state: State, arg: str) -> str:
        until = _times(state)[name]
        if until is None:
            return " It is not counted any more, until you bring it back or take it."
        day = back_on(until, date.fromisoformat(state["today"])).removeprefix("on ")
        return f" It is not counted until {day}, and nobody reminds you then."

    return Deed(f"put_off_{name}", lambda state: _suggested(state, False), argv,
                "Put {task} off?", "It stays a suggestion.", "Put it off",
                "It is no suggestion any more, or it is put off already.", also=also)


def let_loose(state: State, going: Collection[str]) -> str | None:
    """What the project's setting does (``oracle.chain.backlog``) with an item that nothing holds
    any more once the suggestions ``going``, which serve it, are gone; ``None`` where there is
    none. As ``chain`` and the mirror pass over one, so is it held: by any entry that names it, by one
    still to do that serves it, or since it was dismissed. What was not read is taken for the
    one that starts by itself."""
    parts = {e["serves"] for e in state["entries"] if e["id"] in going and e.get("serves")
             and e.get("serves_open") is not False}
    held = {e["ref"] for e in state["entries"]} | set(state.get("dismissed") or ()) | {
        e.get("serves") for e in state["entries"]
        if e["id"] not in going and e["state"] in OPEN_STATES}
    return (state.get("backlog") or AUTO) if parts - held else None


def offered_next(state: State, going: Collection[str]) -> bool:
    """Whether the project's own setting offers one of ``going``, and so the next one after it."""
    return any(e.get("mode") != PROPOSE for e in state["entries"] if e["id"] in going)


def loose_says(what: str, does: str | None) -> str:
    """That ``what`` was let go, by what the setting does with it: nothing where it starts nothing."""
    then = {AUTO: "start by itself", PROPOSE: "be suggested"}.get(does or OFF)
    return f"{what} may {then} now." if then is not None else ""


#: What follows where the setting offered what goes.
NEXT_SAYS = "The next task may be suggested in its place."


def _dismiss_all_on(state: State) -> list[str]:
    return [e["id"] for e in _queued(state) if e.get("behind")]


def _dismiss_all_also(state: State, arg: str) -> str:
    going = {arg, *_entry(state, arg)["behind"]}
    said = (f"These {len(going)} suggestions go, and they are never started. What came from the "
            "backlog stays there. A task on the line that waits for one of them only stops waiting.")
    return " ".join(filter(None, (
        said, loose_says("Work that one of them was a part of", let_loose(state, going)),
        NEXT_SAYS if offered_next(state, going) else "")))


def closable(state: State, rows: Collection[Mapping[str, Any]]) -> list[str]:
    """The sessions whose window may be closed from the page, for the read's
    ``closable``: one that holds the queue or has gone quiet, which the chain does
    not follow, whose window no other session here uses, and which the command
    would close (``closehost.window_of``)."""
    followed = {start.get("session") for start in state["current"]}
    holder = ((state.get("idle") or {}).get("window") or {}).get("session")
    sessions = [row for row in rows if row.get("session_id")]
    found = []
    for row in sessions:
        session, window = row["session_id"], window_of(row)
        quiet = any(s.get("kind") == STALLED for s in row.get("signals") or ())
        if (session not in followed and (session == holder or quiet)
                and isinstance(window, CloseRequest)
                and not any(h.get("host_session_id") == window.host_id for other in sessions
                            if other is not row for h in other.get("hosts") or ())):
            found.append(session)
    return found


DEEDS: dict[str, Deed] = {deed.id: deed for deed in (
    Deed("first", _first_on, _first_argv,
         "Make {task} next to depart?",
         "It moves to the front of the line. Nothing starts now, and no other task is changed.",
         "Make it next", "It is not on the line any more, or it is next already.", writes=False),
    Deed("unwait", _unwait_on, _unwait_argv,
         "Start {task} without waiting?",
         "It no longer waits for what it waits for now, and starts when its turn comes. Nothing "
         "starts now.",
         "Stop waiting", "It does not wait any more."),
    Deed("unwait_behind", _unwait_behind_on,
         lambda state, arg, note: ("queue", "unwait", *_naming(state, arg), "--on", arg),
         "Start them without waiting?",
         "They no longer wait for this one thing. What else they wait for stays, and each starts "
         "when its turn comes.",
         "Stop waiting", "They do not wait for it any more."),
    Deed("remove_behind", _remove_behind_on,
         lambda state, arg, note: ("queue", "remove", *_folds(state)[arg]),
         "Take these off the line?",
         "They are never started. The work itself stays where it is written down, and can be put "
         "on the line again.",
         "Take them off", "Another task waits for one of them, or they are off the line already."),
    Deed("retry", _retry_on, lambda state, arg, note: ("queue", "retry", arg),
         "Try {task} again?",
         "The same work goes on the line once more, before what waits for it. What waited for "
         "the failed one waits for the new one.",
         "Try it again", "It is in hand already, it is no longer wanted, or it has not failed.",
         also=_retry_also),
    Deed("yield", _yield_on,
         lambda state, arg, note: ("oracle", "chain", "yield", state["key"], "--entry", arg),
         "Put {task} back on the line?",
         "No work has been done on it yet. Its conversation closes, and it waits for its turn "
         "again.",
         "Put it back", "Work on it has begun, so it stays under way.", writes=False,
         ends=("Its conversation, in which nothing was done yet.",)),
    Deed("done", _done_on,
         # One word, since a reason may begin with a dash.
         lambda state, arg, note: ("queue", "done", arg, f"--reason={note}"),
         "Is {task} done already?",
         "It counts as finished, with the reason you give, and is not started. What waits for it "
         "may start.",
         "It is done", "It has ended already.", note="Say first why it is done."),
    Deed("close", lambda state: state.get("closable") or (),
         lambda state, arg, note: ("oracle", "close-host", "--session", arg),
         "Close this conversation?",
         "The agent ends in it. Its task stays unfinished, and the conversation can be reopened "
         "on the Mac.",
         "Close it", "The agent works or asks something in it now, or it is closed already.",
         writes=False,
         ends=("The conversation, and what is written in it but not sent.",)),
    *(_put_off(name) for name in ("tomorrow", "week", "month", NO_DAY)),
    Deed("bring_back", lambda state: _suggested(state, True),
         lambda state, arg, note: ("queue", "put-off", arg, "--clear"),
         "Bring {task} back?",
         "It is counted among the suggestions again. Nothing starts.",
         "Bring it back", "It is no suggestion any more, or it is not put off."),
    Deed("dismiss_all", _dismiss_all_on,
         lambda state, arg, note: ("queue", "dismiss", arg, *_entry(state, arg)["behind"]),
         "Dismiss {task} and those that wait for it?", "", "Dismiss them all",
         "No other suggestion waits for it any more, or it is none itself.",
         also=_dismiss_all_also),
)}


# -- what is offered, and the plan of one ----------------------------------------------------


def _may(state: State, deed: Deed) -> list[str]:
    if state.get("error") or (deed.writes and not state.get("digest")):
        return []
    return list(deed.on(state))


def offered(state: State) -> list[dict[str, Any]]:
    """Every action of the table the project allows now, as ``chainview`` offers its
    own: ``{"action", "arg", "key"}``."""
    return [{"action": deed.id, "arg": arg, "key": f"{state['key']}|chain:{deed.id}:{arg}"}
            for deed in DEEDS.values() for arg in _may(state, deed)]


def derive(state: State, action: str, arg: str, note: str = "",
           titles: Mapping[str, str] | None = None) -> Plan | str:
    """What ``action`` on ``arg`` runs now, from a fresh read, or in one sentence why
    it does not. ``titles`` are the tasks' by entry."""
    deed = DEEDS.get(action)
    if deed is None:
        return "This is not offered here."
    if arg not in _may(state, deed):
        return deed.refused
    note = " ".join(note.split())
    if deed.note is not None and not note:
        return deed.note
    if len(note) > NOTE_LETTERS:
        return NOTE_TOO_LONG
    title = (titles or {}).get(arg)
    task = f"“{title}”" if title else NO_TITLE
    argv = (CLI, *deed.argv(state, arg, note),
            *(("--if-unchanged", state["digest"]) if deed.writes else ()))
    return Plan(action, arg, argv, deed.title.replace("{task}", task),
                deed.sentence + deed.also(state, arg), deed.run, deed.ends)
