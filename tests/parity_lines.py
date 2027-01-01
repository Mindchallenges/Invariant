"""Where the app has what today's page does: its steps, the chain's actions, how a chain stands, its cards, and what a chain and an
action are made of (ADR-045 I27).

Each group is held to what ``oracle_parity.collected`` finds, by name.
"""

from __future__ import annotations

from oracle_parity import Place, each

_LINES = "tests/test_oracle_lines.py"
_ITEMS = "tests/test_oracle_parity_lines.py"
_ROUTES = "tests/test_oracle_actionroutes.py"
_SHEETS = "tests/test_oracle_sheets.py"
_TASKS = "tests/test_oracle_tasks.py"
_SLOTS = "tests/test_oracle_slots.py"
_BUDGET = "tests/test_oracle_budget.py"
_APP = "oracle-app/src/plugins"
_FOUND = "tests/test_oracle_parity_found.py"
_STARTS = (f"{_FOUND}::test_of_a_task_whose_conversation_is_gone", f"{_FOUND}::test_and_of_its_stop",
           f"{_FOUND}::test_where_no_try_comes_any_more")
_OPENS = f"{_FOUND}::test_one_whose_conversation_opens_and_one_that_is_open_and_has_not_begun"
_TOOK = (f"{_FOUND}::test_a_step_that_ran", f"{_FOUND}::test_one_that_failed")
_QUEUES = f"{_APP}/queues/queues.test.tsx"
_ACTION = "oracle-app/src/ui/parts/parts.test.tsx"
_WAYS = "oracle-app/src/app/ways.test.tsx"

_STEP_RUNS = f"{_ITEMS}::test_item_06_it_is_confirmed_and_runs_as_its_sheet_says"
_STEP_MOVED = f"{_ITEMS}::test_item_06_once_the_state_moved_nothing_runs_and_it_says_so"
_STEP_FAILED = f"{_ITEMS}::test_item_06_why_it_failed_is_said_with_the_whole_output"
_STEP_AGAIN = f"{_ITEMS}::test_item_06_what_became_of_it_is_found_after_the_page_was_loaded_again"
_OFFERED = f"{_ITEMS}::test_item_08_what_the_chain_offers_is_offered_in_the_app"
_STANDS = f"{_ITEMS}::test_a_line_says_how_it_stands_and_whether_anything_is_asked"
_SHEET = f"{_ACTION}::says what it would do, does it, and says how it went"
_ASKED_WHERE = (f"{_ACTION}::says where it is done, that nothing happens by itself, and can be gone "
                "back from")
_PUT_THERE = f"{_LINES}::test_what_a_waiting_task_was_put_on_the_line_with"
_CONFIRMED = f"{_ROUTES}::test_one_that_may_run"
_IS_A_ROW = f"{_LINES}::test_one_recorded_state_a_row"
_MACS_OWN = f"{_TASKS}::test_what_is_the_macs_own_is_the_hosts_card"



def _gone(why: str) -> Place:
    """One of the small things the user let go with the page."""
    return Place(gone=why, decided="ruling 48")


STEPS: dict[str, Place] = each(
    "tests gates context review merge teardown reap resume resume_force adopt doctor close attach "
    "overturn", route="GET /confirm", engine="oracle.stepwords:STEPS[{}]",
    # The step stands on its task's own screen, so somebody has to come there first.
    tests=(_STEP_RUNS, _STEP_MOVED, _STEP_FAILED, _STEP_AGAIN, f"{_WAYS}::a task, from its card"))

ACTIONS: dict[str, Place] = {
    **each("remove dismiss accept add_item start start_item pause resume renew greenlight",
           route="GET /confirm", engine="oracle.deedwords:SHEETS[{}]", tests=(
               _OFFERED, f"{_ROUTES}::test_every_action_of_the_chain_has_a_sheet_in_them")),
    # Of a task that waits, both are there: "chain.up" and "chain.down" below.
    **{move: _gone("A suggestion is accepted first, and then moved as any task that waits; nor is a "
                   "held task moved past one.") for move in ("move_up", "move_down")},
}

HOLDS: dict[str, Place] = {
    **each("not_running stopped paused loop_held window_held held held/over held/unknown "
           "limit_held/hours limit_held/daily_cap limit_held/machine_cap limit_held/unallowed limit_held/space held/unchecked "
           "starting_soon", engine="oracle.linehalts:HALTS", tests=(
               _STANDS, f"{_LINES}::test_the_worst_of_its_stops")),
    **each("running starting reopening stuck hand_held limit_held unread idle waiting not_yet "
           "starting_next batch_ending unread/unchecked", engine="oracle.lines:line", tests=(
               _STANDS, ("tests/test_adr_046_states.py::"
                         "test_what_the_page_and_the_app_say_is_so"))),
}

