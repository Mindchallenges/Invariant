The app's screens
=================

.. ui:: The app's screens
   :id: UI_APP_SCREENS
   :uses: COMP_APP_QUEUES, COMP_APP_DOCUMENTS, COMP_APP_SETTINGS
   :decided_by: DEC_ADR_045, DEC_ADR_045_D3, DEC_ADR_045_D5, DEC_ADR_045_D10, DEC_ADR_045_I18B, DEC_ADR_045_I19B

   The lines, a stop's sheet, the settings and the library: boards 1 to 13 of the approved canvas,
   as they are built.

This page is the design of record for them, because the canvas is not in the repository, and wins where
the two disagree. The boards were approved on 2026-12-22 (ADR-045 :ref:`ruling 15 <adr-045-ruling-15>`) and
are read in the user's own words (:ref:`ruling 37 <adr-045-ruling-37>`). They were drawn with the user's
own projects; this page uses made-up ones ("Billing", "Website"). What a project's line draws is on
:doc:`a page of its own <line>`, a question on :doc:`questions`, the colours, sizes and type on
:doc:`look`.

.. mermaid::

   stateDiagram-v2
       [*] --> Lines
       Lines --> Stop: tap a stop, or a card's button
       Lines --> Task: tap a stop that has a conversation
       Stop --> Task: Open the task
       Lines --> Project: tap a line's name
       Project --> Stop: tap a stop
       Project --> Task: tap a stop that has a conversation
       Project --> Settings: Settings
       Stop --> Question: Open the question
       Stop --> Conversation: Open the conversation
       Stop --> TaskModel: Change model or effort
       TaskModel --> Passkey: Sign and save (bigger)
       TaskModel --> Project: Save (smaller), or back
       Task --> Conversation: Open the conversation
       Conversation --> Task: back
       Stop --> Landing: See what changed
       Stop --> Leftovers: Show the conversations
       Lines --> Inspections: the count of landings
       Inspections --> Landing: a card, or a row
       Lines --> Leftovers: the count of leftovers
       Lines --> Budget: the week's figure
       Budget --> Settings: The lines may use
       Lines --> Library: the header
       Library --> Page: a hit, a book, or something new
       Page --> Draft: Show the draft
       Draft --> Page: Show what has landed
       Lines --> Settings: the header
       Settings --> Setting: tap a row
       Settings --> HouseRules: a row of House rules
       HouseRules --> HouseRule: tap a rule
       HouseRule --> Passkey: Sign and allow, save or remove
       Settings --> Devices: Trusted devices
       Devices --> Passkey: Trust another device
       Devices --> Signers: Who can sign
       Setting --> Saved: Save (free, or safer)
       Setting --> Passkey: Sign and save (looser)
       Passkey --> Saved: Use my passkey
       Passkey --> Setting: Go back

The header, on every screen
---------------------------

"Oracle" at the left and under it how old the page is, "Live, updated 2 s ago", in ``bad`` once it is
stale; at the right, on a phone below, one rounded bar with **Lines**, **Library** and **Settings**. The
current one is filled with ``ink``; a screen without a tab of its own lights the one it belongs to. What is
wrong with the page itself stands under it, a sentence each. The page of today is at the same address
without ``/app/``, and has a button here; the app's header has a small link
back, "Today's page", until the swap.

Boards 1 and 2 · Every line, and scrolled back
----------------------------------------------

Top to bottom:

1. **Your calls,** two cards beside each other on a Mac: the project's name in bold, what is asked or
   wrong, what stands still, and one button, or, where nothing can be done from here, one sentence saying
   where to act (guideline 1). "**Billing asks:** the import is built, but its last test run was stopped
   from outside. Run it again? Nothing else starts in Billing until you answer." with the main button
   "Answer", which opens the question; "**7 tasks are cut off,** because the task before them failed. They
   wait until you decide; the rest goes on." with the outlined "Choose what to do", which opens the
   sheet. How long it has waited stands on the card in ``dim``, "Since this morning".

   They stand in this order: a sign-off; a question; a permission; a task that needs an input, is stuck or
   finished, and free documents; a conversation nothing reopens, a circle that holds its project and tasks
   that did not start; a week's budget that cannot be read and a loosened setting of this Mac; a question
   put off; other circles and what is cut off; what failed; suggestions. Within one, the longest wait comes
   first.

   **What folds** (guideline 4, as ADR-043 :ref:`ruling 15 <adr-043-ruling-15>` applies it):

   - *Never folded:* a card somebody waits on, one each however many there are. Each is a different thing
     to decide.
   - *Folded past three of one project:* suggestions, into one row "<n> more suggestions"
     (:need:`DEC_ADR_043_I5`).
   - *Folded past three over all projects,* into one row "<n> more" that opens them in place, each kind by
     itself: circles beside which the project goes on, tasks that are cut off, and checkpoints or hooks
     that failed.
   - *No card at all:* a conversation the chain is reopening by itself, and a project held by open
     conversations. Nothing is asked of the user there; the line says it.
   - Tasks that share one cause are one card from the start ("7 tasks").

   **What stops the lines until you act** has its card like the rest:

   - *A setting on this Mac was loosened,* one card for the Mac however many lines it holds, and as soon as it is so,
     while tasks are under way too: which one, from
     what to what, "Nothing starts by itself until you put it back, or sign it at the Mac. The tasks on every line wait."
     and "Look at it", which opens Settings at that setting.
   - *The week's budget cannot be read,* one card for the Mac: "This is your call. This week's budget cannot be read, so nothing
     starts by itself until it can, or until you say go ahead." and "Go ahead", which asks first (:doc:`budget`).
   - *Tasks did not start,* one a project: "**Billing:** 2 tasks did not start, so nothing more starts by itself
     until you start one. The tasks on the line wait." and "Start the next task", which asks first. Where tasks run
     side by side: "2 tasks did not start, so nothing more starts by itself until you resume." and "Resume".

