"""The oracle's control panel view model (IDEA_027 increment 3, ADR-009 D2-D5, D8).

``oracle/panel`` is pure: it reads the ``assess`` document and answers what the
phone draws. These tests pin the four things the design of record
(docs/architecture/oracle-panel.md) asks of it:

* **the groups** and their order: needs you, problems, working, idle, with the
  quiet orphan hosts and leaked worktrees on a screen of their own;
* **the summary strip**, whose counts never move the layout (a 0 still shows);
* **the one wording table**: every chip, sentence, button and confirm title is
  spelled here, and a fact the table does not know gets no phrase;
* **nothing engine-shaped on the default view**: no path, argv, pid, host id or
  state name. Those live under "Technical details".
"""

from __future__ import annotations

import json
import re

import pytest
import test_oracle_scan

from invariant.oracle import alerts, panel
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex
from invariant.oracle.recommend import assess
from invariant.oracle.scan import ScanCache, scan_all

#: The WHY for a discovery that produced nothing: none found, or no choice (BUG_093).
WHY_DISCOVERY = ("invariant could not get a value for destination_id: its discovery "
                 "found none, or could not choose between several.")

machine_world = test_oracle_scan.machine_world

NOW = 1_792_640_000.0


def iso(epoch: float) -> str:
    return test_oracle_scan.iso(epoch)


def sig(kind, cause="", alert=True, severity="high", detail="d"):
    return {"kind": kind, "cause": cause, "alert": alert, "severity": severity,
            "detail": detail, "key": f"K|s|{kind}|"}


def step(argv, kind="run", cwd="/r/.claude/worktrees/p-wt-s1", env=None, label="do it"):
    return {"label": label, "argv": list(argv), "cwd": cwd, "kind": kind,
            "env": dict(env or {}), "detail": ""}


def host(host_id="2abd173c-1111-2222-3333-444455556666", pid=4242, alive=True,
         current=True, attention=None):
    return {"host_session_id": host_id, "current": current, "pid": pid, "alive": alive,
            "attention": attention, "attention_written": None, "transcript_written": None}


def session(sid="s1", name="suggestion-band-height-s1", signals=(), recommendation=None,
            hosts=(), pipeline=None, state="isolated", stage="working", project="K",
            last_activity=None, worktree="/r/.claude/worktrees/p-wt-s1",
            branch="session/s1", heartbeat=None, plan_touched=None, host_ended=False,
            turn_state=None):
    return {
        "kind": "session", "project": project, "project_name": "Heap", "root": "/r",
        "session_id": sid, "name": name, "state": state, "stage": stage,
        "worktree": worktree, "branch": branch, "origin": "/r", "stranded": False,
        "host_ended": host_ended, "plan_done": 0, "plan_total": 0, "plan_complete": False,
        "heartbeat": heartbeat, "plan_touched": plan_touched, "pipeline": pipeline,
        "hosts": list(hosts), "last_activity": last_activity, "path": None, "error": None,
        "adoptable": [], "previous_session": None,
        "signals": list(signals), "recommendation": recommendation, "gates": None,
        "turn_state": turn_state,
    }


def orphan(host_id="9c1e02aa-0000-0000-0000-000000000000", signals=(), alive=True,
           last_activity=None):
    row = session(sid=None, name=None, signals=signals, hosts=[host(host_id, alive=alive)],
                  state=None, stage=None, worktree=None, branch=None,
                  last_activity=last_activity)
    row["kind"] = "host"
    return row


def leaked(path="/r/.claude/worktrees/p-wt-0c269de4", branch="session/0c269de4"):
    row = session(sid=None, name=None, state=None, stage=None, worktree=None, branch=branch)
    row["kind"] = "worktree"
    row["path"] = path
    row["signals"] = [sig("leaked_worktree", alert=False, severity="info")]
    return row


def pipeline(methodology="bugfix", state="fixing", terminal=False, task="", failed=None):
    last = {"phase": state, "passed": False, "failed": failed} if failed is not None else None
    return {"methodology": methodology, "state": state, "task": task, "terminal": terminal,
            "landed": False, "red_phase": "red", "test_runs": 1 if last else 0,
            "last_test": last, "transitions": 0, "written_ns": None}


def doc(*rows, name="Heap", key="K"):
    return {"now": NOW, "projects": [{"project": {"key": key, "name": name, "root": "/r"},
                                      "scanned_at": NOW, "elapsed": 0.0,
                                      "rows": list(rows)}]}


def waiting(kind="permission", since=NOW - 240, turn="running"):
    return {"waiting": {"kind": kind, "message": "Allow Bash?", "since": iso(since)},
            "turn": turn, "turn_since": iso(since - 60)}


def cards(shown, group):
    found = next((g for g in shown["groups"] if g["id"] == group), None)
    return found["cards"] if found else []


# -- groups and order ----------------------------------------------------------------


class TestGroups:
    def test_each_row_joins_the_first_group_whose_rule_holds(self):
        rows = [
            session("w", signals=[sig("waiting", "permission")],
                    hosts=[host(attention=waiting())]),
            session("f", signals=[sig("finished", "reviewed", severity="low")]),
            session("t", signals=[sig("error", "tests")], pipeline=pipeline(failed=52)),
            session("g", signals=[sig("gate_blocked", severity="medium")]),
            session("k", signals=[sig("stuck", severity="medium")]),
            session("s", signals=[sig("stuck", "reported", severity="medium")]),
            session("l", signals=[sig("stalled", "limit", severity="medium")]),
            session("u", signals=[sig("docs_granted", severity="medium")]),
            session("h", signals=[sig("host_gone", alert=False, severity="info")]),
            session("x", signals=[sig("stranded", alert=False, severity="info")]),
            session("r", hosts=[host(attention={"turn": "running"})], turn_state="busy"),
            session("y", signals=[sig("your_turn", alert=False, severity="info")]),
            session("p", signals=[sig("parked", alert=False, severity="info")]),
            session("d", signals=[sig("teardown_pending", alert=False, severity="info")]),
            session("n"),
            orphan(),
            leaked(),
        ]
        shown = panel.view(doc(*rows))
        assert [g["id"] for g in shown["groups"]] == ["needs", "problems", "working", "idle"]
        ids = {g["id"]: [c["row"].split("|")[1] for c in g["cards"]] for g in shown["groups"]}
        assert sorted(ids["needs"]) == ["f", "s", "u", "w"]
        assert sorted(ids["problems"]) == ["g", "h", "k", "l", "t", "x"]
        assert ids["working"] == ["r"]
        assert sorted(ids["idle"]) == ["d", "n", "p", "y"]
        assert shown["summary"] == {"needs": 4, "problems": 6, "working": 1, "leftovers": 2}

    def test_a_problem_outranks_a_running_turn(self):
        row = session("t", signals=[sig("error", "tests")], pipeline=pipeline(failed=77),
                      hosts=[host(attention={"turn": "running"})], turn_state="busy")
        shown = panel.view(doc(row))
        assert [g["id"] for g in shown["groups"]] == ["problems"]
        texts = [c["text"] for c in cards(shown, "problems")[0]["chips"]]
        assert texts == ["77 tests failing", "Claude is working"]

    def test_a_gone_host_is_not_working(self):
        row = session("t", hosts=[host(alive=False, attention={"turn": "running"})],
                      turn_state="idle")
        assert [g["id"] for g in panel.view(doc(row))["groups"]] == ["idle"]

    @pytest.mark.parametrize("state", ["idle", "waiting", None])
    def test_working_is_the_documents_turn_state_not_the_attention_turn(self, state):
        """BUG_087: a stale running turn the predicate calls idle is not working."""
        row = session("r", hosts=[host(attention={"turn": "running"})], turn_state=state)
        shown = panel.view(doc(row))
        assert [g["id"] for g in shown["groups"]] == ["idle"]
        assert "Claude is working" not in [c["text"] for c in cards(shown, "idle")[0]["chips"]]

    def test_a_host_only_its_own_status_says_is_waiting_needs_you(self):
        row = orphan(signals=[sig("waiting", "input")])
        row["turn_state"] = "waiting"
        shown = panel.view(doc(row))
        assert [g["id"] for g in shown["groups"]] == ["needs"]
        card = cards(shown, "needs")[0]
        assert [c["text"] for c in card["chips"]] == ["Waiting for you"]
        assert card["button"] is None and card["tap"] is True
        going = shown["details"][card["row"]]["going_on"][0]
        assert going == "Claude is waiting for your next message."

    def test_an_orphan_host_that_alerts_stays_in_its_group(self):
        row = orphan(signals=[sig("waiting", "question")])
        row["hosts"][0]["attention"] = waiting("question")
        shown = panel.view(doc(row))
        assert [g["id"] for g in shown["groups"]] == ["needs"]
        assert shown["summary"]["leftovers"] == 0
        assert cards(shown, "needs")[0]["title"] == "A Claude window with no session"

    def test_an_unreadable_record_is_a_problem(self):
        row = session("bad", signals=[sig("error", "record")])
        row["kind"] = "error"
        shown = panel.view(doc(row))
        card = cards(shown, "problems")[0]
        assert card["title"] == "A record invariant cannot read"
        # One session's record, not the project (ADR-043 increment 6).
        assert [c["text"] for c in card["chips"]] == ["Cannot read this record"]

    def test_within_a_group_severity_then_the_oldest_condition_first(self):
        rows = [
            session("low", signals=[sig("finished", "ready", severity="low")]),
            session("new", signals=[sig("waiting", "permission")],
                    hosts=[host(attention=waiting(since=NOW - 60))]),
            session("old", signals=[sig("waiting", "question")],
                    hosts=[host(attention=waiting("question", since=NOW - 3600))]),
            session("med", signals=[sig("waiting", "permission", severity="medium")],
                    hosts=[host(attention=waiting(since=NOW - 9 * 3600))]),
        ]
        order = [c["row"].split("|")[1] for c in cards(panel.view(doc(*rows)), "needs")]
        assert order == ["old", "new", "med", "low"]

    def test_ties_keep_the_documents_order(self):
        rows = [session(s, signals=[sig("finished", "ready", severity="low")])
                for s in ("b", "a", "c")]
        order = [c["row"].split("|")[1] for c in cards(panel.view(doc(*rows)), "needs")]
        assert order == ["b", "a", "c"]

    def test_an_empty_group_is_not_drawn_and_an_empty_machine_says_so(self):
        shown = panel.view({"now": NOW, "projects": []})
        assert shown["groups"] == []
        assert shown["summary"] == {"needs": 0, "problems": 0, "working": 0, "leftovers": 0}
        assert shown["empty"] == "Nothing needs you."
        assert shown["information"] is None
        assert panel.view(doc(session("n")))["empty"] is None

    def test_the_strip_has_four_tiles_and_a_zero_still_shows(self):
        tiles = panel.view(doc(session("n")))["tiles"]
        assert [(t["id"], t["label"], t["count"], t["href"]) for t in tiles] == [
            ("needs", "Need you", 0, "#needs"),
            ("problems", "Problems", 0, "#problems"),
            ("working", "Working", 0, "#working"),
            ("leftovers", "Leftovers", 0, "#leftovers"),
        ]

    def test_the_document_title_counts_what_needs_attention(self):
        rows = [session("w", signals=[sig("waiting", "permission")],
                        hosts=[host(attention=waiting())]),
                session("t", signals=[sig("error", "tests")])]
        assert panel.view(doc(*rows))["doc_title"] == "(2) Sessions"
        assert panel.view(doc(session("n")))["doc_title"] == "Sessions"

    def test_full_cards_for_needs_and_problems_compact_for_the_rest(self):
        rows = [session("t", signals=[sig("error", "tests")]),
                session("r", hosts=[host(attention={"turn": "running"})], turn_state="busy"),
                session("n")]
        shown = panel.view(doc(*rows))
        assert {g["id"]: g["compact"] for g in shown["groups"]} == {
            "problems": False, "working": True, "idle": True}
        assert [g["heading"] for g in shown["groups"]] == ["Problems", "Working", "Idle"]