CARDS: dict[str, Place] = {
    "fold": Place(engine="oracle.slots:arranged", component="plugins/queues/ui/Fold.tsx", tests=(
        f"{_SLOTS}::test_alike_ones_fold_past_three_each_kind_by_itself",
        f"{_QUEUES}::open their fold in place, and keep it open when they are read again")),
    "loop": Place(engine="oracle.stopsheet:_ending", component="plugins/queues/ui/StopSheet.tsx", tests=(
        f"{_ITEMS}::test_item_08_the_wait_that_ends_a_circle_is_dropped_and_it_is_gone",
        f"{_LINES}::test_a_circle_names_the_one_that_ends_it")),
    "oracle|build": Place(engine="oracle.hostcards:HostCards", tests=(_MACS_OWN,)),
    "oracle|alerts": Place(engine="oracle.hostcards:HostCards", tests=(
        f"{_TASKS}::test_alerts_that_were_lost_and_reach_no_device",
        f"{_FOUND}::test_on_which_device_since_when_and_that_it_is_done_there")),
    **{f"oracle.{name}": Place(engine=f"oracle.hostcards:{of}", tests=(_MACS_OWN,)) for name, of in (
        ("kicker", "OLDER"), ("title", "OLDER"), ("restarting", "BY_ITSELF"), ("changed", "BY_ITSELF"),
        ("restarts_note", "BY_ITSELF"), ("restart", "ANEW"), ("rules", "ANEW"), ("restart_note", "ANEW"),
        ("by_hand", "ANEW"))},
    **{f"oracle.{name}": Place(engine="oracle.linescreens:_technical", says=says, tests=(
        f"{_FOUND}::test_what_it_runs_what_is_installed_and_what_it_does_not_know",)) for name, says in (
        ("started", "Oracle was started from"), ("lacks", "Rules it does not know"))},
    "oracle.error": Place(engine="oracle.linescreens:_technical", says="Cannot be read", tests=(
        f"{_FOUND}::test_a_project_it_cannot_read_says_so_on_its_line_and_why",)),
    # Each project it cannot read says so on its own line.
    **{f"oracle.{name}": Place(engine="oracle.lines:_UNREAD[scan]", tests=(
        f"{_FOUND}::test_a_project_it_cannot_read_says_so_on_its_line_and_why",))
       for name in ("unread_one", "unread", "note")},
    # Nothing is asked by it: the user paused it. Its line and its screen say so, with Resume there.
    "paused": Place(engine="oracle.linehalts:HALTS", screen="project",
                    says="No calls for you here. Nothing starts until you resume it.",
                    tests=(_STANDS, _OFFERED)),
    "proposal": Place(engine="oracle.linescreens:suggestions", screen="suggestions", tests=(
        "tests/test_oracle_suggestions.py::test_one_row_a_project_with_the_count_opens_the_list", _OFFERED)),
    "signing": Place(engine="oracle.signoffs:Signoffs", screen="signoff", tests=(
        f"{_WAYS}::a sign-off, from its card",
        "tests/test_oracle_signoffs.py::test_a_request_is_the_first_card_and_opens_its_screen",
        f"{_APP}/signing/signing.test.tsx::stands in the board's order, with nothing to open before what follows is read")),
    "start": _gone("The card of a conversation that is being opened: the sheet it is opened on says it."),
    "usage": Place(engine="oracle.linecards:cards", tests=(
        f"{_LINES}::test_the_weeks_allowance", _OFFERED)),
}

_LINE_UI, _STOPS_UI = "plugins/queues/ui/Line.tsx", "plugins/queues/ui/StopSheet.tsx"
_PROJECT_UI, _WAITS_UI = "plugins/queues/ui/ProjectScreen.tsx", "plugins/queues/ui/Waits.tsx"

