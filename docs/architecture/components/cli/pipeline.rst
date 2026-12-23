``cli/commands/pipeline``
=========================

.. comp:: ``cli/commands/pipeline``
   :id: COMP_CLI_PIPELINE
   :part_of: SUB_COMMAND_LINE

   **Owns:** ``invariant pipeline build``'s handler (ADR-041 D1, D11,
   :need:`DEC_ADR_041_I1`) and ``invariant pipeline lint``'s (ADR-041 D5,
   :need:`DEC_ADR_041_I2`): each asks the runner it is handed for the runs,
   says why nothing ran where nothing is armed, prints one line per
   recorded run (a lint's with what its findings were read as) and answers
   the exit status. It is the ``pipeline`` plug-in: ``__init__`` is its
   entry, the only module ``cli/main.py`` imports, over ``build`` and
   ``lint``, and only inside ``cmd_pipeline_build`` and
   ``cmd_pipeline_lint``.

   **Never does:** import host code (the host names no SDK surface);
   register its parser, build a domain or emit: the composition root injects
   the runner, the reason and the output function
   (``patterns.rst#enterprise.dependency-injection``).
