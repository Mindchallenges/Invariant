.. _adr-041:

ADR-041 — Builds and lints are gated in every ecosystem, targets run on the sweep, and Dart and Flutter carry their toolchain hazards
=====================================================================================================================================

.. dec:: Builds and lints are gated in every ecosystem, targets run on the sweep, and Dart and Flutter carry their toolchain hazards
   :id: DEC_ADR_041
   :status: accepted
   :amends: DEC_ADR_019_D7, DEC_ADR_010_D1, DEC_ADR_010_D4, DEC_ADR_010_D9, DEC_ADR_012_D4, DEC_ADR_015_D2, DEC_ADR_017_D5, DEC_ADR_012_D12
   :affects: COMP_ADAPTERS_BASE, COMP_ADAPTERS_DART, COMP_ADAPTERS_PYTHON, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_CORE_FINDINGS, COMP_CORE_GUIDELINES, COMP_CORE_MACHINES, COMP_CORE_SWEEP, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP, COMP_DOMAINS_GUIDELINES, COMP_CMD_PIPELINE, COMP_CMD_SWEEP, COMP_DATA_PROFILES, COMP_DATA_SCAFFOLD, COMP_CLI_MAIN

   - **Status:** Accepted (2026-12-08, :ref:`ruling 18 <adr-041-ruling-18>`).
     The rulings below are the user's: rulings 1 to 7 were given on
     2026-12-06 and are recorded on IDEA_091. Rulings 8 to 17 were given in
     an interview held over three dialogs between 2026-12-06 and 2026-12-08,
     in the session that writes this record (40b29bfc). Each answer was
     picked from concrete options. Ruling 18 accepted the record as written
     on 2026-12-08, so the points marked *design reading* are ruled by it,
     not open. Increments 1 to 7 are built. Rulings 19 to 25 were given on
     2026-12-22, on what increment 7's proof found, in the session that
     built it (36a609de). Rulings 19 to 22 change the design
     (:need:`DEC_ADR_041_D13`), and increment 8, which builds them, is
     planned, not built. The Windows, Linux and Android integration legs,
     and two proof steps only the user records, are owed (rulings
     :ref:`23 <adr-041-ruling-23>` and :ref:`24 <adr-041-ruling-24>`).
   - **Date:** 2026-12-08
   - **Backlog:** IDEA_091, which folds in IDEA_046 and IDEA_047 (ruling 6).
   - **Supersedes:** nothing.
   - **Amends:**
     :need:`DEC_ADR_019_D7`: what it left unbuilt for Dart is built here.
     :need:`DEC_ADR_010_D1`: ``build.passes`` becomes a schedulable gate.
     :need:`DEC_ADR_010_D4` and :need:`DEC_ADR_010_D9`: the sweep runs the
     target matrix, and its record gains ``builds``.
     :need:`DEC_ADR_012_D4`: the ``pattern`` kind gains the ``markers``
     engine, and Dart answers ``mask``.
     :need:`DEC_ADR_015_D2`: doctor's ``commands.build`` row is no longer
     "required by nothing".
     :need:`DEC_ADR_017_D5`: an explicit answer for a command that arms a
     gate is written even when it equals the adapter's default
     (:ref:`ruling 19 <adr-041-ruling-19>`).
     :need:`DEC_ADR_012_D12`: an added marker blocks in ``standard``, and a
     marker rule takes no override (:ref:`rulings 20 <adr-041-ruling-20>`
     and :ref:`21 <adr-041-ruling-21>`).
   - **Related:** ADR-013 (per-ecosystem commands), ADR-021 (a step's
     ``owed`` outcome, borrowed for matrix legs), ADR-026 (the signed tree),
     ADR-032 D3 (Dart references, already built), ADR-033 (plug-ins and the
     removal matrix the sweep already runs), BUG_018, IDEA_036, IDEA_038.

Rulings
-------

.. _adr-041-ruling-1:

**Ruling 1 — build cadence** (2026-12-06). Each change builds ONE fast
target that the project configures. The full five-target build matrix runs
on the sweep cadence (ADR-010).

