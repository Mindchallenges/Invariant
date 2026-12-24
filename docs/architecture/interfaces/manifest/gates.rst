Sweeps, build, lint, targets and ecosystems
===========================================

A consuming project ruled that a change never runs the whole test suite or
whole-scheme coverage: the full suite runs once a week, and whatever it finds
becomes a work item. ``methodology.gates.schedule`` is how a project says so
(ADR-010). With ``cadence_days`` set, the gates named in ``gates`` stop demanding
whole-run evidence per change:

+--------------------------+-------------------------------------------+
| Gate                     | Per change, when scheduled                |
+==========================+===========================================+
| ``coverage.meets_floor`` | Every touched source file outside         |
|                          | ``held_paths`` is ADVISORY: named with    |
|                          | its scoped figure, "not measured" or "no  |
|                          | coverage row", never failing. A scoped    |
|                          | figure is a lower bound (one file read    |
|                          | 65% scoped against 97% whole-scheme), so  |
|                          | holding it to the floor would block on a  |
|                          | number known to read low. A change with   |
|                          | nothing held needs no coverage run at     |
|                          | all.                                      |
+--------------------------+-------------------------------------------+
| ``test.all_pass``        | The same logic over the last recorded     |
|                          | run, which is now a scoped one. A red     |
|                          | scoped run still fails: it is a real red, |
|                          | not an under-reading. A green one passes, |
|                          | saying the whole suite is on the cadence. |
+--------------------------+-------------------------------------------+
| ``build.passes``         | N/A, naming the cadence and the last      |
|                          | sweep: the ``targets`` matrix builds on   |
|                          | every sweep (ADR-041 D2, "The targets     |
|                          | block"). A change touching ``held_paths`` |
|                          | still owes its build, judged as before.   |
+--------------------------+-------------------------------------------+

``held_paths`` is the exception a project keeps for itself. A touched file under
one of its globs is held exactly as before, and its evidence must be a FULL
run: ``coverage.meets_floor`` fails on a scoped coverage run for it, and a
scheduled ``test.all_pass`` fails on a scoped green. A run record says which it
was — ``selectors`` and ``scope`` on every ``test_runs`` entry and on
the ``run`` of each ecosystem's ``coverage_runs`` entry — and a record from before
the field existed is not taken as proof of a full run. In a project with several
ecosystems the full run a held path owes is its owner's, not every one's
(:need:`DEC_ADR_045_I3`).

The advisory files go through the one split ``coverage_advisory_paths`` uses
(``core.rules._split_advisory``), each carrying its reason, so the two ways of
making the floor advisory cannot drift. ``sweep.no_full_run`` (``warn`` in
``standard`` and ``loose``, ``block`` in ``strict``) reports a full run made on a
change anyway, at ``pipeline test`` and ``pipeline coverage`` without a selector
and at the hook on a shell call; a change touching a held path owes one, and
is not reported. ``invariant sweep run`` holds the gates: it runs the whole
suite on the cadence and files what is new (cli.md, "Sweep"); its records are
committed under ``paths.sweeps``.

``sweep.fresh`` says how old that evidence is (ADR-010 D6). With a cadence it
warns when no sweep is committed on the base branch, or when the last one is
older than ``cadence_days + grace_days`` (``grace_days`` 3 by default, so a weekly
sweep is called stale after day 10), naming the age and the sweep's commit;
its clean verdict names the age too. ``core/machines`` injects it beside each
scheduled gate by gate id, so every transition carrying one reports it; it is
also evaluated by ``invariant check`` and summarised in a ``doctor`` row. It is
``warn`` in every shipped profile and can only be ``warn`` or ``off``: a stale sweep
never stops a change, and the manifest refuses ``block`` or ``ask`` (Validation,
below). Under a scheduled floor the advisory verdict also names, for each
touched file, the last sweep's figure and commit.

**Accepted, not yet built (:need:`ADR-015 <DEC_ADR_015>` D5).** The cadence can also be triggered by
a measurement. With ``trigger: measured`` (the default stays ``declared``), the
named gates are scheduled while the median of the last ``measure_runs`` full
runs (five) exceeds ``full_run_budget_seconds``, and return to per-change below
``return_margin`` (80%) of it. The per-change run must then cover the
adapter's ``related_selectors``, and a change to an adapter's ``global_inputs``
owes a full run. Full runs gain ``duration_seconds`` on their records.
Increment 4 of ADR-015 builds it.

The build gate
--------------

**Built (:need:`ADR-041 <DEC_ADR_041>` D1, D2's timeout, increment 1,
:need:`DEC_ADR_041_I1`).** ``commands.build`` (``commands.<eco>.build`` for a
further ecosystem) is the one fast build a change owes. A declared ecosystem's
build is **armed** only when its key is set at a configuration level, the
user's, a store's or the repository's, which is the value's provenance as
``config show --provenance`` prints it (``Manifest.set_by_configuration``,
``core/builds.arming``). An adapter's default (the node adapter's ``npm run
build``, swift_xcode's ``xcodebuild ... build``, sphinx's HTML build) arms
nothing, so a project relying on one lands exactly as before.

