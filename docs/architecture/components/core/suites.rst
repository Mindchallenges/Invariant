``core/suites``
===============

.. comp:: ``core/suites``
   :id: COMP_CORE_SUITES
   :part_of: SUB_ENGINE

   **Owns:** whose a file and a run are where a project declares several
   ecosystems (:need:`DEC_ADR_045_I3`): ``owner_of`` and ``by_owner``, the first
   declared ecosystem whose adapter says a path is its own, else the primary;
   ``whose``, the ecosystem of a run on record; ``last_tests``, each ecosystem's
   last test run; ``coverage_entry`` and ``coverage_by_ecosystem``, what a
   pipeline keeps under ``coverage_runs``, one ``{files, run}`` an ecosystem; and
   ``asked``, the ecosystems a gate asks, in declared order. Both readings of a
   record are here: one from before holds a single ``coverage`` and
   ``coverage_run``, which count as the entry of the ecosystem its run names until
   that one runs again.

   **Never does:** import an adapter (its answer is handed in); run a suite; judge
   one.
