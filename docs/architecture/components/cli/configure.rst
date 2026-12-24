``cli/commands/configure``
==========================

.. comp:: ``cli/commands/configure``
   :id: COMP_CLI_CONFIGURE
   :part_of: SUB_COMMAND_LINE

   **Owns:** a questionnaire run (ADR-017 D2, D3): asking the catalogue's
   questions through a ``Prompter`` and handing the answers to
   ``core/questionnaire``'s write plan. Since increment 3
   (:need:`DEC_ADR_017_I3`): scripted answers applied as given answers, the
   ``Defaults`` prompter for a run that may not ask, ``invariant
   configure``'s run (``run``: the level, the sections, its docs offers) and
   a plan's writes through the level writers (``apply``: ``core/home`` for
   the user level, ``core/stores`` for the store's two levels and the repo
   manifest), held files collected for ``settings_by_hand``. Since
   increment 4 (:need:`DEC_ADR_017_I4`): the advanced question
   (``ask_advanced``), the review of where each answer goes and the move of
   one to another level (``review``, ``Asked.move``), questions a run leaves
   to another step said and not asked (``ask_sections``' ``skip``), and the
   ``store`` step naming the one placement (``store_step``). It is the
   ``configure`` plug-in (ADR-017 ruling 14): ``__init__`` is its entry,
   the only module ``cli/main.py`` imports, over ``asking``, ``writes`` and
   ``command``; ``init`` requires it.

   It is handed ``allow``, which answers the write plan once the user allowed what
   is locked in it (``cli/setting_allowing``), and is told when it is written
   (:need:`DEC_ADR_045_I17`)

   **Never does:** decide a default or a level; ``core/questionnaire`` does.
   Emit, or register its parser: the composition root does.

``CCONFIG`` is the ``configure`` plug-in, ``cli/commands/configure`` (``cli/configure`` until ADR-017 increment 3): it asks a run through ``CPROMPTS``, the level
(``ask_level``) and then the sections in catalogue order (``ask_sections``),
each entry re-resolved after the answers before it (``resolve_entry``), the
``commands`` step as one table and "change any?", and a step its caller
handles, ``docs``, handed in as a callable. A flag already given (``--profile``,
``--ecosystem``) is an answer checked like a typed one. Nothing is written
while asking; ``write_user`` applies the user level's share of the plan through
``core/home.write_user_defaults`` (``CCONFIG --> CHOME``), which keeps the
comment rule the store and repo writers keep and reaches ``core/stores``' write
pieces at call time (``CHOME -.-> CSTORES``, dotted: ``core/stores`` imports
``core/home`` at load). ``init`` (``CLI --> CCONFIG``) drives it, asks the home first (ADR-020
D4: ``home:location`` and the store step, in ``cli/main``), then the level,
offered as the home has them (``ask_level``'s ``exclude``: under the store
home, no ``repo``), then the docs step through ``CONBOARD`` at its place
among the core sections, and writes everything after the last answer: the
home's store first (``CONBOARD``'s ``place_store``, from the store as
planned, ``_PlannedStore``, which every question was asked over), the user
level, then the manifest under the ``repo`` home, whose body carries the repo
level's answers.

**Built (ADR-017, increments 3 and 4; :need:`DEC_ADR_017_I3`,
:need:`DEC_ADR_017_I4`).** ``invariant configure`` and the scripted flags
(D7, D8) reuse ``CCONFIG``. The catalogue a run asks is
``core/questionnaire.catalogue(manifest)``: the shipped one with the levels'
``questionnaire`` block applied (``overridden``, D11). ``MANIFEST -.-> CQUEST``
is ``validate`` calling that same function at load, imported at call time
(``core/questionnaire`` imports ``core/manifest`` at load), so a level's
block that would be refused by a run is refused when the manifest loads,
and a question over ``docs.format`` with it (ADR-018 D11). ``CCONFIG`` asks
the advanced step after the core sections, "Configure advanced settings?"
(``ask_advanced``), then the review of where each answer goes
(``review``, over ``core/questionnaire.placed``): every answer that will be
written with its level, and any one moved to another level, re-routed by
``route`` and validated again (D3.3). The ``store`` step (``store_step``)
names the one placement, the home's store; ``init``'s records section
leaves the docs project's records to the docs step, and the record
locations follow the home.
