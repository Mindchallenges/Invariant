"""Where the app has what today's page does: its screens, what a session waits for, what is said of it, and what a detail is made of (ADR-045 I27).

Each group is held to what ``oracle_parity.collected`` finds, by name.
"""

from __future__ import annotations

from oracle_parity import Place, each

_TASKS = "tests/test_oracle_tasks.py"
_LEFT = "tests/test_oracle_leftovers.py"
_ITEMS = "tests/test_oracle_parity_tasks.py"
_FOUND = "tests/test_oracle_parity_found.py"
_APP = "oracle-app/src/plugins"
_SESSIONS = f"{_APP}/sessions/sessions.test.tsx"
_BEHIND = f"{_APP}/sessions/leftovers.test.tsx"
#: The way to a screen, gone from the one before it through the app's own frame and router: what no
#: test of one screen, and none of the engine's, can see (DEC_ADR_045_I27C).
_WAYS = "oracle-app/src/app/ways.test.tsx"

_CARD = f"{_TASKS}::test_each_recorded_task_gives_its_one_card"
_SCREEN = f"{_TASKS}::test_each_recorded_task_gives_its_screen_and_its_step"
_RUN = f"{_ITEMS}::test_item_04"
_WAY = f"{_ITEMS}::test_item_05_a_task_of_each_kind_is_reached_from_the_first_screen"
_WHOLE = f"{_ITEMS}::test_item_05_a_task_whole"
_MACS_OWN = f"{_TASKS}::test_what_is_the_macs_own_is_the_hosts_card"
_LOCK = (f"{_TASKS}::"
         "test_what_it_has_of_the_documents_what_is_owed_and_its_program_are_technical")
_FILED = "tests/test_oracle_questions.py::test_the_card_says_who_asks_what_and_what_stands_still"
_ANSWERED = ("tests/test_oracle_conversation_says.py::"
             "test_an_answered_question_whose_dialog_stands_is_not_asked_again")
_GONE = "tests/test_oracle_lines.py::TestWhatAStopIs::test_one_recorded_state_a_row"
_REASONS = ("tests/test_oracle_reads.py::"
            "test_every_reason_the_chain_has_is_said_in_the_apps_own_words")

_STAYED = f"{_ITEMS}::test_item_05_so_is_each_whose_conversation_is_not_open"
_ITS_STEP = f"{_ITEMS}::test_item_05_what_can_be_done_with_it_is_its_own_screens_step"

SCREENS: dict[str, Place] = {
    "overview": Place(
        route="GET /lines", screen="", component="plugins/queues/ui/QueuesScreen.tsx",
        tests=(f"{_APP}/queues/queues.test.tsx::says that nothing is asked, and draws a line for each project",
               f"{_TASKS}::test_a_stop_with_a_conversation_opens_the_task_and_any_other_its_sheet")),
    "chain": Place(
        route="GET /line", screen="project", component="plugins/queues/ui/ProjectScreen.tsx",
        tests=(f"{_APP}/queues/queues.test.tsx::says whose it is, how it stands and whether anything is asked",
               f"{_WAYS}::a project, from its name over its line")),
    "detail": Place(
        route="GET /task", screen="task", component="plugins/sessions/ui/TaskScreen.tsx",
        tests=(f"{_SESSIONS}::is said in the board's order", _SCREEN, _WHOLE,
               f"{_WAYS}::a task, from its card", f"{_WAYS}::a task, from its stop on the line")),
    "conversation": Place(
        route="GET /conversation", screen="conversation",
        component="plugins/sessions/ui/ConversationScreen.tsx",
        tests=(f"{_APP}/sessions/conversation.test.tsx::says whose it is and who waits for whom, and opens where it ends",
               "tests/test_oracle_conversations.py::test_it_is_what_was_said_with_whose_it_is",
               f"{_WAYS}::a conversation, from its task", f"{_WAYS}::a conversation, from a stop's sheet")),
    "leftovers": Place(
        route="GET /leftovers", screen="leftovers",
        component="plugins/sessions/ui/LeftoversScreen.tsx",
        tests=(f"{_BEHIND}::has the board's order: the way back, the first line, the conversations, the folders, how they go",
               f"{_ITEMS}::test_item_12", f"{_WAYS}::the leftovers, from their count")),
    "reviews": Place(
        route="GET /inspections", screen="inspections",
        component="plugins/reviews/ui/InspectionsScreen.tsx",
        tests=(f"{_APP}/reviews/reviews.test.tsx::begins with the way back, its name and whether anything is asked",
               f"{_WAYS}::the inspections, from their count")),
    "landing": Place(
        route="GET /landing", screen="landing", component="plugins/reviews/ui/LandingScreen.tsx",
        tests=(f"{_APP}/reviews/reviews.test.tsx::begins with the way back, whose it is and when it landed, and that nothing is asked",
               f"{_WAYS}::a landing, from its card under the inspections")),
    "rules": Place(
        route="GET /devices", screen="devices", component="plugins/settings/ui/DevicesScreen.tsx",
        tests=(f"{_APP}/settings/devices.test.tsx::are listed with this one first, then the alerts, the permissions and who can sign",
               f"{_WAYS}::the trusted devices, from their row in the settings")),
    "settings": Place(
        route="GET /settings", screen="settings", component="plugins/settings/ui/SettingsScreen.tsx",
        tests=(f"{_ITEMS}::test_item_04_a_loosened_setting_opens_at_its_place",
               f"{_WAYS}::the settings, from their tab")),
    "signature": Place(
        route="GET /signing/request", screen="signoff",
        component="plugins/signing/ui/SignoffScreen.tsx",
        tests=(f"{_ITEMS}::test_item_04_a_sign_off", f"{_WAYS}::a sign-off, from its card")),
}

