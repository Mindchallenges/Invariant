"""ADR-043 increment 6: every remaining row and screen read against the guidelines.

DEC_ADR_043_I6 and rulings 12 to 15. What the audit found and the user ruled:

* **a stuck session** is one card, its own, under Needs you, with Reply… where
  the page sends to its window (ruling 12); the chain draws no second card;
* **docs free** offers Reply… and says "Tell Claude to go on." (ruling 13);
* **the usage over its cap** is no card; the held project's line says why
  (ruling 14);
* **Problems, Working and Idle fold** past three cards (ruling 15);
* **a card with nothing to press** says where to act (guideline 1);
* **each screen's first line** says whether anything is asked and what doing
  nothing means (guideline 6);
* **plain words** on Leftovers, the sheets, the Chain screen and the header
  (guideline 5); **the queue folds** past three, its loops named (guideline 4).

Pure where it can be; the page cases run the real script on a fake DOM.
"""

from __future__ import annotations

import pytest
from chain_shape import now_card
from test_adr_027_inc3 import KEY, _entries, _page_state, _usage, _view, needs_js
from test_oracle_panel import (
    NOW,
    cards,
    doc,
    host,
    leaked,
    leftover_row,
    orphan,
    pipeline,
    session,
    sig,
    step,
    waiting,
)
from test_oracle_webpage import _run

from invariant.oracle import panel, reviewactions, webpage

LIVE = host()


def stuck(sid="s1", outcome="needs-user", note="which colour?", **fields):
    row = session(sid=sid, name=f"fix-the-parser-{sid}", hosts=[LIVE],
                  signals=[sig("stuck", "reported")],
                  recommendation=step(["invariant", "context", "--id", sid]), **fields)
    row["report"] = {"outcome": outcome, "note": note}
    return row


def view(*rows, sending=True, acting=True, **more):
    document = doc(*rows)
    return panel.view(document, acting=acting, talking=sending, sending=sending, **more)


def find(shown, title):
    return [c for g in shown["groups"] for c in g["cards"] if c["title"] == title]


# -- ruling 12: a session that reported it is stuck ---------------------------------------


class TestAStuckSession:
    def test_it_is_one_card_under_needs_you_with_reply(self):
        shown = view(stuck())
        (card,) = cards(shown, "needs")
        assert cards(shown, "problems") == []
        assert card["title"] == "Fix the parser"
        assert [c["text"] for c in card["chips"]] == ["Stuck"]
        assert card["note"] == "It reported that it needs you: which colour?"
        assert card["reply"] == {"text": "Reply…"} and card["button"] is None
        assert shown["summary"]["needs"] == 1 and shown["summary"]["problems"] == 0

    @pytest.mark.parametrize("outcome, said", [
        ("stuck", "It reported that it is stuck."),
        ("blocked", "It reported that it is blocked."),
        ("needs-user", "It reported that it needs you."),
    ])
    def test_each_report_in_words_and_never_its_state_name(self, outcome, said):
        (card,) = cards(view(stuck(outcome=outcome, note=None)), "needs")
        assert card["note"] == said

    def test_where_the_page_cannot_send_it_says_to_answer_on_the_mac(self):
        (card,) = cards(view(stuck(), sending=False), "needs")
        assert card["reply"] is None
        assert card["note"].endswith("which colour? Answer it in its own window on the Mac.")

    def test_the_chain_draws_no_second_card_and_its_line_still_counts(self, tmp_path):
        row = stuck()
        row["project"] = KEY
        shown = _view(tmp_path, rows=[row])
        assert [c["title"] for c in cards(shown, "needs")] == ["Fix the parser"]
        assert " · 1 stuck" in shown["projects"][0]["chain"]

    def test_the_detail_says_the_report_and_what_is_asked(self):
        detail = view(stuck())["details"]["K|s1"]
        assert detail["going_on"][0] == "It reported that it needs you: which colour?"
        assert detail["lead"] == ("Claude waits for you. Nothing more happens here until you "
                                  "answer.")


# -- ruling 13: docs free -------------------------------------------------------------------


