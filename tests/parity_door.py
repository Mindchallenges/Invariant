"""Where the app has what today's page does: its addresses, what its script asks, what
``?open=`` takes, its audit, and the tests that read it (ADR-045 I27).

Each group is held to what ``oracle_parity.collected`` finds, by name.
"""

from __future__ import annotations

from oracle_parity import Place, each

DOOR = "tests/test_oracle_parity_door.py"
FRONT = "tests/test_oracle_frontdoor.py"
SAID = "tests/test_oracle_conversations.py"
BOTH = f"{SAID}::TestTwoDoors::test_the_app_and_todays_page_do_the_same"
ITEM_01, ITEM_02, ITEM_03, ITEM_13, ITEM_15 = (
    f"{DOOR}::test_item_{n}" for n in ("01", "02", "03", "13", "15"))

#: What the page's script asks of the Mac, and the route that does it now.
_ASKS: dict[str, Place] = {
    "/api/state": Place(route="GET /lines", screen="", tests=(
        "tests/test_oracle_composition.py::test_the_first_screens_answer_over_a_real_project",
        f"{DOOR}::test_a_read_that_fails_says_so_and_the_next_one_runs")),
    "/api/confirm": Place(route="GET /confirm", tests=(
        ITEM_15, "tests/test_oracle_sheet_actions.py::test_asked_confirmed_and_done")),
    "/api/act": Place(route="POST /act", tests=(
        ITEM_15, "tests/test_oracle_sheet_actions.py::test_asked_confirmed_and_done")),
    "/api/job": Place(route="GET /job", tests=(
        "tests/test_oracle_sheet_actions.py::test_asked_confirmed_and_done",
        "tests/test_oracle_sheet_actions.py::test_a_job_is_its_own_devices")),
    "/api/review": Place(route="GET /landing", screen="landing", tests=(
        "tests/test_oracle_inspections.py::test_the_findings_stand_in_three_groups",)),
    # A conversation, and what is sent to it: one address then, one for each kind now.
    "/api/session": Place(route="GET /conversation", screen="conversation", tests=(
        f"{SAID}::TestAConversation::test_it_is_what_was_said_with_whose_it_is",
        f"{SAID}::TestTwoDoors::test_they_show_and_allow_the_same")),
    "/api/talk": Place(route="POST /conversation/send", tests=(BOTH,)),
    "/api/talk/cancel": Place(route="POST /conversation/undo", tests=(
        ITEM_15, f"{SAID}::TestSending::test_a_message_is_held_and_can_be_undone_until_then")),
    "/api/talk/confirm": Place(route="GET /conversation/choice", tests=(
        BOTH, f"{SAID}::TestAPermission::test_every_other_choice_says_what_it_does")),
    "/api/start/confirm": Place(route="POST /conversation/new/plan", tests=(
        "tests/test_talk_wiring.py::TestOverTheRealCommand::test_one_that_asks_for_nothing",)),
    "/api/start": Place(route="POST /conversation/new/open", tests=(
        "tests/test_talk_wiring.py::TestOverTheRealCommand::test_one_that_asks_for_nothing",)),
    "/api/rules": Place(route="GET /devices", screen="devices", tests=(ITEM_15,)),
    "/api/rules/remove": Place(route="POST /devices/permission/remove", tests=(ITEM_15,)),
    "/api/push/subscribe": Place(route="POST /alerts", tests=(ITEM_13,)),
    "/api/push/unsubscribe": Place(route="POST /alerts/off", tests=(
        ITEM_13, f"{DOOR}::test_a_device_can_always_leave_the_alerts_without_a_certificate_too")),
    "/api/signing/register": Place(route="POST /signing/signers/add", screen="signers", tests=(
        ITEM_15, ("tests/test_oracle_signoffs.py::TestWhoCanSign::"
                  "test_making_one_needs_a_name_and_a_challenge_that_still_holds"))),
    "/api/signing/approve": Place(route="POST /signing/signers/approve", tests=(ITEM_15,)),
    "/api/signing/sign": Place(route="POST /signing/sign", tests=(
        "tests/test_oracle_signoffs.py::TestTheAnswer::test_signed",
        ("tests/test_oracle_signoffs.py::TestTheAnswer::"
         "test_a_signature_that_does_not_hold_leaves_it_open"))),
    "/api/signing/decline": Place(route="POST /signing/decline", tests=(ITEM_15,)),
    "/sw.js": Place(engine="oracle.frontdoor:WORKER_PATH", tests=(
        ITEM_13, "tests/test_oracle_web_push.py::TestTheServiceWorker",
        f"{FRONT}::test_what_moved_is_the_same_bytes")),
}

