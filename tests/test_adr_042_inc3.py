"""ADR-042 increment 3 (BUG_191): a failed hand-over fails over, and the page starts an idle chain.

D10 (``cli/session_next``, ``core/manifest``, ``oracle/chain``): an entry that
failed in the hand-over is followed by the next runnable one, up to
``oracle.chain.failover`` further entries; spent, or nothing else runnable,
the hand-over says the chain is idle and how to start it.

D11 (``oracle/chainview``, ``oracle/panel``): a chain that follows nothing and
is not paused offers Start on its first runnable entry, and the Chain screen's
Now card carries it. Every hand is a recorder; nothing is launched.
"""

from __future__ import annotations

import pytest
from chain_shape import now_card
from test_adr_038_inc1 import FakeHands, _order, _run, _sessions, project  # noqa: F401
from test_adr_042_inc2 import BusyHands

from invariant.cli import main as cli_main
from invariant.cli.session_next import (
    ATTENTION_REASON,
    LAUNCH_REASON,
    UNBOUND_REASON,
    HandOver,
)
from invariant.core.errors import InvariantError, ManifestError
from invariant.core.manifest import Manifest
from invariant.oracle import chain, chainview, panel
from invariant.oracle.chain import Candidate, ChainSettings

# -- D10: the hand-over fails over ---------------------------------------------------------


def _verdict(ref, entry, resumes=None):
    return chain.Verdict("start", mode="auto",
                         candidate=Candidate("queue", ref, entry=entry, resumes=resumes),
                         reasons=[f"the queue's head is {entry}"])


class QueueHands(FakeHands):
    """FakeHands whose choice moves down a queue: each choose takes the next verdict."""

    def __init__(self, verdicts, **kwargs):
        super().__init__(**kwargs)
        self.verdicts = list(verdicts)

    def choose(self, order):
        self.calls.append(("choose",))
        return self.verdicts.pop(0) if self.verdicts else chain.Verdict(
            "idle", reasons=["nothing is queued"])


def _over(hands, failover, bind_wait=10):
    clock = {"now": 0.0}

    def sleep(seconds):
        clock["now"] += seconds

    return HandOver(_order(), hands, bind_wait=bind_wait, poll=5, clock=lambda: clock["now"],
                    sleep=sleep, failover=failover).run()


def _told(hands):
    return [c[1] for c in hands.calls if c[0] == "tell"]


class TestTheHandOverFailsOver:
    def test_the_next_runnable_entry_runs_after_a_failure(self):
        hands = QueueHands([_verdict("IDEA_1", "Q1"), _verdict("IDEA_2", "Q2")],
                           launches=[InvariantError("no"), InvariantError("no"),
                                     {"name": "demo-IDEA_2", "pid": 78}],
                           binds=["s2"])
        result = _over(hands, failover=1)
        assert [c for c in hands.calls if c[0] == "fail"] == [("fail", "IDEA_1", LAUNCH_REASON)]
        assert result.session == "s2" and result.outcome == "ended"
        assert [c for c in hands.calls if c[0] == "record"] == [("record", "ended")]
        assert "did not start" in result.lines[0]  # the failed entry is still said

    def test_spent_failovers_leave_the_chain_visibly_idle(self):
        hands = QueueHands([_verdict("IDEA_1", "Q1"), _verdict("IDEA_2", "Q2"),
                            _verdict("IDEA_3", "Q3")],
                           launches=[InvariantError("no")] * 4)
        result = _over(hands, failover=1)
        assert [c[1] for c in hands.calls if c[0] == "fail"] == ["IDEA_1", "IDEA_2"]
        assert hands.verdicts, "a third entry was tried"
        idle = _told(hands)[-1]
        assert "the chain follows nothing now" in idle
        assert "invariant oracle chain start /work/demo" in idle
        assert "oracle page" in idle
        assert result.outcome == "unbound"
        assert [c for c in hands.calls if c[0] == "record"] == [("record", "unbound")]

    def test_no_failover_says_the_chain_is_idle_at_once(self):
        hands = QueueHands([_verdict("IDEA_1", "Q1"), _verdict("IDEA_2", "Q2")],
                           launches=[InvariantError("no")] * 2)
        result = _over(hands, failover=0)
        assert [c[1] for c in hands.calls if c[0] == "fail"] == ["IDEA_1"]
        assert "no further entry is tried" in result.lines[-1]

    def test_nothing_else_runnable_is_said(self):
        hands = QueueHands([_verdict("IDEA_1", "Q1")], launches=[InvariantError("no")] * 2)
        result = _over(hands, failover=2)
        assert "nothing else is runnable: nothing is queued" in result.lines[-1]
        assert result.outcome == "unbound"

    def test_a_refused_claim_after_a_failure_is_said(self):
        class Refusing(QueueHands):
            def claim(self, order, candidate):
                if candidate.ref == "IDEA_2":
                    raise InvariantError("another start holds the project")
                return super().claim(order, candidate)

        hands = Refusing([_verdict("IDEA_1", "Q1"), _verdict("IDEA_2", "Q2")],
                         launches=[InvariantError("no")] * 2)
        result = _over(hands, failover=1)
        assert "another start holds the project" in result.lines[-1]

    def test_a_continuation_is_not_failed_over(self):
        hands = QueueHands([_verdict("work", "Q9", resumes="s0"), _verdict("IDEA_2", "Q2")],
                           launches=[InvariantError("no")] * 2)
        result = _over(hands, failover=1)
        assert len(hands.verdicts) == 1 and result.outcome == "unbound"
        assert not any("follows nothing" in line for line in _told(hands))

    def test_a_busy_window_left_running_is_not_failed_over(self):
        class Busy(BusyHands, QueueHands):
            pass

        hands = Busy(verdicts=[_verdict("IDEA_1", "Q1"), _verdict("IDEA_2", "Q2")], binds=[])
        result = _over(hands, failover=1)
        assert ("fail", "IDEA_1", ATTENTION_REASON) in hands.calls
        assert len(hands.verdicts) == 1 and result.outcome == "unbound"

    def test_the_old_single_entry_failure_still_reads_the_same(self):
        hands = FakeHands(launches=[{"name": "a", "pid": 77}, {"name": "b", "pid": 78}],
                          binds=[])
        result, _ = _run(hands, bind_wait=10)
        assert ("fail", "IDEA_1", UNBOUND_REASON) in hands.calls
        assert result.lines[0].startswith("Q1 IDEA_1 did not start")


