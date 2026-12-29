``oracle/batchstep``
====================

.. comp:: ``oracle/batchstep``
   :id: COMP_ORACLE_BATCHSTEP
   :part_of: SUB_ORACLE
   :decided_by: DEC_ADR_046_D4, DEC_ADR_046_D6, DEC_ADR_046_D7, DEC_ADR_046_I8
   :uses: COMP_ORACLE_BATCH, COMP_CORE_SHARING, COMP_CORE_ROOM, COMP_CORE_QUEUE, COMP_ORACLE_CHAIN

   **Owns:** a batch as it stands on the chain ledger (``batch``, and the finished ones in ``batches``): what a tick
   makes of it, the start that fills a free place, what a finished session is handed and how it leaves, a start by hand, and
   the end with its one notice.

   **Never does:** choose (``oracle/batch`` does); follow, reserve or launch a start (``oracle/chainstep`` does, and hands
   those in); switch a batch on or off (``oracle/batchswitch``); measure the machine; import a host.

- **Handed in** (``patterns.rst#enterprise.dependency-injection``) as ``Around``: the ledger's store, the project's
  inputs, the reservation and the launch, the words of the week's hold, and the step's hands. Of what the tasks
  share it asks ``HeldFiles``: to look, which queued entries a session by hand has taken up, to keep parts, to end the record.
- **What a switch asks of it** (``Keeper``, declared by ``oracle/batchswitch``): the project's part of the ledger, a change of it
  under the lock, the queue, the walk noted at once, and the end where nothing runs.
- **The end may fail** where the shared files cannot be closed: the batch then stays, over, and the next look ends it.
- **Locks.** Whoever calls holds the ledger's lock where a function takes the ledger; ``fill`` and ``leaves`` take it themselves. The
  queue's and the shared files' are taken inside it, never the other way round.
- **What holds a start,** in this order: too many entries that did not come up, a loosened setting of the user's own or the
  week's allowance (which of the two, the step says), the caps and hours (``chain.withheld``), the machine. Each is kept as ``hold`` on the batch, in the words the status shows.
  The most sessions the machine may run is asked of the step each time (``machine_cap``).
  The queue is read and walked at each step, so what holds the batch and each entry is of that step. Only an entry whose start was refused is passed over for a minute, or until what runs is another.
