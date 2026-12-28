"""ADR-045 I18B, I19B: one turn for every kind of change. What a turn stands for is handed
in with the plan, so what follows is the same for a setting and for a task's model.

The runs are the real ones (``oracle/signedruns``) over a command moved by hand and
the signing requests of a home of the test's own.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from invariant.core.signing import Confirmation
from invariant.core.signingstore import signing_home
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.shared import ChangedStep
from invariant.oracle.routes import Data, Refused
from invariant.oracle.settingturns import FOLLOWED
from invariant.oracle.signedruns import KEPT, Offered, SignedRuns, Told, Turns, turn_of

HERE = "mac.example.invalid"
ADA = SimpleNamespace(name="Ada", key_id="k1", rp_id=HERE)
ELSEWHERE = SimpleNamespace(name="Bo", key_id="k2", rp_id="other.example.invalid")


class Clock:
    now = 1_764_500_000.0

    def __call__(self):
        return self.now


class Command:
    """A program that ends when the test says so."""

    status = None
    said = "{}"

    def poll(self):
        return self.status

    def output(self):
        return self.said

    def end(self):
        self.status = -9

    def over(self, status=0, **said):
        self.status, self.said = status, json.dumps(said)


class Desk:
    """The turns over one Mac, asked as the app asks them."""

    def __init__(self):
        self.clock, self.audit, self.started, self.signers = Clock(), [], [], [ADA, ELSEWHERE]
        self.signed, self.misfit, self.broken = [], None, None
        self.home = signing_home()
        self.runs = SignedRuns(
            self._start, self.home, self.clock, self.audit.append, variable="RUN",
            sleep=lambda seconds: setattr(self.clock, "now", self.clock.now + seconds))
        self.turns = Turns(self.runs, lambda: self.signers, self._sign, FOLLOWED, secret=b"s")

    def _start(self, argv, env):
        if self.broken is not None:
            raise self.broken
        self.started.append((tuple(argv), env["RUN"], Command()))
        return self.started[-1][2]

    def _sign(self, sent, rp_id):
        self.signed.append((sent.request, rp_id))
        return self.misfit

    def ask(self, method, path, request=None, device="phone", rp_id=HERE, **query):
        endpoint = next(e for e in self.turns.endpoints()
                        if (e.route.method, e.route.path) == (method, path))
        answer = endpoint.answer(SimpleNamespace(
            device=SimpleNamespace(id=device, name="Ada’s iPhone"), query=query,
            request=request, rp_id=rp_id))
        return answer.value if isinstance(answer, Data) else answer

    def apply(self, turn, **more):
        return self.ask("POST", "/settings/apply", contract.Applying(turn), **more)

    def change(self, turn, **more):
        return self.ask("GET", "/settings/change", turn=turn, **more)

    def decline(self, turn, **more):
        return self.ask("POST", "/settings/decline", contract.Declining(turn), **more)

    def files_its_request(self):
        """What the command does first, where it needs the passkey."""
        return self.home.file(
            Confirmation("queue model", "", (), (), "?"), who="Ada", keys=["k1", "k9"],
            rp_id=HERE, now=int(self.clock()), run=self.started[-1][1])


@pytest.fixture
def desk():
    return Desk()


def offered(**more):
    told = {
        "argv": ("invariant", "queue", "model", "Q7"), "locked": False, "named": "task-model",
        "moved": lambda: None,
        "done": lambda said: Told(f"Changed to {said['to']}.", "In Billing, when its turn comes.",
                                  (ChangedStep("Billing", True, None),)),
        "failed": lambda said: Told(str(said.get("refused") or ""))}
    return Offered(**{**told, **more})


def refused(answer, status, sentence):
    assert isinstance(answer, Refused)
    assert (answer.status, answer.sentence) == (status, sentence)


def test_a_turn_is_one_device_one_plan_and_one_more_change(desk):
    first = desk.turns.offer("phone", "d1", offered())
    assert first == desk.turns.offer("phone", "d1", offered()) == turn_of("phone", "d1", 0, b"s")
    assert len({first, desk.turns.offer("tablet", "d1", offered()),
                desk.turns.offer("phone", "d2", offered())}) == 3
    desk.apply(first)
    assert desk.turns.offer("phone", "d1", offered()) != first


def test_what_was_shown_is_run_and_told_in_its_own_words(desk):
    turn = desk.turns.offer("phone", "d1", offered())
    begun = desk.apply(turn)
    assert (begun.state, begun.says) == ("working", "Writing it down.")
    argv, _run, command = desk.started[0]
    assert argv == ("invariant", "queue", "model", "Q7")
    command.over(written=True, to="Fable, high effort")
    told = desk.change(turn)
    assert (told.state, told.says, told.holds) == (
        "done", "Changed to Fable, high effort.", "In Billing, when its turn comes.")
    assert told.steps == (ChangedStep("Billing", True, None),)
    assert desk.apply(turn) == told and len(desk.started) == 1


def test_the_audit_says_what_the_run_was(desk):
    desk.apply(desk.turns.offer("phone", "d1", offered()))
    desk.started[0][2].over(written=True, to="x")
    desk.apply(desk.turns.offer("phone", "d2", offered(named="setting")))
    assert [line["event"] for line in desk.audit] == [
        "task-model-begun", "task-model-over", "setting-begun"]


def test_a_run_nobody_names_has_the_name_of_its_runs(desk):
    desk.runs.begin("t", "phone", ["x"], None)
    assert desk.audit[-1]["event"] == "setting-begun"


@pytest.mark.parametrize("said, says", [
    ({"refused": "the queue is another"}, "the queue is another."),
    ({"refused": "It has started."}, "It has started."),
    ({}, "It could not be changed. Look at it on the Mac."),
])
def test_why_it_was_not_done(desk, said, says):
    turn = desk.turns.offer("phone", "d1", offered())
    desk.apply(turn)
    desk.started[0][2].over(1, written=False, **said)
    told = desk.change(turn)
    assert (told.state, told.says, told.holds) == ("not_done", says, None)


def test_what_became_of_each_project_is_told_where_nothing_was_done_too(desk):
    left = (ChangedStep("Website", False, "It is busy."),)
    turn = desk.turns.offer("phone", "d1", offered(failed=lambda said: Told("It is busy.", None, left)))
    desk.apply(turn)
    desk.started[0][2].over(1)
    assert desk.change(turn).steps == left


def test_what_is_not_true_any_more_is_not_begun(desk):
    turn = desk.turns.offer("phone", "d1", offered(moved=lambda: "It has started since."))
    refused(desk.apply(turn), 409, "It has started since.")
    assert desk.started == []


def test_a_turn_nobody_gave_or_another_devices(desk):
    turn = desk.turns.offer("phone", "d1", offered())
    gone = "This change is not known any more. Nothing was written. Try again."
    for answer in (desk.apply("made up"), desk.apply(turn, device="tablet"),
                   desk.change(turn), desk.decline(turn)):
        refused(answer, 404, gone)


def test_only_so_many_plans_are_remembered(desk):
    turns = [desk.turns.offer("phone", f"d{n}", offered()) for n in range(KEPT + 1)]
    assert isinstance(desk.apply(turns[0]), Refused)
    assert desk.apply(turns[1]).state == "working"


def test_one_at_a_time_for_a_device_whatever_it_is_about(desk):
    desk.apply(desk.turns.offer("phone", "d1", offered(named="setting")))
    turn = desk.turns.offer("phone", "d2", offered())
    refused(desk.apply(turn), 409, "Another change is still being made. Wait until it is done.")
    other = desk.turns.offer("tablet", "d2", offered())
    assert desk.apply(other, device="tablet").state == "working"


class TestWhatHasToBeThereWhileItRuns:
    """ADR-045 I19B: a rule's new words lie in a private file for as long as their command
    runs, and no longer."""

    @pytest.fixture
    def told(self):
        return []

    @pytest.fixture
    def turn(self, desk, told):
        return desk.turns.offer("phone", "d1", offered(
            before=lambda: told.append(("before", len(desk.started))),
            after=lambda: told.append(("after", len(desk.started)))))

    def test_it_is_made_ready_before_the_command_and_put_away_once_it_is_over(
            self, desk, turn, told):
        assert told == []
        desk.apply(turn)
        assert told == [("before", 0)]
        desk.apply(turn)
        desk.change(turn)
        assert told == [("before", 0)]
        desk.started[0][2].over(written=True, to="x")
        assert desk.change(turn).state == "done"
        desk.change(turn)
        assert told == [("before", 0), ("after", 1)]

    def test_whatever_became_of_it(self, desk, told):
        turn = desk.turns.offer("phone", "d1", offered(
            locked=True, after=lambda: told.append("after")))
        desk.apply(turn)
        desk.files_its_request()
        desk.decline(turn)
        assert told == ["after"]

    def test_a_plan_that_is_not_true_any_more_makes_nothing_ready(self, desk, told):
        turn = desk.turns.offer("phone", "d1", offered(
            moved=lambda: "It has started since.", before=lambda: told.append("before")))
        refused(desk.apply(turn), 409, "It has started since.")
        assert told == []

    def test_nor_does_one_that_has_to_wait_for_another(self, desk, turn, told):
        desk.apply(desk.turns.offer("phone", "d0", offered()))
        busy = desk.turns.offer("phone", "d1", offered(before=lambda: told.append("before")))
        refused(desk.apply(busy), 409,
                "Another change is still being made. Wait until it is done.")
        assert told == []

    def test_a_command_that_cannot_start_leaves_nothing_and_holds_up_nobody(
            self, desk, turn, told):
        desk.broken = OSError("no such program")
        with pytest.raises(OSError):
            desk.apply(turn)
        assert told == [("before", 0), ("after", 0)]
        desk.broken = None
        assert desk.apply(turn).state == "working"


def test_what_a_command_answered_is_for_who_began_it_alone(desk):
    turn = desk.turns.offer("phone", "d1", offered())
    assert desk.turns.run_of(turn, "phone") is None
    desk.apply(turn)
    assert not desk.turns.run_of(turn, "phone").over
    desk.started[0][2].over(written=True, to="x", code="AVR7Y-TBRDE")
    run = desk.turns.run_of(turn, "phone")
    assert run.over and run.said["code"] == "AVR7Y-TBRDE"
    assert desk.turns.run_of(turn, "tablet") is None
    assert "AVR7Y" not in repr(desk.change(turn)) and "AVR7Y" not in repr(desk.audit)


class TestThePasskey:
    @pytest.fixture
    def turn(self, desk):
        return desk.turns.offer("phone", "d1", offered(locked=True))

    def test_it_is_asked_signed_and_done(self, desk, turn):
        assert desk.apply(turn).says == "Getting it ready to sign."
        request = desk.files_its_request()
        asks = desk.change(turn)
        assert (asks.state, asks.ask.request, asks.ask.rp_id) == ("asks", request.id, HERE)
        # Of the keys the request takes, those of this page alone.
        assert asks.ask.keys == ("k1",)
        sent = contract.SettingSignature(request.id, "k1", "", "", "")
        assert desk.ask("POST", "/settings/sign", sent).turn == turn
        assert desk.signed == [(request.id, HERE)]

    def test_one_that_does_not_fit(self, desk, turn):
        desk.apply(turn)
        request = desk.files_its_request()
        desk.misfit = "This passkey did not fit."
        sent = contract.SettingSignature(request.id, "k1", "", "", "")
        refused(desk.ask("POST", "/settings/sign", sent), 409, "This passkey did not fit.")
        refused(desk.ask("POST", "/settings/sign", sent, device="tablet"), 409,
                "Nothing waits for this passkey any more. Nothing was changed.")

    def test_going_back(self, desk, turn):
        desk.apply(turn)
        desk.files_its_request()
        told = desk.decline(turn)
        assert (told.state, told.says) == ("not_done", "You went back. Nothing was changed.")

    def test_nobody_signs(self, desk, turn):
        desk.apply(turn)
        desk.files_its_request()
        desk.clock.now += 181
        desk.change(turn)
        desk.started[0][2].over(1, refused="declined")
        assert desk.change(turn).says == "Nobody signed in time. Nothing was changed."

    def test_where_it_cannot_be_asked_nothing_begins(self, desk, turn):
        refused(desk.apply(turn, rp_id=None), 409,
                "This page has no secure connection, so it cannot ask for your passkey.")
        desk.signers = [ELSEWHERE]
        refused(desk.apply(turn), 409, "No passkey is registered for this page yet. Make one under "
                                       "“Who can sign”.")
        assert desk.started == []

    def test_what_is_offered_with_the_plan(self, desk):
        line = "invariant queue model Q7 fable"
        assert desk.turns.signer(HERE) == "Ada"
        can = desk.turns.signing(HERE, line)
        assert (can.can, can.why_not, can.line) == (True, None, line)
        cannot = desk.turns.signing(None, line)
        assert not cannot.can and cannot.why_not.startswith("This page has no secure")
        desk.signers = []
        assert desk.turns.signer(HERE) == ""
        assert desk.turns.signing(HERE, line).why_not.startswith("No passkey is registered")
