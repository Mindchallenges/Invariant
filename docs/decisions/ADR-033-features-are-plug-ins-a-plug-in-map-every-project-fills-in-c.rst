.. _adr-033:

ADR-033 — Features are plug-ins: a plug-in map every project fills in, checked mechanically and proven removable
================================================================================================================

.. dec:: Features are plug-ins: a plug-in map every project fills in, checked mechanically and proven removable
   :id: DEC_ADR_033
   :status: accepted
   :amends: DEC_ADR_012_D3, DEC_ADR_012_D4, DEC_ADR_032_D2, DEC_ADR_032_D7, DEC_ADR_032_D8, DEC_ADR_032_D10
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CORE_RULES, COMP_CORE_VERDICTS, COMP_CORE_FINDINGS, COMP_DATA_SCAFFOLD, COMP_DOMAINS_DOCS, COMP_DATA_PROFILES, COMP_DATA_AGENTS, COMP_ADAPTERS_BASE, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_DART, COMP_ADAPTERS_NODE, COMP_ADAPTERS_SWIFT_XCODE, COMP_DOMAINS_PIPELINE, COMP_CORE_SWEEP, COMP_DOMAINS_SWEEP

   - **Status:** Accepted (ruling: user, 2026-11-24). Rulings 1 to 26 are
     the user's: 1 to 7 from the interview of 2026-11-24, 8 to 23 from the
     architecture audit of the same day, which the user asked to be
     "bulletproof, maximum flexibility, sane", and 24 (the plan approved) and
     25 (invariant's map) from the answer to this record's own question,
     and 26 (an external plug-in's import names) from the answer to
     increment 2's question, carried by :need:`DEC_ADR_033_I2`.
     Each of rulings 1 to 23 is carried by its own decision need,
     :need:`DEC_ADR_033_D2` to :need:`DEC_ADR_033_D24`; the design readings,
     each marked as such, were approved with the plan.
   - **Amended 2026-12-06** by ruling :ref:`27 <adr-033-ruling-27>` (the
     user's, from a project that consumes the map): a map entry's
     ``extends`` and a build profile's ``resolves``, carried by
     :need:`DEC_ADR_033_D26`, :need:`DEC_ADR_033_D27` and
     :need:`DEC_ADR_033_D28`, which amend D7, D11, D13, D15, D16, D19 and
     D21 and are built as increment 9. The questions ruling 27 left open
     were answered by the user the same day, ruling
     :ref:`28 <adr-033-ruling-28>`; the three are accepted.
   - **Date:** 2026-11-24
   - **Backlog:** IDEA_067.
   - **Supersedes:** nothing. Amends ADR-012's ruleset schema
     (:need:`DEC_ADR_012_D3`) and its check kinds (:need:`DEC_ADR_012_D4`);
     ADR-032's layer map (:need:`DEC_ADR_032_D2`, a plug-in's files still
     sit in layers), its user-only rulings (:need:`DEC_ADR_032_D7`, whose
     reach grows to the plug-in map), its adopt command
     (:need:`DEC_ADR_032_D8`, which copies the new block) and its agent
     steps (:need:`DEC_ADR_032_D10`). Builds on ADR-012 D6 (the ratchet),
     ADR-032 D3 (the ``fitness`` engine) and ADR-010 D10 (no whole run per
     change) unchanged.
   - **Related:** IDEA_038 and IDEA_047 (language readers for the node and
     dart adapters; where an adapter has no ``imports`` engine the import
     rules fall back as the layer rules do), IDEA_065 (ADR-032, whose shape
     this record follows).

Context
-------

On 2026-11-23 the user ruled that "features are plug-ins" becomes a default
rule of the ruleset invariant ships to every project
(``src/invariant/data/scaffold/guidelines/ruleset.yaml``). A feature module
(a screen, a tool, a command, an in-screen feature) or a cross-cutting
domain style is a plug-in: it brings its screens, settings, words, tier entry
and tests. Added, it appears everywhere it belongs; removed, it disappears and
the project still builds and its tests pass. Whether a plug-in is in the
product (presence) and who may use it (tier) are separate switches. Tier is
configured at build time; licences and purchases may switch plug-ins on after
the build. The rule is generic: no application's content appears in it.

What exists to build on:

- One machine-readable ruleset per project (ADR-012 D3), now at version 2
  with a layer map from which one direction rule per layer is derived
  (ADR-032 D2). The same "map in, rules out" shape serves here.
- Five check kinds (``engine``, ``pattern``, ``boundary``, ``cochange``,
  ``judgement``). ``boundary`` reads the import graph through an adapter's
  ``references`` (Python, Dart, TypeScript) or a project's recorded fitness
  test (ADR-032 D3). ``Reference`` names project files only; an import that
  resolves outside the project is outside the kind.
- The ``cochange`` kind's ``registry`` form reads a registry in invariant's
  own format. A project's plug-in registry is in the project's own language,
  so it needs a different reader.
- The ratchet baseline for mechanical findings (ADR-012 D6), the user-only
  rulings for exceptions and loosenings (ADR-032 D7), the copy-and-adopt
  route for defaults (ADR-032 D8), the agent steps (ADR-032 D10), and the
  scheduled sweep for whole-matrix evidence (ADR-010 D10).
- invariant's own commands are wired in one module (``cli/main.py``, about
  11,500 lines, 127 command handlers) that imports the domains directly.
  invariant can carry the rule only with a baseline; splitting its commands
  into plug-ins is later work.

Rulings
-------

The user's answers to the interview (2026-11-24), as recorded that day:

.. _adr-033-ruling-1:

**Ruling 1 — a judgement rule and a plug-in map.** The rule is a judgement
rule plus a ``plugins`` map in the ruleset, like the layer map, shipped with
empty paths. Filled in, the map derives mechanical rules.

.. _adr-033-ruling-2:

**Ruling 2 — the removal proof is required.** Each plug-in has a fitness test
proving it can be removed. One project-wide test takes a plug-in id; a
plug-in may override it with its own.

.. _adr-033-ruling-3:

**Ruling 3 — a blocker, everywhere.** Severity ``blocker``. The rule applies
to every project; a command-line tool's commands and tools count as
plug-ins, so no project is N/A by kind.

.. _adr-033-ruling-4:

**Ruling 4 — presence and tier registries.** The map names the project's
presence and tier registry files. A registry check holds them level with the
map: an entry for every plug-in, and no entry naming none.

.. _adr-033-ruling-5:

**Ruling 5 — the kit.** A plug-in's kit is a set of named parts, each a
glob within the plug-in's folder, configurable per project. The default
ships with one part only: ``tests``.

.. _adr-033-ruling-6:

**Ruling 6 — declared dependencies only.** A plug-in depends on another only
through a declared ``requires:`` and only through that plug-in's configured
public surface. An undeclared import is a blocker. Removing a plug-in
removes its dependants with it.

.. _adr-033-ruling-7:

**Ruling 7 — adoption and rollout.** invariant adopts the rule now with a
baseline of today's violations and migrates its commands later. Every other
managed project takes it in its own rollout, as ADR-032's rollout ran.

The user's rulings on the architecture audit (2026-11-24), the audit's
letters kept:

.. _adr-033-ruling-8:

**Ruling 8 (a) — one composition root.** A composition-root glob names the
only host code that may import a plug-in's entry point.

.. _adr-033-ruling-9:

**Ruling 9 (b) — the SDK surface.** A host SDK surface glob names the only
host code a plug-in may import.

.. _adr-033-ruling-10:

**Ruling 10 (c) — slots.** The host declares slots (extension points);
plug-ins contribute to them and may offer slots of their own. Optional
integration between plug-ins goes through slots, never through imports.

.. _adr-033-ruling-11:

**Ruling 11 (d) — a flat map of glob lists.** The map is flat. A plug-in's
paths are a list of globs, so a vertical slice across folders is allowed.
The layer rules still apply inside a plug-in.

.. _adr-033-ruling-12:

**Ruling 12 (e) — no cycles.** A cycle in ``requires`` is a blocker.

.. _adr-033-ruling-13:

**Ruling 13 (f) — namespaces.** Settings keys, words, routes and data are
namespaced by the plug-in's id.

.. _adr-033-ruling-14:

**Ruling 14 (g) — removed means not built.** A removed plug-in's paths are
excluded from the build. A runtime flag is not removal.

.. _adr-033-ruling-15:

**Ruling 15 (h) — three removal proofs, run where they matter.** The removal
test proves the plug-in absent, present but locked, and the empty host (no
plug-ins at all). Per change only the touched plug-ins and their dependants
run; the full matrix runs on the daily cadence (ADR-010 D10).

.. _adr-033-ruling-16:

**Ruling 16 (i) — tier is entitlements.** A plug-in names the entitlements it
needs. A tier is a named build-time bundle. Licences and purchases grant
entitlements at runtime through a port the host owns, and the licence
provider is itself a plug-in.

.. _adr-033-ruling-17:

**Ruling 17 (j) — data policy.** Each plug-in declares what happens to its
data when it is removed or locked. The default keeps the data dormant and
restores it when the plug-in returns. Deletion happens only as an explicit
user action. A plug-in owns its migrations.

.. _adr-033-ruling-18:

**Ruling 18 (k) — build profiles.** A build profile is a set of present
plug-ins plus a tier bundle. Every profile builds and tests; the "all" and
"none" profiles are implied.

.. _adr-033-ruling-19:

**Ruling 19 (l) — essential, with a reason.** A plug-in may be marked
``essential`` with a recorded reason. An essential plug-in is in every
profile and never tier-locked, and still passes the absent and empty-host
tests.

.. _adr-033-ruling-20:

**Ruling 20 (m) — external plug-ins now.** Plug-ins from outside the
repository are supported from the start: the map entry names a package
source and a version range.

.. _adr-033-ruling-21:

**Ruling 21 (n) — a versioned SDK.** The plug-in SDK follows semantic
versioning. Each plug-in declares the SDK range it accepts. A break in the
SDK surface without a major version bump fails, and a profile whose plug-in
range excludes the current SDK is refused.

.. _adr-033-ruling-22:

**Ruling 22 (o) — capabilities.** Every plug-in declares the capabilities it
uses (network, storage, files, purchases and the like). The SDK hands a
plug-in only what it declared; an undeclared use is a finding. An external
plug-in's capabilities need the user's recorded approval. Sandboxing is left
to the platform.

.. _adr-033-ruling-23:

**Ruling 23 (p) — runtime flags only narrow.** An optional host-owned
runtime-flag port (staged rollout, kill switch) may narrow presence or
entitlement, never widen it.

.. _adr-033-ruling-24:

**Ruling 24 — the plan is approved.** Asked to approve the plan, the user
chose "Approve as written": the decisions and their design readings stand,
and increments 1 to 8 run in order, one session each.

.. _adr-033-ruling-25:

**Ruling 25 — invariant's map.** Asked how invariant maps its commands while
they all live in ``cli/main.py``, the user chose "One plug-in per group":
each top-level command group is a plug-in now, ``cli/main.py`` is host and
composition root, its direct imports are baselined, and splitting the groups
is filed as backlog items.

The user's ruling during increment 2 (2026-11-24), answering that session's
question:

.. _adr-033-ruling-26:

**Ruling 26 — an external plug-in's import names.** An external plug-in's
``source`` gains an optional ``import: [names]`` key: the names the package
is imported by. Without it, the package name, normalised (lowercase, ``-``
and ``_`` alike), is the import name. The same in every ecosystem; no
installed-environment lookup.

The user's ruling of 2026-12-06, made for a project that consumes the map
and waits on it, in the user's words:

.. _adr-033-ruling-27:

**Ruling 27 — extends and resolves.** "the plugins map (ADR-033) learns two
keys. (1) extends, beside requires, on a map entry: a child that draws inside
its parent's page or card (it contributes to a slot the parent offers) needs
the parent ENABLED; a profile enabling the child without its parent is
refused with a message naming both; removing the parent removes the child,
as with requires. (2) resolves, a list on a build profile: plug-ins whose
code is in the build but which are not enabled (none of their own surfaces),
there only because an enabled plug-in requires them; a profile that keeps a
plug-in whose requirement is neither kept nor resolved is refused (amends
D19), a parent reached only through extends cannot be resolved, and the
implied all profile resolves none. Carry both through the map's loader, the
profile checks, the checklist render and the removal test's selector modes
(consider a resolved mode for a plug-in some other one requires)."

Carried by :need:`DEC_ADR_033_D26` (extends), :need:`DEC_ADR_033_D27`
(resolves) and :need:`DEC_ADR_033_D28` (the removal runs). What the ruling
left to the user was asked in an interview the same day; the answers are
ruling 28.

The user's answers of 2026-12-06 to the four questions ruling 27 left open,
given by the user via interview in session 92fe63ea, each the recommended
option:

.. _adr-033-ruling-28:

**Ruling 28 — extends is surfaces, a list, all parents; essential is
enabled; a resolved run.** (1) ``extends`` does not let the child import
its parent's code. A child that needs the parent's code also lists it in
``requires``, and both keys may name the same parent: ``requires`` is code,
``extends`` is surfaces, and D11's "slots never import" holds. (2)
``extends`` is a list; every parent must be enabled, and removing any parent
removes the child. (3) An essential plug-in (D21) is not satisfied by being
resolved: essential means enabled in every profile, resolving an essential
plug-in is refused, and it owes no resolved run. (4) The removal test gains
a ``resolved:<id>`` run for every plug-in another one requires: everything
enabled except this plug-in, whose code is in but whose registration, slot
contributions, offered slots and own screens and commands are off; the
plug-ins that extend it, and their dependants, are left out. It is owed
wherever the plug-in's ``absent`` run is owed (the plug-in touched, or a
dependant of a touched one), and the daily matrix runs it. invariant's own
harness (``tests/test_plugin_removal.py``) learns the mode: it owes
``resolved:configure``, since ``init`` requires ``configure``.

