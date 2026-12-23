ADR-041: What was run
=====================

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