.. code:: yaml

   commands:
     build: uv build              # the repository level sets it: python is armed
     node:
       build: npm run build       # set here too: node is armed, recorded apart
   methodology:
     gates:
       build_timeout: 600         # seconds; null (the default) is no bound

- **Recorded.** ``invariant pipeline build`` runs each armed build, one after
  another, and records each in the pipeline's ``build_runs`` (``state_model.rst``,
  the pipeline domain). ``--ecosystem`` runs one.
- **Held.** ``build.passes`` rides the landing entry of every lane that lands
  code (``tdd``, ``bugfix``, ``chore``, ``spec-first`` and a project lane of
  the same shape, never ``docs`` or ``docs-project``). For each armed
  ecosystem it reads the latest build over the tree in hand: passed with no
  hazard is clean; red, timed out or carrying a hazard fails; none, or one
  from before the last edit, fails as missing with the fix ``invariant
  pipeline build``. It is N/A, by name, when nothing is armed, and when every
  file the change touches lies outside the project's code: under a path a
  record key holds (``RECORD_PATH_KEYS``: the docs, the backlog, the
  guidelines records, memory, reports, sweeps, the queue) or in the docs
  project. A manifest, a test, a dependency file or a platform folder is code.
- **The timeout.** ``methodology.gates.build_timeout`` is a positive number of
  seconds or null; anything else is refused at load. A build past it is
  stopped, its process group killed (``run_command``'s timeout), and recorded
  red with ``timed_out: true``. It is never owed.
- **Level.** ``block`` in ``standard`` and ``strict``, ``warn`` in ``loose``.
  Lowering it is a loosening (``enforcement.rulings``).
- **On the cadence.** ``build.passes`` may be scheduled
  (``methodology.gates.schedule.gates``, ADR-041 D2, :need:`DEC_ADR_041_I3`).
  Then a change owes no build unless it touches ``held_paths``, the verdict
  naming the cadence and the last sweep, and the sweep's ``targets`` matrix
  holds the builds ("The targets block", below). The schedule is refused when
  no target carries a ``build``, or when an armed ecosystem has no target of
  its own carrying one.

invariant sets no ``commands.build``, so the gate is N/A in this repository.

The lint gate
-------------

**Built (:need:`ADR-041 <DEC_ADR_041>` D5, increment 2,
:need:`DEC_ADR_041_I2`).** ``commands.lint`` (``commands.<eco>.lint`` for a
further ecosystem) is armed exactly as a build is: only where a configuration
level, the user's, a store's or the repository's, sets it, never by an
adapter default (``core/builds.arming(manifest, "lint")``).

.. code:: yaml

   commands:
     lint: uv run ruff check .        # the repository level sets it: python is armed
     node:
       lint: npm run lint             # node is armed too, recorded apart

- **Recorded.** ``invariant pipeline lint`` runs each armed lint, one after
  another, and records each in the pipeline's ``lint_runs`` with the findings
  its adapter read (``state_model.rst``, the pipeline domain). ``--ecosystem``
  runs one. A lint has no timeout.
- **Findings.** The ecosystem's adapter reads what the tool printed into
  findings by path, line and code (``lint_findings``): ``python`` reads
  ruff's full and concise formats, ``dart`` and ``flutter`` read ``dart
  analyze``'s and ``flutter analyze``'s lines. A path is made
  project-relative, and one outside the project is dropped. Output a reader
  cannot account for, an adapter with no reader, and an empty list from a
  run that exited non-zero all leave the findings unread.
- **Held.** ``lint.clean`` rides the landing entry beside ``build.passes``,
  in the same lanes, with the same N/A: nothing armed, a change touching
  nothing, or one touching only the docs, the records and the stores. For
  each armed ecosystem it reads the latest lint run over the tree in hand.
  With findings read, it fails on each finding in a file the change touches,
  naming path, line and code, and reports the rest without failing them.
  With findings unread, the exit status decides. None, or one from before
  the last edit, fails as missing with the fix ``invariant pipeline lint``.
- **Level.** ``block`` in ``standard`` and ``strict``, ``warn`` in ``loose``.
  Lowering it is a loosening (``enforcement.rulings``).

invariant sets ``commands.lint`` at its repository level (``uv run ruff
check .``), so python is armed here and every landing of a lane that lands
code owes a ruff run over the tree in hand. Ruff's findings in files the
change does not touch are reported only; a file the change touches must be
clean of them.

The targets block
-----------------

**Built (:need:`ADR-041 <DEC_ADR_041>` D3, D4, increment 3,
:need:`DEC_ADR_041_I3`).** ``targets`` is the sweep's build matrix. It is a
top-level key, never under ``commands``, so a mapping under ``commands`` is
still only an ecosystem's block (ADR-013). ``commands.build`` stays the one
fast build a change owes; a target that is also the fast one is written
twice.

.. code:: yaml

   targets:
     macos:
       build: flutter build macos
       integration: flutter test integration_test -d {macos_device}
       device: "{macos_device}"
     windows:
       build: tool/vm_windows.sh build      # the project's own runner
       integration: tool/vm_windows.sh integration
       owed_exit: 75                        # the runner's "cannot start"
       timeout: 5400                        # seconds; null is no bound

- **Keys.** A target id matches ``[a-z][a-z0-9_-]*``. ``build`` and
  ``integration`` are command templates, filled as a command is (``vars``,
  ``discover``, ``{result_bundle}``; ``Manifest.target_command``); either may
  be null, not both. ``ecosystem`` names a declared ecosystem, the primary by
  default, and picks the adapter that reads the integration leg.
  ``owed_exit`` is an exit code from 1 to 255, never 126 or 127, and
  ``timeout`` a positive number of seconds or null. ``device`` is one
  placeholder, ``"{name}"``, that ``vars`` or ``discover`` fills, so a device
  is discovered rather than written down, and at least one of the target's
  leg templates must carry it (ADR-041 D6, :need:`DEC_ADR_041_I6`). A leg whose
  template carries it is not read for a device; a leg without it, and a
  target with no ``device``, falls back to its adapter's reading of the
  resolved command.
- **Refused at load**, each naming the key: a ``targets`` or target body that
  is not a mapping, an unknown key, a bad id, both legs null, a leg that is
  neither a non-empty string nor null, an ecosystem the project does not
  declare, an ``owed_exit`` of 0, 126, 127, outside 1 to 255 or not a whole
  number, a timeout that is not a positive number, and a placeholder neither
  ``vars``, ``discover`` nor ``result_bundle`` fills, a leg with a lone brace
  that could never be filled (``{{`` writes a literal one), and a ``device``
  that is not one such placeholder or that no leg template carries. So a typo cannot
  load as a silent nothing (BUG_050's shape). ``targets: {}`` declares no
  matrix.
- **Run on every sweep.** After the suite and the removal matrix, ``sweep
  run`` runs each target's ``build`` and then its ``integration``, each alone,
  through the shared seam, bounded by the target's ``timeout``. Exit 0 is
  ``pass``; the target's ``owed_exit`` is ``owed``; any other exit, a
  timeout, or a command that cannot be formed or started is ``fail``. A build
  passes only without a hazard, on its output or its command; an integration
  leg only when its ecosystem's adapter reads it passed, with no hazard and
  not zero tests. A
  red or owed build leaves its integration leg ``unfilled``; a target with no
  build runs its integration leg directly. Legs get no flaky re-runs, and the
  cadence does not choose which legs run (``state_model.rst``, the sweep
  domain).
- **Owed.** A runner exits with ``owed_exit`` when it cannot start what the
  leg needs, such as an expired VM image. invariant never decides "owed"
  otherwise. An owed leg files nothing and is named in ``sweep run``'s
  output on every sweep that records it; ``sweep.fresh`` warns once it has
  been owed longer than ``cadence_days + grace_days``.

Several ecosystems
------------------

A project may declare more than one ecosystem, ``ecosystems: [python, node]``
for a Python package with a web front end under ``web/``. The first is the
**primary**, and the two halves of the engine treat the list the same way
(ADR-013):

- **Classification stacks.** Every declared adapter is asked whether a path
  is a test, source or inert file, and the first with an opinion answers.

- **Commands are per ecosystem.** The flat ``commands.*`` keys are the
  primary's. Every further ecosystem keeps its own under
  ``commands.<ecosystem>``, with the same command names, filled by its adapter
  and overridden key by key by the manifest:

  .. code:: yaml

     commands:
       test: uv run pytest
       test_one: uv run pytest {selector}
       node:
         test_one: npx vitest run {selector}

- **A scoped run goes to the ecosystem that owns its selectors**, and that
  ecosystem's command runs it and that ecosystem's adapter reads it:

.. mermaid::

   graph TD
       R["pipeline test / pipeline coverage"] --> S{"selectors given, and<br/>more than one ecosystem declared?"}
       S -- no --> P["the primary: flat commands.*,<br/>the primary's adapter"]
       S -- yes --> C{"for each selector: which declared<br/>adapters' owns_selector claim it?"}
       C -- "two or more" --> X1["refused: ambiguous,<br/>nothing run or recorded"]
       C -- "none" --> P2["the primary"]
       C -- "exactly one" --> E["that ecosystem"]
       P2 --> A{"all selectors in<br/>ONE ecosystem?"}
       E --> A
       A -- no --> X2["refused, naming each ecosystem's<br/>selectors; nothing run or recorded"]
       A -- yes --> O["commands.&lt;eco&gt;.test_one / coverage_one,<br/>read by that ecosystem's adapter;<br/>the record names the ecosystem"]

``owns_selector`` reads the selector as a path and answers with the adapter's
own ``is_test_file``, the convention coverage classification already uses.
Python strips a node id's ``::`` suffix first. A selector no adapter claims,
such as ``-k engine`` or an Xcode ``-only-testing:`` id, goes to the primary, so
an ecosystem whose selectors are not paths routes correctly only as the
primary. Selectors spanning two ecosystems are refused for BUG_031's reason: one
command would run a part of what was asked and stand for all of it.

- **With no selector every declared ecosystem runs** (:need:`DEC_ADR_045_I3`):
  ``pipeline test`` and ``pipeline coverage`` run each one's whole suite in declared
  order, one record each, and go on after a red one; ``--ecosystem <name>`` runs one.
  One whose command is missing is refused by that key before anything runs; one that has
  nothing to cover (ADR-015's Sphinx) is left out of ``pipeline coverage``.
- **A gate asks the ecosystem that owns the file.** ``Adapter.owns_path`` says whose a path
  is: a source file by its suffix, a test file, and the files that set the ecosystem's tools
  up. The first declared one that says yes has it, else the primary. ``test.all_pass`` judges
  the last run of each ecosystem that ran or owns a touched file, and one that owns one and
  has no run fails it, naming the ecosystem and the command. ``coverage.meets_floor`` takes
  each file's figure from its owner's run.
- **The sweep runs them all,** the primary's as before, then each further one's, and keeps a
  part of its record for each (:doc:`/architecture/domains/sweep`).

.. mermaid::

   flowchart LR
       F["A touched file"] --> O{"Which ecosystem owns it?"}
       O -- "Python" --> P["Python's last run, its coverage"]
       O -- "node" --> N["node's last run, its coverage"]
       P --> G["test.all_pass and coverage.meets_floor: every one asked must pass"]
       N --> G
       S["The daily sweep"] --> R["One record: a part per ecosystem"]
       R -. "the figure behind a file" .-> G

``sweep.no_full_run`` at the hook asks each declared ecosystem about its own
``commands.test`` / ``commands.coverage`` templates with its own adapter, so
``npm test`` is a full run in a ``[python, node]`` project just as ``pytest`` is. Node's
coverage is read from Istanbul's JSON summary, which Vitest and Jest both write
(:need:`DEC_ADR_045_I2`). In a project with one ecosystem none of this changes anything.

Validation refuses a block that would never be read: one naming the primary,
one naming an ecosystem the project does not declare, a non-mapping value for
a declared further ecosystem, an unknown command name in a block, and a
command that is neither a string nor null.
