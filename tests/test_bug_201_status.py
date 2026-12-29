"""What is said of a chained job with no window, and what an idle chain waits for (BUG_201).

ADR-038 D21, D22: ``oracle chain status``, the job's own row in ``oracle list``
and on the page, the chain line and the Chain screen. One interrupt: the chain
step's notice, never the watcher's alert as well.
"""

from __future__ import annotations

import json
import time
from types import SimpleNamespace

import pytest
from chain_shape import now_card, only
from test_adr_027_chain import (  # noqa: F401 - fixtures are used by name
    _fresh_usage,
    _json,
    _scan_without_a_probe,
    project,
)
from test_adr_027_inc3 import (
    KEY,
    NOW,
    _current,
    _derive,
    _doc,
    _entries,
    _ledger,
    _view,
)

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.oracle import chain, chainstep, chainview, panel, signals
from invariant.oracle.index import HomeStore
from invariant.oracle.recommend import assess
from invariant.oracle.scan import ROW_SESSION, Row
from invariant.oracle.watcher import Watcher

LOST = {"since_epoch": NOW - 600, "next_epoch": None, "said": ["spent"], "why": "spent",
        "label": "job", "project": "Heap"}
DUE = {**LOST, "why": "again", "next_epoch": NOW + 300}
IDLE = {"since_epoch": NOW - 60, "due_epoch": NOW + 540, "said": False, "work": "Q1 IDEA_1",
        "session": None, "project": "demo", "window": None, "withheld": None,
        "limit": None, "failed": 0}
JOB = {"why": "spent", "since_epoch": NOW - 600, "line": "the window of Q1 is gone"}


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "home"
    path.mkdir()
    return path


def _lost(lost=LOST, **more):
    return {**_current(), "lost": lost, "reopens": [{}, {}, {}], **more}


def _row(**more):
    return Row(kind=ROW_SESSION, project=KEY, project_name="Heap", session_id="s9",
               name="job", state="working", host_ended=True, **more)


# -- the row ---------------------------------------------------------------------------


class TestTheRow:
    def test_a_lost_job_is_stuck_and_no_second_alert(self):
        [stuck] = [s for s in signals.classify(_row(), NOW, None, JOB)
                   if s.kind == signals.STUCK]
        assert (stuck.cause, stuck.alert, stuck.detail) == (
            signals.STUCK_WINDOW, False, JOB["line"])

    def test_every_other_row_is_as_it_was(self):
        assert not [s for s in signals.classify(_row(), NOW) if s.kind == signals.STUCK]

    def _document(self, lost):
        row = _row()
        snapshot = SimpleNamespace(
            rows=[row], project=SimpleNamespace(to_dict=lambda: {"key": KEY}, name="Heap"),
            scanned_at=NOW, elapsed=0.0, host_processes={}, unread=None, skew=None)
        return assess([snapshot], NOW, lost=lost)["projects"][0]["rows"][0]

    def test_the_document_carries_the_job_by_project_and_session(self):
        body = self._document({(KEY, "s9"): JOB, (KEY, "s8"): {}})
        assert body["lost"] == JOB
        assert "stuck" in [s["kind"] for s in body["signals"]]
        assert self._document({("/other", "s9"): JOB})["lost"] is None
        assert self._document(None)["lost"] is None

    @pytest.mark.parametrize("why", sorted(set(chain.LOST_WORDS)))
    def test_its_card_is_a_problem_that_says_where_to_act(self, home, why):
        row = {**self._document({(KEY, "s9"): {**JOB, "why": why}}),
               "project_name": "Heap"}
        view = panel.view(_doc([row]), acting=True, starting=True)
        [group] = [g for g in view["groups"] if g["cards"]]
        [card] = group["cards"]
        assert group["id"] == "problems"
        assert card["chips"][0]["text"] == "Window gone"
        assert card["note"] == panel._LOST[why]
        assert card["button"] is None and card["reply"] is None
        assert "s9" not in card["note"] and "invariant session" not in card["note"]

    def test_the_page_words_every_reason_the_chain_gives(self):
        assert set(panel._LOST) == set(chain.LOST_WORDS)
        assert panel._window_gone({}) == panel._LOST["unknown"]


