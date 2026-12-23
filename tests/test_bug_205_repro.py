"""Repro for BUG_205 -- see the work-item entry (invariant item show BUG_205).

A session's pipeline reaches ``committed`` with every owed verdict passing. The
base branch then changes a line one of those verdicts cites, and the session
takes the base in with ``session sync``. The verdict no longer holds, and
``session review`` and ``session merge`` land the work all the same: nobody
judged the code that landed.

The cited line is one the session did not write. ``answer()`` returns a number
plus ``offset()``: the session changes the number, and its pass on "the answer
is the same on every call" cites the changed line and the line ``offset()``
returns, on which the pass rests as much. The base branch makes ``offset()``
answer by the clock. The two edits do not touch, so the rebase is clean, the
fixture's tests stay green, and the rule the pass answered is no longer kept.

The tests replay the shipped ``judgement-fail`` scenario through the real CLI
(``cli/conformance.replay``: a fresh repository and worktree, its own
``INVARIANT_HOME``), its cited fail replaced by a cited pass. The preconditions
raise, so none of them can pass for the expected failure.

Contract (DEC_ADR_046_D17): after a sync a verdict is carried over when, "for
every file it cites, the session's own change is the same as before and every
cited line still reads the same, wherever it has moved to [...] Else it is
stale and the rule is judged again", and the verdict gate is asked where a
session is reviewed and where it is merged.

Asserted (the symptom): the landing is refused, at the review and at the merge,
and the refusal names the verdict gate. Not asserted: the suspected cause
(which gates the session machine lists), nor how a sync keeps its account.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io

from invariant.cli.conformance import replay
from invariant.cli.main import main
from invariant.core.conformance import Step, load_named

SESSION = "s205"
STABLE = "app.answer-is-stable"  # blocker, judgement, scope: diff
VERDICT_GATE = "guidelines.blocking_verdicts"

BASE = """\
# The answer to the question.
def answer():
    return 41 + offset()


# What the answer is moved by.
# It is one number, whatever else has run.


def offset():
    return 0
"""
OURS = BASE.replace("return 41", "return 42")
# The base branch's edits, neither near the session's: one changes the cited
# line where it stands, the other only moves it down.
CITED_LINE_CHANGED = BASE.replace("return 0", 'return __import__("time").time_ns() % 2')
CITED_LINE_MOVED = BASE.replace("# It is one", "# It is added to the answer.\n# It is one")


def _expect(holds: bool, what: str) -> None:
    """A precondition: its failure is an error, never the expected failure."""
    if not holds:
        raise RuntimeError(f"the repro's own setup is wrong: {what}")


def _line(text: str, needle: str) -> str:
    return str(1 + next(i for i, line in enumerate(text.splitlines()) if needle in line))


def _cli(label: str, *argv: str, where: str = "worktree") -> Step:
    return Step(kind="cli", label=label, where=where, argv=argv)


def _landing(workdir, theirs: str) -> tuple[dict, dict]:
    """``judgement-fail`` up to its verdict, answered with a pass and taken to
    ``committed``; then the base branch's edit, the sync and the landing.

    Returns the steps by label, and what each session command said on stderr:
    a refused review or merge names its gates there, and only without
    ``--json``, so those two are run as a person runs them."""
    base = load_named("judgement-fail")
    steps, app = [], iter((BASE, OURS))
    for step in base.steps:
        if step.label == "fail":
            break
        if step.kind == "write" and step.path == "app.py":
            step = dataclasses.replace(step, content=next(app))
        if step.argv[:2] == ("session", "start"):
            step = dataclasses.replace(step, argv=(*step.argv, "--id", SESSION))
        steps.append(step)
    changed, rests_on = _line(OURS, "return 42"), _line(OURS, "return 0")
    steps += [
        _cli("pass", "guidelines", "verdict", STABLE, "--status", "pass",
             "--cite", "app.py", changed, changed, "--cite", "app.py", rests_on, rests_on),
        _cli("committed", "pipeline", "advance", "committed"),
        _cli("working", "session", "transition", "working"),
        _cli("held before", "check", VERDICT_GATE),
        Step(kind="write", label="theirs", where="root", path="app.py", content=theirs),
        Step(kind="commit", label="base moves", where="root", message="the offset, edited"),
        _cli("sync", "session", "sync"),
        # What came in is tested again (D17), so the tests are not what holds it.
        _cli("tests", "pipeline", "test"),
        _cli("standing", "guidelines", "verdicts", "show"),
        _cli("held after", "check", VERDICT_GATE),
        _cli("review", "session", "review"),
        # So that the merge is asked on its own once the review is refused; a
        # review that went through leaves this one nothing to do.
        _cli("review forced", "session", "review", "--force", "--reason", "ask the merge"),
        _cli("merge", "session", "merge", "--id", SESSION, where="root"),
    ]
    said: dict[str, str] = {}

    def run(argv: list[str]) -> int:
        landing = argv[1:3] in (["session", "review"], ["session", "merge"])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = main(argv[1:] if landing else argv)
        if landing and "--force" not in argv:
            said[argv[2]] = err.getvalue().strip()
        return code

    scenario = dataclasses.replace(base, steps=tuple(steps))
    done = {s.label: s for s in replay(scenario, workdir=workdir, run=run).steps}
    for label in ("pass", "committed", "working", "held before", "sync"):
        _expect(done[label].exit_code == 0, f"{label}: {done[label].document}")
    _expect(done["sync"].document["rebased"] is True, "the sync brought nothing in")
    return done, said


# Repro for BUG_205 -- see the work-item entry. Failed while the defect was live.
def test_BUG_205_a_rebase_that_changes_a_cited_line_does_not_land_unjudged(tmp_path):
    done, said = _landing(tmp_path / "r", CITED_LINE_CHANGED)

    (standing,) = done["standing"].document["owed"]
    _expect(standing["rule"] == STABLE and standing["standing"] == "stale",
            f"the pass still holds after the rebase: {standing}")
    _expect(done["held after"].exit_code != 0, "the verdict gate itself does not block")

    held = {step for step, words in said.items()
            if done[step].exit_code != 0 and f"[BLOCK] {VERDICT_GATE}" in words}
    assert held == {"review", "merge"}, (
        f"the base branch changed a line the pass on {STABLE} cites, so the pass is stale, "
        f"and nobody judged the rule again; {VERDICT_GATE} should hold the landing, but "
        + " and ".join(f"session {step} exited {done[step].exit_code}, saying {words!r}"
                       for step, words in said.items()))


# The counterpart, which must keep passing: nothing that was judged changed.
def test_BUG_205_a_rebase_that_only_moves_a_cited_line_lands_with_no_new_judgement(tmp_path):
    done, said = _landing(tmp_path / "r", CITED_LINE_MOVED)

    assert (done["review"].exit_code, done["merge"].exit_code) == (0, 0), said
