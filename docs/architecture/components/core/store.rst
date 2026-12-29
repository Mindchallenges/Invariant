``core/store``
==============

.. comp:: ``core/store``
   :id: COMP_CORE_STORE
   :part_of: SUB_ENGINE

   **Owns:** Atomic, concurrency-safe JSON persistence under the state root; the advisory
   lock a read-modify-write holds, as ``locked`` for the cross-session registry
   and as ``lock`` alone for a caller that may write nothing, which is how
   ``domains/pipeline`` guards each pipeline record (BUG_107) and
   ``domains/session`` each session record (BUG_108), under names of their own;
   the round-trip
   contract a persisted record honours in both directions; the inert variant
   (``InertStore``) that reads the state root and discards every write, for a
   caller that must run the real path and leave no trace (BUG_059)

   **Never does:** Interpret the contents

**Where a record lies** is worked out without following every folder above it: a path below the state root in which no part is a link and none leads
upward cannot leave it. Any other is resolved as before, and refused where it does.

**What is made of a record** (``made``) is asked for by who needs little of many: the plain store reads the record and makes it, and one that keeps what it read
(:need:`COMP_CORE_KEPT`) keeps that instead.

``core/store`` gained a responsibility that reads like a contradiction of its
own "never interprets the contents" and is not one: the round-trip contract
both per-session records honour, so that a build older than a field writes the
field back instead of deleting it (BUG_061, argued in the state model's
Storage layout). Preservation is the opposite of interpretation — the store
keeps those keys precisely because it cannot read them — and it lives here
rather than in the two domains because one rule written twice is two chances
for a build to honour half of it.
