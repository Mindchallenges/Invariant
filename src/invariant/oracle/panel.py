"""The control panel's view model: groups, counts and every word the phone shows.

The oracle's web page is a mobile control panel (IDEA_027, ADR-009). What it
draws is decided here, from the :func:`~invariant.oracle.recommend.assess`
document and nothing else, so it is pure and the suite tests it without a
browser:

* **Groups by attention** (ADR-009 D2). A row joins the first group whose rule
  holds: needs you, problems, working, idle. The quiet orphan hosts and leaked
  worktrees are leftovers, counted on the strip and listed on a screen of
  their own. Within a group, higher severity comes first, then the oldest
  condition, then the document's order.
* **One wording table** (ADR-009 D3). Every chip, sentence, button, confirm
  title and fixed label the page shows is spelled in this module, keyed by the
  engine's facts: the signal and its cause, the methodology and phase, the
  recommended command. A fact the table does not know gets no phrase, and is
  never shown raw on a card. The engine's own names (state, lane, host id,
  pid, path) appear only under "Technical details".
* **The page holds no vocabulary.** :data:`WORDS` is embedded in the page by
  ``oracle/web``; the rest arrives with every ``/api/state`` read.

* **A start shows until its window does** (IDEA_030, ADR-009 D16). A start
  from this device is a "Starting…" card under Working until a scan sees a
  live host launched by its name; then that host's own row is drawn under
  Working by the name, with its detail. A window that has not appeared a
  minute after the start is a failure with its reason.

* **An older oracle is one problem, not one per project** (BUG_089). When the
  document says the oracle is older than the installed invariant, the first
  card under Problems says so once, names the projects it left unread, and
  says whether it restarts itself; no project is called unreadable for it.

* **The chain needs you on cards, and has a screen per project** (ADR-027
  increment 3, rulings 14 to 16). Given the chain's read
  (``oracle/chainview.ChainReader``), a proposal the step made, a loop of
  waits on a queue (ADR-027 ruling 25, ADR-038 ruling 14), a paused chain and
  a weekly-usage reading that cannot be read are cards under Needs you (a
  session that reported it is stuck is its own row's card, and the usage over
  its cap is said on the held projects' lines: ADR-043 rulings 12 and 14); each project's row under Projects carries a
  chain line and opens its Chain screen: the queue with up, down and remove,
  the proposals with Start, Pause or Resume, and the current chained start or
  the window waiting for work (ADR-038 increment 2, which withdrew the stall's
  and the landed window's buttons). A button is drawn only for an action the
  read offers, and every word is spelled here. A proposal's card offers Add to
  queue…, Start now… and Dismiss… as the read offers them, says why Start now…
  is missing while the chain follows a start, and past three in a project the
  rest fold into one row opening its Chain screen. One with nothing to press
  is no card: its Chain screen row says when it can start (ADR-043 increment 5).

* **A live window's last message** (ADR-029 increment 1, ADR-009 D17).
  :func:`excerpt_hosts` names the window each row's excerpt is read from;
  ``oracle/web`` reads it and hands the texts back as ``excerpts``. A card
  carries the start of Claude's last text, a leftover window's row too, and
  the detail the whole of it with the prompt it answers, folded past
  :data:`EXCERPT_FOLD_CHARS`. The text is the session's own, not a word of
  this table, and is passed through as it is: the page draws it as text.

* **A live window's conversation** (ADR-029 increment 2). A detail whose row
  has a live window the page can read offers "Open conversation"
  (``conversation``); :func:`conversation_head` is that screen's kicker,
  title and chips. The turns themselves are ``oracle/talk``'s, read by
  ``oracle/web`` on demand; only their labels are spelled here.

* **A question answered from the card** (ADR-029 D10, increment 5). Given
  ``prompts``, each waiting question's read by ``oracle/web``, a Needs you
  card waiting on a question the page can answer offers "Answer…", and its
  note is the question's first line, the session's own text, drawn as text;
  a question that cannot be read says so instead.

* **A permission prompt answered from the card** (ADR-029 increment 6). The
  same for a permission prompt: "Answer…" and, as its note, the first line of
  what it asks. :func:`permission_sheet` words the confirm sheet of the
  choice the person tapped, and Settings' Phone rules row counts the
  rules phones added (:func:`phone_rules_row`).

* **A signing request comes first** (ADR-043 increment 2). Given ``signing``,
  ``oracle/signing``'s read as ``oracle/web`` hands it, each open request is
  a card ahead of every other under Needs you, titled with the way it asks
  for, or from the table of the other commands (:data:`_RULINGS`), never by
  the command's own name; the
  read comes back as ``signing``, each request with its screen's words, and
  the passkey's rows pass through for the Settings screen, beside the
  Notifications and Phone rules rows and "Kept for" (:func:`kept_row`).

* **Every row acts or explains, every screen says what is asked** (ADR-043
  increment 6). A Needs you or Problems card with nothing to press ends its
  note with where to act (:data:`_ASKS`, :data:`_WHERE_BY_REASON`); a detail, a
  Conversation and a
  Chain screen carry a first line (:func:`lead`, :func:`_chain_lead`);
  Problems, Working and Idle fold past three cards (``Group.folds``).

* **Open in Terminal** (ADR-042 increment 5). A detail whose window runs where
  a terminal can attach to it offers "Open in Terminal…" with its key
  (``oracle/attach.offer``); :func:`attach_confirm_words` words its sheet.

It imports nothing that runs anything: no ``actions``, no ``webactions``, no
``hosts/``. The table is the design of record's, in
``docs/architecture/oracle-panel.rst``, "Wording".
"""

from __future__ import annotations

import math
import os
import re
import shlex
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from ..core.queue import BLIND_RUNS
from ..core.queue import PROPOSE as ENTRY_PROPOSE
from . import alerts as al
from . import attach as at
from . import chain, deeds
from . import chainview as cv
from .recommend import (
    CLI,
    CLOSE_CLAIMED,
    CLOSE_CWD,
    CLOSE_NEWER,
    CLOSE_NOT_ROOTED,
    CLOSE_OTHER,
    CLOSE_PS,
    CLOSE_RECORDS,
    CLOSE_START,
    RERUN_UNRECORDED,
    RERUN_UNSCOPED,
    RUN,
    TERMINAL,
)
from .scan import ROW_ERROR, ROW_HOST, ROW_SESSION, ROW_WORKTREE, row_key
from .signals import (
    DOCS_GRANTED,
    DOCS_QUEUED,
    ERROR,
    ERROR_RECORD,
    FINISHED,
    GATE_BLOCKED,
    HIGH,
    HOST_GONE,
    INFO,
    INHERITED_ENV,
    LOW,
    MEDIUM,
    ORPHAN_HOST,
    PARKED,
    STALL_ERROR,
    STALL_LIMIT,
    STALLED,
    STRANDED,
    STUCK,
    STUCK_BACKGROUND,
    STUCK_REPORTED,
    STUCK_WINDOW,
    TEARDOWN_PENDING,
    TURN_BACKGROUND,
    TURN_BUSY,
    WAITING,
    WAITING_ANSWERED,
    WAITING_FILED,
    WAITING_INPUT,
    YOUR_TURN,
)
from .startsession import START, find_started

NEEDS = "needs"
PROBLEMS = "problems"
WORKING = "working"
IDLE = "idle"
LEFTOVERS = "leftovers"
#: The screen of this device's own settings, as a row or a link names it.
SETTINGS = "settings"

#: Chip tones: the accent each is drawn in.
TONE_NEEDS = "needs"
TONE_PROBLEM = "problem"
TONE_WORKING = "working"
TONE_IDLE = "idle"

#: Leftover rows shown before "Show N more".
LEFTOVERS_SHOWN = 3

_SEVERITY = {HIGH: 0, MEDIUM: 1, LOW: 2, INFO: 3}


@dataclass(frozen=True)
class Group:
    id: str
    heading: str
    #: The strip's label; ``None`` for a group without a tile.
    tile: str | None
    compact: bool
    #: The signal kinds that put a row here.
    kinds: frozenset[str] = frozenset()
    #: The (kind, cause) pairs that put a row here, ahead of a later group's
    #: kinds: a session that reported it is stuck waits on the user (ADR-043
    #: ruling 12), though ``stuck`` is otherwise a problem.
    causes: frozenset[tuple[str, str]] = frozenset()
    #: Whether past :data:`CARDS_SHOWN` cards the rest fold into "<n> more"
    #: (ADR-043 ruling 15). Needs you does not: what holds an agent is a card
    #: with its action (guideline 2).
    folds: bool = False


GROUPS = (
    Group(NEEDS, "Needs you", "Need you", False,
          frozenset({WAITING, FINISHED, DOCS_GRANTED}), frozenset({(STUCK, STUCK_REPORTED)})),
    Group(PROBLEMS, "Problems", "Problems", False,
          frozenset({ERROR, GATE_BLOCKED, STUCK, STALLED, HOST_GONE, STRANDED}), folds=True),
    Group(WORKING, "Working", "Working", True, folds=True),
    Group(IDLE, "Idle", None, True, folds=True),
)

#: Where to act on what keeps the Mac from serving over HTTPS: the page's own warning
#: and the alerts it holds back say it alike.
_SEE_STATUS = "To see why, run on the Mac: invariant oracle status."

#: The fixed strings: labels, headings and templates. ``{name}`` is filled in.
WORDS: dict[str, str] = {
    "title": "Sessions",
    "doc_title": "({count}) Sessions",
    "app_name": "Session Oracle",
    "app_short_name": "Oracle",
    "live": "Live · updated {age} s ago",
    "stale": "Stale · updated {age} s ago",
    "never": "Stale · not updated yet",
    "refresh": "Refresh now",
    "empty": "Nothing needs you.",
    "leftovers_tile": "Leftovers",
    "details": "Details",
    "back": "Sessions",
    "going_on": "What is going on",
    "next_step": "Suggested next step",
    "more_actions": "More actions",
    "recent": "Recent",
    "technical": "Technical details",
    "command": "Command",
    "copy": "Copy",
    "copy_command": "Copy command",
    "copied": "Copied",
    "exact": "Exact folder and environment",
    "runs_as": "Runs as you on the Mac, without the marks of any Claude window.",
    "masked_env": "  (masked; the session's recorded value is used when it runs)",
    "masked_copy": "# Not runnable as shown, {names} masked: ",
    "cancel": "Cancel",
    "expires": "Nothing happens unless you confirm it. This expires in {time}",
    "expired": "This confirm expired.",
    "look_again": "Look again",
    "this_deletes": "This deletes",
    "this_ends": "This ends",
    "checked_now": "Checked just now",
    "outcome": "What happened",
    "cannot_undo": "This cannot be undone.",
    "exact_command": "Exact command",
    "why": "Why",
    "show_output": "Show full output",
    "done": "Done",
    "close": "Close",
    "loading": "Asking the Mac what would run…",
    "nothing_to_run": "Nothing to run here.",
    "not_run": "Not run: {reason}",
    "confirm_failed": "Could not load the confirm: {error}",
    "unreached": "The action may not have reached the Mac: {error}",
    "refresh_failed": "Refresh failed {count} times in a row ({error}). Retrying.",
    "not_paired_any_more": "This device is not paired any more.",
    # The header's notices in the panel's words (ADR-043 increment 6).
    "unpaired": ("This device is not paired any more, so nothing here is up to date. On the "
                 "Mac, run invariant oracle web pair and open the link it prints."),
    "watcher_off": ("The oracle on the Mac is not keeping this page up to date, so the page "
                    "reads the Mac itself. To fix it, run on the Mac: invariant oracle install."),
    "insecure": ("This page is not over HTTPS, so signing and alerts are off. The Mac has no "
                 f"certificate from Tailscale yet. {_SEE_STATUS}"),
    "see_status": _SEE_STATUS,
    "see_doctor": "To see why, run on the Mac: invariant doctor.",
    "moved": "The page moved to HTTPS. Opening it there.",
    "lost": ("The server restarted and no longer knows this action's result. The Mac's "
             "audit log has it: web/actions.log in the oracle home."),
    "remote_control": "Pick it up from Remote Control on your phone as {name}.",
    "audit_error": "The audit line for its end could not be written: {error}",
    "new_session": "New session…",
    "projects": "Projects",
    # The Settings screen (ADR-043 increment 2, DEC_ADR_043_D4).
    "settings": "Settings",
    # The way to the new app while both pages are served (DEC_ADR_045_D17).
    "new_app": "New app",
    "settings_intro": ("This device's own settings. Nothing here waits for you: leave them "
                       "and nothing changes."),
    # The first line of Settings on a device that lost its alerts (BUG_237), and its end
    # where they can be turned on there; else the reason why not.
    "settings_lost": ("This device stopped getting alerts. If you do nothing, what asks for you "
                      "shows here only when you open this page."),
    "settings_lost_turn": "Turn them on again below.",
    "settings_signing": "Signing",
    "settings_permissions": "Permissions",
    "settings_reviews": "Reviews",
    "reviews_kept": "Kept for {days} days",
    "reviews_kept_line": "Each project sets it with oracle.reviews.days.",
    # A signing request's card and screen (ADR-043 increment 2, DEC_ADR_043_D4).
    "signing_waiting": "Waiting for your signature",
    "signing_signed_chip": "Signed",
    "signing_holds": "The agent that asked is waiting. Nothing is written until you answer.",
    "signing_ruling": "Sign a ruling",
    "signing_way": "{way}: “{rule}”",
    "signing_ruling_does": "Writes what the lines below show, as the command that asked says.",
    "signing_left_soon": "a minute",
    "signature_kicker": "Signature · {project}",
    "signature_does": "What it does",
    "signature_asks_heading": "Who asks, and why",
    "signature_asks": ("An agent working in {project} asks you to sign this as {who}, and "
                       "waits for your answer."),
    "signature_shown": "What you sign",
    "signature_sign": "Sign with your passkey",
    "signature_if_sign": ("If you sign, the command writes what is shown above and the agent "
                          "carries on."),
    "signature_if_decline": ("If you decline, nothing is written: the command stops and the "
                             "agent reads your note."),
    "signature_if_neither": ("If you do neither, nothing is written, and the request ends in "
                             "{left}."),
    # The screen's first line under its chip: what is asked, and what follows
    # doing nothing (guideline 6, DEC_ADR_043_I2).
    "signature_waits": ("The agent that asked is waiting. Nothing is written until you answer, "
                        "and the request ends in {left} if you do not."),
    # Signed rulings (ADR-037 increment 1, DEC_ADR_037_D9).
    "signing_http": "Signing needs the page over HTTPS.",
    "signing_unsupported": "This browser cannot use passkeys.",
    "sign": "Sign…",
    "signing_signed": "Signed. The command writes it now.",
    "signing_passkey": "This device's passkey",
    "signing_passkey_line": "Register a passkey to sign rulings from here.",
    "signing_register": "Register…",
    # The registered signers, named in the passkey row (DEC_ADR_037_S1).
    "signing_registered": "Signs as {names}. Register… adds another device.",
    "signing_signer": "{name} (added {added})",
    # The name is typed inline and the tap creates at once (BUG_175, DEC_ADR_037_B175).
    "signing_name": "Your name, as rulings are given (--by)",
    "signing_name_needed": "Type your name above, then tap Register…",
    "signing_preparing": "Getting the passkey ready. Tap Register… again in a moment.",
    "signing_register_failed": "No passkey was made: {error}",
    "signing_register_line": "invariant guidelines signer add {id}",
    "signing_pending_line": "Run this at a terminal on the Mac to add {name}'s key:",
    "signing_busy": "Waiting for the passkey…",
    "signing_failed": "Not signed: {error}",
    # A further device's key approved by a key of the same name (ADR-037 D12, D15).
    "signing_approve": "Approve…",
    "signing_approve_line": "Approve on a device that signs as {name}, or run this at a "
                            "terminal on the Mac:",
    "signing_approved": "Approved: {name}'s new key signs from now on.",
    "signing_approve_failed": "Not approved: {error}",
    # A ruling's request declined, with no passkey (ADR-037 increment 8, D30).
    "signing_decline": "Decline…",
    "signing_decline_note": "Why, for the agent (optional)",
    "signing_decline_send": "Decline",
    "signing_declined": "Declined. The command stops and the agent reads your note.",
    "signing_decline_failed": "Not declined: {error}",
    # Web push, this device's own setting (ADR-027 increment 4, DEC_ADR_027_D42).
    "notifications": "Notifications",
    "push_title": "Alerts on this device",
    "push_on": ("On: the Mac's alerts and the chain's notices reach this device, never for "
                "a review."),
    "push_on_error": "On, but the last one did not arrive: {error}.",
    "push_off": ("Off. Turn them on to get the Mac's alerts and the chain's notices here, "
                 "never for a review."),
    "push_lost": ("Off: this device stopped getting them. Turn them on again to get the Mac's "
                  "alerts and the chain's notices here."),
    # No paired device gets alerts (BUG_237): a card where one lost them, else a quiet row.
    "alerts_title": "Alerts reach no device",
    "alerts_chip": "Alerts lost",
    "alerts_note": "Lost on {names}.",
    "alerts_note_turn": "Open this page there and turn them on again in Settings.",
    "alerts_lead": ("It needs you to look. If you do nothing, what asks for you shows on this page "
                    "and on the Mac alone."),
    "alerts_said": "The service that brings alerts to {names} ended them.",
    "alerts_on_device": ("Nothing on the Mac can turn them on again: that is done on the "
                         "device."),
    "alerts_event": "Alerts ended on {name}",
    "alerts_step": "Turn alerts on again",
    "alerts_step_says": "Do it on the device that lost them, under Notifications.",
    "alerts_row": "Alerts",
    "alerts_none": "No device gets them.",
    "alerts_none_turn": "Turn them on in Settings.",
    "alerts_off": "You turned them off on every device.",
    "alerts_failing": "The last one did not arrive on {names}.",
    "push_turn_on": "Turn on",
    "push_turn_off": "Turn off",
    "push_busy": "Asking this device…",
    "push_no_extra": ("The Mac cannot send them: invariant's oracle extra is not "
                      "installed there."),
    "push_needs_https": "They need the page over HTTPS, which the Mac is not serving yet.",
    "push_unreadable": "The Mac cannot read where it keeps them.",
    "push_home_screen": "Add this page to your Home Screen, then turn them on from there.",
    "push_unsupported": "This browser cannot receive them.",
    "push_blocked": "This browser blocks them for this page; allow them in its settings.",
    "push_failed": "That did not work: {error}",
    "project_field": "Project",
    "label_field": "Name",
    "prompt_field": "First message (optional)",
    "prompt_hint": "Claude starts with this message. Leave it empty to start without one.",
    "model_field": "Model (optional)",
    "model_hint": "Leave it empty for the default.",
    "exact_start": "Exact command and folder",
    "chain_now": "Now",
    "chain_proposed": "Proposed",
    "chain_queue": "Queue",
    # A proposal's card, its fold row and its Chain screen row (ADR-043 ruling 6, D9, I5).
    "proposal_chip": "Proposed by a session",
    "proposal_chip_queue": "Proposed from the queue",
    "proposal_chip_backlog": "Proposed from the backlog",
    "proposal_note": "Not on the queue. It runs only if you take it.",
    "proposal_held": "It is on the queue, but {project} starts it only when you do.",
    "proposal_no_start": "It cannot start now: {project} is running other work.",
    "proposal_later": "You can start it here once that work ends.",
    "proposal_add": "Add to queue…",
    "proposal_start": "Start now…",
    "proposal_dismiss": "Dismiss…",
    "proposal_more": "{n} more proposals from sessions",
    "proposal_more_one": "1 more proposal from a session",
    "proposal_more_mixed": "{n} more proposals",
    "proposal_more_mixed_one": "1 more proposal",
    # A session's last message (ADR-029 increment 1): its labels, never its text.
    "claude": "Claude",
    "you": "You",
    "last_message": "Last message",
    "show_all": "Show all",
    # A session's conversation (ADR-029 increment 2): its labels, never its text.
    "open_conversation": "Open conversation",
    "conversation": "Conversation",
    "new_messages": "New messages",
    "cut_here": "Cut here: the rest is on the Mac",
    "reading_again": "Reading again…",
    "cant_read_session": "Can't read this session here — use the Mac.",
    "window_gone": "The Claude window is gone.",
    # Sending a message (ADR-029 increment 3): labels, never the text.
    "reply": "Reply…",
    "message_claude": "Message Claude",
    "message_turn_end": "Message Claude — sent when this turn ends",
    "send": "Send",
    "undo": "Undo",
    "stop": "Stop",
    "talk_held": "Sending…",
    "talk_due": "Sending…",
    "talk_queued": "Queued: sent when Claude's turn ends",
    "talk_typed": "Sent · checking",
    "talk_delivered": "Delivered",
    "talk_not_confirmed": "Not confirmed — check the session on the Mac",
    "talk_refused": "Not sent: {reason}",
    "talk_dropped": "Dropped, not delivered",
    "talk_dropped_boot": "Dropped, not delivered: the oracle restarted",
    "talk_dropped_ring": "Dropped, not delivered: too many were queued",
    "talk_unreached": "The message may not have reached the Mac: {error}",
    "talk_alert": "A message from the phone was not confirmed",
    "talk_why_typing": "Someone is typing on the Mac.",
    "talk_why_changed": "The session changed since you looked.",
    "talk_why_gone": "The Claude window is gone.",
    "talk_why_no_tab": ("Send from here works for Terminal windows only. Write to this one "
                        "where it runs."),
    "talk_why_no_claude": "Claude is not running in this window.",
    "talk_why_unreadable": "Can't read this session here — use the Mac.",
    "talk_why_not_allowed": "The Mac did not let the oracle type into Terminal.",
    "talk_why_failed": "The Mac could not type it.",
    "talk_why_menu_command": "This command opens a menu — use it on the Mac.",
    "talk_why_input_mode": ("A message starting with !, # or & is a command to Claude, "
                            "not a message; send it from the Mac."),
    "talk_why_revoked": "This device is not paired any more.",
    "talk_why_ring": "Too many messages are waiting to be sent.",
    "talk_why_ended": "Claude's turn had already ended.",
    "talk_why_asking": "Claude is waiting on a prompt — answer it on the Mac.",
    # Answering a question (ADR-029 increment 5): labels, never the question.
    "answer": "Answer…",
    # The questions a session filed, each opened in the app (BUG_236).
    "answer_nth": "Answer {n}…",
    "asked_more": "And {n} more, under Details.",
    "asked_one": "Claude asked you: {text}",
    "asked_many": "Claude asked you {n} questions.",
    "asked_unread": "Claude asked you a question.",
    "asked_beside": "Its window waits for your answer too: {note}",
    "asked_step_one": "Answer its question",
    "asked_step_many": "Answer its questions",
    "asked_opens_one": "Opens it whole in the new app.",
    "asked_opens_many": "Each opens whole in the new app.",
    "send_answer": "Send answer",
    "other": "Other…",
    "other_placeholder": "Your answer",
    "your_answer": "Your answer",
    "cant_read_question": "Can't read this question here — use the Mac.",
    "cant_read_prompt": "Can't read this prompt here — use the Mac.",
    "talk_why_answered": "Claude is no longer waiting on that question.",
    "talk_why_answer": "That answer does not fit the question.",
    # Answering a permission prompt (ADR-029 increment 6): labels, never the
    # prompt, a choice's words or a rule.
    "permission_asks": "Claude asks to use {tool}",
    "permission_once": "Allow Claude to run this once?",
    "permission_always": "Always allow this?",
    "permission_session": "Allow this for this session?",
    "permission_deny": "Deny this?",
    "permission_in": "In {project} › {title}.",
    "your_choice": "Your choice",
    "adds_rule": "Adds this rule",
    "rule_kept": ("Kept in this project's Claude settings. Listed under Phone rules, "
                  "where you can remove it."),
    "session_kept": "Lasts until this Claude window ends. Nothing is saved.",
    "allow_once": "Allow once",
    "always_allow": "Always allow",
    "allow_session": "Allow for this session",
    "deny": "Deny",
    "talk_why_prompt": "Claude is no longer waiting on that prompt.",
    "talk_why_settings": "The Mac could not read this project's Claude settings.",
    "talk_why_choice": "The sheet was for another choice.",
    "talk_why_no_rule": "No rule appeared in the Mac's settings.",
    "talk_why_rules": "Several rules appeared in the Mac's settings; each is under Phone rules.",
    "talk_why_other_rule": ("A rule of another tool appeared in the Mac's settings; it is "
                            "under Phone rules."),
    "phone_rules": "Phone rules",
    "phone_rules_one": "1 rule added from phones",
    "phone_rules_many": "{n} rules added from phones",
    "phone_rules_intro": ("Every 'always allow' given from a phone. Rules added at the Mac "
                          "are not listed here. Nothing here waits for you: left alone, each "
                          "rule stays."),
    "phone_rules_unreadable": "The phone rules cannot be read: {error}",
    "remove_rule_cancel": "If you cancel, the rule stays and Claude goes on using it.",
    "phone_rule_line": "{project} · from {device} · {date}",
    "remove": "Remove…",
    "remove_rule_title": "Remove this rule?",
    "remove_rule_deletes": "The rule {rule} from {project}'s Claude settings",
    "remove_rule": "Remove rule",
    "rule_removed": "Removed.",
    "rule_gone": "It was already gone from the Mac's settings.",
    "rule_not_removed": "Not removed: {reason}",
    "no_phone_rules": "No rules were added from a phone.",
    "changed_window": "It is another Claude window now.",
    "changed_process": "Claude restarted in it.",
    "changed_terminal": "It moved to another terminal.",
    "changed_turn": "A new turn began.",
    # The reviews (ADR-040 increment 3, DEC_ADR_040_I3; ADR-043 increment 3,
    # DEC_ADR_043_I3): the "Nothing here needs you" list and the Reviews screen.
    "nothing_needs_you": "Nothing here needs you",
    "leftovers_row": "Leftovers",
    "reviews_title": "Reviews",
    "reviews_intro": ("What the agents judged on work that has already landed. Nothing here "
                      "waits for you, and you sign none of it. If a judgement looks wrong, "
                      "overturn it and the work reopens."),
    "reviews_count": "{n} landings in {days} days",
    "reviews_count_one": "1 landing in {days} days",
    "reviews_worth": "{k} worth a look",
    "worth_heading": "Worth a look · {k}",
    "clear_heading": "All clear · {n}",
    "cards_more": "{n} more",  # past three like cards (guideline 4)
    "reviews_kept_here": "Landings are kept here for {days} days.",
    "period_today": "Today",
    "period_yesterday": "Yesterday",
    "period_this_week": "Earlier this week",
    "period_last_week": "Last week",
    "period_week": "Week of {day}",
    "period_line": "{n} landings · every one a pass",
    "period_line_one": "1 landing · it passed",
    "period_line_unjudged": "{n} landings · {m} with no rule to judge",
    "period_line_one_unjudged": "1 landing · no rule to judge",
    "why_overturned": "You overturned 1 verdict",
    "why_overturned_many": "You overturned {n} verdicts",
    "why_fail": "Landed with {n} fail",
    "why_ruling": "Landed under your ruling",
    "note_overturned": "Its follow-up is on the queue and has not landed yet.",
    "note_fail": "A rule did not pass, and the work landed.",
    "note_fail_many": "{n} rules did not pass, and the work landed.",
    "note_ruling": "It landed under your ruling: {rulings}.",
    "ruling_exception": "an exception to a rule",
    "ruling_grant": "an exception for this session",
    "ruling_override": "a step you forced past a check",
    "quiet_unjudged": "{n} landings had no rule to judge.",
    "quiet_unjudged_one": "1 landing had no rule to judge.",
    "quiet_before": ("{n} landed before {day}, when invariant began keeping the landed "
                     "commit."),
    "quiet_after": "{n} landed without their commit kept.",
    "quiet_after_one": "1 landed without its commit kept.",
    "review_commit": "Commit {commit}",
    "review_session": "Session {session}",
    "commit_before_kept": "Landed before {day}, when invariant began keeping the landed commit",
    "commit_not_kept": "The landed commit could not be kept",
    "review_rule": "1 rule judged",
    "review_rules": "{n} rules judged",
    "no_rule_applied": "No rule applied to this change",
    # A landing's own screen (ADR-043 increment 4, DEC_ADR_043_I4).
    "landing_kicker": "{project} · landed {age} ago",
    "landing_kicker_now": "{project} · landed just now",
    "landing_row": "{kicker} · {judged}",
    "landing_fails": "{n} fail",
    "landing_passes": "{n} pass",
    "landing_na": "{n} not applicable",
    "landing_asked": ("Nothing is asked of you here. The work has landed, and nothing changes "
                      "if you do nothing."),
    "landing_ruling": "The work landed under your ruling: {rulings}.",
    "landing_overturned": "{chip}. {note}",
    "landing_gone": "This landing cannot be shown now. Nothing here waits for you.",
    "landing_overturning": ("Overturning files a follow-up with your note and puts it first on "
                            "{project}'s queue. Nothing else changes."),
    "failed_heading": "Did not pass",
    "fail_stands": "A fail cannot be overturned: it already stands against the work.",
    "passed_heading": "Passed · {n}",
    "passed_na_heading": "Passed · {n}, not applicable · {m}",
    "na_heading": "Not applicable · {m}",
    "verdict_na_because": "Does not apply: {why}.",
    "verdict_earlier": "An earlier verdict, judged again since: {status}.",
    "verdict_earlier_note": "An earlier verdict, judged again since: {status}. {note}",
    "judged_again_since": "judged again since",
    # A verdict's status and its rule's id (the user's ruling of 2026-12-11).
    "verdict_pass": "Pass",
    "verdict_fail": "Fail",
    "verdict_na": "Not applicable",
    "review_rule_id": "Rule {rule}",
    "review_rule_titled": "{title}: rule {rule}",
    "reviews_empty": "No landings in the last {days} days.",
    "reviews_unreadable": "The reviews cannot be read: {error}",
    "reviews_project_unreadable": "{project}: the reviews cannot be read: {error}",
    "reviews_ruleset_unreadable": ("{project}: the rules' titles cannot be read, so each rule "
                                   "goes by its id: {error}"),
    "review_judged": "Judged by {agent} on {model}",
    "review_judged_agent": "Judged by {agent}",
    "review_not_stamped": "Not stamped",
    "review_read": "Read: {what}",
    "review_reading": "Reading…",
    "review_failed": "Could not read the verdicts: {error}",
    # Overturn… on a review verdict (ADR-040 increment 4, DEC_ADR_040_I4).
    "review_overturn": "Overturn…",
    "review_overturn_note": "Disagree? Say why, for the session",
    "review_overturn_hint": "1 to 280 characters",
    "review_overturn_empty": "Write why, so the session can act on it.",
    "review_overturned_by": "Overturned by the user",
    # What a session reported, in words (ADR-043 ruling 12).
    "reported_stuck": "It reported that it is stuck",
    "reported_blocked": "It reported that it is blocked",
    "reported_needs": "It reported that it needs you",
    # A session whose docs are free (ADR-043 ruling 13).
    "docs_free": "Tell Claude to go on.",
    "docs_free_mac": "Tell Claude to go on, in its own window on the Mac.",
    # Where to act, ending the note of a card with nothing to press (guideline 1).
    "where_input": "Write it in its own window on the Mac.",
    "where_answer": "Answer it in its own window on the Mac.",
    "where_tests": ("This page cannot re-run these tests. Run them from the session's own "
                    "window on the Mac."),
    "where_unread": ("Fix it on the Mac: Technical details, under Details, says what stops the "
                     "read."),
    "where_step": "This page cannot run it. Details has the command to run on the Mac.",
    "where_else": "Go on with it in its own window on the Mac.",
    # A screen's first line: what is asked, and what doing nothing means (guideline 6).
    "lead_waiting": "Claude waits for you. Nothing more happens here until you answer.",
    "lead_merge": ("It waits for you to merge it. Until you do, its work stays off the main "
                   "branch."),
    "lead_review": ("It waits for you to run the review. Until you do, its work stays off the "
                    "main branch."),
    "lead_docs_free": ("It waits for you to say go on. Until you do, it keeps the docs from "
                       "other sessions."),
    "lead_problem_working": ("Nothing is asked of you while Claude works on it. If you do "
                             "nothing, it goes on."),
    "lead_no_progress": ("It needs you to look. If you do nothing, Claude may go on by itself "
                         "or stay stuck."),
    "lead_problem": "It needs you to look. If you do nothing, it stays as it is.",
    "lead_paused": "Nothing happens here until you resume it. If you leave it, it stays as it is.",
    "lead_merged": "Nothing is asked of you. If you leave it, its folder and branch stay.",
    "lead_docs_queued": "Nothing is asked of you. It takes its turn when the docs are free.",
    "lead_working": "Nothing is asked of you. Claude goes on by itself.",
    "lead_idle": ("Nothing is asked of you, and nothing happens here until you write to "
                  "Claude."),
    "lead_oracle_restarting": "Nothing is asked of you. It restarts itself.",
    "lead_oracle_restart": ("It waits for you to restart it on the Mac. Until you do, it stays "
                            "out of date."),
    "lead_usage": ("If you do nothing, the chain waits for a fresh reading. Go ahead…, on its "
                   "card, lets it go on."),
}

