``core/home``
=============

.. comp:: ``core/home``
   :id: COMP_CORE_HOME
   :part_of: SUB_ENGINE

   **Owns:** The user's home for invariant, ``$INVARIANT_HOME`` else ``~/.invariant``
   (``invariant_home``, which the oracle's ``oracle_home`` asks); the user
   level of the configuration, ``config.yaml`` (``load_user_config``,
   ``UserConfig``): its ``defaults``, its ``repos`` map, its
   ``store_naming`` and its ``chain`` block (``machine_cap``, the machine's
   own chain limit, :need:`DEC_ADR_027_D16`), each shape refused naming the
   file, and so is a file that is no text; a path spelled for a
   provenance label (``display_path``) (ADR-014 D3); writing the user level's
   ``defaults:`` (``write_user_defaults``, ADR-017 D5), merged, a key removed
   with its emptied parents, every other key kept, and never rewriting a file
   holding a comment: it answers the block to add by hand instead

   Since ADR-037 increment 1 (:need:`DEC_ADR_037_D2`): the ``signing`` block
   (``signers``, each ``{name, key_id, public_key, rp_id, added}``, and
   ``wait_minutes``), read and checked into ``UserConfig.signing``, and
   ``add_signer``, which appends one signer under the same comment rule.
   Since increment 3 (:need:`DEC_ADR_037_D13`): ``signing.revoked``, each
   ``{key_id, revoked}``, read and checked (a key both a signer and revoked
   is refused); ``revoked_of``; ``revoke_signer``, which moves a key from
   the signers to the revoked list under the same rule; and ``add_signer``
   refuses a revoked key or one registered already before it writes

   Since ADR-037 increment 7 (:need:`DEC_ADR_037_D22`):
   ``signing.minimum_model`` (one line of text) and ``signing.model_ladder``
   (distinct lines of text, lowest first), read and checked, and
   ``minimum_model_of`` and ``model_ladder_of``, each ``None`` when unset so
   the CLI takes the host adapter's

   Since ADR-046 increment 5 (:need:`DEC_ADR_046_D18`): ``heavy_turn_folder``,
   where ``core/heavyturn`` keeps the turn all projects share

   Since ADR-051 increment 1 (:need:`DEC_ADR_051_D12`): the ``storage`` block, four limits in whole GB
   (``warn_below``, ``starts_from``, ``runs_from``, ``tell_above``), read and checked; one that is under another it has to be over is
   refused naming both, a limit that is not set counting with its usual value. That refusal is a ``ManifestError`` of its own,
   ``LimitsCrossed``, which keeps both keys and what they hold, for whoever words it without the file. ``space_limits`` answers them as ``core/space``'s ``Limits``

   ``parse_user_config`` checks a text as the file's load would, for whoever
   writes the file; ``accepted_keys`` names every setting the user level holds
   (:need:`DEC_ADR_045_I17`)

   **Never does:** Merge a level into a configuration (``manifest`` does);
   write ``repos:`` (``stores`` does, for ``store link``); resolve a store

``MANIFEST --> CHOME`` is the user level of the configuration (ADR-014 D3,
increment 2): ``core/home`` reads ``~/.invariant/config.yaml``, and the manifest
merges its ``defaults`` below the project's own settings. ``OHOME --> CHOME``
keeps one resolution of the home directory: the oracle's ``oracle_home`` asks
``core/home``, because nothing in ``core/`` may import the oracle and the
manifest now needs the home too. ``core/identity`` (D4) is a repository's
identity, read from the git common directory's config without a subprocess;
its one write, ``invariant.id``, goes through ``core/git``. ``MANIFEST --> CSTORES`` is ``Manifest.locate`` (D2): at a git top level with no in-repo
manifest it asks ``core/stores`` for the repo's pointer and its store, and
for the store's levels, refused unless the store lists the repo. ``CLI --> CSTORES`` is ``invariant store init``, ``link`` and ``status``, and
``store clone``'s registration (``register_repos``, ADR-014 D7, increment 5a);
the write a link makes, the user level's ``repos:``, lives in
``core/stores`` beside the reads it must agree with (the linked-identity
index it once wrote for a user-level shim is gone with that shim, ADR-020 D9).
Since ADR-035 increment 2 (:need:`DEC_ADR_035_I2`) ``CLI --> CSTORES`` is
also ``commit_paths``, which the CLI wraps as the record committer it
injects into ``domains/queue`` for a queue in an in-repo project's data
store; ``CSTORES --> GIT`` gains the commit it makes there, by pathspec,
through ``core/git.commit_only``.
``CLI --> CSYNC`` is a store's sync (ADR-014 D7, increment 5a): session start,
resume and ``docs lock`` pull the store first, and ``store pull`` and ``store
clone`` are its commands. The release that lands a store's docs, ``docs
unlock`` and ``session merge``, pulls over the same arrow with the replay
(D6, increment 5b). ``core/storesync`` reaches a remote only through
``core/git``'s named writes, and the CLI, never a hook, calls it: a hook must
never wait on the network. ``core/storescan`` is the store's privacy screen
(ADR-014 D8, increment 6, :need:`DEC_ADR_014_I6`): the store's own
``privacy`` block read at a commit, the index or the working tree, the
commits a push publishes and their scan, the ``privacy.store.scan``
relaxation, and the git hooks it installs through the store's local
``core.hooksPath``. ``CSYNC --> CSCAN`` is the push (``store push``, and
push after landing from ``session merge``), which publishes only once every
outgoing commit passed; ``CLI --> CSCAN`` is ``store hook``, which those
hooks run, the install at ``store init``, ``link``, ``clone``, ``push`` and
``session start``, and ``doctor``'s ``store privacy`` row and its ``data
store`` row's hooks (:need:`DEC_ADR_035_D5`). ``RULES -->
CSCAN`` is ``privacy.clean`` spelling a store path against the store at the
edit, at a commit made in the store and at the review boundary, so the
existing gate covers a store edit in the turn it happens; ``RULES -.
CSTORES`` is ``store_root_of``, which names the store a path lies in.
``MANIFEST -. CSCAN`` refuses a ``privacy.store`` block at load. The screen
itself reaches no network: the hooks may call it. The oracle's existence
checks ask ``Manifest.is_project_root`` (D10), over the arrows from ``OINDEX``,
``OSCAN`` and ``OGATES`` to ``MANIFEST`` that already exist.
