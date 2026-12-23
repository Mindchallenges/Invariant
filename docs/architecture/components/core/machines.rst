``core/machines``
=================

.. comp:: ``core/machines``
   :id: COMP_CORE_MACHINES
   :part_of: SUB_ENGINE

   **Owns:** locating and assembling the state machines: the shipped ones under
   ``data/machines`` and a project's own (``methodology.extra_machines``), a
   project machine shadowing a shipped one of the same id; the docs-first gates
   injected on every pipeline machine (``DOCS_FIRST_GATES``, ADR-018 D5;
   ``docs.ahead_of_code`` on the entry of every ``review``-role state,
   ADR-032 increment 3), the ``design`` role's name (``DESIGN_ROLE``), the
   ``build`` role's (``BUILD_ROLE``), a lane's build states
   (``build_states``: the states with that role, or with neither ``design``
   nor ``abandon`` where a machine names none) and the edge its build begins
   on (``begins_build``, the first into a build state, :need:`DEC_ADR_032_B169`),
   ``sweep.fresh`` beside each gate a sweep cadence moves, and, in a store
   project only, ``store.docs_lock_released`` on the exit of every state with
   the ``design`` role (``STORE_LOCK_GATES``, ADR-014 D5, increment 4c-1), so
   an in-repo project's machines are unchanged; a project's own steps, each
   ``step.<name>`` an entry gate of the state its point names: a
   ``pipeline.enter.<state>`` step on that state in every pipeline machine
   that has it, ``session.before_merge`` on ``merged`` and
   ``session.before_teardown`` on ``torn_down`` (ADR-021 D2, increment 1),
   and ``session.after_merge`` holding ``torn_down`` (D5, increment 2),
   none where no step is declared; the agent-role gates on the landing
   entry (``AGENT_ROLE_GATES``: the design gate where a ``design``-role state
   is, the review gate on every machine, and ``agents.judge_agent_ran``
   where a ``review``-role state is, the states a verdict is accepted in,
   :need:`DEC_ADR_040_I2`); the guidelines landing gates
   (``GUIDELINES_GATES``) on a project with a ruleset, the plug-in removal
   proof ``plugins.removal_proven`` among them (:need:`DEC_ADR_033_I4`), and on
   the same projects ``guidelines.blocking_verdicts`` on the session machine's
   ``reviewed`` and ``merged`` (``SESSION_GUIDELINES_GATES``, :need:`DEC_ADR_046_D17`);
   ``build.passes`` on the landing entry of every lane that lands code
   (``BUILD_GATES``, ``lands_code``: a landing carrying ``test.all_pass`` and
   a work state with none of the ``design``, ``review``, ``landing`` and
   ``abandon`` roles; :need:`DEC_ADR_041_I1`), and ``lint.clean`` beside it
   in the same lanes (``LINT_GATES``, :need:`DEC_ADR_041_I2`);
   and every state of every lane a pipeline
   may start in (``lane_states``), each with the lanes that have an edge
   into it and the lanes that start in it, what a ``pipeline.enter`` point
   is checked against at load; and which command each such lane's gates
   read a run of (``command_needs``, :need:`ADR-015 <DEC_ADR_015>` D2,
   increment 2): ``commands.test`` for a ``test.*`` gate,
   ``commands.coverage`` for ``coverage.meets_floor``, ``commands.build``
   for ``build.passes`` (ADR-041 D1) and ``commands.lint`` for
   ``lint.clean`` (ADR-041 D5), by lane and gate, a
   gate at level ``off`` or a floor of 0 requiring nothing. ``doctor``'s
   command rows read it, and judge the adapters' coverage themselves, since
   this module imports no adapter (``core/machines`` is not drawn, as for its
   other readers). Also the ``review`` role's name (``REVIEW_ROLE``) and the
   way back out of a review when the tree it judges is changed (``way_back``:
   the build state the pipeline was in last, :need:`DEC_ADR_046_D14`); and the
   states in which a session has landed (``LANDED_STATES``) or is over
   (``OVER_STATES``: those and ``abandoned``).

   **Never does:** import ``core/rules``: it names rule ids, and the registry
   resolves them.
