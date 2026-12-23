``core/doclock``
================

.. comp:: ``core/doclock``
   :id: COMP_CORE_DOCLOCK
   :part_of: SUB_ENGINE

   **Owns:** A store's docs lock (ADR-014 D5, increment 4a): ``store.docs_lock``
   checked (``parse_docs_lock``, areas that overlap refused naming both,
   ``read_config``); the unit a store path belongs to (``unit_of``: its area,
   else the file) and the one an argument names (``resolve_unit``, refusing a
   path outside the store or under a data record kept there, ruling 20); the
   lease record in the store's git directory and every change to it, each one
   locked write (``DocsLock``): ``acquire`` in key order, granting the free
   and queuing at the first busy unit, with ruling 21's back-off for a late
   unit; ``release`` handing each unit to its queue's head and taking what that
   lease waits for next; ``take_over`` of a stale lease with a reason;
   what each of these tells a session's record, kept as ``owed`` until
   ``settle`` strikes it out (BUG_108); ``touch``, the heartbeat at most once a
   minute; ``staleness``, by the lease minutes or a dead host; ``wait``, blocking on a named pipe a hand-over
   writes to; ``units``, the holder, age and queue of each unit. A span's
   ``changed`` paths are read from the store's git, never from a trailer.
   Increment 4b: where a path a tool call names stands (``classify``:
   outside the store, a data record, ungoverned, or a policy path with its
   unit; ``policy_paths``, the docs and guidelines records kept in the
   store; the store's own ``invariant.yaml`` is a policy path, its own
   ``file:invariant.yaml`` unless an area declares it, :need:`DEC_ADR_014_B143`); one session's standing on one unit (``standing``); the on-access
   grant of a free unit that never breaks the global order (``grant_free``).
   Increment 5b: the held units a release would release, refused for a dirty
   one, read before the release's fetch (``releasable``).
   Since ADR-032 increment 6 the queue record's data paths include its
   plan page (``core/queue.plan_page``, imported at call time) where both
   are kept in the store (:need:`DEC_ADR_032_I6`).
   ``store_state`` is the folder a store keeps in its git directory, which
   ``core/numbers`` uses too (:need:`DEC_ADR_046_D11`).
   Hooks reach the lock on every tool call, so it costs no subprocess: the
   store's git directory is read from disk (``identity.common_dir_of``), and
   the rule and the session domain classify a path against ``read_config``
   before building a ``DocsLock``, which a path the lock does not govern
   never pays for

   **Never does:** Write a session record (``domains/session`` does); read a
   host's attention sidecar (``alive`` is injected); fetch or push a store;
   decide a tool call or gate a change (``core/rules`` does both)
