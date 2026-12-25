A question finds its answer
===========================

.. func:: A question finds its answer
   :id: FUNC_APP_QUESTION
   :uses: COMP_CLI_ASK, COMP_DOMAINS_QUESTIONS, COMP_CORE_QUESTIONSTORE, COMP_ORACLE_QUESTIONS, COMP_ORACLE_QUESTIONSTEP, COMP_APP_QUESTIONS
   :decided_by: DEC_ADR_045_D18, DEC_ADR_045_D19, DEC_ADR_045_D20, DEC_ADR_045_D21, DEC_ADR_045_D22, DEC_ADR_045_D23, DEC_ADR_045_I8, DEC_ADR_045_I9

   An agent asks what only the user can decide, the user decides wherever they are, with
   everything it takes in front of them, and the agent goes on with the answer.

What a question is, and its states: :doc:`/architecture/domains/question`.

.. mermaid::

   sequenceDiagram
       participant A as Agent
       participant E as Engine
       participant T as Watcher
       participant O as Oracle's app
       actor U as You
       A->>E: ask file, the question whole
       alt something is missing
           E-->>A: refused, naming all of it
       else
           E-->>A: its id, and the short form to show in the window
       end
       A->>A: does what the answer cannot change
       A->>E: ask wait
       T->>U: a notice that names the project alone
       opt nobody answers and everything stands still
           T->>U: one alert more, to hear it and answer by speaking
       end
       U->>O: opens it
       opt not enough to decide
           U->>O: asks back
           E-->>A: what was asked
           A->>E: ask reply
       end
       U->>O: a choice, words, a photo, a drawing, or spoken
       O->>E: the first answer counts
       E-->>A: the answer, and by that it is read
       opt nobody waits for it any more
           T->>A: one line in its window, once its turn is over
       end

From the agent
--------------

``invariant ask file`` reads a YAML file (:doc:`/architecture/interfaces/commands/ask`), reads
what it attaches, and files all of its questions or none. The agent shows its user the short
form, does the rest of its work and waits. A question put with the host's own dialog is
refused before the tool runs, where a paired device could show it whole and an alert reaches
one (``questions.filed``, :need:`DEC_ADR_045_B236`): a dialog is seen by nobody away from the Mac, stops the agent from
doing the rest, and is gone with its window. The turn's own lines name each question that is
open, or answered and not read, with the command to run.

To the user
-----------

The watcher sends one notice for questions filed together, at once or, under
``oracle.questions.where: window_first``, after ``window_minutes``. It names the project,
never the question, and a tap opens it. This Mac shows it once. It counts as told when a
paired device received it: with alerts on nowhere it stays owed, and goes to the devices as
soon as one has them, if the question is still open (:need:`DEC_ADR_045_B237`). Today's page
has it on its session's card, with a button that opens it. The question's card stands second on the first
screen, after a sign-off, and its stop on the line says "asks you". The session waits on
purpose: it is not called stuck, and the oracle's health check leaves it alone.

Where an answer can be spoken on this Mac, a question that stands unanswered is **offered
aloud** once, with one alert more: "Everything there stands still. Tap to hear it." It comes
when the agent has nothing left to do without the answer, ``voice_after`` minutes have passed
and it is inside ``voice_hours``; not for a question put off, shown as not complete, or open on
a phone just now. The tap opens the question ready to be heard; no sound comes before the user
taps "Listen".

An answer is on disk before the page says "Your answer is written down". A **photo** is drawn
anew in the browser and once more by the Mac from the parts that draw, so nothing tells where
it was taken. A **recording** becomes plain sound in the browser and text on the Mac with
whisper.cpp; no sound is kept on either side. What was understood is read back in full, and
only a whole, short "yes" or a tap sends it.

Back to the agent
-----------------

``ask wait`` looks once a second, for ten minutes unless told otherwise, and prints the answer
with a path to each picture; printing it is what makes it read. Where the agent's turn has
ended, the watcher types one line into its window, only while that window is open, shows no
prompt and is not at work. Where the window is gone, ``session resume`` names what is open and
unread. An answer typed into the window itself counts through
``ask answered``, which takes only words the prompt hook heard after the question was asked.

When it goes wrong
------------------

- Two answers at the same moment: the store's lock lets one in, and the other is told where
  the first was given. What the user had written stays in the field, "Your words were not
  sent."
- The Mac did not answer: the page looks whether the answer arrived before it says anything.
- Speaking is not installed: the button says why, and everything else works.
- A question whose task is over is closed, and the user is shown that.
- No device receives alerts: the offer to be asked aloud waits. One that is sent and does not
  arrive is lost and not repeated. The notice went out before it.
