``domains/docs``
================

.. comp:: ``domains/docs``
   :id: COMP_DOMAINS_DOCS
   :part_of: SUB_USE_CASES

   the architecture docs assessment (ADR-016 D1, D2, increment
   1), and adopting existing documentation (D7, D8, increment 4). Not an FSM. ``assess(manifest)`` returns an ``Assessment``: the gaps by
   check (``Gap``), the source areas (``Area``) from the adapter's
   ``source_areas``, from globs or from a declared list less ``exclude``, the
   documents read in sorted order, and a digest of every input; rendered as
   text or as JSON. The assessment is read-only: it writes nothing, and a check set off is
   absent and says so. ``plan_deliverables(assessment)`` (increment 2) is the
   all-at-once plan's lines: a missing-sections line first, then ``Document <area>`` per unnamed area; recording them is ``cli/onboarding``'s.
   ``owning_area(areas, path)`` (increment 3) places a project-relative file in
   the most specific area holding it, and ``Assessment.unnamed()`` and
   ``doc_for(area)`` say which areas no doc names and where one could be
   written; ``docs.area_documented`` reads all three. Adoption (increment 4,
   D7, D8) is its one write: ``plan_adoption`` answers an ``Adoption`` (the
   settings, the files, what a forced re-copy overwrites and the copies it
   keeps) or refuses; ``copy_adoption`` copies and writes the receipt,
   ``.invariant-adoption.yaml``, in the docs location; ``adoption_drift`` reads
   the receipt back into a ``Drift``, or ``None`` unless ``docs.adopt.mode`` is
   ``copy``. It writes no configuration: the CLI does. A decision record
   (ADR-018 D7, increment 5) is its fourth write: ``new_decision`` mints the
   next record page under ``<srcdir>/decisions/``, with a number from
   ``core/numbers`` (:need:`DEC_ADR_046_D11`), past every page there (read by
   ``core/docformat.rst_directives``) and past those of the other worktrees,
   and lists it in
   ``decisions/index.rst``'s toctree. The migration (D14, increment 6) is its
   fifth: ``migrate_adr`` and ``migrate_prose`` convert Markdown through
   ``core/mdconvert`` with the pandoc of the docs environment (``pandoc_of``,
   ``pandoc_call``), refuse a spent record number or an existing page before
   anything is written, and list each page in the nearest toctree; the
   Markdown is never deleted. For ``item migrate`` (ruling 20) it lends the
   same converter for item bodies, ``item_body_converter``, nested inside a
   directive, a link to an item's own file mapped to its need, and reads back
   where each construct left unconverted stands (``unconverted_in``); the
   work-item domain writes. The starter (D11) also writes the plan page
   from the empty queue (``core/queue.render_page``, ADR-032 increment 6),
   which its index's toctree names, and the
   guidelines ruleset with the mandate's two judgement rules where the
   project has none, taking its text and its parse from ``domains/guidelines``'
   ``fresh_defaults``, the adopt writer's (``DOCSD --> GDOM``, ADR-032
   increment 2), imported at call time. It writes it inside the docs project it starts,
   ``ruleset_location(<srcdir>)`` (ADR-020 D10), and names it in the
   starter's settings as ``guidelines.ruleset``. The default set's text,
   the shipped template filled with the configured ecosystems' source globs
   and the backlog's path and not yet stamped, is ``default_ruleset``: the
   one fill the starter writes from and the defaults merge
   (``domains/guidelines``' ``merge_defaults``) is handed
   (:need:`DEC_ADR_032_I1B`); it takes in the sections and rules of each
   ecosystem set a configured ecosystem brings (``ecosystem_sets``, the
   sets ``data/scaffold`` ships, read as data, :need:`DEC_ADR_041_I6`), and
   ``ecosystem_set_rules`` names those rules, which ``doctor`` says are not
   judged without a ruleset. Over a ``conf.py`` already
   there it writes nothing, and where that ``conf.py`` loads
   ``sphinx_needs`` its refusal is the adoption note of a hand-built docs
   project (BUG_128, :need:`DEC_ADR_018_B128`): adopted as it stands with
   ``docs.format: sphinx``, its vocabulary described in
   ``docs.needs.types``, ``decision_statuses`` and ``require_links``, never
   derived, with the directives its ``needs_types`` declares beyond the
   configured types; ``adoption_note`` gives the same where ``paths.docs``
   already exists inside such a project and the configuration is not
   ``docs.format: sphinx``. A new project's docs project is ``STARTER_SRCDIR``,
   ``invariant-docs/``, with ``STARTER_DOCS`` its ``paths.docs`` (ADR-020 D8),
   and ``refused_srcdir`` names the content folder, one of the ``sphinx``
   adapter's ``HOMES``, a ``paths.docs`` would make its source directory.
   The docs environment (ADR-018 D4) is another write: ``sync_venv`` fills
   ``<srcdir>/.venv`` through uv, syncing a file ``fully_pinned`` reads as
   every package pinned with ``==`` as written and resolving any other into
   the environment's lock first, then refuses an environment ``uv pip check``
   or ``sphinx-build --version`` fails, and only then records the
   requirements hash ``venv_state`` reads (BUG_124,
   :need:`DEC_ADR_018_B124`).

``DOCSD`` is ``domains/docs``, the assessment of the architecture docs (ADR-016
D1 to D3, increment 1). It is not an FSM, like ``stats``: ``assess`` reads the
docs at the resolved ``paths.docs`` and returns their gaps by check
(``sections``, ``areas``, ``links``) with a digest of every input, and writes
nothing; only adoption writes (below). ``DOCSD --> CDOCFMT`` is how it reads a doc: ``core/docformat`` holds
one reader per ``docs.format`` (markdown, and rST as ``sphinx``, built in ADR-018
increment 2), pure, answering headings and links with their lines; a format
with no reader is "not assessable", never a pass. An rST link that names a
Sphinx document without its suffix (a ``:doc:`` target, a ``toctree`` entry)
resolves to the file with any suffix the reader reads. ``DOCSD --> adapters`` is the ``source_areas`` hook
(D2), which takes the tracked files as a parameter because an adapter asks
git nothing, so ``DOCSD --> GIT`` is ``tracked_files``. ``CLI --> DOCSD`` is
``invariant docs assess``, and ``invariant docs adopt`` (D7, D8, increment
4), the one route by which the domain writes: ``plan_adoption`` decides what
an adoption in place or by copy would do and refuses what it must,
``copy_adoption`` copies into the docs location and writes the receipt
``.invariant-adoption.yaml`` there (never the original), and
``adoption_drift`` names each original file moved since, for ``docs assess``
and ``doctor``'s ``docs adoption`` row alike. The settings it decides are
written by the CLI at the project's own level, through ``core/stores``
(``CLI --> CSTORES``): ``write_repo_settings`` for the in-repo manifest,
``write_store_settings`` for this repository's block in its store; both
refuse to rewrite a file holding comments. ``doctor``'s ``docs assessment`` row asks the rule
``docs.assessment`` directly, and the rule asks the domain: ``RULES -.-> DOCSD`` points up, against the dependency rule below, and is drawn dotted
because the import is made at call time inside the rule, exactly as the
memory rules have long imported ``domains/memorystore``. ADR-016 draws this
arrow (``RULES --> DOCS``). No machine names that rule. The one pipeline
route into the domain is ``docs.area_documented`` (ADR-016 D6, increment 3),
injected at the landing only under ``docs.onboarding: incremental``: it asks
the domain for the assessment of the session's tree and for the area each
touched source file lies in, through the same dotted arrow.

The docs project (ADR-018 increment 3) adds ``CNEEDS``, ``core/needs``. ``CLI --> DOCSD`` gains ``invariant docs venv [--check]``, which creates or re-syncs
``<srcdir>/.venv`` with ``uv`` from the pinned ``requirements.txt`` and records the
file's hash in the environment, and ``invariant docs build``, which runs that
environment's own ``sphinx-build -E -W --keep-going -n -b html -D needs_build_json=1 <srcdir> <state>/docs/build/html`` and writes the record
(``DOCSD --> CNEEDS``) under the state root for the source tree's digest, with
the run read by the ``sphinx`` adapter's ``diagnostics`` (``DOCSD --> SPHINX``), the
one reading of a Sphinx run. ``RULES --> CNEEDS`` is the two landing gates,
``docs.builds_strict`` and ``docs.needs_traceable``: they compute the digest of
the session's tree, or of the store's main checkout for a docs project kept
in a store (``docs_store_root``, BUG_123), read the record from the project's
state root and, when green, its ``needs.json``, and
run nothing, so ``pipeline gates`` and the oracle's gate cache can ask them.
The docs starter (ADR-018 D11, increment 4) is the domain's third write.
``CLI --> DOCSD`` gains ``init``'s ``plan_starter``, ``write_starter`` and
``sync_venv``: ``plan_starter`` reads the configuration being written for its
need types, its assessment sections and the source areas (``DOCSD --> adapters``), fills the templates (``DOCSD --> SCAFFOLD``), renders the three
generated guidelines pages (the checklist, the rules and the pattern
catalogue) from the starter's ruleset through ``core/guidelines``' pure
renderers (``DOCSD --> CGUIDE``), and refuses, writing nothing, where the
source directory would be the root, already holds a ``conf.py``, or holds a file
the starter would write. The starter's ruleset is ADR-032's default set
(increment 1a): the four layers with empty ``paths``, the five ``solid.*``
rules, ``patterns.named-or-declined``, ``docs.design-before-code`` and the
mandate's two rules, each stamped with its ``origin`` (``origin_digest``), and
the catalogue copied beside it. Since ADR-032 increment 2 the starter takes
both from ``domains/guidelines``' ``fresh_defaults``, the writer ``guidelines
adopt`` uses for a project with no ruleset (``DOCSD --> GDOM``), so ``init``
and ``adopt`` write one text; ``domains/guidelines`` imports no other domain,
so the arrow makes no cycle. The rules' ``applies_to`` is the configured
ecosystems' adapters' ``source_globs`` (``**`` where none answers), and the
plugins block's kit ``tests`` part their ``test_globs`` (``default_test_globs``,
empty where none answers; :need:`DEC_ADR_033_I1`).
The assessment's ``areas`` check reads, in a
sphinx-needs project, only the title and content of each ``element`` need,
found by ``core/docformat``'s ``rst_directives``.
The default of ``docs.needs.srcdir``, the increment-2 rule, is
``core/needs.default_srcdir``. It lived in the ``sphinx`` adapter while the
adapter's detection read it against the default ``paths.docs``; since ADR-020
D8 (increment 1) detection skips the source directory the engine resolved
instead, handed to every adapter as ``docs_srcdir`` when it is made
(``adapters.get_adapter``, ``adapters.detect``), so the rule lives with the
key it defaults and the ``CNEEDS --> SPHINX`` arrow is gone. An adapter still
imports nothing from the engine: ``init`` (``CLI --> CNEEDS``), a pipeline's
test run (``PIPELINE --> CNEEDS``) and the sweep (``SWEEPD --> CNEEDS``) resolve
the directory with ``srcdir_of`` and hand it down, and an adapter told nothing
skips nothing, never a fixed ``docs/``. ``MANIFEST -.-> CNEEDS`` is dotted for the reason
``RULES -.-> DOCSD`` is: ``core/manifest`` asks ``core/needs`` to check the
``docs.needs`` block at load, through an import made at call time, because
``core/needs`` reads ``project_relative`` back from the manifest
(``CNEEDS -.-> MANIFEST``, also made at call time). Neither module imports the
other at import time, so the pair is no import cycle.