class TestDocsFree:
    def free(self, **fields):
        return session(hosts=[LIVE], signals=[sig("docs_granted", severity="low")], **fields)

    def test_reply_and_tell_claude_to_go_on(self):
        (card,) = cards(view(self.free()), "needs")
        assert card["reply"] == {"text": "Reply…"}
        assert card["note"] == "Tell Claude to go on."

    def test_without_reply_it_says_where(self):
        (card,) = cards(view(self.free(), sending=False), "needs")
        assert card["reply"] is None
        assert card["note"] == "Tell Claude to go on, in its own window on the Mac."


# -- ruling 14: the weekly usage over its cap ------------------------------------------------


class TestTheUsageOverItsCap:
    def test_it_is_no_card_and_the_held_line_says_why(self, tmp_path):
        queue = _entries(("a", {}))
        shown = _view(tmp_path, queue, reading=_usage(weekly=99.0),
                      usage_ledger={"held": {"kind": "over"}, "greenlight": None})
        assert [c for c in cards(shown, "needs") if c["row"] == panel.CHAIN_USAGE_ROW] == []
        assert shown["projects"][0]["chain"].startswith(
            "Chain: held until the week's usage falls")

    def test_an_unreadable_reading_keeps_its_card(self, tmp_path):
        queue = _entries(("a", {}))
        shown = _view(tmp_path, queue, reading=_usage(weekly=None),
                      usage_ledger={"held": {"kind": "unknown"}, "greenlight": None})
        (card,) = [c for c in cards(shown, "needs") if c["row"] == panel.CHAIN_USAGE_ROW]
        assert card["button"]["text"] == "Go ahead…"
        assert shown["projects"][0]["chain"].startswith(
            "Chain: held until the week's usage can be read")
        assert shown["details"][panel.CHAIN_USAGE_ROW]["lead"] == (
            "If you do nothing, the chain waits for a fresh reading. Go ahead…, on its card, "
            "lets it go on.")


# -- ruling 15: Problems, Working and Idle fold past three -----------------------------------


class TestFolding:
    def idle(self, n):
        return [session(sid=f"i{n}{i}", name=f"quiet-{i}-i{n}{i}") for i in range(n)]

    @pytest.mark.parametrize("group, row", [
        ("idle", lambda sid: session(sid=sid, name=f"q-{sid}")),
        ("working", lambda sid: session(sid=sid, name=f"w-{sid}", turn_state="busy")),
        ("problems", lambda sid: session(sid=sid, name=f"p-{sid}",
                                          signals=[sig("stranded", alert=False)],
                                          recommendation=step(["invariant", "session",
                                                               "reap", "--dry-run"]))),
    ])
    def test_three_cards_then_n_more(self, group, row):
        shown = view(*[row(f"s{i}") for i in range(5)])
        found = next(g for g in shown["groups"] if g["id"] == group)
        assert len(found["cards"]) == 5 and found["shown"] == 3
        assert found["more"] == "2 more"

    def test_three_or_fewer_fold_nothing(self):
        found = view(*self.idle(3))["groups"][0]
        assert found["shown"] == 3 and found["more"] is None

    def test_needs_you_never_folds_and_the_tiles_count_all(self):
        rows = [session(sid=f"w{i}", name=f"w-{i}-w{i}", hosts=[host(attention=waiting())],
                        signals=[sig("waiting", "permission")]) for i in range(5)]
        shown = view(*rows, *self.idle(5))
        needs = next(g for g in shown["groups"] if g["id"] == "needs")
        assert needs["shown"] == 5 and needs["more"] is None
        assert shown["summary"]["needs"] == 5


# -- guideline 1: a card with nothing to press says where to act ------------------------------


