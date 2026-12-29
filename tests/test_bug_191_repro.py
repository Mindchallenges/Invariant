"""Repro for BUG_191 -- see the work-item entry (invariant item show BUG_191).

Fails while the defect is live. When the fix lands, delete the strict
expected-failure markers; the assertions must then pass unchanged.

Observed (2026-12-09): a finished session's hand-over (ADR-038) launched the
queue's next entry; the successor never bound, the hand-over marked the entry
failed after two tries and ended. Runnable entries stayed queued, nothing
started them and nothing told anyone to, and the oracle page offered no way
to start the idle chain; only the CLI's ``oracle chain start`` did.

Two symptoms, two tests, each asserting what the user saw, not the suspected
cause:

1. The stall. The real ``session teardown`` of a chained session schedules
   the hand-over; the real ``HandOver`` runs over the composition root's real
   hands (``cli/main._hand_over_hands``), the real chain step and its ledger,
   and the real queue. Only the window launch, the host's per-process records
   (so the successors never bind), the process seams, the typer and the
   usage limits are fakes: no window opens, nothing is typed or signalled.
   Then one real oracle tick (``ChainStep.step``) sees the finished window
   still open. Requirement (the entry's Expected, the user's ruling): "A failed
   hand-over does not leave runnable queued entries with no driver: the chain
   either carries on to another runnable entry or surfaces plainly that it is
   idle and needs a start." Contract: ADR-038 ruling 9, "The goal is always
   have one session open on the project", and D8, a waiting window is told of
   runnable work. Asserted: the runnable entry is launched, or a line the user
   or a live window is told names it or the chain's start. Not asserted: which
   of those, or who does it (the hand-over or the oracle's tick).

2. The page. The chain as the phone reads it (``oracle/chainview``'s
   ``ChainReader``, the source of ``/api/state``'s chain and of every chain
   button the panel draws) and the step a button runs (``chainview.derive``),
   for the state the failed hand-over left: nothing followed, not paused, the
   finished window kept, one runnable auto entry queued. Requirement: the
   user's ruling 2 on the entry, "The user expects to be able to start or run
   a project's idle chain from the oracle page"; ADR-038 ruling 1, "Starting
   the chain for a project (``oracle chain start``, or the phone's button)".
   Asserted: some offered action runs ``invariant oracle chain start`` for the
   project. Not asserted: the action's name, its argument or its words.
"""

from __future__ import annotations

import json
import time
from dataclasses import replace

from chain_shape import only
from test_adr_038_inc1 import (  # noqa: F401 - fixture
    Facts,
    FixedCloser,
    _domain,
    _landed_session,
    project,
)

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.cli.session_next import HandOver
from invariant.core.manifest import Manifest
from invariant.core.queue import Queue
from invariant.oracle import chainstep, chainview
from invariant.oracle.closehost import HostSeams
from invariant.oracle.usage import PlanUsage

#: The finished session's window: its pid, host session and tab.
FINISHED_PID = 4242
FINISHED_HOST = "host-1"
FINISHED_TTY = "ttys009"