# -- the page's chain --------------------------------------------------------------------


class TestThePage:
    def _screen(self, home, state, queue=()):
        view = _view(home, _entries(*queue), ledger={KEY: state})
        return view["projects"][0]["chain"], view["chain"]["projects"][KEY]

    def test_a_job_nothing_reopens(self, home):
        line, screen = self._screen(home, {"current": _lost()})
        assert line == "Chain: stuck on Q1"
        assert screen["chips"][0] == {"text": "Stuck on Q1", "tone": "problem"}
        assert screen["lead"].startswith("It waits for you")
        assert screen["going_on"][0] == panel._LOST["spent"]
        assert now_card(screen)["line"] == "It has no window on the Mac"
        assert [c["row"].endswith("chain:renew") for c in screen["controls"]] == [True]
        assert any("why spent" in text and "3 tries" in text and "next none" in text
                   for text in screen["technical"]["lines"])

    def test_a_job_reopened_by_itself_asks_nothing(self, home):
        line, screen = self._screen(home, {"current": _lost(DUE)})
        assert line == "Chain: reopening Q1"
        assert screen["lead"].startswith("Nothing is asked of you")
        assert [c["row"].endswith("chain:pause") for c in screen["controls"]] == [True]

    def test_paused_says_both_and_offers_resume(self, home):
        line, screen = self._screen(home, {
            "current": _lost({**LOST, "why": "paused"}),
            "paused": {"reason": "x", "by": "user", "since": "t"}})
        assert line == "Chain: paused"
        assert screen["going_on"][1] == panel._LOST["paused"]
        assert [c["row"].endswith("chain:resume") for c in screen["controls"]] == [True]

    def test_an_idle_chain_that_stopped_trying(self, home):
        line, screen = self._screen(home, {"idle": {**IDLE, "failed": 2, "due_epoch": None}},
                                    (("IDEA_1", {}),))
        assert line == "Chain: not running · 1 queued"
        assert screen["lead"] == "It waits for you to start it. Until you do, nothing here runs."
        assert "2 entries in a row did not start" in screen["going_on"][0]
        assert now_card(screen)["title"] == "Nothing is running" and now_card(screen)["actions"]

    def test_an_idle_chain_that_starts_by_itself_asks_nothing(self, home):
        line, screen = self._screen(home, {"idle": IDLE}, (("IDEA_1", {}),))
        assert line == "Chain: starting soon · 1 queued"
        assert screen["lead"].startswith("Nothing is asked of you.")
        assert "starts by itself" in screen["going_on"][0]

    @pytest.mark.parametrize("window, words", [
        ({"name": "fix-the-thing-3f2a", "session": "3f2a"}, "The window Fix the thing is open"),
        ({"name": "demo-x", "session": None}, "The window Demo x is open"),
        ({"name": None, "session": None}, "A Claude window is open"),
    ])
    def test_an_open_window_that_holds_the_queue_is_named(self, home, window, words):
        line, screen = self._screen(
            home, {"idle": {**IDLE, "window": window, "due_epoch": None}}, (("IDEA_1", {}),))
        assert line == "Chain: waiting for a window to close · 1 queued"
        assert screen["going_on"][0].startswith(words)

    @pytest.mark.parametrize("limit, line, lead", [
        (chain.HOURS, "waiting for its hours",
         ("Nothing is asked of you. The queued work waits for the hours work may start in here, "
          "then starts by itself.")),
        (chain.DAILY_CAP, "done starting for today",
         ("Nothing is asked of you. This project has had its starts for today; the queued work "
          "starts by itself tomorrow.")),
        (chain.MACHINE_CAP, "waiting for a session to end",
         ("Nothing is asked of you. As many sessions run on the Mac as you allow; the queued "
          "work starts by itself once one ends.")),
        ("a_later_limit", "waiting for a limit",
         ("Nothing is asked of you. A limit you set holds the queued work, which starts by "
          "itself once that allows it.")),
    ])
    def test_an_idle_chain_a_limit_holds_names_it(self, home, limit, line, lead):
        why = "oracle.chain.daily_cap is 3"
        said, screen = self._screen(
            home, {"idle": {**IDLE, "withheld": why, "limit": limit, "due_epoch": None}},
            (("IDEA_1", {}),))
        assert said == f"Chain: {line} · 1 queued"
        assert screen["lead"] == lead + " You can start it yourself below."
        assert screen["chips"][0]["text"] == "Waiting for a limit"
        assert "session" not in screen["going_on"][0] and why not in screen["going_on"][0]
        assert f"Held: {why}" in screen["technical"]["lines"]

    def test_starts_that_stopped_are_said_before_what_else_holds_it(self, home):
        idle = {**IDLE, "failed": 2, "window": {"name": "demo-x", "session": None},
                "withheld": "a cap", "limit": chain.DAILY_CAP, "due_epoch": None}
        line, _ = self._screen(home, {"idle": idle}, (("IDEA_1", {}),))
        assert line == "Chain: not running · 1 queued"
        assert "did not start" in chain.idle_line(idle)

    @pytest.mark.parametrize("why", sorted(chain.LOST_WORDS))
    def test_only_spent_tries_offer_resume_every_other_reason_keeps_pause(self, home, why):
        due = NOW + 300 if why == chain.LOST_AGAIN else None
        _, screen = self._screen(
            home, {"current": _lost({**LOST, "why": why, "next_epoch": due})})
        action = "renew" if why == chain.LOST_SPENT else "pause"
        assert [c["row"].endswith(f"chain:{action}") for c in screen["controls"]] == [True]
        assert ("Resume" in panel._LOST[why]) is (why == chain.LOST_SPENT)

    def test_resume_renews_the_tries_through_the_command(self, home):
        derived = _derive(home, f"{KEY}|chain:renew", ledger={KEY: {"current": _lost()}})
        assert derived.argv == ("invariant", "oracle", "chain", "resume", KEY)
        words = panel.chain_confirm_words("renew", "Heap", derived.facts, derived.argv,
                                          derived.cwd)
        assert words["title"] == "Reopen the window of Q1?"
        refused = _derive(home, f"{KEY}|chain:renew", ledger={KEY: {"current": _current()}})
        assert "spent" in refused

    def test_every_action_with_an_argv_says_what_it_acts_on(self):
        assert set(chainview._FACTS) == set(chainview._ARGV)