# -- the cards ---------------------------------------------------------------------------


class TestCards:
    def test_a_permission_card_has_no_button_and_says_where_to_answer(self):
        row = session("w", signals=[sig("waiting", "permission")],
                      hosts=[host(attention=waiting())],
                      recommendation=step((), kind="info"))
        card = cards(panel.view(doc(row), acting=True), "needs")[0]
        assert card["button"] is None and card["tap"] is True
        assert card["note"] == "Answer it in Claude on your Mac or phone."
        assert card["age"] == "4 min"
        assert card["project"] == "Heap"
        assert [c["text"] for c in card["chips"]] == ["Waiting for your permission"]

    def test_a_waiting_row_gets_no_button_even_with_a_runnable_step(self):
        row = session("w", signals=[sig("waiting", "question")],
                      hosts=[host(attention=waiting("question"))],
                      recommendation=step(("invariant", "pipeline", "test")))
        shown = panel.view(doc(row), acting=True)
        assert cards(shown, "needs")[0]["button"] is None
        assert shown["details"]["K|w"]["step"]["button"] is None

    def test_a_runnable_step_gets_its_button_only_when_the_page_acts(self):
        row = session("t", signals=[sig("error", "tests")], pipeline=pipeline(failed=52),
                      recommendation=step(("invariant", "pipeline", "test", "--id", "s1")))
        card = cards(panel.view(doc(row), acting=True), "problems")[0]
        assert card["button"] == {"text": "Re-run tests…"} and card["tap"] is False
        assert cards(panel.view(doc(row)), "problems")[0]["button"] is None

    def test_the_title_is_the_name_without_its_id_else_the_task(self):
        named = session("4b7b00c1", name="suggestion-band-height-4b7b00c1")
        tasked = session("s2", name=None, pipeline=pipeline(task="Fix the band"))
        bare = session("s3", name=None)
        shown = panel.view(doc(named, tasked, bare))
        titles = [c["title"] for c in cards(shown, "idle")]
        assert titles == ["Suggestion band height", "Fix the band", "Unnamed session"]

    def test_the_note_says_the_window_closed_and_the_phase(self):
        row = session("t", signals=[sig("error", "tests"), sig("parked", alert=False)],
                      pipeline=pipeline("bugfix", "fixing", failed=52), host_ended=True)
        card = cards(panel.view(doc(row)), "problems")[0]
        # Nothing to press: the note ends with where to act (ADR-043 increment 6).
        assert card["note"] == ("Its Claude window closed. Fixing a bug. Go on with it in its "
                                "own window on the Mac.")
        assert [c["text"] for c in card["chips"]] == ["52 tests failing", "Paused"]
        assert [c["tone"] for c in card["chips"]] == ["problem", "idle"]

    def test_a_compact_card_reads_phase_and_last_activity(self):
        row = session("r", hosts=[host(attention={"turn": "running"})], turn_state="busy",
                      pipeline=pipeline("tdd", "red"), last_activity=NOW - 70)
        card = cards(panel.view(doc(row)), "working")[0]
        assert card["line"] == "Writing tests · active 1 min ago"
        bare = session("n", last_activity=NOW - 5)
        assert cards(panel.view(doc(bare)), "idle")[0]["line"] == "Active now"
        quiet = session("q")
        assert cards(panel.view(doc(quiet)), "idle")[0]["line"] == ""

    def test_a_terminal_or_unknown_phase_is_never_shown(self):
        done = session("d", pipeline=pipeline("tdd", "committed", terminal=True),
                       last_activity=NOW - 120)
        own = session("o", pipeline=pipeline("house-rules", "polishing"),
                      last_activity=NOW - 120)
        lines = [c["line"] for c in cards(panel.view(doc(done, own)), "idle")]
        assert lines == ["Active 2 min ago", "Active 2 min ago"]

    def test_unknown_signals_get_no_chip(self):
        row = session("u", signals=[sig("novel_kind", alert=False, severity="info")])
        assert cards(panel.view(doc(row)), "idle")[0]["chips"] == []


# -- wording ------------------------------------------------------------------------------


class TestWording:
    def test_ages(self):
        assert [panel.age_text(s) for s in (0, 59, 60, 3599, 3600, 2 * 86400 - 1,
                                            2 * 86400, 9 * 86400)] == [
            "now", "now", "1 min", "59 min", "1 h", "47 h", "2 days", "9 days"]

    def test_every_step_the_recommender_names_has_words(self):
        argvs = [
            ("invariant", "pipeline", "test", "--id", "s"),
            ("invariant", "pipeline", "gates", "--id", "s"),
            ("invariant", "context", "--id", "s"), ("invariant", "session", "review", "--id", "s"),
            ("invariant", "session", "merge", "--id", "s"),
            ("invariant", "session", "teardown", "--id", "s"),
            ("invariant", "session", "reap", "--dry-run"),
            ("invariant", "session", "resume", "--id", "s"),
            ("invariant", "session", "resume", "--id", "s", "--force"),
            ("invariant", "session", "adopt", "h", "--id", "s"), ("invariant", "doctor"),
        ]
        words = [panel.step_words(a) for a in argvs]
        assert all(w is not None for w in words)
        assert [w.button for w in words] == [
            "Re-run tests…", "Show blockers…", "Show its instructions…", "Review…", "Merge…",
            "Clean up…", "Check clean-up…", "Resume…", "Resume…", "Attach…", "Check setup…"]
        assert words[7].title == "Resume in a new Claude window?"
        assert words[8].title == "Take over in a new Claude window?"
        assert words[5].destructive is True
        assert sum(w.destructive for w in words) == 1
        for w in words:
            assert w.button.endswith("…") and not w.run.endswith("…")
            assert w.run not in ("Run it", "OK")

    def test_an_unknown_command_has_no_words(self):
        assert panel.step_words(("invariant", "frobnicate")) is None
        assert panel.step_words(("rm", "-rf", "/")) is None
        assert panel.step_words(()) is None

    def test_lanes_and_phases(self):
        assert panel.lane_text("bugfix") == "bug fix"
        assert panel.lane_text("tdd") == "feature"
        assert panel.lane_text("none") is None
        assert panel.lane_text("house-rules") is None
        assert panel.phase_text("bugfix", "reproducing") == "Reproducing the bug"
        assert panel.phase_text("spec-first", "implementing") == "Building"
        assert panel.lane_text("docs-project") == "docs"
        assert panel.phase_text("docs-project", "drafting") == "Writing docs"
        assert panel.phase_text("house-rules", "green") is None
        assert panel.phase_text("house-rules", "reviewing") is None

    def test_a_gate_refusal_names_the_rules_it_knows(self):
        known = session("g", signals=[sig("gate_blocked", severity="medium")],
                        hosts=[host(attention={"turn": "ended", "blocked": {
                            "rules": ["test.all_pass", "x.unknown"], "surface": "stop",
                            "since": iso(NOW - 300)}})])
        shown = panel.view(doc(known))
        assert shown["details"]["K|g"]["going_on"][0] == (
            "A check refused the last step: the tests must pass.")
        unknown = session("u", signals=[sig("gate_blocked", severity="medium")],
                          hosts=[host(attention={"turn": "ended", "blocked": {
                              "rules": ["x.unknown"], "since": iso(NOW - 300)}})])
        going = panel.view(doc(unknown))["details"]["K|u"]["going_on"]
        assert going[0] == "A check refused the last step."

    def test_the_fixed_strings_cover_what_the_page_says(self):
        for key in ("title", "live", "stale", "never", "refresh", "details", "back",
                    "going_on", "next_step", "more_actions", "recent", "technical",
                    "command", "copy", "copied", "exact", "runs_as", "cancel", "expires",
                    "expired", "look_again", "this_deletes", "cannot_undo", "show_output",
                    "done", "loading", "refresh_failed", "lost", "unreached",
                    "confirm_failed", "not_run", "remote_control"):
            assert panel.WORDS[key], key
        assert panel.WORDS["live"].format(age=6) == "Live · updated 6 s ago"
        assert panel.WORDS["stale"].format(age=60) == "Stale · updated 60 s ago"
        assert panel.WORDS["expires"].format(time="1:54") == (
            "Nothing happens unless you confirm it. This expires in 1:54")


# -- the detail view ------------------------------------------------------------------------


