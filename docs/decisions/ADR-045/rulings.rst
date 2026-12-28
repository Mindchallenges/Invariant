ADR-045: Rulings
================

All 42 here are the user's, of 2026-12-22 to 2026-12-25; :doc:`the later ones <ruling-43>` have a page of their own. Rulings 16 to 25 answer the user's
last ask of that day: an agent that can ask a question in its window can be set
to file it to the oracle, with everything needed to decide, so that the user is
never forced to go to the Mac or to look into the agent's window.

.. _adr-045-ruling-1:

**Ruling 1 — the style.** "Line map", chosen from three: each project is a
line and each task a stop on it. Not chosen: "Control room" (time is the
picture) and "Daily brief" (words first).

.. _adr-045-ruling-2:

**Ruling 2 — the line moves in time.** It opens at now, scrolls back through
finished work and forward through what is to come.

.. _adr-045-ruling-3:

**Ruling 3 — every setting.** Every setting can be changed from the page. A
critical one is locked behind the user's signature.

.. _adr-045-ruling-4:

**Ruling 4 — signatures are kept everywhere,** settings included. An unsigned
change to a locked setting is refused before work lands. This replaced an
earlier remark that a signature need not be stored. :ref:`Ruling 27
<adr-045-ruling-27>` says which changes it asks this of: those made from the
oracle.

.. _adr-045-ruling-5:

**Ruling 5 — when the passkey is asked.** Only when a setting gets looser: it
loosens a check, spends more, or lets more run unattended. Tightening is free.
Coding rules, commands the Mac runs, where the queue is kept, paired phones
and passkeys always ask.

.. _adr-045-ruling-6:

**Ruling 6 — who does what.** Next.js draws everything the user sees: queues,
settings, documents. invariant's Python engine stays the only part that reads
and changes projects, verifies passkeys and starts sessions. The rules exist
once.

.. _adr-045-ruling-7:

**Ruling 7 — diagrams.** Structure first: diagrams of parts and their links
become interactive Cytoscape.js ones, generated from the documents' own data in
the Archviz language. Sequence and state drawings stay Mermaid or PlantUML,
recoloured to match.

.. _adr-045-ruling-8:

**Ruling 8 — documents.** The Sphinx documents of every registered project are
readable in the oracle, in its style: read like a book, search all projects, go
from a task to its design and back, see what changed since the last look.

.. _adr-045-ruling-9:

**Ruling 9 — notes.** A note on a section becomes an item in that project's
backlog, with a link back, or goes to its running session.

.. _adr-045-ruling-10:

**Ruling 10 — light and dark** follow the device, on every screen.

.. _adr-045-ruling-11:

**Ruling 11 — landed and draft.** Documents show the landed version. A page
that a running session is changing says so and shows the draft with its changes
marked.

.. _adr-045-ruling-12:

**Ruling 12 — where it lives.** Inside invariant's repository. invariant's
checks must then cover TypeScript as well as Python, and the app follows all of
invariant's guidelines: four layers, SOLID, patterns, features as plug-ins,
documents before code.

.. _adr-045-ruling-13:

**Ruling 13 — the order.** Queues, settings, documents. The current page keeps
running until the new one can do everything it does; then it is removed.

.. _adr-045-ruling-14:

**Ruling 14 — one exception to two signed guidelines.**
``oracle.information-is-counted`` and ``oracle.only-exceptions-are-named`` get
one: a project's line may show its tasks one by one. Everything else stays
counted. The user signs the exact wording before the first building step; this
record proposes it (:need:`DEC_ADR_045_D4`).

.. _adr-045-ruling-15:

**Ruling 15 — the mockup is approved** as the design to build. Its boards are
described in full in :doc:`oracle-panel.rst </architecture/oracle-panel>`,
"The line map: the design of record (ADR-045)", because the canvas is not in
the repository.

.. _adr-045-ruling-16:

