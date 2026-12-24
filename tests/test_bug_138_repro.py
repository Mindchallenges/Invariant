"""Repro for BUG_138 -- see the work-item entry (invariant item show BUG_138).

Red until the fix landed; the assertion is unchanged since. What force may pass
is DEC_ADR_001_B138.

Symptom: ``invariant session transition <state> --force --reason "..."`` took a
state the session machine does not declare, wrote it into the session record
and exited clean. Every later command then met a state with no edges.

Contract: "An edge that a machine does not declare cannot be taken at any
enforcement level" (``core/fsm``), and the entry's Expected: a state the machine
does not know is refused, with or without ``--force``, and nothing is written.

Asserted (the symptom): the exit code and the record's bytes, through the
command. Not asserted: which layer lets the state through, nor the refusal's
words. In the same run the unforced command must be refused with the record
unchanged, and a forced step to a declared state must be written, so the test is
known to see both outcomes. A precondition raises ``RuntimeError``, so none can
pass for the expected failure.
"""

from __future__ import annotations

from pathlib import Path

from test_adr_027_ruling23 import project  # noqa: F401 - the fixture is used by name

from invariant.cli import main as cli_main
from invariant.cli.main import main

UNKNOWN = "no_such_state"


def _expect(holds: bool, what: str) -> None:
    if not holds:
        raise RuntimeError(f"the repro's precondition does not hold: {what}")


def _started() -> tuple[str, Path]:
    """A session just started, and the file its record is kept in."""
    known = {s.id for s in cli_main.Context().sessions.list()}
    _expect(main(["session", "start", "probe", "--force"]) == 0, "a session starts")
    sessions = cli_main.Context().sessions
    (sid,) = {s.id for s in sessions.list()} - known
    record = sessions.manifest.state_root / "sessions" / f"{sid}.json"
    _expect(record.is_file(), "the session's record is where it is read")
    return sid, record


def test_BUG_138_a_forced_transition_to_an_undeclared_state_is_refused(project):  # noqa: F811
    sid, record = _started()
    machine = cli_main.Context().sessions.machine
    _expect(UNKNOWN not in machine.states, "the machine does not declare the state")

    before = record.read_bytes()
    unforced = main(["session", "transition", UNKNOWN, "--id", sid])
    _expect(unforced != 0 and record.read_bytes() == before,
            "without --force it is refused and nothing is written")

    other, _ = _started()
    forced = main(["session", "transition", "working", "--id", other,
                   "--force", "--reason", "probe"])
    _expect(forced == 0 and cli_main.Context().sessions.require(other).state == "working",
            "a forced step to a declared state is written")

    code = main(["session", "transition", UNKNOWN, "--id", sid, "--force", "--reason", "probe"])

    state = cli_main.Context().sessions.require(sid).state
    assert (code != 0, state, record.read_bytes() == before) == (True, "registered", True), (
        f"exit {code}, and the record now holds the state {state!r}"
    )
