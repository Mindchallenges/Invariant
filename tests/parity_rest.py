"""Where the app has what today's page does: its sheets and taps, the signing requests, the landings, and all that can be off (ADR-045 I27).

Each group is held to what ``oracle_parity.collected`` finds, by name.
"""

from __future__ import annotations

from functools import partial

from oracle_parity import Place, each

SRC = "oracle-app/src"


def _of(folder: str, suite: str):
    """Entries whose component is in ``folder`` and whose tests are titles of ``suite``."""
    def one(name: str, component: str, *titles: str, says: str | None = None) -> dict[str, Place]:
        return each([name], component=f"{folder}/{component}", says=says,
                    tests=tuple(f"{SRC}/{suite}::{title}" for title in titles))
    return one


_host = _of("ui/parts", "ui/parts/parts.test.tsx")
_act = _of("ui/parts", "ui/parts/act.test.tsx")
_sheet = _of("ui/parts", "ui/ui.test.tsx")
_lines = _of("plugins/queues/ui", "plugins/queues/queues.test.tsx")
_task = _of("plugins/sessions/ui", "plugins/sessions/sessions.test.tsx")
_talk = _of("plugins/sessions/ui", "plugins/sessions/conversation.test.tsx")
_new = _of("plugins/sessions/ui", "plugins/sessions/opening.test.tsx")
_sign = _of("plugins/signing/ui", "plugins/signing/signing.test.tsx")
_found = _of("plugins/reviews/ui", "plugins/reviews/reviews.test.tsx")
_device = _of("plugins/settings/ui", "plugins/settings/devices.test.tsx")
_alerts = _of("plugins/settings/ui", "plugins/settings/alerts.test.tsx")

SHEET = {
    **_host("confirmSheet", "ActionSheet.tsx", "says what it would do, does it, and says how it went",
            "says where it is done, that nothing happens by itself, and can be gone back from",
            "counts down how long it can be confirmed, and then only looks again"),
    **_host("messageSheet", "ActionSheet.tsx", "has no button for what may not run, but one that looks again",
            "offers it where the question was not answered"),
    **_host("resultSheet", "ActionSheet.tsx", "says what it would do, does it, and says how it went",
            "can try again what did not work, as the main button, and only while it knows what was asked"),
    **_talk("permissionSheet", "AllowSheet.tsx",
            "opens the sheet with the exact line and, for always, the exact rule and where it is kept; the yes is sent once"),
    **_device("ruleSheet", "PermissionSheet.tsx", "asks first, with the line and what comes of it"),
    **_new("startSheet", "NewConversation.tsx", "is heard in the board's order, each once"),
}

