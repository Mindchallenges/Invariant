The app's screens
=================

**Mockup approved 2026-12-22, record accepted 2026-12-23, not built** (ADR-045
:ref:`ruling 15 <adr-045-ruling-15>`). The oracle becomes a Next.js app; its
decisions and increments are :need:`DEC_ADR_045`'s. This section describes each
board of the approved canvas in full, because the canvas is not in the
repository, and wins where the two disagree. One part is held elsewhere until the
user has signed for it: what a project's line draws, in :need:`DEC_ADR_045_D24`
("The line itself" below). Until an increment lands, the
sections above describe what the page serves. The boards were drawn with the
user's own projects; this page uses made-up ones ("Billing", "Website").

.. invariant: allow-privacy

Mockup: https://claude.ai/artifact/A77jp7GKt8FjrhXQ4CwZS7 (the canvas "Oracle
redesign: styles", page "The design"; its page "Three styles" holds the three
styles the user chose from).

.. mermaid::

   stateDiagram-v2
       [*] --> Queues
       Queues --> Stop: tap a stop, or a card's button
       Queues --> Project: tap a line's name, or a count at its end
       Project --> Stop: tap a stop
       Project --> Settings: Settings
       Stop --> Page: Read its design
       Stop --> Conversation: Open the conversation (second round)
       Queues --> Documents: the header
       Documents --> Search: type
       Documents --> Page: a book, or something new
       Search --> Page: a hit
       Page --> Draft: Show the draft
       Draft --> Page: Show what has landed
       Page --> Note: Leave a note
       Page --> Queues: Show it on the line
       Queues --> Settings: the header
       Settings --> Setting: tap a row
       Setting --> Saved: Save (free, or safer)
       Setting --> Passkey: Sign and save (looser)
       Passkey --> Saved: Use my passkey
       Passkey --> Setting: Go back

The header, on every screen
---------------------------

"Oracle" at the left; at the right, on a phone under it, one rounded bar with
Queues, Documents and Settings. The current one is filled with ``ink``.

Boards 1 and 2 · All queues, and scrolled back
----------------------------------------------

Top to bottom:

1. **What waits,** two cards beside each other on a Mac: the project's name in
   bold, what is asked or wrong, what stands still, and one button,
   or, where nothing can be done from here, one sentence saying where to act
   (guideline 1), as a lost window's card does today ("On the Mac, resume the session
   in a new window."). "**Billing asks:**
   the import is built, but its last test run was stopped from outside. Run it
   again? Nothing else starts in Billing until you answer." with the main button
   "Answer", which opens the question; "**Website:** 7 trials can never start,
   because the task before them failed. They wait until you decide; the rest goes
   on." with the outlined "Choose what to do", which opens the sheet.

   **What folds** (guideline 4, as ADR-043 :ref:`ruling 15 <adr-043-ruling-15>`
   applies it):

   - *Never folded:* a card somebody waits on, one each however many there are: a
     question, put off or not, a permission, an input, a signature, a stuck
     session, a finished session, free docs, and a lost window that is stuck, which
     holds its project until the user acts. Each is a different thing to decide.
   - *Folded past three of one project:* proposals, into one row "<n> more
     proposals", as today (:need:`DEC_ADR_043_I5`).
   - *Folded past three over all projects,* into one row "<n> more" that opens them
     in place: loops of waits, as today; and, each kind by itself, tasks that can never
     start, and checks or hooks that failed. The rest of the project goes on beside
     them. One that holds its project is a card of the first kind.
   - *No card at all:* a window the chain is reopening by itself, and a project held
     up by open windows. Nothing is asked of the user there; the line says it.
   - Tasks that share one cause are one card from the start ("7 trials").

