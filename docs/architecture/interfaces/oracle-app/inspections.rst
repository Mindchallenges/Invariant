Inspections, and one landing
============================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`, and built by :need:`DEC_ADR_045_I26B`; the design before it is :need:`DEC_ADR_045_I26`.

.. ui:: The app's screens for inspections
   :id: UI_APP_INSPECTIONS
   :uses: COMP_APP_REVIEWS, COMP_ORACLE_INSPECTIONS
   :decided_by: DEC_ADR_045_I26B, DEC_ADR_045_I26, DEC_ADR_043_D5, DEC_ADR_040_D9

   What the agents found on work that has already landed: what stands out is named, the rest is
   counted, and a finding can be sent back.

Two screens of one feature, with no tab: ``inspections``, opened by the count of landings under the lines, and ``landing`` (``?id=``), opened from
there and by "See what changed" on a stop. Every sentence below comes from the Mac but the names of the parts, "Back" and what the app says where the Mac does not
answer.

.. mermaid::

   flowchart LR
       COUNT["118 landings in 14 days, 4 worth a look"] --> LIST["Inspections"]
       LIST -- "a card, or a row of its days" --> ONE["one landing"]
       STOP["a finished stop: See what changed"] --> ONE
       ONE -- "why you disagree, then Send it back" --> SHEET["the sheet: once more, and yes"]
       SHEET -- "done" --> ONE

.. _oracle-app-inspections:

Board 24 · The list
-------------------

1. "All lines", back. "Inspections", and the first line.
2. **Worth a look, 4,** a card each, three and then "1 more", which opens in place: the project and when it landed, the title, which is that of its task
   on the line while it is there, else what the task's conversation goes by, why in a pill, and one sentence.
3. **All clear, 34,** a row for some days, which opens in place to its landings, the newest first: "Today", "Yesterday", "Earlier this week" (from Monday), "Last week", then "Week of 7 December",
   by the Mac's calendar.
4. What the numbers leave out, and "Landings are kept here for 14 days."

**On a Mac** what is worth a look stands at the left and the rest at the right. A part with nothing in it is not drawn.

.. list-table:: The first line of the list
   :header-rows: 1
   :widths: 34 66

   * - Case
     - It says
   * - There are landings
     - "No calls for you here, and you sign none of it. It is what the agents found on work that has already landed. If a finding looks wrong, send it back: a follow-up then goes first on its line." The last sentence is not there where none of these projects keeps a backlog
   * - Nothing landed in those days
     - "No calls for you here. Nothing has landed in the last 14 days.", and where the projects keep them for different times, the shortest of these
   * - No project can be read, or the read failed
     - "What the agents found cannot be read now. Oracle asks again by itself, and nothing is lost." Why is under Technical details
   * - One of several projects cannot be read
     - the first line above, or, where nothing landed in the others, "No calls for you here. In what can be read, nothing has landed in the last 14 days."; under the rest "Website cannot be read now, so its landings are missing here."
   * - The Mac has not answered yet, or not any more
     - "Reading…"; else what was read stays, and the header says how old it is

.. list-table:: Why a landing is worth a look, in this order; the first is the pill
   :header-rows: 1
   :widths: 30 26 44

   * - It landed
     - The pill
     - Its sentence
   * - with a finding you sent back, whose follow-up has not landed
     - "You sent 1 finding back"
     - "Its follow-up is not done yet.", "Their follow-ups are not done yet."
   * - with a finding that failed and stands
     - "Landed with 1 fail", "Landed with 2 fails"
     - the finding's own house rule in plain words: "“A new test fails first” was not met."; for more than one "2 house rules were not met."
   * - under a pass you gave
     - "Landed under your pass"
     - "You gave “Each screen says what is asked” a one-time pass."; an exception for a file is "You allowed one place to break “…”.", "You allowed 2 places to break “…”."; a checkpoint you had it go past "You let it go past a checkpoint.", "You let it go past 2 checkpoints."; several are joined

A pass is said beside the first reason too: it is the second sentence of the card. A rule whose name is not known any more is "a house rule that is gone"; where the
project's house rules cannot be read at all, "a house rule", since nobody knows whether it is gone.

.. list-table:: A row of days, and a landing in it
   :header-rows: 1
   :widths: 40 60

   * - Case
     - It says
   * - each was judged and passed
     - "3 landings, every one a pass"; "1 landing, a pass"
   * - some had no rule to judge: none applied to it, or not one of them judged it
     - "3 landings, 1 with no rule to judge"; "1 landing, no rule to judge"
   * - a landing in it
     - its title, "Billing, 2 hours ago", and "11 pass, 3 not applicable" or "No house rule applied to it."

*What the numbers leave out:* "5 of these landings had no rule to judge."; "2 of these landings do not say which change they are." (its commit was not kept); "The house rules of Website cannot be read, so its findings
go without their names."; "The line of Website cannot be read, so what you sent back may be missing here." *How long:* "Landings are kept here for 14 days.", or, where the projects differ, "Landings are kept here for 7 to 30 days, as each project has it." By what a project sets that stands under the technical details: "Set for each project with", "oracle.reviews.days".

.. _oracle-app-landing:

One landing
-----------

1. "Inspections", back. "**Billing**, landed 2 hours ago", the title, the first line.
2. How many: "1 fail", "11 pass", "3 not applicable", each only where there is one.
3. What let it land beside its inspection, a sentence each: the passes of the table above, and for a finding you sent back "You sent 1 finding back. Its follow-up is not done yet."
4. **Did not pass, 1,** all of its rows, opened, with none folded away: the house rule's name, "Fail", what was found, who inspected it, and why it cannot be sent back.
5. **Passed, 11,** a row each with "Pass", three and then "8 more". One opened says what was found, who inspected it, then the field "Disagree? Say why, for the agent" (1 to 280 letters) and "Send it back". Under it: "Sending it back
   files a follow-up with your note and puts it first on Billing's line. The work that landed stays as it is."
6. **Not applicable, 3,** a row each with why, and the same when it is opened.
7. Technical details: the landing's commit and task, and of each finding its rule's id, who inspected it on what, what it cites, what was read for it and its text; and of each time it was judged before, the same (:need:`DEC_ADR_045_I27B`).

.. list-table:: The first line of a landing
   :header-rows: 1
   :widths: 40 60

   * - Case
     - It says
   * - it is there, with findings
     - "No calls for you here. The work has landed, and nothing changes if you do nothing."
   * - no house rule applied to it
     - "No calls for you here. The work has landed, and no house rule applied to it."
   * - a finding was sent back and its follow-up is not done
     - "No calls for you here. The work has landed and stays, and a follow-up for what you sent back is on the line."; "… and follow-ups for what you sent back are on the line." It is said of one that failed there too
   * - it is not kept any more, or never was a landing
     - 404: "This landing is not kept any more. No calls for you here."
   * - its project cannot be read now
     - 503: "What was found on it cannot be read now. Oracle asks again by itself."

.. list-table:: A finding, state by state
   :header-rows: 1
   :widths: 30 42 28

   * - State
     - What it says
     - What can be done
   * - *Pass,* or *not applicable*
     - its mark at the right; opened: what was found
     - the field, "Send it back"
   * - *Not applicable,* why
     - under its name: "It does not apply here: no screen was changed." The condition is the rule's own, in plain words; else "It does not apply here."
     - the same
   * - *Fail*
     - "Fail"; "A fail cannot be sent back: it already stands against the work."
     - (nothing: that sentence is the reason)
   * - *Sent back,* its follow-up is not done
     - "Sent back"; "You sent it back. Its follow-up is not done yet."
     - (nothing until it is done)
   * - The project keeps no backlog
     - as above, and "Billing keeps no backlog, so nothing can be sent back from here."
     - (nothing: there is nowhere to file a follow-up)
   * - The project's line cannot be read
     - as above, and "Billing’s line cannot be read now, so nothing can be sent back from here." Whether a follow-up is there already is not known then
     - (nothing until it can)
   * - The record names no house rule
     - "It is not known which house rule this is, so it cannot be sent back."
     - (nothing)
   * - What was found is plain words
     - "Found: “Each screen has one job.”"; of a fail that you made before the landing, "You wrote: “…”"
     -
   * - it names files, lines or commands
     - "What was found is in technical words. It stands under Technical details."; "What you wrote is …" of your own
     - open them
   * - it says nothing
     - "The agent wrote nothing about it."
     -
   * - Who
     - "An agent inspected it.", "You sent it back before it landed.", or "It is not known who inspected it."
     - under Technical details by name
   * - Judged more than once
     - "It was inspected once more since: pass before."; of several one sentence, "It was inspected 2 times before this: not applicable, then fail."
     -

**Sending one back:** the host's sheet. Over it "In Billing"; "Send “Each part has one job” back?"; "A follow-up with your note goes first on Billing's line. The work that landed stays as it is. It makes things stricter, so it needs no passkey."; "Send it back"
(main), "Go back"; the exact command under its own row; for how long the yes stands.

.. list-table:: After the yes, and where there is none
   :header-rows: 1
   :widths: 36 64

   * - State
     - What it says
   * - done
     - "Sent back", "Its follow-up stands first on the project’s line, with your note." "Done". The row says "Sent back" by then, and the note is gone from the field
   * - it did not work
     - "It was not sent back", why, and "Try again" with the same note
   * - it was sent back meanwhile, on another device
     - "It was sent back already, and its follow-up is not done yet."
   * - something private is in the note
     - said before the yes: "Something private is in your note. Write it without." The note stays in the field to be changed
   * - it is a fail by now, or judged again, or its line cannot be read
     - "It cannot be done as things stand now.", and the screen shows how it is
   * - the Mac does not answer
     - as for every action: nothing was done, or it is not known
   * - nothing is typed
     - "Send it back" cannot be tapped

Each of these reasons has "Nothing was done." beside it, once: before the yes it is the sheet's own sentence.

*What was looked at* has no line: which files and tests a finding cites, and which were read for it, are technical, and stand there.

*Where the board says nothing* (*design readings*): the note stands in the page's memory alone, so it is kept while the sheet is open and gone with a reload, which the app does not do by itself while something is typed. "Show it on the line" of the board is the row of the
stop on the line itself; the sheet has "Done" alone. A landing without a commit on record says so under Technical details.
