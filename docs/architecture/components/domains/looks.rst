``domains/looks``
=================

.. comp:: ``domains/looks``
   :id: COMP_DOMAINS_LOOKS
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_046_D22, DEC_ADR_046_I7
   :uses: COMP_DOMAINS_SHARING, COMP_DOMAINS_QUEUE, COMP_DOMAINS_SESSION, COMP_CORE_SHARING, COMP_CORE_QUEUE

   **Owns:** what ``session parts`` does: the wait for the looks above, the one write on the entry and on
   the holding under both locks, and ending the session of a task that was put back.

   **Never does:** judge what is free (``core/sharing``); vet a part (``domains/parts``, through the
   queue); put the entry back on the queue (the chain's step does, as for every session set aside before
   any work).

- **The order of the two locks** is the queue's, then ``sharing.json``'s; the session's record is changed
  after both are free. See :ref:`the order of the locks <the-order-of-the-locks>`.
- **Waiting** looks every 2 seconds and holds nothing in between.
- **What it comes to** travels in one value, ``Said`` (``patterns.rst#domain.value-object``): the answer, the
  entry it is about, and what was found of its parts.