class TestDetail:
    def row(self, **extra):
        return session(
            "4b7b00c1", name="suggestion-band-height-4b7b00c1",
            signals=[sig("error", "tests"), sig("parked", alert=False)],
            pipeline=pipeline("bugfix", "fixing", failed=52), host_ended=True,
            hosts=[host(pid=None, alive=None, attention={
                "turn": "ended", "turn_since": iso(NOW - 3 * 3600),
                "degraded": {"event": "Stop", "error": "boom", "since": iso(NOW - 600)}})],
            recommendation=step(("invariant", "pipeline", "test", "--id", "4b7b00c1")),
            plan_touched=NOW - 7200, **extra)

    def test_the_header_what_is_going_on_and_the_step(self):
        detail = panel.view(doc(self.row()), acting=True)["details"]["K|4b7b00c1"]
        assert detail["kicker"] == "Heap · bug fix"
        assert detail["title"] == "Suggestion band height"
        assert detail["going_on"][:2] == [
            "The last test run had 52 failures.",
            "No Claude window is working on it. Resume it to go on.",
        ]
        assert detail["step"] == {
            "name": "Re-run the tests",
            "sentence": "Runs the tests this session last ran in Heap, in its own folder "
                        "and with its own settings, and records the result. Nothing is "
                        "changed or deleted.",
            "button": {"text": "Re-run tests…"},
            "copy": "invariant pipeline test --id 4b7b00c1",
        }

    def test_chips_carry_their_age_where_the_fact_has_a_time(self):
        row = session("w", signals=[sig("waiting", "permission")],
                      hosts=[host(attention=waiting(since=NOW - 3 * 3600))])
        chips = panel.view(doc(row))["details"]["K|w"]["chips"]
        assert [c["text"] for c in chips] == ["Waiting for your permission 3 h"]

    def test_recent_lists_only_dated_events_newest_first_with_this_devices_actions(self):
        jobs = [{"id": "j1", "row": "K|4b7b00c1", "argv": ["invariant", "pipeline", "test"],
                 "kind": "run", "state": "done", "ok": False, "status": 1, "elapsed": 2.2,
                 "started": NOW - 60},
                {"id": "j2", "row": "K|other", "argv": ["invariant", "doctor"], "kind": "run",
                 "state": "done", "ok": True, "status": 0, "elapsed": 1, "started": NOW}]
        detail = panel.view(doc(self.row()), jobs=jobs)["details"]["K|4b7b00c1"]
        assert detail["recent"] == [
            {"text": "Run tests: Failed, exit 1", "at": NOW - 60},
            {"text": "A hook failed", "at": NOW - 600},
            {"text": "Its plan was updated", "at": NOW - 7200},
            {"text": "Claude finished its turn", "at": NOW - 3 * 3600},
        ]

    def test_technical_details_hold_the_engine_names(self):
        detail = panel.view(doc(self.row()))["details"]["K|4b7b00c1"]
        assert detail["technical"]["lines"] == [
            "Session 4b7b00c1 · state isolated · lane bugfix:fixing",
            "Host 2abd173c-1111-2222-3333-444455556666 · process id not recorded",
        ]
        assert detail["technical"]["path"] == "/r/.claude/worktrees/p-wt-s1"

    def test_a_host_with_a_pid_and_a_row_with_no_pipeline(self):
        row = session("s9", hosts=[host(pid=4242)])
        detail = panel.view(doc(row))["details"]["K|s9"]
        assert detail["technical"]["lines"] == [
            "Session s9 · state isolated",
            "Host 2abd173c-1111-2222-3333-444455556666 · process id 4242",
        ]
        assert detail["kicker"] == "Heap"
        assert detail["step"] is None and detail["going_on"] == []

    def test_an_info_step_has_no_suggested_step(self):
        row = session("y", signals=[sig("your_turn", alert=False)],
                      recommendation=step((), kind="info"))
        detail = panel.view(doc(row))["details"]["K|y"]
        assert detail["step"] is None
        assert detail["going_on"] == ["Claude finished its turn and is waiting for you."]

    def test_every_sentence_of_the_table(self):
        rows = [
            session("q", signals=[sig("waiting", "question")],
                    hosts=[host(attention=waiting("question", since=NOW - 120))]),
            session("v", signals=[sig("finished", "reviewed", severity="low")]),
            session("y", signals=[sig("finished", "ready", severity="low")]),
            session("k", signals=[sig("stuck", severity="medium")],
                    last_activity=NOW - 1800),
            session("h", signals=[sig("host_gone", alert=False)]),
            session("x", signals=[sig("stranded", alert=False)]),
            session("r", hosts=[host(attention={"turn": "running"})], turn_state="busy",
                    last_activity=NOW - 300),
            session("d", signals=[sig("teardown_pending", alert=False)]),
            session("e", signals=[sig("error", "degraded")]),
            session("t", signals=[sig("error", "tests")]),
        ]
        details = panel.view(doc(*rows))["details"]
        going = {k.split("|")[1]: v["going_on"][0] for k, v in details.items()}
        assert going == {
            "q": "Claude asked you a question 2 min ago. Answer it here or on the Mac.",
            "v": "The review checks passed. It can be merged.",
            "y": "Its plan is complete and its lane has landed. "
                 "It is ready for the review checks.",
            "k": "Claude has been working for 30 min with no sign of progress.",
            "h": "Its Claude window closed without saying so, so nothing is happening "
                 "until you resume it.",
            "x": "The session's folder no longer exists.",
            "r": "Claude is working on it; active 5 min ago.",
            "d": "It is merged. Its folder and branch can be removed.",
            "e": "One of invariant's hooks failed in this session.",
            "t": "The last test run failed.",
        }
        chips = {k.split("|")[1]: [c["text"] for c in v["chips"]] for k, v in details.items()}
        assert chips["k"] == ["No progress for 30 min"]
        assert chips["t"] == ["Tests failing"]
        assert chips["d"] == ["Merged, ready to clean up"]
        assert chips["e"] == ["A hook failed"]


# -- leftovers -------------------------------------------------------------------------------


class TestLeftovers:
    def test_the_row_counts_and_the_screen_lists(self):
        rows = [orphan(f"{n:08x}-0000", last_activity=NOW - 2 * 86400) for n in range(4)]
        rows[1]["hosts"][0]["alive"] = False
        rows[2]["hosts"][0]["alive"] = None
        rows.append(leaked())
        shown = panel.view(doc(*rows))
        assert shown["information"]["rows"] == [{
            "title": "Leftovers",
            "line": "4 Claude windows with no session, 1 left-over folder",
            "opens": "leftovers",
        }]
        screen = shown["leftovers"]
        assert screen["title"] == "Leftovers"
        assert screen["intro"].startswith("Things that outlived their session.")
        hosts, folders = screen["sections"]
        assert (hosts["heading"], hosts["count"], hosts["shown"]) == (
            "Claude windows with no session", 4, 3)
        assert hosts["more"] == "Show 1 more"
        assert [r["title"] for r in hosts["rows"]] == ["Heap · idle 2 days"] * 4
        # No window id on a row: the ids are under Technical details (ADR-043
        # increment 6, guideline 5).
        assert [r["line"] for r in hosts["rows"]] == [
            "Still open on the Mac",
            "Already closed · record only",
            "Cannot tell whether it is still open",
            "Still open on the Mac",
        ]
        assert (folders["heading"], folders["count"], folders["more"]) == (
            "Left-over folders", 1, None)
        assert folders["rows"] == [{"title": "Heap · left-over folder",
                                    "line": "No session uses it. Technical details has its name."}]
        assert screen["technical"][-1] == ("Heap · folder p-wt-0c269de4 · branch "
                                           "session/0c269de4")

    def test_one_of_each_is_singular_and_none_is_no_row(self):
        shown = panel.view(doc(orphan()))
        assert shown["information"]["rows"][0]["line"] == "1 Claude window with no session"
        assert shown["information"]["rows"][0]["title"] == "Leftovers"
        bare = leaked()
        bare["branch"] = None
        technical = panel.view(doc(bare))["leftovers"]["technical"]
        assert technical == ["Heap · folder p-wt-0c269de4 · not on a branch"]
        assert panel.view(doc(session("n")))["information"] is None
        assert orphan()["hosts"][0]["host_session_id"] not in json.dumps(
            panel.view(doc(orphan()))["information"])


# -- the confirm and the result ------------------------------------------------------------


class TestConfirmWords:
    def test_a_safe_step(self):
        row = session("4b7b00c1")
        words = panel.confirm_words(row, "Heap",
                                    ("invariant", "pipeline", "test", "--id", "4b7b00c1"),
                                    "run", "/r/.claude/worktrees/p-wt-s1", {}, launch=None)
        assert words == {
            "title": "Re-run the tests?",
            "sentence": "Runs the tests this session last ran in Heap, in its own folder "
                        "and with its own settings, and records the result. Nothing is "
                        "changed or deleted.",
            "button": "Run tests",
            "command": "invariant pipeline test --id 4b7b00c1",
            "place": "In Heap › this session's folder",
            "cwd": "/r/.claude/worktrees/p-wt-s1",
            "env": [],
            "launch": None,
            "destructive": False,
            "deletes_heading": "This deletes",
            "deletes": [],
            "names": [],
            "checked": [],
        }

    def test_the_main_checkout_and_elsewhere(self):
        row = session("s1")
        merge = panel.confirm_words(row, "Heap", ("invariant", "session", "merge", "--id", "s1"),
                                    "run", "/r", {}, launch=None)
        assert merge["place"] == "In Heap › main checkout"
        assert merge["button"] == "Merge"
        other = panel.confirm_words(row, "Heap", ("invariant", "doctor"), "run", "/x", {},
                                    launch=None)
        assert other["place"] == "In Heap"

    def test_a_terminal_step_shows_its_launch_line(self):
        words = panel.confirm_words(session("s1"), "Heap",
                                    ("invariant", "session", "resume", "--id", "s1"),
                                    "terminal", "/r", {}, launch="cd /r && claude")
        assert words["launch"] == "cd /r && claude"
        assert "Opens Terminal on your Mac" in words["sentence"]
        assert words["button"] == "Open window"

    def test_the_clean_up_says_what_it_deletes(self):
        words = panel.confirm_words(session("s1"), "Heap",
                                    ("invariant", "session", "teardown", "--id", "s1"),
                                    "run", "/r", {}, launch=None)
        assert words["destructive"] is True
        assert words["deletes"] == ["The folder of Suggestion band height",
                                    "The branch of Suggestion band height"]
        assert words["names"] == ["Folder p-wt-s1", "Branch session/s1"]
        assert words["sentence"].endswith("This cannot be undone.")
        assert words["button"] == "Remove folder and branch"

    def test_an_unknown_step_has_no_words(self):
        assert panel.confirm_words(session("s1"), "Heap", ("rm",), "run", "/r", {},
                                   launch=None) is None


class TestResultWords:
    def job(self, **extra):
        base = {"argv": ["invariant", "pipeline", "test"], "kind": "run", "state": "done",
                "ok": True, "status": 0, "elapsed": 2.2}
        return {**base, **extra}

    def test_each_outcome(self):
        assert panel.result_words(self.job(state="running", ok=None, status=None)) == {
            "headline": "Running…", "line": "Run tests", "tone": "running"}
        assert panel.result_words(self.job()) == {
            "headline": "Done in 3 s", "line": "Run tests", "tone": "ok"}
        assert panel.result_words(self.job(ok=False, status=2, elapsed=0.2)) == {
            "headline": "Failed, exit 2", "line": "Run tests · stopped after 1 s",
            "tone": "failed"}
        resume = ["invariant", "session", "resume", "--id", "s"]
        assert panel.result_words(self.job(argv=resume, kind="terminal", status=None)) == {
            "headline": "Opened in a new window", "line": "Open window", "tone": "ok"}
        assert panel.result_words(self.job(argv=resume, kind="terminal", ok=False,
                                           status=None))["headline"] == "Failed"
        assert panel.result_words(self.job(argv=["rm"]))["line"] == "This step"

    @pytest.mark.parametrize("status, own, last, printed, why", [
        (1, "discovery for 'destination_id' produced nothing (exit 1). The command was: x",
         "4 simulators are booted", True,
         WHY_DISCOVERY),
        (2, 'discovery for "scheme" timed out; the command was: sleep 99', None, True,
         "invariant ran out of time finding a value for scheme."),
        (1, "the merge gates refused this session", "x", True,
         "invariant said: the merge gates refused this session"),
        (4, None, "error: no such table", True, "Failed, exit 4. error: no such table"),
        (None, None, "timed out after 600s", True, "Failed. timed out after 600s"),
        (2, None, None, False, "Failed, exit 2. It printed nothing."),
        (None, None, None, False, "Failed. It printed nothing."),
        (1, None, None, True, "Failed, exit 1. See the full output."),
    ])
    def test_why_names_a_cause_only_when_invariant_wrote_one(self, status, own, last, printed,
                                                              why):
        assert panel.why_words(status, own, last, printed) == why

    def test_the_why_label_is_a_fixed_word(self):
        assert panel.WORDS["why"] == "Why"


