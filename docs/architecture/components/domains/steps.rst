``domains/steps``
=================

.. comp:: ``domains/steps``
   :id: COMP_DOMAINS_STEPS
   :part_of: SUB_USE_CASES

   a project's own steps, run (:need:`ADR-021 <DEC_ADR_021>` D3, D4,
   increment 1). Not an FSM. Runs one step in the tree its point names,
   through ``run_command`` with the step's timeout and ``INVARIANT_STEP``,
   ``INVARIANT_STEP_SESSION`` and ``INVARIANT_WORKTREE``, and for an
   after-merge step ``INVARIANT_MERGED_SHA`` (increment 2) (``run``), or every
   step due at a point (``run_due``); reads the outcome (``pass``, ``owed``
   for the step's ``owed_exit``, else ``fail``, a timeout and a tree that
   does not exist included); and writes it to ``steps.json`` under the
   record's lock: the run, kept to the last 20, an owed run's debt, and a
   pass clearing every open debt of its step. ``listing`` is what ``step
   list`` prints.
