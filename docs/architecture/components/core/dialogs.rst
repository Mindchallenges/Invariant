``core/dialogs``
================

.. comp:: ``core/dialogs``
   :id: COMP_CORE_DIALOGS
   :part_of: SUB_ENGINE
   :uses: COMP_CORE_QUESTIONS
   :decided_by: DEC_ADR_045_B236B

   **Owns:** what a question is in a host's own dialog, whatever host draws it: ``Asked``, the
   words, the choices in order and whether several may be taken; ``Tapped``, what came back;
   ``filed``, which of a task's questions a dialog asks, each part one of its own, all of them
   or none; ``standing``, why such a dialog may not open now (it was answered, the user put it
   off, or asked back and waits for a reply); ``elsewhere``, whether another conversation asks
   it in a dialog at this moment; ``barred``, why no filed question may be asked in a dialog
   here (the project asks in Oracle alone, or Oracle could not close it), for the check and for
   what ``ask file`` prints alike; ``still_asked``, what of a filing is to be asked again after a
   reply, and what waits for one first; ``shown``, how what the
   dialog of each window asks stands, ``open`` or ``answered``, and nothing where that is not
   known; and ``said``, an answer as the one line a dialog holds. Values
   (``patterns.rst#domain.value-object``) and functions over them.

   **Never does:** know how a host spells a call of its tool, or how many choices its dialog
   holds (:need:`COMP_HOSTS_CLAUDE_CODE_DIALOG` does); read a file or a clock.
