The queue on the phone
======================

The phone shows each project's chain and acts on it through the verbs
increments 2 and 2b built (:ref:`rulings 14 to 16 <adr-027-ruling-14>`,
:need:`DEC_ADR_027_D31` to :need:`DEC_ADR_027_D37`). Every action is
confirmed with its command, nonce and expiry. Since ADR-038 increment 2
no stall action and no landed window's Close or Leave open is offered; the
read carries the stuck sessions and the waiting window instead. The screens and every word are
:doc:`oracle-panel.md </architecture/oracle-panel>`'s.

+------------------+---------------------------------------+---------------------------+
| Module           | Owns                                  | Never does                |
+==================+=======================================+===========================+
| ``chainview``    | ``ChainReader``: the ledger           | Write anything; run or    |
|                  | (``chainstep.read_ledger``), each     | launch anything; import   |
|                  | project's queue, the usage hold; each | ``hosts/``                |
|                  | project's status and offered actions; |                           |
|                  | the chain keys; ``derive``            |                           |
+------------------+---------------------------------------+---------------------------+
| ``panel``        | the chain's cards, the Projects row's | Decide what is offered    |
|                  | chain line, the Chain screen,         |                           |
|                  | ``chain_confirm_words``; a chain      |                           |
|                  | step's deed in its result             |                           |
+------------------+---------------------------------------+---------------------------+
| ``webactions``   | a chain key's confirm and action      | Run an argv the page sent |
|                  | (``_chain_confirm``, ``_chain_act``), |                           |
|                  | one per project at a time             |                           |
+------------------+---------------------------------------+---------------------------+
| ``web``          | the chain's read in ``/api/state``'s  | Add a route               |
|                  | view                                  |                           |
+------------------+---------------------------------------+---------------------------+
| CLI              | ``_oracle_chain_reader`` (the usage   | Decide anything the       |
|                  | seam and the cap); ``queue move``     | reader decides            |
|                  | and ``queue remove``                  |                           |
|                  | ``--if-queued-at``; ``oracle chain    |                           |
|                  | start --item``                        |                           |
+------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (Chain screen or a card)
       participant Srv as webactions
       participant View as chainview (ChainReader, derive)
       participant Cmd as invariant (queue / oracle chain)
       Page->>Srv: GET /api/confirm?row=KEY|chain:move_up:Q4
       Srv->>Srv: fresh scan
       Srv->>View: read(scan, only=KEY): ledger, queue, usage hold, offered
       Srv->>View: derive: offered now? the argv, its folder, the facts
       Note over Srv,View: not offered: the sheet says why, no deed
       Srv-->>Page: the sheet's words, a nonce bound to the command
       Page->>Srv: POST /api/act {row: KEY|chain:move_up:Q4, nonce}
       Srv->>View: fresh read and derive again
       Note over Srv: not offered any more, or another command: 409, nothing ran
       Srv->>Srv: reserve KEY|chain, audit start line
       Srv->>Cmd: queue move Q4 --to 3 --if-queued-at 4, in the project's root
       Note over Cmd: under the queue's lock: Q4 still queued at 4? else exit 2, nothing moved
       Cmd-->>Srv: exit and output
       Srv-->>Page: result sheet (Why from invariant's own line)

+-------------------------------+---------------------------------------------------+
| Action                        | Offered when, and what runs                       |
+===============================+===================================================+
| Move up, move down            | A queued entry that is not first (up) or last     |
|                               | (down) among the queued ones. ``queue move Qn     |
|                               | --to <the neighbour's position> --if-queued-at    |
|                               | <its own>``                                       |
+-------------------------------+---------------------------------------------------+
| Dismiss                       | A suggestion that has an entry, also where others |
|                               | wait for it: they are let go with it              |
|                               | (:need:`DEC_ADR_045_B287`). ``queue dismiss Qn    |
|                               | --if-unchanged <the queue's digest>``             |
+-------------------------------+---------------------------------------------------+
| Remove                        | Any queued entry. ``queue remove Qn               |
|                               | --if-queued-at <its position>``                   |
+-------------------------------+---------------------------------------------------+
| Start                         | No chained start to follow, and a queued          |
|                               | propose-mode entry the user queued, or a backlog  |
|                               | proposal under ``chain.backlog: propose``; and,   |
|                               | not paused, the first runnable queued entry (no   |
|                               | proposal, waiting on nothing): an idle chain is   |
|                               | started from the page (ADR-042 D11, BUG_191).     |
|                               | A chain following a start offers none.            |
|                               | ``oracle chain start <key> --entry Qn``, or       |
|                               | ``--item <id>`` for a backlog proposal            |
+-------------------------------+---------------------------------------------------+
| Pause, Resume                 | Pause while not paused, Resume while paused.      |
|                               | ``oracle chain pause <key>`` or ``oracle chain    |
|                               | resume <key>``                                    |
+-------------------------------+---------------------------------------------------+
| Go ahead (the greenlight)     | The weekly hold is ``unknown`` (D25). ``oracle    |
|                               | chain greenlight``, in the oracle home            |
+-------------------------------+---------------------------------------------------+

**What it reads.** On every ``/api/state``, and again for each confirm and
action, the chain ledger without its lock, each registered project's queue
and the plan's last usage reading: the read is never older than the page.
A queue's path is found with each read. A ledger that cannot be read
offers nothing anywhere; a queue that cannot be read offers nothing in its
project; either is named under the Chain screen's Technical details.

**The seams** are the chain step's: ``_oracle_plan_usage`` (the suite
replaces it where a test needs a reading), and the page's runner,
``_oracle_runner``, so no test runs a chain verb from the page. The queue
and chain verbs a confirmed action runs are the CLI's own, with their own
refusals.

