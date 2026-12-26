Writing into a project's checkout
=================================

.. comp:: ``domains/checkoutwrite``
   :id: COMP_DOMAINS_CHECKOUTWRITE
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_045_I17, DEC_ADR_045_I19B
   :uses: COMP_CORE_GIT, COMP_CORE_TEXTFILE, COMP_DOMAINS_RECORDCOMMIT

   **Owns:** a few files written and committed on their own in the main checkouts they lie in, for whoever changes a project from outside of
   a task: a setting (:need:`COMP_DOMAINS_SETTINGPLACES`), a house rule (:need:`COMP_CLI_RULING_COMMIT`). Which checkout each path lies in, a
   repository at a time and in the order they were given; why nothing can be written there now, as a fact: ``unsaved``, ``under-way``,
   ``unanswered``, ``held`` (somebody has the documents), ``worktree``; the commit; and every file put back as it was where one is refused.
   Files that lie in two repositories, as the rules in a store and the agents' instructions beside the code, are two commits, and where the second
   is refused the first is taken back by a commit of its own, "Taken back: …". Git is asked about a folder once for each call.
   A path in a session's worktree is in no main checkout: a setting there lands with its task, and ``--commit`` refuses it.

   Functions, so no pattern is named: the commit is the ``RecordCommitter`` they are handed, and who holds a store's documents says an
   ``admit`` they are handed.

   **Never does:** word a reason, which is the caller's; know what is written; take a lock, which is the caller's too.
