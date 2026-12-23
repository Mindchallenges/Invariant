``cli/signed_verdicts`` (retired)
=================================

.. comp:: ``cli/signed_verdicts`` (retired)
   :id: COMP_CLI_SIGNED_VERDICTS
   :part_of: SUB_COMMAND_LINE

   **Retired** by ADR-040 increment 5 (:need:`DEC_ADR_040_D10`,
   :need:`DEC_ADR_040_I5`): the module, ``invariant guidelines verdicts
   propose`` and its parser entry are gone, with no shim. It owned that
   command (ADR-037 increment 5, :need:`DEC_ADR_037_D17`,
   :need:`DEC_ADR_037_D19`): a review's verdicts filed as one signing
   request and recorded once the owner signed the ones kept. A judgement
   verdict is now recorded only with ``verdicts submit`` and overseen after
   the fact (ADR-040 ruling 1, :need:`DEC_ADR_040_D1`). The component is
   kept so the decisions and work items that name it still resolve; no
   module answers to it, and nothing new may.