#: The most of a session's last text a card carries; the page shows three
#: lines of it on a full card and one on a compact card or a leftover row.
EXCERPT_CARD_CHARS = 600

#: Past this many characters the detail folds the text behind "Show all"
#: (ADR-029 D11).
EXCERPT_FOLD_CHARS = 1200

#: What is said of a question the user answered while its dialog may still stand; its
#: card and its detail say the same (DEC_ADR_045_B236B).
_STILL_STANDS = ("You answered its question. If its dialog is still open on the Mac, close it there: "
                 "then it goes on.")

#: Each fact's chip, tone and sentence for "What is going on". ``{n}`` is a
#: count and ``{age}`` an age; a sentence with a ``{age}`` it cannot fill uses
#: its second form.
_FACTS: dict[tuple[str, str], tuple[str, str, str, str]] = {
    (WAITING, "permission"): (
        "Waiting for your permission", TONE_NEEDS,
        "Claude asked for permission {age} ago. Answer it here or on the Mac.",
        "Claude asked for permission. Answer it here or on the Mac."),
    (WAITING, "question"): (
        "Waiting for your answer", TONE_NEEDS,
        "Claude asked you a question {age} ago. Answer it here or on the Mac.",
        "Claude asked you a question. Answer it here or on the Mac."),
    (WAITING, WAITING_INPUT): (
        "Waiting for you", TONE_NEEDS,
        "Claude is waiting for your next message.",
        "Claude is waiting for your next message."),
    # Answered in the app, and its dialog is not closed yet (DEC_ADR_045_B236B).
    (WAITING, WAITING_ANSWERED): (
        "Answered", TONE_NEEDS, _STILL_STANDS, _STILL_STANDS),
    # A question filed with `invariant ask` (ADR-045 I8); its sentence is :func:`_asked_says`.
    (WAITING, WAITING_FILED): ("Waiting for your answer", TONE_NEEDS, "", ""),
    (FINISHED, "reviewed"): (
        "Finished, ready to merge", TONE_NEEDS,
        "The review checks passed. It can be merged.", ""),
    (FINISHED, "ready"): (
        "Finished, ready for review", TONE_NEEDS,
        "Its plan is complete and its lane has landed. It is ready for the review checks.",
        ""),
    (ERROR, "tests"): (
        "{n} tests failing", TONE_PROBLEM,
        "The last test run had {n} failures.", "The last test run failed."),
    (GATE_BLOCKED, ""): (
        "Blocked by a check", TONE_PROBLEM,
        "A check refused the last step: {rules}.", "A check refused the last step."),
    (STUCK, ""): (
        "No progress for {age}", TONE_PROBLEM,
        "Claude has been working for {age} with no sign of progress.",
        "Claude has been working with no sign of progress."),
    # Its sentence is what it reported, in words (:func:`_reported`); its card
    # is under Needs you (ADR-043 ruling 12).
    (STUCK, STUCK_REPORTED): ("Stuck", TONE_NEEDS, "", ""),
    # Its sentence is why its window is gone (:func:`_window_gone`, ADR-038 D22).
    (STUCK, STUCK_WINDOW): ("Window gone", TONE_PROBLEM, "", ""),
    (STUCK, STUCK_BACKGROUND): (
        "No progress for {age}", TONE_PROBLEM,
        "Its background work has shown no sign of progress for {age}.",
        "Its background work has shown no sign of progress."),
    (STALLED, ""): (
        "No activity for {age}", TONE_PROBLEM,
        "Nothing has happened in this session for {age}, and it is not waiting on you.",
        "Nothing has happened in this session for hours, and it is not waiting on you."),
    (STALLED, STALL_LIMIT): (
        "Stopped at a usage limit", TONE_PROBLEM,
        ("It stopped at a usage limit and has done nothing for {age}. It can go on once "
         "the limit resets."),
        "It stopped at a usage limit. It can go on once the limit resets."),
    (STALLED, STALL_ERROR): (
        "Stopped on an error", TONE_PROBLEM,
        "Its last turn ended in an error, and nothing has happened for {age}.",
        "Its last turn ended in an error, and nothing has happened since."),
    (ERROR, "degraded"): (
        "A hook failed", TONE_PROBLEM,
        "One of invariant's hooks failed in this session.", ""),
    (ERROR, "scan"): (
        "Cannot read this project", TONE_PROBLEM,
        "invariant cannot read this project's settings.", ""),
    # One session's record the scan could not read, in a project it did read
    # (ADR-043 increment 6).
    (ERROR, ERROR_RECORD): (
        "Cannot read this record", TONE_PROBLEM,
        "invariant cannot read this session's record.", ""),
    (HOST_GONE, ""): (
        "Paused", TONE_IDLE,
        ("Its Claude window closed without saying so, so nothing is happening until you "
         "resume it."), ""),
    (STRANDED, ""): (
        "Its folder is gone", TONE_PROBLEM,
        "The session's folder no longer exists.", ""),
    (YOUR_TURN, ""): (
        "Waiting for your next message", TONE_IDLE,
        "Claude finished its turn and is waiting for you.", ""),
    (PARKED, ""): (
        "Paused", TONE_IDLE,
        "No Claude window is working on it. Resume it to go on.", ""),
    (TEARDOWN_PENDING, ""): (
        "Merged, ready to clean up", TONE_IDLE,
        "It is merged. Its folder and branch can be removed.", ""),
    (DOCS_GRANTED, ""): (
        "Its docs are free, go on", TONE_NEEDS,
        ("The docs it was waiting for are now its own. Tell Claude to go on: it reads "
         "them again before it designs."), ""),
    (DOCS_QUEUED, ""): (
        "Waiting for the docs", TONE_IDLE,
        "Another session is working on the docs it needs. It goes next when they finish.",
        ""),
    (INHERITED_ENV, ""): (
        "Terminal.app needs a restart", TONE_IDLE,
        ("This Claude inherited settings from its Terminal.app that are meant for a "
         "Claude window's own tools, so it may draw white blocks and keep no "
         "transcript. Quit Terminal.app fully and relaunch it from the Dock."), ""),
}

#: The signals whose card reads "Paused": no live host is working on the session.
_PAUSED = frozenset({PARKED, HOST_GONE})

#: A failing-tests chip with no count.
_TESTS_FAILING = "Tests failing"

_RUNNING_CHIP = ("Claude is working", TONE_WORKING)
_RUNNING_SENTENCE = ("Claude is working on it; active {age} ago.", "Claude is working on it.")

#: A host whose turn ended while work it started runs on (BUG_094): what it
#: waits on, one noun per kind (singular, plural), and the sentence.
_BACKGROUND_CHIP = ("Waiting on {work}", "Waiting on background work")
_BACKGROUND_NOUNS = (("agents", ("agent", "agents")),
                     ("commands", ("background command", "background commands")))
_BACKGROUND_SENTENCE = (
    "Claude finished its turn and is waiting on its background work; active {age} ago.",
    "Claude finished its turn and is waiting on its background work.")

#: A gate rule, in plain words. A rule not here is not named.
_RULES = {
    "test.all_pass": "the tests must pass",
    "test.new_test_fails": "a new test must fail first",
    "coverage.meets_floor": "coverage must meet the floor",
    "docs.read_architecture": "the architecture docs must be read first",
    "docs.updated": "the architecture docs must be updated",
    "docs.page_size": "a page of the docs must not get too long",
    "docs.page_level": "a new page of the docs must go in the folder of its level",
    "docs.diagrams_current": "the diagrams must be current",
    "agents.design_agent_ran": "the design agent must run",
    "agents.review_agent_ran": "the review agent must run",
    "privacy.clean": "the privacy check must pass",
    "pipeline.complete": "the pipeline must be finished",
    "session.deliverables_complete": "the session's plan must be complete",
    "store.docs_lock_held": "another session is working on the docs it needs",
}

#: Methodology: (lane, {phase: phrase}). A machine not here has neither.
_LANES: dict[str, tuple[str | None, dict[str, str]]] = {
    "tdd": ("feature", {"designing": "Designing", "red": "Writing tests",
                        "green": "Making tests pass", "refactor": "Tidying up",
                        "reviewing": "In review"}),
    "bugfix": ("bug fix", {"triaging": "Looking at the bug",
                           "reproducing": "Reproducing the bug",
                           "reproduced": "Bug reproduced",
                           "not_reproducible": "Could not reproduce",
                           "fixing": "Fixing a bug", "verifying": "Checking the fix"}),
    "chore": ("chore", {"doing": "Working", "reviewing": "In review"}),
    "spec-first": ("feature", {"designing": "Designing", "specified": "Spec written",
                               "implementing": "Building", "reviewing": "In review"}),
    "docs": ("docs", {"drafting": "Writing docs", "reviewing": "In review"}),
    "docs-project": ("docs", {"drafting": "Writing docs", "reviewing": "In review"}),
    "none": (None, {"working": "Working"}),
}

#: Row titles for the rows that are not sessions.
_TITLES = {
    ROW_HOST: "A Claude window with no session",
    ROW_WORKTREE: "A left-over folder",
    ROW_ERROR: "A record invariant cannot read",
}
_UNNAMED = "Unnamed session"

#: The read's own condition: the oracle is older than the installed invariant
#: (BUG_089). Its card's row key, which no project row can have.
ORACLE_ROW = "oracle|build"
_ORACLE = {
    "kicker": "Session Oracle",
    "title": "The oracle is out of date",
    "restarting": "Restarting",
    "restart": "Restart needed",
    "changed": ("invariant was updated on the Mac after the oracle started. The oracle "
                "restarts itself to catch up, within a minute."),
    "rules": ("The oracle on the Mac is older than the invariant installed there. "
              "Restarting it fixes this; Technical details has the command."),
    "unread_one": "Until then it cannot read 1 project: {names}.",
    "unread": "Until then it cannot read {n} projects: {names}.",
    "note": "Not read: {names}.",
    "restarts_note": ("It restarts itself within a minute. If this is still here after that, "
                      "restart it on the Mac: Details has the command."),
    "restart_note": "Restart it on the Mac: Details has the command.",
    "started": "Started from {started}, installed {installed}",
    "lacks": "Rules this build lacks: {rules}",
    "error": "{project}: {error}",
    "by_hand": ("Restart by hand: invariant oracle install, and invariant oracle install "
                "--web for this page"),
}

#: A waiting card's note where the page has no words of the prompt's own
#: (ADR-029 D45): a permission prompt, or a question it did not read.
_WAITING_NOTE = "Answer it in Claude on your Mac or phone."
_INPUT_NOTE = "Claude is waiting for your next message."
_WINDOW_CLOSED = "Its Claude window closed."

_ACTIVE = ("active {age} ago", "active now")


@dataclass(frozen=True)
class StepWords:
    """A recommended command, in words: the card, the confirm and the deed."""

    button: str
    title: str
    sentence: str
    run: str
    destructive: bool = False
    #: The step ends a process rather than deleting files: its red panel is
    #: "This ends", and its result says what happened (close host).
    ends: bool = False

    @property
    def name(self) -> str:
        return self.title.rstrip("?")


_STEPS = {
    "tests": StepWords(
        "Re-run tests…", "Re-run the tests?",
        "Runs the tests this session last ran in {project}, in its own folder and with "
        "its own settings, and records the result. Nothing is changed or deleted.",
        "Run tests"),
    "gates": StepWords(
        "Show blockers…", "Show what is blocking it?",
        "Lists the checks this session still owes and what clears each. Nothing is changed.",
        "Show blockers"),
    "context": StepWords(
        "Show its instructions…", "Show what the session is being told?",
        "Prints the session's current instructions. Nothing is changed.", "Show"),
    "review": StepWords(
        "Review…", "Run the review checks?",
        "Runs the review checks and marks the session reviewed if they pass. "
        "Nothing is merged.", "Run review"),
    "merge": StepWords(
        "Merge…", "Merge this session?",
        "Merges the session's branch from the main checkout. Its folder and branch stay "
        "until clean-up.", "Merge"),
    "teardown": StepWords(
        "Clean up…", "Remove the folder and branch?",
        "Removes the merged session's folder and branch.", "Remove folder and branch",
        destructive=True),
    "reap": StepWords(
        "Check clean-up…", "See what clean-up would abandon?",
        "Lists the sessions whose folder and branch are both gone. Nothing is changed.",
        "Show"),
    "resume": StepWords(
        "Resume…", "Resume in a new Claude window?",
        "Opens Terminal on your Mac and starts Claude in this session's folder. You can "
        "pick it up from Remote Control on your phone.", "Open window"),
    "resume_force": StepWords(
        "Resume…", "Take over in a new Claude window?",
        "Its last Claude window closed without saying so. Opens Terminal on your Mac and "
        "starts Claude there to take over.", "Open window"),
    "adopt": StepWords(
        "Attach…", "Attach this window to its session?",
        "Binds the open Claude window to the one session here that has none.", "Attach"),
    "doctor": StepWords(
        "Check setup…", "Run invariant's setup check?",
        "Checks this project's hooks and settings. Nothing is changed.", "Run check"),
    "close": StepWords(
        "Close…", "Close this Claude window?",
        "Ends Claude in this window, then closes the Terminal tab. You can reopen the "
        "conversation later with claude --resume.", "Close window",
        destructive=True, ends=True),
}

#: The chain's actions from the phone (ADR-027 increment 3), by
#: ``oracle/chainview``'s action. Their titles and sentences are filled with the
#: entry, its ref, its neighbour, the project and, for a start, what it is
#: about. Every one is the safe sheet: the stall's Retry and Close and a landed
#: window's Close, which ended a window, were withdrawn (ADR-038 D7).
_CHAIN_STEPS = {
    cv.MOVE_UP: StepWords(
        "Move up…", "Move {entry} up?",
        "Puts {entry}, {ref}, before {other}, {other_ref}, in {project}'s queue. Nothing "
        "starts and nothing else moves.", "Move up"),
    cv.MOVE_DOWN: StepWords(
        "Move down…", "Move {entry} down?",
        "Puts {entry}, {ref}, after {other}, {other_ref}, in {project}'s queue. Nothing "
        "starts and nothing else moves.", "Move down"),
    cv.REMOVE: StepWords(
        "Remove…", "Take {entry} off the queue?",
        "Removes {entry}, {ref}, from {project}'s queue, so the chain never starts it. The "
        "work item itself is not touched; queue it again to bring it back.",
        "Remove from queue"),
    cv.START: StepWords(
        "Start…", "Start {what} now?",
        "A new Terminal window on the Mac runs Claude with Remote Control in {project}'s "
        "main folder, on {about}. The chain follows it, and it hands over to the next "
        "queued work when it is done.",
        "Start session"),
    cv.PAUSE: StepWords(
        "Pause chain…", "Pause the chain in {project}?",
        "Nothing more starts in {project} on its own until you resume it. What runs already "
        "goes on.", "Pause chain"),
    cv.RESUME: StepWords(
        "Resume chain…", "Resume the chain in {project}?",
        "Queued work in {project} starts on its own again. Nothing that failed is retried.",
        "Resume chain"),
    # The same command on a chain that is not paused (ADR-038 D19).
    cv.RENEW: StepWords(
        "Resume chain…", "Reopen the {windows} of {entry}?",
        "The chain tries three times more to reopen {them}, on its own conversation. Nothing "
        "that failed is retried.", "Resume chain"),
    cv.GREENLIGHT: StepWords(
        "Go ahead…", "Let the chain go ahead?",
        "The plan's weekly usage cannot be read, so nothing starts on its own. Go ahead "
        "lets every project's chain start queued work until a fresh reading arrives, "
        "which judges again.", "Go ahead"),
}
_CHAIN_STEPS[cv.START_ITEM] = _CHAIN_STEPS[cv.START]
# A proposal's Add to queue… and Dismiss… (ADR-043 ruling 6, D9, I5). Dismiss…
# runs Remove…'s command, so its deed is Remove…'s, as its result names it.
_CHAIN_STEPS[cv.ACCEPT] = StepWords(
    WORDS["proposal_add"], "Add {entry} to the queue?",
    "Makes {entry}, {ref}, an ordinary entry where it stands in {project}'s queue, so the "
    "chain runs it in its turn. Nothing starts now.", "Add to queue")
_CHAIN_STEPS[cv.ADD_ITEM] = StepWords(
    WORDS["proposal_add"], "Add {ref} to the queue?",
    "Puts {about} at the end of {project}'s queue, so the chain runs it in its turn. "
    "Nothing starts now.", "Add to queue")
_CHAIN_STEPS[cv.DISMISS] = StepWords(
    WORDS["proposal_dismiss"], "Dismiss {entry}?",
    "Takes {entry}, {ref}, off {project}'s queue, so it never runs. A work item it came "
    "from stays open on the backlog.", _CHAIN_STEPS[cv.REMOVE].run)

#: Overturn… on a review verdict (ADR-040 D9, increment 4): its confirm and deed.
_OVERTURN_STEP = StepWords(
    "Overturn…", "Overturn the verdict on {title}?",
    "Files a follow-up for {title} in {project} with your note and the verdict's citations, "
    "and queues it at the head, to run on its own. Nothing else changes.", "Overturn")
_STEPS["overturn"] = _OVERTURN_STEP

#: Open in Terminal on a session's detail (ADR-042 D4, increment 5): its button,
#: confirm and deed. ``{window}`` is the name the window is attached by.
_ATTACH_STEP = StepWords(
    "Open in Terminal…", "Open it in Terminal?",
    "Opens a Terminal window on the Mac showing this Claude window ({window}). Closing "
    "that window only detaches it; Claude keeps running.", "Open in Terminal")
_STEPS["attach"] = _ATTACH_STEP

#: ``invariant <words>``: the command's leading words, and its table entry.
_COMMANDS = (
    (("pipeline", "test"), "tests"),
    (("pipeline", "gates"), "gates"),
    (("context",), "context"),
    (("session", "review"), "review"),
    (("session", "merge"), "merge"),
    (("session", "teardown"), "teardown"),
    (("session", "reap", "--dry-run"), "reap"),
    (("session", "adopt"), "adopt"),
    (("doctor",), "doctor"),
    (("oracle", "close-host"), "close"),
    (("guidelines", "verdicts", "overturn"), "overturn"),
    (("oracle", "attach"), "attach"),
)

_PLACE = {
    "worktree": "In {project} › this session's folder",
    "main": "In {project} › main checkout",
    "other": "In {project}",
    "machine": "On the Mac, for every project",
}
#: What a destructive step deletes or ends, by the session's title or the
#: window's project; the exact names are behind the sheet's toggle, as
#: ``names`` (guideline 5).
_DELETES = {
    "folder": "The folder of {title}",
    "branch": "The branch of {title}",
    "claude": "The Claude window in {project}",
    "claude_idle": "The Claude window in {project}, idle {age}",
}
_NAMES = {
    "folder": "Folder {name}",
    "branch": "Branch {name}",
    "window": "Window {id} · process {pid}",
}

#: What a close's "Checked just now" says it verified, and that it will again.
_CHECKED_CLOSE = (
    "No invariant session is using this Claude window",
    "Checked again the moment you press {deed}",
)

