.. _adr-032:

ADR-032 — Every managed project's default guidelines carry the four clean-architecture layers, SOLID, a pattern catalogue and docs-first
========================================================================================================================================

.. dec:: Every managed project's default guidelines carry the four clean-architecture layers, SOLID, a pattern catalogue and docs-first
   :id: DEC_ADR_032
   :status: accepted
   :amends: DEC_ADR_012_D2, DEC_ADR_012_D3, DEC_ADR_012_D4, DEC_ADR_012_D5, DEC_ADR_018_D11, DEC_ADR_020_D10, DEC_ADR_021_I3
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_DATA_SCAFFOLD, COMP_DATA_PROFILES, COMP_DATA_AGENTS, COMP_ADAPTERS_DART, COMP_ADAPTERS_NODE, COMP_ADAPTERS_SWIFT_XCODE, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_CMD_QUEUE, COMP_CMD_SETUP

   - **Status:** Accepted (ruling: user, 2026-11-22). Rulings 1 to 13 are
     the user's: 1 to 8 from two interview rounds, 9 and 10 from two later
     messages, 11 (invariant's layer map) and 12 (the plan approved, BUG_115
     first) from the answer to this record's own interview, and 13 (a
     paused rule and a retired one) from the question increment 2's build
     raised, all on 2026-11-22. The decisions below carry the rulings out;
     no question is open.
   - **Amended 2026-11-26 for BUG_169** by :need:`DEC_ADR_032_B169`: the
     design snapshot is taken where the build begins, a state the lane
     names with the ``build`` role, not where the design state is left.
   - **Amended 2026-12-04 for BUG_173** by :need:`DEC_ADR_032_B173`: the
     landing of a whole ``store migrate`` move renders no plan page; the
     move carries the page as it stands.
   - **Amended 2026-12-22 for BUG_188** by :need:`DEC_ADR_012_B188`: a file of
     a kind that cannot import (ARB, ``pubspec.yaml``, JSON, an image) has no
     references, so a derived layer rule passes it.
   - **Date:** 2026-11-22
   - **Backlog:** IDEA_065. The factual baseline is
     :doc:`/audits/default-guidelines-gap-2026-11`.
   - **Supersedes:** nothing. Amends ADR-012's ownership table
     (:need:`DEC_ADR_012_D2`), its ruleset schema (:need:`DEC_ADR_012_D3`),
     its check kinds (:need:`DEC_ADR_012_D4`) and its verdict rules
     (:need:`DEC_ADR_012_D5`); ADR-018's starter (:need:`DEC_ADR_018_D11`);
     ADR-020's ruleset place (:need:`DEC_ADR_020_D10`, the starter now
     writes more than two rules there); and ADR-021's
     ``config.rulings_by_user`` (:need:`DEC_ADR_021_I3`), whose reach grows
     to the ruleset. Builds on ADR-012 D6 (the ratchet) unchanged.
   - **Related:** IDEA_038 and IDEA_047 (the node and dart adapters reading
     their languages for guideline checks; increment 5 carries their
     ``imports`` half), IDEA_061 (requirements traceability; untouched here).

Context
-------

On 2026-11-22 the user asked that every project invariant manages follows,
by default, the 4-layer clean architecture, the SOLID principles and a
catalogue of 32 design patterns; keeps its architecture, decisions, backlog
and plan as Sphinx documentation in its own repository; and works docs-first,
so that the design documents are always level with or ahead of the code. The
architect and the compliance reviewer at least are held to these rules.

The gap audit (:doc:`/audits/default-guidelines-gap-2026-11`) found:

- The starter ruleset (``src/invariant/data/scaffold/guidelines/ruleset.yaml``)
  holds the two design-record judgement rules and nothing else. No layer,
  SOLID principle or pattern is named in any shipped rule.
- invariant's own ruleset holds five rules. Two are import bans around the
  oracle; nothing maps ``core``, ``domains``, ``adapters``, ``hosts``,
  ``oracle`` and ``cli`` onto named layers.