class TestWhereToAct:
    def test_waiting_for_input_with_no_reply(self):
        row = session(hosts=[LIVE], signals=[sig("waiting", "input")])
        (card,) = cards(view(row, sending=False), "needs")
        assert card["note"] == ("Claude is waiting for your next message. Write it in its own "
                                "window on the Mac.")

    def test_tests_with_nothing_to_replay(self):
        row = session(pipeline=pipeline(failed=3), signals=[sig("error", "tests")],
                      recommendation={"kind": "info", "argv": [], "reason": "rerun_unscoped"})
        (card,) = cards(view(row), "problems")
        assert card["note"].endswith("This page cannot re-run these tests. Run them from the "
                                     "session's own window on the Mac.")

    def test_one_unreadable_record_says_record_and_where(self):
        # The scan's signal says it is one record (``oracle/signals``).
        row = session(signals=[sig("error", "record")], recommendation={"kind": "info",
                                                                        "argv": []})
        row["kind"] = "error"
        (card,) = cards(view(row), "problems")
        assert [c["text"] for c in card["chips"]] == ["Cannot read this record"]
        assert card["note"] == ("Fix it on the Mac: Technical details, under Details, says what "
                                "stops the read.")
        assert view(row)["details"]["K|s1"]["going_on"] == [
            "invariant cannot read this session's record."]

    def test_a_step_the_page_may_not_run(self):
        row = session(signals=[sig("finished", "reviewed", severity="low")],
                      recommendation=step(["invariant", "session", "merge", "--id", "s1"]))
        (card,) = cards(view(row, acting=False), "needs")
        assert card["button"] is None
        assert card["note"].endswith("This page cannot run it. Details has the command to run "
                                     "on the Mac.")

    def test_a_prompt_read_but_not_answerable_here_says_where(self):
        row = session(hosts=[host(attention=waiting("question"))],
                      signals=[sig("waiting", "question")])
        (card,) = cards(view(row, sending=False, prompts={"K|s1": {"text": "Which one?"}}),
                        "needs")
        assert card["answer"] is None
        assert card["note"] == "Which one? Answer it in its own window on the Mac."

    @pytest.mark.parametrize("prompt, note", [
        (None, "Answer it in Claude on your Mac or phone."),
        ({"text": None, "unreadable": True}, "Can't read this prompt here — use the Mac."),
    ])
    def test_a_prompt_note_that_already_says_where_is_kept(self, prompt, note):
        row = session(hosts=[host(attention=waiting("question"))],
                      signals=[sig("waiting", "question")])
        prompts = {"K|s1": prompt} if prompt is not None else None
        (card,) = cards(view(row, prompts=prompts), "needs")
        assert card["note"] == note

    def test_each_ask_is_one_entry_of_one_table(self):
        stuck_ask = panel._ASKS[("stuck", "reported")]
        assert stuck_ask.reply and stuck_ask.withhold_step
        assert stuck_ask.where == "where_answer"
        docs = panel._ASKS[("docs_granted", "")]
        assert docs.reply and not docs.withhold_step and docs.alone == "docs_free_mac"
        assert panel._ASKS[("waiting", "input")].where == "where_input"

    def test_anything_else_goes_on_in_its_own_window(self):
        row = orphan(signals=[sig("gate_blocked", severity="medium")])
        row["recommendation"] = {"kind": "info", "argv": []}
        (card,) = cards(view(row), "problems")
        assert card["note"] == "Go on with it in its own window on the Mac."

    def test_a_card_with_an_action_gains_no_sentence(self):
        row = session(signals=[sig("stranded", alert=False)],
                      recommendation=step(["invariant", "session", "reap", "--dry-run"]))
        (card,) = cards(view(row), "problems")
        assert "on the Mac" not in (card["note"] or "")

    @pytest.mark.parametrize("reasons, note", [
        (("changed",), ("It restarts itself within a minute. If this is still here after "
                        "that, restart it on the Mac: Details has the command. Not read: "
                        "Heap.")),
        (("rules",), "Restart it on the Mac: Details has the command. Not read: Heap."),
    ])
    def test_the_oracle_out_of_date(self, reasons, note):
        document = doc()
        document["oracle"] = {"skew": {"reasons": list(reasons), "rules": [],
                                       "started": {"digest": "a"},
                                       "installed": {"digest": "b"}},
                              "unread": ["Heap"]}
        shown = panel.view(document)
        (card,) = cards(shown, "problems")
        assert card["note"] == note
        assert shown["details"][panel.ORACLE_ROW]["lead"]


# -- guideline 6: each screen's first line ---------------------------------------------------


