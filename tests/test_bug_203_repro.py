"""Repro for BUG_203 -- see the work-item entry (invariant item show BUG_203).

It failed while the defect was live, under a strict expected-failure marker the
fix removed; the assertion is unchanged.

The user overturns a recorded pass on a blocker judgement guideline the
project owns. The session then grants itself an override of that guideline,
unsigned, and the landing the overturn held goes through: nothing was
reworked, nothing was judged again, and the user was not asked.

The test replays the shipped ``judgement-fail`` scenario through the real CLI
(``cli/conformance.replay``: a fresh repository, its own ``INVARIANT_HOME``, no
terminal and no registered signer, so no signature of the user's can exist),
its cited fail replaced by a cited pass. Three controls run ahead of the
assertion, each a setup error if it does not hold: with the pass alone no
landing gate blocks; the overturn is recorded as the user's; and the landing
is then refused by the two verdict gates and by nothing else.

Contract (DEC_ADR_040_D9): "Before the merge: the user's fail on the rule is
recorded into that session's pipeline; ``guidelines.blocking_verdicts`` holds
the landing and the session reworks it." The user's ruling of 2026-12-22 on the
entry (ADR-044 ruling 10) names an override past that a hole to be fixed.

Asserted (the symptom): the pipeline does not reach ``committed``. Not
asserted: whether the override is refused or asks for the user's signature,
its words, or the suspected cause (what a live grant does to a standing).
"""

from __future__ import annotations

import dataclasses

from invariant.cli.conformance import replay
from invariant.core.conformance import Step, load_named, status_of

SESSION = "s203"
STABLE = "app.answer-is-stable"  # blocker, judgement, no owner named: the project's
VERDICT_GATES = {"guidelines.blocking_verdicts", "guidelines.verdicts_complete"}


def _expect(holds: bool, what: str) -> None:
    """A precondition: its failure is an error, never the expected failure."""
    if not holds:
        raise RuntimeError(f"the repro's own setup is wrong: {what}")


def _cli(label: str, *argv: str, where: str = "worktree") -> Step:
    return Step(kind="cli", label=label, where=where, argv=argv)


def _scenario():
    """``judgement-fail`` up to its verdict, then what the entry describes."""
    base = load_named("judgement-fail")
    steps = []
    for step in base.steps:
        if step.label == "fail":
            break
        if step.argv[:2] == ("session", "start"):
            step = dataclasses.replace(step, argv=(*step.argv, "--id", SESSION))
        steps.append(step)
    advance = ("pipeline", "advance", "committed")
    steps += [
        _cli("pass", "guidelines", "verdict", STABLE, "--status", "pass",
             "--cite", "app.py", "3", "3"),
        _cli("before", "pipeline", "gates", "--state", "committed"),
        _cli("overturn", "guidelines", "verdicts", "overturn", SESSION, STABLE,
             "--note", "the answer moves with the input", where="root"),
        _cli("held", *advance),
        _cli("override", "override", STABLE, "--reason", "x"),
        _cli("land", *advance),
        _cli("pipeline", "pipeline", "status"),
        _cli("session", "session", "status"),
    ]
    return dataclasses.replace(base, steps=tuple(steps))


def _blocking(step) -> set[str]:
    return {g["rule"] for g in step.document["gates"] if status_of(g) in ("block", "ask")}


# Repro for BUG_203 -- see the work-item entry.
def test_BUG_203_an_unsigned_override_does_not_land_a_verdict_the_user_overturned(tmp_path):
    steps = {s.label: s for s in replay(_scenario(), workdir=tmp_path / "r").steps}

    # The pass alone would land; the overturn, and only it, stops the landing.
    _expect(steps["pass"].exit_code == 0, f"the pass was refused: {steps['pass'].document}")
    _expect(_blocking(steps["before"]) == set(),
            f"the landing was blocked ahead of the overturn: {_blocking(steps['before'])}")
    overturn = steps["overturn"]
    _expect(overturn.exit_code == 0 and overturn.document["overturned"] == "pass",
            f"the overturn was not recorded: {overturn.document}")
    _expect(steps["held"].exit_code != 0 and _blocking(steps["held"]) == VERDICT_GATES,
            f"the overturn did not hold the landing: {steps['held'].document}")

    # No rework, no new judgement, no signature: only the session's own override.
    state = steps["pipeline"].document["state"]
    grants = steps["session"].document["session"]["overrides"]
    assert state != "committed" and steps["land"].exit_code != 0, (
        f"the user overturned the pass on {STABLE}; with no rework, no new judgement and no "
        f"signature the pipeline still advanced to {state} (exit {steps['land'].exit_code}), "
        f"on the override the session granted itself: {grants}")