- ``docs.read_architecture`` proves the docs were read, and ``docs.updated``
  that a structural change touched them somewhere in the same change. Nothing
  proves the design documents were written *before* the code.
- Only the Python adapter answers the ``imports`` engine, so a layer rule in
  a Swift, Dart or TypeScript project can only be judgement.
- The queue (``docs/queue.json``) and the session plans are not
  documentation.
- The other managed projects (Heap, Darvag, and the rest) set no ruleset and
  keep hand-written checklists, so every ``guidelines.*`` gate is N/A there.

The engine pieces this builds on already exist: one machine-readable ruleset
per project with generated checklists and rule needs (ADR-012 D3,
ADR-018 D12), five check kinds (D4), cited judgement verdicts (D5), the
ratchet baseline (D6), phase-scoped injection (D7), and the user-only ruling
record for loosening a built-in rule (ADR-021 D6, D7).

Rulings
-------

The user's answers to the two interview rounds (2026-11-22):

.. _adr-032-ruling-1:

**Ruling 1 — the layers.** The default layer names are Entities, Use Cases,
Interface Adapters, and Frameworks & Drivers (Uncle Bob's). Each project
maps its folders or globs onto them in its ruleset, and the engine derives
"an inner layer never depends on an outer one" from the mapping. The names
are renameable per project.

.. _adr-032-ruling-2:

**Ruling 2 — the catalogue.** The 23 Gang-of-Four patterns plus Repository,
Unit of Work, Dependency Injection, Service Layer, Data Mapper,
Specification, Domain Event, Value Object and Null Object: 32 in all. Shipped
as a data file a project can override.

.. _adr-032-ruling-3:

**Ruling 3 — pattern use.** Every new abstraction the architect introduces
names the catalogue pattern it applies, or states why none fits; the
reviewer judges it with a citation. A judgement rule, warn by default.

.. _adr-032-ruling-4:

**Ruling 4 — docs ahead of code.** A new mechanical gate: in a pipeline, a
structural change's design-doc edit (an architecture doc or a decision need)
is recorded before the first source edit of the build phase. A blocker in
the standard and strict profiles, warn in loose.

.. _adr-032-ruling-5:

**Ruling 5 — where the rules live.** The defaults are copied into each
project's own ruleset, at ``invariant init`` and by a migrate or adopt
command for existing projects; they are not an inherited layer. A later
engine change reaches a project when it runs the command again.

.. _adr-032-ruling-6:

**Ruling 6 — layering outside Python.** ``imports`` engines are added for
Dart and TypeScript (import statements resolved to files). For Swift, whose
imports name modules rather than folders, a project registers its own
fitness test (Heap already has one) as the layer rule's evidence. Judgement
fills any gap until an engine exists.

.. _adr-032-ruling-7:

**Ruling 7 — existing code.** The ratchet baseline (``invariant guidelines
baseline``): existing findings are recorded, new violations block, and the
Boy-Scout rule pays the old ones down. Each project's hand-written checklist
folds into its ruleset during its rollout.

.. _adr-032-ruling-8:

**Ruling 8 — the plan as documentation.** The engine renders the queue and
the open session plans into a generated plan page in each project's Sphinx
tree, built strictly. The JSON stays the machine source. A hand-written
release or roadmap plan stays beside it where one exists.

Given after the interview, the same day:

.. _adr-032-ruling-9:

**Ruling 9 — SOLID in its own right.** "Don't forget the solid principles."
SOLID is part of every project's default ruleset in its own right, not folded
into the layer or pattern rules: five named rules, one per principle, each
with its own statement, rationale and fix guidance, judged with cited
evidence in the design, review and landing phases, by feature-architect at
design and Boy-Scout time and by compliance-reviewer at review. Dependency
inversion is also backed mechanically by the derived layer-direction rule
where an ``imports`` engine exists.

.. _adr-032-ruling-10:

**Ruling 10 — enforced, and only the user makes an exception.** In the
user's words: "It should not be an unbreakable rule, but it should be
enforced, and only the user can decide to do it another way or make an
exception or changing the guidelines which we just agreed to copy the
guidelines to each project so user can configure it and change it or alter
it if he doesn't like it." So the five SOLID rules are blockers. A SOLID
finding stops the pipeline until the code is fixed, the user grants an
exception recorded as a ruling naming the user and the date, or the user
changes the rule in the project's own ruleset (lowering its severity,
turning it off, or rewording it). An agent never waives, marks N/A or
downgrades such a finding on its own judgement. The same holds for every
default rule this record adds: an agent proposes an exception, and the user
rules on it. Rulings 3 and 4 keep their severities.