.. _adr-041-ruling-2:

**Ruling 2 — runners are commands** (2026-12-06). Windows and Linux build
on the same Mac through virtualization: Linux in a container, Windows in a
VM built from an evaluation image that is rebuilt when it expires.
invariant stays generic: a build target is a command, and a container or VM
runner is just the project's configured command. Provisioning them is the
consuming project's own work item. Until it lands, the Windows and Linux
legs of the proof are owed.

.. _adr-041-ruling-3:

**Ruling 3 — tests** (2026-12-06). Per change, the host-VM test run
(``flutter test`` or ``dart test``, unit and widget) is the test and
coverage gate. Integration tests run per target on the sweep cadence,
beside the build matrix.

.. _adr-041-ruling-4:

**Ruling 4 — four hazards** (2026-12-06). (a) A run with
``--update-goldens``, which passes by rewriting its own expected images.
(b) A change that adds analyzer suppressions (``// ignore:``, ``//
ignore_for_file:``). (c) A change that adds coverage ignores. (d) An
integration or build run with no explicit device or target.

.. _adr-041-ruling-5:

**Ruling 5 — literal style values** (2026-12-06). There are two parts:

- A Dart lexical mask in the adapter, so that a guideline ``pattern`` rule
  with ``in: code`` works on ``.dart``. The project writes its own patterns
  and view globs. The count is zero from day one, and the per-file baseline
  only shrinks.
- An AST lint that the consuming app owns, as an analyzer plugin run by
  ``flutter analyze``. It reaches invariant through the project's lint
  command. This record proves only the wiring, on a sample.

.. _adr-041-ruling-6:

**Ruling 6** (2026-12-06). IDEA_046 and IDEA_047 fold wholly into IDEA_091.

.. _adr-041-ruling-7:

**Ruling 7 — the proof** (2026-12-06). The proof runs on a throwaway app
made by ``flutter create`` for all five platforms, outside the repository,
as ADR-019's was. This Mac has Flutter 3.47.9 and the iOS, Android and
macOS toolchains.

.. _adr-041-ruling-8:

**Ruling 8 — what turns the build gate on** (2026-12-06 to 2026-12-08).
Only a ``commands.build`` that the project's own configuration sets
(repository, store or user level) turns the gate on. An adapter default
never does.

.. _adr-041-ruling-9:

**Ruling 9 — a slow build** (2026-12-06 to 2026-12-08). There is no
automatic fallback, and the fast target builds on every change. A project
that finds it too slow names a faster target, or moves the gate onto the
sweep cadence with ``methodology.gates.schedule.gates``. A per-build
timeout is optional, and a timeout counts as red.

.. _adr-041-ruling-10:

**Ruling 10 — what counts as added** (2026-12-06 to 2026-12-08). Markers
are counted per file, per marker and per suppressed lint name, against the
merge base. A count that rises is an addition. A move within a file adds
nothing. Changing ``ignore: a`` to ``ignore: b`` adds ``b``. A line moved
to another file counts there. Markers are read through the Dart comment
mask.

.. _adr-041-ruling-11:

**Ruling 11 — what is set aside** (2026-12-06 to 2026-12-08). Files under
``coverage_exclude`` or ``non_source`` are skipped, and so are files that
carry the build_runner header "GENERATED CODE - DO NOT MODIFY BY HAND". An
``analysis_options.yaml`` change that silences a lint counts as an added
suppression: an ``errors: <x>: ignore`` entry, a lint rule set to false, or
a new analyzer exclude.

.. _adr-041-ruling-12:

**Ruling 12 — what clears it** (2026-12-06 to 2026-12-08). An added marker
blocks at landing. Only two things clear it: removing the marker, or a
user-ruled exception for that path and line fingerprint (``guidelines
except``, which can be signed on the oracle page). An agent's own reason
never clears it.

.. _adr-041-ruling-13:

**Ruling 13 — an unstartable leg** (2026-12-06 to 2026-12-08). A leg that
cannot start is owed, by ``owed_exit`` (75 suggested), as with ADR-021
steps. It is recorded as owed, nothing is filed, and it is reported again
on every sweep. ``sweep.fresh`` warns (it never blocks) once a leg has been
owed for longer than the cadence plus the grace days. Any other non-zero
exit, a timeout or a spawn failure is red and is filed per target.

.. _adr-041-ruling-14:

**Ruling 14 — where the matrix lives** (2026-12-06 to 2026-12-08).
``commands.build`` (and ``commands.<eco>.build``) stays the one per-change
fast build, as a string. A new top-level ``targets`` block, ``{<id>:
{build, integration, ecosystem, owed_exit, timeout}}``, holds the sweep
matrix. ADR-013 is untouched.

.. _adr-041-ruling-15:

**Ruling 15 — the explicit device** (2026-12-06 to 2026-12-08). Both
routes apply. A target may declare a device placeholder, and its commands
must use it, or the manifest is refused at load. Without one, the flutter
adapter reads the resolved command. An unreadable command (a script) is
noted on the run as "cannot tell", not raised as a hazard.

.. _adr-041-ruling-16:

**Ruling 16 — a lint gate** (2026-12-06 to 2026-12-08). A lint gate sits
beside the build gate, for every ecosystem whose configuration sets
``commands.lint``. ``invariant pipeline lint`` records the run. Findings
are read as path and line where possible. The gate blocks on findings in
touched files and reports the rest. Where findings cannot be read, the exit
status decides.

.. _adr-041-ruling-17:

**Ruling 17 — names** (2026-12-06 to 2026-12-08). All names as proposed:

- gates: ``build.passes`` and ``lint.clean``
- commands: ``invariant pipeline build`` and ``invariant pipeline lint``
- the ``targets`` block, with the keys ``build``, ``integration``,
  ``device``, ``owed_exit`` and ``timeout``
- the sweep record's ``builds`` field, whose outcomes are ``pass``,
  ``fail``, ``owed`` and ``unfilled``
- finding keys: ``build:<target>`` and ``integration:<target>``
- hazards: ``flutter_test.update_goldens``, ``dart.suppression_added``,
  ``dart.coverage_ignore_added`` and ``flutter.no_explicit_device``

.. _adr-041-ruling-18:

**Ruling 18 — acceptance** (2026-12-08). Shown the written record with its
green docs build, the user chose "Accept as written". That includes every
design reading the record marks, the nine named on the report among them:

- ``build.passes`` is injected into the lanes that land code.
- Any change outside docs and records owes a build, ``pubspec.yaml`` and
  platform folders included.
- The key ``methodology.gates.build_timeout``.
- A red or owed build skips that target's integration leg, which is
  recorded ``unfilled``.
- Target legs get no flaky re-runs.
- The markers are judged as guideline rules; a Dart project without a
  ruleset is not judged, and ``doctor`` says so.
- ``coverage:ignore-line`` counts.
- The ``command_hazards`` seam.
- A bound on ``${}`` nesting depth.

The seven increments are accepted as tabled.

Rulings 19 to 25 were given on 2026-12-22, in the session that built
increment 7 (36a609de), on what its proof found (:need:`DEC_ADR_041_I7`).
Each answer was picked from concrete options. Rulings 19 to 22 change the
design; :need:`DEC_ADR_041_D13` states them, and increment 8 builds them.

.. _adr-041-ruling-19:

**Ruling 19 — an explicit answer arms its gate** (2026-12-22). An explicit
answer for a command that arms a gate (``commands.build``,
``commands.lint``, and their ``commands.<eco>.*`` forms) is written at its
configuration level even when it equals the adapter's default. The
adapter's default is not a configuration level. This amends ADR-017
ruling 4 (:need:`DEC_ADR_017_D5`) for those keys only: ``init`` and
``configure`` no longer drop such an answer silently.

.. _adr-041-ruling-20:

**Ruling 20 — an added marker blocks in standard** (2026-12-22). A
``blocker``-severity finding of a rule no baseline can hold (the
``markers`` engine) blocks in ``standard`` and ``strict``, a mechanical
twin of ``guidelines.blocking_verdicts`` (:need:`DEC_ADR_032_D7`). This
amends ADR-012 ruling 7 (:need:`DEC_ADR_012_D12`) for those findings
only. ``loose`` keeps its level.

.. _adr-041-ruling-21:

**Ruling 21 — no override for an added marker** (2026-12-22). A rule of
the ``markers`` engine refuses an override (``invariant override
<rule>``), and its verdict's fix lines leave the override out. The verdict
offers three routes: remove the marker; except it (``guidelines except``,
by a line fingerprint or by a path or glob); or, where the rule itself is
wrong, loosen or retire it (``guidelines loosen``, ``guidelines
retire``). Each of these is the user's, signed or at a terminal. A forced
advance stays the user's emergency route past any gate, unchanged. This
amends ADR-012 ruling 4 (:need:`DEC_ADR_012_D12`) for the ``markers``
engine's rules only.

The user's reason. The user asked how a user changes a rule that is set
wrong if no override is offered. They were shown that loosen, retire and a
path exception remain, each recorded in the ruleset. An override leaves a
wrong rule wrong. And because markers are counted against the merge base,
an override, like a forced advance, lets the marker land, after which it is
part of the base and never counted again: permanent, with no line-level
record in the ruleset.

.. _adr-041-ruling-22:

**Ruling 22 — an analyzer plugin is reached through dart analyze**
(2026-12-22). A project whose ``analysis_options.yaml`` enables an
analyzer plugin sets ``commands.lint`` to ``dart analyze``, and the
architecture docs say so. ``flutter analyze`` on Flutter 3.47.9 ends
before a plugin answers, as the proof read it. No new hazard is added.
This refines :ref:`ruling 5 <adr-041-ruling-5>` and D5's "run by
``flutter analyze``": the plugin is run by the analyzer, reached through
``dart analyze``.

.. _adr-041-ruling-23:

**Ruling 23 — the user's proof steps are owed** (2026-12-22). The two
proof steps only the user can record, D10's sample style rule through
``guidelines add`` and an excepted marker through ``guidelines except``,
are recorded owed. They are proven at the consuming project's first real
use. The style rule's reading was shown through the Dart mask directly.

.. _adr-041-ruling-24:

**Ruling 24 — the Android integration leg is owed** (2026-12-22). The
Android integration leg is recorded owed, beside the Windows and Linux
legs. The only emulator image installed (API 37) hung on three boots, and
the Android build leg passed in every sweep.

.. _adr-041-ruling-25:

**Ruling 25 — increment 8** (2026-12-22). The session that built
increment 7 records rulings 19 to 24 and lands the proof. The code
changes for rulings 19 to 22 are a new increment 8, queued as ``auto``
after that landing.

Decisions
---------

