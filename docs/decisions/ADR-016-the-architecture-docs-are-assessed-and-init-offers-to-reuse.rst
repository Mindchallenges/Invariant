.. _adr-016:

ADR-016 — The architecture docs are assessed, and init offers to reuse, relocate or write them
==============================================================================================

.. dec:: The architecture docs are assessed, and init offers to reuse, relocate or write them
   :id: DEC_ADR_016
   :status: accepted
   :affects: COMP_DOMAINS_DOCS, COMP_CLI_ONBOARDING

   - **Status:** Accepted (2026-11-07). Eleven rulings were made by the user on 2026-11-06 and
     2026-11-07 (IDEA_043, "Design rulings") and are recorded below as decided.
     Each decision gives the design that carries out its ruling. Any choice
     beyond a ruling is marked *recommended*. No question is open.
   - **Date:** 2026-11-07
   - **Supersedes:** nothing. Amends ``docs/architecture/cli.md``
     (``init``, ``doctor``, a new ``docs`` command group),
     ``docs/architecture/manifest.md`` ("Full schema", "Records and their
     locations", "Resolution order") and ``docs/architecture/state_model.md``
     (the docs gates, a new rule). Builds on
     :need:`ADR-014 <DEC_ADR_014>`
     (``records.docs``, the three config levels of D3, the docs lock of D5) and
     :need:`ADR-015 <DEC_ADR_015>`
     (the ``sphinx`` adapter of D1).

Context
-------

``init`` writes a starter ``overview.md`` only where ``paths.docs`` is absent. An
existing directory, even one holding unrelated content, is left alone and
nothing is said (cli.md, ``init``). Nothing tells an adopter whether the docs
there are enough for ``docs.read_architecture`` and the design agents. Nothing
offers another location, a store, existing documentation to adopt, or to
write what is missing. IDEA_043 records the report and the interview.

Scope is invariant's architecture docs, the ones ``paths.docs`` names. A
project's own documentation is in scope only when the user points invariant
at it to adopt (D7).

Rulings (user, 2026-11-06 and 2026-11-07)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

From the interview of 2026-11-06:

.. _adr-016-ruling-a:

- A. Only invariant's architecture docs at ``paths.docs`` are assessed.

.. _adr-016-ruling-b:

- B. The assessment is deterministic: no model judgement, the same verdict
  on every run over the same tree.

.. _adr-016-ruling-c:

- C. It runs at ``init``, as a ``doctor`` row and as its own command.

.. _adr-016-ruling-d:

- D. Offers are made, never forced. ``init`` never moves or writes docs on its
  own.

.. _adr-016-ruling-e:

- E. An existing ``paths.docs`` gets a reuse-or-relocate offer, including an
  ADR-014 store.

.. _adr-016-ruling-f:

- F. Existing documentation can be adopted in place or by copy, chosen by
  configuration.

.. _adr-016-ruling-g:

- G. Docs that are created go wherever ``paths.docs`` / ``records.docs``
  resolves. No separate setting.

.. _adr-016-ruling-h:

- H. A non-interactive ``init`` (``--dry-run``, ``--json``, no terminal) does
  exactly what it does today and reports the assessment. Every offer is
  skipped.

Design rulings of 2026-11-07:

.. _adr-016-ruling-1:

1. **Incremental path.** A session touching a source area with no
   architecture doc owes that area's doc through a new rule. It warns under
   ``standard``; config or the ``strict`` profile can raise it to block. A
   session is never unmergeable by default.

.. _adr-016-ruling-2:

2. **Comprehensive, deterministically.** Three checks: required sections,
   every source area named, links resolve. Each check, the section list and
   how areas are derived (the adapter's source roots, globs, or a declared
   list) are settings. The defaults are the starter ``overview.md``'s shape.

.. _adr-016-ruling-3:

3. **Copy drift.** At copy time the original's hashes are recorded. ``doctor``
   and ``docs assess`` report originals changed since then, naming the files.
   No re-sync unless the user re-runs the adoption.

.. _adr-016-ruling-4:

4. **All at once.** ``init`` records a deliverable plan with one line per
   undocumented area. Each area is written and reviewed through the ``docs``
   lane, so the cost stays visible and the work is resumable.

.. _adr-016-ruling-5:

5. **Formats.** Section and link reading go through a per-format reader:
   markdown now, rST (Sphinx) alongside ADR-015's ``sphinx`` adapter. Any other
   format is refused for in-place mode with a reason; copy mode still works.

.. _adr-016-ruling-6:

6. **Config levels.** Every new key resolves at the user, store and repo
   levels, with provenance (ADR-014 D3).

.. _adr-016-ruling-7:

7. **Increments.** (1) assessment, ``docs assess``, doctor row, read-only;
   (2) ``init``'s reuse-or-relocate and onboarding offers, repo and store
   locations; (3) the incremental rule; (4) in-place and copy adoption, with
   drift reporting.

.. _adr-016-ruling-8:

8. **Next step.** Draft this record.

.. _adr-016-ruling-9:

9. **When the all-at-once plan starts (Q1, 2026-11-07).** When the base
   already carries the manifest (a store project, or a re-run), init starts a
   parked ``docs``-lane session and records the plan. Otherwise it records
   nothing and prints "commit init's files, then run ``invariant docs assess --plan``". In the in-repo case this defers ruling 4's plan until init's
   files are committed. init still never commits.

.. _adr-016-ruling-10:

10. **A copy in a format with no reader (Q2, 2026-11-07).** It is allowed.
    Its ``sections`` and ``links`` checks report "not assessable", and ``docs adopt`` says so at copy time.

.. _adr-016-ruling-11:

11. **Levels against ADR-014 D3 (Q3, 2026-11-07).** Every new key is accepted
    wherever D3 accepts a key: user ``defaults:``, the store, and an in-repo
    project's manifest. The pointer keeps refusing them, and
    ``docs.adopt.source`` is refused at the user level.

Decisions
---------

- :need:`D1 <DEC_ADR_016_D1>`: One assessment, three configurable checks, gaps by kind
- :need:`D2 <DEC_ADR_016_D2>`: How source areas are derived
- :need:`D3 <DEC_ADR_016_D3>`: invariant docs assess and the doctor row
- :need:`D4 <DEC_ADR_016_D4>`: init offers: reuse or relocate, then onboarding
- :need:`D5 <DEC_ADR_016_D5>`: All at once is a deliverable plan in the docs lane
- :need:`D6 <DEC_ADR_016_D6>`: The incremental rule
- :need:`D7 <DEC_ADR_016_D7>`: Adoption: in place or by copy
- :need:`D8 <DEC_ADR_016_D8>`: Copy drift: hashes at copy time, reported, never re-synced
- :need:`D9 <DEC_ADR_016_D9>`: Keys, defaults and levels

.. toctree::
   :maxdepth: 1

   ADR-016/D1

Increments
----------

Each increment leaves a project that sets none of these keys exactly as
today, apart from the new informational doctor row, and proves it with the
existing suite.

+-----------+----------------------------+----------------------------+
| Increment | Lands                      | Proven by                  |
+===========+============================+============================+
| Record    | This ADR, accepted.        | Docs only.                 |
|           | Increments 1 to 4 are      |                            |
|           | ruling 7's.                |                            |
|           | **Built.**                 |                            |
+-----------+----------------------------+----------------------------+
| 1         | D1 to D3, D9's ``assess``  | On this repository and on  |
|           | keys: ``domains/docs``,    | a toy tree documenting     |
|           | the markdown reader,       | half its areas:            |
|           | ``source_areas``,          | ``docs assess`` and the    |
|           | ``docs assess``, the       | doctor row giving the same |
|           | ``docs.assessment`` rule   | gap list on two runs over  |
|           | and doctor row. Read-only. | an unchanged tree, and the |
|           |                            | list losing an area when   |
|           |                            | its doc is added. Each     |
|           |                            | check turned off, and each |
|           |                            | area source, honoured.     |
|           |                            | ``doctor``'s exit status   |
|           |                            | unchanged by gaps at       |
|           |                            | ``warn``.                  |
|           | **Built.**                 |                            |
+-----------+----------------------------+----------------------------+
| 2         | D4, D5: init's             | ``init`` over an existing, |
|           | reuse-or-relocate and      | unrelated ``paths.docs``:  |
|           | onboarding offers, repo    | choosing a store leaves    |
|           | and store locations        | ``records.docs: store``    |
|           | (ADR-014 ``store init`` /  | and the directory byte for |
|           | ``link``),                 | byte unchanged. Over no    |
|           | ``docs assess --plan``,    | docs and over half-covered |
|           | ``docs.onboarding``.       | docs: the gaps by area,    |
|           |                            | the three offers, and      |
|           |                            | nothing written on         |
|           |                            | not-now. All at once: a    |
|           |                            | plan with one line per     |
|           |                            | area, each landed through  |
|           |                            | the ``docs`` lane, resumed |
|           |                            | after a stop. The same     |
|           |                            | trees under ``--dry-run``, |
|           |                            | ``--json`` and no          |
|           |                            | terminal: today's files,   |
|           |                            | no prompt.                 |
|           | **Built.**                 |                            |
+-----------+----------------------------+----------------------------+
| 3         | D6:                        | With incremental chosen, a |
|           | ``docs.area_documented``,  | session touching an        |
|           | its profile levels.        | unnamed area warned at the |
|           |                            | landing under ``standard`` |
|           |                            | and blocked under          |
|           |                            | ``strict``; a second       |
|           |                            | session on the now-named   |
|           |                            | area not asked. A          |
|           |                            | docs-lane session N/A.     |
|           | **Built.**                 |                            |
+-----------+----------------------------+----------------------------+
| 4         | D7, D8, D9's ``adopt``     | Copy mode: the original    |
|           | keys: ``docs adopt``, the  | untouched, and the gate    |
|           | receipt, the drift row;    | reading the copy; editing  |
|           | the rST reader where       | the original named by      |
|           | ADR-015 increment 2 has    | ``doctor`` and             |
|           | landed.                    | ``docs assess``, the copy  |
|           |                            | unchanged. In place: the   |
|           |                            | gate reading and an agent  |
|           |                            | updating the original. A   |
|           |                            | Sphinx tree adopted in     |
|           |                            | place and assessed through |
|           |                            | the rST reader; an         |
|           |                            | unreadable format refused  |
|           |                            | in place and accepted by   |
|           |                            | copy.                      |
|           | **Built.**                 |                            |
+-----------+----------------------------+----------------------------+

.. mermaid::

   graph TD
       CLI["cli: init offers, docs assess / adopt, doctor rows"] --> DOCS["domains/docs: assess, plan, adopt, drift (NEW)"]
       DOCS --> FMT["core/docformat: markdown, rst readers (NEW)"]
       DOCS --> ADAPTERS["adapters: + source_areas hook"]
       DOCS --> MANIFEST["core/manifest: docs.assess, onboarding, adopt; levels"]
       RULES["core/rules: docs.assessment, docs.area_documented (NEW)"] --> DOCS
       RULES --> MANIFEST
       CLI --> STORE["core/store: store init / link (ADR-014)"]
       CLI --> SESSION["domains/session: plan, docs lane (ADR-004)"]
       DOCS --> RECEIPT[(".invariant-adoption.yaml (copy mode)")]

Alternatives rejected
---------------------

+----------------------------------+----------------------------------+
| Alternative                      | Why not                          |
+==================================+==================================+
| A model judging whether the docs | Ruled out (B, 2): the verdict    |
| are comprehensive                | must be the same on every run    |
|                                  | and for every model.             |
+----------------------------------+----------------------------------+
| One pass/fail verdict            | Ruling A: a list of gaps is what |
|                                  | tells an adopter what to write.  |
+----------------------------------+----------------------------------+
| Init writing missing docs, or    | Ruling D: offers only.           |
| moving the existing directory    |                                  |
+----------------------------------+----------------------------------+
| A recorded gap list for the      | It goes stale the moment a doc   |
| incremental path                 | is written outside a session;    |
|                                  | the live assessment answers the  |
|                                  | same question deterministically  |
|                                  | (D6).                            |
+----------------------------------+----------------------------------+
| Blocking the incremental rule by | Ruling 1: no session unmergeable |
| default                          | by default.                      |
+----------------------------------+----------------------------------+
| Re-syncing a copy from its       | Ruling 3: drift is reported, the |
| original                         | user re-runs adoption.           |
+----------------------------------+----------------------------------+
| Checking link anchors            | Renderer-dependent slugs would   |
|                                  | make the verdict depend on the   |
|                                  | renderer (D1).                   |
+----------------------------------+----------------------------------+

Consequences
------------

- A fresh adopter sees, at ``init`` and in ``doctor``, what the docs-first gate
  will want, by area, and chooses whether and when to pay for it.
- A project that sets nothing gains one warn-level doctor row and nothing
  else.
- Incremental onboarding adds one landing obligation per touched,
  undocumented area, at warn unless the project or ``strict`` raises it.
- Copy mode forks documentation knowingly: drift is named, never merged.
- Every adapter gains a ``source_areas`` hook, with a base default.

Open questions
--------------

None. Q1 to Q3 of the draft were ruled on 2026-11-07 (rulings 9 to 11).
