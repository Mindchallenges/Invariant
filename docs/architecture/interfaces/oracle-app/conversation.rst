A conversation
==============

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I15`. Of the two drawings the user picked A, a screen of its
own, with a head and a foot that fold while they read. Its routes are served; no screen asks them yet.

.. ui:: The app's screen for a conversation
   :id: UI_APP_CONVERSATION
   :uses: COMP_ORACLE_CONVERSATIONS
   :decided_by: DEC_ADR_045_I15, DEC_ADR_029

   What was said between the user and an agent, what is asked in it now, and one field to write in.

Board 23 · Reading and writing
------------------------------

Top to bottom:

1. The way back to the task, by its title. "**Billing**, conversation" and the title.
2. Who waits for whom: "The agent waits for you. Nothing more happens here until you write.", or "No calls for
   you. The agent is under way; what you write is sent when it is done with this turn."
3. What was said, the user's at the right, the agent's at the left under "Agent". Tool calls next to each other
   are one row, "6 steps on the Mac", which opens in place; "14 steps on the Mac, one is running now".
4. **Under each message of the user's** what became of it: "Sending in 4 seconds" with "Undo"; "Queued: sent when
   the agent is done" with "Take it back"; "Sent, checking that it arrived"; "Delivered"; in ``bad`` "Not
   confirmed. Look at it on the Mac." and "Not sent: someone is typing on the Mac.", the last with "Send it again".
5. New turns below what is read show a button, "New messages".
6. The foot: the field "Message the agent" and the arrow that sends; while the agent works also a square, which
   stops it. What is typed stays through a refresh.

**After a tap on Stop:** the user's turn "Stop" with its Undo, then "Delivered. The agent has stopped and waits
for you."

**A slash** in the field lists the commands that can be sent, each with what it does: "Make the conversation
shorter", ``/compact``; "Start the conversation anew", ``/clear``; "Commands that open a menu work only on the
Mac."

**A permission** stands in the foot, in a frame of ``pick``: "The agent asks to use the terminal", "It wants to run
this line in the task's folder:", the line, "Yes, this once", "Yes, and do not ask again for this", "No". The
first line says "The agent waits for your yes or no. Nothing more happens here until you answer." Each answer
opens a sheet with the exact choice; for "do not ask again": "Always allow this?", "The agent may then run this
line in Billing without asking you, in every conversation.", "It adds this rule:", the rule, "It is kept in
Billing's own settings of the agent's program. You find it under Settings, Trusted devices, and can remove it
there.", "Always allow" (main), "Go back".

**Where writing is not possible** the field gives way to one sentence: "You can read here, but not write. This
conversation is not one that Oracle opened. Write to it where it runs."; "This conversation cannot be read here.
Use the Mac."; "The agent is not at work in this conversation any more."

Folding on a phone
------------------

.. mermaid::

   stateDiagram-v2
       [*] --> Open: the screen opens
       Open --> Folded: the reader scrolls
       Folded --> HeadOpen: a tap on the upper row
       Folded --> FootOpen: a tap on the lower row
       HeadOpen --> Folded: the reader scrolls
       FootOpen --> Folded: the reader scrolls
       FootOpen --> FootOpen: while its field has the keyboard, or a message can be undone

While the user reads, what stands above and below the conversation folds to one row each: above, the title and
"Under way" or "Your call"; below, "Message the agent", the first words of what is typed, or "Your call: it wants
to use the terminal". A tap opens that one alone. Nothing opens by itself, and nothing typed is lost.

**On a Mac** there is no folding: the task stands at the left with its next step, what more can be done and what
happened, and its conversation at the right.