class TestTheFailoverSetting:
    def _manifest(self, tmp_path, chain_block):
        return Manifest.from_raw({"oracle": {"chain": chain_block}}, root=tmp_path,
                                 path=tmp_path / "m.yaml", env={})

    def test_it_defaults_to_one_and_zero_is_kept(self, tmp_path):
        assert ChainSettings.from_manifest(self._manifest(tmp_path, {})).failover == 1
        assert ChainSettings.from_manifest(
            self._manifest(tmp_path, {"failover": 0})).failover == 0
        assert ChainSettings().failover == 1

    @pytest.mark.parametrize("value", [-1, True, 1.5, "1", None])
    def test_a_bad_value_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError, match="failover"):
            self._manifest(tmp_path, {"failover": value})

    def test_the_composition_root_hands_it_over(self, project):  # noqa: F811
        sid = _sessions(project).start("work").id
        hands, _ = cli_main._hand_over_hands(_order(root=str(project), session_id=sid))
        assert hands.parts.failover == 1


# -- D11: the page starts an idle chain ------------------------------------------------------


def _queued(entry, mode="auto", waits_on=()):
    return {"id": entry, "ref": f"IDEA_{entry[1:]}", "state": "queued", "mode": mode,
            "waits_on": list(waits_on), "waited_on": False}


KEY = "/state/demo"


class TestThePageStartsAnIdleChain:
    def _starts(self, queued, paused=None, current=None):
        offered = chainview._offers(KEY, queued, paused, current, [])
        return [o["arg"] for o in offered if o["action"] == chainview.START]

    def test_the_first_runnable_entry_is_offered(self):
        queued = [_queued("Q1", waits_on=["Q0"]), _queued("Q2", mode="propose"),
                  _queued("Q3"), _queued("Q4")]
        assert self._starts(queued) == ["Q2", "Q3"]  # the proposal, then the head runnable
        assert chainview.first_runnable(queued) == "Q3"

    def test_a_paused_or_running_chain_offers_no_start(self):
        assert self._starts([_queued("Q1")], paused={"by": "user"}) == []
        assert self._starts([_queued("Q1")], current=[{"entry": "Q0"}]) == []

    def test_nothing_runnable_offers_nothing(self):
        assert self._starts([_queued("Q1", waits_on=["Q0"])]) == []
        assert chainview.first_runnable([]) is None

    def _state(self, landed=None, waiting=None):
        queued = [_queued("Q2")]
        entries = [{**e, "brief": None, "added_by": "user", "reason": None,
                    "triage_of": None, "retry_of": None, "serves": None, "blind": None,
                    "session": None, "position": 1} for e in queued]
        return {"key": KEY, "name": "demo", "root": "/work/demo", "status": chainview.WAITING,
                "error": None, "entries": entries, "queued": ["Q2"], "paused": None,
                "current": [], "proposals": [], "landed": landed or [],
                "waiting_window": waiting, "stuck": [], "kept": 0,
                "offered": chainview._offers(KEY, queued, None, None, [])}

    def test_the_chain_screen_shows_nothing_running_with_a_start(self):
        screen = panel._chain_screen(self._state(), {"hold": None}, 0.0, True, [])
        now = now_card(screen)
        assert now["title"] == "Nothing is running" and "demo" in now["line"]
        assert [a["text"] for a in now["actions"]] == ["Start…"]
        assert now["actions"][0]["row"] == f"{KEY}|chain:start:Q2"

    def test_the_start_follows_a_waiting_windows_line(self):
        screen = panel._chain_screen(self._state(waiting={"name": "demo-IDEA_1"}),
                                     {"hold": None}, 0.0, True, [])
        assert now_card(screen)["title"] == "A window waits for work"
        assert [a["text"] for a in now_card(screen)["actions"]] == ["Start…"]

    def test_a_page_that_may_not_act_draws_no_start(self):
        screen = panel._chain_screen(self._state(), {"hold": None}, 0.0, False, [])
        assert now_card(screen) is None

    def test_the_offer_derives_the_cli_start(self):
        state = self._state()
        read = {"error": None, "projects": {KEY: state}}
        derived = chainview.derive(read, {"projects": []}, f"{KEY}|chain:start:Q2", "/home")
        assert derived.argv == ("invariant", "oracle", "chain", "start", KEY, "--entry", "Q2")
        assert derived.cwd == "/work/demo"
