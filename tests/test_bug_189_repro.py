"""Repro for BUG_189 -- see the work-item entry (invariant item show BUG_189).

The fix (ADR-042 increment 1) deleted the strict expected-failure marker;
the assertion is unchanged. Its setup gained the teardown's ``PostToolUse``
in the agent that carried it, the evidence the fix reads (ADR-042 D1).

Observed: a chained session finished, its teardown carried by an agent the
session had dispatched; the hand-over (ADR-038) launched the successor, saw it
bound, and then did not end the finished Claude: the landing's outcome was
``asked``, and that Claude stayed alive for hours. Nobody typed in the window.
Across the managed projects' landing records since ADR-038, every ``asked``
outcome is a landing whose teardown ran in an agent the background ledger did
not hold at the landing, and in each the attention record's prompt count rose
by one within a minute of the teardown, which is when that agent hands back.

Asserted: the contract of ADR-038 D6 and ruling 10, and of the landing
closer's guard (docs/architecture/overview.rst, ``cli/host_close``): once the
successor is bound the hand-over ends the finished window's ``claude``
(``end_then_close_tab``), and it asks instead only "when the person typed into
the window after its landing".

The window's life is driven through the real hook command (``invariant
hook``) into the real attention record: the chained launch's prompt, the
landing stamped from that record, then the hand-back of the agent that ran
the teardown, in the form the hook receives it (BUG_167's enqueued form). The
hand-over is the real ``HandOver`` with recorded hands for the launch and the
bind, and its end step is the real ``host_close.end_landed_window`` reading
that attention record; only the process seams are fakes, so no real process
is signalled.

The test asserts the symptom -- whether the hand-over ended the finished
Claude -- not the suspected cause (how the attention record counts a hand-back
from an agent the ledger does not hold).
"""

from __future__ import annotations

import json

from test_adr_038_inc1 import Facts, FakeHands, _order, _run
from test_bug_167_repro import HAND_BACK_AS_ENQUEUED
from test_oracle_attention import (  # noqa: F401 - governed is a fixture
    AGENT_ID,
    HOST,
    governed,
    hook,
    sidecar,
)

from invariant.cli import host_close
from invariant.oracle.closehost import HostSeams

#: The finished window's ``claude``: a fake pid; no real process is touched.
FINISHED_CLAUDE = 4242


class EndingHands(FakeHands):
    """Recorded hands for every step but the end, which is the real one."""

    def __init__(self, window: host_close.WindowSeams, **kwargs):
        super().__init__(**kwargs)
        self.window = window

    def end_window(self, order):
        self.calls.append(("end",))
        return host_close.end_landed_window(order.pid, order.host, order.prompts, self.window)


def _window(project, terminated: list[int]) -> host_close.WindowSeams:
    """The real attention reader over the project; fake process facts and signal."""
    host = HostSeams(
        records=list,
        facts=lambda pid: Facts(is_host=True, start="S", tty="ttys009"),
        alive=lambda pid: pid not in terminated,
        terminate=terminated.append,
        in_terminal=lambda pid: True,
        close_tab=lambda tty: ("closed_tab", ""),
        self_closing=lambda pid: True,
        sleep=lambda seconds: None,
    )

    def attention(host_id):
        path = sidecar(project, host_id)
        return json.loads(path.read_text()) if path.exists() else None

    return host_close.WindowSeams(host=host, attention=attention)


def test_BUG_189_a_bound_successor_ends_the_finished_claude_nobody_typed_in(
    governed,  # noqa: F811
):
    base = {"session_id": HOST}
    # The chained launch's prompt: the only prompt this window ever gets.
    hook("user-prompt-submit", {**base, "prompt": "Run Q1 IDEA_1 for this project."})
    hook("stop", base)
    record = json.loads(sidecar(governed).read_text())
    # The landing's stamp: the record as the teardown reads it. Nothing is in
    # the background ledger, as on every landing that ended in `asked`.
    assert (record["prompts"], record["background"] or {}) == (1, {})
    stamp = record["prompts"]

    # The teardown's shell call ran in the agent that hands back below: its
    # PostToolUse carries that agent's id, as on every landing whose carrier
    # is a task (ADR-042 D1). It follows the stamp, which the teardown took.
    hook("post-tool-use", {**base, "agent_id": AGENT_ID, "tool_name": "Bash",
                           "tool_input": {"command": "invariant session teardown --id s1"},
                           "tool_response": {"stdout": "session s1 torn down\n",
                                             "stderr": "", "interrupted": False}})

    # The agent that ran the teardown hands back to the window, after the
    # landing. The person types nothing.
    hook("user-prompt-submit", {**base, "prompt": HAND_BACK_AS_ENQUEUED})

    terminated: list[int] = []
    hands = EndingHands(_window(governed, terminated))
    result, _clock = _run(hands, _order(pid=FINISHED_CLAUDE, host=HOST, prompts=stamp,
                                        end=True, final=True))

    assert result.session == "s2", "the successor is bound"
    assert (result.outcome, terminated) == ("ended", [FINISHED_CLAUDE]), (
        "the successor is bound and nobody typed in the finished window, yet the "
        f"hand-over did not end its claude: outcome={result.outcome!r}, "
        f"signalled={terminated!r}, said={result.lines!r}"
    )