#: One project's screen.
_CHAIN: dict[str, Place] = {
    "title": Place(route="GET /line", component=_PROJECT_UI, tests=(
        f"{_QUEUES}::says whose it is, how it stands and whether anything is asked",)),
    "kicker": Place(component=_PROJECT_UI, tests=(
        f"{_QUEUES}::says whose it is, how it stands and whether anything is asked",)),
    "chips": Place(engine="oracle.lines:line", tests=(_STANDS,)),
    "lead": Place(engine="oracle.linescreens:project", tests=(
        _STANDS, f"{_LINES}::test_whether_anything_is_asked")),
    "controls": Place(engine="oracle.linescreens:project", tests=(
        _OFFERED, f"{_LINES}::test_its_cards_and_its_pause")),
    "proposed": Place(engine="oracle.stopkinds:KINDS", says="a suggestion: your yes starts it",
                      tests=(_IS_A_ROW, _OFFERED)),
    "mode": Place(engine="oracle.reads:Task.offered", tests=(
        "tests/test_oracle_reads.py::test_what_is_only_offered", _IS_A_ROW)),
    "put_off": Place(engine="oracle.linescreens:suggestions", screen="suggestions", says="Stays here until you look for it.", tests=(
        "tests/test_oracle_suggestions.py::test_the_list_the_longest_wait_first_and_those_put_off_by_themselves",)),
    "source": Place(engine="oracle.stopsheet:made_by", says="Suggested by", tests=(
        f"{_LINES}::test_who_suggested_one",)),
    "queue": Place(engine="oracle.lines:line", component="plugins/queues/ui/Down.tsx", tests=(
        f"{_LINES}::test_what_is_to_come_keeps_the_queues_order_then_the_backlogs",
        f"{_QUEUES}::goes up and down by the arrows, through several under way too")),
    **each("queue_shown queue_more", engine="oracle.linescreens:PROJECT_AROUND",
           route="GET /stops", tests=(
               f"{_LINES}::test_twenty_each_way",
               f"{_LINES}::test_more_of_a_side_from_the_last_that_was_drawn",
               f"{_QUEUES}::begins shortly before now, and brings back what was before by a tap")),
    # A task of a circle is never folded away then: its card opens it wherever it stands.
    "named": Place(engine="oracle.linecards:_loop_card", tests=(f"{_LINES}::test_a_loop",)),
    "entry": Place(engine="oracle.stopsheet:_technical", says="Queue entry", tests=(
        f"{_LINES}::test_the_facts_and_what_is_technical",)),
    "ref": Place(engine="oracle.stopsheet:_technical", says="Work", tests=(
        f"{_ITEMS}::test_the_work_a_task_is_goes_by_its_own_name_under_the_technical_details",)),
    "brief": Place(engine="oracle.stopsheet:_put_there", says="What it is to do", tests=(_PUT_THERE,)),
    "line": Place(engine="oracle.stopsheet:_put_there", says="Tried again after", tests=(
        _PUT_THERE, f"{_LINES}::test_what_a_waiting_task_tries_again_or_looks_into")),
    **each("up down remove", engine="oracle.stopsheet:_WORDS", tests=(
        _OFFERED, f"{_LINES}::test_what_is_offered_is_drawn_in_the_kinds_order")),
    "empty": Place(component=_PROJECT_UI, tests=(f"{_QUEUES}::says that nothing stands on it",)),
    "technical": Place(engine="oracle.linescreens:_technical", component=_PROJECT_UI, tests=(
        f"{_LINES}::test_what_is_technical_of_it",
        f"{_LINES}::test_what_cannot_be_read_of_it_and_of_its_tasks",
        f"{_QUEUES}::has what is technical folded at its foot, and nothing where there is none")),
    # What a task under way says of its start, and of a conversation that is gone.
    **each("tech_current tech_lost", engine="oracle.reads:followed", tests=_STARTS),
    "tech_paused": Place(engine="oracle.linescreens:_technical", says="Why it is paused", tests=(
        f"{_LINES}::test_what_is_technical_of_it",)),
    "tech_withheld": Place(engine="oracle.linescreens:_technical", says="What holds it", tests=(
        f"{_LINES}::test_what_is_technical_of_it",)),
    **each("tech_queue_error tech_ledger_error", engine="oracle.linescreens:_technical", says="Cannot be read",
           tests=(f"{_LINES}::test_what_cannot_be_read_of_it_and_of_its_tasks",)),
    **each("tech_entry tech_reason", engine="oracle.stopsheet:_technical", says="Reason", tests=(
        f"{_LINES}::test_the_facts_and_what_is_technical",)),
    "tech_loop": Place(engine="oracle.stopsheet:_technical", says="Waits on", tests=(
        f"{_FOUND}::test_what_each_task_of_a_circle_waits_for",
        f"{_ITEMS}::test_item_08_the_wait_that_ends_a_circle_is_dropped_and_it_is_gone")),
    "tech_usage": Place(route="GET /budget", screen="budget", engine="oracle.budget:budget", tests=(
        f"{_BUDGET}::test_there_is_room", f"{_BUDGET}::test_the_last_five_hours")),
    "tech_read_at": Place(route="GET /budget", screen="budget", engine="oracle.budget:_last", tests=(
        f"{_BUDGET}::test_there_is_room", f"{_BUDGET}::test_the_last_reading_is_too_old")),
    "tech_no_reading": Place(route="GET /budget", screen="budget", engine="oracle.budget:_last",
                             says="There is no reading of it on this Mac.", tests=(
                                 f"{_BUDGET}::test_it_was_never_read_on_this_mac",)),
    "tech_greenlight": Place(route="GET /budget", screen="budget", engine="oracle.budget:budget",
                             says="You said so ", tests=(f"{_FOUND}::test_when_go_ahead_was_given",)),
    "tech_waiting": _gone("The name of a conversation that waits for work, of which nothing is said."),
    "now_running": Place(engine="oracle.stopkinds:_running_means",
                         says="It is under way in its own conversation on the Mac.", tests=(
                             f"{_LINES}::test_it_says_what_it_means_and_what_comes_if_nothing_is_done",)),
    "now_starting": Place(engine="oracle.stopkinds:_running_means", says="A conversation opens for it on the Mac.",
                          tests=(_OPENS,)),
    "now_begins": Place(engine="oracle.stopkinds:_running_means",
                        says="Its conversation is open on the Mac, and the task has not begun yet.",
                        tests=(_OPENS,)),
    "now_lost": Place(engine="oracle.stopkinds:lost_window", tests=(_IS_A_ROW,)),
    "now_reproducing": Place(engine="oracle.slots:PROVES_FIRST", tests=(
        f"{_FOUND}::test_a_bug_that_is_proved_first",)),
    **each("landed/ending landed/ongoing", engine="oracle.linehalts:HALTS", tests=(
        f"{_FOUND}::test_the_line_the_next_task_and_the_screen_say_so",)),
    # One that stays open holds nothing: it is among the leftovers.
    "landed_other": Place(engine="oracle.reads:LANDINGS", screen="leftovers", tests=(
        f"{_FOUND}::test_one_that_is_over_or_kept_holds_nothing",)),
    "going_on": _gone("How many tasks were started here today."),
    "now_cards": _gone("That a conversation waits for work."),
    "recent": _gone("What was done here lately from this device."),
}

