"""What the app says of a step the engine recommends (ADR-045 I14, ruling 37).

The engine recommends one command for a task (``oracle/recommend``), and the user runs it
through one confirm. :data:`STEPS` has the app's words for each, by the name ``oracle/sheets``
gives the command: what it is called and does, what is asked before,
and what is said once it is over. "Open in Terminal" and "Send it back", of a finding on
work that has landed (I26B), are among them, though nobody recommends either.

**Nothing is claimed that the exit alone does not tell.** Tests that end red did
run, so their failure says that the output knows more, and "Nothing was changed" is
said only of a step of which it is so.

:data:`WORDING` is the app's entry of ``webactions.Wording``. Every sheet is worded
whole, the chain's too (``oracle/deedwords``), and so is how each action ended. The table is
declared rows and names no pattern.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from . import chainview, deedwords, sheets
from .attach import ATTACH
from .moments import lasted
from .reads import NO_NAME, NO_TITLE, called
from .recommend import RUN, TERMINAL
from .scan import ROW_SESSION
from .webactions import Wording

if TYPE_CHECKING:
    from .chainview import Derived


@dataclass(frozen=True)
class Step:
    """One step: its button's words and what it does; the sheet's question, sentence
    and button; the headline and the line once it is done, and where it failed; and
    how it is told afterwards, as it went well or not. ``name`` is its key."""

    name: str
    title: str
    says: str
    ask: str
    sentence: str
    run: str
    headline: str
    done: str
    failed: str
    failure: str
    ran: tuple[str, str]


_NOTHING = "Nothing was changed. You can try again, or look at it on the Mac."
#: Why stands beside it (``deedwords.why``), and so does that the output says it.
_LOOK = "You can try again, or look at it on the Mac."


def _shows(name: str, title: str, says: str, ran: tuple[str, str], sentence: str = "") -> Step:
    """A step that only shows something: it changes nothing, whatever becomes of it."""
    return Step(name, title, says, f"{title}?", sentence or f"{says} Nothing is changed.", title,
                "Done", "The output shows it.", "It could not be shown", _NOTHING, ran)


#: What sending a finding back does, on whose line.
_SENDS = ("A follow-up with your note goes first on {whose} line. The work that landed stays as it "
          "is.")
_STRICTER = " It makes things stricter, so it needs no passkey."
_SOMEBODYS = _SENDS.format(whose="the project’s")

_REOPENED = ("Its conversation was opened again", "Its conversation could not be opened")

STEPS: Mapping[str, Step] = {step.name: step for step in (
    Step("tests", "Run the tests again",
         "It runs the tests this task last ran, in its own folder, and writes down the result. "
         "Nothing else changes.",
         "Run the tests again?",
         "It runs the tests this task last ran, in its own folder and with its own settings, and "
         "writes down the result. Nothing else changes.",
         "Run the tests again", "The tests passed",
         "The result is written down with the task.", "The tests did not pass",
         "They failed, or did not start. The output says which. Nothing else was changed.",
         ("The tests ran again and passed", "The test run failed")),
    _shows("gates", "Show what stops it",
           "It lists what the task still owes, and what clears each.",
           ("What stops it was listed", "What stops it could not be listed")),
    _shows("context", "Show what it was told", "It shows what the task’s agent was told to do.",
           ("What it was told was shown", "What it was told could not be shown")),
    Step("review", "Inspect it",
         "It asks the checkpoints of the inspection. Nothing lands.",
         "Inspect it?",
         "It asks the checkpoints of the inspection, and marks the task as inspected if they are "
         "met. Nothing lands.",
         "Inspect it", "It is inspected", "It can land now.", "It is not inspected yet",
         "A checkpoint is not met. The output says which.",
         ("It was inspected", "Its inspection was refused")),
    Step("merge", "Land it",
         "It puts the task’s work into the project. Its folder and its branch stay for now.",
         "Land it?",
         "It puts the task’s work into the project, from the project’s main copy. Its folder and "
         "its branch stay until you remove them.",
         "Land it", "It has landed", "Its folder and its branch are still there.",
         "It did not land", _LOOK, ("It landed", "It did not land")),
    Step("teardown", "Remove its folder and branch",
         "Its work has landed, so neither is needed any more.",
         "Remove its folder and branch?",
         "Its work has landed, so neither is needed any more. This cannot be undone.",
         "Remove its folder and branch", "They are removed", "Nothing of the task is left to do.",
         "They were not removed", _LOOK,
         ("Its folder and branch were removed", "Its folder and branch were not removed")),
    _shows("reap", "See what a clean-up would leave behind",
           "It lists the tasks whose folder and branch are both gone.",
           ("What a clean-up would leave behind was listed", "The list could not be made")),
    Step("resume", "Reopen the conversation",
         "A new conversation opens on the Mac, and its agent goes on with the task.",
         "Reopen the conversation?",
         "A new conversation opens on the Mac, in the task’s own folder, and its agent goes on "
         "with the task.",
         "Reopen the conversation", "Opened on the Mac",
         "Its agent goes on with the task. You need do nothing more here.",
         "It did not open", _LOOK, _REOPENED),
    Step("resume_force", "Reopen the conversation",
         "Its last conversation ended without a word. A new one opens on the Mac and takes the "
         "task over.",
         "Reopen the conversation?",
         "Its last conversation ended without a word. A new one opens on the Mac, in the task’s "
         "own folder, and its agent takes the task over.",
         "Reopen the conversation", "Opened on the Mac",
         "Its agent goes on with the task. You need do nothing more here.",
         "It did not open", _LOOK, _REOPENED),
    Step("adopt", "Give the conversation its task",
         "It joins the open conversation with the one task here that has none.",
         "Give the conversation its task?",
         "It joins the open conversation with the one task here that has none.",
         "Give it its task", "They belong together now", "The task has its conversation again.",
         "It did not work", _LOOK,
         ("The conversation was given its task", "The conversation was not given its task")),
    _shows("doctor", "Check the setup", "It checks this project’s settings on the Mac.",
           ("The setup was checked", "The check of the setup found something")),
    Step("close", "Close the conversation",
         "The agent ends, and its place on the Mac closes.",
         "Close this conversation?",
         "The agent ends, and then its place on the Mac closes. The conversation is kept there "
         "and can be opened again. No task uses it, and that is looked at once more when you "
         "confirm.",
         "Close the conversation", "Done", "The conversation is closed.", "It did not close",
         _LOOK, ("The conversation was closed", "The conversation did not close")),
    Step("attach", "Open in Terminal", "Shows its conversation on the Mac’s screen.",
         "Open it in Terminal?",
         "A Terminal window opens on the Mac and shows this conversation. Closing that window "
         "later does not stop the agent.",
         "Open in Terminal", "Opened on the Mac",
         "It is on the Mac’s screen now. You need do nothing more here.", "It did not open",
         _NOTHING, ("It was opened on the Mac’s screen", "It could not be opened on the Mac")),
    Step("overturn", "Send it back", _SOMEBODYS, "Send this finding back?",
         _SOMEBODYS + _STRICTER, "Send it back", "Sent back",
         "Its follow-up stands first on the project’s line, with your note.",
         "It was not sent back", _LOOK,
         ("A finding on it was sent back", "A finding on it was not sent back")),
)}


def of(argv: Iterable[str]) -> Step | None:
    """The step the command ``argv`` is; ``None`` for one this table has no words for."""
    return STEPS.get(sheets.step_key(argv) or "")


def ran_by(job: Mapping[str, Any]) -> Step | None:
    """The recommended step, a finding sent back or Open in Terminal, that a job ran; ``None``
    for one of the chain's actions, which has its own words."""
    return of(job["argv"]) if job.get("action") in (None, ATTACH) else None


