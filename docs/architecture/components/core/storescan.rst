``core/storescan``
==================

.. comp:: ``core/storescan``
   :id: COMP_CORE_STORESCAN
   :part_of: SUB_ENGINE

   **Owns:** A store's privacy screen (ADR-014 D8, increment 6): the store's
   own ``privacy`` block, at the top level of its ``invariant.yaml``, read as
   a commit (``screen_at``), the index (``screen_staged``) or the working
   tree (``screen_now``) holds it, with its scope defaulting to ``all`` and
   spelled store-relative (``StoreScreen``); ``privacy.store`` checked
   (``check_store_key``); the scans: each commit's content in scope and its
   message (``scan_commits``), the staged content (``scan_staged``), a
   message about to be written (``scan_message``), and what they found
   (``Screened``), an unreadable answer always a refusal, each message read
   with the host's attribution trailers it is handed, as ``core/privacy``'s
   ``scan_message`` reads them (ADR-024 D5); the commits a push
   publishes (``outgoing``), and the ``pre-push`` hook's reading of its refs
   (``pre_push``); the relaxation of ruling 10, honoured only while the store
   has no remote (``relaxation``, ``Relaxation``); the git hooks, their body,
   install through the store's local ``core.hooksPath`` and check
   (``hook_script``, ``install_hooks``, ``hooks_state``)

   **Never does:** Reach a network or push (``storesync`` pushes); decide what
   a finding means for a command (its caller refuses); overwrite a local
   ``core.hooksPath`` naming somewhere else; read the repository's privacy
   block for a store path; know any host's trailer, which reaches it only as
   an argument