TAP = {
    # -- the way through the app -------------------------------------------------------------------
    **_act("back", "Back.tsx", "leads back to where a screen is opened from, where that is there"),
    **_sheet("close", "Sheet.tsx", "is a dialog with a name, closed by its button and by Escape"),
    **_sheet("settings", "../Header.tsx", "names its screens and says which one is open"),
    **_host("toggle", "Technical.tsx", "keeps what is technical folded, and shows nothing where there is nothing"),
    **_lines("chain", "Line.tsx", "says that nothing is asked, and draws a line for each project"),
    **_lines("screen", "QueuesScreen.tsx", "leads from a count to what it counts, where there is something"),
    **_found("more", "Folded.tsx", "draws three and opens the rest in place, where the keyboard goes on"),
    **_found("unfold", "Finding.tsx", "opens one with what was found and who inspected it, then the field"),
    **_found("landing", "InspectionsScreen.tsx",
             "names what is worth a look, a card each, and the whole card leads to it",
             "counts the rest by its days, and each opens to its landings"),
    "open": Place(route="GET /task", screen="task", engine="oracle.taskcards:cards",
                  tests=("tests/test_oracle_tasks.py::test_where_a_card_leads",
                         "tests/test_oracle_tasks.py::test_a_stop_with_a_conversation_opens_the_task_and_any_other_its_sheet")),
    "refresh": Place(gone="The app reads again by itself, and says how old what it shows is.",
                     decided="ruling 48"),
    "newapp": Place(gone="It leads from today's page to the app, and goes with that page.",
                    decided="DEC_ADR_045_D17"),
    # -- an action ------------------------------------------------------------------------------------
    **_act("confirm", "Act.tsx", "asks first where it does something",
           "as a row is one button with its name and its line"),
    **_host("act", "ActionSheet.tsx", "says what it would do, does it, and says how it went"),
    # A suggested step's command is copied on the sheet its button opens.
    "copy": Place(component="ui/parts/Technical.tsx", engine="oracle.actionroutes:confirm", tests=(
        "tests/test_oracle_actionroutes.py::TestTheConfirmAsTheAppReadsIt::test_one_that_may_run",
        f"{SRC}/ui/parts/parts.test.tsx::copies the exact command, which runs nothing",
        f"{SRC}/plugins/sessions/opening.test.tsx::copies the exact command, which opens nothing")),
    # -- a conversation ------------------------------------------------------------------------------
    **_task("conversation", "TaskScreen.tsx", "opens its conversation"),
    **each("reply answer", screen="conversation", engine="oracle.taskwords:ANSWERS",
           tests=("tests/test_oracle_tasks.py::test_where_the_agent_waits_the_way_is_to_answer",
                  "tests/test_oracle_tasks.py::test_a_conversation_without_a_task_has_its_card_here_and_opens_its_own_screen")),
    **_talk("sendMessage", "Write.tsx", "sends at a tap, shows what becomes of it under it, and takes it back while it can"),
    **_talk("undo", "Became.tsx", "sends at a tap, shows what becomes of it under it, and takes it back while it can"),
    **_talk("stopTurn", "Write.tsx",
            "stops the agent with the square, which is there while it works, and leaves what is typed"),
    **_talk("toBottom", "Edge.tsx", "shows a way to what is new below, and stays where the reader is"),
    **_talk("permission", "Permission.tsx",
            "stands in the place of the field with its line and its choices, none of which is sent by a tap"),
    **_talk("answerPermission", "AllowSheet.tsx",
            "opens the sheet with the exact line and, for always, the exact rule and where it is kept; the yes is sent once"),
    **_talk("pick", "Questions.tsx", "with one answer is answered with a tap on it, once, and can be undone",
            "of several parts is picked first and sent together"),
    **_talk("sendAnswer", "Questions.tsx", "of several parts is picked first and sent together"),
    **{name: place for name in ("otherOpen", "otherInput", "sendOther")
       for place in _talk(name, "Questions.tsx", "takes one's own words").values()},
    "typing": Place(component="plugins/sessions/use-cases/talking.ts", tests=(
        f"{SRC}/plugins/sessions/use-cases/talking.test.ts::keeps what is picked for the same question, and starts afresh for another",
        f"{SRC}/plugins/sessions/use-cases/talking.test.ts::keeps what is typed through every answer and every refusal")),
    # -- a new one -------------------------------------------------------------------------------------
    **_new("newSession", "NewConversation.tsx", "is one this feature lends to a project's screen"),
    **_new("startEdit", "NewConversation.tsx",
           "is looked at 600 ms after the last letter, and what was looked at changes with the name"),
    **_new("startAct", "NewConversation.tsx", "is sent once, however often it is tapped, and nothing else is heard meanwhile"),
    **_new("startJob", "NewConversation.tsx", "is followed with its change after a closed sheet, and gone once it is open",
           "says that it is not to be seen, looks for it all the while, and says when it was closed since"),
    # -- a sign-off -------------------------------------------------------------------------------------
    **_sign("signature", "SignoffScreen.tsx",
            "stands in the board's order, with nothing to open before what follows is read"),
    **_sign("signRequest", "Act.tsx", "is one tap and one passkey, and then a sheet that says what was signed"),
    **{name: place for name in ("declineOpen", "signatureDecline", "declineRequest")
       for place in _sign(name, "AnswerSheet.tsx",
                          "takes a note, says what became of it, and moves the keyboard along").values()},
    **_sign("declineNote", "AnswerSheet.tsx", "can be gone back from, and keeps what was typed, also over a reload"),
    **_sign("registerPasskey", "MakeSheet.tsx", "asks for a name, makes it in the tap, and says who has to approve it"),
    **{name: place for name in ("signingName", "signingTyping") for place in _sign(
        name, "MakeSheet.tsx", "waits for a name, keeps it over a reload, and says who signs already").values()},
    **_sign("approvePending", "Waiting.tsx", "approves with a passkey, says so, and keeps the keyboard there"),
    # -- a finding --------------------------------------------------------------------------------------
    **_found("overturnSend", "Finding.tsx",
             "is asked about on the host's sheet with the note, and nothing runs before that",
             "sends nothing for an empty field, however it is asked"),
    **{name: place for name in ("overturnNote", "overturnTyping") for place in _found(
        name, "Finding.tsx", "keeps the note over a refusal and over the way back, and in no store of the browser").values()},
    # -- the settings of the device -----------------------------------------------------------------------
    **_alerts("pushOn", "AlertsSheet.tsx", "are turned on in the tap, and the row says so"),
    **_alerts("pushOff", "AlertsSheet.tsx", "are turned off"),
    **_device("phoneRules", "DevicesScreen.tsx",
              "are listed with this one first, then the alerts, the permissions and who can sign"),
    **{name: place for name in ("removeRule", "removeRuleNow") for place in _device(
        name, "PermissionSheet.tsx", "asks first, with the line and what comes of it").values()},
}

