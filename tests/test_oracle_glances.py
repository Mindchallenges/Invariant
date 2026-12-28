"""A window that does not answer costs its own row alone (DEC_ADR_050_D5, BUG_243)."""

from __future__ import annotations

import threading
import time

import pytest

from invariant.oracle.glances import Glances
from invariant.oracle.talk import TalkHost, read_prompt

HOST, OTHER = TalkHost("h1", "ttys001", 1), TalkHost("h2", "ttys002", 2)


class Talk:
    def __init__(self) -> None:
        self.asked: list[str] = []
        self.slow = threading.Event()

    def conversation(self, host):
        return ("said", host)

    def pending(self, host):
        self.asked.append(host.host_id)
        if host is HOST:
            self.slow.wait(10)


@pytest.fixture
def talk():
    talk = Talk()
    yield talk
    talk.slow.set()


def test_a_slow_window_is_waited_for_once_and_not_asked_again_meanwhile(talk):
    glances = Glances(talk, most=0.05)
    found = read_prompt(glances, HOST, "permission")
    assert (found.unreadable, found.nothing) == (True, False)
    began = time.monotonic()
    for _ in range(5):
        assert read_prompt(glances, HOST, "permission").unreadable
    assert talk.asked == ["h1"] and time.monotonic() - began < 5
    # Another is not held up by it, and it is asked again once it has come back.
    assert read_prompt(glances, OTHER, "permission").nothing
    talk.slow.set()
    for _ in range(1000):
        if read_prompt(glances, HOST, "permission").nothing:
            break
        time.sleep(0.005)
    assert talk.asked[-1] == "h1" and len(talk.asked) >= 3


def test_what_it_says_is_the_seams_own_answer_and_its_failure_too(talk):
    talk.slow.set()
    assert Glances(talk).conversation(HOST) == ("said", HOST)
    assert Glances(talk).pending(OTHER) is None

    def broken(host):
        raise OSError("no such tab")

    talk.pending = broken
    with pytest.raises(OSError, match="no such tab"):
        Glances(talk).pending(HOST)
    assert read_prompt(Glances(talk), HOST, "permission").unreadable
