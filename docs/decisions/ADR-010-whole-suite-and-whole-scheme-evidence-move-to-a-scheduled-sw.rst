.. _adr-010:

ADR-010 — Whole-suite and whole-scheme evidence move to a scheduled sweep
=========================================================================

.. dec:: Whole-suite and whole-scheme evidence move to a scheduled sweep
   :id: DEC_ADR_010
   :status: accepted
   :affects: COMP_DOMAINS_SWEEP, COMP_CORE_SWEEP

   - **Status:** Accepted; all v1 increments delivered. The user ruled on all
     eleven decisions on 2026-10-26 ("Rulings" below), overriding two
     recommendations: sweep records are a committed store (D9), and the pre-merge
     full-run allowlist ships in v1 (D8). IDEA_032 built it in the increments
     below. Increment 2 delivered D1, D2, D3 (all but item 5), D5, D8 and the
     run-seam extraction. Increment 3 delivered D4, D7 and D9 (``core/sweep``,
     ``domains/sweep``, ``invariant sweep run|status|show``, ``paths.sweeps``,
     ``failing_test_ids``). Increment 4 delivered D6 (``sweep.fresh``, injected
     beside each scheduled gate, in ``invariant check`` and as a ``doctor`` row),
     D3 item 5, the last sweep's figure and commit in the advisory verdict, and
     the design and review agents' ``--selector`` guidance. The fast follow, out of
     v1 by the user's ruling, is automatic bisect of a new red to its commit;
     until it lands every filed item carries its commit range.
   - **Date:** 2026-10-26
   - **Supersedes:** nothing. Generalises the per-file advisory/held split
     IDEA_028 introduced for ``methodology.gates.coverage_advisory_paths``, adds a
     state domain beside ``stats`` and ``memorystore``, a declared committed store,
     and two rules. Settles IDEA_032's open questions.

Context
-------

A consuming project ruled on 2026-10-26 that a change never runs the whole
test suite or whole-scheme coverage, in any case. The full suite plus coverage
runs once a week, and every new red or floor drop becomes a follow-up work
item (IDEA_032).

The engine cannot express that today, for three reasons:

1. **Per-change coverage evidence is always whole-scheme.** ``pipeline coverage`` takes no selector; it runs ``commands.coverage`` as configured. A
   project whose floor is ``block`` with ``coverage_scope: touched`` therefore pays
   a whole-scheme run on every change that touches shared code, 45 minutes or
   more in that project.
2. **A scoped figure is a lower bound, not a measurement.** In the same project
   one file measured 65% on a scoped run against 97% whole-scheme. Holding a
   scoped figure to the floor would block on a number known to read low, which
   is the unsatisfiable-gate family this library keeps closing (BUG_026,
   BUG_036, BUG_039, BUG_085).
3. **The relief that exists is narrower.** ``coverage_advisory_paths``
   (IDEA_028) makes the floor advisory under declared subtrees for a phase. It
   cannot say "advisory everywhere, because a scheduled run holds the floor",
   and nothing records whether that scheduled run happened.

The standing goal applies throughout: invariant is model-agnostic and
host-neutral. Every decision below is a gate judging recorded evidence, or a
CLI command any host (or a person, or a scheduler) can run. No decision reads
which model or host produced the evidence.

Rulings (2026-10-26)
--------------------

+----+--------------------------------+--------------------------------------+
| #  | Question                       | Ruling                               |
+====+================================+======================================+
| 1  | Names                          | As proposed: ``sweep.no_full_run``,  |
|    |                                | ``sweep.fresh``,                     |
|    |                                | ``invariant sweep run|status|show``, |
|    |                                | ``methodology.gates.schedule`` with  |
|    |                                | ``cadence_days``, ``grace_days``,    |
|    |                                | ``gates``, and                       |
|    |                                | ``commands.coverage_one``.           |
+----+--------------------------------+--------------------------------------+
| 2  | Full-run detection level       | ``warn`` in ``standard`` and         |
|    |                                | ``loose``, ``block`` in ``strict``.  |
|    |                                | The hook surface fires only on the   |
|    |                                | adapter's definite ``"full"``; any   |
|    |                                | doubt gives no verdict.              |
+----+--------------------------------+--------------------------------------+
| 3  | Scheduled ``test.all_pass``    | Still fails on a red scoped run.     |
+----+--------------------------------+--------------------------------------+
| 4  | ``coverage_advisory_paths``    | Kept, as the sweep-less phase-scoped |
|    |                                | form; both go through one split;     |
|    |                                | refused at load together with a      |
|    |                                | scheduled floor.                     |
+----+--------------------------------+--------------------------------------+
| 5  | Grace                          | 3 days by default, configurable      |
|    |                                | through ``grace_days``.              |
+----+--------------------------------+--------------------------------------+
| 6  | Where sweep records live       | A **committed** store, overriding    |
|    |                                | the state-root recommendation.       |
|    |                                | Designed in D9.                      |
+----+--------------------------------+--------------------------------------+
| 7  | First sweep on a branch        | Baseline only; files nothing.        |
+----+--------------------------------+--------------------------------------+
| 8  | Flaky                          | One isolated re-run per new red;     |
|    |                                | green alone is filed once as         |
|    |                                | ``flaky:<id>``, deduplicated; at     |
|    |                                | most 20 re-runs, beyond that one     |
|    |                                | ``suite:red`` item.                  |
+----+--------------------------------+--------------------------------------+
| 9  | Pre-merge full-run allowlist   | Ships in v1, empty by default,       |
|    | ``schedule.held_paths``        | overriding the defer recommendation. |
|    |                                | Folded into validation, detection    |
|    |                                | and the split (D8).                  |
+----+--------------------------------+--------------------------------------+
| 10 | Where ``sweep.fresh`` is       | Beside each scheduled gate, in       |
|    | evaluated                      | ``invariant check``, and as an       |
|    |                                | informational ``doctor`` row; its    |
|    |                                | level is capped at ``warn`` by       |
|    |                                | validation.                          |
+----+--------------------------------+--------------------------------------+
| 11 | Where ``sweep run`` may run    | Refused outside the main checkout,   |
|    |                                | on a detached HEAD, or with a dirty  |
|    |                                | tree. The sweep's own record commit  |
|    |                                | happens after the run and never      |
|    |                                | counts as dirtying (D9).             |
+----+--------------------------------+--------------------------------------+

