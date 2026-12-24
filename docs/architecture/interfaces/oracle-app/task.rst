A task
======

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I14`. Until then a stop has its sheet (board 3), and "Open
the task" opens today's page there.

.. ui:: The app's screen for a task
   :id: UI_APP_TASK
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
       Task --> Conversation: Tell the agent to do this
       Task --> Library: Read its design
       Task --> Lines: Show it on the line

Board 21 · How it stands
------------------------

Top to bottom on a phone:

1. "All lines", back. "**Billing**, a new feature" and the task's title.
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
   framed: "**Permanent, if it lands without a fix.** Nobody is asked about this change again."
2. **Ways through,** the rows of :doc:`sign-off`, "Give it a one-time pass" among them ("Right when the rule is
   right and this one change has to go first.").
3. "None of these? Write to the agent in your own words.", with "Reply".
4. Technical details.

**A way, opened,** has the parts it has on a sign-off, then the field "Say more to the agent, if you like" and
the button "Tell the agent to do this". The first way says under it: "The agent goes on and fixes it. You sign
nothing."; one that needs a signature: "A choice that needs your signature comes back here for you to sign."
The tap sends one message, which can still be undone, and opens the conversation with it.

**Where the page cannot write to its conversation** the button gives way to "Answer it in its own conversation
on the Mac, with this sentence:", the sentence ("Fix what stops the landing."), "Copy the sentence", and in
``bad``: "This page cannot write to the task's conversation. Answer it on the Mac."

**On a Mac** what stops it stands at the left and the ways at the right.