The migration (ADR-018 D14, increment 6) adds ``CMDCONV``, ``core/mdconvert``.
``CLI --> DOCSD`` gains ``docs migrate adr`` and ``docs migrate prose``, and
``DOCSD --> CMDCONV`` is the conversion: the domain finds the pandoc that
``pypandoc_binary`` installs in the docs environment, as it finds that
environment's ``sphinx-build``, and hands it to ``core/mdconvert`` as a
callable, with the ``link(url)`` callable that knows the docs project's
pages. So the module itself runs nothing and reads no file. ``item migrate``
rides the existing ``CLI --> WORKITEM`` arrow, and the existing ``WORKITEM --> ITEMS`` now also carries ``STORES``, the backends by name, and ``differences``,
the read-back. The new ``WORKITEM --> CNEEDS`` is the default target, the docs
project's items page. ADR-018 ruling 20 adds ``WORKITEM --> DOCSD``: where the
two backends' body formats differ (``core/items``' ``body_format``), the domain
asks ``domains/docs`` for ``item_body_converter``, the docs project's pandoc and
link rules wrapped around ``core/mdconvert.convert_prose``, and for
``unconverted_in``, the line of each construct the conversion left in the
staged store. The docs domain owns "Markdown into the docs project", so the
work-item domain borrows it rather than holding a second converter, as the
sweep borrows ``workitem`` and ``pipeline`` (``SWEEPD --> WORKITEM``). The import
is made at load: ``domains/docs`` imports no domain at load (its one
arrow to a domain, ``DOCSD --> GDOM``, is imported at call time), so there
is no cycle.

**The assessment has five checks** (:need:`DEC_ADR_047_D3`). ``size`` names each page of the docs project over
the limit, the longest first, in every project, also before its split. ``levels`` names a required level with
no page, an architecture page on no level and a level folder with no index, or says in one line that the
template is not in use yet. Both judge through ``core/pagecheck``. The doctor row names three gaps of each and
counts the rest.

**The starter** (:need:`DEC_ADR_047_D4`) writes the way in, the system's page and, for the source areas
found, the components' index with a page each, from the patterns in ``data/scaffold/sphinx/levels``.
``level_pattern``, ``index_pattern`` and ``level_type`` give the page command the same patterns, and
``with_level_rows`` adds a level to the way in with its first page. The theme is written through
``domains/doctheme``, and ``conf_extensions`` is the one reader of what a ``conf.py`` loads.
