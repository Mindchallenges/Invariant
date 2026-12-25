"""The lines' four routes (ADR-045 I5): every project's line, one project's
screen, more stops of one side, and one stop's sheet.

Part of the feature ``oracle-queues``. Which stops there are and what is said
of each are ``lines``', ``linescreens``' and ``stopsheet``'; here a request is
matched to one of them, and what is no longer there is said in one sentence.
It is the feature's entry in the engine: :func:`contribution` is all the
command line takes of it.
Pure routing over the reads, so no pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from http import HTTPStatus

from . import lines, linescreens, slots, stopsheet
from .contract.lines import FEATURE, GET_LINE, GET_LINES, GET_STOP, GET_STOPS
from .reads import Reads
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup

NO_PROJECT = "This project is not registered on this Mac any more."
NO_STOP = "This task is not on the line any more."
MOVED = "The line has changed since you looked. Look again."
NO_SIDE = "What was asked for could not be read."


def contribution(read: Callable[[], Reads],
                 features: Callable[[], Sequence[slots.Contribution]]) -> slots.Contribution:
    """The feature as the host is handed it: its cards, its counts and its routes."""
    return replace(linescreens.contribution(), routes=group(read, features))


def group(read: Callable[[], Reads],
          features: Callable[[], Sequence[slots.Contribution]]) -> RouteGroup:
    """The routes. ``features`` are all that are handed to the host, this one
    among them, since each adds its cards to the first screen and its actions to
    a stop; it is asked at each request, because they are put together after the
    routes they bring."""
    def front(call: Call) -> Answer:
        return Data(linescreens.front(read(), features()))

    def one(call: Call) -> Answer:
        found = linescreens.project(read(), call.query.get("project", ""), features())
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
                                talk=lambda key: slots.conversation(known, key))
        return Data(found) if found is not None else Refused(HTTPStatus.NOT_FOUND, NO_STOP)

    return RouteGroup(FEATURE.id, (Endpoint(GET_LINES, front), Endpoint(GET_LINE, one),
                                   Endpoint(GET_STOPS, more), Endpoint(GET_STOP, stop)))