_RESULT = {
    "running": "Running…",
    "done": "Done in {seconds} s",
    "opened": "Opened in a new window",
    "failed_exit": "Failed, exit {status}",
    "failed": "Failed",
    "stopped": "{step} · stopped after {seconds} s",
    "unknown_step": "This step",
}

#: Starting a new session (ADR-009 D16): the sheet, its facts and the card.
_START = {
    "title": "Start a new session?",
    "sentence": ("A new Terminal window on the Mac runs Claude with Remote Control in "
                 "{project}'s main folder."),
    "button": "Start session",
    "name": "Remote Control name: {name}",
    "model": "Runs on {model}",
    "windows_none": "No Claude window is open here",
    "windows_one": "1 Claude window already open here",
    "windows": "{n} Claude windows already open here",
    "clean": "Main folder has no uncommitted changes",
    "dirty_one": "Main folder has uncommitted changes (1 file)",
    "dirty": "Main folder has uncommitted changes ({n} files)",
    "dirty_unknown": "Could not tell whether the main folder has uncommitted changes",
    "starting": "Starting…",
    "failed_chip": "Did not start",
    "timeout": ("The window did not appear on the Mac within a minute; check the Mac (a "
                "trust prompt or a login may be waiting)."),
    "opened": ("Claude is running in a new window on the Mac. Pick it up from Remote "
               "Control on your phone as {name}."),
    "sessions_none": "No open session",
    "sessions_one": "1 open session",
    "sessions": "{n} open sessions",
    "paused": " · {n} paused",
}

#: Seconds a started window has to appear in a scan before its card says it
#: did not; and how long a start that failed stays on the overview.
START_APPEARS_WITHIN = 60.0
START_FAILURE_SHOWN = 3600.0

#: A failed job's "Why" (ADR-009 D9). ``said`` and the causes are for a line
#: invariant itself wrote (``invariant: <message>``, the CLI's error line);
#: the rest name no cause, only the exit and the output's last meaningful line.
_WHY = {
    "said": "invariant said: {message}",
    "last": "{headline}. {line}",
    "silent": "{headline}. It printed nothing.",
    "unread": "{headline}. See the full output.",
}

#: invariant's own messages the table words, matched on the message after
#: ``invariant: ``. Each pattern is one ``core/manifest`` raises; an
#: unmatched message is quoted under ``said``, never reworded by a guess.
_OWN_CAUSES = (
    (re.compile(r"discovery for (['\"])(?P<key>.+?)\1 produced nothing\b"),
     ("invariant could not get a value for {key}: its discovery found none, or could "
      "not choose between several.")),
    (re.compile(r"discovery for (['\"])(?P<key>.+?)\1 timed out\b"),
     "invariant ran out of time finding a value for {key}."),
)

#: Why a failing session is offered no "Re-run tests…" (BUG_093), by
#: ``Recommendation.reason``. The detail says it under "What is going on".
_NO_RERUN = {
    RERUN_UNSCOPED: ("The phone does not re-run these tests: no scoped test run is on "
                     "record for this session, and the panel never runs a whole test "
                     "suite. Run its tests from the session's own window."),
    RERUN_UNRECORDED: ("The phone does not re-run these tests yet: the last scoped run "
                       "was recorded before invariant kept the settings it found, so it "
                       "cannot be repeated the same way. Run its tests once from the "
                       "session's own window."),
}

#: Why a live leftover is offered no "Close…" (BUG_099), by
#: ``Recommendation.reason``: the guard its evidence did not satisfy, said on
#: its leftovers row in place of a pill.
_NO_CLOSE = {
    CLOSE_PS: "invariant could not read its process",
    CLOSE_START: "invariant could not read when its process started",
    CLOSE_NEWER: "its process may be a newer one",
    CLOSE_RECORDS: "invariant could not read Claude's process records",
    CLOSE_OTHER: "its process now runs another Claude conversation",
    CLOSE_CWD: "invariant could not read its folder",
    CLOSE_NOT_ROOTED: "it was started outside this project",
    CLOSE_CLAIMED: "a session in another project uses it",
}

_RECENT = {
    "permission": "Claude asked for permission",
    "question": "Claude asked you a question",
    "blocked": "A check refused the last step",
    "degraded": "A hook failed",
    "turn_running": "Claude started working",
    "turn_ended": "Claude finished its turn",
    "plan": "Its plan was updated",
    "job": "{step}: {result}",
}

_TECHNICAL = {
    "session": "Session {id} · state {state}",
    "lane": " · lane {methodology}:{phase}",
    "host": "Host {id} · process id {pid}",
    "host_no_pid": "Host {id} · process id not recorded",
    "host_conflict": "Host {id} · process ids disagree: {pids}",
    "candidate": "{source} {pid} ({liveness})",
    "error": "Error: {error}",
    "docs_held": "Docs lock · holds {unit} · {age}{queue}{stale}",
    "docs_queue": " · queue {sessions}",
    "docs_stale": " · stale: {why}",
    "docs_waiting": "Docs lock · queued for {unit} at position {position} behind {holder}",
    "step_owed": "Step owed · {step} · {count} since {since} · invariant step run {step}",
    "signing_command": "Command · invariant {command}",
    "signing_request": "Request {id} · asks {who}",
    "signing_project": "Project {project}",
}

#: A disputed pid's liveness, as the TUI words it.
_LIVENESS = {True: "alive", False: "gone", None: "unknown"}

_LEFTOVER = {
    "title": "Leftovers",
    "intro": ("Things that outlived their session. None of them needs you; tidy them "
              "when you like. Left alone, they stay as they are."),
    "empty": "Nothing is left over.",
    "hosts": "Claude windows with no session",
    "folders": "Left-over folders",
    "more": "Show {n} more",
    "card_hosts": "{n} Claude windows with no session",
    "card_hosts_one": "1 Claude window with no session",
    "card_folders": "{n} left-over folders",
    "card_folders_one": "1 left-over folder",
    "host_title": "{project} · idle {age}",
    "host_title_now": "{project}",
    "alive": "Still open on the Mac",
    "gone": "Already closed · record only",
    "unknown": "Cannot tell whether it is still open",
    "conflict": "Two processes claim it",
    "unmanaged": "Open, never had a session",
    "active": "Active, no session",
    "no_close": "{state} · cannot close from here: {why}",
    "inherited": " · Terminal.app needs a restart: quit it fully and relaunch it from the Dock",
    "folder_title": "{project} · left-over folder",
    "folder_line": "No session uses it. Technical details has its name.",
    # Technical details, the screen's last block: what a row names no more
    # (guideline 5).
    "tech_window": "{project} · window {id}",
    "tech_folder": "{project} · folder {name} · branch {branch}",
    "tech_folder_detached": "{project} · folder {name} · not on a branch",
}


# -- small readers ---------------------------------------------------------------------


def age_text(seconds: float) -> str:
    """An age, short: ``now``, ``N min``, ``N h`` under two days, then ``N days``."""
    if seconds < 60:
        return "now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min"
    if seconds < 2 * 86400:
        return f"{int(seconds // 3600)} h"
    return f"{int(seconds // 86400)} days"


def _epoch(text: Any) -> float | None:
    if not isinstance(text, str):
        return None
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        return None


def lane_text(methodology: str | None) -> str | None:
    return _LANES.get(methodology or "", (None, {}))[0]


def phase_text(methodology: str | None, state: str | None) -> str | None:
    return _LANES.get(methodology or "", (None, {}))[1].get(state or "")


def step_key(argv: Iterable[str]) -> str | None:
    """What an ``invariant`` command the recommender names goes by; else ``None``."""
    argv = tuple(argv)
    if not argv or argv[0] != CLI:
        return None
    rest = argv[1:]
    if rest[:2] == ("session", "resume"):
        return "resume_force" if "--force" in rest else "resume"
    return next((key for words, key in _COMMANDS if rest[: len(words)] == words), None)


def step_words(argv: Iterable[str]) -> StepWords | None:
    """The words for an ``invariant`` command the recommender names; else ``None``."""
    argv = tuple(argv)
    key = step_key(argv)
    if key is not None:
        return _STEPS[key]
    return _chain_step_words(argv[1:]) if argv and argv[0] == CLI else None


def copy_line(argv: Iterable[str], env: Mapping[str, str] | None,
              masked: Iterable[str] = ()) -> str:
    """The command as one shell line, its pinned variables leading (ADR-009 D5).

    A line with a masked variable is not the command that runs, so it is a
    shell comment that says so: pasted, it runs nothing (BUG_093).
    """
    pinned = [f"{name}={shlex.quote(value)}" for name, value in sorted((env or {}).items())]
    line = " ".join([*pinned, shlex.join(list(argv))])
    hidden = sorted(set(masked) & set(env or {}))
    if hidden:
        return WORDS["masked_copy"].format(names=", ".join(hidden)) + line
    return line


def _current_host(row: dict[str, Any]) -> dict[str, Any] | None:
    hosts = row.get("hosts") or []
    return next((h for h in hosts if h.get("current")), hosts[0] if hosts else None)


def _attention(row: dict[str, Any]) -> dict[str, Any]:
    host = _current_host(row)
    record = host.get("attention") if host else None
    return record if isinstance(record, dict) else {}


def _running(row: dict[str, Any]) -> bool:
    """Whether Claude is working: the document's mid-turn answer, never the
    attention turn on its own, which a missed Stop leaves running (BUG_087).
    Background work its turn left running counts (BUG_094)."""
    return row.get("turn_state") in (TURN_BUSY, TURN_BACKGROUND)


def _background(row: dict[str, Any]) -> bool:
    return row.get("turn_state") == TURN_BACKGROUND


def _background_chip(row: dict[str, Any]) -> str:
    """"Waiting on 1 agent and 2 background commands", from the row's counts."""
    counts = row.get("background") if isinstance(row.get("background"), dict) else {}
    parts = []
    for key, (one, many) in _BACKGROUND_NOUNS:
        n = counts.get(key)
        if isinstance(n, int) and not isinstance(n, bool) and n > 0:
            parts.append(f"{n} {one if n == 1 else many}")
    if not parts:
        return _BACKGROUND_CHIP[1]
    return _BACKGROUND_CHIP[0].format(work=" and ".join(parts))


def _signals(row: dict[str, Any]) -> list[dict[str, Any]]:
    return [s for s in row.get("signals") or [] if isinstance(s, dict)]


def _fact(signal: dict[str, Any]) -> tuple[str, str, str, str] | None:
    kind, cause = signal.get("kind", ""), signal.get("cause") or ""
    return _FACTS.get((kind, cause)) or _FACTS.get((kind, ""))


#: What a session reported, by its report's outcome (ADR-038 D9), in words:
#: never the outcome's own name (guideline 5).
_REPORTED = {"stuck": "reported_stuck", "blocked": "reported_blocked",
             "needs-user": "reported_needs"}


def _reported(row: Mapping[str, Any]) -> str:
    """What a session that reported it is stuck said: "It reported that it
    needs you: <note>", or the first part and a full stop without a note."""
    report = row.get("report") if isinstance(row.get("report"), Mapping) else {}
    said = WORDS[_REPORTED.get(str(report.get("outcome") or ""), "reported_stuck")]
    note = report.get("note")
    return f"{said}: {note}" if isinstance(note, str) and note else f"{said}."


#: Why a chained job has no window, by the chain's own reason
#: (``oracle/chain.LOST_WORDS``'s keys), each ending in what happens next or
#: where to act (ADR-038 D22). A new reason is a new entry.
_LOST = {
    "again": ("Its Claude window closed before the work was done. The chain reopens it by "
              "itself in a few minutes; pause the chain to keep it closed."),
    "paused": ("Its Claude window closed before the work was done. It is reopened once you "
               "resume the chain."),
    "spent": ("Its Claude window closed, and three tries to reopen it did not hold. Resume "
              "the chain on its Chain screen to have it tried again."),
    "no_conversation": ("Its Claude window closed, and there is no conversation to reopen. On "
                        "the Mac, resume the session in a new window."),
    "no_hand": ("Its Claude window closed, and the Mac cannot open one for it. On the Mac, "
                "resume the session in a new window."),
    "succeeded": ("Its Claude window closed, and its work was started again after it. On the Mac, "
                  "resume the session in a new window."),
    "beside": ("Its window is on another conversation, or another window is open in its "
               "folder. On the Mac, go on in that window or close it."),
    "unknown": ("invariant cannot tell whether its window is still open. Look on the Mac: if "
                "it is closed, resume the session in a new window."),
    "unstarted": ("invariant cannot tell whether its window is still open, and its work never "
                  "started. Close that window on the Mac and it goes back on the queue."),
}


def _window_gone(row: Mapping[str, Any]) -> str:
    """Why the row's job has no window, and where to act (:data:`_LOST`)."""
    lost = row.get("lost") if isinstance(row.get("lost"), Mapping) else {}
    return _LOST.get(str(lost.get("why") or ""), _LOST["unknown"])


def _alerting(row: dict[str, Any]) -> bool:
    return any(s.get("alert") for s in _signals(row))


# -- grouping --------------------------------------------------------------------------


def group_of(row: dict[str, Any]) -> str:
    """The first group whose rule holds for ``row`` (ADR-009 D2)."""
    if row.get("kind") in (ROW_HOST, ROW_WORKTREE) and not _alerting(row):
        return LEFTOVERS
    kinds = {s.get("kind") for s in _signals(row)}
    pairs = {(s.get("kind"), s.get("cause") or "") for s in _signals(row)}
    for group in GROUPS:
        if kinds & group.kinds or pairs & group.causes:
            return group.id
    if row.get("kind") == ROW_ERROR:
        return PROBLEMS
    return WORKING if _running(row) else IDLE


def _rank(row: dict[str, Any], group: str) -> int:
    found = next((g for g in GROUPS if g.id == group), None)
    kinds = found.kinds if found else frozenset()
    causes = found.causes if found else frozenset()
    ranks = [_SEVERITY.get(s.get("severity"), len(_SEVERITY))
             for s in _signals(row)
             if not kinds or s.get("kind") in kinds
             or (s.get("kind"), s.get("cause") or "") in causes]
    return min(ranks, default=len(_SEVERITY))


def _since(row: dict[str, Any], now: float) -> float | None:
    """When the row's condition began, if a recorded time says so."""
    record = _attention(row)
    kinds = {s.get("kind"): s for s in _signals(row)}
    waiting = record.get("waiting") if isinstance(record.get("waiting"), dict) else None
    if WAITING in kinds and waiting:
        return _epoch(waiting.get("since"))
    blocked = record.get("blocked") if isinstance(record.get("blocked"), dict) else None
    if GATE_BLOCKED in kinds and blocked:
        return _epoch(blocked.get("since"))
    if (STUCK in kinds or STALLED in kinds) and row.get("last_activity"):
        return row["last_activity"]
    degraded = record.get("degraded") if isinstance(record.get("degraded"), dict) else None
    if ERROR in kinds and degraded:
        return _epoch(degraded.get("since"))
    return None


# -- words for one row -----------------------------------------------------------------


def plain_name(name: str, sid: str) -> str:
    """A session's name as a title: without its trailing id, its dashes and
    underscores spaces, its first letter upper case; empty for no name."""
    if name and sid and name.endswith(sid):
        name = name[: -len(sid)]
    name = re.sub(r"[-_\s]+", " ", name).strip()
    return name[0].upper() + name[1:] if name else ""


def session_title(name: str | None, sid: str, task: str | None) -> str:
    """A session's title, on its card and on its landing alike: its name
    without its id, else its pipeline's task, else "Unnamed session"; never
    its id (guideline 5)."""
    return plain_name(name or "", sid) or (task or "").strip() or _UNNAMED


def _title(row: dict[str, Any]) -> str:
    kind = row.get("kind")
    if kind in _TITLES:
        return _TITLES[kind]
    return session_title(row.get("name"), row.get("session_id") or "",
                         (row.get("pipeline") or {}).get("task"))


def _phase(row: dict[str, Any]) -> str | None:
    pipe = row.get("pipeline")
    if not pipe or pipe.get("terminal"):
        return None
    return phase_text(pipe.get("methodology"), pipe.get("state"))


def _tests_failed(row: dict[str, Any]) -> int | None:
    last = (row.get("pipeline") or {}).get("last_test") or {}
    failed = last.get("failed")
    return failed if isinstance(failed, int) and failed > 0 else None


def _known_rules(row: dict[str, Any]) -> list[str]:
    blocked = _attention(row).get("blocked")
    rules = blocked.get("rules") if isinstance(blocked, dict) else None
    return [_RULES[r] for r in sorted(rules or []) if r in _RULES]


def _stuck_age(row: dict[str, Any], now: float) -> str | None:
    last = row.get("last_activity")
    return age_text(now - last) if isinstance(last, (int, float)) and now - last >= 60 else None


def _fill(signal: dict[str, Any], row: dict[str, Any], now: float, which: int) -> str | None:
    """A fact's chip (``which`` 0) or sentence (2), filled from the row; else ``None``."""
    fact = _fact(signal)
    if fact is None:
        return None
    kind = signal.get("kind")
    ask = _ASKS.get((kind, signal.get("cause") or ""))
    if which == 2 and ask is not None and ask.sentence is not None:
        return ask.sentence(row)
    values: dict[str, Any] = {}
    if kind == ERROR and signal.get("cause") == "tests":
        values["n"] = _tests_failed(row)
    elif kind == GATE_BLOCKED:
        rules = _known_rules(row)
        values["rules"] = ", ".join(rules) if rules else None
    elif kind in (STUCK, STALLED):
        values["age"] = _stuck_age(row, now)
    elif kind == WAITING:
        since = _since(row, now)
        values["age"] = age_text(now - since) if since is not None else None
    text = fact[which]
    if any(values.get(name) is None for name in re.findall(r"\{(\w+)\}", text)):
        if which == 0:
            return _TESTS_FAILING if kind == ERROR else text.replace(" for {age}", "")
        return fact[3] or text
    return text.format(**values)


def _chips(row: dict[str, Any], now: float, aged: bool = False) -> list[dict[str, str]]:
    chips: list[dict[str, str]] = []
    for signal in _signals(row):
        fact = _fact(signal)
        text = _fill(signal, row, now, 0)
        if fact is None or text is None:
            continue
        if aged and signal.get("kind") in (WAITING, GATE_BLOCKED, ERROR):
            since = _since(row, now)
            if since is not None and now - since >= 60:
                text = f"{text} {age_text(now - since)}"
        chips.append({"text": text, "tone": fact[1]})
    if _background(row):
        chips.append({"text": _background_chip(row), "tone": TONE_WORKING})
    elif _running(row):
        chips.append({"text": _RUNNING_CHIP[0], "tone": _RUNNING_CHIP[1]})
    seen: set[str] = set()
    return [c for c in chips if not (c["text"] in seen or seen.add(c["text"]))]


def _active(row: dict[str, Any], now: float) -> str | None:
    last = row.get("last_activity")
    if not isinstance(last, (int, float)):
        return None
    age = now - last
    return _ACTIVE[1] if age < 60 else _ACTIVE[0].format(age=age_text(age))


def _sentences(row: dict[str, Any], now: float) -> list[str]:
    # What it asks the user is said first, so nothing else crowds it out (BUG_236).
    said: list[str] = [_asked_says(row)] if row.get(ASKED) else []
    for signal in _signals(row):
        text = _fill(signal, row, now, 2)
        if text and text not in said:
            said.append(text)
    if _running(row):
        sentence = _BACKGROUND_SENTENCE if _background(row) else _RUNNING_SENTENCE
        last = row.get("last_activity")
        if isinstance(last, (int, float)):
            said.append(sentence[0].format(age=age_text(now - last)))
        else:
            said.append(sentence[1])
    return said[:3]


def _waiting(row: dict[str, Any]) -> bool:
    return any(s.get("kind") == WAITING for s in _signals(row))


def _waiting_input(row: dict[str, Any]) -> bool:
    """Waiting on the person with no question or permission prompt recorded:
    the Needs you row that offers "Reply…" (ADR-029 D10, increment 3)."""
    return any(s.get("kind") == WAITING and s.get("cause") == WAITING_INPUT
               for s in _signals(row))


def _runnable(row: dict[str, Any]) -> StepWords | None:
    """The row's step words, when the step is one the panel offers a button for."""
    advice = row.get("recommendation") or {}
    if advice.get("kind") not in (RUN, TERMINAL) or _waiting(row):
        return None
    return step_words(advice.get("argv") or ())


def _waiting_prompt(row: dict[str, Any]) -> bool:
    """Waiting on a prompt the page answers: a question (ADR-029 increment 5)
    or a permission prompt (increment 6)."""
    return any(s.get("kind") == WAITING and s.get("cause") in _PROMPT_CAUSES
               for s in _signals(row))


#: The waiting causes whose prompt the page reads and answers.
_PROMPT_CAUSES = ("question", "permission")


def _note(row: dict[str, Any], prompt: Mapping[str, Any] | None = None) -> str | None:
    """A card's note: its ask's words (:data:`_ASKS`), else that its window
    closed and its phase."""
    ask = _ask(row)
    if ask is not None:
        return ask.note(row, prompt)
    parts = []
    kinds = {s.get("kind") for s in _signals(row)}
    if kinds & _PAUSED:
        parts.append(_WINDOW_CLOSED)
    phase = _phase(row)
    if phase:
        parts.append(f"{phase}.")
    return " ".join(parts) or None


def _has(row: Mapping[str, Any], kind: str, cause: str | None = None) -> bool:
    """Whether ``row`` carries the signal ``kind``, of ``cause`` when one is named."""
    return any(s.get("kind") == kind and (cause is None or (s.get("cause") or "") == cause)
               for s in _signals(dict(row)))


#: A row's own key for what its session asked and still waits on, as :func:`view`
#: is handed it: each question's ``text``, and where the app ``opens`` it or ``None``.
ASKED = "asked"
#: How many of them a card names and has a button for; its Details has them all.
ASKED_SHOWN = 3


def _asked_note(row: Mapping[str, Any], prompt: Mapping[str, Any] | None = None) -> str:
    """What a session's filed questions ask (BUG_236), numbered as their buttons
    are; with no screen to open them, or none read, where to answer."""
    asked = row.get(ASKED) or []
    said = [f"{n}. {one['text']}" if len(asked) > 1 else one["text"]
            for n, one in enumerate(asked[:ASKED_SHOWN], start=1)]
    if len(asked) > ASKED_SHOWN:
        said.append(WORDS["asked_more"].format(n=len(asked) - ASKED_SHOWN))
    if not _asked_links(row):
        said.append(WORDS["where_answer"])
    return " ".join(said)


def _asked_says(row: Mapping[str, Any]) -> str:
    """What a session's filed questions ask, each in its own words, for "What is
    going on": all of them, numbered as their buttons are."""
    asked = row.get(ASKED) or []
    if not asked:
        said = WORDS["asked_unread"]
    elif len(asked) == 1:
        said = WORDS["asked_one"].format(text=asked[0]["text"])
    else:
        said = " ".join([WORDS["asked_many"].format(n=len(asked)), *(
            f"{n}. {one['text']}" for n, one in enumerate(asked, start=1))])
    return said if _asked_links(row) else f"{said} {WORDS['where_answer']}"


def _asked_links(row: Mapping[str, Any]) -> list[dict[str, str]]:
    """The button of each filed question that opens somewhere, in the order asked."""
    asked = row.get(ASKED) or []
    return [{"text": WORDS["answer_nth"].format(n=n) if len(asked) > 1 else WORDS["answer"],
             "href": one["opens"]} for n, one in enumerate(asked, start=1) if one.get("opens")]


def _asked_step(row: Mapping[str, Any]) -> dict[str, Any] | None:
    """The step a detail suggests to a user who is asked: a button for each question."""
    links = _asked_links(row)
    if not links:
        return None
    many = "many" if len(links) > 1 else "one"
    return _way_step(WORDS[f"asked_step_{many}"], WORDS[f"asked_opens_{many}"], links)


def _way_step(name: str, sentence: str, links: list[dict[str, str]]) -> dict[str, Any]:
    """A suggested step that runs no command and so has none to copy: its ways lead
    to a screen (``links``)."""
    return {"name": name, "sentence": sentence, "button": None, "copy": None, "links": links}


def _prompt_note(row: Mapping[str, Any], prompt: Mapping[str, Any] | None) -> str:
    """A waiting prompt's note: its first line as the page read it, that it
    cannot be read, or, unread, where to answer it (ADR-029 D45)."""
    if prompt is None:
        return _WAITING_NOTE
    text = prompt.get("text")
    return text if isinstance(text, str) and text else WORDS["cant_read_prompt"]


@dataclass(frozen=True)
class Ask:
    """What a card asks of the user, for one signal: its note's words, whether
    it offers Reply…, whether its step is withheld from the card (the step
    stays the detail's), and, with nothing to press, where to act (``where``,
    appended to the note) or the sentence that replaces the note (``alone``)."""

    note: Callable[[Mapping[str, Any], Mapping[str, Any] | None], str]
    reply: bool = False
    withhold_step: bool = False
    where: str | None = None
    alone: str | None = None
    #: Whether the note itself says where to act, so nothing is appended.
    says_where: bool = False
    #: The sentence its detail says under "What is going on", where the facts
    #: table's own would not say it (a stuck report's words); ``None`` keeps it.
    sentence: Callable[[Mapping[str, Any]], str] | None = None
    #: How its note is led in after filed questions, by its words' key; ``None``
    #: where the note says by itself what waits.
    beside: str | None = None


#: Each signal that waits on the user's word, by kind and cause, in the order
#: a card takes the first its row carries (ADR-029 D10, D45; ADR-043 rulings
#: 12 and 13). A new kind of ask is a new entry here, never a branch. The filed
#: questions are last: a card says them beside whatever else it asks (BUG_236).
_ASKS: dict[tuple[str, str], Ask] = {
    (WAITING, "permission"): Ask(_prompt_note, where="where_answer", beside="asked_beside"),
    (WAITING, "question"): Ask(_prompt_note, where="where_answer", beside="asked_beside"),
    (WAITING, WAITING_INPUT): Ask(lambda row, prompt: _INPUT_NOTE, reply=True,
                                  where="where_input"),
    (WAITING, WAITING_ANSWERED): Ask(lambda row, prompt: _STILL_STANDS, says_where=True),
    (WAITING, ""): Ask(lambda row, prompt: _WAITING_NOTE),
    (STUCK, STUCK_REPORTED): Ask(lambda row, prompt: _reported(row), reply=True,
                                 withhold_step=True, where="where_answer",
                                 sentence=_reported),
    (STUCK, STUCK_WINDOW): Ask(lambda row, prompt: _window_gone(row), withhold_step=True,
                               says_where=True, sentence=_window_gone),
    (DOCS_GRANTED, ""): Ask(lambda row, prompt: WORDS["docs_free"], reply=True,
                            alone="docs_free_mac"),
    (WAITING, WAITING_FILED): Ask(_asked_note, says_where=True, sentence=_asked_says),
}