# -- the acceptance: nothing engine-shaped on the default view ------------------------------


#: The view keys that hold keys, links and tones, never words a person reads.
_NOT_SHOWN = {"row", "id", "href", "tone", "details", "leftovers"}


def _shown_strings(value, key=None):
    if key in _NOT_SHOWN:
        return
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _shown_strings(v, k)
    elif isinstance(value, list):
        for item in value:
            yield from _shown_strings(item)
    elif isinstance(value, str):
        yield value


def _engine_facts(document) -> set[str]:
    facts = set()
    for project in document["projects"]:
        facts.add(project["project"]["root"])
        for row in project["rows"]:
            for field in ("worktree", "path", "root", "origin", "name", "state", "error"):
                if row.get(field):
                    facts.add(str(row[field]))
            if row.get("pipeline"):
                pipe = row["pipeline"]
                facts.add(f"{pipe['methodology']}:{pipe['state']}")
                facts.add(pipe["state"])
            for h in row.get("hosts") or []:
                facts.add(h["host_session_id"])
                if h.get("pid"):
                    facts.add(str(h["pid"]))
            for s in row.get("signals") or []:
                facts.add(s["kind"])
            advice = row.get("recommendation") or {}
            if advice.get("argv"):
                facts.add(" ".join(advice["argv"]))
                facts.add(advice["argv"][0] + " ")
            if advice.get("cwd"):
                facts.add(advice["cwd"])
    return {f for f in facts if f}


class TestNothingEngineShaped:
    def test_no_default_view_string_holds_a_path_argv_pid_host_id_or_state(
            self, machine_world):
        snapshots = scan_all(ProjectIndex(oracle_home()), clock=lambda: test_oracle_scan.NOW,
                             cache=ScanCache(probe=machine_world["probe"]))
        document = assess(snapshots, test_oracle_scan.NOW)
        shown = panel.view(document, acting=True)
        assert shown["groups"], "the world has sessions to show"
        facts = _engine_facts(document)
        for text in _shown_strings(shown):
            for fact in facts:
                assert not re.search(rf"(?<![\w-]){re.escape(fact)}(?![\w-])", text), (
                    fact, text)
            assert "/" not in text, text

    def test_the_technical_details_hold_them_instead(self, machine_world):
        snapshots = scan_all(ProjectIndex(oracle_home()), clock=lambda: test_oracle_scan.NOW,
                             cache=ScanCache(probe=machine_world["probe"]))
        shown = panel.view(assess(snapshots, test_oracle_scan.NOW))
        live = next(d for k, d in shown["details"].items()
                    if k.endswith("|a-live"))["technical"]
        assert "Session a-live · state working · lane tdd:green" in live["lines"]
        assert any(line.startswith("Host h-live · process id ") for line in live["lines"])
        assert live["path"].endswith("live")


class TestTheEdges:
    def test_an_unreadable_record_with_no_signal_is_still_a_problem(self):
        row = session("bad")
        row["kind"] = "error"
        row["error"] = "JSONDecodeError: line 1"
        shown = panel.view(doc(row))
        assert [g["id"] for g in shown["groups"]] == ["problems"]
        assert "Error: JSONDecodeError: line 1" in shown["details"]["K|bad"]["technical"]["lines"]

    def test_an_unparseable_time_is_no_time(self):
        row = session("w", signals=[sig("waiting", "permission")],
                      hosts=[host(attention={"waiting": {"kind": "permission",
                                                         "since": "not a time"}})])
        card = cards(panel.view(doc(row)), "needs")[0]
        assert card["age"] == ""
        going = panel.view(doc(row))["details"]["K|w"]["going_on"][0]
        assert going.startswith("Claude asked for permission. ")

    def test_a_step_the_table_does_not_know_is_not_offered(self):
        row = session("u", recommendation=step(("invariant", "frobnicate")))
        assert panel.view(doc(row), acting=True)["details"]["K|u"]["step"] is None

    def test_a_clean_up_without_a_folder_or_branch_lists_nothing(self):
        row = session("s1", worktree=None, branch=None)
        words = panel.confirm_words(row, "Heap",
                                    ("invariant", "session", "teardown", "--id", "s1"),
                                    "run", "/r", {}, launch=None)
        assert words["deletes"] == []


# -- close host (IDEA_027 increment 6, ADR-009 D15) ----------------------------------------

HOST_ID = "27885f4e-1111-2222-3333-444455556666"
CLOSE = ["invariant", "oracle", "close-host", HOST_ID, "--pid", "41001",
         "--start", "2026-10-20T09:00:00", "--tty", "ttys004"]


def leftover_row(cause="leftover", alive=True, pid=41001, recommendation="close",
                 conflict=(), idle=2 * 86400):
    row = orphan(HOST_ID, alive=alive, last_activity=NOW - idle,
                 signals=[sig("orphan_host", cause=cause, alert=False, severity="info")])
    view = row["hosts"][0]
    view.update(pid=pid, pid_source="conflict" if conflict else "record",
                pid_conflict=list(conflict), tty="ttys004")
    if recommendation == "close":
        row["recommendation"] = step(CLOSE, cwd="/r")
    elif recommendation == "adopt":
        row["recommendation"] = step(["invariant", "session", "adopt", HOST_ID, "--id", "s4"],
                                     cwd="/r")
    return row


def host_rows(*rows, acting=True):
    return panel.view(doc(*rows), acting=acting)["leftovers"]["sections"][0]["rows"]


class TestCloseHostWords:
    def test_the_step(self):
        words = panel.step_words(CLOSE)
        assert words.button == "Close…"
        assert words.title == "Close this Claude window?"
        assert words.run == "Close window"
        assert words.destructive is True

    def test_the_confirm_says_what_ends_and_what_was_checked(self):
        words = panel.confirm_words(leftover_row(), "Heap", CLOSE, "run", "/r", {},
                                    launch=None, now=NOW)
        assert words["title"] == "Close this Claude window?"
        assert words["sentence"].startswith(
            "Ends Claude in this window, then closes the Terminal tab.")
        assert "claude --resume" in words["sentence"]
        assert words["button"] == "Close window"
        assert words["destructive"] is True
        assert words["deletes_heading"] == "This ends"
        # By its project and idle time; the window and process by name behind the
        # toggle (ADR-043 increment 6, guideline 5).
        assert words["deletes"] == ["The Claude window in Heap, idle 2 days"]
        assert words["names"] == [f"Window {HOST_ID} · process 41001"]
        assert words["checked"] == [
            "No invariant session is using this Claude window",
            "Checked again the moment you press Close window",
        ]
        assert words["command"] == " ".join(CLOSE)
        assert words["place"] == "In Heap › main checkout"

    def test_an_idle_time_not_known_is_left_out(self):
        row = leftover_row()
        row["last_activity"] = None
        words = panel.confirm_words(row, "Heap", CLOSE, "run", "/r", {}, launch=None, now=NOW)
        assert words["deletes"] == ["The Claude window in Heap"]

    def test_the_clean_up_keeps_its_own_heading_and_checks_nothing_yet(self):
        words = panel.confirm_words(session("s1"), "Heap",
                                    ("invariant", "session", "teardown", "--id", "s1"),
                                    "run", "/r", {}, launch=None)
        assert words["deletes_heading"] == "This deletes"
        assert words["checked"] == []

    def test_only_a_close_reports_its_outcome(self):
        assert panel.outcome_words(CLOSE, True, "Claude ended, and its Terminal tab "
                                   "closed.") == "Claude ended, and its Terminal tab closed."
        assert panel.outcome_words(CLOSE, False, "x") == ""
        assert panel.outcome_words(["invariant", "pipeline", "test"], True, "ok") == ""
        assert panel.outcome_words(CLOSE, True, None) == ""

    def test_the_fixed_words(self):
        assert panel.WORDS["this_ends"] == "This ends"
        assert panel.WORDS["checked_now"] == "Checked just now"
        assert panel.WORDS["outcome"] == "What happened"


class TestLeftoverClasses:
    @pytest.mark.parametrize(("cause", "alive", "line"), [
        ("leftover", True, "Still open on the Mac"),
        ("unmanaged", True, "Open, never had a session"),
        ("active", True, "Active, no session"),
        ("gone", False, "Already closed · record only"),
        ("unknown", None, "Cannot tell whether it is still open"),
        ("unknown", True, "Still open on the Mac"),
    ])
    def test_each_class_has_its_line(self, cause, alive, line):
        [row] = host_rows(leftover_row(cause, alive=alive, recommendation=None))
        assert row["line"] == line

    def test_a_conflict_says_its_process_ids_disagree(self):
        conflict = [{"source": "attention", "pid": 3, "alive": False},
                    {"source": "record", "pid": 4, "alive": True}]
        [row] = host_rows(leftover_row("unknown", alive=None, pid=None, conflict=conflict,
                                       recommendation=None))
        assert row["line"] == "Two processes claim it"
        assert row["button"] is None

    def test_a_closable_row_has_a_close_pill_by_its_key(self):
        [row] = host_rows(leftover_row())
        assert row["button"] == {"text": "Close…"}
        assert row["row"] == f"K|host:{HOST_ID}"

    def test_an_adoptable_row_has_an_attach_pill(self):
        [row] = host_rows(leftover_row("unmanaged", recommendation="adopt"))
        assert row["button"] == {"text": "Attach…"}

    def test_a_read_only_page_has_no_pill(self):
        [row] = host_rows(leftover_row(), acting=False)
        assert row["button"] is None

    def test_an_info_step_has_no_pill(self):
        row = leftover_row(recommendation=None)
        row["recommendation"] = step([], kind="info")
        assert host_rows(row)[0]["button"] is None


class TestTechnicalConflict:
    def test_a_conflict_row_says_which_pids_disagree(self):
        conflict = [{"source": "attention", "pid": 3, "alive": False},
                    {"source": "record", "pid": 4, "alive": True}]
        row = session("s1", hosts=[host(HOST_ID, pid=None, alive=None)],
                      signals=[sig("waiting", "permission")])
        row["hosts"][0].update(pid_source="conflict", pid_conflict=conflict)
        lines = panel.view(doc(row))["details"]["K|s1"]["technical"]["lines"]
        assert (f"Host {HOST_ID} · process ids disagree: attention 3 (gone), "
                "record 4 (alive)") in lines
        assert not any("not recorded" in line for line in lines)


# -- IDEA_030 increment 2: start a new session (ADR-009 D16) --------------------------------

NAME = "heap-1026-0049"
NEW_HOST = "5e1f0000-aaaa-bbbb-cccc-000000000001"
TIMEOUT = ("The window did not appear on the Mac within a minute; check the Mac (a trust "
           "prompt or a login may be waiting).")


