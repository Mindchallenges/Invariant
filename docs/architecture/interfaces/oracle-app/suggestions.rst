Suggestions
===========

.. ui:: The app's screen for suggestions
   :id: UI_APP_SUGGESTIONS
   :uses: COMP_APP_QUEUES, COMP_ORACLE_LINESCREENS, COMP_ORACLE_STOPSHEET, COMP_ORACLE_LINEROUTES
   :decided_by: DEC_ADR_045_B287, DEC_ADR_043_D9

   What was suggested and nobody decided: one row a project on the first screen, a list behind it, and each suggestion with its
   whole text and everything that can be done with it.

Boards 32 to 36, drawn and approved on 2026-12-31 (ADR-045 :ref:`ruling 51 <adr-045-ruling-51>`), in the words of
:ref:`ruling 37 <adr-045-ruling-37>`. The mockup is not in the repository, so this page is the design of record. How it works
behind the screens is :doc:`/architecture/functions/oracle-app/a-suggestion-is-answered`.

.. mermaid::

   stateDiagram-v2
       Lines --> List: a project's row, or "1 suggestion put off"
       Project --> List: its row
       List --> Lines: All lines
       List --> Suggestion: tap one, put off or not
       Line --> Suggestion: tap its stop
       Suggestion --> Asked: Put it on the line, Start it now, Bring it back
       Suggestion --> Times: Put it off
       Times --> Asked: pick a time
       Times --> Suggestion: Close
       Suggestion --> Asked: Dismiss, where no other suggestion waits
       Suggestion --> Which: Dismiss, where others do
       Which --> Asked: Dismiss all 3, or only this one
       Which --> Suggestion: Close
       Asked --> List: done
       Asked --> Suggestion: Go back

No agent waits for a suggestion and none starts by itself, so it is no call: it has no card, it is not counted in the name of the
browser's tab, and nothing alerts when one that was put off comes back.

32 · The first screen
---------------------

Between your calls and the lines, a row for each project that has any, in the order of the lines, one under the other with a thin
line between them: "**Billing:** 7 suggestions", the name in its colour, and below it in ``dim`` "None starts unless you take it.
The oldest is from 5 December."; of one, "It never starts unless you take it. It is from 5 December." The day is left out where
none is known. An arrow at the right; the whole row opens the list.

Those put off are not counted in it. With all of them put off there is no row. Among the counts below the lines stands "1 suggestion
put off, nothing is asked", which opens the list too; where more than one project has any, each has its own, "Billing: 2 suggestions
put off, nothing is asked".

The project's own screen has the same row, below its calls. The head of a line counts them as before, "12 to do, 36 finished, 7
suggestions", without those put off.

33 · The list
-------------

A screen of its own, ``suggestions`` (``?project=``), with the tab "Lines" lit. "All lines", back. The project in its colour, "6
suggestions" as the title, and the first line:

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - Case
     - It says
   * - several
     - "Nothing is asked of you. None of them starts unless you take it, and nothing happens if you leave them."
   * - one
     - "Nothing is asked of you. It never starts unless you take it, and nothing happens if you leave it."
   * - all put off
     - "Nothing is asked of you. All of them are put off." The title is "No suggestions"
   * - none
     - "Nothing is asked of you. Nothing is suggested here now."
   * - the project cannot be read
     - why, as its line has it, "Its line cannot be read on the Mac now.", under the title "Suggestions"

Then a row for each, the longest wait first and last those nobody knows a day of: its whole title, and under it "Suggested by the
backlog, 5 December. 2 others wait for it." By whom: "the backlog", "you", "Oracle", the task that made it, "“Round the totals”", or
"another task" where that is not known any more. One the project's own setting offers was put there all the same, so it says "Put on the line
by you, 5 December." The second sentence only where others wait.

At the end, folded, "1 put off": the same rows, those that come back first at the top, and under each "Comes back on 6
January.", "Comes back tomorrow, 1 January." or "Stays here until you look for it."

An address without a project shows the way to all lines.

34 · A suggestion, opened
-------------------------

A sheet over the list, and the same one where its stop is tapped on a line. From the top: the project, the whole title, Close;
"A suggestion: your yes starts it." in bold; on the ground of a block, "What it is to do" and the whole text, a paragraph for each of its lines;
then in ``dim`` "Suggested by the backlog on 5 December.", or, as in the list, "Put on the line by you on 5 December.", and of one put off also "You put it off. It comes back on 6 January." or
"You put it off until you look for it."

The text is the words the suggestion was made with; where an agent joined lines with " · ", since a first prompt is one line, each
is a line again. Without any it is what its item in the backlog says, without the marks of the
document it is from. With neither: "Nothing more than its title was written down."

