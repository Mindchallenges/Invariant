``domains/pipeline``
====================

.. comp:: ``domains/pipeline``
   :id: COMP_DOMAINS_PIPELINE
   :part_of: SUB_USE_CASES

   one task's progress through the configured methodology.
   Scoped to a session; a session runs pipelines in sequence. Its evidence
   holds the judgement verdicts too (``record_verdicts``, append-only, refusing
   records checked in a state it has since left), which
   ``guidelines.verdicts_complete`` reads at the landing. The one change a
   record ever takes is the host's set-once stamp of the acting agent
   (``stamp_verdict_agent``, by the submission's token, A4 increment 8), which
   no gate reads. It hands the session's earlier pipelines to every gate's
   context, and answers for a session the digest of its change and the
   overturn standing on a rule (``change_of``, ``overturn_of``,
   :need:`DEC_ADR_040_B203`). Also owns the
   run-and-read seam — ``run_command``, ``child_env``, ``measure_coverage``,
   ``joined_selectors`` — module-level, so the sweep (ADR-010) spawns and reads
   the suite exactly as a recorded run does. A test run, a coverage run with
   the reading of its report, and each build wait for the turn the CLI hands
   in (``turn``, a ``Turn`` of ``core/heavyturn``, :need:`DEC_ADR_046_D18`) before the tree
   is signed, and with a turn in hand ``run_command`` leaves the program to
   ``domains/heavyrun``; a wait that ends records nothing. A lint takes no
   turn, nor does an ecosystem whose adapter says its runs do not use every
   core. ``run_command`` takes a timeout
   and an environment for a step (ADR-021 D1): with a timeout the command
   leads its own process group, which is killed whole when it runs past.
   ``advance`` runs the project's ``pipeline.enter.<target>`` steps first,
   unless forced (``run_steps``, ADR-021 increment 1), and a ``warn`` step's
   rule can be acknowledged like any rule (``rule_spec``). The gate receipt
   (:need:`ADR-026 <DEC_ADR_026>`): ``run_coverage`` signs the tree it
   measured before and after the run (``core/git.tree_signature``) into its
   ecosystem's entry of ``coverage_runs``, and ``gate_receipt`` reads each
   against the tree now, the run's suite and ``coverage.meets_floor``, writing
   nothing. In a project with several ecosystems ``run_test_suites`` and
   ``run_coverage_suites`` run each one's whole suite where no selector is
   given, or the one named, a record each, going on after a red one
   (:need:`DEC_ADR_045_I3`); ``core/suites`` holds how they are kept.
   Every ``test_runs`` record is signed the same way (``tree``, ADR-032
   increment 5, :need:`DEC_ADR_032_I5`), so the ``fitness`` engine can tell a
   run over the tree in hand from one before the last edit. It names each
   uncommitted file's content too (``dirty``), so a run made before the commit
   can be told to have tested what was then committed, and, in the landing
   state after a sync, ``after_sync`` (:need:`DEC_ADR_046_D17`).
   ``carry_verdicts`` appends the verdicts a sync carried over, asked of
   ``core/verdicts`` under the record's lock.
   ``back_to_build`` (:need:`DEC_ADR_046_D14`): out of the review into the build state the pipeline was
   in last, by an ordinary ``advance``, when a change of another task is taken in; and ``landing``,
   whether it stands in its landing state.
   ``run_builds`` (:need:`DEC_ADR_041_I1`) runs each armed build through
   ``run_command``, bounded by ``methodology.gates.build_timeout``, signs
   the tree on both sides of each and appends ``core/builds.build_record``'s
   entry to ``evidence["build_runs"]`` (``_record_build_run``, under the
   record's lock), the adapter's output hazards read as a test run's are.
   Every run it records, a test, a coverage, a build and a lint run, also
   takes its adapter's reading of the resolved command
   (``Adapter.command_reading``, ADR-041 D6, :need:`DEC_ADR_041_I6`): its
   hazards mark the run as an output hazard does, a lint run's included in
   the ``hazards`` its record gains, and its notes join the run's note.
   ``run_lints`` (:need:`DEC_ADR_041_I2`) runs each armed lint the same way,
   with no bound, asks the ecosystem's adapter for its findings
   (``lint_findings``) and appends ``core/lints.lint_record``'s entry to
   ``evidence["lint_runs"]`` (``_record_lint_run``); both refuse an
   ``--ecosystem`` the project does not declare or has not armed through one
   check (``_armed_for``).
   The forbidden-model list the CLI injects (``forbidden_models``), handed to
   every gate on the rule context, and ``unchecked_agents``, the agents that
   ran with no model known, which ``pipeline status`` names
   (:need:`DEC_ADR_030_D3`, :need:`DEC_ADR_030_D4`). The design snapshot
   (:need:`DEC_ADR_032_I3`): ``advance``, on an edge from a ``design``-role
   state into one with neither the ``design`` nor the ``abandon`` role, asks
   ``core/rules.design_snapshot`` outside the lock and appends it to
   ``evidence["design_snapshots"]`` with the history row;
   ``design_snapshot_taken`` is the one the last advance took, which the CLI
   prints. ``record_landed`` (:need:`DEC_ADR_040_I3`): the commit a ``session
   merge`` landed, and when, set on the current pipeline as
   ``evidence["landed"]`` under the record's lock, which the oracle's Recent
   reviews feed reads.

   ``ways_past`` and ``step_held`` (:need:`DEC_ADR_044_I1`): the ways past what refused a step, and
   the step a gate holds from here with the line that pushes through it; ``acknowledge`` refuses a
   guideline gate that stops the work with the same ways.
