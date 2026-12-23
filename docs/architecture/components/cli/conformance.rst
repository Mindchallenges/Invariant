``cli/conformance``
===================

.. comp:: ``cli/conformance``
   :id: COMP_CLI_CONFORMANCE
   :part_of: SUB_COMMAND_LINE

   **Owns:** the conformance replay (ADR-012 D11): a scenario seeded into a
   fresh repository and driven through the CLI in-process, step by step.

   **Never does:** judge a scenario; ``core/conformance`` does.
