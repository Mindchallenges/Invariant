``core/steps``
==============

.. comp:: ``core/steps``
   :id: COMP_CORE_STEPS
   :part_of: SUB_ENGINE

   **Owns:** a project's own steps, read (:need:`ADR-021 <DEC_ADR_021>`
   D1 to D4, increment 1): the declarations under ``steps`` (``declared``,
   ``Step``) and the refusals ``Manifest.validate`` asks of them
   (``validate``); the lifecycle points (``POINTS``) and the state each
   session point guards (``SESSION_STATES``) or, after the merge, holds
   (``HOLDS``, increment 2); which steps are due at a point
   (``due``, every one not ``off``); the tree a step runs in and its rule
   judges (``tree_of``: the session worktree, the main checkout for
   ``session.before_handoff`` and ``session.after_merge``); the record of
   runs and debts under the state root, ``steps.json`` (``runs``,
   ``last_run``, ``open_debts``, ``matching_run``, ``holding_run``, the
   run that decides an after-merge hold, and ``session_anchor``, the
   merged commit read from the session's own run when its branch is gone,
   :need:`DEC_ADR_021_B144`), and the debts summarised for a status line, a handoff
   note and the oracle (``debt_summary``, ``debts_line``)

   **Never does:** run a step's command or write the record
   (``domains/steps`` does); judge a step (``core/rules`` does)

**Built (:need:`ADR-021 <DEC_ADR_021>` increment 1,
:need:`DEC_ADR_021_I1`).** A project's own steps. ``core/steps`` is the
read side: what ``steps`` declares and the load's refusals, which state a
point guards, which tree a step judges, and the record of runs and debts
under the state root (``steps.json``). ``MANIFEST -. CSTEPS`` is
``validate`` and ``rule_level`` asking it at call time, so a ``step.<name>``
id is known once declared. ``RULES --> CSTEPS`` is each step's rule,
``step_spec``, built from the manifest at each lookup and never added to
the registry. ``domains/steps`` runs a step through ``run_command``, which
gains a timeout and an environment for it (``STEPSD --> PIPELINE``), and
writes the record. The lifecycle commands run the steps due at their point
before their gates read them: ``SESSION --> STEPSD`` for a merge, a
transition into ``merged`` and a teardown, ``PIPELINE -. STEPSD`` for an
advance (imported at call time, since ``domains/steps`` imports the
pipeline's seam), and ``CLI --> STEPSD`` for ``step run``, ``step list`` and
``session.before_handoff``. ``OSCAN --> CSTEPS`` is the oracle reading the
open debts. Increment 2 (:need:`DEC_ADR_021_I2`) moves no arrow:
``SESSION --> STEPSD`` gains ``run_after_merge``, which ``session merge``
calls once the session is ``merged``, and ``RULES --> CSTEPS`` gains
``holding_run``, the run that decides an after-merge step's hold, and
(BUG_144, :need:`DEC_ADR_021_B144`) ``session_anchor``, the merged commit
read from the record when the session branch is gone. ``core/machines`` attaches a step's rule as an entry gate of the
state its point names, by state id (``core/fsm``'s ``inject_entry``), and
reads ``core/steps`` to know which.