# -- the commands --------------------------------------------------------------------------


def _write(state: dict) -> None:
    index = cli_main._project_index()
    HomeStore(index.home).write(chainstep.LEDGER_FILE, {"version": 1, "notices": [], "projects": {
        index.match("demo").key: state}})


class TestTheCommands:
    def _status(self, capsys):
        capsys.readouterr()
        assert main(["oracle", "chain", "status", "demo"]) == 0
        text = capsys.readouterr().out
        assert main(["oracle", "chain", "status", "demo", "--json"]) == 0
        return text, _json(capsys)

    def test_stuck_says_why_and_what_comes_next(self, project, capsys):  # noqa: F811
        _write({"current": _lost(DUE)})
        text, out = self._status(capsys)
        first = text.splitlines()[0]
        assert first.startswith("demo: stuck: the window of Q1 IDEA_7 has been gone since ")
        assert "number 4" in first or "next try" in first
        assert "running" not in first.split("; following")[0]
        [row] = out["projects"]
        assert row["status"] == "stuck" and row["why"] in first
        assert only(row["current"])["lost"]["why"] == "again"

    @pytest.mark.parametrize("state, said", [
        ({"current": _current()}, "demo: running; following Q1"),
        ({"current": _current(state="launching")}, "demo: starting; "),
        ({}, "demo: idle; following nothing"),
        ({"idle": IDLE}, "demo: idle: Q1 IDEA_1 is next, and starts by itself at "),
        ({"idle": {**IDLE, "window": {"name": "demo-x", "session": None}}},
         "demo: idle: Q1 IDEA_1 is next, and waits while the window demo-x is open here"),
        ({"idle": {**IDLE, "withheld": "the daily cap holds it"}},
         "demo: idle: Q1 IDEA_1 is next, and waits: the daily cap holds it"),
        ({"idle": {**IDLE, "failed": 2}},
         "demo: idle: Q1 IDEA_1 is next, but 2 entries in a row did not start"),
        ({"paused": {"reason": "lunch"}}, "demo: PAUSED: lunch; following nothing"),
        ({"paused": {"reason": "lunch"}, "current": _lost({**LOST, "why": "paused"})},
         "demo: PAUSED: lunch; the window of Q1 IDEA_7 has been gone"),
    ])
    def test_each_word(self, project, capsys, state, said):  # noqa: F811
        _write(state)
        assert self._status(capsys)[0].startswith(said)

    def test_it_says_when_no_watcher_keeps_it_true(self, project, capsys):  # noqa: F811
        _write({"current": _current()})
        text, out = self._status(capsys)
        assert "no watcher is keeping this true: none has run" in text
        assert out["watcher"] == {"stale": True, "age": None}
        index = cli_main._project_index()
        HomeStore(index.home).write("oracle/snapshot.json", {"interval": 5.0})
        text, out = self._status(capsys)
        assert "no watcher" not in text and out["watcher"]["stale"] is False

    def test_resume_says_the_tries_start_over(self, project, capsys):  # noqa: F811
        _write({"current": _lost()})
        capsys.readouterr()
        assert main(["oracle", "chain", "resume", "demo"]) == 0
        text = capsys.readouterr().out
        assert "not paused; its tries to open a window start over" in text
        assert main(["oracle", "chain", "resume", "demo"]) == 0
        assert "nothing to resume" in capsys.readouterr().out

    def test_the_last_look_scans_the_one_project(self, project):  # noqa: F811
        assert main(["session", "start", "work"]) == 0
        index = cli_main._project_index()
        look = cli_main._chain_looker(index)
        found = look(index.match("demo").key)
        assert [r["name"].split("-")[0] for r in found["rows"]] == ["work"]
        assert cli_main._chain_hands(index).look is not None

    def test_the_watchers_step_carries_the_machine_cap(self, project, monkeypatch):  # noqa: F811
        monkeypatch.setattr("invariant.oracle.chainstep.machine_cap", lambda config: 3)
        step = cli_main._oracle_chain_step(cli_main._project_index(), None)
        assert step.user_limits().machine_cap == 3

    def test_the_list_and_the_watcher_carry_it(self, project, capsys):  # noqa: F811
        assert main(["session", "start", "work"]) == 0
        index = cli_main._project_index()
        sid = cli_main.Context().sessions.list()[0].id
        _write({"current": _lost(session=sid)})
        capsys.readouterr()
        assert main(["oracle", "list", "--json"]) == 0
        [row] = json.loads(capsys.readouterr().out)["projects"][0]["rows"]
        assert row["lost"]["why"] == "spent"
        tick = Watcher(index, notifier=None, clock=time.time,
                       cache=cli_main._oracle_cache()).tick()
        [row] = tick.document["projects"][0]["rows"]
        assert row["lost"]["why"] == "spent"
        assert not [a for a in tick.alerts if a["kind"] == "stuck"]


def test_the_readings_agree(home):
    """The phone's status is the ledger's own word, told apart by who acts."""
    _ledger(home, {KEY: {"current": _lost()}})
    assert chainview.STUCK_CHAIN == chainstep.standing({"current": [_lost()]})
