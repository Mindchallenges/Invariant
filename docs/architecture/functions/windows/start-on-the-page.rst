Start a session from the page
=============================

A bottom sheet, built like screen 3, opened by "New session…" in the
overview's top bar (left of Refresh; 44 px tall, radius 22, ``surface-button``,
15 px semibold; hidden on the detail and leftovers screens and on a page that
cannot act) or by a project's "New session…" pill in the **Projects**
section, the overview's last block: one 64 px list row per registered project,
its name over "N open sessions", and the pill. The pill opens the sheet with
that project chosen; the top bar's chooses the first. Open means not ended,
not "a Claude window is attached": the count is every session row of the
project, so it equals the sum of that project's cards in Needs you, Problems,
Working and Idle. When any of them has no live host (its host ended, or its
card reads "Paused": ``parked`` or ``host_gone``), the line adds " · N paused",
as in "2 open sessions · 1 paused" (BUG_092). A session waiting on its
background work has a live host and is not paused.

1. Grabber, the title "Start a new session?", and the sentence "A new
   Terminal window on the Mac runs Claude with Remote Control in ``<project>``'s
   main folder."
2. **Project**: a picker of the registered projects, the snapshot's list.
3. **Name**: the label, a text field holding the time label ("1026-0049")
   until edited, and under it the full name in 13 px monospace, "Remote
   Control name: invariant-1026-0049".
4. **First message (optional)**: a three-line text area, and the note
   "Claude starts with this message. Leave it empty to start without one."
   Then **Model (optional)** (ADR-030 D6): a text field like the label's,
   placeholder "Leave it empty for the default.", and under it "Runs on
   ``<model>``", the model the Mac's answer says the window runs on. A blank
   field is not sent, so the Mac answers with the configured model; the nonce
   binds the model shown, and the effort level the Mac's answer carries
   (ADR-039 D4), which the command block shows as ``--effort``.
5. **Checked just now**: an inset block, "N Claude windows already open here"
   (or "No Claude window is open here") and "Main folder has uncommitted
   changes (N files)" (or "has no uncommitted changes", or "Could not tell
   …"). Neither blocks.
6. A refusal, when the Mac refuses what the fields say: one red line, "Not
   run: ``<reason>``". The fields keep what was typed.