def start_job(state="done", ok=True, started=NOW - 10, name=NAME, appeared=False, status=None,
              why="", job_id="j1", project="K"):
    job = {"id": job_id, "row": f"{project}|start", "subject": "Heap", "kind": "start",
           "argv": ["/opt/bin/claude", "--name", name, "--remote-control", name], "cwd": "/r",
           "started": started, "remote_control": name, "state": state,
           "ok": ok if state == "done" else None, "status": status, "output": "",
           "elapsed": 3.0, "audit_error": "", "project": project, "appeared": appeared}
    job["words"] = {**panel.result_words(job), "why": why, "outcome": ""}
    return job


def named_orphan(name=NAME, cause="active", alive=True):
    row = orphan(NEW_HOST, signals=[sig("orphan_host", cause, alert=False, severity="info")],
                 alive=alive, last_activity=NOW - 5)
    row["hosts"][0]["launched_name"] = name
    return row


def started(*rows, jobs=(), acting=True, starting=True):
    return panel.view(doc(*rows), acting=acting, jobs=list(jobs), starting=starting)


class TestStartCards:
    def test_a_running_start_is_a_starting_card_under_working(self):
        shown = started(jobs=[start_job(state="running")])
        assert cards(shown, "working") == [{
            "kind": "start", "start": "j1", "state": "starting", "project": "Heap", "title": NAME,
            "line": "Starting…", "chips": [], "result": None}]
        assert shown["summary"]["working"] == 1
        assert [g["id"] for g in shown["groups"]] == ["working"]

    def test_a_window_not_seen_yet_is_still_starting_for_a_minute(self):
        [card] = cards(started(jobs=[start_job(started=NOW - 59)]), "working")
        assert card["state"] == "starting"

    def test_a_window_not_seen_within_a_minute_is_a_failure_that_says_why(self):
        [card] = cards(started(jobs=[start_job(started=NOW - 61)]), "working")
        assert card["state"] == "failed"
        assert card["chips"] == [{"text": "Did not start", "tone": "problem"}]
        assert card["line"] == TIMEOUT
        assert card["result"] == {"headline": "Failed", "line": "Start session",
                                  "tone": "failed", "why": TIMEOUT, "outcome": ""}

    def test_a_launch_that_failed_says_its_own_why_at_once(self):
        job = start_job(ok=False, why="invariant said: no claude on PATH to start")
        [card] = cards(started(jobs=[job]), "working")
        assert card["state"] == "failed"
        assert card["line"] == "invariant said: no claude on PATH to start"
        assert card["result"] is None

    def test_a_failure_is_shown_for_an_hour(self):
        assert cards(started(jobs=[start_job(ok=False, started=NOW - 3601)]), "working") == []
        assert cards(started(jobs=[start_job(started=NOW - 3601)]), "working") == []

    def test_a_document_older_than_the_start_is_still_starting(self):
        [card] = cards(started(jobs=[start_job(started=NOW + 30)]), "working")
        assert card["state"] == "starting"

    def test_the_window_once_seen_is_the_normal_row_under_working_by_its_name(self):
        shown = started(named_orphan(), jobs=[start_job()])
        [card] = cards(shown, "working")
        key = f"K|host:{NEW_HOST}"
        assert card["row"] == key and card["title"] == NAME and "start" not in card
        assert shown["summary"]["leftovers"] == 0 and shown["information"] is None
        detail = shown["details"][key]
        assert detail["title"] == NAME
        assert detail["going_on"][-1] == ("Claude is running in a new window on the Mac. Pick "
                                          f"it up from Remote Control on your phone as {NAME}.")

    def test_a_window_a_session_took_is_shown_as_that_session_only(self):
        row = session("s9", name="fix-it-s9", hosts=[host(NEW_HOST)])
        row["hosts"][0]["launched_name"] = NAME
        shown = started(row, jobs=[start_job()])
        assert not any("start" in c for g in shown["groups"] for c in g["cards"])
        assert cards(shown, "idle")[0]["title"] == "Fix it"

    def test_a_window_seen_and_gone_leaves_nothing(self):
        assert started(jobs=[start_job(appeared=True, started=NOW - 600)])["groups"] == []

    def test_a_seen_window_that_went_quiet_is_a_leftover_again(self):
        shown = started(named_orphan(cause="unmanaged"), jobs=[start_job()])
        assert cards(shown, "working") == []
        assert shown["summary"]["leftovers"] == 1

    def test_a_window_by_another_name_is_not_the_start(self):
        shown = started(named_orphan(name="heap-other"), jobs=[start_job()])
        assert cards(shown, "working")[0]["state"] == "starting"
        assert shown["summary"]["leftovers"] == 1

    def test_other_actions_make_no_start_card(self):
        job = {**start_job(), "kind": "run", "argv": ["invariant", "doctor"]}
        assert started(jobs=[job])["groups"] == []


class TestStartPicker:
    def test_it_lists_the_registered_projects_with_their_open_sessions(self):
        document = {"now": NOW, "projects": [
            {"project": {"key": "K", "name": "Heap", "root": "/r"},
             "rows": [session("s1"), session("s2"), orphan()]},
            {"project": {"key": "L", "name": "Lark", "root": "/l"}, "rows": [session("t1")]},
            {"project": {"key": "M", "name": "Moss", "root": "/m"}, "rows": []},
        ]}
        shown = panel.view(document, acting=True, starting=True)
        assert shown["start"] == {"projects": [
            {"id": "K", "name": "Heap", "line": "2 open sessions"},
            {"id": "L", "name": "Lark", "line": "1 open session"},
            {"id": "M", "name": "Moss", "line": "No open session"},
        ]}

    def lines(self, *rows):
        document = {"now": NOW, "projects": [
            {"project": {"key": "K", "name": "Heap", "root": "/r"}, "rows": list(rows)},
        ]}
        return panel.view(document, acting=True, starting=True)["start"]["projects"][0]["line"]

    def test_a_session_whose_card_reads_paused_is_counted_as_paused_too(self):
        parked = session("s1", host_ended=True,
                         signals=[sig("parked", alert=False, severity="info")])
        gone = session("s2", signals=[sig("host_gone", alert=False, severity="info")])
        working = session("s3", hosts=[host()], turn_state="busy")
        assert self.lines(parked) == "1 open session · 1 paused"
        assert self.lines(parked, gone, working) == "3 open sessions · 2 paused"

    def test_a_session_waiting_on_background_work_is_not_paused(self):
        waiting = session("s1", hosts=[host()], turn_state="background")
        assert self.lines(waiting, session("s2")) == "2 open sessions"

    def test_a_read_only_page_or_one_without_a_starter_offers_none(self):
        assert started(acting=False)["start"] is None
        assert started(starting=False)["start"] is None
        assert panel.view(doc())["start"] is None


class TestStartWords:
    def prepared(self, prompt=None):
        argv = ["/opt/bin/claude", "--name", NAME, "--remote-control", NAME,
                *([prompt] if prompt else [])]
        return {"name": NAME, "label": "1026-0049", "argv": argv, "cwd": "/r", "prompt": prompt,
                "facts": {"open_windows": 2, "uncommitted": 3, "dirty": True}}

    def test_the_sheet_says_what_starts_where_and_by_what_name(self):
        assert panel.start_words(self.prepared("go"), "Heap") == {
            "title": "Start a new session?",
            "sentence": ("A new Terminal window on the Mac runs Claude with Remote Control in "
                         "Heap's main folder."),
            "button": "Start session",
            "name": NAME,
            "name_line": f"Remote Control name: {NAME}",
            "label": "1026-0049",
            "prompt": "go",
            "model": "",
            "model_line": "",
            "command": f"/opt/bin/claude --name {NAME} --remote-control {NAME} go",
            "place": "In Heap › main checkout",
            "cwd": "/r",
            "facts": ["2 Claude windows already open here",
                      "Main folder has uncommitted changes (3 files)"],
        }

    def test_no_prompt_is_an_empty_one(self):
        assert panel.start_words(self.prepared(), "Heap")["prompt"] == ""

    def test_the_model_that_runs_is_said(self):
        words = panel.start_words({**self.prepared(), "model": "chosen-model"}, "Heap")
        assert (words["model"], words["model_line"]) == ("chosen-model", "Runs on chosen-model")

    def test_a_starts_result_is_worded_as_a_window(self):
        job = start_job(state="running")
        assert panel.result_words(job) == {"headline": "Running…", "line": "Start session",
                                           "tone": "running"}
        assert panel.result_words(start_job())["headline"] == "Opened in a new window"
        failed = panel.result_words(start_job(ok=False))
        assert failed["headline"] == "Failed" and failed["line"].startswith("Start session · ")

    def test_the_fixed_strings_the_sheet_needs_are_in_the_table(self):
        for key in ("new_session", "projects", "project_field", "label_field", "prompt_field",
                    "prompt_hint", "model_field", "model_hint", "exact_start", "checked_now"):
            assert panel.WORDS[key], key
        assert panel.WORDS["new_session"] == "New session…"


# -- an oracle older than the install (BUG_089) --------------------------------------


def skewed(reasons=("rules",), unread=("Heap",), rules=("sweep.no_full_run",)):
    shown = doc()
    shown["projects"][0]["unread"] = "enforcement.rules names 'sweep.no_full_run'"
    shown["oracle"] = {
        "skew": {"reasons": list(reasons), "rules": list(rules),
                 "started": {"digest": "aaaa"}, "installed": {"digest": "bbbb"},
                 "detail": "d"},
        "unread": list(unread),
    }
    return shown