class TestTheLead:
    @pytest.mark.parametrize("row, lead", [
        (session(signals=[sig("waiting", "input")], hosts=[LIVE]),
         "Claude waits for you. Nothing more happens here until you answer."),
        (session(signals=[sig("finished", "reviewed", severity="low")]),
         "It waits for you to merge it. Until you do, its work stays off the main branch."),
        (session(signals=[sig("finished", "ready", severity="low")]),
         ("It waits for you to run the review. Until you do, its work stays off the main "
          "branch.")),
        (session(signals=[sig("docs_granted", severity="low")]),
         ("It waits for you to say go on. Until you do, it keeps the docs from other "
          "sessions.")),
        (session(signals=[sig("error", "tests")], turn_state="busy"),
         "Nothing is asked of you while Claude works on it. If you do nothing, it goes on."),
        (session(signals=[sig("stuck", severity="medium")]),
         "It needs you to look. If you do nothing, Claude may go on by itself or stay stuck."),
        (session(signals=[sig("stranded", alert=False)]),
         "It needs you to look. If you do nothing, it stays as it is."),
        (session(signals=[sig("parked", alert=False)]),
         "Nothing happens here until you resume it. If you leave it, it stays as it is."),
        (session(signals=[sig("teardown_pending", alert=False)]),
         "Nothing is asked of you. If you leave it, its folder and branch stay."),
        (session(signals=[sig("docs_queued", alert=False)]),
         "Nothing is asked of you. It takes its turn when the docs are free."),
        (session(turn_state="busy"), "Nothing is asked of you. Claude goes on by itself."),
        (session(), ("Nothing is asked of you, and nothing happens here until you write to "
                     "Claude.")),
    ])
    def test_a_detail(self, row, lead):
        assert view(row)["details"]["K|s1"]["lead"] == lead

    def test_the_conversation_head(self):
        row = session(signals=[sig("waiting", "input")], hosts=[LIVE])
        head = panel.conversation_head(doc(row), "K|s1")
        assert head["lead"] == "Claude waits for you. Nothing more happens here until you answer."

    def test_the_chain_screen_by_status(self, tmp_path):
        idle = _view(tmp_path)["chain"]["projects"][KEY]
        assert idle["lead"] == "Nothing is asked of you. Nothing starts until work is queued."
        waiting_ = _view(tmp_path, _entries(("a", {})))["chain"]["projects"][KEY]
        assert waiting_["lead"] == ("Nothing is asked of you. If you do nothing, the queued "
                                    "work waits for a session here to finish. You can start "
                                    "it yourself below.")

    def test_every_chain_status_has_a_lead(self):
        for status in ("running", "starting", "paused", "held", "loop_held", "waiting", "idle",
                       "unread"):
            assert panel._chain_lead(status, {}, start=False)

    def test_the_chains_words_are_one_table_by_status_and_hold(self):
        from invariant.oracle import chainview as cv
        for status in (cv.RUNNING, cv.STARTING, cv.PAUSED, cv.HELD, cv.LOOP_HELD,
                       cv.WAITING, cv.IDLE, cv.UNREAD):
            assert (status, None) in panel._CHAIN_WORDS
        over = panel._CHAIN_WORDS[(cv.HELD, cv.HOLD_OVER)]
        unknown = panel._CHAIN_WORDS[(cv.HELD, cv.HOLD_UNKNOWN)]
        assert not over.card and unknown.card
        assert over.line == "held until the week's usage falls"
        assert panel._CHAIN_WORDS[(cv.WAITING, None)].start == "lead_start"
        # A status keyed by no hold takes its own words whatever the usage holds.
        assert panel._chain_lead(cv.RUNNING, {"hold": cv.HOLD_OVER}, start=True) == (
            "Nothing is asked of you. Leave it and the chain goes on by itself.")
        assert panel._chain_lead(cv.HELD, {"hold": cv.HOLD_OVER}, start=True) == (
            "Nothing is asked of you. The chain goes on when the week's figure falls.")

    def test_a_stuck_reports_detail_sentence_is_its_asks(self):
        assert panel._ASKS[("stuck", "reported")].sentence is panel._reported

    def test_sheets_say_nothing_happens_unless_confirmed(self):
        assert panel.WORDS["expires"].format(time="1:54") == (
            "Nothing happens unless you confirm it. This expires in 1:54")
        assert panel.WORDS["remove_rule_cancel"] == (
            "If you cancel, the rule stays and Claude goes on using it.")

    def test_leftovers_and_phone_rules_say_it_in_their_intro(self):
        screen = panel.view(doc())["leftovers"]
        assert screen["intro"].endswith("Left alone, they stay as they are.")
        assert screen["empty"] == "Nothing is left over."
        assert panel.WORDS["phone_rules_intro"].endswith(
            "Nothing here waits for you: left alone, each rule stays.")

    def test_the_pairing_pages_say_what_doing_nothing_means(self):
        assert "Until you do, this device sees nothing." in webpage.not_paired("n")
        assert "Until you do, this device sees nothing." in webpage.pair_form("n", "C")