#: What is asked before an action.
_CONFIRM: dict[str, Place] = {
    **each("title button command cwd env", route="GET /confirm",
           engine="oracle.contract.actions:Confirm", component="ui/parts/ActionSheet.tsx",
           tests=(_CONFIRMED, _SHEET)),
    "sentence": Place(route="GET /confirm", engine="oracle.contract.actions:Confirm.sentence",
                      component="ui/parts/ActionSheet.tsx", tests=(_STEP_RUNS, _ASKED_WHERE)),
    "place": Place(route="GET /confirm", engine="oracle.deedwords:PLACES", component="ui/parts/ActionSheet.tsx",
                   tests=(f"{_FOUND}::test_where_a_step_runs", _ASKED_WHERE)),
    "names": Place(engine="oracle.sheets:Command.names", tests=(
        _CONFIRMED, f"{_SHEETS}::test_what_goes_is_named_as_far_as_it_is_there")),
    **each("deletes destructive", engine="oracle.contract.actions:Confirm.ends",
           component="ui/parts/ActionSheet.tsx", tests=(
               _CONFIRMED, f"{_SHEETS}::test_what_goes_is_called_as_its_task_is_everywhere_else",
               f"{_FOUND}::test_for_how_long_a_conversation_is_quiet_that_would_close", _SHEET)),
    # One heading for both.
    **each("deletes_heading this_deletes this_ends", component="ui/words.ts", says="It closes or deletes:",
           tests=(_ASKED_WHERE,)),
    "cannot_undo": Place(engine="oracle.stepwords:STEPS[teardown]", says="This cannot be undone.", tests=(
        f"{_FOUND}::test_removing_a_folder_and_a_branch_cannot_be_undone",)),
    "checked": Place(engine="oracle.stepwords:STEPS[close]", tests=(
        "tests/test_oracle_leftovers.py::test_closing_it_asks_first", _STEP_MOVED)),
    "launch": Place(engine="oracle.actionroutes:confirm", says="Opened with", tests=(
        f"{_ITEMS}::test_item_06_a_terminal_has_the_line_it_is_opened_with",)),
}

