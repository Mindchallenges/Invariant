Notes on a document, and the tasks behind it
============================================

What boards 11 and 12 draw beside a document's text, approved with them (ADR-045 :ref:`ruling 15 <adr-045-ruling-15>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`. The design behind it is :need:`DEC_ADR_045_I24`, and :need:`DEC_ADR_045_I24B` as it is built; that an agent sorts a note is
:ref:`ruling 45 <adr-045-ruling-45>`. What becomes of a note is :doc:`/architecture/functions/oracle-app/a-note-finds-its-way`.

.. ui:: The app's notes on a document
   :id: UI_APP_NOTES
   :uses: COMP_APP_DOCUMENTS, COMP_ORACLE_DOCUMENTS_NOTES, COMP_ORACLE_DOCUMENTS_TASKS
   :decided_by: DEC_ADR_045_D12, DEC_ADR_045_I24, DEC_ADR_045_I24B

   A note left on a section, what became of it, and which tasks a page is the design of.

It is no screen of its own: all of it stands on a page of the Library (board 11 in :doc:`screens`). Every sentence below comes from the Mac but the
names of the parts, the buttons and what the app says where the Mac does not answer.

.. mermaid::

   flowchart TD
       PAGE["a page of the Library"] -- "Leave a note, at a heading or a need" --> SHEET["board 12: the sheet"]
       SHEET -- "Add to the backlog" --> MARK["the mark at the section, and Your notes"]
       SHEET -- "Send to the agent" --> SENT["what was sent, at the section, with Undo"]
       MARK -- "1 note" --> MINE["that section's notes"]
       MINE -- "Show it on the line" --> LINE["its stop on the project's line"]
       PAGE -- "Tasks behind this page: Show it on the line" --> LINE
       LINE -- "Read its design" --> PAGE

.. _oracle-app-notes-page:

Beside the text (board 11)
--------------------------

In a window of 1280 pixels and more a column at the right: **Tasks behind this page**, then **Your notes**. "Leave a note" stands at each heading and at each need, and beside
it the mark where notes are.

*Where the board says nothing* (*design readings*):

- **With less room** each part is a sheet behind its name, in the row where "Chapters" is: "Tasks behind this page, 3", "Your notes, 2". So the text stays
  the first thing on a phone.
- **A part with nothing in it is not drawn,** nor its name.
- **The page's title is a heading too.** Its "Leave a note" is for the page as a whole, and for the need it is about where it is about one; the notes of a section that is gone stand there.
- **The first line of the page follows its notes.** "No calls for you here. Read it; nothing changes if you do not." is what it says where that is so. Above a note nobody sorts any more it is "A note here is not sorted yet. Until you try again, it
  stays as it is.", or "2 notes here are not sorted yet. Until you try again, they stay as they are."; above one whose sorting calls for the user "The task that sorts a note here needs you. Until you look at it, the note waits.", or "The task that sorts
  2 notes here needs you. Until you look at it, they wait.". One the user stopped, and one that is tried again by itself, asks for nothing.
- **Three rows stand,** the rest behind "5 more", which opens in place; the keyboard goes on with the first of them. In "Your notes" first what may want something of the user, then what is open, then what is over, the newest
  first in each; in "Tasks behind this page" what is open first, then the newest.
- **A note's row:** the section it stands on, the words as they were typed, how it stands, and under it what can be done with it. "On a section that is gone: “Tokens”" where its heading
  is there no more.
- **The mark** is a button, "1 note" or "2 notes", and "2 notes, 1 not sorted" where one was stopped or cannot be handed over. It opens the notes of that section in a sheet, the same rows as in "Your notes".
- **Where a note stands** is looked for by its place, else by its heading, else it is on top.
- **It is read again** every ten seconds while a note is on its way, else each minute, and after everything that was done from the app; and each two seconds while a message to an agent is being typed; one held for its Undo is looked at as soon as that is over.

.. list-table:: "Your notes" and "Leave a note", state by state
   :header-rows: 1
   :widths: 27 45 28

   * - State
     - What it says
     - What can be done
   * - The Mac has not answered yet
     - nothing: neither the part nor a button is drawn
     - read the page
   * - No note on this page
     - the part is not drawn
     - "Leave a note" at each heading
   * - There are some
     - the rows above
     - by each note's own state, below
   * - The notes cannot be read
     - in the part: "Your notes cannot be read now. None of them is lost."
     - it is asked again by itself; no "Leave a note" until then
   * - The Mac does not answer any more
     - what was read stays as it was, and the header says how old it is
     - it is asked again by itself
   * - A draft is shown
     - nothing of it is drawn: a note is left on what has landed
     - "Show what has landed" in the banner
   * - What the line says cannot be read
     - of a note that waits "Waits to be sorted.", of one that became an item "In the backlog."
     - change, take back, as below