Decisions
---------

Every rule and block this record adds carries ``owner: user``: only the user
excepts, loosens, rewords or retires it (:need:`DEC_ADR_032_D7`), and an
agent proposes. None of the content below names an application; every
example id is a placeholder.

- :need:`D1 <DEC_ADR_033_D1>`: Owners and version: the plugins block is ruleset version 3, core/guidelines derives, domains/guidelines writes
- :need:`D2 <DEC_ADR_033_D2>`: A judgement rule and a plugins map, shipped empty, from which mechanical rules are derived
- :need:`D3 <DEC_ADR_033_D3>`: The removal proof is a required test: project-wide by plug-in id, overridable per plug-in, recorded as evidence
- :need:`D4 <DEC_ADR_033_D4>`: Severity blocker, every project, commands and tools included
- :need:`D5 <DEC_ADR_033_D5>`: Presence and tier registries are the project's own files, held level with the map by a listed check
- :need:`D6 <DEC_ADR_033_D6>`: The kit: named parts, each a glob in the plug-in's root; the default ships tests only
- :need:`D7 <DEC_ADR_033_D7>`: Plug-ins depend only through declared requires and the required plug-in's public surface; removal cascades
- :need:`D8 <DEC_ADR_033_D8>`: Adoption and rollout: invariant adopts with a baseline, each other project in its own session
- :need:`D9 <DEC_ADR_033_D9>`: One composition root: the only host code that imports a plug-in's entry point
- :need:`D10 <DEC_ADR_033_D10>`: The host SDK surface: the only host code a plug-in imports
- :need:`D11 <DEC_ADR_033_D11>`: Slots: host-declared extension points, plug-ins contribute and may offer their own; optional integration never imports
- :need:`D12 <DEC_ADR_033_D12>`: The map is flat; a plug-in's paths are a glob list; the layer rules apply inside
- :need:`D13 <DEC_ADR_033_D13>`: A cycle in requires is a blocker, refused at load
- :need:`D14 <DEC_ADR_033_D14>`: Settings keys, words, routes and data are namespaced by plug-in id, checked by derived pattern rules
- :need:`D15 <DEC_ADR_033_D15>`: Removed means excluded from the build, never a runtime flag
- :need:`D16 <DEC_ADR_033_D16>`: Three proofs per plug-in: absent, present but locked, and the empty host; touched plug-ins per change, the full matrix daily
- :need:`D17 <DEC_ADR_033_D17>`: Tier is entitlements: plug-ins name them, tiers bundle them at build time, a host port grants them at runtime, the licence provider is a plug-in
- :need:`D18 <DEC_ADR_033_D18>`: Each plug-in declares its data policy; the default keeps data dormant and restores it; deletion only by explicit user action
- :need:`D19 <DEC_ADR_033_D19>`: Build profiles: present plug-ins plus a tier bundle; each builds and tests; all and none implied
- :need:`D20 <DEC_ADR_033_D20>`: External plug-ins are supported now: a package source and a version range in the map entry
- :need:`D21 <DEC_ADR_033_D21>`: Essential, with a recorded reason: in every profile, never tier-locked, still proven removable
- :need:`D22 <DEC_ADR_033_D22>`: The SDK is semver: plug-ins declare a range, a surface break needs a major bump, a profile outside the range is refused
- :need:`D23 <DEC_ADR_033_D23>`: Capabilities: every plug-in declares them, the SDK hands out only those, undeclared use is a finding, external plug-ins need the user's approval
- :need:`D24 <DEC_ADR_033_D24>`: An optional runtime-flag port that only narrows presence or entitlement
- :need:`D25 <DEC_ADR_033_D25>`: feature-architect and compliance-reviewer name the plug-in steps
- :need:`D26 <DEC_ADR_033_D26>`: extends: a child drawing inside its parent's slot needs the parent enabled, and goes with it
- :need:`D27 <DEC_ADR_033_D27>`: resolves: a build profile names the plug-ins it builds without enabling, there only for what a kept plug-in requires
- :need:`D28 <DEC_ADR_033_D28>`: The removal runs learn extends and resolves: the cascade follows both keys, and a resolved run proves a required plug-in's code builds with its surfaces off
- :need:`I1 <DEC_ADR_033_I1>`: ADR-033 increment 1 as built: ruleset version 3, the plugins block's schema and load-time validation, the judgement rule, adopt and the rules page
- :need:`I2 <DEC_ADR_033_I2>`: ADR-033 increment 2 as built: the derived import rules, the boundary lists' except, Reference's external form and the evidence fallbacks
- :need:`I3 <DEC_ADR_033_I3>`: ADR-033 increment 3 as built: the exists and listed kinds, the kit, entry, registry and namespace rules
- :need:`I4 <DEC_ADR_033_I4>`: ADR-033 increment 4 as built: the removal proof, its owed runs per change, its gate and the daily matrix
- :need:`I5 <DEC_ADR_033_I5>`: ADR-033 increment 5 as built: the user's rulings on the map at a terminal, user_rules_ruled over the block, the SDK's semver and the flag port
- :need:`I6 <DEC_ADR_033_I6>`: ADR-033 increment 6 as built: the architect and the reviewer name each change's plug-in, the derived rules and the removal proof, and propose every ruling on the map
- :need:`I7 <DEC_ADR_033_I7>`: ADR-033 increment 7 as built: invariant adopts the rule, one plug-in per command group, through the merge writer, with its removal harness and a baseline
- :need:`I8 <DEC_ADR_033_I8>`: ADR-033 increment 8 as built: the rollout is one queued session per other managed project, each brief written for that project
- :need:`I9 <DEC_ADR_033_I9>`: ADR-033 increment 9 as built: extends on a map entry, resolves on a build profile, the cascade through both keys and the resolved removal run