The user's answers to this record's interview, the same day:

.. _adr-032-ruling-11:

**Ruling 11 — invariant's layer map.** By package (option A): Entities is
``core/``, Use Cases is ``domains/``, Interface Adapters is ``adapters/``
and ``hosts/``, Frameworks & Drivers is ``oracle/`` and ``cli/``. All of
``oracle/`` is Frameworks & Drivers (option O1).

.. _adr-032-ruling-12:

**Ruling 12 — the plan is approved, BUG_115 first.** "Approve, BUG_115
first." The increments are approved as written. BUG_115 (a change that adds
a judgement guideline can never record a verdict on it, since DN-6 refuses
any verdict once the tree's ruleset differs from the pin) is fixed in its
own session before increment 1a, then increments 1a to 7 run in order.

Given during increment 2's build, the same day:

.. _adr-032-ruling-13:

**Ruling 13 — off and retired are two routes.** Asked where the ruling of a
rule turned off is recorded, the user answered: "I think we need both of the
option one and two so if we move it to the retired list for the sake of
explicitly, it will be beneficial and having a severity attribute is also
helpful to define how severe the ruling should be enforced", and on the
follow-up chose two separate routes. ``invariant guidelines loosen <rule-id>
--to off`` keeps the rule in place with ``severity: off`` and a fresh
``ruled``: the rule is paused, never owed or evaluated, and can be raised
again. ``invariant guidelines retire <rule-id>`` removes the rule into a
version-2 top-level ``retired: [{id, ruled}]`` list, gone for good. Both
record the user's ruling, and ``adopt`` adds back neither: a paused rule is
present, and a retired id is skipped.

Decisions
---------

- :need:`D1 <DEC_ADR_032_D1>`: Owners: the ruleset carries the content, core/guidelines derives, domains/guidelines writes, the gates judge
- :need:`D2 <DEC_ADR_032_D2>`: Ruleset version 2: a layer map, and one direction rule derived per layer
- :need:`D3 <DEC_ADR_032_D3>`: A layer's evidence: the imports engine, a registered fitness test, or judgement
- :need:`D4 <DEC_ADR_032_D4>`: SOLID: five enforced judgement rules, one per principle
- :need:`D5 <DEC_ADR_032_D5>`: The pattern catalogue is a data file; a new abstraction names its pattern or says why none fits
- :need:`D6 <DEC_ADR_032_D6>`: docs.ahead_of_code: the design docs are recorded as changed when the design state is left
- :need:`D7 <DEC_ADR_032_D7>`: Only the user excepts, loosens or rewords a default rule; an agent proposes
- :need:`D8 <DEC_ADR_032_D8>`: The defaults are copied: the starter at init, guidelines adopt for an existing project, again on each engine change
- :need:`D9 <DEC_ADR_032_D9>`: Existing code is baselined; each project's checklist folds into its ruleset in its rollout
- :need:`D10 <DEC_ADR_032_D10>`: feature-architect and compliance-reviewer name layers, each SOLID principle, patterns and docs-ahead in their steps
- :need:`D11 <DEC_ADR_032_D11>`: The plan page: the queue and the open session plans, rendered into the docs project
- :need:`D12 <DEC_ADR_032_D12>`: invariant adopts first, its packages mapped onto the four layers by package
- :need:`D13 <DEC_ADR_032_D13>`: The rollout: one session per other managed project, in that project
- :need:`I1A <DEC_ADR_032_I1A>`: ADR-032 increment 1a as built: ruleset version 2, the catalogue and the starter's default set
- :need:`I1B <DEC_ADR_032_I1B>`: ADR-032 increment 1b as built: invariant's ruleset takes the default set through a merge, its layer map and a baseline
- :need:`I2 <DEC_ADR_032_I2>`: ADR-032 increment 2 as built: the user's exceptions and changes, the two gates, and guidelines adopt
- :need:`I3 <DEC_ADR_032_I3>`: ADR-032 increment 3 as built: the design snapshot, the early notice and docs.ahead_of_code
- :need:`I4 <DEC_ADR_032_I4>`: ADR-032 increment 4 as built: the architect and the reviewer name the layers, each SOLID principle, patterns and docs-ahead, and propose every exception
- :need:`I5 <DEC_ADR_032_I5>`: ADR-032 increment 5 as built: the imports engine for Dart and TypeScript, and the fitness engine
- :need:`I6 <DEC_ADR_032_I6>`: ADR-032 increment 6 as built: the plan page, its re-renders and docs.plan_current
- :need:`B169 <DEC_ADR_032_B169>`: BUG_169: the design snapshot is taken where the build begins, at the first edge into a state with the build role
- :need:`B173 <DEC_ADR_032_B173>`: BUG_173: the landing of a whole store migrate move renders no plan page; the move carries the page as it stands

