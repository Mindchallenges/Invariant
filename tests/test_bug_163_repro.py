"""Repro for BUG_163 — see the work-item entry.

A chained start whose queue entry carries a user-written brief that talks to
the user first, and whose window is alive and in use, is failed with the
bind-timeout reason at 600 s and triaged.

Fails while the defect is live. When the fix lands, delete the expected-failure
wrapper; the assertion must then pass unchanged.

The harness is BUG_158's (``test_adr_027_chain``): recording hands, an injected
clock, and a fake window that runs ``invariant session start`` if and only if
its first prompt tells it to. The window here is alive on every tick.
"""

from __future__ import annotations

import test_adr_027_chain as base

from invariant.core.queue import Queue
from invariant.oracle import chain
from invariant.oracle.chain import ChainSettings

#: A user-written brief shaped like the one in the entry: it has the window
#: interview the user before any edit and carries no session-start line.
BRIEF = ("Make 'features are plug-ins' a default guideline rule. Interview the "
         "user before writing it; no app-specific content.")


def test_BUG_163_a_brief_start_whose_window_is_alive_is_not_failed_at_the_bind_timeout(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    hands = base.Hands()
    q = Queue()
    q.add("plugin-modularity-default-rule", added_by="user", brief=BRIEF)
    step, holder = base._step(home, hands, chain.Inputs(q, [], ChainSettings()))

    # the user's start (ADR-038 increment 2: the step starts nothing itself)
    started, _ = step.start_now(base.KEY, "demo", "/work/demo",
                                chain.entry_candidate(q.entries[0]), ChainSettings(),
                                base.NOON)
    assert [a["action"] for a in started] == ["started"]
    _, _, label, prompt = next(c for c in hands.calls if c[0] == "start")
    assert prompt == BRIEF  # the window is launched on the brief
    holder["inputs"] = chain.Inputs(Queue(), [], ChainSettings())

    # The window the start opened, alive on every tick while the user works in it.
    window = base._bug_158_window(f"demo-{label}", prompt)
    assert all(h["alive"] is True for h in window["hosts"])

    failures = []
    for at in (base.NOON + 30, base.NOON + 300, base.NOON + 600, base.NOON + 630):
        failures += [(at - base.NOON, a.get("detail")) for a in step.step(base._doc([window]), at)
                     if a["action"] == "failed"]
    triaged = [c for c in hands.calls if c[0] == "fail"]

    assert not failures and not triaged, (
        f"a brief-carrying start with its window alive was failed: {failures}; "
        f"triage queued: {triaged}")