def _ask(row: Mapping[str, Any]) -> Ask | None:
    """The first ask of :data:`_ASKS` the row's signals carry; ``None`` for none."""
    return next((ask for (kind, cause), ask in _ASKS.items() if _has(row, kind, cause)),
                None)


#: Notes that already say where to act: a prompt that cannot be read, and one
#: the page did not read.
_SAYS_WHERE = frozenset({_WAITING_NOTE, WORDS["cant_read_prompt"]})

#: Where to act, for a card with nothing to press and no ask of its own to
#: say it, its words appended to the note (guideline 1): by why its step offers
#: nothing to run, then by the kind of row; else a step the page may not run,
#: else its own window.
_WHERE_BY_REASON = {RERUN_UNSCOPED: "where_tests", RERUN_UNRECORDED: "where_tests"}
_WHERE_BY_ROW = {ROW_ERROR: "where_unread"}
_WHERE_STEP = ("where_else", "where_step")


def _where(row: dict[str, Any], note: str | None, words: StepWords | None,
           ask: Ask | None) -> str | None:
    """A card's note with where to act said last, when it has nothing to press:
    its ask's sentence in place of the note, or its ask's where, or the words
    :data:`_WHERE_BY_REASON`, :data:`_WHERE_BY_ROW` and :data:`_WHERE_STEP`
    give. A note that already says where is kept."""
    if ask is not None and ask.alone:
        return WORDS[ask.alone]
    if note in _SAYS_WHERE or (ask is not None and ask.says_where):
        return note
    key = ((ask.where if ask is not None else None)
           or _WHERE_BY_REASON.get((row.get("recommendation") or {}).get("reason") or "")
           or _WHERE_BY_ROW.get(row.get("kind") or "")
           or _WHERE_STEP[words is not None])
    return " ".join(part for part in (note, WORDS[key]) if part)


def _card(row: dict[str, Any], project: str, group: str, now: float,
          acting: bool, title: str | None = None,
          excerpt: Mapping[str, Any] | None = None, reply: bool = False,
          prompt: Mapping[str, Any] | None = None) -> dict[str, Any]:
    since = _since(row, now)
    words = _runnable(row)
    card: dict[str, Any] = {
        "row": row_key(row),
        "project": project,
        "title": title or _title(row),
        "chips": _chips(row, now),
        "age": age_text(now - since) if since is not None else "",
        "excerpt": _card_excerpt(excerpt),
    }
    if group in (WORKING, IDLE):
        phase, active = _phase(row), _active(row, now)
        if phase and active:
            card["line"] = f"{phase} · {active}"
        else:
            line = phase or active or ""
            card["line"] = line[:1].upper() + line[1:]
        return card
    # A row waiting for the user's word (input, a stuck report, docs free)
    # offers "Reply…", and one waiting on a question or a permission prompt
    # the page read offers "Answer…"; each opens its conversation (ADR-029
    # D10, ADR-043 rulings 12 and 13). One waiting on a prompt that cannot be
    # read has no buttons (ADR-009 D8): the card opens. Which offers Reply…,
    # and whose step stays in the detail, is its ask's (:data:`_ASKS`).
    ask = _ask(row)
    card["reply"] = ({"text": WORDS["reply"]}
                     if reply and ask is not None and ask.reply else None)
    readable = prompt is not None and isinstance(prompt.get("text"), str) and prompt["text"]
    # Each question it filed opens in the app, whatever else the row asks (BUG_236),
    # and no other button has the name of one of theirs.
    card["links"] = _asked_links(row)[:ASKED_SHOWN]
    card["answer"] = ({"text": WORDS["conversation" if card["links"] else "answer"]}
                      if reply and readable and _waiting_prompt(row) else None)
    if card["reply"] is not None or (ask is not None and ask.withhold_step):
        words = None
    card["button"] = {"text": words.button} if acting and words else None
    card["tap"] = (_waiting(row) and card["reply"] is None and card["answer"] is None
                   and not card["links"])
    card["note"] = _note(row, prompt)
    if card["button"] is None and card["reply"] is None and card["answer"] is None:
        card["note"] = _where(row, card["note"], words, ask)
    if row.get(ASKED) and ask is not _ASKS[(WAITING, WAITING_FILED)]:
        card["note"] = _asked_beside(row, card["note"], ask)
    return card


def _asked_beside(row: Mapping[str, Any], note: str | None, ask: Ask | None) -> str:
    """The note of a card that waits for something beside its filed questions: what
    they ask, then what it says of the rest."""
    if note and ask is not None and ask.beside:
        note = WORDS[ask.beside].format(note=note)
    return " ".join(part for part in (_asked_note(row), note) if part)


# -- a screen's first line (ADR-043 increment 6, guideline 6) ----------------------------

#: A detail's first line, by the first signal that holds: its kind, its cause
#: (``None`` for any), and the words while Claude works on it and while it does
#: not. A row with none of these is working or idle.
_LEADS: tuple[tuple[str, str | None, str, str], ...] = (
    (WAITING, None, "lead_waiting", "lead_waiting"),
    (STUCK, STUCK_REPORTED, "lead_waiting", "lead_waiting"),
    (FINISHED, "reviewed", "lead_merge", "lead_merge"),
    (FINISHED, "ready", "lead_review", "lead_review"),
    (DOCS_GRANTED, None, "lead_docs_free", "lead_docs_free"),
    (ERROR, "tests", "lead_problem_working", "lead_problem"),
    (GATE_BLOCKED, None, "lead_problem_working", "lead_problem"),
    (STUCK, STUCK_WINDOW, "lead_paused", "lead_paused"),
    (STUCK, None, "lead_no_progress", "lead_no_progress"),
    (STALLED, None, "lead_no_progress", "lead_no_progress"),
    (HOST_GONE, None, "lead_paused", "lead_paused"),
    (ERROR, None, "lead_problem", "lead_problem"),
    (STRANDED, None, "lead_problem", "lead_problem"),
    (TEARDOWN_PENDING, None, "lead_merged", "lead_merged"),
    (PARKED, None, "lead_paused", "lead_paused"),
    (DOCS_QUEUED, None, "lead_docs_queued", "lead_docs_queued"),
)


def lead(row: dict[str, Any]) -> str:
    """The first line of a row's detail and its Conversation: whether anything
    is asked of the user, and what follows doing nothing (guideline 6)."""
    running = _running(row)
    for kind, cause, busy, still in _LEADS:
        if _has(row, kind, cause):
            return WORDS[busy if running else still]
    return WORDS["lead_working" if running else "lead_idle"]


# -- a live window's last message (ADR-029 increment 1) ---------------------------------


def excerpt_hosts(document: Mapping[str, Any]) -> dict[str, str]:
    """Each row key to the host id its last message is read from.

    A session row's and an orphan host row's window, the one ``current``
    names, else its first, while it is alive. A gone window, or one whose
    liveness is not known, is not read.
    """
    found: dict[str, str] = {}
    for project in document.get("projects", []):
        for row in project.get("rows", []):
            if row.get("kind") not in (ROW_SESSION, ROW_HOST):
                continue
            host = _current_host(row) or {}
            host_id = host.get("host_session_id")
            if host.get("alive") is True and isinstance(host_id, str) and host_id:
                found[row_key(row)] = host_id
    return found


def _claude_text(excerpt: Mapping[str, Any] | None) -> str | None:
    text = (excerpt or {}).get("claude")
    return text if isinstance(text, str) and text else None


def _card_excerpt(excerpt: Mapping[str, Any] | None) -> str | None:
    """The start of Claude's last text, for a card or a row; ``None`` without one."""
    text = _claude_text(excerpt)
    return text[:EXCERPT_CARD_CHARS] if text else None