# -- guideline 5: plain words --------------------------------------------------------------


class TestPlainWords:
    def test_a_leftover_windows_row_names_no_id(self):
        shown = panel.view(doc(leftover_row()))
        row = shown["leftovers"]["sections"][0]["rows"][0]
        assert "27885f4e" not in row["line"] and row["line"] == "Still open on the Mac"
        assert any("27885f4e" in line for line in shown["leftovers"]["technical"])

    def test_a_left_over_folder_names_no_folder_or_branch(self):
        shown = panel.view(doc(leaked()))
        row = shown["leftovers"]["sections"][1]["rows"][0]
        assert row == {"title": "Heap · left-over folder",
                       "line": "No session uses it. Technical details has its name."}
        assert "Heap · folder p-wt-0c269de4 · branch session/0c269de4" in (
            shown["leftovers"]["technical"])

    @pytest.mark.parametrize("fields, line", [
        ({"cause": "unknown", "alive": None, "pid": None}, "Cannot tell whether it is still open"),
        ({"conflict": [{"source": "record", "pid": 4, "alive": True}]}, "Two processes claim it"),
    ])
    def test_leftover_states_in_plain_words(self, fields, line):
        row = leftover_row(recommendation=None, **fields)
        shown = panel.view(doc(row))
        assert shown["leftovers"]["sections"][0]["rows"][0]["line"] == line

    def test_a_destructive_sheet_names_the_session_by_its_title(self):
        row = session(sid="s1", name="band-height-s1", worktree="/r/wt/p-wt-s1")
        words = panel.confirm_words(row, "Heap", ("invariant", "session", "teardown", "--id",
                                                  "s1"), "run", "/r", None, None)
        assert words["deletes"] == ["The folder of Band height", "The branch of Band height"]
        assert words["names"] == ["Folder p-wt-s1", "Branch session/s1"]

    def test_a_sheets_place_names_no_session_id(self):
        row = session(sid="4b7b00c1", worktree="/r/wt/x")
        words = panel.confirm_words(row, "Heap", ("invariant", "pipeline", "test"), "run",
                                    "/r/wt/x", None, None)
        assert words["place"] == "In Heap › this session's folder"

    def test_a_close_names_the_window_by_project_and_idle_time(self):
        row = leftover_row()
        argv = ("invariant", "oracle", "close-host", "x")
        words = panel.confirm_words(row, "Heap", argv, "run", "/r", None, None, now=NOW)
        assert words["deletes"] == ["The Claude window in Heap, idle 2 days"]
        assert words["names"] == ["Window 27885f4e-1111-2222-3333-444455556666 · process 41001"]

    def test_the_waiting_window_line_names_no_window(self, tmp_path):
        from test_adr_027_inc3 import _ledger
        _ledger(tmp_path, {KEY: {"kept": [{"why": "withheld", "name": "heap-wait-9",
                                           "session": "s9"}]}})
        screen = _view(tmp_path)["chain"]["projects"][KEY]
        assert now_card(screen)["line"] == ("It starts the next queued work by itself when "
                                         "there is some.")
        assert "Waiting window heap-wait-9" in screen["technical"]["lines"]

    def test_an_overturn_refused_names_the_rule_by_its_title(self):
        class Reviews:
            def verdicts(self, document, landing):
                return [{"rule": "docs.updated", "title": "The docs are updated",
                         "status": "fail"}]

        document = {"projects": [{"project": {"key": "K", "name": "Heap", "root": "/r"}}]}
        key = reviewactions.action_key("K", "s1", "docs.updated")
        why = reviewactions.derive(Reviews(), document, key, "because")
        assert "The docs are updated" in why and "docs.updated" not in why

    def test_the_header_notices_are_the_panels_words(self):
        assert panel.WORDS["watcher_off"].endswith("run on the Mac: invariant oracle install.")
        assert panel.WORDS["insecure"].startswith("This page is not over HTTPS")
        assert panel.WORDS["unpaired"].startswith("This device is not paired any more, so")

    def test_the_web_freshness_banner_is_worded(self):
        from invariant.oracle import web
        from invariant.oracle.dashboard import Loaded
        fields = web.freshness_fields(Loaded({}, "scan", 5.0, banner="watcher not running: x"),
                                      NOW)
        assert fields["banner"] == panel.WORDS["watcher_off"]

    def test_a_send_not_confirmed_says_why_where_it_knows(self):
        assert panel.WORDS["talk_why_no_tab"].endswith("Write to this one where it runs.")