- :need:`D1 <DEC_ADR_041_D1>`: The build gate: a project-set commands.build, recorded by pipeline build, held at the landing
- :need:`D2 <DEC_ADR_041_D2>`: A slow build has no automatic fallback: a timeout is red, and the gate may move to the sweep
- :need:`D3 <DEC_ADR_041_D3>`: The targets block and the sweep's matrix: each target's build and integration leg, filed per target
- :need:`D4 <DEC_ADR_041_D4>`: An unstartable leg is owed: a declared exit code, recorded, re-reported, warned when it ages
- :need:`D5 <DEC_ADR_041_D5>`: The lint gate: a project-set commands.lint, findings read by path and line, blocking in touched files
- :need:`D6 <DEC_ADR_041_D6>`: Hazards read from the command: update-goldens and the explicit device
- :need:`D7 <DEC_ADR_041_D7>`: Added markers: a markers engine on the pattern kind, counted per file and name against the merge base
- :need:`D8 <DEC_ADR_041_D8>`: One Dart region reader: mask, executable text and the declaration reader; pub-workspace source areas
- :need:`D9 <DEC_ADR_041_D9>`: Failing tests are named exactly, re-run through a selector the adapter builds, and a run's scope is read
- :need:`D10 <DEC_ADR_041_D10>`: The consumer's lint and style rules are the consumer's; this record proves the wiring
- :need:`D11 <DEC_ADR_041_D11>`: Where each piece lives: host code and the pipeline plug-in; the patterns each new abstraction applies
- :need:`D12 <DEC_ADR_041_D12>`: The proof: a throwaway five-platform app outside the repository; the Windows and Linux legs owed
- :need:`D13 <DEC_ADR_041_D13>`: What the proof changed: an explicit gate command is written, an added marker blocks in standard and takes no override, and an analyzer plugin is reached through dart analyze
- :need:`I1 <DEC_ADR_041_I1>`: ADR-041 increment 1 as built: the build gate, armed by provenance, recorded per ecosystem, held at the landing of the lanes that land code
- :need:`I2 <DEC_ADR_041_I2>`: ADR-041 increment 2 as built: the lint gate, armed by provenance, its findings read by path and line from what the tool prints, blocking only in touched files
- :need:`I3 <DEC_ADR_041_I3>`: ADR-041 increment 3 as built: the targets block read by the manifest, each leg run alone by the sweep and recorded in builds, reds filed per target and leg, owed legs aged by sweep.fresh, and build.passes schedulable
- :need:`I4 <DEC_ADR_041_I4>`: ADR-041 increment 4 as built: one Dart region reader behind the mask, the executable text and the declaration reader, mask offered for .dart, and source areas read from a pub workspace
- :need:`I5 <DEC_ADR_041_I5>`: ADR-041 increment 5 as built: Dart's failing tests named by project-relative path and full name, re-run through an anchored selector the adapter builds from the test_one template, and a dart test run's scope read
- :need:`I6 <DEC_ADR_041_I6>`: ADR-041 increment 6 as built: hazards read from the resolved command of every recorded run, a declared device checked at load, and added markers counted against the merge base by a markers engine, offered to Dart projects as an ecosystem set
- :need:`I7 <DEC_ADR_041_I7>`: ADR-041 increment 7 as built: the proof on a throwaway five-platform app, each gate failing and clearing through invariant's own commands, the rulings only the user gives left to the user, and the Windows and Linux legs owed

.. toctree::
   :maxdepth: 1

   ADR-041/context
   ADR-041/D1
   ADR-041/D11
   ADR-041/I3
   ADR-041/I6
   ADR-041/what-was-run

Increments
----------

Each increment is one session, in build order. Each updates the
architecture pages it changes (``manifest.rst``, ``overview.rst``,
``state_model.rst``, ``cli.rst``) and the generated rules page as part of its
own design, before its code (``docs.ahead_of_code``). This record
changes none of them itself.

