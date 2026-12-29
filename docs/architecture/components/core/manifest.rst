``core/manifest``
=================

.. comp:: ``core/manifest``
   :id: COMP_CORE_MANIFEST
   :part_of: SUB_ENGINE

   **Owns:** Finding the project and its config levels (``Manifest.locate``, the only
   entry point, ADR-014 D2), and the questions asked of it
   (``is_project_root``, ``set_by_project``, and ``set_by_configuration``:
   a value set at the user, a store's or the repository's level, which arms
   a build, ADR-041 D1, :need:`DEC_ADR_041_I1`); parsing and validating the
   project manifest; merging profile defaults with per-rule overrides, and the
   user level's defaults below the project's own (ADR-014 D3, ruling 19),
   naming them (``user_level_values``); the ``docs.assess``,
   ``docs.onboarding`` and ``docs.adopt`` keys and their refusals,
   ``docs.adopt.source`` refused at the user level (ADR-016 D9, ruling 11); the
   ``records`` block, its refusals, and reading a ``store`` record's path keys
   against the store root (``RECORD_PATH_KEYS``, ``store_record_paths``,
   ADR-014 D1); resolving adapter selection; a coverage floor outside 0 to 100
   (ADR-017 D6); a ``methodology.gates.build_timeout`` that is not null or a
   positive number of seconds (ADR-041 D2); refusing a key it does not read, under ``agents``,
   ``guidelines`` and ``host`` alike; the one canonical spelling of a declared
   path (``project_relative``) that every rule comparing a target against a
   declaration goes through, and the one matcher of a canonical glob against a
   path (``glob_matches``); where the project's own level lives in its git
   tree (``Manifest.location``, a ``ManifestLocation``: the in-repo manifest,
   the store's ``invariant.yaml``, or the pointer alone) and what that file
   sets for this repository (``ManifestLocation.level``), which the base
   readers read instead of ``MANIFEST_RELPATH`` (ADR-014 D9, increment 4c-2);
   the ``targets`` block (ADR-041 D3, :need:`DEC_ADR_041_I3`): its refusals
   at load (``_validate_targets``), the declared targets in order
   (``Manifest.targets``, each a ``Target`` value object) and a leg's
   template filled as a command is (``Manifest.target_command``), and the
   refusal of a scheduled ``build.passes`` that no target's ``build`` holds;
   a target's ``device``, one placeholder ``vars`` or ``discover`` fills,
   refused at load when no leg template carries it, and which legs carry it
   (``Target.names_device``, ADR-041 D6, :need:`DEC_ADR_041_I6`);
   the ``steps`` section's refusals, asked of ``core/steps`` at load, a
   ``step.<name>`` id known once its step is declared, a step's level from
   its declaration below ``enforcement.rules`` (``rule_level``,
   ``rule_source``), and a step's command filled from ``vars`` and
   ``discover`` as a command is (``step_command``, ADR-021 D1, increment 1);
   the ``questionnaire`` block's refusals, asked of ``core/questionnaire`` at
   load (``overridden``, ADR-017 D11, :need:`DEC_ADR_017_I4`);
   the profile, levels and provenance as configured, before the
   environment's escapes (``configured``, ADR-021 D6, increment 3), the
   loosenings that carry no ruling (``unruled``), and the refusal of a
   ruling on a floored rule, asked of ``core/rulings`` at load; the ``queue``
   record and ``paths.queue``, ``records.queue`` taking ``records.backlog``'s
   value when no level sets it (``RECORD_FOLLOWS``, :need:`DEC_ADR_027_D10`);
   which records an in-repo project may keep in a data store
   (``DATA_STORE_RECORDS``, the queue alone, :need:`DEC_ADR_035_D4`), the
   refusal of any other ``store`` record in an in-repo manifest, and the
   data store's lookup at load, asked of ``core/stores`` only when such a
   record names one, through the user level by identity, refused unless the
   store lists the identity with an empty block, no level layered from it
   (``Manifest.data_store``, a ``StoreLink``, setting ``store_root`` while
   ``Manifest.store`` stays ``None``; :need:`DEC_ADR_035_D5`), and the
   records a clone without it cannot read (``unavailable_records``, the
   reason and the link command, :need:`DEC_ADR_035_D12`, increment 1);
   the ``oracle.chain`` keys and their refusals (:need:`DEC_ADR_027_D12`;
   ``daily_cap`` (null since ADR-038, no cap), ``prompt`` with the shipped
   default prompts, :need:`DEC_ADR_027_D19`, ``bind_wait`` and
   ``DEFAULT_CONTINUE_PROMPT``, :need:`DEC_ADR_038_I1`, ``SORT_NOTES_PROMPT``, the first
   prompt of "Sort your notes", no setting, :need:`DEC_ADR_045_I24B`, ``kill_after``,
   :need:`DEC_ADR_042_D2`, ``failover``, :need:`DEC_ADR_042_D10`, ``common_files``,
   :need:`DEC_ADR_046_D3`); the files every change is judged by (``policy_files``,
   :need:`DEC_ADR_046_I3`); ``host.window_model`` and
   ``host.forbidden_models`` and their refusals, each null for the host
   adapter's default (:need:`DEC_ADR_030_D2`); ``host.window_effort`` and
   ``host.tier_effort`` and their refusals of a wrong shape, each null for the
   host adapter's default (:need:`DEC_ADR_039_D1`, :need:`DEC_ADR_039_I1`);
   the agents defaults: ``guideline-judge`` in ``agents.library`` and
   ``agents.roles.judge`` empty, so the judge is installed everywhere and
   armed only where a level sets the role (:need:`DEC_ADR_040_I2`);
   ``oracle.reviews.days`` (default 14, a whole number of at least 1), the
   Recent reviews window (:need:`DEC_ADR_040_I3`)

   ``oracle.questions`` and its seven keys, checked at load
   (:need:`DEC_ADR_045_I8`); ``with_level``, the same project with one level's
   text in place of what that level holds, validated as a load is, and ``over``,
   the same over other levels; ``floored``, each check no level may lower, with
   why in one plain sentence; ``accepted_keys``, every key a project's level may
   hold (:need:`DEC_ADR_045_I17`)

   **Never does:** Read state; run commands; interpret a ``host.tier_map``
   value, or hold a list of model names or effort levels

**A project is resolved each time it is asked for,** from its files as they are then. What a file says is parsed once for as long as it says the same
(:need:`COMP_CORE_YAMLREAD`), which is most of what a resolving costs. So no copy of a resolved project is kept, and nobody has to know all that one is made of.

``docs.levels`` is null for the template's eight, or a list that replaces them whole
(``core/levels.level_problems`` refuses a bad one). ``docs.pages.max_lines`` is a whole number of at least 1,
or null for no limit; ``true`` is refused. ``docs.assess.checks`` takes ``size`` and ``levels`` as well, both on
by default (:need:`DEC_ADR_047_D1`, :need:`DEC_ADR_047_D3`).
