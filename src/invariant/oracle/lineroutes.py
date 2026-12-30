"""The lines' routes (ADR-045 I5, I26B, I26C, BUG_287): every project's line, one project's
screen, more stops of one side, one stop's sheet, what is suggested in a project, the week's
budget, and those by which a task is added.

Part of the feature ``oracle-queues``. Which stops there are and what is said
of each are ``lines``', ``linescreens``' and ``stopsheet``', the budget is
``budget``'s and a new task ``adding``'s; here a request is matched to one of
them, and what is no longer there is said in one sentence.
It is the feature's entry in the engine: :func:`contribution` is all the
command line takes of it.
The first screen and the cards every feature brings are made once for each read, by the
``once`` this is handed (``ahead.ReadAhead.screen``): some of them ask a conversation or a
file what it says, and no tap may wait for that (DEC_ADR_050_D1).
Pure routing over the reads, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from http import HTTPStatus
from typing import Any

from . import budget, lines, linescreens, slots, stopsheet
from .adding import AddingTasks, Lent
from .contract.budget import GET_BUDGET
from .contract.lines import (
    FEATURE,
    GET_LINE,
    GET_LINES,
    GET_STOP,
    GET_STOPS,
    GET_SUGGESTIONS,
)
from .reads import Reads
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup

NO_PROJECT = "This project is not registered on this Mac any more."
NO_STOP = "This task is not on the line any more."
MOVED = "The line has changed since you looked. Look again."
NO_SIDE = "What was asked for could not be read."

#: Makes a screen, a function of a read, one that is made once for each read.
Once = Callable[[Callable[[Reads], Any]], Callable[[], Any]]


def contribution(read: Callable[[], Reads],
                 features: Callable[[], Sequence[slots.Contribution]],
                 lent: Lent, *, once: Once | None = None) -> slots.Contribution:
    """The feature as the host is handed it: its cards, its counts and its routes."""
    return replace(linescreens.contribution(), routes=group(read, features, lent, once=once))


def group(read: Callable[[], Reads],
          features: Callable[[], Sequence[slots.Contribution]],
          lent: Lent, *, once: Once | None = None) -> RouteGroup:
    """The routes. ``features`` are all that are handed to the host, this one
    among them, since each adds its cards to the first screen and its actions to
    a stop; it is asked at each request, because they are put together after the
    routes they bring. ``lent`` is what adding a task needs of the Mac. Without ``once`` each
    request makes what it shows."""
    made: Once = once or (lambda make: lambda: make(read()))
    cards = made(lambda reads: slots.cards(features(), reads))
    first = made(lambda reads: linescreens.front(reads, features(), cards()))

    def front(call: Call) -> Answer:
        return Data(first())

    def one(call: Call) -> Answer:
        found = linescreens.project(read(), call.query.get("project", ""), features(), cards())
        return Data(found) if found is not None else Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)

    def more(call: Call) -> Answer:
        side = call.query.get("side", "")
        if side not in (lines.PAST, lines.NEXT):
            return Refused(HTTPStatus.BAD_REQUEST, NO_SIDE)
        reads = read()
        project = reads.project(call.query.get("project", ""))
        if project is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)
        found = lines.more(reads, project, side, call.query.get("from", ""),
                           tasks=slots.there(features(), linescreens.TASK))
        return Data(found) if found is not None else Refused(HTTPStatus.CONFLICT, MOVED)

    def stop(call: Call) -> Answer:
        reads = read()
        known = features()
        found = stopsheet.sheet(reads, call.query.get("key", ""),
                                lambda subject: slots.actions(known, subject, reads),
                                tasks=slots.there(known, linescreens.TASK),
                                leads=lambda opens: slots.leads(known, opens))
        return Data(found) if found is not None else Refused(HTTPStatus.NOT_FOUND, NO_STOP)

    def suggested(call: Call) -> Answer:
        found = linescreens.suggestions(read(), call.query.get("project", ""))
        return Data(found) if found is not None else Refused(HTTPStatus.NOT_FOUND, NO_PROJECT)

    return RouteGroup(FEATURE.id, (
        Endpoint(GET_LINES, front), Endpoint(GET_LINE, one), Endpoint(GET_STOPS, more),
        Endpoint(GET_STOP, stop), Endpoint(GET_SUGGESTIONS, suggested),
        Endpoint(GET_BUDGET, lambda call: Data(budget.budget(read()))),
        *AddingTasks(read, lent).endpoints()))