.. list-table::
   :header-rows: 1
   :widths: 6 47 47

   * - Increment

     - Builds
     - Tests

   * - 1

     - The build gate (D1, D2 without the cadence): provenance-armed
       ``commands.build`` per ecosystem, ``invariant pipeline build`` in
       the ``pipeline`` plug-in's home, ``build_runs`` signed by tree,
       ``build.passes`` injected at the landing of code lanes,
       ``methodology.gates.build_timeout``, profile levels, and doctor's
       row. **Built** (:need:`DEC_ADR_041_I1`).
     - An adapter-default build arms nothing; a project-set one does. Red,
       timed-out, stale-tree and missing runs fail. A docs-only change is
       N/A. Two ecosystems are recorded separately. The removal runs
       ``absent:pipeline``, ``locked:pipeline`` and ``empty``.

   * - 2

     - The lint gate (D5): ``invariant pipeline lint``, ``lint_runs``,
       ``LintFinding``, ``lint_findings`` for dart, flutter and python, and
       ``lint.clean``. **Built** (:need:`DEC_ADR_041_I2`).
     - Each reader on recorded real output. Findings in a touched file
       fail, others are reported. ``None``, and an empty list with a
       non-zero exit, fall back to the exit status. This repository's own
       landing reads ruff.

   * - 3

     - The targets block and the matrix (D3, D4, D2's cadence): validation,
       the sweep's build and integration legs, ``builds`` in the record,
       ``build:``/``integration:`` filing and dedup, owed legs and their
       ageing warning in ``sweep.fresh``, and ``build.passes`` schedulable.
       **Built** (:need:`DEC_ADR_041_I3`).
     - Each outcome (pass, red, owed, timeout, spawn failure, skipped
       integration recorded ``unfilled``). A last sweep with no matrix
       files nothing. Owed past the cadence warns and a pass ends it. An
       old record reads ``builds`` as null. A schedule with no target build
       is refused.

   * - 4

     - The Dart region reader (D8): ``lexical_mask``, ``executable_text``,
       the reducer moved onto it, ``mask`` offered, and pub-workspace
       ``source_areas``. **Built** (:need:`DEC_ADR_041_I4`).
     - Comments (nested), raw and triple strings, ``${}`` nesting read and
       unfinished, a pattern rule with ``in: comments`` against the same
       text in a string, a comment-only edit set aside, and workspace areas
       never naming ``test``.

   * - 5

     - Failing tests and scope (D9): ``failing_test_ids``,
       ``selector_for`` (the base and Dart's), the sweep using it, and
       ``test_scope_of``. **Built** (:need:`DEC_ADR_041_I5`).
     - Names with quotes, regex characters and apostrophes re-run exactly
       one test (a real ``dart test`` in a fixture package, skipped when no
       Dart is on the path). ``flutter``'s absolute paths are made
       relative. A script ``test_one`` answers ``None``. Full, scoped and
       ``None`` scopes.

   * - 6

     - The hazards (D6, D7): ``Hazard.command`` and ``command_hazards``,
       ``flutter_test.update_goldens`` and ``flutter.no_explicit_device``,
       the ``device`` check at load, the ``markers`` engine and Dart's
       markers (``analysis_options.yaml`` included), the generated-file
       set-aside, and the three rules in the scaffold's Dart set offered by
       ``guidelines adopt``. **Built** (:need:`DEC_ADR_041_I6`).
     - Each counting case of ruling 10, each set-aside of ruling 11, an
       excepted fingerprint clearing one finding and not another, an
       agent's ``na`` refused, an unreadable side unanswerable, a script
       command noted "cannot tell", and an undeclared device placeholder
       refused.

   * - 7

     - The proof (D10, D12) on a throwaway five-platform ``flutter create``
       app outside the repository: every gate and hazard fails and then
       clears, a sample analyzer plugin reaches ``lint.clean``, and a
       sample style rule rejects a literal. The macOS, iOS and Android legs
       are run; the Windows and Linux legs are recorded owed. **Built**
       (:need:`DEC_ADR_041_I7`).
     - The proof's transcript in the session record. Windows and Linux are
       **owed** until the consuming project provisions its container and
       VM. The Android integration leg and the two steps only the user
       records are **owed** too (rulings 23, 24).

   * - 8

     - What the proof changed (D13, rulings 19 to 22): an explicit answer
       for ``commands.build``, ``commands.lint`` and their
       ``commands.<eco>.*`` forms written by ``init`` and ``configure`` even
       when it equals the adapter's default; the twin rule
       ``guidelines.blocking_markers`` at ``block`` in ``standard`` and
       ``strict``; the override refused for a ``markers`` rule and the
       twin, with the fix lines naming only the user's routes; and the lint
       gate's docs saying that an analyzer plugin needs ``dart analyze``.
       Planned, not built.
     - An answer equal to the adapter's default is written and arms the
       gate, through ``init --set``, ``configure`` and a typed answer; an
       empty answer and a run that may not ask leave it unarmed; another
       key's equal answer still writes nothing. An added marker blocks in
       ``standard`` and ``strict`` and warns in ``loose``; an excepted
       fingerprint or path clears it; a ``warn`` rule never blocks. An
       override naming a ``markers`` rule or the twin is refused and holds
       nothing, and the verdict's fix lines carry no override.
