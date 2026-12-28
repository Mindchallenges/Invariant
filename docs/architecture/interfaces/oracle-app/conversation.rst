A conversation
==============

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`, and built: the screen ``conversation`` (``?of=``) of the feature
``oracle-sessions``. The design behind it is :need:`DEC_ADR_045_I15`; how it is read and written to
:doc:`/architecture/functions/oracle-app/a-conversation-is-read-and-answered`. Of the two drawings the
user picked A, a screen of its own, with a head and a foot that fold while they read.

.. ui:: The app's screen for a conversation
   :id: UI_APP_CONVERSATION
   :uses: COMP_APP_SESSIONS, COMP_ORACLE_CONVERSATIONS
   :decided_by: DEC_ADR_045_I15, DEC_ADR_029

   What was said between the user and an agent, what is asked in it now, and one field to write in.

Board 23 · Reading and writing
------------------------------

Top to bottom:

1. The way back to the task, by its title. "**Billing**, conversation" and the title.
2. Who waits for whom: "The agent waits for your reply. Nothing more happens here until you write.", or "No calls for
   you here. The agent is under way; what you write is sent when it is done with this turn." Every first line is
   in the table below.
3. What was said, the user's at the right, the agent's at the left under "Agent". Tool calls next to each other
   are one row, "6 steps on the Mac", which opens in place; "14 steps on the Mac, one is under way now".
4. **Under each message of the user's** what became of it: "Sending in 4 seconds" with "Undo"; "It is sent when
   the agent is done" with "Take it back"; "Sent, checking that it arrived"; "Delivered"; in ``bad`` "Not
   confirmed. Look at it on the Mac." and "Not sent: someone is typing on the Mac.", the last with "Send it again".
   Where the conversation has changed since you looked, what changed is said: "Another conversation is in its place now.", "The agent was started anew in it.", "It moved to another place on the Mac.", "The agent has begun a new turn."
5. New turns below what is read show a button, "New messages".
6. The foot: the field "Message the agent" and the arrow that sends; while the agent works also a square, which
   stops it. What is typed stays through a refresh.

**After a tap on Stop:** the user's turn "Stop" with "Stopping in 4 seconds" and its Undo, then "Delivered. The agent
has stopped what it was doing."

**A slash** in the field lists the commands that can be sent, each with what it does: "Make the conversation
shorter", ``/compact``; "Start the conversation anew", ``/clear``; "Commands that open a menu work only on the
Mac."

**A permission** stands in the foot, in a frame of ``pick``: "The agent asks to use the terminal", "This is what it
asks for:", the line, "Yes, this once", "Yes, and do not ask again for this", "No", each with what it adds where it adds
something. The first line says "The agent waits for your yes or no. Nothing more happens here until you answer." Each answer
opens a sheet with the exact choice; for "do not ask again": "Always allow this?", "The agent does this now, and may then
do everything this rule covers without asking you, in every conversation that works in the same folder of Billing.",
"This is what it asks for:", the line, "It adds this rule:", the rule, "It is kept on the Mac, in the settings of that
folder. You find it in Settings, under “Trusted devices”, and can remove it there.", "Always allow" (main), "Go back". That is
the app's own place for them (:doc:`trusted-devices`).

**Where writing is not possible** the field gives way to one sentence: "You can read here, but not write: Oracle does not
reach the place where this conversation is open. Write to the agent there."; "Oracle cannot read all of this conversation, so
nothing is sent to it from here. Write to the agent on the Mac."; "You can read here, but not write: no agent would read it."; where something is asked there all the
same, "Nothing can be typed into this conversation from here. Answer it on the Mac."

**The first line,** as the Mac says it (:need:`DEC_ADR_045_I15B`, where the sentences of the board that changed are listed), and
its few words in the folded head:

.. list-table::
   :header-rows: 1
   :widths: 80 20

   * - First line
     - Folded
   * - "The agent waits for your yes or no. Nothing more happens here until you answer." Of a question: "The agent waits for your
       answer. Nothing more happens here until you give it." Where it cannot be given here: "Answer it on the Mac: nothing more happens here
       until you do."
     - Your call
   * - "The agent waits for your reply. Nothing more happens here until you write.", where it does not get on or something stops it
     - Your call
   * - "The agent waits for your sign-off. What it asks for is not done before you answer."; "The agent has asked you a question. It goes
       on once you have answered it.", and while it is at work on something else "What hangs on it waits for your answer."; beside what is asked in the conversation, or after it was closed, a sentence of its own: "It waits for
       your sign-off, too."
     - Your call
   * - "Nothing is asked in this conversation, but its task calls for you.", with "Look at its task", what the task says first, and
       "Open the task"
     - Your call
   * - "Nothing has happened here for a while, and the agent does not wait for an answer. Look at what it did last."; "Something went wrong
       here. Look at what the agent did last."
     - Your call
   * - "No calls for you here. The agent has ended its turn and goes on when you write to it."; where nothing can be written from here, "No
       calls for you here. The agent is not at work."; where its last sign of life is too old to be believed, "No calls for you here. The
       agent is not at work, as far as the Mac can tell."
     - Idle
   * - "No calls for you here. The agent is under way; what you write is sent when it is done with this turn."; "No calls for you here. The
       agent waits for work it left going, and then goes on."
     - Under way
   * - "This conversation is closed.", and where it comes back "It reopens by itself." or "It reopens once you resume its project."
     - Closed
   * - "It cannot be told whether this conversation is still open.", and "Look on the Mac." where somebody is missed there, as not of one that has landed or that was opened by hand and wants nothing; "It cannot be told
       yet whether this conversation is still open. If it is closed, it reopens by itself."; in a paused project "It cannot be told whether this
       conversation is still open. If it is closed, it reopens once you resume its project."
     - Not known
   * - "The agent is not in this conversation any more.", and "Look on the Mac." where it is missed
     - No agent

Where a conversation is closed, not known or left by its agent, what is still asked stands beside that in a sentence of its own, with its
way: "Its sign-off still waits for your answer.", "Its question to you is still open.", "Its task calls for you." Then the head says "Your call".
"Nothing more happens here until …" is left out while work the agent left goes on, since that brings it back. Where the
line says to look at what the agent did last, that is in sight: the conversation opens at its end. Folded or open, the head has the attention
colour where the line calls or sends somebody to the Mac, and nowhere else.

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

Where the board says nothing
----------------------------

Each a *design reading*, the smallest that fits. What the Mac says stands as it says it; the sentences here are
the app's own.

**What is asked, first:**

- *What waits for the user outside of the conversation,* a sign-off or a question that was filed, has its button
  right below the first line, in the head, as on the task's screen. The button does not fold away: it stays under the folded head's row.
- *What is asked in the conversation* stands in the foot in place of the field, until it is answered. Where it can only
  be read here, it stands there without a choice, and the field stays where writing is possible. Where it cannot be read either, why stands
  above the field.
- *For the keyboard and a screen reader* the foot comes right after the head and before what was said, wherever it is
  drawn. So the first thing to tap after what is asked is what it asks for.
- *What is asked for or allowed* breaks at its spaces alone, so that "--month" is never read as two. Only a word that is longer than the
  line breaks, where the line ends.
- *A long line* of a permission is read in a box that scrolls by itself, so that its answers stay in view.

**What was said:**

- "Agent" stands above the first of several turns of the agent's in a row. The user's own say "You" to a screen reader alone.
- *Of an agent's reply* paragraphs, lists, headings, code and bold are laid out, and a link is its text. Anything else
  stands as it was written, and nothing in it can be tapped. The user's own turns stay as typed.
- *Longer than what is here:* "It goes on. The rest is on the Mac."
- *Further back:* what was said before is read when the reader nears the top, and what is read keeps its place. Where that
  fails, why stands at the top with "Try again".
- *Nothing was said yet:* "Nothing was said yet.", only where the conversation is open and could be read.
- *Hidden for a minute,* what was said goes, and is read again as soon as somebody looks: "Reading it again." So do what is asked,
  an open sheet of a permission, and the words of what was sent. What stands in the field stays.

**What was written from here:**

- It stands where it was sent, with what became of it under it. Once the agent has it as a turn, that turn has the line,
  and the text is not there twice.
- *Undo* puts the words back into the field where it is empty; else they stay under what was said: "Taken back. Nothing was sent.", and so does a Stop: "Taken back. Nothing was stopped."
- *"Send it again"* sends the same words once more, at a tap and never by itself, and takes the place of the one that was not sent.
- *The Mac did not answer:* "The Mac did not answer. Looking whether it arrived there." Then what became of it, or, over the
  field with the words still in it: "The Mac did not answer, and knows of nothing new from you. Nothing was sent. Try again."
- *Sent before the page was loaded, or before it was hidden for a minute:* the words are gone (:need:`DEC_ADR_029_D30`), and its line
  stays, under "A message of yours", "Your answer" or "Stop"; under its turn where it has become one. One that could be sent again says
  what to do in place of the button: "Not sent: someone is typing on the Mac. Its words are not kept here any more. Write it again."
- *A way that was told on the task's screen* stands here with the Mac's own sentence for it.
- *The Mac started again meanwhile:* "The Mac started again and does not know what became of it."

**The field:**

- It grows to five lines. Return begins a new line; the arrow sends, and so does Return with Command or Control held.
- *The slash:* a tap on a command puts it into the field. It is sent by the arrow like any message.
- *Too long:* how many letters are left, once they are few.
- *What cannot be sent any more,* since the conversation was closed meanwhile: "You had written this, and it was not sent:"
  and the text.

**A question of the agent's in the conversation:** one with a single answer is answered with a tap on it. Several, or one
that takes several answers, are picked first and sent with "Send the answer". Words of one's own go into "In your own words". While
the answer can be undone it stands there and cannot be tapped again; an Undo leaves it as it was picked.

**A permission's sheet:** says whose conversation it is above its title. Once its two minutes are over: "It can no longer be
confirmed." and "Look again".

**Folding:**

- A row says what is behind it: the title with "Your call", "Under way" or what else the Mac calls it, or "Not up to date" while the
  Mac does not answer; and below, what is asked, else why nothing can be written, else the first words of what is typed.
- *A tap on a row* opens that one and folds the other, but never the foot while it is held open. The keyboard goes to what opened; where
  what had it folded, to its row.
- *What can be undone* is a message in its first seconds. One that waits for the agent can be taken back for as long as it waits
  and does not hold the foot open.
- *What stands between keeps its place:* the room of the head and of the foot stays theirs while they are folded.

**Wider than a phone:** from 720 px on nothing folds, and the head and the foot stay in view. From 1024 px on the head stands above both
columns, the conversation at the right is a box of its own height with the foot at its end, and the task at the left has what stops it,
its next step, what more can be done and what happened. What only leads to this conversation is left out there. A conversation without a
task has the whole width of a page to itself.

**It is not there:** "This conversation is not here any more." and "To the lines". An address that names none leads to the lines.