2. **One line per project.** Its head: the name in its colour (a button to the project's own screen), the
   line's sentence, then in ``dim`` how much there is ("37 to do, 36 finished"), and at the
   right "Now". What the line under it draws is on :doc:`a page of its own <line>`. Projects stand in the
   order they were registered, so none jumps when its state changes; past three that have nothing to do,
   those fold behind "<n> projects have nothing to do".
3. **The counts,** in ``dim``: "15 % of this week's budget used", "7 leftovers, nothing is asked" and "118 landings in 14 days, 4 worth a
   look". Each opens its screen (:doc:`budget`, :doc:`leftovers`, :doc:`inspections`), is there only where there is something to count, and is
   not there in an app without that screen.

Without a call the screen begins "No calls for you.", said only as far as it is known: "No calls for you in
what can be read." where a project cannot be. Where a line says "Your call" and no card does, it is "Your
calls are on their projects' lines." With no project: "No project is registered on this Mac yet.",
and where to do it.

Board 3 · A stop, tapped
------------------------

A stop that has a conversation opens its task's screen instead (:doc:`task`). Where a task gets one while its sheet is
open, the sheet offers "Open the task" as its main button (*design reading*).

A sheet: the project in its colour, the title (24 px), Close; how it stands in bold; what that means and what
happens if the user does nothing; then its actions, the first as the main button; its route, its model, its effort and who signed
them, where it has its own; Technical details. The sentences and the actions, first to last:

.. list-table::
   :header-rows: 1
   :widths: 14 48 38

   * - Stop
     - What it says
     - What can be done
   * - Finished
     - "It landed."
     - See what changed
   * - Failed
     - "It stopped before it was finished. A later task took the work over.", or "No other task has taken the
       work over."
     - See why it failed; Try it again
   * - Under way
     - "It is under way in its own conversation on the Mac. The next task starts by itself when it is done."
     - Open the conversation; Pause after this task; Put it back on the line; It is done already
   * - Your call
     - what the task asks, and "Nothing else starts in Billing until it goes on.", or, where the task alone calls, "before it is done." It is so for whatever its task calls with: an answer or
       a sign-off that is waited for, finished work, tests that fail, a refused step, free documents, a lost folder
     - Open the question, or the conversation; where the task alone calls also Pause after this task, Put it back on the line,
       It is done already
   * - Reopening
     - "Its conversation closed before the work was done. It reopens by itself, where it left off."
     - Pause, to keep it closed
   * - Closed for good
     - what happened and what brings it back, or where to act on the Mac. In a paused project "It reopens once you resume the project."; where
       nobody can tell whether it is closed, that is said, and "If it is closed, it reopens once you resume the project."
     - Try to reopen it, or Resume; Put it back on the line; It is done already
   * - Quiet
     - "Nothing has happened in this conversation for 10 days. While it is open, the project's next task does
       not start."
     - Open the conversation; Close the conversation
   * - Next to depart, ready to depart
     - "Nothing holds it. It starts when its turn comes."; with a task under way, "It waits for its turn. It starts when
       its turn comes."; else "It waits for its turn." and what holds it, such as the service hours
     - Start it now; Make it next; Change model or effort; Move it up; Move it down; It is done already; Take it off
   * - Waits
     - "It waits for “Tax table”. It starts by itself once it has landed and its turn comes."
     - Stop waiting; Change model or effort; Move it up; Move it down; It is done already; Take it off
   * - Cut off
     - "It waits for “Tax table”, which failed. It waits for ever unless you decide."
     - Try the failed task again; Start without it; It is done already; Take it off
   * - Held
     - "2 conversations are open in Website, and only one task may be under way at a time. Once they are
       closed, this task starts by itself after ten minutes."
     - Show the conversations; Close the conversation; Change model or effort
   * - A suggestion
     - "It was suggested, not decided. It never starts unless you take it."
     - Put it on the line; Start it now; Dismiss

Several tasks behind one cause are one stop and one sheet, "7 tasks", whose actions act on all of them: Try
the failed task again, Start them without it, Take these off. "Move it up" and "Move it down" stand side by side.

An action the engine would refuse is not drawn. Each opens its confirm first (:need:`DEC_ADR_009_D6`,
:need:`DEC_ADR_009_D7`): what it does, where it runs, what it closes, and the exact command under Technical
details. "It is done already" asks why, in one sentence kept with the task. After the tap: "It is under way on the
Mac. You can close this, it goes on by itself.", then what became of it, a sentence for each action ("It is off the
line."), or why not.

"Change model or effort" opens :ref:`a screen of its own <oracle-app-task-model>`; a fold and a suggestion do not have it.

"See what changed" and "See why it failed" open the landing (:doc:`inspections`), "Show the conversations" the task that conversation is of, else the leftovers
(:doc:`leftovers`). None of them is drawn in an app without that screen; one built without a task's screen opens the sheet for every stop.

Board 5 · Settings
------------------

A row of project buttons in their colours, the current one filled. "No calls for you here, and nothing
changes by itself."; or, where a setting on this Mac is looser than you allowed, "Your call: <the setting> went
from <this> to <that>, and nobody confirmed it. Put it back, or sign it at the Mac. Until you do, nothing starts by itself.",
and its row stands on the board, never behind "<n> more". Several are counted and named. Then the lock and "A lock means: making it safer is free, making it looser asks for your
passkey." Then seven groups, in one column on a phone and two on a Mac:

- **Line:** Start the next task by itself; Take work from the backlog; Tasks started a day; Week's budget; Service
  hours; Tell me when nothing moves for; Ask a long task how it is going; When a task does not start, try others.
- **Checkpoints:** Strictness; Tests must cover; Tests pass; Too little is covered; Design documents are up to
  date; Nothing private in the text; Full test run.
- **Models and agents:** Main conversation; Effort; Design work; Everyday agent work; Never used; A separate
  judge.
- **House rules:** House rules in force; Add, loosen or retire a house rule; Allow a pass.
- **Project:** Usual route; Test command; Send work to the internet by itself; Where the line is kept.
- **Trusted devices and passkeys:** Alerts on this device; Trusted devices; Passkeys that can sign.
- **Questions to you:** Where a question appears; Questions without enough to decide; Talk to me when
  everything stands still; Hours you may be asked aloud.

A row is 54 px or more: the name, under it "The other projects: <value>" where all of them share another value,
the value in bold at the right, and the lock where the setting has one. The rest of a group stands behind one row,
"<n> more". A setting of this Mac says so. Six rows stand on no setting. The three of house rules lead to
:doc:`the project's house rules <house-rules>`, where all three are done, "Trusted devices" to :doc:`trusted-devices`, "Passkeys that can sign" to
:doc:`who can sign <sign-off>`; the first and the devices say how many there are, or "Cannot be read", and the two others
of the house rules nothing beside their name. In an app built without a screen its row
opens a sheet instead that says what it is, that it is done at the Mac, and the lines to run, each with "Copy". Where the browser has no
clipboard, "Copy" marks the line and says so. "Alerts on this device" is a row like the others and says "On" or "Off", as the Mac has it for the device in hand alone, or "Cannot be read", and opens a
sheet of its own.

**The sheet of the alerts:** "On this device", "Alerts on this device", "Your calls, and what the lines report. Never for an
inspection."; how they stand, "They are on.", "They are off.", "They are on, but the last one did not arrive.", "They were lost: this
device was dropped by the service that brings them." or, where the Mac sends them and this browser has none any more, "This browser has
let go of them, so none arrive here."; "Turn them on" (main) or "Turn them off"; and, while they are on, "Send a test alert", after which it says
"Sent. It should be here in a moment." or why it did not go. Where it did not, how they stand is read again at once: a device that was
dropped has "Turn them on" again, and its row says "Off". No passkey, and no other device changes. The browser itself
asks once whether alerts may come, in the tap. What went wrong stands above the button: "They were not allowed, so nothing is changed.",
"This browser could not turn them on. Try again.", "The Mac did not answer. Try again.", or the Mac's own reason. Where they cannot be
had, the sheet says why in the button's place, and what to do: "This page has no secure connection, so alerts cannot be turned on from
here."; a part they need is missing on the Mac; "This browser knows no alerts. Open Oracle in another browser to have them."; they were
refused in the device's settings; on a phone, that Oracle has to be on the home screen first and is opened from there. Where they are on and
the Mac lacks that part, it says "They are on, but this Mac can send none now.", and the reason stands in the place of the test. What cannot
be read is not shown as it was before: the sheet says that it cannot (*design readings*, but for what board 29 says of it,
:doc:`trusted-devices`).

Boards 6, 7 and 8 · Changing a setting
--------------------------------------

- **6, a free change.** A sheet: the project, the name, one sentence saying what it does; the choices, safest
  first, each 52 px with a ring, "now" beside the current one, and the lock on each that is looser; or a field for
  a number, hours, a list or a text; the box "Change it in all five projects"; and once another value is there,
  what it becomes and "Save".
- **7, a looser change.** The same sheet with a looser value: "This makes it looser, so it needs your passkey."
  and "Sign and save". A setting that always asks says "Every change here asks for your passkey."
- **8, your passkey.** "In <project>", the old value struck through, the new one at 26 px, then "Your signature
  is kept with the change. Without it, the new value is refused.", "Use my passkey" and "Go back".
- **After it:** "Changed to <value>." and "In <project>, from the next task on.", "Done", and under it each project
  that was left out, with why.

A dangerous change has its warning on both steps (:doc:`be-careful`). Where signing cannot be offered (plain HTTP, no
passkey registered) board 7 says why in place of its button and gives the line for the Mac (*design reading*, as
:need:`DEC_ADR_043_D4` has it for a request). A value that cannot be changed from here says why in place of the
choices.

.. _oracle-app-task-model:

A task's model and effort
-------------------------

Drawn and approved on 2026-12-26 (ADR-045 :ref:`ruling 43 <adr-045-ruling-43>`), built as drawn by :need:`DEC_ADR_045_I18B`. It is the
screen ``model`` of the settings' feature, opened by "Change model or effort" on a stop. From the top, in one column:

1. "Billing", back to the line. The task's title in large letters, and in ``dim`` "What this task works with once its turn
   comes.", while it can be changed.
2. **Model.** One panel with a row for each choice, 48 px or more, a thin line between them, a ring at the left that is filled where it is picked:

   - "As the project has it: Opus", at the right in ``dim`` "now" while the task has no model of its own;
   - "Sonnet", under it "Smaller and faster.";
   - "Fable", under it "Bigger. It spends more of the week's budget.", at the right the lock.

3. **Effort.** The same, with no second line in a row: "As the project has it: High", "now"; "Low"; "Medium"; "Extra high", with the lock;
   "Highest", with the lock.
4. Where what is picked is bigger: the lock and, in its colour, "It is bigger than the project’s own, so it needs your passkey."
5. One main button for both, "Sign and save", or "Save" where no passkey is needed.

The line under the title says that nothing is asked: what stands there holds once the turn comes, if nothing is picked. Where nothing
can be changed any more, that would be untrue, so the reason stands there in its place, once, and nothing below it.
The project's own value stands in the first row alone and is not drawn again below it. "now" is beside what holds today, and a tap picks
one in each list. After "Sign and save" comes the passkey's step as board 8 has it: "In Billing", "Opus, high effort" struck through,
"Fable, high effort" large, "Your signature is kept with the task. Without it nothing is changed: the task keeps the model and the effort
it has.", "Use my passkey", "Go back". After it "Changed to Fable, high effort.", "In Billing, when its turn
comes.", "Done", which leads back to the line. Below it all, Technical details: the entry and the work it stands for.

**Tasks that are done as one** (*design reading*). Where others were joined into the task, what is picked holds for all of them, and so
does the signature. So one sentence under the title says it, before anything is picked and as long as the screen is open: "and 2 more tasks,
done as one: “Print the letters” and “Sort the letters by day”." Every title is in it, uncut (one with no title is "A task with no title", and
the entry of each is under Technical details); then "What these tasks work with once their turn comes." The passkey's step says "In Billing, for
all 3 tasks", or "for both tasks", and that the signature is kept with the tasks; the end says "Changed to Fable, high effort, for all 3
tasks.", "In Billing, when their turn comes."
The words are the sign-off's for the same signature (:doc:`sign-off`).