def test_BUG_191_a_failed_hand_over_leaves_the_runnable_entry_with_a_driver(
    project, monkeypatch,  # noqa: F811
):
    # The queue: Q1 the finished session's own entry, Q2 the one the hand-over
    # takes (it will never bind), Q3 runnable and waiting on nothing.
    queue = _domain(project)
    queue.add("finished-work", brief="the finished work")
    queue.add("never-binds", brief="the successor that never binds")
    queue.add("left-runnable", brief="runnable, left on the queue")
    sid = _landed_session(project, monkeypatch, host=FINISHED_HOST)
    queue.mark("Q1", "started", session=sid)
    assert main(["session", "brief", "met", "--id", sid]) == 0

    manifest = Manifest.locate(project)
    key = str(manifest.state_root)
    home = cli_main._project_index().home
    now = time.time()
    # The ledger follows the finished session's chained start, as it did.
    chainstep.HomeStore(home).write(chainstep.LEDGER_FILE, {
        "version": 1, "next": 2, "notices": [],
        "projects": {key: {
            "current": {"id": "C1", "state": "running", "source": "queue",
                        "ref": "finished-work",
                        "entry": "Q1", "mode": "auto", "name": "demo-finished-work",
                        "pid": FINISHED_PID, "session": sid, "by": "user",
                        "at": "2026-12-09T09:00:00+00:00", "at_epoch": now - 3600},
            "starts": [{"id": "C1", "ref": "finished-work", "entry": "Q1", "mode": "auto",
                        "by": "user", "session": sid, "outcome": None,
                        "at": "2026-12-09T09:00:00+00:00", "day": "2026-12-09"}],
        }}})

    # The final teardown, as the session ran it: it schedules the hand-over.
    closer = FixedCloser(pid=FINISHED_PID)
    monkeypatch.setattr(cli_main, "_landing_closer", lambda kind: closer)
    assert main(["session", "teardown", "--id", sid]) == 0
    order = closer.scheduled[0]
    assert order.end and order.final, "the teardown scheduled no chained hand-over"

    # The fakes: windows that open but never bind, a tab, a typer, no usage hold.
    launched: list[str | None] = []
    pids = iter(range(7701, 7799))

    def start(key, label, prompt, entry=None):
        launched.append(entry)
        return {"name": f"demo-{label}-{len(launched)}", "pid": next(pids)}

    typed: list[str] = []

    def typer(tty, line):
        typed.append(line)
        return "typed", ""

    real_hands = cli_main._real_chain_hands
    monkeypatch.setattr(cli_main, "_oracle_plan_usage", lambda index: lambda: PlanUsage(
        weekly=10.0, weekly_resets_at=None, five_hour=1.0, five_hour_resets_at=None,
        read_at=time.time() - 60))
    monkeypatch.setattr(cli_main, "_chain_typer", lambda: typer)
    monkeypatch.setattr(cli_main, "_chain_hands",
                        lambda index: replace(real_hands(index), start=start))
    monkeypatch.setattr(cli_main, "_hand_over_probe", lambda: (lambda pid: None))
    monkeypatch.setattr(cli_main, "_hand_over_limits", lambda manifest, session_id: {
        "paused": None, "usage": None, "started_today": 0, "machine_live": 0,
        "machine_cap": None})
    terminated: list[int] = []
    monkeypatch.setattr(cli_main, "_oracle_host_seams", lambda: HostSeams(
        records=list, facts=lambda pid: Facts(is_host=True, start="S", tty=FINISHED_TTY),
        alive=lambda pid: pid not in terminated, terminate=terminated.append,
        in_terminal=lambda pid: True, close_tab=lambda tty: ("closed_tab", ""),
        self_closing=lambda pid: True, sleep=lambda seconds: None))

    hands, bind_wait = cli_main._hand_over_hands(order)
    clock = {"now": 0.0}

    def sleep(seconds):
        clock["now"] += seconds

    result = HandOver(order, hands, bind_wait=bind_wait, poll=5,
                      clock=lambda: clock["now"], sleep=sleep).run()

    states = {e.id: e.state for e in queue.list().entries}
    assert launched[:1] == ["Q2"] and states["Q2"] == "failed", (
        f"the precondition did not hold: the hand-over was to take Q2 and mark it failed "
        f"(launched {launched!r}, queue {states!r}, outcome {result.outcome!r})"
    )
    assert states["Q3"] == "queued", f"Q3 is no longer runnable: {states!r}"

    # The oracle's next ticks see the finished window still open.
    step = hands.parts.step
    document = {"projects": [{
        "project": {"key": key, "name": "demo", "root": str(project)},
        "rows": [{"kind": "host", "hosts": [{
            "alive": True, "current": True, "host_session_id": FINISHED_HOST,
            "pid": FINISHED_PID, "launched_name": "demo-finished-work", "tty": FINISHED_TTY}]}],
    }]}
    for tick in (1, 2):
        step.step(document, time.time() + tick)

    notices = [n.message for n in cli_main._oracle_notifier().sent]
    told = typed + notices
    carried_on = "Q3" in launched
    surfaced = [line for line in told if "Q3" in line or "chain start" in line]
    ledger = json.loads((home / "oracle" / "chain.json").read_text())["projects"][key]
    assert carried_on or surfaced, (
        "the hand-over's successor Q2 never bound and was marked failed; Q3 left-runnable is "
        "still queued and runnable, yet nothing launched it and nothing the user or a live "
        "window was told names it or the chain's start: the chain is left with no driver. "
        f"Launched {launched!r}; queue {states!r}; hand-over outcome {result.outcome!r}; "
        f"chain follows {ledger.get('current')!r}; kept windows "
        f"{[(k.get('name'), k.get('why')) for k in ledger.get('kept') or []]!r}; "
        f"typed {typed!r}; notices {notices!r}"
    )


# -- the oracle page has no start for an idle chain -----------------------------------------------


def test_BUG_191_the_oracle_page_offers_a_start_for_an_idle_chain(tmp_path):
    home = tmp_path / "oracle-home"
    home.mkdir()
    key, root = "/state/demo", "/work/demo"
    now = 1_796_000_000.0
    # What the failed hand-over left: Q1 failed, Q2 queued (auto, waiting on
    # nothing), the chain following nothing and not paused, the finished
    # window kept open beside it.
    queue = Queue()
    queue.add("IDEA_1", added_by="user")
    queue.add("IDEA_2", added_by="user")
    queue.mark("Q1", "failed", reason="no invariant session was bound to the hand-over's "
                                      "window, twice")
    chainstep.HomeStore(home).write(chainstep.LEDGER_FILE, {
        "version": 1, "next": 3, "notices": [],
        "projects": {key: {
            "current": None, "paused": None, "landed": None,
            "kept": [{"id": "C1", "entry": "Q0", "ref": "IDEA_0", "name": "demo-IDEA_0",
                      "pid": 4242, "session": "s0", "why": "unbound", "tty": "ttys009",
                      "gone_since_epoch": None}],
        }}})
    reader = chainview.ChainReader(
        home, usage=lambda: PlanUsage(weekly=10.0, weekly_resets_at=None, five_hour=1.0,
                                      five_hour_resets_at=None, read_at=now - 60),
        cap=lambda: 95, clock=lambda: now, queues=lambda r: queue,
        titles=lambda r, ref: None)
    document = {"now": now, "projects": [
        {"project": {"key": key, "name": "demo", "root": root}, "rows": []}]}

    read = reader.read(document)
    state = read["projects"][key]
    assert state["error"] is None and only(state["current"]) is None and not state["paused"]
    assert state["queued"] == ["Q2"], f"the precondition did not hold: {state['queued']!r}"

    starts = []
    for offer in state["offered"]:
        derived = chainview.derive(read, document, offer["key"], home)
        if (isinstance(derived, chainview.Derived)
                and derived.argv[:4] == ("invariant", "oracle", "chain", "start")
                and key in derived.argv):
            starts.append(derived.argv)
    assert starts, (
        f"the chain of demo follows nothing, is not paused and has Q2 IDEA_2 queued and "
        f"runnable (status {state['status']!r}), yet the oracle page offers no action that "
        f"starts it; offered: {[(o['action'], o['arg']) for o in state['offered']]!r}"
    )