# -- guideline 4: the queue folds, naming its loops -------------------------------------------


class TestTheQueueFolds:
    def test_three_shown_then_show_n_more(self, tmp_path):
        queue = _entries(*[(f"r{i}", {}) for i in range(6)])
        screen = _view(tmp_path, queue)["chain"]["projects"][KEY]
        assert screen["queue_shown"] == 3 and screen["queue_more"] == "Show 3 more"

    def test_short_queues_fold_nothing(self, tmp_path):
        screen = _view(tmp_path, _entries(("a", {})))["chain"]["projects"][KEY]
        assert screen["queue_more"] is None

    def test_the_loop_fold_note_says_where_the_waits_are(self):
        assert panel._CHAIN["loop_more_note"].endswith(
            "The Chain screen marks each entry in a loop; its Technical details has the command "
            "for each.")


# -- the page --------------------------------------------------------------------------------


@needs_js
class TestThePage:
    def state(self, view_):
        return {"document": {}, "view": view_,
                "freshness": {"age": 1.0, "interval": 5, "stale_after": 15, "banner": ""},
                "jobs": []}

    def test_a_folded_group_opens_in_place(self):
        rows = [session(sid=f"i{i}", name=f"quiet-{i}-i{i}") for i in range(5)]
        result = _run({"/api/state": [200, self.state(view(*rows))]}, r"""
  const before = withClass(screen(), "compact").length;
  const more = withClass(screen(), "more")[0];
  const label = more.textContent;
  more.fire("click");
  say({before: before, label: label, after: withClass(screen(), "compact").length});""")
        assert result == {"before": 3, "label": "2 more", "after": 5}

    def test_the_stuck_cards_reply_opens_its_conversation(self):
        result = _run({"/api/state": [200, self.state(view(stuck()))],
                       "/api/session": [404, {}]}, r"""
  const card = withClass(screen(), "card")[0];
  const buttons = texts(card, "btn");
  byText(card, "Reply…").fire("click");
  say({buttons: buttons, pushed: history.state});""")
        assert result["buttons"] == ["Reply…", "Details"]
        assert result["pushed"] == {"screen": "conversation", "key": "K|s1"}

    def test_the_detail_draws_its_lead(self):
        result = _run({"/api/state": [200, self.state(view(session()))]}, r"""
  withClass(screen(), "compact")[0].fire("click");
  say({lead: texts(screen(), "lead")});""")
        assert result["lead"] == [("Nothing is asked of you, and nothing happens here until "
                                   "you write to Claude.")]

    def test_leftovers_end_with_technical_details(self):
        result = _run({"/api/state": [200, self.state(view(leftover_row(), leaked()))]}, r"""
  withClass(screen(), "tile-leftovers")[0].fire("click");
  say({summaries: all(screen()).filter((n) => n.tagName === "SUMMARY")
                                 .map((n) => n.textContent)});""")
        assert result["summaries"] == ["Technical details"]

    def test_an_unpaired_device_says_what_to_run(self):
        result = _run({"/api/state": [401, {}]}, r"""
  say({error: element("error").textContent});""")
        assert result["error"] == panel.WORDS["unpaired"]

    def test_the_queue_folds_and_opens_in_place(self, tmp_path):
        state = _page_state(tmp_path, _entries(*[(f"r{i}", {}) for i in range(6)]))
        result = _run({"/api/state": [200, state]}, r"""
  withClass(screen(), "chain-open")[0].fire("click");
  const before = withClass(screen(), "entry-row").length;
  const more = withClass(screen(), "more")[0];
  const label = more.textContent;
  more.fire("click");
  say({before: before, label: label, after: withClass(screen(), "entry-row").length,
       lead: texts(screen(), "lead")});""")
        assert result["before"] == 3 and result["label"] == "Show 3 more"
        assert result["after"] == 6
        assert result["lead"][0].startswith("Nothing is asked of you.")