*Where the drawing says nothing* (*design readings*): before anything else is picked there is no button. A model for which the
user's signature is always asked says "This model always needs your passkey." in the place of 4. Where the task's own route is signed, every other
model and effort, a smaller one too, says there "Your signature for this task covers its route too, so this needs your passkey again." (:need:`DEC_ADR_045_I26C`). Where the passkey cannot be asked, the
reason and the line for the Mac stand in the button's place, as on board 7. The reasons that stand under the title in the place of its
line, with no lists: "It is under way, so it goes on with what it has."; "It is over, so nothing about it can be changed."; "It does not
wait for its turn any more, so nothing can be changed."; "This task is not on the line any more."; "What this task works with cannot be read.
Look at it on the Mac.", for as long as that is so. Where a change was just refused for another reason, that stands below. Where the
screen was opened on one that is gone already, "To the lines". In an app without the lines there is no way back at the top, and "Done" leads to the
settings. On a Mac it is the same column.

Boards 9 and 10 · The library, and search
-----------------------------------------

- **9.** One search field, "Search all five projects". Then two parts, beside each other on a Mac: **What's new**, a
  row per page (the project in its colour and when, the title at 18 px, what kind of change: "new decision",
  "decision accepted", "2 points added"), twenty at most and then how many more; and **All documents**, a row per
  project (its name and how many pages, what they are, what changed lately), whose chapters open in place.