**Ruling 16 — where a question appears.** By default the whole question is in
the oracle and the window shows it in short. The first answer counts and closes
the other place. It is a setting of each project; the other values are the
oracle only, and the window first with the oracle after some minutes.
*Changed by* :ref:`ruling 41 <adr-045-ruling-41>`: the window asks with its own dialog.

.. _adr-045-ruling-17:

**Ruling 17 — an incomplete question is refused** by the engine before the user
sees it, naming what is missing. Complete means: what it is about in plain
words, why it is asked now, what each choice leads to, which one the agent
recommends and why, and every picture, text or page it refers to attached.

.. _adr-045-ruling-18:

**Ruling 18 — while it waits** the agent does everything that does not depend on
the answer, then waits. The queue still holds: no second task starts in that
project.
*Changed by* :ref:`ruling 41 <adr-045-ruling-41>`: while its dialog is open it stands still.

.. _adr-045-ruling-19:

**Ruling 19 — what the user can do with it.** Tap a choice; write their own
answer, alone or added to a choice; ask back in the same place while the
question stays open; add a photo, or draw on a picture the agent sent; put it
off with a reminder.

.. _adr-045-ruling-20:

**Ruling 20 — the agent never decides on its own.** The user can ask its
opinion, it replies, and the user still decides. There is no "you decide" and no
default after a time.

.. _adr-045-ruling-21:

**Ruling 21 — voice in two steps.** First, talking in the oracle: an alert opens
the question, the oracle reads it aloud, the user answers by speaking. No phone
company is involved. Later, as an extra that is off until it is switched on, a
real ringing call through a German internet-phone provider. What becomes
of the call is :ref:`ruling 25 <adr-045-ruling-25>`.

.. _adr-045-ruling-22:

**Ruling 22 — when it asks aloud.** Only when everything stands still. A normal
alert comes first. Voice comes only when the agent has nothing left to do
without the answer, 15 minutes have passed unanswered, and it is inside the
hours the user set. All three are settings.

.. _adr-045-ruling-23:

**Ruling 23 — a spoken answer is read back** and counts only after the user's
yes. The written text is in the oracle and can be corrected. Nothing that needs a
signature is ever settled by voice.

.. _adr-045-ruling-24:

**Ruling 24 — the question boards are approved** (2026-12-23): boards 14 to 18, as
drawn. The screens for agents' questions are built together with the queues.

.. _adr-045-ruling-25:

**Ruling 25 — phone calls come later, as ideas of their own** (2026-12-23). The
ringing call to the user is a later step with its own backlog idea: it would slow
the first version, since the queue runs one entry at a time and the call needs
the question channel first. Calling other people is a separate idea, also for
later, with every call approved by the user before it is made. Neither has an
increment here; this record gives only the port a call would use.

.. _adr-045-ruling-26:

**Ruling 26 — two more locks** (2026-12-23). "Hours it may start work" and "Reopen
a lost window" ask for the passkey when they get looser, though the board drew them
without a lock.

*Note of 2026-12-23: the second name was wrong, and the mistake was the board's, not
the user's.* The board drew "Reopen a lost window: Once" over
``oracle.chain.failover``. That key says something else: how many further entries are
tried after one does not start. The page now calls it "When a task does not start,
try others". The user ruled on the wrong name, so its lock rests on
:ref:`ruling 5 <adr-045-ruling-5>`: more tries let more run unattended. A lost window
is reopened up to three times (:need:`DEC_ADR_038_D19`); those three are fixed in the
code and are no setting today. The boards were corrected the same day, and show
the lock on "Hours it may start work" too.

.. _adr-045-ruling-27:

**Ruling 27 — the passkey is for the oracle** (2026-12-23). It is asked only for
changes made from the oracle. At the Mac's keyboard the typed confirmation works
as today. The user was told that agents type on that Mac too, and chose this. It
withdraws a design reading of the proposed record, by which the terminal asked for
the passkey as well.

.. _adr-045-ruling-28:

**Ruling 28 — ADR-044's two screens** (2026-12-23) are drawn once, in the new app.
The engine half of its increments 4 and 5 is built as queued.

.. _adr-045-ruling-29:

**Ruling 29 — acceptance** (2026-12-23). The record is accepted and all 27
increments are queued.

.. _adr-045-ruling-30:

**Ruling 30 — a parallel mode comes first** (2026-12-23), as an idea
(:need:`IDEA_098`) and a record of its own (:need:`DEC_ADR_046`, which holds the
user's rulings on it), before this work starts. One task at a time stays the normal
way; the user can switch a project to parallel, and the orchestrator decides which
entries can run together. This record only says which of its increments could
(:ref:`below <adr-045-parallel>`) and leaves room on the line for several running
tasks (:need:`DEC_ADR_045_D3`).

.. _adr-045-ruling-31:

**Ruling 31 — 13 sessions, not 27** (2026-12-23). Asked "Should I regroup the new
Oracle's 27 queued steps into these 13 sessions, in both the queue and the design
record?", the user answered "start the redesign work as you planned with 13
sessions". Every session reads the documents, is judged and lands on its own, and
27 times that cost too much. One giant session was rejected: nothing would be
usable until its end. The increments keep their numbers, their order and their
acceptance.

.. _adr-045-sessions:

.. list-table:: The sessions
   :header-rows: 1
   :widths: 28 5 5 5 5 5 5 5 7 7 7 7 7 7

   * - Session
     - 1
     - 2
     - 3
     - 4
     - 5
     - 6
     - 7
     - 8
     - 9
     - 10
     - 11
     - 12
     - 13
   * - Increments
     - 1
     - 2-3
     - 4
     - 5-7
     - 8-9
     - 10-11
     - 12
     - 13-15
     - 16-17
     - 18-19
     - 20-22
     - 23-24
     - 25-27

A session that turns out too big lands what is finished and continues in a new window.

.. _adr-045-ruling-32:

**Ruling 32 — all of it now, in one session, beside the ones that run**
(2026-12-23). Asked when the app is built, the user chose "Start it now, beside this
one", over right after the session that sorts the documents has landed, and over leaving
the order as it was. It replaces the order of :ref:`ruling 30 <adr-045-ruling-30>` (the
parallel mode first) and :ref:`ruling 31 <adr-045-ruling-31>`'s 13 sessions. The increments keep
their numbers and their acceptance, and are built in six stages, each landing by itself:

- A: increments 1 to 4;
- B: 5 to 11;
- C: 16 to 19;
- D: 20 to 24;
- E: 12, then 13 to 15 and 26;
- F: 27, with the user's yes.

Increment 25 is built with :need:`IDEA_101`. Several builders work at once on files that
do not overlap; a stage is tested together before it lands.

.. _adr-045-ruling-33:

**Ruling 33 — three answers for the queue screens** (2026-12-23), each picked from
concrete options:

- *The speech model* (:need:`DEC_ADR_045_I11`): the large whisper.cpp model, 574 MB, may
  be fetched and installed on the Mac. Where one sentence takes over 15 seconds there, the
  small one, 190 MB, takes its place. Not chosen: the small one only; none for now.
- *The rule on interviewing the user* gains one sentence, "Where ``invariant ask`` is
  there, file the question with it, whole.", signed in one request with the two wordings
  of :need:`DEC_ADR_045_D4`. Not chosen: leaving the rule as it is.
- *"Change model or effort"* comes with the settings, when the passkey sheet exists. Until
  then a task's sheet says which model it runs on. So increment 7 is complete without this
  one action, and increment 18 owes it. Not chosen: at once, for the models that need no
  signature.

.. _adr-045-ruling-34:

**Ruling 34 — a kind of work that loses checks is locked, and a dangerous change says so**
(2026-12-23). Asked whether "Usual kind of work", drawn without a lock, should need the
passkey, since one of its choices has no checks at all, the user picked "Lock it when
checks are lost": changing to a kind of work with fewer checks asks for the passkey, the
way back is free. Not chosen: locking only the choice with no checks; leaving it free, as
drawn. They added: "Also consider communicating a warning to user when the change is
critical or dangerous." So a change that is, says before the passkey what can go wrong
(:need:`DEC_ADR_045_I16`, "A warning").

.. _adr-045-ruling-35:

**Ruling 35 — a bigger model for one task asks for the passkey** (2026-12-23), whenever it,
or its effort, is bigger than the project's own setting; the same or a smaller one is a tap.
Otherwise the lock on "Main window" could be passed task by task. Not chosen: asking only
from the signing line up, as at the Mac.

The same day they gave the same answer for a conversation opened by hand from the app: a
model bigger than the project's asks for the passkey, the same or a smaller one is a tap. Not
chosen: leaving one's own conversations free, as today; not offering bigger models on the phone.

.. _adr-045-ruling-36:

**Ruling 36 — the second round of boards is approved, its words are not** (2026-12-23).
Boards 19 to 31 may be built as drawn. Of the three places drawn twice the user picked:

- *Board 23, the conversation:* a screen of its own, opened from the session, and "in the
  phone it should be collapsible, so I can be able to read the texts and then answer". Asked
  what that means, they chose "Fold the answer part away" over folding long messages: on a
  phone what stands above and below the conversation, the session's head and the
  field or the choices to answer with, folds to one row each while the user reads, and a tap
  opens it again. Nothing typed is lost by folding.
- *Board 26, adding a task:* words first, the rest one sentence whose words can be tapped.
- *Board 28, several running tasks:* the line splits into one track for each and joins again
  after them. It replaces "next to each other" in :need:`DEC_ADR_045_D3` and
  :need:`DEC_ADR_045_D24`.

They asked for the wording and the names to be revised: "we need to bring our own terminology
for the words we use, list the common terms we use and suggest an improvement on each". So
the boards' names are settled by a list of terms the user picks from, before a screen that
shows them is built.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/F8YsAgrVnhRKoxYD1RKqcX (the second round).

.. _adr-045-ruling-37:

**Ruling 37 — the app's own words** (2026-12-23), picked by the user term by term from a list
of 33 with a suggestion for each. What the app, its notices and what the engine words for it
say from now on:

.. list-table::
   :header-rows: 1
   :widths: 56 44

   * - Before
     - Now
   * - Queues (the tab); a project's queue
     - Lines; Line
   * - Add to the queue
     - Put it on the line
   * - Running, working
     - Under way
   * - Ready, next
     - Next to depart
   * - Can never start
     - Cut off
   * - Held up
     - Held
   * - Side by side, batch
     - Parallel tracks
   * - Offer, proposal
     - Suggestion
   * - What waits for you
     - Your calls
   * - Session (invariant's: the work, its plan and its landing)
     - Task
   * - Session, Claude window, window (the program's)
     - Conversation
   * - Claude, as the one who works
     - Agent
   * - New session
     - New conversation
   * - Signature request
     - Sign-off
   * - Ways to settle this
     - Other ways through
   * - Always allowed from a phone
     - Standing permissions
   * - Kind of work
     - Route
   * - Checks before work lands
     - Checkpoints
   * - Coding rules
     - House rules
   * - Exception, let through once
     - Pass: one-time or standing
   * - Review; verdict, judgement
     - Inspection; finding
   * - Overturn
     - Send it back
   * - Documents (the tab)
     - Library
   * - New since you last looked
     - What's new
   * - Weekly allowance
     - Week's budget
   * - Hours it may start work
     - Service hours
   * - Phones, paired devices
     - Trusted devices
   * - Task; Landed, landing; Backlog; Leftovers; Pause, resume; Draft; Passkey, sign; Settings
     - as before

Kept against the suggestion: "landed" (not "arrived"), "backlog" (not "depot"), "leftovers" (not
"sidings"). Of "agent, Claude, session, window" they wrote: "There is a confusion between Claude
and invariant sessions", and then chose the answer above: "invariant session becomes a task, and
Claude window becomes conversation, which is actually good, and LLM agnostic or brand agnostic."
So no word of the app names a program or its maker; one is named only where it is itself the
thing meant, under Technical details or as a setting's value.

The commands, the settings' keys and the engine's own names stay as they are: this is what a
person reads in the app. The approved boards and the design page are read through this table, and
the page of today keeps its words until it goes.

.. _adr-045-ruling-38:

**Ruling 38 — the yes to the swap** (2026-12-23), given ahead: told that the swap to the new
app waits for their yes, the user wrote "so you have my yes". So nobody asks for it again.
What :need:`DEC_ADR_045_D17` asks before it stays: all fifteen items of the parity list are
true, and the list is shown to the user with what was checked and how. An item only a phone
can prove waits for their look at it. :ref:`Ruling 49 <adr-045-ruling-49>` parts the swap from the
deletion of the old page, which waits for a new word of the user.

.. _adr-045-ruling-39:

**Ruling 39 — one session lands what is built, three finish the app** (2026-12-24). Asked
whether to go on in the one session of :ref:`ruling 32 <adr-045-ruling-32>`, whose work had
grown to over 400 files with nothing landed, or to land it, end there and queue the rest as
three sessions, the user answered "Yes, end the session after landing, and queue the 3 sessions."
They run one after the other, each lands by itself, and
:ref:`the build plan says what each takes <adr-045-three-sessions>`. The increments keep their
numbers and their acceptance.

.. _adr-045-ruling-40:

**Ruling 40 — one list of shared parts for all features** (2026-12-24). Asked "Which parts of
invariant may its features use?" (question 878f02c44521), with the 34 entries of
:need:`DEC_ADR_045_I4B`'s surface shown one by one, the user wrote "Go with option 1": "Take this
list for all features". The four features of the app are checked from now on. The command groups
may use the same parts, so the rules are a little less strict for them until the user decides
on their own list (IDEA_069). Not chosen: a list of their own for the app's features, which the
house rules would first have to learn; leaving the features off the list.

.. _adr-045-ruling-41:

**Ruling 41 — the dialog and Oracle, both at once** (2026-12-25). They had reported: "Claude Code
cannot ask me interactive questions, and it says that it's blocked by tool, and I don't see a
proper question in Oracle, so I have to just write the answers each time." Asked "How should an
agent's question reach you from now on?" (question a6d17f644a09), the user wrote "go ahead with
your recommendation.", which was the first choice: "You tap an answer in the conversation, or in
Oracle. The first answer counts and the other place closes. While the dialog is open the agent
stands still, also with work that does not depend on your answer." It changes
:ref:`ruling 16 <adr-045-ruling-16>` and :ref:`ruling 18 <adr-045-ruling-18>`. Not chosen: only
Oracle, with a button that opens it; only the dialog in the conversation. How it is built is
:need:`DEC_ADR_045_B236B`.

.. _adr-045-ruling-42:

**Ruling 42 — two more shared parts: how a conversation is read and written to** (2026-12-25).
:ref:`Ruling 40 <adr-045-ruling-40>` asks for each further part. Asked by dialog whether
``oracle/talk`` and ``oracle/talkreads`` join the one list for all features, the user answered "Yes,
add both". The list grows from 34 entries to 36. So the conversation's routes, its page and its words
move from the host into the feature ``oracle-sessions``, and a build without that feature has none of
them; the two parts stay the host's, since today's page reads and sends through them too. The command
groups may use them from now on as they may the other 34, until IDEA_069 decides on their own list. The
other choices of that question are not on record. How it is built is :need:`DEC_ADR_045_I14B`.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/A77jp7GKt8FjrhXQ4CwZS7 (the canvas
"Oracle redesign: styles", page "The design").
