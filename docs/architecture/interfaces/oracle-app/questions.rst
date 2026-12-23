Questions from agents
=====================

**Approved 2026-12-23, as drawn** (ADR-045 :ref:`ruling 24 <adr-045-ruling-24>`),
and not built. They were added to the same canvas page after the others. The
rulings behind them are ADR-045's :ref:`16 to 25 <adr-045-ruling-16>`, the design
:need:`DEC_ADR_045_D18` to :need:`DEC_ADR_045_D23`. They are built together with
the queues.

.. mermaid::

   stateDiagram-v2
       Queues --> Question: Answer on its card, or its stop
       Question --> AskBack: Ask back
       AskBack --> Question: Back to my choice
       Question --> Draw: Photo or drawing
       Draw --> Question: Add to my answer
       Question --> Speak: Speak
       Speak --> Question: Correct it by typing
       Speak --> Written: Yes, that is my answer
       Question --> Later: Later
       Later --> Queues: a time is picked
       Question --> Written: Send my answer
       Written --> Question: Change it, within one minute
       Written --> Queues: Done

**The card** is the one board 1 draws, first of what waits: "**Billing asks:**",
the question, and "Answer". The stop "Asks you" has one action, "Open the
question".

**14 · A question, complete.** A screen of its own, at most 1000 px wide on a Mac.
Top to bottom: "**Billing** asks, 12 minutes ago"; the question as the title (27 px
on a phone, 36 on a Mac); **What this is about**; **Why now**, with what the agent
goes on with; **Your choice**, a card per choice, two beside each other on a Mac,
each with a ring, its title at 18 px, its picture, and what it leads to. Under the
recommended one stands, in ``warn``, "The agent recommends this:" and its reason.
The picked card is outlined in ``pick``. Then **Attached**, a button per thing;
the field "Your own words, if you like", with "Add to a choice, or answer freely";
and the buttons "Send my answer" (main), "Ask back", "Photo or drawing", "Speak"
and "Later". "Send my answer" is ready once a choice is picked or something is
written.

**15 · Ask back.** A sheet headed "The question stays open": what the user asked
and what the agent replied, one under the other, the user's on the right; "Ask
something else" with its field; "Ask" (main) and "Back to my choice". The agent's
reply may repeat its recommendation and ends by leaving the choice to the user.

**16 · Draw on the picture.** A sheet, "On the agent's picture", "Draw what you
mean": the picture with what was drawn and written on it in yellow; "Pen", "Text",
"Undo" and "Take a photo"; "Add to my answer" (main).

**17 · Answer by speaking.** A sheet, "Oracle reads, you speak", "What I
understood": what was read aloud and what was heard; then, in a block of its own,
"I would write down:" over the answer in full at 20 px; "Say “yes”, say it again,
or tap. The agent goes on only after your yes."; "Yes, that is my answer" (main),
"Say it again" and "Correct it by typing".

**18 · Later.** A sheet, "The agent keeps waiting", "Remind me": "In one hour",
"This evening" and "Tomorrow", each with its hour; "Nobody decides for you in the
meantime. invariant starts no other task until you answer." The question stays
among what waits, after those not put off: the same card with its button "Answer",
and "You asked to be reminded this evening." At that hour a notice comes and the
card moves up again.

**After sending:** "Sent to the agent", "Your answer is written down", the answer,
"The agent has it and goes on. The question in its window is closed.", "Done" and
"Change it, within one minute".

**The settings group "Questions to you"** joins board 5 after "Phones and
signatures": Where a question appears (here and in the window, only here, window
first); Questions without enough to decide (sent back, or shown with a mark, which
is locked); Talk to me when everything stands still (after 15 minutes, after an
hour, never); Hours you may be asked aloud.

**Not on the boards** (*design readings*; each is shown to the user on their phone
by the increment that builds it):

- "Listen" before the first sound on board 17, since a phone plays none without a
  tap.
- "The agent has it" is said only once the agent has read the answer; until then
  "Kept. The agent reads it when it is back." where its window is gone.
- "Answered at the Mac", with the words typed there and the choice read in them,
  and "Taken back", with the agent's reason.
- "1 of 3" where several were filed together; a
  question with no choices, which shows the proposed answer in their place; and a
  line under a choice that will ask for a signature.
- Several choices may be taken where the agent allows it, with boxes in place of
  rings.
- Technical ids stand under Technical details at the end of board 14.