7. A closed toggle, "Exact command and folder": the Command block (the
   ``claude`` line with the first message quoted, Copy, "In ``<project>`` › main
   checkout") and the folder.
8. "Start session" (primary, 52 px) over Cancel, which holds focus, and the
   expiry line.

Fields are 16 px (so iOS does not zoom), at least 44 px tall and the sheet's
full width. Each edit disables "Start session" and asks the Mac again 400 ms
after the typing stops; the answer refills the name, the facts and the
command in place and re-arms the button with a new nonce. What is posted is
always what the sheet shows.

**The Starting… card.** After "Start session", the result sheet shows the
start like any action ("Running…", then "Opened in a new window" and "Pick
it up from Remote Control on your phone as ``<name>``."). On the overview the
start is a compact card at the top of **Working**: the project, the name, and
"Starting…". Tapping it opens the start's result. Once a scan sees a live
Claude window launched by that name, the card is gone and the window's own
row is drawn there instead, titled by the name; its detail says "Claude is
running in a new window on the Mac. Pick it up from Remote Control on your
phone as ``<name>``." A window not seen a minute after the start, or a launch
that failed, turns the card into a failure: a red "Did not start" chip and
the reason, and tapping it opens the failed result (screen 5) with that
reason under "Why".

As built in IDEA_030 increment 2
--------------------------------

Start a new session from the phone (ADR-009 D16). Where the build decided
what this page and IDEA_030 left open:

+----------------------------------+---------------------------------------------------------+
| Question                         | As built                                                |
+==================================+=========================================================+
| Where the per-project shortcut   | The overview groups by attention, not by project, so    |
| lives                            | there is no project header to put it on. A **Projects** |
|                                  | section after the leftovers card lists every registered |
|                                  | project (the snapshot's list, so an unregistered folder |
|                                  | is never offered) with its open sessions counted, the   |
|                                  | paused ones named (BUG_092), and a "New session…" pill  |
+----------------------------------+---------------------------------------------------------+
| The top bar's button             | "New session…": it opens a confirm, so it ends with "…" |
|                                  | (the wording rule above)                                |
+----------------------------------+---------------------------------------------------------+
| The routes                       | ``GET /api/start/confirm?project=<key>&label=&prompt=`` |
|                                  | answers the sheet and a nonce;                          |
|                                  | ``POST /api/start {project, nonce}`` starts it, from    |
|                                  | this page's ``Origin`` only. A server without a         |
|                                  | starter, and a read-only one, answers neither, and the  |
|                                  | view's ``start`` is ``null`` (oracle.md, "From the      |
|                                  | phone")                                                 |
+----------------------------------+---------------------------------------------------------+
| How the name is shown before the | The Mac answers it: the slug and the ``-2`` suffix are  |
| start                            | ``startsession.session_name``'s, never the page's. The  |
|                                  | page asks again after each pause in the typing, and     |
|                                  | "Start session" waits for the answer                    |
+----------------------------------+---------------------------------------------------------+
| When the card ends               | When ``startsession.find_started`` finds a live host in |
|                                  | the project whose ``launched_name`` is the name.        |
|                                  | ``RemoteActions.observe`` marks the job ``appeared`` on |
|                                  | each state read, so a window that appeared and closed   |
|                                  | again leaves nothing rather than a false "did not       |
|                                  | appear"                                                 |
+----------------------------------+---------------------------------------------------------+
| Where the window is drawn once   | Its orphan-host row, titled by the name, under Working  |
| seen                             | while its orphan class is ``active`` (alive and heard   |
|                                  | from within the hour); it is not also counted as a      |
|                                  | leftover. Quiet longer than that, it is a leftover      |
|                                  | again. A session that took the window is drawn as that  |
|                                  | session                                                 |
+----------------------------------+---------------------------------------------------------+
| The minute                       | ``panel.START_APPEARS_WITHIN``, 60 s from the start,    |
|                                  | against the document's own ``now``, so a stale snapshot |
|                                  | never fails a start early                               |
+----------------------------------+---------------------------------------------------------+
| How long a failure stays         | ``panel.START_FAILURE_SHOWN``, an hour from the start;  |
|                                  | after it the audit log has it                           |
+----------------------------------+---------------------------------------------------------+
| Where the starts are kept        | With every action's result, in ``RemoteActions``'       |
|                                  | memory (the last 20 per server), so a pending start     |
|                                  | survives a page refresh and a reload, and is listed for |
|                                  | its device only. A restart of the server forgets it, as |
|                                  | it forgets any result (the audit log keeps both lines)  |
+----------------------------------+---------------------------------------------------------+
| A launch that failed             | The job's own "Why", quoting invariant's sentence       |
|                                  | ("invariant said: the launch did not start a successor: |
|                                  | …"); the card's line is the same sentence               |
+----------------------------------+---------------------------------------------------------+

As built for IDEA_035: a host in a polluted Terminal.app
--------------------------------------------------------

A Claude window whose own environment inherited ``CLAUDE_CODE_CHILD_SESSION``
or ``COLORTERM=truecolor`` from its Terminal.app (oracle.md, "What a host
inherited from its terminal") raises ``inherited_env``, an info marker that
never alerts and moves no card between groups. A session's card shows the
chip "Terminal.app needs a restart" in the idle tone, and its detail the
sentence in the States table above, so the cause of the white blocks and the
missing transcript, and the cure, reach the phone. A leftover window's row
ends with "· Terminal.app needs a restart: quit it fully and relaunch it
from the Dock", after any close guard. The variable names stay out of the
panel's words; the signal's detail, the TUI and ``doctor`` carry them. A close
that finds no Terminal tab once Claude has ended now says "Claude ended, and
no Terminal tab is left on ``<tty>``: its window closed with it, or was already
closed.", because a window invariant launched ends with its Claude.

.. ui:: Panel screen: New session (IDEA_030)
   :id: UI_PANEL_NEW_SESSION
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing starting a new session in a registered
   project. ``oracle/panel`` decides its words and ``oracle/webpage`` draws it.