REQUEST = each(
    ["guidelines add", "guidelines adopt", "guidelines amend", "oracle chain parallel", "queue add",
     "queue join", "queue model", "session next"],
    route="GET /signing/request", screen="signoff", engine="oracle.signoffwords:COMMANDS[{}]",
    tests=("tests/test_oracle_signoffs.py::TestEachCommand::test_it_has_its_words_and_its_table",
           "tests/test_oracle_parity_signing.py::test_item_10_each_command_todays_page_words"))

_WORTH = ("tests/test_oracle_inspections.py::test_why_a_landing_is_worth_a_look",)
LANDING = {
    **each("fail ruling", engine="oracle.inspections:WORTH[{}]", tests=_WORTH),
    **each("overturned", engine="oracle.inspections:WORTH[{}]", tests=(
        "tests/test_oracle_inspections.py::test_what_was_sent_back_comes_before_every_other_reason",)),
    **each("exception grant override", engine="oracle.inspections:PASSES[{}]", tests=_WORTH),
}

# -- what can be off -------------------------------------------------------------------------------------

_HOST = f"{SRC}/ui/parts/parts.test.tsx::has a sentence for every end of an action and every drawing that is none"
_HEAD = f"{SRC}/ui/ui.test.tsx::has a sentence for every problem"
_AGE = f"{SRC}/ui/ui.test.tsx::says how old the data is, second by second, until it is stale"


def _word(name: str, says: str, *tests: str, component: str = "ui/words.ts") -> dict[str, Place]:
    return {name: Place(component=component, says=says, tests=tests)}


def _said(engine: str, says: str, *tests: str) -> Place:
    return Place(engine=engine, says=says, tests=tests)


_REASONS = "tests/test_oracle_conversations.py::TestTheWords::test_every_reason_there_is_has_one"
_DOORS = "tests/test_oracle_conversations.py::TestTwoDoors::test_the_app_and_todays_page_do_the_same"
_FOUND = "tests/test_oracle_parity_found.py"
_TASKS = "tests/test_oracle_tasks.py"
_WHYS = "tests/test_oracle_leftovers.py::test_it_is_said_with_what_is_to_be_done"
_OWN = "tests/test_oracle_own_alerts.py::test_where_none_can_be_had"
_NONE_HERE = f"{SRC}/plugins/settings/alerts.test.tsx::cannot be had, and the reason stands in the button's place"
_SETTINGS = "plugins/settings/ui/words.ts"
_SIGNING = "plugins/signing/ui/words.ts"

#: Why a sending is off, by its reason, as the app says it after "Not sent: ".
_NOT_SENT = {
    "answer": "this answer does not fit what is asked.",
    "answered": "the agent does not wait for this answer any more.",
    "asking": "the agent waits for an answer. Give that first.",
    "changed": "the conversation has changed since you looked.",
    "ended": "the agent had already stopped.",
    "failed": "the Mac could not type it.",
    "gone": "the Mac does not find the conversation open any more.",
    "input_mode": "a message that begins with !, # or & is a command and no message. Send it on the Mac.",
    "menu_command": "this command opens a menu. Use it on the Mac.",
    "no_claude": "the agent is not in this conversation any more.",
    "no_tab": "Oracle does not reach the place where the conversation is open.",
    "not_allowed": "the Mac did not let Oracle type.",
    "prompt": "the agent does not ask for this any more.",
    "revoked": "this device is not trusted any more.",
    "ring": "too many messages were waiting.",
    "settings": "the permissions kept on the Mac could not be read.",
    "typing": "someone is typing on the Mac.",
    "unreadable": "the conversation cannot be read here.",
}
#: What an "always" left behind.
_LEFT_BEHIND = {
    "no_rule": "Not confirmed: no standing permission was added. Look at it on the Mac.",
    "rules": "Not confirmed: more than one standing permission was added. You find each ",
    "other_rule": "Not confirmed: another standing permission was added than this one. You find it ",
}
#: Why a conversation without a task cannot be closed.
_STAYS = {
    "close_ps": "its program could not be looked at",
    "close_start": "it is not known when its program started",
    "close_newer": "its program may be a newer one",
    "close_records": "the records of the programs on the Mac could not be read",
    "close_other": "another conversation is in its place now",
    "close_cwd": "its folder could not be read",
    "close_not_rooted": "it was started outside of this project",
    "close_claimed": "a task of another project uses it",
}

