"""An action's confirm and its job as the new app reads them (ADR-045 I7).

``RemoteActions`` (``oracle/webactions``) asks, confirms, runs and records an
action. It is asked here with the app's own words for all it says
(``stepwords.WORDING``, ruling 37), and this module turns its answers into the
contract's values. What a refusal or a command said and the app has no plain
sentence for is not shown to the user as it came: it goes under the technical
details, and the sentence says what is true of all of them. These are pure
functions, an Adapter (``patterns.rst#gof.adapter``) between the two shapes, and
:func:`group` puts them behind the host's own three routes: ``/confirm``, ``/act``
and ``/job``. The nonce, one action at a time and the audit lines stay
``RemoteActions``'.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from http import HTTPStatus
from typing import TYPE_CHECKING, Any

from ..core.plainwords import plain
from . import deedwords, reviewactions, stepwords
from .contract.actions import FEATURE, GET_CONFIRM, GET_JOB, POST_ACT, Confirm, Job
from .contract.shared import Detail
from .contract.tasks import Happened
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup

if TYPE_CHECKING:
    from .devices import Device
    from .reads import Reads
    from .webactions import RemoteActions

NOT_NOW = "This cannot be done now"
NO_JOB = "What became of this is not known any more."
NOTHING = "Nothing was done."
#: What is said of an action whose end could not be recorded (ADR-009 D12), beside why it
#: failed, if it did.
UNWRITTEN = "The Mac could not write down how this ended."
#: As whom every one of them runs, for who looks into it.
RUNS_AS = "you on the Mac, without the marks of another conversation"
#: The number a command that failed gave, for who looks into it.
ENDED_WITH = "The command ended with the number {status}."
REFUSED = f"It cannot be done as things stand now. {NOTHING}"
#: An entry's id, which is no plain word though it looks like one.
_ENTRY = re.compile(r"\bQ\d+\b")


def _said(why: str) -> str:
    """What the app says of ``why`` (``deedwords``), else ``why`` itself where a user can read
    it, else the sentence that holds for any."""
    own = deedwords.refused(why)
    if own is not None:
        return own
    return (deedwords.typeset(why) if why.endswith(".") and plain(why) and not _ENTRY.search(why)
            else REFUSED)


def refusal(body: Mapping[str, Any]) -> str:
    """The one sentence for an action that was not run."""
    return _said(str(body.get("error") or ""))


def confirm(key: str, body: Mapping[str, Any], now: float) -> Confirm:
    """``RemoteActions.confirm``'s answer; one with no words may not run. That nothing was
    done is said by the sheet, so a reason that ends with it says it no second time."""
    words, nonce, why = body.get("words"), body.get("nonce"), body.get("refused")
    ttl = body.get("expires_in")
    if not words or nonce is None:
        said = _said(str(why or ""))
        technical = (Detail("Why", str(why)),) if why and said != deedwords.typeset(str(why)) else ()
        return Confirm(key, NOT_NOW, NOTHING, "", (), None, said.removesuffix(f" {NOTHING}"),
                       None, None, technical)
    named = [("Command", words.get("command")), ("Folder", words.get("cwd")),
             ("Opened with", words.get("launch")),
             ("With", ", ".join(words.get("env") or ())),
             ("Names", ", ".join(words.get("names") or ())), ("Runs as", RUNS_AS)]
    title, sentence, run = (deedwords.typeset(words[part], body.get("task"))
                            for part in ("title", "sentence", "button"))
    return Confirm(key, title, sentence, words.get("place") or "",
                   tuple(words.get("deletes") or ()), run, None, nonce,
                   now + ttl if ttl is not None else None,
                   tuple(Detail(name, value) for name, value in named if value))


def job(body: Mapping[str, Any], over: str | None = None) -> Job:
    """A job of ``RemoteActions``: what it did, and why it did not. What the command
    printed stands beside it whole, so no word of a command is in the sentences.
    ``over`` is whose it was."""
    words, ended, ok = body["words"], body["state"] == "done", body["ok"]
    why = [deedwords.why(words.get("why") or "")] if ended and not ok else []
    if why and body.get("status"):
        why.append(ENDED_WITH.format(status=body["status"]))
    if body.get("audit_error"):
        why.append(UNWRITTEN)
    line = deedwords.outcome(words.get("outcome")) or words["line"]
    if took := words.get("took"):
        # An action that failed is said by its button's words, which are no sentence.
        line = f"{line}{'' if line.endswith('.') else '.'} {took}"
    return Job(body["id"], body["state"], ok, words["headline"], line,
               " ".join(why) or None, body.get("output") or "", over)


def ran(remote: RemoteActions, device: Device, key: str) -> tuple[Happened, ...]:
    """What ``device`` ran on the row ``key``, as a task's screen tells it, each found again
    by its job for as long as that is remembered."""
    found = []
    for body in remote.recent(device, stepwords.WORDING):
        step = stepwords.ran_by(body) if body["row"] == key else None
        if step is not None:
            found.append(Happened(
                f"{step.title}: {deedwords.UNDER_WAY[0].lower()}{deedwords.UNDER_WAY[1:]}"
                if body["state"] != "done" else step.ran[0 if body["ok"] else 1],
                float(body["started"]), body["id"]))
    return tuple(found)


def dropping(groups: Iterable[RouteGroup], drop: Callable[[], None]) -> tuple[RouteGroup, ...]:
    """The groups, with ``drop`` called after whatever is sent to one: what the app's
    reads kept (``reads.Reader.drop``) may be so no more. After a refusal too, which
    often says that the line is another by now. A Decorator
    (``patterns.rst#gof.decorator``), so no feature has to think of it."""
    def told(endpoint: Endpoint) -> Endpoint:
        if endpoint.route.method == "GET":
            return endpoint

        def answer(call: Call) -> Answer:
            try:
                return endpoint.answer(call)
            finally:
                drop()
        return replace(endpoint, answer=answer)

    return tuple(replace(group, endpoints=tuple(map(told, group.endpoints)))
                 for group in groups)


def group(remote: RemoteActions, drop: Callable[[], None] = lambda: None,
          reads: Callable[[], Reads] | None = None) -> RouteGroup:
    """The host's own routes, since every feature's actions are confirmed here.
    ``drop`` lets go of what the app's reads kept once an action has ended: the
    app looks at the line in the same moment as it hears of the end. ``reads`` say
    whose an action was."""
    def over(row: str) -> str | None:
        """A job's project and task, "Billing, Round the sums", while it is there; of a
        landing, whose task has ended, its project."""
        landed = reviewactions.job_project(row)
        if reads is not None and landed is not None:
            project = reads().project(landed)
            return project.name if project is not None else None
        return next((f"{project.name}, {session.title}" for project in reads().projects
                     for session in project.sessions if session.key == row),
                    None) if reads is not None else None

    def ask(call: Call) -> Answer:
        key = call.query.get("key", "")
        shown = remote.confirm(call.device, key, call.query.get("note", ""), stepwords.WORDING)
        return Data(confirm(key, shown.body, call.clock()))

    def act(call: Call) -> Answer:
        done = remote.act(call.device, call.request.key, call.request.nonce, stepwords.WORDING)
        if done.status != HTTPStatus.ACCEPTED:
            return Refused(done.status, refusal(done.body))
        return Data(job(done.body["job"], over(done.body["job"]["row"])))

    def look(call: Call) -> Answer:
        found = remote.job(call.device, call.query.get("id", ""), stepwords.WORDING)
        if found is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_JOB)
        if found["state"] == "done":
            drop()
        return Data(job(found, over(found["row"])))

    return RouteGroup(FEATURE.id, (
        Endpoint(GET_CONFIRM, ask), Endpoint(POST_ACT, act), Endpoint(GET_JOB, look)))
