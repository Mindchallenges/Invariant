"""ADR-046 increment 8: every state a batch can be in, and what the page and the app say of it.

One table: what the running tasks do, none, one or two of them, times what the batch does. Of
each pair the Chain screen (its chip, its first line, what is going on) and the app (the line,
its screen, each stop's sheet, its cards) are read from one ledger, and held to what must be true:
no start is promised where nothing can start, nothing is said to stand still that goes on, an ask
is said on both. No sentence is copied here: what is looked for is what a sentence claims.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field

import pytest
from fresh_reader import FreshReader
from test_adr_027_inc3 import NOW, _doc, _entries, _reader, _usage
from test_adr_046_ledger import (  # noqa: F401
    DUE,
    PAGE_KEY,
    SPENT,
    _row_of,
    _start,
    home,
)
from test_oracle_reads import row as app_row

from invariant.oracle import batch, batchstep, chainstep, linescreens, panel, stopsheet
from invariant.oracle.index import HomeStore

ON, OFF = True, False


@dataclass(frozen=True)
class Does:
    """What one running task does: its start, its session's row, whether it needs the user."""

    asks: bool = False
    start: dict = field(default_factory=dict)
    signals: tuple = ()
    turn: str = "busy"
    alive: bool = True


TASKS = {
    "works": Does(),
    "looks": Does(start={"looks": True}),
    "asks": Does(asks=True, signals=(("waiting", "question"),), turn="waiting"),
    "filed": Does(asks=True, signals=(("waiting", "filed"),)),
    "stuck": Does(asks=True, signals=(("stuck", "reported"),), turn="idle"),
    "reopens": Does(start=DUE, alive=False),
    "spent": Does(asks=True, start=SPENT, alive=False),
    "starts": Does(start={"session": None, "state": "launching", "appeared_epoch": None}),
}


@dataclass(frozen=True)
class Batch:
    """What the batch does, as the step leaves it on the ledger."""

    #: With nothing running: whether the next start comes by itself, soon, with nothing in between.
    soon: bool = False
    #: Whether the user has to do something before anything more starts.
    asks: bool = False
    #: Whether nothing starts beside a task that runs alone.
    alone: bool = False
    #: Whether it is a hold the user has made or a wait that ends when something else does.
    batch: dict = field(default_factory=dict)
    state: dict = field(default_factory=dict)
    weekly: float | None = 40.0
    known: bool = True


def _passed(kind: str) -> dict:
    return {"Q8": {"ref": "a", "kind": kind, "why": "waits"}}


def _held(kind: str, **more) -> Batch:
    return Batch(batch={"next": "Q8", "passed": _passed(batch.NEXT),
                        "hold": {"kind": kind, "why": "waits for that"}}, **more)


#: A task that has landed, with work that goes on in its conversation.
LANDED = {"landed": [{"id": "C9", "entry": "IDEA_9", "ref": "z", "name": "z", "session": "s9",
                      "state": "ongoing", "exit": None}]}
BATCHES = {
    "has a next one": Batch(soon=ON, batch={"next": "Q8", "passed": _passed(batch.NEXT)}),
    "all by hand": Batch(batch={"passed": _passed(batch.BY_HAND)}),
    "a file by hand": Batch(batch={"passed": _passed(batch.TAKEN)}),
    "refused": Batch(batch={"passed": _passed(batch.REFUSED), "refused": {"Q8": "x"}}),
    "by hand and refused": Batch(batch={"passed": {
        **_passed(batch.BY_HAND), "Q9": {"ref": "b", "kind": batch.REFUSED, "why": "x"}}}),
    "room": _held("room", soon=ON), "scan": _held("scan", soon=ON),
    "shared": _held("shared", soon=ON),
    "hours": _held("hours"), "daily_cap": _held("daily_cap"), "machine_cap": _held("machine_cap"),
    "week used up": _held("weekly_usage", weekly=99.0),
    "week unknown": _held("weekly_usage", asks=ON, known=OFF),
    "loosened": _held("unallowed", asks=ON),
    "gave up": Batch(asks=ON, state={"tried": {"entries": {}, "failed": 3}}, batch={
        "next": "Q8", "passed": _passed(batch.NEXT), "hold": {"kind": "failures", "why": "x"}}),
    "gave up, by hand": Batch(asks=ON, state={"tried": {"entries": {}, "failed": 1}}, batch={
        "passed": _passed(batch.BY_HAND), "hold": {"kind": "failures", "why": "x"}}),
    "paused": Batch(asks=ON, state={"paused": {"reason": "x", "by": "user", "since": "t"}},
                    batch={"next": "Q8", "passed": _passed(batch.NEXT)}),
    # The conversation of a task that has landed is not over: nothing waits for that in a batch.
    "a next one, one landed": Batch(soon=ON, state=LANDED, batch={
        "next": "Q8", "passed": _passed(batch.NEXT)}),
    "room, one landed": _held("room", soon=ON, state=LANDED),
    "hours, one landed": _held("hours", state=LANDED),
    "all by hand, one landed": Batch(state=LANDED, batch={"passed": _passed(batch.BY_HAND)}),
    # With nothing running these two are an end that is tried again.
    "finished": Batch(alone=ON, batch={"winding": "finished", "entries": []}),
    "off": Batch(alone=ON, batch={"winding": "off", "passed": _passed(batch.TAKEN)}),
    "off, one landed": Batch(alone=ON, state=LANDED, batch={
        "winding": "off", "passed": _passed(batch.TAKEN)}),
}

