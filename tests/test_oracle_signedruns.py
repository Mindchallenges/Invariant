"""ADR-045 I26C: a change is followed by its turn for every feature alike. Each brings its
own four routes and what they answer; what a turn is, who may sign and how it ends are here
once. How they go for the settings' routes is ``test_oracle_settingturns``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import SimpleNamespace

import pytest
from test_oracle_settingturns import ADA, HERE, Clock, Command

from invariant.core.signing import Confirmation
from invariant.core.signingstore import signing_home
from invariant.oracle.contract.core import Route
from invariant.oracle.contract.shared import Change, RunSignature, RunTurn
from invariant.oracle.routes import Data, Refused
from invariant.oracle.settingturns import FOLLOWED
from invariant.oracle.signedruns import (
    NO_TURN,
    Followed,
    Offered,
    SignedRuns,
    Told,
    Turns,
)

GONE = "Nobody knows how that went. Look on the line."


@dataclass(frozen=True)
class Made:
    """How it stands, and what came of it."""

    change: Change
    entry: str | None


BY = Followed(
    Route("POST", "/made/begin", answer=Made, request=RunTurn),
    Route("GET", "/made/stands", answer=Made),
    Route("POST", "/made/sign", answer=Made, request=RunSignature),
    Route("POST", "/made/back", answer=Made, request=RunTurn),
    answer=lambda change, run: Made(change, run.said.get("entry")), gone=GONE)


class Desk:
    def __init__(self, followed=BY):
        self.clock, self.started, self.sent = Clock(), [], []
        self.home = signing_home()
        self.audit = []
        self.runs = SignedRuns(self._start, self.home, self.clock, self.audit.append,
                               variable="RUN", named="made",
                               sleep=lambda seconds: setattr(self.clock, "now",
                                                             self.clock.now + seconds))
        self.turns = Turns(self.runs, lambda: [ADA], self._sign, followed, secret=b"s")

    def _start(self, argv, env):
        self.started.append((argv, env["RUN"], Command()))
        return self.started[-1][2]

    def _sign(self, sent, rp_id):
        self.sent.append((sent.request, rp_id))

    def ask(self, path, request=None, **query):
        endpoint = next(e for e in self.turns.endpoints() if e.route.path == path)
        answer = endpoint.answer(SimpleNamespace(
            device=SimpleNamespace(id="phone", name="Ada’s iPhone"), query=query, request=request, rp_id=HERE))
        return answer.value if isinstance(answer, Data) else answer

    def offers(self, **more):
        told = {"argv": ("invariant", "x"), "locked": False, "named": "made",
                "moved": lambda: None, "done": lambda said: Told("It is there."),
                "failed": lambda said: Told("")}
        return self.turns.offer("phone", "d1", Offered(**{**told, **more}))


@pytest.fixture
def desk():
    return Desk()


def test_a_features_turns_go_by_its_own_routes(desk):
    assert [e.route for e in desk.turns.endpoints()] == [BY.apply, BY.change, BY.sign, BY.decline]
    settings = Desk(FOLLOWED).turns.endpoints()
    assert [e.route.path for e in settings] == [
        "/settings/apply", "/settings/change", "/settings/sign", "/settings/decline"]


def test_what_is_answered_has_what_the_run_brought(desk):
    turn = desk.offers()
    begun = desk.ask("/made/begin", RunTurn(turn))
    assert (begun.change.state, begun.entry) == ("working", None)
    desk.started[0][2].over(written=True, entry="Q7")
    told = desk.ask("/made/stands", turn=turn)
    assert (told.change.state, told.change.says, told.entry) == ("done", "It is there.", "Q7")


@pytest.mark.parametrize("more, row", [({}, None), ({"row": "/k/Billing"}, "/k/Billing")])
def test_both_its_lines_in_the_audit_name_the_device_and_what_it_is_of(desk, more, row):
    """The device may be removed before it is over, and is still named then (DEC_ADR_045_I27B)."""
    turn = desk.offers(**more)
    desk.ask("/made/begin", RunTurn(turn))
    desk.started[0][2].over(written=True)
    desk.ask("/made/stands", turn=turn)
    assert [line["event"] for line in desk.audit] == ["made-begun", "made-over"]
    for line in desk.audit:
        assert (line["device"], line["device_name"], line.get("row")) == ("phone", "Ada’s iPhone", row)


def test_a_turn_nobody_knows_is_told_in_the_features_words(desk):
    """After a restart nobody knows what came of it, so a feature that only adds must not say
    that nothing was written."""
    told = desk.ask("/made/stands", turn="of a start before")
    assert isinstance(told, Refused) and (told.status, told.sentence) == (404, GONE)
    settings = Desk(FOLLOWED).ask("/settings/change", turn="x")
    assert settings.sentence == NO_TURN


@pytest.mark.parametrize("more, says", [({}, NO_TURN), ({"unbegun": "Nothing was opened."},
                                                       "Nothing was opened.")])
def test_a_yes_that_never_began_did_nothing_whoevers_it_is(more, says):
    """What a change would have written, one that opens something says in its own words."""
    told = Desk(replace(BY, **more)).ask("/made/begin", RunTurn("of a start before"))
    assert isinstance(told, Refused) and (told.status, told.sentence) == (404, says)


def test_the_passkey_is_sent_to_the_features_own_route(desk):
    turn = desk.offers(locked=True)
    desk.ask("/made/begin", RunTurn(turn))
    request = desk.home.file(Confirmation("queue add", "", (), (), "?"), who="Ada", keys=["k1"],
                             rp_id=HERE, now=int(desk.clock()), run=desk.started[0][1])
    asks = desk.ask("/made/stands", turn=turn).change
    assert (asks.state, asks.ask.request) == ("asks", request.id)
    desk.ask("/made/sign", RunSignature(request.id, "k1", "", "", ""))
    assert desk.sent == [(request.id, HERE)]
    back = desk.ask("/made/back", RunTurn(turn)).change
    assert (back.state, back.says) == ("not_done", "You went back. Nothing was changed.")


@pytest.mark.parametrize("more, says", [({}, "Writing it down."),
                                        ({"works": "Opening it on the Mac."},
                                         "Opening it on the Mac.")])
def test_what_is_said_while_it_is_done_is_the_features(more, says):
    """What opens a conversation writes nothing down."""
    desk = Desk(replace(BY, **more))
    made = desk.ask("/made/begin", RunTurn(desk.offers()))
    assert (made.change.state, made.change.says) == ("working", says)