#: What is no address of the script: the front, where today's page stands now, and what stands before and beside the app.
_BESIDE: dict[str, Place] = {
    "/": Place(screen="", tests=(ITEM_02,)),
    "/old": Place(stays="Today's page stands there, one tap from the app, until the user lets it go.",
                  tests=(f"{DOOR}::test_where_each_page_stands_before_and_after_a_device_is_trusted",)),
    "/pair": Place(stays="It stands before the app: who is not trusted yet has none.",
                   tests=(ITEM_01, f"{FRONT}::test_a_page_has_the_markup_it_had")),
    "/manifest.webmanifest": Place(engine="oracle.frontdoor:MANIFEST_PATH", tests=(
        ITEM_02, f"{FRONT}::test_what_moved_is_the_same_bytes")),
    **each("/icon-180.png /icon-192.png /icon-512.png", engine="oracle.frontdoor:ICONS[{}]",
           tests=(ITEM_02, f"{FRONT}::test_what_moved_is_the_same_bytes")),
}


#: Where ``?open=`` led: the screen of the app that shows the same.
_ADDRESSES = {name: Place(screen=screen, tests=(ITEM_02,)) for name, screen in (
    ("chain", "project"), ("conversation", "conversation"), ("detail", "task"),
    ("landing", "landing"), ("leftovers", "leftovers"), ("reviews", "inspections"),
    ("settings", "settings"), ("signature", "signoff"))}

#: Who writes each line of the audit, whichever page led to it.
_WRITTEN: dict[str, Place] = {
    # A conversation opened from the app is a run of its own, begun and over: with the name of its
    # device and its project, and with no word of its first message.
    **each("start done", engine="oracle.signedruns:SignedRuns", tests=(
        ITEM_15, f"{DOOR}::test_a_conversation_opened_from_the_app_is_written_by_other_names",
        "tests/test_oracle_signedruns.py::test_both_its_lines_in_the_audit_name_the_device_and_what_it_is_of")),
    **{f"talk-{state.replace('_', '-')}": Place(
        engine=f"oracle.talk:EVENTS[{state}]", tests=(ITEM_15, BOTH))
       for state in ("held", "queued", "typed", "delivered", "not_confirmed", "cancelled",
                     "dropped", "refused")},
    **each("signing-declined signer-approved", engine="oracle.signing:SigningPage",
           tests=(ITEM_15,)),
    "rule-removed": Place(engine="oracle.phonerules:PhoneRuleDesk", tests=(ITEM_15,)),
    "alerts-ended": Place(engine="cli.alerts_wiring:ALERTS_ENDED", tests=(ITEM_15,)),
}

#: Why a test that reads the page may go with it.
DRAWN = "Only today's drawing; it goes with the page."
AGREES = "It asks today's page only to prove that both pages agree; the rest stays."
_T = "tests/test_"


def _held(*tests: str, engine: str) -> Place:
    """What a file proves of the engine stands in ``tests``, over ``engine``."""
    return Place(engine=engine, tests=tuple(f"{_T}{name}" for name in tests))