.. _oracle-app-note-states:

How a note stands
-----------------

The first row that holds is what it says. "Try again", "Change it" and "Take it back" are its buttons; where it says that it opens something, "Show it on the line"
does. The tone is plain but where it says otherwise.

.. list-table::
   :header-rows: 1
   :widths: 30 46 24

   * - State
     - What it says
     - What can be done
   * - *No item yet.* It was kept this moment
     - "Kept. It goes to an agent to be sorted."
     - change, take back
   * - The line cannot be written
     - ``warn``: "Kept. The line cannot be written just now; it is tried again by itself."
     - change, take back
   * - The sorting did not finish, or did not start
     - ``warn``: "Not sorted yet: the task for it did not finish."
     - change, try, take back
   * - It was left unsorted twice
     - ``warn``: "Not sorted yet: two tasks ended without it."
     - change, try, take back
   * - The user took the sorting off the line
     - "Not sorted: you took that task off the line."
     - change, try, take back
   * - No item came of it
     - "No item came of it. The agent says: “<why>”"
     - change, take back
   * - Its sorting is under way, and calls for the user
     - ``warn``: "The task that sorts it needs you."
     - it opens that task
   * - Its sorting is under way
     - "An agent is sorting it now."
     - it opens that task; another note can be left
   * - It waits; what is put on the line starts only by hand, and the line is paused
     - "Waits to be sorted, once you resume the line and start “Sort your notes” there."
     - change, take back; it opens the line
   * - It waits; the line is paused
     - "Waits to be sorted. The line is paused, so that waits until you resume it."
     - change, take back; it opens the line
   * - It waits; what is put on the line starts only by hand
     - "Waits to be sorted, once you start “Sort your notes” on the line."
     - change, take back; it opens the line
   * - It waits; something else holds the line
     - "Waits to be sorted. Nothing starts on the line now; the line says why."
     - change, take back; it opens the line
   * - It waits; somebody had its sorting wait for something
     - "Waits to be sorted. The line says why."
     - change, take back; it opens the line
   * - It waits; other tasks are before its sorting
     - "Waits to be sorted. 2 tasks are before that."
     - change, take back; it opens the line
   * - It waits; tasks run side by side
     - "Waits to be sorted. Its turn comes at the latest when the parallel tracks are done."
     - change, take back; it opens the line
   * - It waits; a task is under way
     - "Waits to be sorted. That comes next, when the task under way is done."
     - change, take back; it opens the line
   * - It waits, and nothing keeps it
     - "Waits to be sorted. That starts by itself soon."
     - change, take back; it opens the line
   * - It waits, and the line cannot be read
     - "Waits to be sorted."
     - change, take back
   * - *It has an item.* Its work has landed
     - "The work has landed."
     -
   * - It was given up
     - "It was dropped."
     -
   * - Its task is under way
     - "Being worked on."
     - it opens that task
   * - Its task did not finish
     - "In the backlog. A task for it did not finish."
     - it opens that task
   * - On the line, and starts only by hand
     - "In the backlog, and on the line. It starts when you start it."
     - it opens its stop
   * - The backlog put it on the line, and what the backlog puts there starts only by hand, whatever else does
     - the same
     - it opens its stop
   * - On the line
     - "In the backlog, and on the line. 4 tasks are before it.", or "… It stands first on the line."
     - it opens its stop
   * - The backlog put it on the line, and that starts by itself, though what the user puts there does not
     - the same: "… It stands first on the line.", or "… 1 task is before it." behind one that waits for the user's start
     - it opens its stop
   * - Not on the line
     - "In the backlog, not on the line."
     -
   * - The line or the backlog has not been read since
     - "In the backlog."
     -

*Who starts a task* is asked of the task and never of the line alone. What the backlog put there starts by the backlog's setting (``oracle.chain.backlog``), everything else by the line's (``oracle.chain.queue``), the task
that sorts the notes too; a suggestion never starts by itself. *Before it* are the queued tasks the line does not go past: it goes past a suggestion, and past what the backlog put there where that starts only by
hand. One of the user's that waits for their start is before it, since nothing behind that starts until then. One that waits for something
is counted, since it goes first again once that is over. On parallel tracks the batch starts its own, whatever the line's setting says (:need:`DEC_ADR_046_I8`). What is read of the line does
not say which those are, so a note says there how it is once they are done.

Where an item was there before, its row begins "An item that was there covers it: “<title>”." and goes on with the item's own sentence. A stopped note whose task was started once more on the line, by hand or for another note, stands as any note that waits,
since that task sorts it too.

