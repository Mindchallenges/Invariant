``cli/commands/docs``
=====================

.. comp:: ``cli/commands/docs``
   :id: COMP_CLI_DOCS
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_047_D11

   **Owns:** the handlers of ``invariant docs page new``, ``docs move``, ``docs decision
   split`` and ``docs theme``: what each asks of its runner and what it prints (what was
   written, the longest page, what is owed next). ``__init__`` is its entry. The rest of the
   ``docs`` group is still in ``cli/main`` until it moves here (:need:`IDEA_072`).

   **Never does:** import host code; read or write a file; decide a move.

   **Uses:** nothing it imports. ``cli/main`` hands each handler its runner and ``emit``,
   and the theme command what it asks of the theme, as the port ``Theme``
   (``enterprise.dependency-injection``), which ``domains/doctheme`` answers.
