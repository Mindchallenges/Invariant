``core/blocked``
================

.. comp:: ``core/blocked``
   :id: COMP_CORE_BLOCKED
   :part_of: SUB_ENGINE

   **Owns:** what stopped the work, as cases (:need:`DEC_ADR_044_D12`). ``choices(ctx,
   evaluated, step_of)`` takes the gates a step was judged by, joins what they stopped on into one
   ``Case`` a house rule and one for every other gate (:need:`DEC_ADR_044_I2`), and answers
   ``core/routes``' ``Choices`` for each. A gate's case has its title, its answer to what follows and
   its fix lines from ``core/rules``; whether it may be lowered from ``core/rulings``
   (``check_lowering_refusal``), and whether one action may pass it from ``check_override_refusal``.
   For a house rule's case it asks the code
   behind every command whether that command would be taken: ``guideline_override_refusal`` and
   ``KnownList`` of ``core/rules``, and ``exception_refusal``, ``lowering_refusal``
   and ``removal_refusal`` of ``core/guidelines``. It reads how the rule is checked, whose rule it
   is, which known findings it has, and who can sign.

   ``asked_about(found, target, way)``, which of these cases a ruling's command is about, as the plain
   data a signing request carries: the ways, and the id of the one asked for where it is open and
   the command does what it offers, a pass for one of the case's own files or places
   (:need:`DEC_ADR_044_I4`). The case is what stops the work, and never says what is signed.

   **Never does:** decide whether a way is open (its ``offer`` does) or word one; judge a gate;
   name an engine or a kind of check; write anything.