RUNS = [(), *((t,) for t in TASKS), *itertools.combinations_with_replacement(TASKS, 2)]


@dataclass
class Said:
    """What both say of one state."""

    chip: dict
    lead: str
    going: str
    line: str
    asked: str
    cards: list
    sheets: dict[str, tuple[str, ...]]
    #: How each stop stands, in the line's own words.
    stops: dict[str, str]

    @property
    def page(self) -> str:
        return f"{self.chip['text']}. {self.lead} {self.going}"

    @property
    def app(self) -> str:
        return " ".join([self.line + ".", self.asked, *(c.says + " " + (c.still or "") for c in self.cards),
                         *(" ".join(means) for means in self.sheets.values()),
                         *(says + "." for says in self.stops.values())])

    @property
    def app_asks(self) -> bool:
        return bool(self.cards) or not self.asked.startswith("No calls for you")


def _read(home, runs: tuple[str, ...], state: Batch) -> Said:  # noqa: F811
    does = [TASKS[t] for t in runs]
    starts = [_start(n, **{"session": f"s{n}", **d.start}) for n, d in enumerate(does, 1)]
    rows = []
    for n, d in enumerate(does, 1):
        if d.start.get("session", "") is None:
            continue
        rows.append({**app_row(f"s{n}", alive=d.alive), **_row_of(n, *d.signals, turn=d.turn),
                     "project": PAGE_KEY, "hosts": app_row(f"s{n}", alive=d.alive)["hosts"]})
    queue = _entries(*((f"IDEA_{n}", {"state": "started", "session": s["session"]})
                       for n, s in enumerate(starts, 1)))
    waiting = "Q8" in {**state.batch.get("passed", {})}
    if waiting:
        queue.next = 8
        queue.add("a", added_by="user")
    if "Q9" in state.batch.get("passed", {}):
        queue.add("b", added_by="user")
    found = {**batchstep.begun(["Q8"], 3, {"how": "mac"}, NOW), **state.batch}
    HomeStore(home).write(chainstep.LEDGER_FILE, {"version": 2, "notices": [], "projects": {
        PAGE_KEY: {"current": starts, "batch": found, **state.state}}})
    document = _doc(rows, key=PAGE_KEY, name="Demo")
    reading = _usage(weekly=state.weekly) if state.known else _usage(weekly=None)
    chains = _reader(home, queue, reading=reading).read(document)
    view = panel.view(document, acting=True, jobs=[], starting=True, chains=chains)
    screen = view["chain"]["projects"][PAGE_KEY]
    reads = FreshReader(lambda: document, lambda _d: chains, ended=lambda key: {}, titles=lambda root: {},
                   clock=lambda: NOW,
                   loosened=lambda: ("chain.weekly_usage_max",) if _loose(state) else ()).read()
    shown = linescreens.project(reads, PAGE_KEY, (linescreens.contribution(),))
    front = linescreens.front(reads, (linescreens.contribution(),))
    stops = (*shown.line.now, *shown.line.next)
    return Said(screen["chips"][0], screen["lead"], " ".join(screen["going_on"][:1]),
                shown.line.says, shown.asked, list(front.waits),
                {s.key: stopsheet.sheet(reads, s.key, lambda _s: ()).means for s in stops},
                {s.key.rpartition(":")[2]: s.says for s in stops})


def _loose(state: Batch) -> bool:
    return (state.batch.get("hold") or {}).get("kind") == "unallowed"


