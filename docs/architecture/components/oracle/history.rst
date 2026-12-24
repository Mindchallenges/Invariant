``oracle/history``
==================

.. comp:: ``oracle/history``
   :id: COMP_ORACLE_HISTORY
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_HOME

   **Owns:** when each start of the chain ended (:need:`DEC_ADR_045_D3`,
   :need:`DEC_ADR_045_I5`), since the ledger keeps only the last hundred: a Repository
   (``patterns.rst#enterprise.repository``) of ``Ended``, one line an end, appended to
   ``<oracle home>/oracle/history/<name>.jsonl``, ``<name>`` a fingerprint of the project's
   key. ``ChainStep`` tells it each end, before the ledger is written, so one may be told
   twice; a read takes the last line of a start and passes over a line it cannot read.

   **Never does:** fail its caller: what cannot be kept is logged; hold work: losing the file
   loses times and nothing else.
