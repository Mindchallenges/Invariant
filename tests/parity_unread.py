"""What of today's panel the comparison does not collect, and why not (ADR-045 I27).

``oracle_parity.collected`` reads names out of the panel's tables. Here is every table and every
fixed sentence it does not read (:data:`TABLES`), and of the two it reads in part every other
name (:data:`WORDS`, :data:`CHAIN`). Three reasons are good:

* **something else holds it**: a thing that is collected says it, and its entry is named here,
  so what it says has a place in the app and a test. Where no entry's tests would notice its
  loss, the test that does is named (``tests``);
* **it only arranges** what others say: an order, a tone, how many are drawn;
* **nobody says it**: no code has a use for it.

``test_oracle_parity`` holds the list to the code, both ways, and each entry it names to the
table. A new table or word is red there by its name until it is collected or stands here.
"""

from __future__ import annotations

from collections.abc import Mapping

from oracle_parity import Unread


def _said(names: str, why: str, *held: str, tests: tuple[str, ...] = ()) -> dict[str, Unread]:
    return {name: Unread(why, held, tests) for name in names.split()}


_LINE, _TASK, _REST = "part of a line: ", "part of a task: ", "part of the rest: "
_LINES, _TASKS = "tests/test_oracle_lines.py", "tests/test_oracle_tasks.py"
_FOUND, _INSPECTED = "tests/test_oracle_parity_found.py", "tests/test_oracle_inspections.py"
_TALK = "oracle-app/src/plugins/sessions/conversation.test.tsx"
_LAST_ACTIVE = f"{_TASKS}::test_which_conversations_it_had_when_it_was_active_and_why_it_cannot_be_read"
_NO_RULE = f"{_INSPECTED}::test_what_had_no_rule_and_what_does_not_say_which_change_it_is"