class TestAnOlderOracle:
    def test_it_is_one_problem_first_naming_the_projects_it_left(self):
        shown = panel.view(skewed())
        [card] = cards(shown, panel.PROBLEMS)
        assert card["row"] == panel.ORACLE_ROW
        assert card["title"] == "The oracle is out of date"
        assert card["project"] == "Session Oracle"
        assert card["chips"] == [{"text": "Restart needed", "tone": "problem"}]
        assert card["note"] == "Restart it on the Mac: Details has the command. Not read: Heap."
        assert card["button"] is None and card["tap"] is False
        assert shown["summary"][panel.PROBLEMS] == 1
        assert "Cannot read this project" not in json.dumps(shown)

    def test_it_comes_before_every_project_problem(self):
        shown = skewed()
        shown["projects"][0]["rows"] = [session(signals=[sig("error", "tests")])]
        first, second = cards(panel.view(shown), panel.PROBLEMS)
        assert first["row"] == panel.ORACLE_ROW and second["row"] != panel.ORACLE_ROW

    def test_its_detail_says_what_happened_and_how_to_restart_it(self):
        detail = panel.view(skewed())["details"][panel.ORACLE_ROW]
        assert detail["kicker"] == "Session Oracle" and detail["step"] is None
        assert detail["going_on"] == [
            ("The oracle on the Mac is older than the invariant installed there. "
             "Restarting it fixes this; Technical details has the command."),
            "Until then it cannot read 1 project: Heap.",
        ]
        assert detail["technical"]["lines"] == [
            "Started from aaaa, installed bbbb",
            "Rules this build lacks: sweep.no_full_run",
            "Heap: enforcement.rules names 'sweep.no_full_run'",
            ("Restart by hand: invariant oracle install, and invariant oracle install --web "
             "for this page"),
        ]

    def test_a_moved_install_says_it_restarts_itself(self):
        shown = skewed(reasons=("changed",), unread=("Heap", "Other"), rules=())
        detail = panel.view(shown)["details"][panel.ORACLE_ROW]
        assert detail["chips"] == [{"text": "Restarting", "tone": "problem"}]
        assert detail["going_on"] == [
            ("invariant was updated on the Mac after the oracle started. The oracle "
             "restarts itself to catch up, within a minute."),
            "Until then it cannot read 2 projects: Heap, Other.",
        ]
        assert not any(line.startswith("Rules") for line in detail["technical"]["lines"])

    def test_with_every_project_read_the_note_says_only_where_to_act(self):
        shown = skewed(reasons=("changed",), unread=(), rules=())
        del shown["projects"][0]["unread"]
        [card] = cards(panel.view(shown), panel.PROBLEMS)
        assert card["note"] == ("It restarts itself within a minute. If this is still here "
                                "after that, restart it on the Mac: Details has the command.")
        assert len(panel.view(shown)["details"][panel.ORACLE_ROW]["going_on"]) == 1

    @pytest.mark.parametrize("oracle", [None, {"skew": None, "unread": []}, {"skew": "x"}])
    def test_no_skew_no_card(self, oracle):
        shown = doc()
        if oracle is not None:
            shown["oracle"] = oracle
        view = panel.view(shown)
        assert panel.ORACLE_ROW not in view["details"]
        assert cards(view, panel.PROBLEMS) == []

    def test_a_real_stale_scan_reads_as_one_problem(self, tmp_path, monkeypatch):
        from invariant.core import rules as rules_module

        test_oracle_scan.make_project(tmp_path, "one")
        test_oracle_scan.make_project(tmp_path, "two")
        monkeypatch.delitem(rules_module._REGISTRY, "sweep.no_full_run")
        snapshots = scan_all(ProjectIndex(oracle_home()), clock=lambda: NOW, cache=ScanCache())
        shown = panel.view(assess(snapshots, NOW))
        [card] = cards(shown, panel.PROBLEMS)
        assert card["row"] == panel.ORACLE_ROW
        assert card["note"].endswith("Not read: one, two.")


# -- background work (BUG_094) ----------------------------------------------------------


def background(sid="b", agents=1, commands=0, **fields):
    row = session(sid, hosts=[host(attention={"turn": "ended"})], turn_state="background",
                  **fields)
    row["background"] = {"agents": agents, "commands": commands}
    return row


class TestBackgroundCards:
    """A host whose main turn ended while work it started runs on is working."""

    def test_it_is_grouped_under_working(self):
        shown = panel.view(doc(background()))
        assert [g["id"] for g in shown["groups"]] == ["working"]
        assert shown["summary"]["working"] == 1

    @pytest.mark.parametrize(("agents", "commands", "chip"), [
        (1, 0, "Waiting on 1 agent"),
        (2, 0, "Waiting on 2 agents"),
        (0, 1, "Waiting on 1 background command"),
        (0, 3, "Waiting on 3 background commands"),
        (1, 2, "Waiting on 1 agent and 2 background commands"),
        (0, 0, "Waiting on background work"),
    ])
    def test_the_chip_counts_what_it_waits_on(self, agents, commands, chip):
        card = cards(panel.view(doc(background(agents=agents, commands=commands))),
                     "working")[0]
        assert [(c["text"], c["tone"]) for c in card["chips"]] == [(chip, "working")]

    def test_counts_this_build_cannot_read_are_background_work(self):
        row = background()
        row["background"] = {"agents": "two", "commands": None}
        card = cards(panel.view(doc(row)), "working")[0]
        assert [c["text"] for c in card["chips"]] == ["Waiting on background work"]
        del row["background"]
        card = cards(panel.view(doc(row)), "working")[0]
        assert [c["text"] for c in card["chips"]] == ["Waiting on background work"]

    def test_what_is_going_on_says_the_turn_is_over_and_the_work_is_not(self):
        shown = panel.view(doc(background(last_activity=NOW - 180)))
        assert shown["details"]["K|b"]["going_on"] == [
            ("Claude finished its turn and is waiting on its background work; "
             "active 3 min ago.")]
        quiet = panel.view(doc(background()))
        assert quiet["details"]["K|b"]["going_on"] == [
            "Claude finished its turn and is waiting on its background work."]

    def test_its_compact_line_is_the_phase_and_last_activity(self):
        row = background(pipeline=pipeline("bugfix", "fixing"), last_activity=NOW - 70)
        assert cards(panel.view(doc(row)), "working")[0]["line"] == (
            "Fixing a bug · active 1 min ago")

    def test_background_work_gone_quiet_is_a_problem_that_says_so(self):
        row = background(agents=0, commands=1, last_activity=NOW - 99 * 60,
                         signals=[sig("stuck", "background", severity="medium")])
        shown = panel.view(doc(row))
        card = cards(shown, "problems")[0]
        assert [c["text"] for c in card["chips"]] == [
            "No progress for 1 h", "Waiting on 1 background command"]
        assert shown["details"]["K|b"]["going_on"][0] == (
            "Its background work has shown no sign of progress for 1 h.")


# -- the last-message excerpt (ADR-029 increment 1, ADR-009 D17) -----------------------

ORPHAN = "9c1e02aa-0000-0000-0000-000000000000"
SESSION_HOST = "2abd173c-1111-2222-3333-444455556666"


def said(claude, you=None):
    return {"claude": claude, "you": you}


class TestTheExcerpt:
    def test_the_hosts_read_are_each_rows_live_current_window(self):
        rows = [
            session("live", hosts=[host("old", current=False, alive=True),
                                   host(SESSION_HOST)]),
            session("gone", hosts=[host("g", alive=False)]),
            session("unknown", hosts=[host("u", alive=None)]),
            session("none"),
            orphan(ORPHAN),
            leaked(),
        ]
        broken = session("odd", hosts=[host(7)])
        assert panel.excerpt_hosts(doc(*rows, broken)) == {
            "K|live": SESSION_HOST, f"K|host:{ORPHAN}": ORPHAN}

    def test_a_full_card_carries_it_and_a_detail_shows_it_with_the_prompt(self):
        row = session("w", hosts=[host(SESSION_HOST, attention=waiting())],
                      signals=[sig("waiting", "permission")])
        shown = panel.view(doc(row), excerpts={"K|w": said("May I run git push?", "Ship it")})
        card = cards(shown, "needs")[0]
        assert card["excerpt"] == "May I run git push?"
        assert shown["details"]["K|w"]["last"] == {
            "claude": "May I run git push?", "you": "Ship it", "head": None}

    def test_a_compact_card_carries_it_too(self):
        shown = panel.view(doc(session("i")), excerpts={"K|i": said("All done.")})
        assert cards(shown, "idle")[0]["excerpt"] == "All done."
        assert shown["details"]["K|i"]["last"]["you"] is None

    def test_a_row_with_none_has_no_excerpt_and_no_placeholder(self):
        shown = panel.view(doc(session("i")), excerpts={"K|other": said("x")})
        assert cards(shown, "idle")[0]["excerpt"] is None
        assert shown["details"]["K|i"]["last"] is None
        empty = panel.view(doc(session("i")), excerpts={"K|i": said("")})
        assert empty["details"]["K|i"]["last"] is None
        assert panel.view(doc(session("i")))["details"]["K|i"]["last"] is None

    def test_a_card_carries_only_the_start_of_a_long_text(self):
        text = "word " * 400
        shown = panel.view(doc(session("i")), excerpts={"K|i": said(text)})
        assert cards(shown, "idle")[0]["excerpt"] == text[:panel.EXCERPT_CARD_CHARS]
        assert shown["details"]["K|i"]["last"]["claude"] == text

    def test_past_1200_characters_the_detail_folds_behind_show_all(self):
        assert panel.EXCERPT_FOLD_CHARS == 1200
        exact = "x" * 1200
        assert panel.view(doc(session("i")), excerpts={"K|i": said(exact)})[
            "details"]["K|i"]["last"]["head"] is None
        longer = "y" * 1199 + " z" + "w" * 50
        last = panel.view(doc(session("i")), excerpts={"K|i": said(longer)})[
            "details"]["K|i"]["last"]
        assert last["head"] == "y" * 1199 + "…"
        assert last["claude"] == longer

    def test_a_leftover_window_lists_it_on_its_row(self):
        shown = panel.view(doc(orphan(ORPHAN, last_activity=NOW - 2 * 86400)),
                           excerpts={f"K|host:{ORPHAN}": said("Should I delete it?")})
        (row,) = shown["leftovers"]["sections"][0]["rows"]
        assert row["excerpt"] == "Should I delete it?"
        bare = panel.view(doc(orphan(ORPHAN, last_activity=NOW - 2 * 86400)))
        assert bare["leftovers"]["sections"][0]["rows"][0]["excerpt"] is None

    def test_its_text_is_the_sessions_own_and_shown_as_it_is(self):
        text = '<script>alert(1)</script> [link](http://x) /Users/me/p'
        shown = panel.view(doc(session("i")), excerpts={"K|i": said(text, "<b>me</b>")})
        assert shown["details"]["K|i"]["last"] == {"claude": text, "you": "<b>me</b>",
                                                   "head": None}

    def test_its_labels_are_in_the_one_table(self):
        assert {panel.WORDS[k] for k in ("claude", "you", "last_message", "show_all")} == {
            "Claude", "You", "Last message", "Show all"}


# -- the Conversation screen (ADR-029 increment 2, DEC_ADR_029_D23) -----------------------


class TestTheConversation:
    def test_a_detail_opens_the_conversation_only_where_the_page_reads_a_live_window(self):
        rows = [session("live", hosts=[host(SESSION_HOST)]),
                session("gone", hosts=[host("g", alive=False)]),
                session("none")]
        talking = panel.view(doc(*rows), talking=True)["details"]
        assert {k: d["conversation"] for k, d in talking.items()} == {
            "K|live": True, "K|gone": False, "K|none": False}
        quiet = panel.view(doc(*rows))["details"]
        assert {d["conversation"] for d in quiet.values()} == {False}

    def test_the_head_names_the_project_and_the_session(self):
        row = session("w", hosts=[host(SESSION_HOST, attention=waiting())],
                      signals=[sig("waiting", "permission")])
        head = panel.conversation_head(doc(row), "K|w")
        detail = panel.view(doc(row))["details"]["K|w"]
        assert head == {"kicker": "Heap · Conversation", "title": detail["title"],
                        "chips": detail["chips"], "lead": detail["lead"]}

    def test_an_orphan_windows_head_has_its_title(self):
        head = panel.conversation_head(doc(orphan(ORPHAN)), f"K|host:{ORPHAN}")
        assert head["kicker"] == "Heap · Conversation" and head["title"]

    def test_a_row_that_is_not_there_has_no_head(self):
        assert panel.conversation_head(doc(session("w")), "K|other") is None
        assert panel.conversation_head(doc(session("w")), "Z|w") is None

    def test_its_words_are_in_the_one_table(self):
        assert {panel.WORDS[k] for k in (
            "open_conversation", "conversation", "new_messages", "cut_here", "reading_again",
            "cant_read_session", "window_gone")} == {
            "Open conversation", "Conversation", "New messages",
            "Cut here: the rest is on the Mac", "Reading again…",
            "Can't read this session here — use the Mac.", "The Claude window is gone."}