.. toctree::
   :maxdepth: 1

   ADR-032/D1
   ADR-032/D11
   ADR-032/I5

Increments
----------

Approved by the user on 2026-11-22 (ruling :ref:`12 <adr-032-ruling-12>`),
BUG_115 first. Smallest provable slice first. Each lands on its own; later
ones need the earlier only for the whole ruling set to hold.

.. list-table::
   :header-rows: 1
   :widths: 6 44 50

   * - Inc
     - Builds
     - Deliverable test
   * - 0
     - BUG_115, in its own session (bugfix lane, reproduced first): a
       change that adds a judgement guideline can record a verdict on it.
       Not part of this record's design; it comes first because increments
       1b and 2 add judgement rules under a pinned ruleset. **Built.**
     - BUG_115's committed reproduction test passes with its
       expected-failure wrapper removed and its assertion unchanged.
   * - 1a
     - Ruleset version 2 in ``core/guidelines``: the layer map and its
       derived direction rules (D2), ``owner``, ``ruled``, ``origin``,
       ``catalogue`` keys; the catalogue file and its validation and
       rendering (D5); the starter's default set: layers (empty), the five
       SOLID rules (D4), ``patterns.named-or-declined``,
       ``docs.design-before-code``, the two existing docs rules. **Built.**
     - A toy ruleset with a four-layer map derives three direction rules
       whose ``forbid`` lists every outer layer; a Python file in Use Cases
       importing Interface Adapters is a ``guidelines.mechanical_clean``
       finding; a file in two layers is unanswerable; version 1 loads
       unchanged. The starter carries the five ``solid.*`` rules at
       ``blocker`` with ``owner: user``, each with its own statement and
       rationale, and the 32-entry catalogue validates; a fresh ``init``
       renders both pages and builds strictly.
   * - 1b
     - invariant adopts: its ruleset gains the layer map (D12, ruling 11),
       the five SOLID rules, the pattern rule, ``docs.design-before-code``,
       the catalogue, and a baseline of its derived findings; rendered with
       ``invariant guidelines render``, never hand-edited; the overview's
       Layers section names the four layers. **Built.**
     - ``guidelines.ruleset_valid`` and ``mechanical_clean`` pass on this
       repository with the baseline; ``invariant guidelines show --phase
       review`` prints the five SOLID rules by name; adding a ``cli``
       import to a ``core`` module in a test tree is a new finding.
   * - 2
     - User-only exceptions and changes (D7): ``guidelines except`` and
       ``guidelines loosen`` at a terminal, the ``na`` refusal, the grant's
       terminal confirmation, ``config.rulings_by_user`` over the ruleset,
       ``guidelines.user_rules_ruled`` and ``guidelines.blocking_verdicts``
       with their profile levels; ``guidelines adopt`` (D8) and the starter
       calling it; ``DOCSD --> GDOM`` in the overview. **Built.**
     - An agent-submitted ``na`` verdict on ``solid.single-responsibility``
       is refused at submission; an agent's ``invariant override`` on it
       without a terminal is refused; an agent's edit adding an exception
       to the ruleset is refused by ``config.rulings_by_user``; a ruleset
       lowering ``solid.open-closed`` with no new ``ruled`` fails
       ``guidelines.user_rules_ruled``. A current ``fail`` verdict blocks
       ``guidelines.blocking_verdicts`` under ``standard``; after the user's
       ``guidelines except`` (terminal, ``ruled: {by, date, reason}``) the
       same finding passes. ``adopt`` on a toy project with no ruleset
       writes the defaults and a baseline; run again it changes nothing; a
       shipped digest bump lists the rule as updatable, a user-edited copy
       as diverged.
   * - 3
     - ``docs.ahead_of_code`` (D6): the design snapshot at the advance out
       of design, the gate beside ``docs.updated`` sharing its structural
       reading, the early notice, levels in the three profiles. **Built.**
     - A tdd pipeline that edits ``docs/architecture`` in design and source
       in green passes; one that edits only source fails under
       ``standard`` and warns under ``loose``; a ``chore`` pipeline is N/A;
       a store-docs project reads the committed store leg.
   * - 4
     - The agent templates (D10): feature-architect's Phase 2 and Phase 4,
       compliance-reviewer's Phase 2, each naming the five SOLID principles,
       the layers, patterns and docs-ahead, and the propose-never-waive
       shape; agents re-rendered. **Built.**
     - A template test asserts each of the five principle names, the
       layer, pattern and docs-ahead steps and the ``guidelines except``
       proposal appear in both rendered agents; ``agents.rendered_current``
       passes.
   * - 5
     - ``imports`` for Dart and TypeScript (``references`` in
       ``adapters/dart`` and ``adapters/node``); the ``fitness`` engine
       (D3). **Built.**
     - Toy Dart and TypeScript trees: a Use Cases file importing an outer
       layer is a finding, through ``package:``, ``tsconfig`` paths and
       relative specifiers; a third-party import is not; an unresolvable one
       is unanswerable. A ``fitness`` rule passes on a recorded green run of
       its selector, fails on a red one, and fails unanswered with none.
   * - 6
     - The plan page (D11): ``invariant queue render``, the re-render on
       queue edits and at ``session merge``, ``docs.plan_current``, the
       starter's index entry; invariant's own page rendered. **Built.**
     - A toy queue renders a page that builds strictly with items as need
       references; editing the queue without rendering fails
       ``docs.plan_current``; this repository's page matches its queue.
   * - 7
     - Rollout (D13): one session per other managed project, in that
       project. **Built.**
     - Per project: ``guidelines.ruleset_valid`` and the strict docs build
       pass there with the defaults, a baseline, and the plan page.

Consequences
------------

- A new project starts with the four layers named (unmapped until it maps
  its folders), the five SOLID rules as blockers, the pattern rule and the
  docs-first rules, and a catalogue it may edit; an existing project gets
  the same by running ``adopt``, and later defaults by running it again.
- SOLID findings stop a pipeline in ``standard``. The only ways on are a
  fix, a user-ruled exception, or the user changing the rule. This adds
  user turns where an agent used to decide; the agents' reports carry the
  exact command so the turn is one line.
- Docs-first is proven for every structural change in a pipeline with a
  design state, in every host, from the tree at the design boundary. A
  project's docs are now provably level with or ahead of its code at that
  boundary; the review still judges that they describe it.
- Layer direction is mechanical in Python, Dart and TypeScript, mechanical
  through a project's own test in Swift, and judgement elsewhere.
- The ruleset schema moves to version 2; an older invariant refuses a
  version-2 ruleset by its version.
- The plan becomes a generated docs page in every project; the JSON is
  unchanged.