#: What became of it.
_JOB: dict[str, Place] = {
    **each("state ok output", route="GET /job", engine="oracle.contract.actions:Job.{}",
           component="ui/parts/ActionSheet.tsx", tests=(_STEP_FAILED, _STEP_AGAIN, _SHEET)),
    "words": Place(engine="oracle.stepwords:WORDING.told", tests=(
        _STEP_RUNS, f"{_ROUTES}::test_every_action_says_what_happened_and_not_its_buttons_words")),
    "why": Place(engine="oracle.deedwords:WHYS", tests=(
        _STEP_FAILED, f"{_ROUTES}::test_a_failure_is_said_in_the_apps_words")),
    "outcome": Place(engine="oracle.deedwords:OUTCOMES", tests=(
        f"{_ROUTES}::test_what_a_close_did_stands_in_its_line",
        f"{_ROUTES}::test_and_in_that_of_the_recommended_step_too")),
    "audit_error": Place(engine="oracle.actionroutes:UNWRITTEN",
                         says="The Mac could not write down how this ended.", tests=(
                             f"{_ITEMS}::test_item_06_an_end_nobody_could_write_down_is_said_too",
                             f"{_ACTION}::says what the Mac could not write down of one that worked too")),
    "subject": Place(engine="oracle.contract.actions:Job.over", tests=(
        f"{_ROUTES}::test_a_job_says_whose_it_was",)),
    "action": Place(engine="oracle.deedwords:DONE", tests=(
        f"{_ROUTES}::test_once_it_is_done_it_says_what_happened",)),
    "elapsed": Place(engine="oracle.stepwords:WORDING.told", tests=(
        f"{_ITEMS}::test_how_long_an_action_took_is_said_once_it_is_done", *_TOOK)),
    "done": Place(engine="oracle.stepwords:_told", says="It took ", tests=(
        f"{_ITEMS}::test_how_long_an_action_took_is_said_once_it_is_done", *_TOOK)),
    "stopped": Place(engine="oracle.stepwords:_told", says="It stopped after ", tests=(
        f"{_FOUND}::test_one_that_failed", f"{_FOUND}::test_an_action_of_the_lines_that_failed")),
    "opened": Place(engine="oracle.stepwords:STEPS[resume]", says="Opened on the Mac", tests=(
        _STEP_RUNS, f"{_FOUND}::test_nothing_of_one_that_only_opened_a_terminal")),
    "running": Place(engine="oracle.deedwords:UNDER_WAY", tests=(_STEP_AGAIN,)),
    "unknown_step": Place(engine="oracle.stepwords:_UNKNOWN", tests=(
        f"{_ROUTES}::test_until_it_is_done_it_is_called_by_its_action",)),
    "started": Place(engine="oracle.contract.tasks:Happened", tests=(
        _STEP_AGAIN, f"{_TASKS}::test_what_happened_lately_and_the_result_that_can_be_found_again")),
    # What ran is what was asked about, and its sheet had the line and the folder.
    **each("argv cwd", engine="oracle.contract.actions:Confirm.technical", tests=(
        _CONFIRMED, _STEP_RUNS)),
    "status": Place(engine="oracle.actionroutes:ENDED_WITH", tests=(
        f"{_ROUTES}::test_the_number_a_failed_command_ended_with_is_in_its_reason", _STEP_FAILED)),
    "remote_control": Place(engine="oracle.stepwords:_CALLED", tests=(
        f"{_ROUTES}::test_what_a_reopened_conversation_goes_by_in_the_agents_own_app",)),
    # Of a conversation that was opened: whose, and whether it is there.
    **each("project appeared", engine="oracle.contract.opening:Opened", tests=(
        "tests/test_oracle_newtalk.py::test_once_it_is_there",
        "tests/test_oracle_newtalk.py::test_until_it_is_there",
        f"{_APP}/sessions/opening.test.tsx::waits until it is there, and then opens it in this sheet's place")),
}