#: What a session waits for: its card, with the way to give it.
ASKS: dict[str, Place] = {
    **each("waiting/permission waiting/question waiting/input stuck/reported docs_granted/",
           engine="oracle.taskwords:CAUSES[{}]", tests=(_CARD, _SCREEN, _RUN)),
    "waiting/": Place(
        engine="oracle.taskwords:CAUSES[waiting/]",
        tests=(f"{_TASKS}::test_a_wait_of_which_nobody_knows_more_is_still_said",)),
    "waiting/answered": Place(
        engine="oracle.taskwords:CAUSES[waiting/answered]",
        tests=(_ANSWERED, _WAY)),
    "waiting/filed": Place(route="GET /questions/<id>", screen="question",
                           engine="oracle.questions:contribution",
                           tests=(_FILED, f"{_ITEMS}::test_item_04_a_question_and_one_put_off",
                                  f"{_WAYS}::a question, from its card")),
    "stuck/window": Place(engine="oracle.linecards:_lost_card", tests=(_RUN, _CARD, _REASONS)),
}

FACTS: dict[str, Place] = {
    "waiting/permission": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN, _WAY),
                                says="The agent waits for your answer in its conversation"),
    "waiting/question": Place(engine="oracle.taskwords:ANSWERS[question]", tests=(_SCREEN, _WAY),
                              says="It asks you something in its conversation."),
    "waiting/input": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN, _WAY),
                           says="The agent waits for an answer that can only be given on the Mac."),
    "waiting/answered": Place(engine="oracle.slots:ANSWERED_THERE", tests=(_ANSWERED, _WAY)),
    "waiting/filed": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN, _WAY),
                           says="The agent has asked you a question."),
    "finished/reviewed": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN, _CARD),
                               says="It is finished and can land."),
    "finished/ready": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN, _CARD),
                            says="It is finished and can be inspected."),
    "error/tests": Place(engine="oracle.taskwords:failures", tests=(_SCREEN, _CARD),
                         says="The last test run had "),
    "gate_blocked/": Place(engine="oracle.taskwords:GOING[gate_blocked/]", tests=(_SCREEN, _CARD)),
    "error/degraded": Place(
        engine="oracle.taskwords:GOING[error/degraded]", tests=(_SCREEN, _CARD, _WAY)),
    "error/scan": Place(engine="oracle.hostcards:_PROJECT", tests=(
        _MACS_OWN, f"{_ITEMS}::test_item_04_the_macs_own_and_what_cannot_be_read")),
    "error/record": Place(engine="oracle.hostcards:_UNREAD[record]", tests=(
        _MACS_OWN, f"{_ITEMS}::test_item_04_the_macs_own_and_what_cannot_be_read")),
    "stuck/": Place(engine="oracle.taskwords:GOING[stuck/]", tests=(_SCREEN, _CARD, _WAY)),
    "stuck/background": Place(engine="oracle.taskwords:CAUSES[stuck/]", tests=(
        _SCREEN, _CARD, _WAY, ("tests/test_oracle_four_answers.py::"
              "test_the_four_call_together_and_none_denies_what_another_says"))),
    "stuck/reported": Place(engine="oracle.taskwords:reported", tests=(_SCREEN, _CARD)),
    "stuck/window": Place(engine="oracle.lostwords:LOST_WORDS", tests=(
        f"{_TASKS}::test_a_conversation_the_line_opens_again_asks_for_nothing", _WAY)),
    **each("stalled/ stalled/limit stalled/error", engine="oracle.taskwords:GOING[{}]",
           tests=(_SCREEN, _CARD)),
    "stranded/": Place(engine="oracle.taskwords:GOING[stranded/]", tests=(_SCREEN, _CARD, _WAY)),
    "your_turn/": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN,),
                        says="The agent has ended its turn and goes on when you write to it."),
    "docs_granted/": Place(engine="oracle.taskwords:CAUSES[docs_granted/]", tests=(_SCREEN, _CARD)),
    "docs_queued/": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN,),
                          says="It waits for documents another task holds."),
    "inherited_env/": Place(
        engine="oracle.taskwords:GOING[inherited_env/]", tests=(
            f"{_TASKS}::test_terminal_that_has_to_be_started_anew_is_said_and_asks_for_nothing",
            f"{_LEFT}::test_a_conversation_says_so_while_it_is_open")),
    # On no line, or landed, and nothing of it calls: on the screen Leftovers (ruling 47).
    "parked/": Place(
        route="GET /leftovers", screen="leftovers", engine="oracle.leftovers:_closed",
        says="Its conversation was closed {ago} ago.", tests=(
            _WAY, _STAYED, _ITS_STEP, f"{_LEFT}::test_when_it_was_closed_how_much_is_done_and_its_button")),
    "host_gone/": Place(
        route="GET /leftovers", screen="leftovers", engine="oracle.leftovers:_closed",
        says="Its conversation ended without a word.", tests=(
            _WAY, _STAYED, _ITS_STEP, f"{_LEFT}::test_one_that_ended_without_a_word")),
    "teardown_pending/": Place(
        route="GET /leftovers", screen="leftovers", engine="oracle.leftovers:_landed",
        says="Its folder and branch are still on the Mac.", tests=(
            _WAY, _STAYED, _ITS_STEP, f"{_LEFT}::test_when_what_is_left_and_its_button")),
}

