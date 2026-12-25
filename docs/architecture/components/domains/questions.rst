``domains/questions``
=====================

.. comp:: ``domains/questions``
   :id: COMP_DOMAINS_QUESTIONS
   :part_of: SUB_USE_CASES
   :uses: COMP_CORE_QUESTIONS, COMP_CORE_QUESTIONDRAFT, COMP_CORE_PICTURES

   **Owns:** the steps a question goes through and who may take each
   (:need:`DEC_ADR_045_D18` to :need:`DEC_ADR_045_D22`, :need:`DEC_ADR_045_I8`).
   ``Questions`` has one method a step: ``file``, ``reply`` and ``withdraw`` are the
   agent's; ``answer``, ``ask_back``, ``put_off`` and ``attach`` the user's; ``wait`` and
   ``read`` bring the answer; ``opened``, ``stand`` and ``shut`` go with a host's dialog that
   asks it (:need:`DEC_ADR_045_B236B`): which call shows it, waiting beside it until it is to
   be closed (``Stood`` says why), and that it is gone. A look that fails meanwhile is made
   again, and said once it keeps failing (``patiently``). A dialog that is open in one
   conversation is not taken over by another; ``close_for`` ends what a task asked that is over; ``due``
   names what is owed each tick (``Duty``) and ``settle`` keeps that it was done, or that this
   Mac alone showed it and a device is still owed it (:need:`DEC_ADR_045_B237`); ``seen``
   notes that a phone has the question open, and ``sweep`` clears away what a filing that was
   killed and such notes left behind. When a question may be asked aloud is decided in ``due``
   (:need:`DEC_ADR_045_I11`): it is told since when an agent's turn is over, and knows from
   the waits themselves since when the agent has done nothing else.
   Each step is taken under the question's own lock, with one line in the audit before it
   and never a word of the question in it.

   Its ports: ``QuestionShelf`` (``patterns.rst#enterprise.repository``), ``Sources`` for
   what a question attaches (``patterns.rst#gof.adapter``), ``AnswerChannel``, a place it is shown and answered at, and
   ``Witness``, each channel's way to know that a person said something, the last two each a
   Strategy (``patterns.rst#gof.strategy``). ``TypedInWindow`` takes only words the prompt
   hook heard, over ``WindowWords``; ``PairedDevice`` asks again whether the device is still
   paired. A channel nobody vouches for takes nothing, so an agent has no way to answer.

   **Never does:** name a file, a host or a page; answer by default; let a second answer
   change the first; end a question by time.