*Private text in the section itself* is the document's, so nobody could change it on the sheet. The note is kept without it: without the sentence where that has it, under the page's title where the heading has it, and under "This page" where the title has it too. The
address of the section is made of its heading, so it goes with it, and so does an address or a need's id that has private text itself. The note then stands where its heading is, else on top. Until it is
sorted, "Private text in that section was left out of it." follows what the row says.

*When something is tapped* it is looked at once more, since a project's line is written by many hands, and the row says how it stands by then:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - What was found
     - What it says
   * - An agent sorts it now
     - "An agent is sorting it now, so it cannot be changed. Leave another note.", or "An agent is sorting it now, so it cannot be taken back."
   * - It has an item by now
     - "It became an item in the backlog, so it stays as it is. Leave another note."
   * - It was taken back on another device
     - "This note is not here any more."
   * - The Mac cannot write them
     - of "Take it back" and "Try again": "The Mac cannot write notes now. Nothing was changed."; of other words as on the sheet, below
   * - It is on its way
     - "One moment.", and no button can be tapped
   * - The Mac did not answer
     - "The Mac did not answer. Look how it stands, then try again."

**The card** under what waits stands for the second and third ``warn`` alone, once for a project: "A note for Billing is not sorted yet", or "2 notes for Billing are not sorted yet"; "The task for it did not finish. Until you try again, it
stays as it is.", or "Two tasks ended without it. Until you try again, it stays as it is." (of several: "them", "they stay as they are"); "Look at it" opens the page at the note. Where that page is in the documents no more, it opens the task that did not finish, and where that is gone too it says "Its page is not there any more. Leave the note again on another one."

.. _oracle-app-note-sheet:

Leaving a note (board 12)
-------------------------

A sheet: the project and the page's title; "Leave a note"; "On: Tokens"; the sentence it is about, quoted; the field "What is wrong or missing?"; what becomes of it; "Add to the backlog" (main) and "Send to the agent".

- **The sentence** is the text the reader has marked in that section, else the section's first sentence; at most 300 letters. A section that begins with a drawing or a table has none, and nothing stands there.
- **What becomes of it** is board 12's sentence, "It becomes an item in Billing’s backlog, with a link back to this section.", and one after it. That begins "An agent sorts it first", and where what is put on the project's line starts only by hand ", once you start
  that on the line" follows. It ends with the first of these that holds:

  .. list-table::
     :header-rows: 1
     :widths: 42 58

     * - The project's backlog
       - How the sentence ends
     * - The settings cannot be read
       - "An agent sorts it first.", which is so in every project
     * - It is not put on the line, and starts by itself
       - "… It starts by itself once nothing is left to start on the line."
     * - It is not put on the line
       - "… It goes on the line when you put it there."
     * - It is put on the line, and starts only by hand
       - "… and gives it a place on the line by how important it is. It starts when you start it."
     * - Any other
       - "… and gives it a place on the line by how important it is."

  While the line is paused "The line is paused, so this waits until you resume it." follows, where the sorting would start by itself.
- **What is typed stays** through a refusal, a reload and an answer that never came, until it was kept or the reader taps "Go back"; "Close" only puts the sheet away. **Words that were refused as private do not:** they stay in the field until they are changed or the sheet is closed, and the
  browser keeps the rest without them.
- **A second tap is the same note.** One that is sent again with other words, since its first answer never came, is that note with these words.

.. list-table:: The sheet, state by state
   :header-rows: 1
   :widths: 27 45 28

   * - State
     - What it says
     - What can be done
   * - It opens
     - as above
     - type; "Go back"
   * - Nothing is typed
     - the same; neither button can be tapped
     - type
   * - 200 letters are left, and fewer
     - how many, under the field; 2000 at most
     - go on
   * - It is on its way
     - "Keeping it." in the button's place
     - wait
   * - It was kept
     - the sheet closes, and the mark at the section has the keyboard
     - read on
   * - Only spaces are in it, or more than 2000 letters
     - ``bad``: "There is nothing written yet. Nothing was kept.", or "A note holds at most 2000 letters. Nothing was kept."; the app lets neither be sent
     - go on
   * - Private text is in it
     - ``bad``: "There is private text in it, so nothing was kept. Change the marked words, then add it again." The words are marked in the field and named for a screen reader
     - change them
   * - The Mac did not answer
     - ``bad``: "The Mac did not answer. What you typed is still here."
     - "Try again", which is the same note
   * - The notes cannot be written
     - ``bad``: "The Mac cannot keep notes now. Nothing was kept, and what you typed is still here."
     - "Try again"
   * - The project is not on this Mac any more
     - ``bad``: "This project is not registered on this Mac."
     - "Go back"
   * - The project has no backlog
     - in the place of what becomes of it: "Billing has no backlog, so a note cannot be kept for it."
     - "Send to the agent", as the main button
   * - It has no backlog, and no agent is at work
     - that, and "While a task is under way there, you can send one to its agent."; no field
     - "Go back"
   * - It is changed
     - "Change your note" over the same field with its words; "It is sorted with these words."
     - "Keep it" (main), "Go back"
   * - An agent began to sort it meanwhile
     - how it stands, in the place of that sentence; what is typed can still be read
     - "Go back"

