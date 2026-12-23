``cli/commands/session/patch``
==============================

.. comp:: ``cli/commands/session/patch``
   :id: COMP_CLI_SESSION_PATCH
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_046_D14, DEC_ADR_046_I7
   :uses: COMP_DOMAINS_PATCHES

   **Owns:** in the plug-in ``session``: the handler of ``invariant session patch`` with its seven verbs,
   and the words each prints. A patch and its reason are printed as a quotation, line by line behind a
   bar, under a line that says so.

   **Never does:** import host code: ``cli/main`` hands it the use case and the function that prints
   (``patterns.rst#enterprise.dependency-injection``); decide anything about a patch.