TECHNICAL: dict[str, Place] = {
    "session": Place(engine="oracle.taskscreen:_technical", says="State", tests=(_WHOLE,)),
    "lane": Place(engine="oracle.taskscreen:_technical", says="Route", tests=(_WHOLE,)),
    **each("candidate host_conflict host_no_pid", engine="oracle.taskwords:program", tests=(_LOCK,)),
    **each("docs_held docs_queue docs_stale", engine="oracle.taskwords:held", tests=(_LOCK,)),
    "docs_waiting": Place(engine="oracle.taskwords:queued", tests=(_LOCK,)),
    "step_owed": Place(engine="oracle.taskwords:owed", tests=(_LOCK,)),
    "host": Place(engine="oracle.taskscreen:_technical", says="Conversation’s own id", tests=(
        f"{_TASKS}::test_which_conversations_it_had_when_it_was_active_and_why_it_cannot_be_read",)),
    "error": Place(engine="oracle.linescreens:_technical", says="Cannot be read", tests=(
        "tests/test_oracle_lines.py::test_what_cannot_be_read_of_it_and_of_its_tasks",
        f"{_TASKS}::test_which_conversations_it_had_when_it_was_active_and_why_it_cannot_be_read")),
    **each("reported/blocked reported/needs-user reported/stuck", engine="oracle.taskscreen:_technical",
           says="What it reported", tests=(f"{_FOUND}::test_with_which_word_an_agent_reported",)),
    **{f"signing_{name}": Place(
        engine="oracle.signoffs:Signoffs", says=says,
        tests=(("tests/test_oracle_signoffs.py::"
               "test_technical_details_have_what_the_sentences_leave_out"),))
       for name, says in (("command", "Command"), ("request", "Request"), ("project", "Project"))},
}

_WAITS = "plugins/queues/ui/Waits.tsx"
_SAID = "plugins/sessions/ui/Said.tsx"
_STANDS = "plugins/sessions/ui/Stands.tsx"

