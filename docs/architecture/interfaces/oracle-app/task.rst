A task
======

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`, and built: the screen ``task`` of the feature ``oracle-sessions``. The design
behind it is :need:`DEC_ADR_045_I14`, how a choice reaches the agent
:doc:`/architecture/functions/oracle-app/the-agent-is-told-which-way-to-take`. "Open the conversation" and
"Reply" lead to :doc:`conversation`.

.. ui:: The app's screen for a task
   :id: UI_APP_TASK
   :uses: COMP_APP_SESSIONS
   :decided_by: DEC_ADR_045_I14, DEC_ADR_044_D9

   How one piece of work stands, what the agent last said, what stops it, and what can be done
   about it.

A stop with no conversation opens the sheet; one that has one opens this screen, which says everything the
sheet says and more.

.. mermaid::

   stateDiagram-v2
       Lines --> Task: a stop that has a conversation
       Task --> Confirm: its next step, or one of the others
       Confirm --> Result: Yes
       Confirm --> Task: Go back
       Result --> Task: Done
       Task --> Conversation: Open the conversation
       Task --> Conversation: Tell the agent to do this, with its Undo there
       Task --> Library: Read its design
       Task --> Lines: Show it on the line

Board 21 · How it stands
------------------------

Top to bottom on a phone:

1. "All lines", back. "**Billing**, a new feature" and the task's title. A route is called what the settings call it, here and on every screen ("Billing, a small chore", "Billing, no steps at all"); one the project made itself keeps its own spelling.
2. Whether anything is asked: "It needs you to look. If you do nothing, it stays as it is."
3. **What is going on.** "The last test run had 3 failures. The agent has stopped and waits in its
   conversation on the Mac."
4. **Suggested next step,** on ``panel``: "**Run the tests again.** It runs the tests this task last ran, in
   its own folder, and writes down the result. Nothing else changes.", with the main button "Run the tests
   again".
5. **Last message:** the user's last words at the right, the agent's at the left, and "Open the
   conversation".
6. **How far it is.** "5 of 7 parts of its plan are done.", then its steps down a rail in the project's
   colour: Design, Tests first then the code, Checking ("here now, 3 tests fail", bold), Landing ("comes
   last").
7. **More you can do,** a row each: "Open in Terminal", "Shows its conversation on the Mac's screen."; "Read
   its design", "The page in the Library it is built from."; "Show it on the line", "Where it stands on
   Billing's line.".
8. **Recent,** each with how long ago: "The test run failed", "The agent finished its turn", "Its plan was
   changed".
9. **Technical details:** its id, its state, its folder, its conversation's name.

**A step** opens the confirm sheet as today: "On the Mac", "Open it in Terminal?", "A Terminal window opens on
the Mac and shows this conversation. Closing that window later does not stop the agent.", the row "Exact
command and folder", "Open in Terminal" (main), "Go back", "Nothing happens unless you confirm it." and for how
long the confirm stands. *When it worked:* "Billing, Invoice export", "Opened on the Mac", "It is on the Mac's
screen now. You need do nothing more here.", "Done". *When it did not:* "The tests did not start", "Nothing was
changed. You can try again, or look at it on the Mac.", why, in a block ("The task's folder is being used by
another test run."), the row "Show the full output", "Try again" (main), "Done".

**On a Mac** what is going on, the next step and the last message stand at the left; how far it is, what more can
be done, what happened and the technical details at the right.

Board 22 · What stops it
------------------------

The same screen when a rule stopped the task. Its first line: "The agent waits for you to choose. Nothing more
happens here until you do." Then:

1. **What stops it:** the rule by its title, what it found in plain words ("The new kind of file was added by
   changing the same list in three places. The rule wants a new kind to be one new file."), and what follows,
   framed: "**Permanent.** Each change is asked about once. After this one lands, nobody is asked about it again,
   and later changes are inspected only on what they change themselves."
2. **Ways through,** the rows of :doc:`sign-off`, "Give it a one-time pass" among them ("Right when the rule is
   right and this one change has to go first.").
3. "None of these? Write to the agent in your own words.", with "Reply".
4. Technical details.

**A way, opened,** has the parts it has on a sign-off, then the field "Say more to the agent, if you like" and
the button "Tell the agent to do this". The first way says under it: "The agent goes on and fixes it. You sign
nothing."; one that needs a signature: "A choice that needs your signature comes back here for you to sign."
The tap sends one message, and the conversation opens with it and its Undo.

**Where the page cannot write to its conversation** the button gives way to "Answer it in its own conversation
on the Mac, with this sentence:", the sentence ("Fix what stops the landing."), "Copy the sentence", and in
``bad``: "This page cannot write to the task's conversation. Answer it on the Mac."

**On a Mac** what stops it stands at the left and the ways at the right.

Where the boards say nothing
----------------------------

Each a *design reading*, the smallest that fits.

**How it stands:**

- *Where somebody waits, or its conversation is closed, the way to act stands right below the first line,* before what stops the task, what goes on and
  everything else, on a phone and on a Mac, where it stands at the left above both columns. It has the screen's one main
  button; every other button is outlined then. In this order:

  1. *A sign-off:* "Look at it" opens it.
  2. *An answer,* on ``panel``: "**Answer its question.** Which date goes into the file’s name?" with "Open the
     question"; "**Answer the agent.** It asks for your permission in its conversation, where you see exactly what for."
     with "Open the conversation"; "**Write to the agent.**" with the same button; or, where its conversation is closed,
     "**Reopen the conversation.**". A question comes before the rule that stops its task too.
     It has no heading: the first line is what it answers to.
  3. *A choice:* what stops the task, with the ways through.

  A task nobody waits in has board 21's order: what is going on, then the suggested step with the main button ("Run the
  tests again", "Land it"). Beside an answer a step is a further suggestion.
- *Its first line and its conversation's never contradict each other* (:need:`DEC_ADR_045_I15B`). Beside the board's: "A checkpoint refused its last
  step, and the agent has stopped. Nothing more happens here until you write to it."; "The agent is not in its conversation any more. Look on the
  Mac."; "No calls for you here. Its conversation closed, and it reopens once you resume the project."; "No calls for you here. Its conversation is
  closed. If you do nothing, it stays as it is.", for one the user opened and closed by hand; and where a sign-off or a question outlives it:
  "Its conversation is closed. Its sign-off still waits for your answer: give it on the Mac."
- *Nor does it deny what goes on.* "If you do nothing, it stays as it is." stands only where that is known. Where the agent is at work, or
  waits for work it left: "It needs you to look. Its agent goes on meanwhile." Where nothing was heard of it, where its conversation comes
  back, or where nobody can tell whether it is open, nothing is said of what comes. "The agent waits for your sign-off. What it asks for is not done
  before you answer." holds whether the agent waits or does something else meanwhile.
- *It waits for documents another task holds* (:need:`DEC_ADR_045_I27B`), and its agent is not at work meanwhile: "No calls for you here. It waits for documents another task holds. Its turn comes when they are free." Then they are its own, and it calls: "It can go on: the
  documents it needed are free now. Nothing more happens here until you write to its agent, and until then no other task can have them."
- *It has landed:* "No calls for you here. It has landed; only its folder and its branch are left.", with "Remove its folder and branch". Where its folder is gone: "It has landed; its folder is gone already, and its branch may still be there." Where it never had one: "It has landed, and has no folder of its own, so
  nothing of it is to be removed here.", without that step.
- *Why nothing happens,* where that is known: "It stopped at a usage limit and can go on once that is over." and "Its last turn ended in an error, and nothing has happened since." stand in the place of the general sentence, and its card says "“Invoice export” stopped at a usage limit. It can go on once
  that is over." or "The last turn of “Invoice export” ended in an error, and nothing has happened since."
- *Under the technical details* stand too: what it holds of the documents, since when and who waits; where it waits for them and behind whom; a step its project owes, how often and since when; and the program its conversation runs in, by its number, or that two are named for it. So do its conversation's own id, by which it is reopened by hand, and those of the ones before it; when it was last active; and the error where a part of its record cannot be read. So do its start, the name it was opened by, and, where its conversation is gone, since when, why, how many tries were made and when the next one is; with which word its agent reported; and why its tests can be run only in its own conversation.
- *Where Terminal has to be started anew* (:need:`DEC_ADR_045_I27B`), since its conversation was opened from inside another one's, that stands among what is going on: "It may be drawn wrong and not be kept whole on the Mac. Once nothing is under way in Terminal there, quit it and open it again." It asks for nothing here.
- *One on no line whose conversation nobody can tell of,* and that wants nothing, is no call: "No calls for you here. It cannot be told whether its conversation is still open. To know, look on the Mac."
- *One way to one place:* where the answer or the step opens the conversation, the last message has no button of its own.
- *Under the last message* each of the two is named, "You" and "Agent", with how long ago. Where nothing was said:
  "Nothing was said yet." Where there is no conversation to open, why stands in the place of its button.
- *A step that is behind* has a filled disc, the one that is here the mark of a stop under way, one to come a ring: the
  marks of :doc:`line`. Where none is here, all are behind.
- *A row of "More you can do"* does what it says at a tap: it asks first, or it opens something. It is one button with its
  name and its line, and a sign that points on. One that wants a sentence first shows the field in its place.
- *"Show it on the line"* opens the project's own screen, where its line stands at now.
- *Under "Recent"* a row whose result the Mac still knows is a button and opens that result.
- *What it runs on* stands above the technical details as on a stop's sheet: "Runs on a large model".
- *A route of its own* stands before it, "Route", "A new feature", and only where the task has one (:need:`DEC_ADR_045_I26C`).
- *Hidden for a minute,* all of it goes from the screen and from memory, since it holds what the two said last
  (:need:`DEC_ADR_029_D24`), and is read again as soon as somebody looks: "Reading it again." What is typed to a way stays, in the
  tab's own store.
- *A task that is gone* while it is open: "This task is not on the line any more.", and "To the lines". An address
  that names no task leads to the lines.

**A step's sheet:**

- "On the Mac" stands above its title, and after it whose task it was. How long the confirm stands: "It can be confirmed for
  2 minutes." Then "It can no longer be confirmed.", with "Look again" in the button's place.
- *Where nobody knows how it ended,* since the Mac started again or did not answer: "It is not known how it ended",
  what to do, "Done". Nothing is tried again by itself. Of one the Mac has forgotten the technical details have "Its record on the Mac", since what it did stands there.
- *"Try again"* asks anew what it would do, and stands there only while the app still knows what was asked: not after a
  reload.

**What stops it:**

- *Three at most,* each with its own ways, then "2 more. They show here once one of these is settled."
- *What it found* is gone or cannot be read: "What it found cannot be read now." *Which ways there are:* "The ways through
  cannot be read now. Write to the agent, or look at it on the Mac."
- *What board 21 has* (what is going on, its last message, how far it is, what more can be done, what happened) stands under
  the ways, and the technical details last of all.
- *What an inspector wrote* is their text and no sentence of Oracle's, so it stands in quotation marks: "The inspection says:
  “…”." The Mac writes it so.
- *Why nothing can be sent and why no conversation can be opened* is said once where it is one sentence ("It cannot be told
  whether its conversation is still open. Look on the Mac."): in the first line or in the opened way, and not under the last
  message as well.
- *After the tap* nothing can be told until the Mac has it; then :doc:`conversation` opens with it. On a Mac, where
  the task stands beside its conversation, nothing opens: the way says what became of it, with "Undo", and the message stands at the
  right. Nothing else can be told the agent until it is sent; then another way can.
- *Taken back, or not sent:* the field and the button are back, with what was typed, and above the button what happened.
  Where sending it again cannot help, there is no button.
- *Back from the conversation, after a reload, or where that way is not offered any more,* what became of it stands under the first line of the screen: "You told
  the agent: “Give this file a standing pass”."
- *The Mac did not answer:* "The Mac did not answer. Looking whether your choice arrived there." Then what became of it, or
  "The Mac did not answer, and knows of no choice of yours. Nothing was sent. Try again."
- *The Mac started again meanwhile:* "The Mac started again and does not know what became of it. Look at the conversation."
  Another way can be told then.
- *A way or a rule is gone* with something typed to it: "This has changed. Look again.", "You had written this, and it was not
  sent:", the text, and "Put it away".
- *Where the page cannot write,* "None of these?" and "Reply" are not there: they would ask for what cannot be done here.
- *A line to run,* where the page cannot write and the way is one that a command takes: "Run this line at the Mac:" and "Copy
  the line" in the place of the sentence.

**Another call while it is open:** "Something else asks for you", with "Look at it" and "Not now", under the header of every
screen, where a notice was tapped while something was typed or signed
(:doc:`/architecture/functions/oracle-app/a-notice-takes-the-app-along`).
