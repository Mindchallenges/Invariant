``core/storesync``
==================

.. comp:: ``core/storesync``
   :id: COMP_CORE_STORESYNC
   :part_of: SUB_ENGINE

   **Owns:** A store kept in step with its remote (ADR-014 D7, increment
   5a): the ``sync`` settings, their ruled defaults (``SYNC_DEFAULTS``, layered
   into a store project only) and their check at load (``validate``,
   ``push_after_landing: true`` refused until increment 6); the pull
   (``pull``, ``Pull``): fetch, then behind fast-forwards unless an
   uncommitted change sits on a path the incoming commits touch, ahead
   carries on, offline warns or stops as ``sync.offline`` says, diverged
   stops, and ``--replay`` replays the unpublished commits on top unless a
   unit of the docs lock is held; the same-file check (``same_file_check``,
   ``Overlap``), ruling 9's stop, shared with the release, which is the
   pull with ``replay`` and no held units (D6, increment 5b);
   a clone's folder name (``clone_name``) and what a staged clone declares,
   each command and lane with its provenance label and the repositories it
   serves (``declared``); the push (``push``, ``Push``, ADR-014 D8, increment
   6): every outgoing commit screened by ``core/storescan``, the whole
   history while ``privacy.store.scan: false`` is present, and published
   only when the screen passed, which ``store push`` and push after landing
   (``push_after_landing``, no longer refused) run; a level's ``sync`` block
   read alone (``settings_of``), for a push run inside the store; where a
   store stands against its remote with nothing moved (``standing``), which
   ``store migrate`` reads before it writes into a store (ADR-014 D12,
   increment 7a)

   **Never does:** Resolve a conflict, or merge a file changed on both
   sides; run in a hook; push a commit the screen did not pass; scan
   (``storescan`` does); write the user level (``stores`` does); write a
   session record (``domains/session`` records ``store_pull``)