class TestReply:
    """ADR-029 D10 and increment 3: a Needs you card waiting for input offers
    "Reply…", which opens its conversation with the composer."""

    def _waiting(self, cause, alive=True):
        return session("w", hosts=[host(SESSION_HOST, alive=alive)],
                       signals=[sig("waiting", cause)])

    def test_a_card_waiting_for_input_replies_where_the_page_sends(self):
        card = cards(panel.view(doc(self._waiting("input")), talking=True, sending=True),
                     "needs")[0]
        assert card["reply"] == {"text": "Reply…"} and card["tap"] is False

    @pytest.mark.parametrize(("cause", "talking", "sending", "alive"), [
        ("input", True, False, True), ("input", False, False, True),
        ("input", True, True, None), ("permission", True, True, True),
        ("question", True, True, True)])
    def test_no_reply_elsewhere(self, cause, talking, sending, alive):
        card = cards(panel.view(doc(self._waiting(cause, alive)), talking=talking,
                                sending=sending), "needs")[0]
        assert card["reply"] is None and card["tap"] is True

    def test_the_send_words_are_in_the_one_table(self):
        assert panel.WORDS["reply"] == "Reply…"
        assert panel.WORDS["message_turn_end"] == "Message Claude — sent when this turn ends"
        assert panel.WORDS["talk_not_confirmed"] == (
            "Not confirmed — check the session on the Mac")
        assert panel.WORDS["talk_why_typing"] == "Someone is typing on the Mac."
        assert panel.WORDS["talk_why_no_tab"] == (
            "Send from here works for Terminal windows only. Write to this one where it runs.")
        assert panel.WORDS["talk_why_no_claude"] == "Claude is not running in this window."
        from invariant.oracle import talk

        reasons = [getattr(talk, name) for name in dir(talk) if name.startswith("WHY_")]
        for reason in reasons:
            if reason not in ("reading_only", "other_hash", "no_receipt"):
                assert f"talk_why_{reason}" in panel.WORDS, reason
        for what in ("window", "process", "terminal", "turn"):
            assert f"changed_{what}" in panel.WORDS


def test_the_stop_words_are_in_the_one_table():
    assert panel.WORDS["stop"] == "Stop"
    assert panel.WORDS["talk_why_ended"] == "Claude's turn had already ended."
    assert panel.WORDS["talk_why_asking"] == (
        "Claude is waiting on a prompt — answer it on the Mac.")


def test_the_slash_command_words_are_in_the_one_table():
    assert panel.WORDS["talk_why_menu_command"] == (
        "This command opens a menu — use it on the Mac.")
    assert "talk_why_slash_command" not in panel.WORDS


class TestAnswer:
    """ADR-029 D10 and increment 5 (D45): a Needs you card waiting on a question
    the server read offers "Answer…", and its note is the question's first
    line; since increment 6 (D55) a permission prompt the same way."""

    def _waiting(self, cause="question", alive=True):
        return session("w", hosts=[host(SESSION_HOST, alive=alive,
                                        attention=waiting(cause))],
                       signals=[sig("waiting", cause)])

    def _card(self, row, prompts=None, sending=True, talking=True):
        return cards(panel.view(doc(row), talking=talking, sending=sending,
                                prompts=prompts), "needs")[0]

    def test_a_question_it_read_offers_answer_with_its_first_line(self):
        card = self._card(self._waiting(), {"K|w": {"text": "Pick one hue",
                                                    "unreadable": False}})
        assert card["answer"] == {"text": "Answer…"} and card["note"] == "Pick one hue"
        assert card["tap"] is False and card["reply"] is None

    def test_a_question_it_cannot_read_keeps_its_card_and_says_so(self):
        card = self._card(self._waiting(), {"K|w": {"text": None, "unreadable": True}})
        assert card["answer"] is None and card["tap"] is True
        assert card["note"] == "Can't read this prompt here — use the Mac."

    @pytest.mark.parametrize(("sending", "talking", "alive"), [
        (False, True, True), (False, False, True), (True, True, None)])
    def test_no_answer_where_the_page_does_not_answer(self, sending, talking, alive):
        card = self._card(self._waiting(alive=alive),
                          {"K|w": {"text": "Pick one hue", "unreadable": False}},
                          sending=sending, talking=talking)
        assert card["answer"] is None and card["tap"] is True

    def test_without_a_read_the_note_says_where_to_answer(self):
        card = self._card(self._waiting())
        assert card["answer"] is None
        assert card["note"] == "Answer it in Claude on your Mac or phone."

    def test_a_permission_it_read_offers_answer_with_what_it_asks(self):
        card = self._card(self._waiting("permission"),
                          {"K|w": {"text": "python3 -c 'print(6*7)'", "unreadable": False}})
        assert card["answer"] == {"text": "Answer…"} and card["tap"] is False
        assert card["note"] == "python3 -c 'print(6*7)'"

    def test_a_permission_it_cannot_read_or_did_not_read_keeps_its_card(self):
        card = self._card(self._waiting("permission"), {"K|w": {"text": None,
                                                                "unreadable": True}})
        assert card["answer"] is None and card["tap"] is True
        assert card["note"] == "Can't read this prompt here — use the Mac."
        card = self._card(self._waiting("permission"))
        assert card["note"] == "Answer it in Claude on your Mac or phone."

    def test_a_card_waiting_for_input_says_claude_waits_for_your_next_message(self):
        card = self._card(self._waiting("input"))
        assert card["note"] == "Claude is waiting for your next message."

    def test_no_waiting_sentence_says_this_panel_never_answers(self):
        for cause in ("question", "permission", "input"):
            row = self._waiting(cause)
            going = panel.view(doc(row))["details"]["K|w"]["going_on"]
            assert not any("never answers" in line for line in going), cause

    def test_the_answer_words_are_in_the_one_table(self):
        assert panel.WORDS["answer"] == "Answer…"
        assert panel.WORDS["send_answer"] == "Send answer"
        assert panel.WORDS["other"] == "Other…"
        assert panel.WORDS["cant_read_question"] == (
            "Can't read this question here — use the Mac.")
        assert panel.WORDS["cant_read_prompt"] == "Can't read this prompt here — use the Mac."
        assert panel.WORDS["talk_why_answered"] == (
            "Claude is no longer waiting on that question.")


def _ask(*texts, opens=True):
    return {("K", "w"): [{"text": text, "opens": f"/app/question/?id={n}" if opens else None}
                         for n, text in enumerate(texts, start=1)]}


FILED = sig("waiting", "filed", alert=False)
HOW, COLOUR = "How large should it be?", "In which colour?"


class TestFiledQuestions:
    """BUG_236: a question an agent filed has its way to it on its session's card and
    on its session's screen, every one of them, or says where to answer."""

    def _view(self, asked, *signals, prompts=None, sending=True):
        row = session("w", hosts=[host(SESSION_HOST)], signals=signals or [FILED])
        return panel.view(doc(row), asked=asked, talking=True, sending=sending, prompts=prompts)

    def _card(self, *args, **more):
        return cards(self._view(*args, **more), "needs")[0]

    def test_one_question_is_said_and_opens(self):
        view = self._view(_ask(HOW))
        card = cards(view, "needs")[0]
        assert card["note"] == HOW and card["tap"] is False
        assert card["links"] == [{"text": "Answer…", "href": "/app/question/?id=1"}]
        detail = view["details"]["K|w"]
        assert detail["going_on"] == [f"Claude asked you: {HOW}"]
        assert detail["step"] == {
            "name": "Answer its question", "sentence": "Opens it whole in the new app.",
            "button": None, "copy": None, "links": card["links"]}

    def test_several_are_numbered_as_their_buttons_are(self):
        card = self._card(_ask("How large?", "Which colour?"))
        assert card["note"] == "1. How large? 2. Which colour?"
        assert [link["text"] for link in card["links"]] == ["Answer 1…", "Answer 2…"]

    def test_past_three_the_card_counts_the_rest_and_the_screen_has_every_one(self):
        view = self._view(_ask("A?", "B?", "C?", "D?", "E?"))
        card = cards(view, "needs")[0]
        assert card["note"] == "1. A? 2. B? 3. C? And 2 more, under Details."
        assert len(card["links"]) == 3
        detail = view["details"]["K|w"]
        assert detail["going_on"] == ["Claude asked you 5 questions. 1. A? 2. B? 3. C? 4. D? 5. E?"]
        assert detail["step"]["name"] == "Answer its questions"
        assert [(link["text"], link["href"][-1]) for link in detail["step"]["links"]] == [
            (f"Answer {n}…", str(n)) for n in range(1, 6)]

    def test_without_the_apps_screen_no_button_leads_nowhere_and_it_says_where(self):
        view = self._view(_ask("How large?", opens=False))
        card = cards(view, "needs")[0]
        assert card["links"] == [] and card["tap"] is True
        assert card["note"] == "How large? Answer it in its own window on the Mac."
        detail = view["details"]["K|w"]
        assert detail["step"] is None
        assert detail["going_on"] == [
            "Claude asked you: How large? Answer it in its own window on the Mac."]

    def test_where_the_questions_cannot_be_read_it_says_where_too(self):
        view = self._view(None)
        assert cards(view, "needs")[0]["note"] == "Answer it in its own window on the Mac."
        detail = view["details"]["K|w"]
        assert detail["step"] is None and detail["going_on"] == [
            "Claude asked you a question. Answer it in its own window on the Mac."]

    @pytest.mark.parametrize(("asked", "said", "names"), [
        ((HOW,), HOW, ["Answer…"]),
        ((HOW, COLOUR), f"1. {HOW} 2. {COLOUR}", ["Answer 1…", "Answer 2…"])])
    def test_beside_a_prompt_in_its_window_both_are_said_and_no_two_buttons_share_a_name(
            self, asked, said, names):
        card = self._card(_ask(*asked), sig("waiting", "permission"), FILED,
                          prompts={"K|w": {"text": "rm -r build", "unreadable": False}})
        assert card["note"] == f"{said} Its window waits for your answer too: rm -r build"
        assert [link["text"] for link in card["links"]] == names
        assert card["answer"] == {"text": "Conversation"}

    def test_beside_a_prompt_the_page_cannot_answer_it_says_where_that_is_answered(self):
        card = self._card(_ask(HOW), sig("waiting", "permission"), FILED, sending=False,
                          prompts={"K|w": {"text": "rm -r build", "unreadable": False}})
        assert card["answer"] is None and card["note"] == (
            f"{HOW} Its window waits for your answer too: rm -r build "
            "Answer it in its own window on the Mac.")

    def test_beside_its_next_message_both_are_said(self):
        card = self._card(_ask(HOW), sig("waiting", "input"), FILED)
        assert card["note"] == f"{HOW} Claude is waiting for your next message."
        assert (card["links"][0]["text"], card["reply"]["text"]) == ("Answer…", "Reply…")

    def test_its_screen_says_what_is_asked_whatever_else_there_is_to_say(self):
        view = self._view(_ask(HOW), sig("waiting", "permission"), sig("gate_blocked"),
                          sig("error", "degraded"), FILED)
        detail = view["details"]["K|w"]
        assert detail["going_on"][0] == f"Claude asked you: {HOW}"
        assert len(detail["going_on"]) == 3 and detail["step"]["links"]

    def test_one_that_was_answered_since_the_scan_is_gone(self):
        """The questions are read with the page, the scan a moment before it."""
        view = self._view({})
        assert view["summary"]["needs"] == 0
        assert "Claude asked" not in json.dumps(view["details"])

    @pytest.mark.parametrize("lost", [False, True])
    def test_a_session_whose_window_is_gone_had_no_other_step_for_this_one_to_hide(
            self, tmp_path, lost):
        """Through the real scan and recommender: a question comes before all else, so
        the way to resume was words and never a step. The words are still there."""
        manifest = test_oracle_scan.make_project(tmp_path, "Billing")
        key = str(manifest.state_root)
        test_oracle_scan.put_session(
            manifest, id="s-1", name="round-the-sums", state="working",
            worktree=str(manifest.root), host_session_id="w-1", hosts=["w-1"])
        test_oracle_scan.put_attention(manifest, "w-1", pid=999999, turn="ended")
        cache = ScanCache(probe=test_oracle_scan.FakeProbe(), asked=lambda: {(key, "s-1"): 1})
        jobs = {(key, "s-1"): {"why": "no_hand", "line": "its window is gone", "since_epoch": 1}}
        document = assess(scan_all(ProjectIndex(oracle_home()), cache=cache), NOW,
                          lost=jobs if lost else None)
        row = document["projects"][0]["rows"][0]
        assert row["recommendation"]["kind"] == "info"
        assert panel._step(row, "Billing", True) is None
        view = panel.view(document, acting=True, asked={(key, "s-1"): _ask(HOW)[("K", "w")]})
        (card,) = cards(view, "needs")
        detail = view["details"][card["row"]]
        assert detail["step"]["links"] == card["links"] != []
        assert detail["going_on"][0] == f"Claude asked you: {HOW}"
        assert any("window closed" in said for said in detail["going_on"][1:])
        assert card["note"].startswith(HOW)
        if lost:
            assert card["note"].endswith("On the Mac, resume the session in a new window.")

    def test_a_session_that_asked_nothing_has_neither(self):
        view = self._view({}, sig("waiting", "input"))
        assert cards(view, "needs")[0]["links"] == []
        assert view["details"]["K|w"]["step"] is None