TABLES: Mapping[str, Unread] = {
    # -- how a task stands, and what is said of it
    **_said("_RUNNING_CHIP _RUNNING_SENTENCE", "That an agent is at work, and when it last was: the "
            "first line, what goes on, and “Last active”.", f"{_TASK}detail.lead", f"{_TASK}detail.going_on",
            tests=(_LAST_ACTIVE,)),
    **_said("_BACKGROUND_CHIP _BACKGROUND_NOUNS _BACKGROUND_SENTENCE", "What an agent left going, with how "
            "many of each.", f"{_TASK}detail.lead", f"{_TASK}detail.going_on"),
    **_said("_ACTIVE", "When something last happened in it.", tests=(_LAST_ACTIVE,)),
    **_said("_TESTS_FAILING", "The same without a number, which the card says.", "fact: error/tests"),
    **_said("_RULES", "What a checkpoint wants, in words: the app names what stops the task by its title, "
            "each with what it found and the ways past it.", "fact: gate_blocked/"),
    **_said("_LANES", "The routes with their steps: in the heading, and under “How far it is”. That each step "
            "has a part there is held by test_every_step_of_a_route_has_its_part.", f"{_TASK}detail.kicker",
            f"{_TASK}detail.chips"),
    **_said("_LEADS", "Which first line holds, by the signals, which are collected as facts.",
            f"{_TASK}detail.lead"),
    **_said("_RECENT", "What happened, by its kind. That the app has each is held by "
            "test_every_kind_of_event_is_told.", f"{_TASK}detail.recent"),
    **_said("_STILL_STANDS", "What is said of a question that was answered while its dialog stands.",
            "ask: waiting/answered", "fact: waiting/answered"),
    **_said("_WAITING_NOTE", "Where a wait is answered of which no more is known.", "ask: waiting/"),
    **_said("_INPUT_NOTE", "That it waits for the next message.", "ask: waiting/input"),
    **_said("_WINDOW_CLOSED", "That its conversation is closed.", "fact: parked/", "fact: host_gone/"),
    **_said("_LIVENESS", "Whether a program is there, beside its number.", "technical: candidate"),
    **_said("_TITLES", "What a row goes by that is no task: a conversation and a folder among the leftovers, "
            "and a record that cannot be read.", f"{_TASK}leftovers.sections", "fact: error/record"),
    **_said("_UNNAMED", "What a task goes by without a name.", f"{_TASK}card.title"),
    **_said("_PROMPT_CAUSES", "Which waits have a prompt that is read: the two are collected by name.",
            "ask: waiting/permission", "ask: waiting/question"),
    **_said("_SAYS_WHERE _WHERE_BY_REASON _WHERE_BY_ROW _WHERE_STEP", "Where to act, for a card with nothing to "
            "press: in the app each cause says it itself, and the host's cards of what cannot be read.",
            f"{_TASK}card.note", "off: rerun_unscoped", "fact: error/scan"),
    **_said("_PAUSED", "Which signals say that no conversation is there: both are collected.",
            "fact: parked/", "fact: host_gone/"),
    # -- a step, its sheet and its end
    **_said("_OVERTURN_STEP _ATTACH_STEP", "Two of the steps, each in the table of all of them.",
            f"{_REST}verdict.overturn", f"{_TASK}detail.attach"),
    **_said("_COMMANDS", "The commands the steps go by, which are oracle/sheets', and stay.",
            f"{_LINE}confirm.command"),
    **_said("_CHAIN_COMMANDS _DEED_STEPS", "Which action a command was, to name what was done: in the app the "
            "job itself says which it is.", f"{_LINE}job.action"),
    **_said("_PLACE", "Where an action runs. That the app words each place is held by "
            "test_every_place_an_action_runs_in_has_its_words.", f"{_LINE}confirm.place"),
    **_said("_DELETES", "What a step takes away, and for how long the conversation is quiet that it closes.",
            f"{_LINE}confirm.deletes"),
    **_said("_CHECKED_CLOSE", "That no task uses it, and that this is looked at again.", f"{_LINE}confirm.checked"),
    # -- a conversation that is opened, and its permissions
    **_said("_START", "The sheet a conversation is opened on, what was looked at for it, and how it opens. Its "
            "card, and how many tasks are open and rest, went with ruling 48.", f"{_REST}start.title",
            f"{_REST}start.sentence", f"{_REST}start.button", f"{_REST}start.name_line",
            f"{_REST}start.model_line", f"{_REST}start.facts", f"{_LINE}job.appeared", "card: start",
            f"{_LINE}projects.line"),
    **_said("_SHEETS", "The four yes and no to a permission. That the app has a sheet for each is held by "
            "test_every_choice_of_a_permission_has_its_sheet.", "sheet: permissionSheet"),
    # -- the lines
    **_said("_PROPOSALS", "Who suggested something, and what can be done with it.", f"{_LINE}chain.source",
            f"{_LINE}chain.proposed", "card: proposal"),
    **_said("_LANDED_SHOWN", "Which of the ways a landed task can stand are said: both are collected.",
            f"{_LINE}chain.landed/ending", f"{_LINE}chain.landed/ongoing"),
    **_said("_GO_ON _LEAD_KINDS _TASK_TONES", "How the first line of a line with several tasks is put together, "
            "and in which tone.", f"{_LINE}chain.lead", f"{_LINE}chain.chips"),
    # -- the landings, the alerts, a time
    **_said("_LANDING_CHIPS", "How many passed, did not, and do not apply.", f"{_REST}landing.chips"),
    **_said("_UNREADABLE", "What of a project's inspections cannot be read.", f"{_REST}landing.notes",
            f"{_REST}reviews.notes"),
    **_said("_PUSH_WHY", "Why the Mac sends no alerts, and where to look for the reason: each is collected.",
            "off: push_no_extra", "off: push_needs_https", "off: push_unreadable", "off: see_doctor",
            "off: see_status"),
    **_said("_SEE_STATUS", "One of these, by a name of its own.", "off: see_status"),
    **_said("_MONTHS", "How a day is written, which is oracle/moments' and oracle/inspections'."),
    # -- what only arranges
    **_said("GROUPS", "In which part of the first screen a row stands: the app has its cards above the lines, "
            "and what goes on, or rests, on its line.", f"{_LINE}view.groups", f"{_LINE}view.compact"),
    **_said("_SEVERITY", "Which of several signals comes first."),
}