OFF = {
    **{f"talk_why_{why}": _said(f"oracle.talkwords:_NOT_SENT[{why}]", says, _REASONS, _DOORS)
       for why, says in _NOT_SENT.items()},
    **{f"talk_why_{why}": _said(
        f"oracle.talkwords:_UNSURE_WHY[{why}]", says,
        "tests/test_oracle_conversations.py::TestTheWords::test_what_an_always_left_behind_is_said")
       for why, says in _LEFT_BEHIND.items()},
    "talk_why_choice": _said("oracle.talkwords:_REFUSED[choice]", "This was for another choice. Nothing was sent.",
                             "tests/test_oracle_conversations.py::TestAPermission::test_the_yes_is_for_that_choice_alone_and_cannot_be_undone"),
    **{name: _said(f"oracle.leftovers:WHY[{name}]", says, _WHYS) for name, says in _STAYS.items()},
    **each("rerun_unscoped rerun_unrecorded", engine="oracle.taskwords:ONLY_THERE",
           says="Its tests can only be run again in its own conversation, on the Mac.",
           tests=("tests/test_oracle_parity_signing.py::test_tests_the_page_cannot_run_again",
                  f"{_FOUND}::test_why_its_tests_can_be_run_only_there")),
    # -- a conversation that cannot be read, or is gone
    **each("cant_read_prompt cant_read_question", engine="oracle.talkwords:NO_QUESTION",
           says="What it asks cannot be read here. Answer it on the Mac.",
           tests=("tests/test_oracle_conversations.py::TestWhatMayBeDone::test_what_it_asks_and_nobody_can_read",)),
    "cant_read_session": _said(
        "oracle.talkwords:UNREAD", "What is further back cannot be read here. Use the Mac.",
        "tests/test_oracle_conversations.py::TestAConversation::test_it_says_so_where_a_shape_stops_the_reading"),
    "window_gone": _said("oracle.talkwords:IS_CLOSED", "This conversation is closed.",
                         "tests/test_oracle_conversations.py::TestWhatMayBeDone::test_a_closed_one_shows_nothing_of_what_was_said"),
    # -- the page itself
    **_word("never", "Stale, not updated yet", _AGE),
    **_word("stale", "updated ${freshness.seconds} s ago", _AGE),
    **_word("moved", "The page moved to HTTPS. Opening it there.", _HEAD,
            f"{SRC}/app/app.test.tsx::follows the page to HTTPS, once"),
    **_word("refresh_failed", "times in a row. Trying again.", _HEAD),
    **_word("unpaired", "This device is not trusted any more. Trust it again from another one or the Mac.", _HEAD),
    "insecure": Place(
        component="ui/Header.tsx", engine="oracle.frontdoor:INSECURE",
        says="This page is not over HTTPS, so signing and alerts are off. ",
        tests=(f"{SRC}/ui/ui.test.tsx::shows the engine's warning and the problem in one place that is read out",
               "tests/test_oracle_api_v1.py::TestMeta::test_a_server_that_offers_little")),
    "watcher_off": _said("oracle.hostcards:NO_WATCH", (
        "Oracle keeps no watch on this Mac now, so you are not told when a task calls, and a line that "
        "stands still does not start by itself."), "tests/test_oracle_tasks.py::test_nothing_keeps_watch"),
    # -- an action
    **_word("confirm_failed", "The Mac did not answer. Nothing was done.", _HOST),
    **_word("expired", "It can no longer be confirmed.",
            f"{SRC}/ui/parts/parts.test.tsx::counts down how long it can be confirmed, and then only looks again"),
    **_word("lost", "The Mac started again and no longer knows how this ended. Look at how things stand now.", _HOST),
    **_word("unreached", "The Mac did not answer, so it may or may not have been done. Look at how things stand now.",
            _HOST),
    "audit_error": _said("oracle.actionroutes:UNWRITTEN", "The Mac could not write down how this ended.", (
        "tests/test_oracle_actionroutes.py::test_an_end_the_mac_could_not_write_down_is_said_whatever_it_was"),
        f"{SRC}/ui/parts/parts.test.tsx::says what the Mac could not write down of one that worked too"),
    # -- the alerts of the device
    "push_needs_https": _said("oracle.ownalerts:NO_SECURE",
                              "This page has no secure connection, so alerts cannot be turned on from here.", _OWN),
    "push_no_extra": _said("oracle.ownalerts:NO_PART", (
        "This Mac cannot send alerts: a part they need is missing there. To see which, run on the Mac: "
        "invariant doctor."), _OWN),
    "push_unreadable": _said(
        "oracle.ownalerts:UNREAD", (
            "What the Mac keeps of the alerts cannot be read. To see why, run on the Mac: invariant doctor."),
        "tests/test_oracle_own_alerts.py::test_a_book_that_cannot_be_read"),
    "push_lost": _said("oracle.ownalerts:LOST", (
        "They were lost: this device was dropped by the service that brings them."),
        "tests/test_oracle_own_alerts.py::test_the_service_dropped_the_device"),
    **_word("push_blocked", (
        "They were refused in the settings of this device. Allow them there for Oracle, then come back here."),
        _NONE_HERE, component=_SETTINGS),
    **_word("push_home_screen", (
        "Put Oracle on the home screen first and open it from there. Then turn them on here."),
        _NONE_HERE, component=_SETTINGS),
    **_word("push_unsupported", "This browser knows no alerts. Open Oracle in another browser to have them.",
            _NONE_HERE, component=_SETTINGS),
    **_word("push_failed", "This browser could not turn them on. Try again.",
            f"{SRC}/plugins/settings/alerts.test.tsx::say why nothing came of a tap", component=_SETTINGS),
    "phone_rules_unreadable": _said("oracle.phones:NOT_LISTED", "They cannot be read now. Look at them on the Mac.",
                                    "tests/test_oracle_phones.py::TestTheList::test_the_permissions_cannot_be_read"),
    # -- the alerts while they reach nobody: the card, and the count where none was lost
    **each("alerts_title alerts_chip alerts_note alerts_said alerts_event", engine="oracle.hostcards:LOST_SINCE",
           tests=(f"{_FOUND}::test_on_which_device_since_when_and_that_it_is_done_there",
                  f"{_FOUND}::test_on_two")),
    **each("alerts_note_turn alerts_on_device alerts_step alerts_step_says", engine="oracle.hostcards:ON_THAT",
           tests=(f"{_FOUND}::test_on_which_device_since_when_and_that_it_is_done_there",)),
    "alerts_lead": Place(engine="oracle.hostcards:UNTIL_THEN", tests=(
        f"{_TASKS}::test_alerts_that_were_lost_and_reach_no_device",)),
    **each("alerts_row alerts_none alerts_none_turn", engine="oracle.hostcards:HostCards.counts",
           says="No device gets alerts", tests=(
               f"{_TASKS}::test_alerts_that_reach_no_device_and_were_not_lost_are_counted",)),
    "alerts_failing": Place(engine="oracle.hostcards:HostCards.counts", says="The last alert did not arrive on ",
                            tests=(f"{_TASKS}::test_alerts_that_reach_no_device_and_were_not_lost_are_counted",)),
    # The user's own choice, so it is no news: their row in the settings has it.
    "alerts_off": Place(engine="oracle.ownalerts:OwnAlerts.row", tests=(
        "tests/test_oracle_own_alerts.py::test_its_row_has_a_sheet_of_the_apps_own",)),
    "settings_lost": _said("oracle.ownalerts:LOST", (
        "They were lost: this device was dropped by the service that brings them."),
        "tests/test_oracle_own_alerts.py::test_the_service_dropped_the_device",
        f"{SRC}/plugins/settings/alerts.test.tsx::say that they were lost, or that the last one did not arrive"),
    "settings_lost_turn": Place(component="plugins/settings/ui/words.ts", says="Turn them on", tests=(
        f"{SRC}/plugins/settings/alerts.test.tsx::say that they were lost, or that the last one did not arrive",)),
    "see_doctor": _said("oracle.hostcards:WHY[part]", "To see which, run on the Mac: invariant doctor.",
                        f"{_FOUND}::test_what_says_which_part_is_missing"),
    "see_status": _said("oracle.hostcards:WHY[http]", "To see why, run on the Mac: invariant oracle status.",
                        f"{_TASKS}::test_where_settings_cannot_put_the_alerts_right_the_card_says_why_instead"),
    # -- what changed, and what cannot be started now
    **{f"changed_{what}": Place(engine=f"oracle.talkwords:WHAT_CHANGED[{what}]", tests=(
        f"{_FOUND}::test_what_about_a_conversation_changed",))
       for what in ("window", "process", "terminal", "turn")},
    **each("proposal_no_start proposal_later", engine="oracle.stopkinds:NOT_NOW", tests=(
        f"{_FOUND}::test_a_suggestion_that_cannot_be_started_now",)),
    # -- a passkey
    "signing_http": _said(
        "oracle.signerkeys:NO_SECURE", "This page has no secure connection, so it cannot ask for your passkey.",
        "tests/test_oracle_signoffs.py::TestWhereItCannotBeSigned::test_without_a_secure_connection_a_no_works_and_a_yes_does_not"),
    **_word("signing_unsupported", "This browser cannot ask for a passkey.",
            f"{SRC}/plugins/signing/signing.test.tsx::says that the Mac did not answer, and why a device can make none",
            f"{SRC}/adapters/passkey.test.ts::can be asked only over HTTPS, in a browser that has them"),
    **_word("signing_failed", "The passkey could not be used, so nothing is signed. Try again, or decline.",
            f"{SRC}/plugins/signing/signing.test.tsx::that got no passkey says that nothing is signed",
            component=_SIGNING),
    **_word("signing_approve_failed", "The passkey could not be used, so it still cannot sign. Try again.",
            f"{SRC}/plugins/signing/signing.test.tsx::says in the block itself what went wrong", component=_SIGNING),
    **_word("signing_decline_failed",
            "The Mac did not answer, and knows of no answer of yours. Nothing is written. Try again.",
            f"{SRC}/plugins/signing/signing.test.tsx::that nobody confirmed is looked for",
            f"{SRC}/plugins/signing/signing.test.tsx::says a refusal where the button is, and forgets it with the sheet",
            component=_SIGNING),
    **_word("signing_register_failed", "This browser could not make a passkey. Try again, or go back.",
            f"{SRC}/plugins/signing/signing.test.tsx::says why there is none, and keeps the name",
            component=_SIGNING),
}

