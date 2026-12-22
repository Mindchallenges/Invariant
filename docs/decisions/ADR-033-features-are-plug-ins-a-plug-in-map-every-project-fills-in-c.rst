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

.. dec:: Owners and version: the plugins block is ruleset version 3, core/guidelines derives, domains/guidelines writes
   :id: DEC_ADR_033_D1
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_012_D3
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CORE_RULES, COMP_DATA_SCAFFOLD, COMP_DOMAINS_DOCS, COMP_ADAPTERS_BASE

   *Design reading.* Every responsibility here already has an owner in
   :doc:`/architecture/overview`; none is forked.

   - **The version.** The ``plugins`` block is new top-level content, so the
     ruleset schema becomes version 3. A version-2 ruleset loads as before,
     with no map. A build that reads only version 2 refuses a version-3 file
     by its version, saying why, as ADR-032 D2 did for version 2.
   - **``core/guidelines``** validates the block and derives its rules, pure
     functions over the parsed ruleset beside the layer derivation
     (``_derived_rule``'s sibling). The two new check kinds
     (:need:`DEC_ADR_033_D6`, :need:`DEC_ADR_033_D5`) join ``KINDS`` and
     ``BASELINE_KINDS`` (today ``pattern`` and an ``imports`` ``boundary``).
   - **``domains/guidelines``** writes: the adopt merge copies the block, and
     the user's rulings on it (essential, external approval) are recorded
     there, at a terminal, as ADR-032 D7's exceptions are.
   - **``domains/docs``**' ``default_ruleset``, the one fill the starter and
     the adopt merge share, fills the kit's ``tests`` part from the
     adapters' test globs as it fills ``{{sources}}`` (:need:`DEC_ADR_033_D6`).
   - **``core/rules``** owns the one new registered gate,
     ``plugins.removal_proven`` (:need:`DEC_ADR_033_D3`).
   - **The adapters** answer imports as today; ``adapters/base``'
     ``Reference`` gains an external form for package imports
     (:need:`DEC_ADR_033_D20`), and a sibling of ``source_globs`` spelling
     an ecosystem's test globs (:need:`DEC_ADR_033_D6`).
   - **Patterns.** The derivation is Interpreter over the map's data (the
     map is a small language whose sentences become rules), as the layer
     derivation already is; the two new kinds are Strategy implementations
     of the existing check seam. No other abstraction is added.
   - **Arrows.** None new: every arrow these decisions use exists.

.. dec:: A judgement rule and a plugins map, shipped empty, from which mechanical rules are derived
   :id: DEC_ADR_033_D2
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_012_D3
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_SCAFFOLD, COMP_CMD_GUIDELINES

   Ruling :ref:`1 <adr-033-ruling-1>`.

   - **The judgement rule.** ``plugins.features-are-plugins`` in a new
     ``plugins`` section of the starter: "Every feature a change adds or
     edits (a screen, a tool, a command, an in-screen feature) and every
     cross-cutting domain style is a plug-in in the ruleset's plugins map:
     it brings its own screens, settings, words, entitlements and tests,
     reaches the host only through the SDK surface, reaches another plug-in
     only through a declared requirement or a slot, and can be removed
     without breaking the build or the tests." Fix guidance: move the
     feature's files under its own plug-in paths, register it at the
     composition root and in the registries, and replace each direct
     reference with a slot contribution or a declared requirement.
     ``severity: blocker``, ``owner: user``, phases design, review and
     landing, ``applies_to`` the project's source globs (as the SOLID rules
     are written), ``check: {kind: judgement, evidence: citation, scope:
     diff}``, its one N/A the mechanical ``no_executable_change``.
   - **The map.** A top-level ``plugins`` block, ``owner: user``, with an
     ``origin`` like the layer block's. The starter writes every key with an
     empty value, so a new project is told what to fill and is blocked by
     nothing until it does. Its shape:

     .. code-block:: yaml

        plugins:
          owner: user
          severity: blocker
          evidence: imports          # imports | fitness | judgement
          host:
            composition_root: []     # globs (D9)
            sdk:
              surface: []            # globs (D10)
              version: null          # semver of the surface (D22)
              compat_test: null      # selector of an API-compatibility check (D22)
            ports:
              entitlements: []       # globs of the licence port (D17)
              flags: []              # optional runtime-flag port (D24)
            slots: []                # [{id, title}] (D11)
          kit:                       # named parts, globs relative to a plug-in's root (D6)
            tests: []
          namespaces: []             # [{kind, in, key}] (D14)
          separator: "."
          registries:                # the project's own files (D5)
            presence: {path: null, entry: null}
            tiers: {path: null, entry: null}
          capabilities: []           # the vocabulary plug-ins declare from (D23)
          capability_surfaces: {}    # capability -> SDK globs that hand it out (D23)
          tiers: []                  # [{id, grants: [entitlement, ...]}] (D17)
          build_profiles: []         # [{id, plugins, tier}] (D19)
          removal_test:              # project-wide (D3)
            selector: null           # template naming {plugin} and {mode}
          map: []                    # the plug-ins (D12)

     ``build_profiles`` is named so to stay apart from invariant's own rule
     profiles (``loose``, ``standard``, ``strict``).
   - **Derived rules.** Once a project fills the map, the load derives the
     mechanical rules of D3 to D24, each a rule like any other: rendered on
     the rules page with a "derived from the plugins map" note, selected by
     ``guidelines show``, baselined (ADR-012 D6), overridable only as
     ADR-032 D7 says. Ids are ``plugins.<rule>`` for host-wide rules and
     ``plugins.<plugin id>.<rule>`` for per-plug-in ones.
   - **An empty map** derives nothing; ``guidelines.ruleset_valid`` notes
     "the plugins map names no plug-in" (a note, as for an unmapped layer).
     The judgement rule still holds over every change.

