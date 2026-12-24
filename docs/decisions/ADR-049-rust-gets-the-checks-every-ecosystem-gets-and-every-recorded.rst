.. _adr-049:

ADR-049 — Rust gets the checks every ecosystem gets, and every recorded Rust run says where it ran
==========================================================================================================

.. dec:: Rust gets the checks every ecosystem gets, and every recorded Rust run says where it ran
   :id: DEC_ADR_049
   :status: proposed
   :affects: COMP_ADAPTERS_BASE, COMP_CORE_RULES, COMP_CORE_BUILDS, COMP_CORE_LINTS, COMP_CORE_GUIDELINES, COMP_DOMAINS_PIPELINE, COMP_CORE_SWEEP, COMP_DOMAINS_SWEEP

   - **Status:** Proposed (2026-12-25). The two rulings are the user's. There is no
     design yet: a later session writes it here, with the user.
   - **Backlog:** :need:`IDEA_106 <IDEA_106>`.
   - **Proposed to touch:** :need:`DEC_ADR_041`, whose
     :ref:`ruling 3 <adr-041-ruling-3>` already takes the run on the development machine
     as the proof for Dart and Flutter, and :need:`DEC_ADR_045_D15`, which gives
     TypeScript every gate Python has. Both stand as they are until a design here is accepted.
   - **Related:** :need:`DEC_ADR_048` (named parts), :need:`DEC_ADR_013`,
     :need:`DEC_ADR_019`.

Context
-------

invariant has adapters for other ecosystems and none for Rust, so a Rust library cannot
be gated. Its tests run on the development machine, with no simulator.

Rulings
-------

Both are the user's, of 2026-12-25, each picked from written choices. No reasons were
given.

.. _adr-049-ruling-1:

**Ruling 1 — every check.** A Rust library gets every check the other languages get:
build, tests, the coverage floor, a clean linter, the hazards (a run with no tests, a
newly added skip marker, a newly silenced warning), and guideline pattern rules on Rust
files. The user was told it can be built in steps, build and tests first. Not chosen:
fewer checks for Rust.

.. _adr-049-ruling-2:

**Ruling 2 — where a run ran.** A Rust test run on the development machine is the normal
test and coverage proof for a change, and every recorded run says where it ran (host,
simulator, device). A host pass is never read as proof for a phone. Simulator and device
checks run on the sweep, as already ruled for Flutter. The question was asked about Rust
runs. Not chosen: a simulator or device run required on every Rust change.

Decisions
---------

Each states its ruling and adds nothing to it.

.. dec:: A Rust library gets every check the other languages get
   :id: DEC_ADR_049_D1
   :status: proposed
   :part_of: DEC_ADR_049
   :affects: COMP_ADAPTERS_BASE, COMP_CORE_RULES, COMP_CORE_BUILDS, COMP_CORE_LINTS, COMP_CORE_GUIDELINES, COMP_DOMAINS_PIPELINE

   :ref:`Ruling 1 <adr-049-ruling-1>`.

.. dec:: A host run is the normal proof for a Rust change, and every recorded Rust run says where it ran
   :id: DEC_ADR_049_D2
   :status: proposed
   :part_of: DEC_ADR_049
   :affects: COMP_CORE_RULES, COMP_CORE_SWEEP, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP

   :ref:`Ruling 2 <adr-049-ruling-2>`.

Assumptions, not ruled
----------------------

The user has seen these in short and has not ruled on them. The design confirms or
changes them.

- The coverage floor is the project's own, shared with its other parts.
- Missing tools are the project's to install, and invariant says which are missing.

Open questions
--------------

Left to the design.

- How a test written inside a source file is recognised, named and re-run alone, since
  neither its file nor its name is a test path.
- How test code inside a source file counts towards the coverage floor.
- Where the crate sits below the project root, how the commands reach it.
- The order of the steps, build and tests first.
- Whether the runs of every other ecosystem say where they ran too, or Rust's alone.