#: What a sentence claims. A start that comes by itself with nothing in between:
SOON = re.compile(r"[Ss]tarting soon|as soon as it can|quiet minutes")
#: that nothing else starts while a task runs, or until it goes on:
NOTHING = re.compile(r"no other (work )?starts|[Nn]othing (else|more|new|here)? ?(here )?starts")
#: that nothing is wanted of the user:
NO_ASK = re.compile(r"Nothing is asked of you|No task asks you|^No calls|No calls for you")


@pytest.mark.parametrize("does", BATCHES)
@pytest.mark.parametrize("runs", RUNS, ids=lambda runs: "+".join(runs) or "none")
def test_what_the_page_and_the_app_say_is_so(home, runs, does):  # noqa: F811
    state, tasks = BATCHES[does], [TASKS[t] for t in runs]
    said = _read(home, runs, state)
    task_asks = any(t.asks for t in tasks)
    # what holds the next start is met when a place is free: with tasks running only a stop,
    # a pause and what holds the whole Mac are said already
    holds_now = not runs or does.startswith("gave up") or does == "paused"

    for told in (said.page, said.app):
        # 1. a start is promised only where one comes by itself
        if runs or not state.soon:
            assert not SOON.search(told), told
        # 2. nothing is said to stand still that goes on
        if runs and NOTHING.search(told):
            still_true = (does == "paused" or (state.alone and len(runs) == 1)
                          or does in ("week unknown", "loosened", "week used up"))
            assert still_true, told
        # and a start that comes by itself is not denied
        if not runs and state.soon:
            assert not NOTHING.search(told), told
    # what is said of one that has landed is so only once one runs at a time again
    waits = "last task has landed" in said.app
    assert waits == (not runs and state.alone and "landed" in state.state), said.app

    # 3. an ask is said where there is one, and none where there is none
    if task_asks:
        assert re.search(r"wait(s)? for you", said.lead), said.lead
        assert re.search("call", said.line, re.IGNORECASE), said.line
        assert not NO_ASK.search(said.lead), said.lead
        assert said.app_asks, said.asked
    elif state.asks and holds_now:
        assert not NO_ASK.search(said.lead) or does == "week unknown", said.lead
        assert does == "paused" or said.app_asks, said.asked
    elif not runs:
        assert NO_ASK.search(said.lead), said.lead
        assert not said.app_asks, said.asked
        assert said.chip["tone"] == "idle" or does == "week used up", said.chip

    # 4. what runs is not said to be nothing, and nothing is not said to run
    assert ("Nothing is running" in said.page) <= (not runs), said.page
    assert ("Nothing under way" in said.app) <= (not any(t.alive for t in tasks)), said.app
    if not runs:
        assert "goes on" not in said.lead or does == "week used up", said.lead
        assert not re.search(r"[1-9] tasks? (under way|running)", said.page + said.app)

    # and next is only the one the batch names; after it is over, the first on the line
    named = said.stops.get("Q8", "").startswith("next to depart")
    assert named <= bool(state.batch.get("next") or state.alone), said.stops

    # 5. the others are said to go on only where there are others
    if len(runs) < 2:
        assert "other tasks go on" not in said.app and "The other one goes on" not in said.lead
    # 6. every sentence is one: filled, and with no word of the engine
    for told in (said.page, said.app):
        assert not re.search(r"[{}]|None|\b(hand_held|winding|by_hand)\b", told), told


def test_a_batch_that_waits_for_a_session_by_hand_says_so(home):  # noqa: F811
    for does in ("all by hand", "a file by hand"):
        said = _read(home, (), BATCHES[does])
        assert said.chip == {"text": "Waiting", "tone": "idle"} and "started by hand" in said.lead
    for does in ("refused", "by hand and refused"):
        assert "by hand" not in _read(home, (), BATCHES[does]).lead


def test_an_end_that_is_tried_again_promises_no_start_and_names_no_running_task(home):  # noqa: F811
    for does in ("finished", "off"):
        said = _read(home, (), BATCHES[does])
        assert said.chip["text"] == "Ending" and "one runs at a time again" in said.lead


def test_beside_one_that_has_landed_what_holds_the_next_is_said(home):  # noqa: F811
    assert _read(home, (), BATCHES["hours, one landed"]).line == "Waiting for its service hours"
    said = _read(home, (), BATCHES["off, one landed"])
    assert said.line == "Waiting for the last task’s conversation"


def test_a_batch_that_gave_up_says_beside_a_running_task_that_a_place_stays_empty(home):  # noqa: F811
    said = _read(home, ("works",), BATCHES["gave up"])
    assert "a free place stays empty" in said.lead
    assert "a task that finishes may still go on to the next" in said.lead
    assert "no free place is filled" in said.app