Decisions
---------

- :need:`D1 <DEC_ADR_010_D1>`: A cadence moves named gates off the per-change path
- :need:`D2 <DEC_ADR_010_D2>`: One split, generalised; coverage_advisory_paths is kept and refused alongside a cadence
- :need:`D3 <DEC_ADR_010_D3>`: Load-time validation refuses a cadence that still demands whole-run evidence per change
- :need:`D4 <DEC_ADR_010_D4>`: The sweep: invariant sweep run
- :need:`D5 <DEC_ADR_010_D5>`: Full-run detection: one rule, two surfaces, adapter-judged, no verdict on doubt
- :need:`D6 <DEC_ADR_010_D6>`: Freshness: sweep.fresh warns, never blocks
- :need:`D7 <DEC_ADR_010_D7>`: A flaky test is filed once, as flaky, never as a new red
- :need:`D8 <DEC_ADR_010_D8>`: The pre-merge full-run allowlist ships in v1
- :need:`D9 <DEC_ADR_010_D9>`: Sweep records are a committed, declared store
- :need:`D10 <DEC_ADR_010_D10>`: A change runs scoped tests only; the whole suite runs on an evening sweep
- :need:`D11 <DEC_ADR_010_D11>`: This project's sweep runs on weeknights, from a LaunchAgent the project keeps itself

.. toctree::
   :maxdepth: 1

   ADR-010/D1
   ADR-010/D11

Increments
----------