_FIRST = "What the first line says."
WORDS: Mapping[str, Unread] = {
    # -- the frame
    **_said("title doc_title", "The first screen's name, and the tab's.", f"{_LINE}view.title", f"{_LINE}view.doc_title"),
    **_said("app_name app_short_name", "What stands under the icon, which is oracle/frontdoor's.",
            "path: /manifest.webmanifest"),
    **_said("live", "How old the page is.", "off: stale"),
    **_said("refresh", "The button that went with ruling 48.", "tap: refresh"),
    **_said("new_app", "The way to the app, which goes with the page.", "tap: newapp"),
    **_said("empty", "That nothing calls.", f"{_LINE}view.empty"),
    **_said("details back settings projects new_session copied show_all more_actions",
            "What a button or a heading of the page is called.", "tap: open", "tap: back", "tap: settings",
            f"{_LINE}view.projects", "tap: newSession", "tap: copy", "tap: toggle"),
    **_said("not_paired_any_more", "The same as of the whole page, on a sheet.", "off: unpaired"),
    **_said("copy_command", "The button that copies a step's command, which is on its sheet.", "tap: copy"),
    **_said("masked_env masked_copy", "That a value is hidden, which is oracle/sheets', and stays.",
            tests=("tests/test_oracle_sheets.py::TestACommand::test_whole",
                   "tests/test_oracle_sheets.py::test_one_with_a_hidden_value_says_that_it_does_not_run")),
    **_said("expires look_again loading", "For how long a yes stands, and what comes then.", "sheet: confirmSheet",
            "sheet: messageSheet"),
    # -- a task
    **_said("going_on next_step recent technical last_message", "The headings of a task's screen.",
            f"{_TASK}detail.going_on", f"{_TASK}detail.step", f"{_TASK}detail.recent",
            f"{_TASK}detail.technical", f"{_TASK}detail.last"),
    **_said("lead_problem_working", _FIRST, tests=(
        f"{_TASKS}::test_while_a_helper_goes_on_what_its_agent_may_still_change_calls_nobody",
        "tests/test_oracle_task_asks.py::test_what_stops_a_task_at_work_can_be_answered_and_need_not")),
    **_said("lead_waiting lead_merge lead_review lead_problem lead_no_progress lead_paused "
            "lead_working lead_idle", _FIRST, f"{_TASK}detail.lead"),
    **_said("lead_docs_free docs_free docs_free_mac", "That it can go on, and what waits until it does.",
            "fact: docs_granted/", "ask: docs_granted/"),
    **_said("lead_docs_queued", _FIRST, "fact: docs_queued/"),
    **_said("lead_merged", _FIRST, "fact: teardown_pending/"),
    **_said("reported_stuck reported_blocked reported_needs", "With which word it reported.",
            "technical: reported/stuck", "technical: reported/blocked", "technical: reported/needs-user"),
    **_said("where_input where_answer where_else where_step", "Where to act where nothing can be pressed.",
            f"{_TASK}card.note", f"{_TASK}detail.lead"),
    **_said("where_tests", "The same of tests.", "off: rerun_unscoped"),
    **_said("where_unread", "The same of what cannot be read.", "fact: error/scan", "fact: error/record"),
    # -- what it asks
    **_said("reply answer", "The way to answer.", "tap: reply", "tap: answer"),
    **_said("answer_nth asked_more asked_one asked_many asked_unread asked_step_one asked_step_many "
            "asked_opens_one asked_opens_many", "The questions it filed, and the way to each.",
            "ask: waiting/filed", "fact: waiting/filed", f"{_TASK}card.links"),
    **_said("asked_beside", "That something else is asked in its conversation too.", tests=(
        ("tests/test_oracle_conversation_says.py::"
         "test_what_is_asked_in_it_is_said_first_and_what_waits_beside_it_too"),)),
    **_said("send_answer other other_placeholder your_answer", "A question's fields.", "tap: sendAnswer",
            "tap: otherOpen", "tap: otherInput"),
    **_said("permission_asks permission_once permission_always permission_session permission_deny permission_in "
            "your_choice adds_rule rule_kept session_kept allow_once always_allow allow_session deny",
            "What a permission is for, its choices, and what each leaves behind.", "sheet: permissionSheet",
            "tap: permission", "tap: answerPermission"),
    # -- a conversation
    **_said("claude you", "Who says what.", f"{_TASK}detail.last", "screen: conversation"),
    **_said("open_conversation conversation", "The way there, and its name.", f"{_TASK}detail.conversation",
            "screen: conversation"),
    **_said("new_messages", "The way to what is new below.", "tap: toBottom"),
    **_said("cut_here", "That it goes on elsewhere.", tests=(
        f"{_TALK}::folds steps next to each other into one row, and says where one is under way or a text goes on",)),
    **_said("reading_again", "That it is read once more.", tests=(
        f"{_TALK}::goes when nobody has looked for a minute, and is read again",)),
    **_said("message_claude message_turn_end send undo stop", "The field and its buttons.", "tap: sendMessage",
            "tap: undo", "tap: stopTurn"),
    **_said("talk_held talk_due talk_queued talk_typed talk_delivered talk_not_confirmed",
            "What became of a message.", "tap: sendMessage"),
    **_said("talk_refused talk_dropped talk_dropped_ring", "That it was not sent, with the reason, each of which is "
            "collected.", "off: talk_why_ring", "off: talk_why_failed"),
    **_said("talk_dropped_boot", "That nobody knows what became of it.", tests=(
        f"{_TALK}::says that nobody knows any more, where the Mac started again",)),
    **_said("talk_unreached", "That it may not have arrived, and that this is looked for.", tests=(
        f"{_TALK}::says that it looks for one nobody answered, and holds the page still",)),
    **_said("talk_alert", "What a notice says, which is oracle/talk's.", "tap: sendMessage"),
    # -- the lines
    **_said("chain_now chain_proposed chain_queue", "The headings of a line: its stops are marked instead.",
            f"{_LINE}chain.queue", f"{_LINE}chain.proposed"),
    **_said("proposal_chip proposal_chip_queue proposal_chip_backlog", "Who suggested it.", f"{_LINE}chain.source"),
    **_said("proposal_note proposal_held", "That it is only suggested.", f"{_LINE}chain.proposed", "card: proposal"),
    **_said("proposal_add proposal_start proposal_dismiss", "What can be done with it.", "action: accept",
            "action: add_item", "action: start", "action: start_item", "action: dismiss"),
    **_said("proposal_off proposal_off_until", "Until when it is put off.", f"{_LINE}chain.proposed"),
    **_said("proposal_more proposal_more_one proposal_more_mixed proposal_more_mixed_one", "How many more there are.",
            "card: fold"),
    # -- the Mac's own
    **_said("lead_oracle_restarting lead_oracle_restart", _FIRST, "card: oracle|build"),
    **_said("lead_usage", _FIRST, "card: usage"),
    # -- the settings, the alerts and the standing permissions
    **_said("settings_intro settings_signing settings_permissions settings_reviews notifications",
            "The first line of the settings and their parts.", f"{_LINE}view.settings", f"{_LINE}view.intro",
            f"{_LINE}view.signing", f"{_LINE}view.phone_rules", f"{_LINE}view.push"),
    **_said("push_title push_on push_on_error push_off push_turn_on push_turn_off push_busy",
            "How the alerts of this device stand, and the two buttons.", f"{_LINE}view.push", "tap: pushOn",
            "tap: pushOff"),
    **_said("phone_rules phone_rules_one phone_rules_many phone_rules_intro phone_rule_line no_phone_rules",
            "The standing permissions: how many, whose, from where and since when.", f"{_LINE}view.phone_rules",
            "tap: phoneRules"),
    **_said("remove rule_removed rule_gone rule_not_removed", "Taking one back, and what became of it.",
            "tap: removeRule", "tap: removeRuleNow"),
    # -- a sign-off and a passkey
    **_said("signing_waiting signing_signed_chip signing_holds signing_ruling signing_way signing_ruling_does "
            "signing_left_soon", "A request's card: what is asked, how it stands, and what waits for it.",
            "card: signing", f"{_REST}signature.title", f"{_REST}signature.does", f"{_REST}signature.chip",
            f"{_REST}signature.note"),
    **_said("signature_kicker signature_does signature_asks_heading signature_asks signature_shown signature_sign "
            "signature_waits", "The screen of a request, part by part.", f"{_REST}signature.kicker",
            f"{_REST}signature.does", f"{_REST}signature.asks", f"{_REST}signature.shown",
            f"{_REST}signature.sign", f"{_REST}signature.lead"),
    **_said("signature_if_sign signature_if_decline signature_if_neither", "What each answer means.",
            f"{_REST}signature.outcomes"),
    **_said("sign signing_signed signing_busy", "The yes, and that it was given.", "tap: signRequest"),
    **_said("signing_decline signing_decline_note signing_decline_send signing_declined", "The no, with its note.",
            "tap: declineOpen", "tap: declineNote", "tap: declineRequest"),
    **_said("signing_passkey signing_passkey_line signing_register signing_registered signing_signer signing_name "
            "signing_name_needed signing_preparing signing_register_line signing_pending_line",
            "Who can sign, and making a passkey.", f"{_LINE}view.signing", "tap: registerPasskey",
            "tap: signingName"),
    **_said("signing_approve signing_approve_line signing_approved", "Letting a new one sign.", "tap: approvePending"),
    # -- the landings
    **_said("nothing_needs_you", "The heading of the counts.", f"{_LINE}view.information"),
    **_said("leftovers_tile leftovers_row", "The count of what is left over.", f"{_TASK}leftovers.line"),
    **_said("reviews_title reviews_intro", "The first line of the inspections.", f"{_REST}reviews.title",
            f"{_REST}reviews.intro"),
    **_said("reviews_count reviews_count_one reviews_worth", "Their count.", f"{_REST}reviews.line"),
    **_said("worth_heading", "Which are worth a look.", f"{_REST}reviews.heading"),
    **_said("cards_more", "How many more there are.", "tap: more"),
    **_said("clear_heading period_today period_yesterday period_this_week period_last_week period_week period_line "
            "period_line_one period_line_unjudged period_line_one_unjudged", "All the others, by their days.",
            f"{_REST}reviews.clear", f"{_REST}reviews.periods"),
    **_said("reviews_kept reviews_kept_line reviews_kept_here", "For how long they are kept, and with what that is set.",
            f"{_REST}reviews.kept", f"{_LINE}view.kept"),
    **_said("why_overturned why_overturned_many note_overturned", "Why one is worth a look.", "landing: overturned"),
    **_said("why_fail note_fail note_fail_many", "The same.", "landing: fail"),
    **_said("why_ruling note_ruling landing_ruling", "The same.", "landing: ruling", f"{_REST}landing.ruling"),
    **_said("ruling_exception ruling_grant ruling_override", "Which pass it landed under.", "landing: exception",
            "landing: grant", "landing: override"),
    **_said("quiet_unjudged quiet_unjudged_one quiet_before quiet_after quiet_after_one",
            "What the numbers leave out.", f"{_REST}reviews.quiet", tests=(_NO_RULE,)),
    **_said("reviews_empty", "That none landed.", f"{_REST}reviews.empty"),
    **_said("reviews_unreadable reviews_project_unreadable reviews_ruleset_unreadable", "What cannot be read.",
            f"{_REST}reviews.error", f"{_REST}reviews.notes", f"{_REST}landing.notes"),
    **_said("review_commit review_session commit_before_kept commit_not_kept", "Its commit and its task.",
            f"{_REST}landing.technical", f"{_REST}reviews.quiet"),
    **_said("review_rule review_rules no_rule_applied landing_row", "How many house rules it was held to.",
            f"{_REST}landing.line", f"{_REST}reviews.landings"),
    **_said("landing_kicker landing_kicker_now", "Whose it is, and when it landed.", f"{_REST}landing.kicker"),
    **_said("landing_fails landing_passes landing_na", "How many of each.", f"{_REST}landing.chips"),
    **_said("landing_asked landing_overturned landing_gone review_reading review_failed",
            "Its first line, also where it cannot be shown.", "screen: landing", f"{_REST}landing.notes"),
    **_said("landing_overturning review_overturn review_overturn_note review_overturn_hint review_overturn_empty",
            "Sending a finding back.", f"{_REST}landing.overturning", "tap: overturnSend", "tap: overturnNote"),
    **_said("failed_heading passed_heading passed_na_heading na_heading verdict_pass verdict_fail "
            "verdict_na", "How each finding stands.", f"{_REST}verdict.status"),
    **_said("fail_stands", "That a fail cannot be sent back.",
            tests=(f"{_INSPECTED}::test_a_fail_cannot_be_sent_back",)),
    **_said("verdict_na_because verdict_earlier verdict_earlier_note judged_again_since review_overturned_by",
            "Why one does not apply, and how it stood before.", f"{_REST}verdict.lines"),
    **_said("review_judged review_judged_agent review_not_stamped review_read review_rule_id review_rule_titled",
            "Who judged it, on what, and what was read for it.", f"{_REST}verdict.evidence", f"{_REST}verdict.lines"),
}

