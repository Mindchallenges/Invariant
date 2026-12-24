``oracle/batch``
================

.. comp:: ``oracle/batch``
   :id: COMP_ORACLE_BATCH
   :part_of: SUB_ORACLE
   :decided_by: DEC_ADR_046_D5, DEC_ADR_046_D22, DEC_ADR_046_I8
   :uses: COMP_CORE_QUEUE, COMP_CORE_SHARING, COMP_ORACLE_CHAIN

   **Owns:** one answer: given the queue, a batch, what runs and what is shared, which entry starts next, whether it
   looks first, and why each one before it was passed over (``choose``); which entries belong to a batch
   (``members``); the place an entry has in the walk.

   **Never does:** read a file or a clock; write or start anything; judge whether a part is free
   (``core/sharing`` does); know a limit of the machine or of the week.

- **The reasons are a table,** ``CHECKS``: each looks at one entry and answers ``Held`` or nothing, the first that holds
  decides. A further reason is a further line. They are *Specifications* (``patterns.rst#domain.specification``).
- **Who works on an entry by hand** comes with the ``Board``, as ``core/sharing.TakenUp``; the shared files' owner reads it.
- **Values** (``patterns.rst#domain.value-object``): ``Board`` (what the walk looks at), ``Held`` (why one entry does not
  start, and whether it stops the walk), ``Passed`` (that, for one entry), ``Choice`` (what a walk came to) and
  ``Members``.
- **Over a copy.** The walk asks a copy of the shared files' record and keeps parts in it as it goes, so the
  answer for the next entry sees what is kept for those above.
- **It stands beside** ``chain.successor``. Whoever starts something asks the one or the other, by whether the ledger has a
  batch.

How it decides: :doc:`/architecture/functions/queue/side-by-side`.