#: Each file that reads today's page, and where what it proves of the engine stands.
_READERS: dict[str, Place] = {
    # -- the screens and their words -------------------------------------------------------
    "oracle_webpage": Place(stays=DRAWN, tests=(
        "oracle-app/src/app/app.test.tsx", "oracle-app/src/plugins/sessions/conversation.test.tsx",
        "oracle-app/src/plugins/sessions/opening.test.tsx")),
    "oracle_panel": _held(
        "oracle_tasks.py::test_each_recorded_task_gives_its_screen_and_its_step",
        "oracle_tasks.py::test_each_recorded_task_gives_its_one_card",
        "oracle_tasks.py::test_nothing_todays_page_shows_is_missing_and_nothing_is_drawn_twice",
        "oracle_leftovers.py", "oracle_own_alerts.py", "oracle_actionroutes.py",
        engine="oracle.taskwords:FIRST"),
    "oracle_sheet_actions": Place(stays=AGREES, tests=(
        f"{_T}oracle_sheet_actions.py::test_the_app_says_every_place_in_its_own_words",)),
    "oracle_tasks": Place(stays=AGREES, tests=(
        f"{_T}oracle_tasks.py::test_every_step_of_todays_page_has_the_apps_words",)),
    "oracle_sessionreads": Place(stays=AGREES, tests=(
        f"{_T}oracle_sessionreads.py",)),
    "oracle_inspections": Place(stays=AGREES, tests=(
        (f"{_T}oracle_inspections.py::"
         "test_what_was_sent_back_is_offered_no_more_until_its_follow_up_is_done"),)),
    "oracle_signoffs": Place(stays=AGREES, tests=(
        f"{_T}oracle_signoffs.py::TestEachCommand",)),
    "oracle_signed_targets": Place(stays=AGREES, tests=(
        f"{_T}oracle_signed_targets.py", f"{_T}oracle_signed_lines.py")),
    "oracle_conversations": Place(stays=AGREES, tests=(BOTH,)),
    "oracle_sheets": Place(stays=AGREES, tests=("tests/test_oracle_sheets.py",)),
    "oracle_frontdoor": Place(stays=AGREES, tests=(f"{FRONT}::test_what_moved_is_the_same_bytes",)),
    # -- the web agent ------------------------------------------------------------------------
    "oracle_web": Place(engine="oracle.web:WebApp", tests=(
        ITEM_01, ITEM_02, ITEM_03,
        f"{DOOR}::test_the_whole_machine_is_read_and_nothing_is_written_in_a_project",
        f"{DOOR}::test_a_read_that_fails_says_so_and_the_next_one_runs",
        f"{DOOR}::test_a_visit_is_noted_once_its_token_held_and_a_header_may_bring_it",
        f"{DOOR}::test_the_app_is_served_on_its_name_and_a_renewed_certificate_counts_at_once",
        f"{SAID}::TestWhatMayBeDone", f"{SAID}::TestSending", f"{SAID}::TestAPermission")),
    "oracle_web_actions": Place(engine="oracle.webactions:RemoteActions", tests=(
        ITEM_15, f"{DOOR}::test_the_apps_own_page_is_taken_by_the_origin_its_browser_sends",
        "tests/test_oracle_api_v1.py::TestTheRules",
        "tests/test_oracle_sheet_actions.py::test_the_confirm_is_the_devices_and_good_once",
        "tests/test_oracle_sheet_actions.py::test_a_job_is_its_own_devices",
        "tests/test_talk_wiring.py::TestOverTheRealCommand")),
    "oracle_web_push": Place(engine="oracle.ownalerts:OwnAlerts", tests=(
        ITEM_13, f"{DOOR}::test_a_device_can_always_leave_the_alerts_without_a_certificate_too",
        "tests/test_oracle_alerts.py::test_a_device_turns_its_own_alerts_on_and_off",
        "tests/test_oracle_alerts.py::test_a_subscription_no_push_service_gave_is_refused",
        "tests/test_oracle_own_alerts.py::test_a_book_that_cannot_be_read",
        "oracle-app/src/plugins/settings/alerts.test.tsx")),
    "oracle_speed": Place(stays=AGREES, tests=(
        "tests/test_oracle_speed.py::test_the_weeks_limit_is_the_one_that_stands_in_the_users_file_now",)),
    "oracle_keepalive": Place(stays="It asks two of today's addresses among the app's own.",
                              tests=("tests/test_oracle_keepalive.py::TestOneConnection",)),
    "oracle_api_v1": Place(stays="It holds today's addresses apart from the app's.",
                           tests=("tests/test_oracle_api_v1.py::TestTheRules",)),
    "oracle_composition": Place(stays="It serves both, and leaves one of them out.", tests=(
        f"{_T}oracle_composition.py::test_every_declared_feature_answers",)),
    "oracle_appfiles": Place(stays="It holds the app and today's page to an address each.", tests=(
        f"{_T}oracle_appfiles.py::test_the_old_page_leads_to_the_app_and_is_else_the_same",)),
    "oracle_reads_left": Place(stays="It looks for the warning on the page.", tests=(ITEM_01,)),
    # -- sign-offs --------------------------------------------------------------------------------
    "adr_037_oracle_signing": _held(
        "adr_037_oracle_signing.py::test_a_signature_is_verified_before_it_is_kept",
        "adr_037_oracle_signing.py::test_a_signature_that_cannot_be_kept_is_refused",
        "adr_037_oracle_signing.py::test_a_registration_that_does_not_hold_files_nothing",
        "oracle_signoffs.py::TestTheAnswer::test_a_signature_that_does_not_hold_leaves_it_open",
        "oracle_signoffs.py::TestTheAnswer::test_an_answer_is_given_once",
        "oracle_signoffs.py::TestWhereItCannotBeSigned::test_over_plain_http_itself",
        "oracle_api_v1.py::TestTheRules::test_a_post_from_elsewhere",
        engine="oracle.signing:SigningPage"),
    "adr_037_approve_revoke": _held(
        "adr_037_approve_revoke.py::test_an_approval_that_cannot_be_kept_is_refused",
        "oracle_signoffs.py::TestWhoCanSign::test_only_a_passkey_of_that_name_approves_it",
        ("oracle_signoffs.py::TestWhoCanSign::"
         "test_none_is_made_or_approved_without_a_secure_connection"),
        "oracle_parity_door.py::test_item_15", engine="oracle.signing:SigningPage"),
    "adr_043_signing_card": _held(
        "oracle_signoffs.py::TestTheCards::test_a_request_is_the_first_card_and_opens_its_screen",
        "oracle_signoffs.py::TestTheCards::test_an_answered_one_has_none",
        ("oracle_signoffs.py::TestWhatIsAsked::"
         "test_technical_details_have_what_the_sentences_leave_out"),
        ("oracle_signoffs.py::TestWhereItCannotBeSigned::"
         "test_without_a_secure_connection_a_no_works_and_a_yes_does_not"),
        engine="oracle.signoffs:Signoffs"),
    "adr_044_signature_routes": _held(
        ("oracle_signoffs.py::TestTheOtherWays::"
         "test_each_way_but_the_one_asked_for_in_the_engines_words"),
        "oracle_signoffs.py::TestEachCommand::test_each_way_has_its_title_and_what_is_signed",
        engine="oracle.signoffwords:WayMaker"),
    "idea_084_decline": _held(
        "idea_084_decline.py::test_a_signed_expired_or_declined_request_is_409",
        "idea_084_decline.py::test_a_declined_request_cannot_be_signed_on_the_page",
        "oracle_signoffs.py::TestTheAnswer::test_declined_with_a_note_and_without_one",
        "oracle_signoffs.py::TestTheAnswer::test_a_note_that_is_too_long_is_refused",
        "oracle_parity_door.py::test_item_15", engine="oracle.signing:SigningPage"),
    "adr_040_retired_verdict_request": Place(
        stays="It holds that a card which was taken away stays away; it goes with the page.",
        tests=("tests/test_adr_040_retired_verdict_request.py",)),
    "bug_175_passkey_user_activation": Place(stays=DRAWN, tests=(
        "oracle-app/src/plugins/signing/signing.test.tsx",)),
    # -- landings and what was found on them --------------------------------------------------------
    "adr_040_overturn_page": _held(
        "adr_040_overturn_page.py::test_the_nonce_is_the_devices_and_the_verdicts",
        "adr_040_overturn_page.py::test_a_verdict_superseded_since_the_confirm_is_a_409",
        "oracle_inspections.py::test_the_sheet_and_what_comes_of_a_yes",
        "oracle_inspections.py::test_one_that_was_sent_back_on_another_device_meanwhile",
        "oracle_inspections.py::test_one_that_stands_otherwise_by_now",
        "oracle_inspections.py::test_something_private_in_the_note_gets_no_yes_and_is_nowhere",
        engine="oracle.reviewactions:derive"),
    "adr_040_reviews": _held(
        "oracle_inspections.py::test_who_inspected_it",
        "oracle_inspections.py::test_one_that_is_not_kept_or_cannot_be_read",
        "oracle_inspections.py::test_whatever_else_breaks_is_no_empty_list",
        engine="oracle.inspections:contribution"),
    "adr_043_landing": _held(
        "oracle_inspections.py::test_one_landing",
        "oracle_inspections.py::test_the_findings_stand_in_three_groups",
        "oracle_inspections.py::test_no_fail_is_folded_away",
        "oracle_inspections.py::test_one_that_went_while_it_was_read",
        engine="oracle.inspections:contribution"),
    "adr_043_reviews": _held(
        "oracle_inspections.py::test_the_count_says_how_many_landed_and_how_many_stand_out",
        "oracle_inspections.py::test_why_a_landing_is_worth_a_look",
        "oracle_inspections.py::test_a_landing_goes_by_words",
        "oracle_inspections.py::test_house_rules_that_cannot_be_read_take_only_the_names",
        engine="oracle.inspections:contribution"),
    "adr_043_reviews_page": Place(stays=DRAWN, tests=(
        "oracle-app/src/plugins/reviews/reviews.test.tsx",)),
    # -- the line and what starts --------------------------------------------------------------------
    "adr_027_inc3": _held(
        "oracle_actionroutes.py::test_every_action_of_the_chain_has_a_sheet_in_them",
        "oracle_actionroutes.py::test_a_sheet_names_the_task_and_the_project",
        "oracle_lines.py::test_the_weeks_allowance",
        "oracle_suggestions.py::test_one_row_a_project_with_the_count_opens_the_list",
        "oracle_lines.py::test_one_that_cannot_be_read_keeps_its_place_and_says_why",
        "oracle_sheet_actions.py::TestTheRoutes::test_asked_confirmed_and_done",
        engine="oracle.deedwords:sheet"),
    "adr_027_inc5": _held(
        "adr_027_inc5.py::test_the_view_carries_serves_blind_and_reproduce",
        "oracle_reads_items.py::test_what_it_serves_and_carries",
        engine="oracle.chainview:ChainReader"),
    "adr_027_waits": _held(
        "adr_027_waits.py::test_the_read_carries_unmet_waits_and_offers_no_remove_on_a_waited_entry",
        "oracle_reads.py::test_what_it_waits_on", engine="oracle.chainview:ChainReader"),
    "adr_031_inc4": _held(
        "oracle_reads.py::test_the_windows_are_those_the_chain_counts",
        "oracle_lines.py::test_windows_are_shown_and_closed",
        "oracle_lines.py::test_a_landing_that_is_still_shown",
        engine="oracle.stopkinds:KINDS"),
    "adr_038_inc2": _held(
        "adr_038_inc2.py::test_no_stall_or_landed_offers",
        "oracle_task_asks.py::test_a_report_and_free_documents_lead_into_the_conversation",
        "oracle_tasks.py::test_what_an_agent_reported_is_said_only_where_it_is_plain",
        engine="oracle.chainview:ChainReader"),
    "adr_042_inc3": _held(
        "adr_042_inc3.py::test_the_first_runnable_entry_is_offered",
        "adr_042_inc3.py::test_a_paused_or_running_chain_offers_no_start",
        "oracle_actionroutes.py::test_every_action_is_offered_somewhere_with_plain_words",
        engine="oracle.chainview:first_runnable"),
    "adr_042_inc5": _held(
        "oracle_sessionreads.py::test_the_window_in_a_terminal_is_offered_by_its_key",
        "oracle_tasks.py::test_what_more_can_be_done_and_which_feature_adds_it",
        "oracle_actionroutes.py::test_every_action_says_what_happened_and_not_its_buttons_words",
        engine="oracle.stepwords:STEPS[attach]"),
    "adr_043_inc5": _held(
        "adr_043_inc5.py::test_what_is_not_offered_is_refused_with_why",
        "oracle_suggestions.py::test_one_row_a_project_with_the_count_opens_the_list",
        "oracle_suggestions.py::test_what_can_be_done_with_one_in_its_order",
        "oracle_lines.py::test_what_is_only_suggested_is_no_call_and_has_its_row",
        "oracle_lines.py::test_a_suggestion_is_not_what_is_started",
        engine="oracle.chainview:derive"),
    "adr_043_inc6": _held(
        "oracle_task_asks.py::test_where_somebody_waits_the_way_is_right_below_and_nowhere_else",
        "oracle_task_asks.py::test_no_card_calls_for_a_task_whose_screen_calls_for_nobody",
        "oracle_task_asks.py::test_what_stops_it_with_no_way_known_is_written_about",
        "oracle_leftovers.py::test_ids_and_branches_stand_in_the_technical_details_alone",
        "oracle_actionroutes.py::test_a_sheet_names_the_task_and_the_project",
        engine="oracle.taskwords:FIRST"),
    "adr_046_ledger": _held(
        "adr_046_ledger.py::test_one_lands_and_the_others_go_on",
        "oracle_lines.py::test_each_is_judged_on_its_own_and_they_stand_together",
        "oracle_lines.py::test_they_are_counted",
        "oracle_lines.py::test_with_tasks_cut_off_beside_them_it_is_still_short",
        "oracle_tasks.py::test_with_other_tasks_under_way_only_this_one_stands_still",
        engine="oracle.stopkinds:KINDS"),
    "adr_046_page": _held(
        "adr_046_page.py", "oracle_lines.py::test_a_loop",
        "oracle_lines.py::test_circles_beside_which_the_project_goes_on_fold",
        "adr_046_states.py::test_what_the_page_and_the_app_say_is_so",
        engine="oracle.deedwords:sheet"),
    "adr_046_states": Place(stays=AGREES, tests=(
        "tests/test_adr_046_states.py::test_what_the_page_and_the_app_say_is_so",)),
    "queue_loops": _held(
        "queue_loops.py", "oracle_lines.py::test_a_loop",
        "oracle_lines.py::test_the_one_that_holds_the_project_stands_by_itself",
        "oracle_actionroutes.py::test_in_a_circle_the_wait_that_closes_it_is_dropped",
        engine="oracle.chainview:ChainReader"),
    "mac_settings_wiring": _held(
        "oracle_lines.py::test_a_loosened_setting_is_one_card_for_the_mac",
        engine="oracle.chainview:LIMIT_HELD"),
    # -- the documents, the steps and the conversations of a task --------------------------------------
    "adr_014_docs_lock_host": _held(
        "adr_014_docs_lock_host.py",
        "oracle_tasks.py::test_what_it_has_of_the_documents_what_is_owed_and_its_program_are_technical",
        engine="oracle.sessionreads:Facts.holds"),
    "adr_021_steps": _held(
        "oracle_tasks.py::test_what_it_has_of_the_documents_what_is_owed_and_its_program_are_technical",
        engine="oracle.sessionreads:Facts.owes"),
    "adr_027_inc2b": _held(
        "adr_027_inc2b.py", "oracle_tasks.py::test_the_most_pressing_cause_is_the_card",
        engine="oracle.signals:classify"),
    "idea_035_windows": _held(
        "idea_035_windows.py", "oracle_leftovers.py", engine="oracle.signals:classify"),
    "oracle_close_without_record": _held(
        "oracle_close_without_record.py",
        "oracle_leftovers.py::test_each_reason_of_the_engine_has_its_words",
        engine="oracle.leftovers:STAYS"),
    "oracle_rerun_session_values": _held(
        "oracle_rerun_session_values.py", "oracle_sheet_actions.py", engine="oracle.actions:step_for"),
    "oracle_webservice": Place(
        stays="It asks the page for the words of its warning, which frontdoor.INSECURE has.",
        tests=("tests/test_oracle_webservice.py", ITEM_01)),
    "bug_092_repro": _held("oracle_leftovers.py", "oracle_lines.py::test_they_are_counted",
                           engine="oracle.signals:classify"),
    "bug_094_repro": _held("oracle_parity_door.py::test_an_agent_that_waits_for_its_helper_is_at_work",
                           engine="oracle.signals:turn_state"),
    "bug_176_repro": _held(
        "oracle_parity_door.py::test_a_question_of_its_own_program_is_a_question",
        ("oracle_parity_door.py::"
         "test_a_conversation_opened_twice_asks_for_no_permission_of_days_ago"),
        engine="oracle.signals:classify"),
    "bug_201_status": _held(
        "bug_201_status.py::test_the_document_carries_the_job_by_project_and_session",
        "oracle_reads.py::test_every_reason_the_chain_has_is_said_in_the_apps_own_words",
        "oracle_lines.py::test_the_tries_that_are_spent", "oracle_lines.py::test_a_lost_window",
        engine="oracle.chain:LOST_WORDS"),
    "bug_210_repro": _held(
        "oracle_tasks.py::test_no_first_line_denies_what_goes_on",
        "oracle_task_asks.py::test_what_stops_a_task_at_work_can_be_answered_and_need_not",
        engine="oracle.taskwords:FIRST"),
    "bug_236_dialog": Place(
        stays="Its card is asked of today's page in two places; the dialog and the answer are the "
              "engine's own.",
        tests=("tests/test_bug_236_dialog.py",
               f"{_T}oracle_questions.py::test_what_cannot_be_read_is_never_silence")),
    "bug_236_237_reaching_the_user": _held(
        "oracle_questions.py::test_a_tasks_screen_has_the_way_to_its_question",
        ("oracle_questions.py::"
         "test_of_several_filed_together_one_card_stands_for_the_first_still_open"),
        "oracle_parity_door.py::test_item_13",
        "oracle_alerts.py::test_doctor_says_how_each_stands_and_warns_where_nobody_is_reached",
        engine="cli.alerts_wiring:unheard"),
}

#: What this file has written of each group.
TABLE: dict[str, dict[str, Place]] = {
    "path": {**_BESIDE, **_ASKS}, "call": _ASKS, "address": _ADDRESSES, "event": _WRITTEN,
    "tests": {f"{_T}{name}.py": place for name, place in _READERS.items()},
}