PARTS: dict[str, Place] = {
    # -- a card, and the row of one that calls for nobody
    "card.age": Place(component=_WAITS, tests=(
        f"{_APP}/queues/queues.test.tsx::says since when a card waits, as the stops do",
        f"{_TASKS}::test_the_most_pressing_cause_is_the_card")),
    "card.answer": Place(engine="oracle.taskcards:_opens",
                         tests=(f"{_TASKS}::test_where_a_card_leads", _RUN, f"{_WAYS}::a task, from its card")),
    "card.button": Place(engine="oracle.taskcards:_card", tests=(
        _RUN, *(f"{_WAYS}::{one}, from its card" for one in ("a task", "a question", "a sign-off")))),
    "card.chips": Place(engine="oracle.taskwords:CAUSES", tests=(_CARD,)),
    # A card says what is asked. What was said last is on the screen it opens.
    "card.excerpt": Place(screen="task", component=_STANDS, tests=(
        f"{_TASKS}::test_its_last_words_and_where_its_conversation_is",
        f"{_SESSIONS}::is said in the board's order")),
    "card.line": Place(engine="oracle.stopkinds:KINDS", tests=(_GONE,)),
    "card.links": Place(engine="oracle.questions:contribution", tests=(
        _FILED, ("tests/test_oracle_questions.py::"
                "test_of_several_filed_together_one_card_stands_for_the_first_still_open"))),
    "card.note": Place(engine="oracle.taskwords:Cause.says",
                       tests=(_CARD, f"{_TASKS}::test_a_conversation_without_a_task_has_its_card_here_and_opens_its_own_screen")),
    "card.project": Place(component=_WAITS, tests=(
        f"{_TASKS}::test_each_project_keeps_its_own_colour",
        f"{_APP}/queues/queues.test.tsx::stand in the engine's order, each with its button or where to act")),
    "card.reply": Place(engine="oracle.taskwords:ANSWERS[report]", tests=(
        ("tests/test_oracle_task_asks.py::"
        "test_a_report_and_free_documents_lead_into_the_conversation"), _RUN)),
    "card.tap": Place(engine="oracle.taskcards:_opens",
                      tests=(f"{_TASKS}::test_where_a_card_leads",)),
    "card.title": Place(engine="oracle.taskcards:_card", tests=(_CARD,)),
    # -- a task whole
    "detail.attach": Place(engine="oracle.taskscreen:_terminal", tests=(
        f"{_TASKS}::test_what_more_can_be_done_and_which_feature_adds_it", _WHOLE)),
    "detail.chips": Place(engine="oracle.taskwords:FIRST", tests=(_SCREEN,)),
    "detail.conversation": Place(component=_SAID, tests=(
        f"{_SESSIONS}::opens its conversation",
        f"{_TASKS}::test_its_last_words_and_where_its_conversation_is")),
    "detail.going_on": Place(engine="oracle.taskscreen:_going", tests=(_SCREEN,)),
    "detail.kicker": Place(engine="oracle.taskscreen:_on_route", tests=(
        f"{_TASKS}::test_a_route_has_one_name_on_the_whole_screen", _WHOLE)),
    "detail.last": Place(component=_STANDS, tests=(
        f"{_TASKS}::test_its_last_words_and_where_its_conversation_is", _WHOLE,
        f"{_SESSIONS}::is said in the board's order")),
    "detail.lead": Place(engine="oracle.taskwords:first", tests=(_SCREEN,)),
    "detail.recent": Place(engine="oracle.taskscreen:_recent", tests=(
        f"{_TASKS}::test_what_happened_lately_and_the_result_that_can_be_found_again",)),
    "detail.step": Place(engine="oracle.taskscreen:due_step", tests=(
        f"{_TASKS}::test_the_step_that_is_due_is_asked_about_run_and_told", _WHOLE)),
    "detail.technical": Place(engine="oracle.taskscreen:_technical", tests=(_WHOLE, _LOCK)),
    "detail.title": Place(component="plugins/sessions/ui/TaskScreen.tsx", tests=(
        _SCREEN, f"{_SESSIONS}::is said in the board's order")),
    # -- what is left over
    "leftovers.empty": Place(engine="oracle.leftovers:_first", says=" Nothing is left over",
                             tests=(f"{_LEFT}::test_nothing_is_left",)),
    "leftovers.intro": Place(engine="oracle.leftovers:LEFT",
                             tests=(f"{_LEFT}::test_something_is_left",)),
    "leftovers.line": Place(engine="oracle.leftovers:count", tests=(
        f"{_LEFT}::test_it_says_how_many_and_opens_the_screen", f"{_ITEMS}::test_item_12")),
    "leftovers.sections": Place(component="plugins/sessions/ui/LeftoversScreen.tsx", tests=(
        f"{_BEHIND}::has the board's order: the way back, the first line, the conversations, the folders, how they go",
        f"{_LEFT}::test_three_and_then_how_many_more")),
    "leftovers.technical": Place(engine="oracle.leftovers:_technical", tests=(
        f"{_LEFT}::test_ids_and_branches_stand_in_the_technical_details_alone",)),
    "leftovers.title": Place(screen="leftovers", tests=(
        f"{_BEHIND}::is a screen of this feature, with no tab of its own",)),
}