+-------------+--------------------------------------+---------------------------+
| Increment   | Lands                                | Touched (source; tests    |
|             |                                      | and docs alongside)       |
+=============+======================================+===========================+
| 1           | This ADR, accepted with the rulings  | ``docs/adr/ADR-010-…``,   |
|             | (docs only).                         | ``docs/index.md``         |
|             | **Built.**                           |                           |
+-------------+--------------------------------------+---------------------------+
| 2           | D1 (both gates' cadence wording; the | ``core/rules``,           |
|             | sweep figure waits for increment 3), | ``core/manifest``,        |
|             | D2 with D8's third reason, D3 items  | ``domains/pipeline``,     |
|             | 1–4, 6, 7, D5 on both surfaces with  | ``cli/main``,             |
|             | ``test_scope_of``, D8,               | ``adapters/base``,        |
|             | ``commands.coverage_one`` and        | ``adapters/python_``,     |
|             | ``pipeline coverage --selector``,    | ``adapters/swift_xcode``, |
|             | ``selectors``/``scope`` on run       | ``adapters/node``,        |
|             | records, the run-and-read seam       | ``data/profiles/*``       |
|             | extracted to module-level functions  |                           |
|             | in ``domains/pipeline`` with         |                           |
|             | ``INVARIANT_HOST_SESSION_ID`` and    |                           |
|             | ``INVARIANT_HANDOFF`` stripped from  |                           |
|             | the child environment, and the       |                           |
|             | profile levels for                   |                           |
|             | ``sweep.no_full_run``.               |                           |
|             | **Built.**                           |                           |
+-------------+--------------------------------------+---------------------------+
| 3           | D4, D7, D9: ``core/sweep``,          | new ``core/sweep``, new   |
|             | ``domains/sweep``,                   | ``domains/sweep``,        |
|             | ``invariant sweep run|status|show``, | ``core/rules``,           |
|             | ``paths.sweeps`` and its exemption,  | ``core/manifest``,        |
|             | ``failing_test_ids``, filing and     | ``cli/main``,             |
|             | dedup, flaky re-runs, the            | ``adapters/*``            |
|             | engine-owned commit.                 |                           |
|             | **Built.**                           |                           |
+-------------+--------------------------------------+---------------------------+
| 4           | D6 and D3 item 5: ``sweep.fresh``    | ``core/sweep``,           |
|             | injected beside each scheduled gate  | ``core/rules``,           |
|             | (``Machine.inject_beside``),         | ``core/fsm``,             |
|             | evaluated in ``invariant check``,    | ``core/machines``,        |
|             | its ``doctor`` row and its line in   | ``core/manifest``,        |
|             | ``sweep status``, its level capped   | ``domains/sweep``,        |
|             | at warn at load; the last sweep's    | ``cli/main``,             |
|             | figure and commit in the advisory    | ``data/profiles/*``,      |
|             | verdict; the design and review       | ``data/agents/*``         |
|             | agents recording with ``--selector`` |                           |
|             | under a cadence; the user-facing     |                           |
|             | docs.                                |                           |
|             | **Built.**                           |                           |
+-------------+--------------------------------------+---------------------------+
| Fast follow | Automatic bisect of a new red to its | —                         |
|             | commit (out of v1 by the user's      |                           |
|             | ruling of 2026-10-26).               |                           |
+-------------+--------------------------------------+---------------------------+

Component plan
--------------

.. mermaid::

   graph TD
       CLI[cli] --> SWEEPD["domains/sweep (NEW, increment 3)"]
       CLI --> PIPELINE[domains/pipeline]
       SWEEPD --> PIPELINE
       SWEEPD --> WORKITEM[domains/workitem]
       SWEEPD --> CSWEEP["core/sweep (NEW, increment 3)"]
       SWEEPD --> STORE[core/store]
       SWEEPD --> GIT[core/git]
       SWEEPD --> PRIVACY[core/privacy]
       SWEEPD --> adapters
       RULES[core/rules] --> CSWEEP
       CSWEEP --> GIT
       FSM["core/fsm (machines)"] -. injects sweep.fresh beside scheduled gates .-> RULES
       PIPELINE --> RULES
       PIPELINE --> adapters

- ``core/sweep`` (increment 3): the sweep record type, reading the latest
  committed record through ``core/git``, the diff (new, flaky, floor drop,
  still broken, recovered) and the age arithmetic. Pure apart from those git
  reads, like ``core/plan``, so ``core/rules`` can ask freshness without importing
  a domain.
- ``domains/sweep`` (increment 3, not an FSM, like ``stats``): preconditions, the
  run, the re-runs, the dedup read and filing through ``domains/workitem``, the
  record, the privacy scan and the commit. ``SWEEPD → PIPELINE`` is the
  extracted run-and-read seam and ``SWEEPD → WORKITEM`` is ``list`` and ``new``; both
  horizontal, with the ``stats → session`` precedent.
- ``domains/pipeline`` (increment 2): the run-and-read seam extracted
  (``run_command``, ``child_env``, ``measure_coverage``, ``joined_selectors``); ``run_coverage`` gains
  selectors (``commands.coverage_one``); both run paths record ``selectors`` and
  ``scope``. The CLI asks ``sweep.no_full_run`` before either spawns.
- ``core/rules`` (increment 2): the generalised split, the held paths, the
  scheduled ``test.all_pass`` wording, ``sweep.no_full_run``. ``core/manifest``:
  the schema and D3.
- ``adapters/*``: ``test_scope_of`` (increment 2), ``failing_test_ids``
  (increment 3).
- ``cli`` (increment 2): ``pipeline coverage --selector``, the CLI detection
  surface and its override spend; (increment 3) ``sweep run|status|show``; (increment 4) the
  ``doctor`` row.
- ``data/profiles``: levels for the new rules. ``data/agents`` (increment 4): the
  design and review agents learn to record with ``--selector`` when a cadence is
  active.

"The five state domains" becomes six in increment 3.

Consequences
------------

- A project with no cadence sees no change: every new key defaults off or
  empty, ``sweep.no_full_run`` answers N/A, and the split returns today's result.
  The child environment of a recorded run loses two host variables, which only
  ever made a suite exercising this library's own sessions misbehave.
- A cadence project lands a change touching shared code on scoped evidence
  alone, keeps RED-first and a green scoped run as blocking, and learns of
  whole-suite regressions within one cadence, each as one work item carrying
  its commit range.
- The sweep inherits every adapter's reading defects: BUG_018 (the node
  adapter cannot parse coverage, so a node sweep has no floor drops) and
  BUG_038 (a swift-testing run scrapes as zero executed, which the sweep
  refuses as "ran nothing") stay open and limit those ecosystems.
- A sweep in this repository runs the suite as a child process. BUG_058 and
  BUG_077 show what an inherited ``INVARIANT_HOST_SESSION_ID`` or
  ``INVARIANT_HANDOFF`` does to this suite; a sweep started from a host shell
  would file those false reds as bugs. The extracted seam strips both, for
  ``pipeline test`` and ``pipeline coverage`` too.
- The sweep is the first command that commits. Its commit is confined to the
  record and the items it filed, screened by the project's own privacy
  scanner first, and never pushed.
