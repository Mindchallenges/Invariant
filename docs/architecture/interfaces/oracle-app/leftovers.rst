Leftovers
=========

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`, and built by :need:`DEC_ADR_045_I26B`; the design before it is :need:`DEC_ADR_045_I26`. The two lists of tasks were drawn and approved on 2026-12-28
(:ref:`ruling 47 <adr-045-ruling-47>`) and are built by :need:`DEC_ADR_045_I27B`.

.. ui:: The app's screen for leftovers
   :id: UI_APP_LEFTOVERS
   :uses: COMP_APP_SESSIONS, COMP_ORACLE_LEFTOVERS
   :decided_by: DEC_ADR_045_I27B, DEC_ADR_045_I26B, DEC_ADR_045_I26, DEC_ADR_009_D15

   Tasks that nothing else on the first screen leads to, and conversations and folders that outlived their task, each with what can be done with it.

*Decided and not built* (:need:`DEC_ADR_051_D3`): a folder of a task that is over, with nothing in it that never landed, goes by itself after a day once the user has said yes to that on :doc:`storage`. "Nothing happens if you leave
them" and "A folder without a task is removed at the Mac" then hold only for the folders that stay, and the increment that builds it words both anew.

One screen, ``leftovers``, with no tab: the count under the lines opens it, and "Show the conversations" on a stop that an open conversation holds. A conversation that asks
something, or in which something is wrong, is none of these: it has its card. Nor is a task that calls, or that stands on its line around now: its card or its stop leads to it.

.. _oracle-app-leftovers:

Board 25 · What stayed behind
-----------------------------

1. "All lines", back. "Leftovers", and the first line.
2. **Tasks whose conversation is closed, 2,** a row each, those something can be done with first, then the longest quiet, and last the ones nobody knows since when; three and then "2 more", which opens in place.
3. **Tasks that have landed, 1,** in the same order.
4. **Conversations without a task, 5,** the same, those that can be closed first.
5. **Left-over folders, 2,** three and then "1 more", with no button.
6. "A folder without a task is removed at the Mac. Closing and removing always ask first." The first sentence is there only with such a folder. The second is "Closing always asks first." where only a conversation can be closed, "Removing always asks first." where only a task's folder can be removed, and is
   not there where neither can. Technical details: each task's id and branch, each conversation's id, each folder's name and branch, or that it is on none.

The count under the lines on the first screen counts all of them: "7 leftovers, nothing is asked".

.. list-table:: The first line
   :header-rows: 1
   :widths: 38 62

   * - Case
     - It says
   * - something is left
     - "No calls for you here. These things stayed behind, and nothing happens if you leave them."
   * - the same, and Oracle reopens a listed task's conversation by itself
     - "No calls for you here. These things stayed behind. If you do nothing, one task’s conversation reopens by itself, and nothing happens to the rest."; of several, "the conversations of 2 tasks reopen by themselves". Without a rest its half is not there. Where nobody can tell whether it is open: "… reopens by itself if it is closed."
   * - the same in a project that is paused
     - "No calls for you here. These things stayed behind, and nothing happens if you leave them. One task’s conversation reopens once you resume Website."; of several, "The conversations of 2 tasks reopen once you resume their projects, Billing and Website." Beside one that reopens by itself this stands last
   * - an open conversation keeps a project's next task from starting
     - "No calls for you here. But no task starts by itself in Website while a conversation is open there."; of two and more, "in Website and Billing". Only a conversation without a task is meant: one that a task has is on that task's stop. Where a listed task's conversation comes back as well, what the two rows above say of it follows
   * - the open conversation there asks something, so it is not in the list
     - "No task starts by itself in Website while a conversation is open there, and that one asks you something: its card is above the lines."; of several "those ask you something: their cards are above the lines."; where something is wrong in it, "that one needs you to look". Where another
       one in the list holds a second project: "No task starts by itself in Billing and Website while a conversation is open there. The one in Website asks you something: its card is above the lines."
   * - nothing is left
     - "No calls for you here. Nothing is left over."
   * - some project cannot be read
     - the line above, for what can be read, and below it "What is left over in Website cannot be read now." With nothing in the rest: "No calls for you here. Nothing is left over in the other project.", "in the other projects."
   * - of a project the tasks cannot be read, and what outlived them can
     - the line above, and below it "Which tasks of Website stayed behind cannot be read now."; after the other sentence, where both are so. Where nothing is left and no project could be read whole: "No calls for you here. Nothing is left over in what can be read."
   * - no project can be read
     - "What is left over cannot be read now. Oracle asks again by itself."
   * - the Mac has not answered yet, or not any more
     - "Reading…"; else what was read stays, and the header says how old it is. After a minute in which nobody looks at the page it lets go of all of it, since it holds what agents said (:need:`DEC_ADR_029_D24`),
       and says "Reading…" when somebody is back

*That one comes back* is said as long as Oracle tries it: up to three times, also while the next try is not due yet, and also where the line itself starts nothing by itself. Once the third is spent, or for a task that has landed, it does not, and the first case above holds.

**A task's row:** "“A menu for the shop”, a task in Website", or "A task in Website" where it has no name that is plain words; how it stands; one button at most. Its name opens the task's own screen (:doc:`task`), and what a button asks and does is the same as there.

.. list-table:: How a task whose conversation is not open stands, the sentences one after the other
   :header-rows: 1
   :widths: 42 58

   * - State
     - It says
   * - Its conversation was closed, and it is known when
     - "Its conversation was closed 2 days ago."; where the time is not known, "Its conversation is closed."
   * - Its program is gone, and it never said that it ends
     - "Its conversation ended without a word. It was last active 5 hours ago."; the second only where that is known
   * - No conversation of it is on record
     - "No conversation of it is known."
   * - Nobody can tell whether it is open
     - "It cannot be told whether its conversation is still open."
   * - The line opens it again, or would without a pause
     - what its own screen says: "Its conversation closed, and it reopens by itself.", "Its conversation closed, and it reopens once you resume the project.", and the two for one nobody can tell of
   * - *then,* where it has a plan
     - "3 of 5 parts of its plan are done."; "The one part of its plan is done.", "… is not done yet."
   * - *last,* where nobody can tell, and it does not come back
     - "Look on the Mac before you reopen it.", with a button that reopens it; else "To know, look on the Mac."
   * - *last,* where it is closed, does not come back, and no button reopens it
     - "Go on with it in a new conversation on the Mac."

*Its button* is the step the engine recommends for it, by the name that step has on the task's screen: "Reopen the conversation" as a rule. Where none can run there is no button.

.. list-table:: How a task that has landed stands, whether or not it is still on its line
   :header-rows: 1
   :widths: 42 58

   * - State
     - It says
   * - It has landed
     - "It landed yesterday.", "It landed today.", "It landed 5 days ago.", by the Mac's days; "It has landed." where the time is not known
   * - *then,* its folder is there
     - "Its folder and branch are still on the Mac."
   * - *then,* its folder is not there any more
     - "Its folder is gone from the Mac already; its branch may still be there."
   * - *then,* it never had a folder of its own
     - "It has no folder of its own, so nothing of it is to be removed here."
   * - *then,* where it has a folder and no button removes it
     - "Remove them on the Mac."; of one whose folder is gone, "Put it away on the Mac."
   * - *last,* nobody can tell whether its conversation is open
     - "It cannot be told whether its conversation is still open."

*Its button* is "Remove its folder and branch"; one that never had a folder has none, here and on its own screen, whose first line says the same of its folder as its row here (:doc:`task`). The sheet says that it cannot be undone. Where the engine recommends something else first, that step's own name stands on it ("Run the tests again").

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
   * - The same, and it never had a task
     - "Still open on the Mac, quiet for 2 days. It never had a task."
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
     - the same; which two stands under the technical details
     - (on the Mac)
   * - Open, and something about it is not known
     - "Still open on the Mac, quiet for 2 days. It cannot be closed from here:" and why, one of these; then "Close it on the Mac."
     - (on the Mac)

*Where Terminal has to be started anew* (:need:`DEC_ADR_045_I27B`), since the conversation was opened from inside another one's: after what the table says, and only while it is open, "It may be drawn wrong and not be kept whole on the Mac. Once nothing is under way in Terminal there, quit it and open it again."
Terminal is itself the thing meant, so it goes by its name.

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

**Closing one:** the host's sheet. Over it "In Website, in its main copy", as of every step; "Close this conversation?"; "The agent ends, and then its place on the Mac closes. The conversation is kept there and can be opened again. No task uses it, and that is looked at once more when you confirm."; what ends, with how long it is quiet, "The conversation in Website, quiet for 2 days"; "Close the conversation" (main), "Go back"; the exact command and folder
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

*Where the board says nothing* (*design readings*): "Give the conversation its task" has the sheet that step has on every screen. The heading of the first list is as it was drawn; of a task in it whose conversation nobody can tell of, its own row says so. A task that is on a line is not listed while its stop is one of those around now,
since that stop opens it; one that has landed is, since its stop is among the finished ones. On a Mac it is the same column.
