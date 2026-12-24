"""Repro for BUG_192 -- see the work-item entry (invariant item show BUG_192).

Fails while the defect is live. When the fix lands, delete the strict
expected-failure markers; the assertions must then pass unchanged.

Observed: a chained hand-over (ADR-038) launched a successor window. The
window ran a diff of the queue file and the session start command in one
shell call; the session registered, but never bound to the window, because
the diff carried a queue entry mentioning "session handoff (" ahead of the
real start line. The hand-over's bind wait then ran out and it ended that
window while it waited on a question to the user; the retry window, busy the
same way, was ended too.

Two symptoms, two tests, each at the tier that sees it, each asserting what
the user saw rather than the suspected cause:

1. The bind. The real hook command (``invariant hook post-tool-use``) gets
   the PostToolUse payload of that shell call, and the session the command
   registered must end up bound to the payload's host session: the binding
   the hand-over's bind wait looks for (``SessionDomain.by_host_session``).
   Contract: docs/architecture/cli.rst, ``invariant session adopt``: "the
   host adapter ... binds a host session by parsing ``session <id> (`` out of
   the stdout of the command that claimed it".

2. The hand-over. The successor windows' lives are driven through the real
   hook command into their real attention records (the activity signal the
   code already keeps: ``prompts``, the ``waiting`` question; oracle/attention).
   The hand-over is the real ``HandOver`` over the composition root's real
   hands (``cli/main._hand_over_hands``), so the bind check and the end of an
   unbound window are the shipped ones; only the choice, the ledger step, the
   launch and the process seams are fakes, so no real process is signalled
   and no window is opened. Requirement: the user's ruling of 2026-12-09 on
   the entry, "The hand-over never ends a busy window". Not asserted: what the
   hand-over does instead (the corrective line typed into the window is the
   design's).
"""

from __future__ import annotations

import json

from test_adr_038_inc1 import Facts, _order, _sessions, project  # noqa: F401 - fixture
from test_oracle_attention import hook, sidecar

from invariant.cli import main as cli_main
from invariant.cli.session_next import HandOver
from invariant.oracle import chain
from invariant.oracle.chain import Candidate
from invariant.oracle.closehost import HostSeams

#: The successor window's host session, as Claude Code names it.
SUCCESSOR_HOST = "host-5ucc-0001"

#: What the successor window's shell call printed: the diff of the queue file
#: first, whose entry text carries "session handoff (", then the real start
#: line. Both in one call, as the window ran them.
QUEUE_DIFF = (
    "diff --git a/docs/queue.json b/docs/queue.json\n"
    "index 1111111..2222222 100644\n"
    "--- a/docs/queue.json\n"
    "+++ b/docs/queue.json\n"
    "@@ -12,3 +12,9 @@\n"
    '+    {"id": "Q7", "ref": "chore: retire session handoff (queue-and-end)",\n'
    '+     "state": "queued"}\n'
)


def test_BUG_192_the_session_start_binds_past_a_decoy_session_line(
    project,  # noqa: F811
):
    session = _sessions(project).start("fix-the-queue")
    started = f"session {session.id} ({session.name}) registered\n  next: ..."

    code, _out = hook(
        "post-tool-use",
        {
            "session_id": SUCCESSOR_HOST,
            "tool_name": "Bash",
            "tool_input": {
                "command": "git diff docs/queue.json && invariant session start fix-the-queue"
            },
            "tool_response": {"stdout": QUEUE_DIFF + started, "stderr": ""},
        },
    )
    assert code == 0, "the hook itself failed; nothing about the bind is proved"

    bound = _sessions(project).by_host_session(SUCCESSOR_HOST)
    assert bound is not None and bound.id == session.id, (
        f"session {session.id} registered in the window's shell call, yet the "
        f"window's host session {SUCCESSOR_HOST} is bound to "
        f"{bound.id if bound is not None else 'no session'}: the hand-over's bind "
        "wait would never see it bound"
    )


# -- the hand-over ends a busy window -------------------------------------------------------------


#: The two windows the hand-over launches (the first and the retry): pid ->
#: host session. Fake pids; no real process is touched.
WINDOWS = {7701: "host-5ucc-0701", 7702: "host-5ucc-0702"}


