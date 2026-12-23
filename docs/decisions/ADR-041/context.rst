ADR-041: Context to Consequences
================================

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