.. dec:: The removal proof is a required test: project-wide by plug-in id, overridable per plug-in, recorded as evidence
   :id: DEC_ADR_033_D3
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_DOMAINS_PIPELINE, COMP_DATA_PROFILES

   Ruling :ref:`2 <adr-033-ruling-2>`; the modes and the selection are
   :need:`DEC_ADR_033_D16`'s.

   - **The test.** ``removal_test.selector`` is a selector template the
     project's test runner understands, naming ``{plugin}`` and ``{mode}``
     (and ``{profile}`` where the project's builds need it). A map entry's
     own ``removal_test: {selector}`` overrides it for that plug-in.
   - **Owed.** A mapped plug-in with no selector, its own or the project's,
     is a finding of ``plugins.<id>.removal-test``, which cannot be baselined
     away silently: a project that has no removal test yet baselines the
     findings, and each new plug-in owes one at once.
   - **Evidence.** The ``fitness`` engine (ADR-032 D3) answers each owed
     run: the latest recorded run of the filled-in selector over the final
     tree passed, failed, or is missing. ``invariant pipeline test --selector
     <filled selector>`` records one; a missing run fails with that line.
   - **The gate.** ``plugins.removal_proven``, a registered rule, reads the
     owed runs for the change (D16) and fails on any missing or red one:
     ``block`` in ``standard`` and ``strict``, ``warn`` in ``loose``, like
     ``guidelines.blocking_verdicts``. Lowering it is a loosening that needs
     the user's ruling (ADR-021 D6).
   - **The harness is the project's.** Excluding paths from a build is
     ecosystem-specific, so the project writes the harness behind the
     selector; invariant states the contract (D15, D16) and records the
     result. The rollout session of each project writes its harness.

.. dec:: Severity blocker, every project, commands and tools included
   :id: DEC_ADR_033_D4
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_DATA_SCAFFOLD, COMP_CORE_GUIDELINES, COMP_CORE_VERDICTS

   Ruling :ref:`3 <adr-033-ruling-3>`.

   - The judgement rule and every derived rule default to ``blocker``; the
     block's ``severity`` sets the derived rules' level, and the user lowers
     it through ADR-032 D7's route 3.
   - No ``not_applicable_when`` condition names a project kind. A command-line
     tool maps each command group, and a tool host each tool, as a plug-in;
     the rule's statement says so, so a reviewer cannot read it as "this
     project has no features".
   - A ``na`` verdict on the judgement rule is refused at submission, as for
     every ``owner: user`` rule (ADR-032 D7).

.. dec:: Presence and tier registries are the project's own files, held level with the map by a listed check
   :id: DEC_ADR_033_D5
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_012_D4
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_FINDINGS

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the presence registry may be a list of files
   (:need:`DEC_ADR_045_D15`).

   Ruling :ref:`4 <adr-033-ruling-4>`.

   - **The files.** ``registries.presence`` and ``registries.tiers`` each
     name a project file (``path``) and an ``entry`` regular expression with
     a named group ``id`` that finds each registered plug-in id in it, in
     whatever language the file is written. Either may stay null; the map
     then says so in ``guidelines show`` and derives nothing for it.
   - **A new check kind, ``listed``.** ``check: {kind: listed, file, entry,
     ids}``: the ids the expression finds in the file equal the given set.
     A missing id is a finding naming the plug-in ("<id> is not in the
     presence registry"); an extra id is a finding at its line ("the
     presence registry names <id>, which the map does not"). The file not
     existing is one finding. It is mechanical and baselined as a
     ``pattern`` rule is (:need:`DEC_ADR_033_D1`).
   - **Derived.** ``plugins.presence-registry`` with ``ids`` every in-repo
     and external plug-in; ``plugins.tier-registry`` with ``ids`` every
     plug-in that needs an entitlement (essential ones never do, D21).
   - **The change half.** Because the check reads the final tree, adding or
     removing a plug-in without its registry entry fails in that same
     change: the "cochange" the user named is this check's effect, not a
     separate ``cochange`` rule.

.. dec:: The kit: named parts, each a glob in the plug-in's root; the default ships tests only
   :id: DEC_ADR_033_D6
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_012_D4
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_SCAFFOLD, COMP_DOMAINS_DOCS, COMP_ADAPTERS_BASE

   Ruling :ref:`5 <adr-033-ruling-5>`.

   - **The block.** ``kit`` maps a part name to globs relative to a plug-in's
     ``root`` (D12). The starter writes one part, ``tests``, filled with the
     adapter's test globs (a new sibling of ``source_globs``) as
     ``{{sources}}`` is filled for the SOLID rules (``domains/docs``'
     ``default_ruleset``).
     A project adds parts (``settings``, ``words``, ``screens``) as it
     decides; a map entry may set ``kit_skip: [part]`` only with a ``ruled``
     entry, since it narrows an ``owner: user`` block.
   - **A new check kind, ``exists``.** ``check: {kind: exists, root,
     globs}``: at least one file under ``root`` matches one of ``globs``.
     Derived per plug-in and part as ``plugins.<id>.kit-<part>``. An
     external plug-in has no root in the repository and derives none.

.. dec:: Plug-ins depend only through declared requires and the required plug-in's public surface; removal cascades
   :id: DEC_ADR_033_D7
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_DART, COMP_ADAPTERS_NODE

   Rulings :ref:`6 <adr-033-ruling-6>` and :ref:`9 <adr-033-ruling-9>`.

   - **The entry keys.** ``requires: [plugin id]`` and ``surface: [glob]``
     (the files dependants may import; default the plug-in's ``entry``).
   - **The derived rule.** ``plugins.<id>.imports-declared``: ``check:
     {kind: boundary, engine: <block evidence>, only: [the plug-in's own
     paths, the host SDK surface, each required plug-in's surface, each
     declared capability's surface (D23)]}``. Any other project file is a
     finding: another plug-in's internals, an undeclared plug-in, the host
     outside its SDK surface. An import outside the project stays outside
     the kind, except an external plug-in's package (D20).
   - **Validation at load.** ``requires`` naming no plug-in in the map is
     refused by ``guidelines.ruleset_valid``.
   - **The cascade.** The removal test of a plug-in removes its transitive
     dependants with it (D16 selects them), and the presence registry
     check knows nothing of cascades: a build profile that leaves out a
     required plug-in but keeps its dependant is refused at load (D19).
   - *Amended 2026-12-06 by* :need:`DEC_ADR_033_D26` *(ruling 27):* the
     cascade follows ``extends`` as it follows ``requires``.

.. dec:: Adoption and rollout: invariant adopts with a baseline, each other project in its own session
   :id: DEC_ADR_033_D8
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_032_D8
   :affects: COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_DATA_SCAFFOLD

   Rulings :ref:`7 <adr-033-ruling-7>` and :ref:`25 <adr-033-ruling-25>`.

   - **Copied, as ADR-032 D8 copies.** The starter at ``init`` writes the
     judgement rule and the empty block; ``invariant guidelines adopt`` adds
     both to an existing ruleset when absent, records the baseline of the
     rules it added and renders, at a terminal. ``origin`` lets a later run
     tell an untouched block from one the user filled.
   - **invariant** (ruling :ref:`25 <adr-033-ruling-25>`). Each top-level command group
     (``session``, ``pipeline``, ``queue``, ``item``, ``docs``, ``store``,
     ``guidelines``, ``oracle`` and the rest the parser names) is a plug-in
     in invariant's map, its paths the modules only it uses. ``cli/main.py``
     stays host and is the composition root for now, so its direct imports
     of domain internals are baselined findings of the derived rules. No
     command is marked essential: that needs the user's reason (D21). The
     removal harness for invariant (a parser built without a group's
     module) is written in the adoption increment.
   - **The migration** of invariant's commands into plug-ins (a module per
     group registering its parser at the composition root, the domains
     reached only through an SDK surface) is filed as backlog items by the
     adoption increment, one per group or batch, and paid down by the
     Boy-Scout rule and those items. This record does not schedule them.
   - **The rollout.** After invariant's increments land, each other managed
     project gets one rollout session, queued and run in that project, never
     from this repository: adopt, baseline, write the removal harness, fill
     what of the map the project already has. This repository records no
     other project's map or content; filling each project's map is that
     project's own work.

.. dec:: One composition root: the only host code that imports a plug-in's entry point
   :id: DEC_ADR_033_D9
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES

   Ruling :ref:`8 <adr-033-ruling-8>`.

   - Each map entry names ``entry: [glob]``, the file or files the host
     loads it through (default: none, which is a finding of
     ``plugins.<id>.entry``, "names no entry point").
   - **Derived.** ``plugins.host-imports-entry-only``: applies to every
     project source file in no plug-in's paths, ``check: {kind: boundary,
     forbid: [every plug-in's paths]}``, so host code imports no plug-in at
     all; and ``plugins.composition-root-entry-only``: applies to
     ``host.composition_root``, forbidding every plug-in's paths minus its
     ``entry`` (the boundary lists gain an ``except`` glob list for this).
     The composition root is excluded from the first rule.
   - A composition-root glob that matches files inside a plug-in is refused
     at load: the root is host code.

.. dec:: The host SDK surface: the only host code a plug-in imports
   :id: DEC_ADR_033_D10
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES

   Ruling :ref:`9 <adr-033-ruling-9>`.

   - ``host.sdk.surface`` names the globs of the host's plug-in SDK: the
     interfaces, value types and ports a plug-in may use. It is the
     ``only`` list's host part in :need:`DEC_ADR_033_D7`'s rule.
   - The surface sits in the inner layers the layer map names (the ports a
     plug-in needs are interfaces the inner layers own, ADR-032 D4's
     dependency inversion); the layer rules are unchanged.
   - An empty surface with a mapped plug-in means a plug-in may import no
     host code; ``guidelines show`` says so, so the project notices.

.. dec:: Slots: host-declared extension points, plug-ins contribute and may offer their own; optional integration never imports
   :id: DEC_ADR_033_D11
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES

   Ruling :ref:`10 <adr-033-ruling-10>`.

   - ``host.slots: [{id, title}]`` declares the host's extension points
     (navigation, settings, a toolbar: the project names them). A map entry
     declares ``contributes: [slot id]`` and ``offers: [{id, title}]``.
     Slot ids of a plug-in's own slots are namespaced by its id (D14).
   - **Validation at load.** A contribution to a slot no host or plug-in
     declares is refused. A contribution to a slot another plug-in offers
     needs no ``requires``: it is optional integration, present when both
     are and silent otherwise, and it imports nothing (D7's rule already
     forbids the import).
   - **Proof.** The removal test's absent mode (D16) covers a plug-in whose
     offered slot loses its contributors and a contributor whose slot's
     owner is gone. The SDK's slot registry itself is the host's code; the
     rule's statement names "contribute through a slot" as the fix for an
     optional reference.
   - *Amended 2026-12-06 by* :need:`DEC_ADR_033_D26` *(ruling 27):* a
     contribution to another plug-in's slot stays optional unless the
     contributor declares ``extends`` on that plug-in, which makes it a
     child that needs the parent enabled and goes with it.

.. dec:: The map is flat; a plug-in's paths are a glob list; the layer rules apply inside
   :id: DEC_ADR_033_D12
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_032_D2
   :affects: COMP_CORE_GUIDELINES

   Ruling :ref:`11 <adr-033-ruling-11>`.

   - ``map`` is a list of entries with no nesting: ``id`` (lowercase, digits
     and hyphens, unique), ``title``, ``root`` (a folder, for the kit),
     ``paths`` (globs; a vertical slice across layer folders is allowed),
     optional ``exclude``, and the keys the other decisions add.

     .. code-block:: yaml

        map:
          - id: example-feature
            title: Example feature
            root: src/features/example-feature
            paths: ["src/features/example-feature/**", "test/example-feature/**"]
            entry: ["src/features/example-feature/plugin.*"]
            surface: ["src/features/example-feature/api/**"]
            requires: [example-base]
            sdk: ">=1.0.0 <2.0.0"
            entitlements: [example-feature.use]
            capabilities: [storage]
            contributes: [settings]
            offers: []
            data: {on_remove: dormant}

   - **A file in two plug-ins** is a finding of each plug-in's derived
     rules, unanswered and so failing, as a file in two layers is; the fix is
     an ``exclude``.
   - **Layers inside.** A plug-in's files are also in the layer map's
     layers; the derived layer rules run on them unchanged, so a plug-in's
     entities never import its own adapters. Neither map overrides the other.

.. dec:: A cycle in requires is a blocker, refused at load
   :id: DEC_ADR_033_D13
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES

   Ruling :ref:`12 <adr-033-ruling-12>`.

   - ``guidelines.ruleset_valid`` refuses a ruleset whose ``requires`` graph
     has a cycle, naming the cycle in order ("a requires b requires a").
     A refused ruleset blocks every guideline gate, so the cycle blocks
     whatever the block's severity.
   - A self-requirement is a cycle of one.
   - *Amended 2026-12-06 by* :need:`DEC_ADR_033_D26` *(ruling 27):* the
     graph is ``requires`` and ``extends`` together.

.. dec:: Settings keys, words, routes and data are namespaced by plug-in id, checked by derived pattern rules
   :id: DEC_ADR_033_D14
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES

   Ruling :ref:`13 <adr-033-ruling-13>`.

   - ``namespaces: [{kind, in, key}]``: ``kind`` is a label the project
     chooses (the starter's comment names settings, words, routes and data),
     ``in`` the globs relative to a plug-in's root where such keys are
     declared, ``key`` a regular expression with a named group ``key``.
     ``separator`` (default ``.``) joins id and key.
   - **Derived.** ``plugins.<id>.namespace-<kind>``: an existing ``pattern``
     rule over the plug-in's ``in`` files whose expression is ``key`` with
     the ``key`` group required not to start with ``<id><separator>``. No
     new kind is needed.
   - Where the project's keys cannot be found by one expression, the
     judgement rule's statement covers namespacing and the reviewer cites
     it.

.. dec:: Removed means excluded from the build, never a runtime flag
   :id: DEC_ADR_033_D15
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_AGENTS

   Ruling :ref:`14 <adr-033-ruling-14>`.

   - The removal test's ``absent`` mode builds the project with the
     plug-in's paths (and its dependants') excluded from the build's inputs,
     its composition-root registration and registry entries left out as the
     project's build does for a profile that omits it. A test that only
     switches a flag at runtime does not answer ``absent``; the contract on
     the rules page says so, and the reviewer checks the harness against it
     once, when it is written.
   - A runtime flag narrows presence only through the optional port
     (:need:`DEC_ADR_033_D24`); it is never the removal.
   - *Amended 2026-12-06 by* :need:`DEC_ADR_033_D28` *(ruling 27):* the
     dependants ``absent`` leaves out are those through ``requires`` and
     ``extends``.

.. dec:: Three proofs per plug-in: absent, present but locked, and the empty host; touched plug-ins per change, the full matrix daily
   :id: DEC_ADR_033_D16
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_RULES, COMP_DOMAINS_PIPELINE, COMP_CORE_SWEEP, COMP_DOMAINS_SWEEP

   Ruling :ref:`15 <adr-033-ruling-15>`, within ADR-010 D10
   (:need:`DEC_ADR_010_D10`).

   - **The modes** ``{mode}`` takes: ``absent`` (built without the plug-in
     and its dependants: builds, tests pass, the plug-in's slots and
     contributions are gone, its data left as its policy says, D18);
     ``locked`` (built in, its entitlements not granted: builds, tests pass,
     its features are refused through the entitlement port, no data
     touched); ``empty`` (no plug-in at all, ``{plugin}`` filled with the
     empty string: the host builds and its tests pass).
   - **Per change**, ``plugins.removal_proven`` owes: for each plug-in whose
     paths the change touches, and each transitive dependant of one,
     ``absent`` and ``locked``; ``empty`` when the change touches host code,
     the SDK surface or the composition root. A change touching no plug-in
     and no host code owes nothing.
   - **Daily**, the sweep (``invariant sweep run``) runs every plug-in's
     ``absent`` and ``locked``, ``empty``, and every build profile (D19),
     recorded as sweep evidence; ``sweep.fresh`` reports a stale matrix as it
     reports a stale whole suite. No change ever owes the full matrix.
   - **Essential plug-ins** (D21) owe ``absent`` too, and are not exempt
     from ``empty``.
   - *Amended 2026-12-06 by* :need:`DEC_ADR_033_D28` *(rulings 27 and
     28):* dependants are read through ``requires`` and ``extends``, and a
     fourth mode, ``resolved``, is owed by each plug-in another one
     requires, wherever its ``absent`` is owed.

.. dec:: Tier is entitlements: plug-ins name them, tiers bundle them at build time, a host port grants them at runtime, the licence provider is a plug-in
   :id: DEC_ADR_033_D17
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES

   Ruling :ref:`16 <adr-033-ruling-16>`.

   - **Entitlements.** A map entry's ``entitlements: [name]`` lists what the
     plug-in needs to be usable; names are namespaced by the plug-in id
     (D14's separator). A plug-in with none is free in every tier.
   - **Tiers.** ``tiers: [{id, grants: [entitlement]}]`` are build-time
     bundles; the tier registry (D5) is the project's file that carries
     them. An entitlement no tier grants is allowed only if marked
     ``runtime_only: true`` on the plug-in (sold only by licence or
     purchase); otherwise it is refused at load as unreachable.
   - **The port.** ``host.ports.entitlements`` names the host's licence
     port: an interface in the SDK surface through which a plug-in asks
     whether an entitlement is granted. The licence provider (a store, a
     licence file, a server) is a plug-in implementing that port, mapped
     like any other, so the host and every feature build and test without
     it (the ``locked`` mode).
   - **Derived.** No plug-in but the provider imports a licence or purchase
     SDK: that is the capability ``purchases`` (D23), which only a provider
     declares by convention; the judgement rule's statement names it.

.. dec:: Each plug-in declares its data policy; the default keeps data dormant and restores it; deletion only by explicit user action
   :id: DEC_ADR_033_D18
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_SCAFFOLD

   Ruling :ref:`17 <adr-033-ruling-17>`.

   - ``data: {on_remove, on_lock, migrations}``. ``on_remove`` and
     ``on_lock`` are ``dormant`` (the default: data stays where it is,
     unread, and is read again when the plug-in returns) or ``none`` (the
     plug-in keeps no data). There is no automatic ``delete``: deletion is a
     user action the plug-in offers through its own feature, and the rule's
     statement says so.
   - ``migrations: [glob]`` names the plug-in's own migrations, inside its
     paths; a migration file in host paths that names the plug-in's
     namespace is a judgement finding, and a migration in another plug-in's
     paths is already an import or path finding.
   - **Proof.** The ``absent`` mode's contract, for a ``dormant`` plug-in,
     includes the restore: seed the plug-in's data, build without it, build
     with it again, read the data back. The project's harness carries it.

.. dec:: Build profiles: present plug-ins plus a tier bundle; each builds and tests; all and none implied
   :id: DEC_ADR_033_D19
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_SWEEP

   Ruling :ref:`18 <adr-033-ruling-18>`.

   - ``build_profiles: [{id, plugins: [id] | all, tier: <tier id>}]``. The
     profiles ``all`` (every plug-in, every tier's grants) and ``none`` (the
     empty host) are implied and may not be redeclared.
   - **Refused at load:** a profile naming an unknown plug-in or tier; a
     profile that keeps a plug-in but leaves out one it requires; a profile
     that leaves out an essential plug-in; a profile containing a plug-in
     whose ``sdk`` range excludes the current SDK version (D22).
   - **Proof.** Each profile is a selector run (the removal selector with
     ``{mode}`` ``profile`` and ``{profile}`` filled) on the daily sweep
     (D16); a change that edits ``build_profiles`` owes the edited profiles'
     runs.
   - *Amended 2026-12-06 by* :need:`DEC_ADR_033_D26` *and*
     :need:`DEC_ADR_033_D27` *(ruling 27):* a profile now enables or resolves
     each plug-in it keeps. A kept plug-in's requirement must be enabled or
     resolved, not only kept; a plug-in it enables must have each plug-in
     it extends enabled.

.. dec:: External plug-ins are supported now: a package source and a version range in the map entry
   :id: DEC_ADR_033_D20
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_ADAPTERS_BASE, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_DART, COMP_ADAPTERS_NODE

   Ruling :ref:`20 <adr-033-ruling-20>`.

   - A map entry with ``source: {package, version}`` is external: no
     ``root``, ``paths`` or ``kit``; it carries ``sdk``, ``entitlements``,
     ``capabilities``, ``contributes``, ``offers``, ``data`` and ``requires``
     like any other, and needs ``approved`` (D23).
   - **The import rule sees packages.** ``Reference`` gains an external form
     carrying the import's package name; each adapter with ``references``
     reports it. ``plugins.host-imports-entry-only`` forbids the package
     outside the composition root; ``imports-declared`` lets a plug-in
     import an external plug-in's package only when it ``requires`` it.
   - **The version.** The range is checked against the project's lock file
     where the adapter reads one; elsewhere the removal test's run is the
     evidence that the resolved package builds.

.. dec:: Essential, with a recorded reason: in every profile, never tier-locked, still proven removable
   :id: DEC_ADR_033_D21
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_032_D7
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CORE_RULES

   Ruling :ref:`19 <adr-033-ruling-19>`.

   - ``essential: {reason, ruled: {by, date, reason}}`` on a map entry. Only
     the user marks it: ``invariant guidelines plugins essential <id>
     --reason <why> --by <who>`` writes it at a terminal (no ``--yes``,
     ``--json`` refuses), as ``guidelines except`` does, and
     ``guidelines.user_rules_ruled`` fails an ``essential`` added without a
     new ``ruled``.
   - **Effects.** In every build profile (D19 refuses one without it); no
     ``entitlements`` (refused at load); in the presence registry, not the
     tier registry (D5). Still owes ``absent`` and passes ``empty`` (D16).
   - *Amended 2026-12-06 by* :need:`DEC_ADR_033_D27` *(ruling 28):* "in
     every build profile" means enabled in every one: a profile resolving
     an essential plug-in is refused, and it owes no ``resolved`` run.

.. dec:: The SDK is semver: plug-ins declare a range, a surface break needs a major bump, a profile outside the range is refused
   :id: DEC_ADR_033_D22
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES

   Ruling :ref:`21 <adr-033-ruling-21>`.

   - ``host.sdk.version`` is the surface's semantic version, and each plug-in
     declares ``sdk: <range>`` (a semver range). A mapped plug-in with no
     range, or a range excluding the current version, is a finding of
     ``plugins.<id>.sdk-range`` and refuses every profile containing it.
   - **A break.** No engine reads an API surface across languages, so the
     evidence is the project's own compatibility check, named by
     ``host.sdk.compat_test`` and answered by the ``fitness`` engine: Python,
     Dart, TypeScript and Swift each have such tools, and the project picks.
     A change touching the surface owes a passing run of it against the
     surface at the last released version. ``plugins.sdk-semver`` fails when
     that run is red and the major version did not rise in the same change;
     a red run with a major bump passes, and every plug-in whose range now
     excludes the version becomes a finding.
   - **Without a compat test**, ``plugins.sdk-semver`` is a judgement rule:
     the reviewer cites the surface diff and the version change.

.. dec:: Capabilities: every plug-in declares them, the SDK hands out only those, undeclared use is a finding, external plug-ins need the user's approval
   :id: DEC_ADR_033_D23
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CORE_RULES

   Ruling :ref:`22 <adr-033-ruling-22>`.

   - ``capabilities`` (block) is the project's vocabulary; the starter writes
     ``network``, ``storage``, ``files``, ``purchases``, ``notifications``,
     ``location``, ``camera``, ``microphone``. ``capability_surfaces`` maps a
     capability to the SDK globs that hand it out. A map entry declares
     ``capabilities: [name]`` from the vocabulary (refused at load otherwise).
   - **Mechanical, where the SDK separates them.** D7's ``only`` list holds
     the SDK surface minus every capability surface, plus the surfaces of the
     plug-in's declared capabilities: importing an undeclared capability's
     surface is a finding. A platform API imported directly (outside the
     project) is outside the import kind; the judgement rule names it.
   - **External plug-ins.** ``approved: {capabilities: [name], ruled: {by,
     date, reason}}`` is written only by the user through ``invariant
     guidelines plugins approve <id>`` at a terminal. An external plug-in
     whose declared capabilities are not all approved is a finding of
     ``plugins.<id>.approved``; widening its capabilities voids the approval
     until the user approves again.
   - **Not invariant's:** sandboxing and runtime enforcement stay with the
     platform and the SDK's own code; invariant checks the declarations and
     the imports.

.. dec:: An optional runtime-flag port that only narrows presence or entitlement
   :id: DEC_ADR_033_D24
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_SCAFFOLD

   Ruling :ref:`23 <adr-033-ruling-23>`.

   - ``host.ports.flags`` names the port's globs when a project has one; it
     sits in the SDK surface like the entitlement port.
   - **A judgement rule**, ``plugins.flags-only-narrow``, derived only when
     the port is named: a flag may hide a present plug-in or withhold a
     granted entitlement, never show an absent plug-in or grant an
     entitlement. ``severity`` from the block, phases design and review,
     citation, scope diff.
   - Flags never stand in for removal (D15) or for a tier (D17).

.. dec:: feature-architect and compliance-reviewer name the plug-in steps
   :id: DEC_ADR_033_D25
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_032_D10
   :affects: COMP_DATA_AGENTS

   *Design reading*, following ADR-032 D10. The rules reach every agent
   through the ruleset; these steps make the two roles that answer for them
   say so. No host and no model is named.

   - **feature-architect**, Phase 2: which plug-in each change belongs to, or
     the new map entry it adds (id, root, paths, entry, surface, requires,
     slots, entitlements, capabilities, data policy, kit parts); the
     registries and composition root it touches; the removal runs the change
     will owe. A finding it would otherwise waive is a proposed exception
     with the command for the user, never an N/A.
   - **compliance-reviewer**, Phase 2: a cited verdict on
     ``plugins.features-are-plugins``, the derived rules' findings,
     ``plugins.removal_proven``'s result, and the same proposal shape.
   - Re-rendered with ``invariant agents install`` in the same increment.

.. dec:: extends: a child drawing inside its parent's slot needs the parent enabled, and goes with it
   :id: DEC_ADR_033_D26
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_033_D7, DEC_ADR_033_D11, DEC_ADR_033_D13, DEC_ADR_033_D19
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES

   Rulings :ref:`27 <adr-033-ruling-27>`, part (1), and
   :ref:`28 <adr-033-ruling-28>`, answers (1) and (2). Items marked *design
   reading* are inferred from the rulings and the decisions above.

   - **Two ways to be in a profile** (design reading, the frame of D26 and
     D27). A build profile holds a plug-in *enabled* (its code built and its
     own surfaces on: its composition-root registration, its slot
     contributions and offered slots, its screens, commands and settings) or
     *resolved* (D27: its code built, none of its surfaces on). *Kept* means
     either. ``requires`` is about code: a kept plug-in needs each plug-in it
     requires kept. ``extends`` is about surfaces: an enabled plug-in needs
     each plug-in it extends enabled.
   - **The key** (ruled). A map entry's ``extends``, beside ``requires``: a
     list of the plug-ins (the parents) whose offered slots the entry (the
     child) draws in. Every parent must be enabled wherever the child is;
     removing any parent removes the child. In-repo and external entries
     take it alike.
   - **Imports** (ruled, ruling 28 (1)). ``extends`` grants no import: the
     child's ``imports-declared`` rule (D7) is unchanged by it. A child that
     needs its parent's code also names the parent in ``requires``, and both
     keys may name the same parent. D11's "optional integration never
     imports" holds.
   - **Refused at load** (design reading), each naming its cause: an
     ``extends`` naming no plug-in in the map, as for ``requires`` (D7); a
     child that contributes to no slot a parent offers, naming the parent's
     offered slots, since the ruling defines the relation by that
     contribution; a plug-in extending itself, which is a cycle of one.
   - **Cycles** (design reading, amends D13). The cycle check runs over
     ``requires`` and ``extends`` together and names each edge by its key
     (``a extends b requires a``): the cascade follows both keys, so such
     plug-ins could never be removed apart, which is what ruling 12
     forbids.
   - **Chains** (design reading). ``c extends b`` and ``b extends a`` is
     allowed. The profile check holds for every enabled plug-in, so enabling
     ``c`` needs ``b`` enabled, which needs ``a`` enabled; the cascade is
     transitive as ``requires``' is.
   - **The profile check** (ruled, amends D19). A build profile that enables
     a child and does not enable a plug-in it extends is refused, naming
     both and the slots the child draws in: "profile <p> enables <child>
     but not <parent>, which it extends (it draws in <slot>)". A parent the
     profile only resolves does not satisfy it, and the refusal says so: a
     parent reached only through ``extends`` cannot be resolved (D27).
   - **The cascade** (ruled, amends D7). Removing a parent removes each
     child, as with ``requires``: ``PluginMap.dependants_of`` follows both
     keys, transitively, so ``absent`` for a parent builds without its
     children and their own dependants, and a change touching a parent owes
     its children's runs as dependants (D16, :need:`DEC_ADR_033_D28`).
   - **Slots** (design reading, amends D11). A contribution to another
     plug-in's offered slot without ``extends`` stays optional integration,
     present when both are and silent otherwise. ``extends`` is the
     declared, required form of it.
   - **A resolved child** (design reading). A child the profile only
     resolves draws nothing, so its ``extends`` asks nothing of the profile;
     the code it needs is its ``requires``', which the profile keeps.
   - **Essential plug-ins** (design reading). No new refusal. An essential
     child of a parent that is not essential leaves every profile that does
     not enable the parent refused by the check above, as an essential
     plug-in's requirement already does.
   - **Not a ruling** (design reading). ``extends``, like ``requires``, is
     the project's description of its features. Adding or removing it needs
     no ``ruled`` (:need:`DEC_ADR_033_I5`).
   - **Rendered** (design reading). The plug-in map section of the rules
     page and the checklist names each plug-in's ``extends`` after its
     ``requires``.
   - **The schema** (design reading). The ruleset stays version 3. A build
     that does not know the key refuses it by name as a map entry's unknown
     key (:need:`DEC_ADR_033_I1`), so an older invariant cannot misread a
     map that uses it.

.. dec:: resolves: a build profile names the plug-ins it builds without enabling, there only for what a kept plug-in requires
   :id: DEC_ADR_033_D27
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_033_D19, DEC_ADR_033_D21
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_CORE_SWEEP

   Rulings :ref:`27 <adr-033-ruling-27>`, part (2), and
   :ref:`28 <adr-033-ruling-28>`, answer (3). Items marked *design reading*
   are inferred from the rulings and the decisions above.

   - **The key.** ``build_profiles: [{id, plugins, resolves, tier}]``:
     ``plugins`` are the profile's enabled plug-ins (or ``all``),
     ``resolves`` a list of plug-in ids, default empty. A resolved plug-in's
     code is in the build and none of its own surfaces is: no
     composition-root registration, no slot contribution or offered slot,
     no screen, command or setting of its own. It is there only because a
     plug-in the profile keeps requires it. Nothing is resolved implicitly:
     a profile names what it resolves.
   - **Refused at load** (ruled, amends D19): a profile that keeps a plug-in,
     enabled or resolved, one of whose requirements it neither enables nor
     resolves, naming both ("profile <p> keeps <a> but neither enables nor
     resolves <b>, which it requires"); a profile resolving a plug-in that a
     plug-in it enables extends (D26); and the implied ``all`` resolves
     none.
   - **Essential plug-ins** (ruled, ruling 28 (3), amends D21). D21's "in
     every profile" means enabled in every profile: a profile that resolves
     an essential plug-in is refused ("profile <p> only resolves <id>, which
     is essential; an essential plug-in is enabled in every profile"), as
     one leaving it out is. An essential plug-in owes no ``resolved`` run
     (:need:`DEC_ADR_033_D28`).
   - **Refused at load** (design reading), each naming its cause:
     ``resolves`` naming no plug-in in the map; a plug-in both enabled and
     resolved; a declared profile with ``plugins: all`` and a non-empty
     ``resolves`` (nothing is left to resolve); a resolved plug-in that no
     plug-in the profile enables requires, directly or through other
     resolved ones, which is the ruling's "there only because an enabled
     plug-in requires them" and the shape of D17's refusal of a tier grant
     no plug-in declares. The implied ``none`` resolves none.
   - **A resolved plug-in's own requirements** (design reading). Its code is
     in the build and imports what it requires (D7), so the ruled refusal
     above covers it: each of its requirements is enabled or resolved too.
   - **The SDK range** (design reading, D22). It holds for every kept
     plug-in, resolved ones included: their code builds against the SDK.
   - **Tier** (design reading). A resolved plug-in's entitlements are not
     the profile's concern: none of its features can be reached.
   - **Edited profiles** (design reading, D16). A profile whose
     ``resolves`` differs from the base branch's is edited and owes its
     run, as one whose ``plugins`` or ``tier`` differs does.
   - **Rendered** (design reading). The rules page and the checklist name a
     profile's resolved plug-ins after its enabled ones ("resolves a, b"),
     and the removal contract's ``profile`` line says that the resolved
     plug-ins' code is built with their surfaces off. The starter's comment
     on ``build_profiles`` names the key; the block's digest is over its
     data, so no project's block reads as changed.
   - **Not a ruling** (design reading). A profile is the project's own list;
     editing ``resolves`` needs no ``ruled``.

.. dec:: The removal runs learn extends and resolves: the cascade follows both keys, and a resolved run proves a required plug-in's code builds with its surfaces off
   :id: DEC_ADR_033_D28
   :status: accepted
   :part_of: DEC_ADR_033
   :amends: DEC_ADR_033_D15, DEC_ADR_033_D16
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_CORE_SWEEP, COMP_DOMAINS_SWEEP

   Rulings :ref:`27 <adr-033-ruling-27>`, "carry both through ... the
   removal test's selector modes", and :ref:`28 <adr-033-ruling-28>`,
   answers (3) and (4).

   - **The cascade** (ruled, D26). ``absent`` builds without the plug-in and
     its transitive dependants through ``requires`` and ``extends``; per
     change, each such dependant of a touched plug-in owes its runs
     (``removal_owed`` reads ``dependants_of``). The contract on the rules
     page says "its dependants, through requires and extends".
   - **The resolved run** (ruled, ruling 28 (4)). A fourth mode,
     ``resolved`` (key ``resolved:<id>``), for every plug-in another one
     names in ``requires``, unless it is essential (ruling 28 (3)). The
     build: every plug-in enabled but this one, whose code is in the
     build's inputs while its composition-root registration, slot
     contributions, offered slots and own screens and commands are off; the
     plug-ins that extend it, and their dependants through both keys, are
     left out as ``absent`` leaves them out. It builds and its tests pass,
     so a profile resolving it can be built.
   - **When it is owed** (ruled). Wherever the plug-in's ``absent`` is
     owed: the plug-in touched, or a dependant of a touched one (D16). The
     daily matrix runs it after the plug-in's ``absent`` and ``locked``.
   - **The selector** (design reading). Its fields stay ``{plugin}``,
     ``{mode}`` and ``{profile}``; ``resolved`` is a new value of
     ``{mode}``, filled from the plug-in's own ``removal_test`` or the
     block's, as ``absent`` is. Each project's harness learns it,
     invariant's own included (``tests/test_plugin_removal.py``, generated
     from the matrix, which owes ``resolved:configure``). The sweep record's
     ``removal`` entries take any mode as a value, so the mode is additive
     there and the record stays version 1 (:need:`DEC_ADR_033_I4`).
   - **The profile run** (design reading, D27). Unchanged in shape; its
     contract names the resolved plug-ins.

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

As built
--------

.. dec:: ADR-033 increment 1 as built: ruleset version 3, the plugins block's schema and load-time validation, the judgement rule, adopt and the rules page
   :id: DEC_ADR_033_I1
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_DATA_SCAFFOLD, COMP_DOMAINS_DOCS, COMP_ADAPTERS_BASE, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_DART, COMP_ADAPTERS_NODE, COMP_ADAPTERS_SWIFT_XCODE

   The build settles what D1, D2, D6, D9, D11 to D13, D17 and D19 to D23
   left open for this increment. Every item below is a *design reading*;
   none changes a ruling.

   - **Versions.** This build reads versions 1, 2 and 3. Version 3 is
     version 2 plus the top-level ``plugins`` block, read only there; a
     ``plugins`` key in a version-1 or version-2 file is an unknown key named
     as a version-3 key ("set version: 3"). A version this build does not
     read is still refused by that one problem, before any key is judged.
   - **One owner, no new arrow.** The block's model (``PluginMap``,
     ``PluginHost``, ``Plugin``, ``PluginSource``, ``Slot``, ``Tier``,
     ``BuildProfile``, ``Namespace``, ``PluginRegistry``, ``Essential``,
     ``Approval``, ``DataPolicy``), its reader and its semantic-version
     ranges (``SemVer``, ``SemverRange``) live in ``core/guidelines`` beside
     the layer map, as D1 places them; the reader is a method family of the
     one validation pass, so every problem is collected and the ruleset is
     refused whole. No module and no arrow is added.
   - **The tier words.** ``core/guidelines`` is one of the modules the
     model-agnostic scan (ADR-012 D11, ruling 13) keeps free of the agent-tier
     vocabulary, and the block's ``tiers`` and a profile's ``tier`` are that
     word for a different thing: a project's sales bundles of entitlements.
     So each key is named once (``PLUGIN_TIERS_KEY``, ``PROFILE_TIER_KEY``),
     those two definitions are the scan's named exceptions, and the model's
     attributes are ``PluginMap.tier_bundles`` and ``BuildProfile.tier_id``.
   - **Shape.** Every key of D2's block is optional with D2's value as its
     default, except ``map``, which is required as the layer block's is.
     ``owner`` defaults to ``project``, as the layer block's does; the
     starter writes ``owner: user``. ``severity`` is ``blocker``, ``warn``
     or ``off``; ``evidence`` is ``imports``, ``fitness`` or ``judgement``.
     ``separator`` is a non-empty string with no whitespace. An empty
     ``map`` derives nothing and adds the note "the plugins map names no
     plug-in"; the starter's block loads with that one note.
   - **Ids.** A plug-in, tier, build-profile and host-slot id is lowercase
     letters and digits in hyphen-joined runs (``[a-z0-9]+(-[a-z0-9]+)*``),
     unique within its list; a plug-in's offered slot id, and each of its
     entitlements, is its id, the separator, and such a run
     (``example-feature.panel``).
   - **A map entry** takes ``id``, ``title``, ``root``, ``paths``,
     ``exclude``, ``entry``, ``surface``, ``requires``, ``sdk``,
     ``entitlements``, ``runtime_only``, ``capabilities``, ``contributes``,
     ``offers``, ``data``, ``removal_test``, ``kit_skip``, ``ruled``,
     ``essential``, ``source`` and ``approved``, and nothing else. An in-repo
     entry needs ``root`` and a non-empty ``paths``. An external one
     (``source: {package, version}``, D20) refuses ``root``, ``paths``,
     ``exclude`` and ``kit_skip``, the paths' and kit's own keys; its
     ``version`` is a range. ``approved`` (D23) belongs to an external entry
     only; its shape is ``{capabilities, ruled}``, and recording it is
     increment 5's command. ``kit_skip`` names kit parts and needs the
     entry's ``ruled`` (D6). ``data`` is ``{on_remove, on_lock,
     migrations}``, each policy ``dormant`` (the default) or ``none``.
   - **Refused at load, each naming its cause:** a duplicate id; a
     ``requires`` naming no plug-in (D7); a ``requires`` cycle, named in
     order with the first id repeated, a self-requirement included (D13);
     a contribution to a slot neither the host nor any plug-in declares, and
     an offered slot not namespaced by its plug-in's id (D11); an
     entitlement not namespaced by its plug-in's id, an entitlement no tier
     grants on a plug-in without ``runtime_only: true``, and a tier granting
     an entitlement no plug-in declares (D17); ``essential`` without its
     ``reason`` and ``ruled``, and an essential plug-in with entitlements
     (D21); a capability outside the block's vocabulary, in an entry, an
     approval or ``capability_surfaces`` (D23); an ``sdk`` range, a source
     ``version`` or ``host.sdk.version`` that does not parse (D22); a
     build profile naming an unknown plug-in or tier, keeping a plug-in but
     not one it requires, leaving out an essential plug-in, or, where
     ``host.sdk.version`` is set, holding a plug-in with no ``sdk`` range or
     one excluding that version, and a profile declared as ``all`` or
     ``none`` (D19, D22); a removal selector naming a field other than
     ``{plugin}``, ``{mode}`` and ``{profile}``, or missing ``{plugin}`` or
     ``{mode}`` (D3); a registry with a ``path`` and no ``entry`` or the
     reverse, or an ``entry`` with no named group ``id`` (D5); a namespace
     ``key`` with no named group ``key`` (D14).
   - **Build profiles.** ``tier`` is optional and, when given, names a
     declared tier. The implied ``all`` and ``none`` are not checked at
     load: a plug-in outside the SDK range is its own derived finding
     (increment 5), and refusing ``all`` for it would refuse the ruleset
     for a finding.
   - **The composition root inside a plug-in (D9)** is checked at load only
     for a composition-root entry that names a file outright (no glob
     character): a file inside a plug-in's paths, outside its ``exclude``,
     is refused. A globbed root can only be compared with the plug-ins'
     paths over the files of the tree, so that check moves to increment 2,
     where the derived import rules read the tree.
   - **Semantic versions (D22).** A version is ``MAJOR.MINOR.PATCH`` with an
     optional pre-release; a range is ``||``-joined alternatives of
     space-joined comparators, each ``>=``, ``>``, ``<=``, ``<``, ``=`` or
     bare, ``^`` or ``~`` before a full version, or ``*``. Pre-release
     versions order as semantic versioning orders them.
   - **The judgement rule** is D2's statement and fix guidance verbatim (the
     fix as the statement's second paragraph, "Fix: ...", as
     :need:`DEC_ADR_032_I1A` writes it) in a new starter section
     ``plugins`` titled Plug-ins. The rule and the block carry ``origin:
     {set: defaults, version: 2}``; the defaults shipped before them keep
     version 1, since they did not change. So ``doctor``'s defaults row,
     which reads the block's origin too, tells a project that adopted the
     version-1 set that ``adopt`` has something new.
   - **The kit's tests part (D6) is in this increment**, because the starter
     writes it. ``Adapter.test_globs`` is ``source_globs``' sibling: the
     globs, relative to a plug-in's root, that the adapter's
     ``is_test_file`` convention names, spelled for the one glob matcher
     (``*`` crosses ``/``): Python's ``test_*.py``, ``*/test_*.py``,
     ``*_test.py``, ``conftest.py``, ``*/conftest.py``, ``tests``,
     ``*/tests``, ``test`` and ``*/test``; Dart's three test directories;
     TypeScript and JavaScript's ``.test.`` and ``.spec.`` files and
     ``__tests__``; Swift's ``*Tests`` and ``*Tests.swift``. ``domains/docs``'
     ``default_source_globs``' sibling ``default_test_globs`` fills the
     template's ``{{tests}}``; where no configured ecosystem names any, the
     part is written empty, never ``**``, which would call every file a
     test.
   - **Adopt.** ``merge_defaults`` adds the block, when absent, before
     ``rules`` and after the layer block, stamps its origin, and raises the
     version to 3; a present block is never rewritten. ``DefaultsMerged``
     and ``Adoption`` say whether it was added and that its map names no
     plug-in yet. The judgement rule is not a baselined kind, so no
     baseline is recorded for it. ``default_standings`` lists the block as
     ``plugins``: current while untouched, diverged once filled, and never
     offered to ``--update``, since its map is the project's.
   - **The rules page and the checklist** end with a "Plug-in map" section
     whenever the ruleset has the block: the host's composition root, SDK
     surface and version, slots, capability vocabulary, tiers, build
     profiles and each plug-in's id, title, paths or source, requirements
     and entitlements, or the sentence that the map names no plug-in yet.
   - **invariant's own ruleset is left at version 2.** Its adoption is
     increment 7's; nothing here renders or edits it.
   - **Not in this increment:** derived rules (2, 3), the ``listed`` and
     ``exists`` kinds (3), the removal gate (4), the terminal commands and
     ``guidelines.user_rules_ruled`` over the block (5), the agent steps
     (6), invariant's map (7).

.. dec:: ADR-033 increment 2 as built: the derived import rules, the boundary lists' except, Reference's external form and the evidence fallbacks
   :id: DEC_ADR_033_I2
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_FINDINGS, COMP_CORE_RULES, COMP_DOMAINS_GUIDELINES, COMP_ADAPTERS_BASE, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_DART, COMP_ADAPTERS_NODE

   The build settles what D7, D9, D10, D20 and D23 left open for the import
   rules, and carries ruling :ref:`26 <adr-033-ruling-26>`. Every item but
   ruling 26 is a *design reading*; none changes a ruling.

   - **The derived rules.** From a map naming at least one plug-in, the load
     derives, beside the layer rules and as their sibling (Interpreter over
     the map's data, ``patterns.rst#gof.interpreter``):

     - ``plugins.host-imports-entry-only`` (D9, D20): applies to every
       project source file (the configured adapters' ``source_globs``, which
       ``core/rules`` hands the load as it hands ``engines``; ``**`` where
       none is handed), less the composition root (its ``exclude``) and less
       every file a plug-in holds. It forbids every in-repo plug-in's files
       and every external plug-in's package.
     - ``plugins.composition-root-entry-only`` (D9), derived when
       ``host.composition_root`` names a glob: applies to the root, forbids
       every in-repo plug-in's files except its ``entry``. An external
       plug-in's package is the root's to import.
     - ``plugins.<id>.imports-declared`` (D7, D10, D23), one per in-repo
       plug-in: applies to its ``paths`` less its ``exclude``; it may
       reference only its own files, the host's SDK surface less every
       capability surface it does not declare, the surface of each plug-in
       it requires (its ``surface``, else its ``entry``, D7's default), and
       the surface of each capability it declares; it may import an
       external plug-in's package only when it requires that plug-in.

     Section ``plugins`` (titled Plug-ins, declared when the ruleset does not
     declare it), phases design, review and landing, severity and owner the
     block's; a block at ``severity: off`` pauses them all, as the layer
     map's does. Each statement is written from the titles with its fix as a
     second paragraph; the rendered rule says "Derived from the plugins map
     (...): change the map, not this rule".
   - **A file's plug-in is the map's to say.** Which plug-in holds a file is
     read through the map (its ``paths`` less its ``exclude``), as a layer
     rule reads the layer map (ADR-032 D2): the rendered ``forbid``, ``only``
     and ``except`` lists say the rule in globs, and ``core/findings``
     decides each target through the map, one function per derived rule
     (Strategy, ``patterns.rst#gof.strategy``), so an ``exclude``
     counts on both sides of an import. A source file two plug-ins hold is
     one unanswerable finding of each one's ``imports-declared``, naming
     both, whatever the evidence (D12); the fix is an ``exclude``.
   - **The entry point (D9).** ``plugins.<id>.entry`` does not fit the import
     derivation (it judges the map, not an import), so it is left to the
     structure rules of increment 3. Until then a mapped plug-in with no
     ``entry`` is a load note ("plug-in <id> names no entry point, so the
     composition root may import none of its files"), and the composition
     root's rule forbids every file of it.
   - **An empty SDK surface (D10)** with an in-repo plug-in mapped is a load
     note ("the host SDK surface names no file, so a plug-in may import no
     host code"), and each ``imports-declared`` statement says the same, so
     ``guidelines show`` says so.
   - **The composition root inside a plug-in (D9, the check I1 moved
     here).** A globbed composition-root entry is compared with the plug-ins
     over the files of the tree at load: ``core/rules`` hands the load a
     callable listing the tree's files (tracked, and untracked but not
     ignored), asked only when the block has a globbed root and an in-repo
     plug-in. A file both name is refused, naming the glob, the file and the
     plug-in. A load with no such callable (the base branch's ruleset, a
     schema-only read) makes no comparison; one whose callable cannot list
     the files notes that the comparison was not made.
   - **The boundary lists' ``except`` (D9).** A version-3 key of a
     ``boundary`` check on the ``imports`` engine: globs taken back out of
     the ``forbid`` or ``only`` list, so ``forbid: [A] except: [B]`` forbids
     A less B and ``only: [A] except: [B]`` allows A less B. Validated at
     load: a list of project globs, not empty; refused on a ``fitness``
     check; a glob the list itself names is refused, since it would take the
     whole glob back; in a version-2 or older file it is named as a
     version-3 key. The derived rules render theirs with it.
   - **``Reference``'s external form (D20).** ``Reference`` gains
     ``package``: ``None`` for a project file; for an import from outside
     the project, the package's name, with an empty ``target``
     (``Reference.external``). Python reports an absolute import whose
     first segment is no project module by that first segment, unless it is
     the standard library's (``sys.stdlib_module_names``, ``__future__``
     with it); Dart a ``package:`` name no ``pubspec.yaml`` of the project
     declares (``dart:`` is the SDK's); TypeScript and JavaScript a bare
     specifier the config does not resolve, ``@scope/name`` for a scoped
     one, never a Node builtin (bare or ``node:``) or any specifier with a
     scheme. A boundary rule judges an external reference only by its
     check's ``packages`` (the external plug-ins' import names it forbids,
     set only on a derived rule), so every other boundary rule keeps
     ignoring it and no current finding changes. An external finding's
     fingerprint is taken from its line and ``package:<name>``, so it is
     baselined like any other.
   - **Import names (ruling 26).** ``source`` takes ``import: [names]``, a
     list of non-empty strings; without it the package name is the one
     import name. Names compare normalised: lowercase, ``-`` and ``_``
     alike. Python's name is the module's first segment, so a namespace
     package is named by it.
   - **The fallbacks by the block's ``evidence``.** ``imports`` derives
     ``boundary`` rules on the ``imports`` engine and, like the layer map,
     is refused when no configured adapter reads imports, naming
     ``evidence: judgement`` and ``evidence: fitness`` with ``plugins.test``.
     ``fitness`` (the parent session's design reading, from the record's
     "the import rules fall back as the layer rules do"): the block takes a
     ``test`` selector exactly like ``layers.test``, required with
     ``fitness`` and refused otherwise, and every derived import rule is a
     ``fitness`` boundary naming it, unbaselined (ADR-032 D3). ``judgement``
     derives judgement rules (citation, scope diff) with the same
     statements, as ADR-032 D3 does for layers. Both blocks read ``test``
     through one helper, for which ``test: null`` is no test: beside
     ``imports`` or ``judgement`` evidence it loads as an absent key does,
     where the layer map used to refuse it, and with ``fitness`` it is
     still refused as missing. Accepted at review: a null names no
     selector, so no rule a valid ruleset derives changes.
   - **Rules like any other.** Selected by ``guidelines show``, rendered on
     the rules page and the checklist, baselined (an ``imports`` boundary),
     their ids checked against the declared rules' need ids as the layer
     rules' are. Their exceptions, severity and retirement are the block's:
     the block carries no exception key yet, so ``guidelines except``,
     ``loosen`` and ``retire`` refuse a derived plug-in rule naming the block
     and the baseline, and ``guidelines.user_rules_ruled`` leaves them to the
     block's own ruling (increment 5).
   - **Not in this increment:** ``plugins.<id>.entry`` and the other
     structure rules (3), the removal gate (4), the user's rulings on the
     block (5).

.. dec:: ADR-033 increment 3 as built: the exists and listed kinds, the kit, entry, registry and namespace rules
   :id: DEC_ADR_033_I3
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_FINDINGS, COMP_CORE_RULES

   The build settles what D5, D6, D9 and D14 left open for the structure
   rules. Every item below is a *design reading*; none changes a ruling.

   - **Two kinds, version 3 only.** ``exists`` and ``listed`` join ``KINDS``
     and ``BASELINE_KINDS`` (:need:`DEC_ADR_033_D1`), and the kinds
     ``core/findings`` evaluates. In a version-1 or version-2 ruleset either
     is named as a version-3 kind. A written ``exists`` check takes ``root``
     (one project folder, no glob character) and ``globs`` (a non-empty
     list, each relative to ``root``: no leading ``/`` and no ``..``); a
     written ``listed`` check takes ``file`` (one project file), ``entry`` (a
     regular expression with a named group ``id``) and ``ids`` (a list of
     strings, which may be empty).
   - **Tree kinds, asked by the change.** Both judge the final tree, not a
     changed file's lines, so each is asked once per rule, when the change
     touches (present or gone) a file the rule's ``applies_to`` covers, as a
     ``fitness`` rule is asked once (ADR-010 D10: no change scans the
     whole tree). ``exists`` reads the tree's file list, a new ``tree_files``
     callable ``core/rules`` hands ``core/findings`` beside ``read`` (the one
     listing the load already uses, tracked and untracked but not ignored);
     without it, or when it cannot list, the rule is one unanswerable
     finding. ``listed`` reads its file through ``read``; a file that is not
     UTF-8 text is unanswerable.
   - **Where a finding sits.** An ``exists`` finding sits at ``root``: "no
     file under <root> matches <globs>". A ``listed`` finding sits at
     ``file``: a missing id at no line ("<id> is not in <what>"), an extra id
     at the line its entry starts on ("<what> names <id>, which <whose> does
     not"), a missing file as one finding. Every one is fingerprinted from
     the rule, what kind of finding it is and the id or root (never a line
     number), so the ratchet holds it as it holds a ``pattern`` finding. A
     folder holds a baseline entry as a file does: it is touched when the
     change touches a file under it (``findings.touches``, which the ratchet's
     stale entries and ``--prune`` both read), ``--prune`` keeps an entry
     whose folder still exists, and the rule still holds a finding at its
     own anchor (``guidelines.anchored``) whatever its ``applies_to``.
   - **The derived rules.** From a map naming at least one plug-in, beside
     the import rules of :need:`DEC_ADR_033_I2` and as their sibling
     (Interpreter, ``patterns.rst#gof.interpreter``), whatever the block's
     ``evidence`` (which is about the import graph, so these rules are
     always mechanical):

     - ``plugins.<id>.entry`` (D9), one per in-repo plug-in: an ``exists``
       check at its ``root`` over its ``entry`` globs (each spelled relative
       to the root). A plug-in with no ``entry`` derives the rule with no
       glob, so its finding is "names no entry point". This is the rule
       :need:`DEC_ADR_033_I2` left to this increment; its load note stays, as
       the load's word on what the composition root may import.
     - ``plugins.<id>.kit-<part>`` (D6), one per in-repo plug-in and kit part:
       ``exists`` at the plug-in's ``root`` over the part's globs. A part in
       the entry's ``kit_skip`` (which needs its ``ruled``, increment 1)
       derives nothing for that plug-in. A part with no glob (the starter's
       ``tests`` where no configured ecosystem names any) derives nothing for
       any plug-in, and the load notes it, since a rule with nothing to look
       for would fail every plug-in.
     - ``plugins.presence-registry`` (D5): ``listed`` over the presence
       registry, ``ids`` every plug-in, in-repo and external, in map order;
       ``plugins.tier-registry``: ``listed`` over the tier registry, ``ids``
       every plug-in that names an entitlement (an essential one never does,
       increment 1 refuses it; a ``runtime_only`` one is listed, since D5
       names every plug-in needing an entitlement). A registry with no
       ``path`` derives no rule, and both the load notes and the rules
       page's plug-in map say so ("no presence registry is named, so
       plugins.presence-registry is not derived").
     - ``plugins.<id>.namespace-<kind>`` (D14), one per in-repo plug-in and
       namespace: a ``pattern`` rule (``regex``, ``in: any``, since the
       files keys are declared in are often data no adapter masks) over the
       plug-in's root joined with the namespace's ``in`` globs, less the
       plug-in's ``exclude``; its ``match`` is the namespace's ``key``
       expression, and a new derived-only ``Check.key_prefix`` holds
       ``<id><separator>``: a line is a finding when a match's ``key`` group
       does not start with it. A lookahead written into the group cannot say
       this, since a search may start a match inside a key, so the
       requirement is carried beside the expression and the rules page says
       it in words. A namespace's ``kind`` becomes part of a rule id, so it
       is now refused at load unless it is lowercase letters and digits in
       hyphen-joined runs (increment 1 took any text).

     What brings each into play: the entry and kit rules apply to the
     plug-in's ``paths`` less its ``exclude``, the registry rules to the
     registry file and the paths of every plug-in they list, and all of these
     also to the ruleset's own file where the load knows its place, so a
     change that only edits the map (an external plug-in, a new entry)
     re-checks them. Section, phases, severity and owner are the block's, as
     for the import rules; ``severity: off`` pauses them. Each statement is
     written from the titles with its fix as a second paragraph, and the
     rendered rule says "Derived from the plugins map (...)".
   - **Rules like any other.** Selected by ``guidelines show``, rendered on
     the rules page (the plug-in map section also names each registry and
     namespace), baselined, refused by ``guidelines except``, ``loosen`` and
     ``retire`` as every derived plug-in rule is (:need:`DEC_ADR_033_I2`).
   - **Not in this increment:** the removal gate (4), the user's rulings on
     the block (5).

.. dec:: ADR-033 increment 4 as built: the removal proof, its owed runs per change, its gate and the daily matrix
   :id: DEC_ADR_033_I4
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_FINDINGS, COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_DATA_PROFILES, COMP_CORE_SWEEP, COMP_DOMAINS_SWEEP, COMP_CMD_SWEEP

   The build settles what D3, D15, D16 and D19 left open for the removal
   proof. Every item below is a *design reading*; none changes a ruling.

   - **A removal run is a value.** ``core/guidelines`` owns ``RemovalRun``
     (``patterns.rst#domain.value-object``): a mode, the plug-in it is for
     (empty for ``empty`` and ``profile``), the build profile (empty but for
     ``profile``) and the filled selector, ``None`` where nothing names one.
     Its key is ``absent:<id>``, ``locked:<id>``, ``empty`` or
     ``profile:<id>``. A template is filled by ``str.format`` with the three
     fields, the ones a run does not use as the empty string, so ``{plugin}``
     is empty for the empty host (D16). The plug-in's own ``removal_test``
     fills its ``absent`` and ``locked``; the block's fills them where it
     has none, and is the only one that fills ``empty`` and every profile,
     which belong to no plug-in. A profile run needs ``{profile}`` in the
     block's selector: without it no profile can be told from another, so
     no profile run is filled, and the load notes it ("plugins.removal_test.
     selector names no {profile}, so no build profile has a removal run of
     its own"); a null block selector with a plug-in mapped notes that the
     empty host and the profiles have none.
   - **Which runs a change owes (D16), pure.** ``removal_owed(block,
     touched, sources, edited_profiles)`` reads the touched paths, present
     and gone, through the map (``paths`` less ``exclude``): each plug-in
     holding one, then each transitive dependant of those through
     ``requires``, owes ``absent`` and ``locked``, in map order; ``empty`` is
     owed when a touched path no plug-in holds is a project source file (the
     adapters' source globs, ``**`` where none is known, as the host rule
     reads them) or names the SDK surface or the composition root; each
     edited build profile owes its run, mode ``profile``. Nothing else is
     owed: no implied profile and no untouched plug-in, so no change owes
     the matrix. An external plug-in has no paths, so it is owed only as a
     dependant.
   - **Essential plug-ins (D21).** They owe ``absent`` and ``empty`` like
     any other. They owe no ``locked``: an essential plug-in is never
     tier-locked and carries no entitlement, so its locked build is its
     present one. A free plug-in that is not essential still owes
     ``locked``, which proves it builds and tests with nothing granted.
   - **An edited profile (D19).** A declared profile whose id is new or
     whose plug-ins or tier differ from the base branch's ruleset, read
     where ``guidelines.user_rules_ruled`` reads it, and only when the change
     touches the ruleset (in a store project, always). A base copy that
     cannot be read makes every declared profile edited: the runs are still
     recordable, and none is skipped on a read that failed.
   - **The gate.** ``plugins.removal_proven`` is a registered rule in
     ``core/rules``, ``block`` in ``standard`` and ``strict`` and ``warn`` in
     ``loose``, riding the landing entry beside ``guidelines.blocking_verdicts``
     (``core/machines``' ``GUIDELINES_GATES``), so it rides wherever a ruleset
     is configured and is N/A where the ruleset has no plugins block, its
     map names no plug-in, or the block is paused (``severity: off``, ruling
     13 of ADR-032). It fails on a ruleset that does not load and on a
     changed set that cannot be established, as every gate needing them
     does. Each owed run is answered by ``core/findings.fitness_answer`` over
     the pipeline's ``test_runs`` and the tree's signature, ADR-032 D3's one
     reading: a pass is clean; a red run fails, naming it and the fix "make
     it pass, then record it: invariant pipeline test --selector <filled>";
     no run over the final tree (or one that executed nothing, or carried a
     hazard) is missing and fails with that line.
   - **An owed run with no selector is the derived rule's, not the gate's.**
     A plug-in with none, its own or the block's, has no run to record; the
     gate names it in its detail as not owed, and ``plugins.<id>.removal-test``
     holds the finding, which is baselined. So a project without a harness
     yet baselines its findings and is not blocked by the gate on every
     change, as D3 asks; each new plug-in owes a selector at once.
   - **``plugins.<id>.removal-test`` (D3)** is derived for every plug-in,
     in-repo and external, beside the structure rules of
     :need:`DEC_ADR_033_I3` and in the same way (Interpreter,
     ``patterns.rst#gof.interpreter``). It judges the map, not the tree, so
     its check is a derived-only tree kind, ``declared``
     (``patterns.rst#gof.strategy``, one more evaluator behind the tree
     kinds' seam): its ``root`` is where the finding sits (the plug-in's
     root, an external one's at the ruleset's own file) and its ``test`` the
     selector the plug-in's runs are filled from, or none. With none it is
     one finding, "names no removal test: neither its map entry nor
     plugins.removal_test gives a selector", fingerprinted from the rule, the
     kind of finding and the anchor, so a baseline holds it. ``declared`` is
     not one of the kinds a ruleset may write (D1's two new written kinds
     stay ``exists`` and ``listed``): written in a rule it is refused as an
     unknown kind. It is baselined, and asked once, like ``exists``, when the
     change touches the plug-in's paths or the ruleset.
   - **The contract on the rules page (D15, D16, D18, D19).** The rules page
     and the checklist's plug-in map section say the removal test's
     selector, each plug-in's own, and the contract the project's harness
     meets: ``absent`` builds without the plug-in's and its dependants'
     paths in the build's inputs and without their composition-root
     registration and registry entries, never by a runtime flag; its slots
     and contributions are gone; a ``dormant`` plug-in's data is seeded,
     built without it, built with it again and read back. ``locked``,
     ``empty`` and ``profile`` as D16 and D19 say. The harness is the
     project's; invariant states the contract and records the result.
   - **The daily matrix (D16, D19).** ``invariant sweep run`` asks
     ``core/rules.removal_matrix`` for every run the map names (each
     plug-in's ``absent`` and ``locked``, ``locked`` skipped for an
     essential one, ``empty``, then every declared build profile and the
     implied ``all`` and ``none``) and runs each filled one alone through
     ``commands.test_one``, as ``invariant pipeline test --selector``
     spawns it, after the suite. The record gains ``removal``: ``null``
     where no map names a plug-in, the ruleset does not load, the block is
     paused or ``commands.test_one`` cannot be formed (a note says which),
     else one entry per run, ``{key, mode, plugin, profile,
     selector, outcome}``, outcome ``pass``, ``fail`` (red, or nothing
     executed) or ``unfilled`` (no selector, never run). The field is
     additive: a record without it reads as ``null``, and the record stays
     version 1.
   - **What the sweep files.** A red run is a finding ``removal:<key>``,
     diffed, deduplicated and filed like a test's red. When the last sweep
     recorded no matrix, the matrix's reds are reported and not filed, as
     floor keys are when the last sweep measured no coverage; an
     ``unfilled`` run is the derived rule's finding and is never filed.
     ``sweep run`` prints one line for the matrix: its runs, how many
     passed, were red and were unfilled.
   - **A stale matrix.** ``sweep.fresh`` reports the last sweep's age as
     before; where the ruleset's map names a plug-in and some removal
     selector is set, a last sweep that recorded no matrix fails it too,
     naming that the matrix was not run. A fresh sweep with a matrix holds
     the matrix fresh, since one run writes both. It still only warns.
   - **Not in this increment:** the user's rulings on the block (5), the
     agent steps (6), invariant's own map and harness (7).

.. dec:: ADR-033 increment 5 as built: the user's rulings on the map at a terminal, user_rules_ruled over the block, the SDK's semver and the flag port
   :id: DEC_ADR_033_I5
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_FINDINGS, COMP_CORE_RULES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES

   The build settles what D21, D22, D23 and D24 left open for the user's
   rulings on the map. Every item below is a *design reading*; none changes
   a ruling.

   - **The two commands (D21, D23).** ``invariant guidelines plugins
     essential <id> --reason <why> --by <who>`` writes the map entry's
     ``essential: {reason, ruled: {by, date: today, reason}}``, the one
     ``--reason`` serving both, as ``guidelines except`` writes its entry.
     ``invariant guidelines plugins approve <id> --by <who> --reason <why>``
     writes an external entry's ``approved: {capabilities, ruled}``, its
     capabilities the entry's declared ones as they stand, in their order:
     approving fewer than are declared would leave the finding standing, so
     there is no option naming a subset. Each replaces the entry's older
     value (a changed reason, an approval voided by widening). Both share
     ``rules loosen``' confirmation (a terminal on stdin, no ``--json``, no
     ``--yes``), the line edit read back as exactly the ruleset meant, the
     validation against the registry, the docs lock and the "changed since
     the plan" refusal of :need:`DEC_ADR_032_I2` (``RulingEdit``,
     ``write_edit``). Refused, exit 2, naming the fix: no ruleset or one that
     does not load, no plugins block, a plug-in id the map lacks, an
     essential plug-in with entitlements, an approval for an in-repo
     plug-in, the same essential reason or an approval already covering
     exactly the declared capabilities (nothing to record), and a result
     that does not validate (a build profile leaving out the plug-in made
     essential is named by the load's own refusal). An agent's hand edit of
     either is already denied by ``config.rulings_by_user``, which reads every
     ``ruled`` mapping in the ruleset (``plugins.map[<id>].essential.ruled``
     and ``.approved.ruled`` among them); this increment adds no hook.
   - **The line edit.** ``core/guidelines.set_plugin_ruling`` replaces one
     key's value in one map entry, or appends the key at the entry's end,
     every other byte kept; a block, map or entry written in flow style is
     ``EditUnwritable`` and the entry is printed to add by hand.
   - **``guidelines.user_rules_ruled`` over the block (D21, D23, D6).**
     ``unruled_changes`` reads the plugins block beside the layer map. Whatever
     the block's owner, since these keys are the user's rulings by their
     nature: an ``essential`` added or changed (reason or ruling), an
     ``approved`` added or changed, and a ``kit_skip`` gaining a part each
     need their own ``ruled`` (the essential's, the approval's, the entry's)
     set and equal to none the base's block held anywhere (the block's, an
     entry's, an essential's or an approval's), as an exception added needs
     one (:need:`DEC_ADR_032_I2`). Removing an essential or an approval needs
     nothing: the plug-in then owes more, not less. Where the base's block is
     ``owner: user``, the block narrowed needs the block's ``ruled`` set and
     different from the base's: the block removed, its ``severity`` lowered,
     made the project's, its ``evidence`` or ``test`` changed,
     ``host.sdk.compat_test`` dropped, a kit part, a namespace or a
     capability surface dropped, a capability surface losing a glob, or a
     registry's ``path`` unset. Adding or removing a plug-in, and editing an
     entry's paths, needs nothing: the map is the project's list of its
     features, and its rules follow it. The derived rules stay the block's,
     never ruled one by one (:need:`DEC_ADR_033_I2`).
   - **``plugins.<id>.sdk-range`` (D22)**, one per plug-in, in-repo and
     external, derived when ``host.sdk.version`` is set, since a range is a
     range over that version; with none set the load notes that no range
     rule is derived. Its check is a derived-only tree kind, ``ranged``,
     anchored where ``plugins.<id>.removal-test`` is (the plug-in's root, an
     external one's at the ruleset's own file): no ``sdk`` is one finding,
     "declares no sdk range"; a range excluding the version is one finding
     naming both. The excluded finding is fingerprinted with the version too,
     so a baseline taken at one version does not hold it at the next. Asked
     once, like ``declared``, when the change touches the plug-in's paths or
     the ruleset; baselined.
   - **``plugins.<id>.approved`` (D23)**, one per external plug-in, on a
     derived-only tree kind ``approved`` anchored at the ruleset's own file:
     each declared capability the entry's ``approved`` does not list is one
     finding naming them ("capabilities camera are not approved by the
     user"), "not approved yet" where there is no approval; none declared is
     clean. Its fingerprint carries the unapproved names, so widening an
     approved plug-in's capabilities is a new finding, never held by a
     baseline of the old one: the approval is void until ``approve`` runs
     again. Baselined, asked once when the change touches the ruleset.
   - **``plugins.sdk-semver`` (D22)**, derived when the map names a plug-in
     and ``host.sdk.surface`` names a glob, applying to the surface. With
     ``host.sdk.compat_test`` it is a derived-only kind ``semver`` (its
     ``test`` the compat selector): ``core/findings`` asks it as a fitness
     boundary is, the latest recorded run of the selector over the final
     tree (``fitness_answer``), and, only on a red run, the base branch's SDK
     version through a new injected callable (``SdkBase``, answering a
     ``BaseVersion``: the version, or why the base cannot be read), which
     ``core/rules`` reads where ``guidelines.user_rules_ruled`` reads the
     base's ruleset. A pass is clean; no run over the final tree is
     unanswerable with the ``invariant pipeline test --selector`` line; a red
     run is clean when the major version rose over the base's (major zero
     included: the major number must rise), and is otherwise one finding,
     "the compatibility test is red and host.sdk.version did not rise a
     major version", naming both versions; a base with no block or no
     version counts as no rise, and a base that cannot be read is
     unanswerable. With the bump, each plug-in whose range now excludes the
     version is a finding of its ``plugins.<id>.sdk-range`` in the same
     change, which edits the ruleset and so asks them: that is how the pass
     names the plug-ins the range leaves. Not baselined, as a fitness rule
     is not; only ``guidelines.mechanical_clean`` hands the two readers, so
     every other scan leaves it unasked. Without a compat test it is a
     judgement rule (citation, scope diff) whose statement asks the reviewer
     to cite the surface diff and the version change. A ``compat_test`` with
     no ``host.sdk.version`` is refused at load: a red run could not be told
     from a break.
   - **``plugins.flags-only-narrow`` (D24)**, derived when the map names a
     plug-in and ``host.ports.flags`` names a glob: a judgement rule
     (citation, scope diff), phases design and review, severity and owner
     the block's, applying to the project's source files (a flag is read
     where a feature is, not only in the port), N/A by the mechanical
     ``no_executable_change``, as ``plugins.features-are-plugins`` is.
   - **Patterns.** ``ranged``, ``approved`` and ``semver`` are entries in
     the existing evaluator seam (Strategy, ``patterns.rst#gof.strategy``),
     derived as the other plug-in rules are (Interpreter,
     ``patterns.rst#gof.interpreter``); ``BaseVersion`` is a value object
     (``patterns.rst#domain.value-object``) and ``SdkBase`` dependency
     injection (``patterns.rst#enterprise.dependency-injection``), as
     ``Fitness`` is. No module and no arrow is added.
   - **The rules page** names the SDK's compat test and the flag port in the
     plug-in map section, and each plug-in's sdk range, capabilities and
     approved capabilities.
   - **Not in this increment:** a ``loosen plugins`` route for the block's
     severity (a hand edit by the user is the route, as ADR-032 D7 allows),
     the agent steps (6), invariant's own map (7).

.. dec:: ADR-033 increment 6 as built: the architect and the reviewer name each change's plug-in, the derived rules and the removal proof, and propose every ruling on the map
   :id: DEC_ADR_033_I6
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_DATA_AGENTS

   The build settles what :need:`DEC_ADR_033_D25` left open, in the shape
   :need:`DEC_ADR_032_I4` gave the default guidelines' steps. Only the two
   sources under ``data/agents`` change, and the installed copies are
   re-rendered from them; no engine code changes, so the steps quote the
   engine's rule ids, notes and commands and compute nothing. Every item
   below is a *design reading*; none changes a ruling.

   - **Where a plug-in comes from.** The map, as the rules ``guidelines
     show`` prints at the design phase say it, as a layer comes from the
     layer map's rules (:need:`DEC_ADR_032_I4`): a file that brings
     ``plugins.<id>.imports-declared`` into play is plug-in ``<id>``'s, one
     that brings ``plugins.host-imports-entry-only`` is host code, one that
     brings ``plugins.composition-root-entry-only`` is the composition root,
     and ``guidelines show --phase design --files <path>`` places one file.
     A file no plug-in holds is host. A ruleset whose map names no plug-in
     (the load's note "the plugins map names no plug-in"), or that has no
     plugins block, is said so; no plug-in is invented, and only the
     judgement rule ``plugins.features-are-plugins`` holds.
   - **The architect's design** (Phase 2) gains a **Plug-ins** item beside
     the SOLID block and the patterns line: the plug-in each touched file
     belongs to (or host, or the composition root); the map entry a new
     feature adds, by D25's keys (``id``, ``root``, ``paths``, ``entry``,
     ``surface``, ``requires``, the slots it ``contributes`` and ``offers``,
     ``entitlements``, ``capabilities``, its ``data`` policy and its kit
     parts); the presence and tier registries, the composition root and
     the SDK surface it touches; and the removal runs it will owe, named by
     the engine's modes and keys (``absent:<id>``, ``locked:<id>``,
     ``empty``, ``profile:<id>``).
   - **Filling an empty map is the project's.** Where the map names no
     plug-in, the design names the entry the feature would be and proposes
     it rather than writing it: the first entry turns every derived rule on
     for the whole project, which is the project's adoption
     (:need:`DEC_ADR_033_D8`). Where the map already names plug-ins, the
     entry a new feature adds, and a map change that describes the design
     (a declared ``requires``, a ``surface``, an ``exclude`` for a file two
     plug-ins hold), is part of the change, shown in the design and judged
     at review; none of these carries a ruling (:need:`DEC_ADR_033_I5`).
   - **The owed removal runs are the engine's list.** The design names the
     runs from D16's modes; after the code, ``invariant check
     plugins.removal_proven`` is authoritative: it names each owed run, and
     each missing or red one with the line that records it (``invariant
     pipeline test --selector <filled>``). The architect runs each printed
     line, one scoped selector at a time and never the matrix, before its
     recorded coverage run, so that run stays its last act on the tree
     (:need:`DEC_ADR_026_D3`). A red run is fixed in the code; the gate is
     never forced.
   - **The reviewer's review** (Phase 2, step 5) gains a **Plug-ins** item:
     a cited verdict on ``plugins.features-are-plugins`` judged against the
     architect's Plug-ins block; every finding of the derived plug-in rules
     out of ``guidelines.mechanical_clean``, by rule, path and line, at the
     block's severity; the judgement forms of derived rules (the block's
     ``evidence: judgement``, ``plugins.flags-only-narrow``,
     ``plugins.sdk-semver`` without a compat test) answered by verdicts
     like any owed rule; and ``invariant check plugins.removal_proven``
     pasted as printed, a missing run recorded with the line it prints and
     a red one a blocker, never forced past.
   - **Propose, never waive, for the plug-in rules.**
     ``plugins.features-are-plugins`` is an ordinary ``owner: user`` rule,
     so :need:`DEC_ADR_032_I4`'s three routes and lines stand for it. A rule
     derived from the plugins map is the block's: ``guidelines except``,
     ``loosen`` and ``retire`` refuse it (:need:`DEC_ADR_033_I2`), so the
     templates never offer those lines for it. Past such a finding, fixing
     the code (a map change that describes the design included) is the
     agent's; everything else is proposed under **PROPOSED EXCEPTIONS** for
     the user: ``invariant guidelines plugins essential <plugin-id>
     --reason <why> --by <who>``, ``invariant guidelines plugins approve
     <plugin-id> --by <who> --reason <why>``, a narrowing of the block (a
     ``kit_skip``, a lower ``severity`` or ``off``, a changed ``evidence``,
     a kit part, namespace or capability surface dropped, a registry's
     ``path`` unset) named as the user's hand edit carrying a new ``ruled:
     {by, date, reason}``, and, only for findings older than the change,
     ``invariant guidelines baseline --record --rule <rule-id>``, the line
     the engine's refusal names. A baseline never holds a finding the
     change introduces, and the agent records none: holding a finding is
     the user's ruling, whatever the command's own reach. The agent runs
     none of these.
   - **Degrading.** With no ruleset, whether each feature the change adds is
     a plug-in is reviewed by hand as a checklist line beside the five
     principles, at ``[WARN]`` where the checklist names no severity, and
     the report names ``invariant guidelines adopt``. A ruleset that does not
     carry ``plugins.features-are-plugins`` reports it as not in the ruleset,
     owing nothing. ``plugins.removal_proven``'s N/A (no map naming a
     plug-in, the block paused) is the engine's, pasted as printed.
   - **Pinned** by ``tests/test_agent_plugin_steps.py`` over both sources and
     their rendered form, by ``tests/test_agent_bodies.py``' command scan,
     which parses every line above, and by the golden rendering's declared
     rewrites (``tests/test_agent_rendering.py``).

.. dec:: ADR-033 increment 7 as built: invariant adopts the rule, one plug-in per command group, through the merge writer, with its removal harness and a baseline
   :id: DEC_ADR_033_I7
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CLI_MAIN

   The build settles what :need:`DEC_ADR_033_D8` and ruling
   :ref:`25 <adr-033-ruling-25>` left open for invariant's own adoption.
   Every item below is a *design reading*; none changes a ruling.

   - **The map is merged, not typed.** As :need:`DEC_ADR_032_I1B` did for
     the layer map, no key of the plugins block is written into
     ``docs/guidelines/ruleset.yaml`` by hand. ``core/guidelines``'
     ``merge_defaults`` takes ``plugins``, a fill of the block it adds: each
     key, dotted (``map``, ``host.composition_root``,
     ``registries.presence``, ``removal_test.selector``), must be one the
     defaults' block writes on a line of its own with an empty value
     (``[]``, ``{}``, ``null``, or a flow mapping of those), and its value
     is written in that place. A list of mappings (the ``map``) is written
     as a block list, one entry a block mapping with each value in flow
     style, so the user's later line edits (``guidelines plugins
     essential``, :need:`DEC_ADR_033_I5`) reach each entry; any other value
     is written in flow style on the key's line, its comment kept. Refused
     whole: a fill where the project already has a block, or the defaults
     have none; a key the defaults' block does not write empty on its own
     line; a value that is not plain YAML data; and a result that does not
     read back as the project's ruleset plus the block so filled. A filled
     block's ``origin.digest`` is the digest of the block as shipped, not of
     the filled copy, so ``default_standings`` reads it as the project's
     (diverged) and it is never offered to ``--update``, as
     :need:`DEC_ADR_033_I1` says of a filled block. ``DefaultsMerged.filled``
     names the keys filled. ``GuidelinesDomain.merge_defaults`` passes the
     fill through and validates and writes as before. No command takes a
     fill: ``guidelines adopt`` keeps ``--layer`` only, and filling a map
     stays the project's own edit; the writer was driven once over
     invariant's ruleset, which raised it to version 3 and added the
     section ``plugins``, the judgement rule ``plugins.features-are-plugins``
     and the filled block.
   - **One plug-in per top-level command group** (ruling 25): the
     twenty-seven groups the parser in ``cli/main.py`` names, in its order,
     each plug-in's id its command name (``init``, ``doctor``, ...,
     ``context``). The presence registry (D5) is that parser itself:
     ``registries.presence`` names ``src/invariant/cli/main.py`` with an
     ``entry`` matching each top-level ``sub.add_parser("<id>"``, so a
     command group added to the parser without a map entry, or a map entry
     naming no group, is a finding of ``plugins.presence-registry``. No tier
     registry, no tiers, no entitlements and no capabilities: invariant
     sells nothing.
   - **A plug-in's paths: the modules only its group uses, read
     strictly.** A module is a group's when every importer of it, other
     than ``cli/main.py``, is the group's too, and ``cli/main.py`` reaches
     it only from that group's handlers. Read over the import graph on
     2026-11-26, two modules qualify: ``cli/configure.py`` (``init``) and
     ``oracle/tui.py`` (``oracle``). Every other module, ``domains/`` and
     ``core/`` included, is reached by more than one group (chiefly through
     ``core/rules``, which every command's gates reach, and the shared
     helpers of ``cli/main.py``), so it is host. Placing a shared module in
     one group would make every other group's import of it a finding and
     that group's ``absent`` run red, which would block every change
     touching it (D16) until the split: a map that cannot be proven is not
     the map ruling 25 asked for. So every plug-in also names the home its
     group's code moves to: ``root`` ``src/invariant/cli/commands/<id>``,
     ``paths`` that folder's ``**`` (plus the module it owns today), and
     ``entry`` ``src/invariant/cli/commands/<id>/__init__.py``, the one
     module the composition root will import to register the group's
     parser. This is D8's "a module per group registering its parser at the
     composition root", and the migration items fill those folders.
   - **The host.** ``cli/main.py`` is host and ``host.composition_root``,
     and stays the presence registry. ``host.sdk.surface`` is empty: invariant
     has no plug-in SDK yet, so the load notes that a plug-in may import no
     host code, and the first migration item names the surface (D8: "the
     domains reached only through an SDK surface"). ``host.sdk.version`` is
     unset, so no ``sdk-range`` rule is derived. No command is ``essential``:
     that is the user's, with a reason (D21).
   - **The removal harness** (D3, D15, D16) is
     ``tests/test_plugin_removal.py``, and ``removal_test.selector`` is
     ``tests/test_plugin_removal.py::test_{mode}_{plugin}``: one test per
     plug-in and mode, generated from the map, so each filled selector is an
     exact node id with no character a shell reads (``empty`` fills it as
     ``test_empty_``). Each runs a fresh interpreter. ``absent`` removes the
     plug-in and its transitive dependants: their modules are excluded from
     the build's inputs (importing one fails), every other module of the
     package is imported, and the composition root builds its parser without
     their registration (``build_parser(without=...)``, which leaves those
     top-level groups out of the parser it builds; ``main`` never passes it,
     so the product has no runtime switch). It then holds that the parser's
     commands are the presence registry's less the removed ones. ``locked``
     builds everything with nothing granted: invariant has no entitlement
     port, so its locked build is its present one, with the group present.
     ``empty`` removes every plug-in: the host modules import and the
     parser builds with no command group. The proof is the build's: the
     remaining tests run where they always run, scoped per change and whole
     on the daily sweep (ADR-010 D10), never inside a removal run.
   - **The baseline.** ``invariant guidelines baseline --record --rule
     <id>``, once per derived plug-in rule, recorded their findings in
     ``docs/guidelines/baseline.txt``: sixty-eight entries beside the twelve
     layer entries, which are unchanged. Fifty-four are every plug-in's
     ``entry`` and ``kit-tests`` (no home folder exists yet); three are
     ``cli/main.py``'s four import lines of ``cli/configure.py`` and
     ``oracle/tui.py`` (two lines read alike, so one entry counts two);
     eleven are those two modules' imports of host code (five and six),
     since the SDK surface is empty. ``plugins.presence-registry`` has no
     finding: the parser and the map name the same groups. The test modules
     under ``tests/`` that import ``oracle/tui.py`` or ``cli/configure.py``
     are no finding today: the Python adapter resolves an absolute import
     from outside ``src/`` against the file's own roots, where ``invariant``
     is no project package, so it reads them as a package's import. A new
     import from ``cli/main.py``, or from any host module under ``src/``,
     into a group's files is a new finding.
   - **Patterns.** ``build_parser``'s ``_LeftOut`` stands in for the
     top-level subparsers and answers a left-out group's registration with a
     detached parser: a Proxy (``patterns.rst#gof.proxy``). The fill is part
     of the merge writer, no new abstraction.
   - **Rendered, never hand-edited.** The rules page and the checklist were
     written by ``invariant guidelines render``.
   - **The migration** is filed as backlog items, one per batch of groups
     that share code in ``cli/main.py``, the first of them naming the SDK
     surface and the registration seam over a pilot batch. This record does
     not schedule them (D8).

.. dec:: ADR-033 increment 8 as built: the rollout is one queued session per other managed project, each brief written for that project
   :id: DEC_ADR_033_I8
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CMD_QUEUE

   The build settles what :need:`DEC_ADR_033_D8` left open for the rollout,
   in the shape ADR-032's own rollout took. Every item below is a *design
   reading*; none changes a ruling.

   - **No engine code.** Everything a rollout runs already landed:
     ``guidelines adopt`` copying the judgement rule and the empty block
     (:need:`DEC_ADR_033_I1`), the derived rules
     (:need:`DEC_ADR_033_I2`, :need:`DEC_ADR_033_I3`), the removal proof and
     its gate (:need:`DEC_ADR_033_I4`), the user's rulings on the map
     (:need:`DEC_ADR_033_I5`), the agents' plug-in steps
     (:need:`DEC_ADR_033_I6`) and the merge writer's fill, with invariant's
     own adoption as the worked example (:need:`DEC_ADR_033_I7`). Increment
     8 changes no source, test or template.
   - **One queue entry per other registered project**, added from this
     increment's session with ``invariant queue add --project <key>``, in
     auto mode (no ``--propose``): the user asked for the rollout, so the
     oracle starts each entry when that project's queue reaches it. The
     session runs in that project, never from this repository (D8).
   - **Each brief is written for its project**, from that project's own
     state: its ecosystem's evidence for the import rules (the ``imports``
     engine where its adapter has one, otherwise ``fitness`` or
     ``judgement``, chosen with that project's user), its own test runner
     for the removal harness's ``removal_test.selector`` (one test per
     plug-in and mode, ``absent`` excluding the plug-in's files and
     registrations from the build, never a runtime flag, D15), the map
     filled only as far as the project already has it, interviewing that
     project's user before any map entry is written, and a baseline per
     derived rule. Filling the rest of each map is that project's own work.
   - **Placed where that project's plans put it**, not at a fixed position:
     at the end of a queue with no plug-in work ahead, otherwise where the
     project's own order needs it. By the user's ruling of 2026-11-26, one
     project's rollout sits after its pending release and ahead of its own
     plug-in work, because the judgement rule holds every change at once;
     that project's ADR-032 rollout, whose queued session had failed and
     was never retried, is queued again just before it, since the plug-in
     rule's paths sit in the layers the earlier rollout maps.
   - **Every brief carries this increment's deliverable test**:
     ``guidelines.ruleset_valid`` and the strict docs build pass with the
     rule, the map as far as filled, a baseline, and the removal harness's
     ``empty`` run green, recorded with ``invariant pipeline test
     --selector``.
   - **The briefs live only in each project's queue.** This record names no
     project and copies no brief, and no other project's map or content is
     recorded here (D8).
   - **IDEA_067 stays accepted** until every rollout lands; each project's
     map-filling beyond its rollout is that project's own work, not this
     idea's.

.. dec:: ADR-033 increment 9 as built: extends on a map entry, resolves on a build profile, the cascade through both keys and the resolved removal run
   :id: DEC_ADR_033_I9
   :status: accepted
   :part_of: DEC_ADR_033
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_SCAFFOLD

   The build carries :need:`DEC_ADR_033_D26`, :need:`DEC_ADR_033_D27` and
   :need:`DEC_ADR_033_D28` as rulings :ref:`27 <adr-033-ruling-27>` and
   :ref:`28 <adr-033-ruling-28>` rule them. Every item below is a *design
   reading*; none changes a ruling.

   - **One owner, no new arrow.** Everything is in ``core/guidelines``:
     ``Plugin.extends`` and ``BuildProfile.resolves`` (both default empty,
     so a version-3 ruleset without them loads unchanged and the schema
     stays version 3), read by the one validation pass that refuses a
     ruleset whole. ``core/rules``, ``core/findings`` and ``domains/sweep``
     read the runs through the functions they already call
     (``removal_owed``, ``removal_matrix``, ``edited_profiles``) and do not
     change. No module, no abstraction and no arrow is added.
   - **The loader.** ``extends`` is a list of plug-in ids, as ``requires``
     is; ``resolves`` a list of plug-in ids on a build profile, whose keys
     are now ``id``, ``plugins``, ``resolves`` and ``tier``, any other named.
   - **Refused at load, each naming its cause:** an ``extends`` naming no
     plug-in; a child contributing to none of a parent's offered slots,
     naming them ("none" where the parent offers none); a cycle through
     both keys, each edge named by its key and the cycle's kind by the keys
     it holds ("a requires cycle: a requires b requires a", "an extends
     cycle: c extends c", "a requires and extends cycle: a requires b
     extends a"), a self-extension a cycle of one; and, per declared
     profile, ``resolves`` naming no plug-in, ``plugins: all`` with a
     non-empty ``resolves``, a plug-in both enabled and resolved, a kept
     (enabled or resolved) plug-in whose requirement is neither enabled
     nor resolved ("keeps <a> but neither enables nor resolves <b>, which
     it requires"), which replaces D19's "leaves out" wording, an enabled
     child whose parent is not enabled, named with the slots it draws in
     and, where the profile resolves the parent, "a parent is enabled,
     never resolved", a resolved plug-in no enabled plug-in reaches through
     ``requires`` (directly or through other resolved ones), and a resolved
     essential plug-in ("an essential plug-in is enabled in every
     profile"). The SDK range is checked over every kept plug-in, resolved
     ones included; the tier is not asked of a resolved one.
   - **The cascade.** ``PluginMap.dependants_of`` follows ``requires`` and
     ``extends`` together, so ``absent``, ``removal_owed`` and the harness
     leave a parent's children and their dependants out with it.
   - **The resolved run.** ``RESOLVED`` is a fourth mode, keyed
     ``resolved:<id>``. ``PluginMap.is_required`` says whether another
     plug-in names a plug-in in ``requires``; such a plug-in, unless
     essential, owes ``resolved`` after its ``absent`` and ``locked``,
     filled from its own selector or the block's. Owed per change wherever
     its ``absent`` is (``removal_owed`` builds both from one list), and
     run in the daily matrix. ``PluginMap.extenders_of`` names what a
     resolved build leaves out: the plug-ins extending it and their
     dependants through both keys, in map order.
   - **Edited profiles.** A profile's shape for ``edited_profiles`` is its
     enabled plug-ins, its resolved ones and its tier, so a changed
     ``resolves`` owes the profile's run.
   - **Rendered.** The plug-in map section of the rules page and the
     checklist names a plug-in's ``extends`` after its ``requires`` and a
     profile's ``resolves`` after its enabled plug-ins. The removal
     contract states ``absent`` over the dependants through both keys, the
     ``resolved`` mode (owed by a required plug-in that is not essential;
     its code in, its registration, slot contributions, offered slots and
     own screens and commands off, the plug-ins extending it left out),
     and the ``profile`` run with its resolved plug-ins' surfaces off.
     invariant's own rules page and checklist are re-rendered by
     ``invariant guidelines render``, never hand-edited.
   - **The starter.** Its ``build_profiles`` comment names
     ``[{id, plugins, resolves, tier}]``; a comment is no part of the
     block's digest, so no project's block reads as changed.
   - **invariant's harness.** ``tests/test_plugin_removal.py`` builds
     ``resolved`` as every module imported, the plug-in's group left out of
     the parser (``build_parser(without=...)``) and the plug-ins extending it
     excluded as ``absent`` excludes them; it holds that the plug-in owns a
     module to build. invariant's map owes ``resolved:configure``, since
     ``init`` requires ``configure``, and the harness proves it.
   - **Not in this increment:** the agent templates' list of run keys
     (:need:`DEC_ADR_033_I6`) still names ``absent``, ``locked``, ``empty``
     and ``profile``; ``invariant check plugins.removal_proven``, which the
     templates already defer to, names ``resolved`` runs as it names any.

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
