"""``oracle close-host --session``: the window of a session that is still open
(ADR-045 I7). Every host fact and effect is ``test_oracle_closehost``'s fake."""

from __future__ import annotations

import pytest
from test_oracle_closehost import HOST, PID, START, TTY, FakeHost, Rec

from invariant.core.errors import InvariantError
from invariant.oracle import closehost
from invariant.oracle.closehost import CloseRequest, close_session, window_of


def host(**more) -> dict:
    return {"host_session_id": HOST, "current": True, "alive": True, "pid": PID,
            "pid_source": "both", "process_start": START, "tty": TTY, **more}


def row(session="s9", hosts=None, turn="idle", signals=(), **more) -> dict:
    return {"kind": "session", "session_id": session, "project_name": "Billing",
            "hosts": [host()] if hosts is None else hosts, "turn_state": turn,
            "signals": list(signals), **more}


def machine(*rows) -> dict:
    return {"projects": [{"project": {"name": "Billing"}, "rows": list(rows)}]}


def refused(document, fake, session="s9", **more) -> str:
    with pytest.raises(InvariantError) as raised:
        close_session(document, session, fake.seams(), **more)
    assert fake.signalled == [], "nothing is signalled on a refusal"
    return str(raised.value)


def test_its_window_is_closed_as_a_leftover_is():
    fake = FakeHost()
    lines = close_session(machine(row()), "s9", fake.seams())
    assert fake.signalled == [PID] and fake.tabs_asked == [TTY]
    assert lines[-1] == closehost.OUTCOMES["closed_tab"]


@pytest.mark.parametrize("of_it, needle", [
    (row(turn="busy"), "it works now"),
    (row(turn="background"), "it works now"),
    (row(signals=[{"kind": "waiting", "cause": "permission"}]), "asks something now"),
    (row(hosts=[]), "closed already"),
    (row(hosts=[host(alive=False)]), "closed already"),
    (row(hosts=[host(alive=None)]), "cannot be told"),
    (row(hosts=[host(pid_source="attention", process_start=None)]), "no record of its process"),
    (row("s1"), "no live session s9"),
])
def test_not_while_it_works_or_asks_or_cannot_be_told(of_it, needle):
    assert needle in refused(machine(of_it), FakeHost())


def test_not_one_the_chain_would_open_again():
    assert "would be opened again" in refused(machine(row()), FakeHost(), followed={"s9"})


def test_not_one_another_session_uses_too():
    other = row("s1", hosts=[host(), host(host_session_id="h2")])
    assert "a live invariant session uses" in refused(machine(row(), other), FakeHost())


def test_everything_is_checked_again_at_the_moment():
    assert "another Claude session" in refused(machine(row()), FakeHost(records=[Rec("h2", PID)]))
    assert "no record of process" in refused(machine(row()), FakeHost(records=[]))


def test_what_may_be_closed_is_named_whole():
    assert window_of(row()) == CloseRequest(HOST, PID, START, TTY)
