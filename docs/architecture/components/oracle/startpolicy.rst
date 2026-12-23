``oracle/startpolicy``
======================

.. comp:: ``oracle/startpolicy``
   :id: COMP_ORACLE_STARTPOLICY
   :part_of: SUB_ORACLE

   **Owns:** what follows from who made a chained start
   (:need:`DEC_ADR_038_D21`): ``StartPolicy``, a *Value Object*
   (``patterns.rst#domain.value-object``), and ``STARTERS``, its one table,
   an entry each for the user, a finished session and the oracle; ``policy_of``,
   a start's entry, the cautious default for a starter it does not know; the
   starters' names in the ledger's ``by`` and the reasons a start did not come
   up, which the table is keyed by.

   **Never does:** read the ledger, a clock or a setting; act on a start
   (``oracle/chainstep`` does).
