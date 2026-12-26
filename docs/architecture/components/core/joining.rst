``core/joining``
================

.. comp:: ``core/joining``
   :id: COMP_CORE_JOINING
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D23, DEC_ADR_046_I8
   :uses: COMP_CORE_PARTS, COMP_CORE_QUEUE

   **Owns:** which queued entries could be one session: ``offers``, those that share most of their parts with the
   uppermost of them; ``why_apart``, why an entry cannot be joined with any; and ``join``, the edit on a queue in memory.

   **Never does:** read or write a file; ask anybody; start a session.

- **Most** is more than half of the parts of the one that names fewer. Common files do not count.
- **What a join does:** the upper entry gets the parts and the waits of all and a line for each other one in ``joined``, its reference
  and its brief. The others are done, their rest carried by it, as a session leaves work to another entry
  (``core/queue.carried_reason``), so a wait on one of them follows to it.
- **Never joined:** an entry with a model, an effort or a route of its own, since each runs its session as it was given.
- ``Offer`` is a *Value Object* (``patterns.rst#domain.value-object``).