_HOLD = "How a line stands, by each of its ways, which are collected: its sentence, and whether anything is asked."
_WAYS = tuple(f"hold: {name}" for name in (
    "running", "starting", "reopening", "stuck", "not_running", "starting_soon", "starting_next", "hand_held",
    "not_yet", "batch_ending", "stopped", "limit_held", "window_held", "paused", "held", "loop_held", "waiting",
    "idle", "unread", "unread/unchecked", "held/unchecked"))
CHAIN: Mapping[str, Unread] = {
    **_said("running starting reopening stuck not_running starting_soon starting_next hand_held not_yet batch_ending "
            "stopped limit_held window_held paused held loop_held waiting idle unread", _HOLD, *_WAYS),
    **_said("held_over held_unknown line_hours line_daily_cap line_machine_cap line_unallowed line_space", _HOLD, "hold: held/over",
            "hold: held/unknown", "hold: limit_held/hours", "hold: limit_held/daily_cap",
            "hold: limit_held/machine_cap", "hold: limit_held/unallowed", "hold: limit_held/space"),
    **_said("lead_running lead_waiting lead_start lead_idle lead_paused lead_loop lead_held_unknown lead_held_over "
            "lead_unread lead_unchecked lead_reopening lead_stuck lead_not_running lead_starting_soon lead_limit_held lead_hours "
            "lead_daily_cap lead_machine_cap lead_unallowed lead_space lead_window_held lead_hand_held lead_not_yet "
            "lead_batch_ending lead_starting_next lead_stopped lead_stopped_beside lead_runs_on lead_loop_more", _HOLD,
            f"{_LINE}chain.lead"),
    **_said("tasks_running tasks lead_waits lead_nobody lead_look lead_look_working lead_look_some lead_one "
            "lead_look_more lead_starting lead_starting_more lead_reopen_all lead_others going_tasks going_task",
            "Several tasks at once, counted by how they stand: each is a stop of its own, a card where it calls, "
            "and the line's sentence counts them.", f"{_LINE}chain.lead", f"{_LINE}chain.chips",
            f"{_LINE}view.summary"),
    **_said("going_running going_starting going_paused going_held going_waiting_one going_waiting going_not_running "
            "going_starting_soon going_starting_next going_hand_held going_not_yet going_batch_ending going_stopped "
            "going_limit_held going_idle going_unread idle_title", "What goes on, more at length: the first line, and the sheet of the next task, say it.",
            f"{_LINE}chain.lead", *_WAYS),
    **_said("going_window_held window_named window_unnamed", "That an open conversation holds the next task.",
            "hold: window_held", tests=(f"{_FOUND}::test_what_an_open_conversation_holds_is_said_of_any_that_is_ready",)),
    **_said("idle_line", "That nothing is under way, and that the next task can be started.",
            tests=(f"{_FOUND}::test_what_a_project_whose_starts_failed_asks",)),
    **_said("line queued proposed", "How much there is on a line.", f"{_LINE}view.count"),
    **_said("stuck_one stuck_many", "How many do not get on: each has its card.", "ask: stuck/reported"),
    **_said("kept_one kept", "How many conversations stay open after a landing: they are among the leftovers.",
            f"{_TASK}leftovers.line", f"{_TASK}leftovers.sections"),
    **_said("waiting_window waiting_title waiting_line", "That a conversation waits for work, which went with "
            "ruling 48.", f"{_LINE}chain.now_cards"),
    **_said("started started_chained", "How many were started today, which went with ruling 48.",
            f"{_LINE}chain.going_on"),
    **_said("loop_holds loop_title loop_chip loop_act in_loop loop_more_one loop_more "
            "loop_more_note going_loop_held", "Tasks that wait for each other in a circle, and the one wait to drop.",
            "card: loop", "card: fold", f"{_LINE}chain.named", "hold: loop_held"),
    **_said("loop_note loop_note_holds", "That none of them starts, and whether the project goes on.", tests=(
        f"{_LINES}::test_a_loop", f"{_LINES}::test_the_one_that_holds_the_project_stands_by_itself")),
    **_said("renew_windows renew_them", "One conversation or several, in the sheet of a new try.", "action: renew"),
    **_said("paused_by paused_other", "Who paused it.", f"{_LINE}chain.tech_paused"),
    **_said("paused_title paused_chip", "The card of a pause.", "card: paused"),
    **_said("usage_project usage_unknown_title usage_chip usage_unknown", "That the week's budget cannot be read.",
            "card: usage", "hold: held/unknown"),
    **_said("usage_over", "That it is used up.", "hold: held/over"),
    **_said("usage_missing", "That there is no reading of it.", f"{_LINE}chain.tech_no_reading"),
    **_said("usage_stale", "How old the last reading is.", f"{_LINE}chain.tech_read_at"),
    **_said("usage_no_weekly", "That the last reading does not say it.",
            tests=("tests/test_oracle_budget.py::test_it_had_no_figure_for_the_week",)),
    **_said("kicker empty queue_more", "The heading, that nothing stands on the line, and more of it.",
            f"{_LINE}chain.kicker", f"{_LINE}chain.empty", f"{_LINE}chain.queue_more"),
    **_said("entry_title", "What a task goes by: its title, and its entry under the technical details.",
            f"{_LINE}chain.entry", f"{_LINE}chain.ref"),
    **_said("offered", "That it is only suggested.", f"{_LINE}chain.mode"),
    **_said("triage_of retry_of waits_on by_user by_oracle by_session by_backlog serves blind",
            "What a task was put on the line with.", f"{_LINE}chain.line"),
    **_said("up down", "Moving it.", f"{_LINE}chain.up", f"{_LINE}chain.down"),
}

#: The tables that are collected in part, by the panel's name for them.
PARTLY: Mapping[str, Mapping[str, Unread]] = {"WORDS": WORDS, "_CHAIN": CHAIN}
