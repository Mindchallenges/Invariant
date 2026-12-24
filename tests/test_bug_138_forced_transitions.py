"""BUG_138, beside its repro: what ``--force`` passes and what it never does.

DEC_ADR_001_B138: a forced step passes a gate or a missing edge, never the list
of states a machine declares, and it takes a record out of a state the machine
does not declare, recording the state it left.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_adr_027_ruling23 import project  # noqa: F401 - the fixture is used by name

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.errors import TransitionError, UsageError

UNKNOWN = "no_such_state"


@pytest.fixture
def sessions(project):  # noqa: F811
    return cli_main.Context().sessions


@pytest.fixture
def wedged(sessions):
    """A session whose record holds a state the machine does not declare, as a
    build before the fix wrote it."""
    session = sessions.start("wedged", force=True)
    record = _record(sessions, session.id)
    raw = json.loads(record.read_text(encoding="utf-8"))
    record.write_text(json.dumps({**raw, "state": UNKNOWN}), encoding="utf-8")
    assert sessions.require(session.id).state == UNKNOWN
    return session.id


def _record(sessions, sid: str) -> Path:
    return sessions.manifest.state_root / "sessions" / f"{sid}.json"


class TestTheTargetIsDeclared:
    def test_a_forced_refusal_names_the_states_there_are(self, sessions):
        sid = sessions.start("probe", force=True).id
        with pytest.raises(UsageError, match=f"no state '{UNKNOWN}'.*known states:.*working"):
            sessions.transition(sid, UNKNOWN, force=True, reason="probe")

    def test_an_unforced_refusal_still_names_the_legal_edges(self, sessions):
        sid = sessions.start("probe", force=True).id
        with pytest.raises(TransitionError, match="Legal from 'registered': isolated"):
            sessions.transition(sid, UNKNOWN)

    @pytest.mark.parametrize("force", [False, True])
    def test_the_undeclared_state_a_record_holds_is_not_entered_again(
            self, sessions, wedged, force):
        before = _record(sessions, wedged).read_bytes()
        with pytest.raises(UsageError, match="has no state"):
            sessions.transition(wedged, UNKNOWN, force=force, reason="again")
        assert _record(sessions, wedged).read_bytes() == before

    def test_a_pipeline_refuses_an_undeclared_state_too(self, sessions):
        sid = sessions.start("probe", force=True).id
        assert main(["pipeline", "start", "--task", "probe", "--id", sid]) == 0
        record = sessions.manifest.state_root / "pipelines" / f"{sid}.json"
        before = record.read_bytes()
        code = main(["pipeline", "advance", UNKNOWN, "--id", sid,
                     "--force", "--reason", "probe"])
        assert code != 0 and record.read_bytes() == before


class TestTheWayBackFromAnUndeclaredState:
    @pytest.mark.parametrize("target", ["isolated", "abandoned"])
    def test_force_takes_the_record_to_a_declared_state(self, sessions, wedged, target):
        code = main(["session", "transition", target, "--id", wedged,
                     "--force", "--reason", "a state nobody declared"])
        session = sessions.require(wedged)
        assert (code, session.state) == (0, target)
        (override,) = session.overrides
        assert override["structural"] is True
        assert (override["from"], override["to"]) == (UNKNOWN, target)
        assert override["reason"] == "a state nobody declared"

    def test_the_session_goes_on_from_there(self, sessions, wedged):
        sessions.transition(wedged, "isolated", force=True, reason="back")
        assert sessions.transition(wedged, "working").state == "working"

    def test_without_force_it_is_refused_and_nothing_is_written(self, sessions, wedged):
        before = _record(sessions, wedged).read_bytes()
        assert main(["session", "transition", "isolated", "--id", wedged]) != 0
        assert _record(sessions, wedged).read_bytes() == before
