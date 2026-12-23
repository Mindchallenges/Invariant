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

Rulings (user, 2026-11-08: IDEA_045's interview)
------------------------------------------------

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
-----------------------------------------------------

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
-----------------------------------------------------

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
------------------------------------------------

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
---------------------------------------------------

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
------------------------------------------------------

.. _adr-018-ruling-25:

25. **Increment 8's plan is approved.** Its decisions I8A to I8G are
    accepted. Ruling 24 stands: toy repositories here, the real repository on
    the other machine. BUG_118's fix landed before the approval
    (:need:`DEC_ADR_015_B118`), without the ``doctor`` ecosystem row I8B
    names. That row is built with 8b. (Chosen over dropping the row, and
    over filing it as an item of its own.) Builds 8b and 8c are queued, 8c
    after 8b.

Decisions
---------

- :need:`D1 <DEC_ADR_018_D1>`: One docs project per managed project, and it is not optional
- :need:`D2 <DEC_ADR_018_D2>`: The schema: seven roles, each with types and a default prefix
- :need:`D3 <DEC_ADR_018_D3>`: Where the docs project lives
- :need:`D4 <DEC_ADR_018_D4>`: The toolchain: one pinned virtual environment per project
- :need:`D5 <DEC_ADR_018_D5>`: The strict build is a gate on every change that touches the docs
- :need:`D6 <DEC_ADR_018_D6>`: Traceability: the build output, read against the roles and the link rules
- :need:`D7 <DEC_ADR_018_D7>`: A decision record is a page of decision needs
- :need:`D8 <DEC_ADR_018_D8>`: Refused homes are refused at write
- :need:`D9 <DEC_ADR_018_D9>`: At merge, every decision a session made exists as a need
- :need:`D10 <DEC_ADR_018_D10>`: Two states per project: migrating, then enforced
- :need:`D11 <DEC_ADR_018_D11>`: The starter, init, the questionnaire and the assessment
- :need:`D12 <DEC_ADR_018_D12>`: Guideline rules are rendered as rule needs
- :need:`D13 <DEC_ADR_018_D13>`: Documentation repositories
- :need:`D14 <DEC_ADR_018_D14>`: Migration: generic commands, then one session per project
- :need:`I7 <DEC_ADR_018_I7>`: invariant's docs project: its layout, its element needs and its links
- :need:`B128 <DEC_ADR_018_B128>`: A hand-built project's vocabulary is described in docs.needs, never derived from conf.py, and each problem names the setting that settles it
- :need:`B124 <DEC_ADR_018_B124>`: docs venv syncs a pinned file as written, resolves any other first, and records nothing until the environment checks and runs sphinx-build
- :need:`B147 <DEC_ADR_018_B147>`: init --force keeps the docs project's description its manifest sets, in any state
- :need:`I8A <DEC_ADR_018_I8A>`: Increment 8's scope: D13 and BUG_118 only
- :need:`I8B <DEC_ADR_018_I8B>`: Detection: a Sphinx content tree outranks a packaging file unless the repository ships code
- :need:`I8C <DEC_ADR_018_I8C>`: An in-repo docs project beside the content: the content must not build it
- :need:`I8D <DEC_ADR_018_I8D>`: Read-only links: the content's needs.json, built by invariant and fed to the docs project
- :need:`I8E <DEC_ADR_018_I8E>`: The content tree is a refused home for invariant's own needs only
- :need:`I8F <DEC_ADR_018_I8F>`: The designed structure: content elements by path, and a gate on tooling and schema changes
- :need:`I8G <DEC_ADR_018_I8G>`: The starter for a documentation repository describes the content it finds

.. toctree::
   :maxdepth: 1

   ADR-018/context
   ADR-018/D1
   ADR-018/D13
   ADR-018/increments
   ADR-018/as-built-ruling-20-2026-11-10
   ADR-018/I8G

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