# -- before it runs ----------------------------------------------------------------------------


def _sheet(command: sheets.Command, title: str, sentence: str, run: str, place: str,
           ends: Sequence[str] = ()) -> dict[str, Any]:
    """What is asked before ``command`` runs, with what stands behind the toggle."""
    return {"title": title, "sentence": sentence, "button": run, "place": place,
            "deletes": list(ends), "command": command.line, "cwd": command.cwd,
            "env": list(command.env), "launch": command.launch, "names": list(command.names),
            "destructive": command.destructive or bool(ends)}


def _of_project(argv: Iterable[str], cwd: str | None) -> sheets.Command:
    """A command of no row, in the main copy of its project."""
    return sheets.command({"root": cwd}, argv, RUN, cwd, None, None)


def _step(row: Mapping[str, Any], project: str, argv: Iterable[str], kind: str, cwd: str | None,
          env: Mapping[str, str] | None, launch: str | None, now: float | None = None,
          masked: Iterable[str] = ()) -> dict[str, Any] | None:
    """A row's step; ``None`` for one the table has no words for."""
    argv = tuple(argv)
    step = of(argv)
    if step is None:
        return None
    command = sheets.command(row, argv, kind, cwd, env, launch, masked)
    return _sheet(command, step.ask, step.sentence, step.run,
                  deedwords.place(command.where, project),
                  _ends(row, project, now) if command.destructive else ())


