``core/sweep``
==============

.. comp:: ``core/sweep``
   :id: COMP_CORE_SWEEP
   :part_of: SUB_ENGINE

   **Owns:** The sweep record (version 1) and its file name; the short hash every
   persisted hash is written as, and the prefix match a reader compares a
   recorded head by (BUG_090); where the records live (``directory_of``) and
   the cadence and grace (``cadence_of``); reading committed records from a git
   ref, and the last one on a branch (``last_on``); the finding keys; the diff
   against the last sweep (new, still broken, recovered, floor drops); settling
   new reds by their re-runs (flaky, the cap of 20); the dedup against open
   items; a record's age and whether it is overdue (ADR-010); the record's
   additive ``removal`` matrix and its ``removal:<key>`` finding keys, a
   matrix red unbaselined where the last sweep recorded no matrix
   (:need:`DEC_ADR_033_I4`); the record's additive ``builds``, the target
   matrix's legs and their outcomes (``LEGS``, ``BUILD_OUTCOMES``), a leg's
   outcome from its exit, its ``owed_exit`` and whether its reading trusts
   it (``leg_outcome``), its ``build:<target>`` and ``integration:<target>``
   keys (``leg_key``, ``leg_reds``), the legs a sweep did not judge
   (``leg_unjudged``: owed or unfilled, neither still broken nor recovered),
   and each owed leg's run read back through the committed records
   (``owed_legs``, an ``OwedLeg``: since when, and the date it last passed)
   (:need:`DEC_ADR_041_I3`); and one ecosystem's suite in a sweep
   (``SuiteRun``, ``patterns.rst#domain.value-object``), the record's additive
   ``suites``, ``SweepRecord.suite`` for any of them, ``last_run_of``, the last
   sweep that ran one, ``suite_diff`` and ``without_a_run``
   (:need:`DEC_ADR_045_I3`)

   **Never does:** Run anything; file or commit anything; decide which file the
   floor holds (that is ``core/rules``' ``sweep_below_floor``)