8 · Chain (ADR-027 increment 3)
-------------------------------

Opened from a project's row under **Projects** (its text is the button; New
session… keeps its pill) or from a chain card's Details. Top to bottom, the
detail screen's spacing (18 px between blocks):

1. The freshness line, then the back link, "‹ Sessions", 44 px tall.
2. The kicker "Chain" (uppercase), the project's name as the 28 px title,
   and one status chip: "Running Q4" or "Starting Q4" (working tone),
   "Paused" or "Held" (needs), "Waiting" or "Idle" (idle), "Cannot be read"
   (problem).
3. **What is going on**: a card with one sentence for the status and, when
   the page may act, one button: "Resume chain…" (primary) while paused,
   else "Pause chain…" (secondary). The sentence for a pause says who paused
   it, never the raw reason, which is under Technical details.
4. **Now**, while the chain follows a start: a card with the label "Now",
   "Q4 · <ref>" as the step name (17 px semibold) and its line ("Running in a
   window on the Mac", "Opening its window on the Mac", or the stall:
   "Stalled at a usage limit · nudged 30 min ago"). With a recorded stall the
   buttons "Continue…" (primary), "Retry…" and "Close…" (secondary) follow,
   in a row that wraps.
   While the chain follows no start but the window of the last one that
   landed is still open (ruling 21), Now shows that window instead: "Q4 ·
   <ref>" and its line ("Landed · asked whether its window may close",
   "Landed · ending its own window", "Landed · work is still running in its
   window; the chain waits until it finishes"), and, once its notice was
   sent, "Close…" (primary) and "Leave open…" (secondary). A window that
   ended itself, and a window the user keeps, are not shown (ADR-031 D13).
   While the chain follows nothing, is not paused and has a runnable queued
   entry (ADR-042 increment 3, :need:`DEC_ADR_042_D11`), Now carries a
   "Start…" button (primary) for that first runnable entry: on its
   own card, "Nothing is running" over "No session runs in <project>; the
   queued work starts when you start it", or after the landed or waiting
   window's line. The confirm is the Start confirm, and the step it runs is
   ``invariant oracle chain start <project> --entry Q<n>``.
5. **Proposed**: a list of 64 px rows, the proposal's ref (or a backlog
   item's title) over where it came from, each with a "Start…" pill. Since
   ADR-043 increment 5 each row is the title over the proposal card's note,
   with "Add to queue…", "Start now…" and "Dismiss…" in place of "Start…"
   ("As built in ADR-043 increment 5").
6. **Queue**: a list row per queued entry, in order: "Q5 · <ref>" (16 px),
   a secondary line ("Offered, never started on its own · Triage of Q3 ·
   Added by you", or, for an entry the backlog mirror wrote, "Serves IDEA_60
   · Reproduction saw nothing (1 of 2 runs) · Added from the backlog", or,
   for an entry that waits, "Waits on Q215, Q216, IDEA_81 · Added by you"),
   the brief in at most two lines, then, right-aligned and
   wrapping under the text when the row is narrow, a 44 px icon button with
   a chevron up, one with a chevron down, and the "Remove…" pill. The first
   queued entry has no up and the last no down; an entry another queued
   entry waits on has no "Remove…" (ADR-027 ruling 22). An empty queue is one row,
   "Nothing is queued."
