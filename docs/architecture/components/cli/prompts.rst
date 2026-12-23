``cli/prompts``
===============

.. comp:: ``cli/prompts``
   :id: COMP_CLI_PROMPTS
   :part_of: SUB_COMMAND_LINE

   **Owns:** asking at a terminal through a ``Prompter``, and the one answer to
   whether a run may ask (never under ``--dry-run`` or ``--json``).

   **Never does:** call ``input`` from a command directly.
