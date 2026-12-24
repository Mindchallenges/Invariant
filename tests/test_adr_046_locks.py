"""ADR-046 D13, I7: the locks of the ledger, the queue and the shared files are taken in that
order, and none of them while another record's lock is held.

Every lock goes through ``JsonStore.lock``, so what one thread holds when it takes a further one
is written down there while the real routes run. A route that turns the order round fails here,
where in a project two processes would wait for each other until both give up.
"""

from __future__ import annotations

import contextlib
import dataclasses
import threading
from pathlib import Path

import pytest
from batch_project import BODY, Batch, with_line
from test_adr_027_chain import (  # noqa: F401 - autouse
    _fresh_usage,
    _scan_without_a_probe,
)
from test_adr_038_inc2 import _host, _row
from test_adr_046_told import Chain, quiet, turn

from invariant.cli import main as cli
from invariant.core.store import JsonStore
from invariant.oracle.chain import Candidate, ChainSettings

LEDGER, QUEUE, SHARING = "chain", "queue", "sharing"
ORDER = {LEDGER: 1, QUEUE: 2, SHARING: 3}
SHARED = "shared.py"


class Nested:
    """Which lock was taken while which others were held."""

    def __init__(self) -> None:
        self.held = threading.local()
        self.pairs: set[tuple[str, str]] = set()

    def watch(self, monkeypatch) -> Nested:
        lock = JsonStore.lock

        @contextlib.contextmanager
        def watched(store, rel, *args, **kwargs):
            stack = self.held.__dict__.setdefault("stack", [])
            name = Path(rel).stem if Path(rel).parent.name in ("", ".", "oracle") else rel
            self.pairs |= {(outer, name) for outer in stack}
            with lock(store, rel, *args, **kwargs):
                stack.append(name)
                try:
                    yield
                finally:
                    stack.pop()

        monkeypatch.setattr(JsonStore, "lock", watched)
        return self

    def wrong(self) -> list[tuple[str, str]]:
        """The pairs that break the order: one of the three taken inside a later one, or
        inside a record's lock that stands alone; anything inside the shared files'."""
        return sorted((outer, inner) for outer, inner in self.pairs
                      if outer == SHARING
                      or (inner in ORDER and ORDER[inner] <= ORDER.get(outer, 9)))


@pytest.fixture
def nested(monkeypatch):
    return Nested().watch(monkeypatch)


@pytest.mark.parametrize(("outer", "inner", "breaks"), [
    ("oracle/chain.json", "queue.json", False), ("queue.json", "sharing.json", False),
    ("oracle/chain.json", "sharing.json", False),
    ("sharing.json", "queue.json", True), ("sharing.json", "oracle/chain.json", True),
    ("queue.json", "oracle/chain.json", True), ("sessions/s1.json", "sharing.json", True),
    ("pipelines/s1.json", "queue.json", True), ("landing.json", "sharing.json", True),
    ("sharing.json", "sessions/s1.json", True), ("queue.json", "registry.json", False)])
def test_the_watch_sees_an_order_that_is_turned_round(tmp_path, nested, outer, inner, breaks):
    store = JsonStore(tmp_path)
    with store.lock(outer), store.lock(inner):
        pass
    assert bool(nested.wrong()) is breaks


@pytest.fixture
def batch(tmp_path, monkeypatch, nested):
    return Batch(tmp_path, monkeypatch)


def test_what_a_session_runs(batch, nested):
    a, b = batch.task("numbers", "numbers.py"), batch.task("parts", "parts.py")
    batch.edits(a, SHARED, with_line(BODY, 2, "a"))
    batch.edits(b, "other.py", BODY + "b\n")
    batch.ask(b, SHARED)
    batch.edits(b, SHARED, with_line(BODY, 15, "b"))
    batch.patched(b, "offer")
    turn(batch, a)
    batch.patched(a, "apply", "P1")
    batch.ask(a, "other.py")
    batch.patched(b, "withdraw", "P2")
    batch.must(b, "session", "status")
    batch.run(b, "session", "turn")
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.lands(a)
    batch.must(batch.root, "session", "teardown", "--id", batch.sid(a), "--force")
    batch.must(b, "session", "transition", "abandoned", "--reason", "x")
    batch.ctx.sharing.close()
    assert nested.wrong() == []


@pytest.mark.parametrize("answer", [("free.py",), (SHARED,), ("--unknown", "--why", "x")])
def test_session_parts(batch, nested, answer):
    a = batch.task("numbers", "numbers.py")
    batch.edits(a, SHARED, BODY + "a\n")
    entry = batch.queued("look")
    batch.must(batch.root, "queue", "parts", entry, "x.py")
    batch.must(batch.root, "queue", "parts", entry, "--clear")
    sid = batch.started(entry)
    batch.run(batch.root, "session", "parts", "--id", sid, "--wait", "0", *answer)
    assert (QUEUE, SHARING) in nested.pairs
    assert nested.wrong() == []


