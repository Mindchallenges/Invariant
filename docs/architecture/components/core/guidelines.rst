``core/guidelines``
===================

.. comp:: ``core/guidelines``
   :id: COMP_CORE_GUIDELINES
   :part_of: SUB_ENGINE

   **Owns:** The project's guidelines ruleset (ADR-012 D3): schema versions 1, 2
   and 3 (ADR-032 D2, increment 1a; ADR-033 D1, increment 1); a ``ruled``
   entry's optional fourth key, ``signed`` (``Ruling.signed``, read and
   written, :need:`DEC_ADR_037_D4`); the plugins
   block's model, validation and rendering and its semantic-version ranges
   (``PluginMap`` and its parts, ``SemVer``, ``SemverRange``,
   :need:`DEC_ADR_033_I1`), the block in the defaults merge, ``stamp_origins``
   and ``default_standings``; the import rules derived from a filled plugins
   map (:need:`DEC_ADR_033_I2`: ``plugins.host-imports-entry-only``,
   ``plugins.composition-root-entry-only`` and ``plugins.<id>.imports-declared``,
   each carrying a ``PluginRule`` that names what it was derived for, on the
   block's evidence: ``imports``, ``fitness`` with the block's ``test``, or
   judgement), the project's source globs and the tree's files the load is
   handed for them (a globbed composition root naming a plug-in's file is
   refused), the external plug-ins' import names (``import``, ruling 26,
   compared through ``package_key``), and the boundary lists' version-3
   ``except``; the structure rules derived from the same map
   (:need:`DEC_ADR_033_I3`: ``plugins.<id>.entry``, ``plugins.<id>.kit-<part>``,
   ``plugins.presence-registry``, ``plugins.tier-registry`` and
   ``plugins.<id>.namespace-<kind>``), the version-3 check kinds ``exists``
   and ``listed`` they use, a pattern check's derived-only ``key_prefix``,
   and ``anchored``, where a tree kind's finding sits; the removal proof
   (:need:`DEC_ADR_033_I4`): ``RemovalRun``, one run of the removal test (a
   mode, a plug-in, a build profile and its filled selector), the template
   filled per run (``fill_removal``), the whole matrix the map names
   (``removal_matrix``: each plug-in's ``absent`` and, unless essential,
   ``locked`` and, where another plug-in requires it, ``resolved``,
   ``empty``, every build profile with the implied ``all`` and
   ``none``), the runs a change owes (``removal_owed``, ``RemovalOwed``: the
   touched plug-ins and their transitive dependants, ``empty`` for touched
   host code, the SDK surface or the composition root, the edited profiles,
   ``edited_profiles`` against the base's map), the derived
   ``plugins.<id>.removal-test`` rule on the derived-only tree kind
   ``declared``, and the removal contract the rules page states (D15);
   a map entry's ``extends`` and a build profile's ``resolves``
   (:need:`DEC_ADR_033_D26`, :need:`DEC_ADR_033_D27`,
   :need:`DEC_ADR_033_I9`), the profile checks over them, the cascade
   through ``requires`` and ``extends`` together (``dependants_of``,
   ``extenders_of``) and the ``resolved`` removal run of each plug-in
   another requires (``is_required``, :need:`DEC_ADR_033_D28`); the
   user's rulings on the map and the SDK's rules (:need:`DEC_ADR_033_I5`):
   ``set_plugin_ruling``, the line edit that writes a map entry's
   ``essential`` or ``approved``, the block read by ``unruled_changes`` (an
   essential, an approval or a ``kit_skip`` part added without its own new
   ``ruled``, and an ``owner: user`` block narrowed without the block's),
   and the derived ``plugins.<id>.sdk-range`` and ``plugins.<id>.approved``
   (derived-only tree kinds ``ranged`` and ``approved``),
   ``plugins.sdk-semver`` (the derived-only kind ``semver`` over the compat
   test, or judgement without one) and ``plugins.flags-only-narrow``
   (judgement, where the flag port is named); the model
   (``Ruleset``, ``Section``, ``Guideline``, ``Check``, exceptions and
   amendments; in version 2 ``LayerMap`` and ``Layer``, ``Ruling``, ``Origin``,
   ``Catalogue`` and ``Pattern``), the layer map's validation and the direction
   rules derived from it (``layers.<id>-depends-inward``), the load notes
   (``Ruleset.notes``: a layer that maps no files), the ``owner``, ``ruled``
   and ``origin`` keys with D7's two load-time refusals, ``origin_digest`` and
   ``stamp_origins`` (a default rule's ``origin`` digest), the defaults
   merge (``merge_defaults``, ``DefaultsMerged``, ADR-032 increment 1b):
   a project's ruleset text with the default set's absent sections, rules,
   layer block (its ``paths`` filled from a given map) and ``catalogue``
   key appended and its version raised, every byte the project wrote kept,
   the added origins stamped, and the result refused unless it reads back
   as exactly the project's ruleset plus those additions, and the plugins
   block it adds filled from a given fill of the keys the defaults write
   empty, the map as block entries, its origin the shipped block's digest
   (``plugins``, ``DefaultsMerged.filled``, :need:`DEC_ADR_033_I7`); ADR-032
   increment 2's ruleset edits, each a line edit that keeps every other
   byte and is refused unless it reads back as the ruleset meant
   (``add_exception`` on a rule or a layer, ``set_severity`` with its
   ``ruled``, to ``warn`` or ``off``, ``retire_rule`` into ``retired``,
   ``replace_default`` of an updatable copy, ``RulesetEdit``; since
   ADR-043 increment 1, ``add_rules``, a project's own sections and rules
   appended as written, each rule with its ``ruled``, refused on an id the
   ruleset holds or a key the ruling writes, :need:`DEC_ADR_043_I1`); ADR-032 ruling
   13's paused rules (``severity: off``, held in ``Ruleset.paused``, which
   ``by_id`` skips and ``any_rule`` finds) and retired ones
   (``Ruleset.retired``, ``Retired``), a retired id held by the merge so it
   is never added back,
   the default set filled for a project with no ruleset (``fill_defaults``),
   each default's standing against the project's copy (``default_standings``,
   ``DefaultStanding``: current, updatable, diverged), and the changes to an
   ``owner: user`` rule or map no new ruling covers (``unruled_changes``),
   :need:`DEC_ADR_032_I2`; every ruling a ruleset holds, by where it sits
   (``rulings_in``), and whether a signed plan's ``entry`` holds a given
   ruling (``plan_holds_ruling``), :need:`DEC_ADR_037_I2`; the pattern
   catalogue's schema and validation and its page (``render_patterns``,
   ``PATTERNS_PAGE``), and ``covers`` (under ``applies_to``, outside
   ``exclude``); the validation that collects every problem and refuses the
   ruleset whole, the sub-schemas of all five check kinds and which engines
   this build accepts (``imports``, which needs an adapter, and ``fitness``,
   which needs none, with the layer map's ``evidence: fitness`` and its
   ``test``, ADR-032 increment 5), reading and validating the registry files a ``cochange``
   rule names (``Registry``), and the content hash (``digest_of``, twelve hex);
   the generated checklist's text in each ``docs.format``
   (``render_checklist``), its managed marker and reading one back
   (``split_managed``), a text under that marker for another page's renderer
   (``managed_text``) and how a file on disk stands against a fresh
   rendering (``managed_state``: new, current, stale, edited or unmanaged;
   the plan page's, ADR-032 increment 6); the rules as needs (ADR-018 D12, increment 4:
   ``render_rule_needs``, ``rule_need_id``, ``RULES_PAGE``), each rule one need
   of a given directive and prefix, its need-id links and amendments as
   ``decided_by``, both pages rendered from no ruleset too, as the docs starter
   writes them, and two rule ids that give one need id refused at load; the
   managed instruction-file block (``render_index_block``) and the oversight
   paragraph it carries after its header (``OVERSIGHT``, whose verdicts line
   is ``OVERSIGHT_ON_SUBMIT``, the one place its words live,
   :need:`DEC_ADR_040_D2`; the verdicts line's judged sentence
   ``OVERSIGHT_JUDGED``, and ``oversight(judged)``, the paragraph with or
   without it, :need:`DEC_ADR_040_I2`; the sentence that ends the verdicts
   line in every project, ``OVERSIGHT_OVERTURN``, :need:`DEC_ADR_040_I4`), its begin/end
   markers, finding the pairs and refusing a malformed one by line
   (``find_blocks``, ``BlockError``), the three-way state (``block_state``),
   and rewriting or appending one (``replace_block``, ``append_block``); the
   ratchet baseline's format (``BaselineEntry``, ``parse_baseline``,
   ``render_baseline``, and ``baseline_rule_problems`` against a ruleset,
   through ``baselined``: a pattern, ``exists``, ``listed`` or ``imports``
   boundary rule, never a ``fitness`` one, whose test keeps its own ratchet),
   refused whole by line (``BaselineError``); what a rule's findings depend on,
   compared structurally between two copies of it (``definition_of``, DN-6);
   ``parse`` takes a ``read`` callable for a ruleset read as a revision held
   it; the one reading of whether a file brings a rule into play (``matches``,
   ``path_exception``, ``meets``, A4's DN-3, moved here in A5 increment 1);
   phase-scoped selection (ADR-012 D7, A5 increment 1): the state roles each
   rule phase reaches (``ROLE_PHASES``, ``BUILD_PHASES``, ``phases_for``:
   design and always for a design state and for a state carrying none of the
   selection's roles, review, landing and always for a review state, nothing
   for a landing or abandon state, the union over several roles),
   ``select(ruleset, roles, paths)``, pure, filtering by ``meets`` with empty
   paths meaning no file filter, and ``render_selected``, the selected rules'
   full text through the checklist's own per-rule writer; the injected texts'
   plain data and pure renderers (the A5 ruling D8): the turn index
   (``TurnIndex``, ``render_turn_index``, A5.2) and what an edit carries
   (``AdvisedFinding``, ``EditAdvisory``, ``EditGuidelines``,
   ``render_advisory``, moved down from the host, and ``render_edit``, the
   findings then the statements under one cap, A5.3)

   Since ADR-037 increment 5: ``TurnIndex.pin_refused`` and
   ``pin_problem``, and ``render_turn_index``'s pin line naming only the
   rules a verdict is refused on (:need:`DEC_ADR_037_D16`)

   Since ADR-040 increment 2 (:need:`DEC_ADR_040_D7`,
   :need:`DEC_ADR_040_I2`): a rule's kind of fix, ``fix: design | local``
   (``FIX_KINDS``), optional in version 2 and 3 and refused naming both
   values; ``Guideline.fix`` as declared and ``Guideline.fix_kind``, the
   family default where none is (``DESIGN_FAMILIES``: ``layers``,
   ``solid``, ``patterns``, ``docs`` and ``plugins`` are design, every other
   family local), printed by the rule writer as ``- Fix:``; a ``design``
   fix made ``local`` on an ``owner: user`` rule read as a loosening by
   ``unruled_changes``; and the ``judge`` state role among
   ``ROLE_PHASES``, seeing what ``review`` sees

   Since ADR-041 increment 6 (:need:`DEC_ADR_041_D7`,
   :need:`DEC_ADR_041_I6`): the ``pattern`` kind's ``markers`` engine
   (``MARKERS``), a check's keys read by its engine (``regex``: ``in`` and
   ``match``; ``markers``: ``markers``, a list from ``MARKER_KINDS``,
   ``suppression``, ``coverage_ignore`` and ``update_goldens``), refused
   where no configured adapter offers ``markers``, never baselined
   (``baselined``) and never advised at an edit; the engine seam the user
   ruled on 2026-12-15 (:need:`DEC_ADR_041_I6`): ``Engine``, one engine of
   a ``pattern`` or ``boundary`` check as a strategy
   (``patterns.rst#gof.strategy``) carrying its keys, its ``read``, the
   adapter question it ``needs`` and its ``unoffered`` refusal, its
   ``summary``, ``unbaselined`` and ``advised_at_edit``; ``ENGINES``, the
   table of them (``regex``, ``markers``, ``imports``, ``fitness``; a table
   is data, so no catalogue pattern), ``engine_of`` and ``engines_of``.
   The reader's ``engine_check``, ``_check_summary``, ``baselined`` and
   ``baseline_rule_problems`` ask the descriptor and branch on no engine's
   name, so a new engine is one entry in that table.

   ``amend_rules``, pure: a ruleset's text with the rules a file names reworded,
   widened or both, every other byte kept, and the request's entry with the old
   words above the new ones; the presence registry read as one file or a list of
   them (``PluginMap.registry``) (:need:`DEC_ADR_045_I1`)

   What follows when a finding is let through (:need:`DEC_ADR_044_D3`): each ``Engine`` declares its
   ``returns``, and each other kind its own in ``KIND_RETURNS``, by its form or its scope where that
   decides; ``returns_of(rule)`` reads either, and a kind that declares none stops the module from
   loading. Why the user's rulings on a rule are refused (:need:`DEC_ADR_044_I1`):
   ``exception_refusal``, ``lowering_refusal`` and ``removal_refusal``, each a ``Refusal`` or none,
   which the commands and ``core/blocked`` ask alike; and beside them ``raising_refusal``, why a rule does not hold harder, and
   ``amending_refusal``, why its words and places are not changed (:need:`DEC_ADR_045_I19B`)

   ``set_severity``, a rule's or the layer map's severity with the ruling on it, lower or higher, every other byte kept; ``REMOVING``, what can go wrong when a rule is removed; ``YOUR_OWN``, the topic a rule goes into that a person wrote in the app; and in
   ``amend_rules`` the keys ``places``, a rule's whole list with what goes and what comes named in the entry, and ``own_words`` (:need:`DEC_ADR_045_I19B`)

   **Never does:** Import ``core/rules`` (the registered ids are a parameter);
   evaluate a check; write a file (``domains/guidelines`` does), or decide
   where one goes (``core/rules``' render plan does); decide where the ruleset
   lives (the manifest says, and ``core/rules`` reads it)

``CGUIDE`` is the guidelines ruleset (IDEA_031 A2, ADR-012 D3): a project's
coding guidelines as one YAML file, named by the manifest's
``guidelines.ruleset`` and read from that key alone by every reader (the
gates, the pin, render, ``show``, ``doctor``, the instruction-file block).
Its documented place is inside the docs project, ``ruleset_location``:
``<docs project>/guidelines/ruleset.yaml``, so
``invariant-docs/guidelines/ruleset.yaml`` for a new project, which ``init``
writes into ``guidelines.ruleset`` explicitly (:need:`DEC_ADR_020_D10`), and
``docs/guidelines/ruleset.yaml`` for invariant and any project whose docs
project is ``docs/`` (ADR-012 ruling 1). The docs project's folder is
``core/needs.docs_folder``: the resolved ``docs.needs.srcdir``, else the folder
above ``paths.docs``. That place is never a load-time default: a null
``guidelines.ruleset`` still means no guidelines. ``core/rules`` asks the same
two functions for the path each guidelines gate's fix offers
(``guidelines_example``), so a fix never names a ``docs/`` the project lacks. ``core/guidelines`` holds the
schema (version 1), the model (``Ruleset``, ``Guideline``, ``Check``) and the
validation, which collects every problem and refuses the ruleset whole, and
the content hash a pipeline pins at ``start``. All five check kinds are validated:
``engine``, ``pattern``, ``boundary`` (``forbid`` or ``only``, never both,
on the ``imports`` engine; or, in version 2, ``test`` on the ``fitness``
engine, :need:`DEC_ADR_032_I5`),
``cochange`` (``pair`` or ``registry``) and ``judgement`` (ADR-012's check-kind
amendment). A ``registry`` cochange names a registry file of invariant's own
format, which is read and refused with the ruleset, so a missing or invalid
registry fails the same gate. It reads those files and nothing else, and it
imports nothing from ``core/rules``: ``RULES --> CGUIDE`` is the one arrow, and
the registered rule ids an ``engine`` check must name are handed down as a
parameter rather than imported back up. So is the tree a registry path is
resolved against, which is the tree in hand. ``CGUIDE --> MANIFEST`` is
``project_relative``, so a target glob, a template's derived path, a
registry path and a registry entry's paths are spelled the way every other
declared path is, and one that climbs out of the project is refused, and
``glob_matches``, the one glob matcher. ``core/guidelines`` owns the one reading
of whether a file brings a rule into play (``matches``, ``path_exception``,
``meets``, moved down from ``core/findings`` in IDEA_031 A5 increment 1), so the
findings, the verdicts owed and the phase selection cannot disagree about it.
It also selects the rules a state sees (``select``, ADR-012 D7): a state's
roles map to rule phases (``ROLE_PHASES``, ``phases_for``; a state carrying none
of the selection's roles is a build state and sees design and always rules,
a review state sees review, landing and always, a landing or abandon state
nothing), and ``meets`` narrows them to a file scope. It is pure and reads no
history. ``guidelines.ruleset_valid`` is the
rule; it reads the ruleset from the tree in hand, answers N/A with no ruleset
configured, and fails, never skips, on one that is configured and does not
load. ``core/machines`` injects it at the landing state's entry only when a
ruleset is configured, so a project that has not opted in sees no change, and
``doctor`` prints the same verdict as a row.

Schema version 2 (ADR-032 increment 1a, :need:`DEC_ADR_032_D2`,
:need:`DEC_ADR_032_I1A`) is read beside version 1, which loads unchanged; a
version this build does not read is refused by its version alone, naming
the versions it reads, before any key is judged. Version 2 adds three things,
each parsed and validated here:

- **The layer map**, an optional top-level ``layers`` block: ``map``, the
  layers innermost first, each ``{id, title, paths, exclude, exceptions}``,
  and the block's ``severity`` (default ``blocker``), ``phases`` (default
  design, review and landing), ``evidence`` (``imports`` by default,
  ``judgement``, or ``fitness`` with the block's ``test`` selector, ADR-032
  increment 5), ``owner``, ``ruled`` and ``origin``. At load
  ``core/guidelines`` derives one rule per layer that maps files and has an
  outer layer that maps files: ``layers.<id>-depends-inward`` in section
  ``layers`` (declared for it when the ruleset does not), applying to the
  layer's ``paths`` minus its ``exclude``, ``check: {kind: boundary, engine:
  imports, forbid: <every outer layer's paths>}``, ``{kind: boundary, engine:
  fitness, test: <the block's test>}`` with ``evidence: fitness``, or a cited
  judgement with ``evidence: judgement``, its statement and fix written from
  the titles. A
  derived rule is a ``Guideline`` like any other (``layer`` names the layer it
  came from, ``layer_map`` the map), so the findings, the selection, the
  baseline and both rendered pages read it unchanged, and the pages add a
  "derived from the layer map" line. A layer with no ``paths`` derives
  nothing and the load carries the note "layer <title> maps no files", which
  ``guidelines.ruleset_valid`` prints in its detail without failing.
  ``covers`` is the one reading of "under ``applies_to`` and outside
  ``exclude``" that ``meets``, ``core/findings`` and ``core/rules``' file
  scans ask.
- **Three rule keys:** ``owner`` (``project`` or ``user``, default
  ``project``), ``ruled`` (``{by, date, reason}``, also on an exception) and
  ``origin`` (``{set, version, digest}``, twelve hex). An ``owner: user``
  rule, or the map when it is ``owner: user``, refuses at load an exception
  without ``ruled`` and a claim-form ``not_applicable_when``
  (:need:`DEC_ADR_032_D7`'s two load-time refusals); the commands, gates and
  submission refusals that enforce the rest of D7 are increment 2's.
  ``origin_digest`` is the digest a default rule's ``origin`` holds: over the
  rule as written into the project, its ``origin`` left out, keys sorted.
- **The pattern catalogue**, a top-level ``catalogue`` naming a file beside
  the ruleset (resolved from the ruleset's own folder, read through the same
  ``root`` or ``read`` a registry is). Its schema is invariant's (version 1:
  ``patterns``, each ``{id, name, family, intent, use_when, avoid_when}``, the
  family one of creational, structural, behavioural, enterprise or domain),
  validated and refused with the ruleset as a registry is (DN-A9), a
  duplicate id included. No ``catalogue`` key, no catalogue.

**Schema version 3 (:need:`ADR-033 <DEC_ADR_033>`, increment 1,
:need:`DEC_ADR_033_I1`)** is version 2 plus a top-level ``plugins`` block,
read only in version 3; ``plugins`` in an older file is an unknown key named
as a version-3 key. ``core/guidelines`` holds the block's model
(``PluginMap``, ``PluginHost``, ``Plugin``, ``PluginSource``, ``Slot``,
``Tier``, ``BuildProfile``, ``Namespace``, ``PluginRegistry``, ``Essential``,
``Approval``, ``DataPolicy``) and its semantic-version ranges (``SemVer``,
``SemverRange``), and validates it in the one pass that refuses a ruleset
whole: ids, ``requires`` naming a plug-in and free of cycles (named in
order), contributions to declared slots, namespaced offered slots and
entitlements, entitlements a tier grants unless ``runtime_only``,
``essential`` with its ruling and no entitlements, capabilities from the
block's vocabulary, external entries without paths, parseable ranges, build
profiles that keep what their plug-ins require, keep every essential plug-in
and stay within the SDK range, removal selector templates, registries and
namespace expressions, and a composition-root file named outright inside a
plug-in. An empty map derives nothing and is noted ("the plugins map names
no plug-in"). Both rendered pages end with a "Plug-in map" section. The
starter carries the block, empty, beside the judgement rule
``plugins.features-are-plugins``, both at ``origin`` version 2, and the
block's kit ``tests`` part is filled from the adapters' ``test_globs``;
``merge_defaults`` adds both to an existing ruleset, raising it to version
3. Later increments derive the block's rules, with two new check kinds
(``exists``, ``listed``); ``core/rules`` gains ``plugins.removal_proven``;
``domains/guidelines`` writes the user's rulings on the map; ``adapters/base``'
``Reference`` gains an external form for package imports. No new arrow.

**extends and resolves (ADR-033 rulings 27 and 28,** :need:`DEC_ADR_033_D26`,
:need:`DEC_ADR_033_D27`, :need:`DEC_ADR_033_D28`\ **; built as increment 9,**
:need:`DEC_ADR_033_I9`\ **).** A map
entry gains ``extends``, the list of plug-ins whose offered slots it draws in
(surfaces, never code: a child needing its parent's code also names it in
``requires``), and a build profile gains ``resolves``, the plug-ins it builds
without enabling (their code in, none of their own surfaces on), there only
for what a plug-in it enables requires. The same validation pass then refuses
a profile that enables a child without enabling every parent, one that keeps
a plug-in whose requirement it neither enables nor resolves, a resolved
plug-in required by nothing the profile enables, a resolved essential
plug-in, a plug-in both enabled and resolved, ``plugins: all`` with
``resolves``, an ``extends`` on a plug-in offering no slot the child
contributes to, and a cycle through ``requires`` and ``extends`` together.
``dependants_of``, and so the removal cascade and the runs a change owes,
follows both keys, and the removal test gains a fourth mode, ``resolved``,
for each plug-in another requires (``is_required``; none for an essential
one), whose build leaves out the plug-ins extending it (``extenders_of``).
All of it stays in ``core/guidelines``; no new arrow.

**The pages it renders keep to the limit** (:need:`DEC_ADR_047_D8`). ``rule_pages``,
``checklist_pages`` and ``pattern_pages`` give the files of one kind: one page within
``docs.pages.max_lines``, else an index at the same address and a page per section or family,
never cut inside a rule. Need ids, pattern labels and a rule's text are the same on either. A
Markdown checklist stays one file. ``widen_rule`` makes a rule watch the pages a text moved to,
keeps every other byte of the ruleset and reads the result back before it counts. For length and
packing it uses ``core/pages``.