What else is so stands below it, each only where it is:

- *Others wait for it:* "2 other suggestions wait for it:" and their titles; of tasks on the line "One task on the line waits for
  it:"; of both, "3 others wait for it, one of them on the line:".
- *It waits itself:* "It waits for “Tax table”." (or "“Tax table” and 1 more") "On the line it starts after that." and, where it can be started, "“Start it now” does
  not wait for it."; of what never comes "It waits for “Tax table”, which failed. On the line it would be cut off until you decide.";
  "It and 1 other wait for each other in a circle. On the line they would be cut off until you decide."
- *It cannot be started now:* "Another task here is not finished yet. Once none is left, it can be started."
- *It is on the line already,* since the project's settings ask before anything starts: "It is on the line already, and Billing
  starts nothing of this kind without your yes."; while it is put off, also "What stands behind it on
  the line waits as long.", or, of work the backlog put there, "While it is put off, nothing else from the backlog is suggested here."
- *It has no entry,* since it comes straight from the backlog: "It comes straight from the backlog, so it can be neither put off nor
  dismissed here. It is gone once you put it on the line, or once its item in the backlog is closed."

What only shows something, as "Read its design", stands there too, and then Technical details.

**The buttons stay in view** at the foot of the sheet while the text scrolls: "Put it on the line" (main); "Start it now" and "Put it off"
beside each other, of one put off "Bring it back" in the second's place; "Dismiss". One that is not possible is not drawn, the first
that is there is the main one, and why is said above.

35 · Put it off
---------------

A sheet over it, under "It stays a suggestion": "Put it off until when?" with four buttons, "Tomorrow, 1 January", "In a week, 7
January", "In a month, 31 January" and "Until I look for it"; and "Until then it is not counted on the first screen and nobody
reminds you. It stands in the list under “put off”, and you can bring it back or take it at any time." Close leads back to the
suggestion.

36 · Others wait for it
-----------------------

Where another suggestion waits for it, Dismiss first asks, on a sheet over it, "What becomes of those that wait for it?": "“Tax table” is dismissed. 2 other
suggestions wait for it:", or "wait for it, or for one that does:"; their titles; "Dismiss all 3" (main), of two "Dismiss both";
"Dismiss only this one"; and "If you dismiss only this one, the others wait for it no longer and stay suggestions. A task that is
already on the line is never dismissed here: it only stops waiting." Where exactly one task on the line waits for one of them, it is named in
the last sentence's place: "“Round the totals” is already on the line, so it is never dismissed here: it only stops waiting."

Where only tasks on the line wait, there is nothing to choose, and the confirm says that what waits for it waits for it no
longer.

The confirm, and after it
-------------------------

What is picked opens the confirm every action has (:doc:`screens`, board 3), with the exact command.

.. list-table::
   :header-rows: 1
   :widths: 26 42 32

   * - What
     - It asks
     - After it
   * - a time
     - "Put “Tax table” off?" "It stays a suggestion. It is not counted until 7 January, and nobody reminds you then."; with no day
       "It stays a suggestion. It is not counted any more, until you bring it back or take it."
     - "It is put off. It comes back on 7 January.", or "It is put off until you look for it."
   * - Bring it back
     - "Bring “Tax table” back?" "It is counted among the suggestions again. Nothing starts."
     - "It is counted again."
   * - Dismiss
     - "Dismiss “Tax table”?" "It goes from the list, and nothing else changes. Its item in the backlog stays there.", with "Dismiss it". The
       second sentence only where it has an item. Where something else changes the first is "It goes from the list.", and what changes is said last: "What waits for it waits for it no
       longer, and stays."; where it was a part of an item that nothing else holds (:doc:`/architecture/functions/oracle-app/a-suggestion-is-answered`), "The work it was a part of may start by itself now.", or, where the project only offers what is in the backlog, "The work it was a part of may be
       suggested now."; and where the project's own setting offered it, "The next task may be suggested in its place."
     - "It is dismissed."
   * - Dismiss all
     - "Dismiss “Tax table” and those that wait for it?" "These 3 suggestions go, and they are never started. What came from the
       backlog stays there. A task on the line that waits for one of them only stops waiting." After it, where that is so, "Work that one of them was a part of may start by itself now.", or
       "may be suggested now.", and "The next task may be suggested in its place."
     - "3 suggestions are dismissed."

"Put it on the line" and "Start it now" ask and end as on any stop. Once it is done the sheet over the list is closed, and the list
stands there as it is then. Opened from a line the sheet stays and says what has become of it, as any stop's does. What was refused or failed leaves the sheet open.
