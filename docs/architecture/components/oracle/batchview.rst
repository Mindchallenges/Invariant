``oracle/batchview``
====================

.. comp:: ``oracle/batchview``
   :id: COMP_ORACLE_BATCHVIEW
   :part_of: SUB_ORACLE
   :decided_by: DEC_ADR_046_D21, DEC_ADR_046_I8
   :uses: COMP_CORE_SHARING, COMP_ORACLE_CHAIN, COMP_ORACLE_BATCH, COMP_ORACLE_BATCHSTEP

   **Owns:** a batch as somebody who asks sees it: what each running task does (it runs, asks the user, is stuck, opens
   its window, looks at its files), for how long, what holds every start, and why each entry does not run yet. ``oracle chain
   status``, ``oracle next`` and a start by hand read it.

   ``reasons`` is that why as it stands now, for the status and for ``queue list``: where a pause, a limit or a switch-off holds
   every start, no entry is promised one.

   **Never does:** decide why an entry waits (``oracle/batch`` does); word a line (the plug-in ``oracle`` does); read a
   file.