# -- what the landings, a request and a start are made of -----------------------------------------------------

INSPECTED = "tests/test_oracle_inspections.py::"
_landing = partial(each, route="GET /landing", screen="landing")
_list = partial(each, route="GET /inspections", screen="inspections")
_request = partial(each, route="GET /signing/request", screen="signoff")
_begun = partial(each, route="GET /conversation/new", component="plugins/sessions/ui/NewConversation.tsx")
_BOARD_19 = "tests/test_oracle_signoffs.py::TestWhatIsAsked::test_board_19s_example_is_said_whole"
_ANSWERED = "tests/test_oracle_signoffs.py::TestTheAnswer::"
_WHOLE = "tests/test_oracle_parity_signing.py::test_item_10_a_request_whole"
_HEARD = f"{SRC}/plugins/sessions/opening.test.tsx::is heard in the board's order, each once"
_PLAN = "tests/test_oracle_newtalk.py::TestThePlan::test_one_that_asks_for_nothing"

PARTS = {
    # -- one landing
    **_landing("landing.chips landing.kicker landing.line landing.title landing.technical", tests=(
        f"{INSPECTED}test_one_landing",)),
    **_landing(["landing.notes"], tests=(f"{INSPECTED}test_one_of_which_something_was_sent_back",
                                         f"{INSPECTED}test_house_rules_that_cannot_be_read_take_only_the_names")),
    **_landing(["landing.ruling"], tests=(
        "tests/test_oracle_parity_reviews.py::test_item_11_one_that_landed_under_the_users_pass",)),
    **_landing(["landing.overturning"], tests=(
        f"{INSPECTED}test_one_landing",
        f"{SRC}/plugins/reviews/reviews.test.tsx::opens one with what was found and who inspected it, then the field")),
    # -- one finding
    **_landing("verdict.note verdict.title", tests=(f"{INSPECTED}test_what_was_found",)),
    **_landing(["verdict.status"], tests=(f"{INSPECTED}test_the_findings_stand_in_three_groups",)),
    **_landing(["verdict.lines"], tests=(
        f"{INSPECTED}test_how_it_stood_before", f"{INSPECTED}test_who_inspected_it",
        f"{INSPECTED}test_what_does_not_apply_says_why_and_can_be_sent_back")),
    **_landing(["verdict.overturn"], tests=(
        f"{INSPECTED}test_a_pass_can_be_sent_back", f"{INSPECTED}test_the_sheet_and_what_comes_of_a_yes")),
    "verdict.evidence": Place(
        route="GET /landing", screen="landing", engine="oracle.inspections:_technical", says="what was read", tests=(
            f"{INSPECTED}test_what_was_read_for_it_is_technical",
            f"{INSPECTED}test_who_judged_it_before_and_what_that_rested_on")),
    # -- the list
    **_list("reviews.clear reviews.periods reviews.read", tests=(
        f"{INSPECTED}test_what_a_row_of_days_says", f"{INSPECTED}test_the_days_are_the_macs_own")),
    **_list(["reviews.landings"], tests=(f"{INSPECTED}test_what_a_landing_in_it_says",)),
    **_list("reviews.kicker reviews.title reviews.intro", tests=(
        f"{INSPECTED}test_the_first_line_where_something_landed",
        f"{SRC}/plugins/reviews/reviews.test.tsx::begins with the way back, its name and whether anything is asked")),
    **_list(["reviews.empty"], tests=(f"{INSPECTED}test_the_first_line_where_nothing_landed",)),
    **_list(["reviews.error"], tests=(f"{INSPECTED}test_the_first_line_where_nothing_can_be_read",)),
    **_list(["reviews.notes"], tests=(f"{INSPECTED}test_one_project_that_cannot_be_read_is_said_under_the_rest",)),
    **_list(["reviews.quiet"], tests=(
        f"{INSPECTED}test_what_had_no_rule_and_what_does_not_say_which_change_it_is",)),
    **_list(["reviews.kept"], tests=(f"{INSPECTED}test_for_how_long_landings_are_kept",
                                     f"{INSPECTED}test_the_first_line_where_something_landed")),
    **_list("reviews.worth reviews.heading", tests=(
        *_WORTH, f"{SRC}/plugins/reviews/reviews.test.tsx::names what is worth a look, a card each, and the whole card leads to it")),
    "reviews.line": Place(route="GET /lines", engine="oracle.inspections:InspectionPage.counts", tests=(
        f"{INSPECTED}test_the_count_says_how_many_landed_and_how_many_stand_out",)),
    # -- a request to sign
    **_request("signature.does signature.title signature.lead signature.shown signature.why "
               "signature.asks signature.technical signature.project", tests=(
                   _BOARD_19, _WHOLE, f"{SRC}/app/ways.test.tsx::a sign-off, from its card")),
    **_request(["signature.kicker", "signature.age"], tests=(
        _WHOLE, f"{SRC}/plugins/signing/signing.test.tsx::counts down in the unit a reader would use")),
    **_request("signature.chip signature.chips", tests=(f"{_ANSWERED}test_signed", f"{_ANSWERED}test_ended_with_no_answer")),
    **_request("signature.sign signature.screen", tests=(
        _BOARD_19, "tests/test_oracle_signoffs.py::TestTheCards::test_a_request_is_the_first_card_and_opens_its_screen")),
    **_request(["signature.decline"], tests=(f"{_ANSWERED}test_declined_with_a_note_and_without_one",)),
    **_request(["signature.outcomes"], tests=(
        f"{SRC}/plugins/signing/signing.test.tsx::stands in the board's order, with nothing to open before what follows is read",
        f"{SRC}/plugins/signing/signing.test.tsx::counts down in the unit a reader would use")),
    "signature.note": Place(engine="oracle.signoffs:Signoffs.cards", says="What it allows waits until you have signed.",
                            tests=(_WHOLE,)),
    # -- a new conversation
    **_begun("start.name start.name_line start.command start.cwd", tests=(_PLAN, _HEARD)),
    **_begun("start.model start.model_line", tests=(
        "tests/test_oracle_newtalk.py::TestWhatANewOneCanBe::test_the_models",
        f"{SRC}/plugins/sessions/opening.test.tsx::is picked in the sheet's place, with nothing lost and the keyboard on its row")),
    **_begun(["start.prompt"], tests=(
        "tests/test_oracle_newtalk.py::TestFromTheTapToTheEnd::test_the_command_that_opens_it", _HEARD)),
    **_begun(["start.facts"], tests=(
        "tests/test_oracle_newtalk.py::TestThePlan::test_the_others",
        "tests/test_oracle_newtalk.py::TestThePlan::test_the_main_folder", _HEARD)),
    **_begun("start.sentence start.place", tests=(
        "tests/test_oracle_newtalk.py::TestWhatANewOneCanBe::test_what_the_sheet_begins_with", _HEARD)),
    **_begun("start.title start.button", tests=(_HEARD,)),
}