_THEIR_LISTS = (f"{_BEHIND}::stands above the conversations: those whose conversation is closed, then those "
                "that have landed")
_LONG = f"{_LEFT}::test_how_long_is_said_as_a_line_says_it"

#: What the screen of what is left over says, word by word.
LEFTOVER: dict[str, Place] = {
    "title": Place(component="plugins/sessions/ui/words.ts", says="Leftovers", tests=(
        f"{_BEHIND}::has the board's order: the way back, the first line, the conversations, the folders, how they go",)),
    "intro": Place(engine="oracle.leftovers:LEFT", tests=(f"{_LEFT}::test_something_is_left",)),
    "empty": Place(engine="oracle.leftovers:_first", says=" Nothing is left over", tests=(
        f"{_LEFT}::test_nothing_is_left",)),
    "hosts": Place(component="plugins/sessions/ui/words.ts", says="Conversations without a task, ",
                   tests=(_THEIR_LISTS,)),
    "folders": Place(component="plugins/sessions/ui/words.ts", says="Left-over folders, ", tests=(_THEIR_LISTS,)),
    "more": Place(engine="oracle.leftovers:_more", tests=(f"{_LEFT}::test_three_and_then_how_many_more",)),
    **each("card_hosts card_hosts_one card_folders card_folders_one", engine="oracle.leftovers:count", tests=(
        f"{_LEFT}::test_it_says_how_many_and_opens_the_screen",
        f"{_LEFT}::test_the_first_screen_asks_nothing_of_git")),
    **each("host_title host_title_now", engine="oracle.leftovers:_open", tests=(
        f"{_LEFT}::test_open_quiet_and_all_is_known_of_it", _LONG,
        f"{_LEFT}::test_open_and_nobody_knows_since_when_it_is_quiet")),
    "alive": Place(engine="oracle.leftovers:_open", says="Still open on the Mac", tests=(
        f"{_LEFT}::test_open_quiet_and_all_is_known_of_it",)),
    "gone": Place(engine="oracle.leftovers:STAYS", says="It has closed already.", tests=(
        f"{_LEFT}::test_closed_already",)),
    "unknown": Place(engine="oracle.leftovers:STAYS", says="It cannot be told whether it is still open.", tests=(
        f"{_LEFT}::test_nobody_can_tell_whether_it_is_open",)),
    "conflict": Place(engine="oracle.leftovers:_technical", says="programs: ", tests=(
        f"{_FOUND}::test_the_two_programs_that_claim_it_are_technical",)),
    "unmanaged": Place(engine="oracle.leftovers:_open", says=" It never had a task.", tests=(
        f"{_FOUND}::test_one_that_never_had_a_task",)),
    "active": Place(engine="oracle.leftovers:STAYS", says="In use on the Mac, or it was a moment ago", tests=(
        f"{_LEFT}::test_in_use_or_used_within_the_last_hour",)),
    "no_close": Place(engine="oracle.leftovers:STAYS", says="{open} It cannot be closed from here: {why}.", tests=(
        f"{_LEFT}::test_it_is_said_with_what_is_to_be_done",)),
    "inherited": Place(engine="oracle.taskwords:START_ANEW", tests=(
        f"{_LEFT}::test_a_conversation_says_so_while_it_is_open",)),
    **each("folder_title folder_line", engine="oracle.leftovers:_folder", says="No task uses it.", tests=(
        f"{_LEFT}::test_whether_everything_in_it_has_landed",)),
    **each("tech_window tech_folder", engine="oracle.leftovers:_technical", tests=(
        f"{_LEFT}::test_ids_and_branches_stand_in_the_technical_details_alone",)),
    "tech_folder_detached": Place(engine="oracle.leftovers:_technical", says="on no branch", tests=(
        f"{_FOUND}::test_a_folder_on_no_branch",)),
}

#: The entries of this file, by group and name.
TABLE: dict[str, dict[str, Place]] = {
    "screen": SCREENS, "ask": ASKS, "fact": FACTS,
    "lost": each("again beside no_conversation no_hand paused spent succeeded unknown unstarted",
                 engine="oracle.lostwords:LOST_WORDS[{}]", tests=(_REASONS, _GONE)),
    "technical": TECHNICAL, "part of a task": PARTS, "leftover": LEFTOVER,
}
