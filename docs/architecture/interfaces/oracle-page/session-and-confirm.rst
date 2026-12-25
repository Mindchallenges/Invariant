Session, confirm, result and leftovers
======================================

.. ui:: Panel screen: Session detail
   :id: UI_PANEL_SESSION_DETAIL
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing one session: its lane and phase, its
   recent events and the steps it offers. ``oracle/panel`` decides its words
   and ``oracle/webpage`` draws it.


1. A back link, "‹ Sessions", 44 px tall.
2. The kicker "``<project>`` · ``<lane>``" (uppercase), the title (28 px), and the
   state chips with ages ("Paused 3 h").
3. **What is going on**: a card with one to three plain sentences composed
   from the wording table. Example: "The last test run had 52 failures. The
   Claude window working on it closed 3 hours ago, so nothing is happening
   until you resume it." Where the session waits on filed questions they come
   first, each in its own words: "Claude asked you: …", or "Claude asked you 2
   questions. 1. … 2. …" (:need:`DEC_ADR_045_B236`).
4. **Suggested next step**: the step's name ("Re-run the tests"), one
   sentence on what it does and does not touch, then the 48 px primary
   button and a 48 px square Copy button. Where the session waits on filed
   questions the step is to answer them: "Answer…", or in the card button grid
   "Answer 1…", "Answer 2…" and so on, one for every question, numbered as
   above, each opening it in the app. It runs no command, so it has no Copy.
   Without the app there is no such step, and What is going on says to answer
   in the session's own window.
5. **More actions**: a grouped list of 56 px rows, each a title and a
   one-line consequence, with a chevron. "Resume in a new Claude window"
   (Opens Terminal on your Mac) from increment 3. From increment 7, the red
   rows: "Abandon session" (Keeps its folder and branch) and "Remove its
   folder and branch" (Deletes unmerged work). A row is shown only when its
   action is allowed on this row now.
6. **Recent**: dated events of this session, newest first, as "``<event>``" and
   a local time on the right. Only events with a recorded time (ADR-009 D4).
7. **Technical details**, closed by default. Session id, state and lane
   ("Session 4b7b00c1 · state isolated · lane bugfix:fixing"), the worktree
   path in a horizontal scroller, and the host id with its pid or "process
   id not recorded". This is the only place engine names appear.

3 · Confirm (a safe step)
-------------------------

.. ui:: Panel screen: Confirm (a safe step)
   :id: UI_PANEL_CONFIRM_SAFE
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing the sheet that confirms a safe step, with
   the exact command. ``oracle/panel`` decides its words and ``oracle/webpage``
   draws it.


A bottom sheet with a 24 px top radius, over the dimmed screen (28 %
opacity of the content behind):

1. A grabber, 36 by 5 px.
2. The title, a question ("Re-run the tests?"), 22 px bold, and one
   sentence: "Runs the tests this session last ran in Heap, in its own folder
   and with its own settings, and records the result. Nothing is changed or
   deleted."
3. **Command** block: an uppercase "Command" label with a Copy button on
   the right, the command in 15 px monospace (horizontal scroller), and the
   place in plain words: "In Heap › session folder 4b7b00c1".
4. A closed toggle, "Exact folder and environment": the exact ``cwd`` (in a
   scroller), each added variable as ``NAME=value``, and "Runs as you on the
   Mac, without the marks of any Claude window." A value the project's
   privacy patterns flag is shown masked, followed by "(masked; the
   session's recorded value is used when it runs)", and the Command block's
   line is then a comment, "# Not runnable as shown, NAME masked: …"
   (BUG_093).
5. The Run button (primary, 52 px, named for the deed: "Run tests") over
   Cancel (secondary, 52 px). Cancel holds focus when the sheet opens.
6. "This confirm expires in M:SS", counting down from the nonce's 120 s.
   At zero, Run is disabled and the line becomes "This confirm expired.
   Look again".

A terminal step adds "Opens Terminal on your Mac" to its sentence and
shows the launch line inside the toggle.

4 · Confirm (a destructive step)
--------------------------------

.. ui:: Panel screen: Confirm (a destructive step)
   :id: UI_PANEL_CONFIRM_DESTRUCTIVE
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing the sheet that confirms a destructive
   step, its facts checked again when pressed. ``oracle/panel`` decides its
   words and ``oracle/webpage`` draws it.


As screen 3, except:

1. The sentence ends with the cost: "Ends this session and deletes its work
   that was never merged. This cannot be undone."
2. **This deletes**: a red-ground panel listing each thing that goes, one
   line each, counted from a fresh read: "The session folder
   Heap-wt-4b7b00c1", "The branch session/4b7b00c1, with 3 commits not on
   main", "2 changed files that were never committed".
3. **Checked just now**: "No Claude window is using this session" and
   "Checked again the moment you press Remove".
4. The exact command behind a closed "Exact command" toggle.
5. Cancel first, then the red button named for the deed ("Remove folder and
   branch").
6. The expiry line, as screen 3.

5 · Result (failed)
-------------------

.. ui:: Panel screen: Result (failed)
   :id: UI_PANEL_RESULT_FAILED
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing a step that failed, worded from
   invariant's own line. ``oracle/panel`` decides its words and
   ``oracle/webpage`` draws it.


1. A 40 px round red mark with a cross, the headline ("The tests did not
   start", 20 px bold), and under it "``<step>`` · stopped after N s".
2. **Why**: one sentence (ADR-009 D9).
3. **Show full output**, closed: the output's tail in 12 px monospace,
   ``white-space: pre``, at most 160 px tall, scrolling inside.
4. Done (secondary, 52 px), which returns to the detail view.

A successful result uses the same sheet with a green tick, "Done in N s" and
the same output toggle. A terminal step's result says "Opened in a new
window" or why it was not seen alive.

6 · Leftovers
-------------

.. ui:: Panel screen: Leftovers
   :id: UI_PANEL_LEFTOVERS
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing left-over Claude windows and folders, and
   closing them. ``oracle/panel`` decides its words and ``oracle/webpage``
   draws it.


1. Back link, title "Leftovers", and "Things that outlived their session.
   None of them needs you; tidy them when you like."
2. **Claude windows with no session**, with its count: 64 px rows of
   "``<project>`` · idle 2 days" over "Still open on the Mac · window 27885f4e",
   each with a "Close…" pill (increment 6). The first three show, then
   "Show N more".
3. **Left-over folders**, with its count: "``<project>`` · session 0c269de4"
   over "Abandoned · 1 commit not on main", with "Remove…": red-tinted when
   it holds unmerged work, grey when it holds none (increment 7).
4. A note card: "Close and Remove always ask first, show what goes, and
   check again that nothing is using it the moment you confirm."

As built in increment 6, a Claude window's row carries its pill when its
step is one the panel runs: "Close…" for a host every close guard lets go,
"Attach…" for an unmanaged one that is the only live window the one
session here without a window could take. A row with nothing to run has no
pill, and the folders have none until increment 7. A live leftover or
unmanaged window that fails a close guard says which on its row, after the
window: "Still open on the Mac · window 27885f4e · cannot close from here:
invariant could not read its folder" (BUG_099). A live window that
inherited Claude's markers from its Terminal.app (IDEA_035) says so last:
"… · Terminal.app needs a restart: quit it fully and relaunch it from the
Dock".
