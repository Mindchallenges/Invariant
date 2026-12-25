``hosts/claude_code_dialog``
============================

.. comp:: ``hosts/claude_code_dialog``
   :id: COMP_HOSTS_CLAUDE_CODE_DIALOG
   :part_of: COMP_HOSTS_CLAUDE_CODE
   :uses: COMP_CORE_DIALOGS, COMP_CORE_QUESTIONS
   :decided_by: DEC_ADR_045_B236C

   **Owns:** Claude Code's question dialog, ``AskUserQuestion``, translated both ways, an
   Adapter (``patterns.rst#gof.adapter``): ``asks``, the questions of a call, without the
   remark this module adds to one (``REMARK``); ``dialogs``, the calls that ask filed questions,
   one to four in each, never two with the same words, and none for a question it cannot hold;
   ``again``, a call with some of its questions alone; ``tapped``, what the user picked or wrote, from the result of a call, where labels
   may stand in quotes and a skipped question is absent; ``answered`` and ``closed``, the two
   answers of the ``PermissionRequest`` hook that close an open dialog; and ``told``, a
   ``PostToolUse`` answer with a line for the user and one for the agent. Its shapes are those
   measured on ``SEEN_ON``.

   **Never does:** know which question was filed, wait, or type a key.
