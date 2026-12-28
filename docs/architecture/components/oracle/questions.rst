Questions, on the page and in the watcher
=========================================

.. comp:: ``oracle/questions``
   :id: COMP_ORACLE_QUESTIONS
   :part_of: SUB_ORACLE
   :uses: COMP_DOMAINS_QUESTIONS, COMP_CORE_QUESTIONS, COMP_CORE_QUESTIONSTORE, COMP_CORE_PICTURES, COMP_CORE_SPOKEN, COMP_ORACLE_SPEECH, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SLOTS, COMP_ORACLE_READS

   **Owns:** the engine's half of the plug-in ``oracle-questions`` (:need:`DEC_ADR_045_I9` to
   :need:`DEC_ADR_045_I11`): eight routes, its card ("<Project> asks: …", with "Answer") and
   its action "Open the question" on a stop. ``QuestionPage`` is a Facade
   (``patterns.rst#gof.facade``) over the steps, the files and the listener. What a sending
   carries is a ``turn``, a seal over the device, the question and how often the user has
   spoken to it: good for one sending, kept in no list, and not spoiled by the agent's reply.
   An answer that names a recording is held to the text this Mac wrote down of it. A question
   that is read here is noted as open on a phone, so nobody is called to what is before them.

   **Never does:** decide who may answer or which answer counts; say "Kept" before it is on
   disk.

.. comp:: ``oracle/questionstep``
   :id: COMP_ORACLE_QUESTIONSTEP
   :part_of: SUB_ORACLE
   :uses: COMP_DOMAINS_QUESTIONS, COMP_ORACLE_APPADDRESS, COMP_ORACLE_NOTIFY, COMP_ORACLE_SCAN, COMP_ORACLE_SIGNALS

   **Owns:** what each of the watcher's ticks owes the questions (:need:`DEC_ADR_045_I8`): the
   notice of a new one and of a reminder, which names the project and never the question, and
   opens it, and which is told only once a paired device received it, while this Mac's banner
   shows it once (:need:`DEC_ADR_045_B237`); one line typed into the agent's window, "Your question is answered. Run
   ``invariant ask wait`` …", only while that window is open, its turn is over and nothing is
   asked there; the end of a question whose task is over; and deleting what is past its
   days. A duty that fails is logged and owed again. The offer to ask aloud
   (:need:`DEC_ADR_045_I11`) is the exception: one alert that opens the question ready to be
   heard, noted before it is sent, so that it never comes twice. It goes out only where a
   paired device receives alerts and can show the question, and an answer can be spoken on
   this Mac.

   **Never does:** type into a window that is gone; decide when a question may be asked aloud
   (``domains/questions`` does); say in a notice what is asked.

.. comp:: ``oracle/typed``
   :id: COMP_ORACLE_TYPED
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_INDEX

   **Owns:** what the oracle typed into a window by itself, as fingerprints in
   ``<oracle home>/oracle/typed.json``, a Repository
   (``patterns.rst#enterprise.repository``). Every line of its own (the health check, a
   queue's line, the pointer to an answer, a new window's first message) is noted here before
   it is typed, so it never counts as an answer. A message the user sent from their phone is
   not noted: a person wrote it.

   **Never does:** keep a line's words.