- **10.** With something typed, both parts give way to the hits, a row per page or book: the project, the title, the
  best place's own words with what was typed marked, "<n> places on <m> pages".

Board 11 · Reading a page
-------------------------

Two columns on a Mac: at the left "All documents" and the chapters, the current one on ``panel``; then the page, at
most 720 px wide. On a phone the chapters are a sheet behind "Chapters".

The page: the project and the part ("Billing, decisions"), the title (30 px on a phone, 40 on a Mac), "Accepted. Last
changed 2 days ago.", "No calls for you here. Read it; nothing changes if you do not.", its contents, then the
text. A long page is read on in parts, with "Search this page", and "Go on where you were" where the reader left it
before. While a task changes the page, a banner on ``panel`` says "A task under way is changing this page: “<its
task>”." with "Show the draft".

**A structure drawing** (:need:`DEC_ADR_045_D11`): the subject in yellow over one frame per group of parts, each frame and
its boxes in its layer's colour. Under it "The nine parts this decision changes. Tap one." A tap outlines the part in
``pick``, dims the rest, and says "<Part>. 9 of the 18 points in this decision touch it." with "Open its page". The
same parts stand as a list under it, "As a list of 29".

**Beside the text** (:need:`DEC_ADR_045_I24B`): a column at the right with **Tasks behind this page**, each with "Show it
on the line", and **Your notes**; "Leave a note" at each heading; and board 12, a note on one section: "On: <the
section>", the sentence it is about, quoted, "What is wrong or missing?", "It becomes an item in Billing's backlog, with a
link back to this section.", "Add to the backlog" (main) and "Send to the agent". What each says in each state is on
:doc:`notes`.

