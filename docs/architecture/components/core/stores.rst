``core/stores``
===============

.. comp:: ``core/stores``
   :id: COMP_CORE_STORES
   :part_of: SUB_ENGINE

   **Owns:** Stores (ADR-014 D2): the pointer (``read_pointer``, which refuses a policy
   key), which store a repo names (``find_store``: the pointer, then the user
   level by identity, then by local ID, ``StoreLink``), the store's levels
   (``store_levels``, ``read_store_manifest``), refused unless ``store.repos``
   lists the repo; a named store whose folder is absent refused as
   ``StoreAbsent``, a ``ManifestError`` its callers may tell apart (an
   in-repo project's data store reads it as not on this machine,
   :need:`DEC_ADR_035_D12`); naming under ruling 14 with its collision fallback
   (``plan_store_path``); the store ``init``'s store home creates or links,
   planned without a write (``plan_home_store``, ``HomeStore``, ADR-020 D1); and the link's writes, the user level's ``repos:``
   entry, ``invariant.id`` and the linked-identity index (``link_repo``,
   ``update_link``, ``init_store``); merging settings into a store's own level
   or one repository's block (``write_store_settings``, ADR-016 D4), refused
   for a repository the store does not list, and never rewriting a file that
   holds a comment: it answers the block to add by hand instead
   (``StoreWrite``, ``by_hand_block``); the same rule for an in-repo manifest
   (``write_repo_settings``, ADR-016 D7), which may append a block of its own
   to a commented file when it sets none of that block's top-level keys and the
   result reads back as the merge; ``init``'s own comment (``INIT_COMMENT``,
   shared with ``init``'s body) counting as none, the file rewritten merged and
   the comment put back (ADR-017 ruling 9); a dotted key removed from a level
   (``without``, ruling 12); the store a path lies in, read without a
   subprocess (``store_root_of``, ADR-014 D5, increment 4b), which the hook
   asks of a path no project claims; a pointer naming a remote, found through
   the user level's entry ``store clone`` registers, and a named store absent
   from this machine refused naming the ``store clone`` command (ADR-014 D7,
   increment 5a); ``store clone``'s registration of every repository a store
   serves (``register_repos``), all or nothing, refused naming an identity
   linked to another store; the link's inverse (``unlink_repo``, ADR-014
   D12, increment 7b), removing only an entry that names the given store;
   since ADR-035 increment 2 (:need:`DEC_ADR_035_I2`), ``commit_paths``:
   exactly the paths it is handed, staged by pathspec and committed in the
   store's main checkout through ``core/git`` with the store's hooks run
   (never ``--no-verify``), nothing when none of them changed, and the reason
   as a value, never raised, when git refuses; since ADR-036
   (:need:`DEC_ADR_036_D2`) it refuses a path outside the store and hands
   the rest to ``core/git.commit_changed``

   ``store.docs_lock`` is checked here at load through
   ``core/doclock.parse_docs_lock``, so an overlapping area is refused before
   any session takes a unit (ADR-014 D5, increment 4a)

   **Never does:** Merge levels into a configuration (``manifest`` does);
   clone, pull or push a store (``storesync`` does); know a host; hold the
   docs lock (``doclock`` does)

**Built (:need:`ADR-020 <DEC_ADR_020>` increment 3, the switch;
:need:`DEC_ADR_020_I3`).** ``init`` plans the store home before it writes:
``CLI --> CSTORES`` is ``plan_home_store``, which names the store it would
create or link, writing nothing, so a dry run names it and a refusal comes
first; ``CLI --> CSTOREMIG`` reads ``STORE_HOME_RECORDS``, the store
project's ``records`` that ``store migrate --to store`` makes too, and
``conf_readers``, the one reading of a root ``conf.py`` that would read
``invariant-docs/``, for the repository home not offered and for
``doctor``'s ``docs folder`` row. ``doctor``'s ``config home`` row reads
``find_store`` and ``read_pointer`` for a second home and ``marker_note``
for a half-landed move. The questionnaire's prompter comes from its
own seam, ``_questionnaire_prompter``, beside ``_init_prompter``, which answers
the docs step; both answer by ``prompts.interactive``.