7. **Reviews** (ADR-043 increment 3, where ADR-040 increment 3 drew this
   project's review cards): one 64 px row, "Reviews" over the overview's
   Reviews line, with a chevron, opening the Reviews screen, while the
   reviews are read.
8. **Recent**: this device's chain actions in this project, "<deed>:
   <result>" with the local time, as a session's Recent.
9. **Technical details**, closed: the chained start's id, state, session
   and window name, the pause's who, when and reason, the last five done or
   failed entries with a failure's reason, and a ledger or queue error.

Every button opens the confirm sheet (screen 3), or the destructive one for
Retry and Close (screen 4), over the Chain screen; Cancel and Done return to
it. A refresh redraws it in place; when its project is gone from the read it
falls back to the overview.

**The cards under Needs you** are full cards (screen 1) with the kicker the
project's name and one needs chip: "Proposed" with "Start…" (since ADR-043
increment 5 "Proposed by a session" with Add to queue…, Start now…, Dismiss…
and Details in a two-column grid, three per project, "As built in ADR-043
increment 5"); "Still stalled"
or "Not nudged" with "Continue…", "Retry…" and "Close…" and Details in a
two-column grid; "Window open" with "Close…" and "Leave open…" (a landed
window the oracle could not settle, ruling 21); "Chain paused" with "Resume
chain…"; and one card for every
project, kicker "Every project", "Held" with "Go ahead…" while the weekly
reading is unknown (over the cap it was a card with no button until
ADR-043 increment 6, ruling 14: now the held projects' chain lines say it). A chain card's
Details opens its project's Chain screen; the usage card's opens a detail
view with the reading under Technical details.

As built for ADR-027 increment 3: the chain on the phone
--------------------------------------------------------

The chain's cards, its line on each project's row and the project Chain
screen (ADR-027 rulings 14 to 16, D31 to D37), drawn from this page's tokens
and components. Where the build decided what the rulings left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where the chain comes from       | ``oracle/chainview.ChainReader``, which the CLI hands |
|                                  | the page's ``RemoteActions``: on every                |
|                                  | ``/api/state``, the chain ledger without its lock,    |
|                                  | each project's queue and the weekly-usage hold. The   |
|                                  | panel words it into ``view.chain`` (each project's    |
|                                  | screen), ``view.projects`` (each row's chain line)    |
|                                  | and the Needs-you cards. Without a reader, both are   |
|                                  | ``null`` and no chain card is drawn                   |
+----------------------------------+-------------------------------------------------------+
| How an action is named           | ``<project key>|chain:<action>[:<entry or item>]``,   |
|                                  | the greenlight's ``oracle|chain:greenlight``. The     |
|                                  | page sends it to ``/api/confirm`` and ``/api/act`` as |
|                                  | a row's key, and nothing else (ruling 14)             |
+----------------------------------+-------------------------------------------------------+
| A button is drawn when           | the read offers the action now (``offered``), and the |
|                                  | page may act; the server derives a step for nothing   |
|                                  | else, so the button and the run never disagree        |
+----------------------------------+-------------------------------------------------------+
| A queue that changes under a     | The step carries the position the read saw            |
| confirm                          | (``--if-queued-at``): a step derived differently at   |
|                                  | the press is a 409, and the queue refuses a moved or  |
|                                  | started entry under its lock (exit 2, "nothing was    |
|                                  | moved")                                               |
+----------------------------------+-------------------------------------------------------+
| Which proposals are cards        | Those the chain step made and that are still open:    |
|                                  | the ledger's ``proposed``, its entry still queued or  |
|                                  | its item named by no entry. Every queued propose      |
|                                  | entry is on the Chain screen with Start… whether or   |
|                                  | not the step has reached it. Since ADR-043 increment  |
|                                  | 5, less a proposal with nothing to press              |
+----------------------------------+-------------------------------------------------------+
| A stall's card                   | Only once the nudge did not clear it ("Still          |
|                                  | stalled") or could not be made ("Not nudged"); the    |
|                                  | three actions sit with Details in a two-column grid.  |
|                                  | Before that the Chain screen's Now says it, and the   |
|                                  | session's own Problems card says it is stalled        |
+----------------------------------+-------------------------------------------------------+
| The usage card                   | One, for every project, while the step has said the   |
|                                  | hold and it still holds. Go ahead… only for an        |
|                                  | unknown reading; over the cap it shows the            |
|                                  | percentages and no button. Its Details is a detail    |
|                                  | view, the reading under Technical details             |
+----------------------------------+-------------------------------------------------------+
| A pause's reason                 | Said by who paused it; the reason itself, which can   |
|                                  | quote a report's note or a triage's failure, only     |
|                                  | under Technical details                               |
+----------------------------------+-------------------------------------------------------+
| Waiting                          | A fifth status beside ruling 15's examples: work is   |
|                                  | queued and nothing holds it but one at a time, a cap  |
|                                  | or the hours                                          |
+----------------------------------+-------------------------------------------------------+
| Move up and down                 | Two 44 px icon buttons with a chevron, labelled "Move |
|                                  | Q5 up…" and "Move Q5 down…" for a screen reader, so   |
|                                  | the row keeps room for its text at 390 px             |
+----------------------------------+-------------------------------------------------------+
| One action per project           | A chain action's job is keyed by the project's chain, |
|                                  | so a second one waits for the first's result          |
+----------------------------------+-------------------------------------------------------+
| A project gone from the read     | Its Chain screen falls back to the overview, as a     |
|                                  | detail whose session has gone does                    |
+----------------------------------+-------------------------------------------------------+

As built for ADR-038 increment 2: stuck sessions and the waiting window
-----------------------------------------------------------------------

The oracle no longer pauses, nudges or asks (:need:`DEC_ADR_038_D7`), so the
phone loses the buttons that answered it and shows two new facts, built from
the panel's existing components with no mockup round (ADR-027 ruling 16):
a session that reported it is stuck, and the window that waits for work.
Every word below is ``panel``'s.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| A session's row and card         | The ``stuck`` signal with cause ``reported`` |
|                                  | (``oracle/signals``) on a session whose last |
|                                  | report is stuck, blocked or needs-user: the  |
|                                  | problem chip "Stuck", its sentence "It       |
|                                  | reported that it is stuck: <note>" (without  |
|                                  | a note, "It reported that it is stuck."),    |
|                                  | under Problems as built here; since ADR-043  |
|                                  | increment 6 under Needs you, its one card    |
|                                  | with Reply… (ruling 12)                      |
+----------------------------------+----------------------------------------------+
| Needs-you chain card             | One per stuck session of a project the       |
|                                  | chain reads: kicker the project's name,      |
|                                  | title the session's name, the needs chip     |
|                                  | "Stuck", the note "It reported               |
|                                  | <outcome>: <note>. The chain waits on it;    |
|                                  | nothing is paused." (without a note, the     |
|                                  | first sentence ends at the outcome). No      |
|                                  | button: the answer is in the session. Ranked |
|                                  | first, as a stall was. Withdrawn by ADR-043  |
|                                  | increment 6: the session's own card is the   |
|                                  | one card (ruling 12)                         |
+----------------------------------+----------------------------------------------+
| Projects row, the chain line     | " · a window waits for work" after the       |
|                                  | counts while the project has a waiting       |
|                                  | window; " · 1 stuck" or " · N stuck" while   |
|                                  | sessions are stuck                           |
+----------------------------------+----------------------------------------------+
| Chain screen, Now card           | With no chained start followed and a waiting |
|                                  | window: the title "A window waits for        |
|                                  | work", the line "<window name> runs          |
|                                  | invariant session next when the oracle tells |
|                                  | it the queue has work". No button            |
+----------------------------------+----------------------------------------------+
| Withdrawn                        | The stall card and its Continue…, Retry… and |
|                                  | Close… buttons and sheets; the landed        |
|                                  | window's "Window open" card, Close… and      |
|                                  | Leave open… and their keys                   |
|                                  | (``|chain:continue``, ``retry``, ``close``,  |
|                                  | ``close-window``, ``leave-open``), which a   |
|                                  | confirm now refuses as no chain action. The  |
|                                  | Now card's stall lines go; a landed window   |
|                                  | shows only its ``ending`` and ``ongoing``    |
|                                  | lines                                        |
+----------------------------------+----------------------------------------------+

8 · Chain, changed
------------------

Two blocks of screen 8 change; the rest of it stays. **Proposed**: each
row offers "Add to queue…", "Start now…" and "Dismiss…" in place of its
one "Start…" pill, each under the rule its card's button follows
(:need:`DEC_ADR_043_D9`; built, increment 5). **Recent reviews** gives way to one 64 px list
row, "Reviews", with a chevron, opening the Reviews screen
(:need:`DEC_ADR_043_D5`; built, increment 3).

.. ui:: Panel screen: Chain
   :id: UI_PANEL_CHAIN
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing one project's chain: what it is doing,
   the chained start it follows, the proposals and the queue, each with the
   actions it offers now. ``oracle/panel`` decides its words from
   ``oracle/chainview``'s read and ``oracle/webpage`` draws it.
