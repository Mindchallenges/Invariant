``domains/sweep``
=================

.. comp:: ``domains/sweep``
   :id: COMP_DOMAINS_SWEEP
   :part_of: SUB_USE_CASES

   the whole suite on a cadence (ADR-010). Not an FSM, like
   ``stats``. Refuses outside the main checkout, on a detached HEAD or with a
   tracked change; runs the suite once through ``pipeline``'s seam; re-runs each
   new red alone, through the selector the adapter's ``selector_for`` builds
   from ``commands.test_one``'s template, a red with none kept and noted (red
   again is a new red, green alone is flaky, beyond 20 one
   ``suite:red``; :need:`DEC_ADR_041_I5`); files each new finding through ``workitem`` with ``sweep_key`` and
   ``sweep_range``, never a key an open item holds; writes one record under
   ``paths.sweeps``, scans it, and commits it with the items it filed, under a
   lock, never pushing. The first sweep on a branch is a baseline and files
   nothing; ``--dry-run`` writes nothing. Each further declared ecosystem's
   suite runs after the primary's, with its own command, adapter and result
   folder, and is compared with the last sweep that ran it; one that could
   not be started is kept as such, with the reason
   (:need:`DEC_ADR_045_I3`). Where the ruleset's plugins map
   names a plug-in, it runs the removal matrix after the suite
   (:need:`DEC_ADR_033_I4`): each run ``core/rules.removal_matrix`` names,
   alone, through the same seam and ``commands.test_one`` as ``pipeline
   test --selector``, recorded in the record's ``removal`` and filed like a
   red. Where the manifest declares ``targets``, it then runs each target's
   build and integration leg alone through ``run_command`` with the
   target's timeout (:need:`DEC_ADR_041_I3`): the leg's command filled by
   ``Manifest.target_command``, its outcome by ``core/sweep.leg_outcome``,
   an integration leg read by its ecosystem's adapter, a further
   ecosystem's from the ``adapter_for`` callable the composition root
   injects beside the runner; recorded in the
   record's ``builds``, a red leg filed as ``build:<target>`` or
   ``integration:<target>`` with its reason and failing tests, an owed one
   named in ``sweep run``'s output and never filed. Every run it makes, the
   suite, a re-run, a removal run and a leg, takes the adapter's reading of
   its resolved command (ADR-041 D6, :need:`DEC_ADR_041_I6`): a hazard there
   fails a leg and leaves a re-run or a removal run untrusted, a leg whose
   template carries the target's device is not asked whether one is named,
   and the reading's notes join the sweep's notes.
   Each of those runs takes the turn by itself and gives it back
   (``turn``, a ``Turn``, handed in by the CLI with no end to its wait,
   :need:`DEC_ADR_046_D18`), so other projects' runs come in between; a
   further ecosystem's leg that does not use every core takes none.

``SWEEPD`` and ``CSWEEP`` are the sweep (IDEA_032 increments 3 and 4, ADR-010 D4,
D6, D9): the whole suite run once on a cadence from the main checkout, its
findings filed and its own record committed. The split is the ``stats`` one.
``core/sweep`` is the arithmetic — the record type, the diff against the last
sweep, the settling of new reds by their isolated re-runs, the dedup and the
age — pure apart from reading committed records through ``git`` (``CSWEEP --> GIT``, ``git ls-tree`` and ``git show`` on a ref), so ``core/rules`` asks about the
last sweep without importing a domain. ``RULES --> CSWEEP`` is that question:
``sweep.fresh`` reads the last record on the session's base branch and its age,
and the advisory coverage verdict quotes that record's figure for each file.
The target matrix (ADR-041 D3, D4, :need:`DEC_ADR_041_I3`) adds no arrow out
of the sweep: ``SWEEPD`` reads the targets through the manifest it already
holds, runs each leg through the same seam and reads an integration leg with
its ecosystem's adapter, and ``RULES --> CSWEEP``
gains ``owed_legs``, the owed runs read back through the records. The dashed
``MANIFEST -.-> CBUILDS`` is the schedule's refusal asking which ecosystems'
builds are armed, imported at call time, as ``MANIFEST → GIT`` is, because
the module-level arrow runs the other way and a second reading of "armed"
would drift from the gate's. A further ecosystem's adapter is not looked up
by the sweep: the composition root injects an ecosystem-to-adapter callable,
``adapter_for``, into ``SweepDomain`` beside the runner
(``patterns.rst#enterprise.dependency-injection``), so the policy that runs
legs depends on a callable it is handed, not on the adapter registry.
``CSWEEP --> MANIFEST`` is one name, ``project_relative``, so ``paths.sweeps`` has the
one spelling every reader of it uses (``directory_of``), along with the cadence
and grace (``cadence_of``) that the domain's ``status`` and the rule both read.
The rule rides beside each scheduled gate because ``core/machines`` injects it
there by gate id (``Machine.inject_beside``), the by-id sibling of the by-role
injection docs-first uses. ``domains/sweep`` owns the effects,
and every arrow out of it reuses an owner rather than forking one.
``SWEEPD --> PIPELINE`` is the run-and-read seam increment 2 extracted
(``run_command``, ``measure_coverage``, ``joined_selectors``), so a sweep spawns and
reads the suite exactly as ``pipeline coverage`` does, refusals included;
``SWEEPD --> WORKITEM`` is ``list`` for the dedup read and ``new`` for filing;
``SWEEPD --> RULES`` is one name, ``sweep_below_floor``, the floor's own
``non_source``, ``coverage_exclude`` and baseline-ratchet policy, so a sweep and a
change cannot disagree about which file is held. ``SWEEPD --> PRIVACY`` scans
the record, the commit message and the filed items before the commit, and
``SWEEPD --> STORE`` is one lock under the state root that keeps two sweeps from
filing at once. ``SWEEPD --> GIT`` carries the preconditions (main checkout, a
branch, no tracked change) and the module's one write, ``commit_only``.

The store files a filing changed are told by what they hold, since a page of several items may be
untracked before and after (:need:`DEC_ADR_047_D7`).