Board 13 · The draft, changes marked
------------------------------------

Board 11 with "Show what has landed" in the banner, and "This is a draft. No calls for you here: it becomes the
document when the task's work lands, and goes if it does not." New and changed blocks stand on ``add``; under each run of
them, "Marked: new in the draft, not landed yet." A block the draft takes away is shown struck through.

Corrected on purpose
--------------------

Where the build does not follow a board to the letter:

- **One project's screen** (board 4) says under the name whether anything is asked: "No calls for you here. The next task
  starts by itself when this one is done." Where cards say what waits, it only counts them, "One call for you here.", and a
  fold counts all it holds. A call that has no card is said whole: "Billing asks you one thing. Nothing else starts here
  until you answer." With nothing under way it names the case:

  - *Starting soon:* "No calls for you. The next task starts by itself after ten quiet minutes."
  - *Held:* "No calls for you. While that conversation stays open, the tasks on the line wait."
  - *Waiting for a limit,* its service hours, its starts for today or the Mac's: "No calls for you. The tasks on the line wait
    for the service hours, then start by themselves.", and so for the others.
  - *The week's budget used up:* "No calls for you. The budget you set for the week is used up, so nothing here starts by itself
    until less of it is used. Once it cannot be read any more, Oracle asks you." (:doc:`budget`)
  - *Reopening:* "No calls for you. The conversation reopens by itself."
  - *Stuck, or tasks that did not start:* "One call for you here.", over the card that says which.
  - *A loosened setting,* whose card is the Mac's and stands on the first screen: "Your call: one of your settings on this Mac was loosened, and nobody allowed it. Put it back, or
    sign it at the Mac. Until you do, nothing here starts by itself."
  - *A task is under way, and something holds every line,* a loosened setting or the week's budget: what it says of a line
    that stands still, and never that the next task starts by itself. No stop's sheet promises a start then either, nor
    under a pause, a circle or starts that failed: in the place of when it starts stands what holds it.
  - *Paused:* "No calls for you here. Nothing starts until you resume it."

- **Several tasks at once:** "Only this task stands still until you answer. The other tasks go on." Where tasks
  run side by side and one is under way alone: "Tasks that need none of its files do not wait for it."
- **How old the page is** stands in the header of every screen (:need:`DEC_ADR_008_D6`); the boards leave it out.
- **What is wrong with the Mac itself** has a card with no button, since nothing of it is put right from here. "Oracle is older than what is installed on this Mac." says "It starts anew by itself, within a minute as a rule. If this stays, start it
  anew on the Mac.", or, where it does not do so by itself, "Start it anew on the Mac."
- **"All five projects"** says the number there is.
- **"Week's budget"** belongs to the Mac and is the same for every project, so it says "On this Mac" and has no box to change it in
  all.
- **"When a task does not start, try others"** (``oracle.chain.failover``) was first drawn as "Reopen a lost window: Once", a
  wrong name; it and "Service hours" have the lock (the note at ADR-045 :ref:`ruling 26 <adr-045-ruling-26>`). The three tries
  to reopen a closed conversation are no setting (:need:`DEC_ADR_038_D19`).
- **No amounts of tokens or money,** though a sheet has room for them: the records are not complete.
- **Ids, commands and paths** are under Technical details (guideline 5).

The second round
----------------

Boards 19 to 31 were drawn and approved after these (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), each on a page of its own:
:doc:`sign-off`, :doc:`task`, :doc:`conversation`, :doc:`trusted-devices`, :doc:`house-rules`, :doc:`be-careful`,
:doc:`inspections`, :doc:`leftovers`, :doc:`budget` and :doc:`new-task`, which are built, and :doc:`parallel-tracks`. "Parallel tracks" on a project's screen is drawn once what it
opens is built.