def test_the_chain_step_a_start_a_hand_over_and_the_ends(batch, nested, tmp_path):
    chain = Chain(batch, tmp_path)
    first, second = batch.queued("numbers", "numbers.py"), batch.queued("look")
    chain.begins(first)
    batch.must(batch.root, "session", "start", f"numbers-{first}", "--id", "sn")
    [start] = chain.followed()
    row = _row("sn", hosts=[_host(name=start["name"], pid=start["pid"])])
    chain.tick(row)
    tree = batch.isolated("sn")
    batch.edits(tree, SHARED, BODY + "n\n")
    other = batch.by_hand("hand")
    batch.ask(other, SHARED)
    chain.tick(quiet(batch, tree))
    batch.must(tree, "session", "transition", "abandoned", "--reason", "x")
    # The hand-over settles its own start and reserves the next one, which looks.
    chain.step.session_start(chain.key, "example", str(batch.root),
                             Candidate("queue", "look", entry=second), ChainSettings(), "sn",
                             chain.now)
    batch.must(batch.root, "session", "start", f"look-{second}", "--id", "sl")
    batch.run(batch.root, "session", "parts", "look.py", "--id", "sl", "--wait", "0")
    chain.step.drop_done(chain.key, second, "by hand")
    chain.tick()
    assert {(LEDGER, QUEUE), (LEDGER, SHARING)} <= nested.pairs
    assert nested.wrong() == []


def test_a_yield_by_the_user(batch, nested, tmp_path):
    chain = Chain(batch, tmp_path)
    entry = batch.queued("numbers", "numbers.py")
    chain.begins(entry)
    batch.must(batch.root, "session", "start", f"numbers-{entry}", "--id", "sn")
    [start] = chain.followed()
    chain.tick(_row("sn", hosts=[_host(name=start["name"], pid=start["pid"])]))
    chain.step.yield_start(chain.key, "example", str(batch.root), None, None)
    batch.must(batch.root, "session", "transition", "abandoned", "--reason", "x", "--id", "sn")
    chain.tick()
    assert batch.ctx.sharing.look() is None  # no task in it runs, and no batch is on the ledger
    assert nested.wrong() == []


def _batch_step(batch, nested, tmp_path):
    """The step over a batch that ``oracle chain parallel`` switches on, with the real queue read."""
    from invariant.core.room import NORMAL, Reading
    from invariant.oracle import batchswitch
    from invariant.oracle import chain as decides

    chain = Chain(batch, tmp_path)
    chain.step.reader = decides.read_inputs
    chain.step.settings = decides.read_settings
    index = cli._project_index()
    chain.step.hands = dataclasses.replace(
        chain.step.hands, room=lambda: Reading(0.1, NORMAL), look=lambda key: {"rows": []},
        start=lambda key, label, prompt, entry: {"name": f"w-{entry}", "pid": 70 + int(entry[1:])},
        share=lambda key: cli._project_sharing(index, key).switch_on())
    return chain, batchswitch.Switches(chain.step.beside, chain.step.begin_files, chain.key,
                                       "example", str(batch.root), 16)


@pytest.mark.parametrize("last", ["hands over", "leaves", "is switched off"])
def test_a_batch_from_its_switch_on_to_its_end(tmp_path, monkeypatch, nested, last):
    batch = Batch(tmp_path, monkeypatch, on=False)
    chain, switches = _batch_step(batch, nested, tmp_path)
    first, second = batch.queued("numbers", "numbers.py"), batch.queued("look")
    third = batch.queued("same", "numbers.py")
    by = {"how": "mac"}
    plan = switches.plan(None, 2, cli._project_sharing(cli._project_index(), chain.key), chain.now)
    switches.switch_on(plan, None, by, chain.now)
    chain.tick()  # the fill: a start in a free place
    assert [s["entry"] for s in chain.followed()] == [first]
    chain.begins(second)  # by hand: it looks
    batch.must(batch.root, "session", "start", f"numbers-{first}", "--id", "sn")
    batch.must(batch.root, "session", "start", f"look-{second}", "--id", "sl")
    rows = [_row(sid, hosts=[_host(name=start["name"], pid=start["pid"])])
            for sid, start in zip(("sn", "sl"), chain.followed(), strict=True)]
    chain.tick(*rows)
    fourth = batch.queued("late", "late.py")
    switches.add(switches.added([fourth]), by, chain.now)
    switches.set_limit(3, by)
    for sid in ("sl", "sn") if last != "is switched off" else ("sl",):
        batch.must(batch.root, "session", "transition", "abandoned", "--reason", "x", "--id", sid)
    beside, where = chain.step.beside, (chain.key, "example", str(batch.root))
    if last == "is switched off":
        assert switches.switch_off(chain.now)["winding"] == "off"
        chain.step.drop_done(chain.key, first, "by hand")
        chain.tick()
    elif last == "hands over":
        verdict = beside.next_for(*where, "sn", chain.now, None)
        chain.step.session_start(*where, verdict.candidate, ChainSettings(), "sn", chain.now)
    else:
        assert beside.leaves(*where, "sl", chain.now) is True
        chain.step.drop_done(chain.key, first, "by hand")
        for entry in (second, third, fourth, first):
            batch.must(batch.root, "queue", "done", entry, "--reason", "enough")
        beside.leaves(*where, "sn", chain.now)
        assert batch.ctx.sharing.look() is None, "the last one ended the batch"
    assert {(LEDGER, QUEUE), (LEDGER, SHARING)} <= nested.pairs
    assert nested.wrong() == []