#: The first screen, and what it hands to the others.
_VIEW: dict[str, Place] = {
    **each("title projects", route="GET /lines", component="plugins/queues/ui/QueuesScreen.tsx",
           tests=(f"{_QUEUES}::says that nothing is asked, and draws a line for each project",)),
    "doc_title": Place(component="plugins/queues/ui/counted.ts", tests=(
        f"{_QUEUES}::counts what calls, each that a fold holds too, and is plain once nothing does",)),
    **each("groups heading cards", engine="oracle.slots:waiting", component=_WAITS_UI, tests=(
        f"{_SLOTS}::test_they_stand_in_that_order_the_longest_wait_first",
        f"{_QUEUES}::stand in the engine's order, each with its button or where to act")),
    # What goes on, or rests, is on its line and in the line's sentence, and is no card.
    **each("compact summary tiles count", engine="oracle.lines:line", component=_LINE_UI, tests=(
        f"{_LINES}::test_how_much_there_is_to_do", f"{_LINES}::test_they_are_counted",
        f"{_QUEUES}::names each stop by its project, its title and how it stands, and marks the current step")),
    **each("shown more", engine="oracle.slots:SHOWN", component="plugins/queues/ui/Fold.tsx", tests=(
        f"{_SLOTS}::test_alike_ones_fold_past_three_each_kind_by_itself",
        f"{_QUEUES}::open their fold in place, and keep it open when they are read again")),
    "empty": Place(engine="oracle.linescreens:front", says="No calls for you.", tests=(
        f"{_LINES}::test_nothing",
        f"{_QUEUES}::says that nothing is asked, and draws a line for each project")),
    "information": Place(route="GET /lines", engine="oracle.slots:counts", tests=(
        f"{_FOUND}::test_the_counts_stand_on_the_first_screen",
        f"{_QUEUES}::leads from a count to what it counts, where there is something",)),
    "chain": Place(route="GET /line", screen="project", tests=(_STANDS,)),
    "details": Place(route="GET /task", screen="task", tests=(
        f"{_TASKS}::test_each_recorded_task_gives_its_screen_and_its_step",
        f"{_BUDGET}::test_the_last_five_hours")),
    "leftovers": Place(route="GET /leftovers", screen="leftovers", tests=(
        f"{_APP}/sessions/leftovers.test.tsx::has the board's order: the way back, the first line, the conversations, the folders, how they go",)),
    "reviews": Place(route="GET /inspections", screen="inspections", tests=(
        f"{_APP}/reviews/reviews.test.tsx::names what is worth a look, a card each, and the whole card leads to it",)),
    "kept": Place(route="GET /inspections", screen="inspections", tests=(
        f"{_APP}/reviews/reviews.test.tsx::ends with what the numbers leave out, and for how long landings are kept",)),
    "signing": Place(route="GET /signing/request", screen="signoff", tests=(
        f"{_APP}/signing/signing.test.tsx::stands in the board's order, with nothing to open before what follows is read",)),
    "settings": Place(route="GET /settings", screen="settings", tests=(
        f"{_APP}/settings/settings.test.tsx::begins with what is asked, the projects and what a lock means",)),
    "intro": Place(route="GET /settings", screen="settings", tests=(
        f"{_APP}/settings/settings.test.tsx::begins with what is asked, the projects and what a lock means",
        f"{_APP}/settings/alerts.test.tsx::say that they were lost, or that the last one did not arrive")),
    "push": Place(route="GET /alerts", component="plugins/settings/ui/AlertsSheet.tsx", tests=(
        f"{_APP}/settings/alerts.test.tsx::say in their row how they stand, and open a sheet of their own",)),
    "phone_rules": Place(route="GET /devices", screen="devices", tests=(
        f"{_APP}/settings/devices.test.tsx::are listed with this one first, then the alerts, the permissions and who can sign",)),
    "start": Place(route="GET /conversation/new", component="plugins/sessions/ui/NewConversation.tsx",
                   tests=(f"{_APP}/sessions/opening.test.tsx::is one this feature lends to a project's screen",)),
}

#: The list of projects a conversation is opened in: the app does that on a project's own screen.
_PROJECTS: dict[str, Place] = {
    "projects": Place(route="GET /lines", component="plugins/queues/ui/QueuesScreen.tsx", tests=(
        f"{_QUEUES}::says that nothing is asked, and draws a line for each project",)),
    "name": Place(component=_LINE_UI, tests=(
        f"{_QUEUES}::names each stop by its project, its title and how it stands, and marks the current step",)),
    "line": _gone("How many tasks are open in a project, and how many of them rest."),
}

#: The entries of this file, by group and name.
TABLE: dict[str, dict[str, Place]] = {
    "step": STEPS, "action": ACTIONS, "hold": HOLDS, "card": CARDS,
    "part of a line": {f"{whole}.{part}": place for whole, parts in (
        ("view", _VIEW), ("chain", _CHAIN), ("projects", _PROJECTS), ("confirm", _CONFIRM),
        ("job", _JOB)) for part, place in parts.items()},
}