def _busy(host_id: str) -> None:
    """A successor window at work, through the real hooks: its chained
    prompt, a tool it ran, then a question to the user it is waiting on. It
    never runs session start, so it never binds."""
    base = {"session_id": host_id}
    hook("user-prompt-submit", {**base, "prompt": "Run Q1 IDEA_1 for this project."})
    call = {**base, "tool_name": "Bash", "tool_input": {"command": "git status"}}
    hook("pre-tool-use", call)
    hook("post-tool-use", {**call, "tool_response": {"stdout": "on branch master"}})
    hook("pre-tool-use", {**base, "tool_name": "AskUserQuestion",
                          "tool_input": {"questions": [{"question": "Which option?"}]}})


class _Step:
    """The chain ledger step and its launch: recorded, opening no window."""

    #: No batch is on (ADR-046 D7).
    beside = None

    def __init__(self) -> None:
        self.pids = list(WINDOWS)
        self.calls: list[tuple] = []
        self.hands = type("Hands", (), {"start": self.start})()

    def start(self, key, label, prompt, entry=None):
        pid = self.pids.pop(0)
        self.calls.append(("start", pid))
        return {"name": f"demo-IDEA_1-{pid}", "pid": pid}

    def settled_inputs(self, key, name, root, session, now):
        return chain.read_inputs(root)

    def session_start(self, key, name, root, candidate, settings, session_id, now):
        return {"id": "C1", "entry": candidate.entry, "reserved": True}

    def session_launched(self, key, claim, opened, now, error=None):
        self.calls.append(("launched", opened and opened["pid"], error))

    def session_bound(self, key, claim, session):
        self.calls.append(("bound", session))

    def session_failed(self, key, claim, reason, now, detail=None):
        self.calls.append(("failed", reason))


def test_BUG_192_the_hand_over_never_ends_a_busy_successor_window(
    project, monkeypatch,  # noqa: F811
):
    finished = _sessions(project).start("finished").id
    for host_id in WINDOWS.values():
        _busy(host_id)
        record = json.loads(sidecar(project, host_id).read_text())
        # The activity the code already records for the window: busy by the
        # ruling's own terms (it prompted, ran a tool, waits on the user).
        assert record["prompts"] == 1 and (record["waiting"] or {}).get("kind") == "question"

    terminated: list[int] = []
    seams = HostSeams(
        records=list,
        facts=lambda pid: Facts(is_host=True, start="S", tty="ttys009"),
        alive=lambda pid: pid not in terminated,
        terminate=terminated.append,
        in_terminal=lambda pid: True,
        close_tab=lambda tty: ("closed_tab", ""),
        self_closing=lambda pid: True,
        sleep=lambda seconds: None,
    )
    step = _Step()
    monkeypatch.setattr(cli_main, "_oracle_host_seams", lambda: seams)
    monkeypatch.setattr(cli_main, "_hand_over_probe", lambda: WINDOWS.get)
    monkeypatch.setattr(cli_main, "_oracle_chain_step", lambda index, notifier: step)

    order = _order(root=str(project), session_id=finished, pid=None, host=None,
                   prompts=None, end=True, final=False)
    hands, bind_wait = cli_main._hand_over_hands(order)
    hands.parts.alive = lambda pid: pid not in terminated
    candidate = Candidate("queue", "IDEA_1", entry="Q1")
    hands.choose = lambda order: chain.Verdict(
        "start", mode="auto", candidate=candidate, reasons=["the queue's head is Q1"])

    clock = {"now": 0.0}

    def sleep(seconds):
        clock["now"] += seconds

    result = HandOver(order, hands, bind_wait=bind_wait, poll=5,
                      clock=lambda: clock["now"], sleep=sleep).run()

    assert ("start", 7701) in step.calls and clock["now"] >= bind_wait, (
        "the bind wait never ran out on a launched window; nothing is proved"
    )
    assert terminated == [], (
        "the successor windows were busy (prompted, ran a tool, waiting on a question "
        f"to the user) and never bound, yet the hand-over ended {terminated!r}: "
        f"outcome={result.outcome!r}, said={hands.parts.said!r}"
    )