def _ends(row: Mapping[str, Any], project: str, now: float | None) -> list[str]:
    """What a step takes away, as far as it is there; of a conversation, for how long it is
    quiet."""
    if row.get("kind") != ROW_SESSION:
        last = row.get("last_activity")
        quiet = now - last if now is not None and isinstance(last, (int, float)) else 0.0
        return [f"The conversation in {project}" + (f", quiet for {lasted(quiet)}" if quiet >= 60 else "")]
    task = called(row.get("name"), str(row.get("session_id") or ""),
                  (row.get("pipeline") or {}).get("task"))
    named = f"“{NO_TITLE if task == NO_NAME else task}”"
    return [f"The {part} of {named}" for part, there in (
        ("folder", row.get("worktree") and not row.get("stranded")),
        ("branch", row.get("branch"))) if there]


def _attach(name: str, facts: Mapping[str, Any], argv: Iterable[str], cwd: str | None,
            now: float | None = None) -> dict[str, Any]:
    step = STEPS[ATTACH]
    return _sheet(_of_project(argv, cwd), step.ask, step.sentence, step.run,
                  deedwords.place("main", name))


def _sent_back(project: str, facts: Mapping[str, Any], argv: Iterable[str], cwd: str | None,
               now: float | None = None) -> dict[str, Any]:
    """A finding sent back: whose line it goes on, and the house rule by its name. One that has
    none is no id in the question."""
    step, title = STEPS["overturn"], facts["title"]
    return _sheet(_of_project(argv, cwd),
                  step.ask if title == facts["rule"] else f"Send “{title}” back?",
                  _SENDS.format(whose=f"{project}’s") + _STRICTER, step.run,
                  deedwords.place("other", project))


def _chain(derived: Derived, now: float | None = None) -> dict[str, Any]:
    """One of the chain's actions: a task's sheet's by its own plan, any other by its entry in
    ``deedwords.SHEETS``."""
    plan = derived.plan
    asked = (deedwords.lets_go(plan.action, plan.argv, derived.task) or plan if plan is not None
             else deedwords.sheet(derived.action, derived.name, derived.task, derived.facts))
    return _sheet(_of_project(derived.argv, derived.cwd), asked.title, asked.sentence, asked.run,
                  deedwords.place("machine" if derived.project == chainview.MACHINE else "main",
                                  derived.name), plan.ends if plan is not None else ())


# -- once it is under way ------------------------------------------------------------------------


def _told(job: Mapping[str, Any]) -> dict[str, Any]:
    """How a job stands: a headline, the line under it, and how long it ``took`` where neither says
    that: what only opened a terminal took no time of its own. Only a step says more of how it ended
    than that it did."""
    step, action = ran_by(job), job.get("action")
    ended, ok = job["state"] == "done", job["ok"]
    seconds = max(1, math.ceil(float(job.get("elapsed") or 0)))
    took = (_STOPPED if ended and not ok else _TOOK if ended and step is not None
            and job.get("kind") != TERMINAL else "").format(seconds=seconds)
    if step is not None:
        headline, line = ((deedwords.UNDER_WAY, step.run) if not ended
                          else (step.headline, step.done) if ok else (step.failed, step.failure))
        if ended and ok and job.get("remote_control"):
            line = f"{line} {_CALLED.format(name=job['remote_control'])}"
    else:
        headline = (deedwords.UNDER_WAY if not ended else f"Done in {seconds} s" if ok
                    else deedwords.FAILED)
        line = ((deedwords.done(action, job["argv"]) if ended and ok else None)
                or deedwords.deed(action) or _UNKNOWN)
    return {"headline": headline, "line": line, "took": took}


#: How long a command ran.
_TOOK, _STOPPED = "It took {seconds} s.", "It stopped after {seconds} s."


#: By which name a conversation that was opened again is found where the agent has an app.
_CALLED = "In the agent’s own app it is called “{name}”."
#: What a command is called that nothing here has words for.
_UNKNOWN = "This step"

#: The app's words, before an action and after it.
WORDING = Wording(_step, _attach, _sent_back, _chain, _told)