HTTP = {"available": False, "why": "http"}


class TestAlertsThatReachNobody:
    """BUG_237: while no paired device gets alerts the page says so; as a problem
    where one lost them, and in one quiet row where the user may have wanted it."""

    AT = iso(NOW - 7200)

    def _view(self, *found, push=None):
        return panel.view(doc(), alerts=[alerts.Standing(*one) for one in found], push=push)

    def _row(self, *found, push=None):
        view = self._view(*found, push=push)
        assert view["summary"]["problems"] == 0
        (row,) = view["information"]["rows"]
        assert (row["title"], row["opens"]) == ("Alerts", "settings")
        return row["line"]

    @pytest.mark.parametrize("found", [
        (), (("iPhone", alerts.ON),), (("iPhone", alerts.LOST, AT), ("iPad", alerts.ON))])
    def test_where_one_gets_them_nothing_is_said(self, found):
        view = self._view(*found)
        assert view["information"] is None and view["groups"] == []

    def test_lost_ones_are_a_problem_with_the_way_to_turn_them_on(self):
        view = self._view(("iPhone", alerts.LOST, self.AT), ("iPad", alerts.OFF, self.AT))
        assert view["information"] is None and view["summary"]["problems"] == 1
        (card,) = cards(view, "problems")
        assert card["title"] == "Alerts reach no device" and card["age"] == "2 h"
        assert card["note"] == (
            "Lost on iPhone. Open this page there and turn them on again in Settings.")
        assert card["links"] == [{"text": "Settings", "opens": "settings"}]
        detail = view["details"][card["row"]]
        assert "If you do nothing" in detail["lead"]
        assert detail["step"]["name"] == "Turn alerts on again"
        assert detail["step"]["links"] == card["links"] and detail["step"]["copy"] is None
        assert detail["recent"] == [{"text": "Alerts ended on iPhone", "at": NOW - 7200}]

    def test_every_device_that_lost_them_is_named(self):
        view = self._view(("iPhone", alerts.LOST, self.AT), ("iPad", alerts.LOST, None),
                          ("Laptop", alerts.LOST, self.AT))
        (card,) = cards(view, "problems")
        assert card["note"].startswith("Lost on iPhone, iPad and Laptop.")

    def test_no_choice_of_the_users_is_called_a_problem(self):
        assert self._row(("iPhone", alerts.OFF, self.AT)) == "You turned them off on every device."
        assert self._row(("iPhone", alerts.NEVER), ("iPad", alerts.OFF, self.AT)) == (
            "No device gets them. Turn them on in Settings.")
        assert self._row(("iPhone", alerts.FAILING, self.AT, "503")) == (
            "The last one did not arrive on iPhone.")

    def test_it_says_that_the_user_turned_them_off_only_where_that_is_known(self):
        """One whose browser is paired anew was turned off by nobody."""
        assert self._row(("iPhone", alerts.MOVED_ON, self.AT)) == (
            "No device gets them. Turn them on in Settings.")
        assert self._row(("iPhone", alerts.OFF, self.AT), ("Phone", alerts.MOVED_ON, self.AT)) == (
            "No device gets them. Turn them on in Settings.")

    def test_where_the_mac_cannot_offer_them_it_says_why_and_sends_nobody_to_settings(self):
        assert self._row(("iPhone", alerts.NEVER), push=HTTP) == (
            "No device gets them. They need the page over HTTPS, which the Mac is not serving yet.")
        view = self._view(("iPhone", alerts.LOST, self.AT), push=HTTP)
        (card,) = cards(view, "problems")
        assert card["links"] == [] and view["details"][card["row"]]["step"] is None

    @pytest.mark.parametrize(("why", "reason", "act"), [
        ("http", "push_needs_https", "To see why, run on the Mac: invariant oracle status."),
        ("extra", "push_no_extra", "To see why, run on the Mac: invariant doctor."),
        ("read", "push_unreadable", "To see why, run on the Mac: invariant doctor.")])
    def test_then_the_card_and_its_screen_say_where_to_act_and_that_is_the_mac(
            self, why, reason, act):
        view = self._view(("iPhone", alerts.LOST, self.AT), push={"available": False, "why": why})
        (card,) = cards(view, "problems")
        assert card["note"] == f"Lost on iPhone. {panel.WORDS[reason]} {act}"
        assert view["details"][card["row"]]["going_on"] == [
            "The service that brings alerts to iPhone ended them.", panel.WORDS[reason], act]

    def test_where_it_is_done_on_the_device_its_screen_says_that(self):
        view = self._view(("iPhone", alerts.LOST, self.AT))
        assert view["details"][panel.ALERTS_ROW]["going_on"][-1] == (
            "Nothing on the Mac can turn them on again: that is done on the device.")

    def test_the_command_is_the_one_the_pages_own_warning_names(self):
        assert panel.WORDS["insecure"].endswith(panel.WORDS["see_status"])

    @pytest.mark.parametrize(("push", "ends"), [
        ({"available": True, "key": "K", "on": False, "error": None}, "Turn them on again below."),
        (HTTP, "They need the page over HTTPS, which the Mac is not serving yet.")])
    def test_settings_on_the_device_that_lost_them_begins_with_that(self, push, ends):
        lost = panel.view(doc(), push={**push, "lost": True})["settings"]["intro"]
        assert lost == ("This device stopped getting alerts. If you do nothing, what asks for you "
                        f"shows here only when you open this page. {ends}")
        for other in ({**push, "lost": False}, push, None):
            assert panel.view(doc(), push=other)["settings"]["intro"] == (
                panel.WORDS["settings_intro"])


class TestThePermissionSheet:
    """ADR-029 D9, D50 and D55: the confirm sheet of a permission choice, the
    waiting sentence, and the Phone rules row."""

    def sheet(self, kind, rule=None, label="Yes"):
        pending = {"kind": "permission", "tool": "Bash", "asks": "python3 -c 'print(6*7)'"}
        return panel.permission_sheet(pending, {"label": label, "kind": kind,
                                                     "rule": rule}, "Heap", "Ship it")

    def test_an_always_names_its_rule_and_where_it_is_kept(self):
        sheet = self.sheet("always", "python3 *", "Yes, and don’t ask again for: python3 *")
        assert sheet == {
            "title": "Always allow this?", "sentence": "In Heap › Ship it.",
            "asks_heading": "Claude asks to use Bash", "asks": "python3 -c 'print(6*7)'",
            "choice_heading": "Your choice",
            "choice": "Yes, and don’t ask again for: python3 *",
            "rule_heading": "Adds this rule", "rule": "python3 *",
            "note": ("Kept in this project's Claude settings. Listed under Phone rules, "
                     "where you can remove it."),
            "button": "Always allow", "deny": False}

    @pytest.mark.parametrize("kind, title, button, note", [
        ("once", "Allow Claude to run this once?", "Allow once", None),
        ("session", "Allow this for this session?", "Allow for this session",
         "Lasts until this Claude window ends. Nothing is saved."),
        ("deny", "Deny this?", "Deny", None),
    ])
    def test_each_kind_has_its_question_and_deed(self, kind, title, button, note):
        sheet = self.sheet(kind)
        assert (sheet["title"], sheet["button"], sheet["note"]) == (title, button, note)
        assert sheet["rule"] is None and sheet["rule_heading"] is None
        assert sheet["deny"] is (kind == "deny")

    def test_a_kind_it_does_not_know_reads_as_once(self):
        assert self.sheet("other")["button"] == "Allow once"

    def test_the_waiting_sentence_says_answer_it_here(self):
        row = session("w", signals=[sig("waiting", "permission")],
                      hosts=[host(attention=waiting("permission"))])
        going = panel.view(doc(row))["details"]["K|w"]["going_on"][0]
        assert going.endswith("Answer it here or on the Mac.")

    def test_the_phone_rules_row_counts_them_while_there_are_any(self):
        assert panel.view(doc())["phone_rules"] is None
        assert panel.view(doc(), phone_rules=0)["phone_rules"] is None
        assert panel.view(doc(), phone_rules=1)["phone_rules"] == {
            "title": "Phone rules", "line": "1 rule added from phones"}
        assert panel.view(doc(), phone_rules=3)["phone_rules"]["line"] == (
            "3 rules added from phones")
