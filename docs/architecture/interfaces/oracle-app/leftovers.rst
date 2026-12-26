Leftovers
=========

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`, and built by :need:`DEC_ADR_045_I26B`; the design before it is :need:`DEC_ADR_045_I26`.

.. ui:: The app's screen for leftovers
   :id: UI_APP_LEFTOVERS
   :uses: COMP_APP_SESSIONS, COMP_ORACLE_LEFTOVERS
   :decided_by: DEC_ADR_045_I26B, DEC_ADR_045_I26, DEC_ADR_009_D15

   Conversations and folders that outlived their task, and closing one.

One screen, ``leftovers``, with no tab: the count under the lines opens it, and "Show the conversations" on a stop that an open conversation holds. A conversation that asks
something, or in which something is wrong, is none of these: it has its card.

.. _oracle-app-leftovers:

Board 25 · What stayed behind
-----------------------------

1. "All lines", back. "Leftovers", and the first line.
2. **Conversations without a task, 5,** a row each, those that can be closed first, then the longest quiet, and last the ones nobody knows since when; three and then "2 more", which opens in place.
3. **Left-over folders, 2,** three and then "1 more", with no button.
4. "Folders are removed at the Mac. Closing always asks first, and looks again whether anybody uses the conversation.", each sentence only where there is such a thing. Technical details: each conversation's id, each folder's name and branch.

.. list-table:: The first line
   :header-rows: 1
   :widths: 38 62

   * - Case
     - It says
   * - something is left
     - "No calls for you here. These things outlived their task, and nothing happens if you leave them."
   * - an open conversation keeps a project's next task from starting
     - "No calls for you here. But no task starts by itself in Website while a conversation is open there."; of two and more, "in Website and Billing". Only a conversation without a task is meant: one that a task has is on that task's stop
   * - the open conversation there asks something, so it is not in the list
     - "No task starts by itself in Website while a conversation is open there, and that one asks you something: its card is above the lines."; of several "those ask you something: their cards are above the lines."; where something is wrong in it, "that one needs you to look". Where another
       one in the list holds a second project: "No task starts by itself in Billing and Website while a conversation is open there. The one in Website asks you something: its card is above the lines."
   * - nothing is left
     - "No calls for you here. Nothing is left over."
   * - some project cannot be read
     - the line above, for what can be read, and below it "What is left over in Website cannot be read now." With nothing in the rest: "No calls for you here. Nothing is left over in the other project.", "in the other projects."
   * - no project can be read
     - "What is left over cannot be read now. Oracle asks again by itself."
   * - the Mac has not answered yet, or not any more
     - "Reading…"; else what was read stays, and the header says how old it is. After a minute in which nobody looks at the page it lets go of all of it, since it holds what agents said (:need:`DEC_ADR_029_D24`),
       and says "Reading…" when somebody is back

**A conversation's row:** "A conversation in Website", or "“Mend the header”, a conversation in Website" where it was opened with a name that is plain words; how it stands; what the agent said last. Its name opens the conversation while it is open.

.. list-table:: How a conversation stands
   :header-rows: 1
   :widths: 30 42 28

   * - State
     - What it says
     - What can be done
   * - Open, quiet, and all is known of it
     - "Still open on the Mac, quiet for 2 days."
     - "Close it"
   * - The one task without a conversation could be its own
     - "Still open on the Mac, quiet for 2 days. One task in Website has no conversation; this may be it."
     - "Give the conversation its task"
   * - The same, of one that is in use, or was within the last hour
     - "In use on the Mac, or it was a moment ago. One task in Website has no conversation; this may be it."
     - "Give the conversation its task"
   * - In use, or used within the last hour
     - "In use on the Mac, or it was a moment ago, so it is left alone. Whether it can be closed is looked at once it has been quiet for an hour."
     - (nothing until then)
   * - Closed already
     - "It has closed already. It goes from this list by itself within a day."
     - (nothing is to be done)
   * - Nobody can tell whether it is open
     - "It cannot be told whether it is still open. Look at it on the Mac."
     - (on the Mac)
   * - Two programs say that they are it
     - the same
     - (on the Mac)
   * - Open, and something about it is not known
     - "Still open on the Mac, quiet for 2 days. It cannot be closed from here:" and why, one of these; then "Close it on the Mac."
     - (on the Mac)

*Why it cannot be closed from here,* one for each reason the engine has: "its program could not be looked at"; "it is not known when its program started"; "its program may be a newer one"; "the records of the programs on the Mac could not be read"; "another conversation is
in its place now"; "its folder could not be read"; "it was started outside of this project"; "a task of another project uses it"; where the engine names none, "not all is known of it".

**Last said:** "Last said: “The contact form is live.”", the first sentence, where it is plain words; else the line is not there, nor where the answer begins with a block of code, a table or a rule.

.. list-table:: A folder, "A folder in Billing"
   :header-rows: 1
   :widths: 40 60

   * - State
     - It says
   * - everything in it has landed
     - "No task uses it. Everything in it has landed."
   * - something in it has not
     - "No task uses it. 1 change in it never landed.", "3 changes in it never landed."
   * - git cannot answer
     - "No task uses it. It cannot be told whether everything in it has landed."

**Closing one:** the host's sheet. Over it "In Website, in its main copy", as of every step; "Close this conversation?"; "The agent ends, and then its place on the Mac closes. The conversation is kept there and can be opened again."; what ends; "Close the conversation" (main), "Go back"; the exact command and folder
under a row; for how long the yes stands.

.. list-table:: After the yes
   :header-rows: 1
   :widths: 38 62

   * - State
     - It says
   * - closed
     - "Done", "The conversation is closed."; or "The conversation is closed. Its empty terminal tab is still open on the Mac; close it there." The row is gone
   * - it was used, or changed, since the sheet opened
     - "It is not as it was when you looked, so it was left alone."; its row says how it stands now
   * - it is gone
     - "It is not there any more."
   * - a task uses it now
     - "It did not close", "A task uses it now, so it was left open."
   * - another program is in its place
     - "It did not close", "Another conversation is in its place now, so it was left alone."
   * - its program ended by itself before that
     - "It did not close", "It had ended by itself before that."
   * - it did not end in time
     - "It did not close", "The agent did not end in time, so the conversation is still open."

Where nothing was done, "Nothing was done." stands beside the reason, once.

*Where the board says nothing* (*design readings*): what was looked at before closing stands in the row, which the sheet repeats in no words of its own; "Give the conversation its task" has the sheet that step has on every screen. Whether the terminal app has to be
started anew is said at the Mac alone. On a Mac it is the same column.
