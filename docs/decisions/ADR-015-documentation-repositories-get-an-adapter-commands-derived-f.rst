.. _adr-015:

ADR-015 — Documentation repositories get an adapter, commands derived from CI, and measured heavy suites
========================================================================================================

.. dec:: Documentation repositories get an adapter, commands derived from CI, and measured heavy suites
   :id: DEC_ADR_015
   :status: accepted
   :affects: COMP_ADAPTERS_SPHINX

   - **Status:** Accepted (2026-11-05). Seven rulings were made by the user
     on 2026-11-05 and are recorded below as decided. Each decision gives the design that
     carries out its ruling. Any choice beyond a ruling is marked
     *recommended*. No question is left open.
   - **Amended 2026-12-04 for BUG_118** by :need:`DEC_ADR_015_B118`: a
     detected Sphinx tree outranks a Python packaging file when the
     repository holds no Python source outside the Sphinx tree, and Python
     is then not detected at all.
   - **Date:** 2026-11-05
   - **Supersedes:** nothing. Generalises ADR-010, whose sweep cadence becomes
     something a measurement can trigger as well as a declaration. Adds an
     adapter beside ADR-013's, and a shipped lane. Amends
     ``docs/architecture/manifest.md`` ("Adapters", "A sweep cadence", "Full
     schema") and ``docs/architecture/cli.md`` (``doctor``, a ``commands`` command
     group). It is the gates half of IDEA_040, filed as IDEA_041. Where the records live is
     covered by :need:`ADR-014 <DEC_ADR_014>`.

Context
-------

The four repositories IDEA_040 is for are Sphinx projects, some of them using
sphinx-needs. They have no unit tests and no code to measure. Their CI already
knows how to build them. Today invariant has no adapter for them. ``doctor``
fails on unset ``commands.build`` and ``commands.test``. The ``tdd`` lane asks for a
red test and for coverage, and the ``docs`` lane runs no build at all. Some
documentation suites (a full link check above all) are slow and depend on the
network, which is the shape of problem ADR-010 solved for one consuming
project by hand.

Rulings (user, 2026-11-05)
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-015-ruling-1:

1. **An adapter.** Add a docs/Sphinx ecosystem adapter. Build is a strict
   ``sphinx-build``. Test is a link check plus sphinx-needs validation. Coverage
   is not applicable, and the adapter says so explicitly instead of quietly
   skipping it.

.. _adr-015-ruling-2:

2. **CI derivation.** At setup, invariant reads the repo's CI definition
   (GitHub Actions, GitLab CI, Jenkinsfile and so on) and proposes build and
   test commands. The user accepts them into config. Gates run only accepted
   commands, so a CI edit never silently changes a gate.

.. _adr-015-ruling-3:

3. **CI update.** An update command reruns the derivation when the pipeline,
   its setup or its scripts change, and again proposes changes for the user
   to accept. The engine detects when those inputs have drifted from what was
   last derived, and says so.

.. _adr-015-ruling-4:

4. **Heavy tests.** Record how long the full run takes. Above a configurable
   budget, the session gate runs only the tests related to the change, and
   the full suite moves to the scheduled sweep (ADR-010, generalised). The
   derivation judges how heavy the suite is and whether a full run is needed.

.. _adr-015-ruling-5:

5. **The lane ships, and doctor follows it (the draft's Q1 and Q3, same
   day).** The ``docs-project`` lane ships with invariant. Doctor's command
   checks follow each project's lane, in this repository too.

.. _adr-015-ruling-6:

6. **No separate strict build at landing in v1 (the draft's Q2, same day).**
   The ``docs-project`` landing does not also run ``commands.build``. The test's
   own strict reading is enough.

.. _adr-015-ruling-7:

7. **The heavy-suite defaults (the draft's Q4, same day).** The measure is
   the median of the last five full runs, and the return margin is 80% of the
   budget. Both are settings.

What was run to write this
~~~~~~~~~~~~~~~~~~~~~~~~~~

Labels as in ADR-014: **run** on 2026-11-05 in throwaway repositories,
**read** at a3171c7, **reasoned** otherwise.

- ``sphinx-build -q -W -b dummy`` (Sphinx through ``uvx``) was used as
  ``commands.test`` under the ``generic`` adapter. A reference to a missing
  document failed the run (exit 1), and the fix passed it. ``test.all_pass``
  then reported "suite is green and the pass is trustworthy". The run record
  read "? test(s) executed, failure count unknown, counts scraped from
  console output", because ``generic`` parses nothing.
- In ``tdd``, an ``.rst``-only change got "no coverage was recorded" from
  ``coverage.meets_floor``. That is a warning under ``standard`` and a block under
  ``strict``. ``pipeline coverage`` refused, with no command configured.
- A project-local lane through ``methodology.extra_machines`` with
  ``test.all_pass`` and ``privacy.clean`` at landing worked from start to
  ``committed``.
- ``doctor`` fails on unset ``commands.build`` in this repository too, and no
  gate or domain runs ``commands.build`` (read).
- Run records carry ``command``, ``phase``, ``scope``, ``selectors``, the counts and
  the hazards. They carry no duration (read, ``domains/pipeline``).
- sphinx-needs, link checking against a real network, and every CI reader
  are **not** run. Their parts below are reasoned.

Decisions
---------

- :need:`D1 <DEC_ADR_015_D1>`: The sphinx adapter
- :need:`D2 <DEC_ADR_015_D2>`: A docs-project lane, and doctor asks the lane what it needs
- :need:`D3 <DEC_ADR_015_D3>`: Commands are derived from CI as a proposal, accepted into config, and pinned
- :need:`D4 <DEC_ADR_015_D4>`: Drift is detected and named; the update is another proposal
- :need:`D5 <DEC_ADR_015_D5>`: The full run is measured, and a budget moves it to the sweep
- :need:`I2 <DEC_ADR_015_I2>`: ADR-015 increment 2 as built: the docs-project lane, and the command rows doctor reads off every selectable lane
- :need:`B118 <DEC_ADR_015_B118>`: BUG_118: an ecosystem detected only by a packaging file yields to another ecosystem's content tree that holds every one of its source files

.. toctree::
   :maxdepth: 1

   ADR-015/D1

Increments
----------

These follow ADR-014's increment 2, because the first real repository needs
both halves.

+-----------+----------------------------------+----------------------------+
| Increment | Lands                            | Proven by                  |
+===========+==================================+============================+
| 1         | Accepted with ADR-014.           | Docs only.                 |
|           | **Built.**                       |                            |
+-----------+----------------------------------+----------------------------+
| 2         | D1 and D2: the ``sphinx``        | One of the four            |
|           | adapter, its hazards and N/A     | repositories: a broken     |
|           | coverage, the shipped            | reference fails the test,  |
|           | ``docs-project`` lane, doctor    | a fix passes,              |
|           | rows per lane for every project. | ``coverage.meets_floor``   |
|           |                                  | says N/A naming the        |
|           |                                  | adapter, and the landing   |
|           |                                  | runs green with no build   |
|           |                                  | step. This repository's    |
|           |                                  | ``doctor`` passing its     |
|           |                                  | command rows with          |
|           |                                  | ``commands.build`` unset,  |
|           |                                  | each row naming the lane   |
|           |                                  | and gate that require it.  |
|           | **Built.**                       |                            |
+-----------+----------------------------------+----------------------------+
| 3         | D3 and D4: ``core/ci`` readers,  | Derivation from each of    |
|           | ``commands derive``, acceptance  | the four repositories'     |
|           | and the pin,                     | real CI, accepted. A       |
|           | ``commands.derivation_current``, | workflow edit reported as  |
|           | ``--update``.                    | drift and not run by any   |
|           |                                  | gate until accepted.       |
+-----------+----------------------------------+----------------------------+
| 4         | D5: duration on run records and  | A suite above budget: a    |
|           | sweeps, the measured trigger     | scoped change gated on its |
|           | with ``measure_runs`` and        | related documents, a       |
|           | ``return_margin``,               | ``conf.py`` change owing a |
|           | ``related_selectors``,           | full run, and the sweep    |
|           | ``global_inputs``,               | taking the rest. A median  |
|           | ``--measure``.                   | falling between 80% and    |
|           |                                  | 100% of the budget keeping |
|           |                                  | the schedule, and one      |
|           |                                  | below 80% returning to     |
|           |                                  | per-change. Both defaults  |
|           |                                  | changed in config and      |
|           |                                  | honoured.                  |
+-----------+----------------------------------+----------------------------+

.. mermaid::

   graph TD
       CLI[cli] --> CI["core/ci: CI readers (NEW, inc. 3)"]
       CLI --> PIPELINE[domains/pipeline]
       PIPELINE --> ADAPTERS["adapters: + sphinx (NEW, inc. 2)"]
       RULES[core/rules] --> ADAPTERS
       RULES --> CI
       RULES --> CSWEEP["core/sweep: duration, measured trigger (inc. 4)"]
       SWEEPD[domains/sweep] --> CSWEEP
       CI --> PRIVACY[core/privacy]

Alternatives rejected
---------------------

+----------------------------------+----------------------------------+
| Alternative                      | Why not                          |
+==================================+==================================+
| Run the CI file itself at gate   | A CI edit would silently change  |
| time                             | a gate (ruling 2), and CI steps  |
|                                  | assume CI's environment and      |
|                                  | secrets.                         |
+----------------------------------+----------------------------------+
| Evaluate Groovy or follow        | It means executing or guessing   |
| ``uses:`` actions                | foreign code. Listed for the     |
|                                  | operator instead.                |
+----------------------------------+----------------------------------+
| Skip coverage silently for docs  | Ruled out (1).                   |
+----------------------------------+----------------------------------+
| Keep ``generic`` with manifest   | It works (run), but it reads no  |
| commands                         | counts, warns of no hazards, and |
|                                  | cannot pick related tests.       |
+----------------------------------+----------------------------------+
| A pure duration threshold with   | It flaps around the budget.      |
| no margin                        |                                  |
+----------------------------------+----------------------------------+
| Leave the ``docs-project`` lane  | Ruled out (5): four repositories |
| project-local                    | would carry four drifting        |
|                                  | copies.                          |
+----------------------------------+----------------------------------+
| Run the strict build at the docs | Ruled out (6): the test's strict |
| landing in v1                    | reading is enough.               |
+----------------------------------+----------------------------------+
| Doctor's fixed command rows,     | Ruled out (5): it fails a        |
| whatever the lane                | project on a command no gate of  |
|                                  | its lanes runs.                  |
+----------------------------------+----------------------------------+
| Let the agent pick the scoped    | Ruling 4 asks for the related    |
| selectors, as in ADR-010         | tests. The adapter can name      |
|                                  | them, and a gate can check them. |
+----------------------------------+----------------------------------+

Consequences
------------

- A Sphinx repository can run invariant's full lane with no test or coverage
  tooling of its own, and every gate it skips says why.
- Commands stop being something an operator has to know. They are proposed
  from the CI the repository already trusts, and pinned, so they cannot drift
  silently.
- ADR-010's cadence becomes available to a project that never configured it,
  but only once a measurement shows the suite is heavy, and every verdict
  says which side of the budget the project is on.

Open questions
--------------

None. The draft's four questions were ruled on 2026-11-05 (rulings 5 to 7),
and no ruling raised a new one.
