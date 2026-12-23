``core/storemigrate``
=====================

.. comp:: ``core/storemigrate``
   :id: COMP_CORE_STOREMIGRATE
   :part_of: SUB_ENGINE

   **Owns:** Moving a project's records between its repository and a store
   (ADR-014 D12, increments 7a and 7b; ADR-020 D3): which records move and the paths
   they cover, the docs project's folder moved whole and a record whose path
   is absolute or outside the repository kept ``repo`` and named
   (``records_to_move``, ``docs_project``); the plan of ``--to store`` with
   the store's block, the manifest's own keys and ``records``, and every
   refusal, each named and none written (``plan_to_store``, ``ToStorePlan``,
   ``MigrateRefused``, exit 2): below the top level, outside a project, from a
   linked worktree, a store project, a manifest not committed or changed, a
   detached head, uncommitted changes on a path it would change, a docs
   project in a content folder (ADR-020 D8), a store that already lists the
   repository or a link elsewhere, a target path already in the store, a
   store file holding comments, a store behind or diverged, and a docs-lock
   unit another session holds; the history of paths carried onto another
   home's branch with the same relative paths, a fast-export stream re-aimed
   at a temporary ref with every ``data`` length honoured (``retarget``,
   ``transfer``); the store leg's configuration (``write_store``,
   ``commit_store``) and the repository leg's commit (``remove_from_repo``);
   the marker in the state root naming the migrating session and its
   worktree (``read_marker``, ``write_marker``, ``clear_marker``,
   ``marker_note``). Increment 7b, ``--to repo``: the placement checks
   shared by both directions (``_placed``); the records kept in the store
   and their store-relative roots (``records_to_repo``); the in-repo
   manifest that resolves what the store resolves, the store's own level
   overlaid by this repository's block less ``store``, ``records`` and the
   keys only a store project may set (``materialise``, ``STORE_ONLY``); the
   plan and its refusals (``plan_to_repo``, ``ToRepoPlan``): an in-repo
   project, the docs project a content folder or read by a ``conf.py`` at
   or above it that does not exclude it, uncommitted changes in the store's
   paths or its ``invariant.yaml``, comments there, a target path already in
   the repository, a wiring path git would not overwrite, an uncommitted
   pointer, a record another repository of the store shares, a docs-lock
   unit another session holds, and a store behind or diverged; the
   repository leg (``lay_repo_leg``, ``commit_repo_leg``, the pointer
   removed) and the store leg (``remove_from_store``). ADR-035 increment 3,
   ``--to store --records queue`` (:need:`DEC_ADR_035_I3`): the plan and its
   refusals (``plan_queue_to_store``, ``QueueToStorePlan``, or
   ``QueueAlreadyMoved`` when the own level already sets
   ``records.queue: store``): a store project (naming IDEA_053), a record
   outside ``DATA_STORE_RECORDS``, the own level not committed or changed, a
   queue file not tracked at HEAD, a target store listing the repository with
   settings or a home, a link elsewhere, a store behind or diverged, an
   unmarked ``plan.rst`` in the store, a move under way; the own level's
   ``records.queue: store`` as a line edit read back before use
   (``with_record_location``); the docs index without the starter's
   ``plan`` line (``without_starter_plan``), each file read at HEAD byte for
   byte (``core/git.blob_at``, never the stripped ``file_at``), so the edit
   keeps every byte outside its lines, the file's last newline included
   (:need:`DEC_ADR_035_I5`); the data store's
   ``invariant.yaml`` written and committed (``write_data_store``,
   ``commit_data_store``) and the repository leg's commit
   (``remove_queue_from_repo``). ADR-035 increment 4, the carry at the
   merge (:need:`DEC_ADR_035_I4`, ``carry_queue``, answering ``Carried``
   or raising ``CarryRefused`` with its step): the history of the roots from
   the base (``transfer``, only the commits since an earlier carry where its
   commits are still on both branches), the working bytes written and
   committed in the store (``core/stores.commit_paths``, ``Queue: carried
   over at the move``), the copy checked (``queue_differences``: the digest,
   ids and states in order, ``next``, ``mirrored``, unknown keys), the main
   checkout's working changes discarded; on a failure at any of the four,
   the store's branch and its copy of the roots put back to the commit
   before (``_undo``) and the working bytes held written back where step 4
   had removed them (``restore_working``, which the CLI also asks after a
   failed fast-forward); the page carried only where it lies beside the
   queue (``carry_rels``)

   **Never does:** Know a host or a session (the CLI sequences both); pull,
   push or replay a store (``storesync`` does); rewrite a path, merge a
   folder or write over a file; rewrite the repository's existing history;
   change a store's own level, which other repositories read
