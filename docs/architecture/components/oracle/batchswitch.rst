``oracle/batchswitch``
======================

.. comp:: ``oracle/batchswitch``
   :id: COMP_ORACLE_BATCHSWITCH
   :part_of: SUB_ORACLE
   :decided_by: DEC_ADR_046_D10, DEC_ADR_046_I8
   :uses: COMP_ORACLE_BATCH, COMP_ORACLE_BATCHSTEP, COMP_CORE_SHARING, COMP_CORE_QUEUE

   **Owns:** what ``invariant oracle chain parallel`` does to the ledger: the plan of a batch (``Plan``: the entries, those
   that joined through a wait, those left out, what would start or look first and what the others wait for),
   switching on, adding entries, the limit, switching off, and what each is refused for.

   **Never does:** ask the user or check a signature (the command line does, before it calls); word the plan (the plug-in
   does); start a task.

- **The plan is a rehearsal in memory:** the walk is asked again and again over a copy of the shared files, each answer
  taken as started, until the places are full.
- **Handed in** (``patterns.rst#enterprise.dependency-injection``): who keeps the batch (``Keeper``, ``oracle/batchstep``), what
  begins the shared files, and for a plan what they would be (``FilesBefore``).
- **Made again under the lock.** What was confirmed is compared with what a batch would be now; another set
  of entries is refused.
