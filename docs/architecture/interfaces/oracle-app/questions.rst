Questions from agents
=====================

.. ui:: The app's screen for a question
   :id: UI_APP_QUESTION
   :uses: COMP_APP_QUESTIONS, COMP_ORACLE_QUESTIONS
   :decided_by: DEC_ADR_045_D19, DEC_ADR_045_D20, DEC_ADR_045_D23, DEC_ADR_045_I9, DEC_ADR_045_I10, DEC_ADR_045_I11

   One question of an agent, whole, and every way to answer it: a choice, words, a photo, a drawing, or
   speaking.

Boards 14 to 18, approved on 2026-12-23 as drawn (ADR-045 :ref:`ruling 24 <adr-045-ruling-24>`) and built. The rulings
behind them are ADR-045's :ref:`16 to 25 <adr-045-ruling-16>`. How a question gets from an agent to an answer is
:doc:`/architecture/functions/oracle-app/a-question-finds-its-answer`.

.. mermaid::

   stateDiagram-v2
       Lines --> Question: Answer on its card, or its stop
       Question --> AskBack: Ask back
       AskBack --> Question: Back to my choice
       Question --> Draw: Photo or drawing
       Draw --> Question: Add to my answer
       Question --> Speak: Speak
       Speak --> Question: Correct it by typing
       Speak --> Written: Yes, that is my answer
       Question --> Later: Later
       Later --> Lines: a time is picked
       Question --> Written: Send my answer
       Written --> Question: Change it, within one minute
       Written --> Lines: Done

**The card** is the one board 1 draws, first of your calls after a sign-off: "**Billing asks:**",
the question, and "Answer". A stop that is your call because of a question has the action "Open
the question".

There is no list of all questions: your calls on the first screen are that list. The question
screen's address without a question leads to the lines, and Back does not come here again.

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
meantime." The question stays
among your calls, after those not put off: the same card with its button "Answer",
and "You asked to be reminded this evening." At that hour a notice comes and the
card moves up again.

**After sending:** "Sent to the agent", "Your answer is written down", the answer,
"The agent has it and goes on.", "Done" and
"Change it, within one minute".

**The settings group "Questions to you"** joins board 5 after "Trusted devices and
passkeys": Where a question appears (here and in the conversation, only here, in the
conversation first); Questions without enough to decide (sent back, or shown with a mark, which
is locked); Talk to me when everything stands still (after 15 minutes, after an
hour, never); Hours you may be asked aloud. The last two say when one alert more offers a
question to be heard; it opens the question with "Speak" ready.

**Not on the boards** (*design readings*; each is shown to the user on their phone
by the increment that builds it):

- "Listen" before the first sound on board 17, since a phone plays none without a
  tap.
- "The agent has it" is said only once the agent has read the answer; until then
  "Kept. The agent reads it when it is back." where its conversation is closed.
- "Answered at the Mac", with the words typed there and the choice read in them,
  and "Taken back", with the agent's reason.
- "1 of 3" where several were filed together; a
  question with no choices, which shows the proposed answer in their place; and a
  line under a choice that will ask for a sign-off.
- Several choices may be taken where the agent allows it, with boxes in place of
  rings.
- Technical ids stand under Technical details at the end of board 14.
- A question that was open before stands there at once (:need:`DEC_ADR_050_D10`). Whoever sends, asks
  back or puts it off before the Mac has said how it stands now reads "The Mac has not said yet how
  this question stands now, so nothing was sent. Try again in a moment.", where a sending that failed
  is told. It goes when the Mac has said it.