def _last_message(excerpt: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The detail's "Last message": the prompt, Claude's text, and its fold."""
    text = _claude_text(excerpt)
    if text is None:
        return None
    you = (excerpt or {}).get("you")
    head = (text[:EXCERPT_FOLD_CHARS].rstrip() + "…"
            if len(text) > EXCERPT_FOLD_CHARS else None)
    return {"claude": text, "you": you if isinstance(you, str) and you else None,
            "head": head}


def conversation_head(document: Mapping[str, Any], key: str) -> dict[str, Any] | None:
    """The Conversation screen's kicker, title and chips for the row ``key``.

    ``None`` when the document has no such row. The turns under it are
    ``oracle/talk``'s; this names only whose they are (ADR-029 increment 2).
    """
    now = float(document.get("now") or 0.0)
    for project in document.get("projects", []):
        name = (project.get("project") or {}).get("name", "")
        for row in project.get("rows", []):
            if row_key(row) == key:
                return {"kicker": f"{name} · {WORDS['conversation']}", "title": _title(row),
                        "chips": _chips(row, now, aged=True), "lead": lead(row)}
    return None


# -- the detail view -------------------------------------------------------------------


def _step(row: dict[str, Any], project: str, acting: bool) -> dict[str, Any] | None:
    advice = row.get("recommendation") or {}
    if advice.get("kind") not in (RUN, TERMINAL):
        return None
    words = step_words(advice.get("argv") or ())
    if words is None:
        return None
    return {
        "name": words.name,
        "sentence": words.sentence.format(project=project),
        "button": {"text": words.button} if acting and not _waiting(row) else None,
        "copy": copy_line(advice.get("argv") or (), advice.get("env"),
                          advice.get("masked") or ()),
    }


def _attach(row: dict[str, Any], acting: bool) -> dict[str, str] | None:
    """A detail's "Open in Terminal…" and its key, where the page may act and
    the row's window is attachable; a row waiting on a prompt too, since the
    Mac's window is where that prompt is answered (ADR-042 increment 5)."""
    key = at.offer(row) if acting else None
    return {"text": _ATTACH_STEP.button, "row": key} if key else None


def _job_step(job: Mapping[str, Any]) -> str:
    """The deed a job did, as its result and "Recent" name it."""
    if job.get("kind") == START:
        return _START["button"]
    words = step_words(job.get("argv") or ())
    return words.run if words else _RESULT["unknown_step"]


def result_words(job: Mapping[str, Any]) -> dict[str, str]:
    """A job's outcome in words: the headline, the line under it, and its tone."""
    name = _job_step(job)
    if job.get("state") != "done":
        return {"headline": _RESULT["running"], "line": name, "tone": "running"}
    seconds = max(1, math.ceil(float(job.get("elapsed") or 0)))
    terminal = job.get("kind") in (TERMINAL, START)
    if job.get("ok"):
        headline = _RESULT["opened"] if terminal else _RESULT["done"].format(seconds=seconds)
        return {"headline": headline, "line": name, "tone": "ok"}
    status = job.get("status")
    headline = (_RESULT["failed_exit"].format(status=status) if status is not None
                else _RESULT["failed"])
    return {"headline": headline,
            "line": _RESULT["stopped"].format(step=name, seconds=seconds), "tone": "failed"}


def why_words(status: int | None, own: str | None, last: str | None, printed: bool) -> str:
    """A failed job's one-line reason, from what its output states (ADR-009 D9).

    ``own`` is the message of the line invariant wrote (``invariant: …``), if
    any; ``last`` the output's last meaningful line; ``printed`` whether it
    printed anything at all. Those are ``webactions.evidence``'s. A cause is
    named only from ``own``; anything else is the exit and ``last``.
    """
    if own:
        for pattern, sentence in _OWN_CAUSES:
            found = pattern.match(own)
            if found:
                return sentence.format(key=found["key"])
        return _WHY["said"].format(message=own)
    headline = (_RESULT["failed_exit"].format(status=status) if status is not None
                else _RESULT["failed"])
    if last:
        return _WHY["last"].format(headline=headline, line=last)
    return _WHY["unread" if printed else "silent"].format(headline=headline)


def _recent(row: dict[str, Any], key: str, jobs: Iterable[Mapping[str, Any]]) -> list[dict]:
    record = _attention(row)
    events: list[dict[str, Any]] = []

    def add(text: str, at: float | None) -> None:
        if at is not None:
            events.append({"text": text, "at": at})

    waiting = record.get("waiting") if isinstance(record.get("waiting"), dict) else {}
    if waiting.get("kind") in ("permission", "question"):
        add(_RECENT[waiting["kind"]], _epoch(waiting.get("since")))
    for name in ("blocked", "degraded"):
        part = record.get(name)
        if isinstance(part, dict):
            add(_RECENT[name], _epoch(part.get("since")))
    if record.get("turn") in ("running", "ended"):
        add(_RECENT[f"turn_{record['turn']}"], _epoch(record.get("turn_since")))
    if isinstance(row.get("plan_touched"), (int, float)):
        add(_RECENT["plan"], row["plan_touched"])
    for job in jobs:
        if job.get("row") == key and isinstance(job.get("started"), (int, float)):
            add(_RECENT["job"].format(step=_job_step(job), result=result_words(job)["headline"]),
                job["started"])
    return sorted(events, key=lambda e: -e["at"])


def _technical(row: dict[str, Any]) -> dict[str, Any]:
    lines = []
    if row.get("session_id"):
        line = _TECHNICAL["session"].format(id=row["session_id"], state=row.get("state"))
        pipe = row.get("pipeline")
        if pipe:
            line += _TECHNICAL["lane"].format(methodology=pipe.get("methodology"),
                                             phase=pipe.get("state"))
        lines.append(line)
    for host in row.get("hosts") or []:
        pid, conflict = host.get("pid"), host.get("pid_conflict") or []
        if conflict:
            pids = ", ".join(_TECHNICAL["candidate"].format(
                source=c.get("source"), pid=c.get("pid"), liveness=_LIVENESS.get(c.get("alive")))
                for c in conflict)
            lines.append(_TECHNICAL["host_conflict"].format(id=host.get("host_session_id"),
                                                            pids=pids))
            continue
        template = _TECHNICAL["host"] if pid else _TECHNICAL["host_no_pid"]
        lines.append(template.format(id=host.get("host_session_id"), pid=pid))
    lines += _docs_lock_lines(row)
    # The project's open step debts (ADR-021 D4): owed by the project, so
    # every live session of it shows them.
    for debt in row.get("step_debts") or []:
        lines.append(_TECHNICAL["step_owed"].format(
            step=debt.get("step"), count=debt.get("count"),
            since=str(debt.get("since") or "")[:7] or "?"))
    if row.get("error"):
        lines.append(_TECHNICAL["error"].format(error=row["error"]))
    path = row.get("worktree") or row.get("path") or row.get("root") or None
    return {"lines": lines, "path": path}


def _docs_lock_lines(row: dict[str, Any]) -> list[str]:
    """A session's docs-lock units and queue, under "Technical details" (ADR-014 D5)."""
    docs = row.get("docs_lock") or {}
    lines = []
    for held in docs.get("held") or []:
        queue = [q for q in held.get("queue") or [] if q]
        lines.append(_TECHNICAL["docs_held"].format(
            unit=held.get("unit"),
            age=age_text(float(held.get("held_seconds") or 0)),
            queue=_TECHNICAL["docs_queue"].format(sessions=", ".join(queue)) if queue else "",
            stale=_TECHNICAL["docs_stale"].format(why=held["stale"]) if held.get("stale") else "",
        ))
    waiting = docs.get("waiting")
    if waiting:
        lines.append(_TECHNICAL["docs_waiting"].format(
            unit=waiting.get("unit"), position=waiting.get("position"),
            holder=waiting.get("holder")))
    return lines


def _detail(row: dict[str, Any], project: str, now: float, acting: bool,
            jobs: list[Mapping[str, Any]], started: str | None = None,
            excerpt: Mapping[str, Any] | None = None,
            conversation: bool = False) -> dict[str, Any]:
    """A row's detail view; ``started`` names the window a start of this page opened,
    ``excerpt`` is its window's last message, ``conversation`` whether it offers
    "Open conversation"."""
    key = row_key(row)
    lane = lane_text((row.get("pipeline") or {}).get("methodology"))
    going_on = _sentences(row, now)
    no_rerun = _NO_RERUN.get((row.get("recommendation") or {}).get("reason") or "")
    if no_rerun:
        going_on = [*going_on, no_rerun]
    if started:
        going_on = [*going_on, _START["opened"].format(name=started)]
    return {
        "row": key,
        "kicker": f"{project} · {lane}" if lane else project,
        "title": started or _title(row),
        "chips": _chips(row, now, aged=True),
        "lead": lead(row),
        "going_on": going_on,
        "last": _last_message(excerpt),
        "conversation": conversation,
        "step": _asked_step(row) or _step(row, project, acting),
        "attach": _attach(row, acting),
        "recent": _recent(row, key, jobs),
        "technical": _technical(row),
    }


# -- leftovers -------------------------------------------------------------------------


def _plural(n: int, one: str, many: str) -> str:
    return _LEFTOVER[one] if n == 1 else _LEFTOVER[many].format(n=n)


def _orphan_class(row: dict[str, Any]) -> str:
    return next((s.get("cause") or "" for s in _signals(row) if s.get("kind") == ORPHAN_HOST),
                "")


def _host_state(row: dict[str, Any], host: dict[str, Any]) -> str:
    """The leftover's state, by its class where the class says more than liveness."""
    if host.get("pid_conflict"):
        return _LEFTOVER["conflict"]
    cause = _orphan_class(row)
    if cause in ("unmanaged", "active"):
        return _LEFTOVER[cause]
    alive = host.get("alive")
    return _LEFTOVER["alive" if alive is True else "gone" if alive is False else "unknown"]


def _host_leftover(row: dict[str, Any], project: str, now: float,
                   acting: bool, excerpt: Mapping[str, Any] | None = None) -> dict[str, Any]:
    host = _current_host(row) or {}
    last = row.get("last_activity")
    if isinstance(last, (int, float)) and now - last >= 60:
        title = _LEFTOVER["host_title"].format(project=project, age=age_text(now - last))
    else:
        title = _LEFTOVER["host_title_now"].format(project=project)
    words = _runnable(row)
    why = _NO_CLOSE.get((row.get("recommendation") or {}).get("reason") or "")
    state = _host_state(row, host)
    line = _LEFTOVER["no_close"].format(state=state, why=why) if why else state
    if any(s.get("kind") == INHERITED_ENV for s in _signals(row)):
        line += _LEFTOVER["inherited"]
    return {"row": row_key(row), "title": title, "line": line,
            "excerpt": _card_excerpt(excerpt),
            "button": {"text": words.button} if acting and words else None,
            "technical": _LEFTOVER["tech_window"].format(
                project=project, id=host.get("host_session_id") or "")}


def _folder_leftover(row: dict[str, Any], project: str) -> dict[str, str]:
    """A left-over folder: its project, and that nothing uses it; its folder's
    and branch's names, which carry a session's id, under Technical details."""
    name = os.path.basename(str(row.get("path") or "").rstrip("/"))
    branch = row.get("branch")
    technical = (_LEFTOVER["tech_folder"].format(project=project, name=name, branch=branch)
                 if branch else
                 _LEFTOVER["tech_folder_detached"].format(project=project, name=name))
    return {"title": _LEFTOVER["folder_title"].format(project=project),
            "line": _LEFTOVER["folder_line"], "technical": technical}


def _section(section_id: str, heading: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    hidden = len(rows) - LEFTOVERS_SHOWN
    return {
        "id": section_id, "heading": heading, "count": len(rows),
        "shown": min(len(rows), LEFTOVERS_SHOWN), "rows": rows,
        "more": _LEFTOVER["more"].format(n=hidden) if hidden > 0 else None,
    }


def _leftovers(hosts: list[dict[str, Any]], folders: list[dict[str, str]]):
    """The Leftovers screen, its rows' names under its Technical details, and its
    row of "Nothing here needs you", ``None`` with nothing left over."""
    technical = [row.pop("technical") for row in [*hosts, *folders]]
    screen = {
        "title": _LEFTOVER["title"],
        "intro": _LEFTOVER["intro"],
        "sections": [_section("hosts", _LEFTOVER["hosts"], hosts),
                     _section("folders", _LEFTOVER["folders"], folders)],
        "empty": None if hosts or folders else _LEFTOVER["empty"],
        "technical": technical,
    }
    if not hosts and not folders:
        return screen, None
    parts = []
    if hosts:
        parts.append(_plural(len(hosts), "card_hosts_one", "card_hosts"))
    if folders:
        parts.append(_plural(len(folders), "card_folders_one", "card_folders"))
    row = {"title": WORDS["leftovers_row"], "line": ", ".join(parts), "opens": LEFTOVERS}
    return screen, row


# -- the oracle's own condition (BUG_089) ------------------------------------------------


def _oracle_skew(document: Mapping[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    oracle = document.get("oracle")
    if not isinstance(oracle, Mapping) or not isinstance(oracle.get("skew"), Mapping):
        return None, []
    unread = [str(n) for n in oracle.get("unread") or []]
    return dict(oracle["skew"]), unread


def _oracle_card(document: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """The card and detail saying the oracle is older than the install, if it is."""
    skew, unread = _oracle_skew(document)
    if skew is None:
        return None
    restarts = "changed" in (skew.get("reasons") or [])
    chips = [{"text": _ORACLE["restarting" if restarts else "restart"], "tone": TONE_PROBLEM}]
    names = ", ".join(unread)
    going_on = [_ORACLE["changed" if restarts else "rules"]]
    if unread:
        going_on.append(_ORACLE["unread_one"].format(names=names) if len(unread) == 1
                        else _ORACLE["unread"].format(n=len(unread), names=names))
    started = (skew.get("started") or {}).get("digest")
    installed = (skew.get("installed") or {}).get("digest")
    lines = [_ORACLE["started"].format(started=started, installed=installed)]
    if skew.get("rules"):
        lines.append(_ORACLE["lacks"].format(rules=", ".join(skew["rules"])))
    for project in document.get("projects", []):
        if project.get("unread") is not None:
            lines.append(_ORACLE["error"].format(
                project=(project.get("project") or {}).get("name", ""), error=project["unread"]))
    lines.append(_ORACLE["by_hand"])
    # Nothing to press: the note says where to act (guideline 1).
    note = _ORACLE["restarts_note" if restarts else "restart_note"]
    if unread:
        note = f"{note} {_ORACLE['note'].format(names=names)}"
    card = {"row": ORACLE_ROW, "project": _ORACLE["kicker"], "title": _ORACLE["title"],
            "chips": chips, "age": "", "note": note, "button": None, "tap": False}
    detail = {"row": ORACLE_ROW, "kicker": _ORACLE["kicker"], "title": _ORACLE["title"],
              "chips": chips,
              "lead": WORDS["lead_oracle_restarting" if restarts else "lead_oracle_restart"],
              "going_on": going_on, "step": None, "recent": [],
              "technical": {"lines": lines, "path": None}}
    return card, detail


# -- alerts that reach no device (BUG_237) -------------------------------------------------

#: The card's row key, which no project row can have.
ALERTS_ROW = "oracle|alerts"


def _names(names: Sequence[str]) -> str:
    """Names as a sentence lists them: "a", "a and b", "a, b and c"."""
    return " and ".join(part for part in (", ".join(names[:-1]), names[-1]) if part)


def _alerts(found: Sequence[al.Standing], now: float,
            push: Mapping[str, Any] | None) -> tuple[
        tuple[dict[str, Any], dict[str, Any]] | None, dict[str, str] | None]:
    """How the paired devices stand with alerts, while none gets any: a card for
    Problems and its detail where one lost them, else the quiet row that says how
    it is. Turning them off is the user's own choice, so it is only said. Where the
    Mac offers none now (``push``), that is said in place of the way to Settings,
    which could not turn them on."""
    if not found or al.reaches(found):
        return None, None
    lost = [one for one in found if one.state == al.LOST]
    if lost:
        return _alerts_card(lost, now, push), None
    failing = [one.name for one in found if one.state == al.FAILING]
    if failing:
        line = WORDS["alerts_failing"].format(names=_names(failing))
    elif all(one.state == al.OFF for one in found):
        line = WORDS["alerts_off"]
    else:
        line = f"{WORDS['alerts_none']} {_push_off(push) or WORDS['alerts_none_turn']}"
    return None, {"title": WORDS["alerts_row"], "line": line, "opens": SETTINGS}


def _alerts_card(lost: Sequence[al.Standing], now: float,
                 push: Mapping[str, Any] | None) -> tuple[dict[str, Any], dict[str, Any]]:
    """The card and the detail of alerts that were lost, as the oracle's own
    condition has them (:func:`_oracle_card`), with the way to Settings; or, where
    they cannot be turned on there, with why and what to run on the Mac."""
    off, act = _push_off(push), _push_act(push)
    names = _names([one.name for one in lost])
    ended = [(one.name, _epoch(one.at)) for one in lost]
    since = max((at for _name, at in ended if at is not None), default=None)
    chips = [{"text": WORDS["alerts_chip"], "tone": TONE_PROBLEM}]
    links = [] if off else [{"text": WORDS["settings"], "opens": SETTINGS}]
    head = {"row": ALERTS_ROW, "title": WORDS["alerts_title"], "chips": chips}
    note = " ".join([WORDS["alerts_note"].format(names=names),
                     *([off, act] if off else [WORDS["alerts_note_turn"]])])
    card = {**head, "project": _ORACLE["kicker"], "note": note, "button": None, "tap": False,
            "age": age_text(now - since) if since is not None else "", "links": links}
    detail = {**head, "kicker": _ORACLE["kicker"], "lead": WORDS["alerts_lead"],
              "going_on": [WORDS["alerts_said"].format(names=names),
                           *([off, act] if off else [WORDS["alerts_on_device"]])],
              "step": (_way_step(WORDS["alerts_step"], WORDS["alerts_step_says"], links)
                       if links else None),
              "recent": [{"text": WORDS["alerts_event"].format(name=name), "at": at}
                         for name, at in ended if at is not None],
              "technical": {"lines": [f"{one.name}: {one.state}, {one.at}" for one in lost],
                            "path": None}}
    return card, detail


# -- the view --------------------------------------------------------------------------


def view(document: Mapping[str, Any], acting: bool = False,
         jobs: Iterable[Mapping[str, Any]] = (), starting: bool = False,
         chains: Mapping[str, Any] | None = None,
         push: Mapping[str, Any] | None = None,
         excerpts: Mapping[str, Mapping[str, Any]] | None = None,
         talking: bool = False, sending: bool = False,
         prompts: Mapping[str, Mapping[str, Any]] | None = None,
         phone_rules: int | None = None,
         reviews: Mapping[str, Any] | None = None,
         signing: Mapping[str, Any] | None = None,
         asked: Mapping[tuple[str, str], Sequence[Mapping[str, Any]]] | None = None,
         alerts: Sequence[al.Standing] | None = None) -> dict[str, Any]:
    """Everything the panel draws, from one ``assess`` document.

    With ``acting``, a row whose step runs (``run`` or ``terminal``) and that
    waits on no prompt gets its button (ADR-009 D8). ``jobs`` are this
    device's recent actions, listed under "Recent" on their session; its
    starts are drawn under Working (:func:`_starts`). With ``starting`` too,
    the page may start a session, and ``start`` lists the projects it may
    start one in. ``chains`` is the chain's read (``oracle/chainview``): its
    cards join Needs you, each project's row gains its chain line, and
    ``chain`` holds each project's Chain screen (ADR-027 increment 3).
    ``push`` is what this device may do about web push, worded by
    :func:`push_view` (ADR-027 increment 4). ``excerpts`` is each row's live
    window's last message, by row key, as ``oracle/web`` read it for this
    device (:func:`excerpt_hosts`, ADR-029 increment 1). With ``talking``, the
    server reads conversations, and a detail whose row has a live window
    offers its Conversation screen (ADR-029 increment 2). With ``sending`` too,
    the server sends messages, and a Needs you card whose live window waits
    for input offers "Reply…" (ADR-029 D10, increment 3). ``prompts`` is each
    row's waiting question or permission prompt as ``oracle/web`` read it
    (``text``, its first line, or ``unreadable``): the card's note, and with
    ``sending`` its "Answer…" (increments 5 and 6). ``phone_rules`` is how
    many rules phones added: Settings' Phone rules row while there are
    any (increment 6). ``reviews`` is the reviews' read (ADR-040 increment
    3): the Reviews screen and its row in the "Nothing here needs you" list
    (:func:`reviews_screen`, :func:`information`, ADR-043 increment 3), and
    Settings' "Kept for" row (:func:`kept_row`). ``signing`` is
    ``oracle/signing.SigningPage.view``'s read (ADR-043 increment 2): each
    open request is a card first under Needs you, and ``signing`` returns
    the read worded for the signature and Settings screens
    (:func:`signing_view`). ``asked`` is what each session filed and waits on, by
    its project's key and its id, for its card's and its screen's buttons
    (BUG_236), and ``alerts`` how the paired devices stand with alerts
    (:func:`_alerts`, BUG_237).
    """
    now = float(document.get("now") or 0.0)
    excerpts = excerpts or {}
    readable = excerpt_hosts(document) if talking else {}
    jobs = list(jobs)
    pending, named = _starts(document, jobs, now)
    placed: dict[str, list[tuple[int, float, int, dict[str, Any]]]] = {
        g.id: [(-1, math.inf, 0, card) for card in pending] if g.id == WORKING else []
        for g in GROUPS}
    details: dict[str, dict[str, Any]] = {}
    hosts: list[dict[str, Any]] = []
    folders: list[dict[str, str]] = []
    position = 0
    oracle = _oracle_card(document)
    if oracle is not None:
        placed[PROBLEMS].append((-1, -math.inf, 0, oracle[0]))
        details[ORACLE_ROW] = oracle[1]
    lost_alerts, alerts_row = _alerts(alerts or (), now, push)
    if lost_alerts is not None:
        placed[PROBLEMS].append((-1, -math.inf, 1, lost_alerts[0]))
        details[ALERTS_ROW] = lost_alerts[1]
    worded, signing_placed = signing_view(signing, now)
    for when, card in signing_placed:
        position += 1
        placed[NEEDS].append((SIGNING_RANK, when, position, card))
    if chains is not None:
        for rank, began, card in _chain_cards(chains, now, acting):
            position += 1
            placed[NEEDS].append((rank, began, position, card))
            if card["row"] == CHAIN_USAGE_ROW:
                details[CHAIN_USAGE_ROW] = _usage_detail(chains.get("usage") or {}, card)
    for project in document.get("projects", []):
        name = (project.get("project") or {}).get("name", "")
        for row in project.get("rows", []):
            row = _with_asked(row, asked)
            group = group_of(row)
            key = row_key(row)
            started = named.get(key)
            if started and group == LEFTOVERS and _orphan_class(row) == "active":
                group = WORKING
            if group == LEFTOVERS:
                if row.get("kind") == ROW_HOST:
                    hosts.append(_host_leftover(row, name, now, acting, excerpts.get(key)))
                else:
                    folders.append(_folder_leftover(row, name))
                continue
            since = _since(row, now)
            position += 1
            placed[group].append((_rank(row, group), since if since is not None else math.inf,
                                  position, _card(row, name, group, now, acting, started,
                                                  excerpts.get(key),
                                                  sending and key in readable,
                                                  (prompts or {}).get(key))))
            details[key] = _detail(row, name, now, acting, jobs, started, excerpts.get(key),
                                   key in readable)
    groups = []
    for group in GROUPS:
        cards = [card for *_, card in sorted(placed[group.id], key=lambda p: p[:3])]
        if cards:
            shown = min(len(cards), CARDS_SHOWN) if group.folds else len(cards)
            groups.append({"id": group.id, "heading": group.heading,
                           "compact": group.compact, "cards": cards, "shown": shown,
                           "more": (WORDS["cards_more"].format(n=len(cards) - shown)
                                    if len(cards) > shown else None)})
    summary = {g.id: len(placed[g.id]) for g in GROUPS if g.tile}
    summary[LEFTOVERS] = len(hosts) + len(folders)
    tiles = [{"id": g.id, "label": g.tile, "count": summary[g.id], "href": f"#{g.id}"}
             for g in GROUPS if g.tile]
    # A tile carries what the strip draws: the screen it opens in place of its anchor.
    tiles.append({"id": LEFTOVERS, "label": WORDS["leftovers_tile"],
                  "count": summary[LEFTOVERS], "href": f"#{LEFTOVERS}", "opens": LEFTOVERS})
    reviewed = reviews_screen(reviews)
    screen, leftovers_row = _leftovers(hosts, folders)
    attention = summary[NEEDS] + summary[PROBLEMS]
    return {
        "title": WORDS["title"],
        "doc_title": WORDS["doc_title"].format(count=attention) if attention
        else WORDS["title"],
        "summary": summary,
        "tiles": tiles,
        "groups": groups,
        "empty": None if groups else WORDS["empty"],
        "information": information((reviewed or {}).get("row"), leftovers_row, alerts_row),
        "leftovers": screen,
        "details": details,
        "start": _start_projects(document) if acting and starting else None,
        "projects": _project_rows(document, chains),
        "chain": _chain_view(chains, now, acting, jobs),
        "push": push_view(push),
        "settings": {"intro": _settings_intro(push)},
        "phone_rules": phone_rules_row(phone_rules),
        "reviews": reviewed,
        "kept": kept_row(reviews),
        "signing": worded,
    }


def _with_asked(row: dict[str, Any],
                asked: Mapping[tuple[str, str], Sequence[Mapping[str, Any]]] | None,
                ) -> dict[str, Any]:
    """``row`` with what its session asked and waits on, where the scan says that it
    does. ``asked`` is read after the scan, so a row it has nothing for waits on
    no question any more: one was just answered. ``None``: they were not read."""
    if asked is None or not _has(row, WAITING, WAITING_FILED):
        return row
    found = asked.get((str(row.get("project")), str(row.get("session_id"))))
    if found:
        return {**row, ASKED: found}
    return {**row, "signals": [s for s in _signals(row) if (s.get("kind"), s.get("cause")) != (
        WAITING, WAITING_FILED)]}


# -- a signing request: its card and its screen (ADR-043 increment 2) -------------------

#: A signing request's card ranks ahead of every other Needs you card: an
#: agent, and often a chain, waits on it (DEC_ADR_043_D4).
SIGNING_RANK = -2
#: The prefix of a request card's row, which no session's row key takes.
SIGNING_ROW = "signing:"

#: Each command that files a signing request and is no way past a block, to its
#: card's title and its screen's "What it does" (DEC_ADR_043_D4). A way's words
#: come with the read (ADR-044 D8). A command not here is "Sign a ruling"
#: (``WORDS``), never its own name as a title (guideline 5).
_RULINGS: dict[str, tuple[str, str]] = {
    "guidelines add": (
        "Sign new rules",
        ("Adds the rules below to the project's guidelines. Every change from now on "
         "is judged against them.")),
    "guidelines amend": (
        "Sign new words for rules",
        ("Puts the new words below in place of the old ones, and lets rules look at more "
         "of the project. Every change from now on is judged against them.")),
    "guidelines adopt": (
        "Sign the default guidelines",
        ("Writes invariant's default rules into this project. Every change from now on "
         "is judged against them.")),
    "oracle chain parallel": (
        "Sign tasks side by side",
        ("Lets tasks of this project run at the same time, up to a limit, where they do not change "
         "the same files. When the last one has landed, the project runs one task at a time "
         "again.")),
    "queue join": (
        "Sign several tasks as one session",
        ("Makes the queue entries below one session, which does them one after the other. Each "
         "keeps its own acceptance.")),
    "queue add": (
        "Sign what a new queue entry runs on",
        ("Adds an entry to the queue that runs, with every one joined into it, on the model, "
         "the effort or both that are named below.")),
    "queue model": (
        "Sign what a queued entry runs on",
        ("Runs one queued entry, with every one joined into it, on the model, the effort or "
         "both that are named below.")),
    "session next": (
        "Sign what the next session runs on",
        ("Lets the chain continue this session on the model, the effort or both that are "
         "named below.")),
}


def _project_name(identity: str) -> str:
    """A project's name from the identity a plan carries: its last part."""
    return identity.rstrip("/").rsplit("/", 1)[-1] or identity


def _left_text(seconds: float) -> str:
    return age_text(seconds) if seconds >= 60 else WORDS["signing_left_soon"]


def _asked(request: Mapping[str, Any]) -> tuple[str, str]:
    """A request's title and what it does: a ruling's own words, with the title of
    what its plan is about, else by its command."""
    way = request.get("way")
    if way is None:
        return _RULINGS.get(str(request.get("command") or ""),
                            (WORDS["signing_ruling"], WORDS["signing_ruling_does"]))
    title = way["title"]
    if way["name"]:
        title = WORDS["signing_way"].format(way=title, rule=way["name"])
    return title, way["does"]


def _signing_request(request: Mapping[str, Any], available: bool,
                     now: float) -> tuple[float, dict[str, Any] | None, dict[str, Any]]:
    """One open request: when it was filed, its card, and the request kept
    whole for the passkey's tap with its screen's words. A request already
    signed asks nothing more, so it has no card (guideline 1); its screen
    stays for as long as the read lists it."""
    command = str(request.get("command") or "")
    title, does = _asked(request)
    identity = str(request.get("project") or "")
    name = _project_name(identity)
    when = request.get("when")
    age = age_text(max(0.0, now - float(when))) if when is not None else ""
    signed = bool(request.get("signed"))
    chip = ({"text": WORDS["signing_signed_chip"], "tone": TONE_WORKING} if signed
            else {"text": WORDS["signing_waiting"], "tone": TONE_NEEDS})
    reason = request.get("reason")
    left = _left_text(max(0.0, float(request.get("expires") or 0) - now))
    card = None if signed else {
        "kind": "signing", "row": f"{SIGNING_ROW}{request.get('id', '')}",
        "request": request.get("id", ""), "project": name, "age": age, "title": title,
        "chips": [chip], "note": WORDS["signing_holds"] if available else WORDS["signing_http"],
        "sign": available, "decline": True}
    screen = {
        "kicker": WORDS["signature_kicker"].format(project=name),
        "title": f"{title}?",
        "chip": {**chip, "text": f"{chip['text']} · {age}" if age else chip["text"]},
        "lead": (WORDS["signing_signed"] if signed
                 else WORDS["signature_waits"].format(left=left)),
        "does": does,
        "asks": WORDS["signature_asks"].format(project=name, who=request.get("who", "")),
        "why": reason if isinstance(reason, str) and reason else request.get("question", ""),
        "shown": list(request.get("shown") or []),
        "outcomes": [WORDS["signature_if_sign"], WORDS["signature_if_decline"],
                     WORDS["signature_if_neither"].format(left=left)],
        "technical": [_TECHNICAL["signing_command"].format(command=command),
                      _TECHNICAL["signing_request"].format(id=request.get("id", ""),
                                                           who=request.get("who", "")),
                      _TECHNICAL["signing_project"].format(project=identity)],
    }
    began = float(when) if when is not None else math.inf
    # This page draws no list of ways: the app does (ADR-045 I13).
    kept = {key: value for key, value in request.items() if key != "choices"}
    return began, card, {**kept, "screen": screen}


def signing_view(read: Mapping[str, Any] | None, now: float
                 ) -> tuple[dict[str, Any] | None, list[tuple[float, dict[str, Any]]]]:
    """``oracle/signing``'s read, worded (DEC_ADR_043_D4): the read with each
    open request's screen words, the passkey's rows passing through for
    Settings; and each request's Needs you card with when it was filed, for
    every request not yet signed. ``None`` and no card without a read."""
    if read is None:
        return None, []
    available = bool(read.get("available"))
    worded = [_signing_request(r, available, now) for r in read.get("requests") or []]
    return ({**read, "requests": [request for _, _, request in worded]},
            [(began, card) for began, card, _ in worded if card is not None])


def kept_row(read: Mapping[str, Any] | None) -> dict[str, str] | None:
    """Settings' Reviews row, "Kept for <days> days", while the reviews are read."""
    if read is None or read.get("error") or read.get("days") is None:
        return None
    return {"title": WORDS["reviews_kept"].format(days=read["days"]),
            "line": WORDS["reviews_kept_line"]}


# -- the reviews: the list's row and the Reviews screen (ADR-043 increment 3) ---------------

#: The screen the Reviews row opens.
REVIEWS = "reviews"
#: Worth a look's and Did not pass's cards shown before "<n> more" (guideline 4).
CARDS_SHOWN = 3
#: The months, as the page words a day ("8 December 2026").
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December")
#: Each reason a landing is worth a look (the read's ``why``) to its chip, its
#: chip for more than one, its note and its note for more than one.
_NAMED = {
    "overturned": ("why_overturned", "why_overturned_many", "note_overturned",
                   "note_overturned"),
    "fail": ("why_fail", "why_fail", "note_fail", "note_fail_many"),
    "ruling": ("why_ruling", "why_ruling", "note_ruling", "note_ruling"),
}
#: Each of the user's rulings (the read's ``rulings``) to its words.
_RULING_WORDS = {"exception": "ruling_exception", "grant": "ruling_grant",
                 "override": "ruling_override"}


def _day_words(day: datetime) -> str:
    return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"


def _kept_since(read: Mapping[str, Any]) -> str:
    text = read.get("kept_since")
    try:
        return _day_words(datetime.fromisoformat(str(text)))
    except ValueError:
        return str(text or "")


def _count(landing: Mapping[str, Any], status: str) -> int:
    return int((landing.get("counts") or {}).get(status) or 0)


def _judged_line(landing: Mapping[str, Any]) -> str:
    """How many rules were judged, or that none applied (ADR-043 D7)."""
    total = _count(landing, "total")
    if not total:
        return WORDS["no_rule_applied"]
    return WORDS["review_rule"] if total == 1 else WORDS["review_rules"].format(n=total)


def _landing_line(landing: Mapping[str, Any], kept_since: str) -> str:
    """A landing's line: why it kept no commit, where it kept none (ADR-043
    D7), then its rules judged. The commit itself is under Technical details
    (guideline 5)."""
    judged = _judged_line(landing)
    if landing.get("commit"):
        return judged
    kept = (WORDS["commit_before_kept"].format(day=kept_since)
            if landing.get("no_commit") == "before" else WORDS["commit_not_kept"])
    return f"{kept} · {judged}"


def _joined(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _why_words(why: list[Mapping[str, Any]]) -> tuple[str | None, str | None]:
    """A named landing's chip, its first reason, and its note: the ruling's
    sentence where it landed under one, else the first reason's (ADR-043 D6)."""
    if not why:
        return None, None
    first = why[0]
    n = int(first.get("n") or 1)
    one, many, note_one, note_many = _NAMED[str(first.get("kind"))]
    chip = WORDS[one if n == 1 else many].format(n=n)
    ruling = _ruling_words(why, "note_ruling")
    if ruling is not None:
        return chip, ruling
    return chip, WORDS[note_one if n == 1 else note_many].format(n=n)


def _ruling_words(why: list[Mapping[str, Any]], sentence: str) -> str | None:
    """The user's ruling a landing went through, in ``sentence``; ``None``
    without one. The records tie it to the landing, never to one rule, and
    hold no time for it (ADR-043 increment 3)."""
    ruling = next((reason for reason in why if reason.get("kind") == "ruling"), None)
    if ruling is None:
        return None
    return WORDS[sentence].format(rulings=_joined(
        [WORDS[_RULING_WORDS[kind]] for kind in ruling.get("rulings") or []
         if kind in _RULING_WORDS]))


def _local_day(epoch: float):
    """The Mac's local calendar day ``epoch`` falls on."""
    return datetime.fromtimestamp(epoch, tz=timezone.utc).astimezone().date()


def _period(at: float, now: float) -> tuple[str, str]:
    """The period of All clear a landing at ``at`` falls in, on the Mac's local
    calendar, as ``(id, title)``: today, yesterday, earlier this week (from
    Monday), last week, then the week by its Monday."""
    today = _local_day(now)
    day = _local_day(at)
    monday = today - timedelta(days=today.weekday())
    if day >= today:
        return "today", WORDS["period_today"]
    if day == today - timedelta(days=1):
        return "yesterday", WORDS["period_yesterday"]
    if day >= monday:
        return "this-week", WORDS["period_this_week"]
    if day >= monday - timedelta(days=7):
        return "last-week", WORDS["period_last_week"]
    start = day - timedelta(days=day.weekday())
    return f"week-{start.isoformat()}", WORDS["period_week"].format(
        day=f"{start.day} {_MONTHS[start.month - 1]}")


def _period_line(landings: list[Mapping[str, Any]]) -> str:
    unjudged = sum(1 for x in landings if not _count(x, "total"))
    n = len(landings)
    if n == 1:
        return WORDS["period_line_one_unjudged" if unjudged else "period_line_one"]
    if unjudged:
        return WORDS["period_line_unjudged"].format(n=n, m=unjudged)
    return WORDS["period_line"].format(n=n)


def _quiet(landings: list[Mapping[str, Any]], kept_since: str) -> list[str]:
    """The quiet card under All clear (ADR-043 D7): how many counted landings
    had no rule to judge, landed before the commit was kept, or after it
    without their commit kept; nothing while there are none."""
    unjudged = sum(1 for x in landings if not _count(x, "total"))
    before = sum(1 for x in landings if x.get("no_commit") == "before")
    after = sum(1 for x in landings if x.get("no_commit") == "after")
    said = []
    if unjudged:
        said.append(WORDS["quiet_unjudged_one"] if unjudged == 1
                    else WORDS["quiet_unjudged"].format(n=unjudged))
    if before:
        said.append(WORDS["quiet_before"].format(n=before, day=kept_since))
    if after:
        said.append(WORDS["quiet_after_one"] if after == 1
                    else WORDS["quiet_after"].format(n=after))
    return said


def _landing_age(landing: Mapping[str, Any], now: float) -> float:
    return max(0.0, now - float(landing.get("at") or 0.0))


def _landing_title(landing: Mapping[str, Any]) -> str:
    """A landing's title, as a session's card has it, never its id."""
    return session_title(landing.get("name"), str(landing.get("session") or ""),
                         landing.get("task"))


def _landing_kicker(landing: Mapping[str, Any], now: float) -> str:
    project, seconds = landing.get("project", ""), _landing_age(landing, now)
    if seconds < 60:
        return WORDS["landing_kicker_now"].format(project=project)
    return WORDS["landing_kicker"].format(project=project, age=age_text(seconds))


def _landing_card(landing: Mapping[str, Any], now: float) -> dict[str, Any]:
    """A landing worth a look as its card draws it: the project and age, its
    title, and the chip and note saying why it is named."""
    chip, note = _why_words(list(landing.get("why") or []))
    return {"id": landing["id"], "project": landing.get("project", ""),
            "title": _landing_title(landing), "age": age_text(_landing_age(landing, now)),
            "chip": chip, "note": note}


def _landing_row(landing: Mapping[str, Any], now: float) -> dict[str, str]:
    """A landing of an opened period as its row draws it: its title over the
    project, the age and the rules judged."""
    return {"id": landing["id"], "title": _landing_title(landing),
            "line": WORDS["landing_row"].format(kicker=_landing_kicker(landing, now),
                                                judged=_judged_line(landing))}


#: A landing's chips: each standing status counted, its words and its tone.
_LANDING_CHIPS = (("fail", "landing_fails", TONE_PROBLEM), ("pass", "landing_passes", TONE_IDLE),
                  ("na", "landing_na", TONE_IDLE))


def _landing_screen(landing: Mapping[str, Any], now: float, kept_since: str,
                    errors: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """A landing's screen (screen 13) but for its verdicts, which
    :func:`landing_verdicts` words when it is opened: the kicker, the title, a
    chip per status that counts something, the line, what else names it, the
    ruling it landed under, what an overturn does, and its commit and session
    for Technical details alone. The ruling goes on each Did not pass card
    (``ruling``); with no standing fail it is one of the header's notes, as is
    why its rules go by their ids, from the read's ``errors``."""
    why = list(landing.get("why") or [])
    ruling = _ruling_words(why, "landing_ruling")
    notes = []
    if any(reason.get("kind") == "overturned" for reason in why):
        chip, note = _why_words([r for r in why if r.get("kind") == "overturned"])
        notes.append({"tone": TONE_IDLE,
                      "text": WORDS["landing_overturned"].format(chip=chip, note=note)})
    if ruling and not _count(landing, "fail"):
        notes.append({"tone": TONE_NEEDS, "text": ruling})
        ruling = None
    if _count(landing, "total"):
        notes += [{"tone": TONE_IDLE, "text": _unreadable(e)} for e in errors
                  if e.get("part") in _UNREADABLE and e.get("project") == landing.get("project")]
    commit = landing.get("commit")
    return {
        "kicker": _landing_kicker(landing, now),
        "title": _landing_title(landing),
        "chips": [{"tone": tone, "text": WORDS[words].format(n=_count(landing, status))}
                  for status, words, tone in _LANDING_CHIPS if _count(landing, status)],
        "line": _landing_line(landing, kept_since),
        "notes": notes,
        "ruling": ruling,
        "overturning": WORDS["landing_overturning"].format(project=landing.get("project", "")),
        "technical": ([WORDS["review_commit"].format(commit=commit)] if commit else [])
        + [WORDS["review_session"].format(session=landing.get("session") or "")],
    }


def _folded(heading: str, cards: list[dict[str, Any]]) -> dict[str, Any] | None:
    """A group of like cards past :data:`CARDS_SHOWN` folded into "<n> more"
    (guideline 4); ``None`` with no card."""
    if not cards:
        return None
    return {"heading": heading, "cards": cards, "shown": min(len(cards), CARDS_SHOWN),
            "more": (WORDS["cards_more"].format(n=len(cards) - CARDS_SHOWN)
                     if len(cards) > CARDS_SHOWN else None)}


#: The sentence for one project's failed read by the part it names
#: (``oracle/reviews``' ``part``): its ruleset's, whose rules then go by their
#: ids; any other is the project's reviews'.
_UNREADABLE = {"ruleset": "reviews_ruleset_unreadable"}


def _unreadable(error: Mapping[str, Any]) -> str:
    """One project's failed read, in the sentence its part has."""
    return WORDS[_UNREADABLE.get(error.get("part"), "reviews_project_unreadable")].format(
        project=error.get("project", ""), error=error.get("error", ""))


def _reviews_row(read: Mapping[str, Any], named: int) -> dict[str, str]:
    """The Reviews row of "Nothing here needs you": the count and the
    exceptions, or that there are none, or that the read failed."""
    if read.get("error"):
        line = WORDS["reviews_unreadable"].format(error=read["error"])
    elif not read.get("landings"):
        line = WORDS["reviews_empty"].format(days=read.get("days"))
    else:
        n = len(read["landings"])
        line = (WORDS["reviews_count_one"] if n == 1 else WORDS["reviews_count"]).format(
            n=n, days=read.get("days"))
        if named:
            line += " · " + WORDS["reviews_worth"].format(k=named)
    return {"title": WORDS["reviews_title"], "line": line, "opens": REVIEWS}


def reviews_screen(read: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The Reviews screen (screen 12) and its row, from the ``Reviews`` port's
    read; ``None`` without a reader. Worth a look names each landing the read
    gives a ``why``, newest first, three shown; All clear counts the rest by
    period; the quiet card says what the count includes; ``landings`` holds
    each landing's own screen by its id (:func:`_landing_screen`). A read that
    failed (``{"error"}``) is said on the row and the screen and draws no
    group."""
    if read is None:
        return None
    head = {"kicker": WORDS["nothing_needs_you"], "title": WORDS["reviews_title"],
            "intro": WORDS["reviews_intro"]}
    if read.get("error"):
        error = WORDS["reviews_unreadable"].format(error=read["error"])
        return {**head, "row": _reviews_row(read, 0), "error": error, "notes": [],
                "worth": None, "clear": None, "quiet": [], "kept": None, "empty": None,
                "landings": {}}
    now = float(read.get("now") or 0.0)
    kept_since = _kept_since(read)
    landings = list(read.get("landings") or [])
    named = [_landing_card(x, now) for x in landings if x.get("why")]
    periods: dict[str, dict[str, Any]] = {}
    for landing in landings:
        if landing.get("why"):
            continue
        pid, title = _period(float(landing.get("at") or 0.0), now)
        period = periods.setdefault(pid, {"id": pid, "title": title, "landings": [],
                                          "read": []})
        period["read"].append(landing)
        period["landings"].append(_landing_row(landing, now))
    clear = [{"id": p["id"], "title": p["title"], "line": _period_line(p["read"]),
              "landings": p["landings"]} for p in periods.values()]
    errors = list(read.get("errors") or [])
    return {
        **head,
        "row": _reviews_row(read, len(named)),
        "error": None,
        "notes": [_unreadable(error) for error in errors],
        "worth": _folded(WORDS["worth_heading"].format(k=len(named)), named),
        "clear": {"heading": WORDS["clear_heading"].format(n=sum(len(p["landings"])
                                                                for p in clear)),
                  "periods": clear} if clear else None,
        "quiet": _quiet(landings, kept_since),
        "kept": WORDS["reviews_kept_here"].format(days=read.get("days")),
        "empty": None if landings else WORDS["reviews_empty"].format(days=read.get("days")),
        "landings": {x["id"]: _landing_screen(x, now, kept_since, errors) for x in landings},
    }


def information(*rows: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The overview's "Nothing here needs you" list (ADR-043 D1): each row
    given, in order, that is there; ``None`` with none. A row carries the
    screen it ``opens``, so the page tests no row's id."""
    present = [dict(row) for row in rows if row]
    return {"heading": WORDS["nothing_needs_you"], "rows": present} if present else None


def _judged(verdict: Mapping[str, Any]) -> str:
    agent, model = verdict.get("agent"), verdict.get("model")
    if agent and model:
        return WORDS["review_judged"].format(agent=agent, model=model)
    if agent:
        return WORDS["review_judged_agent"].format(agent=agent)
    return WORDS["review_not_stamped"]


def landing_verdicts(verdicts: Iterable[Mapping[str, Any]],
                     offers: Sequence[str | None] | None = None) -> dict[str, Any]:
    """One landing's verdicts as its screen draws them (screen 13), each from
    ``oracle/reviews.verdict_view`` with the rule's title the read carries:
    ``failed``, Did not pass, a card per standing fail in the order recorded,
    folded as Worth a look is; ``passed``, a row per standing pass, then per
    rule that does not apply; ``offered``, whether any can be overturned; and
    ``technical``, a line per verdict. A superseded verdict has no card or row
    of its own: it is a line of its rule's (ADR-043 D6). ``offers`` are
    ``oracle/reviewactions.offers``'s keys, where the page may act. A verdict
    read without a title goes by its id, as a retired rule does."""
    found = list(verdicts)
    keys = list(offers) if offers is not None else [None] * len(found)
    earlier: dict[Any, list[str]] = {}
    for verdict in found:
        if verdict.get("superseded"):
            earlier.setdefault(verdict.get("rule"), []).append(_earlier_line(verdict))
    standing: dict[Any, list[dict[str, Any]]] = {}
    for verdict, key in zip(found, keys, strict=True):
        if not verdict.get("superseded"):
            standing.setdefault(verdict.get("status"), []).append(
                _landing_verdict(verdict, key, earlier.get(verdict.get("rule"), [])))
    fails, passes = standing.pop("fail", []), standing.pop("pass", [])
    others = [view for views in standing.values() for view in views]
    return {
        "failed": _folded(WORDS["failed_heading"], fails),
        "passed": ({"heading": _passed_heading(len(passes), len(others)),
                    "rows": passes + others} if passes or others else None),
        "offered": any(key is not None for key in keys),
        "technical": [_technical_line(verdict) for verdict in found],
    }


def _passed_heading(passes: int, others: int) -> str:
    """Passed's heading: how many passed and how many do not apply, each said
    only when there are any."""
    if not others:
        return WORDS["passed_heading"].format(n=passes)
    return WORDS["passed_na_heading" if passes else "na_heading"].format(n=passes, m=others)


def _landing_verdict(verdict: Mapping[str, Any], key: str | None,
                     earlier: list[str]) -> dict[str, Any]:
    """One standing verdict: its rule's title and its status in words, the
    judge's note, what it cites, the lines after it (why it does not apply,
    who judged it, each earlier verdict on the rule) and its overturn key."""
    status = verdict.get("status")
    lines = []
    if verdict.get("na"):
        lines.append(WORDS["verdict_na_because"].format(
            why=str(verdict["na"]).replace("_", " ")))
    if verdict.get("by") == "user":
        lines.append(WORDS["review_overturned_by"])
    elif verdict.get("agent") and status != "fail":
        lines.append(WORDS["review_judged_agent"].format(agent=verdict["agent"]))
    return {
        "id": verdict.get("rule"),
        "title": _rule_title(verdict),
        "status": _verdict_status(status),
        "tone": "live" if status == "pass" else TONE_IDLE,
        "note": verdict.get("note"),
        "evidence": _cited(verdict),
        "lines": lines + earlier,
        "overturn": key,
    }


def _cited(verdict: Mapping[str, Any]) -> list[str]:
    """What a verdict cites: its evidence lines, then what the judge read."""
    read = verdict.get("read")
    return list(verdict.get("evidence") or []) + (
        [WORDS["review_read"].format(what=", ".join(read))] if read else [])


def _earlier_line(verdict: Mapping[str, Any]) -> str:
    """A superseded verdict, as a line of its rule's standing one."""
    words = "verdict_earlier_note" if verdict.get("note") else "verdict_earlier"
    return WORDS[words].format(status=_verdict_status(verdict.get("status")),
                               note=verdict.get("note"))


def _technical_line(verdict: Mapping[str, Any]) -> str:
    """A verdict's line under Technical details: its rule's id, who judged it
    on which model or that it was not stamped, and, where a later verdict
    superseded it, that and what it cited, which no card shows."""
    superseded = bool(verdict.get("superseded"))
    judged = WORDS["review_overturned_by"] if verdict.get("by") == "user" else _judged(verdict)
    return " · ".join([_rule_line(verdict),
                       *([WORDS["judged_again_since"]] if superseded else []), judged,
                       *(_cited(verdict) if superseded else [])])


def _rule_title(verdict: Mapping[str, Any]) -> str:
    return str(verdict.get("title") or verdict.get("rule") or "")


def _verdict_status(status: Any) -> str:
    """A verdict's status in words: Pass, Fail or Not applicable."""
    return WORDS.get(f"verdict_{status}", str(status))


def _rule_line(verdict: Mapping[str, Any]) -> str:
    """The rule's id as its Technical line: beside its title, or alone where
    the title is the id."""
    title, rule = _rule_title(verdict), str(verdict.get("rule") or "")
    if title == rule:
        return WORDS["review_rule_id"].format(rule=rule)
    return WORDS["review_rule_titled"].format(title=title, rule=rule)


# -- a permission prompt answered from the phone (ADR-029 increment 6) -------------------

#: Each permission choice's kind to its sheet's title and deed (D50).
_SHEETS = {"once": ("permission_once", "allow_once"),
           "always": ("permission_always", "always_allow"),
           "session": ("permission_session", "allow_session"),
           "deny": ("permission_deny", "deny")}


def permission_sheet(pending: Mapping[str, Any], chosen: Mapping[str, Any], project: str,
                     title: str) -> dict[str, Any]:
    """The confirm sheet's words for one permission choice (ADR-029 D9, D50):
    its question, the session, the tool and what it asks, the choice as the
    prompt words it, for an always the rule it adds and where it is kept, for
    a session choice that nothing is saved, and the deed. The prompt's own
    words are the session's text and pass through as they are."""
    kind = str(chosen.get("kind") or "")
    heading, deed = _SHEETS.get(kind, _SHEETS["once"])
    rule = chosen.get("rule") if kind == "always" else None
    return {
        "title": WORDS[heading],
        "sentence": WORDS["permission_in"].format(project=project, title=title),
        "asks_heading": WORDS["permission_asks"].format(tool=pending.get("tool") or ""),
        "asks": pending.get("asks") or "",
        "choice_heading": WORDS["your_choice"],
        "choice": chosen.get("label") or "",
        "rule_heading": WORDS["adds_rule"] if rule else None,
        "rule": rule,
        "note": WORDS["rule_kept"] if rule else WORDS["session_kept"] if kind == "session"
        else None,
        "button": WORDS[deed],
        "deny": kind == "deny",
    }


def phone_rules_row(count: int | None) -> dict[str, str] | None:
    """Settings' Phone rules row, while phones added any (ADR-029 D55; ADR-043 D4)."""
    if not count:
        return None
    line = (WORDS["phone_rules_one"] if count == 1
            else WORDS["phone_rules_many"].format(n=count))
    return {"title": WORDS["phone_rules"], "line": line}


# -- web push, this device's setting (ADR-027 increment 4) -------------------------------

#: Why the Mac offers no push, to the sentence that says so and the one that says
#: where to act on it.
_PUSH_WHY = {"extra": ("push_no_extra", "see_doctor"),
             "http": ("push_needs_https", "see_status"),
             "read": ("push_unreadable", "see_doctor")}


def push_view(push: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The Notifications row's words, from what the server knows of this device.

    ``push`` is ``{available, why}`` when the Mac offers no push, else
    ``{available, key, on, error}``: the VAPID public key the browser subscribes
    with, whether this device has a subscription, and the last delivery error
    to it. ``line`` says why push is not offered; ``line_on`` is the row's line
    while it is on here, ``line_off`` while it is not. What only the browser knows
    (no push API, a blocked permission, a subscription made in another app) the
    page words from ``WORDS``.
    """
    if push is None:
        return None
    off = _push_off(push)
    if off is not None:
        return {"available": False, "line": off, "key": None, "on": False, "line_on": None}
    error = push.get("error")
    return {"available": True, "line": None, "key": push.get("key"), "on": bool(push.get("on")),
            "line_on": WORDS["push_on_error"].format(error=error) if error
            else WORDS["push_on"],
            "line_off": WORDS["push_lost" if push.get("lost") else "push_off"]}


def _push_off(push: Mapping[str, Any] | None) -> str | None:
    """Why the Mac offers no push now, as the page says it; ``None`` where it does,
    or where nothing is known of it."""
    if push is None or push.get("available"):
        return None
    return WORDS[_push_words(push)[0]]


def _push_act(push: Mapping[str, Any] | None) -> str | None:
    """Where to act on why the Mac offers no push; ``None`` where it does."""
    return None if _push_off(push) is None else WORDS[_push_words(push)[1]]


def _push_words(push: Mapping[str, Any] | None) -> tuple[str, str]:
    return _PUSH_WHY.get((push or {}).get("why"), _PUSH_WHY["extra"])


def _settings_intro(push: Mapping[str, Any] | None) -> str:
    """The first line of Settings: that nothing waits there, or, on a device that lost
    its alerts, that it did and what follows (guideline 6)."""
    if push is None or not push.get("lost"):
        return WORDS["settings_intro"]
    return f"{WORDS['settings_lost']} {_push_off(push) or WORDS['settings_lost_turn']}"


# -- starting a new session (ADR-009 D16) ------------------------------------------------


def _starts(document: Mapping[str, Any], jobs: list[Mapping[str, Any]],
            now: float) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """This device's starts: the cards still pending, and the windows they opened.

    A start whose window a scan shows (a live host launched by its name) is
    no card: an orphan host's row is named by it instead (the second answer,
    row key to name), and a session that took the window is drawn as that
    session. One not seen is "Starting…" while it runs and for a minute
    after; then, or when the launch itself failed, a failure with its reason,
    shown for an hour. One seen once and gone since leaves nothing.
    """
    pending: list[dict[str, Any]] = []
    named: dict[str, str] = {}
    for job in jobs:
        if job.get("kind") != START:
            continue
        name = job.get("remote_control") or ""
        row = find_started(dict(document), job.get("project") or "", name)
        if row is not None:
            if row.get("kind") == ROW_HOST:
                named[row_key(row)] = name
            continue
        if job.get("appeared"):
            continue
        age = now - float(job.get("started") or 0.0)
        result = None
        if job.get("state") != "done" or (job.get("ok") and age < START_APPEARS_WITHIN):
            state, line, chips = "starting", _START["starting"], []
        elif age >= START_FAILURE_SHOWN:
            continue
        else:
            state, chips = "failed", [{"text": _START["failed_chip"], "tone": TONE_PROBLEM}]
            line = (job.get("words") or {}).get("why") or ""
            if job.get("ok"):
                line = _START["timeout"]
                result = {"headline": _RESULT["failed"], "line": _START["button"],
                          "tone": "failed", "why": line, "outcome": ""}
        pending.append({"kind": "start", "start": job.get("id"), "state": state,
                        "project": job.get("subject") or "", "title": name, "line": line,
                        "chips": chips, "result": result})
    return pending, named


def _paused(row: dict[str, Any]) -> bool:
    """A session with no live host: its host ended, or a card that reads "Paused"."""
    return bool(row.get("host_ended")) or bool(
        {s.get("kind") for s in _signals(row)} & _PAUSED)


def _start_projects(document: Mapping[str, Any]) -> dict[str, Any]:
    """The registered projects a start may name, each with its open sessions counted.

    Open is not ended: every session row, which is every session card across
    Needs you, Problems, Working and Idle. Those with no live host are named
    paused as well (BUG_092).
    """
    projects = []
    for project in document.get("projects", []):
        entry = project.get("project") or {}
        rows = [row for row in project.get("rows", []) if row.get("kind") == ROW_SESSION]
        count = len(rows)
        line = (_START["sessions_none"] if count == 0 else _START["sessions_one"] if count == 1
                else _START["sessions"].format(n=count))
        paused = sum(1 for row in rows if _paused(row))
        if paused:
            line += _START["paused"].format(n=paused)
        projects.append({"id": entry.get("key", ""), "name": entry.get("name", ""),
                         "line": line})
    return {"projects": projects}


def start_words(prepared: Mapping[str, Any], project: str) -> dict[str, Any]:
    """What the "New session" sheet says for a start ``oracle start-session`` prepared.

    ``prepared`` is the command's ``--dry-run --json`` answer. The two facts
    are worded so neither reads as a refusal: they inform, and block nothing.
    """
    facts = prepared.get("facts") or {}
    windows = int(facts.get("open_windows") or 0)
    changes = facts.get("uncommitted")
    return {
        "title": _START["title"],
        "sentence": _START["sentence"].format(project=project),
        "button": _START["button"],
        "name": prepared["name"],
        "name_line": _START["name"].format(name=prepared["name"]),
        "label": prepared.get("label") or "",
        "prompt": prepared.get("prompt") or "",
        "model": prepared.get("model") or "",
        "model_line": (_START["model"].format(model=prepared["model"])
                       if prepared.get("model") else ""),
        "command": copy_line(prepared.get("argv") or (), None),
        "place": _PLACE["main"].format(project=project),
        "cwd": prepared.get("cwd"),
        "facts": [
            (_START["windows_none"] if windows == 0 else _START["windows_one"] if windows == 1
             else _START["windows"].format(n=windows)),
            (_START["dirty_unknown"] if changes is None else _START["clean"] if changes == 0
             else _START["dirty_one"] if changes == 1 else _START["dirty"].format(n=changes)),
        ],
    }


# -- the confirm -----------------------------------------------------------------------


def _place(row: Mapping[str, Any], project: str, cwd: str | None) -> str:
    if cwd and cwd == row.get("worktree"):
        return _PLACE["worktree"].format(project=project)
    if cwd and cwd in (row.get("root"), row.get("origin")):
        return _PLACE["main"].format(project=project)
    return _PLACE["other"].format(project=project)


def confirm_words(row: Mapping[str, Any], project: str, argv: Iterable[str], kind: str,
                  cwd: str | None, env: Mapping[str, str] | None,
                  launch: str | None, now: float | None = None,
                  masked: Iterable[str] = ()) -> dict[str, Any] | None:
    """What the confirm sheet says for a step, or ``None`` for one the table lacks.

    The command line and the place lead; the exact folder, each added variable
    and a terminal's launch line sit behind the sheet's toggle (ADR-009 D6). A
    destructive step lists what goes, from the row (D7). A ``masked`` variable
    is shown masked and says so, and the command's Copy line is not runnable.
    """
    argv = tuple(argv)
    masked = tuple(masked)
    words = step_words(argv)
    if words is None:
        return None
    sentence = words.sentence.format(project=project)
    deletes: list[str] = []
    names: list[str] = []
    checked: list[str] = []
    if words.ends:
        deletes, names = _ends(row, project, now)
        checked = [line.format(deed=words.run) for line in _CHECKED_CLOSE]
    elif words.destructive:
        sentence = f"{sentence} {WORDS['cannot_undo']}"
        title = _title(dict(row))
        if row.get("worktree"):
            folder = os.path.basename(str(row["worktree"]).rstrip("/"))
            deletes.append(_DELETES["folder"].format(title=title))
            names.append(_NAMES["folder"].format(name=folder))
        if row.get("branch"):
            deletes.append(_DELETES["branch"].format(title=title))
            names.append(_NAMES["branch"].format(name=row["branch"]))
    return {
        "title": words.title,
        "sentence": sentence,
        "button": words.run,
        "command": copy_line(argv, env, masked),
        "place": _place(row, project, cwd),
        "cwd": cwd,
        "env": [f"{name}={value}" + (WORDS["masked_env"] if name in masked else "")
                for name, value in sorted((env or {}).items())],
        "launch": launch if kind == TERMINAL else None,
        "destructive": words.destructive,
        "deletes_heading": WORDS["this_ends" if words.ends else "this_deletes"],
        "deletes": deletes,
        "names": names,
        "checked": checked,
    }


def _ends(row: Mapping[str, Any], project: str,
          now: float | None) -> tuple[list[str], list[str]]:
    """What a close ends, by its project and idle time; and the window and its
    process by name, for the sheet's toggle (guideline 5)."""
    host = _current_host(dict(row)) or {}
    last = row.get("last_activity")
    if isinstance(last, (int, float)) and now is not None and now - last >= 60:
        line = _DELETES["claude_idle"].format(project=project, age=age_text(now - last))
    else:
        line = _DELETES["claude"].format(project=project)
    return [line], [_NAMES["window"].format(id=host.get("host_session_id") or "",
                                            pid=host.get("pid"))]


def outcome_words(argv: Iterable[str], ok: bool | None, last: str | None) -> str:
    """What a finished close did, in the line the command wrote last; else nothing.

    Only a step that reports its outcome (close host) has one, and only when
    it succeeded: its last line is the sentence ``oracle/closehost`` prints,
    such as "Claude ended, and its Terminal tab closed." A failure says why
    under "Why" instead (:func:`why_words`).
    """
    words = step_words(argv)
    if not ok or words is None or not words.ends or not last:
        return ""
    return last


# -- the chain (ADR-027 increment 3) -----------------------------------------------------

#: Every word the chain's cards, line and screen say (rulings 15 and 16).
_CHAIN = {
    "line": "Chain: {status}",
    "queued": " · {n} queued",
    "proposed": " · {n} proposed",
    "kept_one": " · 1 window kept open",
    "kept": " · {n} windows kept open",
    # ADR-038 increment 2: the waiting window and the stuck sessions
    "waiting_window": " · a window waits for work",
    "stuck_one": " · 1 stuck",
    "stuck_many": " · {n} stuck",
    "waiting_title": "A window waits for work",
    # ADR-027 ruling 25, ADR-038 ruling 14: a loop of waits on the queue
    "loop_holds": " · a loop holds it",
    "loop_title": "A loop holds {entries}",
    "loop_chip": "Loop",
    "loop_note": "{loop}. None of them can start until one wait in it is dropped",
    "loop_note_holds": "; nothing below it starts on its own",
    "loop_act": ". On the Mac, run: {command}.",
    "in_loop": "In a loop: {loop}",
    # past three loops in a project, one counted card (ADR-043 guideline 4)
    "loop_more_one": "1 more loop holds queued work",
    "loop_more": "{n} more loops hold queued work",
    "loop_more_note": ("None of their entries can start until one wait in each loop is dropped. "
                       "The Chain screen marks each entry in a loop; its Technical details has "
                       "the command for each."),
    # the Chain screen under a loop's hold (ADR-038 D13)
    "going_loop_held": ("A loop holds {entry}, {ref}: {loop}. Until one wait in it is dropped, "
                        "nothing in {project}'s queue starts on its own. To drop {drop}, run "
                        "on the Mac: {command}."),
    # ADR-042 D11 (BUG_191): an idle chain is started from the page
    "idle_title": "Nothing is running",
    "idle_line": "No session runs in {project}. You can start the queued work now.",
    "waiting_line": "It starts the next queued work by itself when there is some.",
    "tech_waiting": "Waiting window {name}",
    # a held project's line says why (ADR-043 ruling 14)
    "held_over": "held until the week's usage falls",
    "held_unknown": "held until the week's usage can be read",
    # the Chain screen's first line, by status (guideline 6)
    "lead_running": "Nothing is asked of you. Leave it and the chain goes on by itself.",
    "lead_waiting": ("Nothing is asked of you. If you do nothing, the queued work waits for a "
                     "session here to finish."),
    "lead_start": " You can start it yourself below.",
    "lead_idle": "Nothing is asked of you. Nothing starts until work is queued.",
    "lead_paused": "It waits for you to resume it. Until you do, no finished session hands over.",
    "lead_loop": ("It waits for you to drop one wait in the loop. Until you do, nothing here "
                  "starts on its own."),
    "lead_held_unknown": "If you do nothing, the chain waits for a fresh reading.",
    "lead_held_over": "Nothing is asked of you. The chain goes on when the week's figure falls.",
    "lead_unread": ("Nothing can be done here until invariant can read it. Technical details "
                    "says why."),
    # a job with no window, and an idle chain (ADR-038 D21, D22)
    "lead_reopening": "Nothing is asked of you. The chain reopens the window by itself.",
    "lead_stuck": ("It waits for you. Until its window is back, this work does not go on and no "
                   "other starts."),
    "lead_not_running": "It waits for you to start it. Until you do, nothing here runs.",
    "lead_starting_soon": ("Nothing is asked of you. The next work starts by itself after ten "
                           "quiet minutes."),
    # a limit the user set, by which one (ADR-038 D21)
    "line_hours": "waiting for its hours",
    "line_daily_cap": "done starting for today",
    "line_machine_cap": "waiting for a session to end",
    "line_unallowed": "waiting for your word on a setting",
    "lead_limit_held": ("Nothing is asked of you. A limit you set holds the queued work, which "
                        "starts by itself once that allows it."),
    "lead_hours": ("Nothing is asked of you. The queued work waits for the hours work may start "
                   "in here, then starts by itself."),
    "lead_daily_cap": ("Nothing is asked of you. This project has had its starts for today; the "
                       "queued work starts by itself tomorrow."),
    "lead_machine_cap": ("Nothing is asked of you. As many sessions run on the Mac as you allow; "
                         "the queued work starts by itself once one ends."),
    "lead_unallowed": ("One of your settings on this Mac was loosened, and nobody allowed it. "
                       "Until you put it back, or sign it at the Mac, nothing here starts by itself."),
    "tech_withheld": "Held: {why}",
    "lead_window_held": ("Nothing is asked of you. If you leave that window open, the queued "
                         "work waits."),
    "now_lost": "It has no window on the Mac",
    "tech_lost": "Window gone since {since} · why {why} · {tries} tries · next {next}",
    "queue_more": "Show {n} more",
    # several running tasks (ADR-046 D21)
    "tasks_running": "{n} tasks running",
    # each kind a task is counted as, for one task and for more, in the order they
    # are said and drawn
    "tasks": {"waits": ("waits for you", "wait for you"),
              "look": ("may need a look", "may need a look"),
              "starting": ("starting", "starting"), "reopening": ("reopening", "reopening"),
              "running": ("running", "running")},
    "lead_waits": {
        True: "1 task waits for you. It may not go on until you see to it.",
        False: "{n} tasks wait for you. They may not go on until you see to them."},
    "lead_nobody": "No task asks you anything.",
    "lead_look": {True: "1 task may need a look: it may have stopped.",
                  False: "{n} tasks may need a look: they may have stopped."},
    # none of them, or only some, may have stopped: Claude works on the others
    "lead_look_working": {True: "1 task may need a look, though Claude works on it.",
                          False: "{n} tasks may need a look, though Claude works on them."},
    "lead_look_some": "{n} tasks may need a look: {stopped} may have stopped.",
    # one task alone: nothing else starts beside it
    "lead_one": {
        "waits": ("It waits for you. Until you see to it, this work may not go on and no other "
                  "starts."),
        "look": ("It may need a look: Claude may have stopped. Until it goes on, no other work "
                 "starts."),
        "look_working": ("It may need a look, though Claude works on it. If you do nothing, it "
                         "goes on.")},
    # a loop holds the queue while tasks run, and a batch that stopped starting (I8)
    "lead_loop_more": ("One wait in the loop is yours to drop: until you do, nothing more starts "
                       "here on its own."),
    "lead_stopped": "{not_started}. Until you resume the chain, no other starts by itself.",
    # beside a task that runs: a hand-over is not held by it (ADR-046 D7)
    "lead_stopped_beside": ("{not_started}. Until you resume the chain, a free place stays empty; "
                            "a task that finishes may still go on to the next."),
    "lead_runs_on": " What runs goes on.",
    "lead_hand_held": ("Nothing is asked of you. The queued work waits for a session that was "
                       "started by hand, and starts by itself once that has landed or was ended."),
    "lead_not_yet": ("Nothing is asked of you. No queued work can start just now; it starts once "
                     "what holds it is over."),
    "lead_batch_ending": ("Nothing is asked of you. The tasks that ran side by side are finished, "
                          "and one runs at a time again in a moment."),
    "lead_starting_next": ("Nothing is asked of you. The next work starts by itself as soon as "
                           "it can."),
    "lead_look_more": {True: "1 more may need a look.", False: "{n} more may need a look."},
    "lead_starting": {True: "1 task is still starting.", False: "{n} tasks are still starting."},
    "lead_starting_more": {True: "1 is still starting.", False: "{n} are still starting."},
    "lead_reopen_all": "Nothing is asked of you. The chain reopens the windows by itself.",
    "lead_others": {True: "The other one goes on.", False: "The others go on."},
    "going_tasks": "The chain follows {n} tasks, each until its session ends.",
    "going_task": {True: "{titles}: {why}", False: "{titles}, each: {why}"},
    "renew_windows": {True: "window", False: "windows"},
    "renew_them": {True: "it", False: "each of them"},
    # what is going on: the day's starts (ADR-031 D12, D13)
    "started": "{n} started today ({m} chained).",
    "started_chained": "{m} chained started today; the others cannot be counted.",
    cv.RUNNING: ("running {entry}", "Running {entry}", TONE_WORKING),
    cv.STARTING: ("starting {entry}", "Starting {entry}", TONE_WORKING),
    cv.REOPENING: ("reopening {entry}", "Reopening {entry}", TONE_PROBLEM),
    cv.STUCK_CHAIN: ("stuck on {entry}", "Stuck on {entry}", TONE_PROBLEM),
    cv.NOT_RUNNING: ("not running", "Not running", TONE_NEEDS),
    cv.STARTING_SOON: ("starting soon", "Starting soon", TONE_IDLE),
    cv.STARTING_NEXT: ("starting soon", "Starting soon", TONE_IDLE),
    cv.HAND_HELD: ("waiting for a session started by hand", "Waiting", TONE_IDLE),
    cv.NOT_YET: ("waiting", "Waiting", TONE_IDLE),
    cv.BATCH_ENDING: ("ending", "Ending", TONE_IDLE),
    cv.STOPPED: ("not running", "Not running", TONE_NEEDS),
    cv.LIMIT_HELD: ("waiting for a limit", "Waiting for a limit", TONE_IDLE),
    cv.WINDOW_HELD: ("waiting for a window to close", "Waiting for a window", TONE_IDLE),
    cv.PAUSED: ("paused", "Paused", TONE_NEEDS),
    cv.HELD: ("held", "Held", TONE_NEEDS),
    cv.LOOP_HELD: ("held by a loop", "Held by a loop", TONE_NEEDS),
    cv.WAITING: ("waiting", "Waiting", TONE_IDLE),
    cv.IDLE: ("idle", "Idle", TONE_IDLE),
    cv.UNREAD: ("cannot be read", "Cannot be read", TONE_PROBLEM),
    "kicker": "Chain",
    "going_running": "The chain started {entry}, {ref}, and follows it until its session ends.",
    "going_starting": "The chain is opening a window on the Mac for {entry}, {ref}.",
    "going_paused": ("The chain is paused. {why} No finished session hands over until you "
                     "resume it."),
    "going_held": "The plan's weekly usage holds the chain, so queued work waits. {why}",
    "going_waiting_one": ("1 entry is queued. The session that finishes next in {project} "
                          "hands over to it."),
    "going_waiting": ("{n} entries are queued. The session that finishes next in {project} "
                      "hands over to the first."),
    "going_not_running": ("Nothing is running in {project}. {not_started}, so nothing more "
                          "starts by itself until you start one."),
    "going_starting_soon": ("Nothing is running in {project}, so the next work in its queue "
                            "starts by itself. Pause the chain to keep it from starting."),
    "going_starting_next": ("Nothing is running in {project} just now. The next work in its "
                            "queue starts by itself as soon as it can. Pause the chain to keep "
                            "it from starting."),
    "going_hand_held": ("Nothing is running in {project} that the chain started. A session started "
                        "by hand has the queued work, or files that it needs."),
    "going_not_yet": ("Nothing is running in {project} just now, and no entry in its queue can "
                      "start."),
    "going_batch_ending": "Nothing is running in {project}. The tasks that ran side by side are "
                          "finished.",
    "going_stopped": ("Nothing is running in {project}. {not_started}, so nothing more starts by "
                      "itself until you resume the chain."),
    "going_window_held": ("{window} is open in {project}, so the queued work waits. It starts "
                          "by itself ten minutes after that window closes."),
    "going_limit_held": ("Nothing is running in {project}. A limit you set holds its queued "
                         "work; Technical details names it."),
    "window_named": "The window {name}",
    "window_unnamed": "A Claude window",
    "going_idle": "Nothing is queued in {project}.",
    "going_unread": "invariant cannot read this project's chain now.",
    "paused_by": {
        "user": "It was paused by hand.",
        "report": "A session reported that it is blocked or needs you.",
        "failure": "A triage failed, so nobody is left to judge the failure.",
    },
    "paused_other": "It was paused for a reason Technical details names.",
    "empty": "Nothing is queued.",
    "entry_title": "{entry} · {ref}",
    "offered": "Offered, never started on its own",
    "triage_of": "Triage of {entry}",
    "retry_of": "Retry of {entry}",
    "waits_on": "Waits on {ids}",
    "by_user": "Added by you",
    "by_oracle": "Added by the oracle",
    "by_session": "Added by a session",
    "by_backlog": "Added from the backlog",
    "serves": "Serves {item}",
    "blind": "Reproduction saw nothing ({n} of {runs} runs)",
    "up": "Move {entry} up…",
    "down": "Move {entry} down…",
    "now_running": "Running in a window on the Mac",
    "now_reproducing": "Reproducing in a window on the Mac",
    "now_starting": "Opening its window on the Mac",
    "now_begins": "Its window is open on the Mac, and its session has not started yet",
    # a landed window (ADR-031 D13): ending itself, or still working
    "landed": {
        "ending": "Landed · ending its own window",
        "ongoing": ("Landed · work is still running in its window; the chain waits until it "
                    "finishes"),
    },
    "landed_other": "Landed",
    # the cards
    "paused_title": "The chain is paused",
    "paused_chip": "Chain paused",
    "usage_project": "Every project",
    "usage_unknown_title": "The weekly usage cannot be read",
    "usage_chip": "Held",
    "usage_missing": "No reading yet: the status line that records it is not installed.",
    "usage_no_weekly": "The last reading has no weekly figure.",
    "usage_stale": "The last reading is {age} old.",
    "usage_unknown": ("{why} No finished session hands over until a fresh reading arrives; "
                      "Go ahead lets the chain go on until then."),
    "usage_over": ("{weekly}% of the week is used, at or over the cap of {cap}%. No finished "
                   "session hands over until it falls; a start by hand still runs."),
    # technical details
    "tech_current": "Chain start {id} · state {state} · session {session} · window {name}",
    "tech_paused": "Paused by {by} since {since}: {reason}",
    "tech_entry": "{entry} {ref} · {state}",
    "tech_reason": ": {reason}",
    "tech_queue_error": "Queue error: {error}",
    "tech_ledger_error": "Ledger error: {error}",
    "tech_usage": "Weekly usage {weekly} · five-hour {five_hour} · cap {cap}%",
    "tech_read_at": "Read at {at}",
    "tech_no_reading": "No reading recorded",
    "tech_greenlight": "Go ahead given {at}",
    "tech_loop": "{loop}: drop {drop} ({command})",
}

#: The landed states Now shows: a window ending itself, or still working (ADR-031 D13).
#: Every other is kept on the step's next tick and holds nothing (ADR-038 D7).
_LANDED_SHOWN = ("ending", "ongoing")

#: Ended entries listed under Technical details, newest last.
CHAIN_ENDED_SHOWN = 5

#: The loop cards a project shows before the rest fold into one (ADR-043 guideline 4).
LOOP_CARDS_SHOWN = 3

#: The proposal cards a project shows before the rest fold into one row (ADR-043 D9).
PROPOSAL_CARDS_SHOWN = 3

#: The like Now cards the Chain screen shows before "Show <n> more" (ADR-046 D21).
NOW_CARDS_SHOWN = 3


@dataclass(frozen=True)
class ProposalWords:
    """What a proposal says and may offer: its chip, its note, and its actions
    in the order its card draws them, each with its button's word."""

    chip: str
    note: str
    actions: tuple[tuple[str, str], ...]


#: A proposal's words by who made it (ADR-043 D9, I5): a session, with an entry
#: of the ``propose`` mode, or the project's own chain setting, from an entry on
#: the queue already (nothing to add) or a backlog item (no entry to dismiss).
_SESSION = "session"
_PROPOSALS = {
    _SESSION: ProposalWords("proposal_chip", "proposal_note", (
        (cv.ACCEPT, "proposal_add"), (cv.START, "proposal_start"),
        (cv.DISMISS, "proposal_dismiss"))),
    "queue": ProposalWords("proposal_chip_queue", "proposal_held", (
        (cv.START, "proposal_start"), (cv.DISMISS, "proposal_dismiss"))),
    "backlog": ProposalWords("proposal_chip_backlog", "proposal_note", (
        (cv.ADD_ITEM, "proposal_add"), (cv.START_ITEM, "proposal_start"))),
}

#: Where a chain card's condition ranks among the Needs-you cards.
_CHAIN_RANK = {"loop": 1, "paused": 2, "usage": 2, "proposal": 3}



@dataclass(frozen=True)
class ChainWords:
    """What a chain in one status says: its Projects line's word (``{entry}``
    filled), its Chain screen's first line (a key of ``_CHAIN``), the suffix
    that line takes where Start… is drawn, and whether the hold is a card
    under Needs you (ADR-043 increment 6, ruling 14, guideline 6)."""

    line: str
    lead: str
    start: str | None = None
    card: bool = False


#: Each chain status, for a held chain each kind of the usage's hold, and for an
#: idle one held by a limit each limit, to its words: a new status or hold is a new entry, never a branch. A held
#: chain over the cap is no card: nobody waits on the user (ruling 14).
_CHAIN_WORDS: dict[tuple[str, str | None], ChainWords] = {
    (cv.RUNNING, None): ChainWords(_CHAIN[cv.RUNNING][0], "lead_running"),
    (cv.STARTING, None): ChainWords(_CHAIN[cv.STARTING][0], "lead_running"),
    (cv.REOPENING, None): ChainWords(_CHAIN[cv.REOPENING][0], "lead_reopening"),
    (cv.STUCK_CHAIN, None): ChainWords(_CHAIN[cv.STUCK_CHAIN][0], "lead_stuck"),
    (cv.NOT_RUNNING, None): ChainWords(_CHAIN[cv.NOT_RUNNING][0], "lead_not_running"),
    (cv.STARTING_SOON, None): ChainWords(_CHAIN[cv.STARTING_SOON][0], "lead_starting_soon",
                                         start="lead_start"),
    (cv.STARTING_NEXT, None): ChainWords(_CHAIN[cv.STARTING_NEXT][0], "lead_starting_next"),
    (cv.HAND_HELD, None): ChainWords(_CHAIN[cv.HAND_HELD][0], "lead_hand_held"),
    (cv.NOT_YET, None): ChainWords(_CHAIN[cv.NOT_YET][0], "lead_not_yet"),
    (cv.BATCH_ENDING, None): ChainWords(_CHAIN[cv.BATCH_ENDING][0], "lead_batch_ending"),
    (cv.STOPPED, None): ChainWords(_CHAIN[cv.STOPPED][0], "lead_stopped"),
    (cv.LIMIT_HELD, None): ChainWords(_CHAIN[cv.LIMIT_HELD][0], "lead_limit_held",
                                      start="lead_start"),
    (cv.LIMIT_HELD, cv.LIMIT_HOURS): ChainWords(_CHAIN["line_hours"], "lead_hours",
                                                start="lead_start"),
    (cv.LIMIT_HELD, cv.LIMIT_DAILY): ChainWords(
        _CHAIN["line_daily_cap"], "lead_daily_cap", start="lead_start"),
    (cv.LIMIT_HELD, cv.LIMIT_MACHINE): ChainWords(
        _CHAIN["line_machine_cap"], "lead_machine_cap", start="lead_start"),
    (cv.LIMIT_HELD, cv.LIMIT_UNALLOWED): ChainWords(
        _CHAIN["line_unallowed"], "lead_unallowed", start="lead_start"),
    (cv.WINDOW_HELD, None): ChainWords(_CHAIN[cv.WINDOW_HELD][0], "lead_window_held",
                                       start="lead_start"),
    (cv.PAUSED, None): ChainWords(_CHAIN[cv.PAUSED][0], "lead_paused"),
    (cv.LOOP_HELD, None): ChainWords(_CHAIN[cv.LOOP_HELD][0], "lead_loop"),
    (cv.WAITING, None): ChainWords(_CHAIN[cv.WAITING][0], "lead_waiting", start="lead_start"),
    (cv.IDLE, None): ChainWords(_CHAIN[cv.IDLE][0], "lead_idle"),
    (cv.UNREAD, None): ChainWords(_CHAIN[cv.UNREAD][0], "lead_unread"),
    (cv.HELD, None): ChainWords(_CHAIN["held_unknown"], "lead_held_unknown", card=True),
    (cv.HELD, cv.HOLD_UNKNOWN): ChainWords(_CHAIN["held_unknown"], "lead_held_unknown", card=True),
    (cv.HELD, cv.HOLD_OVER): ChainWords(_CHAIN["held_over"], "lead_held_over"),
}

#: The queue rows the Chain screen shows before "Show <n> more" (guideline 4).
QUEUE_SHOWN = 3

#: The chain's own cards: their row keys, which no scan row can have.
CHAIN_USAGE_ROW = f"{cv.MACHINE}|{cv.SUBJECT}:card:usage"


def _fill_words(template: str, facts: Mapping[str, Any]) -> str:
    """``template`` filled from ``facts``, an unknown name left as it is."""
    return re.sub(r"\{(\w+)\}", lambda m: str(facts.get(m.group(1), m.group(0))), template)


def _idle_start(state: Mapping[str, Any], acting: bool) -> dict[str, str] | None:
    """The Start button of a chain that follows nothing (ADR-042 D11): for its
    first runnable entry, when the read offers it; else ``None``."""
    queued = [e for e in state.get("entries") or [] if e.get("state") == "queued"]
    head = cv.first_runnable(queued)
    return _chain_button(state, cv.START, head, acting) if head is not None else None


def _offered(state: Mapping[str, Any]) -> dict[tuple[str, str | None], str]:
    return {(o["action"], o["arg"]): o["key"] for o in state.get("offered") or []}


def _chain_button(state: Mapping[str, Any], action: str, arg: str | None,
                  acting: bool) -> dict[str, str] | None:
    key = _offered(state).get((action, arg))
    if not acting or key is None:
        return None
    return {"text": _CHAIN_STEPS[action].button, "row": key}


def _chain_words(status: str, usage: Mapping[str, Any] | None,
                 limit: str | None = None) -> ChainWords:
    """The words of a chain's ``status``, by what holds it where that is keyed
    for it, the usage's hold or an idle chain's ``limit``, else the status's own
    (:data:`_CHAIN_WORDS`)."""
    hold = (usage or {}).get("hold")
    return next((_CHAIN_WORDS[status, by] for by in (limit, hold)
                 if by and (status, by) in _CHAIN_WORDS), _CHAIN_WORDS[status, None])


def _limit(state: Mapping[str, Any]) -> str | None:
    """The limit that holds an idle chain or a batch, by its kind, else ``None``."""
    return (state.get("idle") or state.get("beside") or {}).get("limit")


def _chain_lead(status: str, usage: Mapping[str, Any] | None, start: bool,
                limit: str | None = None) -> str:
    """The Chain screen's first line: whether anything is asked, and what follows
    doing nothing (guideline 6); ``start`` where its Start… is drawn, which adds
    the entry's suffix where it has one."""
    words = _chain_words(status, usage, limit)
    return _CHAIN[words.lead] + (_CHAIN[words.start] if start and words.start else "")


def _counted(words: Mapping[bool, str], n: int) -> str:
    """The words for one thing or for ``n`` of them."""
    return words[n == 1].format(n=n)


def _task_kind(start: Mapping[str, Any]) -> str:
    """What a running task is counted as, a key of ``_CHAIN["tasks"]``, in the
    page's own filing of its session's row (:func:`group_of`, ADR-046 D21).
    ``waits``: under Needs you, or nothing reopens its window. ``running``: under
    Working, and so the only kind said to go on beside ``reopening``. What is none
    of these nor ``starting`` may need a ``look``: doubt is not progress."""
    row = start.get("row")
    group = group_of(row) if row else None
    if start["standing"] == cv.STUCK_CHAIN or group == NEEDS:
        return "waits"
    if start["standing"] == cv.REOPENING:
        return "reopening"
    if start.get("starting"):
        return "starting"
    return "running" if group == WORKING else "look"


def _task_counts(state: Mapping[str, Any]) -> dict[str, int]:
    """How many of several running tasks are of each kind; ``{}`` for one or none,
    which the status names (ADR-046 D21)."""
    starts = state.get("current") or []
    if len(starts) < 2:
        return {}
    kinds = [_task_kind(start) for start in starts]
    return {kind: kinds.count(kind) for kind in _CHAIN["tasks"] if kind in kinds}


def _tasks_said(state: Mapping[str, Any]) -> str | None:
    """Several running tasks counted, those that wait for the user first ("1 task
    waits for you, 2 running", ADR-046 D21); ``None`` where the status says it."""
    counts = _task_counts(state)
    if not counts or state["status"] == cv.PAUSED:
        return None
    said = [(n, _CHAIN["tasks"][kind][n > 1]) for kind, n in counts.items()]
    (n, first), rest = said[0], said[1:]
    return ", ".join([f"{n} task{'' if n == 1 else 's'} {first}",
                      *(f"{n} {word}" for n, word in rest)])


def chain_line(state: Mapping[str, Any], usage: Mapping[str, Any] | None = None) -> str:
    """The Projects row's line: "Chain: running Q4 · 3 queued"; several running
    tasks are counted (ADR-046 D21), and a chain the week's usage holds says why
    (ADR-043 ruling 14)."""
    status = state["status"]
    tasks = _tasks_said(state)
    said = tasks or _chain_words(status, usage, _limit(state)).line.format(
        entry=_followed(state).get("entry"))
    text = _CHAIN["line"].format(status=said)
    if status == cv.UNREAD:
        return text
    if state["queued"]:
        text += _CHAIN["queued"].format(n=len(state["queued"]))
    if state["proposals"]:
        text += _CHAIN["proposed"].format(n=len(state["proposals"]))
    kept = state.get("kept") or 0
    if kept:
        text += _CHAIN["kept_one"] if kept == 1 else _CHAIN["kept"].format(n=kept)
    if state.get("waiting_window"):
        text += _CHAIN["waiting_window"]
    # a counted task that reported itself stuck is among those that ask already
    counted = {start.get("session") for start in state["current"]} if tasks else set()
    stuck = sum(1 for s in state.get("stuck") or [] if s.get("session") not in counted)
    if stuck:
        text += _CHAIN["stuck_one"] if stuck == 1 else _CHAIN["stuck_many"].format(n=stuck)
    if state.get("hold") and status != cv.LOOP_HELD:
        text += _CHAIN["loop_holds"]
    return text


def _loop_note(loop: Mapping[str, Any], holds: bool) -> str:
    """A loop's card note: the loop, that none of it starts, whether it holds
    the chain, and the command that drops the suggested wait (ADR-038 D13)."""
    note = _CHAIN["loop_note"].format(loop=loop["loop"])
    if holds:
        note += _CHAIN["loop_note_holds"]
    return note + _CHAIN["loop_act"].format(command=loop["command"])


def _usage_sentence(usage: Mapping[str, Any]) -> str:
    if usage["hold"] == "over":
        return _CHAIN["usage_over"].format(weekly=f"{usage['weekly']:g}", cap=f"{usage['cap']:g}")
    why = usage.get("why")
    if why == "stale":
        reason = _CHAIN["usage_stale"].format(age=age_text(float(usage.get("age") or 0)))
    else:
        reason = _CHAIN["usage_no_weekly" if why == "no_weekly" else "usage_missing"]
    return _CHAIN["usage_unknown"].format(why=reason)


def _paused_why(paused: Mapping[str, Any]) -> str:
    return _CHAIN["paused_by"].get(paused.get("by") or "", _CHAIN["paused_other"])


def _landed_shown(landed: Mapping[str, Any] | None) -> bool:
    """Whether Now shows a landed window: not one that ended itself, nor one the user
    keeps (ADR-031 D13)."""
    if not landed:
        return False
    if landed.get("state") == "ending" and landed.get("outcome") == "ended":
        return False
    return landed.get("state") in _LANDED_SHOWN


def _landed_line(landed: Mapping[str, Any]) -> str:
    return _CHAIN["landed"].get(landed.get("state") or "", _CHAIN["landed_other"])


def _chain_card(row: str, project: str, title: str, chip: str, note: str,
                button: dict[str, str] | None, chain: str | None,
                actions: list[dict[str, str]] | None = None, age: str = "") -> dict[str, Any]:
    return {"row": row, "project": project, "title": title,
            "chips": [{"text": chip, "tone": TONE_NEEDS}], "age": age, "note": note,
            "button": button, "tap": False, "chain": chain, "actions": actions or [],
            "kind": "chain"}


def _age_since(epoch: float | None, now: float) -> tuple[str, float]:
    if epoch is None:
        return "", math.inf
    return (age_text(now - epoch) if now - epoch >= 60 else ""), epoch


def _chain_cards(chains: Mapping[str, Any], now: float,
                 acting: bool) -> list[tuple[int, float, dict[str, Any]]]:
    """The chain's Needs-you cards, each with its rank and when its condition began.
    The usage over its cap is no card: nobody waits on the user, and each held
    project's line says it (ADR-043 ruling 14). A stuck session's card is its
    own row's (ruling 12)."""
    cards: list[tuple[int, float, dict[str, Any]]] = []
    usage = chains.get("usage") or {}
    if (usage.get("hold") and _chain_words(cv.HELD, usage).card and usage.get("held")
            and not chains.get("error")):
        title = _CHAIN["usage_unknown_title"]
        offer = next((o for o in chains.get("offered") or []
                      if o["action"] == cv.GREENLIGHT), None)
        button = ({"text": _CHAIN_STEPS[cv.GREENLIGHT].button, "row": offer["key"]}
                  if acting and offer else None)
        cards.append((_CHAIN_RANK["usage"], math.inf, _chain_card(
            CHAIN_USAGE_ROW, _CHAIN["usage_project"], title, _CHAIN["usage_chip"],
            _usage_sentence(usage), button, None)))
    for key, state in (chains.get("projects") or {}).items():
        name = state["name"]
        cards.extend(_loop_cards(key, state))
        if state.get("paused"):
            age, began = _age_since(_epoch(state["paused"].get("since")), now)
            cards.append((_CHAIN_RANK["paused"], began, _chain_card(
                f"{key}|{cv.SUBJECT}:card:paused", name, _CHAIN["paused_title"],
                _CHAIN["paused_chip"], _paused_why(state["paused"]),
                _chain_button(state, cv.RESUME, None, acting), key, age=age)))
        cards.extend(_proposal_cards(key, state, now, acting))
    return cards


def _proposal_origin(proposal: Mapping[str, Any]) -> str:
    """Who made a proposal, a key of :data:`_PROPOSALS`: a session's entry is of
    the ``propose`` mode; anything else the chain's setting offers (I5)."""
    return _SESSION if proposal.get("mode") == ENTRY_PROPOSE else proposal["source"]


def _proposal_actions(state: Mapping[str, Any], proposal: Mapping[str, Any],
                      acting: bool) -> list[dict[str, str]]:
    """A proposal's Add to queue…, Start now… and Dismiss…, each where the read
    offers it and the page may act (ADR-043 D9)."""
    if not acting:
        return []
    arg = proposal["entry"] or proposal["ref"]
    offered = _offered(state)
    return [{"text": WORDS[word], "row": offered[(action, arg)]}
            for action, word in _PROPOSALS[_proposal_origin(proposal)].actions
            if (action, arg) in offered]


def _proposal_note(state: Mapping[str, Any], proposal: Mapping[str, Any],
                   acting: bool) -> str:
    """What a proposal is, and, while the chain follows a start, why Start now… is
    not drawn (ADR-043 D9) and, with nothing else to press, when it will be (I5)."""
    said = [_PROPOSALS[_proposal_origin(proposal)].note]
    if acting and state.get("current"):
        said.append("proposal_no_start")
        if not _proposal_actions(state, proposal, acting):
            said.append("proposal_later")
    return " ".join(WORDS[word].format(project=state["name"]) for word in said)


def _more_proposals(folded: list[Mapping[str, Any]]) -> str:
    """The fold row's title: "from sessions" only when a session made each one (I5)."""
    word = ("proposal_more" if all(_proposal_origin(p) == _SESSION for p in folded)
            else "proposal_more_mixed")
    return WORDS[word + ("_one" if len(folded) == 1 else "")].format(n=len(folded))


def _proposal_cards(key: str, state: Mapping[str, Any], now: float,
                    acting: bool) -> list[tuple[int, float, dict[str, Any]]]:
    """A project's proposal cards (ADR-043 D9): the first
    :data:`PROPOSAL_CARDS_SHOWN` in the read's order, then one fold row for the
    rest, opening the project's Chain screen (guideline 4). A proposal with
    nothing to press is neither drawn nor counted (guideline 1, I5)."""
    name = state["name"]
    found = [(proposal, actions) for proposal in state.get("proposals") or []
             if (actions := _proposal_actions(state, proposal, acting))]
    cards = []
    for proposal, actions in found[:PROPOSAL_CARDS_SHOWN]:
        age, began = _age_since(_epoch(proposal.get("since")), now)
        arg = proposal["entry"] or proposal["ref"]
        cards.append((_CHAIN_RANK["proposal"], began, _chain_card(
            f"{key}|{cv.SUBJECT}:card:proposal:{arg}", name,
            proposal.get("title") or proposal["ref"],
            WORDS[_PROPOSALS[_proposal_origin(proposal)].chip],
            _proposal_note(state, proposal, acting), None, key, actions, age=age)))
    folded = [proposal for proposal, _ in found[PROPOSAL_CARDS_SHOWN:]]
    if folded:
        cards.append((_CHAIN_RANK["proposal"], math.inf, {
            "row": f"{key}|{cv.SUBJECT}:card:proposals", "project": name,
            "title": _more_proposals(folded), "line": name, "chips": [], "age": "",
            "note": None, "button": None, "tap": False, "chain": key, "actions": [],
            "kind": "fold"}))
    return cards


def _proposal_row(state: Mapping[str, Any], proposal: Mapping[str, Any],
                  acting: bool) -> dict[str, Any]:
    """A Proposed row of the Chain screen: the card's title, note and actions. Every
    proposal has one, with a card or not."""
    return {"title": proposal.get("title") or proposal["ref"],
            "line": _proposal_note(state, proposal, acting),
            "actions": _proposal_actions(state, proposal, acting)}


def _loop_cards(key: str, state: Mapping[str, Any]) -> list[tuple[int, float, dict[str, Any]]]:
    """A project's loop cards (ADR-038 D13): the loop that holds its chain
    first, then the queue's order; past :data:`LOOP_CARDS_SHOWN`, the rest are
    one counted card opening the Chain screen (ADR-043 guideline 4)."""
    name = state["name"]
    holding = (state.get("hold") or {}).get("loop")
    found = sorted(state.get("loops") or [], key=lambda loop: loop["loop"] != holding)
    cards = []
    for loop in found[:LOOP_CARDS_SHOWN]:
        cards.append((_CHAIN_RANK["loop"], math.inf, _chain_card(
            f"{key}|{cv.SUBJECT}:card:loop:{loop['entries'][0]}", name,
            _CHAIN["loop_title"].format(entries=", ".join(loop["entries"])),
            _CHAIN["loop_chip"], _loop_note(loop, loop["loop"] == holding), None, key)))
    rest = len(found) - LOOP_CARDS_SHOWN
    if rest > 0:
        title = _CHAIN["loop_more_one"] if rest == 1 else _CHAIN["loop_more"].format(n=rest)
        cards.append((_CHAIN_RANK["loop"], math.inf, _chain_card(
            f"{key}|{cv.SUBJECT}:card:loops", name, title, _CHAIN["loop_chip"],
            _CHAIN["loop_more_note"], None, key)))
    return cards


def _usage_detail(usage: Mapping[str, Any], card: Mapping[str, Any]) -> dict[str, Any]:
    """The weekly-usage card's detail: the hold in words, the reading under Technical details."""
    def shown(value: Any) -> str:
        return "?" if value is None else f"{value:g}%"
    lines = [_CHAIN["tech_usage"].format(weekly=shown(usage.get("weekly")),
                                         five_hour=shown(usage.get("five_hour")),
                                         cap=f"{usage['cap']:g}")]
    read_at = usage.get("read_at")
    lines.append(_CHAIN["tech_read_at"].format(at=datetime.fromtimestamp(
        read_at, timezone.utc).isoformat(timespec="seconds"))
        if isinstance(read_at, (int, float)) else _CHAIN["tech_no_reading"])
    if usage.get("greenlight"):
        lines.append(_CHAIN["tech_greenlight"].format(at=usage["greenlight"]))
    return {"row": card["row"], "kicker": _CHAIN["kicker"], "title": card["title"],
            "chips": card["chips"], "lead": WORDS["lead_usage"], "going_on": [card["note"]],
            "step": None, "recent": [],
            "technical": {"lines": lines, "path": None}}


def _entry_line(entry: Mapping[str, Any]) -> str:
    parts = []
    if entry.get("mode") == "propose":
        parts.append(_CHAIN["offered"])
    if entry.get("triage_of"):
        parts.append(_CHAIN["triage_of"].format(entry=entry["triage_of"]))
    if entry.get("retry_of"):
        parts.append(_CHAIN["retry_of"].format(entry=entry["retry_of"]))
    if entry.get("waits_on"):
        parts.append(_CHAIN["waits_on"].format(ids=", ".join(entry["waits_on"])))
    if entry.get("loop"):
        parts.append(_CHAIN["in_loop"].format(loop=entry["loop"]))
    if entry.get("serves"):
        parts.append(_CHAIN["serves"].format(item=entry["serves"]))
    if entry.get("blind"):
        parts.append(_CHAIN["blind"].format(n=entry["blind"], runs=BLIND_RUNS))
    adder = entry.get("added_by")
    parts.append(_CHAIN[{"user": "by_user", "oracle": "by_oracle", "backlog": "by_backlog"}
                        .get(adder, "by_session")])
    return " · ".join(parts)


def _followed(state: Mapping[str, Any]) -> Mapping[str, Any]:
    """The start a chain that follows one is about; ``{}`` when it follows nothing."""
    return next(iter(state.get("current") or []), {})


def _card_title(work: Mapping[str, Any]) -> str:
    return _CHAIN["entry_title"].format(entry=work.get("entry"), ref=work.get("ref"))


def _now_cards(state: Mapping[str, Any], start: dict[str, str] | None) -> dict[str, Any]:
    """The Chain screen's Now cards (ADR-046 D21): one per running task, those that
    wait for the user first, then those that may need a look (:func:`_task_kind`),
    and past :data:`NOW_CARDS_SHOWN` alike the rest under
    "Show <n> more" (guideline 4). With none running, each landed window still
    shown, else the waiting window or that nothing runs; ``start`` is the Start…
    button of a chain that follows nothing."""
    starts = state.get("current") or []
    alike: dict[str, list[Mapping[str, Any]]] = {"waits": [], "look": [], "rest": []}
    for s in starts:
        alike.get(_task_kind(s), alike["rest"]).append(s)
    cards = [_now_card(_card_title(s), _now_line(s)) for kind in alike.values()
             for s in kind] or [
        _now_card(_card_title(window), _landed_line(window))
        for window in state.get("landed") or [] if _landed_shown(window)]
    if not cards and state.get("waiting_window"):
        cards = [_now_card(_CHAIN["waiting_title"], _CHAIN["waiting_line"])]
    if start is not None:
        cards = cards or [_now_card(_CHAIN["idle_title"],
                                    _CHAIN["idle_line"].format(project=state["name"]))]
        cards[0]["actions"].append(start)
    shown = 0
    for n in map(len, alike.values()) if starts else (len(cards),):
        shown += min(n, NOW_CARDS_SHOWN)
        if n > NOW_CARDS_SHOWN:
            break
    hidden = len(cards) - shown
    return {"cards": cards, "shown": shown,
            "more": _CHAIN["queue_more"].format(n=hidden) if hidden else None}


def _now_card(title: str, line: str) -> dict[str, Any]:
    return {"title": title, "line": line, "actions": []}


def _now_line(current: Mapping[str, Any]) -> str:
    if current.get("lost"):
        return _CHAIN["now_lost"]
    if current.get("state") == "launching":
        return _CHAIN["now_starting"]
    if current.get("starting"):
        return _CHAIN["now_begins"]
    return _CHAIN["now_reproducing" if current.get("reproduce") else "now_running"]


def _chain_technical(state: Mapping[str, Any]) -> dict[str, Any]:
    lines = []
    if state.get("error"):
        source = "tech_queue_error" if state.get("error_from") == cv.FROM_QUEUE \
            else "tech_ledger_error"
        lines.append(_CHAIN[source].format(error=state["error"]))
    for current in state.get("current") or []:
        lines.append(_CHAIN["tech_current"].format(
            id=current.get("id"), state=current.get("state"),
            session=current.get("session") or "none", name=current.get("name") or "none"))
        lines += _lost_technical(current)
    withheld = (state.get("idle") or state.get("beside") or {}).get("withheld")
    if withheld:
        lines.append(_CHAIN["tech_withheld"].format(why=withheld))
    paused = state.get("paused")
    if paused:
        lines.append(_CHAIN["tech_paused"].format(by=paused.get("by"), since=paused.get("since"),
                                                  reason=paused.get("reason")))
    for loop in state.get("loops") or []:
        lines.append(_CHAIN["tech_loop"].format(**loop))
    waiting = state.get("waiting_window")
    if waiting:
        lines.append(_CHAIN["tech_waiting"].format(name=waiting.get("name")))
    ended = [e for e in state.get("entries") or [] if e["state"] in ("done", "failed")]
    for entry in ended[-CHAIN_ENDED_SHOWN:]:
        line = _CHAIN["tech_entry"].format(entry=entry["id"], ref=entry["ref"],
                                           state=entry["state"])
        if entry.get("reason"):
            line += _CHAIN["tech_reason"].format(reason=entry["reason"])
        lines.append(line)
    return {"lines": lines, "path": None}


def _not_started(state: Mapping[str, Any]) -> str:
    """How many entries of an idle chain, or of a batch, did not start."""
    held = state.get("idle") or state.get("beside") or {}
    return chain.not_started(int(held.get("failed") or 0))


def _idle_facts(state: Mapping[str, Any]) -> dict[str, Any]:
    """What the sentence of a chain that runs nothing names: the window that holds the
    queue, by its name without the session's id, and how many entries did not start."""
    idle = state.get("idle") or {}
    window = idle.get("window") or {}
    name = plain_name(window.get("name") or "", window.get("session") or "")
    return {"not_started": _not_started(state),
            "window": _CHAIN["window_named"].format(name=name) if name
            else _CHAIN["window_unnamed"]}


def _lost_technical(current: Mapping[str, Any]) -> list[str]:
    """The Technical details line of a job with no window, else none."""
    lost = current.get("lost")
    if not lost:
        return []

    def at(epoch: Any, none: str) -> str:
        return (datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")
                if isinstance(epoch, (int, float)) else none)
    return [_CHAIN["tech_lost"].format(
        since=at(lost.get("since_epoch"), "unknown"), why=lost.get("why"),
        tries=current.get("tries") or 0, next=at(lost.get("next_epoch"), "none"))]


def _chain_going_on(state: Mapping[str, Any], usage: Mapping[str, Any]) -> list[str]:
    """The status sentence, then the day's starts when the ledger was read (ADR-031 D13)."""
    going = _chain_status_sentence(state, usage)
    chained = state.get("chained_today")
    if chained is not None:
        sessions = state.get("sessions_today")
        going.append(_CHAIN["started_chained"].format(m=chained) if sessions is None
                     else _CHAIN["started"].format(n=sessions, m=chained))
    return going


def _chain_status_sentence(state: Mapping[str, Any], usage: Mapping[str, Any]) -> list[str]:
    """What the chain does now; a loop's hold is said first when it is the
    status, else right after it (ADR-038 D13)."""
    status, current, hold = state["status"], _followed(state), state.get("hold")
    held = ([_CHAIN["going_loop_held"].format(project=state["name"], **hold)]
            if hold else [])
    if status == cv.LOOP_HELD:
        return held
    values = {"entry": current.get("entry"), "ref": current.get("ref"),
              "project": state["name"], "n": len(state["queued"]), **_idle_facts(state)}
    several = len(state.get("current") or []) > 1
    lost = _lost_sentences(state, several)
    if status == cv.PAUSED:
        first = _CHAIN["going_paused"].format(why=_paused_why(state["paused"]))
        held = [*lost, *held]
    elif several:
        first = _CHAIN["going_tasks"].format(n=len(state["current"]))
        held = [*lost, *held]
    elif lost:
        first = lost[0]
    elif status == cv.HELD:
        first = _CHAIN["going_held"].format(why=_usage_sentence(usage))
    elif status == cv.WAITING and len(state["queued"]) == 1:
        first = _CHAIN["going_waiting_one"].format(**values)
    else:
        first = _CHAIN[f"going_{status}"].format(**values)
    return [first, *held]


def _lost_sentences(state: Mapping[str, Any], several: bool) -> list[str]:
    """Why each running task with no window has none; where there are ``several``,
    each reason once, after the tasks it holds for (ADR-046 D21)."""
    by_reason: dict[str, list[str]] = {}
    for start in state.get("current") or []:
        why = _LOST.get((start.get("lost") or {}).get("why") or "")
        if why:
            by_reason.setdefault(why, []).append(_card_title(start))
    if not several:
        return list(by_reason)
    return [_CHAIN["going_task"][len(titles) == 1].format(titles=", ".join(titles), why=why)
            for why, titles in by_reason.items()]


#: The kinds the first line counts, in order, each with its words where it is the
#: first and where another was counted before it.
_LEAD_KINDS = (("waits", "lead_waits", "lead_waits"), ("look", "lead_look", "lead_look_more"),
               ("starting", "lead_starting", "lead_starting_more"))


def _stopped(state: Mapping[str, Any]) -> int:
    """How many of the tasks that may need a look may have stopped: Claude does not
    work on them (BUG_210)."""
    return sum(1 for start in state.get("current") or [] if _task_kind(start) == "look"
               and not (start.get("row") and _running(start["row"])))


def _looks_said(n: int, stopped: int) -> str:
    """``n`` tasks that may need a look, ``stopped`` of which may have stopped."""
    if 0 < stopped < n:
        return _CHAIN["lead_look_some"].format(n=n, stopped=stopped)
    return _counted(_CHAIN["lead_look" if stopped else "lead_look_working"], n)


def _side_by_side(state: Mapping[str, Any]) -> bool:
    """Whether other tasks start beside the one that runs: a batch that is not ending."""
    return bool(state.get("beside")) and not state["beside"]["winding"]


def _one_task_lead(state: Mapping[str, Any]) -> str | None:
    """What the one running task asks, where its session's row says it waits or may
    need a look (BUG_209); ``None`` where the status's own line is true of it. One
    whose session this read did not find has just landed, or its window opens."""
    start, others_start = _followed(state), _side_by_side(state)
    if start["standing"] == cv.STUCK_CHAIN and others_start:
        return _counted(_CHAIN["lead_waits"], 1)
    if not start.get("row") or start["standing"] not in (cv.RUNNING, cv.STARTING):
        return None
    kind = _task_kind(start)
    if state["status"] == cv.PAUSED or others_start:
        return _counted(_CHAIN["lead_waits"], 1) if kind == "waits" else (
            _looks_said(1, _stopped(state)) if kind == "look" else None)
    return _CHAIN["lead_one"].get(
        "look_working" if kind == "look" and not _stopped(state) else kind)


def _tasks_lead(state: Mapping[str, Any]) -> str | None:
    """What the running tasks ask of the user: how many wait, may need a look
    or are only starting, and that the others go on, where one kind alone is
    counted and so every other task does; ``None`` where the status's own line
    is true of all of them."""
    if len(state.get("current") or []) == 1:
        return _one_task_lead(state)
    counts = _task_counts(state)
    said: list[str] = []
    for kind, first, more in _LEAD_KINDS:
        if kind == "look" and kind in counts and not said:
            said.append(_looks_said(counts[kind], _stopped(state)))
        elif kind in counts:
            said.append(_counted(_CHAIN[more if said else first], counts[kind]))
    reopening, paused = counts.get("reopening", 0), state["status"] == cv.PAUSED
    if not said:
        return _CHAIN["lead_reopen_all"] if reopening > 1 and not paused else None
    others = reopening + counts.get("running", 0)
    # a paused chain reopens nothing
    if len(said) == 1 and others and not (paused and reopening):
        said.append(_CHAIN["lead_others"][others == 1])
    if "waits" not in counts and not paused:
        said.insert(0, _CHAIN["lead_nobody"])
    return " ".join(said)


def _screen_lead(state: Mapping[str, Any], usage: Mapping[str, Any], start: bool) -> str:
    """The Chain screen's first line: over several running tasks, what they ask of
    the user (ADR-046 D21), after a pause's own; else the status's."""
    tasks, asks = _tasks_lead(state), _queue_asks(state)
    if asks:
        # what holds the queue is asked beside whatever the tasks ask (BUG_209)
        if tasks == _CHAIN["lead_reopen_all"] or (tasks is None and state["status"] in _GO_ON):
            return asks + (_CHAIN["lead_runs_on"] if state.get("hold") else "")
        said = tasks or _chain_lead(state["status"], usage, start, _limit(state))
        return f"{said.removeprefix(_CHAIN['lead_nobody']).strip()} {asks}"
    if tasks and state["status"] != cv.PAUSED:
        return tasks
    if state["status"] == cv.STOPPED:
        return _stopped_lead(state)
    said = _chain_lead(state["status"], usage, start, _limit(state))
    return f"{said} {tasks}" if tasks else said


#: The statuses of a chain whose tasks all go on, as far as their own rows say.
_GO_ON = (cv.RUNNING, cv.STARTING, cv.REOPENING)


def _queue_asks(state: Mapping[str, Any]) -> str | None:
    """What the queue waits for the user for while tasks run: a wait to drop in the loop
    that holds it, or a resume once a batch stopped starting; ``None`` for neither, and
    where the status's own line says it."""
    if not state.get("current") or state["status"] == cv.PAUSED:
        return None
    if state.get("hold"):
        return _CHAIN["lead_loop_more"]
    return _stopped_lead(state) if (state.get("beside") or {}).get("stopped") else None


def _stopped_lead(state: Mapping[str, Any]) -> str:
    """What a batch that gave up starting asks, and what stands still until then."""
    words = "lead_stopped_beside" if state.get("current") else "lead_stopped"
    return _CHAIN[words].format(not_started=_not_started(state))


#: The chip's tone by the first kind it counts, else the status's own.
_TASK_TONES = {"waits": TONE_NEEDS, "look": TONE_IDLE}


def _screen_chip(state: Mapping[str, Any]) -> dict[str, str]:
    """The Chain screen's chip: the status's, or several running tasks counted, in
    the tone of the kind it counts first unless the chain is stuck."""
    words, tone = _CHAIN[state["status"]][1:]
    tasks = _tasks_said(state)
    if tasks is None:
        return {"text": words.format(entry=_followed(state).get("entry")), "tone": tone}
    if state["status"] != cv.STUCK_CHAIN:
        tone = _TASK_TONES.get(next(iter(_task_counts(state))), tone)
    return {"text": tasks, "tone": tone}


def _chain_screen(state: Mapping[str, Any], usage: Mapping[str, Any], now: float,
                  acting: bool, jobs: list[Mapping[str, Any]]) -> dict[str, Any]:
    """One project's Chain screen: what is going on, now, proposed, the queue."""
    key, status = state["key"], state["status"]
    controls = [{**button, "primary": primary}
                for action, primary in ((cv.RESUME, True), (cv.RENEW, True), (cv.PAUSE, False))
                if (button := _chain_button(state, action, None, acting))]
    start = None if state.get("current") else _idle_start(state, acting)
    proposals = state.get("proposals") or []
    proposed = [_proposal_row(state, proposal, acting) for proposal in proposals]
    seen = {proposal["entry"] for proposal in proposals if proposal["entry"]}
    rows = []
    for entry in state.get("entries") or []:
        if entry["state"] != "queued":
            continue
        if entry.get("mode") == ENTRY_PROPOSE and entry["id"] not in seen:
            proposed.append(_proposal_row(state, {
                "source": "queue", "entry": entry["id"], "ref": entry["ref"], "title": None,
                "mode": ENTRY_PROPOSE}, acting))
        offered = _offered(state)
        up, down = (offered.get((a, entry["id"])) for a in (cv.MOVE_UP, cv.MOVE_DOWN))
        rows.append({
            "id": entry["id"],
            # An entry in a loop differs from the rest: it is shown when the queue
            # folds (guideline 4).
            "named": bool(entry.get("loop")),
            "title": _CHAIN["entry_title"].format(entry=entry["id"], ref=entry["ref"]),
            "line": _entry_line(entry),
            "brief": entry.get("brief"),
            "up": {"label": _CHAIN["up"].format(entry=entry["id"]), "row": up}
            if acting and up else None,
            "down": {"label": _CHAIN["down"].format(entry=entry["id"]), "row": down}
            if acting and down else None,
            "remove": _chain_button(state, cv.REMOVE, entry["id"], acting),
        })
    recent = [{"text": _RECENT["job"].format(step=_job_step(job),
                                             result=result_words(job)["headline"]),
               "at": job["started"]}
              for job in jobs
              if job.get("row") == f"{key}|{cv.SUBJECT}"
              and isinstance(job.get("started"), (int, float))]
    hidden = sum(1 for n, row in enumerate(rows) if n >= QUEUE_SHOWN and not row["named"])
    return {
        "key": key,
        "kicker": _CHAIN["kicker"],
        "title": state["name"],
        "chips": [_screen_chip(state)],
        "lead": _screen_lead(state, usage, start is not None),
        "going_on": _chain_going_on(state, usage),
        "controls": controls,
        "now_cards": _now_cards(state, start),
        "proposed": proposed,
        "queue": rows,
        "queue_shown": QUEUE_SHOWN,
        "queue_more": _CHAIN["queue_more"].format(n=hidden) if hidden else None,
        "empty": None if rows or status == cv.UNREAD else _CHAIN["empty"],
        "recent": sorted(recent, key=lambda e: -e["at"]),
        "technical": _chain_technical(state),
    }


def _chain_view(chains: Mapping[str, Any] | None, now: float, acting: bool,
                jobs: list[Mapping[str, Any]]) -> dict[str, Any] | None:
    if chains is None:
        return None
    usage = chains.get("usage") or {}
    return {"projects": {key: _chain_screen(state, usage, now, acting, jobs)
                         for key, state in (chains.get("projects") or {}).items()}}


def _project_rows(document: Mapping[str, Any],
                  chains: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """The Projects section's rows: the start picker's, each with its chain line."""
    states = (chains or {}).get("projects") or {}
    usage = (chains or {}).get("usage")
    return [{**project, "chain": chain_line(states[project["id"]], usage)
             if project["id"] in states else None}
            for project in _start_projects(document)["projects"]]


def chain_confirm_words(action: str, project: str, facts: Mapping[str, Any],
                        argv: Iterable[str], cwd: str | None,
                        now: float | None = None) -> dict[str, Any]:
    """What the confirm sheet says for a chain action (ruling 14), as :func:`confirm_words`.

    ``facts`` are ``oracle/chainview.derive``'s: the entry and its ref, the
    neighbour a move passes, a backlog item's title. No chain action ends a
    window since ADR-038 increment 2, so none names what it ends.
    """
    one = facts.get("jobs", 1) == 1
    values = {**facts, "project": project,
              "windows": _CHAIN["renew_windows"][one], "them": _CHAIN["renew_them"][one],
              "what": facts.get("entry") or facts.get("ref"),
              "about": facts.get("title") or facts.get("ref")}
    place = (_PLACE["machine"] if action == cv.GREENLIGHT
             else _PLACE["main"].format(project=project))
    return _sheet_words(_CHAIN_STEPS[action], values, argv, cwd, place)


def overturn_confirm_words(project: str, facts: Mapping[str, Any], argv: Iterable[str],
                           cwd: str | None, now: float | None = None) -> dict[str, Any]:
    """What the confirm sheet says for Overturn… (ADR-040 D9), shaped as
    :func:`chain_confirm_words`: ``facts`` are ``oracle/reviewactions.derive``'s,
    the rule and its title, the session and the note; the rule goes by its
    title, and only the command names its id."""
    return _sheet_words(_OVERTURN_STEP, {**facts, "project": project}, argv, cwd,
                        _PLACE["main"].format(project=project))


def attach_confirm_words(project: str, facts: Mapping[str, Any], argv: Iterable[str],
                         cwd: str | None, now: float | None = None) -> dict[str, Any]:
    """What the confirm sheet says for Open in Terminal (ADR-042 D4), shaped as
    :func:`chain_confirm_words`: ``facts`` are ``oracle/attach.derive``'s, the
    window's name and its host id. It ends nothing, so it names nothing it ends."""
    return _sheet_words(_ATTACH_STEP, {**facts, "project": project}, argv, cwd,
                        _PLACE["main"].format(project=project))


def _sheet_words(words: StepWords, values: Mapping[str, Any], argv: Iterable[str],
                 cwd: str | None, place: str) -> dict[str, Any]:
    """A keyed action's confirm sheet, as :func:`confirm_words` shapes a row's:
    ``words`` filled from ``values``, the command, where it runs, nothing added
    to its environment and nothing it ends or deletes."""
    return {
        "title": _fill_words(words.title, values),
        "sentence": _fill_words(words.sentence, values),
        "button": words.run,
        "command": copy_line(argv, None),
        "place": place,
        "cwd": cwd,
        "env": [],
        "launch": None,
        "destructive": words.destructive,
        "deletes_heading": WORDS["this_deletes"],
        "deletes": [],
        "names": [],
        "checked": [],
    }


#: The page's chain commands, by their words: the guard the page's step carries,
#: ``None`` where it has none, and the action whose deed it is, today's page's or
#: a task's sheet's (``oracle/deeds``, ADR-045 I7). The user's add of a backlog
#: item has no position to guard (ADR-043 I5).
_CHAIN_COMMANDS = (
    (("queue", "remove"), "--if-queued-at", cv.REMOVE),
    (("queue", "remove"), "--if-unchanged", "remove_behind"),
    (("queue", "accept"), "--if-queued-at", cv.ACCEPT),
    (("queue", "add"), None, cv.ADD_ITEM),
    (("queue", "unwait"), "--if-unchanged", "unwait"),
    (("queue", "retry"), "--if-unchanged", "retry"),
    (("queue", "done"), "--if-unchanged", "done"),
    (("oracle", "chain", "yield"), None, "yield"),
)
#: What each deed of a task's sheet is called once it is done: its button's words.
_DEED_STEPS = {deed.id: StepWords(deed.run, deed.title, deed.sentence, deed.run)
               for deed in deeds.DEEDS.values()}


def _chain_step_words(rest: tuple[str, ...]) -> StepWords | None:
    """The chain step an ``invariant`` command's words name, for its result's deed."""
    if rest[:2] == ("queue", "move") and "--if-queued-at" in rest and "--to" in rest:
        try:
            to = int(rest[rest.index("--to") + 1])
            at = int(rest[rest.index("--if-queued-at") + 1])
        except (IndexError, ValueError):
            return None
        return _CHAIN_STEPS[cv.MOVE_UP if to < at else cv.MOVE_DOWN]
    for words, guard, action in _CHAIN_COMMANDS:
        if rest[:len(words)] == words and (guard is None or guard in rest):
            return _CHAIN_STEPS.get(action) or _DEED_STEPS[action]
    if rest[:2] == ("oracle", "chain") and len(rest) > 2:
        return _CHAIN_STEPS.get(rest[2]) if rest[2] != cv.START_ITEM else None
    return None