"Take it back" asks once, on the same sheet: "Take this note back?", "Nobody has sorted it yet. It is gone then.", or "It is gone then." where no item came of it; "Take it back" (main), "Go back".

.. _oracle-app-note-agent:

Sending it to the agent
-----------------------

A note for a task that is under way now: one message in that task's conversation, and nothing in the backlog. The task that sorts the notes is none of them, since it works on no document.

.. list-table::
   :header-rows: 1
   :widths: 27 45 28

   * - State
     - What it says
     - What can be done
   * - No task is under way in the project
     - the button is not drawn
     - "Add to the backlog"
   * - One can be written to
     - "Send to the agent"
     - send it
   * - Several can be
     - "Send to an agent", then "Which one?" with the tasks by their titles; the one that changes this page first
     - pick one, then "Send it" (main); "Go back" to the field
   * - None of them can be written to
     - in the button's place: "The agent cannot be written to now. Look at its conversation."
     - "Add to the backlog"
   * - It is on its way to the Mac
     - "Sending it." in the button's place
     - wait
   * - It is held for its Undo
     - under the section's heading: "Sending"
     - "Undo", for five seconds
   * - The agent is at work
     - "It is sent when the agent is done"
     - "Take it back"
   * - It was typed, then it arrived
     - "Sent, checking that it arrived", then "Delivered"
     -
   * - Nobody knows whether it arrived
     - ``bad``: "Not confirmed. Look at it on the Mac."
     - look at the conversation
   * - It was not sent
     - ``bad``: "Not sent: someone is typing on the Mac.", and so for each reason :doc:`conversation` has
     - "Send it again" where that can help: the sheet, with its words as long as the app still has them
   * - Taken back
     - nothing stands there any more
     - the sheet can be opened again, and has its words
   * - That task's work has landed by then
     - ``bad``: "This task is not under way any more. Nothing was sent."
     - "Add to the backlog"
   * - The Mac cannot be read
     - ``bad``: "The Mac cannot be read now. Try again in a moment."
     - "Try again"

It stands there for ten minutes after it was over, on the device it was sent from, and is gone with a new start of Oracle, as in the conversation itself.

.. _oracle-app-tasks-behind:

Tasks behind this page
----------------------

.. list-table::
   :header-rows: 1
   :widths: 27 45 28

   * - State
     - What it says
     - What can be done
   * - The Mac has not answered yet, or a draft is shown
     - the part is not drawn
     - read the page
   * - No task names this page
     - the part is not drawn
     - read the page
   * - There are some
     - each by its title, with how it stands: under way, "Being worked on."; then on the line, in its order, "On the line."; then "A suggestion."; then what is over, the newest first: "It landed today.", "It landed 2 days ago.", "It landed on 12 Dec.",
       or "It landed." where nobody knows when; "It did not finish."; "Another task does its work too."; "It is finished." where it had no conversation of its own
     - "Show it on the line", which opens it there
   * - There are more than three
     - "5 more"
     - they open in place
   * - The project, the page or its documents are gone
     - the part is not drawn: the page says so itself
     - what the page says
   * - The project's line cannot be read
     - in the part: "Which tasks are behind this page cannot be read now."
     - it is asked again by itself
   * - An entry has left the line meanwhile
     - its row is gone with the next look; tapped before that, the line opens where it stands now
     - look at the line

.. _oracle-app-read-its-design:

"Read its design"
-----------------

On a stop's sheet, where a kind of stop has a place for it (:need:`DEC_ADR_045_I5`), and on a task's own screen under "More you can do": "Read its design", "The page in the Library it is built from." (:doc:`task`). Which page that is: the need of its increment, else the needs its item says decide it, else the first
page its landing changed. A page that only leads to others, or that holds items of the backlog, is none of the last: nearly every landing changes those.

.. list-table::
   :header-rows: 1
   :widths: 40 34 26

   * - State
     - What it says
     - What can be done
   * - Its increment, its item or its landing names a page that has landed
     - the button, or the row
     - it opens the page, at the need where one is named
   * - None of them names one, or the page is in a draft alone
     - it is not drawn
     - the rest of the sheet
   * - The project's documents are not there, or are being made
     - it is not drawn
     - the rest of the sheet; it comes once they are
   * - A task that was joined into another, or is only suggested
     - as of any other, by its own item
     - it opens the page