2. **One line per project.** Its head: the name in its colour (a button to the
   project's own screen), the line's sentence, then in ``dim`` how much is to do
   and finished ("37 to do, 36 finished"), and at the right "Now". What the line
   under it draws is **not on this page yet**: see "The line itself" below.
3. **The counts,** in ``dim``: "118 landings in 14 days, 4 worth a look", "15
   % of this week's allowance used". The second is text and opens nothing yet
   ("Not drawn yet" below).

The line itself: held in ADR-045
--------------------------------

**Builders: read** :need:`DEC_ADR_045_D24` **for boards 1, 2 and 4.** It holds the
whole description of the line and of one project's screen: the rail, each kind of
stop and its mark, how far the line scrolls, and several running tasks.

It is not here because two of this page's guidelines, as they are in force, say
that information is counted and that only exceptions are named
(``oracle.information-is-counted``, ``oracle.only-exceptions-are-named``). The user
ruled one exception, for a project's line (ADR-045 :ref:`ruling 14
<adr-045-ruling-14>`), and signs its exact words in increment 1
(:need:`DEC_ADR_045_D4`). Until then this page may not describe the stops one by
one, and nothing draws them. ADR-045's increment 6 moves that description here,
before its code. Everything else on this page is counted.

Board 3 · A stop, tapped
------------------------

A sheet: the project in its colour, the title (24 px), Close; how it stands in
bold; one or two sentences saying what that means and what happens if the user
does nothing; then its actions, the first as the main button. The sentences:

- *Finished:* "It landed and every check on it passed."
- *Failed:* "It stopped before it was finished. A later task took the work
  over."
- *Running:* "It is working in its own window on the Mac. The next ready task
  starts by itself when it is done."
- *Asks you:* the session's own question.
- *Ready:* "Nothing holds it. It starts when its turn comes."
- *Waits:* "It starts by itself once the task it waits for has landed."
- *Can never start:* what it waits for and why that will not come, "so they
  will wait for ever unless you decide."
- *Held up:* "Two Claude windows are open in Website, and only one may work at
  a time. Close them and this task starts by itself."
- *Quiet:* "Nothing has happened in this window for days, and it keeps the
  project's next task from starting."
- *Offer:* "It was suggested, not decided. It never starts unless you take it."

The actions of each kind, first to last: *finished* Read its design, See what
changed; *failed* See why it failed, Try it again; *running* Open the
conversation, Read its design, Pause after this task; *asks you* Open the
question; *ready* Start it next, Read its design, Move it, Change model or
effort, Take it off; *waits* Stop waiting, Move it, Take it off; *can
never start* Try the failed task again, Start without it, Take these off; *held
up* Show the windows, Close the windows; *quiet* Open the conversation, Close
the window; *offer* Add it to the queue, Dismiss. An action that destroys or
starts something still opens its confirm (:need:`DEC_ADR_009_D6`,
:need:`DEC_ADR_009_D7`). One the engine would refuse is not drawn.

Board 5 · Settings
------------------

A row of project buttons in their colours, the current one filled. Then the
lock and "A lock means: making it safer is free, making it looser asks for your
passkey." Then six groups, in one column on a phone and two on a Mac:

- **Queue:** Start the next task by itself; Take work from the backlog; Tasks
  started a day; Weekly allowance it may use; Hours it may start work; Tell me
  when nothing moves for; Ask a long task how it is going; When a task does not
  start, try others.
- **Checks before work lands:** Strictness; Tests pass; Tests must cover; Too
  little is covered; Design documents are up to date; Nothing private in the
  text; Full test run; "<n> more checks", which shows all.
- **Models and agents:** Main window; Effort; Design work; Everyday agent work;
  Never used; A separate judge.
- **Coding rules:** Rules in force; Add, loosen or retire a rule; Allow one
  exception.
- **Project:** Usual kind of work; Test command; Send work to the internet by
  itself; Where the queue is kept.
- **Phones and signatures:** Alerts on this phone; Paired phones; Passkeys that
  can sign.

A row is 54 px or more: the name, under it "The other projects: <value>" where
all of them share another value, the value in bold at the right, and the lock
where the setting has one. Keys the boards do not name (:need:`DEC_ADR_045_D8`
lists them all) are in their group behind one row, "<n> more"
(*design reading*).

Boards 6, 7 and 8 · Changing a setting
--------------------------------------

- **6, a free change.** A sheet: the project, the name, one sentence saying what
  it does; the choices, safest first, each 52 px with a ring, "now" beside the
  current one, and the lock on each that is looser; the box "Change it in all
  five projects"; and once another choice is picked, "Save".
- **7, a critical change.** The same sheet with a looser choice picked: "This
  makes it looser, so it needs your passkey." and "Sign and save". A setting
  that always asks has no choices: "Now: <value>. Every change here asks for
  your passkey."
- **8, your passkey.** "In <project>", the old value struck through, the new one
  at 26 px, then "Your signature is kept with the change. Without it, the new
  value is refused.", "Use my passkey" and "Go back".
- **After it:** "Changed to <value>." and "In <project>, from the next task
  on.", with "Done".

Where signing cannot be offered (plain HTTP, no passkey registered) board 7
says why in place of its button and gives the line for the Mac (*design
reading*, as :need:`DEC_ADR_043_D4` has it for a request).

Boards 9 and 10 · Documents, and search
---------------------------------------

- **9.** One search field, "Search all five projects". Then two parts, beside
  each other on a Mac: **New since you last looked**, a row per page (the
  project in its colour and when, the title at 18 px, what kind of change: "new
  decision", "decision accepted", "2 points added"); and **All documents**, a
  row per project (its name and how many pages, what they are, what changed
  lately).
- **10.** With something typed, both parts give way to the hits, a row per
  page or book: the project, the title, "<n> places on <m> pages".

Board 11 · Reading a document
-----------------------------

Three columns on a Mac: at the left "All documents" and the chapters, the
current one on ``panel``; in the middle the page, at most 720 px wide; at the
right **Tasks behind this page** (each with how it stands, and "Show it on the
line") and **Your notes**. On a phone they stand under one another, the
chapters behind "All documents".

The page: the project and the part ("Billing, decisions"), the title (30 px on
a phone, 40 on a Mac), "Accepted on <date>. Last changed <when>.", then the
text. Each section's heading has "Leave a note" at its right. While a session
changes the page, a banner on ``panel`` says "A running session is changing this
page: <its task>." with "Show the draft".

**A structure diagram** (:need:`DEC_ADR_045_D11`): "This decision" in yellow
over one frame per group of parts, each frame and its boxes in its layer's
colour. Under it "The nine parts this decision changes. Tap one." A tap
outlines the part in ``pick``, dims the rest, and says "<Part>. 9 of the 18
points in this decision touch it." with "Open its page". The board is drawn by
hand; the build draws it with Cytoscape.js in Archviz's shapes.

Board 12 · A note on one section
--------------------------------

A sheet: "On: <the section>", "Leave a note"; the sentence it is about, quoted
in ``dim``; the field "What is wrong or missing?"; "It becomes an item in
Billing's backlog, with a link back to this section."; "Add to the backlog"
(main) and "Send to the running session". After it: "Your note is in the
backlog." and "The section now shows a mark, and tells you when the work has
landed."

Board 13 · The draft, changes marked
------------------------------------

Board 11 with "Show what has landed" in the banner. New and changed blocks
stand on ``add``; under each run of them, "Marked: new in the draft, not landed
yet." A block the draft takes away is shown struck through (*design reading*:
the board has none).

Corrected on purpose
--------------------

Where the build does not follow a board to the letter:

- **Nothing waits.** The boards always have a card. Without one the first
  screen begins "Nothing waits for you.", and Settings and Documents begin with
  one line saying that nothing is asked there and nothing changes by itself
  (guideline 6).
- **One project's screen** (board 4) says it under the name: "Nothing is asked of
  you here. The next task starts by itself when this one is done." When something
  waits, that comes first, with its button or its sentence: "Billing asks you one
  thing. Nothing else starts here until you answer." With nothing running it names
  the case, in the words the Chain screen has today ("As built for ADR-038 ruling 15"
  above, :need:`DEC_ADR_038_D21`):

  - *Starting soon:* "Nothing is asked of you. The next work starts by itself after
    ten quiet minutes."
  - *Waiting for a window:* "Nothing is asked of you. If you leave that window open,
    the queued work waits."
  - *Waiting for a limit,* its hours, its starts for today or the Mac's: "Nothing is
    asked of you. The queued work waits for the hours work may start in here, then
    starts by itself.", and so for the others.
  - *Reopening:* "Nothing is asked of you. The chain reopens the window by itself."
  - *Stuck:* "It waits for you. Until its window is back, this work does not go on and
    no other starts."
  - *Not running:* "It waits for you to start it. Until you do, nothing here runs."
  - *Paused:* "Nothing is asked of you here. Nothing starts until you resume it."

- **A document** (board 11) says it above the text: "Nothing is asked of you here.
  Read it, or leave a note; nothing changes if you do neither."
- **Its draft** (board 13) says it in the banner: "This is a draft. Nothing is asked
  of you: it becomes the document when the session's work lands, and goes if it does
  not."
- **A question** (board 14) says it under the title: "Nothing else starts in Billing
  until you answer." Where several tasks run side by side it names what stands still
  instead: "This task waits for you; the others go on."
- **How old the data is** is said on every screen, and turns to ``bad`` when it
  is stale (:need:`DEC_ADR_008_D6`); the boards leave it out.
- **The counts are links** where a screen for them exists: the landings and the
  leftovers open today's page until the app has theirs. The week's allowance opens
  nothing until its screen has been drawn and approved.
- **"All five projects"** says the number there is.
- **"Weekly allowance it may use"** belongs to the Mac and is the same for every
  project, so it says "On this Mac" and has no box to change it in all.
- **"When a task does not start, try others"** (``oracle.chain.failover``) was first
  drawn as "Reopen a lost window: Once", a wrong name; it and "Hours it may start
  work" have the lock (the note at ADR-045 :ref:`ruling 26 <adr-045-ruling-26>`).
  The three tries to reopen a lost window are no setting (:need:`DEC_ADR_038_D19`).
- **No amounts of tokens or money,** though a sheet has room for them: the
  records are not complete.
- **Ids, commands and paths** are under Technical details at the end of a
  stop's sheet and of a setting's (guideline 5).

Not drawn yet
-------------

A second round of the mockup draws these, with the user, before any of them is
built (:need:`DEC_ADR_045_D17`, increment 12):

- the signature and its other ways; a session; its conversation; the reviews; a
  landing; the leftovers; a new session; the phone rules. What the sections above
  say those screens hold stays true; the round decides how they look;
- **what "Add a task" opens.** No screen of any kind draws it today. Until it is
  approved the button of board 4 is not drawn, and a task is added at the Mac;
- **the week's allowance.** Until its screen is approved the count is plain text;
- pairing a phone, the list of passkeys, and the list of rules with adding,
  loosening and excepting one.

**What a stop's actions open before then,** so that increment 7 builds nothing
undrawn:

.. list-table::
   :header-rows: 1
   :widths: 46 54

   * - Action
     - Opens
   * - Open the question
     - board 14
   * - Read its design
     - board 11
   * - Change model or effort
     - the choices of boards 6 to 8
   * - Move it
     - up and down in its sheet, the controls the Chain screen has today
       ("8 · Chain" above)
   * - Open the conversation, Show the windows, See what changed, See why it failed
     - today's page, at that session, its leftovers or that landing
   * - every other
     - the confirm sheet, as approved ("3 · Confirm" and "4 · Confirm" above)
