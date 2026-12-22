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

Context
-------

A consuming Flutter project targets five platforms: iOS, Android, macOS,
Windows and Linux. It needs the Dart and Flutter adapters (ADR-019) to
carry the gates every other ecosystem gets: a build gate, scoped tests, the
coverage floor, the hazards of its toolchain, and a way to reject literal
style values in view code. Its go/no-go waits on that.

What exists to build on:

- ``commands.build`` is part of the manifest schema, but no gate or domain
  runs it. ``doctor`` reports it as "required by nothing". The node and
  swift_xcode adapters ship a default build command; python, dart and
  flutter ship none.
- ``commands.lint`` is also read by no gate.
- A hazard (``adapters/base.Hazard``) is a regex over a run's output. A
  recorded run that carries one fails ``test.all_pass``. Two of the four new
  hazards are facts about the command that ran, not about its output. The
  other two are facts about the lines a change adds. Neither fits the
  current seam.
- The sweep (ADR-010) runs the primary ecosystem's suite and, since ADR-033
  increment 4, the removal matrix. It records each removal run as ``pass``,
  ``fail`` or ``unfilled`` and files reds as ``removal:<key>``.
- ADR-021 steps have a third outcome besides pass and fail: ``owed``,
  signalled by a declared exit code.
- The Dart adapter answers ``imports`` (ADR-032 increment 5, conditional
  imports included). It has no lexical mask and no ``executable_text``. Its
  ``source_areas`` is the base answer. ``failing_test_ids`` and
  ``test_scope_of`` keep the base answers (ADR-019 D7).

What was run to write this
~~~~~~~~~~~~~~~~~~~~~~~~~~

Every claim below is labelled. **Run** means it was exercised on 2026-12-08
with Flutter 3.47.9 and Dart 3.13.7 on this Mac, in a throwaway Dart package
and a throwaway ``flutter create`` app made in a scratch directory outside
the repository. **Read** means it was read in the code at 0885834.
**Reasoned** means neither.

- ``flutter create --platforms=ios,android,macos,windows,linux`` writes all
  five platform folders on this Mac (run).
- ``flutter build`` with no subcommand prints its usage and exits 1, so a
  Flutter build always names its target in its subcommand (run).
- ``flutter test integration_test`` with no ``-d`` chose a device by
  itself. It ran an Xcode build and passed, and nothing in its output named
  the device (run).
- A golden test edited so that it no longer matched failed a plain
  ``flutter test`` (exit 1). The same run with ``--update-goldens`` passed
  (exit 0), and nothing in its output said an image had been rewritten
  (run). That is hazard (a), and it is why the hazard has to be read from
  the command.
- The reporter's closing ``Failing tests:`` list names ``<path>: <full
  name>``, a group's name joined to its test's by a space. ``dart test``
  prints the path relative to the package; ``flutter test`` prints it
  absolute (run).
- ``--plain-name`` matches a substring. ``--plain-name 'plain ok'`` ran two
  tests, ``plain ok`` and ``plain ok 2`` (run). An anchored, regex-escaped
  ``--name '^…$'`` ran exactly one, including names holding double quotes,
  a pipe, brackets and an apostrophe passed through shell quoting (run).
- A filter matching nothing prints ``No tests ran.`` and exits 79, as
  ADR-019 recorded (run).
- ``dart analyze`` prints ``warning - lib/probe.dart:3:5 - <message> -
  unused_element`` and exits 2 on a warning. ``--format=machine`` prints
  pipe-separated fields with an absolute path. ``flutter analyze`` prints
  ``warning • <message> • lib/main.dart:123:5 • unused_element`` and exits
  1. A ``// ignore: unused_element`` line above the declaration silences it,
  and the run then exits 0 with "No issues found!" (run).
- A string holding a nested interpolation (``'a ${"b ${'c'}"} d'``) passes
  the analyzer, so the lexing trap IDEA_047 names is real code (run).
- ``package:coverage`` honours ``// coverage:ignore-line``,
  ``ignore-start``, ``ignore-end`` and ``ignore-file`` (reasoned, from its
  documentation). ADR-019 ran the ``ignore-file`` case.
- The sweep quotes a whole failing-test identity as one shell token before
  substituting it into ``commands.test_one``
  (``domains/sweep._red_alone``; read). A Dart selector of the form ``<file>
  --name '<pattern>'`` would arrive as one argument and select nothing.
- A mapping under ``commands`` is read as a further ecosystem's block, and
  validation refuses any other mapping there (``core/manifest``; read).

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

.. dec:: The build gate: a project-set commands.build, recorded by pipeline build, held at the landing
   :id: DEC_ADR_041_D1
   :status: accepted
   :part_of: DEC_ADR_041
   :amends: DEC_ADR_015_D2
   :affects: COMP_CORE_RULES, COMP_CORE_MANIFEST, COMP_CORE_MACHINES, COMP_DOMAINS_PIPELINE, COMP_CMD_PIPELINE, COMP_DATA_PROFILES

   Rulings :ref:`1 <adr-041-ruling-1>`, :ref:`8 <adr-041-ruling-8>` and
   :ref:`17 <adr-041-ruling-17>`.

   - **Armed.** For each declared ecosystem, the build is armed when that
     ecosystem's ``commands.build`` (the flat key for the primary,
     ``commands.<eco>.build`` for a further one) is set at the repository,
     store or user level. The manifest's provenance tells it, as ``config
     show`` prints it. A build command that comes only from the adapter
     default (``npm run build``, ``xcodebuild build …``) arms nothing. A
     project whose configuration sets no build command is unaffected, and
     the gate answers N/A, naming why.
   - **Recorded.** ``invariant pipeline build [--ecosystem <eco>]`` runs
     each armed ecosystem's build through the run-and-read seam
     (``run_command``, with a fresh result bundle as ``{result_bundle}``).
     It appends one entry per ecosystem to ``evidence["build_runs"]``:
     ``{ecosystem, command, passed, exit_code, timed_out, hazards, note,
     tree}``. ``passed`` is the exit status. ``tree`` is the tree signature
     taken before and after the run (ADR-026 D1's shape, as on
     ``test_runs``). With no ``--ecosystem`` it runs every armed build, one
     after another, each recorded. *Design reading, ruled by* :ref:`ruling 18 <adr-041-ruling-18>`.
   - **The gate, ``build.passes``.** For each armed ecosystem, it reads the
     latest build run of that ecosystem whose tree is the tree in hand:

     - It is clean when that run passed and carries no hazard.
     - It fails when the run is red or carries a hazard (D6).
     - It fails as missing when there is no such run, either because none
       was recorded or because the tree moved after it. The fix line is
       ``invariant pipeline build``.
   - **Owed by which change.** Every change in a lane that lands code owes
     the build. It is N/A, by name, only when every touched file lies
     outside the project's code: the docs project, the declared stores and
     the records. A ``pubspec.yaml``, a platform folder or a build script is
     code here. *Design reading, ruled by* :ref:`ruling 18 <adr-041-ruling-18>`: building owes more than coverage does,
     because a dependency or platform change can break a build without
     touching a source file.
   - **Where it sits.** ``core/machines`` injects ``build.passes`` into the
     entry gates of the ``landing``-role state of every lane that also
     carries ``test.all_pass`` there (``tdd``, ``bugfix``, ``chore``,
     ``spec-first``), never into ``docs`` or ``docs-project``. It is
     injected by role, as the docs-first gates are, so no machine file
     lists it. *Design reading, ruled by* :ref:`ruling 18 <adr-041-ruling-18>`.
   - **Level.** ``block`` in ``standard`` and ``strict``, ``warn`` in
     ``loose``, like ``plugins.removal_proven``. Lowering it is a loosening
     that needs the user's ruling (ADR-021 D6).
   - **Doctor.** The ``commands.build`` row names what arms it and the
     lanes whose landing reads it. It is no longer "required by nothing".
   - **This repository.** invariant sets no ``commands.build``, so the gate
     is N/A here.