#: Every fixed word a sheet has, by the sheet.
_sheets = _of("ui", "ui/parts/parts.test.tsx")
_taken = _of("plugins/settings/ui", "plugins/settings/devices.test.tsx")
_asked = "says where it is done, that nothing happens by itself, and can be gone back from"
_done = "says what it would do, does it, and says how it went"
_takes = "asks first, with the line and what comes of it"
SAID_ON_SHEETS = {
    **_sheets("confirmSheet.cancel", "words.ts", _asked, says="Go back"),
    # Of closing a conversation: in the sentence of its sheet.
    "confirmSheet.checked_now": Place(engine="oracle.stepwords:STEPS[close]", says=(
        "The agent ends, and then its place on the Mac closes. The conversation is kept there and can be "
        "opened again. No task uses it, and that is looked at once more when you confirm."),
        tests=("tests/test_oracle_leftovers.py::test_closing_it_asks_first",)),
    **_sheets("confirmSheet.command", "words.ts", "copies the exact command, which runs nothing", says="Command"),
    **_sheets("confirmSheet.copy", "words.ts", "copies the exact command, which runs nothing", says="Copy"),
    **{name: place for name in ("confirmSheet.exact", "confirmSheet.exact_command")
       for place in _sheets(name, "words.ts", _asked, says="Exact command and folder").values()},
    **{name: place for name in ("confirmSheet.not_run", "confirmSheet.nothing_to_run")
       for place in _sheets(name, "parts/ActionSheet.tsx",
                            "has no button for what may not run, but one that looks again").values()},
    "confirmSheet.runs_as": Place(engine="oracle.actionroutes:RUNS_AS", tests=(
        f"{_FOUND}::test_as_whom_it_runs",)),
    **_sheets("confirmSheet.this_deletes", "words.ts", _asked, says="It closes or deletes:"),
    **_sheets("messageSheet.close", "parts/ActionSheet.tsx", "offers it where the question was not answered"),
    **_talk("permissionSheet.cancel", "AllowSheet.tsx", "sends nothing where one goes back"),
    **_sheets("resultSheet.done", "words.ts", _done, says="Done"),
    **_sheets("resultSheet.show_output", "words.ts", _done, says="Show the full output"),
    **_sheets("resultSheet.why", "parts/ActionSheet.tsx", _done),
    "resultSheet.outcome": Place(engine="oracle.deedwords:OUTCOMES", tests=(
        "tests/test_oracle_actionroutes.py::test_what_a_close_did_stands_in_its_line",
        "tests/test_oracle_actionroutes.py::test_and_in_that_of_the_recommended_step_too")),
    "resultSheet.remote_control": Place(engine="oracle.stepwords:_CALLED", tests=(
        "tests/test_oracle_actionroutes.py::test_what_a_reopened_conversation_goes_by_in_the_agents_own_app",)),
    **{f"ruleSheet.{name}": place for name in ("remove_rule_title", "remove_rule", "remove_rule_deletes",
                                               "this_deletes", "remove_rule_cancel", "cancel")
       for place in _taken(name, "PermissionSheet.tsx", _takes).values()},
    **{f"startSheet.{name}": place for name in ("cancel", "command", "exact_start", "label_field", "model_field",
                                                "model_hint", "project_field", "prompt_field", "prompt_hint")
       for place in _new(name, "NewConversation.tsx", "is heard in the board's order, each once").values()},
    **_new("startSheet.copy", "NewConversation.tsx", "copies the exact command, which opens nothing"),
}

#: The entries of this file, by group and name.
TABLE: dict[str, dict[str, Place]] = {
    "sheet": SHEET, "tap": TAP, "request": REQUEST, "landing": LANDING, "off": OFF, "part of the rest": PARTS,
    "part of a sheet": SAID_ON_SHEETS}
