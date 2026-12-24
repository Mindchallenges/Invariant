.. _adr-048:

ADR-048 — A project declares named parts, each with its own checks, and which part depends on which
===================================================================================================

.. dec:: A project declares named parts, each with its own checks, and which part depends on which
   :id: DEC_ADR_048
   :status: proposed
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_ADAPTERS_BASE, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP

   - **Status:** Proposed (2026-12-25). The two rulings are the user's. There is no
     design yet: a later session writes it here, with the user.
   - **Backlog:** :need:`IDEA_105 <IDEA_105>`.
   - **Proposed to amend:** :need:`DEC_ADR_013`, which lists each ecosystem once and gives
     the first one the flat commands. It is also proposed to touch
     :need:`DEC_ADR_041` (the build and lint gates are held per ecosystem) and
     :need:`DEC_ADR_045_D15` (the whole suite is run and recorded per ecosystem). All
     three stand as they are until a design here is accepted.
   - **Related:** :need:`DEC_ADR_049`, the Rust adapter.

Context
-------

A project lists each ecosystem once, and a file or a test selector is given to an
ecosystem by its type and test-file convention. Two parts in the same language
therefore cannot each have their own commands. A change is judged only by the ecosystem
that owns the touched file, so a changed library does not check the app that uses it.

Rulings
-------

Both are the user's, of 2026-12-25, each picked from written choices. No reasons were
given.

.. _adr-048-ruling-1:

**Ruling 1 — named parts.** Parts are named, each with its own folder, language and
checks. The same language may appear twice, for example a trial app beside the real app,
both with checks at the same time. Not chosen: a folder per language with each language
listed once, which was recommended, and file type alone.

.. _adr-048-ruling-2:

**Ruling 2 — a part may depend on another.** A project can declare that one part depends
on another. A change to the depended-on part then also needs the dependent part's build
and tests. A change to the dependent part alone does not run the depended-on part's
tests. Not chosen: no declared dependency, and always checking every part.

Decisions
---------

Each states its ruling and adds nothing to it.

.. dec:: A project declares named parts, each with its own folder, language and checks
   :id: DEC_ADR_048_D1
   :status: proposed
   :part_of: DEC_ADR_048
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_ADAPTERS_BASE, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP

   :ref:`Ruling 1 <adr-048-ruling-1>`. Two parts may have the same language, and both
   have checks at the same time.

.. dec:: A change to a part also needs the build and tests of the parts declared to depend on it
   :id: DEC_ADR_048_D2
   :status: proposed
   :part_of: DEC_ADR_048
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_DOMAINS_PIPELINE

   :ref:`Ruling 2 <adr-048-ruling-2>`. It does not hold the other way: a change to the
   dependent part alone does not run the depended-on part's tests.

Assumptions, not ruled
----------------------

The user has seen these in short and has not ruled on them. The design confirms or
changes them.

- One coverage floor, the project's, is shared by the parts.
- Missing tools are the project's to install.

Open questions
--------------

Left to the design.

- How existing manifests with a single ecosystem list keep working.
- What becomes of the primary ecosystem and the flat commands of :need:`DEC_ADR_013`.
- Whose a file is when it lies in no part's folder, or in a folder nested inside another
  part's folder.
- Whether a dependency carries through a chain of parts.
- What a dependency asks of lint, the coverage floor and the sweep's targets, beyond
  build and tests.
