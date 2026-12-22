.. _adr-018:

ADR-018 — Architecture and design live only in a strict-building sphinx-needs project, in every managed project
===============================================================================================================

.. dec:: Architecture and design live only in a strict-building sphinx-needs project, in every managed project
   :id: DEC_ADR_018
   :status: accepted
   :amends: DEC_ADR_001, DEC_ADR_012, DEC_ADR_016, DEC_ADR_017
   :affects: COMP_CORE_NEEDS, COMP_DOMAINS_DOCS

   - **Status:** Accepted (2026-11-09). Twenty rulings were made by the user
     on 2026-11-08 (IDEA_045, rulings 1 to 10), 2026-11-09 (rulings 11 to
     18, the answers to IDEA_045's open questions; ruling 19, the one question
     the design check raised) and 2026-11-10 (ruling 20, the question
     increment 6 raised, which amends D14) and are recorded below as decided.
     Each decision gives the design that carries out its ruling. Any choice
     beyond a ruling is marked *recommended*. No question is open.
   - **Increment 8 planned (2026-11-23).** Four more rulings (21 to 24, the
     user's answers to increment 8's interview) settle D13 and BUG_118.
     "Planned: increment 8" sets out its decisions. The user approved the
     plan on 2026-12-05 (ruling 25), and the decisions are accepted.
   - **Date:** 2026-11-09
   - **Supersedes:** nothing. Amends
     :need:`ADR-016 <DEC_ADR_016>`
     (the Markdown starter is retired, and the docs **format** is no longer an
     offer: ruling 1; the location, onboarding and adoption offers stand),
     :need:`ADR-017 <DEC_ADR_017>`
     (D11: a level may not add a question over ``docs.format``; the ``docs`` step
     has never asked one),
     :need:`ADR-012 <DEC_ADR_012>`
     (D3's render gains a third output, the rules as needs), and, through
     D1's level floor (ruling 19),
     :need:`ADR-001 <DEC_ADR_001>` D25 (its permanent
     route, ``enforcement.rules``, no longer lowers the rules this record adds in
     an enforced project; the temporary routes and ``uninstall`` stand). Pulls
     :need:`ADR-015 <DEC_ADR_015>`
     D1 (the ``sphinx`` adapter) forward as a dependency. Uses
     :need:`ADR-014 <DEC_ADR_014>`
     D1 (``records.docs: store``) and D5 (the docs lock) unchanged. Amends
     ``docs/architecture/manifest.md`` ("Full schema", "Backends for
     work items"), ``cli.md`` (``init``, ``doctor``, the ``docs`` group),
     ``state_model.md`` (the docs gates) and ``overview.md``.
   - **This record's own format.** It is written as Markdown under ``docs/adr``
     because invariant has no sphinx-needs project yet, and nothing refuses that
     home until increment 5 builds the check. It is the last record written
     this way. Increment 7 converts it with ADR-001 to ADR-017.

Context
-------

The docs-first rule today says that architecture docs exist and are kept up
to date. It does not say where design lives or in what shape. invariant's
own decisions are spread over seventeen Markdown ADRs, backlog item bodies,
plans and agent reports. No decision has a stable id, nothing links a
decision to the element it shapes, and nothing checks that the docs build.
Heap keeps its architecture as sphinx-needs (rST, typed element needs,
typed links, items as needs), and the user reports that it "worked really
well". dang, a newer project, has decision, requirement, rule and screen
needs and documents a strict build command.

IDEA_045 holds the user's words. The user wants this to be the rule for
every managed project, and froze all other invariant work until it is
implemented.

Rulings (user, 2026-11-08: IDEA_045's interview)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-018-ruling-1:

1. **Scope.** Every invariant-managed project, invariant included. It is a
   must, not a configurable option.

.. _adr-018-ruling-2:

2. **Format.** reStructuredText.

.. _adr-018-ruling-3:

3. **Buildable is a gate.** A strict sphinx-build (``-W``, plus sphinx-needs'
   warnings) runs on every change that touches the docs.

.. _adr-018-ruling-4:

4. **Existing projects** without sphinx-needs docs (invariant, dang, Heap's
   gaps) are owed a migration session. Until it lands, design content
   written elsewhere warns. After it lands, it blocks.

.. _adr-018-ruling-5:

5. **Need types in v1:** decisions (each ADR and each of its D-decisions),
   architecture elements, requirements, bugs, ideas, guideline rules.

.. _adr-018-ruling-6:

6. **"Design"** means architectural and software design, plus UI decisions
   (screens, flows, design-system choices), all as needs. Visuals and
   mockups may live in design tools, linked from a need, never as the
   record.

.. _adr-018-ruling-7:

7. **Refused homes:** standalone ADR files outside the Sphinx project;
   plans and agent reports (drafts are allowed, but the session cannot merge
   until its decisions are needs); design text in backlog items (items keep
   problem and status, and rulings move to decision needs linked by id).
   Memory and external docs are **not** refused homes.

.. _adr-018-ruling-8:

8. **Schema:** an engine baseline with fixed prefixes the gates rely on,
   plus per-project extension types in configuration. (Ruling 11 replaces
   the fixed prefixes with roles.)

.. _adr-018-ruling-9:

9. **Traceability gate:** the strict build plus configured required-link
   rules (for example decision → element, bug → element).

.. _adr-018-ruling-10:

10. **Diagrams:** PlantUML and Mermaid both allowed, chosen case by case.

Rulings (user, 2026-11-09: IDEA_045's open questions)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-018-ruling-11:

11. **The baseline is roles.** The roles are requirement, decision, element,
    ui, rule, idea and bug, each with a default prefix. A project maps any
    number of its own types to a role. Heap is the proven reference: its
    element types (COMP\_, SVC\_, VIEW\_, MOD\_, …) map to ``element`` and keep
    their ids, and so do IDEA\_ and BUG\_. The roles Heap lacks take dang's
    prefixes: DEC\_, REQ\_, RULE\_, UI\_. (The user delegated this choice to
    Claude, and it is recorded as ruled.)

.. _adr-018-ruling-12:

12. **Design text in backlog items:** a judgement guideline, plus a
    mechanical link check (an item that names a decision must link an
    existing DEC\_ need).

.. _adr-018-ruling-13:

13. **Migration converts everything:** all ADRs (each D-decision its own
    DEC\_ need), the architecture docs to rST element needs, and every item,
    closed ones included, into the ``sphinx_needs`` backend. BUG_073 is fixed
    first.

.. _adr-018-ruling-14:

14. **Toolchain:** a per-project pinned virtual environment
    (``docs/requirements.txt``, ``docs/.venv`` via uv). init and the migration
    create it; doctor checks it.

.. _adr-018-ruling-15:

15. **The freeze ends** when the engine enforces the rule **and** invariant
    itself is migrated and builds strictly. Heap's gaps and the other
    projects then migrate alongside normal work.

.. _adr-018-ruling-16:

16. **Enforcement at write and at merge.** A pre-tool-use hook refuses
    refused homes and names the fix. At merge, the decisions in plans and
    reports must exist as DEC\_ needs.

.. _adr-018-ruling-17:

17. **Location:** the docs project is in the repository by default.
    ``records.docs`` may point it at an ADR-014 store.

.. _adr-018-ruling-18:

18. **Documentation repositories** (such as the user's four Sphinx
    repositories) are kept fully separate. invariant's sphinx-needs project
    has its own ``conf.py``, build and id space, and is never in the
    repository's toctree or build. It lives in a store by default;
    configuration may instead name a separate in-repo folder that the
    repository's build excludes. The repository's content counts as source
    code. invariant may link to its needs only read-only, through
    ``needs_external_needs``, and never writes into it. Docs-first guards
    both the repository's tooling and its content structure (toctree
    layout, its need-type schema), as elements and decisions in invariant's
    project.

Ruling (user, 2026-11-09: raised by the design check)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-018-ruling-19:

19. **A floor at block.** Ruling 1 also removes ADR-001 D25's permanent
    route for the rules this record adds. In an enforced project they
    cannot be set below ``block``, and a manifest that tries is refused at
    load. The temporary routes that record a reason (``invariant override``,
    ``--force --reason``, ``standdown``) and ``uninstall`` stay. ADR-018 amends
    ADR-001 D25 for these rules only. (Chosen over no floor with a failing
    ``doctor`` row, and over a floor lowerable with a reason in the
    manifest.)

Ruling (user, 2026-11-10: raised by increment 6)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-018-ruling-20:

20. **Item bodies are converted.** Item bodies are Markdown, and moved as
    written they fail the strict build (162 diagnostics on this
    repository's backlog, increment 6). ``item migrate`` converts each body
    from Markdown to rST with the converter ``docs migrate`` uses
    (``core/mdconvert`` and the docs environment's pandoc) when the target
    backend's body format differs from the source's, and the read-back
    compares the converted body. Anything it cannot convert is left as
    ``.. invariant-unconverted::``, so the build fails visibly. This amends
    D14's "keeps its ... body". (Chosen over moving the bodies as written
    and rewriting the failing ones by hand, and over wrapping each body in
    a literal block, which builds but renders as code and does not read
    back as the body.)

Rulings (user, 2026-11-23: increment 8's interview)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The 2026-11-18 handoff owed these questions, and the 2026-11-21 interview
gave only the layout of the user's repository (``conf.py`` at the root plus a
``pyproject.toml``). They were asked on 2026-11-23, before increment 8 was
designed.

.. _adr-018-ruling-21:

21. **Sphinx outranks Python unless the repository ships code.** When a
    Sphinx content tree and a Python packaging file are both found, Sphinx
    is the primary ecosystem if the repository has no Python package of its
    own, and Python is then not detected at all. With real code, Python stays
    primary and Sphinx is a second ecosystem (ADR-013, ``commands.sphinx.*``).
    This is BUG_118's fix. (Chosen over Sphinx always outranking Python,
    and over asking at ``init``.)

.. _adr-018-ruling-22:

22. **Tooling and the need-type schema owe a decision. The toctree is
    judged.** A change to the content's ``conf.py``, its docs dependencies, its
    CI, its templates or its local extensions, or to the need-type schema
    ``conf.py`` declares, owes a recorded decision, checked mechanically. A
    toctree change, such as adding or moving a page, is checked by a judgement
    guideline instead of a gate, so ordinary writing never stops for a
    decision. (Chosen over gating every toctree change, and over gating the
    tooling alone.)

.. _adr-018-ruling-23:

23. **Plain Sphinx content gets elements without links.** Where the content
    does not use sphinx-needs, invariant's element needs describe its
    structure by path, ``docs.needs.external`` stays empty, and nothing is
    asked of the content. (Chosen over intersphinx links, and over limiting
    D13 to sphinx-needs content.)

.. _adr-018-ruling-24:

24. **The acceptance runs on toy repositories here, and the real repository
    later.** Increment 8 is proven on toy documentation repositories built in
    the suite. Its proof on one of the user's four repositories is owed and is
    run on the other machine, where they live, as ADR-014's real-Sphinx proof
    is. (Chosen over cloning one of the four here.)

Ruling (user, 2026-12-05: increment 8's plan approved)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-018-ruling-25:

25. **Increment 8's plan is approved.** Its decisions I8A to I8G are
    accepted. Ruling 24 stands: toy repositories here, the real repository on
    the other machine. BUG_118's fix landed before the approval
    (:need:`DEC_ADR_015_B118`), without the ``doctor`` ecosystem row I8B
    names. That row is built with 8b. (Chosen over dropping the row, and
    over filing it as an item of its own.) Builds 8b and 8c are queued, 8c
    after 8b.

What was run to write this
~~~~~~~~~~~~~~~~~~~~~~~~~~

Labels as in ADR-014. **Run** means run on 2026-11-09 in throwaway virtual
environments under a scratch directory, built from each project's own
``docs/requirements.txt``, with output written outside both trees. **Read**
means read in the code at 0cf3e28. **Reasoned** means neither.

- **Heap, strict.** With ``sphinx-build -q -E -W --keep-going -n -b html``
  (Sphinx 9.1.0, sphinx-needs 8.1.1, as pinned), the build exits 1 with 153
  warnings: 50 docutils, 55 ``needs.directive`` (the backlog's ``:residue:``
  option is not registered in ``conf.py``, which BUG_073's residue notes), 10
  ``toc.not_included``, 9 ``ref.ref``, 7 ``needs.link_ref`` and 6
  ``needs.link_outgoing`` (links to needs that do not exist), and 16 of five
  other kinds. The same build without ``-W`` exits 0, and Heap's Makefile
  passes no ``-W``, so none of this has ever failed a build there. The full
  build takes minutes. Heap holds 1,291 needs: 452 bug, 267 service, 238
  idea, 159 view, 89 model, 51 dataflow, 20 util, 10 component and 5 iface.
  It has no decision, requirement, rule or ui need.
- **dang, strict.** Its documented command (``-E -W --keep-going -n -b html``, sphinx-needs 9.2.0) exits 0 with no warning. Under the ``dummy``
  builder the same tree exits 1 with five ``needs.needflow`` warnings
  ("NeedflowGraphiz is only supported for HTML output"). A needflow
  directive therefore fails any strict non-HTML build, which is why D5
  builds HTML and does not use ADR-015 D1's ``linkcheck`` and ``needs`` builders
  for this gate. dang holds 236 needs across ten types, including dec 42,
  req 21, rule 15 and screen 18.
- **needs.json.** The ``needs`` builder writes ``needs.json`` for both projects
  with the same top-level shape per version: ``needs``, ``needs_amount`` and
  ``needs_schema``. Each need carries ``id``, ``type``, ``docname``, ``lineno``, its
  link options and their ``_back`` counterparts, across both sphinx-needs
  majors. Heap sets ``needs_build_json = True``, so its HTML build writes the
  file as well.
- **The two majors configure differently.** Heap (8.1) uses ``needs_types``,
  ``needs_extra_options`` and ``needs_extra_links``. dang (9.2) uses
  ``needs_types``, ``needs_fields`` and ``needs_links``. Whatever invariant
  checks must be read from the built output, not from ``conf.py``.
- **The engine today** (read). ``core/items.SphinxNeedsBackend`` patches one
  ``.rst`` file and does not persist history (BUG_073; its user-approved fix
  of 2026-10-21 is option B, an ``.. invariant-history::`` comment block
  inside the directive body). No ``sphinx`` adapter exists, and
  ``core/docformat`` has a Markdown reader only. ``domains/docs`` holds ADR-016
  increments 1 to 4. The pre-tool-use rules are declared with
  ``@rule(..., events=("pre-tool-use",))`` and run from
  ``hosts/claude_code._pre_tool_use``. The docs-first gates are injected by
  ``core/machines.DOCS_FIRST_GATES`` on every pipeline machine, and
  ``core/machines`` names rule ids without importing ``core/rules``. Gates
  answer from recorded evidence, and the oracle's gate cache evaluates them
  over an inert store, so no gate runs a command. ``docs.read_architecture``
  counts any read under ``paths.docs``, and ``docs.updated`` any change there.
  The items backend reads only ``.. idea::`` and ``.. bug::`` directives, and
  mints ``<items.id_prefix><TYPE>_<n>``. ``docs.format`` has no load-time enum.
  ``guidelines render`` already writes an rST checklist under
  ``docs.format: sphinx``. invariant's own ``docs/conf.py`` is a MyST Sphinx
  site over the Markdown sources, without sphinx-needs.
- **Not run:** ``needs_external_needs`` against a real documentation
  repository, PlantUML rendering under ``-W``, and every new command below.
  Those parts are reasoned.

Decisions
---------

.. dec:: One docs project per managed project, and it is not optional
   :id: DEC_ADR_018_D1
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_SETUP, COMP_CMD_PIPELINE, COMP_CMD_RULES

   Every managed project has exactly one **docs project**: a Sphinx project
   with sphinx-needs, written in rST, holding the project's architecture and
   design (rulings 1, 2, 6). invariant writes design content nowhere else and
   lets no agent write it anywhere else (rulings 7, 16).

   - ``docs.format: sphinx`` is the only value a project in the **enforced**
     state accepts (D10). ``markdown`` still loads while a project is
     **migrating**, and only then, so that invariant, dang and the four
     Markdown-docs projects keep working until their migration lands
     (ruling 4).
   - **No key turns the mandate off** (ruling 1). In the enforced state, the
     rules this record adds (D5, D6, D8, D9) cannot be set below ``block`` by a
     profile or by ``enforcement.rules``. A manifest that tries is refused at
     load, naming ruling 1 (ruling 19). This removes ADR-001 D25's
     permanent route for these rules and keeps its temporary ones, each
     recorded: ``invariant override`` passes one call at a hook (D8),
     ``pipeline advance --force --reason`` passes one transition past a landing
     gate (D5, D6, D9), and ``invariant standdown`` holds every gate for an
     interval. ``invariant uninstall`` stays the route out entirely.
   - **What counts as design** (ruling 6): every decision, requirement,
     architecture element, screen, flow and design-system choice. A mockup,
     screenshot or design-tool canvas is not a record. A ``ui`` need links to it
     through a field (``design_link``, *recommended*, dang's name), and the need
     is the record.
   - **Memory and external docs** (ruling 7) are outside the mandate. Nothing
     refuses them.
   - **Diagrams** (ruling 10). ``docs.diagrams`` becomes a list, and a single
     name still loads as a list of one, so no manifest changes. Both ``mermaid``
     and ``plantuml`` are allowed, the starter enables ``mermaid`` (it needs no
     local tool), and ``docs.diagrams_current`` accepts either marker in rST
     (``.. mermaid::``, ``.. uml::``) as well as the Markdown fences it reads today.

.. dec:: The schema: seven roles, each with types and a default prefix
   :id: DEC_ADR_018_D2
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_ITEMS

   The gates key on **roles**, never on prefixes (ruling 11). A role is a
   fixed engine concept. A type is the project's own sphinx-needs directive,
   mapped to one role or to none.

   +-----------------+-------------------------+-------------------------+
   | Role            | Default type            | Required by             |
   |                 | (directive, prefix)     |                         |
   +=================+=========================+=========================+
   | ``requirement`` | ``req``, ``REQ_``       | the traceability rules  |
   |                 |                         | (D6)                    |
   +-----------------+-------------------------+-------------------------+
   | ``decision``    | ``dec``, ``DEC_``       | D6, D7, D9              |
   +-----------------+-------------------------+-------------------------+
   | ``element``     | ``comp``, ``COMP_``     | D6, the docs assessment |
   |                 |                         | (D11)                   |
   +-----------------+-------------------------+-------------------------+
   | ``ui``          | ``ui``, ``UI_``         | D1 (ruling 6)           |
   +-----------------+-------------------------+-------------------------+
   | ``rule``        | ``rule``, ``RULE_``     | D12                     |
   +-----------------+-------------------------+-------------------------+
   | ``idea``        | ``idea``, ``IDEA_``     | the items backend (D11) |
   +-----------------+-------------------------+-------------------------+
   | ``bug``         | ``bug``, ``BUG_``       | the items backend, D6   |
   +-----------------+-------------------------+-------------------------+

   .. code:: yaml

      docs:
        needs:
          types:                      # replaces the defaults whole when set
            - {directive: component, prefix: COMP_, role: element}
            - {directive: service,   prefix: SVC_,  role: element}
            - {directive: view,      prefix: VIEW_, role: element}
            - {directive: dec,       prefix: DEC_,  role: decision}
            - {directive: instr,     prefix: INSTR_}          # no role: an extension type
            ...

   - **Any number of types per role** (ruling 11). Heap maps its seven element
     types to ``element`` and keeps every id. dang maps ``comp`` and ``port`` to
     ``element`` and ``screen`` to ``ui``. The two item roles are the exception:
     ``idea`` and ``bug`` each take exactly one type, whose directive is the item
     type itself (``idea``, ``bug``), because those are the only directives the
     items backend reads and mints (read) (*recommended*).
   - **A type with no role is an extension type** (ruling 8). The gates accept
     its needs and hold them to the strict build and the id rules. No role
     rule applies to them.
   - **Refused at load, naming it:** a role with no type; an unknown role; a
     directive or prefix used twice; a prefix that does not match
     ``^[A-Z][A-Z0-9_]*_$``; and an ``idea`` or ``bug`` type whose prefix differs
     from what the items backend mints, ``items.id_prefix`` followed by the item
     type's stem (``BUG_``, or ``HEAP_BUG_`` with an ``id_prefix`` of ``HEAP_``), so
     that the items ``invariant item`` mints are always needs of the right role
     (*recommended*).
   - **Links are named per project.** The traceability rules (D6) name link
     options. The starter declares dang's set (``satisfies``, ``implements``,
     ``uses``, ``decided_by``, ``affects``, ``part_of``, plus ``amends`` and
     ``supersedes`` for D7), and a project
     may declare its own.
   - **conf.py stays the project's file.** It declares the directives for its
     sphinx-needs version: 8.x and 9.x take different keys (run).
     ``docs.needs.types`` is the engine's map from those directives to roles,
     and the build output is where the two are checked against each other
     (D6). Generating conf.py from the manifest was rejected (see
     "Alternatives rejected").

.. dec:: Where the docs project lives
   :id: DEC_ADR_018_D3
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_ITEMS

   - **Default: in the repository** (ruling 17), at ``docs/``: ``conf.py``,
     ``index.rst``, ``requirements.txt``. That directory is the docs project's
     **source directory**, ``docs.needs.srcdir``, which defaults to the nearest
     directory at or above ``paths.docs`` that holds a ``conf.py``
     (*recommended*).
   - **``paths.docs`` keeps its meaning** (*recommended*): the architecture
     pages, which ``docs.read_architecture`` counts as read, ``docs.updated``
     counts as updated and ADR-016 assesses. For the starter that is
     ``docs/architecture``, inside the source directory. The items store, the
     decision pages, the generated rules page, the reports and any user guide
     also live in the source directory but not under ``paths.docs``. If
     ``paths.docs`` named the whole source directory, reading the backlog would
     satisfy the read gate and every ``invariant item transition`` would satisfy
     ``docs.updated`` (read: both count any path under ``paths.docs``).
   - **The items store is in the build.** Items are needs that decisions and
     bugs link to, so in an enforced project ``items.path`` and
     ``items.closed_path`` lie under the source directory and ``records.backlog``
     equals ``records.docs``, refused at load otherwise (*recommended*).
   - **In a store** when ``records.docs: store`` (ruling 17). The same layout is
     read against the store root (ADR-014 D1). The project is a policy record,
     so ADR-014 D5's lock covers it once that increment is built.
   - **The docs project is not an ecosystem.** ADR-015 D1's ``sphinx`` adapter
     detects a ``conf.py`` under ``docs/``, which every managed project now has.
     Its detection skips the docs project's source directory, so a project
     gains the ``sphinx`` ecosystem only when its own content is Sphinx
     (ruling 18, D13), and the docs project is built by D5 from its own
     environment, never through ``commands.*`` (*recommended*).
   - **Build output and the virtual environment are never tracked.** The build
     writes under the state root (``{state}/docs/build``), as ADR-015 D1 does,
     and ``docs/.venv`` is listed in the starter's ``.gitignore`` and in
     ``exclude_patterns``.
   - **A documentation repository** (ruling 18) is a project whose own content
     is Sphinx. D13 covers it.

.. dec:: The toolchain: one pinned virtual environment per project
   :id: DEC_ADR_018_D4
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_SETUP

   Ruling 14.

   - **``<docs project>/requirements.txt``** pins every package with ``==``
     (*recommended*: Heap's file is fully pinned and dang's uses ``>=``; a range
     lets a new sphinx-needs warning fail a build that changed nothing). The
     starter pins the versions the engine's suite is proven against, and a
     project may change them.
   - **``<docs project>/.venv``**, created by ``uv venv`` and filled by ``uv pip sync requirements.txt``. The engine runs ``<.venv>/bin/sphinx-build``, never
     one found on ``PATH``, which is the trap manifest.md's "Adapters" records
     for unpinned linters.
   - **``invariant docs venv [--check]``** (new) creates or re-syncs the
     environment, or with ``--check`` reports whether it matches
     ``requirements.txt`` (a hash of the file recorded in ``.venv``).
     Interactive ``init`` and the migration call it. A non-interactive ``init``
     does not, because it may need the network (ADR-016 ruling H), and its
     report names the command.
   - **``doctor``** gains rows: the ``docs venv`` row (present, in sync with
     ``requirements.txt``, ``sphinx-build`` runs). When ``plantuml`` is in
     ``docs.diagrams``, a ``plantuml`` row checks the command ``conf.py`` uses,
     because PlantUML needs Java and lies outside the environment
     (*recommended*).
   - **A non-Python project** (dang is Flutter) needs only uv on the machine.
     The environment is the docs project's own, and the project's ecosystem
     adapters never see it (*recommended*).

.. dec:: The strict build is a gate on every change that touches the docs
   :id: DEC_ADR_018_D5
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_MACHINES, COMP_CORE_RULES

   Ruling 3. A new rule, **``docs.builds_strict``**, is injected at the
   landing-state **entry** of every lane, beside ``docs.updated``
   (``core/machines.DOCS_FIRST_GATES``):

   - **When it applies:** the session's changed set (``core/rules._changed_set``,
     per leg as ADR-014 D9 has it) touches a file under the docs project's
     source directory (its ``conf.py`` and ``requirements.txt`` included), or
     ``docs.needs`` in the manifest. Otherwise it is N/A, and says so. A docs
     project in a store is seen only through ADR-014 D9's store leg. Until
     that increment is built, the rule answers such a project "changed set not
     established", a failure and never N/A (*recommended*, as ``docs.updated``
     answers today).
   - **The build:** ``<.venv>/bin/sphinx-build -E -W --keep-going -n -b html <srcdir> <state>/docs/build/html``, with ``needs_build_json = True`` forced
     through ``-D``. The HTML builder is chosen because a needflow directive
     warns under every other builder (run, dang), and one HTML build also
     writes the ``needs.json`` that D6 reads. ``-E`` re-reads every source, because
     an incremental build validates nothing it skips (ADR-015 D1's hazard).
   - **Who runs it.** A gate never runs a command: it is evaluated by
     ``pipeline gates`` and by the oracle's gate cache over an inert store
     (read). So the build is run and recorded by a new command, **``invariant docs build``** (*recommended*), as ``pipeline test`` records the suite for
     ``test.all_pass``. The record holds the exit status, the parsed warnings,
     the ``needs.json`` path and the digest of the source directory's tree. The
     gate reads the record for the current digest. With none, or one for an
     older digest, it fails, naming ``invariant docs build``. A landing whose
     digest matches a recorded green build never builds again, so ``pipeline gates`` and the merge do not pay twice.
   - **Reading a run** follows ADR-015 D1: every ``WARNING:`` and ``ERROR:`` line
     is a failure, named by document and line, with its warning type
     (``[needs.link_ref]``). A missing virtual environment fails ``docs build``,
     naming ``invariant docs venv``, so the gate has no green record. It is
     never a skip.
   - **Heavy builds.** A full strict build of a large docs project takes
     minutes. Ruling 3 says every change, so this gate is never moved to a
     sweep. ADR-015 D5's budget does not apply to it.

   ADR-015 ruling 6 (no strict build at a documentation repository's landing)
   is unchanged. It governs that repository's own content, which ruling 18
   makes source code. This gate is on invariant's docs project.

.. dec:: Traceability: the build output, read against the roles and the link rules
   :id: DEC_ADR_018_D6
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES

   Ruling 9. A second landing-entry rule, **``docs.needs_traceable``**, reads
   the ``needs.json`` of the green build D5 recorded. It never parses rST:

   1. **Every need's type is declared** in ``docs.needs.types``, and its id
      starts with that type's prefix. A need whose directive the manifest does
      not map is named, so ``conf.py`` and the manifest cannot drift apart
      silently.

   2. **A role with no needs yet is not a failure** (*recommended*). A library
      with no screens has no ``ui`` need, and a new project no bug, and a
      placeholder written to satisfy the rule would be invented content (a
      placeholder bug would sit in the items store as an open item). The other
      direction is already covered: a declared type whose directive ``conf.py``
      does not register fails the strict build (an unknown directive is an
      error) the first time a need of it is written.

   3. **The required-link rules hold:**

      .. code:: yaml

         docs:
           needs:
             require_links:            # each: every need of role `from` links to at
               - {from: decision, to: element}       # least one need of role `to`
               - {from: bug, to: element}            # through any link option,
               - {from: rule, to: decision, via: [decided_by]}   # or only via those

      The defaults are the two ruling 9 names. A violation names the need, the
      rule and the file and line. A link to a need that does not exist is
      already a strict-build failure (D5).

   4. **Status values** of decision needs come from one list,
      ``docs.needs.decision_statuses``, default ``[proposed, accepted, superseded, rejected]``, checked here from ``needs.json``. The starter's ``conf.py`` does
      not set ``needs_statuses``, because that list applies to every need type,
      and items carry their own lifecycle (``filed``, ``reproduced``, ``fixed``, …)
      (*recommended*).

.. dec:: A decision record is a page of decision needs
   :id: DEC_ADR_018_D7
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CMD_SETUP, COMP_CMD_ITEMS

   *Amended 2026-12-23 by* :need:`DEC_ADR_046` (IDEA_098, accepted, not built): the number
   comes from a counter all worktrees share, not from the highest page in this
   worktree (:need:`DEC_ADR_046_D11`).

   Rulings 5 and 13. An ADR is one rST page under ``<srcdir>/decisions/``, and
   on it:

   - **The record** is a ``decision`` need, id ``DEC_ADR_<nnn>``, holding the
     title, status, date, and links ``amends``/``supersedes`` to the records it
     changes. The rulings stay on the page as the user's words. Rulings are
     not needs (ruling 5 does not list them), so each is a paragraph under its
     own rST label (``.. _adr-018-ruling-3:``), which a decision cites with
     ``:ref:``.
   - **Each D-decision** is its own ``decision`` need, ``DEC_ADR_<nnn>_D<k>``,
     ``part_of`` the record, linked to the elements it shapes (D6's default
     rule), and citing the rulings it carries out by reference.
   - **A new record** is minted by ``invariant docs decision new "<title>"``
     (*recommended*), which takes the next number from the record pages under
     ``<srcdir>/decisions/``, read by the rST reader, so a record written since
     the last build is counted, as ``invariant item`` mints from its store
     files. Ids are never reused, as with items.
   - **Run, read, reasoned labels and alternatives** stay prose on the page.

   The design agents (``feature-architect``, the bugfix design step) write
   decisions here, and nowhere else.

.. dec:: Refused homes are refused at write
   :id: DEC_ADR_018_D8
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_SETUP, COMP_CMD_ITEMS

   Ruling 16. A new pre-tool-use rule, **``docs.design_home``**, on the edit
   tools (``EDIT_TOOLS``):

   - **Paths that are never a home for design:** ``docs.needs.refused_paths``,
     globs. The default is ``docs/adr/**``, ``**/ADR-*.md``, ``**/adr-*.md``, and
     any Markdown file under ``paths.docs`` or ``<srcdir>/decisions/``, except
     the generated files invariant itself declares (*recommended*). Markdown
     elsewhere in the source directory is not refused: a user guide is not
     design (ruling 6), and the reports under ``paths.reports`` are drafts
     (ruling 7, below). A write to a refused path is refused, and the
     refusal names what to do: ``invariant docs decision new``, or the page the
     content belongs on.
   - **Backlog items** (ruling 12). An edit to an item, by a tool or through
     ``invariant item``, that names the id of a need of the decision,
     requirement, ui or rule role (by the roles' declared prefixes, ``DEC_``,
     ``REQ_``, ``UI_`` and ``RULE_`` by default) which the last recorded build does
     not hold is refused, naming the id.
     That is **``items.decisions_linked``**, a mechanical rule that also runs at
     the landing over every item the session changed. Design prose in an item,
     with no id, is a matter of judgement, so a judgement rule carries it:
     ``docs.items-carry-no-design`` ("an item holds the problem, the evidence and
     the status; a ruling or design in it is a decision need linked by id").
     init and the migration write it into the project's ruleset, creating one
     at ADR-012 D3's default path when the project has none (*recommended*),
     and its verdicts are checked by ADR-012 D5's machinery.
   - **Plans and agent reports** are drafts at write time (ruling 7). Nothing
     refuses them here; D9 holds them at merge.
   - **Before migration** (D10) the rule warns through the hook's context
     instead of refusing (ruling 4).

.. dec:: At merge, every decision a session made exists as a need
   :id: DEC_ADR_018_D9
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_SESSION

   Rulings 7 and 16. A decision written in prose (an agent report, a
   deliverable line) cannot be checked mechanically, so a session **declares**
   its decisions:

   - **``invariant session decisions add <DEC_id>``**, or **``add --draft "<one line>"``**, records a decision on the session record. The design
     agents' instructions end their design phase with it. Their report
     formats gain a ``DECISIONS:`` block listing exactly what was recorded, so
     the parent can see it.
   - **``docs.decisions_recorded``**, an entry gate on the landing state, blocks
     while any entry is still a draft, or names an id the session's green
     build (D5) does not hold. The verdict names each entry and the command to
     turn a draft into a need.
   - **A plan deliverable** may cite decision ids. Ids in the plan, the
     session's commit messages and the items it changed are held to the same
     check (*recommended*).
   - **Prose that slipped through,** a decision in a report never declared, is
     the subject of a judgement rule, ``docs.decisions-are-declared``, beside
     the one in D8. It is answered by the review agent's cited verdict.
   - **Amended by** :ref:`ADR-031 rulings 19 to 21 <adr-031-ruling-19>`
     (BUG_172): an accepted record the session declares or changes lands only
     when each of its increments is carried (``docs.increments_carried``,
     :need:`DEC_ADR_031_D20`).

.. dec:: Two states per project: migrating, then enforced
   :id: DEC_ADR_018_D10
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_PIPELINE

   Ruling 4.

   .. code:: yaml

      docs:
        needs:
          state: migrating            # migrating | enforced

   - **New projects are enforced from the start.** ``init`` writes the starter
     (D11) and ``state: enforced``.
   - **An existing project without the key reads as ``migrating``**
     (*recommended*), so that upgrading invariant never blocks a project that
     has not migrated. ``doctor`` fails a migrating project's ``docs mandate`` row,
     naming the migration (D14), so the debt is never silent.
   - **While migrating:** D5 and D6 run when ``docs.format`` is ``sphinx``, and
     are N/A, saying so, otherwise (*recommended*). "A ``conf.py`` exists" is
     not the test: invariant's own ``docs/conf.py`` is a MyST site with no
     sphinx-needs (read), and would fail a gate it has no environment for.
     Where they run, they warn, as D8 and D9 do (ruling 4), so Heap
     (``docs.format: sphinx``, 153 strict warnings, run) sees its debt named on
     every docs change and is not stopped before its migration.
   - **Enforced:** every rule here blocks, and the levels cannot lower them
     (D1). ``docs.format: markdown``, any ``items.backend`` other than
     ``sphinx_needs``, and an items store outside the source directory (D3) are
     refused at load. Only the migration's last step writes ``enforced`` (D14).
     A change that moves the key back from ``enforced`` is refused at its
     landing and passes only with ``pipeline advance --force --reason``, the
     recorded route ADR-001 D25 keeps (*recommended*).

.. dec:: The starter, init, the questionnaire and the assessment
   :id: DEC_ADR_018_D11
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_ITEMS

   *Amended 2026-11-22 by* :need:`DEC_ADR_032_D8` *(ADR-032, ruling: user; not
   yet built).* The starter writes the whole default set (layers, the five
   SOLID rules, the pattern and docs-first rules) and the pattern catalogue,
   through the ``guidelines adopt`` writer.

   - **The starter** (ADR-016's Markdown ``overview.md`` is retired):
     ``conf.py`` (sphinx-needs and sphinxcontrib-mermaid; the seven baseline
     types; dang's link set; ``needs_id_required``, ``needs_id_regex``,
     ``needs_build_json``; item fields declared from the backlog file, dang's
     ``_backlog_fields``, so a field ``invariant item`` writes can never break the
     build, which is Heap's 55 ``residue`` warnings), ``index.rst``,
     ``requirements.txt``, ``.gitignore``, ``architecture/overview.rst`` (one
     ``element`` need per detected source area, plus the three sections ADR-016's
     assessment requires), ``requirements.rst``, ``decisions/index.rst``, ``ui.rst``,
     ``rules.rst`` (generated, D12) and ``backlog.rst`` (the items store, with
     ``items.backend: sphinx_needs``). The starter builds strictly on its own;
     the suite proves it.
   - **init**, interactive or not, writes the starter wherever ``paths.docs`` /
     ``records.docs`` resolves, which ADR-016 ruling G already says. Creating the
     environment is interactive only (D4).
   - **ADR-017's ``docs`` step** keeps its location and onboarding questions and
     still asks no format (it never has, read). ADR-017 D11 lets a level add a
     plain question over any manifest key; one over ``docs.format`` is refused
     at load. That refusal is built with ADR-017 D11's level settings
     (ADR-017 increment 3), which wait for the freeze to lift, so it is not
     in this record's increments.
   - **ADR-016's assessment** reads rST through the reader ADR-016 D1
     deferred to ADR-015 increment 2, which is built in increment 2 here. With
     sphinx-needs present, ``areas`` is answered by element needs: an area is
     named when an ``element`` need's title or content names it (*recommended*,
     the same whole-word rule).
   - **Adoption** (ADR-016 D7) of Markdown docs is copy mode into a migrating
     project only, and the migration converts them.

.. dec:: Guideline rules are rendered as rule needs
   :id: DEC_ADR_018_D12
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES

   Rulings 5 and 11, within ADR-012 D3. The ruleset stays the one
   machine-readable source, because the evaluators, the baseline and the
   verdicts read it, and ADR-012 D3 makes everything a human reads generated
   from it.

   - **``invariant guidelines render``** writes a third generated file,
     ``<docs>/rules.rst``: one ``rule`` need per rule, with id
     ``RULE_<RULE_ID_UPPERCASED>``, where every non-alphanumeric character
     becomes ``_`` (so ``layers.only-the-cli-imports-the-oracle`` becomes
     ``RULE_LAYERS_ONLY_THE_CLI_IMPORTS_THE_ORACLE``). Two rule ids that would
     collide are refused at ruleset load. The file carries the managed digest
     marker, and ``guidelines.generated_current`` checks it like the checklist.
   - **The ruleset's ``links`` and ``amended[].adr``** accept need ids, and render
     them as ``decided_by``, so a configured ``rule → decision`` link rule (D6's
     example; it is not a default) can be met. A path link still renders as
     text.
   - **Under the mandate** the Markdown checklist is no longer written; the
     checklist is rendered in rST. The pure renderer is ``core/guidelines``'
     (beside ``render_checklist``), and ``domains/guidelines`` writes the file,
     as for the checklist today. Both rendered rST files are in the starter's
     index toctree, so neither raises ``toc.not_included`` under ``-W``.

.. dec:: Documentation repositories
   :id: DEC_ADR_018_D13
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES

   Ruling 18, for a project whose own content is a Sphinx project.

   - **Separate project, store by default.** invariant's docs project for it
     lives in the project's store (``records.docs: store``). ``docs.needs.home: in_repo`` with a ``docs.needs.srcdir`` names an in-repo folder instead. That folder
     must be outside the repository's own Sphinx source directory or listed in
     its ``exclude_patterns``, and ``doctor`` and load check both.
   - **Read-only links into the content.** ``docs.needs.external``, a list of
     ``{url_prefix, json}``, configures ``needs_external_needs`` in the starter's
     ``conf.py``. ``json`` is the repository's own ``needs.json`` as its build
     writes it under the state root, so invariant's needs can link to the
     content's needs, and a broken link fails D5. invariant never writes into
     the content tree: ``docs.design_home`` refuses a design need written there
     (*recommended*).
   - **The content's structure is designed.** The repository's tooling
     (``conf.py``, extensions, CI) and its content structure (toctree layout,
     its need-type schema) are ``element`` needs in invariant's project, and
     changing them owes a decision. ``docs.updated`` already counts ``conf.py``
     and templates as structure in such a repository (ADR-015 D2).
     Prose-only content changes need nothing, as ADR-015 D2 says.
   - **This depends on ADR-014's store increments and ADR-015's lane,** so it
     is built after the freeze lifts (increment 8).

.. dec:: Migration: generic commands, then one session per project
   :id: DEC_ADR_018_D14
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_CORE_RULES, COMP_CMD_SETUP, COMP_CMD_ITEMS

   Ruling 13. The mechanical parts are engine commands that work on any
   project. The judgement parts are a session's deliverables.

   - **``invariant item migrate --to sphinx_needs``** (generic, any backend to
     any backend): every item, open and closed, keeps its id, fields and
     history (after BUG_073), and its body: as written when both backends
     hold the same markup, converted from Markdown to rST by the converter
     below when they do not (ruling 20, amending "keeps its ... body").
     Closed items go to ``items.closed_path``. It refuses if a read-back of the
     body as converted, or of anything else, differs, and writes nothing
     then.
   - **``invariant docs migrate adr <files>``**: each Markdown ADR becomes a
     record page (D7). The record and each ``### D<k>`` heading become decision
     needs, and the prose is converted with pandoc, pinned in the docs
     environment (``pypandoc_binary``, *recommended*), so the engine gains no
     dependency. Links to other ADRs become need references. The converter
     leaves an ``.. invariant-unconverted::`` directive wherever it cannot
     convert. No extension registers it, so it is an unknown-directive error
     and the strict build fails on it, so nothing half-converted can land (a
     ``.. todo::`` would pass wherever ``sphinx.ext.todo`` is enabled).
   - **``invariant docs migrate prose <files>``**: Markdown architecture docs to
     rST pages, by the same converter. Element needs are **not** invented by
     the converter. They are a deliverable per page, written by the design
     agent, because what is an element is a design judgement.
   - **The migration session** records its plan with ``docs assess --plan``'s
     machinery: the environment and starter, one deliverable per ADR batch and
     per architecture page, the items, the ruleset render, every link into a
     converted Markdown file rewritten (the ruleset's ``links`` and
     ``amended[].adr``, the agent sources, any user guide), the required-link
     rules met, and last, the switch: ``docs.format: sphinx``,
     ``items.backend: sphinx_needs``, ``docs.needs.state: enforced``. The source
     Markdown files are deleted by the same session, and their history stays
     in git.

Increments
----------

Each increment leaves every project that has not migrated exactly as today,
apart from the new ``doctor`` rows and, for a project already on
``docs.format: sphinx``, D5's and D6's warnings (D10), and proves that with
the existing suite. Nothing blocks a migrating project.
BUG_073 comes first (ruling 13). invariant's own migration comes last, and
the freeze lifts when it lands (ruling 15).

+-----------+---------------------------------+---------------------------------------------------+
| Increment | Lands                           | Proven by                                         |
+===========+=================================+===================================================+
| Record    | This ADR, accepted. IDEA_045    | Docs only.                                        |
|           | links it.                       |                                                   |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 1         | BUG_073 in the bugfix lane:     | The red test first (``bug-reproducer``). On       |
|           | history persisted as the        | ``sphinx_needs``, a filed bug moved to            |
|           | approved                        | ``reproduced`` and ``fixed`` reads back with both |
|           | ``.. invariant-history::``      | history rows, ruling and evidence included.       |
|           | block, excluded from the body,  | ``item.history_matches_status`` is quiet. The     |
|           | byte-stable.                    | round-trip diff is the status line plus the       |
|           |                                 | history block. The block passes a strict build    |
|           |                                 | without any change to ``conf.py`` (run on a copy  |
|           |                                 | of Heap's backlog).                               |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 2         | ADR-015 D1, pulled forward: the | ADR-015 increment 2's adapter proofs on a toy     |
|           | ``sphinx`` adapter (detection,  | Sphinx tree. A toy Python project with a          |
|           | skipping a declared docs        | starter-shaped ``docs/conf.py`` not detected as   |
|           | project's source directory      | ``sphinx``. ``docs assess`` over an rST tree      |
|           | (D3), default commands, run     | giving the same gaps twice.                       |
|           | parsing, hazards, coverage      |                                                   |
|           | N/A), and ``core/docformat``'s  |                                                   |
|           | rST reader (ADR-016 D1,         |                                                   |
|           | deferred). Not ADR-015's lane   |                                                   |
|           | or CI derivation.               |                                                   |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 3         | D1's ``docs.diagrams`` list     | On a toy docs project, enforced, in the pinned    |
|           | (and ``docs.diagrams_current``  | environment: a dangling link, an unregistered     |
|           | reading the rST markers), D2,   | option and a docutils error each block the        |
|           | D3's ``docs.needs.srcdir`` and  | landing, named by file and line; the fix passes;  |
|           | items placement, D4, D5, D6:    | a landing with no docs change is N/A. A decision  |
|           | ``docs.needs`` keys and their   | with no element link blocked by name; an unmapped |
|           | load refusals, ``docs venv``    | directive named. A landing with no ``docs build`` |
|           | and its doctor rows, D10's      | record for its digest blocked, naming the         |
|           | ``docs mandate`` row,           | command; a tree digest already green not built    |
|           | ``docs build`` and its record,  | again. A role with no needs passing. The same toy |
|           | ``docs.builds_strict`` and      | project migrating: each of these warns. Heap's    |
|           | ``docs.needs_traceable``,       | needs.json (run) classified with its seven        |
|           | injected at landing, and a      | element types mapped. This repository, migrating  |
|           | ``core/needs`` reader of        | on ``docs.format: markdown``, unchanged and N/A.  |
|           | ``needs.json``. D10's state     |                                                   |
|           | key, read as ``migrating``      |                                                   |
|           | where absent, with D5 and D6    |                                                   |
|           | warning while migrating and     |                                                   |
|           | blocking when enforced.         |                                                   |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 4         | D11: the Sphinx starter in      | ``init`` on a toy Python project and a toy        |
|           | ``init``, interactive and not;  | Flutter tree: the starter builds strictly in the  |
|           | the ``docs`` step without a     | created environment; ``--dry-run`` and no         |
|           | format; the assessment's        | terminal write the same files and create no       |
|           | element-need areas; Markdown    | environment, naming ``docs venv``.                |
|           | adoption limited to copy mode   | ``guidelines render`` writing ``rules.rst`` and   |
|           | into a migrating project. D12:  | ``generated_current`` catching a hand edit. A     |
|           | ``rules.rst`` rendered, and     | collision of two rule ids refused.                |
|           | need ids in ``links`` and       |                                                   |
|           | ``amended``.                    |                                                   |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 5         | D7's ``docs decision new``      | Enforced toy project: ``docs decision new``       |
|           | (D8's refusals and D9's drafts  | minting the next record page and building         |
|           | name it), D8, D9, D10's switch: | strictly; a write to ``docs/adr/ADR-002.md``      |
|           | ``docs.design_home``,           | refused, naming ``docs decision new``; a Markdown |
|           | ``items.decisions_linked``,     | user guide page and a report under                |
|           | ``session decisions``,          | ``paths.reports`` written freely; an item edit    |
|           | ``docs.decisions_recorded``,    | naming an unknown ``DEC_`` refused; a session     |
|           | the two judgement rules in the  | with a draft decision blocked at the landing      |
|           | starter ruleset, the block      | until it becomes a need;                          |
|           | floor of an enforced project,   | ``enforcement.rules: {docs.builds_strict: warn}`` |
|           | and the refusal of a change     | refused at load naming ruling 1; an override with |
|           | moving ``enforced`` back. The   | a reason passing one change. The same toy project |
|           | agents' report formats and      | migrating: every one of these warns.              |
|           | instructions name               |                                                   |
|           | ``session decisions``.          |                                                   |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 6         | D14's commands:                 | A copy of this repository's backlog (161 items)   |
|           | ``item migrate``,               | migrated and read back field for field and        |
|           | ``docs migrate adr``,           | history row for row; a copy of ADR-016 converted  |
|           | ``docs migrate prose``.         | and building strictly, with D1 to D9 as needs; an |
|           |                                 | unconvertible construct left as an                |
|           |                                 | ``invariant-unconverted`` directive that fails    |
|           |                                 | the build.                                        |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 7         | invariant's own migration, as a | invariant's strict build green in its pinned      |
|           | session with a plan (D14): the  | environment; its config reading                   |
|           | docs project at ``docs/`` (its  | ``docs.format: sphinx`` and                       |
|           | MyST ``conf.py`` gains          | ``items.backend: sphinx_needs``; ``doctor``'s     |
|           | sphinx-needs, and               | ``docs mandate`` row passing. **The freeze lifts  |
|           | ``paths.docs`` stays            | here (ruling 15).**                               |
|           | ``docs/architecture``, D3),     |                                                   |
|           | ADR-001 to ADR-018 as decision  |                                                   |
|           | pages, the six architecture     |                                                   |
|           | docs as rST with element needs, |                                                   |
|           | every item as a need,           |                                                   |
|           | ``rules.rst``, the link rules   |                                                   |
|           | met, and                        |                                                   |
|           | ``docs.needs.state: enforced``. |                                                   |
|           | **Built.**                      |                                                   |
+-----------+---------------------------------+---------------------------------------------------+
| 8         | After the freeze, alongside     | Each project's own strict build and its switch to |
|           | normal work: D13 (documentation | enforced. One of the four documentation           |
|           | repositories) and any docs      | repositories with its docs project in a store,    |
|           | project in a store (D3, D5's    | linking read-only to the content's needs.         |
|           | store leg), once ADR-014's      |                                                   |
|           | store increments and ADR-015's  |                                                   |
|           | lane have landed; the refusal   |                                                   |
|           | of a ``docs.format`` question   |                                                   |
|           | at a level, with ADR-017        |                                                   |
|           | increment 3 (D11); then Heap's  |                                                   |
|           | gaps (the 153 strict warnings,  |                                                   |
|           | the decision, requirement, rule |                                                   |
|           | and ui roles, its ADR pages as  |                                                   |
|           | decision needs) and dang's      |                                                   |
|           | migration, each as its own      |                                                   |
|           | session in its own project.     |                                                   |
+-----------+---------------------------------+---------------------------------------------------+

.. mermaid::

   graph TD
       CLI["cli: init starter, docs venv / build / decision new / migrate, session decisions, item migrate"] --> DOCS["domains/docs: starter, build and its record, traceability, migration"]
       CLI --> WORKITEM["domains/workitem: item migrate, the decision-id check on an item write"]
       CLI --> GDOM["domains/guidelines: render writes rules.rst"]
       DOCS --> NEEDS["core/needs: needs.json reader, roles, link rules (NEW)"]
       DOCS --> FMT["core/docformat: + rst reader"]
       DOCS --> SPHINX["adapters/sphinx (ADR-015 D1, NEW)"]
       DOCS --> VENV[("docs/.venv: pinned sphinx toolchain")]
       WORKITEM --> ITEMS["core/items: SphinxNeedsBackend + history (BUG_073)"]
       WORKITEM --> NEEDS
       GDOM -- "the pure rules.rst renderer" --> GUIDE["core/guidelines"]
       RULES["core/rules: docs.builds_strict, docs.needs_traceable, docs.design_home, docs.decisions_recorded, items.decisions_linked (NEW); read recorded builds, run nothing"] --> NEEDS
       RULES --> MANIFEST["core/manifest: docs.needs, state, block floor"]
       MACHINES["core/machines: DOCS_FIRST_GATES + the new landing gates"] -. names, never imports .-> RULES
       SESSION["domains/session: decisions on the session record"] --> RULES

As built: increment 1 (2026-11-09)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The decision text above is left as accepted. Increment 1 built the history
block with the marker spelled ``.. invariant-history:``, with **one** colon,
where this record and BUG_073 write ``.. invariant-history::``. In
reStructuredText ``name::`` is directive syntax, and an unknown directive is
an error, so the strict build fails with ``Unknown directive type``. The
one-colon form is a comment: it renders nothing, passes the strict build and
needs no ``conf.py`` change, which are exactly option B's requirements. This
was checked on Heap's pinned environment (Sphinx 9.1.0, docutils 0.22.4,
sphinx-needs 8.1.1). The architecture docs use the built spelling
(manifest.md, "The ``sphinx_needs`` round trip").

As built: increment 2 (2026-11-09)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

ADR-015 D1's ``sphinx`` adapter and ``core/docformat``'s rST reader, as the
architecture docs describe them (manifest.md, "Adapters"; overview.md,
``adapters/`` and the ``docformat`` row; cli.md, ``init``, ``doctor`` and the ``docs``
group). Where the build departs from the accepted text, or settles what it
left open:

- **D3's default rule stops below the repository root.** Read literally, "the
  nearest directory at or above ``paths.docs`` that holds a ``conf.py``" reaches
  a root ``conf.py``, which is ADR-015 D1's first detection home and a
  documentation repository's own content, so detection would skip exactly
  the tree it exists to find. The starter puts the docs project at ``docs/``
  and ruling 18 keeps it apart from the content, so the root is never the
  docs project. Until ``docs.needs.srcdir`` is a key (increment 3) the rule is
  read against the default ``paths.docs``. A documentation repository keeping
  its content at ``docs/`` is therefore detected only by ``init --ecosystem sphinx``; D13's store default means its docs project is not there.
- **``{outdir}`` is the per-run result bundle**, ``{result_bundle}/html``,
  ``/linkcheck`` and ``/needs``, not a ``vars`` entry. It lies under the state
  root as D1 requires, is cleared before each run, and is never shared by
  two sessions. ``{srcdir}`` is the ``vars`` entry ``init`` fills in.
- **The needs builder step is written by ``init``.** Adapter defaults are
  static, so whether ``conf.py`` configures ``sphinx_needs`` is read once, at
  ``init``, which writes the two-step ``commands.test`` and ``commands.test_one``.
  ``conf.py`` is read through ``ast``, never run; extensions built at run time
  are said in the report and the linkcheck test is written alone.
- **The narrowing settings are a note, not a hazard.** Any recorded hazard
  fails ``test.all_pass``, so the settings D1 says are annotated, not blocked,
  are noted on the run by a new base hook, ``annotate(result, root)``, which
  ``domains/pipeline`` and ``domains/sweep`` ask after ``read_run``. The list adds
  ``nitpick_ignore_regex`` and ``suppress_warnings`` to D1's three: both narrow
  what ``-W -n`` refuses in the same way.
- **The base adapter gains** ``coverage_applicable`` and ``coverage_reason``
  (D1's names), ``claims(relative, root)`` for the files that N/A covers, and
  ``init_settings(root)``. With ``conf.py`` at the root, ``claims`` covers only
  ``conf.py``, the documents, ``_static`` and ``_templates``, so a stacked
  ecosystem's code keeps its floor.
- **``owns_selector`` claims a document by suffix** (``.rst``, or a MyST ``.md``):
  it is asked without a root, so "a path under the source directory" cannot
  be read there.
- **A failed link is retried once** through ``-D linkcheck_retries=2`` on the
  linkcheck step.
- **The rST reader does not read ``:ref:`` as a link.** It names a label, not a
  file, and ADR-016 D1's links check is of file targets only. A ``:doc:`` or
  ``toctree`` target names a document without its suffix and resolves to the
  ``.rst`` file.
- **``doctor``'s ``coverage: not applicable (sphinx)`` row is built.** ADR-015
  D2's command rows per lane are not: they are that record's increment 2,
  with its lane.

The proofs: a toy Sphinx tree built by Heap's pinned environment (Sphinx
9.1.0, sphinx-needs 8.1.1), a broken ``:doc:`` reference failing the recorded
test by document, line and type and its fix passing, with
``coverage.meets_floor`` N/A naming the adapter; a toy Python project with a
starter-shaped ``docs/conf.py`` detected as ``python``; and ``docs assess`` over an
rST tree printing the same gaps twice.

As built: increment 3 (2026-11-09)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

D1's ``docs.diagrams`` list, D2, D3's ``docs.needs.srcdir`` and items placement,
D4, D5, D6 and D10's state, as the architecture docs describe them
(manifest.md, "Full schema"; cli.md, ``doctor`` and the ``docs`` group;
state_model.md, the docs gates; overview.md, ``core/needs``). Where the build
settles what the text left open:

- **The record is keyed by the tree's digest**, at
  ``<state>/docs/builds/<digest>.json``, and the build's ``needs.json`` is kept
  beside it as ``<digest>.needs.json``. The HTML still goes to
  ``<state>/docs/build/html``, as D5 says, which the next build rewrites, so the
  record cannot point into it. Two builds never share that directory: a
  build holds a lock on the state root and a second one refuses after a
  second's wait, naming the command to run again.
- **The digest** is of every file under the source directory, path and
  bytes, leaving out hidden directories (the ``.venv``) and ``_build``. The
  environment enters it through ``requirements.txt``, which is in the tree.
- **The environment's hash** is ``.venv/invariant-requirements.sha256``, the
  SHA-256 of ``requirements.txt``, written only after ``uv pip sync``
  succeeded. ``uv venv`` runs only when ``.venv/bin/python`` is absent. A
  ``docs build`` refuses a stale environment as it refuses a missing one,
  naming ``invariant docs venv``, and records nothing.
- **A green digest is not built again; a red one is.** ``docs build --force``
  rebuilds a green one. Exit 0 when green, 1 when not.
- **The level by state** is set at load: every profile says ``warn``, and an
  enforced project's load raises both rules to ``block``, with the provenance
  ``profile:<name> (docs.needs.state: enforced)``, so ``config show`` and ``rules list`` say what holds. A level may still lower them until increment 5's
  floor.
- **"Touches ``docs.needs``"** compares the block in the repository's manifest
  with the base's, as parsed YAML. A base that cannot be read counts as a
  change, the side an unanswerable question falls on. The user and store
  levels are not compared; ADR-014 D9's store leg is where a store's change
  is seen.
- **N/A versus failure.** A migrating project with no docs project is N/A;
  an enforced one is refused at load (no ``conf.py`` at or above ``paths.docs``
  and no ``srcdir``) and fails the gate if it reaches one. A docs project in a
  store answers "not established", the failure D5 recommends.
- **Reading ``needs.json``.** The current version is ``current_version``'s entry,
  or the last one. A need's link options are the fields ``needs_schema`` marks
  ``field_type: links`` (both majors write it, run on Heap's 8.1.1 and dang's
  9.2.0 output), or, without a schema, the keys with a ``_back`` twin.
  ``parent_needs`` is one of them, so a decision nested inside an element links
  to it. An external need (``is_external``) is another project's and is held to
  nothing. A decision with no status fails D6 item 4, as one outside the list
  does. A verdict names twenty failures at most, then the count.
- **The item roles take exactly their own directive** (``idea``, ``bug``), the
  *recommended* rule of D2, refused at load like the prefix.
- **``docs.diagrams``** keeps its value as written; ``Manifest.diagram_formats()``
  reads it as a list, ``none`` and null as no format, so no manifest and no
  ``config show`` output changes. A name with no known marker is not refused:
  ``docs.diagrams_current`` then finds no diagram, as before.
- **The adapter's detection keeps its default rule.** An adapter is handed
  the root alone (manifest.md, "Adapters"), so a configured ``paths.docs`` or
  ``docs.needs.srcdir`` does not reach detection; ``core/needs.srcdir_of`` is
  where the key is read, with the adapter's rule as its default.
- **``doctor``'s ``docs venv`` row** passes while a project migrates on a docs
  format other than ``sphinx``, saying the environment is not required until
  the migration, so invariant's own ``doctor`` is not red twice for one debt.
  The ``docs mandate`` row carries that debt.
- **For increment 4's starter:** sphinx-needs 8.1.1 warns ``needs.deprecated``
  on ``needs_extra_links`` ("use ``needs_links``"), which fails a strict build,
  so the starter's ``conf.py`` declares its links with ``needs_links`` (run).

The proofs: on a toy docs project, enforced, in Heap's pinned environment
(Sphinx 9.1.0, sphinx-needs 8.1.1, behind ``INVARIANT_TEST_SPHINX_BUILD``), a
dangling link (``[needs.link_outgoing]``), an unregistered option and a
docutils error each block ``docs.builds_strict`` named by file and line, and
the fix passes both gates; a decision with no element link blocks
``docs.needs_traceable`` by name. With a stand-in ``sphinx-build``: a landing
with no docs change N/A; an unmapped directive named; no record for the
digest blocking, naming ``invariant docs build``; a green digest not built
again; a role with no needs passing; the same project migrating on ``sphinx``
warning on each; on ``markdown``, N/A. Heap's ``needs.json`` (run, 1,291 needs,
behind ``INVARIANT_TEST_NEEDS_JSON``) classified with its seven element types
mapped to ``element`` and nothing unmapped. This repository, migrating on
``docs.format: markdown``: both gates N/A.

As built: increment 4 (2026-11-09)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

D11 and D12, as the architecture docs describe them (cli.md, ``init``, ``docs assess``, ``docs adopt`` and ``guidelines render``; overview.md, ``domains/docs``,
``core/guidelines``, ``core/docformat``, ``core/needs``; manifest.md,
``guidelines.checklist``). Where the build settles what the text left open:

- **The pins.** ``requirements.txt`` pins sphinx-needs 9.2.0, Sphinx 9.1.1,
  sphinxcontrib-mermaid 2.1.1 and every package they pull, resolved for
  Python 3.12 (run with ``uv pip compile``). sphinx-needs 9.2 is the release
  dang's strict build is green on (run, above), and its keys are
  ``needs_fields`` and ``needs_links``, which 8.1.1 already warns the old keys
  over (increment 3). Sphinx 9.1 is the newest release on Python 3.12; 9.2
  needs 3.13. The suite builds the starter strictly in exactly this set,
  created by ``init`` itself on Python 3.14, and the same set was run by hand
  on 3.12: both green, no warning.
- **The source directory is the directory above ``paths.docs``**, so the
  default is D3's ``docs/`` around ``docs/architecture``, and a path offered at
  ``init`` (``design/arch``) gets ``design/``. The starter is not written, and
  the project stays migrating with a note saying why, where that directory
  would be the root, already holds a ``conf.py`` (a Sphinx project of the
  project's own, D13's), or holds any file the starter writes. Nothing is
  ever written over.
- **``docs.needs.srcdir`` is written**, though the default rule would find
  it: ``--dry-run`` resolves the manifest it would write before ``conf.py``
  exists, and an enforced manifest with no docs project is refused at load.
- **In a store** the starter goes under the store root, where
  ``records.docs`` resolves (ADR-016 ruling G), and its keys go to this
  repository's block with ``records.backlog: store`` (D3). D5's store leg
  answers it "not established" until increment 8, as D5 recommends.
- **The two generated pages are written by the starter from no ruleset**,
  with the managed marker, so the toctree names pages that exist before any
  ruleset does and ``guidelines render`` takes them over. So that the toctree
  names the checklist where it will be rendered, a null
  ``guidelines.checklist`` is ``<srcdir>/checklist.rst`` under the mandate,
  beside ``rules.rst``, instead of beside the ruleset.
- **``rules.rst`` is rendered where ``docs.format`` is ``sphinx``** and the
  source directory lies in the tree (a store's is not this command's), so a
  migrating project on Markdown, such as this one, gains no page. The need
  type is the ``rule`` role's first type. A link is a need id when it matches
  the starter's ``needs_id_regex``, ``^[A-Z][A-Z0-9_]*_[A-Z0-9_]+$``
  (``core/needs.NEED_ID``); a path never does.
- **The item fields** are read by ``conf.py`` at build time from the items
  pages it names (``_ITEM_FILES``, the backlog page), less the options a need
  directive owns, as dang's ``_backlog_fields`` does.
- **The element needs** are the assessment's own areas, so a fresh starter
  has no ``areas`` gap; an id is the element prefix and the area's name as a
  need id, or its path where two names would collide. "Sphinx-needs
  present", for the assessment's element-need rule, is ``docs.format: sphinx``
  with a ``conf.py`` whose literal ``extensions`` list ``sphinx_needs``; one that
  cannot be read keeps the whole-text rule.
- **Adoption** refuses Markdown in place anywhere, and any source not in
  ``sphinx`` in an enforced project, by copy too; both after the location
  checks, so a source outside the roots is still told why first.
- **``init --force``** over an enforced manifest keeps the keys that make it
  enforced: rewriting the manifest never moves a project back to
  migrating, which D10 keeps to the reasoned route.
- **The environment** is created when either prompter may ask (the docs
  step's or the questionnaire's), and a failure, ``uv`` absent or a sync that
  failed, is reported with ``invariant docs venv`` named, never a failed
  ``init``.
- **Not built here:** the refusal of a level question over ``docs.format``,
  which D11 places with ADR-017 increment 3 (increment 8).

The proofs: ``init`` on a toy Python project and a toy Flutter tree writing
the starter, the manifest enforced on it, and the assessment finding no gap;
interactive ``init`` creating the environment with uv and ``docs build`` green
on both, then ``guidelines render`` with this repository's ruleset green too
(behind ``INVARIANT_TEST_SPHINX_BUILD``); ``--dry-run`` naming every file
written without a terminal, neither creating an environment, both naming
``invariant docs venv``; ``guidelines render`` writing ``rules.rst`` and
``generated_current`` catching a hand edit; a collision of two rule ids
refused at load. The existing init proofs (ADR-016's offers, ADR-017's
report) stand where the docs exist, and change only where the starter
replaced the Markdown one.

As built: increment 5 (2026-11-10)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

D7's ``docs decision new``, D8, D9, D10's switch and ruling 19's floor, as
the architecture docs describe them (cli.md, the ``docs`` group, ``session decisions`` and "Work items"; manifest.md, ``docs.needs.refused_paths`` and "An
override either takes effect or says it did not"; state_model.md, the docs
gates; overview.md, ``core/needs``, ``core/rules``, ``domains/docs``,
``domains/session`` and ``domains/workitem``). Where the build settles what the
text left open:

- **A record page** is ``<srcdir>/decisions/ADR-<nnn>-<slug>.rst``, the slug
  the title lower-cased with every run of other characters as ``-``. It holds
  the label ``adr-<nnn>``, the title ``ADR-<nnn> — <title>``, and one need, the
  record, of the ``decision`` role's first type, in the first of
  ``docs.needs.decision_statuses``, with a paragraph naming what to write next.
  The next number is one past the highest any ``.rst`` under ``decisions/``
  spends, by file name (``ADR-<n>``) or by a need id ``<prefix>ADR_<n>`` of any
  decision type, read with ``core/docformat``'s ``rst_directives``. A record is
  never deleted (a superseded one stays, linked, D7), so the pages are the
  whole record of spent numbers, as the two stores are for items. The page
  is appended to the last toctree of
  ``decisions/index.rst``, which gains one if it has none; a toctree with
  ``:glob:`` lists it already and is left alone, since an explicit entry
  beside a glob would be listed twice. With no ``decisions/index.rst`` the
  command is refused, naming it, because a page in no toctree fails the
  strict build. The record need is a decision like any other, so
  ``docs.needs_traceable`` holds it to ``require_links``; the command's output
  names the rules it owes.
- **``docs.design_home``** reads ``docs.needs.refused_paths`` (null: D8's three
  globs; a list replaces them whole, as ``types`` does) and refuses, beside
  them and whatever the list says, any ``.md`` or ``.markdown`` file under
  ``paths.docs`` or ``<srcdir>/decisions/``. The generated files invariant
  declares, the checklist and the instruction files, are never refused.
  Like the isolation rules, it screens the edit tools only (BUG_020's
  stated limit).
- **What "held" means for an item.** ``items.decisions_linked`` reads the
  recorded build of the tree as it stands, else the last build recorded
  under the state root that kept a ``needs.json`` (by its ``at``), because an
  item is written into a tree that has not been built yet. With no record it
  refuses, naming ``invariant docs build``. An id is a whole token carrying a
  prefix of a ``decision``, ``requirement``, ``ui`` or ``rule`` type and ending on a
  letter or a digit, so prose naming the pattern (``DEC_ADR_<nnn>``) is no id.
  It runs at three places: the hook, on what an edit tool writes into
  ``items.path`` or ``items.closed_path``; ``invariant item new``, ``transition``
  (its reason and ruling) and ``residue --add``, in ``domains/workitem``, before
  anything is saved, where ``item transition --force --reason`` passes it as
  the recorded route; and the landing, over the lines the session added to
  those stores (``core/git.changed_lines``).
- **``session decisions``** has ``add <DEC_id>``, ``add --draft "<one line>"``,
  ``resolve <n> <DEC_id>`` (the draft's text is kept beside the id), ``remove <n>`` and ``show``, numbered as a plan is. An id must be a need id with a
  decision type's prefix.
- **``docs.decisions_recorded``** reads the declared entries and the decision
  ids the plan's deliverables and the session's own commit messages
  (``<base>..HEAD``) cite. The items it changed are ``items.decisions_linked``'s,
  so no id is reported twice. Every id must be held by the green record of
  the tree as it stands. It is N/A with no session and with nothing declared
  or cited.
- **The switch is a sixth rule, ``docs.mandate_kept``.** It compares
  ``docs.needs.state`` in the repository's manifest at the session's base with
  the tree in hand; an absent key reads as ``migrating``. Any other change
  passes, checked, rather than skipping, so a migrating project's landing
  does not show a skipped block-level gate every time; with no base to
  compare it is N/A. It blocks in every profile, and its floor holds in every state, because the change it
  refuses leaves the project migrating, where the other rules' floor no
  longer applies (a level lowering it in the same change would otherwise
  pass it). A store's manifest is not compared: that is ADR-014 D9's store
  leg (increment 8).
- **The floor** (ruling 19) is checked at load, once ``docs.needs`` has: any
  level below ``block`` (``ask``, ``warn``, ``off``) on one of the five rules in an
  enforced project, or on ``docs.mandate_kept`` anywhere, is refused, naming
  ruling 1, the level that set it and the three recorded routes. The two
  environment escapes are not refusals: ``INVARIANT_PROFILE`` does not lower a
  floored rule, and ``INVARIANT_DISABLE`` naming one is ignored with a note on
  stderr, for the reason a mistyped token there is not a refusal (BUG_050):
  it is reached by somebody already blocked.
- **The starter's ruleset.** ``init`` writes ``docs/guidelines/ruleset.yaml``
  (ADR-012 D3's default) with a ``docs`` section and the two judgement rules,
  both ``warn`` and in the ``review`` phase: ``docs.items-carry-no-design`` applies
  to the items store, ``docs.decisions-are-declared`` to every path. It sets
  ``guidelines.ruleset``, and renders ``rules.rst`` and ``checklist.rst`` from it,
  so ``guidelines.generated_current`` is quiet on a fresh starter. A ruleset
  the project configures is never rewritten, and neither is a file already
  at that path, or a store's: ``init`` then prints the two rules to add by
  hand, unless the configured ruleset holds both already. ``init --force``
  over an enforced manifest keeps ``guidelines.ruleset`` with the keys it
  already kept (increment 4).
- **The design agent** is ``feature-architect``, the bugfix lane's design step
  too (``agents.roles.design``). Its design phase ends with ``session decisions add``, and its report gains the ``DECISIONS:`` block.
- **Migrating.** Every rule here warns, and a level may lower the five
  freely. invariant itself warns on a write to ``docs/adr/`` or to Markdown
  under ``docs/architecture/``, which is its debt until increment 7 (ruling 4).
  This record is written as Markdown under that warning, as its own
  "format" note says.

The proofs, on increment 3's enforced toy project with its stand-in
``sphinx-build``: ``docs decision new`` minting ``DEC_ADR_001``, numbering past a
page written by hand, listing each page and leaving a globbing toctree
alone; a write to ``docs/adr/ADR-002.md`` refused naming ``docs decision new``,
and a Markdown guide page and a report under ``paths.reports`` written freely;
an item edit, an ``item new``, a ``transition`` and a ``residue --add`` naming an
unknown ``DEC_`` refused, nothing saved; a session with a draft blocked at the
landing until it is a need the green build holds; ``enforcement.rules: {docs.builds_strict: warn}`` refused at load naming ruling 1; through the hook
of a project ``init`` made enforced, ``invariant override docs.design_home --reason`` passing one write and the next refused. The same toy project
migrating: each warns. Behind ``INVARIANT_TEST_SPHINX_BUILD``, a minted record
page building strictly in the starter's pinned environment.

As built: increment 6 (2026-11-10)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

D14's three commands, as the architecture docs describe them (cli.md, the
``docs`` group and "Work items"; manifest.md, "The ``sphinx_needs`` round trip"
and "The ids a store has spent, and the closed store"; overview.md,
``core/mdconvert``, ``core/items``, ``domains/docs`` and ``domains/workitem``). Where
the build settles what the text left open:

- **``item migrate --to <backend> [--path] [--closed-path] [--dry-run]``.**
  The target is any file-backed backend (``markdown``, ``json``,
  ``sphinx_needs``), and the source is the configured store and, when
  ``items.closed_path`` is set, its closed store too. ``--path`` defaults, for
  ``sphinx_needs``, to the docs project's items page (``<srcdir>/backlog.rst``,
  the starter's); every other target names it. With ``--closed-path``, an item
  in a terminal state of its own machine goes there (``fixed`` is not
  terminal); without it every item goes to ``--path``, as a project with no
  closed store keeps them now. A closed store no item goes to is not
  written, so the switch never names an empty file.
- **The read-back.** The whole move is made on a staged copy of the target
  stores and read back by a fresh backend before anything is written: type,
  title, status, every field, residue, history and body must read back
  exactly (``core/items.differences``). Nothing is normalised: a number where
  ``sphinx_needs`` writes text, or a line break in an option, is a difference
  that refuses the move, naming the item and the field. Items the target
  holds already are kept; an id the move would bring again is refused. The
  source store and the manifest are never written: the output names the
  settings the migration session switches last, and the session deletes the
  source, as D14 says.
- **The ``sphinx_needs`` residue is lossless.** It is one option, entries
  joined by ``;``, so an entry holding a ``;`` read back as two: eleven of this
  repository's items carry one. An entry's ``;`` is now written ``\;`` and its
  ``\`` as ``\\``; any other backslash reads as written, so every existing
  residue reads as before. Checked under the strict build (below).
- **Item bodies are kept as written** (D14 as it then read: "keeps its ...
  body"; ruling 20 has since amended it, "As built: ruling 20" below), so a
  Markdown body moves into an rST directive as Markdown. Run on a copy of
  this repository's backlog in the starter's pinned environment, the strict
  build fails on the bodies with 162 docutils diagnostics (123 warnings, 39
  errors: unclosed inline markup, unexpected indentation, Markdown fences).
  Converting bodies would contradict the read-back D14 asks for, so it is
  not done here. Increment 7 owes the choice (Open questions, below).
- **pandoc, pinned in the docs environment.** The pin is
  ``pypandoc_binary==1.17`` (pandoc 3.9), found at
  ``.venv/lib/python*/site-packages/pypandoc/files/pandoc``. It is not in the
  starter's ``requirements.txt``: a project that starts enforced never
  migrates, and the binary is large. A migration in an environment without
  it is refused, naming the line to add and ``invariant docs venv``; an
  environment out of sync is refused as ``docs build`` refuses it.
- **The converter works on pandoc's tree.** pandoc reads the Markdown (``gfm``
  by default; ``--from`` names another reader) into its JSON tree,
  ``core/mdconvert`` rewrites the tree, and pandoc writes the rST. The rewrite
  is pure and testable without pandoc. pandoc writes a raw block and the
  block after it on adjacent lines, which ends a directive "without a blank
  line" under ``-W``, so every raw block carries a closing marker line that is
  turned back into a blank line after pandoc writes.
- **Links.** A link to another record's Markdown file (``ADR-<n>…``) becomes
  ``:need:`` to its record need. A link to a page of the docs project, one in
  the same batch or one there already (as ``.rst``, or as a document the
  project reads), becomes ``:doc:``. An external URL stays. An anchor is
  dropped and said. Anything else is not converted: an in-page anchor (a
  Markdown heading's anchor has no Sphinx label), a file that is not a page,
  or a page outside the docs project or not converted yet. So architecture
  pages are converted before the records that link to them.
- **What is left unconverted.** Raw HTML, inline or block, and a link that
  cannot be converted. The smallest block holding it (a paragraph, a list
  item's paragraph, a table, a heading) becomes ``.. invariant-unconverted:: <reason>``, holding the block's Markdown as pandoc writes it back. A block
  that is one HTML comment becomes an rST comment, so a privacy exemption
  marker keeps covering its block (ADR-001 D24). A ``mermaid`` code block
  becomes ``.. mermaid::``, a ``plantuml`` or ``uml`` one ``.. uml::``. Section ids
  are dropped: pandoc writes them as labels, labels are global in a Sphinx
  project, and every record has a "Context".
- **A record page** is named as ``docs decision new`` names one,
  ``ADR-<nnn>-<slug of the title>.rst``, keeping the record's number, with the
  label ``adr-<nnn>`` and the record's heading. The record need holds the
  metadata list. Its status is the first word of ``Status:``, lower-cased, and
  must be one of ``docs.needs.decision_statuses``, or the record is refused.
  Its links: a metadata sentence saying "amends" or "supersedes" links every
  ADR it names, in its text or as a link's target. The first sentence under
  ``Supersedes:`` supersedes, and every sentence under ``Amends:`` amends.
  "Amended by" and "Superseded by" are the other record's links and are not
  written. Every heading ``D<k>`` followed by a dash, colon or full stop
  becomes the need ``<prefix>ADR_<nnn>_D<k>``, ``part_of`` the record, in its
  status, and replaces the heading; a deeper heading inside it becomes a
  rubric, because a section cannot open inside a directive. Under a heading
  starting "Ruling", each numbered item, and each bullet opening with a
  letter and a full stop (``A.``), is its own one-item list under the label
  ``adr-<nnn>-ruling-<k>``. A key used twice is labelled once. Prose citing a
  ruling is left as written. A record whose decisions are not ``D<k>``
  headings (ADR-001's are table rows) converts to its record need alone, and
  its decisions are a deliverable. The pages are listed in
  ``decisions/index.rst`` in number order. A number a page there already spends,
  or one two files of the batch carry, is refused, and every file is
  converted before anything is written.
- **A prose page** is written beside its source as ``.rst``, or under
  ``--into``. It must lie in the docs project and is never written over.
  It is listed in the toctree of the nearest ``index.rst`` at or above it;
  with none, a note says to list it. A page under ``paths.docs`` is reported
  as owing its element needs, which the converter never writes (D14).

Converting all nineteen of this repository's records as a smoke run gave
ADR-018 its record and D1 to D14 and ADR-001 its record alone, and left four
constructs: ``<format>`` in ADR-016 and ``<name>`` in ADR-008, which a Markdown
reader takes as HTML tags (GitHub renders them as nothing), and two links in
ADR-009 to ``oracle-panel.md``, which is not a page yet.

The proofs: a copy of this repository's backlog (163 items now, 161 when this
record was written) migrated to ``sphinx_needs`` with a closed store, and read
back field for field and history row for row; any-to-any moves, a read-back
that differs and an id clash each writing nothing; with a stand-in for
pandoc, the tree rewrite, the record page, the rulings and the links. Behind
``INVARIANT_TEST_SPHINX_BUILD`` (the starter's pins, sphinx-needs 9.2.0, with
``pypandoc_binary`` in the same environment), the following hold. A copy of
ADR-016 converted leaves exactly its ``<format>``. With that one construct
rewritten in the copy, it converts with D1 to D9 as needs ``part_of``
``DEC_ADR_016`` and builds strictly. A paragraph of raw HTML, migrated as
prose, fails the build on ``invariant-unconverted``, by file and line. And an
item whose residue holds a ``;`` builds strictly.

As built: ruling 20 (2026-11-10)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``item migrate`` converts item bodies, as the architecture docs describe it
(cli.md, "Work items"; manifest.md, "Backends for work items"; overview.md,
``core/items``, ``core/mdconvert``, ``domains/docs`` and ``domains/workitem``).
Where the build settles what the ruling left open:

- **A body format is the backend's.** ``markdown`` and ``json`` hold Markdown,
  ``sphinx_needs`` rST (``core/items``' ``body_format``). JSON's bodies are the
  text ``item new --body`` is given, as the markdown backend's are, so a move
  between those two stays byte for byte, as increment 6 proved it.
- **Only Markdown to rST converts.** The same format on both sides moves as
  written, byte for byte, and pandoc is never run. An empty body is never
  converted.
- **rST to Markdown is refused** (``sphinx_needs`` to ``markdown`` or ``json``)
  when any item carries a body, naming the items, and nothing is written.
  The converter is one way, ruling 20 names that way only, and a body moved
  as written would put rST in a Markdown store, the mislabelling ruling 20
  rejected in the other direction; a later Markdown-to-rST move would then
  convert rST as Markdown. Items with no body move. This is the
  conservative choice, and the first to be reopened if a project needs to
  move back.
- **The converter is ``docs migrate``'s.** ``domains/docs.item_body_converter``
  resolves the docs project, its pandoc (refused before anything is
  written, naming ``pypandoc_binary==1.17`` and ``invariant docs venv``, as
  ``docs migrate`` refuses; with no docs project, naming that) and the
  decision prefix, and converts each body through
  ``core/mdconvert.convert_prose``. A link is mapped by ``docs migrate``'s
  rules, read against the directory the item's store sits in, plus one:
  a link to an item's own file in a markdown store (``<id>.md``) becomes
  ``:need:`` to that item, as a link to a record becomes its record need.
  About two hundred of this repository's item links are of that kind. ``item migrate --from <reader>`` names pandoc's reader, as ``docs migrate`` does.
- **A body is converted as nested text** (``convert_prose(..., nested=True)``):
  it stands inside a directive, where a section and a transition cannot
  open. A heading becomes a rubric, as a deeper heading inside a decision
  need already does. A horizontal rule has no form there and is left
  ``invariant-unconverted``; the same holds now inside a record's decision
  needs.
- **The read-back** compares every item with its body as converted, newlines
  at either end dropped, as the backend stores it. A body pandoc writes
  with a leading indent (a block quote first) would read back differently
  and refuse the move by name; none of this repository's does.
- **Each construct left unconverted is named** by item, target store, line
  and reason (``Migration.unconverted``; ``--json``'s ``unconverted``), read from
  the staged store before anything is written, including one inside a list
  item. The converter's notes (an anchor dropped) are named by item.

The proof, behind ``INVARIANT_TEST_SPHINX_BUILD`` (the starter's pins,
sphinx-needs 9.2.0, ``pypandoc_binary`` 1.17): a copy of this repository's
backlog (163 items) migrated into a migrating toy project's starter, with
``DEC_ADR_001`` to ``DEC_ADR_019`` minted first as increment 7 converts the
records first, converted with the real pandoc, read back, and built
strictly. The build fails with 51 diagnostics, every one an
``invariant-unconverted`` construct, and they are exactly the 51 the migration
named, in 33 items: 38 links to architecture pages the toy project has not
converted (``oracle.md`` 12, ``cli.md`` 9, ``state_model.md`` 7, ``manifest.md`` 6,
``oracle-panel.md`` 2; ``overview.md``, which the starter has, converted), 3
links to ``guide/oracle-web.md``, 7 horizontal rules (all in BUG_016), and 5
raw HTML constructs (``<id>`` in BUG_003, ``<message>`` and ``<abs>`` in BUG_067,
``<record>``/``<line>``/``<col>`` and ``<head prefix>`` in BUG_090), placeholders
written without backticks that a Markdown reader takes as tags. In this
repository the 41 links name files under ``docs/``, so they convert to ``:doc:``
references once those pages are pages of the docs project, which increment
7 makes them before it moves the items; the twelve others are rewritten by
hand.
With the stand-in pandoc: a same-format move running no pandoc, ``json``
bodies converted, rST to Markdown refused by item and an item with no body
moving, an unconverted construct named by line, and a missing pandoc and a
missing docs project each refused with nothing written.

As built: increment 7 (2026-11-10)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

invariant's own migration, as a session with a plan of five deliverables
(D14), carried out with the engine's own commands: ``docs venv``, ``docs
migrate prose`` and ``adr``, ``item migrate``, ``guidelines render``, ``docs
build`` and ``doctor``. The strict build is green over 43 documents, every
need declared and linked, and ``doctor``'s ``docs mandate`` row passes. The
freeze lifts here (ruling 15). What the migration settled is one decision:

.. dec:: invariant's docs project: its layout, its element needs and its links
   :id: DEC_ADR_018_I7
   :status: accepted
   :part_of: DEC_ADR_018
   :affects: COMP_DOMAINS_DOCS, COMP_CORE_NEEDS, COMP_ITEMS_SPHINX_NEEDS, COMP_MANIFEST_FILE, COMP_CORE_GUIDELINES

   - **The project is** ``docs/`` **(D3), and MyST stays for what is not
     design.** ``conf.py`` keeps ``myst_parser`` beside ``sphinx_needs`` and
     the starter's types, links and item fields, so the user guide and the
     audits stay Markdown (D8: they are not design). ``requirements.txt`` is
     the starter's pins plus ``myst-parser`` 5.1.0 and what it pulls, and
     ``pypandoc_binary`` 1.17, resolved for Python 3.12. ``index.rst`` is
     written by hand: pandoc cannot convert MyST's toctree fences. The
     ``docs`` dependency group in ``pyproject.toml``, a second, range-pinned
     Sphinx toolchain without sphinx-needs, is removed.
   - **An element need per module**, ``COMP_<LAYER>_<MODULE>``. The
     overview's ``core/`` and ``oracle/`` tables and its ``domains/`` list
     became the needs, each row's "Owns" and "Never does" its content, so the
     text has one home; ``adapters/``, ``hosts/``, ``cli/`` and the shipped
     data are written as needs beside their prose. The pages that describe
     something else carry it: the machines on :doc:`/architecture/state_model`
     (``COMP_MACHINE_*``), the command groups on :doc:`/architecture/cli`
     (``COMP_CMD_*``, ``part_of`` ``COMP_CLI_MAIN``), the manifest and the
     three item backends on :doc:`/architecture/manifest`, the two
     LaunchAgents on :doc:`/architecture/oracle`, and the panel's seven
     screens as ``ui`` needs on :doc:`/architecture/oracle-panel`.
   - **Links are** ``affects``. A D-decision links the elements its text
     names by path (``core/rules``, ``domains/session`` and so on); naming
     none, the rule registry when it names a rule id, or the command groups it
     names; naming neither, the elements chosen for its record. A record need
     links its record's elements. A bug links the modules its ``area`` field
     names, and twelve with no usable area were linked by hand. ADR-001's
     decisions are table rows, so its 25 rows became ``DEC_ADR_001_D1`` to
     ``D25``, each ``part_of`` the record and linked by hand.
   - **Fixed in the Markdown before converting**, so the converter left
     nothing: placeholders a Markdown reader takes as HTML tags written as
     code (in ``oracle.md``, ``oracle-panel.md``, ADR-008, ADR-009, ADR-016,
     BUG_003, BUG_067 and BUG_090); BUG_016's seven horizontal rules dropped;
     the overview's link to ``ruleset.yaml``; and a closing fence in
     ``oracle.md`` followed by prose on its line, which closed nothing and
     swallowed some four hundred lines into a diagram.
   - **The ruleset** gains the two judgement rules (D8, D9), as ``init``
     says to add them by hand to an existing ruleset, and its links name
     ``DEC_ADR_007_D6`` and ``DEC_ADR_007_D11``. Enforced, the checklist is
     rendered to ``docs/checklist.rst`` beside ``rules.rst``.
   - **The Markdown sources are deleted** (D14): ``docs/adr/``, the six
     ``docs/architecture/*.md``, ``docs/backlog/``, ``docs/index.md`` and
     the Markdown checklist. Their history stays in git.

As fixed: BUG_128 (2026-11-16)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

D6 says what ``docs.needs_traceable`` checks, and D11 what ``init`` writes
for a new project; neither said what a docs project built by hand before it
adopted invariant is checked against. dang is the case: 141 decisions of
status ``agreed``, decisions linked to requirements through ``satisfies``,
and five directives beyond the baseline (``port``, ``instr``, ``wp``,
``issue``, ``inc``), checked against the baseline ``docs.needs`` and reported
as some 263 problems under one fix line naming only ``docs.needs.types``.
Where the fix settles what the text left open:

.. dec:: A hand-built project's vocabulary is described in docs.needs, never derived from conf.py, and each problem names the setting that settles it
   :id: DEC_ADR_018_B128
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D6, DEC_ADR_018_D11
   :affects: COMP_CORE_NEEDS, COMP_CORE_RULES, COMP_DOMAINS_DOCS, COMP_ADAPTERS_SPHINX

   - **Not derived.** Adoption does not write ``docs.needs`` from a project's
     ``conf.py``, for three reasons read in dang's. ``needs_types`` names
     directives and prefixes, never roles, so which role ``port`` or
     ``screen`` plays is a judgement a derivation would guess, and a wrong
     guess moves every role rule. A status ``enum`` in ``needs_fields`` is
     one list for every type (D6 item 4), so dang's 18 values, ``filed``,
     ``open`` and ``done`` among them, would all become decision statuses.
     And ``needs_links`` names link options, never which ones a decision
     owes; a ``require_links`` written to fit how the needs link today would
     hold by construction and hide every decision that links nowhere it
     should. A ``conf.py`` is also a program (dang's computes its fields from
     a file), and invariant reads it only through ``ast``.
   - **Each problem names its setting.** ``core/needs.check`` tags every
     problem with the setting that settles it (``docs.needs.types`` for an
     undeclared directive or a prefix, ``docs.needs.decision_statuses`` for
     a status, ``docs.needs.require_links`` for a link) and what it read.
     ``docs.needs_traceable``'s message counts the problems by setting, its
     detail names twenty taken in turn from each kind, so the largest kind
     never hides the others, and it gives one fix line per kind present,
     naming the setting and what the needs carry: the directives and how many
     needs each holds, the statuses decisions carry, and what the needs
     failing a link rule link to instead, by role and link option. Each line
     offers both ways out, fixing the needs or describing the project in the
     setting, and picks neither.
   - **Adoption names the settings.** Where ``init`` finds a ``conf.py`` that
     loads ``sphinx_needs`` above ``paths.docs`` (the starter refused over it,
     or ``paths.docs`` already there inside it while the configuration being
     written, the mandate it keeps included, is not ``docs.format: sphinx``),
     its note says the project is adopted as it stands with ``docs.format:
     sphinx``, still migrating, and names the three settings, with the
     directives ``conf.py``'s literal ``needs_types`` declares beyond the
     configured types (read by the ``sphinx`` adapter's ``conf_facts``). A
     ``conf.py`` whose content is the repository's own still points to D13.
     ``init`` writes none of the three.

The proof is ``tests/test_bug_128_repro.py``, unchanged but for its
expected-failure marker: against the baseline, a needs.json with an
``agreed`` decision linked only through ``satisfies`` to a requirement and an
undeclared ``wp`` directive draws all three kinds, and the fix lines name
``docs.needs.types``, ``docs.needs.decision_statuses`` and ``require_links``.

As fixed: BUG_124 (2026-11-17)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

D4 calls ``==`` pins *recommended* and notes that dang's file uses ``>=``, so
a range file is accepted input; but it fills the environment with ``uv pip
sync``, which installs exactly the packages a file names and none of what
they depend on. That is right only for a complete pinned set, like the
starter's. Over dang's four ranges it left an environment without
``docutils``, recorded it in sync, and ``sphinx-build`` died on import.
Where the fix settles what the text left open:

.. dec:: docs venv syncs a pinned file as written, resolves any other first, and records nothing until the environment checks and runs sphinx-build
   :id: DEC_ADR_018_B124
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D4
   :affects: COMP_DOMAINS_DOCS, COMP_CMD_SETUP

   - **A fully pinned file is synced as written.** A file whose every
     requirement is ``name==version`` (extras, markers, hashes and index
     options allowed; no include, editable, URL or wildcard) is ``uv pip
     sync``-ed exactly as today, so the starter's environment, and
     invariant's, is the same set it always was.
   - **Any other file is resolved first.** ``uv pip compile --python <.venv>``
     writes the file's resolution to ``.venv/invariant-requirements.lock.txt``
     and that lock is synced, so the environment holds what the ranges need
     and nothing left over from an earlier sync. Nothing is written in the
     project's tree. A later ``docs venv`` resolves again, so a range still
     lets a new release move the build's warnings: that is D4's reason to
     recommend pins, unchanged.
   - **Recorded only when it can build.** After the sync, ``uv pip check``
     must pass and ``<.venv>/bin/sphinx-build --version`` must run. A failure
     is refused, quoting what is missing; a pinned file that leaves out what
     its packages depend on is told to pin those too or to write ranges, since
     invariant does not add unpinned packages to a set the project pinned.
   - **Nothing reads in sync meanwhile.** The recorded hash is removed before
     the first step and written after the last, so a refused or failed
     re-sync of an environment that was in sync leaves it out of sync.
     ``venv_state`` stays a read of the hash; doctor's row still runs
     ``sphinx-build --version``.

The proof is ``tests/test_bug_124_repro.py``, unchanged but for its
expected-failure marker (and the ``pytest`` import only it used): over dang's
four ranges, through a fake modelling how uv treats each command, the
environment now holds ``docutils``.

As fixed: BUG_147 (2026-11-17)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

D10 has ``init --force`` keep the keys that put an enforced project under the
mandate, and B128 tells a project adopted as it stands to set ``docs.format:
sphinx`` and describe its vocabulary by hand, still migrating. Nothing said
what ``--force`` keeps of a migrating manifest, so it kept nothing: an adopted
project came back ``docs.format: markdown``, its ``docs.needs`` description
gone, and every docs reader and gate read its rST as Markdown. Where the fix
settles what the text left open:

.. dec:: init --force keeps the docs project's description its manifest sets, in any state
   :id: DEC_ADR_018_B147
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D10, DEC_ADR_018_B128
   :affects: COMP_CMD_SETUP, COMP_CLI_ONBOARDING, COMP_CORE_DOCFORMAT

   - **The description is kept.** Over an in-repo manifest, ``--force`` keeps
     ``docs.format``, ``docs.needs.srcdir``, ``docs.needs.types``,
     ``docs.needs.decision_statuses`` and ``docs.needs.require_links``: what
     the docs project is, and the four settings B128's note names. Whatever
     the state, so an adopted project stays adopted and migrating; under an
     enforced one the mandate's values come first and the description fills
     in the rest.
   - **Only what the manifest sets.** Each is read from the manifest's own
     file, never from a default or another level, so a manifest with no
     ``docs`` block is rewritten as before, byte for byte, and nothing a
     user level sets is copied into the repository.
   - **Nothing else of the block.** ``diagrams``, ``index``,
     ``needs.refused_paths`` and the rest are rewritten as ``--force`` always
     rewrote them: it rewrites the manifest, and ``invariant configure`` is
     the route that edits one. ``init`` still derives none of the
     description from ``conf.py`` (B128). A store project's block is
     rewritten in place and keeps them already.

The proof is ``tests/test_bug_147_repro.py``, unchanged but for its
expected-failure marker (and the ``pytest`` import only it used): a project
adopted as B128's note says keeps ``docs.format: sphinx`` through ``init
--force``.

Planned: increment 8 (2026-11-23)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Increment 8 is D13 (documentation repositories) together with BUG_118's
fix, settled by rulings 21 to 24. The user approved the plan on 2026-12-05
(ruling 25), so each decision below is accepted. Build 8a has landed; 8b and
8c have not. Where a decision settles something D13 left open, it amends
D13; the accepted text above stays as written.

.. dec:: Increment 8's scope: D13 and BUG_118 only
   :id: DEC_ADR_018_I8A
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D13
   :affects: COMP_CORE_RULES

   - **Already built elsewhere.** The increment-8 row also names any docs
     project in a store (D3, D5's store leg). That exists: the strict build
     reads the store leg (BUG_123), ``docs.mandate_kept`` compares the store's
     manifest at the store's base (ADR-014 increment 4c-2), and ADR-020 made
     the store ``init``'s default. BUG_118's second cause (a content
     ``docs/conf.py`` skipped as the docs project) went with ADR-020 D8, which
     moved a new project's docs project to ``invariant-docs/`` and reads the
     skip from the resolved ``docs.needs.srcdir``.
   - **Placed elsewhere.** D11's refusal of a ``docs.format`` question at a
     level is built with ADR-017 increment 3. Heap's gaps and dang's
     migration are sessions in their own projects (the ADR-032 roll-outs and
     their own plans), not engine work.
   - **What is left, and built here:** the precedence rule (I8B), the
     in-repo home check (I8C), the read-only links and the content's
     ``needs.json`` (I8D), the content tree as a refused home for invariant's
     own needs (I8E), the designed structure and its gate (I8F), and the
     starter for a documentation repository (I8G) (*recommended*).

.. dec:: Detection: a Sphinx content tree outranks a packaging file unless the repository ships code
   :id: DEC_ADR_018_I8B
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_015_D1
   :affects: COMP_ADAPTERS_BASE, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_SPHINX, COMP_CLI_ONBOARDING

   Ruling 21, and BUG_118's fix.

   - **What counts as code.** The repository ships Python code when it holds a
     ``.py`` file that is not set aside. Set aside are every ``conf.py`` of a
     Sphinx tree, the directories that ``conf.py`` adds to ``sys.path``
     (literal entries, read by the sphinx adapter's ``conf_facts``; a
     directory named ``_ext`` when they cannot be read), Sphinx's own
     ``_static`` and ``_templates``, the docs project's source directory,
     hidden directories, virtual environments and the paths git ignores.
     ``pyproject.toml``'s dependency list is not read, so no list of "Sphinx
     packages" has to be kept (*recommended*).
   - **Where it lives.** The python adapter gains ``ships_code(root,
     set_aside)``. ``adapters.detect`` asks it only when ``sphinx`` was
     detected too, and passes the set-aside directories the sphinx adapter
     claims. No code: ``python`` is dropped and ``sphinx`` is primary. Code:
     the order is unchanged, ``python`` primary and ``sphinx`` second. The
     rule stays inside ``adapters/``, so no arrow moves.
   - **Existing manifests are not rewritten.** ``ecosystem`` is a manifest
     key. A project ``init`` already wrote as ``python`` stays so until
     ``init --force`` or ``invariant configure`` changes it. ``doctor``'s
     ecosystem row says when detection now disagrees with the manifest,
     naming both.
   - **Two content trees still ask** (ADR-015 D1), whatever the precedence.
   - **As built (2026-12-04).** BUG_118's fix landed as
     :need:`DEC_ADR_015_B118`, which keeps the rule and moves the seam: the
     base adapter gains ``holds`` and ``yields_to``, the sphinx adapter
     answers ``holds``, and the python adapter opts in with
     ``yields_to_held_content``, in place of ``ships_code`` on the python
     adapter. What is set aside differs too: B118's sphinx adapter ``holds``
     every file under a content tree below the root, and beside a root
     ``conf.py`` what Sphinx owns there plus ``_ext/``; it does not read
     ``conf.py``'s ``sys.path`` entries. Its walk skips the docs project, dot
     directories, ``__pycache__``, ``node_modules`` and virtual environments;
     it does not consult git's ignore rules. For detection, where the two
     differ, B118 holds. ``holds`` decides detection only, so it is not
     where I8F's gate finds the local extension directories (I8F, "As
     planned for 8c"). The ``doctor`` ecosystem row was not built there; it
     is built with 8b (ruling 25).

.. dec:: An in-repo docs project beside the content: the content must not build it
   :id: DEC_ADR_018_I8C
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D13
   :affects: COMP_CORE_MANIFEST, COMP_CMD_SETUP, COMP_ADAPTERS_SPHINX

   - **No new key.** D13's ``docs.needs.home: in_repo`` is already said by
     ``records.docs`` (ADR-014 D1, ADR-020): ``store`` is the default, and an
     in-repo docs project is ``records.docs`` in the repository with
     ``docs.needs.srcdir`` naming it (``invariant-docs`` by default, ADR-020
     D8). A second key would say the same thing twice (*recommended*).
   - **The check.** In a project with the ``sphinx`` ecosystem and an in-repo
     docs project, the docs project's source directory lies outside every
     content source directory, or is matched by that content ``conf.py``'s
     literal ``exclude_patterns``. With a root ``conf.py`` every folder is
     inside, so the pattern is needed there.
   - **Load refuses what is proven.** A docs project inside a content tree
     whose literal ``exclude_patterns`` does not match it is refused at load,
     naming the line to add to the content's ``conf.py`` and
     ``records.docs: store`` as the other way out. invariant never adds the
     line itself (ruling 18). Where ``exclude_patterns`` cannot be read
     literally, load does not refuse and ``doctor``'s row fails, saying it
     could not tell (*recommended*: load refuses only what it can prove).

.. dec:: Read-only links: the content's needs.json, built by invariant and fed to the docs project
   :id: DEC_ADR_018_I8D
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D13
   :affects: COMP_DOMAINS_DOCS, COMP_CORE_RULES, COMP_CORE_MANIFEST, COMP_ADAPTERS_SPHINX

   - **The key.** ``docs.needs.external`` is a list of ``{json, url_prefix}``.
     ``json`` is a path, or the word ``content``, which means the content's
     own ``needs.json`` as invariant builds it. ``url_prefix`` is optional.
     Where the content tree loads ``sphinx_needs``, ``init`` writes one
     ``content`` entry. Plain Sphinx content gets none (ruling 23).
   - **invariant builds the content's needs.json.** ``invariant docs build``
     first runs the sphinx adapter's needs builder over the content into the
     state root (``{state}/docs/content-needs/needs.json``) whenever the
     content tree's digest differs from the one recorded with that file. It
     never writes into the content tree (*recommended*: a file the content's
     CI left behind may be stale, or may be from another branch).
   - **How it reaches the docs project.** ``docs build`` writes the resolved
     list to the state root and names it in ``INVARIANT_NEEDS_EXTERNAL``. The
     starter's ``conf.py`` reads that file into ``needs_external_needs`` when
     the variable is set. A docs project not written by the starter gets a
     ``doctor`` row naming the three lines to add. A bare ``sphinx-build``
     run by hand then reports the links as broken, which is correct: D5's
     build runs through invariant (*recommended*, over writing the list into
     ``conf.py``, which would make a configuration change a docs change).
   - **A content change can break a link.** The build record's digest covers
     the content's ``needs.json`` too, so a change that renames a content need
     that one of invariant's needs links to owes a new strict build. That
     build fails, naming the link, and ``docs.builds_strict`` blocks the
     landing.

.. dec:: The content tree is a refused home for invariant's own needs only
   :id: DEC_ADR_018_I8E
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D13
   :affects: COMP_CORE_RULES

   - **What is refused.** ``docs.design_home`` refuses a write under a
     content source directory that adds a directive of one of the docs
     project's need types (``docs.needs.types``), unless the content's own
     ``conf.py`` literally declares that directive in its ``needs_types``.
     In that case it is the content's own need, written freely.
   - **What is not.** Every other content edit is source code and is written
     freely (ruling 18). The content's own needs, of whatever type, are its
     content (*recommended*: a blanket refusal would stop the repository's
     ordinary work).

.. dec:: The designed structure: content elements by path, and a gate on tooling and schema changes
   :id: DEC_ADR_018_I8F
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D13
   :affects: COMP_CORE_RULES, COMP_CORE_NEEDS, COMP_CORE_GUIDELINES, COMP_DOMAINS_DOCS

   Ruling 22.

   - **Content elements carry paths.** A content element is an ``element``
     need in invariant's docs project with a new ``paths`` field: the
     repository paths or glob patterns it stands for. The starter declares
     the field for a documentation repository.
   - **What the gate covers.** The content's tooling: each content
     ``conf.py`` (and so the need-type schema it declares), the files of its
     ``_templates``, the local extension directories from I8B, the docs
     dependency files (``requirements*.txt``, ``pyproject.toml`` and
     ``uv.lock`` at the root or beside ``conf.py``), and the CI definitions
     (``.github/workflows/``, ``.gitlab-ci.yml``, ``Jenkinsfile``, which become
     ADR-015 D3's readers' list once they land).
   - **The rule, ``docs.content_decided``.** It is injected at landing in a
     project with the ``sphinx`` ecosystem. A change touching a covered path
     passes only if a decision the session declared (``session decisions``)
     ``affects`` a content element whose ``paths`` match that path. N/A
     where the change touches no covered path, so prose-only content work
     owes nothing (ADR-015 D2). It blocks in ``standard`` and ``strict`` and
     warns in ``loose``. It warns in every profile while the project is
     migrating (D10) and has no floor beyond that (*recommended*: it is not
     one of ruling 19's five rules).
   - **A covered path no element claims** fails the rule too, naming the
     path and asking for an element. A tooling file nobody designed is the
     gap that D13 exists to close.
   - **The toctree is judged.** A judgement guideline,
     ``docs.content-structure-designed``, joins the default ruleset of a
     project with the ``sphinx`` ecosystem: a change that adds, removes or
     moves a toctree root or a top-level section says whether the designed
     structure changed and, if so, records a decision that affects the
     toctree element.
   - **As planned for 8c (2026-12-05).** "The local extension directories
     from I8B" are I8B's definition as written: the literal ``sys.path``
     entries of each content ``conf.py``, read by the sphinx adapter's
     ``conf_facts`` (:need:`COMP_ADAPTERS_SPHINX`), and a directory named
     ``_ext`` where they cannot be read. BUG_118's fix
     (:need:`DEC_ADR_015_B118`) built neither: its ``holds`` takes ``_ext/``
     beside a root ``conf.py`` and every file of a content tree below the
     root, prose included, and decides detection only. So 8c teaches
     ``conf_facts`` the ``sys.path`` entries and does not reuse ``holds``
     (*recommended*: holding the gate to ``_ext/`` alone would narrow what
     ruling 22 covers, and ``holds`` would gate prose that ruling 22 leaves
     free).

.. dec:: The starter for a documentation repository describes the content it finds
   :id: DEC_ADR_018_I8G
   :status: accepted
   :part_of: DEC_ADR_018
   :amends: DEC_ADR_018_D11, DEC_ADR_018_D13
   :affects: COMP_CMD_SETUP, COMP_CLI_ONBOARDING, COMP_DOMAINS_DOCS

   - **Where.** ``init`` in a repository whose primary ecosystem is
     ``sphinx`` writes the starter where ADR-020 puts it: the store by
     default, ``invariant-docs/`` in the repository otherwise, refused there
     under I8C's check.
   - **What it adds.** A ``content.rst`` page in the starter's toctree, with
     one element need for each kind of tooling I8F covers that ``init``
     finds, each with its ``paths``, plus one for the toctree layout (the
     content's root ``index`` documents). These are found mechanically, so
     ``init`` writes them. What each element *means* is a design deliverable
     of the first session, as D14 leaves element needs to the design agent.
   - **The external entry** (I8D) is written when the content loads
     ``sphinx_needs``.
   - **Nothing is written into the content tree,** and ``--dry-run`` lists
     ``content.rst`` with the rest of the starter.

Increment 8's builds, each its own session:

+-----------+---------------------------------+---------------------------------------------------+
| Build     | Lands                           | Proven by (toy repositories in the suite,         |
|           |                                 | ruling 24)                                        |
+===========+=================================+===================================================+
| 8a        | BUG_118 in the bugfix lane      | The red test first (``bug-reproducer``): a root   |
|           | (I8B): the precedence in        | ``conf.py`` plus a Sphinx-only ``pyproject.toml`` |
|           | ``adapters.detect``. **Landed** | detects ``sphinx`` alone; adding ``src/pkg``      |
|           | 2026-12-04 (DEC_ADR_015_B118);  | gives ``python`` then ``sphinx``; a content       |
|           | the                             | ``docs/conf.py`` detects ``sphinx``; an           |
|           | ``doctor`` row moved to 8b.     | ``_ext/`` beside a root ``conf.py`` is not code.  |
+-----------+---------------------------------+---------------------------------------------------+
| 8b        | I8C and I8D: the in-repo home   | An in-repo docs project under a root ``conf.py``  |
|           | check at load and in            | refused at load until ``exclude_patterns`` lists  |
|           | ``doctor``,                     | it. A sphinx-needs toy content in a toy store:    |
|           | ``docs.needs.external``, the    | an element linking to a content need builds       |
|           | content's ``needs.json`` built  | strictly; renaming that content need blocks the   |
|           | into the state root, the        | landing, naming the link; a second build with no  |
|           | starter ``conf.py`` reading it, | content change does not rebuild the content's     |
|           | and the digest covering it.     | ``needs.json``. Plain Sphinx content: no entry,   |
|           | I8B's ``doctor`` ecosystem row  | green. A manifest saying ``python`` where         |
|           | (ruling 25).                    | detection says ``sphinx``: the row names both.    |
+-----------+---------------------------------+---------------------------------------------------+
| 8c        | I8E, I8F and I8G:               | A ``.. dec::`` written under the content refused; |
|           | ``design_home`` over the        | the content's own declared need written freely.   |
|           | content, the ``paths`` field,   | A ``conf.py`` change with no decision blocked,    |
|           | ``docs.content_decided`` with   | and passing once a declared decision affects the  |
|           | the extension directories it    | element; an unclaimed CI file named; a prose-only |
|           | covers (``conf_facts`` reading  | change N/A. A change under a directory the        |
|           | literal ``sys.path`` entries),  | content ``conf.py`` puts on ``sys.path`` owes a   |
|           | the judgement guideline, and    | decision, and so does one under ``_ext/`` where   |
|           | ``content.rst`` in the starter. | those entries cannot be read. ``init`` on the toy |
|           |                                 | writes ``content.rst`` that builds strictly, and  |
|           |                                 | nothing in the content tree.                      |
+-----------+---------------------------------+---------------------------------------------------+
| Owed      | The real-repository proof       | One of the four repositories on the other         |
|           | (ruling 24).                    | machine: ``init`` detecting ``sphinx``, the       |
|           |                                 | docs project in the store, ``doctor`` passing,    |
|           |                                 | one session through landing with a read-only      |
|           |                                 | link green. Recorded as residue; it does not hold |
|           |                                 | 8a to 8c.                                         |
+-----------+---------------------------------+---------------------------------------------------+

8a needs nothing from 8b or 8c, so it goes first. 8c's gate reads the
elements that 8b's content build makes linkable, so 8b comes before it.

.. mermaid::

   graph TD
       DETECT["adapters: detect drops an ecosystem that yields (8a, built)"] --> PY["adapters/python_: yields_to_held_content (8a, built)"]
       DETECT --> SPX["adapters/sphinx: holds (8a, built), content needs builder (8b), sys.path entries in conf_facts (8c)"]
       DOCS["domains/docs: content needs.json, INVARIANT_NEEDS_EXTERNAL, content.rst starter (8b, 8c)"] --> SPX
       DOCS --> NEEDS["core/needs: paths field, external needs"]
       MANIFEST["core/manifest: docs.needs.external, in-repo home check (8b)"]
       RULES["core/rules: docs.content_decided, design_home over content (8c)"] --> NEEDS
       RULES --> MANIFEST

Alternatives rejected
---------------------

+----------------------------------+----------------------------------+
| Alternative                      | Why not                          |
+==================================+==================================+
| Fixed prefixes for every         | Ruled out (11): Heap's 1,291     |
| baseline type                    | needs keep their ids under       |
|                                  | roles.                           |
+----------------------------------+----------------------------------+
| Generate ``conf.py`` from the    | The two sphinx-needs majors take |
| manifest                         | different keys (run), and        |
|                                  | ``conf.py`` holds a project's    |
|                                  | theme, extensions and its own    |
|                                  | fields. The engine checks the    |
|                                  | build output instead (D6).       |
+----------------------------------+----------------------------------+
| Derive ``docs.needs`` from a     | ``conf.py`` names no roles, its  |
| hand-built project's ``conf.py`` | status list is every type's, and |
| at adoption (BUG_128)            | a link rule fitted to the needs  |
|                                  | as they stand hides the ones it  |
|                                  | should name. The settings are    |
|                                  | named instead (B128).            |
+----------------------------------+----------------------------------+
| ``init --force`` keeps the whole | It would copy settings the user  |
| ``docs`` block of a migrating    | never meant to keep through a    |
| manifest (BUG_147)               | rewrite, against what ``--force``|
|                                  | is for. The description is what  |
|                                  | a wrong value misreads (B147).   |
+----------------------------------+----------------------------------+
| Refuse a requirements file that  | D4 accepts ranges (dang's file), |
| is not fully pinned (BUG_124)    | and a pinned file can still miss |
|                                  | a dependency, so the refusal     |
|                                  | alone proves nothing runs. Such  |
|                                  | a file is resolved instead, and  |
|                                  | every environment is checked     |
|                                  | (B124).                          |
+----------------------------------+----------------------------------+
| ``uv pip install -r`` for a      | It keeps whatever an earlier     |
| ranges file (BUG_124)            | sync left, so two environments   |
|                                  | from one file can differ. A      |
|                                  | resolved lock synced exactly     |
|                                  | does not (B124).                 |
+----------------------------------+----------------------------------+
| Parse rST for the gates          | ``needs.json`` is what           |
|                                  | sphinx-needs itself resolved, so |
|                                  | the gate cannot disagree with    |
|                                  | the build.                       |
+----------------------------------+----------------------------------+
| ADR-015 D1's ``linkcheck`` and   | A needflow directive warns under |
| ``needs`` builders as this gate  | every non-HTML builder (run,     |
|                                  | dang). The network check of      |
|                                  | linkcheck also does not belong   |
|                                  | in a per-change design gate.     |
+----------------------------------+----------------------------------+
| Rules authored as needs, with    | ADR-012 D3 makes the YAML the    |
| the ruleset generated from them  | one source that the evaluators,  |
|                                  | the baseline and the verdicts    |
|                                  | read. Rendering keeps one owner. |
+----------------------------------+----------------------------------+
| A mechanical check for design    | Prose cannot be classified       |
| prose in items or reports        | deterministically. Ruling 12     |
|                                  | asks for a judgement rule plus   |
|                                  | the link check.                  |
+----------------------------------+----------------------------------+
| Moving the strict build to a     | Ruling 3: every change that      |
| sweep above a budget             | touches the docs.                |
+----------------------------------+----------------------------------+
| A converter that invents element | What is an element is a design   |
| needs                            | judgement, so the converter      |
|                                  | leaves it to a deliverable       |
|                                  | (D14).                           |
+----------------------------------+----------------------------------+
| ``sphinx-build`` from ``PATH``   | An unpinned tool moves the       |
|                                  | warning baseline without a       |
|                                  | change in the docs, and an       |
|                                  | absent one reads as a pass       |
|                                  | (manifest.md, "Adapters").       |
+----------------------------------+----------------------------------+

Consequences
------------

- Every decision in every managed project gets a stable id, links to what
  it shapes, and a build that refuses a dangling reference.
- Every managed project needs uv and a docs environment, and every change
  that touches the docs pays one full strict HTML build (once per tree
  digest). For a docs project of Heap's size that is minutes.
  Items are needs in the docs project, so an ``invariant item`` status change
  is a docs change and owes that build too.
- Design work gains one step: decisions are needs before the session
  merges, and the design agents declare them.
- ``docs/adr/*.md`` stops being writable in an enforced project. invariant
  becomes enforced at increment 7, and this record is converted then.
- Heap goes from a build that has never failed to one that fails on 153
  warnings it already has. Its migration starts from that list.
- Until increment 7, invariant's own work is frozen (ruling 15). Increments
  1 to 7 are the only work that may start.

Open questions
--------------

None. Every input was ruled (rulings 1 to 20). The one question the design
surfaced, the level floor, was ruled as ruling 19, and the one increment 6
raised, item bodies, as ruling 20 (option (a) of the three it set out;
"As built: ruling 20"). Every other default is marked *recommended*.
Increment 8's questions were ruled on 2026-11-23 as rulings 21 to 24. Its
plan ("Planned: increment 8") was approved on 2026-12-05 (ruling 25).
