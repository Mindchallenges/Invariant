A question
==========

.. dom:: A question
   :id: DOM_QUESTION
   :decided_by: DEC_ADR_045_D18, DEC_ADR_045_D20, DEC_ADR_045_D21, DEC_ADR_045_I8, DEC_ADR_045_B236B

   What an agent asks its user because only the user can decide it, filed whole and kept by
   the engine until it is answered. ``core/questions`` holds its states,
   ``core/questionstore`` keeps it, ``domains/questions`` says who may take each step.

States
------

.. mermaid::

   stateDiagram-v2
       [*] --> Open: filed whole
       Open --> Open: asked back, replied
       Open --> PutOff: later
       PutOff --> PutOff: asked back, replied, another time
       PutOff --> Open: the time has come
       Open --> Answered: a person answers
       PutOff --> Answered: a person answers
       Answered --> Answered: changed, within a minute
       Answered --> Read: printed to its agent
       Read --> Answered: changed, within a minute
       Open --> TakenBack: its agent, or its task is over
       PutOff --> TakenBack: its agent, or its task is over
       Read --> [*]: kept for keep_days, then deleted
       TakenBack --> [*]: kept for keep_days, then deleted

A refused question is not kept: it leaves one line in the audit, with the names of the parts
that were missing.

Rules
-----

- **Whole or refused.** What it is about, why now, two or more choices with what each leads to
  (or what helps to word an answer), one recommendation with its reason, and everything it
  speaks of attached. ``core/questiondraft`` names all that is missing at once. Where a
  project has ``oracle.questions.incomplete: mark`` it is shown with a mark instead.
- **Plain words.** A command, a path, a link, an id, a file name or a commit in its text is
  refused: whoever reads it on a phone can open none of them.
- **No secret** is kept in any text an agent writes for it: a key or a token is refused. The
  user's own words are taken as they are.
- **Only a person answers.** From the page: a device that is still paired. From the window:
  words its prompt hook heard, later than the question, and not typed by the oracle itself.
  From the host's dialog: what the host's result says was picked, in the call that was let
  through for this question (:need:`DEC_ADR_045_B236B`).
- **The first answer counts.** A second one changes nothing and is told where the first was
  given; an open dialog is closed (:need:`DEC_ADR_045_B236C`). For a minute the first may be
  changed by somebody who has seen it.
- **Nobody decides instead.** There is no default and no end by time. A task that is over ends
  what it asked, with a reason the user is shown.
- **Told once a device received it.** Its notice counts when the push service took it for a
  paired device. Where this Mac alone showed it, that is kept (``told.mac``), the Mac shows it
  no second time, and the notice goes out when a device can receive one. With no device
  paired the Mac's banner is what counts (:need:`DEC_ADR_045_B237`).
- **Aloud only when nothing else can go on.** Where an answer can be spoken, one alert more
  offers the question once: after ``voice_after`` minutes unanswered, inside ``voice_hours``,
  and never while a phone has it open (:need:`DEC_ADR_045_I11`).
- **No task lands past its own question.** ``questions.settled`` blocks the merge in every
  profile while one is open or its last answer is not read.
- **An answer is no signature.** A choice that needs one says so, and the agent files that
  request.

What a question holds
---------------------

``<invariant home>/questions/<id>/question.json``, ``<id>`` 12 hex digits: the project, the
session and the window it came from, its parts, the talk, the pictures the user sent, every
answer with its channel (``oracle``, ``window``, ``dialog``, ``voice``) and its device, until when it is
put off, who waits for it and since when, which call of the host's tool shows it in a dialog
(``dialog``), and what was told. Beside it, ``files/<SHA-256>.<ending>``: what it
shows and what was sent back, each picture written anew without what it told of a place, a
person or a camera. That a phone has it open is noted for some minutes in
``questions/open/<id>.json``. Everything is its owner's alone and never committed.
