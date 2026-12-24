What an agent's question is
===========================

Three modules hold what is true of a question (:need:`DEC_ADR_045_D18` to
:need:`DEC_ADR_045_D22`, :need:`DEC_ADR_045_I8`). Its states are on :doc:`a page of their own
</architecture/domains/question>`; who takes which step is
:need:`COMP_DOMAINS_QUESTIONS`'s.

.. comp:: ``core/questions``
   :id: COMP_CORE_QUESTIONS
   :part_of: SUB_ENGINE

   **Owns:** the filed record, ``Question``, with its values (who asks, the choices, what is
   attached, the talk, the uploads, the answers); ``MOVES``, its states as a table, read
   only through ``moved``; which answer counts (``taken``: the first one, which may be
   changed for a minute by somebody who has seen it); ``settled``, whether its session may
   land; its forms for a window, ``short``, ``whole`` and ``standing``; and what a project
   says of its questions, ``QuestionSettings``.

   **Never does:** read a clock or a file; answer by default, or end a question by time.

.. comp:: ``core/questiondraft``
   :id: COMP_CORE_QUESTIONDRAFT
   :part_of: SUB_ENGINE
   :uses: COMP_CORE_QUESTIONS, COMP_CORE_PLAINWORDS, COMP_CORE_PICTURES

   **Owns:** what an agent's file says, and when that is whole. ``PARTS`` has an entry per
   part, its test and what would do, a Specification
   (``patterns.rst#domain.specification``); ``lacking`` names everything missing or wrong at
   once, so an agent completes it in one go. ``build`` makes the record of it; a reply that
   adds choices or attachments is held to the same tests (``lacking_reply``).

   **Never does:** read a file: whoever does hands it the bytes.

.. comp:: ``core/questionstore``
   :id: COMP_CORE_QUESTIONSTORE
   :part_of: SUB_ENGINE
   :uses: COMP_CORE_QUESTIONS, COMP_CORE_HOME, COMP_CORE_STORE

   **Owns:** where questions are kept, ``<invariant home>/questions/<id>/``: a Repository
   (``patterns.rst#enterprise.repository``), its owner's alone, each question written whole
   or not at all and on disk when the call returns, one lock a question
   (``QuestionStore.change`` is the only way to change one). A record that cannot be read is
   named by its id and hides no other. Beside them, the note that a phone has a question open
   (``look``, ``looked``): the page writes it, the watcher reads it, and it goes after five
   minutes.

   **Never does:** decide what a step may do, or who may take it.
