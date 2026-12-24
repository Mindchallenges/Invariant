A new task, and a new conversation
==================================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I26`. Of the two drawings of a new task the user picked B: words
first, the rest one sentence whose words can be tapped. Until then a task is added at the Mac, and a
conversation is opened from today's page.

.. ui:: The app's sheets for a new task and a new conversation
   :id: UI_APP_NEW_TASK
   :decided_by: DEC_ADR_045_I26, DEC_ADR_009_D16

   Work put on a project's line in the user's own words, and a conversation opened by hand.

.. mermaid::

   stateDiagram-v2
       Project --> Task: Add a task
       Task --> Place: a tap on "at the end"
       Task --> Model: a tap on "Opus"
       Place --> Task: Take this place, or Go back
       Model --> Task: Take this one, or Go back
       Task --> Passkey: a bigger model, or a route with fewer checkpoints
       Task --> OnTheLine: Put it on the line
       Passkey --> OnTheLine: Use my passkey
       Project --> Conversation: New conversation
       Conversation --> Opening: Open the conversation

Board 26, B · A new task
------------------------

"Add a task" on a project's screen opens a sheet:

1. "New task", "Add a task". "Say what should be done. The rest is filled in as Billing usually has it, and you can
   change it."
2. **What should be done?** One field, which the agent gets as it is.
3. One sentence on ``bg``, whose underlined words can be tapped: "In **Billing**, **at the end** of the line, as **a
   new feature**, with **Opus** at **high effort**.", and under it "Tap a word to change it."
4. "Put it on the line" (main). "It starts by itself when its turn comes. Until then you can move it or take it off."

**A tapped word** opens its choices in the sheet's place:

- *the place:* "Where on the line?", "12 tasks are ahead of it now.": "Next, after the task under way"; "At the end";
  "After one I choose", "Then it also waits until that one has landed."; "Take this place" (main), "Go back";
- *the model:* "Which model?", "Billing's tasks run on Opus. A bigger one spends more of the week's budget, so it needs
  your passkey.": each with what it means ("Smaller and faster."), "As the project has it: Opus", and a bigger one with
  the lock; "Take this one" (main), "Go back";
- *the project, the route, the effort* the same way. A route with fewer checkpoints than the project's has the lock and
  its warning (:doc:`be-careful`).

**After it:** "Billing", "It is on the line", "“Send the invoice again” stands at the end, after 12 others. It starts by
itself when its turn comes.", "Done" (main), "Show it on the line", "Take it off again".

**When the words cannot be taken** the field stays as it is, with what is meant marked, and in ``bad``: "Not added: these
words name a private address. Write it without, and add it again."

On a Mac the sheet is the panel at the right, over the project's screen.

A new conversation
------------------

"New conversation" on a project's screen opens a sheet: "New conversation", "Open a new conversation?", "It opens on the
Mac, in the project's main folder. It stands beside the line and is yours: nothing in it starts by itself."; the
project; the field "Name"; the field "First message, if you like", "Leave it empty to start without one"; the row
"Model", "As the project has it.", a bigger one asking for the passkey; what was checked just now ("One conversation is
already open in Billing.", "While yours is open, the line there starts nothing new.", "The main folder has no unsaved
changes."); the row "Exact command and folder"; "Open the conversation" (main), "Go back".

**After it:** "Billing", "It is opening", "“Look at the slow report” opens on the Mac now. As soon as it is there you can
write to it from here.", "Open the conversation" (main), "Done".