.. dec:: A slow build has no automatic fallback: a timeout is red, and the gate may move to the sweep
   :id: DEC_ADR_041_D2
   :status: accepted
   :part_of: DEC_ADR_041
   :amends: DEC_ADR_010_D1
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_DOMAINS_PIPELINE

   Ruling :ref:`9 <adr-041-ruling-9>`.

   - **The timeout.** ``methodology.gates.build_timeout`` is seconds, null
     by default (no bound). A build that runs past it is stopped through
     ``run_command``'s timeout, which kills the process group, and is
     recorded red with ``timed_out: true``. A timeout is never owed. The key
     name is a design reading, ruled by :ref:`ruling 18 <adr-041-ruling-18>`: ruling 17 named the target's ``timeout``,
     and the per-change build has no target block to carry one.
   - **The cadence.** ``build.passes`` joins ``coverage.meets_floor`` and
     ``test.all_pass`` as a schedulable gate in
     ``methodology.gates.schedule.gates``. When it is scheduled:

     - Per change it answers N/A with the cadence named ("the build is on
       the sweep cadence, last swept …").
     - A change touching ``held_paths`` still owes a build, as a held path
       owes a full run today.
     - The sweep holds it through the target matrix (D3).
     - Validation refuses the schedule when no declared target carries a
       ``build`` for that ecosystem. Nothing would then hold the build,
       which is ADR-010 D3's refusal of a cadence that holds nothing.
     - ``sweep.fresh`` is injected beside it, as beside every scheduled
       gate.
   - **Nothing else.** There is no budget, no measured trigger and no
     silent skip. Whether the per-change build is affordable is the
     project's visible choice of fast target.

.. dec:: The targets block and the sweep's matrix: each target's build and integration leg, filed per target
   :id: DEC_ADR_041_D3
   :status: accepted
   :part_of: DEC_ADR_041
   :amends: DEC_ADR_010_D4, DEC_ADR_010_D9
   :affects: COMP_CORE_MANIFEST, COMP_CORE_SWEEP, COMP_DOMAINS_SWEEP, COMP_CMD_SWEEP

   Rulings :ref:`1 <adr-041-ruling-1>`, :ref:`2 <adr-041-ruling-2>`,
   :ref:`3 <adr-041-ruling-3>`, :ref:`14 <adr-041-ruling-14>` and
   :ref:`17 <adr-041-ruling-17>`.

   .. code:: yaml

      commands:
        build: flutter build macos --debug       # the per-change fast build (D1)
      vars: {}
      discover:
        macos_device: tool/device_id.sh macos    # resolved at run time
      targets:
        macos:
          build: flutter build macos
          integration: flutter test integration_test -d {macos_device}
          device: "{macos_device}"
        android:
          build: flutter build apk
          integration: flutter test integration_test -d {android_device}
          device: "{android_device}"
        windows:
          build: tool/vm_windows.sh build        # the project's VM runner
          integration: tool/vm_windows.sh integration
          owed_exit: 75
          timeout: 5400

   - **Keys.**

     - ``build`` and ``integration`` are command templates filled as
       ``command_for`` fills a command (``vars``, ``discover``,
       ``{result_bundle}``). Either may be null, but not both.
     - ``ecosystem`` names a declared ecosystem and defaults to the primary.
       It picks the adapter that reads the integration leg.
     - ``device`` is D6's.
     - ``owed_exit`` is D4's.
     - ``timeout`` is in seconds, null by default.
     - A target id matches ``[a-z][a-z0-9_-]*``.
     - Validation refuses unknown keys, an undeclared ecosystem,
       ``owed_exit`` 0 or outside 1 to 255, and a non-positive timeout, so
       a typo cannot load as a silent nothing (BUG_050's shape).
   - **Not under commands.** The block is top-level, so ADR-013's rule
     that a mapping under ``commands`` is an ecosystem's block holds
     unchanged. The fast target is written in ``commands.build`` and again
     in the matrix. That duplicated line is the accepted cost.
   - **The sweep.** After the suite and the removal matrix, ``sweep run``
     runs each target's ``build``, then its ``integration``, each alone,
     through the shared seam:

     - A build that is red or owed skips that target's integration leg,
       which is recorded ``unfilled``. *Design reading, ruled by* :ref:`ruling 18 <adr-041-ruling-18>`: an integration run
       over a build that failed proves nothing.
     - The integration leg is read by its ecosystem's adapter (``read_run``,
       ``failing_test_ids``). It passes only when it passed, executed at
       least one test and carries no hazard. A green leg that executed
       nothing is red, as the removal matrix reads one.
     - Every leg runs on every sweep, whatever the cadence names. The
       matrix holds the targets; ``schedule.gates`` decides only what
       leaves the per-change path.
   - **The record.** A new field, ``builds``, holds one entry per target
     and leg: ``{target, leg (build | integration), ecosystem, outcome,
     failing}``. ``outcome`` is ``pass``, ``fail``, ``owed`` or
     ``unfilled``. ``failing`` holds an integration leg's failing test
     identities where the adapter reads them, else null. The field is
     additive at version 1, read as null when absent, as ``removal`` is.
     Like ``command``, it never holds a resolved command.
   - **Filing.** A red build is ``build:<target>`` and a red integration
     leg is ``integration:<target>``: one item per target and leg, with
     the failing test names in its body. Both are diffed and deduplicated
     like ``removal:<key>``. A last sweep with no ``builds`` leaves this
     sweep's reds reported, not filed. Flaky re-runs are not attempted for
     a leg. *Design reading, ruled by* :ref:`ruling 18 <adr-041-ruling-18>`: a target leg is minutes to hours, and its red
     is per target, not per test.
   - **Freshness.** Where ``targets`` is declared, ``sweep.fresh`` warns
     when the last sweep's ``builds`` is null, as it warns for a missing
     removal matrix.
   - **The primary only.** ADR-013 D6 stays as it is for the suite. The
     matrix covers every ecosystem through each target's ``ecosystem``.

.. dec:: An unstartable leg is owed: a declared exit code, recorded, re-reported, warned when it ages
   :id: DEC_ADR_041_D4
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_CORE_SWEEP, COMP_DOMAINS_SWEEP, COMP_CORE_RULES

   Ruling :ref:`13 <adr-041-ruling-13>`, on ADR-021 D4's model.

   - **The contract.** A target's runner exits with its ``owed_exit`` when
     it cannot start what the leg needs, such as an expired VM image or a
     container runtime that is down. 75 (``EX_TEMPFAIL``) is the suggested
     value. invariant never decides "owed" any other way. Any other
     non-zero exit, a timeout and a command that cannot be spawned (126,
     127, or no process) are ``fail``.
   - **What it does.** An owed leg is recorded ``owed`` in ``builds``,
     files nothing, and is named in the sweep's output on every sweep that
     records it. A target with no ``owed_exit`` can never be owed.
   - **When it ages.** ``sweep.fresh`` warns for each leg whose
     consecutive owed outcomes, read back through the committed records on
     the branch, span more than ``cadence_days + grace_days``. It names the
     target, the leg and the date of its last pass, or "never passed". The
     warning never blocks; ``sweep.fresh`` is capped at ``warn`` (ADR-010
     D6).
   - **A pass clears it.** A leg's next ``pass`` ends its owed run. Nothing
     is stored outside the records.

.. dec:: The lint gate: a project-set commands.lint, findings read by path and line, blocking in touched files
   :id: DEC_ADR_041_D5
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_CORE_RULES, COMP_DOMAINS_PIPELINE, COMP_CMD_PIPELINE, COMP_ADAPTERS_BASE, COMP_ADAPTERS_DART, COMP_ADAPTERS_PYTHON, COMP_DATA_PROFILES

   Rulings :ref:`5 <adr-041-ruling-5>`, :ref:`16 <adr-041-ruling-16>` and
   :ref:`17 <adr-041-ruling-17>`.

   - **Armed.** As in D1: for each ecosystem whose ``commands.lint`` is
     set at the repository, store or user level, never by an adapter
     default. This follows ruling 8, as the user confirmed when the
     interview's answers were relayed.
   - **Recorded.** ``invariant pipeline lint [--ecosystem <eco>]`` runs
     each armed lint and appends ``{ecosystem, command, exit_code,
     findings, tree, note}`` to ``evidence["lint_runs"]``.
   - **Reading findings.** A new adapter question, ``lint_findings(stdout,
     stderr, root) -> list[LintFinding] | None``. ``LintFinding`` is
     ``{path, line, code, message}``, with ``path`` project-relative, and a
     finding outside the project is dropped.

     - ``dart`` and ``flutter`` read ``dart analyze``'s ``<severity> -
       <path>:<line>:<col> - <message> - <code>`` and ``flutter
       analyze``'s ``<severity> • <message> • <path>:<line>:<col> •
       <code>``.
     - ``python`` reads ruff's ``<path>:<line>:<col>: <code> <message>``.
     - Every other adapter, and any output a reader cannot account for,
       answers ``None``.
     - An empty list beside a non-zero exit is read as ``None``. A lint
       that failed and named nothing has not said where.
   - **The gate, ``lint.clean``.** It reads the latest lint run per armed
     ecosystem over the tree in hand:

     - With findings read, it fails on each finding in a file the change
       touches, naming path, line and code. Findings elsewhere are
       reported, never failed.
     - With findings ``None``, the exit status decides.
     - No run over the tree in hand fails as missing, with the fix line
       ``invariant pipeline lint``.
     - It is injected beside ``build.passes``, at the same level and with
       the same N/A rules (D1).
   - **This repository.** invariant sets ``commands.lint`` (``uv run ruff
     check .``), so its own landings will owe ``lint.clean``. Ruff's
     findings in untouched files stay reported only. A touched file
     carrying old findings must have them fixed, which is the Boy-Scout
     rule the review already applies by hand.
   - **The analyzer plugin.** A consuming app's own analyzer plugin runs
     inside ``flutter analyze``. Its findings are printed in the same
     format, so they reach ``lint.clean`` with no further engine support.
     The proof (D12) shows that on a sample plugin. Writing the plugin is
     the consumer's work (ruling 5).

.. dec:: Hazards read from the command: update-goldens and the explicit device
   :id: DEC_ADR_041_D6
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_ADAPTERS_BASE, COMP_ADAPTERS_DART, COMP_CORE_MANIFEST, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP

   Rulings :ref:`4 <adr-041-ruling-4>` (a) and (d), :ref:`15
   <adr-041-ruling-15>` and :ref:`17 <adr-041-ruling-17>`.

   - **The seam.** ``Hazard`` gains ``command: str | None``, a regex over
     the resolved command, beside ``detect`` over the output. ``matches``
     becomes ``matches(output, command)``. Every recorded run (test,
     coverage, build, lint, every sweep leg) passes its resolved command,
     so a hazard on the command marks the run exactly as an output hazard
     does. A test run carrying one fails ``test.all_pass``, a build run
     fails ``build.passes``, and a sweep leg reads ``fail``. Existing
     hazards keep ``command`` null and behave as before.
   - **A second seam for what a regex cannot read.** A command hazard that
     needs to read tokens is answered by
     ``Adapter.command_hazards(command) -> CommandReading``.
     ``CommandReading`` holds the live hazards and the notes, such as
     "cannot tell". It is asked beside the regex. *Design reading, ruled by* :ref:`ruling 18 <adr-041-ruling-18>`: a
     device flag is a question about arguments, and a regex over a shell
     line would misread quoting.
   - **(a) ``flutter_test.update_goldens``** (``FlutterAdapter``): the
     token ``--update-goldens`` in a resolved ``flutter test`` command.
     ``can_overstate`` is true, because the run passes by rewriting what
     it is compared against. Its source-code form, a line the change adds
     that sets ``autoUpdateGoldenFiles = true``, is a marker in D7.
   - **(d) ``flutter.no_explicit_device``** (``FlutterAdapter``):

     - For ``flutter test`` on a path under ``integration_test/``, for
       ``flutter drive`` and for ``flutter run``, it fires when the
       resolved command carries no ``-d`` or ``--device-id``.
     - ``flutter build`` names its target in its subcommand, and without
       one it fails (run), so a build is never this hazard.
     - A command led by anything but ``flutter`` (a script, a container
       or VM runner) is noted on the run as "cannot tell whether a device
       is named" and is not a hazard (ruling 15).
     - ``can_overstate`` is unset, so it takes the safe default, as
       ``xcode.destination_by_name_resolves_latest`` does: a run on an
       unchosen device describes something other than the thing under
       test.
   - **A declared device.** A target's ``device`` is a placeholder
     (``"{name}"``, from ``vars`` or ``discover``, so an identifier is
     discovered rather than written down). Validation refuses a target
     whose ``build`` or ``integration`` template does not contain it. That
     check reads the template, not the resolved command, so it holds
     through scripts too. A target with no ``device`` falls back to the
     adapter's reading.

.. dec:: Added markers: a markers engine on the pattern kind, counted per file and name against the merge base
   :id: DEC_ADR_041_D7
   :status: accepted
   :part_of: DEC_ADR_041
   :amends: DEC_ADR_012_D4
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_FINDINGS, COMP_CORE_RULES, COMP_ADAPTERS_BASE, COMP_ADAPTERS_DART, COMP_DOMAINS_GUIDELINES, COMP_DATA_SCAFFOLD

   Rulings :ref:`4 <adr-041-ruling-4>` (b), (c) and (a)'s source form,
   :ref:`10 <adr-041-ruling-10>`, :ref:`11 <adr-041-ruling-11>`,
   :ref:`12 <adr-041-ruling-12>` and :ref:`17 <adr-041-ruling-17>`.

   Ruling 12 clears an added marker through ``guidelines except`` with a
   path and a line fingerprint, so the markers are judged as guideline
   rules. That way the exception, its owner check, its signing route and
   its rendering are the ones every guideline already has. *Design reading, ruled by*
   :ref:`ruling 18 <adr-041-ruling-18>`: a hazard on a run cannot be excepted by path and line, and a
   new gate would need a second exception store.

   - **The engine.** The ``pattern`` kind gains ``engine: markers`` beside
     ``regex``. Its check names marker kinds: ``check: {kind: pattern,
     engine: markers, markers: [suppression]}``. An adapter offering
     ``markers`` in ``guideline_engines`` answers ``markers(relative,
     text) -> list[Marker] | None``. ``Marker`` is ``{kind, name, line}``.
     It is read through the adapter's own comment mask, so marker text
     inside a string never counts. ``None`` means unreadable.
     ``guidelines.ruleset_valid`` refuses a ``markers`` rule no configured
     adapter offers, as it refuses ``imports``.
   - **Dart's markers.**

     - ``suppression``: ``// ignore: a, b`` gives one marker per name;
       ``// ignore_for_file: a`` likewise.
     - ``coverage_ignore``: ``coverage:ignore-line``, ``ignore-start``,
       ``ignore-end`` and ``ignore-file``, each a name. ``ignore-line``
       counts because it is the same ``package:coverage`` family
       (a design reading, ruled by :ref:`ruling 18 <adr-041-ruling-18>`).
     - ``update_goldens``: ``autoUpdateGoldenFiles = true`` in code.
     - From an ``analysis_options.yaml``, read as YAML, it reads
       ``suppression`` markers: each ``analyzer: errors: <name>: ignore``,
       each ``linter: rules: <name>: false``, and each ``analyzer:
       exclude`` glob, named by the glob.
   - **Counting** (ruling 10). The evaluator in ``core/findings`` reads
     each changed file's markers in the tree and at the merge base. A new
     file is compared with nothing. Each ``(kind, name)`` whose count in
     that file rises is one finding per added occurrence. A finding is
     placed on the line of a marker that is new by fingerprint, so the
     exception's fingerprint names a real line. The consequences:

     - A move within a file adds nothing.
     - ``ignore: a`` to ``ignore: b`` adds ``b``.
     - A line moved to another file is added there.
     - A deleted file owes nothing.
     - An unreadable side, on either the tree or the base, is an
       unanswerable finding, never a pass.
   - **Set aside** (ruling 11): files under ``coverage_exclude`` or
     ``non_source``, and ``.dart`` files whose first non-blank line
     contains ``GENERATED CODE - DO NOT MODIFY BY HAND``. Each file set
     aside is named in the verdict, as the floor names its own.
   - **No baseline.** A finding describes the change, as a cochange one
     does (ADR-012 DN-4), so no baseline can hold it, and the old markers
     in the tree are never counted.
   - **Clearing** (ruling 12). A blocking finding is cleared only by
     removing the marker or by an exception the user rules: ``invariant
     guidelines except <rule> <path> --fingerprint <fp> --reason …``,
     which needs the user at a terminal or the user's signature. The
     rules are ``owner: user``, so an agent's ``na`` is refused at
     submission and no agent writes an exception.
   - **The rules.** Three rules, ``severity: blocker``, ``owner: user``,
     phases ``[review, landing]``. Their ids are the ruled hazard names:

     - ``dart.suppression_added`` (``markers: [suppression]``, over
       ``**/*.dart`` and ``**/analysis_options.yaml``)
     - ``dart.coverage_ignore_added`` (``[coverage_ignore]``, over
       ``**/*.dart``)
     - ``flutter_test.update_goldens`` (``[update_goldens]``, over
       ``**/*.dart``; it shares its id with D6's run hazard because it is
       the same defect)
   - **How they reach a project.** They ship in the scaffold's default
     ruleset as an ecosystem set (``data/scaffold``), offered by
     ``invariant guidelines adopt`` to a project declaring ``dart`` or
     ``flutter`` and rendered into its ruleset by that command, never by
     hand. ``guidelines.mechanical_clean`` judges them at the landing. A
     project with no ruleset is not judged, and ``doctor``'s guidelines
     row says so for a Dart project.
   - **This repository.** invariant declares no Dart ecosystem, so its
     ruleset is unchanged. No edit to ``docs/guidelines/ruleset.yaml`` is
     owed.

.. dec:: One Dart region reader: mask, executable text and the declaration reader; pub-workspace source areas
   :id: DEC_ADR_041_D8
   :status: accepted
   :part_of: DEC_ADR_041
   :amends: DEC_ADR_019_D7, DEC_ADR_012_D4
   :affects: COMP_ADAPTERS_DART

   Ruling :ref:`5 <adr-041-ruling-5>`, and IDEA_047 as folded in by
   ruling :ref:`6 <adr-041-ruling-6>`.

   - **The reader.** ``_dart_regions(text)`` returns ``(kind, start,
     end)`` regions covering the text (``code``, ``comments``,
     ``strings``) and whether it finished. It reads:

     - line comments, doc comments, and nested block comments;
     - single-, double- and triple-quoted strings, raw or not;
     - interpolation: ``$name`` is part of its string, and ``${ … }`` is a
       code region, read recursively, strings and braces inside it
       included.

     The answer is "not finished" for an unclosed comment or string, a
     newline in a single-line string, unbalanced braces in an
     interpolation, or interpolation nesting deeper than a fixed bound.
     *Design reading, ruled by* :ref:`ruling 18 <adr-041-ruling-18>`: the bound keeps a pathological file from costing
     unbounded work.
   - **One reader, three consumers.** ``lexical_mask`` (through
     ``masked``), ``executable_text`` (comments and blank lines dropped,
     strings kept) and ``carries_executable_code``'s reducer (``_dart_code``)
     all consume it, as ``_swift_regions`` serves Swift. They cannot
     disagree. A file the reader cannot finish answers ``None`` for each,
     which relaxes nothing (IDEA_047's trap).
   - **Offered.** ``guideline_engines`` becomes ``{mask, imports,
     markers}``. Each answers only for ``.dart`` (BUG_103).
   - **What follows.** A ``pattern`` rule with ``in: code``, ``comments``
     or ``strings`` is answered on ``.dart``, which is how a project writes
     its literal-style-value rule (ruling 5) under the ratchet it already
     has. A comment-only ``.dart`` edit is set aside by
     ``coverage.meets_floor`` and by a cochange ``executable`` trigger.
   - **Workspace source areas.** ``source_areas`` answers the
     subdirectories of ``lib/src/`` of the root package and of each member
     of a pub workspace (the root ``pubspec.yaml``'s ``workspace:`` list),
     never ``test`` or ``tool``. A root with no ``lib/src`` lists ``lib``.
     An unreadable ``pubspec.yaml`` answers ``None``.
   - **References.** Already built (ADR-032 increment 5). Conditional
     imports count every URI. Nothing changes.

.. dec:: Failing tests are named exactly, re-run through a selector the adapter builds, and a run's scope is read
   :id: DEC_ADR_041_D9
   :status: accepted
   :part_of: DEC_ADR_041
   :amends: DEC_ADR_019_D7
   :affects: COMP_ADAPTERS_BASE, COMP_ADAPTERS_DART, COMP_DOMAINS_SWEEP

   IDEA_046, as folded in by ruling :ref:`6 <adr-041-ruling-6>`.

   - **Identities.** ``failing_test_ids`` reads the reporter's ``Failing
     tests:`` list. Each entry ``<path>: <full name>`` becomes the
     identity ``<project-relative path>::<full name>``. An absolute path
     (``flutter test`` prints one) is made relative to the project root,
     and one outside the project gives ``None`` for the whole run. Several
     runs in one output are read together. A red run with no list answers
     ``None`` and is filed as ``suite:red``.
   - **Selectors.** A new adapter question, ``selector_for(test_id) -> str
     | None``. The base answer is ``shlex.quote(test_id)``, which is what
     the sweep does today, so no other adapter changes. Dart answers
     ``<path> --name <quoted '^' + escaped name + '$'>``: an anchored
     pattern, escaped by Dart's regex rules and quoted for the shell. It
     does not use ``--plain-name``, which is a substring (run). The sweep's
     re-run and every other caller use ``selector_for`` in place of their
     own quoting.
   - **When there is no selector.** ``selector_for`` answers ``None`` when
     ``commands.test_one``'s template does not lead with ``dart test`` or
     ``flutter test``, for example a script taking package folders. The
     re-run is then reported "could not be re-run alone" and the red is
     kept, as today.
   - **Scope.** ``test_scope_of`` reads the following:

     - narrowing: a positional path, ``--name``/``-n``,
       ``--plain-name``/``-N``, ``--tags``/``-t``, ``--exclude-tags``/``-x``
     - non-narrowing: ``--reporter``/``-r``, ``--coverage``,
       ``--coverage-path``, ``--concurrency``/``-j``, ``--no-pub``

     Only non-narrowing tokens make the run ``"full"``. Any narrowing token
     makes it ``"scoped"``. Anything unread is ``None``.
   - **Strictness.** ``expected_failures_are_strict`` keeps ``None``:
     ``package:test`` has no strict expected-failure marker.

.. dec:: The consumer's lint and style rules are the consumer's; this record proves the wiring
   :id: DEC_ADR_041_D10
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_ADAPTERS_DART

   Ruling :ref:`5 <adr-041-ruling-5>`.

   - invariant ships no style-value pattern and no analyzer plugin. A
     consuming project writes its own ``pattern`` rule (``in: code``, its
     view globs, its own literal patterns), and the ratchet baseline
     (ADR-012 D6) only shrinks.
   - The proof (D12) writes a sample pattern rule and a sample analyzer
     plugin in the throwaway app, and shows that each rejects a literal
     style value: the first through ``guidelines.mechanical_clean``, the
     second through ``lint.clean``.

.. dec:: Where each piece lives: host code and the pipeline plug-in; the patterns each new abstraction applies
   :id: DEC_ADR_041_D11
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_CORE_RULES, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP, COMP_ADAPTERS_BASE, COMP_CMD_PIPELINE, COMP_CLI_MAIN

   ``plugins.features-are-plugins`` and ``patterns.named-or-declined``.

   - **Layers.** The gates, the counting and the record fields are Entities
     (``core/``). Running builds, lints and legs is Use Cases
     (``domains/pipeline``, ``domains/sweep``). The readers are Interface
     Adapters (``adapters/``). Every new arrow points inward:

     - ``domains/sweep`` depends on ``domains/pipeline``'s seam and on
       ``core``.
     - ``core/rules`` reads evidence and calls adapter questions through
       the existing injection.
     - No adapter imports the engine.
   - **Plug-ins.** In this repository's map the plug-ins are command
     groups.

     - ``invariant pipeline build`` and ``invariant pipeline lint`` belong
       to plug-in ``pipeline``. Their handlers are written in the plug-in's
       home, ``src/invariant/cli/commands/pipeline/``, and reached through
       its entry from the composition root.
     - The rest of the group stays in ``cli/main.py`` until it moves, as
       backlog work.
     - ``sweep``'s CLI is unchanged.
     - Everything else is host code.
   - **Removal runs owed.** Every increment touches host code, so each
     owes ``empty``. Increments 1 and 2 also owe ``absent:pipeline`` and
     ``locked:pipeline``. ``invariant check plugins.removal_proven`` gives
     the engine's own list per increment.
   - **Patterns.**

     - The per-ecosystem readers (``lint_findings``, ``markers``,
       ``command_hazards``, ``selector_for``) are further strategies on the
       adapter seam (``patterns.rst#gof.strategy``), with base answers that
       claim nothing.
     - ``LintFinding``, ``Marker``, ``CommandReading`` and a target are
       value objects (``patterns.rst#domain.value-object``).
     - The ``markers`` engine is a predicate over a change, compared with
       its base (``patterns.rst#domain.specification``).
     - The region reader is a function, not an abstraction: none fits, and
       none is added.
   - **SOLID.**

     - Each new adapter question has one owner and one caller role, so no
       adapter stubs what it cannot answer beyond the base's "cannot tell"
       (interface segregation).
     - New ecosystems join by answering questions, never by a branch on an
       ecosystem's name in ``core`` (open/closed).
     - Every implementation keeps the three-valued contract, ``None``
       relaxing nothing (Liskov substitution).

.. dec:: The proof: a throwaway five-platform app outside the repository; the Windows and Linux legs owed
   :id: DEC_ADR_041_D12
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_ADAPTERS_DART

   Rulings :ref:`2 <adr-041-ruling-2>` and :ref:`7 <adr-041-ruling-7>`.

   - The proof runs on an app made by ``flutter create
     --platforms=ios,android,macos,windows,linux`` in a scratch directory
     outside the repository, with ``INVARIANT_HOME`` in that directory, so
     no real index or record is written. It uses the Flutter installed on
     this Mac.
   - For each gate and hazard, it shows the failing case and its fix:

     - ``build.passes`` (a broken build, then fixed);
     - ``lint.clean`` (the sample analyzer plugin's finding in a touched
       file);
     - the four hazards;
     - the three marker rules (an excepted marker, and a generated file
       set aside);
     - a literal style value rejected through the mask;
     - a comment-only ``.dart`` edit set aside;
     - the sweep's matrix with an integration red filed per target.
   - It runs the macOS, iOS and Android legs. The Windows and Linux legs
     are recorded **owed**: in the proof's sweep they are targets whose
     runner exits 75 until the consuming project provisions its container
     and VM (its own work item). IDEA_091 may close with those legs owed.
     The record says so, and the consumer's first real sweep proves them.

.. dec:: What the proof changed: an explicit gate command is written, an added marker blocks in standard and takes no override, and an analyzer plugin is reached through dart analyze
   :id: DEC_ADR_041_D13
   :status: accepted
   :part_of: DEC_ADR_041
   :amends: DEC_ADR_017_D5, DEC_ADR_012_D12, DEC_ADR_012_D4
   :affects: COMP_CORE_HOME, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_DATA_PROFILES, COMP_ADAPTERS_DART

   *Amended 2026-12-22 by* :need:`DEC_ADR_044_D4` (IDEA_096; its increment
   1, not built): the fix lines below come from that record's description of
   the routes, which asks ``guideline_override_refusal``. The two are built
   in either order.

   Rulings :ref:`19 <adr-041-ruling-19>`, :ref:`20 <adr-041-ruling-20>`,
   :ref:`21 <adr-041-ruling-21>` and :ref:`22 <adr-041-ruling-22>`, on what
   increment 7's proof found (:need:`DEC_ADR_041_I7`). Increment 8 builds
   this decision. Each point marked *design reading* is the record's
   reading of a ruling, for increment 8's design to confirm in the
   architecture docs before its code.

   - **An explicit gate command is written** (ruling 19, amending
     :need:`DEC_ADR_017_D5` for these keys only). The keys are
     ``commands.build`` and ``commands.lint``, and ``commands.<eco>.build``
     and ``commands.<eco>.lint`` for every further ecosystem: the keys
     whose provenance arms ``build.passes`` or ``lint.clean`` (ruling 8).

     - For these keys, "what the levels below resolve" counts only the
       configuration levels (the user's, a store's, the repository's). An
       adapter's default is not a level. So an explicit answer equal to the
       adapter's default is written at its level and arms the gate, through
       ``init`` and through ``configure`` alike.
     - An answer equal to what a configuration level below already sets
       still writes nothing at its level, and one at a level that sets the
       key still removes it there, as D5 has it: the gate stays armed from
       below.
     - What is explicit (*design reading*): an answer given through
       ``--set``, or typed at the question. For these keys the question
       shows the adapter's default as a hint, never as the pre-filled
       answer, so an empty answer, and a run that may not ask, leave the
       key unset and the gate unarmed. The questionnaire's review says,
       beside each such answer, whether it arms the gate.
     - Clearing is unchanged: a cleared answer removes the key, and the
       gate is N/A again.
     - Every other key keeps ruling 4 of ADR-017 as it is.
   - **An added marker blocks in standard** (ruling 20, amending
     :need:`DEC_ADR_012_D12`'s default levels for these findings only).

     - A new registered rule, the mechanical twin of
       ``guidelines.blocking_verdicts`` (:need:`DEC_ADR_032_D7`), rides the
       landing entry beside it, at ``block`` in ``standard`` and
       ``strict`` and ``warn`` in ``loose``. Its name is
       ``guidelines.blocking_markers`` (*design reading*).
     - It fails on each new or unanswerable finding of a ``blocker`` rule
       of the ``markers`` engine in the change, unless a user-ruled
       exception covers its line fingerprint or its path. It reads the same
       evaluation ``guidelines.mechanical_clean`` reads, so the two cannot
       disagree on what was added.
     - ``guidelines.mechanical_clean`` keeps its levels and still reports
       these findings beside its own. Its other findings, the cochange
       kind's among them, are unchanged (*design reading*: the ruling
       names the ``markers`` engine).
     - A ``warn`` rule's findings never block, as for every guideline, so
       a rule the user loosened to ``warn`` reports only.
   - **No override for an added marker** (ruling 21, amending
     :need:`DEC_ADR_012_D12` and the override by guideline id built under
     :need:`DEC_ADR_012_D4` for these rules only).

     - ``invariant override <rule>`` naming a rule of the ``markers``
       engine is refused, and nothing is held. The refusal names the routes
       below. An override naming the twin rule is refused the same way,
       since it holds nothing but those findings (*design reading*). A
       grant naming ``guidelines.mechanical_clean`` passes nothing the twin
       reads.
     - The verdict's fix lines, on both gates, offer only:

       - remove the marker;
       - ``invariant guidelines except <rule> <path> --fingerprint <fp>``
         for the line, or ``guidelines except`` over a path (a glob where
         the command takes one);
       - where the rule itself is wrong, ``invariant guidelines loosen
         <rule>`` or ``invariant guidelines retire <rule>``.

       Each is the user's, given at a terminal or signed (``--to
       <signer>``, ADR-037). Each is recorded in the ruleset, so it stays
       visible and can be undone.
     - A forced advance stays the user's emergency route past any gate,
       unchanged.
   - **An analyzer plugin is reached through dart analyze** (ruling 22,
     refining :ref:`ruling 5 <adr-041-ruling-5>` and D5's analyzer-plugin
     point). A project whose ``analysis_options.yaml`` enables an analyzer
     plugin sets ``commands.lint`` to ``dart analyze``. The architecture
     docs' lint gate says so, beside the ``flutter`` adapter's default.
     ``flutter analyze`` on Flutter 3.47.9 ends before a plugin answers (the
     proof's reading). No hazard is added, and D5's readers are unchanged:
     ``dart analyze`` prints the line format they already read for both
     tools.
   - **Where it lives.** The write rule is host code beside the
     questionnaire (``core/home``), used by ``init`` and ``configure``. The
     twin rule, its levels and the override refusal are Entities
     (``core/rules``, ``core/guidelines``) and data (``data/profiles``).
     Every new arrow points inward. No new abstraction: the twin is one
     more registered rule over an existing evaluation, and the refusal is
     one more case of ``guideline_override_refusal``; no pattern applies
     (``patterns.named-or-declined``). The removal runs are the engine's
     list (``invariant check plugins.removal_proven``): ``empty`` for host
     code, and ``absent:`` and ``locked:`` of the ``init`` or
     ``configure`` plug-in where the change touches its home.
   - **This repository.** invariant declares no Dart ecosystem, so no
     ``markers`` rule is in its ruleset and the twin is N/A here. Its
     ``commands.lint`` is already written at its repository level. No edit
     to ``docs/guidelines/ruleset.yaml`` is owed.

Consequences
------------

- A project that sets ``commands.build`` or ``commands.lint`` in its own
  configuration gains a landing gate for each. A project relying on an
  adapter default does not. From increment 8, an explicit answer equal to
  the adapter's default is written too, so it arms the gate (D13).
- A ``targets`` block puts a matrix on every sweep. Its reds are filed per
  target and leg, and an owed leg stays visible until it passes.
- On ``.dart``, guideline rules can read code, comments and strings. A
  comment-only edit owes no coverage. Added suppressions, coverage ignores
  and golden rewrites block at the landing in a project that adopts the
  Dart rules: under ``strict`` from increment 6, and under ``standard``
  too from increment 8, with no override (D13).
- invariant's own landings owe ``lint.clean`` from increment 2. Old ruff
  findings in untouched files are reported, and those in a touched file
  must be fixed.
- **Limit.** A runner wrapped in a script hides its arguments. Hazard (d)
  then holds only through a declared ``device``. Hazard (a)'s command form
  sees only a ``--update-goldens`` that the resolved command carries.
- **Limit.** The markers engine reads Dart and ``analysis_options.yaml``.
  Other ecosystems' suppressions (``# noqa``, ``// swiftlint:disable``) are
  not read until their adapters offer ``markers``.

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

As built: increment 1 (2026-12-08)
----------------------------------

D1 and D2's timeout, as the architecture docs describe them (``manifest.rst``,
"The build gate"; ``state_model.rst``, the pipeline domain's build runs;
``cli.rst``, ``pipeline build`` and ``doctor``'s ``commands.build`` row;
``overview.rst``, ``core/builds``, ``cli/commands/pipeline`` and the
components they change). Where the build settles what the text left open:

.. dec:: ADR-041 increment 1 as built: the build gate, armed by provenance, recorded per ecosystem, held at the landing of the lanes that land code
   :id: DEC_ADR_041_I1
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_CORE_BUILDS, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_DOMAINS_PIPELINE, COMP_CMD_PIPELINE, COMP_CLI_PIPELINE, COMP_CLI_MAIN, COMP_DATA_PROFILES

   Every item below is a *design reading*; none changes a ruling.

   - **Armed by provenance.** ``Manifest.set_by_configuration(dotted)``
     answers whether a value's provenance is a configuration level, the
     user's, a store's or the repository's (``CONFIG_LEVELS``: ``user:``,
     ``store:``, ``repo:``); ``default``, ``adapter:<eco>``, ``profile:``
     and ``env:`` are not. ``core/builds.arming(manifest, name)`` answers
     one ``Arming`` per declared ecosystem (``patterns.rst#domain.value-object``):
     its key (``command_key``), its template, its provenance and whether it
     is armed, which is a non-empty template set at a configuration level.
     It is asked by command name, so increment 2's lint gate arms the same
     way.
   - **One module owns the record.** ``core/builds`` (Entities) writes and
     reads ``evidence["build_runs"]``: ``build_record`` builds the entry D1
     fixes, and ``build_answer`` reads the latest run of an ecosystem over
     the tree in hand (signed before and after it, the two equal and equal
     to the tree now, as a fitness run is read), answering ``pass``,
     ``fail`` or ``missing`` with a note (``BuildAnswer``, a value object).
     The writer, ``domains/pipeline``, and the reader, ``core/rules``,
     share one shape.
   - **The run.** ``PipelineDomain.run_builds`` runs each armed ecosystem's
     build, one after another, each recorded under the record's lock as it
     ends. ``passed`` is exit 0 within the bound. A run past
     ``methodology.gates.build_timeout`` has ``exit_code`` null,
     ``timed_out`` true and a note naming the bound. A command that cannot
     be started is red, ``exit_code`` null, the reason in ``note``. A red
     run's note is the last line it printed, at most 200 characters.
     ``hazards`` are the ecosystem adapter's output hazards that match what
     the run printed, the reading a test run already takes. ``--ecosystem``
     naming an ecosystem the project does not declare, or one not armed, is
     refused and nothing runs. With nothing armed the command runs and
     records nothing and says why, exit 0; it exits 1 when a build it
     recorded is red.
   - **Outside the code.** D1's "the docs project, the declared stores and
     the records" is every path a record key of the manifest holds
     (``RECORD_PATH_KEYS``: the docs, the backlog, the guidelines records,
     memory, reports, sweeps and the queue) and the docs project's source
     directory. Every other path is code: the manifest, a test, a
     ``pubspec.yaml``, a platform folder, a build script.
   - **The lanes that land code.** D1 names ``tdd``, ``bugfix``, ``chore``
     and ``spec-first``, never ``docs`` or ``docs-project``, and
     ``docs-project`` also carries ``test.all_pass`` at its landing. So
     ``core/machines.lands_code`` asks two things of a lane: its landing
     state's entry carries ``test.all_pass``, and it has a work state, one
     with none of the ``design``, ``review``, ``landing`` and ``abandon``
     roles. ``docs`` and ``docs-project`` write in their design state and
     have none. It is read by role, so no machine file names the gate, and
     a project's own lane is read the same way.
   - **Doctor.** ``command_needs`` reads ``build.passes`` as a gate on
     ``commands.build`` (``command_of_gate``), so the row names the lanes
     whose landing reads it from the same assembly the test and coverage
     rows read, and passes whether or not a build is armed.
   - **The handler is the pipeline plug-in's.** ``cli/commands/pipeline``
     holds ``pipeline build``'s handler behind its entry, ``__init__``. The
     host names no SDK surface, so the plug-in imports no host code: the
     composition root injects the domain's runner, the reason nothing is
     armed and the output function
     (``patterns.rst#enterprise.dependency-injection``), and imports the
     entry only inside ``cmd_pipeline_build``, so a build without the
     plug-in imports none of it.
   - **Not in this increment:** the cadence (``build.passes`` is not
     schedulable until increment 3), ``Hazard.command`` and
     ``command_hazards`` (increment 6), the lint gate (increment 2).

As built: increment 2 (2026-12-08)
----------------------------------

D5, as the architecture docs describe it (``manifest.rst``, "The lint gate";
``state_model.rst``, the pipeline domain's lint runs; ``cli.rst``, ``pipeline
lint`` and ``doctor``'s ``commands.lint`` row; ``overview.rst``,
``core/lints``, the adapters' ``lint_findings`` and the components they
change). Where the build settles what the text left open:

.. dec:: ADR-041 increment 2 as built: the lint gate, armed by provenance, its findings read by path and line from what the tool prints, blocking only in touched files
   :id: DEC_ADR_041_I2
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_CORE_LINTS, COMP_CORE_BUILDS, COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_DOMAINS_PIPELINE, COMP_ADAPTERS_BASE, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_DART, COMP_CMD_PIPELINE, COMP_CLI_PIPELINE, COMP_CLI_MAIN, COMP_DATA_PROFILES

   Every item below is a *design reading*; none changes a ruling.

   - **Armed as the build is.** ``core/builds.arming(manifest, "lint")``,
     the reading increment 1 built to be asked by name: a declared
     ecosystem's lint is armed where a configuration level sets its
     ``commands.lint`` (``commands.<eco>.lint``). ``unarmed_reason`` names
     the command it reads, so the lint's reason says "no lint is armed".
   - **One module owns the lint record.** ``core/lints`` (Entities) writes
     ``evidence["lint_runs"]`` (``lint_record``: exactly D5's ``{ecosystem,
     command, exit_code, findings, tree, note}``) and reads it
     (``lint_answer``, a ``LintAnswer`` value object,
     ``patterns.rst#domain.value-object``: ``pass``, ``fail`` or ``missing``,
     the findings that block and those only reported). A run is over the
     tree in hand by the build's own test (``core/builds.over_tree``, made
     public for it). Findings are recorded as plain mappings, ``{path, line,
     code, message}``, so the engine reads them without importing the
     adapter's ``LintFinding``.
   - **An empty list beside a non-zero exit.** The reader cannot see the
     exit status, so ``lint_record`` applies D5's rule as it writes: an
     empty list from a run that exited non-zero, or could not start, is
     recorded as ``findings: null``.
   - **Where ``LintFinding`` lives.** In ``adapters/base`` beside
     ``Reference``, since no adapter imports the engine (D11). The base's
     ``lint_findings`` answers ``None``; ``placed_findings`` is the one
     place a printed path is placed: an absolute path inside the project is
     made relative, one outside it is dropped, as is a relative one that
     climbs out of it; a relative path is read against the project root,
     where the lint runs, and one naming no file there makes the whole
     reading ``None``. A lint run from a subfolder prints paths relative to
     it, and placing them at the root would pass a finding in a touched file.
   - **What a reader reads.** Each reader reads the findings from the
     standard output, where ruff, ``dart analyze`` and ``flutter analyze``
     print them, and must account for every non-blank line there: a finding
     or a line the tool is known to print (a progress line, a summary, ruff's
     source context, help and separators). Any other line answers ``None``.
     The standard error is not read for findings: it carries the runner's
     and the tool's own messages (``uv``'s environment lines, ``flutter
     analyze``'s closing count). A tool that stops before linting prints no
     finding and exits non-zero, which is recorded ``null`` above.
   - **Ruff's two formats.** Ruff 0.16 prints its ``full`` format by
     default (run on this repository): a header ``<code> [*] <message>``, an
     arrow line, ``--> <path>:<line>:<col>``, then the source in a numbered
     gutter, ``help:`` lines and diff separators. The python reader accounts
     for it and for the ``concise`` one-liner D5 names
     (``adapters/python_lint``), so this repository's
     ``commands.lint`` (``uv run ruff check .``) stays as it is. A header ruff
     gives no rule code (``invalid-syntax``) is a line the reader cannot
     account for, so a syntax error falls back to the exit status.
   - **Dart and flutter read both formats.** The format is the tool's, not
     the ecosystem's, and a Flutter project may lint with ``dart analyze``,
     so ``DartAdapter.lint_findings``, which ``FlutterAdapter`` inherits,
     reads both lines D5 names (``adapters/dart_lint``), the severities ``error``, ``warning``,
     ``info``, ``lint`` and ``hint`` with their padding, the ``Analyzing
     ...`` line and the counts. ``--format=machine`` is not read.
   - **No bound.** A lint has no timeout: D2's ``build_timeout`` is the
     build's, and none was ruled for the lint. A lint that cannot start is
     recorded with ``exit_code`` and ``findings`` null and the reason as its
     note, so the exit status fails it.
   - **The gate.** ``lint.clean`` takes ``build.passes``'s N/A by the same
     code (``_code_change`` in ``core/rules``): nothing armed, a change
     touching nothing, and one whose every touched file lies outside the
     code. Each armed ecosystem is answered on its own. A finding fails
     where its path is a file the change touches in the tree in hand; every
     other finding is named in the clean verdict's detail as reported. With
     several ecosystems the fix names each one,
     ``invariant pipeline lint --ecosystem <eco>``.
   - **Injected beside the build.** ``core/machines.LINT_GATES`` puts
     ``lint.clean`` on the landing entry of the lanes ``lands_code`` names,
     next to ``build.passes``; ``command_of_gate`` reads it as a gate on
     ``commands.lint``, so ``command_needs`` names its lanes.
   - **Doctor.** One row function, ``armed_command_row``, answers both the
     ``commands.build`` and the ``commands.lint`` rows by command name and
     gate, so the lint row is the build row's reading.
   - **The handler is the pipeline plug-in's.** ``cli/commands/pipeline/lint``
     beside ``build``, behind the same entry: the composition root injects
     the domain's ``run_lints``, the reason nothing is armed and ``emit``,
     and imports the entry only inside ``cmd_pipeline_lint``. The command
     exits 1 when a lint it recorded exited non-zero or could not start, as
     the tool did; ``lint.clean`` judges the findings against the change.
   - **This repository.** Its ``commands.lint`` is set at the repository
     level (``repo:.claude/invariant.yaml``), so python is armed and every
     landing of a lane that lands code owes a ruff run over the tree in
     hand. Ruff's findings in files the change does not touch are reported
     only; a touched file must be clean.
   - **Not in this increment:** ``Hazard.command`` and the hazards a lint run
     could carry (increment 6); the proof's sample analyzer plugin
     (increment 7).

As built: increment 3 (2026-12-08)
----------------------------------

D3, D4 and D2's cadence, as the architecture docs describe them
(``manifest.rst``, "The targets block" and "A sweep cadence";
``state_model.rst``, the sweep domain's target matrix, its record's
``builds`` and freshness; ``cli.rst``, ``sweep run``'s output and
``sweep.fresh``; ``overview.rst``, ``core/manifest``, ``core/sweep``,
``core/rules`` and ``domains/sweep``). Where the build settles what the text
left open:

.. dec:: ADR-041 increment 3 as built: the targets block read by the manifest, each leg run alone by the sweep and recorded in builds, reds filed per target and leg, owed legs aged by sweep.fresh, and build.passes schedulable
   :id: DEC_ADR_041_I3
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_CORE_MANIFEST, COMP_CORE_SWEEP, COMP_CORE_RULES, COMP_DOMAINS_SWEEP, COMP_CMD_SWEEP, COMP_CLI_MAIN

   Every item below is a *design reading*; none changes a ruling.

   - **The manifest owns the block.** ``targets`` is configuration, read
     where every other key is: ``core/manifest`` refuses it at load
     (``_validate_targets``), answers the declared targets in their written
     order (``Manifest.targets``, each a ``Target``,
     ``patterns.rst#domain.value-object``) and fills a leg's template as
     ``command_for`` fills a command (``Manifest.target_command(target, leg,
     **extra)``: ``vars``, ``discover``, then ``{result_bundle}``). No module
     is added. An empty ``targets: {}`` declares no matrix.
   - **What load refuses.** Beyond D3's list (unknown keys, an id not
     ``[a-z][a-z0-9_-]*``, an undeclared ``ecosystem``, ``owed_exit`` 0 or
     outside 1 to 255, a timeout that is not a positive number, both legs
     null): a ``targets`` or target body that is not a mapping, a leg that is
     neither a non-empty string nor null, an ``ecosystem`` that is not a
     string, a boolean ``owed_exit`` or ``timeout``, a template placeholder
     that neither ``vars``, ``discover`` nor ``result_bundle`` fills (as a
     step's ``run`` is refused, ADR-021 D1), and ``owed_exit`` 126 or 127.
     Those two are the shell's "cannot execute" and "not found", which D4
     rules red, so a target declaring either could never be owed by its own
     runner and would read a spawn failure as owed.
   - **The device is only loaded.** ``device`` is accepted as a string or
     null, and nothing else reads it yet. Refusing a template that does not
     use the declared placeholder, and the adapter's reading of the resolved
     command, are increment 6 (D6).
   - **A leg's outcome is one function.** ``core/sweep.leg_outcome``: no exit
     status (a timeout, a command that could not be formed or started) is
     ``fail``; the target's ``owed_exit`` is ``owed`` before anything else;
     exit 0 is ``pass`` only when the leg's reading trusts it, else
     ``fail``. A build leg is trusted when its ecosystem's adapter finds no
     output hazard in what it printed, the reading increment 1's build takes.
     An integration leg is trusted when ``read_run`` passed it with no hazard
     and a count other than zero (``TestResult.trustworthy``): an adapter
     that cannot count (``total`` null) is not read as zero, as the removal
     matrix reads one. The two readings are strategies
     (``patterns.rst#gof.strategy``) in a table keyed by leg in
     ``domains/sweep`` (``_LEG_READINGS``), not a branch on the leg.
   - **Which entries.** A leg the target leaves null has no entry. Entries
     follow the targets' order, each target's build before its integration.
     ``failing`` holds the adapter's ``failing_test_ids`` for an integration
     leg recorded ``fail`` after it ran to an exit, and is null on every
     other entry.
   - **The adapter is injected.** A target of the primary ecosystem is read
     by the sweep's own adapter. A further ecosystem's adapter comes from an
     ecosystem-to-adapter callable, ``adapter_for``, that the composition root
     injects into ``SweepDomain`` (``cli/main``'s ``Context.sweeps``), as it
     injects the runner (``patterns.rst#enterprise.dependency-injection``). It
     is asked once per ecosystem per sweep. The sweep domain looks up no
     concrete adapter for a target itself; its default, for a caller that
     injects none, is the registry lookup the primary adapter already used.
   - **The diff.** ``core/sweep.diff`` takes the matrix's red keys beside the
     removal matrix's. Against a last sweep whose ``builds`` is null they are
     unbaselined: reported, never filed. A leg recorded ``owed`` or
     ``unfilled`` now was not judged, so its key is neither still broken nor
     recovered: an item filed for its last red is not reported recovered by
     a sweep that could not run the leg.
   - **The items.** ``build:<target>`` and ``integration:<target>`` are filed
     through the same dedup as every key, titled "Sweep: target <t>'s <leg>
     leg fails". The body says why: the exit status, the bound it ran past,
     why it could not start or be formed, that it executed nothing, or the
     hazard it carried, then the failing test names where the adapter read
     them. Each kind of key's title and body now comes from a describer
     chosen by the key's prefix (``_DESCRIBERS``, strategies,
     ``patterns.rst#gof.strategy``), and each kind's "reported, not filed"
     note from a table of data (``_UNBASELINED``, no pattern: it is a lookup
     of text, not behaviour). So the legs joined as two entries rather than
     two more branches (a Boy-Scout refactor of the touched ``_describe``).
     ``_Telling`` is the strategies' shared, immutable context (the sweep's
     context, the settled reds, and the opening and closing lines of every
     body), a value object (``patterns.rst#domain.value-object``).
   - **The output.** ``sweep run``'s existing handler (``_sweep_lines``)
     counts the matrix's legs by outcome, names each owed leg on a line of
     its own (``owed  build:<target>``) on every sweep that records one, and
     names an unbaselined leg "red, no previous matrix", as a removal run's.
     ``--json`` carries the record, ``builds`` included.
   - **Ageing.** ``core/sweep.owed_legs`` reads the records committed on the
     branch: for each leg the latest record holds ``owed``, it walks back by
     ``seq`` while the leg stays owed. Any other outcome, a record with no
     ``builds`` and a record without that leg end the run. The run's age is
     from its first record's ``ran_on`` to today. Walking further back, the
     latest ``pass`` names the date it last passed, else "never passed".
     ``sweep.fresh`` warns for each run older than ``cadence_days +
     grace_days``. Like the rest of ``sweep.fresh``, it answers only under a
     cadence: with none it is N/A, whatever the matrix holds.
   - **One warning.** ``sweep.fresh`` joins every reason it finds, a missing
     removal matrix, a null ``builds`` where targets are declared and each
     aged owed leg, into one ``warn`` verdict; an overdue or missing sweep
     still answers alone.
   - **The schedule's refusal.** ``build.passes`` in
     ``methodology.gates.schedule.gates`` is refused when no declared target
     carries a ``build``, or when an ecosystem whose build is armed (D1) has
     no target of its ecosystem carrying one. A project arming nothing may
     schedule it over a matrix that holds builds.
   - **Scheduled, per change.** ``build.passes`` keeps its N/A for nothing
     armed and for a change outside the code. Otherwise, unless the change
     touches ``held_paths``, it is N/A naming the cadence and the last sweep
     on the base branch ("the build is on the sweep cadence (every <n>
     day(s), ...), last swept <date> (sweep <seq>)", or "no sweep recorded
     yet"). A change touching a held path is judged as before, and one whose
     changed set cannot be read fails, as a scheduled ``test.all_pass``
     does.
   - **Not in this increment:** the ``device`` check at load,
     ``Hazard.command`` and ``command_hazards`` (increment 6), and
     ``selector_for`` (increment 5).

As built: increment 4 (2026-12-09)
----------------------------------

D8, as the architecture docs describe it (``overview.rst``, the adapters'
``source_areas``, the table of which adapters mask and read imports, and
``adapters/dart``; ``manifest.rst``, the Dart and Flutter adapter). Where the
build settles what the text left open:

.. dec:: ADR-041 increment 4 as built: one Dart region reader behind the mask, the executable text and the declaration reader, mask offered for .dart, and source areas read from a pub workspace
   :id: DEC_ADR_041_I4
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_ADAPTERS_DART

   Every item below is a *design reading*; none changes a ruling.

   - **One reader, in the adapter.** ``_dart_regions(text)`` lives in
     ``adapters/dart`` beside its three consumers, as ``_swift_regions``
     lives in ``adapters/swift_xcode``, so no module and no arrow is added.
     It answers ``(regions, finished)``: ``(kind, start, end)`` offsets that
     cover the text, the kinds ``code``, ``comments`` and ``strings``,
     adjacent code joined, as are adjacent strings, and empty regions
     dropped. Each comment stays its own region, so a line comment's text is
     read from its start. A text it
     cannot finish is still covered: the rest is read as the kind open where
     it stopped, as Swift's reader does.
   - **Where an interpolation sits.** ``$name`` is part of its string. D8's
     "``${ … }`` is a code region" is read with its delimiters: ``${``, the
     expression and the ``}`` that balances it are code, and inside it
     comments, strings and braces are read as they are at the top level. So
     ``'a ${"b ${'c'}"} d'`` is nine regions, in order (a space a string
     keeps is shown as ``␣``):

     .. code:: text

        strings  'a␣
        code     ${
        strings  "b␣
        code     ${
        strings  'c'
        code     }
        strings  "
        code     }
        strings  ␣d'

     A rule ``in: code`` reads an interpolated expression; one ``in:
     strings`` reads the literal text around it.
   - **Strings.** A backslash takes the next character, so ``\'`` never
     closes a string and ``\$`` never interpolates. A raw string (``r``
     before any of the four quotes) has neither escapes nor interpolation;
     the ``r`` is a prefix only where it does not end an identifier. A
     newline is allowed only in a triple-quoted string.
   - **The bound.** ``_MAX_INTERPOLATION_DEPTH`` is 16: a string inside 16
     nested interpolations is read, one more answers "not finished". Each
     level is two frames of the reader's recursion, so the bound also keeps
     it far from the interpreter's recursion limit. The reader reads each
     character once, so its work is linear in the text below the bound.
   - **The executable text.** Comments go, each leaving a separator, the
     whitespace of the code between strings is collapsed, every string is
     kept verbatim, and the pieces are joined by single spaces. A comment
     edit, a re-indent or a reflowed line compares equal; a changed literal,
     even only its spacing, does not. That is narrower than Swift's reduction,
     which collapses whitespace inside literals too: reducing too little is
     the safe direction (ADR-012 DN-10). A cochange ``executable`` trigger
     and the ``no_executable_change`` N/A condition read the same answer, so
     a comment-only ``.dart`` edit is set aside by each as by
     ``coverage.meets_floor``.
   - **The declaration reader.** ``_dart_code`` reads the regions: each
     comment becomes a space, each piece of a string ``''``, and code,
     interpolation delimiters included, is kept. It used to answer "cannot
     tell" for any ``${``, because it could not read one; now it can, and
     the braces an interpolation leaves in the reduced text keep any file
     holding one from being claimed inert, so no file's answer moves from
     "cannot tell" to "inert". ``// coverage:ignore-file`` is still read from
     line comments only.
   - **Offered: mask and imports; markers in increment 6.**
     ``guideline_engines`` is ``{mask, imports}``. D8 lists ``markers`` too,
     but the ``markers`` engine and the adapter's ``markers`` answer are
     increment 6 (D7). ``guidelines.ruleset_valid`` knows only the ``regex``
     pattern engine, and offering ``markers`` before any adapter can answer
     it would claim a reading nobody can ask for and the adapter cannot give.
     It joins the set with its answer. Each answer is for ``.dart`` only
     (BUG_103).
   - **Workspace source areas.** The packages are the root package and each
     member its ``pubspec.yaml``'s ``workspace:`` list names, a path relative
     to the listing package. A member that is itself a workspace has its
     members read the same way, as pub nests them. An entry holding a glob
     character is expanded to the folders it matches that hold a
     ``pubspec.yaml``. A member under a ``test``, ``integration_test``,
     ``test_driver``, ``tool`` or dot folder is not read. Each package
     answers each subdirectory of its ``lib/src/`` holding a ``.dart``
     file, and where it has none (no ``lib/src``, or one holding only files)
     its ``lib``, when that holds a ``.dart`` file. "A root with no
     ``lib/src`` lists ``lib``" is read as covering a ``lib/src`` with no
     subdirectory, so a package is never left without an area for want of
     one. The answer is ``None`` for any ``pubspec.yaml`` read that does not
     yield a mapping (missing, unreadable, not YAML), for a ``workspace``
     that is not a list of strings, for a plain entry naming no folder with a
     ``pubspec.yaml``, and for an entry that is absolute or climbs out of the
     project. ``tracked`` is not read: the layout answers. ``FlutterAdapter``
     inherits all of it.
   - **The tests.** ``tests/test_adapters_dart.py`` holds the reader and its
     consumers: nested comments, raw and triple strings, interpolation read
     and unfinished (the nested case above among them), the bound, and the
     workspace areas never naming ``test``. ``tests/test_adr_041_dart_regions.py``
     holds the deliverable through the engine: a ``pattern`` rule ``in:
     comments`` and ``in: strings`` against the same text in a comment and a
     string, a comment-only ``.dart`` edit set aside by
     ``coverage.meets_floor`` and by a cochange ``executable`` trigger, and a
     code edit held by both. ``tests/test_guidelines_kinds.py`` shows
     ``guidelines.ruleset_valid`` accepting a masked ``pattern`` rule in a
     project whose only ecosystem is ``dart`` or ``flutter``.
   - **Not in this increment:** the ``markers`` engine and Dart's markers
     (increment 6), the proof's sample style rule (increment 7).

As built: increment 5 (2026-12-09)
----------------------------------

D9, as the architecture docs describe it (``manifest.rst``, the adapter
interface, ``selector_for`` and the Dart and Flutter adapter;
``overview.rst``, ``adapters/base``, ``adapters/dart`` and ``domains/sweep``;
``state_model.rst`` and ``cli.rst``, the sweep's re-run of a new red). Where
the build settles what the text left open:

.. dec:: ADR-041 increment 5 as built: Dart's failing tests named by project-relative path and full name, re-run through an anchored selector the adapter builds from the test_one template, and a dart test run's scope read
   :id: DEC_ADR_041_I5
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_ADAPTERS_BASE, COMP_ADAPTERS_DART, COMP_ADAPTERS_PYTHON, COMP_ADAPTERS_SWIFT_XCODE, COMP_DOMAINS_SWEEP

   Every item below is a *design reading*; none changes a ruling.

   - **The template reaches ``selector_for`` as an argument.** D9 writes
     ``selector_for(test_id)``. Dart's answer depends on the project's
     ``commands.test_one`` template, and an adapter imports nothing from the
     engine (D11), so the caller hands it in, as ``lint_findings`` is handed
     the root: ``selector_for(test_id, template) -> str | None``, where
     ``template`` is the unresolved template of the adapter's own ecosystem
     (``Manifest.command_template("test_one", <ecosystem>)``), or ``None``
     where none is set. The base ignores it and answers
     ``shlex.quote(test_id)``, what the sweep did before, so no other
     adapter changes. The question has one caller role, the sweep's re-run
     of a new red, and keeps the three-valued contract: a selector, or
     ``None`` for "this identity cannot be re-run alone through this
     template" (``patterns.rst#gof.strategy``, as D11 names it).
   - **What "leads with" reads.** The template's first two shell words are
     ``dart test`` or ``flutter test``. Both adapters accept both runners:
     the selector's shape is the tool's, and a Flutter project may run
     ``dart test``, as I2 read the analyzers. A template led by anything
     else (a script, a wrapper such as ``fvm``, an environment assignment)
     or one that cannot be read as shell words answers ``None``, and the
     sweep notes "could not be re-run alone; kept as red", as it always has
     for a red with no re-run.
   - **The selector.** ``<path> --name <pattern>``, each shell-quoted,
     the pattern ``^`` + the full name + ``$``, where each character of
     Dart's regular-expression syntax (``\ ^ $ . * + ? ( ) [ ] { } |``)
     takes a backslash and nothing else does: an escape on a letter or a
     digit changes its meaning (``\d``). The identity is cut at its first
     ``.dart::``, so a name holding ``::`` keeps it; an identity of any other
     shape answers ``None``.
   - **The root reaches the reader.** ``failing_test_ids`` gains a
     keyword-only ``root``, the project root the run ran in, as
     ``lint_findings`` has one. The sweep passes it for the suite and for an
     integration leg. ``python`` and ``swift_xcode`` accept it and read
     nothing from it. Dart with no root places nothing: a list it reads then
     answers ``None``.
   - **One placing of a printed path.** ``placed_path(raw, root)`` in
     ``adapters/base`` is now the one function that places a path a tool
     printed: an absolute path inside the root, as given or as resolved, is
     made relative; one outside it, and a relative one that climbs out,
     answer ``None``; a relative one is read against the root.
     ``placed_findings`` (I2) now calls it and keeps its own rules (a
     finding outside is dropped, one naming no file makes the reading
     ``None``). For a failing test, a path outside the project makes the
     whole run ``None`` (D9), and so does a path naming no file under the
     root, for I2's reason: a run started in a package folder prints paths
     relative to that folder, and an identity spelled against the wrong
     folder re-runs nothing.
   - **The list.** Each ``Failing tests:`` line opens a list, read line by
     line while the lines are indented. Each must be ``<path>.dart: <full
     name>``, the path up to the first ``.dart:`` followed by a space, or the
     whole reading is ``None``. Every list in the output is read, in order,
     a repeated identity once. With no list, the answer is ``[]`` only
     where the reporter's closing lines were read and none counts a failure
     (a green run names no failing test); otherwise ``None``, which a red
     run files as ``suite:red``. Terminal colour codes are dropped first.
   - **The scope.** After the template, ``test_scope_of`` reads each token:

     - narrowing, so ``"scoped"``: a bare word that is not the value of the
       option before it, and ``--name``, ``--plain-name``, ``--tags``,
       ``--exclude-tags`` and their short forms ``-n``, ``-N``, ``-t``,
       ``-x``, with the value after them, after ``=`` or attached;
     - non-narrowing: ``--reporter``/``-r``, ``--coverage-path`` and
       ``--concurrency``/``-j`` with their values, ``--no-pub``, and
       ``--coverage``. ``dart test``'s ``--coverage`` takes a folder and
       ``flutter test``'s is a flag, so a bare word straight after it is
       read as neither a value nor a path: it is doubt;
     - anything else, ``--`` included, is doubt, and a bare word straight
       after an unknown option may be its value, so it is doubt too.

     Any narrowing token answers ``"scoped"``, doubt with none answers
     ``None``, and only known non-narrowing tokens answer ``"full"``, as the
     python reader decides.
   - **Who else quotes.** The sweep's re-run was the one caller quoting a
     test identity. The removal matrix fills ``commands.test_one`` with the
     ruleset's own selectors, which are written for the template and passed
     as written, and ``plugins.removal_proven``'s fix line quotes a selector
     as an argument to ``invariant pipeline test``, not as a test identity.
     Both are unchanged.
   - **The tests.** ``tests/test_adr_041_failing_tests.py`` holds the
     deliverable: a real ``dart test`` in a fixture package made in the
     test's temporary folder (skipped where no ``dart`` is on the path or
     ``package:test`` is not in the pub cache) whose failing names hold
     double quotes, a pipe, brackets, parentheses, braces, every regex
     character and an apostrophe, each re-run alone through its selector and
     executing exactly one test, and ``plain ok`` beside ``plain ok 2``;
     ``flutter test``'s absolute paths made relative, one outside the
     project answering ``None``; a script ``test_one`` answering ``None``,
     and the sweep keeping that red; and full, scoped and ``None`` scopes.
   - **Not in this increment:** the hazards and markers (increment 6), the
     proof (increment 7).

As built: increment 6 (2026-12-15)
----------------------------------

D6 and D7, as the architecture docs describe them (``manifest.rst``, the
adapter interface, "The targets block" and the Dart and Flutter adapter;
``overview.rst``, ``adapters/base``, ``adapters/dart``, ``core/guidelines``,
``core/findings``, ``core/lints`` and the table of guideline engines;
``state_model.rst``, the runs a hazard on the command marks and the sweep's
notes; ``cli.rst``, ``doctor``'s ``guidelines ruleset`` row and ``guidelines
adopt``). Where the build settles what the text left open:

.. dec:: ADR-041 increment 6 as built: hazards read from the resolved command of every recorded run, a declared device checked at load, and added markers counted against the merge base by a markers engine, offered to Dart projects as an ecosystem set
   :id: DEC_ADR_041_I6
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_ADAPTERS_BASE, COMP_ADAPTERS_DART, COMP_CORE_MANIFEST, COMP_CORE_GUIDELINES, COMP_CORE_FINDINGS, COMP_CORE_LINTS, COMP_CORE_RULES, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP, COMP_DOMAINS_DOCS, COMP_DOMAINS_GUIDELINES, COMP_CLI_MAIN, COMP_DATA_SCAFFOLD

   Every item below is a *design reading*; none changes a ruling.

   - **One reading of a command.** ``Hazard`` gains ``command``, a regex over
     the resolved command, and ``matches(output, command=None)`` fires on
     either; an output of ``None`` is not read. ``Adapter.command_reading(
     command, *, device_named=False)`` is the one question every run site
     asks (``patterns.rst#gof.template-method``): the adapter's hazards whose
     ``command`` matches, then its ``command_hazards`` answer, the strategy
     D6 names (``patterns.rst#gof.strategy``), each hazard once by id. The
     base ``command_hazards`` answers an empty ``CommandReading``.
     ``CommandReading`` (``adapters/base``, ``patterns.rst#domain.value-object``)
     holds the live hazards and the notes, and ``applied(result)`` hands a
     ``TestResult`` back with the hazards added and the notes joined to its
     note. ``device_named`` says the run's template carries the target's
     declared device (below), so an adapter does not ask whether one is
     named.
   - **Every recorded run.** A test run (``run_tests``) and a coverage run
     (``measure_coverage``, which the sweep's coverage run shares) apply the
     reading to what ``read_run`` read, so ``test_runs``, ``coverage_run``
     and the sweep record's ``hazards`` carry a command hazard as they carry
     an output one. A build adds its ids to ``hazards`` and its notes to
     ``note``. A lint run had no hazards: its record gains ``hazards``, the
     command reading's ids (a lint's output hazards are still not read, as
     D5 left them), and ``lint.clean`` fails a run carrying one as
     ``build.passes`` does; its notes join ``note``. In the sweep, the suite
     run applies it; a re-run of a new red and a removal run apply it and
     are now read as ``TestResult.trustworthy`` (passed, no hazard, not zero
     tests), so a run carrying a hazard is neither proof of green nor a
     removal pass; a target leg reads it in its leg strategy, a hazard
     making the leg ``fail``. A sweep leg's ``builds`` entry has no note
     (D3's shape), so a reading's notes go to the sweep's notes, printed by
     ``sweep run`` as ``target <t>'s <leg> leg: <note>``.
   - **Flutter's reading.** ``flutter_test.update_goldens`` is a regex
     hazard on the command (``Hazard.command``): ``flutter test`` followed in
     the same simple command by the token ``--update-goldens``, a path to
     ``flutter`` included, ``can_overstate`` true. A quoted
     ``--update-goldens`` inside an argument also fires it: that is the
     overstating direction, which blocks. ``flutter.no_explicit_device`` is
     ``FlutterAdapter.command_hazards``, which reads shell words:

     - A command that does not read as shell words, or whose first word is
       neither ``flutter`` nor ``dart`` (a path to either counts), is noted
       "cannot tell whether a device is named" and raises nothing. A ``dart``
       command runs on the host VM and chooses no device, so it is not
       noted.
     - The subcommand is the first word after ``flutter`` that is not an
       option or the value of ``-d``/``--device-id``. ``test`` asks the
       device question when a positional argument's first path part is
       ``integration_test``; ``drive`` and ``run`` always ask it; ``build``
       and everything else never do.
     - A device is named by ``-d``, ``-d<id>``, ``--device-id``,
       ``--device-id=<id>``, before or after the subcommand.
     - ``can_overstate`` is unset, so the safe default holds.
     - ``DartAdapter`` keeps the base answer and neither hazard: a pure Dart
       project has no ``flutter_test``.
   - **A declared device at load.** ``targets.<id>.device`` is exactly one
     placeholder, ``"{name}"``, which ``vars`` or ``discover`` fills, never
     ``result_bundle``. Load refuses a target that declares one when no leg
     template contains it. D3's own ``macos`` example builds with ``flutter
     build macos`` and names the device only on its integration leg, so "its
     build or integration template" is read as the target's templates
     together, not each one. The adapter's device question is skipped only
     for a leg whose template carries the placeholder
     (``Target.names_device(leg)``); a leg without it falls back to the
     adapter's reading, so declaring a device never silences a leg that does
     not use it. A leg template with a lone brace, which no command could
     fill, is refused at load naming the leg rather than raising out of it
     (a Boy-Scout fix to increment 3's leg check).
   - **The markers engine in the schema.** ``pattern`` checks read their
     keys by engine: ``regex`` needs ``in`` and ``match``, ``markers`` needs
     ``markers``, a non-empty list from the closed vocabulary
     ``MARKER_KINDS`` (``suppression``, ``coverage_ignore``,
     ``update_goldens``), and refuses ``in`` and ``match``. So a misspelt kind
     is refused rather than loading as a rule that never fires (BUG_050's
     shape). ``guidelines.ruleset_valid`` refuses a ``markers`` rule no
     configured adapter offers. ``baselined`` is false for it, a baseline
     entry naming one is refused, and ``baseline --record``, ``--prune`` and
     ``baseline_only_shrinks`` evaluate only baselined rules. The edit
     advisory does not advise it: like a cochange, it describes the change
     against its base, which an edit alone cannot read.
   - **Dart's markers** (``adapters/dart_markers``, beside ``dart_lint``).
     ``DartAdapter.markers`` answers ``.dart`` through the region reader's
     masks: ``suppression`` from each ``//`` comment's ``ignore:`` or
     ``ignore_for_file:`` list, one marker per comma-separated name (its
     first word), the comment read as the analyzer reads it, from ``//`` on;
     ``coverage_ignore`` from ``coverage:ignore-line``, ``-start``, ``-end``
     and ``-file`` in any comment; ``update_goldens`` from
     ``autoUpdateGoldenFiles = true`` in code. A file the reader cannot
     finish answers ``None``. A file named ``analysis_options.yaml`` is read
     as YAML with its line numbers: each ``analyzer: errors: <name>:
     ignore``, each ``linter: rules: <name>: false`` and each ``analyzer:
     exclude`` glob (named by the glob) is a ``suppression`` marker on its
     own line; an entry of another shape is not one, and text that is not
     YAML answers ``None``. Every other file answers ``None``. ``markers``
     joins ``guideline_engines``.
   - **Counting** (ruling 10, ``core/findings``). Per changed file present
     in the tree: its markers now, and at the merge base through
     ``History`` (``existed``, then ``before``); a file that did not exist is
     compared with nothing, and a deleted file is never asked. Each marker's
     fingerprint is of the rule, its kind, its name and its line collapsed.
     Base markers hold tree markers of the same fingerprint first, in line
     order; the rest are new by fingerprint. For each ``(kind, name)`` whose
     count rises by *n*, the first *n* of its new markers, in line order, are
     findings on their lines, so an exception's fingerprint names a real
     line. Unanswerable, one finding per file and never a pass: the file
     unreadable, the markers not readable now or at the base, no history,
     whether it existed unknown, its base bytes unreadable or not text. A
     renamed file is a new path compared with nothing: ruling 10's "a line
     moved to another file counts there", which ``History`` answers by path.
   - **Set aside** (ruling 11). ``core/rules`` hands ``core/findings`` a
     ``set_aside(rel, text)`` callable: ``coverage_exclude`` and
     ``non_source`` by the manifest's globs, and a generated file by the
     adapters' ``is_generated`` (Dart: a ``.dart`` file whose first non-blank
     line holds ``GENERATED CODE - DO NOT MODIFY BY HAND``), the base answer
     ``False``. It is asked only for a markers rule, before any marker is
     read, and each file set aside is named once in the verdict's detail with
     its reason.
   - **Clearing** (ruling 12). An excepted fingerprint is ``excepted``, named
     and never counted, exactly as a pattern finding's; another finding of
     the same file stands. An agent's verdict on a markers rule is refused at
     P1, since the engine answers a pattern rule, and its ``owner: user``
     refuses an agent's exception and override.
   - **The ecosystem set.** ``data/scaffold/guidelines/sets/dart.yaml`` holds
     a section ``dart`` and the three rules, each ``origin: {set: dart,
     version: 3}``, and names the ecosystems it serves (``dart``,
     ``flutter``). ``domains/docs.default_ruleset`` inserts its sections and
     rules into the default set's text for a project declaring one of them
     (``ecosystem_sets``: a table of data, no pattern). So ``guidelines
     adopt`` adds them as it adds any absent default, ``doctor``'s
     ``guidelines defaults`` row offers them by their newer origin version,
     ``init``'s starter writes them, and nothing else changes for any other
     project. The one glob matcher's ``**/`` needs a folder above the file,
     so D7's ``**/*.dart`` and ``**/analysis_options.yaml`` would miss a file
     at the root, the root's ``analysis_options.yaml`` first of all. The set
     writes ``*.dart``, whose ``*`` crosses ``/``, and adds the root's
     ``analysis_options.yaml`` beside ``**/analysis_options.yaml``:
     ``dart.suppression_added`` applies to all three, the other two rules to
     ``*.dart``.
   - **Doctor.** With no ruleset configured, the ``guidelines ruleset`` row
     of a project whose ecosystems bring a set warns that those rules are not
     judged, naming them and ``invariant guidelines adopt``.
   - **The engine seam (the user's ruling, 2026-12-15).** The guideline
     judge failed ``solid.open-closed``: the markers engine had been wired
     in by an ``engine == markers`` branch at each engine-blind site
     (``findings.evaluate``'s per-file dispatch, the reader's ``pattern``,
     ``_check_summary``, ``baseline_rule_problems`` and the edit advisory)
     and a third name in ``baselined``'s exclusion, so the next engine
     would edit the same places again. Of the judge's three options the
     user picked (a): a full engine Strategy seam, regex, fitness and
     markers all moved onto it in this increment, so no ``engine == X``
     branch remains at those sites. As built:

     - ``core/guidelines.Engine`` is one engine of a ``pattern`` or
       ``boundary`` check (``patterns.rst#gof.strategy``): its ``name`` and
       ``kind``, the keys it adds to its kind's (``required``,
       ``optional``), ``read``, which validates the raw check and builds
       the ``Check``, the adapter question it needs (``needs``) with the
       refusal said where no configured adapter offers it (``unoffered``),
       ``summary``, ``unbaselined`` (why no baseline holds its findings, or
       ``None`` where one can) and ``advised_at_edit``. ``ENGINES`` holds
       ``regex`` and ``markers`` (``pattern``) and ``imports`` and
       ``fitness`` (``boundary``), in that order, which is the order a
       refusal names them in. ``engine_of(kind, name)`` is the one lookup:
       a name the table lacks, or one of another kind, reads as the kind's
       first engine (``regex``, ``imports``), after the refusal is
       recorded, as every unknown engine was read before; ``engines_of``
       names a kind's engines.
     - Every engine-blind site asks the descriptor. The reader's ``check``
       adds the engine's keys and reads ``pattern`` and ``boundary``
       through one ``engine_check``, which asks the adapter question only
       for a name the table holds, so an unknown or deferred engine is
       refused as such and never as unoffered. ``_check_summary``,
       ``baselined``, ``baseline_rule_problems``, ``core/rules``'
       ``baseline --record --rule`` refusal and ``_advised_at_edit`` read
       ``summary``, ``unbaselined`` and ``advised_at_edit``.
       ``domains/guidelines``' adopt plan names for ``baseline --record``
       only rules ``baselined`` holds, so a Dart project's adopted markers
       rules (and a layer map on ``fitness`` evidence) are no longer
       handed to a record that refuses them.
     - ``core/findings`` evaluates through tables beside ``_TREE_EVALUATORS``,
       keyed by the rule's strategy (its engine's name for ``pattern`` and
       ``boundary``, its kind otherwise): ``_FILE_EVALUATORS``, asked per
       changed file under ``applies_to`` after a path exception (``regex``,
       ``markers``, ``imports``, and ``cochange``, which is asked of deleted
       paths too and keeps its forms inside), and ``_TEST_EVALUATORS``,
       asked once over the files a rule covers from a recorded test run,
       each naming the inputs without which its rules are not evaluated
       (``fitness``: ``Fitness``; ``semver``: ``Fitness`` and ``SdkBase``).
       The evaluators share one ``_Inputs``, the callables ``evaluate`` was
       handed and what it reads once.
     - ``semver`` is not a pattern engine: it is a derived *kind* with no
       engine. It branched at ``evaluate``'s dispatch and filter exactly as
       ``fitness`` did, so it moved onto ``_TEST_EVALUATORS``. Its summary
       and its baselining stay with the kinds (``_check_summary``'s kind
       cases, ``BASELINE_KINDS``): the kinds are the schema's closed set,
       which only a schema version changes, while engines arrive within
       one.
     - A new engine is one ``Engine`` entry and one evaluator entry; no
       dispatch site changes, which ``tests/test_adr_041_hazards.py``
       proves with a toy engine added to both tables. Behaviour of
       ``regex``, ``imports`` and ``fitness`` is unchanged: their tests run
       unchanged.
     - **Patterns.** Each ``Engine`` and each evaluator entry is a strategy
       (``patterns.rst#gof.strategy``); the tables that hold them are
       data, not an abstraction, so no catalogue pattern applies and none
       is added. ``MarkerLike`` is the inner layer's structural view of
       the adapter's ``Marker`` value object
       (``patterns.rst#domain.value-object``), defined where the policy
       lives as ``ReferenceLike`` is. ``Markers`` is a port that
       ``core/rules``' ``_markers`` adapts the stacked adapters' ``markers``
       question to (``patterns.rst#gof.adapter``), and ``SetAside`` is a
       predicate over a file that names its reason
       (``patterns.rst#domain.specification``); both are injected into
       ``evaluate`` (``patterns.rst#enterprise.dependency-injection``).
   - **The tests.** ``tests/test_adr_041_hazards.py`` holds the deliverable:
     each counting case of ruling 10, each set-aside of ruling 11, an
     excepted fingerprint clearing one finding and not another, an agent's
     ``na`` refused, an unreadable side unanswerable, a script command noted
     "cannot tell", and an undeclared device placeholder refused. The unit
     tests sit with their modules: ``Hazard.command`` and the reading in
     ``tests/test_adapters.py``, Flutter's forms and Dart's markers in
     ``tests/test_adapters_dart.py``.
   - **Not in this increment:** the proof (increment 7).

As built: increment 7 (2026-12-16)
----------------------------------

D10 and D12: the proof, on a throwaway app outside the repository. It changes
no architecture page. Where running it settles what the text left open:

.. dec:: ADR-041 increment 7 as built: the proof on a throwaway five-platform app, each gate failing and clearing through invariant's own commands, the rulings only the user gives left to the user, and the Windows and Linux legs owed
   :id: DEC_ADR_041_I7
   :status: accepted
   :part_of: DEC_ADR_041
   :affects: COMP_ADAPTERS_DART

   Every item below is a *design reading*; none changes a ruling. What the
   proof found that needed the user was ruled on 2026-12-22
   (:ref:`rulings 19 to 25 <adr-041-ruling-19>`), and the changes it ruled
   are :need:`DEC_ADR_041_D13`, for increment 8.

   - **The increment lands through the docs lane.** The proof changes no
     code of this repository, so the ``tdd`` pipeline it was started in had
     no honest red and was abandoned. The record (this decision, its
     transcript and rulings 19 to 25) lands through the ``docs`` lane.
     This was the session's own reading, not a ruling.

   - **The proof is a transcript, not a test.** D12 asks for the gates on a
     real ``flutter create`` app, its builds and its devices, which no test of
     this repository may depend on. The transcript below is the record, as
     ADR-019's "What was run" was; the unit tests of increments 1 to 6 hold
     each reading in this repository.
   - **Set up through invariant's commands.** The app is its own git
     repository. ``invariant init --home repo --yes`` with ``--set`` for
     ``commands:build`` and ``commands:lint`` wrote its manifest, the docs
     starter and the default guidelines, the Dart set among them (I6: the
     starter writes them, since it writes the shipped defaults);
     ``guidelines adopt --dry-run`` then reads all three marker rules
     ``current`` and says "nothing to adopt". ``configure`` changed the
     lint command, and ``session start``, ``session isolate`` and
     ``pipeline start`` set up the change. No question writes ``targets``
     or ``discover``, so those were written into the manifest by hand.
   - **The rulings only the user gives stay the user's.** ``guidelines
     add`` (the sample style rule D10 asks for) and ``guidelines except``
     (the excepted marker) are the user's rulings (ADR-032 D7, ADR-043 D3).
     Run by the agent, with no terminal and no signer in the proof's own
     invariant home, each was refused and wrote nothing. ``add --dry-run``
     shows that the sample rule validates against the ruleset. The two
     steps are recorded owed (:ref:`ruling 23 <adr-041-ruling-23>`), to be
     proven at the consuming project's first real use. Here the mask's
     reading of the same view file is shown through the adapter, and
     increments 4 and 6 hold the engine path in their tests.
   - **The lint command is ``dart analyze``.** With the sample plugin
     enabled under ``plugins:`` in ``analysis_options.yaml``, ``flutter
     analyze`` (Flutter 3.47.9) finishes before the plugin's isolate
     answers, so it prints "No issues found!" over a file the plugin flags,
     run after run. ``dart analyze`` waits for the plugin and prints its
     finding in the line format I2 reads for both tools. The proof arms
     ``commands.lint: dart analyze``, which a Flutter project may use (I2),
     and :ref:`ruling 22 <adr-041-ruling-22>` makes it the documented
     command for a project that enables a plugin.
   - **A device is discovered by the project's script.** Each device target
     declares ``device`` and fills it through ``discover`` from a script in
     the app that asks ``flutter devices --machine``, so no identifier is
     written down (D6).
   - **An unstartable leg is the runner's to say.** The Windows and Linux
     targets run a script that exits 75 until the project provisions its
     VM and container. The script is led by neither ``flutter`` nor
     ``dart``, so each of its legs is also noted "cannot tell whether a
     device is named" (ruling 15).
   - **A device leg is bounded.** A device leg can hang without exiting. In
     the proof's first sweep the Android integration leg waited on an
     emulator whose app never drew a frame, and with no ``timeout`` the sweep
     waited with it until the leg was stopped by hand, which read ``fail``.
     The proof's device targets then gained ``timeout`` (D3), so the next
     hang was ``fail`` at its bound and the sweep went on by itself.
   - **The Android integration leg did not run here.** The only Android
     image on this Mac (API 37) either never drew a frame headless or lost
     its package service during the install, on every boot tried. So
     ``integration:android`` was red in every sweep, and as the first
     sweep's red it was "still broken", never filed (ADR-010's diff). The
     Android build leg passed every time. The integration red filed per
     target is shown on macOS and iOS. The Android integration leg is
     recorded owed (:ref:`ruling 24 <adr-041-ruling-24>`).
   - **Found by the proof, ruled by the user.** Each was shown to the user
     with the options, and nothing was changed in this increment:

     - ``configure`` writes no answer equal to the adapter's default
       (ADR-017 ruling 4), so ``commands.lint: flutter analyze`` cannot be
       armed through a command (ruling 8). Ruled by
       :ref:`ruling 19 <adr-041-ruling-19>`.
     - ``guidelines.mechanical_clean`` warns in the ``standard`` profile
       (ADR-012 ruling 7), so an added marker blocks at the landing
       (ruling 12) only under ``strict`` or a raised level. Ruled by
       :ref:`ruling 20 <adr-041-ruling-20>`.
     - The verdict offers ``invariant override <rule>``, the user's
       one-advance pass (ADR-012 ruling 4), beside the two clears ruling 12
       names. Ruled by :ref:`ruling 21 <adr-041-ruling-21>`.
     - ``flutter analyze`` does not report an analyzer plugin's findings
       (above). Ruled by :ref:`ruling 22 <adr-041-ruling-22>`.
   - **Not in this increment, and owed.**

     - The Windows and Linux legs, until the consuming project provisions
       its container and VM (ruling 2).
     - The Android integration leg (ruling 24).
     - The sample style rule through ``guidelines add`` and an excepted
       marker through ``guidelines except`` (ruling 23).
     - The code for rulings 19 to 22: increment 8 (ruling 25,
       :need:`DEC_ADR_041_D13`).

     IDEA_091 stays ``accepted``. It is not transitioned here, and it
     closes only on the user's ruling.

What was run
~~~~~~~~~~~~

Labels as in ADR-019: **run** on 2026-12-16 with Flutter 3.47.9 and Dart
3.13.7 on this Mac, against this increment's code, in an app made by
``flutter create --platforms=ios,android,macos,windows,linux`` in a scratch
directory outside the repository, with ``INVARIANT_HOME`` inside that
directory. Each block is the command and the verdict line it printed, the
failing case first, then its fix. **Owed** marks what was not run here:
the Windows and Linux legs (ruling 2), the Android integration leg
(ruling 24), and the two steps only the user records (ruling 23).

- **build.passes** (run). ``commands.build: flutter build macos --debug``,
  set by ``init --set``. With it cleared through ``configure``, the gate is
  N/A; a kept edit to ``lib/main.dart`` with a line that does not compile
  fails; the line removed, the old run no longer vouches for the tree; a new
  build clears it.

  .. code:: text

     $ invariant check build.passes        # commands.build cleared
     [skip] build.passes: no build is armed (flutter: commands.build unset): only a
       command set at the repository, store or user level arms one, never an
       adapter default
     $ invariant pipeline build            # the broken line in place
     FAILED  flutter  flutter build macos --debug  (exit 1)
     $ invariant check build.passes
     [BLOCK] build.passes: 1 of 1 armed build(s) are red or not recorded over the
       tree in hand: flutter red (flutter's build failed (exit 1): Build process
       failed)
     $ invariant check build.passes        # the line removed, the edit kept
     [BLOCK] build.passes: ... flutter missing (3 build(s) of flutter are
       recorded, none over the tree in hand: an edit or a commit came after them)
     $ invariant pipeline build
     passed  flutter  flutter build macos --debug
     $ invariant check build.passes
     ok: every armed build passed over the tree in hand: flutter's build passed:
       flutter build macos --debug

- **lint.clean through a sample analyzer plugin** (run). A plugin package
  outside the app (``analysis_server_plugin`` 0.3.26, ``analyzer`` 14.7.0)
  registers one rule, ``literal_style_value``, flagging a ``Color``,
  ``EdgeInsets`` or ``TextStyle`` built in a file under ``lib/view/``. The
  app enables it under ``plugins:`` in ``analysis_options.yaml``.
  ``commands.lint: dart analyze`` (the reading above).

  .. code:: text

     $ flutter analyze .                   # const EdgeInsets.all(8) in lib/view/greeting.dart
     No issues found! (ran in 6.2s)
     $ dart analyze                        # the column dropped from the quote
        info - lib/view/greeting.dart:13 - A literal style value in a view
       file. Read the value from the theme. - literal_style_value
     $ invariant pipeline lint
     passed  flutter  dart analyze
       findings: 1 read; lint.clean fails on those in files the change touches
     $ invariant check lint.clean
     [BLOCK] lint.clean: 1 of 1 armed lint(s) are red or not recorded over the
       tree in hand: flutter red (flutter's lint found 1 finding(s) in files the
       change touches: lib/view/greeting.dart:13 literal_style_value)
     $ invariant pipeline lint             # the padding read from the theme again
     $ invariant check lint.clean
     ok: every armed lint is clean in the files the change touches: flutter's
       lint found nothing in a file the change touches

  ``dart analyze`` exits 0 on an ``info``, so the finding, not the exit
  status, fails the gate (D5).

- **Hazard (a), flutter_test.update_goldens, on the run** (run). The golden
  test is green either way; only the command tells them apart.

  .. code:: text

     $ invariant pipeline test --selector 'test/greeting_test.dart --update-goldens'
     passed  2 test(s) executed, no failures
       hazards: flutter_test.update_goldens
     $ invariant check test.all_pass
     [BLOCK] test.all_pass: the last run passed but carries a hazard that makes
       the pass untrustworthy: flutter_test.update_goldens
     $ invariant pipeline test --selector test/greeting_test.dart
     $ invariant check test.all_pass
     ok: suite is green and the pass is trustworthy

- **Hazard (d), flutter.no_explicit_device** (run). With several devices
  attached, ``flutter test`` of an integration test with no ``-d`` listed
  them and exited 1; the record carries the hazard beside the red. Naming
  the device clears both. The script-led legs' "cannot tell" note is in the
  sweep below.

  .. code:: text

     $ invariant pipeline test --selector integration_test/app_test.dart
     FAILED  ? test(s) executed, failure count unknown
       hazards: flutter.no_explicit_device
     $ invariant pipeline test --selector 'integration_test/app_test.dart -d macos'
     passed  1 test(s) executed, no failures
     $ invariant check test.all_pass
     ok: suite is green and the pass is trustworthy

- **The three marker rules** (run), written by ``init``'s starter. One
  commit on the session branch adds ``// ignore: unused_element`` to
  ``lib/main.dart`` and the same text inside a string literal,
  ``analyzer: errors: unused_import: ignore`` to ``analysis_options.yaml``,
  ``// coverage:ignore-line`` to a view, ``autoUpdateGoldenFiles = true;``
  to a test, a new ``lib/model/point.dart`` with ``// ignore:
  public_member_api_docs``, and its ``point.g.dart`` with the build_runner
  header and ``// ignore_for_file: type=lint``. The string's copy is not
  counted, and the generated file is set aside and named.

  .. code:: text

     $ invariant check guidelines.mechanical_clean        # profile standard
     [warn] guidelines.mechanical_clean: 5 new or unanswerable blocker
       finding(s): dart.suppression_added analysis_options.yaml:14;
       dart.suppression_added lib/main.dart:125; dart.suppression_added
       lib/model/point.dart:3; dart.coverage_ignore_added
       lib/view/greeting.dart:11; flutter_test.update_goldens
       test/greeting_test.dart:6
       set aside from the marker rules (ruling 11): lib/model/point.g.dart
       (generated: its header says it is not written by hand)
     $ invariant configure profile --set enforcement.profile=strict
     $ invariant check guidelines.mechanical_clean
     [BLOCK] guidelines.mechanical_clean: 5 new or unanswerable blocker finding(s): ...
     $ invariant guidelines except dart.suppression_added lib/main.dart \
         --fingerprint d7dbff2c3084 --reason '...'          # run by the agent
     refused: a ruling on a guideline is the user's to record (ADR-032 D7), and
       this command confirms it at a terminal. Nothing was written.
     $ invariant check guidelines.mechanical_clean        # lib/main.dart's marker removed
     [BLOCK] guidelines.mechanical_clean: 4 new or unanswerable blocker finding(s):
       dart.suppression_added analysis_options.yaml:14; dart.suppression_added
       lib/model/point.dart:3; dart.coverage_ignore_added lib/view/greeting.dart:11;
       flutter_test.update_goldens test/greeting_test.dart:6
     $ invariant check guidelines.mechanical_clean        # every marker removed
     ok: no new blocker finding in 6 changed file(s) under 3 mechanical
       guideline(s)
       set aside from the marker rules (ruling 11): lib/model/point.g.dart
       (generated: its header says it is not written by hand)

  Before the commit, the new ``lib/model/`` files were untracked and no
  marker in them was read: BUG_105's defect, which the landing does not
  meet, since it reads the branch's commits.

  The ``[warn]`` under ``standard`` is what ruling 20 changes: from
  increment 8 the same findings block there too, and the verdict's fix
  lines carry no override (ruling 21, D13). The excepted marker is
  **owed** (ruling 23): the user's ``guidelines except`` was not run.

- **A literal style value through the Dart mask** (D10; run in part). The
  sample rule, ``style.no-literal-style-value``, is ``kind: pattern``,
  ``engine: regex``, ``in: code``, ``match:
  '\b(Color|EdgeInsets|TextStyle)(\.\w+)?\('`` over ``lib/view/*.dart``.
  ``guidelines add --dry-run`` shows the entry it would write, with
  ``ruled``, and nothing invalid; run by the agent, ``add`` is refused as
  ``except`` is. Through ``FlutterAdapter.lexical_mask``, the same pattern
  over a view file holding the text in a doc comment (line 3), a string
  (line 9) and code (line 11) reads:

  .. code:: text

     in: code     -> lines [11]
     in: comments -> lines [3]
     in: strings  -> lines [9]
     raw regex    -> lines [3, 9, 11]

  The gate's verdict on the rule is **owed** to the user's ``add``
  (ruling 23), proven at the consuming project's first real use.

- **A comment-only .dart edit** (run). ``lib/model/point.dart`` is measured
  at the base by a test that leaves ``fromJson`` uncovered.

  .. code:: text

     $ invariant pipeline coverage --selector test/       # a getter added
       lib/model/point.dart  33.3333%
     $ invariant check coverage.meets_floor
     [warn] coverage.meets_floor: 1 file(s) below the 90% floor: lib/model/point.dart 33.3333%
     $ invariant pipeline coverage --selector test/       # only its doc comment reworded
     $ invariant check coverage.meets_floor
     [skip] coverage.meets_floor: every touched source file has nothing a coverage run
       could measure: lib/model/point.dart 50% (this change altered no code in it)

  The set-aside is asked after a row is found, as before ADR-041: a
  comment-only edit to a file no test loads still fails as "no coverage row".

- **The sweep's target matrix** (run). Five targets in ``targets``:
  ``macos`` (``flutter build macos --debug``; ``flutter test
  integration_test -d {macos_device}``), ``ios`` (``flutter build ios
  --simulator --debug``, a simulator made for the proof), ``android``
  (``flutter build apk --debug``, an emulator), each with ``device`` and
  ``timeout: 1200``, and ``windows`` and ``linux``, whose build and
  integration legs run the app's runner script with ``owed_exit: 75``. The
  script exits 75 until a VM or container is provisioned. Four sweeps on
  the app's ``main``:

  .. code:: text

     $ invariant sweep run        # 1: the baseline
     first sweep on this branch: a baseline only, nothing filed (1 finding(s) recorded)
       integration:android
       target matrix: 10 leg(s), 5 passed, 1 red, 2 owed, 2 unfilled
       owed  build:windows
       owed  build:linux
       note: target windows's build leg: cannot tell whether a device is named
       note: target linux's build leg: cannot tell whether a device is named
     $ invariant sweep run        # 2: device legs bounded by timeout
       still broken  integration:android
       target matrix: 10 leg(s), 5 passed, 1 red, 2 owed, 2 unfilled
       owed  build:windows
       owed  build:linux
     $ invariant sweep run        # 3: the integration test expects a count the app never shows
       filed BUG_001  integration:ios  Sweep: target ios's integration leg fails
       filed BUG_002  integration:macos  Sweep: target macos's integration leg fails
       still broken  integration:android
       target matrix: 10 leg(s), 3 passed, 3 red, 2 owed, 2 unfilled
       owed  build:windows
       owed  build:linux
     $ invariant sweep run        # 4: the expectation fixed
       still broken  integration:android
       recovered  integration:ios
       recovered  integration:macos
       target matrix: 10 leg(s), 5 passed, 1 red, 2 owed, 2 unfilled
       owed  build:windows
       owed  build:linux

  Each record's ``builds`` holds the ten legs. Sweep 3's red legs carry
  ``failing: ['integration_test/app_test.dart::the counter counts a tap']``,
  and each filed item's body names that test. The Windows and Linux builds
  are ``owed`` and their integration legs ``unfilled`` in every record, with
  nothing filed for them. Recovered keys are reported and the items stay
  open, as ADR-010 has it. ``integration:android`` is red in every record
  because the emulator hung on every boot, not because the app failed; the leg
  is recorded **owed** (ruling 24), and the Android build leg passed in
  every sweep.