.. toctree::
   :maxdepth: 1

   ADR-033/D1
   ADR-033/D18
   ADR-033/I2
   ADR-033/I6

Increments
----------

Approved by the user on 2026-11-24 (ruling :ref:`24 <adr-033-ruling-24>`).
Each is sized for one session; each lands on its own, and later ones need the earlier only for the
whole ruling set to hold. Scoped test runs only (ADR-010 D10).

.. list-table::
   :header-rows: 1
   :widths: 6 44 50

   * - Inc
     - Builds
     - Deliverable test
   * - 1
     - Ruleset version 3 (D1): the ``plugins`` block's schema and load-time
       validation (D2, D12, D13, D17 tiers, D19 profiles, D20 entries, D21,
       D22 ranges, D23 vocabulary, D11 slots); the judgement rule and the
       empty block in the starter; ``guidelines adopt`` copying both; the
       rules page rendering the map. **Built.**
     - A toy ruleset with three plug-ins loads; a ``requires`` cycle, an
       unknown slot, an entitlement no tier grants, a profile missing a
       required plug-in and a range excluding the SDK are each refused with
       the cause named; version 2 loads unchanged; a fresh ``init`` carries
       the rule and the empty map and builds strictly; ``adopt`` on a
       version-2 project adds both and changes nothing on a second run.
   * - 2
     - The derived import rules (D7, D9, D10, D23 surfaces): the boundary
       lists' ``except``; ``Reference``'s external form in the Python, Dart
       and TypeScript adapters (D20); the ``fitness`` and ``judgement``
       fallbacks by the block's ``evidence``. **Built.**
     - In toy Python, Dart and TypeScript trees: host code importing a
       plug-in, the composition root importing past an entry point, a
       plug-in importing another's internals, an undeclared plug-in, an
       undeclared capability's surface, and an external plug-in's package
       outside the root are each a finding; declared imports are clean.
   * - 3
     - The structure rules: the ``exists`` kind and the kit (D6); the
       ``listed`` kind and the two registries (D5); the namespace pattern
       rules (D14). **Built.**
     - A plug-in missing its ``tests`` part, a plug-in absent from the
       presence registry, a registry entry naming no plug-in, a tier
       registry missing a paid plug-in, and a setting key without its
       plug-in prefix are each a finding; adding a plug-in with all of them
       is clean.
   * - 4
     - The removal proof (D3, D15, D16, D19): the selector templates and the
       override, ``plugins.<id>.removal-test``, ``plugins.removal_proven``
       with its profile levels, the per-change selection, and the daily
       matrix and profiles in the sweep. **Built.**
     - A change touching one plug-in owes its ``absent`` and ``locked`` runs
       and its dependants'; one touching the SDK owes ``empty``; a recorded
       red run blocks under ``standard`` and warns under ``loose``; a sweep
       records the full matrix and every profile; no change owes the whole
       matrix.
   * - 5
     - The user's rulings on the map (D21, D22, D23): ``guidelines plugins
       essential`` and ``guidelines plugins approve`` at a terminal;
       ``guidelines.user_rules_ruled`` over the block; ``plugins.sdk-semver``
       with its compatibility evidence; ``plugins.flags-only-narrow`` (D24). **Built.**
     - An agent's ``essential`` or approval edit without a terminal is
       refused; one without a new ``ruled`` fails ``user_rules_ruled``; a red
       compatibility run without a major bump fails, with one passes and
       names the plug-ins whose range it leaves; a widened external
       capability voids its approval.
   * - 6
     - The agent templates (D25); agents re-rendered. **Built.**
     - A template test asserts the plug-in steps and the proposal line in
       both rendered agents; ``agents.rendered_current`` passes.
   * - 7
     - invariant adopts (D8): its map of command groups, ``cli/main.py`` as
       host and composition root, its removal harness, the baseline; the
       migration filed as backlog items; rendered, never hand-edited. **Built.**
     - ``guidelines.ruleset_valid`` and ``mechanical_clean`` pass with the
       baseline; a new import from ``cli/main.py`` into a group's internals
       is a new finding; ``absent`` for one group and ``empty`` pass.
   * - 8
     - Rollout (D8): one session per other managed project, queued and run
       there. **Built.**
     - Per project: ``guidelines.ruleset_valid`` and the strict docs build
       pass with the rule, its map as far as filled, a baseline, and the
       removal harness's ``empty`` run green.
   * - 9
     - ``extends`` and ``resolves`` (D26, D27, D28; rulings
       :ref:`27 <adr-033-ruling-27>` and :ref:`28 <adr-033-ruling-28>`): the
       map entry's ``extends`` and the build profile's ``resolves`` in the
       loader and the profile checks; the cycle check over both keys; the
       cascade through both in ``dependants_of``, ``removal_owed`` and
       ``removal_matrix``; ``edited_profiles`` reading ``resolves``; the
       ``resolved`` removal mode, invariant's own harness included; the
       rules page, the checklist and the starter's comment. **Built.**
     - A toy map with a child extending a parent: a profile enabling the
       child without the parent is refused naming both; resolving the
       parent instead is refused; an ``extends`` on a plug-in offering no
       slot the child contributes to is refused; an ``extends`` and
       ``requires`` cycle is refused naming both keys. A profile keeping a
       plug-in whose requirement it neither enables nor resolves is refused;
       resolving that requirement passes; a resolved plug-in's own
       unresolved requirement, a plug-in both enabled and resolved, and a
       resolved plug-in nothing requires are refused, as is a resolved
       essential plug-in. ``absent`` of the parent leaves the child out, and
       a change touching the parent owes the child's runs. A plug-in another
       requires owes ``resolved`` beside ``absent`` and ``locked``, an
       essential one none, and invariant's harness passes
       ``resolved:configure``. A profile whose ``resolves`` changed owes its
       run.
       The rules page names both keys. Version 3 rulesets without them load
       unchanged.

Consequences
------------

- Every project starts with the plug-in rule as a blocker and an empty map;
  filling the map turns the rule from judgement into mechanical checks one
  key at a time, so a project gains enforcement as it gains structure.
- A feature that cannot be removed is caught by a test, not by review: the
  removal harness is a real build without the feature, per change for what
  the change touched and daily for everything.
- Presence, tier, licence, profile and runtime flag are five separate
  switches with one direction each; none can widen what another narrowed.
- Since ruling 27 a profile holds a plug-in in one of two ways, enabled or
  resolved, and the map says why: ``requires`` when one plug-in's code needs
  another's, ``extends`` when one draws inside another's page or card. A
  profile can then ship a feature's code for a dependant without shipping
  the feature.
- The ruleset moves to version 3; an older invariant refuses it by version.
- invariant itself carries a large baseline until its commands are split;
  each split is ordinary backlog work.
- Each project writes its own removal harness once, in its rollout; the
  cost of the rule there is that harness and its map.
